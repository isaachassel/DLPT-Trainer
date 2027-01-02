"""Post-assessment material rendered only after the complete test has ended."""
from html import escape
from .models import PassageItem
from .source_credits import credits_html, source_snapshot


def material_html(passage, questions, audio_url=None, responses=()):
    rows=['<section class="completed-passage-review">']
    if audio_url:
        rows.append(f'<audio controls preload="none" src="{escape(audio_url,quote=True)}" style="width:100%"></audio>')
    evidence=[e for q in questions for e in q.get('supporting_evidence',[])]
    rows.append('<h4>Original passage / transcript</h4>')
    if passage.transcript_cues:
        for c in passage.transcript_cues:
            matched=any(e.get('unit_id')==c['id'] for e in evidence)
            txt=escape(c.get('text',c.get('text_zh','')))
            if matched: txt='<mark>'+txt+'</mark>'
            rows.append(f'<p><button type="button" data-review-seek="{float(c["start_seconds"])}">Play from {float(c["start_seconds"]):.1f}s</button> {txt}</p>')
    else:
        # Highlight exact evidence spans without injecting markup from source material.
        spans=[]
        for e in evidence:
            quote=e.get('quote',''); start=passage.passage_ru.find(quote)
            if quote and start>=0: spans.append((start,start+len(quote)))
        merged=[]
        for a,b in sorted(spans):
            if merged and a<=merged[-1][1]: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
            else: merged.append((a,b))
        text='';pos=0
        for a,b in merged:
            text+=escape(passage.passage_ru[pos:a])+'<mark>'+escape(passage.passage_ru[a:b])+'</mark>';pos=b
        text+=escape(passage.passage_ru[pos:])
        rows.append('<div style="white-space:pre-wrap">'+text+'</div>')
    rows.append('<h4>English translation</h4><p style="white-space:pre-wrap">'+escape(passage.english_translation or 'No English translation was supplied for this passage.')+'</p>')
    rows.append('<p>'+escape(passage.translation_status)+'</p>')
    selected={r.question_id:r.selected_key for r in responses}
    for q in questions:
        rows.append('<h4>'+escape(q['stem_en'])+'</h4>')
        rows.append('<p>Your answer: '+escape(selected.get(q['id']) or 'Not submitted')+' · Correct answer: '+escape(q['correct_key'])+'</p><ul>')
        for k,v in q['choices'].items():
            rows.append('<li>'+escape(k+'. '+v)+' — '+escape(q.get('option_rationales',{}).get(k,''))+'</li>')
        rows.append('</ul><p>'+escape(q['rationale_en'])+'</p>')
        if q.get('source_feedback'):
            rows.append('<details><summary>Original instructor feedback</summary><div style="white-space:pre-wrap">'+escape(q['source_feedback'])+'</div></details>')
        for e in q.get('supporting_evidence',[]):
            rows.append('<blockquote>'+escape(e.get('quote',''))+'</blockquote>')
            if audio_url and e.get('start_seconds') is not None:
                rows.append(f'<button type="button" data-review-seek="{float(e["start_seconds"])}">Replay evidence at {float(e["start_seconds"]):.1f}s</button>')
    rows.append(credits_html({passage.id:source_snapshot(passage)}) if source_snapshot(passage) else '')
    return ''.join(rows)+'</section>'


def completed_review(state, bank=None):
    if state.status=='active': return ''
    from .audio import gradio_audio_url
    rows=[]
    for pid,snapshot in state.review_snapshots.items():
        p=PassageItem.model_validate(snapshot['passage'])
        if p.source_type == 'authentic/permission-granted' and pid not in state.completed_passage_ids:
            continue
        url=None
        if bank and p.audio_asset_id:
            audio=bank.get_audio(p.audio_asset_id)
            if audio and audio.path: url=gradio_audio_url(audio.path)
        rows.append('<details><summary>Review '+escape(p.skill)+' passage '+str(len(rows)+1)+'</summary>'+material_html(p,snapshot['questions'],url,state.responses)+'</details>')
    return ''.join(rows)
