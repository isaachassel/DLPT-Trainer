"""Public teacher view, with no approval or write controls."""
import gradio as gr
from core.teacher_preview import load_catalog, select_review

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

        def show(item_id, seen, selected_language):
            # This only records public family IDs, never identity or answers.
            families={s for s in (seen or []) if isinstance(s,str) and len(s)<=100}
            if item_id is None:
                return gr.update(value='',visible=False),gr.update(value=None,visible=False),sorted(families)
            try:
                if item_id not in {item_id for _,item_id in review_choices(catalog, selected_language)}:
                    raise ValueError('Choose a passage in the selected review language.')
                content,path,family=select_review(item_id,catalog)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            if family:
                families.add(family)
            return gr.update(value=content,visible=True),gr.update(value=path,visible=bool(path)),sorted(families)

        def change_language(selected):
            choices = review_choices(catalog, selected)
            return (gr.update(choices=choices, value=None),
                    gr.update(value='', visible=False), gr.update(value=None, visible=False))

        events = dict(api_visibility='private', concurrency_id='demo-events', concurrency_limit=1)
        language.change(change_language, language, [chooser, review, audio], **events)
        chooser.input(show,[chooser,exposure,language],[review,audio,exposure], **events)

    return audio
