"""Record a named teacher's decision locally; never promotes diagnostic content."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core.preset_bank import read_package


def record_decision(package_path,item_id,reviewer,decision,notes):
    if decision not in {'approved_for_pilot','changes_requested','rejected'} or not reviewer.strip() or not notes.strip():
        raise ValueError('Named reviewer, decision and review notes required')
    item=next((i for i in read_package(package_path).items if i.id==item_id),None)
    if item is None:
        raise ValueError('Item not found')
    directory=package_path.parent/'reviews'/item_id
    directory.mkdir(parents=True,exist_ok=True)
    entries=sorted(directory.glob('*.json'))
    prior=sha256(entries[-1].read_bytes()).hexdigest() if entries else None
    entry={'item_id':item_id,'version':item.content_version,'content_sha256':sha256(item.model_dump_json().encode()).hexdigest(),
        'reviewer':reviewer,'decision':decision,'notes':notes,'reviewed_at':datetime.now(timezone.utc).isoformat(),
        'prior_decision_sha256':prior,'diagnostic_promotion':False}
    destination=directory/f'{len(entries)+1:06d}.json'
    with destination.open('x',encoding='utf-8') as f:
        json.dump(entry,f,ensure_ascii=False,indent=2)
    return destination


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package',type=Path,required=True)
    p.add_argument('--item',required=True)
    p.add_argument('--reviewer',required=True)
    p.add_argument('--decision',choices=['approved_for_pilot','changes_requested','rejected'],required=True)
    p.add_argument('--notes',required=True)
    a=p.parse_args()
    print(record_decision(a.package,a.item,a.reviewer,a.decision,a.notes))
