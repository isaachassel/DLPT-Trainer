"""Practice exposure. No route from supplemental results into benchmark scoring."""
from collections import Counter
from datetime import timedelta
from math import isfinite

from django.db.models import Q
from django.utils import timezone

from . import integrity
from .benchmark import monday
from .models import InboxEntry, PassageLog, PersonalAttempt

CONTEXTS = ('Quiet room', 'Treadmill', 'Passenger in a car', 'Walking', 'Other')


def context(data):
    value = data.get('context', '')
    return value if value in CONTEXTS else ''


def duration(data):
    # Publisher playback is self-reported. Never infer it from time on a page.
    try:
        value = float(data.get('seconds') or 0)
    except (TypeError, ValueError):
        return None
    return value if isfinite(value) and 0 < value <= 14400 else None


def elapsed(seconds):
    minutes, seconds = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return (f'{hours}h ' if hours else '') + f'{minutes}m {seconds:02d}s'


def activity_rows(user):
    decisions = integrity.rulings()
    logs = PassageLog.objects.filter(activity__user=user, activity__classification='practice',
        activity__mode__in=['assessment','drill'], activity__language='ru',
        activity__skill='listening', completed__isnull=False).filter(
            Q(activity__finished=True) | Q(activity__state__phase='review')).select_related('activity')
    for row in logs:
        scores = integrity.valid_results(row, decisions)
        yield (row.completed, row.level, row.topic or row.activity.label, row.activity.context,
               row.listening_seconds, sum(s['correct'] for s in scores), len(scores))
    for row in InboxEntry.objects.filter(user=user, completed__isnull=False, track__in=['news','radio','daily']):
        r = row.record
        pairs = list(zip(r['questions'], row.answers))
        seconds = row.listening_seconds
        if not seconds and r.get('end_seconds'):
            seconds = 2 * (r['end_seconds'] - r.get('start_seconds', 0))
        yield (row.completed, r.get('level'), r['source']['title'], row.context,
               seconds, sum(q['answer'] == ans for q, ans in pairs), len(pairs))
    yield from PersonalAttempt.objects.filter(user=user).values_list(
        'completed','level','topic','context','listening_seconds','correct','total')


def exposure(user):
    week = monday(timezone.now().date())
    weeks = {week-timedelta(weeks=i):Counter() for i in reversed(range(6))}
    totals = Counter()
    by_level = {}
    recent = []
    for when, level, topic, tag, seconds, right, count in activity_rows(user):
        band = level or 'Unrated'
        values = Counter(passages=1, seconds=seconds or 0, correct=right, total=count,
                         unknown=int(not seconds))
        totals.update(values)
        by_level.setdefault(band, Counter()).update(values)
        start = monday(when.date())
        if start in weeks:
            weeks[start].update(values)
        recent.append(dict(date=when, topic=topic, context=tag, level=band,
                           duration=elapsed(seconds) if seconds else '', correct=right, total=count))
    def summary(c):
        return dict(passages=c['passages'], seconds=c['seconds'], duration=elapsed(c['seconds']),
                    correct=c['correct'], total=c['total'], unknown=c['unknown'],
                    percent=round(100*c['correct']/c['total']) if c['total'] else None)
    peak = max(1, *(c['passages'] for c in weeks.values()))
    return dict(**summary(totals), levels={k:summary(v) for k,v in sorted(by_level.items())},
                weeks=[dict(start=k, width=round(100*v['passages']/peak), **summary(v)) for k,v in weeks.items()],
                recent=sorted(recent, key=lambda x:x['date'], reverse=True)[:10])
