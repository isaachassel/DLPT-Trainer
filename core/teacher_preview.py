"""Read-only public instructor review, separate from the scored preset bank."""
from html import escape
from pathlib import Path
import json

from .preset_bank import ROOT, local_asset, read_package, validate_item
from .source_credits import credits_html, source_snapshot

REVIEW_DIR = Path('data/teacher_preview')
CATALOG = REVIEW_DIR / 'catalog.json'
SOURCE_PACKS = tuple(json.loads((ROOT/'data/specs/review_packs.json').read_text(encoding='utf-8')))


def passage_html(item):
    """Keep source wording, including the school's four-column source table."""
    r = item.authoring_record
    if item.passage.language != 'zh-CN':
        return '<div lang="ru" style="white-space:pre-wrap;line-height:1.8">'+escape(item.passage.passage_ru)+'</div>'
    def paragraphs_html(paragraphs):
        parts=[]
        for index,text in enumerate(paragraphs):
            if item.id == 'zh-r-schools' and index == 1:
                # The supplied interchange uses literal \\n between table rows.
                rows=[line.split('|') for line in text.replace('\\n','\n').splitlines()]
                if not rows or any(len(row)!=4 for row in rows):
                    raise ValueError('School table requires four columns')
                parts.append('<div style="overflow-x:auto"><table><caption>School return dates · source excerpt</caption><thead><tr>')
                parts.extend('<th scope="col">'+escape(cell.strip())+'</th>' for cell in rows[0])
                parts.append('</tr></thead><tbody>')
                for row in rows[1:]:
                    parts.append('<tr>'+''.join('<td>'+escape(cell.strip())+'</td>' for cell in row)+'</tr>')
                parts.append('</tbody></table></div>')
            else:
                parts.append('<p style="white-space:pre-wrap;line-height:1.8">'+escape(text)+'</p>')
        return ''.join(parts)
    if item.passage.skill == 'reading':
        body='<div lang="zh-Hans">'+paragraphs_html([p['text_zh'] for p in r['passage']['paragraphs']])+'</div>'
        body+='<details><summary>Original-script source text</summary><div lang="zh">'+paragraphs_html(r['passage']['original_paragraphs'])+'</div></details>'
        return body
    return '<div lang="zh-Hans" style="white-space:pre-wrap;line-height:1.8">'+escape(item.passage.passage_ru)+'</div>'


def load_catalog(root=ROOT):
    path = root / CATALOG
    if not path.is_file():
        return {}
    package = read_package(path)
    for item in package.items:
        validate_item(item, path.parent)
    return {item.id: item for item in package.items if item.review.status != 'retired'}


def review_html(item):
    p = item.passage
    status = 'Teacher-review draft' if item.review.status == 'draft' else item.review.status.title()
    record = item.authoring_record
    from .passage_specs import measurement_html, authenticity
    rows = [f'<h2>{escape(p.skill.title())} passage · {escape(status)}</h2>',
            '<p>Public materials-development preview. Answers are shown for review. '
            'Viewing this does not approve the passage or change the assessment bank.</p>',
            f'<p><strong>Suggested instructional level:</strong> ILR {escape(p.target_ilr)} '
            '(uncalibrated; not a validated test rating).</p>',
            f'<p><strong>Context:</strong> {escape(p.orientation_en)}</p>',
            '<h3>' + ('Published transcript' if p.skill == 'listening' else 'Reading passage') + '</h3>',
            passage_html(item),
            '<h3>English translation</h3>',
            '<p style="white-space:pre-wrap">'+escape(p.english_translation or 'Translation not supplied; review needed.')+'</p>',
            '<p>'+escape(p.translation_status)+'</p>',
            '<p><strong>Content:</strong> '+escape(authenticity(p).replace('_',' '))+'</p>',
            measurement_html(p),
            '<p>Maximums are guidance, not minimums. Short-context flags are review prompts only. '
            'Russian/Chinese recording time cannot establish English-rendition compliance.</p>',
            '<h3>Questions and answer key</h3>']
    for n, q in enumerate(item.questions, 1):
        original = record.get('questions', [])[n-1] if record.get('questions') else {}
        rows.append(f'<h4>{n}. {escape(q.stem_en)}</h4><ul>')
        rows.extend(f'<li>{key}. {escape(choice)}</li>' for key,choice in q.choices.items())
        rows += ['</ul>',f'<p><strong>Answer: {q.correct_key}.</strong> {escape(q.rationale_en)}</p>']
        evidence = original.get('evidence') or [{'quote_ru': q.evidence_ru}]
        for e in evidence:
            location = ' · '.join(str(e[k]) for k in ('unit_id','paragraph_id','caption_id','cue_id','timing') if e.get(k))
            if 'clip_start_seconds' in e:
                location += f" · {e['clip_start_seconds']:.3f}–{e['clip_end_seconds']:.3f} s in this clip"
            if 'start_seconds' in e:
                location += f" · {e['start_seconds']:.3f}–{e['end_seconds']:.3f} s"
            rows.append(f'<p><strong>Evidence {escape(location)}:</strong> {escape(e.get("quote", e.get("quote_zh", e.get("quote_ru", ""))))}</p>')
        rationales = original.get('option_rationales') or {o['id']:o['rationale_en'] for o in original.get('options',[])}
        if rationales:
            rows.append('<details><summary>Distractor reasoning</summary>')
            rows.extend(f'<p>{escape(k)}: {escape(v)}</p>' for k,v in rationales.items())
            rows.append('</details>')
    if record.get('captions'):
        rows.append('<details><summary>Published caption timings</summary>')
        rows.extend(f'<p>{escape(c["timing"])} · {escape(c["text"])}</p>' for c in record['captions'])
        rows.append('<p>Caption accuracy and alignment require teacher audition; playback uses the actual recording end.</p></details>')
    if isinstance(record.get('transcript'), dict) and record['transcript'].get('cues'):
        rows.append('<details><summary>Transcript cue times · relative to this clip</summary>')
        for c in record['transcript']['cues']:
            rows.append(f'<p>{escape(c["id"])} · {c["start_seconds"]:.3f}–{c["end_seconds"]:.3f} s · {escape(c.get("text",c.get("text_zh","")))}</p>')
        rows.append('</details>')
        rows.append('<p>Use the recording timeline to revisit the evidence times. These are clip-relative times; '
                    'the original recording offset has already been removed. Listening difficulty has not been rated by ear.</p>')
    rows.append('<h3>Teacher review checklist</h3><p>Check source authenticity and reuse rights, '
                'language and level, unique best answers, plausible distractors, and exact evidence. '
                'For listening, also audition the recording at normal speed and check caption accuracy, '
                'clarity, pace, speakers and background sound.</p>')
    for key in ('difficulty_rationale','auditory_review_focus','teacher_notes'):
        if p.provenance.get(key):
            rows.append(f'<p>{escape(p.provenance[key])}</p>')
    rows += [f'<p><strong>Item reference:</strong> {escape(item.id)} · version {item.content_version}. '
             'Use the feedback form below to send passage or question corrections to the project owner.</p>',
             credits_html({item.id:source_snapshot(p)})]
    return ''.join(rows)


def select_review(item_id, catalog, root=ROOT):
    if item_id not in catalog:
        raise ValueError('Choose an available teacher-preview passage.')
    item = catalog[item_id]
    audio = str(local_asset(root / REVIEW_DIR,item.audio.path)) if item.audio else None
    return review_html(item), audio, item.passage.family_id
