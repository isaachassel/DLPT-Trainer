from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from portal import benchmark, integrity
from portal.models import Activity, Exposure, Learner, PassageLog, Ruling, SourceVersion
from portal.test_fixtures import news_set


START = dict(benchmark='yes', quiet='yes', headphones='yes', attention='yes')
URL = '/start/assessment/'


class Listening(TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(override_settings(PRIVATE_TRAINING=True, OWNER='', RECORDING_DIR=directory))
        self.user = Learner.objects.create_user(username='listener', email='one@example.org')
        self.client.force_login(self.user)
        news_set(controlled=True)

    def start(self, data=START):
        response = self.client.post(URL, data)
        self.assertEqual(response.status_code, 302)
        self.path = response.url
        self.a = Activity.objects.get(pk=self.path.split('/')[-2])
        return self.a

    def post(self, action, **data):
        r = self.client.post(self.path, dict(action=action, version=self.a.version, **data))
        self.a.refresh_from_db()
        return r

    def answer(self, correct):
        page = self.client.get(self.path)
        self.assertContains(page, 'type="radio"', count=8)
        self.assertNotContains(page, 'Synthetic fixture')
        self.assertNotContains(page, 'В среду')
        playing = self.post('play')
        self.assertContains(playing, 'data-plays="2"')
        self.assertNotContains(playing, 'Synthetic fixture')
        log = self.a.state['current']
        with patch('portal.editorial.time.time',return_value=self.a.state['until']-self.a.state['duration']):
            self.assertEqual(self.client.post(f'/events/{log}/', {'kind':'second_play'}).status_code, 204)
        with patch('portal.practice.time.time',return_value=self.a.state['until']+1):
            self.post('heard')
        self.assertEqual(self.a.state['phase'],'answer')
        selections = {'q'+str(i):'ABCD'[ids.index('C' if i < correct else 'A')]
                      for i, ids in enumerate(self.a.state['order'])}
        self.post('submit', **selections)

    def dashboard(self, **filters):
        page = self.client.get('/progress/', filters)
        self.assertContains(page, 'Training exposure')
        self.assertContains(page, 'Measured performance')
        return page.context['measured'], page.context['exposure']

    def test_complete_practice_isolated_and_move_across_devices(self):
        self.assertTrue(self.client.get(URL).context['benchmark']['ready'])
        a = self.start()
        self.assertEqual(a.classification,'benchmark')
        self.assertEqual(len(a.state['queue']),10)
        self.assertEqual(a.state['config'], benchmark.FORM)
        self.assertEqual(a.state['confirmed'], benchmark.CHECKS)
        self.assertEqual(self.client.post(URL, START).status_code,200)
        self.assertEqual(Activity.objects.count(),1)
        for i in range(10):
            self.answer(1 if benchmark.ORDER[i]=='1+' else 2)
            if i==0:
                self.assertEqual(self.dashboard()[0]['points'],[])
                self.assertNotContains(self.client.get('/progress/'), '✓')
                self.assertNotContains(self.client.get(self.path+'?review=0'), 'Synthetic fixture')
                self.assertEqual(self.client.post(f'/progress/{a.pk}/practice/').status_code,404)
        self.assertIsNotNone(a.submitted)
        self.assertEqual(a.state['score']['correct'],16)
        self.assertContains(self.client.get(self.path),'Synthetic fixture')
        measured, exp = self.dashboard()
        self.assertEqual(exp['passages'],0)
        point = measured['points'][0]
        self.assertEqual((point['percent'], point['total']),(80,20))
        self.assertEqual([v['percent'] for v in point['levels'].values()],[50,100])
        self.assertContains(self.client.get('/progress/'), f'/progress/{a.pk}/practice/')
        self.post('end',reason0='guess')
        self.assertTrue(a.finished)
        self.assertTrue(self.client.get(URL).context['benchmark']['done'])
        self.assertContains(self.client.get(self.path),'16 of 20')
        self.start(dict(source='news', level='1+', repeat='on', context='Treadmill'))
        self.assertEqual(self.a.classification,'practice')
        self.answer(0)
        self.post('end')
        self.post('end')
        self.assertTrue(self.a.finished)
        filtered, exp = self.dashboard(track='simulation-reading',level='3')
        self.assertEqual(filtered, measured)
        self.assertEqual((exp['seconds'],exp['passages'],exp['total'],exp['correct']),(44,1,2,0))
        self.assertEqual(exp['recent'][0]['topic'],'Transport')
        self.assertEqual(exp['recent'][0]['context'],'Treadmill')
        self.assertEqual(exp['weeks'][-1]['passages'],1)
        phone = Client()
        phone.force_login(Learner.objects.create_user(username='two',email='two@example.org'))
        move=f'/progress/{a.pk}/practice/'
        self.assertEqual(phone.post(move).status_code,404)
        self.assertFalse(phone.get('/progress/').context['measured']['points'])
        phone.force_login(self.user)
        self.assertEqual(phone.get('/progress/').context['measured'],measured)
        self.assertEqual(phone.get(move).status_code,405)
        self.assertEqual(phone.post(move, {'context':'Passenger in a car'}).status_code,302)
        measured, exp = self.dashboard()
        self.assertFalse(measured['points'])
        self.assertEqual((exp['passages'],exp['total'],exp['seconds']),(11,22,484))
        a.refresh_from_db()
        self.assertEqual(a.state['score']['correct'],16)
        self.assertEqual(a.passages.count(),10)
        self.assertEqual(phone.post(move).status_code,404)

    def test_weeks_and_later_question_ruling(self):
        first = self.start()
        for _ in range(10):
            self.answer(0)
        news_set(controlled=True,prefix='second-')
        self.assertEqual(self.client.post(URL,START).status_code,200)
        with patch('django.utils.timezone.now',return_value=timezone.now()+timedelta(days=7)):
            self.client.force_login(self.user)
            second = self.start()
            self.assertTrue(set(first.state['queue']).isdisjoint(second.state['queue']))
            for _ in range(10):
                self.answer(2)
        measured,_ = self.dashboard()
        self.assertEqual(measured['change'],100)
        self.assertEqual([p['percent'] for p in measured['points']],[0,100])
        row=second.passages.first()
        Ruling.objects.create(version=integrity.version_for(row),question=row.results[0]['question'],
                              reviewer=self.user,status='RETIRED',note='Withdrawn')
        measured,_ = self.dashboard()
        self.assertEqual(len(measured['points']),1)
        self.assertEqual(measured['excluded'],1)
        self.assertIsNone(measured['change'])

    def test_conditions_sparse_and_exposure(self):
        for field in benchmark.CHECKS:
            self.assertContains(self.client.post(URL,dict(START,**{field:'no'})),'Confirm quiet')
        self.assertFalse(Exposure.objects.exists())
        v = SourceVersion.objects.filter(level='1+').first()
        integrity.observe(self.user, v.content, v.family, 'self_report', links=v.tokens)
        page = self.client.post(URL,START)
        self.assertContains(page,'1 more at level 1+')
        self.assertNotContains(page,'Start 20-minute benchmark')
        self.assertFalse(Activity.objects.exists())
        self.assertEqual(page.context['daily']['ready'],5)

    def test_interrupt_before_review_no_leak(self):
        a = self.start()
        self.answer(1)
        self.post('end')
        self.assertTrue(a.finished)
        self.assertEqual(a.classification,'interrupted')
        self.assertIsNone(a.submitted)
        self.assertContains(self.client.get(self.path+'?review=0'),'Benchmark stopped')
        self.assertNotContains(self.client.get(self.path+'?review=0'),'Synthetic fixture')
        self.assertEqual(a.passages.first().results[0]['correct'],True)
        self.assertNotContains(self.client.get('/progress/'),'✓')
        self.assertEqual(self.dashboard()[1]['passages'],0)
        self.assertEqual(self.client.get(URL).context['daily']['fresh'],8)

    def test_abandon_expire_and_deny_late_submit(self):
        self.start()
        self.answer(1)
        Activity.objects.update(created=timezone.now()-timedelta(minutes=21))
        self.client.get(URL)
        self.a.refresh_from_db()
        self.assertEqual(self.a.classification,'interrupted')
        self.post('submit',q0='A',q1='B')
        self.assertEqual(self.dashboard()[0]['points'],[])

    def test_playback_cannot_be_skipped_or_resumed(self):
        a = self.start()
        self.post('play')
        self.assertEqual(self.client.post(f"/events/{a.state['current']}/", {'kind':'second_play'}).status_code,404)
        self.post('heard')
        self.assertEqual(a.state['phase'],'playing')
        self.assertContains(self.client.get(self.path),'Benchmark stopped')
        self.assertFalse(self.dashboard()[0]['points'])

    def test_interruption_signal_and_missing_second_play(self):
        a = self.start()
        self.post('interrupt')
        self.assertEqual(a.classification,'interrupted')
        news_set(controlled=True,prefix='spare-')
        self.start()
        self.post('play')
        with patch('portal.practice.time.time',return_value=self.a.state['until']+1):
            self.post('heard')
        self.assertEqual(self.a.classification,'interrupted')
        self.assertFalse(self.dashboard()[0]['points'])

    def test_daily_news_defaults_to_practice(self):
        a=self.start(dict(daily='fresh',context='Quiet room'))
        for _ in range(5):
            self.answer(2)
        self.post('end')
        self.assertTrue(a.finished)
        measured,exp=self.dashboard()
        self.assertEqual((a.classification, a.context),('practice','Quiet room'))
        self.assertFalse(measured['points'])
        self.assertEqual((exp['correct'],exp['passages']),(10,5))
        self.assertEqual(self.client.get(URL).context['benchmark']['missing'],{'1+':2,'2':3})

    def test_no_shortened_form_when_next_recording_withdrawn(self):
        a = self.start()
        SourceVersion.objects.filter(content=a.state['queue'][1]).update(active=False)
        self.answer(2)
        self.assertEqual(a.classification,'interrupted')
        self.assertEqual(a.passages.count(),1)
        self.assertNotContains(self.client.get(self.path),'Synthetic fixture')
        self.assertFalse(self.dashboard()[0]['points'])

    def test_wrong_question_mix_cannot_fill_form(self):
        SourceVersion.objects.filter(level='2').update(active=False)
        news_set(prefix='detail-only-')
        page = self.client.post(URL, START)
        self.assertEqual(page.context['benchmark']['missing'], {'2':6})
        self.assertFalse(Activity.objects.exists())
        self.assertFalse(Exposure.objects.exists())


class History(TransactionTestCase):
    def test_migrate_from_inbox(self):
        before = [('portal','0005_inbox')]
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes('portal')
        executor.migrate(before)
        try:
            apps = executor.loader.project_state(before).apps
            user = apps.get_model('portal','Learner').objects.create(username='old')
            for source in ('news','daily','sls','simulation','drill'):
                a=apps.get_model('portal','Activity').objects.create(user=user, skill='listening',
                    language='ru',label=source, mode=source if source in ('simulation','drill') else 'assessment',
                    finished=True,state=dict(source=source,daily=source=='daily'))
                apps.get_model('portal','PassageLog').objects.create(activity=a, passage=source,
                    level='2', family=source, completed=timezone.now(), results=[dict(target='Word',correct=True)])
                if source=='daily':
                    v=apps.get_model('portal','SourceVersion').objects.create(digest='a'*64,
                        content=source, collection='independent_news', role='assessment',
                        record=dict(topic='Economy',audio=dict(duration_seconds=21.5)))
                    a.state['versions']={source:v.pk}
                    a.save()
                    for kind in ('playback','second_play'):
                        apps.get_model('portal','Exposure').objects.create(user=user,attempt=a,
                            content=source,kind=kind,plays=1)
        finally:
            MigrationExecutor(connection).migrate(latest)
        self.assertEqual(dict(Activity.objects.values_list('label','classification')),
            dict(news='practice',daily='practice',sls='historical',simulation='historical',drill='practice'))
        self.assertEqual(PassageLog.objects.count(),5)
        self.assertTrue(all(r.results==[dict(target='Word',correct=True)] for r in PassageLog.objects.all()))
        self.client.force_login(Learner.objects.get())
        page=self.client.get('/progress/')
        self.assertEqual(page.context['exposure']['passages'],3)
        self.assertEqual(page.context['exposure']['seconds'],43)
        self.assertEqual(page.context['exposure']['unknown'],2)
        self.assertEqual(PassageLog.objects.get(passage='daily').topic,'Economy')
        self.assertFalse(page.context['measured']['points'])
        self.assertContains(page,'Historical / unclassified')
        a=Activity.objects.get(label='sls')
        self.client.post(f'/progress/{a.pk}/practice/')
        page=self.client.get('/progress/')
        self.assertEqual(page.context['exposure']['passages'],4)
        self.assertFalse(page.context['measured']['points'])
