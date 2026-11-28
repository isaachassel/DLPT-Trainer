"""Public teacher accordion, with no approval or write controls."""
import gradio as gr
from core.teacher_preview import load_catalog, select_review


def build_teacher_preview(exposure):
    catalog = load_catalog()
    with gr.Accordion('Teacher preview · reading and listening materials',open=False):
        gr.Markdown('Review authentic Russian passages, recordings, transcripts, answer keys and source credits. '
                    '**Drafts for material development—not yet approved for scored assessments.** '
                    'This preview is public; it does not require an account.')
        if not catalog:
            gr.Markdown('No teacher-preview materials are available in this deployment.')
            return
        counts = {'reading':0,'listening':0}
        choices=[]
        for item in catalog.values():
            skill=item.passage.skill
            counts[skill]+=1
            choices.append((f'{skill.title()} {counts[skill]} · Russian · suggested ILR {item.passage.target_ilr}',item.id))
        chooser = gr.Dropdown(choices,label='Choose a passage to review',value=choices[0][1])
        open_button = gr.Button('Open teacher preview')
        audio = gr.Audio(label='Original recording · replay as needed',visible=False,type='filepath',interactive=False)
        review = gr.HTML(visible=False,elem_classes=['teacher-review-content'])

        def show(item_id, seen):
            try:
                content,path,family=select_review(item_id,catalog)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            # This only records public family IDs, never identity or answers.
            families={s for s in (seen or []) if isinstance(s,str) and len(s)<=100}
            if family:
                families.add(family)
            return gr.update(value=content,visible=True),gr.update(value=path,visible=bool(path)),sorted(families)

        open_button.click(show,[chooser,exposure],[review,audio,exposure],
                          api_visibility='private',concurrency_id='teacher-preview',concurrency_limit=1)
