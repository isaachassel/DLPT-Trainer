"""Import the restricted SLS 1.1.0 feed into a separate, Git-ignored local preset bank.

Never fetch media, generate speech, import the held instructor record, or write
the public assessment manifest. Run the supplied validator separately after review.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.constants import ILR_THETA
from core.models import AudioAsset, GenerationMetadata, PassageItem, QuestionItem
from core.preset_bank import (ContentItem, ContentPackage, Review, Recording,
                             SOURCE_REVIEW_EXCEPTIONS, local_asset, read_package,
                             validate_item, write_package)
from core.private_presets import SLS_AUDIO, SLS_MANIFEST
from core.storage import atomic_write_text
from core.validation import content_hash, target_unit_count, validate_passage, validate_question
from scripts.import_listening_review import decode_duration

APPROVAL = 'preapproved_as_reported_by_project_owner'
LICENSE = 'Permission reported by project owner; authorized trainer use only; no public redistribution'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def convert_item(r):
    """Preserve source fields exactly; do not infer topic, speaker count or evidence."""
    src, a, t = r['source'], r['audio'], r['transcript']
    pid, level = r['id'], r['provisional_ilr']
    require(r['language'] == 'ru' and r['skill'] == 'listening', 'Expected Russian listening')
    require(level in {'2', '2+', '3'} and src['source_level'] == level, 'Source level mismatch')
    require(src['exercise_number'] != 22 and a['path'], 'Held item cannot be enabled')
    require(r['review_status'] == 'approved' and r['source_approval'] == APPROVAL
            and r['diagnostic_eligible'] is True and r['practice_eligible'] is True, 'Source approval missing')
    require(src['license'] == 'permission_reported_by_project_owner', 'Unsupported rights contract')
    require(re.fullmatch(r'[A-Za-z0-9]+', src['widget_code'])
            and pid == 'ru-sls-qhrwp4-' + src['widget_code'].lower(), 'Stable widget ID mismatch')
    require(r['english_translation'] is None and r['english_word_count'] is None
            and t['cues'] == [] and a['format'] == 'unclassified', 'Source contract changed; review required')
    require(isinstance(t['text'], str) and len(t['text']) > 200, 'Transcript missing')
    require(a['origin'] == 'source_recording' and a['technical_decode_status'] == 'pass'
            and math.isfinite(a['original_duration_seconds']) and a['original_duration_seconds'] > 0,
            'Invalid original recording duration')
    require(re.fullmatch('[0-9a-f]{64}', a['sha256']), 'Invalid audio checksum')
    meta = GenerationMetadata(provider='instructor supplied', model='original source',
        prompt_version='sls-source-1.1.0', generated_at=datetime.fromisoformat(src['retrieved_on']).replace(tzinfo=timezone.utc))
    questions = []
    require(len(r['questions']) == 3, 'Each testlet must have three questions')
    for n, q in enumerate(r['questions'], 1):
        require(q['id'] == f'{pid}-q{n}' and q['source_position'] == n, 'Stable question ID mismatch')
        require(q['scoring_enabled'] is True and q['review_status'] == 'source_approved', 'Question is not approved')
        require([o['id'] for o in q['options']] == list('ABCD'), 'Stable option IDs must be A-D')
        require(q['evidence'] == [] and q['evidence_status'] == 'source_explanations_only_no_cue_alignment',
                'Unexpected aligned evidence; review source contract')
        key = q['correct_option_id']
        require(key in 'ABCD' and len(key) == 1, 'Invalid source answer')
        marked = q['source_marked_option_id']
        if (src['exercise_number'], n) == (65, 3):
            # The source explanation below is authoritative for the missing marker.
            require(marked is None, 'Exception 65 III has an unexpected source marker')
        else:
            require(marked == key, 'Source marker conflicts with answer')
        require([k for k, v in q['option_rationales'].items() if v.lower().startswith('correct')] == [key],
                'Source reasoning conflicts with answer')
        questions.append(QuestionItem(id=q['id'], passage_id=pid, stem_en=q['stem'],
            choices={o['id']: o['text'] for o in q['options']}, correct_key=key,
            rationale_en=q['rationale'], evidence_ru='', question_type='listening comprehension',
            comprehension_skill=q['skill'], option_rationales=q['option_rationales'],
            source_feedback=q['source_feedback'], key_basis=q['key_basis'], evidence_status=q['evidence_status'],
            target_ilr=level, provisional_difficulty=ILR_THETA[level], generation=meta,
            answer_position_metadata={'preserve_source_order': True, 'shuffle_map': {k:k for k in 'ABCD'},
                'source_stem': q['source_stem'], 'source_position': n, 'source_marked_option_id': marked}))
    digest = content_hash(t['text'])
    provenance = dict(source_title=src['title'], source_publisher=src['publisher'],
        source_original_url=src['url'], source_collection_url=src['collection_url'],
        source_widget_id=src['widget_code'], source_exercise_number=str(src['exercise_number']),
        source_approval=APPROVAL, approval_basis='Dr. Zhang permission and diagnostic approval reported by Isaac Hassel.',
        source_level_basis=r['level_basis'], source_level=level, source_license_basis=LICENSE,
        attribution=src['attribution'], pack_id='ru-sls-langnet-qhrwp4',
        distribution_scope='authorized_trainer_only', diagnostic_eligible='true', practice_eligible='true',
        measurement_exception='Source approval retained unchanged; English rendition and speaker classification unresolved.',
        selection='Complete supplied original recording and transcript.', modifications='None; original source order retained.',
        question_authorship='Original supplied SLS / Langnet questions and explanations, unchanged.')
    passage = PassageItem(id=pid, family_id='sls-widget-' + src['widget_code'].lower(),
        language='ru', skill='listening', target_ilr=level, provisional_difficulty=ILR_THETA[level],
        genre='source recording', topic='Unclassified SLS source', subtopic='',
        orientation_en='Listen to the Russian recording and answer the three questions in English.',
        passage_ru=t['text'], source_type='authentic/permission-granted', provenance=provenance,
        license=LICENSE, word_count=target_unit_count(t['text'], 'ru'), english_translation='',
        translation_status='not supplied', listening_format='unknown', english_rendition_seconds=None,
        authenticity='authentic_audio', audio_duration_seconds=a['original_duration_seconds'],
        audio_asset_id=pid+'-audio', question_ids=[q.id for q in questions], generation=meta,
        content_hash=digest, duplicate_detection_hash=digest)
    audio = AudioAsset(id=pid+'-audio', source_type='authentic/permission-granted',
        path=(SLS_AUDIO / (a['sha256']+'.mp3')).as_posix(), content_hash=a['sha256'],
        duration_seconds=a['original_duration_seconds'], transcript_hash=digest, license=LICENSE,
        synthetic_tts=False, validated=True)
    reports = [validate_passage(passage, questions), *(validate_question(q, passage) for q in questions)]
    exceptions = sorted({reason for report in reports for reason in report.failure_reasons})
    require(set(exceptions) <= SOURCE_REVIEW_EXCEPTIONS, 'Structural validation failure: '+str(set(exceptions)-SOURCE_REVIEW_EXCEPTIONS))
    return ContentItem(id=pid, passage=passage, questions=questions, audio=audio, audio_sha256=a['sha256'],
        recording=Recording(provider='SLS original source', usage_terms=LICENSE),
        review=Review(status='approved_diagnostic', reviewer='Dr. Zhang (approval reported by Isaac Hassel)',
            reviewed_at='2026-12-12', reuse_attested=True, measurement_attested=True,
            notes='Instructor approval retained with documented exceptions: no English rendition or cue-aligned evidence; '
                  'speaker count unknown; original lengths and answer wording preserved. No public redistribution or calibrated score claim.'),
        authoring_record=r, validation_exceptions=exceptions)


def import_package(source, root=ROOT):
    source, root = Path(source).resolve(), Path(root).resolve()
    output = root / SLS_MANIFEST
    raw = (source/'bank.json').read_bytes()
    data = json.loads(raw)
    require(data['schema_version'] == '1.1.0' and data['package_id'] == 'ru-sls-langnet-qhrwp4', 'Unsupported source contract')
    # Only bank.json is an active feed. Other JSON is never enumerated as items.
    records = data['items']
    require(len(records) == 89 and Counter(r['provisional_ilr'] for r in records) == {'2':29, '2+':30, '3':30}, 'Incorrect bank counts')
    require(sorted(r['source']['exercise_number'] for r in records) == [n for n in range(1,91) if n!=22], 'Source exceptions not respected')
    require(len({r['audio']['sha256'] for r in records}) == 89, 'Duplicate audio content')
    checksums = json.loads((source/'checksums.json').read_text(encoding='utf-8'))
    for name, expected in checksums.items():
        require(sha256(local_asset(source, name).read_bytes()).hexdigest() == expected, 'Source checksum mismatch: '+name)
    source_digest = sha256(raw).hexdigest()
    receipt_path = output.parent/'import_receipt.json'
    prior = read_package(output) if output.exists() else None
    if prior:
        receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
        require(receipt['source_sha256'] == source_digest, 'Source changed; explicit version migration required')
        require(receipt['checksums_sha256'] == sha256((source/'checksums.json').read_bytes()).hexdigest(), 'Source assets changed')
        require({i.id for i in prior.items} == {r['id'] for r in records}, 'Local bank membership changed; review required')
        for i in prior.items:
            validate_item(i, root)
        return prior, False  # Preserve local editorial decisions, including revocations.
    package = ContentPackage(items=[convert_item(r) for r in records])
    public = root/'data/assessment/bank.json'
    if public.exists():
        ContentPackage(items=[*read_package(public).items, *package.items])
    # Validate every source and decode before installing any approved bank.
    durations = {}
    for r in records:
        a, t = r['audio'], r['transcript']
        require(local_asset(source, t['path']).read_text(encoding='utf-8').strip() == t['text'], 'Transcript mismatch')
        media = local_asset(source, a['path']).read_bytes()
        require(sha256(media).hexdigest() == a['sha256'], 'Audio checksum mismatch')
        duration = decode_duration(media)
        require(abs(duration-a['original_duration_seconds']) <= 0.15, 'Decoded duration differs from source')
        durations[r['id']] = duration
    for i, r in zip(package.items, records):
        target = root/i.audio.path
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            require(sha256(target.read_bytes()).hexdigest() == i.audio_sha256, 'Existing media conflict')
        else:
            shutil.copyfile(local_asset(source, r['audio']['path']), target)
        validate_item(i, root)
    output.parent.mkdir(parents=True, exist_ok=True)
    receipt = dict(source_sha256=source_digest, checksums_sha256=sha256((source/'checksums.json').read_bytes()).hexdigest(),
        passages=89, questions=267, held_exercise=22, decoded_durations=durations,
        approval_basis=data['approval_basis'], public_redistribution=False,
        validation_exceptions={i.id:i.validation_exceptions for i in package.items})
    atomic_write_text(receipt_path, json.dumps(receipt, indent=2))
    write_package(output, package)
    return package, True


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path, help='Extracted private package directory')
    args = p.parse_args()
    bank, changed = import_package(args.source)
    print(f'{len(bank.items)} passages / {sum(len(i.questions) for i in bank.items)} questions; '
          f'{"installed" if changed else "unchanged; local reviews preserved"}. No deployment.')
