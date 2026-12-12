"""Local-only instructor workbench. Run with --reviewer NAME. No deployment or generation."""
import argparse
from pathlib import Path
import gradio as gr
from core.constants import ILR_LEVELS
from core.content_review import STATES, revision, save_decision, build_local_snapshot
from core.preset_bank import ROOT, read_package, local_asset
from core.teacher_preview import SOURCE_PACKS, review_html
from core.passage_review import material_html
from core.item_bank import shuffled_bundle
from core.audio import gradio_audio_url


def catalog():
    return {i.id:(p,i) for name in SOURCE_PACKS
            if (p:=ROOT/'data/content_packs'/name/'package.json').exists()
            for i in read_package(p).items}


def build_app(reviewer):
    if not reviewer.strip(): raise ValueError('A reviewer name is required')
    with gr.Blocks(title='Instructor workbench') as app:
        gr.Markdown('# Instructor workbench\nLocal maintainer access only. Decisions are recorded with your name; nothing is published. '
                    'Draft practice is for evaluation, not a proficiency score. The original source record is preserved.')
        chooser=gr.Dropdown([(f'{i.id} · {i.review.status}',i.id) for _,i in catalog().values()],label='Passage (including archive)',value=None)
        current=gr.State(); token=gr.State()
        audio=gr.HTML()
        view=gr.HTML()
        with gr.Accordion('Evaluate a passage before viewing the key',open=True):
            gr.Markdown('Load practice hides the review/key above. If you have already viewed it, this is exposed practice.')
            load=gr.Button('Load practice without answers')
            context=gr.HTML(); practice=gr.State()
            radios=[]; groups=[]
            for n in range(5):
                with gr.Group(visible=False) as group:
                    radios.append(gr.Radio(choices=['A','B','C','D'],label=f'Question {n+1}',value=None,interactive=True))
                groups.append(group)
            submit=gr.Button('Submit complete passage')
            result=gr.HTML(js_on_load=(ROOT/'ui/review_audio.js').read_text('utf-8'))
        with gr.Accordion('Record review decision',open=False):
            state=gr.Dropdown(STATES,value='pending_review',label='Review state')
            level=gr.Dropdown(ILR_LEVELS,label='Provisional ILR')
            kind=gr.Dropdown(['monologue','dialogue','unknown'],value='unknown',label='Listening format')
            auth=gr.Dropdown(['authentic_reading','authentic_audio','authentic_text_synthesized','generated_reading','generated_listening','unknown'],label='Authenticity')
            seconds=gr.Number(label='Measured English rendition seconds (blank if unknown)',value=None,minimum=0)
            notes=gr.Textbox(label='Review notes / measurement exceptions',lines=4)
            rights=gr.Checkbox(label='I reviewed source rights, language, questions, evidence and audio accuracy')
            measures=gr.Checkbox(label='I reviewed the English-based measurement requirements and documented any exception')
            save=gr.Button('Save local decision'); receipt=gr.Markdown()
        export=gr.Button('Build local diagnostic snapshot from approved items')
        gr.Markdown('Snapshot building changes only the local bank. Restart the local demo to load it. Publishing is a separate authorized operation.')
        def show(pid):
            path,item=catalog()[pid]
            from html import escape
            ap=('<p>Original recording · natural speed</p><audio controls preload="metadata" style="width:100%" src="'+escape(gradio_audio_url(local_asset(path.parent,item.audio.path)),quote=True)+'"></audio>') if item.audio else ''
            return (pid,revision(item),ap,review_html(item),item.review.status if item.review.status in STATES else 'pending_review',
                item.passage.target_ilr,item.passage.listening_format,item.passage.authenticity,item.passage.english_rendition_seconds,
                item.review.notes,item.review.reuse_attested,item.review.measurement_attested,'',None,'',
                *[gr.update(value=None) for _ in radios],*[gr.update(visible=False) for _ in groups])
        chooser.change(show,chooser,[current,token,audio,view,state,level,kind,auth,seconds,notes,rights,measures,result,practice,context,*radios,*groups],api_visibility='private')
        def start(pid):
            if not pid: raise gr.Error('Choose a passage first')
            _,item=catalog()[pid]
            if item.review.status=='retired': raise gr.Error('This passage is archived; choose an active draft or approved passage')
            qs=shuffled_bundle(item.questions,seed=revision(item)+'practice')
            from html import escape
            body='<p>'+escape(item.passage.orientation_en)+'</p>'
            body+=('<div style="white-space:pre-wrap">'+escape(item.passage.passage_ru)+'</div>' if item.passage.skill=='reading' else '<p>Listen to the recording above. Transcript and translation appear after submission.</p>')
            return ['',body,dict(id=pid,revision=revision(item),questions=[q.model_dump(mode='json') for q in qs]),'',
                    *[gr.update(choices=[(k+'. '+v,k) for k,v in qs[n].choices.items()],label=qs[n].stem_en,value=None) if n<len(qs) else gr.update(value=None) for n in range(5)],
                    *[gr.update(visible=n<len(qs)) for n in range(5)]]
        load.click(start,current,[view,context,practice,result,*radios,*groups],api_visibility='private')
        def grade(data,*answers):
            if not data: raise gr.Error('Load a practice passage first')
            path,item=catalog()[data['id']]
            if revision(item)!=data['revision']: raise gr.Error('Passage changed; reload practice')
            qs=data['questions']
            if any(a not in q['choices'] for q,a in zip(qs,answers)): raise gr.Error('Answer every question first')
            score=sum(a==q['correct_key'] for q,a in zip(qs,answers))
            url=gradio_audio_url(local_asset(path.parent,item.audio.path)) if item.audio else None
            from types import SimpleNamespace
            responses=[SimpleNamespace(question_id=q['id'],selected_key=a) for q,a in zip(qs,answers)]
            return f'<h3>{score}/{len(qs)} correct · draft practice evaluation only</h3>'+material_html(item.passage,qs,url,responses)
        submit.click(grade,[practice,*radios],result,api_visibility='private')
        def save_review(pid,expected,status,ilr,fmt,authentic,secs,note,attest,measurement):
            if not pid: raise gr.Error('Choose a passage first')
            path,_=catalog()[pid]
            try:
                item=save_decision(path,pid,expected,reviewer,status,ilr,note,attest,measurement,fmt,secs or None,authentic)
            except ValueError as exc: raise gr.Error(str(exc)) from exc
            return revision(item),'Saved locally. No publication. '+item.review.status,review_html(item)
        save.click(save_review,[current,token,state,level,kind,auth,seconds,notes,rights,measures],[token,receipt,view],api_visibility='private')
        export.click(lambda:f'Local snapshot contains {build_local_snapshot()} approved items. Restart local app; live demo unchanged.',outputs=receipt,api_visibility='private')
    return app


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--reviewer',required=True);parser.add_argument('--port',type=int,default=7874)
    args=parser.parse_args()
    # Loopback-only: never expose reviewer mutation endpoints in the public demo.
    roots=[str(ROOT/'data/content_packs'/name/'versions') for name in SOURCE_PACKS]
    audio_paths=[str(local_asset(path.parent,i.audio.path)) for path,i in catalog().values() if i.audio]
    build_app(args.reviewer).launch(server_name='127.0.0.1',server_port=args.port,allowed_paths=audio_paths,
        blocked_paths=[str(ROOT/'.env'),str(ROOT/'.git')],ssr_mode=False,inbrowser=False)
