"""Supplemental ALES study. Called inside the portal's serialized transactions."""
from datetime import datetime, timedelta, timezone as tz
from functools import lru_cache
from random import SystemRandom

from django.conf import settings
from django.utils import timezone

from core.study_scheduler import mastery, schedule, RATINGS
from . import ales, integrity
from .models import Activity, PassageLog, VocabularyCard, VocabularyObservation, VocabularyReview

SKILLS = ('reading', 'listening')
STATES = ('New', 'Shaky', 'Learning', 'Well known')
rng = SystemRandom()


@lru_cache(maxsize=1)
def words():
    targets = {q['word_id']: (pid, q) for pid, (row, _) in ales.index().items()
               for q in row['targets']}
    if len(targets) != 474 or any(not q['review_text'] or len(set(options(q))) != 4
                                  for _, q in targets.values()):
        raise ValueError('Incomplete study material')
    return targets


def available():
    if not settings.PRIVATE_TRAINING or not ales.DIRECTORY.is_dir():
        return False
    try:
        return bool(words())
    except (ValueError, KeyError, OSError, TypeError):
        return False


def options(q):
    return [q['meaning'], *q['distractors']]


def cards(user, skill):
    return {c.word: c for c in VocabularyCard.objects.filter(user=user, skill=skill)}


def assign(a):
    st = a.state
    pool = cards(a.user, a.skill)
    remaining = [r for pid, (r, _) in ales.index().items() if pid not in st['queue']]
    rng.shuffle(remaining)

    # Reserve every third opportunity for shaky senses without starving new ones.
    reinforce = len(st['queue']) % 3 == 2

    def rank(row):
        ids = [t['word_id'] for t in row['targets']]
        weak = sum(w in pool and mastery(pool[w].schedule) == 'Shaky' for w in ids)
        new = sum(w not in pool for w in ids)
        return (not (weak if reinforce else new), abs(row['stage'] - st['stage']), -weak, -new)

    row = min(remaining, key=rank)
    pid = row['id']
    st['queue'].append(pid)
    st['orders'] = [rng.sample(range(4), 4) for q in row['targets']]
    log = PassageLog.objects.create(activity=a, passage=pid, family=pid, level='ALES',
                                    label='ALES · ' + row['title'], topic=row['title'])
    integrity.track(a, log, 'assignment')
    st['current'] = log.pk


def start(user, data):
    skill, kind = data.get('skill'), data.get('kind')
    if skill not in SKILLS or kind not in ('check', 'daily', 'weak', 'word'):
        raise ValueError('Choose a study activity and skill.')
    existing = Activity.objects.filter(user=user, skill=skill, mode='ales', finished=False).first()
    if existing:
        return existing
    st = dict(kind=kind, source='ales', queue=[], stage=2, seconds=0)
    if kind == 'check':
        if data.get('length') not in map(str, range(2, 16)):
            raise ValueError('Choose 2 to 15 passages.')
        st['length'] = int(data['length'])
    else:
        now = timezone.now()
        pool = cards(user, skill)
        if kind == 'word':
            if data.get('word') not in words():
                raise ValueError('Select a glossary word.')
            queue = [data['word']]
        else:
            candidates = sorted(pool.values(), key=lambda c: c.due)
            queue = [c.word for c in candidates if c.word in words() and
                     (c.due <= now if kind == 'daily' else mastery(c.schedule) == 'Shaky')]
            if data.get('from_check'):
                selected = set(VocabularyObservation.objects.filter(
                    passage__activity__user=user, passage__activity_id=data['from_check'],
                    card__user=user, card__skill=skill).values_list('card__word', flat=True))
                queue = [w for w in queue if w in selected]
        if not queue:
            raise ValueError('No matching words right now. Try a vocabulary assessment.')
        st.update(queue=queue[:20], index=0, revealed=False)
    a = Activity.objects.create(user=user, mode='ales', language='ru', skill=skill, level='ALES',
        label='Vocabulary assessment' if kind == 'check' else 'Word review', state=st)
    if kind == 'check':
        assign(a)
        a.save(update_fields=['state'])
    return a


def save_evidence(a):
    # Publish once at the end so the dashboard cannot disclose answers mid-check.
    for log in a.passages.filter(completed__isnull=False):
        for score in log.results:
            secure = score['correct'] and not score['guessed']
            due = log.completed + timedelta(days=int(secure))
            card, created = VocabularyCard.objects.get_or_create(
                user=a.user, skill=a.skill, word=score['word'],
                defaults=dict(due=due, schedule={'last_rating': '', 'interval_seconds': 0,
                                                 'streak': 0, 'diagnostic_focus': not secure}))
            if not created and not secure and card.updated <= log.completed:
                card.schedule['diagnostic_focus'] = True
                card.due = min(due, card.due)
                card.save()
            VocabularyObservation.objects.create(card=card, passage=log, selected=score['selected'],
                correct=score['correct'], guessed=score['guessed'], answered=log.completed,
                mastery=mastery(card.schedule))


def answer(a, data):
    st = a.state
    log = a.passages.get(pk=st['current'])
    row, meta = ales.index()[log.passage]
    scores = []
    for i, q in enumerate(row['targets']):
        key = data.get(f'q{i}')
        if key not in ('0','1','2','3','unknown'):
            raise ValueError('Answer each question or select “I don’t know”.')
        idx = None if key == 'unknown' else st['orders'][i][int(key)]
        scores.append(dict(question=q['id'], word=q['word_id'], target='Vocabulary',
            selected=options(q)[idx] if idx is not None else 'I don’t know',
            unknown=idx is None, correct=idx == 0, guessed=bool(data.get(f'guess{i}'))))
    log.results = scores
    log.completed = timezone.now()
    if a.skill == 'listening':
        log.listening_seconds = meta['duration_seconds'] * 2
    log.save()
    secure = sum(s['correct'] and not s['guessed'] for s in scores) / len(scores)
    st['stage'] = max(1, min(3, st['stage'] + (1 if secure >= .8 else -1 if secure <= .5 else 0)))
    if len(st['queue']) == st['length']:
        a.finished = True
    else:
        assign(a)


def rate(a, data):
    st = a.state
    wid = st['queue'][st['index']]
    pid, _ = words()[wid]
    now = timezone.now()
    card, _ = VocabularyCard.objects.get_or_create(user=a.user, skill=a.skill, word=wid,
                                                    defaults={'due': now})
    card.schedule = schedule(card.schedule, data['rating'], now.timestamp(), zone='UTC')
    card.due = datetime.fromtimestamp(card.schedule['due'], tz.utc)
    card.save()
    VocabularyReview.objects.create(card=card, activity=a, rating=data['rating'], due=card.due,
        mastery=mastery(card.schedule), listening_seconds=(
            ales.index()[pid][1]['duration_seconds'] * 2 if a.skill == 'listening' else 0))
    st['index'] += 1
    st['revealed'] = False
    a.finished = st['index'] == len(st['queue'])


def advance(a, data):
    if a.finished or data.get('version') != str(a.version):
        return
    action, st = data.get('action'), a.state
    check = st['kind'] == 'check'
    if action == 'end':
        a.finished = True
    elif action == 'rate' and not check and st['revealed'] and data.get('rating') in RATINGS:
        rate(a, data)
    elif a.skill == 'listening' and data.get('heard') != 'yes':
        raise ValueError('Finish both listens before continuing.')
    elif check and action == 'answer':
        answer(a, data)
    elif not check and action == 'reveal' and not st['revealed']:
        st['revealed'] = True
    else:
        raise ValueError('Return to your current word and try again.')
    elapsed = data.get('seconds', '')
    if elapsed.isascii() and elapsed.isdigit() and len(elapsed) <= 6:
        st['seconds'] += min(int(elapsed), 1800)
    if a.finished:
        a.submitted = timezone.now()
        if check:
            save_evidence(a)
    a.version += 1
    a.save()
