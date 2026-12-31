"""Content-only handoff from the full, reviewed catalog to a trusted private bucket."""
import base64
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from django.conf import settings
from django.db import transaction

from core.russian_catalog import digest, require
from . import integrity, intake, quality, weekly_review
from .models import SourceVersion, Validation

MAX_BYTES = 48 * 1024 * 1024


def check_record(r):
    require(settings.PRIVATE_TRAINING and r['activity']=='assessment' and r['skill']=='listening'
            and r['source_collection'] in ('independent_news','independent_listening')
            and r['source']['origin']=='independent' and r['source']['rights_status']=='cleared_private'
            and not r['source'].get('fixture_only') and not r['audio'].get('synthetic')
            and r['transcript']['verified'] is True and len(r['questions'])==2,
            'Expected two reviewed independent listening questions')
    for k in ('id','exposure_family_id','source_passage_id'):
        require(not r.get(k,'').lower().startswith(('ru-ev','ru-sls','ru-news01','example-','ru-pilot',
                                                    'ru-rev26','ru-expand','ales_')), 'Reserved source')
    require(re.fullmatch(r'audio/[a-zA-Z0-9_-]+\.mp3',r['audio']['path']), 'Invalid audio path')


def check_reservation(item):
    if item['record'].get('weekly_only'):
        require('weekly_review' in item and weekly_review.Review.model_validate(item['weekly_review']).passes(),
                'Missing passing weekly approval')


def export_batch(records,directory):
    """Reconstruct the tickets only from successful exact-version reviews."""
    require(settings.LOCAL and records and integrity.versions().filter(role='reserved').exists(),
            'Export from the full local catalog only')
    eligible={v.pk:v for v in integrity.available(None,'assessment')}
    items=[]
    for r in records:
        check_record(r)
        v=eligible.pop(integrity.fingerprint(r),None)
        require(v and integrity.current(v),'Missing, duplicate or excluded approval')
        answers,edits={},{}
        for q in v.record['questions']:
            rows=Validation.objects.filter(version=v.pk,question=q['id'])
            passed=rows.get(status='passed',detail__policy=quality.STANDARD).detail
            sign=rows.get(status='signoff').detail
            ticket=integrity.fingerprint([v.pk,q['id']])
            answers[ticket]=dict(reviewer=sign['solver'],result=passed['blind'])
            edits[ticket]=dict(reviewer=sign['editor'],result=passed['editor'],
                               rights_checked=sign['rights_checked'],media_checked=sign['media_checked'])
        item=dict(record=r,answers=answers,edits=edits,
                  mp3=base64.b64encode(integrity.media(v)).decode('ascii'))
        decision=weekly_review.decisions().filter(version=v.pk).first()
        if decision:
            item['weekly_review']=decision.detail['review']
        check_reservation(item)
        items.append(item)
    data=json.dumps(dict(schema='listening-1',items=items),ensure_ascii=False,sort_keys=True).encode()
    require(len(data)<=MAX_BYTES,'Split the batch before export')
    name='listening-'+digest(data)+'.json'
    with (directory/name).open('xb') as f:
        f.write(data)
    return name


@transaction.atomic
def install_batch(path):
    require(settings.PRIVATE_TRAINING and path.stat().st_size<=MAX_BYTES,'Invalid private batch')
    raw=path.read_bytes()
    require(path.name=='listening-'+digest(raw)+'.json','Incomplete or changed batch')
    data=json.loads(raw)
    require(data['schema']=='listening-1' and data['items'],'Missing listening records')
    added=0
    with TemporaryDirectory() as tmp:
        directory=Path(tmp)
        (directory/'audio').mkdir()
        for item in data['items']:
            r=item['record']
            check_record(r)
            check_reservation(item)
            previous=SourceVersion.objects.filter(content=r['id'])
            if previous.exists():
                # Never supersede a version, undo retirement or change a local decision.
                existing=previous.filter(pk=integrity.fingerprint(r)).first()
                require(existing,'Conflicting version')
                if 'weekly_review' in item and integrity.current(existing):
                    weekly_review.record(existing,item['weekly_review'])
                continue
            audio=base64.b64decode(item['mp3'],validate=True)
            require(digest(audio)==r['audio']['sha256'],'Changed audio')
            (directory/r['audio']['path']).write_bytes(audio)
            v=intake.stage(r,directory)
            intake.approve(v,item['answers'],item['edits'])
            if 'weekly_review' in item:
                weekly_review.record(v,item['weekly_review'])
            added+=1
    return added


def install_pending(bucket, installed=None):
    """Only inspect the administrator's private mount, never GitHub submissions."""
    added = 0
    for path in sorted(bucket.glob('listening-*.json')):
        if not re.fullmatch(r'listening-[0-9a-f]{64}\.json',path.name):
            continue
        if installed is not None and path.name in installed:
            continue
        try:
            count=install_batch(path)
        except (ValueError,TypeError,KeyError,AttributeError,IndexError,OSError,OverflowError,RecursionError):
            print('Rejected listening batch',path.stem[:22],flush=True)
        else:
            if installed is not None:
                installed.add(path.name)
            added += count
            print('Listening batch',path.stem[:22],'added',count,flush=True)
    return added
