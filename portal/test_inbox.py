from hashlib import sha1
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import Client, TestCase, override_settings
import httpx

from portal import inbox, integrity, practice
from portal.models import InboxEntry, Learner, Exposure, ProviderUse, SourceVersion
from portal.test_fixtures import news_set


def sample(track='news'):
    url = {'news': 'https://example.org/museum', 'radio': 'https://russianradioshow.com/episode/201',
           'daily': 'https://russian.dailylearnernews.com/russian/test/',
           'assessment': 'https://example.org/original/broadcast'}[track]
    data = dict(schema=inbox.SCHEMAS[track], date='2026-12-27', level='2', family='museum-' + track,
                source=dict(publisher='Test source', title='Title withheld', url=url, published='2026-12-22'))
    if track == 'assessment':
        return data
    data.update(questions=[
        dict(stem='When did the museum reopen?', choices=['Friday', 'Monday', 'Sunday', 'Tuesday'],
             answer=1, evidence='В понедельник', why='The museum reopened on Monday.'),
        dict(stem='Who can visit for free?', choices=['Students', 'Teachers', 'All visitors', 'Children'],
             answer=3, evidence='Для детей', why='The new policy applies to children.')])
    if track == 'news':
        data.update(script='В понедельник музей снова открылся после ремонта. На первом этаже теперь работает кафе. Для детей вход в музей бесплатный.')
    if track == 'radio':
        data.update(start_seconds=35, end_seconds=75)
    return data


def blob(raw):
    return sha1(b'blob %d\0' % len(raw) + raw, usedforsecurity=False).hexdigest()


@override_settings(PRIVATE_TRAINING=True, VOICE_DAILY=1000, VOICE_SPRINT_UNTIL=0)
class PhoneInbox(TestCase):
    def setUp(self):
        self.owner = Learner.objects.create_user(username='test', email='test@example.org')
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(override_settings(OWNER=str(self.owner.pk), RECORDING_DIR=self.folder))
        self.enterContext(patch.dict(os.environ, PORTAL_INBOX_TOKEN='fixture', ELEVENLABS_API_KEY='dummy'))
        self.client.force_login(self.owner)
        self.url = '/listening/inbox/refresh/'

    def receive(self, track='news', payload=None):
        raw = json.dumps(payload or sample(track)).encode()
        return inbox.receive(self.owner, track+'/unit.json', blob(raw), raw)

    def mock_github(self, handler):
        client = httpx.Client
        self.enterContext(patch('portal.inbox.httpx.Client',
            side_effect=lambda **kw: client(transport=httpx.MockTransport(handler), **kw)))

    def test_repo_pull_and_idempotence(self):
        objects = {}
        tree = []
        for track in ('radio', 'news', 'daily', 'assessment'):
            raw = json.dumps(sample(track), ensure_ascii=False).encode()
            objects[blob(raw)] = raw
            tree.append(dict(path=track+'/test.json', type='blob', mode='100644', size=len(raw), sha=blob(raw),
                             url='https://example.org/ignored'))
        tree.extend([dict(tree[0],path='radio/other.json',mode='120000',sha='9'*40),
                     dict(tree[0],path='news/../test.json',sha='8'*40),
                     dict(tree[0],path='deploy.sh',sha='7'*40)])
        calls = []
        def github(request):
            self.assertTrue(str(request.url).startswith(inbox.API))
            self.assertEqual(request.method,'GET')
            self.assertEqual(request.headers['authorization'],'Bearer fixture')
            calls.append(request.url.path)
            if str(request.url) == inbox.API+'trees/main?recursive=1':
                return httpx.Response(200, json=dict(tree=tree, truncated=False))
            self.assertIn('raw', request.headers['accept'])
            return httpx.Response(200, content=objects[request.url.path.split('/')[-1]])
        self.mock_github(github)
        self.assertContains(self.client.get('/'), 'Check inbox')
        self.assertEqual(self.client.get(self.url).status_code,405)
        result = self.client.post(self.url, {'auto':1}).json()
        self.assertTrue(result['changed'])
        self.assertIn('New exercises · 3',result['message'])
        self.assertEqual(len(calls),5)
        self.client.post(self.url, {'auto':1})
        self.assertEqual(len(calls),5)
        self.assertFalse(self.client.post(self.url).json()['changed'])
        self.assertEqual(len(calls),6)
        page = self.client.get('/listening/')
        self.assertContains(page,'3 new exercises')
        self.assertContains(page,'up to 4 Russian Radio Show')
        self.assertContains(page,'1 assessment source')
        self.assertNotContains(page,'Title withheld')
        self.assertNotContains(page,'fixture')
        self.assertFalse(SourceVersion.objects.exists() or Exposure.objects.exists() or ProviderUse.objects.exists())
        lead = InboxEntry.objects.get(track='assessment')
        self.assertEqual(self.client.get(f'/listening/inbox/{lead.pk}/').status_code,404)

    def test_no_credentials_forwarding_or_partial_tree(self):
        def github(request):
            self.assertEqual(request.url.host,'api.github.com')
            return httpx.Response(302, headers={'Location':'https://example.org/private'})
        self.mock_github(github)
        self.assertEqual(self.client.post(self.url).status_code,503)
        for payload in (dict(tree=[],truncated=True),dict(tree=[dict(path='news/unit.json',
            mode='100644',type='blob',size=4,sha='f'*40)],truncated=False)):
            with patch('portal.inbox.fetch',side_effect=[json.dumps(payload).encode(),b'fake']):
                with self.assertRaises(ValueError):
                    inbox.sync(self.owner)
        self.assertFalse(InboxEntry.objects.exists())

    def test_reject_bad_inputs_and_prevent_replacement(self):
        bad = sample()
        bad['questions'][0]['answer'] = True
        bad_evidence = sample()
        bad_evidence['questions'][0]['evidence'] = 'Нет такого слова'
        for data in (bad,bad_evidence,dict(sample(), approved=True),dict(sample(), family='ru-sls-example')):
            self.assertEqual(self.receive(payload=data),'invalid')
        radio = sample('radio')
        radio['source']['url'] = 'https://russianradioshow.com.example.org/123'
        self.assertEqual(self.receive('radio',radio),'invalid')
        self.assertEqual(self.receive(),'added')
        self.assertEqual(self.receive(),'known')
        self.assertEqual(self.receive(payload=dict(sample(),family='edited-version')),'duplicate')
        self.assertEqual(inbox.entries(self.owner).count(),1)
        self.assertEqual(inbox.entries(self.owner).get().record['family'],'museum-news')

    def test_linked_exercise_across_devices(self):
        self.receive('radio')
        item=InboxEntry.objects.get()
        path=f'/listening/inbox/{item.pk}/'
        page=self.client.get(path)
        self.assertContains(page,'35–75')
        self.assertContains(page,'type="radio"',count=8)
        self.assertNotContains(page,'The museum reopened on Monday.')
        self.assertTrue(Exposure.objects.filter(family='museum-radio').exists())
        self.client.post(path,dict(q0='1',q1='3'))
        self.assertIsNone(InboxEntry.objects.get().completed)
        self.client.post(path,dict(q0='1',q1='3',heard='on',context='Walking'))
        phone=Client()
        phone.force_login(self.owner)
        phone.post(path,dict(q0='2',q1='0',heard='on'))
        with patch.dict(os.environ, PORTAL_INBOX_TOKEN=''):
            self.assertContains(phone.get(path),'2 of 2 correct')
            self.assertContains(phone.get(path),'The museum reopened on Monday.')
            self.assertContains(phone.get('/listening/'),'0 new exercises')
            progress = phone.get('/progress/').context
            self.assertFalse(progress['measured']['points'])
            self.assertEqual(progress['exposure']['seconds'],80)
            self.assertEqual(progress['exposure']['correct'],2)
            self.assertEqual(progress['exposure']['recent'][0]['context'],'Walking')
            self.assertEqual(phone.post(self.url).status_code,404)
        with override_settings(OWNER=''):
            self.assertEqual(phone.get(path).status_code,404)
            self.assertEqual(phone.post(self.url).status_code,404)
        self.assertEqual(Client().post(self.url).status_code,302)
        self.assertFalse(ProviderUse.objects.exists())

    @patch('portal.drills.ElevenLabs.monologue', return_value=b'ID3local-test')
    def test_voice_requires_explicit_action_and_caches(self, voice):
        self.receive()
        entry=InboxEntry.objects.get()
        path=f'/listening/inbox/{entry.pk}/'
        page=self.client.get(path)
        self.assertContains(page,'Create recording')
        self.assertNotContains(page,'В понедельник')
        self.client.post(path, dict(q0='1',q1='3',heard='yes'))
        self.assertIsNone(InboxEntry.objects.get().completed)
        with override_settings(VOICE_DAILY=1):
            self.client.post(path,dict(voice='yes'))
        voice.assert_not_called()
        self.client.post(path,dict(voice='yes'))
        self.client.post(path,dict(voice='yes'))
        voice.assert_called_once()
        self.assertEqual(voice.call_args.args[0],entry.record['script'])
        self.assertEqual(ProviderUse.objects.get().characters,len(entry.record['script']))
        page=self.client.get(path)
        self.assertContains(page,'data-plays="2"')
        self.assertContains(page,'type="radio"',count=8)
        self.assertNotContains(page,'Title withheld')
        self.client.post(path,dict(q0='1',q1='0',heard='yes',seconds='52.5'))
        stats=self.client.get('/progress/').context['exposure']
        self.assertEqual((stats['seconds'],stats['correct'],stats['total']),(52.5,1,2))
        self.assertContains(self.client.get(path),'1 of 2 correct')
        self.assertContains(self.client.get(path),'Title withheld')
        self.assertContains(self.client.get(path),'В понедельник')
        self.assertFalse(SourceVersion.objects.exists())

    def test_fresh_inventory_and_reservations(self):
        news_set()
        self.assertEqual(self.receive('assessment'),'pending')
        self.assertEqual(self.receive('daily'),'added')
        self.assertEqual(self.receive('assessment',dict(sample('assessment'),family='synthetic-1')),'duplicate')
        pool = integrity.available(self.owner,'assessment')
        self.assertEqual(practice.daily_summary(self.owner,pool)['fresh'],10)
        self.assertFalse(Exposure.objects.exists())
        setup = self.client.get('/start/assessment/')
        self.assertContains(setup,'10 fresh passages')
        self.assertContains(setup,'I need 20 more fresh independent recordings')
        news_set(prefix='extra-',controlled=True,reviewed=False)
        setup = self.client.get('/start/assessment/')
        self.assertEqual(setup.context['daily']['shortage'],0)
        self.assertContains(setup,'Weekly review needs 4 at level 1+ and 6 at level 2')
        self.assertFalse(Exposure.objects.exists())
