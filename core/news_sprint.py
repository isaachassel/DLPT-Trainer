"""Private News Sprint practice. Excerpts never enter the general catalog or assessment pool."""
from collections import Counter
from dataclasses import dataclass, field
import json
from pathlib import Path
import random
import secrets
import sqlite3
import time

from .demo_hosting import is_hosted_demo
from .private_presets import PRIVATE_DIR, SLS_MANIFEST, configured_manifest
from .russian_catalog import (ROOT, connect, digest, identities, local_asset, media_bytes,
                              packed, read_package, require, validate_row)
from .russian_study import identities_by_item, mark

SOURCE = PRIVATE_DIR / 'Russian_News_Sprint_01'
PACKAGE = 'ru-news-sprint-01'
BANK_HASH = '9617b9212ed647a4a859ec1604ceb32b60fc0d1ac36cf30a9af4b3cf89d47293'
SCENES = {'field': 'Field background', 'relay': 'Relay', 'studio': 'Studio',
          'live_label': 'Source labeled live'}


def check_parent(db, r, root, archive=None):
    parent = r['source_passage_id']
    expected = r['audio']['parent_sha256']
    row = db.execute('SELECT * FROM items WHERE id=?', (parent,)).fetchone()
    if row:
        require(row['package'] == r['source_package_id'] and row['role'] == 'training'
                and row['media'] == expected, 'Parent link conflict')
        require(not row['held'] and row['status'] == 'approved', 'Parent unavailable')
        media_bytes(db, root, expected)
    elif archive and parent in archive:
        item = archive[parent]
        require(item.audio_sha256 == expected and
                digest(local_asset(root, item.audio.path).read_bytes()) == expected, 'Archive conflict')
    return bool(row or (archive and parent in archive))


def install(source=ROOT / SOURCE, root=ROOT):
    """Pin the release. Only bank.json defines records. Never replace a conflicting asset."""
    require(not is_hosted_demo(), 'Private practice only')
    source = Path(source)
    fingerprint = 'missing'
    try:
        raw = local_asset(source, 'bank.json').read_bytes()
        fingerprint = digest(raw)
        require(fingerprint == BANK_HASH, 'Unknown News Sprint release')
        data = json.loads(raw)
        records = data['items']
        require(data['package_id'] == PACKAGE and
                Counter(r['session'] for r in records) == dict.fromkeys(range(1, 5), 5),
                'Unexpected collection')
        archive = {x.id: x for x in read_package(root / SLS_MANIFEST).items} if (
            root / SLS_MANIFEST).is_file() else {}
        linked, families, questions = set(), set(), set()
        added = skipped = 0
        with connect(root, install=True) as db:
            for r in records:
                a, t = r['audio'], r['transcript']
                parent = r['source_passage_id']
                families.add(parent)
                require(r['tier'] == 'training' and r['practice_preview_available'] is True
                        and r['source']['exercise_number'] != 22 and parent == r['exposure_family_id']
                        and a['parent_sha256'] != a['sha256'] and len(r['questions']) == 2,
                        'Invalid excerpt or permissions')
                validate_row(r, 'news', source)
                require(digest(local_asset(source, t['path']).read_bytes()) == t['sha256'],
                        'Transcript changed')
                if check_parent(db, r, root, archive):
                    linked.add(parent)
                for q in r['questions']:
                    e = q['evidence'][0]
                    require(0 <= e['start_seconds'] < e['end_seconds'] <= a['duration_seconds']
                            and e['quote'] == q['evidence_ru'] and e['quote'] in t['text']
                            and set(q['option_rationales']) == set('ABCD'), 'Invalid evidence')
                    questions.add(q['id'])
                fingerprint = 'missing:' + a['sha256']
                audio = local_asset(source, a['path']).read_bytes()
                fingerprint = digest(audio)
                require(fingerprint == a['sha256'], 'Excerpt changed')
                stored = packed(r)
                key = (PACKAGE, r['id'])
                row = db.execute('SELECT * FROM news_clips WHERE package=? AND id=?', key).fetchone()
                if row:
                    require(row['raw'] == stored and row['audio'] == audio and
                            row['digest'] == digest(stored.encode()), 'Existing clip conflict')
                    skipped += 1
                else:
                    db.execute('INSERT INTO news_clips VALUES(?,?,?,?,?)',
                               (*key, stored, digest(stored.encode()), audio))
                    added += 1
            require(len(families) == 17 and len(questions) == 40 and db.execute(
                'SELECT count(*) FROM news_clips WHERE package=?', (PACKAGE,)).fetchone()[0] == 20,
                'Invalid inventory')
        return dict(added=added, skipped=skipped, questions=len(questions), families=len(families),
                    matched_parents=len(linked), quarantined=0)
    except (OSError, ValueError, KeyError, sqlite3.IntegrityError) as error:
        with connect(root, install=True) as db:
            db.execute('INSERT OR IGNORE INTO quarantine(package,digest,reason) VALUES(?,?,?)',
                       (PACKAGE, fingerprint, type(error).__name__))
        raise ValueError(f'News Sprint import quarantined and rolled back. {error}') from error


def available(root=ROOT):
    if not configured_manifest(root):
        return False
    try:
        with connect(root, news_only=True) as db:
            return db.execute('SELECT count(*) FROM news_clips WHERE package=?',
                              (PACKAGE,)).fetchone()[0] == 20
    except (ValueError, sqlite3.OperationalError):
        return False


def record(db, clip, root):
    row = db.execute('SELECT * FROM news_clips WHERE package=? AND id=?', (PACKAGE, clip)).fetchone()
    require(row and digest(row['raw'].encode()) == row['digest'], 'Missing or changed clip')
    r = json.loads(row['raw'])
    require(r['id'] == clip and digest(row['audio']) == r['audio']['sha256'], 'Recording changed')
    check_parent(db, r, root)
    return r, row['audio']


def history(profile, root=ROOT):
    with connect(root, news_only=True) as db:
        return [dict(clip=row['clip'], preview=bool(row['preview']), repeated=bool(row['repeated']),
                     created=row['created'], results=json.loads(row['results']))
                for row in db.execute('''SELECT * FROM news_plays WHERE profile=? AND package=?
                                         AND results IS NOT NULL ORDER BY rowid''', (profile, PACKAGE))]


def misses(attempts, skill=''):
    # A retry replaces the earlier miss in the queue only. The original score stays in history.
    latest = {a['clip']: a['results'] for a in attempts}
    return [clip for clip, scores in latest.items()
            if any(not s['correct'] and (not skill or s['code'] == skill) for s in scores)]


@dataclass
class Round:
    clips: list
    preview: bool = False
    attempts: list = field(default_factory=list)
    phase: str = 'ready'
    ticket: str = field(default_factory=lambda: secrets.token_hex(16))
    assignment: dict = field(default_factory=dict)
    earliest: float = 0

    @property
    def clip(self):
        return self.clips[len(self.attempts)]


def start(root=ROOT, *, group='1', level='', speed='', scene='', preview=False, retry=None):
    require(group in ('', '1', '2', '3', '4') and level in ('', '1+', '2')
            and speed in ('', 'fast', 'slow') and (not scene or scene in SCENES), 'Invalid filters')
    clips = []
    with connect(root, news_only=True) as db:
        for clip, raw in db.execute('SELECT id,raw FROM news_clips WHERE package=? ORDER BY id', (PACKAGE,)):
            r = json.loads(raw)
            if retry is not None:
                if clip in retry:
                    clips.append(clip)
            elif ((not group or group == str(r['session'])) and (not level or level == r['training_target'])
                  and (not speed or (speed == 'fast') == (r['estimated_wpm'] >= 150))
                  and (not scene or scene == r['ambient_category'])):
                clips.append(clip)
    require(clips, 'No clips match. Try all sets or remove a filter.')
    run = Round(clips, preview)
    prepare(run, root)
    return run


def prepare(run, root=ROOT):
    with connect(root, news_only=True) as db:
        r, _ = record(db, run.clip, root)
    run.phase, run.ticket = 'ready', secrets.token_hex(16)
    run.assignment = {}
    for q in r['questions']:
        ids = [o['id'] for o in q['options']]
        random.SystemRandom().shuffle(ids)
        run.assignment[q['id']] = dict(zip('ABCD', ids))


def choices(run, root=ROOT):
    require(run.phase == 'answer' or (run.preview and run.phase in ('ready', 'playing')),
            'Finish listening first.')
    with connect(root, news_only=True) as db:
        r, _ = record(db, run.clip, root)
    out = []
    for q in r['questions']:
        texts = {o['id']: o['text'] for o in q['options']}
        out.append((q['stem'], [(letter, texts[oid]) for letter, oid in run.assignment[q['id']].items()]))
    return out


def play(run, profile, root=ROOT):
    require(run.phase == 'ready', 'This listen has already started.')
    with connect(root, news_only=True) as db:
        r, audio = record(db, run.clip, root)
        parent = r['source_passage_id']
        tokens = identities(r, r['transcript']['text']) | {'mp3:' + r['audio']['parent_sha256']}
        mark(db, profile, tokens | identities_by_item(db).get(parent, set()))
        # Reserve the listen on delivery, including interrupted and abandoned plays.
        db.execute('''INSERT INTO news_plays(ticket,profile,package,clip,preview,repeated)
                      VALUES (?,?,?,?,?,EXISTS(SELECT 1 FROM news_plays WHERE profile=? AND package=? AND clip=?))''',
                   (run.ticket, profile, PACKAGE, run.clip, run.preview, profile, PACKAGE, run.clip))
    run.phase = 'playing'
    run.earliest = time.monotonic() + r['audio']['duration_seconds'] - .25
    return audio


def finish_listen(run):
    require(run.phase == 'playing' and time.monotonic() >= run.earliest, 'Finish listening first.')
    run.phase = 'answer'


def submit(run, profile, answers, root=ROOT):
    require(run.phase == 'answer' and len(answers) == 2 and all(
        isinstance(a, str) and a in m for a, m in zip(answers, run.assignment.values())),
        'Choose one answer to each question after listening.')
    with connect(root, news_only=True) as db:
        r, audio = record(db, run.clip, root)
        scores = []
        for q, answer in zip(r['questions'], answers):
            selected = run.assignment[q['id']][answer]
            scores.append(dict(question=q['id'], selected=selected, correct=selected == q['correct_option_id'],
                               skill=q['skill'], code=q['skill_code']))
        updated = db.execute('''UPDATE news_plays SET results=? WHERE ticket=? AND profile=?
            AND package=? AND clip=? AND results IS NULL RETURNING created,repeated''',
            (packed(scores), run.ticket, profile, PACKAGE, run.clip)).fetchone()
        require(updated, 'This attempt is closed.')
    run.attempts.append(dict(clip=run.clip, preview=run.preview, repeated=bool(updated['repeated']),
                             created=updated['created'], results=scores, target=r['training_target'],
                             estimated_wpm=r['estimated_wpm'], scene=r['ambient_category']))
    run.phase = 'review'
    return r, audio


def advance(run, root=ROOT):
    require(run.phase == 'review', 'Submit both answers first.')
    if len(run.attempts) == len(run.clips):
        run.phase = 'done'
    else:
        prepare(run, root)
