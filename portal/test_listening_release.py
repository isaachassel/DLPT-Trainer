import base64
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings
from core.russian_catalog import digest
from portal import integrity, listening_release as release, weekly_review
from portal.models import Learner, Exposure, SourceVersion, Validation
from portal.test_fixtures import responses, weekly_checks


@override_settings(PRIVATE_TRAINING=True)
class ListeningRelease(TestCase):
    def setUp(self):
        self.folder=Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(override_settings(RECORDING_DIR=self.folder))
        draft,blind,editor=responses()
        first=draft['passage']
        second='Раньше он был закрыт.'
        raw=b'ID3'+b'fixture'*10
        r=dict(id='test-news',exposure_family_id='fixture-family',skill='listening',
               activity='assessment',source_collection='independent_news',language='ru',
               source=dict(url='https://example.org/unit',origin='independent',attribution='Test',
                           rights_status='cleared_private'),provisional_ilr='2',estimated_wpm=150,
               ambient_category='studio',reporting_style='news',environment='studio',
               transcript=dict(text=first+' '+second,verified=True),english_translation='Test only',
               audio=dict(path='audio/test.mp3',sha256=digest(raw),duration_seconds=2),questions=[],facts=[])
        for i,quote in enumerate([first,second]):
            key='F'+str(i)
            r['facts'].append(dict(draft['facts'][0],id=key,quote_ru=quote))
            r['questions'].append(dict(id=key,skill='Chronology',stem='Question '+key,correct_option_id='A',
                options=[dict(id=k,text='Choice '+k+key,fact_ids=[key],distractor_type='chronology') for k in 'ABCD'],
                question_type='focused_detail',rationale='Test',evidence_ru=quote,
                evidence=[dict(start_seconds=i,end_seconds=i+1,quote_ru=quote)]))
        tickets=[integrity.fingerprint([integrity.fingerprint(r),q['id']]) for q in r['questions']]
        self.item=dict(record=r,mp3=base64.b64encode(raw).decode(),
            answers={t:dict(reviewer='test-solver',result=blind) for t in tickets},
            edits={t:dict(reviewer='test-editor',result=editor,rights_checked=True,media_checked=True) for t in tickets})

    def install(self):
        data=json.dumps(dict(schema='listening-1',items=[self.item])).encode()
        path=self.folder/('listening-'+digest(data)+'.json')
        path.write_bytes(data)
        return release.install_batch(path)

    def test_additive_and_idempotent(self):
        user=Learner.objects.create_user(username='fixture',email='sample@example.org')
        integrity.observe(user,'prior','fixture-family','preview')
        self.assertEqual(self.install(),1)
        self.assertEqual(self.install(),0)
        self.assertEqual(Validation.objects.count(),4)
        self.assertEqual(Exposure.objects.get().user,user)
        self.assertEqual(len(integrity.available(None,'assessment')),1)
        self.assertFalse(integrity.available(user,'assessment'))
        SourceVersion.objects.update(active=False,status='retired')
        self.assertEqual(self.install(),0)
        self.assertFalse(SourceVersion.objects.get().active)

    def test_public_sources_excluded_even_on_repeat_and_restore(self):
        self.install()
        v = SourceVersion.objects.get()
        user = Learner.objects.create_user(username='fixture', email='sample@example.org')
        integrity.observe(user, v.content, v.family, 'play')
        # A later edition joins this family to a permanently allocated source.
        public = json.loads((Path(__file__).resolve().parents[1] /
                             'data/specs/public_allocations.json').read_bytes())
        row = next(r for r in public.values() if r['original_sha256'])
        for key in (row['family'], 'original:' + row['original_sha256'],
                    next(t for t in row['tokens'] if t.startswith('mp3:')),
                    *integrity.publication_keys(row['source'] + '?ref=share')):
            with self.subTest(key=key):
                bridge = integrity.snapshot(dict(id='edition-' + key[:8], skill='listening',
                    provisional_ilr='2', exposure_family_id=v.family), 'bridge', 'assessment',
                    extra=[key])
                self.assertFalse(integrity.available(None,'assessment'))
                self.assertFalse(integrity.available(user,'assessment',repeat=True))
                self.assertFalse(integrity.current(v))
                self.assertEqual(self.install(),0)
                self.assertTrue(integrity.media(v))
                self.assertTrue(Exposure.objects.filter(user=user).exists())
                bridge.delete()

    def test_reserved_items_require_passing_weekly_review(self):
        self.item['record']['weekly_only']=True
        with self.assertRaisesRegex(ValueError,'Missing passing weekly approval'):
            self.install()
        review=weekly_checks(integrity.fingerprint(self.item['record']))
        review['cold']['no_cross_clues']=False
        self.item['weekly_review']=review
        with self.assertRaisesRegex(ValueError,'Missing passing weekly approval'):
            self.install()
        self.assertFalse(SourceVersion.objects.exists())

    def test_bad_tickets_and_changed_audio_do_not_activate(self):
        first=next(iter(self.item['edits'].values()))
        first['rights_checked']=False
        with self.assertRaises(ValueError):
            self.install()
        first['rights_checked']=True
        self.item['mp3']='AAAA'
        with self.assertRaises(ValueError):
            self.install()
        self.assertFalse(SourceVersion.objects.exists())

    @override_settings(LOCAL=True)
    def test_weekly_handoff_and_exact_version_upgrade(self):
        self.install()
        v=SourceVersion.objects.get()
        self.assertEqual(weekly_review.approved([v]),[])
        package=self.folder/'package.json'
        (self.folder/'audio').mkdir()
        (self.folder/v.record['audio']['path']).write_bytes(base64.b64decode(self.item['mp3']))
        package.write_text(json.dumps(dict(schema='practice-1',items=[v.record])),encoding='utf8')
        folder=self.folder/'weekly'
        with patch.object(integrity,'sync_private'):
            call_command('import_practice',str(package),'--weekly-packet',str(folder))
            review=weekly_checks(v.pk)
            for name in ('cold','editor'):
                path=folder/(name+'.json')
                data=json.loads(path.read_bytes())
                item=data['items'][review['ticket']]
                if name=='cold':
                    self.assertEqual(set(item),{'prompts','response'})
                    self.assertEqual(item['prompts'],[dict(stem=q['stem'],choices={
                        o['id']:o['text'] for o in q['options']}) for q in v.record['questions']])
                    self.assertNotIn('example.org',str(data))
                    self.assertNotIn(v.content,str(data))
                item['response']=review[name]
                path.write_text(json.dumps(data),encoding='utf8')
            call_command('import_practice',str(package),'--weekly-results',str(folder))
        self.assertEqual(weekly_review.approved([v]),[v])
        # Simulate a protected installation that already has the same practice release.
        with patch.object(integrity,'versions') as versions, patch.object(integrity,'available',return_value=[v]):
            versions.return_value.filter.return_value.exists.return_value=True
            name=release.export_batch([v.record],self.folder)
        weekly_review.decisions().delete()
        self.assertEqual(release.install_batch(self.folder/name),0)
        self.assertEqual(release.install_batch(self.folder/name),0)
        self.assertEqual(weekly_review.approved([v]),[v])
        self.assertEqual(weekly_review.decisions().count(),1)
        self.assertEqual(SourceVersion.objects.count(),1)

    def test_weekly_review_fails_closed_on_stale_version_missing_choice_and_reused_solver(self):
        version=integrity.fingerprint(self.item['record'])
        for case in ('ticket','solver','editor','incomplete','empty','nonboolean'):
            with self.subTest(case=case):
                review=weekly_checks(version)
                cold=review['cold']
                if case=='ticket':
                    review['ticket']='different-record'
                elif case=='solver':
                    cold['reviewer']=' TEST-SOLVER '
                elif case=='editor':
                    cold['reviewer']='test-editor'
                elif case=='incomplete':
                    del cold['questions'][1]['choices']['C']
                elif case=='empty':
                    cold['questions'][0]['choices']['D']['reason']=' '
                else:
                    cold['unfamiliar_event']='false'
                self.item['weekly_review']=review
                with self.assertRaises(ValueError):
                    self.install()
                self.assertFalse(SourceVersion.objects.exists())
        self.item['weekly_review']=weekly_checks(version)
        self.assertEqual(self.install(),1)
        self.assertEqual(len(weekly_review.approved(list(SourceVersion.objects.all()))),1)

    def test_refresh_uses_only_preapproved_private_mount(self):
        user=Learner.objects.create_user(username='fixture',email='sample@example.org')
        self.client.force_login(user)
        processed=set()
        def check():
            return release.install_pending(self.folder, processed)
        self.assertEqual(check(),0)
        data=json.dumps(dict(schema='listening-1',items=[self.item])).encode()
        name='listening-'+digest(data)+'.json'
        (self.folder/name).write_bytes(data)
        with override_settings(OWNER=str(user.pk),REFRESH_LISTENING=check), patch.dict(
                os.environ,PORTAL_INBOX_TOKEN='test'), patch('portal.inbox.sync',side_effect=OSError):
            result=self.client.post('/listening/inbox/refresh/')
        self.assertEqual(result.json()['approved'],1)
        self.assertEqual(processed,{name})
        with patch.object(release,'install_batch') as install:
            self.assertEqual(check(),0)
            install.assert_not_called()
        self.assertEqual(len(integrity.available(user,'assessment')),1)
        self.assertFalse(Exposure.objects.exists())

    def test_protected_source_and_unsafe_destination(self):
        r=self.item['record']
        r['source_passage_id']='ru-ev01-example'
        with self.assertRaisesRegex(ValueError,'Reserved'):
            self.install()
        r.pop('source_passage_id')
        r['audio']['path']='audio/../../escape.mp3'
        with self.assertRaisesRegex(ValueError,'path'):
            self.install()
