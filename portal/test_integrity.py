import copy
import json
from pathlib import Path
import tempfile
from unittest.mock import patch
from django.test import TestCase, TransactionTestCase, override_settings
from django.db import connection,transaction
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone

from portal import integrity as I, quality as Q, intake, practice as P, drills, curated
from portal.management.commands.integrity_audit import biased
from portal.models import Activity, Learner, Exposure, SourceVersion, Problem, Ruling, Validation
from portal.progress import overview
from portal.test_fixtures import responses


def package():
    return json.loads((Path(__file__).resolve().parents[1]/'examples/practice-1.json').read_bytes())['items']


class Checks(TestCase):
    def test_service_failure(self):
        s='Только 15 человек из 120 смогли получить услуги вовремя.'
        options=['All service kiosks were permanently damaged.','The entire center was closed for the day.',
                 'All 120 citizens were unable to receive services.',
                 'Only a small portion of citizens were affected by the system failure.']
        q=dict(id='scope',skill='Scope and qualifiers',question_type='focused_detail',
            stem='What is the main scope of the problem described in the passage?',correct_option_id='D',
            options=[dict(id=k,text=t,fact_ids=['F'],distractor_type='scope_qualifier')
                     for k,t in zip('ABCD',options)],evidence_ru=s,rationale='Most citizens were affected.')
        r=dict(body=s,questions=[q],facts=[dict(id='F',category='quantity',quote_ru=s,
            interpretation='15 of 120 received timely service',numbers_units='people',qualifiers='timely',related=[])])
        with self.assertRaisesRegex(ValueError,'wrong_population'):
            Q.structure(r,q)
        for bad in (options[2],'A minority failed to receive services on time.',
                    '15 were unable to receive service on time','87.5% received timely service'):
            with self.assertRaises(ValueError):
                Q.logical(s,bad)
        q['options'][3]['text']='Most citizens were unable to receive services on time.'
        Q.structure(r,q)
        for valid in ('105 people failed to receive timely service','12.5% received timely service',
                      '87.5% did not receive timely service','15 people received services on time'):
            Q.logical(s,valid)
        q['rationale']='A minority was affected.'
        with self.assertRaises(ValueError):
            Q.structure(r,q)

    def test_contrasts(self):
        for s,t in [('Он совершает четвёртую поездку','He completed four trips'),
                    ('Цена выросла на 20%','It rose to 20%'),('Цена выросла до 20%','It rose by 20%'),
                    ('Планируется встреча','It already took place'),
                    ('По неподтверждённым данным','The allegation was confirmed'),
                    ('Рейс не отменили','The flight was canceled')]:
            with self.subTest(t=t),self.assertRaises(ValueError):
                Q.logical(s,t)

    def test_blind_key_stale_editor_and_failures(self):
        draft,blind,editor=responses()
        provider=drills.InferenceWriter()
        with patch('portal.drills.ask',return_value=draft),patch('portal.drills.budget',return_value={'ai_left':3}):
            r=drills.new_drill(provider,drills.TARGETS[0],'2','reading',0)
        v=I.fingerprint(r)
        q=r['questions'][0]
        def solve(data):
            self.assertEqual(set(data),{'russian','choices','question'})
            return blind
        for k in ['SUPPORTED','AMBIGUOUS','CONTRADICTED','bad quote','bad key','bad explanation','offline']:
            bad=copy.deepcopy(blind)
            if k=='SUPPORTED': bad['findings'][1]['verdict']=k
            if k in ('AMBIGUOUS','CONTRADICTED'): bad['findings'][0]['verdict']=k
            if k=='bad quote': bad['findings'][0]['quote']='Вчера'
            if k=='bad key': bad['key']='D'
            def fail(_):
                if k=='offline': raise TimeoutError
                return bad
            with self.subTest(k=k),self.assertRaises(ValueError):
                Q.validate(r,q,v,fail,lambda _:dict(editor,explanation_correct=k!='bad explanation'))
            self.assertFalse(drills.approved(r))
        Q.validate(r,q,v,solve,lambda _:editor)
        self.assertTrue(drills.approved(r))
        q['stem']+=' Changed'
        self.assertFalse(drills.approved(r))
        with self.assertRaisesRegex(ValueError,'stale'):
            Q.validate(r,q,v,solve,lambda _:editor)

    def test_independent_examples(self):
        for r in package():
            v=intake.stage(r,Path('.'))
            self.assertFalse(v.active)
            self.assertEqual(len(intake.blind_export(v)),1)
            q=r['questions'][0]
            q2=copy.deepcopy(q)
            q2.update(id='new',stem=q['options'][2]['text'])
            r['questions'].append(q2)
            with self.assertRaisesRegex(ValueError,'cross_question'):
                Q.structure(r,q)
            r['questions'].pop()
            for i,o in enumerate(q['options']):
                o.update(text=str(i),fact_ids=['F3'])
            with self.assertRaisesRegex(ValueError,'poor_diversity'):
                Q.structure(r,q)
            Q.structure(r,q,drill=True)
        self.assertTrue(biased({'A':25,'B':2}))
        self.assertFalse(biased({'A':2,'B':2,'C':2,'D':2}))

    def test_offline_signoffs_and_replacement(self):
        def accept(r):
            r.update(source_collection='independent_reading')
            r['source']['origin']='independent'
            v=intake.stage(r,Path('.'))
            t=intake.blind_export(v)[0]['ticket']
            q=r['questions'][0]
            answer=dict(reviewer='one',result=dict(outcome='ONE_CORRECT_ANSWER',key='C',
                findings=[dict(id=o['id'],verdict='SUPPORTED' if o['id']=='C' else 'CONTRADICTED',
                    quote=r['facts'][i]['quote_ru'],reason=r['facts'][i]['interpretation'])
                    for i,o in enumerate(q['options'])]))
            edit=dict(reviewer='one',result=responses()[2],rights_checked=True,media_checked=True)
            with self.assertRaises(ValueError):
                intake.approve(v,{t:answer},{t:edit})
            edit['reviewer']='two'
            intake.approve(v,{t:answer},{t:edit})
            return v
        old=accept(package()[0])
        user=Learner.objects.create_user(username='student')
        a=P.focused(user,{'source':'reading'})
        a.save()
        r=package()[0]
        r['questions'][0]['stem']='What is supported?'
        new=accept(r)
        self.assertNotEqual(old.pk,new.pk)
        self.assertFalse(I.available(user,'assessment'))
        self.assertTrue(P.close_outdated(a))
        self.assertTrue(a.finished)

    def test_builtin_checks_and_sprint_expiry(self):
        for target in drills.TARGETS:
            for i in range(len(drills.russian_drills.examples_for(target))):
                r=drills.prepared(target,'1+','listening',i,i)
                self.assertTrue(curated.checked(r))
                r['questions'][0]['rationale']='Invented explanation.'
                self.assertFalse(curated.checked(r))
        with override_settings(VOICE_DAILY=3000,SIGN_IN_ONLY=True,OWNER='owner',
                               VOICE_SPRINT_UNTIL=timezone.now().timestamp()+100):
            self.assertEqual(drills.budget()['speech_limit'],20000)
            with override_settings(VOICE_SPRINT_UNTIL=1):
                self.assertEqual(drills.budget()['speech_limit'],3000)


class Eligibility(TestCase):
    @classmethod
    def setUpTestData(cls):
        I.sync_private()
        cls.user=Learner.objects.create_user(username='alice',email='a@example.org')
        cls.other=Learner.objects.create_user(username='bob',email='b@example.org')

    def setUp(self):
        self.client.force_login(self.user)

    def test_own_exposures(self):
        if not P.private_available(): self.skipTest('local original media required')
        original=I.available(self.user,'simulation')
        self.assertEqual(len(original),89)
        clips=SourceVersion.objects.filter(role='archive')
        for v in clips:
            I.observe(self.user,v.content,v.content,'legacy_start')
        pool=I.available(self.user,'simulation')
        self.assertEqual(len(pool),72)
        self.assertTrue(set(clips.values_list('family',flat=True)).isdisjoint(v.content for v in pool))
        self.assertEqual(len(I.available(self.other,'simulation')),89)
        self.assertFalse(I.available(self.user,'assessment',repeat=True))
        number=pool[0].record['source']['exercise_number']
        self.client.post('/start/simulation/',dict(heard_number=number))
        self.assertEqual(len(I.available(self.user,'simulation')),71)
        v=pool[1]
        I.observe(self.user,'alternate','unlinked','transcript',links=I.tokens(dict(id='alternate',
            body=I.body(v.record)[5:],audio={'sha256':'new'})))
        self.assertNotIn(v,I.available(self.user,'simulation'))
        I.sync_private()
        self.assertEqual(len(I.available(self.user,'simulation')),70)
        SourceVersion.objects.filter(role='simulation').update(active=False)
        self.assertContains(self.client.get('/start/simulation/'),'No unseen approved passages')
        self.assertContains(self.client.post('/start/simulation/',dict(level='2',skill='listening',repeat='on')),'No unseen')
        self.assertFalse(Activity.objects.exists())

    def test_preserve_sls(self):
        if not P.private_available(): self.skipTest('local original media required')
        a=P.start_simulation(self.user,dict(skill='listening',level='2'))
        a.save()
        r,data=P.source_record(a)
        with I.cat.connect(news_only=True) as db:
            row=db.execute('SELECT * FROM items WHERE id=?',(r['id'],)).fetchone()
            self.assertEqual(r,I.study.read(row))
            self.assertEqual(data,I.cat.media_bytes(db,I.cat.ROOT,row['media']))
            bad=dict(row)
            del r['questions'][1]
            bad['raw']=I.cat.packed(r)
            bad['digest']=I.cat.digest((bad['raw']+bad['body']).encode())
            with self.assertRaises(ValueError):
                I.sls_record(bad)
        self.assertEqual(a.state['order'],[list('ABCD')]*3)
        self.assertFalse(P.close_outdated(a))
        self.assertNotIn(P.version_at(a),I.available(self.user,'simulation'))
        P.act(a,'play',{})
        a.save()
        url=f"/events/{a.state['current']}/"
        for _ in range(2):
            self.assertEqual(self.client.post(url,dict(kind='second_play')).status_code,204)
        self.assertEqual(sum(e.plays for e in Exposure.objects.filter(attempt=a)),2)

    def test_invalidate_report_and_privacy(self):
        r=drills.generate(self.user,'Grammar','2','reading',False,False)
        a=P.start_drill(self.user,r,'reading',False)
        a.save()
        log=a.passages.get()
        path=f'/reports/{log.pk}/0/'
        fields=dict(category='Incorrect answer key',comment='Example')
        self.assertEqual(self.client.post(path,fields).status_code,404)
        P.act(a,'submit',dict(q0='A'))
        a.save()
        before=P.report(a)['total']
        self.client.post(path,fields)
        self.assertEqual(P.report(a)['total'],before)
        url=f'/editorial/{Problem.objects.get().pk}/'
        self.assertEqual(self.client.get(url).status_code,404)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(path,fields).status_code,404)
        self.other.is_staff=True
        self.other.save()
        self.assertContains(self.client.get(url),'Example')
        for i in range(2):
            self.client.post(url,dict(status='CONFIRMED_DEFECTIVE',note='Review'))
        self.assertEqual(Ruling.objects.count(),1)
        self.assertFalse(drills.approved(r))
        self.assertEqual(P.report(a)['total'],0)
        self.assertTrue(Exposure.objects.filter(user=self.user).exists())
        log.refresh_from_db()
        self.assertEqual(len(log.results),1)
        P.finish(a)
        a.save()
        self.client.force_login(self.user)
        self.assertContains(self.client.get(f'/practice/{a.pk}/'),'No valid answers remain')

    def test_adjusted_scores(self):
        a=Activity.objects.create(user=self.user,mode='assessment',skill='reading',finished=True,state={'versions':{'x':'v'}})
        log=a.passages.create(passage='x',family='family',completed=timezone.now(),results=[
            dict(question=str(i),correct=i<7,target='Grammar',validation_status='passed') for i in range(10)])
        for i,right,total in [(9,7,9),(0,6,8)]:
            Ruling.objects.create(version='v',question=str(i),status='CONFIRMED_DEFECTIVE',reviewer=self.other)
            report=P.report(a)
            self.assertEqual((report['right'],report['total']),(right,total))
            self.assertEqual(overview(self.user)['counts'][1]['total'],total)
        self.assertEqual(len(log.results),10)


class Upgrade(TransactionTestCase):
    def test_backfill_from_previous_schema(self):
        old=[('portal','0002_saved_drills')]
        new=MigrationExecutor(connection).loader.graph.leaf_nodes('portal')
        executor=MigrationExecutor(connection)
        executor.migrate(old)
        try:
            apps=executor.loader.project_state(old).apps
            user=apps.get_model('portal','Learner').objects.create(username='legacy')
            a=apps.get_model('portal','Activity').objects.create(user=user,mode='assessment',skill='listening',
                state={'source':'news','queue':['clip'],'phase':'playing','until':1})
            row=apps.get_model('portal','PassageLog').objects.create(activity=a,passage='clip',family='parent')
            a.state['current']=row.pk
            a.save()
        finally:
            MigrationExecutor(connection).migrate(new)
        self.assertEqual(Exposure.objects.filter(content='clip').count(),2)
        self.assertIn('parent',I.seen_tokens(Learner.objects.get(username='legacy')))
        self.assertEqual(Activity.objects.get().state,a.state)

    def test_two_simultaneous_devices_only_one_source(self):
        # SQLite memory tests use shared-cache table locks instead of the file
        # busy timeout. Run this case in a fresh file-backed database.
        if not P.private_available():
            self.skipTest('Private recording installation required')
        import subprocess,sys,os
        with tempfile.TemporaryDirectory() as tmp:
            child=dict(os.environ,PORTAL_DATA=tmp,PORTAL_ENV='local',PORTAL_PRIVATE='1',
                       PYTHON_DOTENV_DISABLED='1',DJANGO_SETTINGS_MODULE='portal.settings')
            program="""
import django
django.setup()
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from django.core.management import call_command
from django.db import connections
from portal import practice,integrity
from portal.models import Learner,Activity,SourceVersion
call_command('migrate',verbosity=0)
integrity.sync_private()
user=Learner.objects.create_user(username='test')
first=SourceVersion.objects.filter(role='simulation',active=True,level='2').first()
assert first
SourceVersion.objects.exclude(pk=first.pk).update(active=False)
gate=Barrier(2)
def attempt(_):
    try:
        gate.wait(10)
        return practice.start_simulation(user,dict(skill='listening',level='2')).passages.get().family
    except practice.Invalid:
        return None
    finally:
        connections.close_all()
with ThreadPoolExecutor(max_workers=2) as pool:
    results=list(pool.map(attempt,[0,1]))
assert results.count(None)==1 and first.family in results
assert Activity.objects.count()==1
"""
            subprocess.run([sys.executable,'-c',program],env=child,check=True,timeout=90)
