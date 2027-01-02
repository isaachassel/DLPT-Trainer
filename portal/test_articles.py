import json
import re
from datetime import timedelta

from django.test import Client, TestCase, override_settings
from django.utils import timezone

from portal import integrity
from portal.models import Article, ArticleConnection, Learner, Exposure, SourceVersion


def sample():
    return dict(title='A new route', attribution='Test publisher, 2026', url='https://example.org/news/1',
        level='2', rights='summary',
        body='В понедельник в городе открылся новый автобусный маршрут. Автобусы ходят каждые двадцать минут. По выходным пассажиры смогут бесплатно доехать до музея.',
        translation='A new bus route opened on Monday. Buses run every twenty minutes. Weekend museum trips will be free.',
        questions=[
            dict(stem='When did the route open?', options=['Friday','Monday','Thursday','Tuesday'],
                 answer='B', evidence='В понедельник в городе открылся новый автобусный маршрут.',
                 explanation='Monday is the day of the opening.'),
            dict(stem='What will change on weekends?', options=['Free rides to the museum','No service','Extra fees','New stops'],
                 answer='A', evidence='По выходным пассажиры смогут бесплатно доехать до музея.',
                 explanation='Museum passengers will travel free of charge.')])


@override_settings(PRIVATE_TRAINING=True, OWNER='')
class Articles(TestCase):
    def setUp(self):
        self.owner = Learner.objects.create_user(username='owner', email='owner@example.org')
        self.client.force_login(self.owner)
        self.writer = Client()

    def request_code(self, writer):
        page = writer.post('/contribute/', {'action':'pair'}, follow=True)
        return re.search(r'([A-F0-9]{5}-[A-F0-9]{5})', page.content.decode())[1]

    def approve(self, code):
        return self.client.post('/articles/', {'action':'approve','code':code.lower()}, follow=True)

    def send(self, data):
        return self.writer.post('/contribute/', {'articles':json.dumps(data, ensure_ascii=False)})

    def test_phone_session(self):
        self.assertContains(self.client.get('/'), 'My articles')
        self.assertContains(self.client.get('/articles/'), 'Copy request')
        self.assertContains(self.send(sample()), 'Request connection')
        code = self.request_code(self.writer)
        self.assertFalse(Article.objects.exists())
        self.assertContains(self.approve(code), 'Connected.')
        self.assertContains(self.approve(code), 'Invalid or expired')
        self.assertContains(self.writer.get('/contribute/'), 'Article JSON')
        self.assertContains(self.send([sample(),sample()]), 'Saved 1 article')
        self.assertContains(self.send(dict(sample(), url='https://example.org/other')), 'Skipped 1 duplicate')
        item = Article.objects.get()
        self.assertFalse(Exposure.objects.exists())
        path = f'/articles/{item.pk}/'
        for url in ('/', '/progress/', '/articles/', path):
            self.assertEqual(self.writer.get(url).status_code,302)
        self.assertNotContains(self.writer.get('/contribute/'), sample()['title'])
        self.assertContains(self.client.get('/'), '1 unread')
        page = self.client.get(path)
        self.assertContains(page, 'type="radio"', count=8)
        for text in ('Monday is the day', 'Weekend museum trips', 'example.org/news'):
            self.assertNotContains(page,text)
        self.assertIn('url:https://example.org/news/1',integrity.seen_tokens(self.owner))
        self.assertContains(self.client.post(path,{'q0':'C'}),'Choose one answer')
        self.assertIsNone(Article.objects.get().completed)
        result = self.client.post(path,{'q0':'C','q1':'A'},follow=True)
        for text in ('1 of 2 correct','Monday is the day','Weekend museum trips','example.org/news'):
            self.assertContains(result,text)
        self.client.post(path,{'q0':'B','q1':'A'})
        self.assertEqual(Article.objects.get().answers,['C','A'])
        self.assertFalse(SourceVersion.objects.exists())
        self.assertContains(self.client.get('/articles/'),'Review answers')
        self.client.post(path,{'action':'archive'})
        self.assertNotContains(self.client.get('/articles/'),sample()['title'])
        self.assertContains(self.client.get('/articles/?show=archived'),sample()['title'])
        self.client.post(path,{'action':'restore'})
        self.assertContains(self.client.get(path),'1 of 2 correct')
        self.client.force_login(Learner.objects.create_user(username='other',email='other@example.org'))
        self.assertEqual(self.client.get(path).status_code,404)
        self.assertEqual(self.client.post(path,{'action':'archive'}).status_code,404)
        self.assertNotContains(self.client.get('/articles/'),sample()['title'])

    def test_access_lifetime_and_rotation(self):
        code = self.request_code(self.writer)
        ArticleConnection.objects.update(expires=timezone.now()-timedelta(seconds=1))
        self.assertContains(self.approve(code),'Invalid or expired')
        self.approve(self.request_code(self.writer))
        with override_settings(OWNER='another-owner'):
            self.assertEqual(self.send(sample()).status_code,404)
        other = Client()
        self.approve(self.request_code(other))
        self.assertContains(self.send(sample()),'Request connection')
        self.assertContains(other.get('/contribute/'),'Article JSON')
        self.client.post('/articles/', {'action':'disconnect'})
        self.assertContains(other.get('/contribute/'),'Request connection')
        self.approve(self.request_code(self.writer))
        ArticleConnection.objects.update(expires=timezone.now()-timedelta(seconds=1))
        self.assertContains(self.send(sample()),'Request connection')
        self.assertFalse(Article.objects.exists())

    def test_validation_and_overlap(self):
        self.approve(self.request_code(self.writer))
        for fields in (dict(url='javascript:alert(1)'),dict(url='https://127.0.0.1/'),
                       dict(url='https://secret@example.org/news'),dict(rights='cc_by'),
                       dict(rights='unknown'),dict(level='9'),dict(activity='simulation'),
                       dict(questions=[]),dict(body='English '*30)):
            self.assertEqual(self.send([sample(),dict(sample(),**fields)]).status_code,400)
        for fields in (dict(evidence='Несуществующая цитата'),dict(options=['a','B','b','c']),
                       dict(answer='E'),dict(evidence=sample()['questions'][1]['evidence'])):
            bad=sample()
            bad['questions'][0].update(fields)
            self.assertEqual(self.send(bad).status_code,400)
        self.assertFalse(Article.objects.exists())
        integrity.snapshot(dict(id='reserved-1',skill='reading',provisional_ilr='2',
                                body=sample()['body']), 'held', 'reserved')
        self.assertContains(self.send(sample()),'overlaps',status_code=400)
        self.assertFalse(Article.objects.exists())

    def test_safe_rendering_and_csrf(self):
        strict=Client(enforce_csrf_checks=True)
        self.assertEqual(strict.post('/contribute/',{'action':'pair'}).status_code,403)
        strict.force_login(self.owner)
        self.assertEqual(strict.post('/articles/',{'action':'approve'}).status_code,403)
        item=dict(sample(), rights='cc_by',license_url='https://creativecommons.org/licenses/by/4.0/',
                  title='<script>alert(1)</script>',url='https://example.org/news/1?utm_source=chat#top')
        self.assertContains(self.client.post('/contribute/',{'articles':json.dumps(item)}),'Saved 1 article')
        self.assertEqual(Article.objects.get().record['url'],sample()['url'])
        self.assertContains(self.client.get('/articles/'),'&lt;script&gt;')
        self.assertNotContains(self.client.get('/articles/'),item['title'])

    @override_settings(PRIVATE_TRAINING=False)
    def test_disabled_outside_private_portal(self):
        self.assertNotContains(self.client.get('/'),'My articles')
        self.assertEqual(self.writer.get('/contribute/').status_code,404)
        self.assertEqual(self.client.get('/articles/').status_code,404)
