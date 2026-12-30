"""Run with manage.py test portal.tests. All accounts, mail and paid providers are isolated."""
from datetime import timedelta
import re
import tempfile
from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

from django.core import mail
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from core import news_sprint as news, russian_catalog as catalog
from core.russian_drills import STATUS
from portal import ales, drills, practice
from portal.models import Activity, Challenge, Learner, PassageLog, ProviderUse, SavedDrill
from portal.progress import overview

PASSWORD = 'Synthetic proof sample 4192'
EMAIL = 'sample@example.org'


class Accounts(TestCase):
    @override_settings(SIGN_IN_ONLY=True, OWNER='not-this-user')
    def test_closed_pilot(self):
        page = self.client.get('/login/')
        self.assertNotContains(page, '/register/')
        self.assertNotContains(page, '/reset/')
        for path in ('/register/', '/reset/'):
            self.assertEqual(self.client.get(path).status_code,404)
            self.assertEqual(self.client.post(path,{'email':EMAIL}).status_code,404)
        user = Learner.objects.create_user(username='owner',email=EMAIL,password=PASSWORD)
        credentials = dict(username='owner',password=PASSWORD)
        self.assertContains(self.client.post('/login/',credentials),'Check your username')
        with override_settings(OWNER=str(user.pk)):
            self.assertRedirects(self.client.post('/login/',credentials),'/')
        self.assertEqual(self.client.get('/progress/').status_code,403)
        self.assertFalse(mail.outbox)

    def code(self,purpose):
        result=self.client.post('/'+purpose+'/',{'email':EMAIL})
        self.assertEqual(result.status_code,302)
        return re.search(r'Enter (\d{8})',mail.outbox[-1].body)[1]

    def details(self,code,word=PASSWORD):
        return dict(code=code,username='Tester',password=word,confirm=word)

    def test_registration_login_recovery_and_revocation(self):
        code=self.code('register')
        self.assertNotIn(code,Challenge.objects.get().digest)
        self.assertFalse(Learner.objects.exists())
        self.assertRedirects(self.client.post('/register/',self.details(code)),'/login/')
        u=Learner.objects.get()
        self.assertTrue(u.password.startswith('argon2$'))
        self.assertFalse(Challenge.objects.exists())
        other=Client()
        self.assertRedirects(other.post('/login/',dict(username='TESTER',password=PASSWORD)),'/')
        old=self.code('reset')
        self.client.post('/reset/',dict(restart='yes'))
        code=self.code('reset')
        self.assertContains(self.client.post('/reset/',self.details(old)),'Invalid or expired')
        self.assertRedirects(self.client.post('/reset/',self.details(code,PASSWORD+'x')),'/login/')
        self.assertFalse(Challenge.objects.exists())
        self.assertEqual(other.get('/progress/').status_code,302)
        self.assertFalse(other.login(username='tester',password=PASSWORD))
        self.assertTrue(other.login(username='tester',password=PASSWORD+'x'))
        self.assertEqual(Learner.objects.get().pk,u.pk)

    def test_expiry_purpose_and_guess_limit(self):
        code=self.code('register')
        incorrect='99999999' if code!='99999999' else '00000000'
        for _ in range(5):
            self.client.post('/register/',self.details(incorrect))
        self.assertContains(self.client.post('/register/',self.details(code)),'Invalid or expired')
        self.client.post('/register/',dict(restart='1'))
        code=self.code('register')
        Challenge.objects.update(expires=timezone.now()-timedelta(minutes=1))
        self.assertContains(self.client.post('/register/',self.details(code)),'Invalid or expired')
        self.assertFalse(Learner.objects.exists())
        self.client.post('/reset/',{'email':EMAIL})
        self.assertNotIn('Enter ',mail.outbox[-1].body)

    def test_access_and_rate_limits(self):
        self.assertEqual(Client(enforce_csrf_checks=True).post('/register/',dict(email=EMAIL)).status_code,403)
        for path in ('/','/start/simulation/','/progress/','/teacher/'):
            self.assertEqual(self.client.get(path).status_code,302)
        for _ in range(4):
            self.code('register')
            self.client.post('/register/',{'restart':'1'})
        self.assertContains(self.client.post('/register/',{'email':EMAIL}),'Too many')
        self.assertEqual(len(mail.outbox),4)


@override_settings(PRIVATE_TRAINING=True)
class Practice(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(override_settings(RECORDING_DIR=Path(tmp.name)))
        self.enterContext(patch.dict('os.environ',PORTAL_HF_INFERENCE_TOKEN='',ELEVENLABS_API_KEY='fixture'))
        self.user=Learner.objects.create_user(username='test',email=EMAIL)
        self.client.force_login(self.user)
        self.other=Learner.objects.create_user(username='other',email='other@example.org')

        from portal.test_fixtures import news_set
        news_set()

    @classmethod
    def setUpTestData(cls):
        from portal.integrity import sync_private
        sync_private()

    def start(self,mode,**kwargs):
        response=self.client.post('/start/'+mode+'/',kwargs)
        self.assertEqual(response.status_code,302)
        self.path=response.url
        self.a=Activity.objects.get(pk=self.path.split('/')[2])
        return self.client.get(self.path)

    def step(self,action,**data):
        response=self.client.post(self.path,dict(action=action,version=self.a.version,**data),follow=True)
        self.a.refresh_from_db()
        self.assertEqual(response.status_code,200)
        return response

    def listen(self):
        ready=self.client.get(self.path)
        options=ready.context['questions']
        self.assertTrue(options)
        self.assertContains(ready,'Play passage')
        self.assertContains(ready,'<fieldset disabled',count=len(options))
        self.assertNotContains(ready,'data:audio/mpeg')
        self.assertNotContains(ready,'Submit answers')
        res=self.step('play')
        self.assertEqual(res.context['questions'],options)
        self.assertContains(res,'data-plays="2"')
        self.assertContains(res,'data:audio/mpeg;base64,')
        resumed=self.client.get(self.path)
        self.assertNotContains(resumed,'data:audio/mpeg;base64,')
        self.assertContains(resumed,'Continue to answers')
        self.assertContains(self.step('heard'),'Finish listening')
        self.a.state['until']=0
        self.a.save()
        answer=self.step('heard')
        self.assertEqual(answer.context['questions'],options)
        self.assertNotContains(answer,'<fieldset disabled')
        self.assertNotContains(answer,'data:audio/mpeg')
        self.assertContains(answer,'Submit answers')
        return answer

    def answer(self,correct):
        record,_=practice.source_record(self.a)
        answers={}
        for i,(q,order) in enumerate(zip(record['questions'],self.a.state['order'])):
            index=order.index(q['correct_option_id'])
            answers[f'q{i}']='ABCD'[index if correct else (index+1)%4]
        return self.step('submit',**answers)

    def test_daily_listening_requires_both_plays_before_answers(self):
        self.assertContains(self.client.get('/start/assessment/'),'plays twice with a beep')
        ready=self.start('assessment',daily='fresh')
        self.assertContains(ready,'after the second listen')
        duration=practice.recording_seconds(self.a)
        with patch('portal.practice.time') as clock:
            clock.time.return_value=100
            self.assertContains(self.step('play'),'data-plays="2"')
            clock.time.return_value=100+duration+.1
            self.assertContains(self.step('heard'),'Finish listening')
            self.assertEqual(self.a.state['phase'],'playing')
            clock.time.return_value=100+2*duration+1.2
            self.assertContains(self.step('heard'),'Submit answers')

    def test_daily_mix_pending_exclusion_and_assisted_round(self):
        setup='/start/assessment/'
        counts=self.client.get(setup).context['daily']
        self.assertEqual((counts['fresh'],counts['plus'],counts['two'],counts['days'],counts['reserve']),
                         (10,4,6,2,5))
        self.assertFalse(PassageLog.objects.exists())
        self.start('assessment',daily='fresh')
        first=self.a
        from portal.models import SourceVersion
        self.assertEqual(SourceVersion.objects.filter(pk__in=first.state['versions'].values(),level='2').count(),3)
        self.assertEqual(self.client.get(setup).context['daily']['fresh'],5)
        self.start('assessment',daily='fresh')
        self.assertTrue(set(first.state['queue']).isdisjoint(self.a.state['queue']))
        self.assertContains(self.client.get(setup),'No fresh daily listening')
        self.assertContains(self.client.post(setup,{'daily':'review'}),'No matching')
        self.listen()
        self.answer(False)
        self.step('end')
        self.step('next')
        counts=self.client.get(setup).context['daily']
        self.assertEqual((counts['fresh'],counts['reviews']),(3,2))
        self.start('assessment',daily='review')
        self.assertEqual(len(self.a.state['queue']),2)
        self.listen()
        self.answer(True)
        self.assertTrue(self.a.passages.order_by('pk').first().results[0]['assisted'])
        self.start('assessment',daily='fresh')
        self.assertEqual(len(self.a.state['queue']),3)

    def test_daily_missing_audio_and_single_level(self):
        from portal.models import SourceVersion
        from django.conf import settings
        independent=SourceVersion.objects.filter(role='assessment')
        independent.filter(level='1+').update(active=False)
        a,b=independent.filter(active=True)[:2]
        (settings.RECORDING_DIR/('source-'+a.audio+'.mp3')).unlink()
        (settings.RECORDING_DIR/('source-'+b.audio+'.mp3')).write_bytes(b'corrupt')
        self.assertContains(self.client.get('/start/assessment/'),'Start 4 fresh passages')
        self.start('assessment',daily='fresh')
        self.assertEqual(len(self.a.state['queue']),4)
        self.assertTrue({a.content,b.content}.isdisjoint(self.a.state['queue']))

    def test_simulation_and_owner_isolation(self):
        self.assertEqual(self.client.post('/start/simulation/',dict(language='zh-CN',level='2',skill='reading')).status_code,200)
        self.assertFalse(Activity.objects.exists())
        self.assertContains(self.client.post('/start/simulation/',dict(level='2',skill='reading')),'No unseen')
        self.start('simulation',level='2',skill='listening')
        self.assertEqual(self.a.user,self.user)
        first=self.a.passages.get().passage
        other=Client()
        other.force_login(self.other)
        self.assertEqual(other.get(self.path).status_code,404)
        self.assertEqual(other.post(self.path,dict(version=0,action='end')).status_code,404)
        for _ in range(12):
            self.listen()
            response=self.answer(True)
            if self.a.finished:
                break
            self.assertNotContains(response,'Correct answer')
            self.assertEqual(overview(self.user)['counts'][0]['total'],0)
        self.assertContains(response,'Estimated practice level')
        self.assertEqual(overview(self.user)['counts'][0]['correct'],12)
        self.assertEqual(overview(self.other)['seen'],0)
        self.start('simulation',level='2',skill='listening',repeat='on')
        self.assertNotEqual(self.a.passages.get().passage,first)

    def test_stale_submit_cannot_grade_a_new_passage(self):
        self.start('simulation',level='2',skill='listening')
        self.listen()
        picks={f'q{i}':'A' for i in range(3)}
        self.step('submit',**picks)
        self.client.post(self.path,dict(action='submit',version=0,**picks))
        self.assertEqual(self.a.passages.filter(completed__isnull=False).count(),1)

    def test_listening_timer_and_partial_history(self):
        self.start('simulation',level='2',skill='listening')
        self.listen()
        self.a.state['sim']['skill_deadline_epoch']=1
        self.a.save()
        response=self.step('submit',q0='B')
        self.assertContains(response,'time limit')
        self.assertFalse(self.a.passages.get().completed)

    @skipUnless((catalog.ROOT/news.SOURCE).exists(),'Local recordings unavailable')
    def test_level_one_plus_news_choices_before_and_during_two_listens(self):
        setup=self.client.get('/start/assessment/')
        self.assertNotContains(setup,'name="preview"')
        ready=self.start('assessment',source='news',level='1+')
        self.assertContains(ready,'name="q0"',count=4)
        self.assertContains(ready,'name="q1"',count=4)
        self.assertNotContains(ready,'Replay evidence')
        self.assertContains(self.step('submit',q0='A',q1='B'),'Finish listening')
        self.listen()
        next_page=self.answer(True)
        self.assertContains(next_page,'Passage 2 of')
        self.assertContains(next_page,'<fieldset disabled',count=2)
        self.assertFalse(self.a.passages.order_by('pk').first().results[0]['assisted'])

    @skipUnless((catalog.ROOT/news.SOURCE).exists(),'Local recordings unavailable')
    def test_existing_news_block_now_shows_both_questions(self):
        self.start('assessment',source='news',level='1+')
        self.a.state['preview']=False
        self.a.save()
        self.listen()
        self.assertEqual(self.a.passages.count(),1)

    @skipUnless((catalog.ROOT/news.SOURCE).exists(),'Local recordings unavailable')
    def test_block_review_feedback_and_private_progress(self):
        res=self.start('assessment',source='news',level='2')
        self.assertEqual(len(self.a.state['queue']),5)
        for i in range(5):
            self.assertContains(res,'name="q0"',count=4)
            self.assertContains(self.listen(),'name="q0"')
            res=self.answer(False)
            if i<4:
                self.assertNotContains(res,'Correct answer')
                self.assertNotContains(self.client.get('/progress/'),'✕')
        self.assertContains(res,'Answer review')
        self.assertContains(res,'Replay evidence')
        for i in range(5):
            res=self.step('next',reason0='tense',note0='<b>private observation</b>')
        self.assertTrue(self.a.finished)
        self.assertContains(res,'0 of 10')
        self.assertContains(res,'Start a targeted drill')
        self.assertEqual(res.context['practice_focus'],STATUS)
        self.assertContains(self.client.get(self.path+'?review=0'),'&lt;b&gt;private observation')
        self.assertNotContains(self.client.get('/teacher/'),'private observation')
        self.assertEqual(len(set(self.a.passages.values_list('family',flat=True))),5)
        self.assertEqual(overview(self.user)['counts'][1]['total'],10)
        self.assertFalse(overview(self.other)['reasons'])

    @skipUnless((catalog.ROOT/news.SOURCE).exists(),'Local recordings unavailable')
    def test_high_score_and_unseen_filter(self):
        self.start('assessment',source='news',group='1')
        prior=set(self.a.state['queue'])
        for _ in range(5):
            self.listen()
            self.answer(True)
        self.step('next',reason0='guess')
        res=self.step('end')
        self.assertContains(res,'Ready for another block')
        self.assertContains(res,'9 of 10 correct without')
        self.start('assessment',source='news')
        self.assertFalse(set(self.a.state['queue']) & prior)

    @skipUnless((catalog.ROOT/catalog.SOURCE).exists(),'Local recordings unavailable')
    def test_sls_early_end_and_review(self):
        self.assertContains(self.client.post('/start/assessment/',dict(source='sls',level='2+')),'unavailable')
        self.assertContains(self.start('simulation',skill='listening',level='2+'),'name="q2"')
        self.listen()
        self.answer(True)
        self.assertContains(self.step('end'),'3 of 3 answers correct')
        self.assertContains(self.client.get(self.path+'?review=0'),'Answer review')

    @skipUnless(ales.DIRECTORY.exists(),'Optional ALES supplement unavailable')
    def test_ales_optional(self):
        for skill in ('listening','reading'):
            self.assertContains(self.client.post('/start/assessment/',dict(source='ales',ales_skill=skill)),'No matching')
            self.assertTrue(ales.record(next(iter(ales.index())),skill)[0]['questions'])
        self.assertFalse(overview(self.user)['signals'])

    def test_block_examples_cover_every_focus(self):
        from core import russian_drills
        for target in drills.TARGETS:
            with self.subTest(target=target):
                items=[russian_drills.create(target,'1+',block_index=i,listening=True) for i in range(5)]
                self.assertEqual(len({catalog.normalized(item['body']) for item in items}),5)
                for item in items:
                    q,=item['questions']
                    self.assertEqual(q['skill'],target)
                    self.assertEqual(len(q['options']),4)
                    self.assertTrue(q['rationale'])
                    self.assertFalse(re.search('[А-Яа-яЁё]',q['stem']))

    def test_block_review_resume_early_end_and_history(self):
        self.assertContains(self.client.get('/start/drill/'),'5 passages · focused block')
        self.assertContains(self.client.post('/start/drill/',dict(size='6',target=STATUS,skill='reading',level='2')),
                            'Choose one or five')
        self.assertFalse(Activity.objects.exists())
        ready=self.start('drill',target=STATUS,skill='reading',level='2',size='5')
        self.assertContains(ready,'Passage 1 of 5')
        first=practice.material(self.a)[0]['body']
        self.assertContains(self.answer(True),'Next passage')
        self.assertContains(self.client.get('/'),self.path)
        self.assertContains(self.client.get(self.path),'Answer review')
        self.assertContains(self.client.post('/start/assessment/',{'after':self.a.pk}),'Complete all five')
        self.assertContains(self.step('next'),'Passage 2 of 5')
        self.answer(False)
        self.step('next')
        report=self.step('end')
        self.assertContains(report,'1 of 2 answers correct')
        self.assertNotContains(report,'Start follow-up assessment')
        self.assertContains(self.client.get(self.path+'?review=0'),first)
        self.assertEqual(self.client.get(self.path+'?review=2').status_code,404)
        self.assertEqual(overview(self.user)['counts'][2]['total'],2)
        self.assertFalse(overview(self.user)['signals'])
        self.assertFalse(ProviderUse.objects.exists())

    @skipUnless((catalog.ROOT/news.SOURCE).exists(),'Local recordings unavailable')
    @override_settings(VOICE_DAILY=3000)
    @patch('portal.drills.ElevenLabs.monologue',return_value=b'ID3'+b'0'*16000)
    def test_five_listens_then_new_assessment_and_comparison(self,tts):
        focus='Scope and qualifiers'
        self.start('assessment',source='news',level='1+',focus=focus)
        self.listen()
        self.answer(False)
        self.step('end')
        self.step('next')
        seen=set(self.a.passages.values_list('family',flat=True))
        self.start('drill',target=focus,level='1+',skill='listening',size='5',spend='yes')
        block=self.a.pk
        path=self.path
        self.assertEqual(self.a.state['before'],{'correct':0,'total':1})
        for i in range(5):
            self.assertEqual(tts.call_count,i+1)
            self.assertContains(self.listen(),f'Passage {i+1} of 5')
            self.answer(True)
            self.assertContains(self.client.get(path),'Answer review')
            version=self.a.version
            page=self.step('next')
            self.client.post(path,dict(action='next',version=version))
        self.assertEqual(tts.call_count,5)
        self.assertEqual(SavedDrill.objects.count(),5)
        self.assertEqual(len(set(self.a.state['queue'])),5)
        self.assertEqual(set(self.a.passages.values_list('label',flat=True)),{focus})
        self.assertContains(page,'Start follow-up assessment')
        self.assertContains(page,'5 of 5 answers correct')
        # The prior round presented a second passage before we ended it.
        # Both exposures are excluded, but only the answered one is in the baseline.
        self.assertEqual(page.context['available_count'],2)
        self.assertEqual(self.a.state['before']['total'],1)
        self.assertEqual(overview(self.user)['signals'][0]['correct'],0)
        self.client.force_login(self.other)
        self.assertEqual(self.client.post('/start/assessment/',dict(after=block)).status_code,404)
        self.client.force_login(self.user)
        self.start('assessment',after=block,level='3',focus='Direction',repeat='yes',source='ales')
        self.assertContains(self.client.get(path),'Resume follow-up assessment')
        self.assertRedirects(self.client.post('/start/assessment/',{'after':block}),self.path)
        self.assertEqual(self.a.level,'1+')
        self.assertFalse(self.a.state['repeat'])
        self.assertEqual(self.a.state['focus'],focus)
        for i in range(2):
            self.listen()
            self.answer(True)
        self.assertFalse(seen & set(self.a.passages.values_list('family',flat=True)))
        for i in range(2):
            q=next(j for j,s in enumerate(self.a.passages.get(pk=self.a.state['current']).results)
                   if s['target']==focus)
            report=self.step('next',**{f'reason{q}':'guess' if i==0 else 'clear'})
        self.assertContains(report,'4 of 4 answers correct')
        self.assertEqual(report.context['after'],dict(correct=1,total=2))
        self.assertContains(report,'success rate was higher')
        self.assertContains(self.client.get(path),'View follow-up results')
        self.assertRedirects(self.client.post('/start/assessment/',{'after':block}),self.path)
        self.assertEqual(Activity.objects.filter(mode='assessment').count(),2)
        self.assertContains(self.client.get(self.path),'Before practice')
        self.start('drill',target=focus,level='1+',skill='reading',size='5')
        self.assertTrue(set(Activity.objects.get(pk=block).state['queue']).isdisjoint(self.a.state['queue']))
        for _ in range(5):
            self.answer(True)
            page=self.step('next')
        self.assertTrue(set(Activity.objects.get(pk=block).state['queue']).isdisjoint(self.a.state['queue']))
        self.assertContains(page,'No unseen assessment passages')
        self.assertContains(self.client.post('/start/assessment/',dict(after=self.a.pk)),'No unseen recordings')
        self.assertEqual(tts.call_count,5)

    @override_settings(VOICE_DAILY=3000,AI_DAILY=0)
    @patch('portal.drills.ElevenLabs.monologue',return_value=b'ID3'+b'0'*16000)
    def test_drill_history_across_levels_cache_exhaustion_and_replay(self,tts):
        data=dict(target=STATUS,skill='listening',size='5',spend='yes')
        for level in ('2','1+'):
            self.start('drill',level=level,**data)
            for _ in range(5):
                self.listen()
                self.answer(True)
                self.step('next')
        self.assertEqual(PassageLog.objects.values('passage').distinct().count(),10)
        self.assertEqual(tts.call_count,10)
        self.assertContains(self.client.post('/start/drill/',dict(data,level='2')),'Not enough fresh drills')
        self.assertContains(self.client.post('/start/drill/',dict(data,level='1+',size='1')),'No fresh validated')
        self.assertEqual(Activity.objects.count(),2)
        original=SavedDrill.objects.earliest('created')
        self.start('drill',saved=original.pk)
        self.assertEqual(self.a.state['exercise'],original.exercise)
        self.assertEqual(tts.call_count,10)

    def test_seen_quick_drill_and_unfinished_block_are_personal(self):
        data=dict(target='Grammar',skill='reading',level='2')
        self.start('drill',**data)
        first=self.a.state['exercise']
        self.assertContains(self.client.post('/start/drill/',dict(data,size='5')),'4 unseen')
        self.start('drill',**data)
        self.assertNotEqual(self.a.state['exercise']['body'],first['body'])
        self.client.force_login(self.other)
        self.start('drill',size='5',**data)
        self.assertEqual(practice.material(self.a)[0]['body'],first['body'])
        self.start('drill',**data)
        self.assertNotEqual(self.a.state['exercise']['body'],first['body'])

    @override_settings(AI_DAILY=10,LOCAL=False)
    def test_generated_duplicates_do_not_reach_validation_or_learner(self):
        import copy
        self.start('drill',target=STATUS,skill='reading',level='1+')
        first=self.a.state['exercise']
        for same_text in (True,False):
            draft=copy.deepcopy(first)
            draft['id']='new-id'
            draft['questions'][0]['options'].reverse()
            if same_text:
                draft['body']=first['body'].upper().replace('.','!')
                draft['questions'][0]['stem']='A changed question?'
            else:
                draft['body']='Совсем другая история о ремонте дороги.'
            with patch.dict('os.environ',PORTAL_HF_INFERENCE_TOKEN='fixture'), \
                    patch('portal.drills.new_drill',return_value=draft),patch('portal.drills.ask') as ask:
                self.start('drill',target=STATUS,skill='reading',level='2',ai='yes')
            ask.assert_not_called()
            self.assertNotEqual(self.a.state['exercise']['body'],draft['body'])
        self.assertEqual(PassageLog.objects.values('passage').distinct().count(),3)

    @override_settings(VOICE_DAILY=3000,AI_DAILY=10,LOCAL=False)
    @patch('portal.drills.ElevenLabs.monologue',return_value=b'ID3'+b'0'*16000)
    @patch('portal.drills.InferenceWriter.generate_json')
    def test_block_generation_is_lazy_and_recoverable(self,writer,tts):
        writer.side_effect=TimeoutError
        with patch.dict('os.environ',PORTAL_HF_INFERENCE_TOKEN='fixture'):
            self.start('drill',target=STATUS,size='5',level='2',skill='listening',spend='yes',ai='yes')
            self.listen()
            self.answer(False)
            version=self.a.version
            with override_settings(VOICE_DAILY=0):
                self.assertContains(self.step('next'),'Listening needs')
            self.assertEqual(self.a.version,version)
            self.assertEqual(tts.call_count,1)
            self.assertContains(self.step('next'),'Passage 2 of 5')
            self.assertEqual(tts.call_count,2)
            self.assertEqual(writer.call_count,1)  # No automatic retry when the library can finish the block.

    @override_settings(VOICE_DAILY=3000,AI_DAILY=10,LOCAL=False)
    @patch('portal.drills.ElevenLabs.monologue',return_value=b'ID3'+b'0'*16000)
    @patch('portal.drills.InferenceWriter.generate_json')
    def test_empty_library_full_block_in_three_calls(self,writer,tts):
        import json
        from portal.test_fixtures import responses
        from portal.models import ReviewedDrill
        def generate(system,prompt,schema,**kwargs):
            data=json.loads(prompt)
            if schema is drills.Solutions:
                self.assertEqual(set(data[0]),{'slot','russian','question','choices'})
            n=[drills.Drafts,drills.Solutions,drills.Decisions].index(schema)
            batch=[]
            for i in range(5):
                part=responses()[n]
                if n==0:
                    part['stem']+=f' (report {i})'
                    part['passage']=part['facts'][0]['quote_ru']=f'Сообщение {i}. '+part['passage']
                else:
                    part['slot']=i
                batch.append(part)
            return schema.model_validate({'items':batch[::-1] if n else batch})
        writer.side_effect=generate
        drills.reserve(writing=7)
        with patch.dict('os.environ',PORTAL_HF_INFERENCE_TOKEN='fixture'),patch('portal.curated.checked',return_value=False):
            self.start('drill',target='Inference',level='2',size='5',skill='listening',spend='yes',ai='yes')
            self.assertEqual(drills.budget()['ai_left'],0)
            self.assertEqual(ReviewedDrill.objects.filter(user=self.user).count(),5)
            self.assertFalse(list(drills.library(self.other,'Inference','2','listening',set())))
            for i in range(5):
                self.assertEqual(tts.call_count,i+1)
                self.listen()
                self.answer(True)
                self.step('next')
            self.assertEqual(writer.call_count,3)
            self.assertEqual(PassageLog.objects.values('passage').distinct().count(),5)
            self.assertTrue(self.a.finished)

    @override_settings(VOICE_DAILY=3000,AI_DAILY=10,LOCAL=False)
    @patch('portal.drills.ElevenLabs.monologue')
    @patch('portal.drills.InferenceWriter.generate_json')
    def test_partial_batch_preserves_only_approved_unseen_items(self,writer,tts):
        from portal.test_fixtures import responses
        from portal.models import ReviewedDrill
        draft,blind,edit=responses()
        writer.side_effect=[drills.Drafts(items=[draft,draft]),drills.Solutions(items=[dict(blind,slot=0)]),
                            drills.Decisions(items=[dict(edit,slot=0)])]
        with patch.dict('os.environ',PORTAL_HF_INFERENCE_TOKEN='fixture'),patch('portal.curated.checked',return_value=False):
            data=dict(target='Inference',level='2',size='5',skill='listening',spend='yes',ai='yes')
            self.assertContains(self.client.post('/start/drill/',data),'1 unseen')
            self.assertEqual(ReviewedDrill.objects.count(),1)
            self.assertFalse(Activity.objects.exists())
            tts.assert_not_called()
            tts.return_value=b'ID3'+b'0'*16000
            self.start('drill',**dict(data,size='1'))
            self.assertEqual(writer.call_count,3)
            self.assertEqual(tts.call_count,1)

    def test_reading_block_cannot_check_transfer_on_sls(self):
        self.start('drill',target='Main idea',skill='reading',level='2+',size='5')
        for i in range(5):
            self.answer(i%2==0)
            result=self.step('next')
        self.assertContains(result,'No unseen assessment passages')
        self.assertContains(self.client.post('/start/assessment/',dict(after=self.a.pk)),'No unseen recordings')

    def test_status_recommendation_and_repeat_isolation(self):
        for i in range(3):
            a=Activity.objects.create(user=self.user,mode='assessment',language='ru',skill='listening',
                                      label='News Sprint',level='2',finished=True)
            PassageLog.objects.create(activity=a,passage=str(i),family='one' if i<2 else 'two',
                level='2',label='Test',completed=timezone.now(),results=[dict(target=STATUS,correct=False,validation_status='passed')])
            self.assertEqual(bool(overview(self.user)['recommended']),i==2)
        self.assertContains(self.client.get('/start/drill/'),STATUS)
        self.start('drill',target=STATUS,skill='reading',level='2')
        self.answer(True)
        res=self.step('next')
        self.assertContains(res,'Return to assessment')
        self.assertEqual(overview(self.user)['recommended']['total'],2)
        self.assertEqual(overview(self.user)['counts'][2]['correct'],1)

    def test_self_report_ages_out_without_erasing_history(self):
        for i in range(10):
            a = Activity.objects.create(user=self.user,mode='assessment',language='ru',skill='listening',
                                        label='News Sprint',level='2',finished=True)
            PassageLog.objects.create(activity=a,passage=str(i),family=str(i),level='2',label='Test',
                                      completed=timezone.now(),results=[dict(target='Inference',validation_status='passed',correct=i>=2,
                                                                            reason='tense' if i<2 else '')])
            if i==1:
                self.assertEqual(overview(self.user)['recommended']['target'],STATUS)
        summary = overview(self.user)
        self.assertIsNone(summary['recommended'])
        self.assertEqual(summary['signals'][0]['status'],'Strength')
        self.assertEqual(summary['done'],10)
        self.assertEqual(summary['reasons'][0][1],2)

    @override_settings(VOICE_DAILY=800,AI_DAILY=1)
    @patch('portal.drills.capabilities',return_value={'speech_enabled':True,'ai_enabled':True})
    @patch('portal.drills.ElevenLabs')
    @patch('core.generation.HostedProvider')
    def test_ai_and_voice(self,writer,tts,caps):
        tts.return_value.monologue.return_value=b'ID3'+b'0'*512
        with self.assertRaises(drills.Unavailable):
            drills.generate(self.user,STATUS,'2','listening',True,False)
        self.start('drill',target=STATUS,level='2',skill='listening',spend='yes',ai='yes')
        self.listen()
        writer.return_value.generate_json.assert_not_called()
        self.assertEqual(tts.return_value.monologue.call_count,1)
        self.assertTrue(drills.approved(self.a.state['exercise']))

    @override_settings(VOICE_DAILY=3000,AI_DAILY=10)
    def test_budget_rolls_off_each_reservation(self):
        now=timezone.now()
        ProviderUse.objects.create(created=now-timedelta(hours=23),characters=2901,writing=9)
        drills.reserve(characters=99,writing=1)
        self.assertEqual(drills.budget()['speech_left'],0)
        for extra in ({'characters':1},{'writing':1}):
            with self.assertRaises(drills.Unavailable):
                drills.reserve(**extra)
        with patch('portal.drills.timezone.now',return_value=now+timedelta(hours=2)):
            self.assertEqual(drills.budget()['speech_left'],2901)
            self.assertEqual(drills.budget()['ai_left'],9)

    @override_settings(VOICE_DAILY=3000,AI_DAILY=10,LOCAL=False)
    @patch('portal.drills.ElevenLabs.monologue')
    @patch('portal.drills.httpx.post')
    def test_live_writer_contract_and_free_reuse(self,post,tts):
        import json
        from unittest.mock import Mock
        from portal.test_fixtures import responses
        checks=responses()
        draft=checks[0]
        def response(data):
            obj=Mock()
            obj.json.return_value={'choices':[{'message':{'content':json.dumps(data)}}]}
            return obj
        post.side_effect=list(map(response,checks))
        tts.return_value=b'ID3'+b'0'*16000
        def checkpoint():
            self.assertFalse(tts.called)
            if post.call_count<3:
                self.assertEqual(drills.budget()['ai_left'],9-post.call_count)
            else:
                self.assertEqual(drills.budget()['speech_left'],3000-len(draft['passage']))
        with patch.dict('os.environ',PORTAL_HF_INFERENCE_TOKEN='fixture'),override_settings(SAVE_PROVIDER_USE=checkpoint):
            self.assertTrue(drills.capabilities()['ai_enabled'])
            self.start('drill',target=STATUS,skill='listening',ai='on',spend='yes',level='1+')
        saved=SavedDrill.objects.get()
        self.assertEqual(post.call_count,3)
        self.assertNotIn(EMAIL,str(post.call_args.kwargs['json']))
        self.assertNotIn('sound',self.a.state['exercise'])
        self.assertEqual(drills.audio_bytes(saved.exercise),tts.return_value)
        first=self.a.pk
        with override_settings(VOICE_DAILY=0,AI_DAILY=0):
            self.assertContains(self.client.get('/start/drill/'),'Practice again')
            self.start('drill',saved=str(saved.id))
            self.assertNotEqual(self.a.pk,first)
            self.listen()
            self.answer(True)
        self.assertEqual(tts.call_count,1)
        self.assertEqual(post.call_count,3)
        self.assertEqual(ProviderUse.objects.count(),4)
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get('/start/drill/'),'Practice again')
        self.assertEqual(self.client.post('/start/drill/',{'saved':str(saved.id)}).status_code,404)

    @override_settings(VOICE_DAILY=3000,AI_DAILY=10,LOCAL=False)
    @patch('portal.drills.ElevenLabs.monologue')
    @patch('portal.drills.httpx.post')
    def test_wrong_language_does_not_spend_speech(self,post,tts):
        import json
        from portal.test_fixtures import responses
        draft=responses()[0]
        with patch.dict('os.environ',PORTAL_HF_INFERENCE_TOKEN='fixture'),patch('portal.curated.checked',return_value=False):
            for change in (dict(stem='Сколько музеев открыли?'), dict(choices=['1','Два','3','4']),
                           dict(explanation='Открыли лишь два музея.')):
                post.return_value.json.return_value={'choices':[{'message':{'content':json.dumps(draft | change)}}]}
                with self.assertRaisesMessage(drills.Unavailable,'No speech requested'):
                    drills.generate(self.user,STATUS,'1+','listening',True,True)
        tts.assert_not_called()
        self.assertEqual(drills.budget()['speech_left'],3000)
        self.assertEqual(drills.budget()['ai_left'],7)
        self.assertFalse(SavedDrill.objects.exists())

    @override_settings(VOICE_DAILY=3000)
    @patch('portal.drills.ElevenLabs.monologue')
    def test_same_voice_and_script_hit_cache_even_at_limit(self,tts):
        tts.return_value=b'ID3'+b'0'*16000
        def make():
            return drills.generate(self.user,'Scope and qualifiers','1+','listening',False,True)
        first=make()
        drills.reserve(characters=drills.budget()['speech_left'])
        self.assertEqual(first['recording'],make()['recording'])
        with override_settings(VOICE_ID='different'):
            with self.assertRaises(drills.Unavailable):
                make()
        drills.recording_path(first['recording']).write_bytes(b'corrupted')
        with self.assertRaises(drills.Unavailable):
            make()
        self.assertEqual(tts.call_count,1)

    @override_settings(VOICE_DAILY=3000)
    @patch('portal.drills.ElevenLabs.monologue',side_effect=TimeoutError)
    def test_failed_reservation_or_timeout(self,tts):
        def make():
            drills.generate(self.user,'Vocabulary','2','listening',False,True)
        def broken():
            raise IOError
        with override_settings(SAVE_PROVIDER_USE=broken),self.assertRaises(drills.Unavailable):
            make()
        self.assertFalse(tts.called)
        with self.assertRaises(drills.Unavailable):
            make()
        self.assertFalse(SavedDrill.objects.exists())
        self.assertEqual(tts.call_count,1)
        self.assertEqual(ProviderUse.objects.count(),2)

    def test_teacher_preview_and_feedback_are_separate(self):
        with tempfile.TemporaryDirectory() as folder,override_settings(DATA=Path(folder)):
            page=self.client.get('/teacher/')
            catalogue=page.context['catalog']
            if not catalogue:
                self.skipTest('Teacher snapshot unavailable')
            self.assertTrue(all(i.passage.language=='ru' for i in catalogue.values()))
            key=next(iter(catalogue))
            page=self.client.get('/teacher/?item='+key)
            self.assertContains(page,'Editorial feedback')
            response=self.client.post('/teacher/?item='+key,dict(target='passage',category='General feedback',
                verdict='Unsure',comment='Fixture review',nonce=page.context['nonce']),follow=True)
            self.assertContains(response,'Editorial feedback saved')
            self.assertFalse(PassageLog.objects.exists())
