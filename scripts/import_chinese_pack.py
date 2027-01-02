"""Import the supplied bilingual-review pilot without approval or generation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.constants import ILR_THETA, LETTERS
from core.models import AudioAsset, GenerationMetadata, PassageItem, QuestionItem
from core.preset_bank import ContentItem, ContentPackage, MANIFEST, Recording, Review, read_package, write_package, validate_item
from core.reading_import import public_url
from core.validation import content_hash, target_unit_count
from scripts.import_listening_review import decode_duration

PACK_ID = 'chinese-authentic-pilot-01'
LICENSE_URL = 'https://creativecommons.org/licenses/by/4.0/'
SKILLS = {
    **dict.fromkeys(('practical_detail', 'background', 'discovery', 'information_status', 'qualified_date',
                    'qualified_plan', 'outcome', 'prior_attempt', 'response', 'stated_response', 'time_horizon'), 'prominent detail'),
    **dict.fromkeys(('analogy', 'comparison', 'conflict', 'contrast', 'counterargument', 'relationship'), 'relationship of ideas'),
    **dict.fromkeys(('cause', 'obstacle', 'stated_cause'), 'cause and effect'),
    **dict.fromkeys(('main_point', 'scope'), 'main idea'),
    **dict.fromkeys(('motivation', 'purpose', 'strategic_purpose'), 'speaker/writer intent'),
    **dict.fromkeys(('reported_view', 'source_stance', 'speaker_evaluation'), 'tone or attitude'),
    'sequence': 'sequence',
}


def convert(data, assets, version=1, decode=True):
    if (data.get('schema_version') != '1.0' or data.get('pack_id') != PACK_ID or
            data.get('default_diagnostic_eligible') is not False or data.get('language') != 'cmn'):
        raise ValueError('Expected the Chinese authentic pilot draft format')
    originals = data['items']
    if (len(originals) != 12 or sum(i['modality'] == 'reading' for i in originals) != 6 or
            sum(i['modality'] == 'listening' for i in originals) != 6 or
            sum(len(i['questions']) for i in originals) != 35):
        raise ValueError('Expected six reading, six listening and 35 questions')
    items, durations = [], {}
    metadata = GenerationMetadata(provider='contributor import', model='AI-authored question drafts',
        prompt_version=PACK_ID, generated_at=data['created_date']+'T00:00:00Z',
        authoring_notes='Authentic source wording retained; teacher review pending. No generation performed.')
    for r in originals:
        if (r['language'] != 'cmn' or r['script'] != 'Hans' or r['diagnostic_eligible'] is not False or
                not r['review_status'].startswith('draft_pending_') or r['calibration_status'] != 'uncalibrated' or
                r['level_assessment']['validated_ilr'] is not None or not r['family_id']):
            raise ValueError('Only uncalibrated, ineligible Mandarin drafts may be imported')
        if r['rights'] != {'license': 'CC BY 4.0', 'license_url': LICENSE_URL}:
            raise ValueError('Unsupported source license')
        src = r['source']
        for key, value in src.items():
            if (key.endswith('_url') or key == 'url') and not public_url(value):
                raise ValueError('Invalid source URL')
        skill = r['modality']
        units = r['passage']['paragraphs'] if skill == 'reading' else r['transcript']['cues']
        evidence_units = {u['id']: u['text_zh'] for u in units}
        if len(evidence_units) != len(units) or not all(evidence_units.values()):
            raise ValueError('Duplicate or empty evidence units')
        text = '\n\n'.join(evidence_units.values()) if skill == 'reading' else r['transcript']['text_zh']
        if skill == 'listening' and text != '\n'.join(evidence_units.values()):
            raise ValueError('Transcript must preserve every supplied cue')
        level = r['level_assessment']['provisional_target_ilr']
        questions = []
        for q in r['questions']:
            options = q['options']
            if (len(options) != 4 or {o['id'] for o in options} != set(LETTERS) or
                    q['correct_option_id'] not in LETTERS or q['points'] != 1 or
                    not all(o['text_en'].strip() and o['rationale_en'].strip() for o in options)):
                raise ValueError('Four choices, one valid key and rationales are required')
            if not q['evidence'] or any(not e['quote_zh'] or e['quote_zh'] not in
                    evidence_units.get(e.get('paragraph_id', e.get('cue_id')), '') for e in q['evidence']):
                raise ValueError('Evidence must exactly match its paragraph or cue')
            if skill == 'listening':
                cues = {u['id']:u for u in units}
                for e in q['evidence']:
                    cue = cues[e['cue_id']]
                    if (e['clip_start_seconds'],e['clip_end_seconds']) != (cue['start_seconds'],cue['end_seconds']):
                        raise ValueError('Evidence must use clip-relative cue times')
            questions.append(QuestionItem(id=q['id'], passage_id=r['id'], stem_en=q['stem_en'],
                choices={o['id']:o['text_en'] for o in options}, correct_key=q['correct_option_id'],
                rationale_en=q['explanation_en'], evidence_ru=q['evidence'][0]['quote_zh'],
                question_type=SKILLS[q['skill']], target_ilr=level, provisional_difficulty=ILR_THETA[level],
                generation=metadata, created_at=metadata.generated_at,
                answer_position_metadata={'source_skill':q['skill'], 'stable_option_ids':{k:k for k in LETTERS}}))
        provenance = dict(source_title=src['title'], source_original_url=src['url'],
            source_publisher=src['publisher'], source_author=src.get('creator','Chinese Wikinews contributors'),
            source_license_url=LICENSE_URL, source_license_evidence_url=src['url'],
            source_license_basis='Supplied CC BY 4.0 attribution; source license checked separately during import.',
            publication_date=str(src.get('publication_date',src.get('recording_year',''))),
            attribution=r['attribution'], pack_id=PACK_ID, language_bcp47='cmn-Hans',
            source_language='cmn', source_script='Hans', diagnostic_eligible='false',
            calibration_status='uncalibrated', difficulty_rationale=r['level_assessment']['rationale'],
            teacher_notes=r['teacher_notes'], learner_label=f'{skill.title()} passage',
            source_history_url=src.get('history_url',''))
        if skill == 'reading':
            provenance.update(source_archive_revision_url=src['revision_url'], source_archive_publisher='Chinese Wikinews',
                selection=r['passage']['selection'], modifications=r['passage']['transformations'])
            if r['id'] == 'zh-r-schools':
                provenance['content_format'] = 'four-column-source-table'
        else:
            provenance.update(audio_license='CC BY 4.0', audio_license_url=LICENSE_URL,
                caption_license='CC BY 4.0', caption_license_url=LICENSE_URL,
                caption_author=src['creator']+' / Multi-CAST', caption_source_url=src['transcript_url'],
                selection=f"Source seconds {r['audio']['source_start_seconds']}–{r['audio']['source_end_seconds']}; clip starts at zero.",
                modifications=r['audio']['transformations'], auditory_review_focus=r['audio']['verification'])
        digest = content_hash(text)
        p = PassageItem(id=r['id'], family_id=r['family_id'], language='zh-CN', skill=skill,
            target_ilr=level, provisional_difficulty=ILR_THETA[level], genre=r['genre'], topic=r['title_en'],
            subtopic='Authentic Mandarin pilot', orientation_en=('Read this historical news excerpt.' if skill == 'reading'
                else 'Listen to this excerpt from an oral retelling. Answer from this speaker’s version.'),
            passage_ru=text, source_type='authentic/open-licensed', license='CC BY 4.0', provenance=provenance,
            word_count=target_unit_count(text,'zh-CN'), content_hash=digest, duplicate_detection_hash=digest,
            question_ids=[q.id for q in questions], generation=metadata, created_at=metadata.generated_at)
        audio = None
        if skill == 'listening':
            a = r['audio']; raw = assets[a['path']]
            if sha256(raw).hexdigest() != a['sha256'] or len(raw) != a['bytes'] or a['playback_rate'] != 1:
                raise ValueError('Audio checksum, size or rate mismatch')
            duration = decode_duration(raw) if decode else a['encoded_duration_seconds']
            if abs(duration-a['encoded_duration_seconds']) > .15:
                raise ValueError('Decoded audio duration mismatch')
            previous = 0
            for cue in units:
                start,end=cue['start_seconds'],cue['end_seconds']
                if not (previous <= start < end <= duration + .15):
                    raise ValueError('Cue outside clip bounds or out of order')
                if abs(cue['source_start_seconds']-a['source_start_seconds']-start) > .002:
                    raise ValueError('Incorrect source-to-clip timing offset')
                previous = start
            durations[r['id']] = duration
            p.audio_asset_id = r['id']+'-audio'
            p.audio_duration_seconds = duration
            audio = AudioAsset(id=p.audio_asset_id, path=a['path'], source_type='authentic/open-licensed',
                content_hash=a['sha256'], transcript_hash=digest, duration_seconds=duration,
                license='CC BY 4.0', synthetic_tts=False, validated=False)
        items.append(ContentItem(id=r['id'], content_version=version, passage=p, questions=questions,
            audio=audio, audio_sha256=audio.content_hash if audio else None,
            recording=Recording(provider='authentic corpus' if audio else ''), authoring_record=r,
            review=Review(notes='Teacher review pending: wording, keys, distractors, level, rights, and audio alignment. Not diagnostic eligible.')))
    return ContentPackage(items=items), durations


def import_file(source, output, version=1):
    if output.resolve() == MANIFEST.resolve():
        raise ValueError('Import drafts separately from the scored bank')
    with ZipFile(source) as z:
        files={}
        for entry in z.infolist():
            name=PurePosixPath(entry.filename)
            if name.is_absolute() or '..' in name.parts or '\\' in entry.filename or ':' in entry.filename:
                raise ValueError('Unsafe archive path')
            if entry.is_dir():
                continue
            if entry.file_size > 30_000_000 or sum(len(v) for v in files.values()) > 80_000_000:
                raise ValueError('Archive too large')
            relative='/'.join(name.parts[1:])
            if name.parts[0] != 'Chinese_Pilot_01' or not relative or relative in files:
                raise ValueError('Unexpected or duplicate archive member')
            files[relative]=z.read(entry)
    data=json.loads(files['chinese_bank.json'])
    package,durations=convert(data,files,version)
    archive=output.parent/'versions'/f'v{version}'
    if (archive/'chinese_bank.json').exists() and (archive/'chinese_bank.json').read_bytes()!=files['chinese_bank.json']:
        raise ValueError('Source changed; increase version')
    if output.exists():
        prior=read_package(output)
        if prior!=package and version<=max(i.content_version for i in prior.items):
            raise ValueError('Increase version; preserve prior review')
    # Validate everything before writing; do not execute or deploy supplied HTML.
    for name,raw in files.items():
        if name.endswith('.html') or name in ('reading_bank.json','listening_bank.json'):
            continue
        dest=(output.parent/name) if name.startswith(('audio/','transcripts/')) else archive/name
        if dest.exists() and dest.read_bytes()!=raw:
            raise ValueError('Existing asset changed; use a new package path')
    for name,raw in files.items():
        if name.endswith('.html') or name in ('reading_bank.json','listening_bank.json'):
            continue
        dest=(output.parent/name) if name.startswith(('audio/','transcripts/')) else archive/name
        dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(raw)
    for item in package.items:
        validate_item(item,output.parent)
    write_package(archive/'package.json',package)
    write_package(output,package)
    (archive/'import_verification.json').write_text(json.dumps({'zip_sha256':sha256(source.read_bytes()).hexdigest(),
        'decoded_durations':durations,'records':12,'questions':35,'human_audio_review':False},indent=2))
    return package


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--version',type=int,default=1)
    args=parser.parse_args()
    print(f'{len(import_file(args.source,args.output,args.version).items)} drafts imported; no generation or approval.')
