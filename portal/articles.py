"""Private article submissions. This path never creates an approved assessment."""
from datetime import timedelta
import json
import re
import secrets
from typing import Annotated, Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.core.validators import URLValidator
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from pydantic import BaseModel, ConfigDict, Field, ValidationError as SchemaError

from core.russian_catalog import normalized
from . import integrity, quality
from .models import Article, ArticleConnection
from .security import protected, reserve

COOKIE = 'article_writer'
MONTH = 30 * 24 * 3600
LETTERS = 'ABCD'
RIGHTS = {
    'summary': 'Original Russian summary based on the linked source',
    'public_domain': 'Public domain excerpt',
    'cc0': 'CC0 excerpt',
    'cc_by': 'CC BY excerpt',
}


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, str_strip_whitespace=True)


class Question(Input):
    stem: str = Field(min_length=8, max_length=300)
    options: list[Annotated[str, Field(min_length=1, max_length=300)]] = Field(min_length=4, max_length=4)
    answer: Literal['A', 'B', 'C', 'D']
    evidence: str = Field(min_length=8, max_length=600)
    explanation: str = Field(min_length=12, max_length=700)


class Reading(Input):
    title: str = Field(min_length=3, max_length=180)
    attribution: str = Field(min_length=3, max_length=300)
    url: str = Field(max_length=1000)
    rights: Literal['summary', 'public_domain', 'cc0', 'cc_by']
    license_url: str = Field(default='', max_length=1000)
    level: Literal['0+', '1', '1+', '2', '2+', '3']
    body: str = Field(min_length=120, max_length=5000)
    translation: str = Field(min_length=40, max_length=6000)
    questions: list[Question] = Field(min_length=2, max_length=2)


class Rejected(ValueError):
    pass


def link(value):
    # Source links are citations only. Never fetch an address supplied in a form.
    try:
        URLValidator(schemes=['https'])(value)
        u = urlsplit(value)
        if (u.username is not None or u.port not in (None, 443) or '\\' in value
                or not u.hostname or '.' not in u.hostname or not u.hostname[-1].isalpha()
                or u.hostname.endswith(('.local', '.internal', '.localhost'))):
            raise ValueError
    except (ValidationError, ValueError):
        raise Rejected('Use a public HTTPS citation without credentials or custom ports.') from None
    query = sorted((k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
                   if not k.lower().startswith('utm_') and k.lower() not in ('fbclid', 'gclid'))
    return urlunsplit(('https', u.hostname, u.path, urlencode(query), ''))


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise Rejected('A JSON field appears twice.')
    return dict(pairs)


def parse(raw):
    try:
        obj = json.loads(raw, object_pairs_hook=unique_fields)
    except (json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise Rejected('Enter one JSON object or an array of up to five. Omit Markdown fences.') from exc
    items = obj if isinstance(obj, list) else [obj]
    if not 1 <= len(items) <= 5:
        raise Rejected('Send between one and five articles.')
    for i, item in enumerate(items, 1):
        try:
            r = Reading.model_validate(item)
            r.url = link(r.url)
            if r.rights != 'summary' or r.license_url:
                r.license_url = link(r.license_url)
            if len(re.findall('[А-Яа-яЁё]', r.body)) < 70 or not re.search('[a-zA-Z]', r.translation):
                raise Rejected('Use Russian for the passage and English for its translation.')
            stems, quotes = set(), set()
            for q in r.questions:
                opts = {normalized(o) for o in q.options}
                if len(opts) != 4 or '' in opts:
                    raise Rejected('Each question needs four distinct choices.')
                if q.evidence not in r.body or not re.search('[А-Яа-яЁё]', q.evidence):
                    raise Rejected('Copy each Russian evidence phrase exactly from the passage.')
                if normalized(q.stem) in stems or normalized(q.evidence) in quotes:
                    raise Rejected('Use two distinct questions with different evidence.')
                stems.add(normalized(q.stem))
                quotes.add(normalized(q.evidence))
                quality.logical(q.evidence, q.options[LETTERS.index(q.answer)])
                quality.logical(q.evidence, q.explanation)
                quality.check_quotes(q.explanation, r.body)
            yield r.model_dump()
        except SchemaError as exc:
            problem = exc.errors(include_input=False)[0]
            field = '.'.join(map(str, problem['loc']))[:90]
            raise Rejected(f"Article {i}, {field or 'record'} — {problem['msg']}") from None
        except Rejected as exc:
            raise Rejected(f'Article {i} — {exc}') from None
        except (ValueError, OverflowError):
            raise Rejected(f'Article {i} — check the answer and explanation against the Russian evidence.') from None


def check_private():
    if not settings.PRIVATE_TRAINING:
        raise Http404


def catalog_tokens():
    return {t for group in integrity.versions().values_list('tokens', flat=True) for t in group}


@transaction.atomic
def save_articles(user, items):
    catalog = catalog_tokens()
    known = {t for group in Article.objects.filter(user=user).values_list('tokens', flat=True) for t in group}
    added = 0
    for i, data in enumerate(items, 1):
        article = Article(user=user, record=data)
        article.tokens = integrity.tokens(dict(id=str(article.pk), body=data['body'], source=data))
        if catalog.intersection(article.tokens):
            raise Rejected(f'Article {i} overlaps an existing trainer source. Choose another story.')
        if known.intersection(article.tokens):
            continue
        article.save()
        known.update(article.tokens)
        added += 1
    return added


def pairing_code(secret):
    return protected('article-code', secret)[:10].upper()


def connection(secret):
    return ArticleConnection.objects.filter(browser=protected('article-writer', secret),
                                            expires__gt=timezone.now()).select_related('user').first()


@require_http_methods(['GET', 'POST'])
@transaction.atomic
def submit(request):
    """A cloud browser can contribute without signing in as the learner."""
    check_private()
    secret = request.COOKIES.get(COOKIE, '')
    grant = connection(secret) if secret else None
    user = request.user if request.user.is_authenticated else grant and grant.user
    if user and (not user.is_active or (settings.OWNER and str(user.pk) != settings.OWNER)):
        raise Http404
    if not user:
        if request.method == 'POST' and request.POST.get('action') == 'pair' and not grant:
            if not reserve([('article-pair', 30, 1)], seconds=600):
                return render(request, 'contribute.html', {'limited': True}, status=429)
            ArticleConnection.objects.filter(expires__lte=timezone.now()).delete()
            secret = secrets.token_urlsafe(32)
            ArticleConnection.objects.create(browser=protected('article-writer', secret),
                challenge=protected('article-request', pairing_code(secret)),
                expires=timezone.now() + timedelta(minutes=10))
            response = redirect('contribute')
            response.set_cookie(COOKIE, secret, max_age=MONTH, path=request.path, httponly=True,
                                secure=not settings.LOCAL, samesite='Lax')
            return response
        return render(request, 'contribute.html', {'code': pairing_code(secret) if grant else ''})
    ctx = {'connected': True}
    if request.method == 'POST':
        raw = request.POST.get('articles', '')
        try:
            if not reserve([(f'article-submit:{user.pk}', 60, 1)], seconds=3600):
                raise Rejected('Submission limit reached. Try again in an hour.')
            items = list(parse(raw))
            added = save_articles(user, items)
        except Rejected as exc:
            return render(request, 'contribute.html', dict(ctx, problem=str(exc), raw=raw), status=400)
        # Don't put the receipt in a URL or expose a link to any private record.
        ctx.update(receipt=True, added=added, skipped=len(items)-added)
    return render(request, 'contribute.html', ctx)


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def library(request):
    check_private()
    current = ArticleConnection.objects.filter(user=request.user)
    if request.method == 'POST':
        if request.POST.get('action') == 'disconnect':
            current.delete()
            messages.success(request, 'Submission access removed. Saved articles are unchanged.')
        elif request.POST.get('action') == 'approve':
            code = re.sub(r'[\s-]', '', request.POST.get('code', '')).upper()
            if not reserve([(f'article-link:{request.user.pk}', 10, 1)]):
                messages.error(request, 'Too many connection attempts. Try again in 15 minutes.')
            else:
                pending = ArticleConnection.objects.filter(challenge=protected('article-request', code),
                    user=None, expires__gt=timezone.now()).first()
                if pending:
                    current.delete()
                    pending.user = request.user
                    pending.challenge = None
                    pending.expires = timezone.now() + timedelta(seconds=MONTH)
                    pending.save()
                    messages.success(request, 'Connected. Ask ChatGPT to check the connection and submit.')
                else:
                    messages.error(request, 'Invalid or expired code. Check the request in ChatGPT.')
        else:
            raise Http404
        return redirect('articles')
    archived = request.GET.get('show') == 'archived'
    rows = Article.objects.filter(user=request.user, archived=archived).defer('tokens')
    page = Paginator(rows, 15).get_page(request.GET.get('page'))
    return render(request, 'articles.html', dict(page=page, archived=archived,
        fresh=rows.filter(completed=None).count(), connection=current.filter(expires__gt=timezone.now()).first(),
        submit_url=request.build_absolute_uri('/contribute/')))


@login_required
@require_http_methods(['GET', 'POST'])
@transaction.atomic
def read(request, pk):
    check_private()
    article = get_object_or_404(Article.objects.select_for_update(), pk=pk, user=request.user)
    data = article.record
    if request.method == 'POST' and request.POST.get('action') in ('archive', 'restore'):
        article.archived = request.POST['action'] == 'archive'
        article.save(update_fields=['archived'])
        return redirect('articles')
    if article.archived or catalog_tokens().intersection(article.tokens):
        raise Http404
    if request.method == 'POST':
        if article.completed:
            return redirect('article', pk=pk)
        answers = [request.POST.get('q0'), request.POST.get('q1')]
        if all(a in list(LETTERS) for a in answers):
            article.answers = answers
            article.completed = timezone.now()
            article.save(update_fields=['answers', 'completed'])
            return redirect('article', pk=pk)
        messages.error(request, 'Choose one answer for each question.')
    integrity.observe(request.user, str(pk), str(pk), 'personal_reading', links=article.tokens)
    questions = []
    for i, q in enumerate(data['questions']):
        row = dict(stem=q['stem'], options=list(zip(LETTERS, q['options'])))
        if article.completed:
            row.update(chosen=q['options'][LETTERS.index(article.answers[i])],
                       key=q['options'][LETTERS.index(q['answer'])], correct=article.answers[i] == q['answer'],
                       explanation=q['explanation'], evidence=q['evidence'])
        questions.append(row)
    return render(request, 'article.html', dict(article=article, questions=questions,
        rights=RIGHTS[data['rights']], correct=sum(q.get('correct', False) for q in questions)))
