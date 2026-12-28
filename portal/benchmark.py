"""A fixed Russian listening form. Only final submission seals a score."""
from collections import Counter
from datetime import timedelta
import random

from django.utils import timezone

from . import integrity
from .models import Activity

ORDER = ['1+', '2', '1+', '2', '2'] * 2
TYPES = ['distributed_factual', 'focused_detail']
CHECKS = ['quiet', 'headphones', 'attention']
FORM = dict(version=1, levels=ORDER, types=TYPES, questions=len(ORDER)*len(TYPES),
            seconds=1200, plays=2, speed=1, separator='beep', clip_seconds=[12, 36])


def monday(day):
    return day - timedelta(days=day.weekday())


def active(a):
    return a.classification == 'benchmark' and not a.submitted and not a.finished


def interrupt(a, reason):
    a.classification = 'interrupted'
    a.finished = True
    a.state.update(phase='closed', stop=reason)


def expire_pending(user):
    # A tab closed without a final request must eventually release its unseen queue.
    for a in Activity.objects.select_for_update().filter(user=user, classification='benchmark',
                                                         finished=False, submitted=None):
        if remaining(a) <= 0:
            interrupt(a, 'The 20-minute time limit expired.')
            a.version += 1
            a.save()


def remaining(a):
    return (a.created + timedelta(seconds=FORM['seconds']) - timezone.now()).total_seconds()


def eligible(v):
    audio = v.record.get('audio', {})
    duration = float(audio.get('container_duration_seconds') or audio.get('duration_seconds') or 0)
    low, high = FORM['clip_seconds']
    return (low <= duration <= high and
            [q.get('question_type') for q in v.record['questions']] == TYPES)


def availability(user, fresh):
    week = monday(timezone.now().date())
    attempts = Activity.objects.filter(user=user, classification='benchmark')
    pending = attempts.filter(submitted=None, finished=False).first()
    done = attempts.filter(benchmark_week=week, submitted__isnull=False).exists()
    pool = [v for v in fresh if eligible(v)]
    counts = Counter(v.level for v in pool)
    missing = Counter(ORDER) - counts
    return dict(pool=pool, missing=dict(missing), pending=pending, done=done,
                ready=not (missing or pending or done), week=week)


def start(user, data):
    from . import practice
    if any(data.get(name) != 'yes' for name in CHECKS):
        raise practice.Invalid('Confirm quiet surroundings, headphones and full attention before starting.')
    fresh = practice.daily_candidates(practice.filtered(user, {'source':'listening'}))
    plan = availability(user, fresh)
    if not plan['ready']:
        raise practice.Invalid('A new benchmark is unavailable. Check this week’s status and fresh supply.')
    pool = plan['pool']
    random.SystemRandom().shuffle(pool)
    bands = {level:[v for v in pool if v.level == level] for level in set(ORDER)}
    items = [bands[level].pop() for level in ORDER]
    a = Activity.objects.create(user=user, mode='assessment', classification='benchmark',
        benchmark_week=plan['week'], skill='listening', language='ru', level='Mix',
        label='Weekly benchmark', state=dict(source='listening', index=0, repeat=False, focus='',
            queue=[v.content for v in items], versions={v.content:v.pk for v in items},
            config=FORM, confirmed=CHECKS))
    practice.prepare(a)
    return a


def score(a, logs, decisions):
    """Reject a shortened, assisted or later invalidated form as a whole."""
    if (a.state.get('config') != FORM or a.state.get('confirmed') != CHECKS or
            a.state.get('repeat') or [log.level for log in logs] != ORDER or
            [log.passage for log in logs] != a.state.get('queue') or
            len({log.family for log in logs}) != len(ORDER)):
        return None
    levels = {level:dict(correct=0, total=0) for level in dict.fromkeys(ORDER)}
    for log in logs:
        results = integrity.valid_results(log, decisions, trusted=True)
        if (not log.completed or not log.listening_seconds or any(s.get('assisted') for s in results)
                or [s.get('question_type') for s in results] != TYPES):
            return None
        levels[log.level]['total'] += len(results)
        levels[log.level]['correct'] += sum(s['correct'] for s in results)
    for band in levels.values():
        band['percent'] = round(100 * band['correct'] / band['total'])
    correct = sum(band['correct'] for band in levels.values())
    return dict(correct=correct, total=FORM['questions'], percent=round(100*correct/FORM['questions']),
                levels=levels)


def seal(a):
    logs = list(a.passages.order_by('pk'))
    result = score(a, logs, integrity.rulings())
    now = timezone.now()
    if not result or not a.created <= now <= a.created + timedelta(seconds=FORM['seconds']):
        interrupt(a, 'The full benchmark could not be verified.')
        return
    a.submitted = now
    a.state['score'] = result


def performance(user):
    """Query only sealed benchmarks, independent of practice, review notes and filters."""
    rows = Activity.objects.filter(user=user, language='ru', mode='assessment', skill='listening',
        classification='benchmark', benchmark_week__isnull=False,
        submitted__isnull=False).prefetch_related('passages').order_by('submitted')
    decisions = integrity.rulings()
    points = []
    excluded = 0
    for a in rows:
        result = score(a, sorted(a.passages.all(), key=lambda p:p.pk), decisions)
        if (not result or result != a.state.get('score') or
                not 0 <= (a.submitted-a.created).total_seconds() <= FORM['seconds']):
            excluded += 1
            continue
        points.append(dict(id=a.pk, date=a.submitted, **result))
    for i, point in enumerate(points):
        point.update(x=round(100*i/(len(points)-1), 2) if len(points)>1 else 50,
                     y=100-point['percent'])
    change = points[-1]['percent']-points[-2]['percent'] if len(points)>1 else None
    return dict(points=points, excluded=excluded, change=change,
                path=' '.join(f"{p['x']},{p['y']}" for p in points))
