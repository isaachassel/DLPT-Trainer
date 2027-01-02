"""Public teacher review with private editorial feedback; never item approval."""
import json
from uuid import UUID, uuid4, uuid5
import gradio as gr
from core.teacher_preview import load_catalog, select_review
from core.teacher_feedback import CATEGORIES, RECOMMENDATIONS, make_feedback, send_feedback, save_local_feedback, FeedbackUnavailable
from core.demo_hosting import is_hosted_demo

LANGUAGES = {'Russian': 'ru', 'Chinese': 'zh-CN'}


def review_choices(catalog, language):
    counts = {'reading': 0, 'listening': 0}
    choices = []
    for item in catalog.values():
        if item.passage.language != LANGUAGES.get(language):
            continue
        skill = item.passage.skill
        counts[skill] += 1
        choices.append((f'{skill.title()} {counts[skill]} · {language} · suggested ILR {item.passage.target_ilr}', item.id))
    return choices


def build_teacher_preview(exposure):
    catalog = load_catalog()
    with gr.Column():
        gr.Markdown('## Teacher preview')
        gr.Markdown('Review authentic Russian or Chinese passages, recordings, transcripts, answer keys and source credits. '
                    '**Drafts for material development—not yet approved for scored assessments.** '
                    'This preview is public; it does not require an account.')
        if not catalog:
            gr.Markdown('No teacher-preview materials are available in this deployment.')
            return
        language = gr.Radio(list(LANGUAGES), value='Russian', label='Choose review language')
        choices = review_choices(catalog, 'Russian')
        chooser = gr.Dropdown(choices, label='Choose a passage to review', value=None)
        audio = gr.Audio(label='Original recording · replay as needed',visible=False,type='filepath',interactive=False)
        review = gr.HTML(visible=False,elem_classes=['teacher-review-content'])
        displayed = gr.State(None)
        submission_nonce = gr.State(str(uuid4()))
        with gr.Column(visible=False) as feedback_form:
            gr.Markdown('### Leave feedback\nChoose the passage or a specific question. '
                        + ('Feedback is saved privately for the project owner on isaachassel.com. ' if is_hosted_demo()
                           else 'Feedback is saved on this computer in the local review inbox. ')+
                        'Please do not include student information or other sensitive details.')
            target = gr.Dropdown([('Whole passage / recording', 'passage')], value='passage',
                                 label='Feedback about')
            with gr.Row():
                category = gr.Dropdown(CATEGORIES, value=CATEGORIES[0], label='Category')
                recommendation = gr.Radio(RECOMMENDATIONS, value=RECOMMENDATIONS[0], label='Your assessment')
            comment = gr.Textbox(label='Feedback or suggested correction', lines=4, max_length=3000,
                                 placeholder='What needs attention? You can refer to an answer choice or an audio timestamp.')
            reviewer = gr.Textbox(label='Name or initials (optional)', max_length=80)
            gr.Markdown('Names are self-reported. “Looks good” is a suggestion, not approval for testing.')
            send_button = gr.Button('Send feedback', variant='primary')
            receipt = gr.Markdown()

        def reset_feedback(item=None):
            options = [('Whole passage / recording', 'passage')]
            if item:
                options += [(f'Question {n}: {q.stem_en}', q.id) for n,q in enumerate(item.questions,1)]
            return [item.id if item else None, str(uuid4()), gr.update(visible=item is not None),
                    gr.update(choices=options, value='passage'), '', '', CATEGORIES[0], RECOMMENDATIONS[0]]

        feedback_outputs = [displayed, submission_nonce, feedback_form, target, comment, receipt, category, recommendation]

        def show(item_id, seen, selected_language):
            # This only records public family IDs, never identity or answers.
            families={s for s in (seen or []) if isinstance(s,str) and len(s)<=100}
            if item_id is None:
                return [gr.update(value='',visible=False),gr.update(value=None,visible=False),sorted(families),
                        *reset_feedback()]
            try:
                if item_id not in {item_id for _,item_id in review_choices(catalog, selected_language)}:
                    raise ValueError('Choose a passage in the selected review language.')
                content,path,family=select_review(item_id,catalog)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            if family:
                families.add(family)
                from core.russian_study import remember_legacy
                remember_legacy([family,item_id])
            return [gr.update(value=content,visible=True),gr.update(value=path,visible=bool(path)),sorted(families),
                    *reset_feedback(catalog[item_id])]

        def change_language(selected):
            choices = review_choices(catalog, selected)
            return [gr.update(choices=choices, value=None),
                    gr.update(value='', visible=False), gr.update(value=None, visible=False), *reset_feedback()]

        def submit_feedback(shown, selected, question, kind, verdict, text, name, nonce):
            if not shown or shown != selected:
                raise gr.Error('Wait for the selected passage to open before sending feedback.')
            try:
                # Exact retries/double clicks reuse a receipt; edited comments get a new one.
                identifier = str(uuid5(UUID(nonce), json.dumps([shown,question,kind,verdict,text,name], ensure_ascii=False)))
                payload = make_feedback(catalog, shown, question, kind, verdict, text, name, identifier)
                reference = send_feedback(payload) if is_hosted_demo() else save_local_feedback(payload)
            except (ValueError, FeedbackUnavailable) as exc:
                raise gr.Error(str(exc)) from exc
            return '', f'**Feedback saved.** Thank you! Reference: `{reference}`. The project owner will review it.', str(uuid4())

        events = dict(api_visibility='private', concurrency_id='demo-events', concurrency_limit=1)
        language.change(change_language, language, [chooser, review, audio, *feedback_outputs], **events)
        chooser.input(show,[chooser,exposure,language],[review,audio,exposure,*feedback_outputs], **events)
        send_button.click(submit_feedback, [displayed,chooser,target,category,recommendation,comment,reviewer,submission_nonce],
                          [comment,receipt,submission_nonce], **events)

    return audio
