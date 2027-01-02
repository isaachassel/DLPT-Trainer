"""A fixed Russian listening form. Only final submission seals a score."""
from collections import Counter
from datetime import datetime, time, timedelta
import json
import math
import random
from zoneinfo import ZoneInfo

from django.db.models import Q
from django.utils import timezone

from core.passage_specs import SPEC_PATH, english_words
from . import integrity, weekly_review
from .models import Activity

ORDER = ['1+', '2', '1+', '2', '2'] * 2
TYPES = ['distributed_factual', 'focused_detail']
CHECKS = ['quiet', 'headphones', 'attention']
# Keep the exact original configuration for saved and in-progress benchmarks.
LEGACY_FORM = dict(version=1, levels=ORDER, types=TYPES, questions=len(ORDER)*len(TYPES),
                   seconds=1200, plays=2, speed=1, separator='beep', clip_seconds=[12, 36])
_limits = json.loads(SPEC_PATH.read_text(encoding='utf8'))['levels']
FORM = dict(version=2, levels=ORDER, types=TYPES, questions=len(ORDER)*len(TYPES),
            review_policy=weekly_review.POLICY,
            seconds=1800, plays=2, speed=1, separator='beep',
            week_zone='America/Los_Angeles', week_start='Sunday',
            minimum_seconds={'1+':35, '2':45}, target_seconds={'1+':40, '2':55},
            max_single_pass_seconds=660, english_estimate_wpm=150,
            english_max_seconds={level:{kind:_limits[level][kind+'_seconds']
                                        for kind in ('monologue','dialogue')}
                                 for level in dict.fromkeys(ORDER)})


def monday(day):
    return day - timedelta(days=day.weekday())


def benchmark_week(now):
    day = now.astimezone(ZoneInfo(FORM['week_zone'])).date()
    return day - timedelta(days=(day.weekday() + 1) % 7)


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
            interrupt(a, 'The benchmark time limit expired.')
            a.version += 1
            a.save()


def limit_seconds(a):
    config = a.state.get('config')
    return config['seconds'] if config in (LEGACY_FORM, FORM) else 0


def remaining(a):
    return (a.created + timedelta(seconds=limit_seconds(a)) - timezone.now()).total_seconds()


def duration(v):
    audio = v.record.get('audio', {})
    return audio.get('container_duration_seconds') or audio.get('duration_seconds')


def fits_format(v):
    r = v.record
    if (v.level not in FORM['minimum_seconds'] or
            [q.get('question_type') for q in r['questions']] != TYPES):
        return False
    # Only an explicitly identified dialogue gets the higher limit. An excerpt
    # from an interview can still contain just a single speaker.
    kind = 'dialogue' if r.get('listening_format') == 'dialogue' else 'monologue'
    maximum = FORM['english_max_seconds'][v.level][kind]
    english = r.get('english_rendition_seconds')
    if english is None:
        translation = r.get('english_translation')
        if not isinstance(translation, str):
            return False
        english = english_words(translation) * 60 / FORM['english_estimate_wpm']
    seconds = duration(v)
    # The Russian playback window is a separate local scheduling rule.
    return (type(english) in (int, float) and 0 < english <= maximum and
            type(seconds) in (int, float) and FORM['minimum_seconds'][v.level] <= seconds <= maximum)


def select_form(pool):
    """Prefer target lengths while leaving at least eight minutes for answers."""
    bands = {level:[v for v in pool if v.level == level] for level in set(ORDER)}
    for candidates in bands.values():
        random.SystemRandom().shuffle(candidates)
        candidates.sort(key=duration)
    selected = []
    budget = FORM['max_single_pass_seconds']
    for index, level in enumerate(ORDER):
        # Reserve enough time for the shortest possible remaining combination.
        needed = Counter(ORDER[index+1:])
        candidates = bands[level]
        if len(candidates) <= needed[level]:
            return []
        # Reserve the shortest remaining clips, excluding the candidate itself.
        # If the cheapest complete form fits, any of its same-level clips can go first.
        reserve = sum(duration(v) for band,n in needed.items() for v in bands[band][:n])
        limit = budget - reserve
        shortest_extra = duration(candidates[needed[level]])
        if shortest_extra > limit and not math.isclose(shortest_extra, limit):
            return []
        choices = [v for v in candidates if duration(v) <= limit or math.isclose(duration(v), limit)]
        best = min(choices, key=lambda v:abs(duration(v) - FORM['target_seconds'][level]))
        selected.append(best)
        candidates.remove(best)
        budget -= duration(best)
    return selected


def availability(user, fresh):
    week = benchmark_week(timezone.now())
    attempts = Activity.objects.filter(user=user, classification='benchmark')
    pending = attempts.filter(submitted=None, finished=False).first()
    # A saved Monday-UTC rehearsal keeps its original key. Its slot lasts only
    # through the Saturday of the Pacific week in which it started.
    boundary = datetime.combine(week, time.min, tzinfo=ZoneInfo(FORM['week_zone']))
    done = attempts.filter(Q(benchmark_week=week) | Q(state__config__version=1, created__gte=boundary),
                           submitted__isnull=False).exists()
    pool = weekly_review.approved([v for v in fresh if fits_format(v)])
    counts = Counter(v.level for v in pool)
    missing = Counter(ORDER) - counts
    items = select_form(pool) if not missing else []
    return dict(pool=pool, items=items, missing=dict(missing), pending=pending, done=done,
                ready=bool(items) and not (pending or done), week=week, next_week=week+timedelta(days=7))


def start(user, data):
    from . import practice
    if any(data.get(name) != 'yes' for name in CHECKS):
        raise practice.Invalid('Confirm quiet surroundings, headphones and full attention before starting.')
    fresh = practice.ready_pool(user, integrity.available(user, 'assessment'))
    plan = availability(user, fresh)
    if not plan['ready']:
        raise practice.Invalid('A new benchmark is unavailable. Check this week’s status and fresh supply.')
    items = plan['items']
    a = Activity.objects.create(user=user, mode='assessment', classification='benchmark',
        benchmark_week=plan['week'], skill='listening', language='ru', level='Mix',
        label='Weekly benchmark', state=dict(source='listening', index=0, repeat=False, focus='',
            queue=[v.content for v in items], versions={v.content:v.pk for v in items},
            config=FORM, confirmed=CHECKS))
    practice.prepare(a)
    return a


def score(a, logs, decisions):
    """Reject a shortened, assisted or later invalidated form as a whole."""
    if (a.state.get('config') not in (LEGACY_FORM, FORM) or a.state.get('confirmed') != CHECKS or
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
    if not result or not a.created <= now <= a.created + timedelta(seconds=limit_seconds(a)):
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
                not 0 <= (a.submitted-a.created).total_seconds() <= limit_seconds(a)):
            excluded += 1
            continue
        points.append(dict(id=a.pk, date=a.submitted, form=a.state['config']['version'], **result))
    series = [p for p in points if p['form'] == FORM['version']]
    for i, point in enumerate(series):
        point.update(x=round(100*i/(len(series)-1), 2) if len(series)>1 else 50,
                     y=100-point['percent'])
    change = series[-1]['percent']-series[-2]['percent'] if len(series)>1 else None
    return dict(points=points, series=series, excluded=excluded, change=change,
                changed_form=len(series)==1 and len(points)>1,
                path=' '.join(f"{p['x']},{p['y']}" for p in series))
