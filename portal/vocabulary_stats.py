"""Vocabulary analytics use only the signed-in learner's supplemental history."""
from collections import Counter
from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from core.study_scheduler import mastery
from .listening_stats import elapsed
from .models import Activity, PassageLog, VocabularyCard, VocabularyObservation, VocabularyReview
from .vocabulary import SKILLS, STATES, available, words


def summary(user, *, charts=False):
    if not available():
        return None
    now = timezone.now()
    today = now.date()
    cards = list(VocabularyCard.objects.filter(user=user))
    total = len(words())
    stats = dict(total=total, studied=len({c.word for c in cards}),
                 due=sum(c.due <= now for c in cards), skills=[])
    for skill in SKILLS:
        pool = [c for c in cards if c.skill == skill]
        counts = Counter(mastery(c.schedule) for c in pool)
        counts['New'] = total - len(pool)
        stats['skills'].append(dict(name=skill, studied=len(pool), weak=counts['Shaky'],
            due=sum(c.due <= now for c in pool), states=[(k, counts[k]) for k in STATES]))
    if not charts:
        return stats

    sessions = Activity.objects.filter(user=user, mode='ales')
    seconds = sum(s.get('seconds', 0) for s in sessions.values_list('state', flat=True))
    audio = PassageLog.objects.filter(activity__user=user, activity__mode='ales',
        activity__skill='listening').aggregate(n=Sum('listening_seconds'))['n'] or 0
    reviews = VocabularyReview.objects.filter(card__user=user)
    audio += reviews.aggregate(n=Sum('listening_seconds'))['n'] or 0
    events, misses, activity, forecast = [], Counter(), Counter(), Counter()
    recognition = {}
    for c in cards:
        forecast[max(today, c.due.date())] += 1
    periods = [Counter() for _ in range(6)]
    for stamp, pk, state, rating in reviews.values_list('reviewed','card_id','mastery','rating'):
        events.append((stamp, pk, state))
        activity[stamp.date()] += 1
        age = (today - stamp.date()).days
        if 0 <= age < 30:
            periods[age // 5].update(total=1, retained=int(rating in ('Good','Easy')))
    for stamp, pk, state, correct, guessed, word, skill in VocabularyObservation.objects.filter(
            card__user=user).order_by('answered','pk').values_list('answered','card_id','mastery','correct','guessed',
                                         'card__word','card__skill'):
        events.append((stamp, pk, state))
        recognition[skill, word] = correct and not guessed
        if not correct or guessed:
            misses[word, skill] += 1

    for skill in stats['skills']:
        outcomes = [result for (name, _), result in recognition.items() if name == skill['name']]
        skill.update(recognized=sum(outcomes), assessed=len(outcomes))
    # Reconstruct end-of-day counts, including cards introduced before the plot.
    events.sort(reverse=True)
    latest = {}
    days = []
    by_skill = {c.pk: c.skill for c in cards}
    for i in range(-13, 1):
        day = today + timedelta(days=i)
        while events and events[-1][0].date() <= day:
            _, pk, state = events.pop()
            latest[pk] = state
        known = Counter(by_skill[pk] for pk, state in latest.items() if state == 'Well known')
        days.append((day, known['reading'], known['listening'], activity[day]))
    next_week = [(today + timedelta(days=i), forecast[today + timedelta(days=i)]) for i in range(7)]
    retained = sum(p['retained'] for p in periods)
    count = sum(p['total'] for p in periods)
    recall = [(today - timedelta(days=i*5 + 4), today - timedelta(days=i*5),
               round(100*p['retained']/p['total']) if p['total'] else None, p['total'])
              for i, p in reversed(list(enumerate(periods)))]
    stats.update(days=days, forecast=next_week, study_time=elapsed(seconds), listening=elapsed(audio),
        reviews=count, retained=retained, recall=recall,
        retention=round(100 * retained / count) if count else None,
        peak=max(1, *(max(r,l) for _,r,l,_ in days)), daily_peak=max(1, *(d[-1] for d in days)),
        due_peak=max(1, *(n for _, n in next_week)),
        missed=[(words()[wid][1]['target'], skill, n) for (wid, skill), n in misses.most_common(5)
                if wid in words()])
    return stats
