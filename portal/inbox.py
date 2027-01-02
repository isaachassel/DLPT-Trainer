"""Read-only private GitHub inbox. Never execute a submission or fetch its URLs."""
from datetime import date
import hashlib
import json
import os
import re
from time import monotonic
from typing import Annotated, Literal
from urllib.parse import urlsplit

import httpx
from django.conf import settings
from django.db import transaction
from pydantic import Field

from core.russian_catalog import normalized
from . import articles, integrity, personal_listening, quality
from .models import Article, InboxEntry

API = 'https://api.github.com/repos/isaachassel/DLPT-Trainer-Inbox/git/'
PATH = re.compile(r'(news|radio|daily|assessment)/[A-Za-z0-9][A-Za-z0-9_.-]{0,119}\.json')
MAX_FILE = 32 * 1024
LIMIT = 10
TRACKS = {'radio': 'Russian Radio Show', 'daily': 'Daily Learner News', 'news': 'Adapted news'}
PUBLISHERS = {
    'radio': {'russianradioshow.com', 'www.russianradioshow.com', 'podcasts.apple.com',
              'podcasters.spotify.com', 'open.spotify.com'},
    'daily': {'russian.dailylearnernews.com'},
}
SCHEMAS = {'news': 'news-1', 'radio': 'listening-link-1', 'daily': 'listening-link-1',
           'assessment': 'assessment-lead-1'}


class Source(articles.Input):
    publisher: str = Field(min_length=2, max_length=120)
    title: str = Field(min_length=3, max_length=250)
    url: str = Field(max_length=1000)
    published: str = Field(max_length=10)


class Question(articles.Input):
    stem: str = Field(min_length=8, max_length=300)
    choices: list[Annotated[str, Field(min_length=1, max_length=300)]] = Field(min_length=4, max_length=4)
    answer: int = Field(ge=0, le=3)
    evidence: str = Field(min_length=5, max_length=500)
    why: str = Field(min_length=12, max_length=700)


class Lead(articles.Input):
    format_name: str = Field(alias='schema')
    date: str = Field(max_length=10)
    level: Literal['0+', '1', '1+', '2', '2+', '3']
    family: str = Field(pattern='^[a-z0-9][a-z0-9-]{3,119}$')
    source: Source


class Linked(Lead):
    questions: list[Question] = Field(min_length=2, max_length=2)
    start_seconds: int = Field(default=0, ge=0, le=21600)
    end_seconds: int = Field(default=0, ge=0, le=21600)


class Script(Lead):
    questions: list[Question] = Field(min_length=2, max_length=2)
    script: str = Field(min_length=100, max_length=1500)


def parse(track, raw):
    model = {'news': Script, 'assessment': Lead}.get(track, Linked)
    item = model.model_validate(json.loads(raw.decode('utf-8-sig'), object_pairs_hook=articles.unique_fields))
    if item.format_name != SCHEMAS[track]:
        raise ValueError('schema')
    for stamp in (item.date, item.source.published):
        if date.fromisoformat(stamp).isoformat() != stamp:
            raise ValueError('date')
    if item.family.startswith(('ru-sls-', 'ru-ev', 'ru-news01-', 'ru-pilot-', 'ru-rev26-', 'ru-expand-')):
        raise ValueError('reserved')
    item.source.url = articles.link(item.source.url)
    url = urlsplit(item.source.url)
    if not url.path.strip('/'):
        raise ValueError('specific source required')
    if track in PUBLISHERS:
        if url.hostname not in PUBLISHERS[track]:
            raise ValueError('publisher')
        if (track == 'radio' or item.start_seconds or item.end_seconds) and not (
                item.start_seconds < item.end_seconds <= item.start_seconds + 300):
            raise ValueError('excerpt')
    if track == 'assessment':
        if item.level not in ('1+', '2') or url.hostname in PUBLISHERS['daily'] | PUBLISHERS['radio']:
            raise ValueError('independent sources only')
    text = getattr(item, 'script', '')
    if text and (len(re.findall('[А-Яа-яЁё]', text)) < 70 or re.search(r'https?://|[<>]', text)):
        raise ValueError('script')
    stems, quotes = set(), set()
    for q in getattr(item, 'questions', []):
        options = {normalized(o) for o in q.choices}
        if '' in options or len(options) != 4 or not all(re.search('[a-zA-Z]', v) for v in
                                                          [q.stem, *q.choices, q.why]):
            raise ValueError('choices')
        if not re.search('[А-Яа-яЁё]', q.evidence) or (text and q.evidence not in text):
            raise ValueError('evidence')
        if normalized(q.stem) in stems or normalized(q.evidence) in quotes:
            raise ValueError('repeated question or evidence')
        stems.add(normalized(q.stem))
        quotes.add(normalized(q.evidence))
        quality.logical(q.evidence, q.choices[q.answer])
        quality.logical(q.evidence, q.why)
        if text:
            quality.check_quotes(q.why, text)
    record = item.model_dump(by_alias=True)
    json.dumps(record, ensure_ascii=False).encode('utf8')
    return record


def enabled(user):
    return settings.PRIVATE_TRAINING and str(user.pk) == settings.OWNER


def configured(user):
    return enabled(user) and bool(os.environ.get('PORTAL_INBOX_TOKEN', '').strip())


def entries(user):
    return InboxEntry.objects.filter(user=user, issue='')


def existing_tokens(user):
    known = articles.catalog_tokens()
    for rows in (Article.objects.filter(user=user), entries(user)):
        for tokens in rows.values_list('tokens', flat=True):
            known.update(tokens)
    bank = personal_listening.library(user) or {}
    for group in bank.values():
        for item in group:
            known.update(integrity.tokens(dict(id='pilot', source={'url': item['source']})))
    return known


@transaction.atomic
def receive(user, path, blob, raw):
    """Store the first accepted version. Never alter past answers or promote a lead."""
    match = PATH.fullmatch(path)
    if not enabled(user) or not match or len(raw) > MAX_FILE:
        raise ValueError('invalid destination')
    if InboxEntry.objects.filter(user=user, blob=blob).exists():
        return 'known'
    track = match[1]
    receipt = InboxEntry(user=user, path=path, blob=blob, track=track)
    try:
        record = parse(track, raw)
    except (ValueError, OverflowError, RecursionError):
        receipt.issue = 'invalid'
    else:
        tokens = integrity.tokens(dict(id=record['family'], source=record['source'],
                                       body=record.get('script', '')))
        if existing_tokens(user).intersection(tokens):
            receipt.issue = 'duplicate'
        else:
            receipt.tokens = tokens
            receipt.record = record
    receipt.save()
    return receipt.issue or ('pending' if track == 'assessment' else 'added')


def fetch(client, endpoint, maximum, deadline):
    with client.stream('GET', endpoint, timeout=max(.2, min(4, deadline - monotonic()))) as res:
        res.raise_for_status()
        raw = bytearray()
        for part in res.iter_bytes():
            if len(raw) + len(part) > maximum or monotonic() > deadline:
                raise ValueError('response limit')
            raw.extend(part)
        return bytes(raw)


def sync(user):
    """One bounded page per request. Never pass our token to a repository-supplied URL."""
    if not configured(user):
        raise ValueError('not configured')
    deadline = monotonic() + 10
    headers = {'Authorization': 'Bearer ' + os.environ['PORTAL_INBOX_TOKEN'].strip(),
               'Accept': 'application/vnd.github+json', 'Accept-Encoding': 'identity'}
    counts = dict(added=0, pending=0, invalid=0, duplicate=0, known=0, remaining=0)
    with httpx.Client(base_url=API, headers=headers, trust_env=False, follow_redirects=False) as client:
        tree = json.loads(fetch(client, 'trees/main?recursive=1', 2_000_000, deadline))
        if not isinstance(tree, dict) or tree.get('truncated') is not False or not isinstance(tree.get('tree'), list):
            raise ValueError('incomplete tree')
        known = set(InboxEntry.objects.filter(user=user).values_list('blob', flat=True))
        todo = {}
        for obj in tree['tree']:
            if (obj['type'] == 'blob' and obj['mode'] == '100644' and PATH.fullmatch(obj['path'])
                    and re.fullmatch('[0-9a-f]{40}', obj['sha']) and obj['sha'] not in known):
                if 0 < obj['size'] <= MAX_FILE:
                    todo[obj['sha']] = obj['path']
                else:
                    counts['invalid'] += 1
        counts['remaining'] = len(todo)
        client.headers['Accept'] = 'application/vnd.github.raw+json'
        for blob, path in list(todo.items())[:LIMIT]:
            if monotonic() >= deadline:
                break
            raw = fetch(client, 'blobs/' + blob, MAX_FILE, deadline)
            if hashlib.sha1(b'blob %d\0' % len(raw) + raw, usedforsecurity=False).hexdigest() != blob:
                raise ValueError('blob mismatch')
            counts[receive(user, path, blob, raw)] += 1
            counts['remaining'] -= 1
    return counts
