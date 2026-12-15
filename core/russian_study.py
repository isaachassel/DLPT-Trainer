"""Trusted local delivery, assessment and review. The browser holds no source records."""
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from difflib import SequenceMatcher
import json
import math
import os
import random
import re
import secrets
from types import SimpleNamespace

from . import assessment
from .adaptive import nearest_ilr
from .constants import ILR_THETA
from .russian_catalog import ROOT, connect, digest, measure, media_bytes, normalized, packed, require, SOURCE, MANIFEST_HASH

COMMON = ('Rights and attribution', 'Language and translation', 'Independent answer check',
          'Level and evidence', 'Source overlap checked', 'Instructor sign-off')
AURAL = ('Full audio checked', 'Transcript verified')
AD_CLEARANCE = 'Separate historical advertisement clearance'
TRAIN = 'Training'
EVAL = 'Fresh evaluation'
DRILL = 'Targeted drill'
TARGETS = ('Vocabulary', 'Main idea', 'Supporting details', 'Inference', 'Cause and effect',
           'Intent', 'Chronology', 'Numbers and dates', 'Grammar')
LEVELS = tuple(list(ILR_THETA)[1:])


def target(q):
    # Preserve the original skill separately. Broad tags are practice hints only.
    raw = q['skill']
    text = q['stem'] if raw == 'listening_comprehension' else raw
    for tag, pattern in [
        ('Vocabulary', r'\b(word|expression|term|phrase|meaning)\b'),
        ('Grammar', r'gramma|tense|pronoun|agreement'),
        ('Numbers and dates', r'how (many|much|long)|what (year|time|date)|number'),
        ('Chronology', r'sequence|first|before|after|order of|chronolog'),
        ('Main idea', r'main|central|primar|mostly|overall'),
        ('Cause and effect', r'why|cause|reason|result|consequence|condition'),
        ('Intent', r'intent|purpose|function|attitude|stance|trying to|tone|point of view'),
        ('Inference', r'infer|suggest|implie|imply|conclu|likely|deduc')]:
        if re.search(pattern, text, re.I):
            return tag
    return 'Supporting details'


def checks_for(r):
    extra = AURAL if r['skill']=='listening' else ()
    if r.get('genre','').lower() == 'newspaper advertisement':
        extra += (AD_CLEARANCE,)
    return COMMON + extra


def read(row):
    require(row and digest((row['raw'] + row['body']).encode()) == row['digest'], 'Item integrity error')
    r = json.loads(row['raw'])
    require(r['id']==row['id'] and r['skill']==row['modality'] and r['provisional_ilr']==row['level']
            and r.get('audio',{}).get('sha256')==row['media'], 'Source links changed')
    require((r['tier']=='evaluation') == (row['role']=='evaluation') and
            r['training_eligible'] == (row['role']=='training'), 'Source role changed')
    return r


def identities_by_item(db):
    ids = defaultdict(set)
    for item, token in db.execute('SELECT item,token FROM identities'):
        ids[item].add(token)
    # Transitive closure across modality, variant, original media and family.
    by_token = {}
    for item, tokens in ids.items():
        group = {item}
        for token in tokens:
            group.update(by_token.get(token, ()))
        union = set().union(*(ids[i] for i in group))
        for i in group:
            ids[i] = union
        for token in union:
            by_token[token] = group
    return ids


def mark(db, profile, tokens):
    db.executemany('INSERT OR IGNORE INTO exposure(profile,token) VALUES(?,?)',
                   [(profile,t) for t in tokens if isinstance(t,str) and t])


def seen(db, profile):
    return {x[0] for x in db.execute('SELECT token FROM exposure WHERE profile=?',(profile,))}


def remember_legacy(tokens, root=ROOT):
    """Bridge existing public preview and simulation events without exposing private IDs."""
    from .private_presets import configured_manifest
    from .russian_catalog import DATABASE
    if configured_manifest(root) and (root/DATABASE).is_file():
        with connect(root, install=True) as db:
            if db.execute('SELECT 1 FROM installation WHERE enabled=1').fetchone():
                mark(db,os.getenv('DLPT_STUDY_PROFILE','local'),tokens)


def previous_exposures(profile, root):
    """Read the application's own local history/checkpoints without rewriting them."""
    known = set()
    for folder in ('sessions','history'):
        for path in (root/'storage'/folder).glob('*.json'):
            try:
                data = json.loads(path.read_bytes())
                data = data.get('session_payload',data)
                if (data.get('profile_id') or 'local') != profile:
                    continue
                for key in ('seen_family_ids','completed_passage_ids','seen_passage_ids'):
                    known.update(data.get(key,[]))
                if data.get('current_passage_id'):
                    known.add(data['current_passage_id'])
            except (OSError, ValueError, TypeError, AttributeError):
                continue
    return known


def voices(r):
    source = r['source']
    names = [source.get('voice'), source.get('speaker'), *source.get('talers',[]), *source.get('askers',[])]
    return {normalized(str(n)) for n in names if n}


def review_item(profile, item, root=ROOT):
    with connect(root) as db:
        row = db.execute('SELECT * FROM items WHERE id=?',(item,)).fetchone()
        r = read(row)
        mark(db,profile,identities_by_item(db)[item])
        text = normalized(row['body'])
        possible = []
        for other,body in db.execute('SELECT id,body FROM items WHERE id<>?',(item,)):
            candidate = normalized(body)
            if min(len(text),len(candidate)) >= .75*max(len(text),len(candidate)):
                match = SequenceMatcher(None, text, candidate, autojunk=False)
                if match.quick_ratio()>.78 and match.ratio()>.78:
                    possible.append(other)
        info = dict(row)
        info['recommendations'] = [json.loads(rec[0]) for rec in db.execute(
            'SELECT data FROM recommendations WHERE item=? ORDER BY rowid',(item,))]
        return info, r, possible, media_bytes(db,root,row['media']) if row['media'] else None


def import_recommendations(path, profile, root=ROOT, source=None):
    """Read the offline teacher HTML exports. Suggestions cannot mutate decisions."""
    data = json.loads(path.read_bytes())
    manifest = ((source or root/SOURCE)/'manifest.json').read_bytes()
    require(digest(manifest)==MANIFEST_HASH, 'Release manifest mismatch')
    feeds = {f['package_id']:f for f in json.loads(manifest)['feeds']}
    reading = isinstance(data,dict)
    entries = data.get('records') if reading else data
    require(isinstance(entries,list) and entries, 'Missing recommendations')
    with connect(root) as db:
        groups = identities_by_item(db)
        count, package, ids = 0, None, set()
        for e in entries:
            item = e['id']
            require(item not in ids, 'Duplicate recommendation')
            ids.add(item)
            row = db.execute('SELECT * FROM items WHERE id=?',(item,)).fetchone()
            r = read(row)
            package = package or row['package']
            require(row['package']==package and row['role']=='evaluation'
                    and reading==(r['skill']=='reading'), 'Review collection mismatch')
            if reading:
                require(data.get('bank_sha256')==feeds[package]['sha256'] and
                        len(entries)==feeds[package]['records'], 'Reading export mismatch')
            require(e.get('sha256')==r['passage' if reading else 'audio']['sha256'], 'Review hash mismatch')
            allowed = {'id','sha256','recommendation','notes','english_rendition_seconds'}
            if reading:
                allowed.update(('picks','reviewer','date','revealed'))
            require(set(e)<=allowed and e['recommendation'] in ('pending','revise','reject','pilot'),
                    'Unknown recommendation fields')
            for key in ('notes','reviewer','date'):
                require(isinstance(e.get(key,''),str) and len(e.get(key,''))<=4000,'Invalid notes')
            timing = e.get('english_rendition_seconds')
            require(timing is None or (not reading and type(timing) in (int,float)
                    and math.isfinite(timing) and timing>0), 'Invalid time')
            picks = e.get('picks',{})
            require(isinstance(picks,dict) and set(picks)<={q['id'] for q in r['questions']}
                    and all(v in list('ABCD') for v in picks.values()),'Invalid option')
            if reading:
                require(type(e.get('revealed',False)) is bool,'Invalid review flag')
            # The offline export has no reliable delivery log. Reserve the full export.
            mark(db,profile,groups[item])
            count += db.execute('INSERT OR IGNORE INTO recommendations(item,profile,data) VALUES(?,?,?)',
                                (item,profile,packed(e))).rowcount
        return count


def decide(profile, item, revision, reviewer, status, notes, checks, timing=None, root=ROOT, related=()):
    require(reviewer.strip() and notes.strip() and len(notes)<=4000, 'Provide a reviewer and notes.')
    require(status in ('approved','needs_revision','rejected','pending'), 'Unknown decision')
    with connect(root) as db:
        row = db.execute('SELECT * FROM items WHERE id=?',(item,)).fetchone()
        r = read(row)
        require(revision==row['revision'], 'Item changed. Reopen it before saving.')
        require(item in seen(db,profile), 'Open this passage first.')
        if row['modality']=='reading':
            timing = None
        if timing is not None:
            require(math.isfinite(timing) and timing>0, 'Enter a positive English rendition time.')
        if status=='approved':
            require(not row['held'], 'This item has an earlier hold. Resolve it at the source first.')
            require(set(checks_for(r)) <= set(checks), 'Complete all required checks before approval.')
            if row['role']!='training':
                require(measure(r,timing)['status'] in ('within limit','unspecified'),
                        'Verify English length and record a compliant full spoken time for listening.')
            if row['media']:
                media_bytes(db,root,row['media'])
        # Manually identified parallels become permanent exposure links. Retain
        # both recordings and their independent editorial decisions.
        for linked in set(related):
            require(linked!=item and db.execute('SELECT 1 FROM items WHERE id=?',(linked,)).fetchone(),
                    'Enter a different item ID from this catalog.')
            db.execute('INSERT OR IGNORE INTO identities(item,token) VALUES(?,?)',(item,linked))
        checks = list(checks) + ['Linked '+linked for linked in sorted(set(related))]
        db.execute('INSERT INTO decisions(item,revision,reviewer,status,notes,checks,timing) VALUES(?,?,?,?,?,?,?)',
                   (item,revision+1,reviewer,status,notes,packed(checks),timing))
        db.execute('UPDATE items SET revision=revision+1,status=?,notes=?,timing=? WHERE id=?',
                   (status,notes,timing,item))


def eligible(row, tier):
    if row['held'] or row['status']!='approved':
        return False
    if tier == EVAL:
        return row['role']=='evaluation' and row['revision']>0
    return tier==TRAIN and (row['role']=='training' or (row['role']=='alternate' and row['revision']>0))


@dataclass
class Run:
    tier: str
    modality: str
    level: str
    limit: int = 1
    estimate: object = None
    used: list = field(default_factory=list)
    speakers: set = field(default_factory=set)
    domains: set = field(default_factory=set)
    skills: set = field(default_factory=set)
    submitted: list = field(default_factory=list)
    ticket: str = ''
    assignment: dict = field(default_factory=dict)
    finished: str = ''

    def __post_init__(self):
        require(self.tier in (TRAIN,EVAL,DRILL) and self.modality in ('reading','listening')
                and self.level in LEVELS and 1<=self.limit<=12, 'Invalid study settings')
        if self.tier==EVAL:
            self.estimate = assessment.initialize(self.modality)


def present(run, record, body, audio=None):
    questions = []
    run.ticket = secrets.token_hex(16)
    run.assignment = {}
    for q in record['questions']:
        choices = list(q['options'])
        if run.tier!=TRAIN and not re.search(r'\b(?:choice|answer|option)\s+[A-D]\b',q['rationale'],re.I):
            random.SystemRandom().shuffle(choices)
        run.assignment[q['id']] = {k:o['id'] for k,o in zip('ABCD',choices)}
        questions.append((q['stem'],[(o['text'],k) for k,o in zip('ABCD',choices)]))
    return dict(text=body if run.modality=='reading' else '', audio=audio, questions=questions)


def assign(run, profile, root=ROOT, prior=(), repeat=None):
    require(not run.ticket and not run.finished and run.tier in (EVAL,TRAIN), 'No next passage available')
    if len(run.used)>=run.limit:
        run.finished = 'Passage limit reached.'
        return
    with connect(root) as db:
        groups = identities_by_item(db)
        prior = {p for p in prior if isinstance(p,str)}
        if run.tier==EVAL:
            prior.update(previous_exposures(profile,root))
        mark(db,profile,prior & set().union(*groups.values()))
        history = seen(db,profile)
        options = []
        for row in db.execute("SELECT * FROM items WHERE status='approved' AND modality=?",(run.modality,)):
            if not eligible(row,run.tier) or row['id'] in run.used:
                continue
            if run.tier==TRAIN and (row['level']!=run.level or (repeat and row['id']!=repeat)):
                continue
            if run.tier==EVAL and groups[row['id']] & history:
                continue
            r = read(row)
            if run.tier==EVAL and voices(r) & run.speakers:
                continue
            rank = (abs(ILR_THETA[row['level']]-ILR_THETA[run.level]), bool(groups[row['id']] & history),
                    r.get('genre') in run.domains, len({target(q) for q in r['questions']} & run.skills),
                    random.random())
            options.append((rank,row,r))
        if not options:
            run.finished = ('No eligible unseen passages remain for this skill.'
                            if run.tier==EVAL else 'No approved training passage at this level.')
            return
        _,row,r = min(options, key=lambda x:x[0])
        audio = media_bytes(db,root,row['media']) if row['media'] else None
        mark(db,profile,groups[row['id']])
        run.used.append(row['id'])
        run.speakers.update(voices(r))
        run.domains.add(r.get('genre'))
        run.skills.update(target(q) for q in r['questions'])
        return present(run,r,row['body'],audio)


def grade(run, profile, answers, root=ROOT, drill=None):
    require(run.ticket and not run.finished, 'No open passage.')
    require(len(answers)==len(run.assignment) and all(a in m for a,m in zip(answers,run.assignment.values())),
            'Answer every question before submitting.')
    with connect(root) as db:
        if run.tier == DRILL:
            r = drill
        else:
            row = db.execute('SELECT * FROM items WHERE id=?',(run.used[-1],)).fetchone()
            require(eligible(row,run.tier), 'Passage withdrawn. Please start again.')
            r = read(row)
        require([q['id'] for q in r['questions']]==list(run.assignment), 'Passage changed.')
        require(not db.execute('SELECT 1 FROM attempts WHERE ticket=?',(run.ticket,)).fetchone(),
                'This passage has already been submitted.')
        level = r['provisional_ilr']
        results = []
        for q,answer in zip(r['questions'],answers):
            selected = run.assignment[q['id']][answer]
            results.append(dict(id=q['id'],selected=selected,correct=selected==q['correct_option_id'],
                                skill=q['skill'],target=target(q) if run.tier!=DRILL else q['skill']))
        db.execute('INSERT INTO attempts(ticket,profile,item,tier,level,modality,results) VALUES(?,?,?,?,?,?,?)',
                   (run.ticket,profile,r['id'],run.tier,level,run.modality,packed(results)))
        if run.tier==EVAL:
            records = [SimpleNamespace(passage_id=r['id'],skill=run.modality,target_ilr=level,
                        is_correct=x['correct'],choices_snapshot=tuple('ABCD')) for x in results]
            run.estimate = assessment.update(run.estimate,records)
            run.level = run.estimate.routing_ilr
            if (len(run.used)>=4 and len(run.estimate.evidence_by_ilr)>=2
                    and run.estimate.standard_error<=.55):
                run.finished = 'Uncertainty target reached across multiple levels.'
        run.submitted.append(results)
        run.ticket = ''
        if len(run.used)>=run.limit and not run.finished:
            run.finished = 'Passage limit reached.'
        # Training and drill reviews are server-rendered only on complete submission.
        if run.tier != EVAL:
            return r,results


def progress(profile,root=ROOT):
    totals = defaultdict(Counter)
    with connect(root) as db:
        for tier,level,skill,results in db.execute('SELECT tier,level,modality,results FROM attempts WHERE profile=?',(profile,)):
            for x in json.loads(results):
                totals[tier,level,skill,x['target']][x['correct']] += 1
    return totals


def recommendation(totals):
    errors = Counter()
    for (tier,level,_,tag),counts in totals.items():
        if tier!=DRILL and tag in TARGETS and counts[False]:
            errors[tag,level] += counts[False]
    return errors.most_common(1)[0][0] if errors else ('Supporting details','1+')


def guard_drill(draft, root=ROOT):
    """Local, post-generation rejection only. Never send a match to a provider."""
    proposed = normalized(draft['body'])
    with connect(root) as db:
        for row in db.execute("SELECT body FROM items WHERE role='evaluation'"):
            body = normalized(row[0])
            match = SequenceMatcher(None, proposed, body, autojunk=False)
            if (body in proposed or proposed in body or
                    (match.quick_ratio()>.75 and match.ratio()>.75)):
                raise ValueError('Exercise overlaps reserved material')
