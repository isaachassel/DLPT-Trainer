"""Descriptive learning signals. A family contributes at most once per focus and skill."""
from collections import Counter, defaultdict
from .models import PassageLog
from . import integrity, trends
from core.russian_drills import STATUS

NEWS_SKILLS = {'status':STATUS,'sequence':'Chronology','binding':'Who or what',
               'scope':'Scope and qualifiers','quantity':'Numbers and dates',
               'direction':'Direction','cause':'Cause and effect'}
REASONS = {'clear':'I recognized the evidence', 'guess':'I guessed',
           'tense':'I mixed up when the action happened', 'word':'I missed a word',
           'quantity':'I mixed up a number or unit', 'actor':'I confused who did what',
           'scope':'I missed a qualifier', 'inference':'I inferred too much',
           'sound':'I could not make out the speech', 'other':'Other'}
FOCUSES = {'tense':STATUS,'word':'Vocabulary','actor':'Who or what','scope':'Scope and qualifiers',
           'quantity':'Numbers and dates','inference':'Inference'}


def suggested(scores):
    # Explicit explanations refine drill choice. Never send notes to a model.
    votes = Counter()
    for s in scores:
        reason = s.get('reason')
        if not s['correct'] or reason=='guess' or reason in FOCUSES:
            votes[FOCUSES.get(reason,s['target'])] += 2 if reason in FOCUSES else 1
    return votes.most_common(1)[0][0] if votes else ''


def timeline(user):
    return PassageLog.objects.filter(activity__user=user).select_related('activity').order_by('-created','-pk')


def focus_result(rows, target):
    """One observation per independent passage, using only matching questions."""
    families = {}
    decisions=integrity.rulings()
    for row in rows:
        answers = [s for s in integrity.valid_results(row,decisions,trusted=True)
                   if target in s.get('assessed',[s['target']])]
        if not answers or any(s.get('assisted') for s in answers):
            continue
        families.setdefault(row.family, all(s['correct'] and s.get('reason')!='guess' for s in answers))
        if len(families)==5:
            break
    return dict(correct=sum(families.values()),total=len(families))


def baseline(user, target, level, skill='listening', cutoff=None):
    rows = timeline(user).filter(activity__mode='assessment', activity__skill=skill,
        activity__language='ru', activity__finished=True, completed__isnull=False,
        level=level, activity__label__in=('News Sprint','Authentic listening','Authentic reading'))
    if cutoff:
        rows=rows.filter(activity__updated__lte=cutoff)
    return focus_result(rows,target)


def overview(user, *, trend_filters=None):
    rows = list(timeline(user))
    modes = {key:{'label':name,'total':0,'correct':0,'passages':0}
             for key,name in [('simulation','Simulation'),('assessment','Assessment'),('drill','Drill')]}
    groups, reasons, recent_sources = defaultdict(dict), Counter(), defaultdict(dict)
    seen, done = set(), set()
    decisions=integrity.rulings()
    samples = {}
    for row in reversed(rows):
        a = row.activity
        seen.add(row.passage)
        if not row.completed or not a.finished or a.classification=='interrupted':
            continue
        done.add(row.passage)
        if a.mode == 'ales':
            # Supplemental vocabulary has its own history and mastery dashboard.
            continue
        row.results=integrity.valid_results(row,decisions)
        if not row.results:
            continue
        counts = modes[a.mode]
        counts['passages'] += 1
        counts['total'] += len(row.results)
        counts['correct'] += sum(s['correct'] for s in row.results)
        reasons.update(REASONS[s['reason']] for s in row.results if s.get('reason') in REASONS)
        row.results=integrity.valid_results(row,decisions,trusted=True)
        if not row.results or a.mode == 'drill' or row.results[0].get('assisted') or a.label=='ALES vocabulary':
            continue
        if trend_filters is not None and a.classification!='benchmark':
            trends.collect(samples, row)
        if a.mode == 'assessment':
            recent_sources[a.language,a.skill].setdefault(row.family, row)
        # A correct choice does not demonstrate mastery of every distractor.
        tags = {s['target'] for s in row.results if s.get('reason')!='guess'}
        for tag in tags:
            values = [s['correct'] for s in row.results if s['target']==tag and s.get('reason')!='guess']
            groups[a.language,a.skill,tag].setdefault(row.family,(all(values),row.level))
    signals = []
    for (language,skill,tag),families in groups.items():
        recent = list(families.values())[-8:]
        total = len(recent)
        misses = [level for correct,level in recent if not correct]
        focus = len(misses)>=2 and len(misses)/total>=.4
        status = 'Practice next' if focus else 'Strength' if total>=3 and len(misses)/total<=.2 else 'Collecting evidence'
        signals.append(dict(language=language,skill=skill,target=tag,total=total,
                            correct=total-len(misses),status=status,level=(misses or [recent[-1][1]])[-1]))
    signals.sort(key=lambda x:(x['status']!='Practice next',x['correct']/x['total'],-x['total'],x['target']))
    recommended = next((s for s in signals if s['language']=='ru' and s['status']=='Practice next'),None)
    # Old self-reports remain in history but stop driving today's practice.
    reported = defaultdict(dict)
    for (language,skill),sources in recent_sources.items():
        for row in list(sources.values())[-8:]:
            for score in row.results:
                focus = FOCUSES.get(score.get('reason'))
                if focus and not score['correct']:
                    reported[language,skill,focus][row.family] = row.level
    for (language,skill,tag),families in sorted(reported.items(),key=lambda pair:-len(pair[1])):
        if len(families)>=2 and language=='ru':
            recommended = dict(reported=True,language=language,skill=skill,target=tag,total=len(families),
                               level=list(families.values())[-1])
            break
    summary = dict(signals=signals,recommended=recommended,counts=list(modes.values()),seen=len(seen),
                   done=len(done),recent=rows[:8],reasons=reasons.most_common())
    if trend_filters is not None:
        summary['trend'] = trends.dashboard(samples, trend_filters)
    return summary


def retry_ids(user, category=''):
    latest = {}
    for row in timeline(user).filter(activity__mode='assessment',activity__finished=True,completed__isnull=False):
        if row.activity.label=='News Sprint' and 'versions' in row.activity.state:
            latest.setdefault(row.passage,integrity.valid_results(row,trusted=True))
    return [pid for pid,results in latest.items()
            if any(not s['correct'] and (not category or s['target']==category) for s in results)]
