"""Private supplemental listening. No assessment assignments or provider calls."""
from functools import lru_cache
from hashlib import sha256
import json
import secrets

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from . import listening_stats
from .models import PersonalAttempt


DIGEST = '1c3de18532c1d4a7f577d6ab597631fabc71a27fdb5960efb9f1378f9a1ebfe8'
TITLES = {'interviews': 'Russian Radio Show', 'news': 'Daily Learner News'}


@lru_cache(maxsize=1)
def _load(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError('Personal listening package changed')
    return json.loads(data)


def library(user):
    if not settings.PRIVATE_TRAINING or str(user.pk) != settings.OWNER:
        return None
    try:
        return _load(settings.RECORDING_DIR / f'personal-{DIGEST}.json', DIGEST)
    except (OSError, ValueError):
        return None


def session_key(track):
    return f'personal:{DIGEST}:{track}'


@login_required
@require_http_methods(['GET', 'POST'])
def listen(request, track=None):
    from . import inbox_views
    bank = library(request.user)
    if track and (not bank or track not in TITLES):
        raise Http404
    template = 'personal_listening.html'
    if track is None:
        extra = inbox_views.menu(request.user, request.GET.get('page'))
        if not bank and not (extra.get('inbox_enabled') or extra.get('inbox_page')):
            raise Http404
        sets = []
        for name, title in (TITLES.items() if bank else []):
            count = len(request.session.get(session_key(name), {}).get('answers', []))
            sets.append(dict(name=name, title=title, count=count, total=len(bank[name])))
        return render(request, template, {'sets': sets, 'menu': True, **extra})

    block = bank[track]
    key = session_key(track)
    state = request.session.get(key)
    if state is None:
        state = request.session[key] = dict(token=secrets.token_hex(16), answers=[])
    answers = state['answers']
    index = len(answers)
    context = dict(track=track, title=TITLES[track], total=len(block), token=state['token'])
    if request.method == 'POST':
        data = request.POST
        if data.get('token') == state['token'] and data.get('index') == str(index):
            if index == len(block) and data.get('again'):
                del request.session[key]
            elif index < len(block) and data.get('heard'):
                choices = [data.get('q0'), data.get('q1')]
                if all(c in ('0', '1', '2', '3') for c in choices):
                    passage = block[index]
                    selections = [int(c) for c in choices]
                    seconds = 2*float(passage.get('seconds') or 0) or listening_stats.duration(data)
                    PersonalAttempt.objects.get_or_create(user=request.user, block=state['token'], position=index,
                        defaults=dict(track=track, topic=passage.get('title') or TITLES[track],
                            level=passage.get('level',''), context=listening_stats.context(data),
                            listening_seconds=seconds, total=len(selections),
                            correct=sum(q['key']==s for q,s in zip(passage['questions'], selections))))
                    answers.append(selections)
                    request.session[key] = state
        return redirect('listening_block', track=track)

    if index < len(block):
        return render(request, template, dict(context, passage=block[index], index=index))

    correct, review = 0, []
    for passage, selections in zip(block, answers, strict=True):
        rows = []
        for q, selected in zip(passage['questions'], selections, strict=True):
            ok = selected == q['key']
            correct += int(ok)
            rows.append(dict(question=q, ok=ok, picked=q['options'][selected],
                             answer=q['options'][q['key']]))
        review.append(dict(passage=passage, rows=rows))
    return render(request, template, dict(context, review=review, correct=correct,
                                        questions=sum(len(row) for row in answers)))
