"""Local, versioned Russian course catalog. Never included in public presets."""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import unicodedata

from .passage_specs import english_words, SPEC_PATH
from .preset_bank import ROOT, local_asset, read_package
from .private_presets import PRIVATE_DIR, SLS_MANIFEST

DATABASE = PRIVATE_DIR / 'russian-study.sqlite3'
SOURCE = PRIVATE_DIR / 'Russian_Trainer_Update'
REVISION = Path('data/content_packs/ru-authentic-revision-2026-12-04')
MANIFEST_HASH = 'e5589a561d67fd7936e49bf897259500301e64bd5d045821c6ba540118d56125'
SUMS_HASH = 'f6af8dd5d3df9b4dca6943acbee18e83a073ab9b3bb54dab8a5c4f53c935de6b'
LIMITS = json.loads(SPEC_PATH.read_bytes())['levels']
SCHEMA = """
CREATE TABLE IF NOT EXISTS installation(version TEXT PRIMARY KEY, enabled INTEGER);
CREATE TABLE IF NOT EXISTS media(hash TEXT PRIMARY KEY, path TEXT, bytes BLOB,
    CHECK ((path IS NULL) != (bytes IS NULL)));
CREATE TABLE IF NOT EXISTS items(
    id TEXT PRIMARY KEY, package TEXT, role TEXT, modality TEXT, level TEXT,
    raw TEXT, body TEXT, media TEXT REFERENCES media(hash), digest TEXT, status TEXT,
    revision INTEGER DEFAULT 0, notes TEXT DEFAULT '', timing REAL, held INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS questions(id TEXT PRIMARY KEY, item TEXT REFERENCES items(id));
CREATE TABLE IF NOT EXISTS identities(item TEXT REFERENCES items(id), token TEXT, PRIMARY KEY(item,token));
CREATE INDEX IF NOT EXISTS by_token ON identities(token);
CREATE TABLE IF NOT EXISTS exposure(profile TEXT, token TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(profile,token));
CREATE TABLE IF NOT EXISTS decisions(item TEXT, revision INTEGER, reviewer TEXT, status TEXT,
    notes TEXT, checks TEXT, timing REAL, created TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(item,revision));
CREATE TABLE IF NOT EXISTS recommendations(item TEXT, profile TEXT, data TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP, PRIMARY KEY(item,profile,data));
CREATE TABLE IF NOT EXISTS attempts(ticket TEXT PRIMARY KEY, profile TEXT, item TEXT, tier TEXT,
    level TEXT, modality TEXT, results TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS quarantine(package TEXT, digest TEXT, reason TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(package,digest));
CREATE TABLE IF NOT EXISTS news_clips(
    package TEXT, id TEXT, raw TEXT NOT NULL, digest TEXT NOT NULL, audio BLOB NOT NULL,
    PRIMARY KEY(package,id));
CREATE TABLE IF NOT EXISTS news_plays(
    ticket TEXT PRIMARY KEY, profile TEXT NOT NULL, package TEXT, clip TEXT,
    preview INTEGER NOT NULL, repeated INTEGER NOT NULL, results TEXT,
    created TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(package,clip) REFERENCES news_clips(package,id));
CREATE INDEX IF NOT EXISTS news_history ON news_plays(profile,package,clip);
"""


def digest(data):
    return sha256(data).hexdigest()


def packed(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def normalized(text):
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', text).casefold().replace('ё', 'е'))


def identities(record, body):
    source = record['source']
    audio = record.get('audio', {})
    tokens = {record['id'], record['exposure_family_id'], 'text:' + digest(normalized(body).encode())}
    if audio:
        tokens.add('mp3:' + audio['sha256'])
    # Collection landing pages are not individual source locators.
    url = source.get('url', '')
    if url and 'fsi-languages.yojik.eu' not in url:
        tokens.add('url:' + url)
    if source.get('audio_url'):
        tokens.add('url:' + source['audio_url'])
    if record.get('source_passage_id'):
        tokens.add(record['source_passage_id'])
    if source.get('widget_code'):
        tokens.add('sls-widget-' + source['widget_code'].lower())
    return tokens


def measure(record, timing=None):
    reading = record['skill'] == 'reading'
    audio = record.get('audio', {})
    units = 'reading_words' if reading else audio['format'] + '_seconds'
    ceiling = LIMITS.get(record['provisional_ilr'], {}).get(units)
    amount = english_words(record['english_translation']) if reading else timing
    return dict(maximum=ceiling, amount=amount, units='words' if reading else 'seconds',
                original_seconds=audio.get('duration_seconds', audio.get('original_duration_seconds')),
                status='pending' if amount is None else 'unspecified' if ceiling is None
                else 'within limit' if amount <= ceiling else 'over limit')


@contextmanager
def connect(root=ROOT, *, install=False, news_only=False):
    path = root / DATABASE
    if install:
        path.parent.mkdir(parents=True, exist_ok=True)
    elif not path.is_file():
        raise ValueError('Import the private update first.')
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA foreign_keys=ON')
        if install:
            db.executescript(SCHEMA)
        with db:
            db.execute('BEGIN IMMEDIATE')
            if not install and not db.execute('SELECT 1 FROM installation WHERE enabled=1').fetchone() and not (
                    news_only and not db.execute('SELECT 1 FROM installation').fetchone()):
                raise ValueError('The private update is inactive.')
            yield db
    finally:
        db.close()


def rollback(root=ROOT):
    """Uninstall the projection without deleting decisions, attempts or exposure."""
    with connect(root, install=True) as db:
        db.execute('UPDATE installation SET enabled=0')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def media_bytes(db, root, key):
    row = db.execute('SELECT path,bytes FROM media WHERE hash=?', (key,)).fetchone()
    require(row, 'Recording missing')
    data = local_asset(root, row['path']).read_bytes() if row['path'] else row['bytes']
    require(digest(data) == key, 'Recording integrity error')
    return data


def validate_row(r, role, directory):
    training = role == 'training'
    require(r['language'] == 'ru' and r['diagnostic_eligible'] is False
            and r['generation_eligible'] is False and r['training_eligible'] is training
            and r['practice_eligible'] is training and r['review_status'] ==
            ('approved' if training else 'draft_teacher_review'), 'Unexpected eligibility')
    if r['skill'] == 'reading':
        body = r['passage']['text']
        raw = local_asset(directory, r['passage']['path']).read_bytes()
        require(digest(raw) == r['passage']['sha256'] and raw.decode().strip() == body,
                'Reading mismatch')
        require(english_words(r['english_translation']) == r['english_word_count']
                and measure(r)['status'] != 'over limit', 'Invalid English translation length')
    else:
        tr = r['transcript']
        body = local_asset(directory, tr['path']).read_text(encoding='utf8').strip() if 'path' in tr else tr['text']
        require('text' not in tr or body == tr['text'], 'Transcript mismatch')
    require(re.search('[А-Яа-я]', body) and 1 <= len(r['questions']) <= 3, 'Invalid Russian testlet')
    for q in r['questions']:
        require([o['id'] for o in q['options']] == list('ABCD')
                and len({o['text'].strip().casefold() for o in q['options']}) == 4
                and q['correct_option_id'] in list('ABCD') and q['rationale'], 'Invalid choices or key')
        if role == 'evaluation':
            require(q['evidence_ru'] and q['evidence_ru'] in body, 'Invalid evidence')
        for span in q.get('evidence', []):
            if 'start' in span:
                require(body[span['start']:span['end']] == span['quote_ru'], 'Invalid offsets')
            if 'unit_id' in span:
                require(any(c['id'] == span['unit_id'] and c['text'] == span['quote']
                            and all(c[k] == span[k] for k in ('start_seconds','end_seconds'))
                            for c in r['transcript']['cues']), 'Invalid cue')
    return body


def install(source=ROOT / SOURCE, root=ROOT):
    """Pin the approved delivery, keep the previous bank as a read-only archive."""
    source, root = Path(source).resolve(), Path(root).resolve()
    package = 'manifest'
    fingerprint = 'missing'
    try:
        plan = local_asset(source, 'manifest.json').read_bytes()
        fingerprint = digest(plan)
        require(fingerprint == MANIFEST_HASH, 'Unknown release manifest')
        plan = json.loads(plan)
        sums = local_asset(source, 'SHA256SUMS').read_bytes()
        require(digest(sums) == SUMS_HASH, 'Unexpected checksum list')
        for line in sums.decode().splitlines():
            expected, name = line.split('  ', 1)
            package = next((f['package_id'] for f in plan['feeds']
                            if name.startswith(f['path'].rsplit('/', 1)[0]+'/')), 'manifest')
            fingerprint = 'missing:' + expected
            fingerprint = digest(local_asset(source, name).read_bytes())
            require(fingerprint == expected, 'Changed package asset')
        old = {i.id:i for i in read_package(root/SLS_MANIFEST).items} if (root/SLS_MANIFEST).is_file() else {}
        base = {i.id:i for i in read_package(root/REVISION/'package.json').items}
        previous = list(base.values()) + read_package(root/'data/assessment/bank.json').items
        lookup = {}
        for item in previous:
            p = item.passage
            for token in ('text:'+digest(normalized(p.passage_ru).encode()), 'mp3:'+str(item.audio_sha256),
                          'url:'+str(p.provenance.get('source_original_url')), item.id):
                lookup.setdefault(token,set()).update([p.id, p.family_id])
        report = {}
        with connect(root, install=True) as db:
            for f in plan['feeds']:
                package, role = f['package_id'], f['role']
                feed = local_asset(source, f['path'])
                raw = feed.read_bytes()
                fingerprint = digest(raw)
                require(fingerprint == f['sha256'], 'Feed hash changed')
                data = json.loads(raw)
                require(data['package_id'] == package and len(data['items']) == f['records']
                        and sum(len(r['questions']) for r in data['items']) == f['questions'], 'Feed mismatch')
                count = Counter(added=0, updated=0, skipped=0, quarantined=0)
                for r in data['items']:
                    item = r['id']
                    body = validate_row(r, role, feed.parent)
                    tokens = identities(r, body)
                    for token in list(tokens):
                        tokens.update(lookup.get(token, set()))
                    stored = packed(r)
                    fingerprint = digest((stored + body).encode())
                    status, linked, held, notes = 'pending', None, False, ''
                    if role == 'training':
                        require(r['source']['exercise_number'] != 22, 'Held exercise')
                        status = 'approved'
                        if item in old:
                            prior = old[item]
                            require(all(r.get(k)==v for k,v in prior.authoring_record.items()
                                        if k != 'diagnostic_eligible')
                                    and prior.audio_sha256 == r['audio']['sha256'], 'Source conflicts with previous SLS')
                            held = (prior.review.status not in ('approved','approved_diagnostic','approved_practice')
                                    or prior.passage.status != 'active'
                                    or any(q.status != 'active' for q in prior.questions)
                                    or prior.passage.provenance.get('practice_eligible') == 'false')
                            if held:
                                status = prior.review.status
                            notes = prior.review.notes
                            linked = prior.audio.path
                    if role == 'alternate':
                        prior = base.get(r['source_passage_id'])
                        require(prior and prior.audio_sha256 == r['audio']['sha256'], 'Variant mismatch')
                        linked = (REVISION/prior.audio.path).as_posix()
                        tokens.add(prior.passage.family_id)
                    key = r.get('audio',{}).get('sha256')
                    existing = db.execute('SELECT * FROM items WHERE id=?',(item,)).fetchone()
                    if existing:
                        require((existing['package'],existing['digest'],existing['raw'],existing['body'],
                                 existing['media'],existing['role']) == (package,fingerprint,stored,body,key,role),
                                'Existing ID conflicts with import')
                        if key:
                            media_bytes(db, root, key)
                        if held:
                            db.execute('UPDATE items SET held=1 WHERE id=?',(item,))
                        count['skipped'] += 1
                        continue
                    if key:
                        audio = local_asset(feed.parent, r['audio']['path']).read_bytes()
                        require(digest(audio)==key, 'Source recording changed')
                        if linked:
                            require(digest(local_asset(root, linked).read_bytes())==key, 'Installed media conflict')
                        db.execute('INSERT INTO media VALUES (?,?,?)',(key,linked,None if linked else audio))
                    db.execute('''INSERT INTO items(id,package,role,modality,level,raw,body,media,digest,status,held,notes)
                                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?)''',
                               (item,package,role,r['skill'],r['provisional_ilr'],stored,body,key,fingerprint,status,held,notes))
                    db.executemany('INSERT INTO questions VALUES(?,?)',[(q['id'],item) for q in r['questions']])
                    db.executemany('INSERT INTO identities VALUES(?,?)',[(item,t) for t in tokens if t])
                    count['updated' if item in old else 'added'] += 1
                report[package] = dict(count)
            for table, expected in [('items',161),('questions',423),('media',143)]:
                require(db.execute('SELECT count(*) FROM '+table).fetchone()[0]==expected, 'Invalid catalog count')
            db.execute('INSERT OR REPLACE INTO installation VALUES(?,1)',(plan['update_id'],))
        return report
    except (OSError, ValueError, KeyError, sqlite3.IntegrityError) as error:
        with connect(root, install=True) as db:
            db.execute('INSERT OR IGNORE INTO quarantine(package,digest,reason) VALUES(?,?,?)',
                       (package,fingerprint,type(error).__name__))
        raise ValueError(f'{package} quarantined. Transaction rolled back. {error}') from error
