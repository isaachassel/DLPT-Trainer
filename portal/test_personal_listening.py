import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase, override_settings

from portal import personal_listening
from portal.models import Activity, Exposure, Learner, PassageLog


class PersonalListening(TestCase):
    def setUp(self):
        self.owner = Learner.objects.create_user(username='listener', email='listener@example.org')
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(override_settings(PRIVATE_TRAINING=True, OWNER=str(self.owner.pk),
                                            RECORDING_DIR=self.directory))
        question = dict(stem='Which?', options=list('ABCD'), key=1, skill='Detail', why='After grading')
        passage = dict(title='After practice', source='https://example.org/', questions=[question]*2)
        interview = dict(passage, audio='data:audio/mpeg;base64,AAAA',
                         questions=[dict(question,clip='data:audio/mpeg;base64,BBBB')]*2)
        data = json.dumps(dict(news=[passage]*5, interviews=[interview]*5)).encode()
        digest = hashlib.sha256(data).hexdigest()
        self.enterContext(patch.object(personal_listening, 'DIGEST', digest))
        self.file = self.directory / f'personal-{digest}.json'
        self.file.write_bytes(data)
        self.client.force_login(self.owner)

    def test_private_only(self):
        self.assertContains(self.client.get('/'), 'My listening')
        with override_settings(OWNER=''):
            self.assertNotContains(self.client.get('/'), 'My listening')
            self.assertEqual(self.client.get('/listening/').status_code, 404)
        with override_settings(OWNER='another'):
            self.assertEqual(self.client.get('/listening/interviews/').status_code, 403)
        self.client.logout()
        for path in ('/listening/', '/listening/interviews/', '/listening/news/'):
            self.assertEqual(self.client.get(path).status_code, 302)

    def test_missing_or_altered_package(self):
        self.file.write_bytes(b'{}')
        self.assertNotContains(self.client.get('/'), 'My listening')
        self.file.unlink()
        self.assertEqual(self.client.get('/listening/').status_code, 404)

    def test_practice_resume_and_review(self):
        for name in ('interviews','news'):
            path = '/listening/'+name+'/'
            page = self.client.get(path)
            self.assertContains(page, 'type="radio"', count=8)
            self.assertNotContains(page, 'After grading')
            self.assertNotContains(page, 'BBBB')
            if name == 'interviews':
                self.assertContains(page, 'AAAA')
                self.assertNotContains(page, 'After practice')
            else:
                self.assertContains(page, 'noopener noreferrer')
            data = dict(token=page.context['token'], index='0', q0='1', q1='3')
            self.client.post(path, data)
            self.assertContains(self.client.get(path), 'Passage 1 of 5')
            data.update(heard='yes')
            for i in range(5):
                data.update(index=str(i))
                self.client.post(path, data)
                self.client.post(path, data)
                if i<4:
                    self.assertContains(self.client.get('/listening/'), f'Resume passage {i+2}')
            review = self.client.get(path)
            self.assertContains(review, '5 of 10 correct')
            self.assertContains(review, 'After grading', count=10)
            if name == 'interviews':
                self.assertContains(review, 'BBBB', count=10)
            self.client.post(path, dict(index=5, token=data['token'], again='1'))
            self.assertContains(self.client.get(path), 'Passage 1 of 5')
            self.client.post(path, dict(data, index='0'))
            self.assertContains(self.client.get(path), 'Passage 1 of 5')
        for model in (Activity, Exposure, PassageLog):
            self.assertFalse(model.objects.exists())
        self.client.logout()
        self.client.force_login(self.owner)
        stats=self.client.get('/progress/').context
        self.assertEqual(stats['exposure']['passages'],10)
        self.assertEqual(stats['exposure']['correct'],10)
        self.assertFalse(stats['measured']['points'])
