from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from portal import integrity
from portal.models import Activity, Learner, PassageLog, Ruling


class SkillTrends(TestCase):
    def setUp(self):
        self.user = Learner.objects.create_user(username='test', email='test@example.org')
        self.client.force_login(self.user)
        self.start = timezone.now() - timedelta(days=20)
        self.serial = 0

    def session(self, results, *, mode='assessment', skill='listening', **options):
        activity = Activity.objects.create(user=options.pop('user', self.user), mode=mode, skill=skill,
            language='ru', level='Mix', finished=options.pop('finished', True),
            label=options.pop('label', 'Independent'), state=options.pop('state', {}))
        rows = []
        for correct in results:
            self.serial += 1
            score = dict(target='Inference', correct=correct, question='q',
                         validation_status=integrity.PASSED, **options)
            rows.append(PassageLog.objects.create(activity=activity, passage=str(self.serial),
                family=str(self.serial), level='2', label='Test',
                completed=self.start+timedelta(minutes=self.serial), results=[score]))
        return rows

    def dashboard(self, **filters):
        response = self.client.get('/progress/', filters)
        self.assertEqual(response.status_code, 200)
        return response.context['trend']

    def test_empty_and_one_session(self):
        self.assertContains(self.client.get('/progress/'), 'No independent scores yet')
        self.session([True, False])
        page = self.client.get('/progress/')
        self.assertContains(page, 'class="trend-dot"', count=1)
        self.assertContains(page, 'id="trend-score">50%')
        chart = page.context['trend']['chart']
        self.assertIsNone(chart['previous'])
        self.assertIsNone(chart['change'])

    def test_comparisons_use_distinct_sessions_even_on_one_day(self):
        for n in (1, 2, 3, 4, 5):
            self.session([True]*n + [False]*(5-n))
        trend = self.dashboard()
        chart = trend['chart']
        self.assertEqual([p['percent'] for p in chart['points']], [20,40,60,80,100])
        self.assertEqual(chart['previous']['percent'], 50)
        self.assertEqual(chart['recent']['percent'], 90)
        self.assertEqual(chart['change'], 40)
        self.assertEqual(chart['recent']['sources'], 10)
        self.assertEqual(trend['skills'][0]['change'], 40)
        self.assertContains(self.client.get('/progress/', {'page':2}), '↑ +40 pts')

    def test_primary_focus_and_equal_passage_weight(self):
        rows = self.session([False, True, True], primary_focus='Numbers and dates')
        rows[0].results.append(dict(rows[0].results[0], question='q2', correct=True))
        rows[0].save()
        self.session([False]*3, primary_focus='Numbers and dates')
        trend = self.dashboard(focus='Numbers and dates')
        self.assertEqual([s['name'] for s in trend['skills']], ['Numbers and dates'])
        self.assertEqual(trend['chart']['change'], -83)
        self.assertEqual(trend['chart']['previous']['sources'], 3)

    def test_trusted_history_is_private_and_first_attempt_only(self):
        other = Learner.objects.create_user(username='other', email='other@example.org')
        self.session([False], user=other)
        self.session([False], mode='drill')
        self.session([False], finished=False)
        self.session([False], assisted=True)
        self.session([False], state={'repeat':True})
        self.session([False], label='ALES vocabulary')
        first, guessed, repeated, legacy, retired, unfinished = self.session([True]+[False]*5)
        guessed.results[0]['reason'] = 'guess'
        repeated.family = first.family
        legacy.results[0].pop('validation_status')
        unfinished.completed = None
        for row in (guessed, repeated, legacy, unfinished):
            row.save()
        Ruling.objects.create(version=integrity.version_for(retired), question='q',
                              status='RETIRED', reviewer=other, note='Excluded')
        chart = self.dashboard()['chart']
        self.assertEqual(chart['total'], 1)
        self.assertEqual(chart['recent']['percent'], 100)
        self.assertEqual(self.client.get('/progress/').context['counts'][2]['total'], 1)

    def test_filters_sparse_data_and_history_links(self):
        self.session([False]*4, mode='simulation')
        self.session([True]*5, skill='reading')
        for _ in range(14):
            low, high = self.session([True, False])
            low.level = '1+'
            low.save()
        self.assertEqual(self.dashboard(track='simulation-listening')['chart']['recent']['percent'], 0)
        self.assertEqual(self.dashboard(track='assessment-reading')['chart']['total'], 5)
        recent = self.dashboard(level='1+')['chart']
        self.assertEqual(len(recent['points']),12)
        self.assertEqual(recent['change'],0)
        self.assertContains(self.client.get('/progress/', {'level':'1+'}), 'level=1%2B&amp;page=2#history')
        self.session([False], primary_focus='Vocabulary')
        self.session([True], primary_focus='Vocabulary')
        self.assertIsNone(self.dashboard(focus='Vocabulary')['chart']['change'])
        self.assertFalse(self.dashboard(track='simulation-reading')['chart'])
        filtered = self.dashboard(level='1+', focus='Vocabulary')
        self.assertEqual(filtered['focus'], 'Vocabulary')
        self.assertIsNone(filtered['chart'])

    def test_points_open_the_correct_report(self):
        rows = self.session([True, False, False])
        self.session([True, True, True])
        page = self.client.get('/progress/')
        link = f'/practice/{rows[0].activity_id}/'
        self.assertContains(page, f'data-report="{link}"')
        self.assertContains(self.client.get(link), '1 of 3 answers correct')
