import base64
import os
from django.conf import settings

from core import russian_drills, russian_study
from core.config import get_settings
from core.elevenlabs import ElevenLabs
from core.russian_catalog import DATABASE, ROOT, digest
from .security import reserve

TARGETS = (*russian_drills.ADDITIONAL,*russian_study.TARGETS)


def capabilities():
    cfg = get_settings()
    return dict(ai_enabled=settings.AI_DAILY>0 and cfg.generation_provider!='mock' and cfg.provider_readiness()[0],
                speech_enabled=settings.VOICE_DAILY>0 and bool(os.getenv('ELEVENLABS_API_KEY')))


class Unavailable(ValueError):
    pass


def generate(user, target, level, skill, ai, spend):
    if target not in TARGETS or level not in russian_study.LEVELS or skill not in ('reading','listening'):
        raise Unavailable('Choose a valid focus, skill and level.')
    listening = skill=='listening'
    enabled = capabilities()
    if listening and not (enabled['speech_enabled'] and spend):
        raise Unavailable('Listening needs an enabled ElevenLabs account and the credit checkbox.')
    if ai and not enabled['ai_enabled']:
        raise Unavailable('AI generation is unavailable. Choose a built-in example.')
    provider = None
    if ai:
        if not reserve([(f'ai:{user.pk}',settings.AI_DAILY,1),('ai:all',settings.AI_DAILY*5,1)],86400):
            raise Unavailable('The daily AI limit has been reached.')
        from core.generation import HostedProvider
        provider = HostedProvider(get_settings())
    try:
        number = user.activity_set.filter(label='Built-in drill',passages__label=target).count() if not ai else 0
        exercise = russian_drills.create(target,level,provider,listening=listening,example=number)
        exercise['id'] = 'drill-'+digest(exercise['body'].encode())
        if (ROOT/DATABASE).is_file():
            russian_study.guard_drill(exercise)
    except Exception:
        raise Unavailable('Unable to prepare an original exercise. Try a built-in example.') from None
    if listening:
        text = exercise['body']
        if not reserve([(f'tts:{user.pk}',settings.VOICE_DAILY,len(text)),
                        ('tts:all',settings.VOICE_DAILY*3,len(text))],86400):
            raise Unavailable('Daily speech limit reached. Reading practice is available.')
        try:
            raw = ElevenLabs(os.environ['ELEVENLABS_API_KEY']).monologue(text,settings.VOICE_ID)
            exercise['sound'] = base64.b64encode(raw).decode()
        except Exception:
            raise Unavailable('Audio generation failed. Check usage before retrying. No automatic retry was made.') from None
    return exercise
