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
from .models import ProviderUse, SavedDrill

TARGETS = (*russian_drills.ADDITIONAL,*russian_study.TARGETS)
VOICE_SPEC = (ElevenLabs.monologue_model, ElevenLabs.monologue_format)
HF_MODEL = 'Qwen/Qwen3-30B-A3B-Instruct-2507:nebius'
generation_lock = RLock()
BLOCK_SIZE = 5


class Unavailable(ValueError):
    pass


class InferenceWriter:
    """One structured request per reservation. The token has no repository permissions."""
    def generate_json(self, system, prompt, schema, *, max_tokens):
        shape = schema.model_json_schema()
        shape['additionalProperties'] = False
        fields = shape['properties']
        fields['passage']['description'] = 'Original Russian text in Cyrillic.'
        fields['stem']['description'] = 'One comprehension question in English only.'
        fields['choices']['items']['description'] = 'An answer option in English only.'
        fields['explanation']['description'] = 'Explain the correct answer in English, quoting a short Russian cue.'
        request = {
            'model': HF_MODEL, 'max_tokens': max_tokens, 'temperature': 0.8,
            'messages': [
                {'role':'system','content':system+' Use natural Russian for the passage only, without speaker '
                 'labels, stage directions or markup. Use one unambiguous correct answer.'},
                {'role':'user','content':prompt+' My native language is English. Write the stem and all four '
                 'choices exclusively in English. Explain in English with a short quotation from the Russian passage.'}],
            'response_format':{'type':'json_schema','json_schema':{
                'name':'exercise','strict':True,'schema':shape}}}
        response = httpx.post('https://router.huggingface.co/v1/chat/completions',
            headers={'Authorization':'Bearer '+os.environ['PORTAL_HF_INFERENCE_TOKEN'].strip()},
            json=request, timeout=45, trust_env=False, follow_redirects=False)
        if response.status_code in (401,402,403,429):
            raise Unavailable('Check the Hugging Face inference token and available credits. No speech requested.')
        response.raise_for_status()
        draft = schema.model_validate_json(response.json()['choices'][0]['message']['content'])
        # The model may follow the passage language despite the schema descriptions.
        # Reject before recording. Numeric and time-only options are valid.
        if (any(re.search(r'[\u0400-\u052f]', field) for field in (draft.stem, *draft.choices))
                or not re.search('[a-zA-Z]', draft.stem)
                or not re.search('[a-zA-Z]', draft.explanation)):
            raise Unavailable('The writer did not return an English question, choices and explanation. '
                              'No speech requested. Try a built-in example or start a new drill.')
        return draft


def capabilities():
    cfg = get_settings()
    writer = bool(os.getenv('PORTAL_HF_INFERENCE_TOKEN','').strip()) or (
        settings.LOCAL and cfg.generation_provider!='mock' and cfg.provider_readiness()[0])
    return dict(ai_enabled=settings.AI_DAILY>0 and writer,
                speech_enabled=settings.VOICE_DAILY>0 and bool(os.getenv('ELEVENLABS_API_KEY','').strip()))


def budget():
    recent = ProviderUse.objects.filter(created__gt=timezone.now()-timedelta(days=1))
    totals = recent.aggregate(ai=Sum('writing',default=0),tts=Sum('characters',default=0))
    return dict(ai_left=max(0,settings.AI_DAILY-totals['ai']), ai_limit=settings.AI_DAILY,
                speech_left=max(0,settings.VOICE_DAILY-totals['tts']), speech_limit=settings.VOICE_DAILY)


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


def record(user,exercise,ai):
    text = exercise['body']
    spec = [str(user.pk), *VOICE_SPEC, settings.VOICE_ID, text]
    key = digest(json.dumps(spec,ensure_ascii=False).encode())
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


def generate(user, target, level, skill, ai, spend, *, previous=None):
    if target not in TARGETS or level not in russian_study.LEVELS or skill not in ('reading','listening'):
        raise Unavailable('Choose a valid focus, skill and level.')
    listening = skill=='listening'
    enabled = capabilities()
    if listening and not (enabled['speech_enabled'] and spend):
        raise Unavailable('Listening needs an enabled ElevenLabs account and the credit checkbox.')
    if ai and not enabled['ai_enabled']:
        raise Unavailable('AI generation is unavailable. Choose a built-in example.')
    with generation_lock:
        block_index = None if previous is None else len(previous)
        if block_index is not None and block_index >= BLOCK_SIZE:
            raise Unavailable('This block is complete.')
        provider = None
        if ai:
            if listening and budget()['speech_left']<10:
                raise Unavailable('Speech limit reached. Choose a saved drill or reading practice.')
            if os.getenv('PORTAL_HF_INFERENCE_TOKEN','').strip():
                provider = InferenceWriter()
            else:
                from core.generation import HostedProvider
                provider = HostedProvider(get_settings())
            reserve(writing=1)
        try:
            number = (user.activity_set.filter(label='Built-in drill',passages__label=target).count()
                      if not ai and previous is None else 0)
            exercise = russian_drills.create(target,level,provider,listening=listening,example=number,
                                             block_index=block_index)
            exercise['id'] = 'drill-'+digest(exercise['body'].encode())
            if previous and any(russian_study.normalized(item['body']) == russian_study.normalized(exercise['body'])
                                for item in previous):
                raise Unavailable('That passage already appeared in this block. No speech requested. '
                                  'Try the next passage again or finish here.')
            if (ROOT/DATABASE).is_file():
                russian_study.guard_drill(exercise)
        except Unavailable:
            raise
        except Exception:
            raise Unavailable('Could not prepare the passage. No speech requested. Try a built-in example.') from None
        if listening:
            record(user,exercise,ai)
        return exercise
