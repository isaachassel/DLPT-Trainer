"""Account-bound simulation, focused practice and remediation on the existing banks."""
import base64
from functools import lru_cache
import json
from pathlib import Path
import random
import time

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core import news_sprint as news, russian_study as study, session
from core.demo_reporting import build_demo_report
from core.item_bank import shuffled_bundle
from core.models import SessionState, UserHistory
from core.passage_specs import ContentTimeBudgetError
from core.preset_bank import PresetBank
from core.russian_catalog import ROOT, DATABASE, connect, media_bytes
from .models import Activity
from . import ales, drills, integrity, quality, benchmark, weekly_review
from .progress import NEWS_SKILLS, REASONS, retry_ids, timeline, suggested, baseline, focus_result


class Invalid(ValueError):
    pass


@lru_cache(maxsize=1)
def bank():
    return PresetBank().load()


def private_available():
    return settings.PRIVATE_TRAINING and (ROOT/DATABASE).is_file()


@transaction.atomic
def start_simulation(user,data):
    skill,level=data.get('skill'),data.get('level')
    if data.get('language','ru')!='ru' or skill not in ('reading','listening') or level not in study.LEVELS:
        raise Invalid('Select a listed starting level and skill.')
    a=Activity.objects.create(user=user,mode='simulation',classification='simulation',language='ru',skill=skill,level=level,
        label='Russian simulation',state=dict(queue=[],index=0,source='simulation',versions={},
        sim={'skill_deadline_epoch':time.time()+1800},repeat=False))
    next_simulation(a)
    a.save(update_fields=['state'])
    return a


def estimate(a,logs):
    from core import assessment
    from types import SimpleNamespace
    est=assessment.initialize(a.skill)
    seen=set()
    decisions=integrity.rulings()
    for log in logs:
        if log.family in seen:
            continue
        scores=integrity.valid_results(log,decisions,trusted=True)
        if scores:
            seen.add(log.family)
            est=assessment.update(est,[SimpleNamespace(skill=a.skill,target_ilr=log.level,
                passage_id=log.passage,is_correct=s['correct'],choices_snapshot=tuple('ABCD')) for s in scores])
    return est,len(seen)


def next_simulation(a):
    from core.constants import ILR_THETA
    st=a.state
    logs=list(a.passages.filter(completed__isnull=False).order_by('pk'))
    est,count=estimate(a,logs)
    if est.items_answered>=12 or (count>=4 and est.standard_error<=.55 and len(est.evidence_by_ilr)>=2):
        st['stop']='Question target reached.' if est.items_answered>=12 else 'Uncertainty target reached.'
        finish(a)
        return
    candidates=[v for v in integrity.available(a.user,'simulation') if v.skill==a.skill and
                (logs or v.level==a.level)]
    if not candidates:
        if not logs:
            raise Invalid('No unseen approved passages at that level. Choose an available level or skill.')
        st['stop']='No further approved unseen material remains.'
        finish(a)
        return
    random.SystemRandom().shuffle(candidates)
    v=min(candidates,key=lambda v:abs(ILR_THETA[v.level]-est.theta))
    st['index']=len(logs)
    st['queue'].append(v.content)
    st['versions'][v.content]=v.pk
    prepare(a)


def filtered(user,data):
    source=data.get('source')
    level=data.get('level')
    focus=data.get('focus')
    retry=bool(data.get('retry'))
    if source not in ('news','reading','listening','ales') or (focus and focus not in drills.TARGETS):
        raise Invalid('That collection or focus is unavailable. Choose independent assessment material.')
    assisted=retry or bool(data.get('repeat'))
    candidates=integrity.available(user,'assessment',repeat=assisted)
    candidates=ready_pool(user,weekly_review.practice_pool(candidates),assisted)
    if source=='news' and retry:
        missed=set(retry_ids(user,focus))
        return [v for v in candidates if v.collection=='independent_news' and v.content in missed]
    result=[]
    for v in candidates:
        r=v.record
        if source=='ales':
            if v.collection!='ales' or v.skill!=data.get('ales_skill','reading'):
                continue
        elif v.collection=='ales' or (level and v.level!=level):
            continue
        elif source=='news':
            if v.collection!='independent_news':
                continue
            if data.get('group') and str(r.get('session',''))!=data['group']:
                continue
            if data.get('scene') and data['scene']!=r.get('ambient_category'):
                continue
            if data.get('speed') and (data['speed']=='fast')!=(r['estimated_wpm']>=150):
                continue
        elif source!=v.skill:
            continue
        if not focus or any(focus in question_targets(q) for q in r['questions']):
            result.append(v)
    return result


def ready_pool(user,candidates,assisted=False):
    """Never reserve tomorrow's material or consume exposure on a setup GET."""
    groups=list(integrity.versions().values_list('tokens',flat=True))
    pending=set()
    for st in Activity.objects.filter(user=user,mode='assessment',finished=False).values_list('state',flat=True):
        if st.get('phase')!='review':
            pending.update(st.get('queue',[]))
    pending=integrity.closure(pending,groups)
    seen=integrity.seen_tokens(user,groups) if assisted else set()
    result=[]
    for v in candidates:
        if pending.intersection(v.tokens) or (assisted and not seen.intersection(v.tokens)):
            continue
        if v.skill=='listening':
            try:
                if not integrity.media(v):
                    continue
            except (OSError,ValueError):
                continue
        result.append(v)
    return result


def daily_candidates(pool):
    return [v for v in pool if v.skill=='listening' and v.level in ('1+','2')
            and v.collection in ('independent_listening','independent_news')
            and len(v.record['questions'])==2]


def daily_summary(user,pool,fresh=None):
    if fresh is None:
        fresh=daily_candidates(ready_pool(user,integrity.available(user,'assessment')))
    fresh=weekly_review.practice_pool(fresh)
    reviews=daily_candidates(ready_pool(user,weekly_review.practice_pool(pool),True))
    return dict(fresh=len(fresh),ready=min(5,len(fresh)),days=len(fresh)//5,
                plus=sum(v.level=='1+' for v in fresh),two=sum(v.level=='2' for v in fresh),
                reserve=max(0,len(fresh)-5),shortage=max(0,20-len(fresh)),reviews=len(reviews))


def daily_block(user,assisted=False):
    pool=daily_candidates(filtered(user,{'source':'listening','repeat':assisted}))
    selected=[]
    for band,limit in [('2',3),('1+',2)]:
        selected.extend(quality.choose([v for v in pool if v.level==band],user)[:limit])
    if len(selected)<5:
        selected.extend(quality.choose([v for v in pool if v not in selected],user)[:5-len(selected)])
    return assign_assessment(user,selected,'listening','Mix','',repeat=assisted,daily=True)


def question_targets(q):
    return {q['skill'],*(quality.target(o.get('distractor_type')) for o in q['options'] if o['id']!=q['correct_option_id'])}


def assign_assessment(user,items,source,level,focus,repeat=False,**extra):
    if not items:
        raise Invalid('No matching validated passages. Change a filter or wait for an independent collection.')
    items=quality.choose(items,user)[:5]
    a=Activity.objects.create(user=user,mode='assessment',language='ru',skill=items[0].skill,
        level=level or 'Mix',label={'news':'News Sprint','ales':'ALES vocabulary'}.get(source,'Authentic '+source),
        state=dict(queue=[v.content for v in items],versions={v.content:v.pk for v in items},
        index=0,source=source,focus=focus,repeat=repeat,**extra))
    prepare(a)
    return a


def focused(user,data):
    if data.get('daily'):
        return daily_block(user,data.get('daily')=='review')
    return assign_assessment(user,filtered(user,data),data.get('source'),data.get('level'),
        data.get('focus',''),bool(data.get('retry') or data.get('repeat')))


def start_drill(user, exercise, skill, ai, size=1):
    if not drills.approved(exercise):
        raise Invalid('Independent validation required.')
    state = dict(queue=[exercise['id']],index=0,source='drill')
    label = 'AI drill' if ai else 'Built-in drill'
    if size==drills.BLOCK_SIZE:
        focus = exercise['questions'][0]['skill']
        state.update(size=size, focus=focus, ai=ai, exercises={exercise['id']:exercise},
                     before=baseline(user,focus,exercise['provisional_ilr'],skill))
        label = 'Drill block · '+focus
    else:
        state['exercise'] = exercise
    a = Activity.objects.create(user=user,mode='drill',language='ru',skill=skill,
        label=label,level=exercise['provisional_ilr'],state=state)
    prepare(a)
    return a


def needs_passage(a):
    st = a.state
    return (a.mode=='drill' and not a.finished and st.get('size')==drills.BLOCK_SIZE
            and st['phase']=='review' and st['index']+1==len(st['queue'])<st['size']
            and all(drills.approved(r) for r in st['exercises'].values()))


def followup_plan(a):
    for source in (('news','listening') if a.skill=='listening' else ('reading',)):
        pool=filtered(a.user,dict(source=source,level=a.level,focus=a.state['focus']))
        if pool:
            return dict(source=source,label='News Sprint' if source=='news' else 'Authentic '+source,queue=pool[:5])


def followup(block):
    st=block.state
    if (block.mode!='drill' or not block.finished or st.get('size')!=drills.BLOCK_SIZE
            or block.passages.filter(completed__isnull=False).count()!=drills.BLOCK_SIZE):
        raise Invalid('Complete all five drill passages before starting a progress check.')
    if st.get('followup'):
        return Activity.objects.get(user=block.user,mode='assessment',pk=st['followup'])
    plan=followup_plan(block)
    if not plan:
        raise Invalid('No unseen recordings or texts match this focus and level.')
    a=assign_assessment(block.user,plan['queue'],plan['source'],block.level,st['focus'],
        after=str(block.pk),before=st['before'])
    st['followup']=str(a.pk)
    block.save(update_fields=['state'])
    return a


def source_record(a):
    st = a.state
    if 'versions' in st:
        v=version_at(a)
        return v.record,integrity.media(v)
    if a.mode=='drill':
        r = st['exercises'][st['queue'][st['index']]] if 'exercises' in st else st['exercise']
        if 'recording' in r:
            return r,drills.audio_bytes(r)
        return r,base64.b64decode(r.get('sound',''))
    if st['source']=='ales' and settings.PRIVATE_TRAINING:
        return ales.record(st['queue'][st['index']],a.skill)
    if not private_available():
        raise Invalid('Private recordings are not available here.')
    pid = st['queue'][st['index']]
    with connect(news_only=True) as db:
        if st['source']=='news':
            return news.record(db,pid,ROOT)
        row = db.execute('SELECT * FROM items WHERE id=?',(pid,)).fetchone()
        if not row or row['role']!='training' or not study.eligible(row,study.TRAIN):
            raise Invalid('This recording is no longer available.')
        return study.read(row), media_bytes(db,ROOT,row['media'])


def version_at(a):
    st=a.state
    pid=st['queue'][st['index']]
    v=integrity.SourceVersion.objects.get(pk=st['versions'][pid],content=pid,role=a.mode)
    if not settings.PRIVATE_TRAINING or integrity.fingerprint(v.record)!=v.pk:
        raise Invalid('Source version unavailable.')
    return v


def prepare(a):
    r,_ = source_record(a)
    st = a.state
    if a.mode=='assessment' and not st.get('repeat'):
        # Another device may have opened a second block since this queue was built.
        prior = integrity.seen_tokens(a.user)
        while prior.intersection(integrity.tokens(r)):
            if benchmark.active(a):
                benchmark.interrupt(a, 'A recording is no longer unseen.')
                return
            st['queue'].pop(st['index'])
            if st['index']==len(st['queue']):
                if not st['index']:
                    raise Invalid('No unseen recordings remain for this selection.')
                begin_review(a)
                return
            r,_ = source_record(a)
    order = []
    for q in r['questions']:
        ids = [o['id'] for o in q['options']]
        if st['source'] not in ('sls','simulation'):
            random.SystemRandom().shuffle(ids)
        order.append(ids)
    if 'versions' in st:
        v=version_at(a)
        if not integrity.current(v) or v.pk not in {x.pk for x in integrity.available(a.user,a.mode,repeat=st.get('repeat'))}:
            raise Invalid('This item is no longer eligible.')
        label=f'{a.label} · passage {st["index"]+1}'
    elif st['source']=='news':
        label = f"News Sprint · Set {r['session']} · Clip {int(r['id'].split('-')[-1])}"
    elif st['source']=='sls':
        label = f"SLS recording {r['source']['exercise_number']}"
    elif st['source']=='ales':
        label = 'ALES · '+r['id'].removeprefix('ales_').replace('_',' ')
    else:
        label = r['questions'][0]['skill']
    topic = r.get('topic') or (r.get('source') or {}).get('title') or r.get('ambient_category') or st.get('focus')
    log = a.passages.create(passage=r['id'],topic=str(topic or ''),family=r.get('exposure_family_id') or r.get('source_passage_id') or r['id'],
                            level=r['provisional_ilr'],label=label)
    integrity.track(a,log,'assignment',links=integrity.tokens(r))
    if a.skill=='reading':
        integrity.track(a,log,'reading')
    st.pop('until',None)
    st.update(current=log.pk,order=order,phase='ready' if a.skill=='listening' else 'answer')


def material(a):
    if a.mode=='simulation' and 'versions' not in a.state:
        sim = SessionState.model_validate(a.state['sim'])
        p = bank().get_passage(sim.current_passage_id)
        qs = shuffled_bundle(bank().get_questions(p.id),seed=f'{sim.session_id}:{p.id}')
        questions = [q for q in qs if q.id in sim.current_question_ids]
        return p,questions
    return source_record(a)


def options(a, r):
    result = []
    for q,ids in zip(r['questions'],a.state['order']):
        texts = {o['id']:o['text'] for o in q['options']}
        result.append((q['stem'],[(letter,texts[oid]) for letter,oid in zip('ABCD',ids)]))
    return result


def exercise_target(a,q):
    if 'versions' in a.state:
        return study.target(q) if a.mode=='simulation' else q['skill']
    if a.mode=='drill':
        return q['skill']
    if a.state['source']=='news':
        return NEWS_SKILLS[q['skill_code']]
    if a.state['source']=='ales':
        return 'Vocabulary'
    return study.target(q)


def grade(a,log,data):
    st = a.state
    p,qs = material(a)
    legacy_sim=a.mode=='simulation' and 'versions' not in st
    if not legacy_sim:
        qs = p['questions']
    answers = [data.get(f'q{i}') for i in range(len(qs))]
    if any(x not in ('A','B','C','D') for x in answers):
        raise Invalid('Answer every question before submitting.')
    scores = []
    if legacy_sim:
        sim = SessionState.model_validate(st['sim'])
        if a.skill=='listening':
            sim.current_listening_plays = sim.current_listening_completed = 2
        records = session.submit_current_bundle(sim,p,qs,dict(zip(sim.current_question_ids,answers)),str(log.pk))
        for rec in records:
            tag = study.target({'skill':rec.performance_dimensions['question_category'],'stem':rec.stem_en})
            scores.append(dict(question=rec.question_id,target=tag,correct=rec.is_correct,selected=rec.selected_key))
        st['sim']=sim.model_dump(mode='json')
        finish(a)
    else:
        for q,ids,letter in zip(qs,st['order'],answers):
            selected = ids['ABCD'.index(letter)]
            choice=next(o for o in q['options'] if o['id']==selected)
            kind=choice.get('distractor_type')
            category=exercise_target(a,q)
            scores.append(dict(question=q['id'],target=quality.target(kind) or category,order=ids,
                correct=selected==q['correct_option_id'],selected=selected,correct_option=q['correct_option_id'],
                question_type=q.get('question_type'),selected_distractor_type=kind,
                secondary_distractor_type=choice.get('secondary_distractor_type'),
                evidence_fact_ids=choice.get('fact_ids',[]),primary_focus=category,
                assessed=sorted(filter(None,question_targets(q))) if a.mode=='assessment' and 'versions' in st else [category],
                validation_status=integrity.PROFESSIONAL if a.mode=='simulation' else
                integrity.PASSED if 'versions' in st or drills.approved(p) else 'legacy'))
        st['phase']='review'
    for score in scores:
        score['assisted'] = bool(st.get('repeat'))
    log.results, log.completed = scores,timezone.now()
    log.save(update_fields=['results','completed'])
    if a.mode=='simulation' and not legacy_sim:
        next_simulation(a)
    elif a.mode=='assessment':
        st['index'] += 1
        if 'versions' not in st or st['index']==len(st['queue']):
            if benchmark.active(a):
                benchmark.seal(a)
                if a.finished:
                    return
            begin_review(a)
        elif benchmark.active(a):
            try:
                prepare(a)
            except (Invalid, OSError, ValueError, integrity.SourceVersion.DoesNotExist):
                benchmark.interrupt(a, 'The next recording is no longer available.')
        else:
            prepare(a)


def review_at(a,index):
    st = a.state
    st.update(index=index,phase='review')
    log = a.passages.get(passage=st['queue'][index],completed__isnull=False)
    st.update(current=log.pk,order=[s['order'] for s in log.results])


def begin_review(a):
    count = a.passages.filter(completed__isnull=False).count()
    if not count:
        a.state['queue'] = []
        finish(a)
        return
    a.state['queue'] = a.state['queue'][:count]
    review_at(a,0)


def reflect(log,data):
    for i,s in enumerate(log.results):
        reason = data.get(f'reason{i}','')
        note = data.get(f'note{i}','').strip()
        if (reason and reason not in REASONS) or len(note)>500:
            raise Invalid('Choose a listed reason and keep each note under 500 characters.')
        s.update(reason=reason,note=note)
    log.save(update_fields=['results'])


def close_outdated(a):
    if a.finished or a.state.get('phase')=='review':
        return False
    if benchmark.active(a):
        try:
            v = version_at(a)
            if integrity.current(v) and integrity.media(v):
                return False
        except (Invalid, OSError, ValueError, integrity.SourceVersion.DoesNotExist):
            pass
        benchmark.interrupt(a, 'A recording is no longer available.')
        return True
    if a.mode=='drill':
        st=a.state
        r=st.get('exercise') or st['exercises'][st['queue'][st['index']]]
        if drills.approved(r):
            return False
    elif 'versions' in a.state and integrity.current(version_at(a)):
        return False
    a.state['stop']='This item is no longer eligible. Your previous answers are saved.'
    if a.mode=='assessment':
        begin_review(a)
    else:
        finish(a)
    return True


def expire(a):
    if benchmark.active(a) and benchmark.remaining(a) <= 0:
        benchmark.interrupt(a, 'The benchmark time limit expired.')
        return True
    if a.mode=='simulation' and not a.finished and a.state['sim']['skill_deadline_epoch']<=time.time():
        finish(a,expired=True)
        return True
    return False


def finish(a,expired=False):
    a.finished=True
    if a.mode=='simulation' and 'versions' in a.state:
        a.state.setdefault('stop','The time limit was reached.' if expired else 'You ended the simulation.')
        return
    if a.mode=='simulation':
        sim = SessionState.model_validate(a.state['sim'])
        sim.status='expired' if expired else 'stopped'
        # Never include an unsubmitted passage in the report.
        if sim.current_passage_id:
            sim.review_snapshots.pop(sim.current_passage_id,None)
            sim.source_credits.pop(sim.current_passage_id,None)
        a.state['sim']=sim.model_dump(mode='json')


def phase_for(a):
    st = a.state
    # Older SLS, ALES and listening drills opened directly in the answer phase.
    if (a.skill=='listening' and st['phase']=='answer' and 'until' not in st
            and st.get('source') in ('sls','ales','drill')):
        return 'ready'
    return st['phase']


def recording_seconds(a):
    passage,audio = material(a)
    if 'versions' in a.state:
        return float(passage['audio'].get('container_duration_seconds') or passage['audio']['duration_seconds'])
    if a.mode=='simulation':
        return passage.audio_duration_seconds or 0
    if a.mode=='drill':
        # The drill provider returns 128 kbps MP3. The browser waits for both ended events.
        return len(audio)/16000
    meta = passage['audio']
    return float(meta['container_duration_seconds'] if a.state['source']=='sls' else meta['duration_seconds'])


LISTENS_PER_PASSAGE = 2


def act(a,action,data,*,next_exercise=None):
    st = a.state
    st['phase'] = phase_for(a)
    log = a.passages.get(pk=st['current'])
    if action=='end' and benchmark.active(a):
        benchmark.interrupt(a, 'You ended the benchmark before submitting all answers.')
    elif action=='end' and a.mode=='assessment' and st['phase']!='review':
        begin_review(a)
    elif action=='end':
        if a.mode=='assessment':
            reflect(log,data)
        finish(a)
    elif action=='play' and st['phase']=='ready':
        # The browser also waits for the second playback to finish before posting 'heard'.
        duration = recording_seconds(a)
        st.update(phase='playing',until=time.time()+LISTENS_PER_PASSAGE*duration+.35, duration=duration)
        integrity.track(a,log,'playback',1)
    elif action=='heard' and st['phase']=='playing' and time.time()>=st['until']:
        if benchmark.active(a) and not integrity.Exposure.objects.filter(
                attempt=a,content=log.passage,kind='second_play').exists():
            benchmark.interrupt(a, 'Both plays could not be verified.')
            return
        if st.get('duration'):
            log.listening_seconds = st['duration'] * LISTENS_PER_PASSAGE
            log.save(update_fields=['listening_seconds'])
        st['phase']='answer'
    elif action=='submit' and st['phase']=='answer' and not log.completed:
        grade(a,log,data)
    elif action=='next' and st['phase']=='review' and a.mode!='simulation':
        if needs_passage(a):
            if not next_exercise or next_exercise['id'] in st['queue']:
                raise Invalid('Unable to advance. Try the next passage again.')
            st['queue'].append(next_exercise['id'])
            st['exercises'][next_exercise['id']] = next_exercise
        if a.mode=='assessment':
            reflect(log,data)
        st['index'] += 1
        if st['index']==len(st['queue']):
            finish(a)
        elif a.mode=='assessment':
            review_at(a,st['index'])
        else:
            prepare(a)
    else:
        raise Invalid('This step is no longer available. Finish listening before submitting.')


def report(a):
    logs = list(a.passages.filter(completed__isnull=False).order_by('pk'))
    decisions=integrity.rulings()
    estimate_result=None
    if a.mode=='simulation':
        est,count=estimate(a,logs)
        from core.adaptive import nearest_ilr
        estimate_result=dict(level=est.practice_ilr if count>=3 else None,
            low=nearest_ilr(est.ci_low),high=nearest_ilr(est.ci_high),count=count,
            reason=a.state.get('stop','Previous simulation. Historical evidence may be unverified.'))
    for log in logs:
        scores=integrity.valid_results(log,decisions)
        log.invalidated=len(log.results)-len(scores)
        log.results=scores
    scores = [s for log in logs for s in log.results]
    right = sum(s['correct'] for s in scores)
    independent = sum(s['correct'] and s.get('reason')!='guess' for s in scores)
    focus = suggested([s for s in scores if s.get('validation_status')==integrity.PASSED and not s.get('assisted')])
    if len({log.family for log in logs if any(suggested([s])==focus for s in log.results)})<2:
        focus=''
    drill_level = next((log.level for log in logs if log.level in study.LEVELS),'2')
    if focus:
        for log in logs:
            if log.level in study.LEVELS and any(suggested([s])==focus for s in log.results):
                drill_level = log.level
                break
    check = {}
    if a.mode=='drill' and 'size' in a.state and len(logs)==a.state['size']:
        if a.state.get('followup'):
            check['linked'] = Activity.objects.filter(user=a.user,pk=a.state['followup'],
                                                       mode='assessment').only('id','finished').first()
        else:
            plan = followup_plan(a)
            check = dict(block_complete=True, available_count=len(plan['queue']) if plan else 0,
                         collection=plan['label'] if plan else '')
        check['before']=baseline(a.user,a.state['focus'],a.level,a.skill,a.created)
    if a.mode=='assessment' and a.state.get('after'):
        after = focus_result(logs,a.state['focus'])
        prior=Activity.objects.filter(pk=a.state['after'],user=a.user).first()
        before = baseline(a.user,a.state['focus'],a.level,a.skill,prior.created) if prior else dict(total=0)
        check = dict(after=after,before=before)
        if before['total'] and after['total']:
            change = after['correct']*before['total'] - before['correct']*after['total']
            check['trend'] = 'higher' if change>0 else 'lower' if change<0 else 'unchanged'
    return dict(logs=logs,total=len(scores),right=right,independent=independent,
                **check,
                drill_level=drill_level,
                practice_focus=focus,return_focus=next((s['target'] for s in scores if s['target'] in NEWS_SKILLS.values()),''),
                drill_next=bool(focus and independent < settings.ASSESSMENT_THRESHOLD*len(scores)),
                threshold=round(settings.ASSESSMENT_THRESHOLD*100),
                simulation=estimate_result)


def display(a,deliver=False):
    st,phase = a.state,phase_for(a)
    log = a.passages.get(pk=st['current'])
    p,qs = material(a)
    context = dict(phase=phase,log=log,simulation=a.mode=='simulation',listens=LISTENS_PER_PASSAGE,
                   count=st.get('size',len(st.get('queue',[]))),position=st.get('index',0)+1)
    if benchmark.active(a):
        context.update(controlled=True, seconds_left=max(1,int(benchmark.remaining(a))+1))
    if needs_passage(a):
        context.update(drills.budget())
    if a.mode=='simulation' and 'versions' not in st:
        context.update(seconds_left=max(1,int(st['sim']['skill_deadline_epoch']-time.time())+1),completed=len(st['sim']['responses']),
                       orientation=p.orientation_en,body=p.passage_ru if a.skill=='reading' else '',
                       questions=[(q.stem_en,list(q.choices.items())) for q in qs])
        audio = Path(bank().get_audio(p.audio_asset_id).path).read_bytes() if deliver else None
    else:
        audio = qs
        if a.mode=='simulation' and phase!='review':
            context.update(seconds_left=max(1,int(st['sim']['skill_deadline_epoch']-time.time())),
                           completed=sum(len(l.results) for l in a.passages.all()))
        if phase=='review':
            context['simulation']=False
            integrity.track(a,log,'review')
            context.update(source=p.get('source'),body=integrity.body(p),reasons=REASONS,
                           translation=p.get('english_translation'),review=feedback(p,log,st))
        else:
            context.update(questions=options(a,p),body=integrity.body(p) if a.skill=='reading' else '')
    if audio and (deliver or phase=='review'):
        context['audio'] = base64.b64encode(audio).decode()
    return context


def feedback(r,log,st):
    rows = []
    usable={s['question'] for s in integrity.valid_results(log)}
    for q,s,order in zip(r['questions'],log.results,st['order']):
        texts={o['id']:o['text'] for o in q['options']}
        reasons=dict(q.get('option_rationales',{}))
        validation=integrity.Validation.objects.filter(version=integrity.version_for(log),
            question=q['id'],status='passed').first()
        if validation:
            reasons.update({f['id']:f['reason'] for f in validation.detail.get('blind',{}).get('findings',[])})
        cue=next((e for e in q.get('evidence',[]) if 'start_seconds' in e),None)
        rows.append(dict(stem=q['stem'],score=s,invalid=s['question'] not in usable,answer=texts[q['correct_option_id']],chosen=texts[s['selected']],
                         reason=q['rationale'],mistake=reasons.get(s['selected']),cue=cue,
                         quote=q.get('evidence_ru'),choices=[(texts[i],reasons.get(i)) for i in order]))
    return rows

def legacy_material(a,log):
    p=bank().get_passage(log.passage)
    audio=Path(bank().get_audio(p.audio_asset_id).path).read_bytes() if a.skill=='listening' else b''
    records={r['question_id']:r for r in a.state['sim']['responses'] if r['passage_id']==log.passage}
    questions=[]
    for score in log.results:
        r=records[score['question']]
        questions.append(dict(id=r['question_id'],stem=r['stem_en'],correct_option_id=r['correct_key'],
            rationale=r['rationale_en'],evidence_ru=r['evidence_ru'],
            options=[dict(id=k,text=t) for k,t in r['choices_snapshot'].items()]))
    return dict(id=log.passage,body=p.passage_ru or '',questions=questions),audio


def legacy_review(a,index):
    logs=a.passages.filter(completed__isnull=False).order_by('pk')
    log=logs[index]
    r,audio=legacy_material(a,log)
    integrity.track(a,log,'review')
    return dict(log=log,phase='review',position=index+1,count=logs.count(),body=r['body'],
        audio=base64.b64encode(audio).decode(),review=feedback(r,log,dict(order=[
            [o['id'] for o in q['options']] for q in r['questions']])))
