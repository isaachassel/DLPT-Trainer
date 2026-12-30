"""Original drill generation with private recordings and durable 24-hour budgets."""
from datetime import timedelta
import json
import os
import re
from threading import RLock

import httpx
from django.conf import settings
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from core import russian_drills, russian_study
from core.config import get_settings
from core.elevenlabs import ElevenLabs
from core.russian_catalog import DATABASE, ROOT, digest
from .models import Activity, ProviderUse, ReviewedDrill, SavedDrill, Validation
from . import integrity, quality

TARGETS = (*russian_drills.ADDITIONAL,*russian_study.TARGETS)
VOICE_SPEC = (ElevenLabs.monologue_model, ElevenLabs.monologue_format)
HF_MODEL = 'Qwen/Qwen3-30B-A3B-Instruct-2507:nebius'
generation_lock = RLock()
BLOCK_SIZE = 5
CONTEXTS = ('local services','travel','work','trade','leisure')


class Drafts(quality.Check):
    items: list[quality.Draft]


class Solution(quality.Blind):
    slot: int


class Solutions(quality.Check):
    items: list[Solution]


class Decision(quality.Editorial):
    slot: int


class Decisions(quality.Check):
    items: list[Decision]


class Unavailable(ValueError):
    pass


class InferenceWriter:
    """One structured request per reservation. The token has no repository permissions."""
    def generate_json(self, system, prompt, schema, *, max_tokens):
        shape = schema.model_json_schema()
        shape['additionalProperties'] = False
        request = {
            'model': HF_MODEL, 'max_tokens': max_tokens, 'temperature': 0.2,
            'messages':[{'role':'system','content':system},{'role':'user','content':prompt}],
            'response_format':{'type':'json_schema','json_schema':{
                'name':'exercise','strict':True,'schema':shape}}}
        response = httpx.post('https://router.huggingface.co/v1/chat/completions',
            headers={'Authorization':'Bearer '+os.environ['PORTAL_HF_INFERENCE_TOKEN'].strip()},
            json=request, timeout=45, trust_env=False, follow_redirects=False)
        if response.status_code in (401,402,403,429):
            raise Unavailable('Check the Hugging Face inference token and available credits. No speech requested.')
        response.raise_for_status()
        return schema.model_validate_json(response.json()['choices'][0]['message']['content'])


def capabilities():
    cfg = get_settings()
    writer = bool(os.getenv('PORTAL_HF_INFERENCE_TOKEN','').strip()) or (
        settings.LOCAL and cfg.generation_provider!='mock' and cfg.provider_readiness()[0])
    return dict(ai_enabled=settings.AI_DAILY>0 and writer,
                speech_enabled=settings.VOICE_DAILY>0 and bool(os.getenv('ELEVENLABS_API_KEY','').strip()))


def budget():
    now=timezone.now()
    cap=settings.VOICE_DAILY
    if cap and settings.SIGN_IN_ONLY and settings.OWNER and now.timestamp()<settings.VOICE_SPRINT_UNTIL:
        cap=20000
    recent = ProviderUse.objects.filter(created__gt=now-timedelta(days=1))
    totals = recent.aggregate(ai=Sum('writing',default=0),tts=Sum('characters',default=0))
    return dict(ai_left=max(0,settings.AI_DAILY-totals['ai']), ai_limit=settings.AI_DAILY,
                speech_left=max(0,cap-totals['tts']), speech_limit=cap)


def reserve(*, writing=0, characters=0):
    # SQLite IMMEDIATE transactions serialize budget checks. Persist before the provider call.
    with transaction.atomic():
        left = budget()
        if writing>left['ai_left']:
            raise Unavailable('Writing limit reached. Choose a saved drill or a built-in example.')
        if characters>left['speech_left']:
            raise Unavailable(f"This recording needs {characters} characters. {left['speech_left']} remain. "
                              'Try a saved recording or reading practice.')
        ProviderUse.objects.create(writing=writing,characters=characters)
    save = getattr(settings,'SAVE_PROVIDER_USE',None)
    if save:
        try:
            save()
        except Exception:
            raise Unavailable('Could not save the budget. Generation paused.') from None


def recording_path(key):
    if not re.fullmatch('[0-9a-f]{64}',key):
        raise Unavailable('Invalid recording reference.')
    return settings.RECORDING_DIR / f'drill-{key}.mp3'


def audio_bytes(exercise):
    try:
        raw = recording_path(exercise['recording']).read_bytes()
    except OSError:
        raise Unavailable('Saved recording unavailable. No credits used.') from None
    if digest(raw)!=exercise['audio_sha256']:
        raise Unavailable('Saved recording failed verification. No credits used.')
    return raw


def recording_key(user,text):
    spec = [str(user.pk), *VOICE_SPEC, settings.VOICE_ID, text]
    return digest(json.dumps(spec,ensure_ascii=False).encode())


def record(user,exercise,ai):
    text = exercise['body']
    key = recording_key(user,text)
    saved = SavedDrill.objects.filter(user=user,recording=key).first()
    if saved:
        audio_bytes(saved.exercise)
        exercise.update(recording=key,audio_sha256=saved.exercise['audio_sha256'])
        return
    path = recording_path(key)
    reserve(characters=len(text))
    try:
        raw = ElevenLabs(os.environ['ELEVENLABS_API_KEY'].strip()).monologue(text,settings.VOICE_ID)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
        exercise.update(recording=key,audio_sha256=digest(raw))
        audio_bytes(exercise)
        SavedDrill.objects.create(user=user,recording=key,exercise=exercise,ai=ai)
    except Exception:
        raise Unavailable('Unable to create or save audio. Check usage before retrying. No automatic retry was made.') from None


def approved(r):
    version=integrity.drill_hash(r)
    q=r['questions'][0]
    return (integrity.rulings().get((version,q['id'])) not in integrity.EXCLUDED and
            Validation.objects.filter(version=version,question=q['id'],status='passed',
                                      detail__policy=quality.STANDARD).exists())


def prepared(target,level,skill,number,block_index):
    r=russian_drills.create(target,level,listening=skill=='listening',example=number,block_index=block_index)
    r['body']=r['body'].replace('отправляется в без четверти','отправляется без четверти')
    if r['body'].startswith('Автобус идёт от вокзала'):
        r['questions'][0]['rationale']='К больнице marks the destination. Через рынок describes the route.'
    r['id']='drill-'+digest(r['body'].encode())
    r['skill']=skill
    q=r['questions'][0]
    q.update(id=r['id']+'-1',question_type='focused_detail',evidence_ru=r['body'])
    r['facts']=[dict(id='focus',category=target,quote_ru=r['body'],interpretation=q['rationale'],
                     numbers_units='',qualifiers='',related=[])]
    for o in q['options']:
        o['fact_ids']=['focus']
        if o['id']!=q['correct_option_id']:
            o['distractor_type']=next(code for code,name in quality.CLASS.items() if name==target)
    return r


def ask(provider,system,data,schema,*,max_tokens=2400):
    reserve(writing=1)
    result=provider.generate_json(system,json.dumps(data,ensure_ascii=False),schema,max_tokens=max_tokens)
    return result.model_dump()


WRITE = ('Create an original short Russian passage under 450 characters. Invent the facts. '
        'First decompose it into facts with exact Russian quotes and English interpretations. Then write '
        'a focused English question and four distinct English choices based on those facts. Give the zero-based '
        'correct_index, a concise English rationale and the main supporting fact ID. Use concrete contrasts '
        'about the requested skill. Give one fact ID and one classification for each choice, in order. '
        'For the correct choice use supported. No speaker labels or stage directions.')


def new_drill(provider,target,level,skill,index):
    if budget()['ai_left']<3:
        raise Unavailable('Three writing requests are needed for generation and independent checks.')
    data=ask(provider,WRITE,dict(skill=skill,target=target,level=level,context=CONTEXTS[index],
                                allowed=list(quality.CLASS)),quality.Draft)
    return from_draft(data,target,level,skill)


def from_draft(data,target,level,skill):
    text=data['passage']
    if len(text)>800 or not re.search('[А-Яа-я]',text):
        raise ValueError('invalid_source')
    pid='drill-'+digest(text.encode())
    facts=data['facts']
    choices=data['choices']
    key=data['correct_index']
    if not 0<=key<4 or not len(choices)==len(data['fact_ids'])==len(data['classifications'])==4:
        raise ValueError('invalid_design')
    opts=[dict(id=k,text=t,fact_ids=[data['fact_ids'][i]],
               distractor_type=data['classifications'][i] if i!=key else None)
          for i,(k,t) in enumerate(zip('ABCD',choices))]
    quote=next(f['quote_ru'] for f in facts if f['id']==data['fact_ids'][key])
    q=dict(id=pid+'-1',skill=target,question_type='focused_detail',stem=data['stem'],options=opts,
           correct_option_id='ABCD'[key],rationale=data['explanation'],evidence_ru=quote)
    return dict(id=pid,skill=skill,provisional_ilr=level,body=text,questions=[q],facts=facts)


def drill_tokens(item):
    """A change of voice, level, ID or choice order doesn't make a drill new."""
    tokens = set(integrity.tokens(item))
    for q in item.get('questions', []):
        choices = sorted(russian_study.normalized(o['text']) for o in q['options'])
        tokens.add('prompt:'+integrity.fingerprint([russian_study.normalized(q['stem']), choices]))
    return tokens


def drill_history(user, previous):
    seen = integrity.seen_tokens(user)
    # Older attempts may only have a random ID in the exposure log. Both
    # quick drills and lazy blocks store the exact items shown to the learner.
    for state in Activity.objects.filter(user=user,mode='drill').values_list('state',flat=True).iterator():
        for item in state.get('exercises',{}).values():
            seen.update(drill_tokens(item))
        if state.get('exercise'):
            seen.update(drill_tokens(state['exercise']))
    for item in previous or ():
        seen.update(drill_tokens(item))
    return seen


def library(user, target, level, skill, seen):
    """Yield distinct, validated alternatives without writing or voicing any."""
    from .curated import checked

    def candidates():
        if skill=='listening':
            for saved in SavedDrill.objects.filter(user=user).order_by('-created'):
                if saved.recording==recording_key(user,saved.exercise['body']):
                    yield saved.exercise,False
        for r in ReviewedDrill.objects.filter(user=user).order_by('pk').values_list('exercise',flat=True):
            yield r,False
        for v in integrity.versions().filter(role='drill',active=True,level=level,skill=skill):
            yield v.record,False
        for i in range(len(russian_drills.examples_for(target))):
            yield prepared(target,level,skill,i,i),True

    excluded = seen.copy()
    for r,builtin in candidates():
        if (r['questions'][0]['skill']!=target or r['provisional_ilr']!=level or r.get('skill')!=skill):
            continue
        keys = drill_tokens(r)
        if excluded.isdisjoint(keys) and (not builtin or checked(r)) and approved(r):
            excluded.update(keys)
            yield r


def writer():
    if os.getenv('PORTAL_HF_INFERENCE_TOKEN','').strip():
        return InferenceWriter()
    from core.generation import HostedProvider
    return HostedProvider(get_settings())


def screen(draft, seen):
    if not seen.isdisjoint(drill_tokens(draft)):
        raise ValueError('duplicate')
    if (ROOT/DATABASE).is_file():
        with integrity.cat.connect(news_only=True) as db:
            installed=db.execute('SELECT 1 FROM installation WHERE enabled=1').fetchone()
        if installed:
            russian_study.guard_drill(draft)
    if any(set(integrity.tokens(draft)).intersection(t) for t in
           integrity.versions().filter(role__in=('simulation','archive','reserved')).values_list('tokens',flat=True)):
        raise ValueError('protected_source')
    quality.structure(draft,draft['questions'][0],drill=True)


def quarantine(draft, exc):
    Validation.objects.create(version=integrity.fingerprint(draft),question='generated',
        status='quarantined',detail={'issue':'generation_or_validation','draft':draft,
                                     'failure':type(exc).__name__})


def review_batch(provider, prompt, tasks, schema):
    # Slot IDs prevent reordered, missing or duplicate responses being misapplied.
    response=ask(provider,prompt+' Process each entry separately. Return exactly one result '
                 'per entry with its original integer slot.',tasks,schema,max_tokens=6000)
    results={}
    for result in response['items']:
        slot=result.pop('slot')
        if slot in results:
            raise ValueError('duplicate_review')
        results[slot]=result
    if set(results)!={task['slot'] for task in tasks}:
        raise ValueError('unmatched_review')
    return results


def refill(user,target,level,skill,seen):
    """Three independent calls for a block. Persist only individually verified texts."""
    import secrets
    provider=writer()
    drafts=ask(provider,WRITE+' Produce five unrelated exercises, one per context. '
        'Use two or three short sentences each. Vary the correct position, names and scenarios. '
        'Use believable alternatives. Keep evidence verbatim and explanations concise.',
        dict(target=target,level=level,skill=skill,contexts=CONTEXTS,allowed=list(quality.CLASS),
             variation=secrets.token_hex(4)),Drafts,max_tokens=6000)
    candidates={}
    excluded=seen.copy()
    for slot,data in enumerate(drafts['items'][:BLOCK_SIZE]):
        try:
            r=from_draft(data,target,level,skill)
            screen(r,excluded)
            excluded.update(drill_tokens(r))
            candidates[slot]=r
        except (ValueError,KeyError,IndexError,StopIteration) as exc:
            quarantine(data,exc)
    if not candidates:
        return
    blind=review_batch(provider,quality.SOLVE,
        [dict(slot=i,**quality.blind_input(r,r['questions'][0])) for i,r in candidates.items()],Solutions)
    tasks=[]
    for i,r in candidates.items():
        q=r['questions'][0]
        try:
            quality.independent(r,q,blind[i])
            tasks.append(dict(slot=i,item=r,question=q['id'],blind=blind[i]))
        except ValueError as exc:
            quarantine(r,exc)
    if not tasks:
        return
    decisions=review_batch(provider,quality.EDIT,tasks,Decisions)
    for i,decision in decisions.items():
        r=candidates[i]
        version=integrity.drill_hash(r)
        try:
            quality.validate(r,r['questions'][0],version,
                lambda _,result=blind[i]:result,lambda _,result=decision:result,drill=True)
        except ValueError:
            continue
        if approved(r):
            ReviewedDrill.objects.get_or_create(user=user,version=version,defaults={'exercise':r})


def generate(user, target, level, skill, ai, spend, *, previous=None):
    if target not in TARGETS or level not in russian_study.LEVELS or skill not in ('reading','listening'):
        raise Unavailable('Choose a valid focus, skill and level.')
    listening=skill=='listening'
    enabled=capabilities()
    if listening and not (enabled['speech_enabled'] and spend):
        raise Unavailable('Listening needs an enabled ElevenLabs account and the credit checkbox.')
    with generation_lock:
        from itertools import islice
        index=len(previous or [])
        if index>=BLOCK_SIZE:
            raise Unavailable('This block is complete.')
        seen=drill_history(user,previous)
        left=budget()
        can_write=ai and enabled['ai_enabled'] and left['ai_left']>=3 and (not listening or left['speech_left']>=10)
        def available():
            return list(islice(library(user,target,level,skill,seen),BLOCK_SIZE-index))
        ready=available()
        exercise=None
        problem=''
        # Use previously checked text before buying more. Speech stays lazy.
        cached=ready and ReviewedDrill.objects.filter(user=user,version=integrity.drill_hash(ready[0])).exists()
        if previous==[]:
            if listening and not left['speech_left'] and (len(ready)<BLOCK_SIZE or any('recording' not in r for r in ready)):
                raise Unavailable('No speech characters remain. Choose a saved recording or reading practice.')
            if can_write and (not cached or len(ready)<BLOCK_SIZE):
                try:
                    refill(user,target,level,skill,seen)
                except Unavailable as exc:
                    problem=str(exc)+' '
                except Exception as exc:
                    quarantine({},exc)
                    problem='The writing or review service did not finish. '
                ready=available()
            if len(ready)<BLOCK_SIZE:
                if not problem:
                    if can_write:
                        problem='Too few new passages passed review. '
                    elif ai and left['ai_left']<3:
                        problem='Generation needs three writing requests. '
                    elif not ai:
                        problem='New writing is off. '
                tip='Choose a quick drill to use one now.' if ready else 'Try another focus or level.'
                raise Unavailable(f'Not enough fresh drills for five passages. {len(ready)} unseen examples '
                                  f'available. {problem}{tip} No speech requested.')
            needed=sum(len(r['body']) for r in ready if 'recording' not in r)
            if listening and needed>left['speech_left']:
                raise Unavailable(f'This block needs {needed} speech characters. {left["speech_left"]} remain. '
                                  'Choose a quick drill or reading. No speech requested.')
        elif can_write and not cached and (previous is None or not ready):
            # Single drills and legacy blocks with an exhausted library.
            try:
                provider=writer()
                draft=new_drill(provider,target,level,skill,index)
                screen(draft,seen)
                version=integrity.drill_hash(draft)
                q=draft['questions'][0]
                quality.validate(draft,q,version,
                    lambda d:ask(provider,quality.SOLVE,d,quality.Blind),
                    lambda d:ask(provider,quality.EDIT,d,quality.Editorial),drill=True)
                exercise=draft
            except Unavailable as exc:
                problem=str(exc)+' '
            except Exception as exc:
                quarantine(locals().get('draft',{}),exc)
        if not exercise:
            exercise=next(iter(ready),None)
        if not exercise or not approved(exercise):
            raise Unavailable(problem+'No fresh validated drill is available for this focus. No speech requested. '
                              'Try again later or choose another focus. Your previous answers are saved.')
        if listening:
            if 'recording' not in exercise:
                record(user,exercise,ai)
            else:
                audio_bytes(exercise)
        return exercise
