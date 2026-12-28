import base64
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase, override_settings
from core.russian_catalog import digest
from portal import integrity, listening_release as release
from portal.models import Learner, Exposure, SourceVersion, Validation
from portal.test_fixtures import responses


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
