"""Private ALES screens. Answer keys and unrevealed transcripts stay server-side."""
from base64 import b64encode
from functools import wraps
from uuid import UUID

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from core.study_scheduler import mastery, RATINGS
from . import ales, vocabulary as study
from .models import Activity, VocabularyReview
from .vocabulary_stats import summary


def private(view):
    @login_required
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not study.available():
            raise Http404
        return view(request, *args, **kwargs)
    return guarded


@private
def home(request):
    active = Activity.objects.filter(user=request.user, mode='ales', finished=False)
    return render(request, 'ales.html', dict(vocab=summary(request.user), active=active,
                                             lengths=range(2, 16)))


@private
def words(request):
    skill = 'listening' if request.GET.get('skill') == 'listening' else 'reading'
    pool = study.cards(request.user, skill)
    query = request.GET.get('q', '').strip()[:100]
    category = request.GET.get('state', '')
    rows = []
    for wid, (_, q) in study.words().items():
        card = pool.get(wid)
        status = mastery(card.schedule if card else None)
        text = ' '.join([q['term'], q['target'], q['meaning'], *q['sense_hints']])
        if (not category or category == status) and query.casefold() in text.casefold():
            rows.append(dict(term=q['term'], meaning=q['meaning'], wid=wid, status=status, card=card))
    page = Paginator(sorted(rows, key=lambda row: row['term'].casefold()), 20).get_page(request.GET.get('page'))
    return render(request, 'ales_words.html', dict(page=page, filters=request.GET, query=query,
        skill=skill, skills=study.SKILLS, category=category, categories=study.STATES))


@private
@require_POST
def start(request):
    try:
        if request.POST.get('from_check'):
            UUID(request.POST['from_check'])
        with transaction.atomic():
            a = study.start(request.user, request.POST)
    except ValueError:
        messages.info(request, 'No matching review words or invalid settings. Try a vocabulary assessment.')
        return redirect('ales')
    return redirect('ales_session', pk=a.pk)


def report(a):
    if a.state['kind'] != 'check':
        return dict(ratings=[(study.words()[r.card.word][1], r) for r in
                             VocabularyReview.objects.filter(activity=a).select_related('card').order_by('pk')])
    secure, weak, passages = [], [], []
    for log in a.passages.filter(completed__isnull=False).order_by('pk'):
        row = ales.index()[log.passage][0]
        passages.append(row)
        for score in log.results:
            q = study.words()[score['word']][1]
            group = secure if score['correct'] and not score['guessed'] else weak
            group.append((q, score))
    return dict(groups=[('Words to work on', weak), ('Recognized without guessing', secure)],
                weak=len(weak), recognized=len(secure), passages=passages)


def current(a):
    st = a.state
    if st['kind'] == 'check':
        pid = st['queue'][-1]
        row = ales.index()[pid][0]
        questions = [(q['prompt'], [study.options(q)[j] for j in order])
                     for q, order in zip(row['targets'], st['orders'])]
        result = dict(questions=questions, position=len(st['queue']), length=st['length'])
        show_text = a.skill == 'reading'
    else:
        pid, q = study.words()[st['queue'][st['index']]]
        result = dict(word=q, ratings=RATINGS, position=st['index'] + 1, length=len(st['queue']))
        show_text = st['revealed'] and a.skill == 'listening'
    if show_text:
        result['turns'] = ales.index()[pid][0]['turns']
    if a.skill == 'listening' and not st.get('revealed'):
        _, audio = ales.record(pid, a.skill)
        result['audio'] = b64encode(audio).decode('ascii')
    return result


@private
@require_http_methods(['GET','POST'])
def session(request, pk):
    with transaction.atomic():
        a = get_object_or_404(Activity.objects.select_for_update(), user=request.user, pk=pk, mode='ales')
        if request.method == 'POST':
            try:
                with transaction.atomic():
                    study.advance(a, request.POST)
            except ValueError as exc:
                messages.error(request, str(exc))
            return redirect('ales_session', pk=pk)
    if a.finished:
        return render(request, 'ales_report.html', dict(activity=a, **report(a)))
    try:
        context = current(a)
    except (OSError, ValueError):
        context = {'missing': True}
    return render(request, 'ales_session.html', dict(activity=a, **context))
