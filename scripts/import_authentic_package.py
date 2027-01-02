"""Import schema-1.0.0 source packages as drafts; never execute package code or promote content."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from urllib.parse import unquote, urlsplit, parse_qsl, urlencode
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from jsonschema import Draft202012Validator
from core.constants import ILR_THETA
from core.models import AudioAsset, GenerationMetadata, PassageItem, QuestionItem
from core.preset_bank import ROOT, ContentItem, ContentPackage, Review, Recording, read_package, write_package, validate_item
from core.passage_specs import english_words
from core.reading_import import public_url
from core.validation import content_hash, target_unit_count
from scripts.import_listening_review import decode_duration

SKILLS = {
    **dict.fromkeys(('main_idea', 'scope'), 'main idea'),
    **dict.fromkeys(('causal_chain','causal_connection','causal_mechanism','causal_reasoning'), 'cause and effect'),
    **dict.fromkeys(('narrative_development','narrative_trigger','narrative_outcome'), 'sequence'),
    **dict.fromkeys(('motivation','development_of_purpose','purpose_vs_result'), 'speaker/writer intent'),
    **dict.fromkeys(('speaker_attitude','speaker_stance','expert_interpretation'), 'tone or attitude'),
    **dict.fromkeys(('qualification','modality','evidence_vs_projection'), 'qualification and uncertainty'),
    **dict.fromkeys(('contrast','contrasting_frames'), 'competing viewpoints'),
    **dict.fromkeys(('relationship','quantitative_interpretation'), 'relationship of ideas'),
    **dict.fromkeys(('detail_in_context','reported_information'), 'prominent detail'),
    **dict.fromkeys(('implication','implied_principle','supported_inference'), 'inference'),
    'argument_structure':'argument structure', 'function_of_example':'supporting detail',
    'knowledge_and_attribution':'fact versus opinion',
}


def source_identity(url):
    u = urlsplit(url)
    # Query IDs may identify different programs on the same publishing endpoint.
    query=sorted((k,v) for k,v in parse_qsl(u.query) if not k.lower().startswith('utm_'))
    return u.netloc.casefold() + unquote(u.path).replace('_', ' ').casefold() + ('?'+urlencode(query) if query else '')


def load_archive(path):
    files = {}
    with ZipFile(path) as z:
        if sum(e.file_size for e in z.infolist()) > 120_000_000:
            raise ValueError('Package exceeds 120 MB')
        for e in z.infolist():
            p = PurePosixPath(e.filename)
            if p.is_absolute() or '..' in p.parts or '\\' in e.filename or ':' in e.filename:
                raise ValueError('Unsafe archive path')
            if e.is_dir():
                continue
            if len(p.parts) < 2:
                raise ValueError('Expected one package directory')
            name = '/'.join(p.parts[1:])
            if name in files:
                raise ValueError('Duplicate archive path')
            files[name] = z.read(e)
    manifest = json.loads(files['MANIFEST.json'])
    for f in manifest['files']:
        raw = files.get(f['path'])
        if raw is None or sha256(raw).hexdigest() != f['sha256'] or len(raw) != f['bytes']:
            raise ValueError('Manifest checksum mismatch: ' + f['path'])
    return files


def convert(data, files, version=1, family_map=None, decode=True):
    if data.get('schema_version') != '1.0.0' or not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', data.get('package_id','')):
        raise ValueError('Unsupported package version or ID')
    Draft202012Validator(json.loads(files['schema.json'])).validate(data)
    family_map = family_map or {}
    meta = GenerationMetadata(provider='contributor import', model='contributor-authored questions',
        prompt_version=data['package_id'], generated_at=data['created_on']+'T00:00:00Z',
        authoring_notes='Authentic source preserved; questions and AI-drafted translations require teacher review.')
    items, durations = [], {}
    for r in data['items']:
        if (r['diagnostic_eligible'] or r['review_status'] != 'draft_teacher_review' or r['calibration']['irt_parameters'] is not None
                or r['calibration']['status']!='uncalibrated' or r['calibration']['official_dlpt_equivalence']):
            raise ValueError('Only uncalibrated drafts may be imported')
        if english_words(r['english_translation']) != r['english_word_count']:
            raise ValueError('English word count mismatch')
        skill, level, src = r['skill'], r['provisional_ilr'], r['source']
        if not all(public_url(src.get(k,'')) for k in ('url','pinned_url','license_url')):
            raise ValueError('Invalid source or license URL')
        units = r['passage']['paragraphs'] if skill == 'reading' else r['transcript']['cues']
        texts = {u['id']:u['text'] for u in units}
        if len(texts) != len(units) or not all(texts.values()):
            raise ValueError('Empty or duplicate evidence units')
        text = r['passage']['text'] if skill == 'reading' else r['transcript']['text']
        if text != ('\n\n' if skill == 'reading' else ' ').join(texts.values()):
            raise ValueError('Text must preserve all evidence units')
        digest = content_hash(text)
        qs=[]
        for q in r['questions']:
            if q.get('external_knowledge_required') is not False:
                raise ValueError('Questions must be answerable from the supplied material')
            if set(q['option_rationales']) != set('ABCD') or not all(q['option_rationales'].values()) or not q['evidence']:
                raise ValueError('All option reasons and evidence required')
            for e in q['evidence']:
                if not e['quote'] or e['quote'] not in texts.get(e['unit_id'], ''):
                    raise ValueError('Evidence is not in its referenced unit')
                if skill == 'listening':
                    unit = next(u for u in units if u['id'] == e['unit_id'])
                    if any(abs(e[k]-unit[k]) > .001 for k in ('start_seconds','end_seconds')):
                        raise ValueError('Evidence timing differs from cue')
            if len(q['options']) != 4 or {o['id'] for o in q['options']} != set('ABCD'):
                raise ValueError('Four unique option IDs required')
            qs.append(QuestionItem(id=q['id'], passage_id=r['id'], stem_en=q['stem'],
                choices={o['id']:o['text'] for o in q['options']}, correct_key=q['correct_option_id'],
                rationale_en=q['rationale'], evidence_ru=q['evidence'][0]['quote'],
                question_type=SKILLS.get(q['skill'], 'inference'), comprehension_skill=q['skill'],
                option_rationales=q['option_rationales'], supporting_evidence=q['evidence'],
                target_ilr=level, provisional_difficulty=ILR_THETA[level], generation=meta,
                created_at=meta.generated_at))
        license_name=src['license'].replace('CC-BY-SA-', 'CC BY-SA ').replace('CC-BY-', 'CC BY ')
        provenance=dict(source_title=src['title'],source_publisher=src['publisher'],
            source_original_url=src['url'],source_archive_revision_url=src['pinned_url'],
            source_license_url=src['license_url'],attribution=src['attribution'],
            publication_date=src.get('publication_date',src.get('recording_date','')),
            difficulty_rationale=r['level_rationale'],diagnostic_eligible='false',
            supplied_review_status=r['review_status'],translation_license=r['translation_license'],
            teacher_notes=r.get('review_notes',''),package_id=data['package_id'])
        ident=source_identity(src['url'])
        family=family_map.get(ident) or 'source-'+sha256(ident.encode()).hexdigest()[:20]
        audio=None
        if skill == 'listening':
            a=r['audio']; t=r['transcript']
            raw=files[a['path']]
            if sha256(raw).hexdigest()!=a['sha256'] or sha256(files[a['original_path']]).hexdigest()!=a['original_sha256']:
                raise ValueError('Audio hash mismatch')
            duration=decode_duration(raw) if decode else a['original_duration_seconds']
            if abs(duration-a['original_duration_seconds']) > .15:
                raise ValueError('Audio duration mismatch')
            previous=0
            for u in units:
                if not 0 <= u['start_seconds'] < u['end_seconds'] <= duration + .15 or u['start_seconds'] < previous:
                    raise ValueError('Invalid cue timing')
                previous=u['end_seconds']
            durations[r['id']]=duration
            provenance.update(source_author=src['speaker'], audio_license=license_name,
                audio_license_url=src['license_url'], caption_author=t['attribution'],
                caption_source_url=t['pinned_url'],caption_license='CC BY-SA 4.0',
                caption_license_url=t['license_url'], selection='Entire released source recording.',
                modifications='; '.join(a['transformations']))
            audio=AudioAsset(id=r['id']+'-audio',source_type='authentic/open-licensed',
                path=f'versions/v{version}/'+a['path'],content_hash=a['sha256'],transcript_hash=digest,
                duration_seconds=duration,license=license_name,synthetic_tts=False,validated=True)
        else:
            provenance.update(selection=r['passage']['selection'],modifications='; '.join(r['passage']['transformations']))
        passage=PassageItem(id=r['id'],family_id=family,language=r['language'],skill=skill,target_ilr=level,
            provisional_difficulty=ILR_THETA[level],genre='news report' if skill=='reading' else 'interview',
            topic=r.get('topic',r['title']),subtopic=r['title'],orientation_en=r['learner_context'],
            passage_ru=text,source_type='authentic/open-licensed',provenance=provenance,license=license_name,
            word_count=target_unit_count(text,r['language']),english_translation=r['english_translation'],
            translation_status=r['english_translation_status'],listening_format=r.get('audio',{}).get('format','unknown'),
            authenticity='authentic_reading' if skill=='reading' else 'authentic_audio',
            transcript_cues=units if skill=='listening' else [],
            audio_duration_seconds=audio.duration_seconds if audio else None,
            audio_asset_id=audio.id if audio else None,question_ids=[q.id for q in qs],generation=meta,
            created_at=meta.generated_at,content_hash=digest,duplicate_detection_hash=digest)
        items.append(ContentItem(id=r['id'],content_version=version,passage=passage,questions=qs,audio=audio,
            audio_sha256=audio.content_hash if audio else None,review=Review(notes='draft_teacher_review; content, rights and measurement review pending.'),
            recording=Recording(provider='authentic radio') if audio else Recording(),authoring_record=r))
    return ContentPackage(items=items),durations


def import_file(source, output=None, version=1, root=ROOT):
    files=load_archive(source); data=json.loads(files['bank.json'])
    output=output or root/'data/content_packs'/data['package_id']/'package.json'
    if output.resolve()==(root/'data/assessment/bank.json').resolve():
        raise ValueError('Draft import cannot write the assessment manifest')
    archive=output.parent/'versions'/f'v{version}'
    source_hash=sha256(files['bank.json']).hexdigest()
    if output.exists():
        prior=read_package(output)
        receipt=archive/'import_verification.json'
        if receipt.exists() and json.loads(receipt.read_text())['source_sha256']==source_hash:
            if (archive/'MANIFEST.json').read_bytes()!=files['MANIFEST.json']:
                raise ValueError('Source assets changed: explicitly increase --version')
            for item in prior.items:
                validate_item(item,output.parent)
            # Do not overwrite subsequent human review decisions on repeat import.
            return prior
        if version<=max(i.content_version for i in prior.items):
            raise ValueError('Source changed: explicitly increase --version')
    families={}
    for path in sorted((root/'data/content_packs').glob('*/package.json')):
        for item in read_package(path).items:
            url=item.passage.provenance.get('source_original_url','')
            if url and item.passage.family_id:
                families[source_identity(url)]=item.passage.family_id
    package,durations=convert(data,files,version,families)
    # Fully validate using a staging directory before any active package is replaced.
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        for name,raw in files.items():
            dest=base/'versions'/f'v{version}'/name
            dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        for item in package.items:
            validate_item(item,base)
        for name,raw in files.items():
            dest=archive/name
            if dest.exists() and dest.read_bytes()!=raw:
                raise ValueError('Immutable version asset changed')
        for name,raw in files.items():
            dest=archive/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        write_package(archive/'package.json',package)
        (archive/'import_verification.json').write_text(json.dumps(dict(source_sha256=source_hash,
            zip_sha256=sha256(source.read_bytes()).hexdigest(),decoded_durations=durations,
            passages=len(package.items),questions=sum(len(i.questions) for i in package.items),human_aural_review=False),indent=2),encoding='utf-8')
        write_package(output,package)
    registry=root/'data/specs/review_packs.json'
    if output.resolve()==(root/'data/content_packs'/data['package_id']/'package.json').resolve():
        names=json.loads(registry.read_text(encoding='utf-8')) if registry.exists() else []
        if data['package_id'] not in names:
            from core.storage import atomic_write_text
            registry.parent.mkdir(parents=True,exist_ok=True)
            atomic_write_text(registry,json.dumps([*names,data['package_id']],indent=2))
    return package


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path)
    p.add_argument('--output',type=Path);p.add_argument('--version',type=int,default=1)
    args=p.parse_args()
    print(f'{len(import_file(args.source,args.output,args.version).items)} drafts imported; no approval or deployment.')
