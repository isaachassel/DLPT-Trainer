"""Simple language and skill selection over the adaptive simulation engine."""
from pathlib import Path
from hashlib import sha256
import html
import time

import gradio as gr

from core.audio import gradio_audio_url
from core.news_sprint import available as news_available
from core.constants import SIMULATION_MODE_LABEL
from core.demo_reporting import build_demo_report
from core.demo_hosting import is_hosted_demo
from core.preset_bank import PUBLIC_INTROS
from core.session import demo_listening_ready, mark_listening_play
from ui import callbacks as cb
from ui.components import answer_radio
from ui.layout import CUSTOM_CSS as BASE_CSS
from ui import news_sprint

CUSTOM_CSS = BASE_CSS + news_sprint.CSS + """
.demo-shell {max-width: 1180px; margin: 24px auto;}
.demo-setup {max-width: 760px; width: 100%; margin: 0 auto;}
.demo-test {border: 2px solid #25256b; border-radius: 4px; overflow: hidden; gap: 0 !important;}
.demo-test-title {background: #25256b; color: white; padding: 10px 18px; font-weight: 700;}
.demo-panels {gap: 0 !important; align-items: stretch; background: var(--background-fill-primary);}
.demo-pane {padding: 20px !important; min-width: 0 !important; flex-wrap: nowrap !important; overflow-anchor: none;}
.demo-pane > * {flex-shrink: 0 !important; min-width: 0 !important; width: 100%;}
.demo-reading .demo-pane {height: clamp(380px, 60vh, 680px); overflow-y: auto; scrollbar-gutter: stable;}
.demo-reading .demo-source {border-right: 2px solid #b5b5ca;}
.demo-test .passage-card {border: 0; border-radius: 0; padding: 0; line-height: 1.8;}
.demo-end-marker {border-top: 2px solid #be4b55; padding-top: 8px; margin-top: 18px; color: var(--body-text-color-subdued); font-size: .8rem;}
.demo-listening .demo-panels {flex-direction: column;}
.demo-listening .demo-source, .demo-listening .demo-questions {flex-basis: auto !important;}
.demo-listening .demo-source .demo-end-marker {display: none;}
.demo-status-bar {border-top: 2px solid #25256b; padding: 12px; align-items: center; gap: 14px; background: var(--background-fill-secondary);}
.demo-status-bar > * {min-width: 150px !important;}
.demo-status-bar .timer-card {margin: 0;}
@media (max-width: 700px) {
  .demo-shell {margin: 12px auto;}
  .demo-reading .demo-panels {flex-direction: column;}
  .demo-reading .demo-pane {height: auto; max-height: none; overflow: visible;}
  .demo-reading .demo-source {border-right: 0; border-bottom: 2px solid #b5b5ca;}
  .demo-pane {padding: 14px !important;}
}
.demo-intro {color: #667085; font-size: 1.05rem;}
.demo-audio button {padding: 12px 22px; border-radius: 9px; border: 1px solid #345995; cursor: pointer; font: inherit;}
.demo-audio [data-demo-status] {margin-top: 12px;}
.demo-result {padding: 24px; border: 1px solid var(--border-color-primary); border-radius: 12px;}
.demo-result p {margin: 12px 0; line-height: 1.55;}
.demo-result h2 {font-size: 1.4rem; margin-bottom: 20px;}
.demo-result h3 {font-size: 1.1rem; margin: 20px 0 10px;}
.demo-result .demo-result-label {margin-bottom: 0;}
.demo-result .demo-result-level {font-size: 2rem; font-weight: 700; margin-top: 0;}
.demo-result-confidence {border-left: 4px solid #b88326; padding: 12px 18px; margin: 18px 0; background: var(--background-fill-secondary);}
.demo-result table {width: 100%; border-collapse: collapse;}
.demo-result th, .demo-result td {text-align: left; padding: 8px; border-bottom: 1px solid var(--border-color-primary);}
.demo-result details {border-top: 1px solid var(--border-color-primary); padding: 14px 0;}
.demo-result summary {cursor: pointer; font-weight: 600;}
.demo-result h4 {margin-top: 18px; font-weight: 600;}
.demo-result-note {font-size: .9rem; color: var(--body-text-color-subdued);}
.teacher-review-content {line-height:1.65; overflow-wrap:anywhere;}
.teacher-review-content h2,.teacher-review-content h3,.teacher-review-content h4 {margin:20px 0 10px; font-weight:700;}
.teacher-review-content p,.teacher-review-content ul {margin:12px 0;}
.teacher-review-content a {text-decoration:underline;}
.public-test {--exam-blue: #191970; --exam-link: #00009b;}
.public-test .demo-test, .public-test .demo-setup {
  color-scheme: light; font-family: Arial, sans-serif;
  --body-text-color: #111; --body-text-color-subdued: #303044;
  --block-label-text-color: #111; --block-title-text-color: #111;
  --background-fill-primary: white; --background-fill-secondary: white;
  --block-background-fill: white; --input-background-fill: white;
  --checkbox-label-background-fill: white; --checkbox-label-text-color: #111;
  --checkbox-label-background-fill-selected: #e9efff; --checkbox-label-text-color-selected: #111;
  --checkbox-background-color-selected: var(--exam-blue);
  --checkbox-border-color-selected: var(--exam-blue);
  --checkbox-label-border-color-selected: var(--exam-blue);
  --input-border-color: #9090a0; --color-accent: var(--exam-blue);
  background: white; border: 3px solid var(--exam-blue); border-radius: 0;
}
.public-test .demo-setup {padding: clamp(14px, 3vw, 28px) !important;}
.public-test .demo-setup button.primary, .public-test .demo-audio button,
.public-test .demo-test-title, .public-test .demo-status-bar,
.public-test [data-demo-status][data-playing] {
  background: var(--exam-blue) !important; color: white !important;
  border-radius: 0; text-align: center; font-weight: bold;
}
.public-test .demo-reading .listening-title, .public-test .demo-listening .reading-title {display:none;}
.public-test .demo-status-bar :is(p, strong, .timer-card), .public-test .demo-test-title span {color: white !important;}
.public-test .demo-status-bar .timer-card {border: none; background: transparent;}
.public-test .demo-status-bar button.primary {
  background: #f4f4fa !important; color: var(--exam-blue) !important;
  border: 2px outset white; border-radius: 2px; font-weight: bold;
}
.public-test .demo-pane :is(h3, em), .public-test .demo-end-marker {color: var(--exam-link) !important;}
.public-test .demo-end-marker {border-color: #d32e38;}
.public-test .demo-pane :is(p, strong, label), .public-test .demo-setup p {color: #111 !important;}
.public-test .demo-questions fieldset {padding: 0 !important; border: 0 !important;}
.public-test .demo-questions label:has(input[type=radio]) {
  width: 100%; margin: 0; padding: 7px 8px; border-radius: 2px; box-shadow: none;
}
.public-test .demo-questions label:has(input[type=radio]:checked) {background: #e9efff;}
.public-test .demo-audio {border: none; padding: 0; color: #111;}
.public-test [data-demo-status][data-playing] {padding: 12px 22px; width: fit-content; margin: 0;}
.public-test .demo-listening .demo-source {padding-bottom: 0 !important;}
.public-test .demo-listening .demo-questions {border: none;}
.public-test .demo-panels {color: #111;}
"""
AUDIO_JS = Path(__file__).with_name('demo_audio.js').read_text(encoding='utf-8')
# The first three inputs are session, passage and nonce. Keep playback running
# on incomplete submissions so the learner can still answer the other question.
PUBLIC_SUBMIT_JS = """(...args) => {
  if (args[3] != null && args[4] != null) document.demoAudioBinding?.stopForSubmit();
  return args;
}"""
TIMER_JS = r"""
const bind = () => {
  const clock = document.getElementById('demo-section-timer')?.querySelector('[data-demo-deadline]');
  if (clock && document.demoPanePassage !== clock.dataset.demoPassage) {
    // Wait for Gradio's other outputs to settle before resetting their scroll.
    requestAnimationFrame(() => requestAnimationFrame(() => {
      if (!clock.isConnected) return;
      for (const [id, label] of [['demo-source-pane', 'Passage'], ['demo-question-pane', 'Questions']]) {
        const pane = document.getElementById(id);
        if (pane) {
          pane.scrollTop = 0; pane.scrollLeft = 0;
          pane.tabIndex = 0; pane.setAttribute('role', 'region'); pane.setAttribute('aria-label', label);
        }
      }
    }));
    document.demoPanePassage = clock.dataset.demoPassage;
  }
  if (document.demoTimerClock === clock) return;
  if (document.demoTick) clearInterval(document.demoTick);
  document.demoTimerClock = clock;
  if (!clock) return;
  const draw = () => {
    if (!clock.isConnected) { clearInterval(document.demoTick); return; }
    const seconds = Math.max(0, Math.ceil((Number(clock.dataset.demoDeadline) - Date.now()) / 1000));
    clock.textContent = `Time remaining: ${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
    if (!seconds && !clock.dataset.sent) {
      clock.dataset.sent = 'true';
      clearInterval(document.demoTick);
      const host = document.getElementById('timer-expired-trigger');
      const button = host && (host.querySelector('button') || host);
      if (button) button.click();
    }
  };
  document.demoTick = setInterval(draw, 1000); draw();
};
if (document.demoTimerObserver) document.demoTimerObserver.disconnect();
document.demoTimerObserver = new MutationObserver(bind);
document.demoTimerObserver.observe(document.body, {childList: true, subtree: true,
  attributes: true, attributeFilter: ['data-demo-passage']});
bind();
"""
TAIL = 10 + cb.MAX_SLOTS * 2


def _browser_id(value):
    # Source widget codes are also locators for the original instructor keys.
    if value and value.startswith(('ru-sls-qhrwp4-', 'sls-widget-')):
        return sha256(value.encode()).hexdigest()
    return value


def _seen_families(browser_ids):
    known = {_browser_id(p.family_id): p.family_id for p in cb.PRESET_BANK.passages.values()
             if p.family_id and p.source_type == 'authentic/permission-granted'}
    return [known.get(value, value) for value in (browser_ids or []) if isinstance(value, str)]


def audio_markup(state, bundle):
    if state.current_listening_completed >= 2:
        return '<div class="controlled-audio-wrap">Both listens complete. Submit your answers when ready.</div>'
    asset = cb._session_bank(state).get_audio(bundle['passage']['audio_asset_id'])
    source = html.escape(gradio_audio_url(asset.path), quote=True)
    intro = ''
    if state.public_test and not state.current_listening_plays:
        genre = bundle['passage']['genre']
        if genre not in PUBLIC_INTROS:
            raise ValueError('Unknown public audio introduction')
        path = f'intro-{genre}.mp3'
        intro = html.escape(gradio_audio_url('data/public_test/audio/' + path), quote=True)
    guidance = ('Submit both answers during playback to skip the rest.'
                if state.public_test else 'Listen twice, with a beep between plays.')
    return f'''<div class="controlled-audio-wrap demo-audio">
      <audio data-demo-audio="true" data-session="{state.session_id}"
        data-passage="{_browser_id(state.current_passage_id)}" data-round="{state.current_listening_completed + 1}"
        data-started="{str(state.current_listening_plays > state.current_listening_completed).lower()}"
        data-intro="{intro}" src="{source}" preload="metadata" playsinline></audio>
      <button type="button" data-demo-play>Play passage · two listens</button>
      <div data-demo-status role="status" aria-live="polite">{guidance}</div>
    </div>'''


def present(result, *, preserve_audio=False):
    """Map the full application's result into the deliberately small demo UI."""
    state, bundle, nonce = result[:3]
    active = bool(state and state.status == 'active' and bundle)
    listening = active and bundle['passage']['skill'] == 'listening'
    if active:
        section = state.active_skill.title()
        progress = f'**{section}** · {state.completed_count(state.active_skill)} of 12 questions completed'
        # Show actionable validation errors without the full administrative status.
        if state.last_error:
            progress += '\n\n' + html.escape(state.last_error)
        status = gr.update(value=progress, visible=True)
    else:
        status = result[3]
    finished = bool(state and state.status != 'active')
    if finished:
        status = gr.update(value='', visible=False)
    report = gr.update(value=build_demo_report(state, cb._session_bank(state)) if finished else '', visible=finished)
    audio = (gr.skip() if preserve_audio else gr.update(
        value=audio_markup(state, bundle) if listening else '', visible=bool(listening)))
    can_submit = active and (not listening or demo_listening_ready(state))
    timer = gr.update(value=(f'<div class="timer-card" data-demo-passage="{html.escape(_browser_id(state.current_passage_id), quote=True)}" data-demo-deadline="{int(state.skill_deadline_epoch * 1000)}" role="timer">Time remaining</div>'
                             if active else ''), visible=active)
    orientation, text = result[5:7]
    if active and state.public_test:
        number = len(state.completed_passage_ids) + 1
        orientation = gr.update(value=f"### Passage {number}\n\n*{bundle['passage']['orientation_en']}*", visible=True)
        text = gr.update(value='' if listening else bundle['passage']['passage_ru'], visible=not listening)
    return [state, bundle, nonce, status, timer, orientation, text, audio,
            *result[10:TAIL],
            gr.update(visible=active, elem_classes=['demo-test', 'demo-listening' if listening else 'demo-reading']),
            gr.update(value='Submit answers', visible=active, interactive=can_submit),
            report, gr.update(visible=not active),
            gr.update(value='Begin test' if not state else 'Start a new test', interactive=not active)]


def start_demo(language, skill='Reading', starting_level='1+', seen_family_ids=None, *, public=False):
    if public and language != 'Russian':
        raise gr.Error('Only Russian is available in the public test.')
    if language not in ('Russian', 'Chinese'):
        raise gr.Error('Choose Russian or Chinese.')
    if skill not in ('Reading', 'Listening'):
        raise gr.Error('Choose Reading or Listening.')
    if not public and starting_level not in ('1+', '2'):
        raise gr.Error('Choose Level 1+ or Level 2 as your starting difficulty.')
    result = cb.start_session_callback(
        SIMULATION_MODE_LABEL, skill, '1+', '2',
        'Shortened practice — 12 questions per skill / 30 minutes', 'Strict countdown',
        [], [], 'End of session', False, False, 'Automatic natural Russian voice', 'Normal', '',
        language_label='Mandarin Chinese' if language == 'Chinese' else 'Russian',
        public_test=public, simulation_start_level=starting_level, seen_family_ids=_seen_families(seen_family_ids), progress=None)
    state = result[0]
    if state:
        state.demo_mode = True
        cb.STORAGE.save_checkpoint(state)
    else:
        # Setup failures must remain visible while the test panel is hidden.
        if public and seen_family_ids:
            bank = cb.public_bank()
            if not any(p.family_id not in seen_family_ids for p in bank.active_passages(skill.lower(), 'ru')):
                raise gr.Error(f'You have used all available Russian {skill.lower()} passages in this browser. Try the other skill.')
        message = result[3].get('value', '') if isinstance(result[3], dict) else str(result[3])
        raise gr.Error(message or 'Unable to begin a test. Check that approved passages are available.')
    return present(result)


def audio_event(state, event):
    """Idempotent, ordered browser events bound to the current session/passage."""
    skip = (state, gr.skip(), gr.skip())
    if not state or not state.demo_mode or state.status != 'active' or state.active_skill != 'listening':
        return skip
    parts = (event or '').split('|')
    if len(parts) != 3 or parts[:2] != [state.session_id, _browser_id(state.current_passage_id)]:
        return skip
    phase = parts[2]
    plays, completed = state.current_listening_plays, state.current_listening_completed
    expected = {(0, 0): 'start1', (1, 0): 'end1', (1, 1): 'start2', (2, 1): 'end2'}.get((plays, completed))
    if phase != expected:
        return skip
    if phase.startswith('start'):
        mark_listening_play(state)
    else:
        state.current_listening_completed += 1
    cb.STORAGE.save_checkpoint(state)
    done = state.current_listening_completed == 2
    return state, gr.update(interactive=demo_listening_ready(state)), gr.update(
        value=f'**Listening** · {state.completed_count("listening")} of 12 questions completed'
              + ('\n\nBoth listens complete. You can submit your answers.' if done else ''), visible=True)


def submit_demo(state, bundle, nonce, *answers):
    if not state or not state.demo_mode:
        raise gr.Error('Begin a demo test first.')
    prior = state.current_passage_id
    state.last_error = None
    result = cb.submit_passage_callback(state, bundle, nonce, *answers, progress=None)
    unchanged = bool(result[1] and result[0].current_passage_id == prior)
    return present(result, preserve_audio=unchanged)


def expire_demo(state, bundle, nonce):
    expired_skill = (state.active_skill if state and state.status == 'active'
                     and state.skill_deadline_epoch is not None
                     and time.time() >= state.skill_deadline_epoch else None)
    if expired_skill:
        state.assessment_end_reasons[expired_skill] = 'time_limit'
    result = cb.expire_section_callback(state, bundle, nonce)
    unchanged = bool(result[1] and bundle and result[1]['passage']['id'] == bundle['passage']['id'])
    return present(result, preserve_audio=unchanged)


def restore_demo(request: gr.Request):
    """Optional checkpoint link without extra setup controls."""
    code = request.query_params.get('resume', '')
    if not code:
        return [gr.skip()] * (13 + cb.MAX_SLOTS * 2)
    if is_hosted_demo():
        raise gr.Error('Saved-report links are available only in the local demo. Begin a new test here.')
    saved = cb.STORAGE.load_checkpoint(code)
    if not saved.demo_mode:
        raise gr.Error('This checkpoint is not a demo test.')
    return present(cb.resume_session_callback(code, progress=None))


def menu_view(destination):
    """Exactly one top-level view is visible; hidden test state is preserved."""
    if destination not in {'menu', 'test', 'teacher'}:
        raise ValueError('Unknown menu destination')
    return [gr.update(visible=destination == name) for name in ('menu', 'test', 'teacher')]


def build_app(qa_banner=None, *, public=False):
    from ui.russian_study import available, build_study
    study_enabled = not public and available() and not qa_banner
    news_enabled = not public and not qa_banner and news_available()
    with gr.Blocks(title='DLPT-style Adaptive Test · Demo', analytics_enabled=False) as app:
        with gr.Column(elem_classes=['app-shell', 'demo-shell'] + (['public-test'] if public else [])):
            gr.Markdown('# Russian practice test' if public else '# Language practice')
            if qa_banner:
                gr.Markdown(qa_banner)
            gr.Markdown('Independent practice · Results are unofficial and uncalibrated.', elem_classes=['demo-intro'])
            state, bundle, nonce = gr.State(), gr.State(), gr.State()
            # Only public family IDs, no identity, answers or secrets. This is a
            # best-effort same-browser exposure memory, not an account system.
            exposure = gr.BrowserState([], storage_key='dlpt-passage-families-v1',
                                       secret='public-passage-family-exposure-v1')
            if not public:
                with gr.Column(visible=True) as menu:
                    gr.Markdown('## What would you like to do?')
                    with gr.Row():
                        test_choice = gr.Button('Language test', variant='primary')
                        teacher_choice = gr.Button('Teacher preview')
                        if study_enabled:
                            study_choice = gr.Button('Russian study')
                        if news_enabled:
                            news_choice = gr.Button('News Sprint')
                    gr.Markdown('**Language test:** take an adaptive reading or listening assessment.\n\n'
                                '**Teacher preview:** review authentic passages, recordings and answer keys.')
                    if study_enabled:
                        gr.Markdown('**Russian study** · Practice SLS listening, review weak skills, or join an approved pilot.')
                    if news_enabled:
                        gr.Markdown('**News Sprint** · Train with short Russian news clips at original speed.')
            if news_enabled:
                news_sprint.build_news(menu, news_choice)
            if study_enabled:
                study_screen, study_back = build_study(exposure)
                study_choice.click(lambda: [gr.update(visible=False),gr.update(visible=True)],
                                   outputs=[menu,study_screen])
                study_back.click(lambda: [gr.update(visible=True),gr.update(visible=False)],
                                 outputs=[menu,study_screen])
            if not public:
                from ui.teacher_preview import build_teacher_preview
                with gr.Column(visible=False) as teacher_view:
                    teacher_back = gr.Button('Back to main menu')
                    teacher_audio = build_teacher_preview(exposure)
            with gr.Column(visible=public) as assessment_view:
                if not public:
                    gr.Markdown('## Language test')
                report = gr.HTML(visible=False, js_on_load=Path(__file__).with_name('review_audio.js').read_text(encoding='utf-8'))
                with gr.Column(elem_classes=['demo-setup']) as setup:
                    if public:
                        language = gr.State('Russian')
                        gr.Markdown('Each test starts at Level 2 and adapts from 0+ through 3. '
                                    'Levels 0+ and 1 use AI-generated everyday situations. Higher levels use '
                                    'authentic Russian material. Sources and translations appear in your results.')
                    else:
                        test_back = gr.Button('Back to main menu')
                        language = gr.Radio(['Russian', 'Chinese'], value='Russian', label='Choose your language')
                    skill = gr.Radio(['Reading', 'Listening'], value='Reading', label='Choose your test')
                    starting_level = gr.State('2') if public else gr.Radio(
                        [('Preparation · Level 1+', '1+'), ('Advanced practice · Level 2', '2')],
                        value='1+', label='Choose your starting difficulty')
                    if public:
                        gr.Markdown('A short spoken introduction precedes each listening passage.')
                    else:
                        gr.Markdown('Your answers guide the next passage and your practice estimate.')
                    gr.Markdown('This browser remembers passages you have seen so they are not reused '
                                'as fresh test material. This does not carry across devices or cleared browser storage.')
                    listening_instructions = (
                        'In Listening, you can submit both answers as soon as the Russian audio starts. '
                        'Submitting stops playback. Otherwise, the passage plays twice with a beep in between. '
                        if public else
                        'In Listening, each recording plays twice, with a beep between listens. Answer every question, then submit. '
                    )
                    gr.Markdown('**One skill per test** · about 12 questions · up to 30 minutes. '
                                'Questions about the same passage stay together.\n\n'
                                + listening_instructions +
                                'You cannot return to a submitted passage. Results appear at the end.')
                    begin = gr.Button('Begin test', variant='primary')
                with gr.Column(visible=False, elem_classes=['demo-test']) as test:
                    gr.HTML('<div class="demo-test-title">Russian '
                            '<span class="reading-title">Reading</span><span class="listening-title">Listening</span> '
                            'Comprehension Practice Test</div>' if public else
                            '<div class="demo-test-title">Language comprehension · Practice assessment</div>')
                    with gr.Row(elem_classes=['demo-panels']):
                        with gr.Column(scale=1, min_width=0, elem_classes=['demo-pane', 'demo-source'], elem_id='demo-source-pane'):
                            orientation = gr.Markdown(visible=False)
                            passage = gr.Markdown(visible=False, elem_classes=['passage-card'])
                            audio = gr.HTML(visible=False, js_on_load=AUDIO_JS, elem_id='demo-audio-player')
                            gr.HTML('<div class="demo-end-marker">End of passage</div>')
                        with gr.Column(scale=1, min_width=0, elem_classes=['demo-pane', 'demo-questions'], elem_id='demo-question-pane'):
                            gr.Markdown('### Questions')
                            question_outputs, answers = [], []
                            for i in range(cb.MAX_SLOTS):
                                question_outputs.append(gr.Markdown(visible=False))
                                answer = answer_radio(visible=False, label=f'Question {i+1}')
                                question_outputs.append(answer)
                                answers.append(answer)
                            gr.HTML('<div class="demo-end-marker">End of questions for this passage</div>')
                    with gr.Row(elem_classes=['demo-status-bar']):
                        status = gr.Markdown(visible=False)
                        timer = gr.HTML(visible=False, js_on_load=TIMER_JS, elem_id='demo-section-timer')
                        submit = gr.Button('Submit answers', variant='primary', visible=False)
            event = gr.Textbox(elem_id='demo-audio-event', elem_classes=['event-bridge'])
            confirm_audio = gr.Button('Audio event', elem_id='demo-audio-confirm', elem_classes=['event-bridge'])
            expired = gr.Button('Timer event', elem_id='timer-expired-trigger', elem_classes=['event-bridge'])
            outputs = [state, bundle, nonce, status, timer, orientation, passage, audio,
                       *question_outputs, test, submit, report, setup, begin]
            common = dict(show_progress='minimal', concurrency_id='demo-events', concurrency_limit=1)
            if not public:
                views = [menu, assessment_view, teacher_view]
                test_choice.click(lambda: menu_view('test'), outputs=views, **common)
                teacher_choice.click(lambda: menu_view('teacher'), outputs=views, **common)
                test_back.click(lambda: menu_view('menu'), outputs=views, **common)
                if teacher_audio is not None:
                    teacher_back.click(lambda: [*menu_view('menu'), gr.update(value=None, visible=False)],
                                       outputs=[*views, teacher_audio], **common)
                else:
                    teacher_back.click(lambda: menu_view('menu'), outputs=views, **common)

                def restore_with_view(request: gr.Request):
                    result = restore_demo(request)
                    restored = bool(request.query_params.get('resume'))
                    return [*result, *menu_view('test' if restored else 'menu')]
                app.load(restore_with_view, outputs=[*outputs, *views], **common)
            def remember(result, seen=()):
                families = set(seen or [])
                if result[0]:
                    families.update(result[0].seen_family_ids)
                    if study_enabled and result[0].current_passage_id:
                        from core.russian_study import remember_legacy
                        remember_legacy([result[0].current_passage_id,*result[0].seen_family_ids])
                return [*result, sorted({_browser_id(f) for f in families if isinstance(f, str)})]
            begin.click(lambda *args: remember(start_demo(*args, public=public)), [language, skill, starting_level, exposure],
                        [*outputs, exposure], trigger_mode='once', **common)
            submit.click(lambda *args: remember(submit_demo(*args[:-1]), args[-1]), [state, bundle, nonce, *answers, exposure],
                         [*outputs, exposure], js=PUBLIC_SUBMIT_JS if public else None, trigger_mode='once', **common)
            confirm_audio.click(audio_event, [state, event], [state, submit, status],
                                js="(s,e) => [s, document.querySelector('#demo-audio-event textarea, #demo-audio-event input').value]",
                                trigger_mode='multiple', **common)
            expired.click(expire_demo, [state, bundle, nonce], outputs, trigger_mode='once', **common)
        app.queue(default_concurrency_limit=1, max_size=32)
    return app
