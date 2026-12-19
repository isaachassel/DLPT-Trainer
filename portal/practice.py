"""Account-bound simulation, focused practice and remediation on the existing banks."""
import base64
from functools import lru_cache
import json
from pathlib import Path
import random
import time

from django.conf import settings
from django.utils import timezone

from core import news_sprint as news, russian_study as study, session
from core.demo_reporting import build_demo_report
from core.item_bank import shuffled_bundle
from core.models import SessionState, UserHistory
from core.passage_specs import ContentTimeBudgetError
from core.preset_bank import PresetBank
from core.russian_catalog import ROOT, DATABASE, connect, media_bytes
from .models import Activity
from . import ales, drills
from .progress import NEWS_SKILLS, REASONS, retry_ids, timeline, suggested, baseline, focus_result


class Invalid(ValueError):
    pass


@lru_cache(maxsize=1)
def bank():
    return PresetBank().load()


def private_available():
    return settings.PRIVATE_TRAINING and (ROOT/DATABASE).is_file()


def start_simulation(user, data):
    language, skill, level = data.get('language','ru'),data.get('skill'),data.get('level')
    if language!='ru' or skill not in ('reading','listening') or level not in ('1+','2'):
        raise Invalid('Select Russian reading or listening and a starting level.')
    state = session.create_session(mode='simulation', selected_skills=[skill], start_level=level,
        target_level='2', topics=[], competencies=[], max_questions_per_skill=12,
        minimum_questions_per_skill=8, timer_mode='strict', time_limit_seconds_per_skill=1800,
        profile_id=str(user.pk), feedback_mode='end_only', hints_enabled=False, transcript_review_enabled=False,
        replay_allowed=False, slow_audio_allowed=False, voice_label='Preset', speech_rate_label='Normal',
        shortened_simulation=True, adaptive_start_policy='selected', language=language)
    state.demo_mode = True
    a = Activity.objects.create(user=user,mode='simulation',language=language,skill=skill,
        level=level,label='Russian simulation',
        state={'repeat':bool(data.get('repeat'))})
    next_simulation(a,state)
    if a.finished:
        raise Invalid('No unseen passage at that starting level. Try another level or allow previous passages.')
    return a


def next_simulation(a, state):
    if not session.advance_skill_or_finish(state):
        prior = timeline(a.user).filter(activity__language=a.language).exclude(activity=a)
        history = None if a.state['repeat'] else UserHistory(profile_id=str(a.user_id),language=a.language,
            seen_passage_ids=list(prior.values_list('passage',flat=True)),
            seen_family_ids=list(prior.values_list('family',flat=True)))
        try:
            bundle = session.select_next_bundle(state,bank(),history)
        except (LookupError,ContentTimeBudgetError) as exc:
            state.assessment_end_reasons[a.skill] = ('content_time_budget' if isinstance(exc,ContentTimeBudgetError)
                                                     else 'content_exhausted')
            session.advance_skill_or_finish(state,force=True)
        else:
            p = bundle.passage
            log = a.passages.create(passage=p.id,family=p.family_id or p.id,level=p.target_ilr,
                                    label=f'{a.label} · passage {len(state.completed_passage_ids)+1}')
            a.state.update(current=log.pk,phase='ready' if a.skill=='listening' else 'answer')
    a.finished = state.status!='active'
    a.state['sim'] = state.model_dump(mode='json')


def focused(user, data):
    if data.get('source')=='ales' and settings.PRIVATE_TRAINING and ales.DIRECTORY.is_dir():
        skill = data.get('ales_skill','reading')
        if skill not in ('reading','listening'):
            raise Invalid('Select a skill.')
        used = set(timeline(user).values_list('passage',flat=True))
        options = [pid for pid in ales.index() if data.get('repeat') or pid not in used]
        if not options:
            raise Invalid('No new ALES passages. Include previously seen material to review.')
        random.SystemRandom().shuffle(options)
        a = Activity.objects.create(user=user,mode='assessment',language='ru',skill=skill,level='ALES',
            label='ALES vocabulary',state=dict(queue=options[:5],index=0,source='ales',repeat=bool(data.get('repeat'))))
        prepare(a)
        return a
    if not private_available():
        raise Invalid('This practice collection needs the private local installation.')
    source, level = data.get('source'),data.get('level','')
    if source not in ('news','sls') or level not in ('','1+','2','2+','3'):
        raise Invalid('Check the assessment filters.')
    retry, focus = bool(data.get('retry')),data.get('focus','')
    if focus and focus not in NEWS_SKILLS.values():
        raise Invalid('Unknown focus.')
    seen = set(timeline(user).values_list('family',flat=True))
    allow_repeat = retry or bool(data.get('repeat'))
    clips = []
    with connect(news_only=True) as db:
        if source=='news':
            group, speed, scene = [data.get(k,'') for k in ('group','speed','scene')]
            missed = set(retry_ids(user,focus)) if retry else set()
            for row in db.execute('SELECT id,raw FROM news_clips WHERE package=? ORDER BY id',(news.PACKAGE,)):
                r = json.loads(row['raw'])
                if retry:
                    if row['id'] not in missed:
                        continue
                elif ((group and str(r['session'])!=group) or (level and level!=r['training_target'])
                      or (scene and scene!=r['ambient_category'])
                      or (speed and (speed=='fast')!=(r['estimated_wpm']>=150))
                      or (focus and not any(NEWS_SKILLS[q['skill_code']]==focus for q in r['questions']))):
                    continue
                if allow_repeat or r['source_passage_id'] not in seen:
                    clips.append(r['id'])
                    if not allow_repeat:
                        seen.add(r['source_passage_id'])
        else:
            if retry or focus:
                raise Invalid('Choose News Sprint for this detail filter.')
            for row in db.execute("SELECT * FROM items WHERE role='training' AND modality='listening'"):
                if study.eligible(row,study.TRAIN) and (not level or level==row['level']):
                    if allow_repeat or row['id'] not in seen:
                        clips.append(row['id'])
            random.SystemRandom().shuffle(clips)
    if not clips:
        raise Invalid('No matching recordings. Try a different level, remove a filter or include previous passages.')
    a = Activity.objects.create(user=user,mode='assessment',language='ru',skill='listening',level=level or 'Mix',
        label='News Sprint' if source=='news' else 'SLS listening',
        state=dict(queue=clips[:5],index=0,source=source,focus=focus,
                   repeat=allow_repeat))
    prepare(a)
    return a


def start_drill(user, exercise, skill, ai, size=1):
    state = dict(queue=[exercise['id']],index=0,source='drill')
    label = 'AI drill' if ai else 'Built-in drill'
    if size==drills.BLOCK_SIZE:
        focus = exercise['questions'][0]['skill']
        state.update(size=size, focus=focus, ai=ai, exercises={exercise['id']:exercise},
                     before=baseline(user,focus,exercise['provisional_ilr']))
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
            and st['phase']=='review' and st['index']+1==len(st['queue'])<st['size'])


def followup_plan(a):
    """Find fresh authentic listening items at this exact level, never replay drill text."""
    if not private_available():
        return None
    focus = a.state['focus']
    seen = set(timeline(a.user).values_list('family',flat=True))
    clips = []
    with connect(news_only=True) as db:
        if focus in NEWS_SKILLS.values():
            for row in db.execute('SELECT raw FROM news_clips WHERE package=? ORDER BY id',(news.PACKAGE,)):
                r = json.loads(row['raw'])
                if (r['training_target']==a.level and r['source_passage_id'] not in seen
                        and any(NEWS_SKILLS[q['skill_code']]==focus for q in r['questions'])):
                    seen.add(r['source_passage_id'])
                    clips.append(r['id'])
            if clips:
                return dict(source='news', label='News Sprint', queue=clips[:5])
        for row in db.execute("SELECT * FROM items WHERE role='training' AND modality='listening' AND level=? ORDER BY id",(a.level,)):
            if row['id'] in seen or not study.eligible(row,study.TRAIN):
                continue
            r = study.read(row)
            family = r.get('source_passage_id') or r.get('exposure_family_id') or r['id']
            if family not in seen and any(study.target(q)==focus for q in r['questions']):
                seen.add(family)
                clips.append(row['id'])
            if len(clips)==5:
                break
    if clips:
        return dict(source='sls',label='SLS listening',queue=clips)


def followup(block):
    st = block.state
    if (block.mode!='drill' or not block.finished or st.get('size')!=drills.BLOCK_SIZE
            or block.passages.filter(completed__isnull=False).count()!=drills.BLOCK_SIZE):
        raise Invalid('Complete all five drill passages before starting a progress check.')
    if st.get('followup'):
        return Activity.objects.get(user=block.user,mode='assessment',pk=st['followup'])
    plan = followup_plan(block)
    if not plan:
        raise Invalid('No unseen recordings match this focus and level. Choose a different assessment below.')
    a = Activity.objects.create(user=block.user,mode='assessment',language='ru',skill='listening',
        label=plan['label'],level=block.level,state=dict(queue=plan['queue'],index=0,source=plan['source'],
        focus=st['focus'],repeat=False,after=str(block.pk),before=st['before']))
    prepare(a)
    st['followup'] = str(a.pk)
    block.save(update_fields=['state'])
    return a


def source_record(a):
    st = a.state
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


def prepare(a):
    r,_ = source_record(a)
    st = a.state
    if a.mode=='assessment' and not st.get('repeat'):
        # Another device may have opened a second block since this queue was built.
        prior = set(timeline(a.user).values_list('family',flat=True))
        while (r.get('source_passage_id') or r.get('exposure_family_id') or r['id']) in prior:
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
        if st['source']!='sls':
            random.SystemRandom().shuffle(ids)
        order.append(ids)
    if st['source']=='news':
        label = f"News Sprint · Set {r['session']} · Clip {int(r['id'].split('-')[-1])}"
    elif st['source']=='sls':
        label = f"SLS recording {r['source']['exercise_number']}"
    elif st['source']=='ales':
        label = 'ALES · '+r['id'].removeprefix('ales_').replace('_',' ')
    else:
        label = r['questions'][0]['skill']
    log = a.passages.create(passage=r['id'],family=r.get('source_passage_id') or r.get('exposure_family_id') or r['id'],
                            level=r['provisional_ilr'],label=label)
    st.pop('until',None)
    st.update(current=log.pk,order=order,phase='ready' if a.skill=='listening' else 'answer')


def material(a):
    if a.mode=='simulation':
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
    if a.mode!='simulation':
        qs = p['questions']
    answers = [data.get(f'q{i}') for i in range(len(qs))]
    if any(x not in ('A','B','C','D') for x in answers):
        raise Invalid('Answer every question before submitting.')
    scores = []
    if a.mode=='simulation':
        sim = SessionState.model_validate(st['sim'])
        if a.skill=='listening':
            sim.current_listening_plays = sim.current_listening_completed = 2
        records = session.submit_current_bundle(sim,p,qs,dict(zip(sim.current_question_ids,answers)),str(log.pk))
        for rec in records:
            tag = study.target({'skill':rec.performance_dimensions['question_category'],'stem':rec.stem_en})
            scores.append(dict(question=rec.question_id,target=tag,correct=rec.is_correct,selected=rec.selected_key))
        next_simulation(a,sim)
    else:
        for q,ids,letter in zip(qs,st['order'],answers):
            selected = ids['ABCD'.index(letter)]
            scores.append(dict(question=q['id'],target=exercise_target(a,q),order=ids,
                               correct=selected==q['correct_option_id'],selected=selected))
        st['phase']='review'
    for score in scores:
        score['assisted'] = bool(st.get('repeat'))
    log.results, log.completed = scores,timezone.now()
    log.save(update_fields=['results','completed'])
    if a.mode=='assessment':
        st['index'] += 1
        if st['index']==len(st['queue']):
            begin_review(a)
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


def expire(a):
    if a.mode=='simulation' and not a.finished and a.state['sim']['skill_deadline_epoch']<=time.time():
        finish(a,expired=True)
        return True
    return False


def finish(a,expired=False):
    a.finished=True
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
    if a.mode=='simulation':
        return passage.audio_duration_seconds or 0
    if a.mode=='drill':
        # The drill provider returns 128 kbps MP3. The browser waits for both ended events.
        return len(audio)/16000
    meta = passage['audio']
    return float(meta['container_duration_seconds'] if a.state['source']=='sls' else meta['duration_seconds'])


def act(a,action,data,*,next_exercise=None):
    st = a.state
    st['phase'] = phase_for(a)
    log = a.passages.get(pk=st['current'])
    if action=='end' and a.mode=='assessment' and st['phase']!='review':
        begin_review(a)
    elif action=='end':
        if a.mode=='assessment':
            reflect(log,data)
        finish(a)
    elif action=='play' and st['phase']=='ready':
        st.update(phase='playing',until=time.time()+2*recording_seconds(a)+.35)
    elif action=='heard' and st['phase']=='playing' and time.time()>=st['until']:
        st['phase']='answer'
    elif action=='submit' and st['phase']=='answer' and not log.completed:
        grade(a,log,data)
    elif action=='next' and st['phase']=='review':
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
    scores = [s for log in logs for s in log.results]
    right = sum(s['correct'] for s in scores)
    independent = sum(s['correct'] and s.get('reason')!='guess' for s in scores)
    focus = suggested(scores)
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
    if a.mode=='assessment' and a.state.get('after'):
        after = focus_result(logs,a.state['focus'])
        before = a.state['before']
        check = dict(after=after)
        if before['total'] and after['total']:
            change = after['correct']*before['total'] - before['correct']*after['total']
            check['trend'] = 'higher' if change>0 else 'lower' if change<0 else 'unchanged'
    return dict(logs=logs,total=len(scores),right=right,independent=independent,
                **check,
                drill_level=drill_level,
                practice_focus=focus,return_focus=next((s['target'] for s in scores if s['target'] in NEWS_SKILLS.values()),''),
                drill_next=bool(scores and independent < settings.ASSESSMENT_THRESHOLD*len(scores)),
                threshold=round(settings.ASSESSMENT_THRESHOLD*100),
                simulation=build_demo_report(SessionState.model_validate(a.state['sim'])) if a.mode=='simulation' else '')


def display(a,deliver=False):
    st,phase = a.state,phase_for(a)
    log = a.passages.get(pk=st['current'])
    p,qs = material(a)
    context = dict(phase=phase,log=log,simulation=a.mode=='simulation',
                   count=st.get('size',len(st.get('queue',[]))),position=st.get('index',0)+1)
    if needs_passage(a):
        context.update(drills.budget())
    if a.mode=='simulation':
        context.update(seconds_left=max(1,int(st['sim']['skill_deadline_epoch']-time.time())+1),completed=len(st['sim']['responses']),
                       orientation=p.orientation_en,body=p.passage_ru if a.skill=='reading' else '',
                       questions=[(q.stem_en,list(q.choices.items())) for q in qs])
        audio = Path(bank().get_audio(p.audio_asset_id).path).read_bytes() if deliver else None
    else:
        audio = qs
        if phase=='review':
            context.update(source=p.get('source'),body=p.get('body') or p['transcript']['text'],reasons=REASONS,
                           translation=p.get('english_translation'),review=feedback(p,log,st))
        else:
            context.update(questions=options(a,p),body=p['body'] if a.skill=='reading' else '')
    if audio and (deliver or phase=='review'):
        context['audio'] = base64.b64encode(audio).decode()
    return context


def feedback(r,log,st):
    rows = []
    for q,s,order in zip(r['questions'],log.results,st['order']):
        texts={o['id']:o['text'] for o in q['options']}
        reasons=q.get('option_rationales',{})
        cue=next((e for e in q.get('evidence',[]) if 'start_seconds' in e),None)
        rows.append(dict(stem=q['stem'],score=s,answer=texts[q['correct_option_id']],chosen=texts[s['selected']],
                         reason=q['rationale'],mistake=reasons.get(s['selected']),cue=cue,
                         quote=q.get('evidence_ru'),choices=[(texts[i],reasons.get(i)) for i in order]))
    return rows
