"""Private source identity, versioned content, exposure and derived score policy."""
from collections import defaultdict
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit, urlunsplit

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from core import russian_catalog as cat, russian_study as study, news_sprint as news
from .models import SourceVersion, Exposure, Ruling, Validation, PassageLog

SLS = 'ru-sls-langnet-qhrwp4'
PROFESSIONAL = 'professional'
PASSED = 'passed'
EXCLUDED = {'CONFIRMED_DEFECTIVE','CORRECTED','RETIRED'}


def fingerprint(data):
    return cat.digest(cat.packed(data).encode())


def body(r):
    return r.get('body') or r.get('transcript',{}).get('text') or r.get('passage',{}).get('text','')


def publication_keys(url):
    u = urlsplit(url)
    if u.hostname not in ('commons.wikimedia.org', 'ru.wikipedia.org', 'ru.wikivoyage.org'):
        return set()
    return {'public-url:' + u.hostname + unquote(u.path).rstrip('/').replace('_', ' ').casefold()}


def public_allocations():
    # An append-only ledger independent of the current public manifest.
    path = Path(__file__).resolve().parents[1] / 'data/specs/public_allocations.json'
    allocated = set()
    for pid, row in json.loads(path.read_bytes()).items():
        allocated.update([pid, row['family'], *row['tokens']])
        allocated.update(publication_keys(row['source']))
        if row['original_sha256']:
            allocated.add('original:' + row['original_sha256'])
    return frozenset(allocated)


PUBLIC_TEST = public_allocations()


def tokens(r, extra=()):
    values = {r['id'],r.get('source_passage_id'),r.get('exposure_family_id'),*extra}
    text = cat.normalized(body(r))
    if text:
        values.add('text:'+cat.digest(text.encode()))
        # Winnowing anchors are independent of an excerpt's offset in its parent.
        windows=[text[i:i+64] for i in range(len(text)-63)]
        for span in {min(windows[i:i+17]) for i in range(len(windows)-16)}:
            values.add('span:'+cat.digest(span.encode()))
    if r.get('audio',{}).get('sha256'):
        values.add('mp3:'+r['audio']['sha256'])
    src = r.get('source',{})
    if src.get('original_sha256'):
        values.add('original:' + src['original_sha256'])
    for k in ('url','audio_url','source_media_url'):
        if src.get(k) and 'fsi-languages.yojik.eu' not in src[k]:
            values.update(publication_keys(src[k]))
            u = urlsplit(src[k])
            values.add('url:'+urlunsplit((u.scheme.lower(),u.netloc.lower(),u.path.rstrip('/'),u.query,'')))
    return sorted(t for t in values if t)


def versions():
    return SourceVersion.objects.all().defer('record')


def closure(seed, groups):
    seen = set(seed)
    pending = [set(g) for g in groups]
    while True:
        left = []
        for group in pending:
            if seen & group:
                seen.update(group)
            else:
                left.append(group)
        if len(left)==len(pending):
            return seen
        pending = left


def seen_tokens(user, groups=None):
    prior = set()
    for pid,family in PassageLog.objects.filter(activity__user=user).values_list('passage','family'):
        prior.update((pid,family))
    for pid,family,links in Exposure.objects.filter(user=user).values_list('content','family','tokens'):
        prior.update([pid,family,*links])
    prior.discard('')
    return closure(prior,groups if groups is not None else list(versions().values_list('tokens',flat=True)))


def observe(user, pid, family, kind, *, attempt=None, version='', links=(), plays=0):
    fields = dict(user=user,attempt=attempt,content=pid,family=family or pid,version=version,
                  activity=attempt.mode if attempt else 'preview',kind=kind)
    row = Exposure.objects.filter(**fields).first()
    if row:
        row.last = timezone.now()
        row.plays += plays
        row.tokens = sorted(set(row.tokens).union(links))
        row.save(update_fields=['last','plays','tokens'])
    else:
        Exposure.objects.create(**fields,plays=plays,tokens=list(links))


def track(a, log, kind, plays=0, links=()):
    observe(a.user,log.passage,log.family,kind,attempt=a,version=version_for(log,a),
            links=links,plays=plays)


def version_for(log,a=None):
    a = a or log.activity
    v = a.state.get('versions',{}).get(log.passage)
    if v:
        return v
    # Old immutable IDs have no content revision. Do not attach the current key.
    if a.mode=='drill':
        r = a.state.get('exercise') or a.state.get('exercises',{}).get(log.passage)
        if r:
            return drill_hash(r)
    return 'legacy:'+cat.digest(log.passage.encode())[:56]


def drill_hash(r):
    return fingerprint({k:v for k,v in r.items() if k not in ('sound','recording','audio_sha256','validation')})


def rulings():
    return {(v,q):s for v,q,s in Ruling.objects.order_by('pk').values_list('version','question','status')}


def valid_results(log, decisions=None, *, trusted=False):
    decisions = decisions if decisions is not None else rulings()
    ver = version_for(log)
    return [s for s in log.results if decisions.get((ver,s.get('question',''))) not in EXCLUDED
            and (not trusted or s.get('validation_status') in (PASSED,PROFESSIONAL)
                 )]


def sls_record(row):
    r = study.read(row)
    src = r['source']
    n = src['exercise_number']
    cat.require(row['package']==SLS and study.eligible(row,study.TRAIN)
        and r['source_eligibility_at_import']['diagnostic_eligible'] is True
        and r['source_approval']=='preapproved_as_reported_by_project_owner'
        and n!=22 and src['source_level']==row['level'] and bool(src['attribution'])
        and row['body']==body(r) and bool(body(r).strip()),'SLS source or approval mismatch')
    qs = r['questions']
    cat.require(len(qs)==3 and len({q['id'] for q in qs})==3,'Missing original questions')
    for i,q in enumerate(qs,1):
        options = q['options']
        key = q['correct_option_id']
        exception = n==65 and i==3 and q['key_basis']=='written_feedback_only' and q['source_marked_option_id'] is None
        cat.require(q['id'] and q['stem'].strip() and q['source_stem'].strip() and q['rationale']
            and q['source_position']==i and q['scoring_enabled'] and q['review_status']=='source_approved'
            and [o['id'] for o in options]==list('ABCD') and key in list('ABCD')
            and len({o['text'].strip().casefold() for o in options if o['text'].strip()})==4
            and (q['source_marked_option_id']==key or exception),'Invalid original SLS mapping')
    return r


def snapshot(r,collection,role,*,status='pending',active=False,extra=()):
    ver = fingerprint(r)
    obj,created = SourceVersion.objects.get_or_create(digest=ver,defaults=dict(
        content=r['id'],family=r.get('exposure_family_id') or r.get('source_passage_id') or r['id'],
        collection=collection,role=role,skill=r['skill'],level=r['provisional_ilr'],record=r,
        tokens=tokens(r,extra),audio=r.get('audio',{}).get('sha256',''),status=status,active=active))
    if not created and (obj.collection!=collection or obj.role!=role):
        raise ValueError('Existing content has a different allocation.')
    if not created and extra:
        obj.tokens=sorted(set(obj.tokens).union(tokens(r,extra)))
        obj.save(update_fields=['tokens'])
    return obj


@transaction.atomic
def sync_private():
    """Project locally verified originals without changing the instructor database."""
    if not settings.PRIVATE_TRAINING or not (cat.ROOT/cat.DATABASE).is_file():
        return
    native = cat.ROOT / cat.SLS_MANIFEST
    originals = {p['id']:p for p in json.loads(native.read_bytes())['items']} if native.is_file() else {}
    with cat.connect(news_only=True) as db:
        links = study.identities_by_item(db)
        SourceVersion.objects.filter(collection=SLS).update(active=False)
        for row in db.execute('SELECT * FROM items WHERE package=?',(SLS,)):
            try:
                r=sls_record(row)
                if originals:
                    item=originals[r['id']]
                    cat.require(item['authoring_record']['questions']==r['questions']
                        and item['audio_sha256']==row['media'] and item['passage']['status']=='active'
                        and item['review']['status'] in ('approved','approved_diagnostic')
                        and all(q['status']=='active' for q in item['questions']),'Mismatch with instructor archive')
                cat.media_bytes(db,cat.ROOT,row['media'])
                obj=snapshot(r,SLS,'simulation',status=PROFESSIONAL,extra=links.get(row['id'],()))
                if obj.status==PROFESSIONAL:
                    SourceVersion.objects.filter(pk=obj.pk).update(active=True)
            except (KeyError,ValueError,TypeError,IndexError,OSError,AttributeError) as err:
                Validation.objects.get_or_create(version=row['digest'],question=row['id'],status='quarantined',
                    defaults={'detail':{'issue':str(err)[:180]}})
        for row in db.execute('SELECT * FROM news_clips WHERE package=?',(news.PACKAGE,)):
            r = json.loads(row['raw'])
            cat.require(cat.digest(row['raw'].encode())==row['digest'],'News integrity mismatch')
            r.update(skill='listening',provisional_ilr=r['training_target'],exposure_family_id=r['source_passage_id'])
            snapshot(r,news.PACKAGE,'archive',status='retired')
        for row in db.execute("SELECT * FROM items WHERE role!='training'"):
            # Keep review material outside the portal. Persist identifiers only.
            if row['id'] in links:
                SourceVersion.objects.get_or_create(digest=row['digest'],defaults=dict(
                    content=row['id'],family=json.loads(row['raw'])['exposure_family_id'],
                    collection=row['package'],role='reserved',skill=row['modality'],level=row['level'],
                    record={},tokens=sorted(links[row['id']])))


def available(user,role,*,repeat=False):
    if not settings.PRIVATE_TRAINING:
        return []
    groups = list(versions().values_list('tokens',flat=True))
    blocked = set() if user is None or repeat and role=='assessment' else seen_tokens(user,groups)
    if role=='assessment':
        protected = versions().filter(role__in=('simulation','archive','reserved')).values_list('tokens',flat=True)
        blocked.update(closure(PUBLIC_TEST.union(v for g in protected for v in g),groups))
    decisions=rulings()
    result=[]
    assigned=set()
    for v in SourceVersion.objects.filter(role=role,active=True).order_by('content'):
        if blocked.intersection(v.tokens) or fingerprint(v.record)!=v.pk:
            continue
        if any(decisions.get((v.pk,q['id'])) in EXCLUDED for q in v.record['questions']):
            continue
        if role=='simulation':
            if v.status!=PROFESSIONAL:
                continue
        elif not validated(v):
            continue
        # Collapse related editions only when the chosen record has a bridge
        # to another group. Do not construct the entire graph for each row.
        if not assigned:
            index=defaultdict(list)
            for n,g in enumerate(groups):
                for t in g:
                    index[t].append(n)
        pending=list(v.tokens)
        while pending:
            for n in index[pending.pop()]:
                if n not in assigned:
                    assigned.add(n)
                    pending.extend(groups[n])
                    blocked.update(groups[n])
        result.append(v)
    return result


def validated(v):
    if v.status!=PASSED or fingerprint(v.record)!=v.pk:
        return False
    from .quality import STANDARD
    passed=set(Validation.objects.filter(version=v.pk,status=PASSED,detail__policy=STANDARD).values_list('question',flat=True))
    return bool(v.record['questions']) and all(q['id'] in passed for q in v.record['questions'])


def media(v):
    if not v.audio:
        return b''
    if v.collection==SLS:
        with cat.connect(news_only=True) as db:
            return cat.media_bytes(db,cat.ROOT,v.audio)
    data=(settings.RECORDING_DIR/('source-'+v.audio+'.mp3')).read_bytes()
    cat.require(cat.digest(data)==v.audio,'Media integrity mismatch')
    return data


def current(v):
    if v.role == 'assessment' and PUBLIC_TEST.intersection(closure(
            v.tokens, versions().values_list('tokens', flat=True))):
        return False
    if not v.active or fingerprint(v.record)!=v.pk:
        return False
    if v.collection==SLS:
        with cat.connect(news_only=True) as db:
            row=db.execute("SELECT * FROM items WHERE id=?",(v.content,)).fetchone()
            if not row or fingerprint(sls_record(row))!=v.pk:
                return False
    elif not validated(v):
        return False
    decisions=rulings()
    return not any(decisions.get((v.pk,q['id'])) in EXCLUDED for q in v.record['questions'])


def inventory(user):
    result=[]
    for role in ('simulation','assessment'):
        counts=defaultdict(lambda:[0,0,0])
        for v in available(user,role):
            item=counts[v.level]
            item[0 if v.skill=='reading' else 1]+=1
            item[2]+=len(v.record['questions'])
        for level,(reading,listening,questions) in sorted(counts.items()):
            result.append(dict(role=role,level=level,reading=reading,listening=listening,questions=questions))
    return result
