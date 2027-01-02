"""Offline, private package staging. No uploads or external models."""
from pathlib import Path
import json
from urllib.parse import urlsplit
from django.conf import settings
from django.db import transaction

from core.russian_catalog import digest, require, local_asset
from core.russian_study import LEVELS
from . import quality, integrity, drills
from .models import SourceVersion, Validation


def compose(r):
    """Expand optional fact-based designs into stable choices before blind export."""
    facts={f['id']:f for f in r['facts']}
    for i,q in enumerate(r['questions']):
        if 'design' not in q:
            continue
        stems=quality.STEMS[q['question_type']]
        q.setdefault('stem',stems[i%len(stems)])
        opts=[]
        for letter,d in zip('ABCD',q.pop('design'),strict=True):
            fact=facts[d['fact_id']]
            text=d.get('paraphrase',fact['interpretation'])
            option=dict(id=letter,text=text,fact_ids=[fact['id']])
            if letter!=q['correct_option_id']:
                require(text!=fact['interpretation'],'Unmodified distractor')
                option['distractor_type']=d['distractor_type']
                if d.get('secondary_distractor_type'):
                    option['secondary_distractor_type']=d['secondary_distractor_type']
            else:
                q['evidence_ru']=fact['quote_ru']
            opts.append(option)
        q['options']=opts


def stage(r,directory):
    require(r['skill'] in ('reading','listening') and r['language']=='ru'
            and (r['provisional_ilr'] in LEVELS or r['provisional_ilr']=='ALES'),'Bad language, skill or level')
    require(r['id'].strip() and r['exposure_family_id'].strip() and r['questions'] and
            len({q['id'] for q in r['questions']})==len(r['questions'])<=12,'Bad identifiers')
    role=r['activity']
    collection=r['source_collection']
    require(role in ('drill','assessment') and collection not in (integrity.SLS,integrity.news.PACKAGE),
            'Protected collection')
    require(not r['id'].startswith(('ru-sls-','ru-news01-')),'Reserved identifier')
    require(r['source']['rights_status']=='cleared_private' and r['source']['attribution'].strip(),
            'Rights and attribution must be recorded')
    if role=='assessment':
        require(bool(integrity.body(r).strip()) and (r['skill']!='reading' or r.get('body','').strip())
                and not (r['skill']=='listening' and r.get('body') and r['body']!=r['transcript']['text']),
                'Use one canonical reading text or transcript')
        require(r['source']['origin']==('example' if collection=='example_only' else 'independent')
            and urlsplit(r['source']['url']).scheme=='https'
            and urlsplit(r['source']['url']).hostname and r['english_translation'].strip(),'Independent source required')
    if collection=='independent_news':
        require(role=='assessment' and r['skill']=='listening' and len(r['questions'])==2 and
            r['estimated_wpm']>0 and r['ambient_category'] and r['reporting_style'] and r['environment'],
            'News metadata missing')
    compose(r)
    if r['skill']=='listening' and role=='assessment':
        info=r['audio']
        data=local_asset(directory,info['path']).read_bytes()
        require(digest(data)==info['sha256'] and info['duration_seconds']>0 and r['transcript']['verified'] is True
                and (data.startswith(b'ID3') or data[:1]==b'\xff'),'Unverified audio or transcript')
        for q in r['questions']:
            require(q.get('evidence') and q['evidence_ru'] in [e['quote_ru'] for e in q['evidence']]
                and all(0<=e['start_seconds']<e['end_seconds']<=info['duration_seconds']
                and e['quote_ru'] in integrity.body(r) for e in q['evidence']),'Timestamp mismatch')
        settings.RECORDING_DIR.mkdir(exist_ok=True,parents=True)
        file=settings.RECORDING_DIR/('source-'+info['sha256']+'.mp3')
        if not file.exists():
            with file.open('xb') as out:
                out.write(data)
        require(digest(file.read_bytes())==info['sha256'],'Damaged private audio')
    if role=='drill':
        require(len(r['questions'])==1 and r.get('body') and not r.get('recording') and not r.get('sound'),
                'Supply one drill question and a script only')
    blocked=integrity.versions().filter(role__in=('simulation','archive','reserved'))
    relations=integrity.closure(integrity.tokens(r),list(integrity.versions().values_list('tokens',flat=True)))
    require(not any(relations.intersection(v.tokens) for v in blocked),'Overlaps protected collection')
    existing=SourceVersion.objects.filter(content=r['id']).first()
    require(not existing or (existing.role==role and existing.collection==collection and
                              existing.family==r['exposure_family_id']),'Cannot change the identity of an existing item')
    v=integrity.snapshot(r,collection,role)
    for q in r['questions']:
        try:
            require(q['skill'] in drills.TARGETS,'Unknown focus')
            quality.structure(r,q,drill=role=='drill')
        except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:
            Validation.objects.create(version=v.pk,question=q['id'],status='quarantined',detail={'issue':str(e)[:120]})
            SourceVersion.objects.filter(pk=v.pk).update(status='quarantined',active=False)
            raise
    return v


def blind_export(v):
    return [dict(ticket=integrity.fingerprint([v.pk,q['id']]),**quality.blind_input(v.record,q))
            for q in v.record['questions']]


def approve(v,answers,edits):
    require(v.role in ('assessment','drill') and v.status in ('pending','passed'),'Not a pending internal item')
    require(v.collection!='example_only','Training examples cannot be released')
    require(integrity.fingerprint(v.record)==v.pk,'Stale version')
    for q in v.record['questions']:
        ticket=integrity.fingerprint([v.pk,q['id']])
        require(ticket in answers and ticket in edits,'Missing independent response or stale version')
        answer,edit=answers[ticket],edits[ticket]
        require(answer['reviewer'].strip() and edit['reviewer'].strip()
                and answer['reviewer'].strip().casefold()!=edit['reviewer'].strip().casefold()
                and edit['rights_checked'] is True and edit['media_checked'] is True,
                'Separate reviewers and release checks required')
        quality.validate(v.record,q,v.pk,lambda _:answer['result'],lambda _:edit['result'],drill=v.role=='drill')
        Validation.objects.get_or_create(version=v.pk,question=q['id'],status='signoff',
            defaults={'detail':{'solver':answer['reviewer'],'editor':edit['reviewer'],
                                'rights_checked':edit['rights_checked'],'media_checked':edit['media_checked']}})
    with transaction.atomic():
        SourceVersion.objects.filter(content=v.content,active=True).exclude(pk=v.pk).update(active=False,status='superseded')
        v.active=True
        v.status=integrity.PASSED
        v.save(update_fields=['active','status'])
