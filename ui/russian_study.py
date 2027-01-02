"""Local Russian study screen. All source records, mappings and grading stay server-side."""
from base64 import b64encode
from collections import Counter
from html import escape
import os

import gradio as gr

from core import russian_study as study
from core.config import get_settings
from core.demo_hosting import is_hosted_demo
from core.russian_catalog import ROOT, DATABASE, connect
from core.russian_drills import create
from core.private_presets import configured_manifest
from .components import answer_radio


def available():
    if not configured_manifest(ROOT) or not (ROOT/DATABASE).is_file():
        return False
    try:
        with connect():
            return True
    except ValueError:
        return False


def player(raw):
    # Never pass a private path to Gradio's public file cache.
    if not raw:
        return ''
    return ('<audio style="width:100%" controls preload="metadata" controlslist="nodownload" '
            'src="data:audio/mpeg;base64,'+b64encode(raw).decode('ascii')+'"></audio>')


def paragraph(text):
    return '<p style="white-space:pre-wrap;line-height:1.7">'+escape(str(text))+'</p>'


def credits(r):
    src = r['source']
    parts = [src.get(k) for k in ('title','publisher','author','attribution','license','url','license_url')]
    for group in ('audio','transcript'):
        obj = r.get(group,{})
        parts.extend(obj.get(k) for k in ('attribution','license','license_url','source_url'))
    return paragraph(' · '.join(dict.fromkeys(str(x) for x in parts if x)))


def answer_details(r, results=None):
    out = []
    for n,q in enumerate(r['questions']):
        options = {o['id']:o['text'] for o in q['options']}
        key = q['correct_option_id']
        out.append('<h4>'+escape(q['stem'])+'</h4>')
        if results is not None:
            x = results[n]
            out.append(paragraph(('Correct' if x['correct'] else 'Review')+' · '+x['target']+
                                 ' · You chose '+options[x['selected']]))
        else:
            out.append(paragraph(q['skill']+' · '+' / '.join(k+' · '+v for k,v in options.items())))
        out.append(paragraph('Answer · '+options[key]) + paragraph(q['rationale']))
        if q.get('option_rationales'):
            out.append(''.join(paragraph(k+' · '+v) for k,v in q['option_rationales'].items()))
        if q.get('source_feedback'):
            out.append('<details><summary>Original instructor feedback</summary>'+
                       paragraph(q['source_feedback'])+'</details>')
        if q.get('evidence_ru'):
            out.append(paragraph('Supporting text · '+q['evidence_ru']))
        for span in q.get('evidence',[]):
            if 'quote' in span:
                out.append(paragraph(f"{span['start_seconds']}–{span['end_seconds']} s · {span['quote']}"))
            elif 'quote_ru' in span:
                out.append(paragraph(f"{span['paragraph_id']} · {span['start']}–{span['end']} · {span['quote_ru']}"))
    return ''.join(out)


def summary(run, profile, root=ROOT):
    if not run.submitted:
        return paragraph(run.finished + ' No score recorded.')
    results = [x for group in run.submitted for x in group]
    out = [f'<h3>{sum(x["correct"] for x in results)} of {len(results)} correct</h3>']
    if run.tier==study.EVAL:
        e = run.estimate
        if len(run.submitted)>=4 and len(e.evidence_by_ilr)>=2:
            out.append(paragraph(f'Practice estimate · ILR {e.practice_ilr} · 90% model range '
                                 f'{study.nearest_ilr(e.ci_low)} to {study.nearest_ilr(e.ci_high)}'))
        else:
            out.append(paragraph('Too few passages or levels for an estimate.'))
        out.append(paragraph(run.finished+' Provisional pilot. No official score or empirical calibration.'))
        totals = Counter(x['target'] for x in results)
        correct = Counter(x['target'] for x in results if x['correct'])
        out.extend(paragraph(f'{k} · {correct[k]}/{v} correct') for k,v in totals.items())
        with connect(root) as db:
            sources = [credits(study.read(db.execute('SELECT * FROM items WHERE id=?',(i,)).fetchone()))
                       for i in run.used[:len(run.submitted)]]
        out.append('<details><summary>Source credits</summary>'+''.join(sources)+'</details>')
    target,level = study.recommendation(study.progress(profile,root))
    out.append(paragraph(f'Suggested drill · {target} · Level {level}'))
    return ''.join(out)


def progress_view(profile):
    totals = study.progress(profile)
    if not totals:
        return '<p>Submit a passage to start tracking your practice.</p>'
    rows = ['<h3>My progress</h3><p>All attempts, including repeats. Skill tags are practice suggestions.</p>']
    for (tier,level,skill,target),counts in sorted(totals.items()):
        rows.append(paragraph(f'{tier} · {skill.title()} · {level} · {target} · {counts[True]}/{sum(counts.values())}'))
    return ''.join(rows)


def display(run, prompt, drill=None, report=''):
    active = bool(prompt)
    questions = prompt['questions'] if active else []
    material = ''
    if active:
        material = player(prompt['audio']) if prompt['audio'] else (
            '<article lang="ru" style="font-size:1.18rem">'+paragraph(prompt['text'])+'</article>')
    radios = []
    for i in range(3):
        stem, options = questions[i] if i<len(questions) else ('',[])
        radios.append(gr.update(visible=bool(stem),label=f'{i+1}. {stem}',choices=options,value=None))
    return [(run,drill),gr.update(visible=not active),gr.update(visible=active),
            gr.update(value=material,visible=active),*radios,gr.update(value=report,visible=bool(report)),
            gr.update(visible=bool(run and run.tier==study.TRAIN and run.submitted and not active))]


def build_study(exposure):
    if is_hosted_demo():
        raise RuntimeError('Local study only')
    profile = os.getenv('DLPT_STUDY_PROFILE','local')
    with gr.Column(visible=False) as screen:
        back = gr.Button('Back to main menu')
        gr.Markdown('## Russian study')
        session = gr.State()
        report = gr.HTML(visible=False)
        repeat = gr.Button('Try this recording again', visible=False)
        with gr.Column() as setup:
            tier = gr.Radio([study.TRAIN, study.EVAL, study.DRILL],value=study.TRAIN,label='Activity')
            info = gr.Markdown('Listen as often as you like. Submit all answers to unlock the transcript and explanations.')
            level = gr.Radio(['2','2+','3'],value='2',label='Training level')
            modality = gr.Radio(['Listening','Reading'],value='Listening',label='Skill',visible=False)
            target = gr.Dropdown(['Suggested',*study.TARGETS],value='Suggested',label='Focus',visible=False)
            settings = get_settings().model_copy(update={
                'generation_provider':os.getenv('DLPT_DRILL_PROVIDER','disabled')})
            provider_ready = settings.provider_readiness()[0]
            ai = gr.Checkbox(label='Generate an original AI drill using only the level and skill',visible=False)
            start = gr.Button('Start training',variant='primary')
            with gr.Accordion('My progress',open=False) as history:
                stats = gr.HTML()
            history.expand(lambda: progress_view(profile),outputs=stats)
        with gr.Column(visible=False) as task:
            with gr.Row(elem_classes=['demo-panels']):
                material = gr.HTML(elem_classes=['demo-pane'])
                with gr.Column(elem_classes=['demo-pane']):
                    radios = [answer_radio(label=f'Question {i+1}') for i in range(3)]
            with gr.Row():
                leave = gr.Button('End activity')
                submit = gr.Button('Submit answers',variant='primary')

        def options(mode):
            fresh,drill = mode==study.EVAL,mode==study.DRILL
            text = ('Only instructor-approved unseen passages qualify. Up to six passages. Opening one counts as exposure. '
                    'The instructor must start a signed-in pilot for access.'
                    if fresh else 'Short reading drills use broad skill tags. Offline examples are fixed and uncalibrated.'
                    if drill else 'Replay freely. Feedback appears after complete submission.')
            return [text,gr.update(choices=list(study.LEVELS) if fresh or drill else ['2','2+','3'],
                    value='1+' if fresh or drill else '2',visible=not drill,
                    label='Starting level' if fresh else 'Training level'),
                    gr.update(visible=fresh),gr.update(visible=drill,value='Suggested'),
                    gr.update(visible=drill and provider_ready,value=False),
                    gr.update(value='Begin evaluation' if fresh else 'Start drill' if drill else 'Start training'),
                    gr.update(value='',visible=False),gr.update(visible=False)]
        tier.input(options,tier,[info,level,modality,target,ai,start,report,repeat])
        target.input(lambda v:gr.update(visible=v!='Suggested' and provider_ready,label='AI drill level'),target,level)

        def begin(mode,band,skill,focus,use_ai,seen,request: gr.Request):
            if mode==study.EVAL and getattr(request,'username',None)!='learner':
                with connect() as db:
                    published = db.execute("SELECT 1 FROM items WHERE role='evaluation' AND status='approved' AND held=0").fetchone()
                return display(None,None,report=paragraph(
                    'Approved evaluations require the signed-in local pilot. Ask your instructor to start it.'
                    if published else 'Fresh evaluation is waiting for instructor approval. Try Training or Targeted drill.'))
            if mode==study.DRILL:
                if focus=='Suggested':
                    focus,band = study.recommendation(study.progress(profile))
                provider = None
                if use_ai and provider_ready:
                    from core.generation import HostedProvider
                    provider = HostedProvider(settings)
                try:
                    draft = create(focus,band,provider)
                    study.guard_drill(draft)
                except Exception:
                    raise gr.Error('Drill unavailable. Try a different focus or the offline option.') from None
                run = study.Run(mode,'reading',band)
                run.used.append(draft['id'])
                return display(run,study.present(run,draft,draft['body']),draft)
            run = study.Run(mode,skill.lower() if mode==study.EVAL else 'listening',band,6 if mode==study.EVAL else 1)
            prompt = study.assign(run,profile,prior=seen or [])
            return display(run,prompt,report='' if prompt else summary(run,profile))

        def answer(state,*values):
            run,drill = state
            try:
                review = study.grade(run,profile,values[:len(run.assignment)],drill=drill)
            except ValueError as exc:
                raise gr.Error(str(exc)) from None
            if not run.finished:
                prompt = study.assign(run,profile)
                if prompt:
                    return display(run,prompt)
            html = summary(run,profile)
            if review:
                r,results = review
                if run.tier==study.TRAIN:
                    with connect() as db:
                        raw = study.media_bytes(db,ROOT,r['audio']['sha256'])
                    html += player(raw)+'<h3>Transcript</h3>'+paragraph(r['transcript']['text'])+credits(r)
                else:
                    html += paragraph(r['body'])
                html += answer_details(r,results)
            return display(run,None,report=html)

        def again(state):
            previous,_ = state
            if previous.tier!=study.TRAIN or not previous.submitted:
                raise gr.Error('Choose a training passage.')
            run = study.Run(study.TRAIN,'listening',previous.level)
            prompt = study.assign(run,profile,repeat=previous.used[-1])
            return display(run,prompt,report='' if prompt else summary(run,profile))

        def end(state):
            run,_ = state
            run.finished = 'Ended by learner.'
            return display(run,None,report=summary(run,profile))

        outputs = [session,setup,task,material,*radios,report,repeat]
        start.click(begin,[tier,level,modality,target,ai,exposure],outputs)
        submit.click(answer,[session,*radios],outputs,trigger_mode='once')
        repeat.click(again,session,outputs)
        leave.click(end,session,outputs)
    return screen,back
