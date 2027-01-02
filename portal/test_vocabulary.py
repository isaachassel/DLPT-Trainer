from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from core.study_scheduler import mastery
from portal import ales, benchmark, listening_stats, progress, vocabulary
from portal.models import Activity, Learner, VocabularyCard, VocabularyObservation, VocabularyReview
from portal.vocabulary_stats import summary


@override_settings(PRIVATE_TRAINING=True)
class VocabularyStudy(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = Learner.objects.create_user(username='ales', email='study@example.org')
        cls.other = Learner.objects.create_user(username='another', email='other@example.org')

    def setUp(self):
        # Tracked dialogue metadata makes the tests independent of private account files.
        directory = settings.ROOT / 'data/study/ales'
        bank = ales.index(directory)
        self.enterContext(patch.object(ales, 'DIRECTORY', directory))
        self.enterContext(patch.object(ales, 'index', return_value=bank))
        self.enterContext(patch.object(ales, 'record', return_value=({}, b'fixture')))
        vocabulary.words.cache_clear()
        self.addCleanup(vocabulary.words.cache_clear)
        self.client.force_login(self.user)

    def begin(self, kind='check', skill='reading', **extra):
        data = dict(kind=kind, skill=skill, length=2)
        data.update(extra)
        url = self.client.post('/ales/start/', data).url
        return Activity.objects.get(pk=url.split('/')[2]), url

    def answer(self, a, path, mixed=False):
        data = dict(action='answer', version=a.version, heard='yes', seconds='20')
        for i, order in enumerate(a.state['orders']):
            data[f'q{i}'] = order.index(0)
        if mixed:
            data.update(q0='unknown', guess1='on', q2=a.state['orders'][2].index(1))
        self.assertEqual(self.client.post(path, data).status_code, 302)
        a.refresh_from_db()
        return data

    def test_resumption_hidden_keys_cross_account_and_retries(self):
        self.assertEqual(Client().get('/ales/').status_code, 302)
        self.assertContains(self.client.get('/'), 'ALES vocabulary')
        self.assertContains(self.client.get('/ales/'), '0 of 474')
        a, path = self.begin()
        q = ales.index()[a.state['queue'][0]][0]['targets'][0]
        self.assertNotContains(self.client.get(path), q['explanation'])
        first = self.answer(a, path, mixed=True)
        self.client.post(path, first)
        self.assertFalse(VocabularyObservation.objects.exists())
        self.assertNotContains(self.client.get('/progress/'), '✕ Vocabulary')
        self.assertEqual(self.begin()[1], path)
        device = Client()
        device.force_login(self.other)
        self.assertEqual(device.get(path).status_code, 404)
        self.assertEqual(device.post(path, first).status_code, 404)
        device.force_login(self.user)
        self.assertContains(device.get(path), 'Passage 2 of 2')
        self.assertEqual(len(set(a.state['queue'])), 2)
        final = self.answer(a, path)
        self.client.post(path, final)
        self.assertTrue(a.finished)
        self.assertEqual(a.classification, 'practice')
        self.assertEqual(VocabularyObservation.objects.count(), sum(len(p.results) for p in a.passages.all()))
        self.assertContains(device.get(path), q['explanation'])
        self.assertEqual(summary(self.user)['due'], 3)
        self.assertEqual(summary(self.other)['studied'], 0)
        review, _ = self.begin('weak', from_check=a.pk)
        self.assertEqual(len(review.state['queue']), 3)
        self.assertEqual(self.client.get('/practice/%s/' % a.pk).url, path)

    def test_listening_isolated_from_all_scored_trends(self):
        before = progress.overview(self.user, trend_filters={})
        measured = benchmark.performance(self.user)
        exposure = listening_stats.exposure(self.user)
        a, path = self.begin(skill='listening')
        row = ales.index()[a.state['queue'][0]][0]
        response = self.client.get(path)
        self.assertContains(response, 'data-plays="2"')
        self.assertContains(response, row['targets'][0]['prompt'])
        self.assertNotContains(response, row['turns'][0]['text'])
        self.client.post(path, dict(version=0, action='answer'))
        self.assertFalse(a.passages.filter(completed__isnull=False).exists())
        self.answer(a, path, True)
        self.answer(a, path)
        self.assertContains(self.client.get(path), row['turns'][0]['text'])
        self.assertEqual(benchmark.performance(self.user), measured)
        self.assertEqual(listening_stats.exposure(self.user), exposure)
        after = progress.overview(self.user, trend_filters={})
        for key in ('trend', 'counts', 'signals', 'recommended', 'reasons'):
            self.assertEqual(before[key], after[key])
        stats = summary(self.user, charts=True)
        self.assertEqual(stats['study_time'], '0m 40s')
        self.assertNotEqual(stats['listening'], '0m 00s')
        self.assertContains(self.client.get('/progress/'), 'Vocabulary mastery')
        self.assertEqual(stats['skills'][0]['studied'], 0)
        self.assertEqual(stats['skills'][1]['weak'], 3)

    def test_rating_persistence_reveal_first_and_independent_schedules(self):
        wid, (_, q) = next(iter(vocabulary.words().items()))
        a, path = self.begin('word', word=wid)
        self.assertContains(self.client.get(path), q['review_text'])
        self.client.post(path, dict(version=0, action='rate', rating='Easy'))
        self.assertFalse(VocabularyCard.objects.exists())
        self.client.post(path, dict(version=0, action='reveal'))
        self.assertContains(self.client.get(path), q['meaning'])
        for _ in range(2):
            self.client.post(path, dict(version=1, action='rate', rating='Again'))
        self.assertEqual(VocabularyReview.objects.count(), 1)
        card = VocabularyCard.objects.get()
        self.assertEqual(mastery(card.schedule), 'Shaky')
        self.assertEqual(card.schedule['interval_seconds'], 600)
        self.assertEqual(summary(self.user)['due'], 0)
        a, path = self.begin('word', skill='listening', word=wid)
        self.assertNotContains(self.client.get(path), q['meaning'])
        self.client.post(path, dict(version=0, action='reveal', heard='yes'))
        self.client.post(path, dict(version=1, action='rate', rating='Good'))
        self.assertEqual(VocabularyCard.objects.count(), 2)
        chart = summary(self.user, charts=True)
        self.assertEqual(chart['retention'], 50)
        self.assertEqual(chart['days'][-1][-1], 2)
        self.assertEqual(chart['studied'], 1)
        card.due = timezone.now() - timedelta(minutes=1)
        card.save()
        self.assertEqual(self.begin('daily')[0].state['queue'], [wid])

    def test_end_early_only_records_submitted_passages(self):
        a, path = self.begin()
        self.client.post(path, dict(version=0, action='answer', q0='invalid'))
        self.assertEqual(a.passages.count(), 1)
        self.answer(a, path)
        self.client.post(path, dict(version=1, action='end'))
        self.assertEqual(VocabularyCard.objects.count(), len(a.passages.order_by('pk').first().results))
        self.assertFalse(a.passages.order_by('pk').last().results)

    def test_spaced_recall_daily_counts_and_separate_listening(self):
        wid = next(iter(vocabulary.words()))
        now = timezone.now()
        for days in [12, 9, 2]:
            with patch('django.utils.timezone.now', return_value=now - timedelta(days=days)):
                _, path = self.begin('word', word=wid)
                self.client.post(path, dict(version=0, action='reveal'))
                self.client.post(path, dict(version=1, action='rate', rating='Easy'))
        chart = summary(self.user, charts=True)
        self.assertEqual(chart['days'][-1][1:3], (1, 0))
        self.assertEqual(chart['days'][-4][1], 0)
        self.assertEqual(chart['retention'], 100)
        self.assertEqual(sum(point[-1] for point in chart['recall']), 3)
        self.assertEqual(chart['due'], 0)
        self.assertContains(self.client.get('/progress/'), 'Recall over 30 days')

    def test_mixed_size_bank_and_empty_exit(self):
        a, path = self.begin()
        self.client.post(path, dict(version=0, action='end'))
        self.assertContains(self.client.get(path), 'progress is unchanged')
        self.assertFalse(VocabularyCard.objects.exists())
        # Force the three-question edge case after a four-question passage.
        pool = ales.index()
        three = next(row for row, _ in pool.values() if len(row['targets']) == 3)
        four = next(row for row, _ in pool.values() if len(row['targets']) == 4 and row['stage'] == 2)
        vocabulary.words()
        with patch.object(ales, 'index', return_value={r['id']:pool[r['id']] for r in (four,three)}):
            a, path = self.begin()
            self.assertContains(self.client.get(path), '<fieldset>', count=4)
            self.answer(a, path)
        self.assertContains(self.client.get(path), '<fieldset>', count=3)
        self.assertNotContains(self.client.get(path), 'name="guess3"')
        self.answer(a, path)
        self.assertEqual(VocabularyObservation.objects.count(), 7)

    def test_real_catalog_filters_and_adaptive_stages(self):
        self.assertEqual(len(vocabulary.words()), 474)
        self.assertEqual(self.client.get('/ales/words/', dict(state='New')).context['page'].paginator.count, 474)
        self.assertContains(self.client.get('/ales/words/', dict(q='ПОХОЛОДАНИЕ')), 'похолодание')
        self.assertContains(self.client.get('/ales/words/?page=2'), 'Page 2')
        for size in [1,16]:
            self.assertEqual(self.client.post('/ales/start/', dict(kind='check',skill='reading',length=size)).url, '/ales/')
        a, path = self.begin(length=15)
        self.answer(a, path)
        self.assertEqual(ales.index()[a.state['queue'][-1]][0]['stage'], 3)
        self.answer(a, path, True)
        self.assertEqual(a.state['stage'], 2)

    @override_settings(PRIVATE_TRAINING=False)
    def test_private_only(self):
        self.assertNotContains(self.client.get('/'), 'ALES vocabulary')
        self.assertEqual(self.client.get('/ales/').status_code, 404)
        self.assertEqual(self.client.post('/ales/start/').status_code, 404)
