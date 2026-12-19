"""Read the existing ALES dialogues as an optional supplement, outside simulation."""
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from core.private_presets import PRIVATE_DIR
from core.russian_catalog import ROOT

DIRECTORY = ROOT/PRIVATE_DIR/'ales-supplement'


@lru_cache(maxsize=1)
def index(directory=DIRECTORY):
    records = json.loads((directory/'audio.json').read_bytes())['recordings']
    rows = json.loads((directory/'passages.json').read_bytes())['passages']
    if len(rows)!=119 or sum(len(r['targets']) for r in rows)!=474 or set(records)!={r['id'] for r in rows}:
        raise ValueError('Incomplete ALES bank')
    return {r['id']:(r,records[r['id']]) for r in rows}


def record(pid, skill, directory=DIRECTORY):
    r,meta = index(directory)[pid]
    raw = b''
    if skill=='listening':
        raw = (directory/Path(meta['path']).name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=meta['sha256']:
            raise ValueError('Changed ALES audio')
    questions = []
    for q in r['targets']:
        options = [q['meaning'],*q['distractors']]
        if len(set(options))!=4:
            raise ValueError('Incomplete ALES question')
        questions.append(dict(id=q['id'],stem=q['prompt'],correct_option_id='A',skill='Vocabulary',
            options=[dict(id=k,text=v) for k,v in zip('ABCD',options)],evidence_ru=q['evidence'],
            rationale=q['explanation']))
    return dict(id=pid,provisional_ilr='ALES',audio={'duration_seconds':meta['duration_seconds']},
                body='\n'.join(t['speaker']+' · '+t['text'] for t in r['turns']),
                questions=questions),raw
