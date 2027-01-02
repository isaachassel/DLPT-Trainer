"""Instructor-only UI. Launched separately with authentication on loopback."""
from html import escape
import json

import gradio as gr

from core.demo_hosting import is_hosted_demo
from core.russian_catalog import connect, measure
from core.russian_study import checks_for, decide, review_item, COMMON, AURAL, AD_CLEARANCE
from ui.russian_study import answer_details, credits, paragraph, player


def description(row,r,possible,raw):
    m = measure(r,row['timing'])
    maximum = m['maximum'] if m['maximum'] is not None else 'unspecified'
    metric = str(m['amount']) if m['amount'] is not None else 'pending'
    timing = (f"English · {metric} {m['units']} · maximum {maximum} · {m['status']}")
    if raw:
        timing += (f" · Russian original {m['original_seconds']:.2f} seconds · "
                   +r['audio']['format'])
    parts = [f"<h2>{escape(r['title'])}</h2>",paragraph(
        f"{row['role'].title()} · {row['modality']} · provisional ILR {row['level']} · {row['status']}"),
        paragraph(r.get('level_rationale') or r.get('level_basis')),
        paragraph(timing),paragraph(r.get('review_focus') or r.get('review_notes') or ''),
        player(raw),'<h3>Russian</h3>',paragraph(row['body']),'<h3>English translation</h3>',
        paragraph(r.get('english_translation') or 'Not supplied. Source approval retained for training.'),
        '<h3>Answer review</h3>',answer_details(r),'<h3>Attribution and permissions</h3>',credits(r),
        paragraph(json.dumps(r['source'],ensure_ascii=False,indent=2))]
    if possible:
        parts.append(paragraph('Check possible related passages · '+', '.join(possible)))
    for recommendation in row['recommendations']:
        parts.append('<h3>Offline recommendation</h3>'+paragraph(json.dumps(
            recommendation,ensure_ascii=False,indent=2)))
    if row['held']:
        parts.append('<strong>Prior local hold in effect</strong>')
    return ''.join(parts)


def build_review(profile):
    if is_hosted_demo():
        raise RuntimeError('No hosted instructor mode')
    with connect() as db:
        packages = [r[0] for r in db.execute('SELECT DISTINCT package FROM items ORDER BY package')]

    def choices(package):
        with connect() as db:
            options = [(f"{x['level']} · {x['id']} · {x['status']}",x['id']) for x in db.execute(
                'SELECT * FROM items WHERE package=? ORDER BY rowid',(package,))]
        return gr.update(choices=options,value=None)

    def load(item):
        row,r,possible,audio = review_item(profile,item)
        required = list(checks_for(r))
        return [(item,row['revision']),description(row,r,possible,audio),gr.update(visible=True),
                gr.update(value=row['notes']),gr.update(choices=required,value=[]),
                gr.update(value=row['timing'],visible=bool(audio)),gr.update(value=None),'','']

    def save(state,name,action,notes,checks,seconds,package,related):
        try:
            decide(profile,*state,name,action,notes,checks,seconds,related=related.split())
        except ValueError as exc:
            raise gr.Error(str(exc)) from None
        return [None,'',gr.update(visible=False),choices(package),'Saved locally. No content was published.']

    with gr.Blocks(title='Russian instructor review',analytics_enabled=False) as app:
        gr.Markdown('# Russian instructor review\nOpening an item records exposure for this profile. '
                    'Approval permits private pilot or practice use only. Difficulty remains provisional.')
        state = gr.State()
        with gr.Row():
            package = gr.Dropdown(packages,label='Collection',value=None)
            item = gr.Dropdown([],label='Passage',value=None)
        notice = gr.Markdown()
        panel = gr.HTML()
        with gr.Column(visible=False) as form:
            reviewer = gr.Textbox(label='Reviewer')
            notes = gr.Textbox(label='Instructor notes and requested revisions',lines=4)
            linked = gr.Textbox(label='Confirmed related passage IDs (optional)',
                                info='Separate IDs with spaces. Saving permanently joins their exposure histories.')
            attest = gr.CheckboxGroup([*COMMON,*AURAL,AD_CLEARANCE],label='Required for approval')
            timing = gr.Number(label='Complete spoken English rendition in seconds',value=None)
            action = gr.Radio([('Approve','approved'),('Needs revision','needs_revision'),
                               ('Reject','rejected'),('Pending','pending')],label='Decision',value=None)
            submit = gr.Button('Save decision',variant='primary')
        package.input(lambda p:[choices(p),None,'',gr.update(visible=False),''],package,
                      [item,state,panel,form,notice])
        item.input(load,item,[state,panel,form,notes,attest,timing,action,notice,linked])
        submit.click(save,[state,reviewer,action,notes,attest,timing,package,linked],[state,panel,form,item,notice])
    return app
