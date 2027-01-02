"""Local-only, server-rendered News Sprint. Each response contains just the current step."""
from base64 import b64encode
from collections import Counter
from html import escape
import json
import os
import secrets
from pathlib import Path

import gradio as gr

from core import news_sprint as news

CSS = """
#news-sprint {max-width: 850px; width:100%; margin:auto; color:var(--body-text-color);}
#news-sprint .sprint {line-height:1.55; overflow-wrap:anywhere;}
#news-sprint .bar {background:#25256b; color:white; padding:14px 18px; border-radius:9px;
 display:flex; flex-wrap:wrap; justify-content:space-between; gap:8px; align-items:center;}
#news-sprint .bar strong {font-size:1.2rem; color:white;}
#news-sprint .bar span {color:white; font-weight:600;}
#news-sprint .card {padding:18px; margin:14px 0; border:1px solid var(--border-color-primary); border-radius:10px;}
#news-sprint h3 {margin:0 0 10px; font-size:1.1rem; font-weight:650;}
#news-sprint p {margin:10px 0;}
#news-sprint .small {font-size:.9rem; color:var(--body-text-color); opacity:.85;}
#news-sprint .grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr)); gap:12px;}
#news-sprint select, #news-sprint button, #news-sprint a.export {font:inherit; background:var(--background-fill-secondary);
 color:inherit; border:1px solid var(--border-color-primary); padding:9px 14px; border-radius:7px; cursor:pointer;}
#news-sprint select {display:block; width:100%; margin-top:4px; appearance:auto;}
#news-sprint button, #news-sprint a.export {display:inline-block; margin:6px 6px 4px 0; font-weight:600;}
#news-sprint button.main {background:#2454aa; color:white; border-color:#2454aa;}
#news-sprint button:hover, #news-sprint .option:hover {border-color:#408ad5;}
#news-sprint .option {padding:10px; border:1px solid var(--border-color-primary); border-radius:7px;
 margin:7px 0; display:flex; align-items:baseline; gap:10px; cursor:pointer;}
#news-sprint .option:has(:checked) {border-color:#408ad5; background:#408ad516;}
#news-sprint input {accent-color:#2454aa; flex-shrink:0;}
#news-sprint .quote {font-size:1.12rem; padding:9px 14px; border-left:3px solid #408ad5;}
#news-sprint summary {cursor:pointer; font-weight:600; margin:12px 0;}
#news-sprint progress {display:block; width:100%; accent-color:#2454aa; margin-bottom:12px;}
#news-sprint .line {display:flex; justify-content:space-between; border-bottom:1px solid var(--border-color-primary); padding:6px 0;}
#news-sprint .warn {color:var(--error-text-color); font-weight:600;}
#news-sprint [hidden] {display:none!important;}
"""


def button(action, text, primary=False):
    return (f'<button type="button" class="{"main" if primary else ""}" '
            f'data-action="{escape(action)}">{escape(text)}</button>')


def select(name, label, values):
    options = ''.join(f'<option value="{escape(k)}">{escape(v)}</option>' for k,v in values.items())
    return f'<label>{label}<select name="{name}">{options}</select></label>'


def stats(attempts):
    counts, errors = Counter(), Counter()
    rows = []
    for repeated, mode in ((False, 'First listens'), (True, 'Repeat listens')):
        scores = [s for a in attempts if a['repeated'] == repeated for s in a['results']]
        if scores:
            rows.append(f'<div class="line">{mode}<b>{sum(s["correct"] for s in scores)} / {len(scores)}</b></div>')
        for s in scores:
            counts[s['skill']] += 1
            errors[s['skill']] += int(not s['correct'])
    for tag, wrong in errors.most_common():
        rows.append(f'<div class="line">{escape(tag)}<b>{wrong} missed of {counts[tag]}</b></div>')
    return ''.join(rows)


def retry_controls(attempts):
    missed = news.misses(attempts)
    if not missed:
        return ''
    skills = {s['code']:s['skill'] for a in attempts for s in a['results'] if not s['correct']}
    options = {'':f'All missed clips ({len(missed)})'}
    for code, label in sorted(skills.items()):
        count = len(news.misses(attempts, code))
        if count:
            options[code] = f'{label} ({count})'
    return ('<div class="card"><h3>Targeted retry</h3><p>Repeat both questions on clips with a missed detail. '
            'A correct retry clears that detail from your practice queue.</p>' +
            select('focus', 'Practice focus', options) + button('retry','Retry misses',True) + '</div>')


def shell(body, label, ticket='', message=''):
    return (f'<div class="sprint" data-render="{secrets.token_hex(8)}" data-ticket="{ticket}">'
            '<div class="bar"><strong>Russian News Sprint</strong>'
            f'<span>{escape(label)}</span></div><p role="alert" class="warn">{escape(message)}</p>{body}</div>')


def home(attempts, message=''):
    filters = (select('group','Round',{**{str(i):f'Set {i} · 5 clips' for i in range(1,5)}, '':'All sets'}) +
               select('level','Practice target',{'':'Any level','1+':'1+','2':'2'}) +
               select('speed','Estimated delivery',{'':'Any speed','fast':'150+ words/min','slow':'Under 150 words/min'}) +
               select('scene','Recording conditions',{'':'All recordings',**news.SCENES}))
    body = ('<div class="card"><h3>One listen. Two details.</h3><p>Listen at the original speed, then choose exactly '
            'what the report supports. Review each answer before the next clip.</p><div class="grid">'+filters+
            '</div><p><label><input type="checkbox" name="preview"> Preview choices before listening</label></p>'+
            button('start','Start round',True)+
            '<p class="small">Filters apply within your selected set. Field recordings include background sounds. '
            'Only one clip is labeled live by its source. Some reports cover violence or disasters.</p></div>')
    if attempts:
        body += retry_controls(attempts)
        body += f'<details class="card"><summary>My practice history · {len(attempts)} clips completed</summary>'
        body += stats(attempts) + '<p>Includes repeat plays. Categories suggest what to practice.</p></details>'
    return shell(body+'<p class="small">Private draft practice · No placement score</p>', 'Listening training', message=message)


def audio_tag(audio):
    return f'<audio preload="auto" src="data:audio/mpeg;base64,{b64encode(audio).decode()}"></audio>'


def prompt(run, audio=None, root=news.ROOT):
    answer = run.phase == 'answer'
    if run.phase == 'ready':
        body = '<p>Original speed · One listen</p>'+button('play','Play clip',True)
    elif run.phase == 'playing':
        body = (audio_tag(audio)+'<progress value="0" max="1"></progress>'
                '<p role="status">Starting audio…</p><button type="button" data-resume hidden>Continue listening</button>')
    else:
        body = '<p>Choose one answer for each question.</p>'
    if answer or run.preview:
        for i, (stem, options) in enumerate(news.choices(run, root)):
            body += f'<div class="card"><h3 id="ns-q{i}">{i+1}. {escape(stem)}</h3>'
            body += f'<div role="radiogroup" aria-labelledby="ns-q{i}">'
            for letter, text in options:
                radio = f'<input type="radio" name="q{i}" value="{letter}">' if answer else ''
                body += f'<label class="option">{radio}<b>{letter}</b><span>{escape(text)}</span></label>'
            body += '</div></div>'
    else:
        body += '<p>Both questions will appear after the recording ends.</p>'
    if answer:
        body += button('submit','Submit both answers',True)
    return shell(body+button('end','End round'), f'Clip {len(run.attempts)+1} of {len(run.clips)}', run.ticket)


def review(run, r, audio):
    scores = run.attempts[-1]['results']
    a, src = r['audio'], r['source']
    body = (audio_tag(audio)+f'<p><b>{escape(r["title"])}</b> · Practice target {r["training_target"]} · '
            f'Source level {src["source_level"]} · ~{r["estimated_wpm"]} words/min</p>'
            '<button type="button" data-from="0">Replay full clip</button><span role="status"></span>')
    for q, score in zip(r['questions'], scores):
        key, pick, cue = q['correct_option_id'], score['selected'], q['evidence'][0]
        opts = {o['id']:escape(o['text']) for o in q['options']}
        why = {k:escape(v) for k,v in q['option_rationales'].items()}
        verdict = 'Correct' if score['correct'] else 'Review'
        body += (f'<section class="card"><h3>{verdict} · {escape(q["skill"])}</h3><p>{escape(q["stem"])}</p>')
        if pick != key:
            body += f'<p><b>You chose</b> · {opts[pick]}</p><p>{why[pick]}</p>'
        body += (f'<p><b>Correct answer</b> · {opts[key]}</p><p>{why[key]}</p>'
                 f'<p class="quote" lang="ru">{escape(cue["quote"])}</p>'
                 f'<button type="button" data-from="{cue["start_seconds"]}" data-to="{cue["end_seconds"]}">'
                 f'Replay evidence · {cue["start_seconds"]:.2f}–{cue["end_seconds"]:.2f} s</button>'
                 '<details><summary>Compare all choices</summary>')
        for letter, oid in run.assignment[q['id']].items():
            body += f'<p><b>{letter}. {opts[oid]}</b><br>{why[oid]}</p>'
        body += '</details></section>'
    body += ('<div class="card"><details><summary>Russian transcript</summary>'
             f'<p lang="ru">{escape(r["transcript"]["text"])}</p></details>'
             f'<details><summary>English translation</summary><p>{escape(r["english_translation"])}</p></details>'
             f'<details><summary>Recording and source</summary><p>{escape(r["listening_conditions"])}</p>'
             f'<p>{escape(news.SCENES[r["ambient_category"]])} · Source interval '
             f'{a["clip_start_in_released_file_seconds"]:.2f}–{a["clip_end_in_released_file_seconds"]:.2f} s</p>'
             f'<a href="{escape(src["url"])}" target="_blank" rel="noopener noreferrer">{escape(src["title"])}</a>'
             f'<p>{escape(src["publisher"])} · {escape(src["attribution"])}</p></details></div>')
    last = len(run.attempts) == len(run.clips)
    body += button('next','Round summary' if last else 'Next clip',True)
    if not last:
        body += button('end','End round')
    return shell(body, f'Clip {len(run.attempts)} of {len(run.clips)} · {sum(s["correct"] for s in scores)} / 2 correct', run.ticket)


def summary(run):
    scores = [s for a in run.attempts for s in a['results']]
    payload = json.dumps(dict(package_id=news.PACKAGE, attempts=run.attempts)).encode()
    body = (f'<div class="card"><h3>{sum(s["correct"] for s in scores)} of {len(scores)} correct</h3>'
            f'<p>{len(run.attempts)} of {len(run.clips)} clips completed · '
            f'{"Choice preview" if run.preview else "Choices after audio"}</p>'+stats(run.attempts)+
            '<p>Categories suggest what to practice. These results do not determine a DLPT level.</p></div>'+
            retry_controls(run.attempts)+button('home','Choose round')+
            f'<a class="export" download="news-sprint-results.json" href="data:application/json;base64,{b64encode(payload).decode()}">'
            'Export results</a>')
    return shell(body, 'Round summary', run.ticket)


def step(run, event, profile, root=news.ROOT):
    action = event['action']
    news.require(event.get('ticket','') == (run.ticket if run else ''), 'That screen has closed.')
    if action == 'home' or (action == 'end' and run and not run.attempts):
        return None, home(news.history(profile,root))
    if action == 'start' and not run:
        try:
            run = news.start(root, group=event['group'], level=event['level'], speed=event['speed'],
                             scene=event['scene'], preview=event.get('preview') == 'on')
        except ValueError as exc:
            return None, home(news.history(profile,root),str(exc))
    elif action == 'retry' and (not run or run.phase == 'done'):
        attempts = run.attempts if run else news.history(profile,root)
        clips = news.misses(attempts, event.get('focus',''))
        run = news.start(root, retry=clips, preview=run.preview if run else event.get('preview')=='on')
    elif not run:
        raise ValueError('Choose a round first.')
    elif action == 'play':
        return run, prompt(run,news.play(run,profile,root),root)
    elif action == 'ended':
        news.finish_listen(run)
    elif action == 'submit':
        r, audio = news.submit(run,profile,[event.get('q0'),event.get('q1')],root)
        return run, review(run,r,audio)
    elif action == 'next':
        news.advance(run,root)
    elif action == 'end':
        run.phase = 'done'
    else:
        raise ValueError('Unknown practice action.')
    return run, summary(run) if run.phase == 'done' else prompt(run,root=root)


def build_news(menu, entry):
    profile = os.getenv('DLPT_STUDY_PROFILE','local')
    state = gr.State()
    with gr.Column(visible=False) as screen:
        back = gr.Button('Back to main menu')
        area = gr.HTML(elem_id='news-sprint', js_on_load=Path(__file__).with_name('news_sprint.js').read_text('utf8'))
        event = gr.Textbox(elem_id='news-event', elem_classes=['event-bridge'])
        send = gr.Button('News event',elem_id='news-send',elem_classes=['event-bridge'])

    def handle(run, payload):
        try:
            return step(run,json.loads(payload),profile)
        except (ValueError, KeyError, TypeError, OSError):
            raise gr.Error('Unable to complete that step. Check both answers or return to the main menu.') from None

    entry.click(lambda: [gr.update(visible=False),gr.update(visible=True),None,home(news.history(profile))],
                outputs=[menu,screen,state,area])
    back.click(lambda: [gr.update(visible=True),gr.update(visible=False),None,''],outputs=[menu,screen,state,area])
    send.click(handle,[state,event],[state,area],show_progress='hidden',trigger_mode='once',
               js="(s,e) => [s,document.querySelector('#news-event textarea, #news-event input').value]")
