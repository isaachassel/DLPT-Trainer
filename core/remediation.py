"""Descriptive practice recommendations; repeated answers never become fresh diagnostic evidence."""
from collections import defaultdict
from datetime import timedelta
from html import escape
from .passage_specs import measure, authenticity


def performance_dimensions(passage, question):
    m=measure(passage)
    return dict(language=passage.language, modality=passage.skill, ilr=passage.target_ilr,
        topic=passage.topic, question_category=question.comprehension_skill or question.question_type,
        original_length=m['original_count'], english_words=m['english_words'],
        duration_seconds=passage.audio_duration_seconds, listening_format=passage.listening_format,
        authenticity=authenticity(passage), family_id=passage.family_id,
        duration_band=('unknown' if passage.audio_duration_seconds is None else '60+ seconds' if passage.audio_duration_seconds>=60 else 'under 60 seconds'),
        length_band=('unknown' if m['english_words'] is None else '150+ English words' if m['english_words']>=150 else 'under 150 English words'))


def review_schedule(records):
    """Passage-level 1/3/7/14/30-day practice intervals, not item calibration or Anki SM-2."""
    groups=defaultdict(lambda: defaultdict(list))
    for r in records:
        groups[(r.language,r.skill,r.passage_id)][r.session_id].append(r)
    result=[]
    for (lang,skill,pid),sessions in groups.items():
        attempts=sorted(sessions.values(),key=lambda rs:max(r.submitted_at for r in rs))
        streak=0
        for attempt in attempts:
            streak=streak+1 if all(r.is_correct for r in attempt) else 0
        days=[1,3,7,14,30][min(streak,4)]
        last=attempts[-1]
        result.append(dict(passage_id=pid,language=lang,skill=skill,practice_attempts=len(attempts),
            interval_days=days,due_at=(max(r.submitted_at for r in last)+timedelta(days=days)).isoformat(),
            use='Practice only; select an unseen source family for reassessment.'))
    return result


def recommendations_html(records):
    groups=defaultdict(list)
    for r in records:
        d=r.performance_dimensions
        for facet in ('question_category','topic','listening_format','duration_band','length_band','authenticity'):
            value=d.get(facet)
            if value and value not in ('unknown','not applicable') and not (r.skill=='reading' and facet in ('listening_format','duration_band')):
                groups[(r.language,r.skill,facet,str(value))].append(r)
    weak=[(k,rs) for k,rs in groups.items() if sum(not r.is_correct for r in rs)>0]
    weak.sort(key=lambda pair:(-len({r.passage_id for r in pair[1] if not r.is_correct}),-sum(not r.is_correct for r in pair[1])))
    if not weak:
        return ''
    out=['<section><h3>What to practice next</h3><p>These are practice leads, not confirmed weaknesses. Recheck with new passages; knowing a previously seen answer is not fresh proficiency evidence.</p><ul>']
    for (lang,skill,facet,value),rs in weak[:6]:
        passages=len({r.passage_id for r in rs})
        out.append(f'<li>{escape(skill.title())} · {escape(value)}: {sum(r.is_correct for r in rs)}/{len(rs)} correct across {passages} passage(s). '+
                   ('Try another unseen passage before drawing a conclusion.' if passages<2 else 'Review the evidence, then practice this area with different content.')+'</li>')
    out.append('</ul><p>Revisit missed passages tomorrow; successful reviews move to 3, 7, 14 and 30 days. These repeats are study, not reassessment.</p></section>')
    return ''.join(out)
