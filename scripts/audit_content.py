"""Audit all current native content and the retired pilots; never changes classifications."""
import argparse
from collections import Counter
import csv
from difflib import SequenceMatcher
from hashlib import sha256
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core.preset_bank import ROOT, read_package, local_asset
from core.passage_specs import measure, authenticity
from core.validation import normalize_text
from scripts.import_authentic_package import source_identity
from scripts.import_listening_review import decode_duration


def audit(root=ROOT, decode=True):
    rows=[];items={};durations={}
    paths=[root/'data/assessment/bank.json',*sorted((root/'data/content_packs').glob('*/package.json'))]
    for path in paths:
        for item in read_package(path).items:
            if item.id in items:
                rows[next(n for n,r in enumerate(rows) if r['id']==item.id)]['locations'].append(path.relative_to(root).as_posix())
                continue
            items[item.id]=item
            p=item.passage.model_copy(deep=True)
            if p.listening_format=='unknown':
                if item.turns and len(item.speakers)>1: p.listening_format='dialogue'
                elif p.skill=='listening' and item.authoring_record.get('speaker'): p.listening_format='monologue'
            audio_status='not_applicable'
            if item.audio:
                try:
                    asset=local_asset(root if path.name=='bank.json' else path.parent,item.audio.path)
                    digest=sha256(asset.read_bytes()).hexdigest()
                    if digest!=item.audio_sha256: raise ValueError('checksum mismatch')
                    if decode:
                        if digest not in durations: durations[digest]=decode_duration(asset.read_bytes())
                        p.audio_duration_seconds=durations[digest]
                    audio_status='decoded' if decode else 'checksum_verified_only'
                except (ValueError,OSError) as exc:
                    audio_status='error: '+str(exc)
            m=measure(p)
            kind=authenticity(p)
            if item.audio and item.audio.synthetic_tts and p.source_type!='synthetic': kind='authentic_text_synthesized'
            missing=p.source_type!='synthetic' and any(not p.provenance.get(k) for k in ('source_original_url','attribution','source_license_url'))
            flags=[]
            if m['status']=='unresolved_measurement': flags.append('English measurement or listening format unresolved')
            if m['status']=='over_maximum': flags.append('Exceeds English-basis maximum; review, do not truncate')
            if m['short_context_review']: flags.append('Possibly short higher-level context (heuristic, not failure)')
            if p.target_ilr in {'2','2+','3'} and not p.english_translation and p.skill=='reading':
                # This is separately labeled; original counts never become compliance figures.
                if m['original_count']<(120 if p.language=='zh-CN' else 60): flags.append('Possibly short original-language context; English translation missing')
            if missing: flags.append('Missing attribution fields')
            if item.review.status not in {'approved','approved_diagnostic','approved_practice','retired'}: flags.append('Teacher content/level review pending')
            if audio_status.startswith('error'): flags.append(audio_status)
            m['length_status']=m.pop('status')
            rows.append(dict(id=item.id,language=p.language,modality=p.skill,ilr=p.target_ilr,
                status=item.review.status,locations=[path.relative_to(root).as_posix()],
                question_count=len(item.questions),authenticity=kind,transcript_available=bool(p.passage_ru),
                english_translation_available=bool(p.english_translation),audio_check=audio_status,
                review_needed=bool(flags),missing_attribution=missing,flags=flags,**m))
    overlaps=[]
    entries=list(items.values())
    for n,a in enumerate(entries):
        for b in entries[n+1:]:
            x,y=a.passage,b.passage
            if x.language!=y.language or x.skill!=y.skill:continue
            sx=x.provenance.get('source_original_url');sy=y.provenance.get('source_original_url')
            same=bool(sx and sy and source_identity(sx)==source_identity(sy))
            exact=x.content_hash==y.content_hash
            ratio=SequenceMatcher(None,normalize_text(x.passage_ru),normalize_text(y.passage_ru),autojunk=False).ratio()
            if same or exact or ratio>=.70:
                overlaps.append(dict(first=a.id,second=b.id,same_source=same,exact_text=exact,normalized_similarity=round(ratio,3),
                    same_exposure_family=bool(x.family_id and x.family_id==y.family_id)))
    counts=Counter((r['status'],r['language'],r['modality'],r['ilr']) for r in rows)
    return dict(scope='Current assessment manifest plus top-level content packages. Archived versions excluded from counts; retired pilots retained as explicit archive rows.',
        methodology='English counts determine reading compliance. Source audio decoded separately from unknown English rendition timing. Short flags are local triage, never minimums. Similarity >=0.70 or same original URL flags overlap, not deletion.',
        items=rows,overlaps=overlaps,inventory=[dict(status=s,language=l,modality=m,ilr=i,passages=n) for (s,l,m,i),n in sorted(counts.items())])


def write_reports(destination, result):
    destination.mkdir(parents=True,exist_ok=True)
    (destination/'content-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    with (destination/'content-audit.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(result['items'][0]));writer.writeheader();writer.writerows(result['items'])
    lines=['# Content audit — 2026-12-12','',result['scope'],'',result['methodology'],'',
        '| Status | Language | Skill | ILR | Passages |','|---|---|---|---|---:|']
    lines += [f"| {r['status']} | {r['language']} | {r['modality']} | {r['ilr']} | {r['passages']} |" for r in result['inventory']]
    lines += ['','## Review queue','', '| Item | State | Review flags |','|---|---|---|']
    lines += [f"| {r['id']} | {r['status']} | {'; '.join(r['flags'])} |" for r in result['items'] if r['review_needed']]
    lines += ['','## Overlapping sources','']
    lines += [f"- {r['first']} / {r['second']}: same source={r['same_source']}, text similarity={r['normalized_similarity']}, same exposure family={r['same_exposure_family']}." for r in result['overlaps']]
    lines += ['','## Acquisition priorities','',
        '- Review the 12 Russian replacements and 12 Chinese drafts before diagnostic approval; original Russian pilots are owner-retired, not teacher-rejected.',
        '- Obtain full English translations for older content, and agree how to measure English listening renditions. Do not treat original-audio timing as that measurement.',
        '- Acquire more independent source families at every band, especially authentic beginner materials and higher-level extended listening with enough context for inference.',
        '- Add variety in topics, speakers and dialogue structure. Count independent passages, not just questions; no fixed bank size establishes validity.',
        '- Pilot with representative learners, review distractor behavior, compare against external proficiency evidence and calibrate only after sufficient empirical data. Existing bands remain provisional.']
    (destination/'CONTENT_AUDIT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=ROOT/'docs/reports/authentic-expansion-2026-12-12');p.add_argument('--no-decode',action='store_true');a=p.parse_args()
    result=audit(decode=not a.no_decode);write_reports(a.output,result)
    print(f"Audited {len(result['items'])} unique passages; {len(result['overlaps'])} overlap pairs. No content changed.")
