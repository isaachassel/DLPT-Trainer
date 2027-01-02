"""Signed-in reading of private listening exercises, isolated from scored practice."""
from base64 import b64encode
from hashlib import sha256
import os

import httpx
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from . import articles, drills, inbox, integrity, listening_stats
from .security import reserve


def visible(user):
    catalog = articles.catalog_tokens()
    rows = inbox.entries(user)
    # A later trusted assessment release can supersede an untouched exercise or a lead.
    hidden = [row.pk for row in rows.filter(completed=None).only('tokens')
              if catalog.intersection(row.tokens)]
    return rows.exclude(pk__in=hidden)


def menu(user, page=1):
    if not inbox.enabled(user):
        return {}
    rows = visible(user)
    playable = rows.filter(track__in=inbox.TRACKS)
    items = playable.order_by('completed', '-created')
    fresh = playable.filter(completed=None)
    targets = {track:max(0, 5-fresh.filter(track=track).count()) for track in inbox.TRACKS}
    return dict(inbox_enabled=inbox.configured(user), targets=targets,
                inbox_page=Paginator(items, 10).get_page(page),
                pending=rows.filter(track='assessment').count(),
                fresh=fresh.count())


@login_required
@require_POST
def refresh(request):
    if not inbox.configured(request.user):
        raise Http404
    auto = request.POST.get('auto') == '1'
    if not reserve([('inbox-auto' if auto else 'inbox-manual', 1, 1)], seconds=180 if auto else 30):
        return JsonResponse({'message': '' if auto else 'Recently checked. Try again in 30 seconds.'})
    approved = 0
    try:
        # This separate trusted source is never writable through the inbox.
        if hasattr(settings, 'REFRESH_LISTENING'):
            approved = settings.REFRESH_LISTENING()
        counts = inbox.sync(request.user)
    except (OSError, httpx.HTTPError, ValueError, TypeError, KeyError, RecursionError):
        return JsonResponse({'message': 'Inbox check interrupted. Saved practice is still available.',
                             'approved': approved}, status=503)
    status = [f"New exercises · {counts['added']}", f"New assessment leads · {counts['pending']}"]
    if counts['invalid']:
        status.append(f"{counts['invalid']} invalid files")
    if counts['duplicate']:
        status.append(f"{counts['duplicate']} duplicates skipped")
    if counts['remaining']:
        status.append(f"{counts['remaining']} waiting for the next check")
    if approved:
        status.append(f'{approved} approved assessment passages installed')
    return JsonResponse({'message': ' · '.join(status), 'approved': approved,
                         'changed': bool(counts['added'] or counts['pending'])})


def recording(item, spend=False):
    """Charge only after an explicit choice by the owner. Never put these into SavedDrill."""
    with drills.generation_lock:
        item.refresh_from_db()
        if item.audio_digest:
            raw = (settings.RECORDING_DIR / f'inbox-{item.audio_digest}.mp3').read_bytes()
            if sha256(raw).hexdigest() != item.audio_digest:
                raise drills.Unavailable('Saved recording failed verification. No credits used.')
            return raw
        if not spend:
            return None
        script = item.record['script']
        if not drills.capabilities()['speech_enabled']:
            raise drills.Unavailable('Speech is unavailable. No credits used.')
        drills.reserve(characters=len(script))
        try:
            raw = drills.ElevenLabs(os.environ['ELEVENLABS_API_KEY'].strip()).monologue(script, settings.VOICE_ID)
            if not raw:
                raise ValueError()
            digest = sha256(raw).hexdigest()
            path = settings.RECORDING_DIR / f'inbox-{digest}.mp3'
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(raw)
            if path.read_bytes() != raw:
                raise OSError()
            item.audio_digest = digest
            item.save(update_fields=['audio_digest'])
            return raw
        except Exception:
            raise drills.Unavailable('Unable to save audio. Check usage before trying again.') from None


@login_required
@require_http_methods(['GET', 'POST'])
def exercise(request, pk):
    user = request.user
    if not inbox.enabled(user):
        raise Http404
    rows = visible(user).filter(track__in=inbox.TRACKS)
    item = get_object_or_404(rows, pk=pk)
    r = item.record
    if request.method == 'POST':
        if not item.completed and request.POST.get('voice') == 'yes' and item.track == 'news':
            try:
                recording(item, spend=True)
            except (drills.Unavailable, OSError) as exc:
                messages.error(request, str(exc) if isinstance(exc, drills.Unavailable) else 'Recording unavailable.')
        elif request.POST.get('heard'):
            answers = [request.POST.get(k) for k in ('q0', 'q1')]
            if all(v in ('0', '1', '2', '3') for v in answers) and (item.track != 'news' or item.audio_digest):
                with transaction.atomic():
                    rows.filter(pk=pk, completed=None).update(answers=list(map(int, answers)), completed=timezone.now(),
                        context=listening_stats.context(request.POST), listening_seconds=listening_stats.duration(request.POST))
        return redirect('inbox_exercise', pk=pk)

    context = dict(item=item, title=inbox.TRACKS[item.track], passage=r)
    if item.completed:
        review = [dict(q=q, right=q['choices'][q['answer']], picked=q['choices'][a], ok=a == q['answer'])
                  for q, a in zip(r['questions'], item.answers, strict=True)]
        context.update(review=review, correct=sum(row['ok'] for row in review),
                       following=rows.filter(track=item.track, completed=None).order_by('-created').first())
    else:
        integrity.observe(user, 'inbox-' + item.blob, r['family'], 'personal_listening', links=item.tokens)
    if item.track == 'news':
        try:
            raw = recording(item)
            if raw:
                context['audio'] = 'data:audio/mpeg;base64,' + b64encode(raw).decode('ascii')
            else:
                context.update(voice_enabled=drills.capabilities()['speech_enabled'], **drills.budget())
        except (OSError, drills.Unavailable):
            context['unavailable'] = True
    return render(request, 'inbox_exercise.html', context)
