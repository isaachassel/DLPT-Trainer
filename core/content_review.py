"""Local maintainer review decisions with stale-edit protection and an audit trail.

The public teacher preview never exposes these mutating callbacks. Review approval
does not publish content; building a local snapshot is a separate explicit action.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from threading import RLock
import shutil
from .constants import ILR_THETA
from .preset_bank import ROOT, Review, ContentPackage, read_package, write_package, validate_item, local_asset

LOCK=RLock()
STATES=('draft','pending_review','approved_practice','approved_diagnostic','needs_revision','retired')


def revision(item):
    return sha256(item.model_dump_json().encode()).hexdigest()


def save_decision(path, item_id, expected_revision, reviewer, status, level, notes,
                  reuse_attested=False, measurement_attested=False, listening_format='unknown',
                  english_rendition_seconds=None, content_authenticity=None):
    if not reviewer.strip() or not notes.strip() or status not in STATES:
        raise ValueError('Named reviewer, review state and notes are required')
    with LOCK:
        package=read_package(path)
        item=next(i for i in package.items if i.id==item_id)
        if revision(item)!=expected_revision:
            raise ValueError('This item changed. Reopen it before saving your review.')
        before=item.model_dump(mode='json')
        if status in {'approved_practice','approved_diagnostic'} and not reuse_attested:
            raise ValueError('Approval requires source, rights, language, questions and audio review attestation')
        if status=='approved_diagnostic' and not measurement_attested:
            raise ValueError('Diagnostic approval also requires explicit measurement review, including unresolved English timing or an explained exception')
        if level not in ILR_THETA: raise ValueError('Invalid ILR level')
        item.passage.target_ilr=level
        item.passage.provisional_difficulty=ILR_THETA[level]
        for q in item.questions:
            q.target_ilr=level;q.provisional_difficulty=ILR_THETA[level]
        item.passage.listening_format=listening_format
        item.passage.english_rendition_seconds=english_rendition_seconds
        if content_authenticity:
            item.passage.authenticity=content_authenticity
        item.passage.status='retired' if status=='retired' else 'active'
        item.passage.provenance['diagnostic_eligible']='true' if status=='approved_diagnostic' else 'false'
        now=datetime.now(timezone.utc).isoformat()
        item.review=Review(status=status,reviewer=reviewer.strip(),reviewed_at=now,notes=notes.strip(),
            reuse_attested=reuse_attested,measurement_attested=measurement_attested)
        # Model copies and field edits must pass whole-item relationship validation.
        package=ContentPackage.model_validate(package.model_dump())
        validate_item(item,path.parent)
        directory=path.parent/'reviews'/item.id;directory.mkdir(parents=True,exist_ok=True)
        entry=directory/f'{len(list(directory.glob("*.json")))+1:06d}.json'
        with entry.open('x',encoding='utf-8') as f:
            json.dump(dict(before=before,after=item.model_dump(mode='json'),reviewer=reviewer,
                reviewed_at=now,published=False),f,ensure_ascii=False,indent=2)
        write_package(path,package)
        return item


def build_local_snapshot(root=ROOT):
    """Merge only explicitly approved diagnostics; apply later revocations too."""
    manifest=root/'data/assessment/bank.json'
    with LOCK:
        active={i.id:i for i in read_package(manifest).items}
        for path in sorted((root/'data/content_packs').glob('*/package.json')):
            # Only the designated authentic review packs participate; legacy generation
            # workspaces must not revoke the independently approved bundled bank.
            from .teacher_preview import SOURCE_PACKS
            if path.parent.name not in SOURCE_PACKS: continue
            for original in read_package(path).items:
                if original.review.status!='approved_diagnostic':
                    active.pop(original.id,None);continue
                if not original.review.measurement_attested:
                    raise ValueError('Measurement review is required')
                validate_item(original,path.parent)
                item=original.model_copy(deep=True)
                if item.audio:
                    src=local_asset(path.parent,item.audio.path)
                    name=f'data/assessment/audio/{item.audio_sha256}.mp3'
                    dest=root/name;dest.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(src,dest);item.audio.path=name
                active[item.id]=item
        snapshot=ContentPackage(items=list(active.values()))
        for item in snapshot.items: validate_item(item,root)
        write_package(manifest,snapshot)
        return len(snapshot.items)
