'use strict';
const byId = id => document.getElementById(id);
const inbox = byId('inbox-refresh');
if (inbox) {
  const check = async auto => {
    const button = inbox.querySelector('button'), note = inbox.querySelector('span');
    button.disabled = true;
    note.textContent = 'Checking…';
    try {
      const body = new FormData(inbox);
      if (auto) body.set('auto', '1');
      const result = await (await fetch(inbox.action, {method:'POST', body})).json();
      note.textContent = result.message;
      if (result.approved && location.pathname === '/start/assessment/' &&
          !document.querySelector('#setup')?.dataset.edited &&
          !document.querySelector('#benchmark-start input:checked')) location.reload();
      else if (result.changed) {
        if (personalMenu()) location.replace(inbox.querySelector('a').href);
        else inbox.querySelector('a').hidden = false;
      }
    } catch {
      note.textContent = 'Unable to check right now. Saved practice is still available.';
    } finally { button.disabled = false; }
  };
  const personalMenu = () => location.pathname === inbox.querySelector('a').pathname;
  const setupForm = byId('setup');
  if (setupForm) setupForm.addEventListener('input', () => {setupForm.dataset.edited = 'yes';});
  inbox.onsubmit = event => {event.preventDefault(); check(false);};
  check(true);
}
const personal = byId('personal-block');
if (personal) {
  const clip = byId('personal-clip');
  const heard = personal.elements.heard;
  const next = byId('personal-next');
  const ready = () => {
    const listened = heard.type === 'checkbox' ? heard.checked : heard.value === 'yes';
    next.disabled = !(listened && personal.elements.q0.value && personal.elements.q1.value);
  };
  personal.onchange = ready;
  personal.onsubmit = () => { next.disabled = true; };
  if (clip) {
    // This personal recording already contains both plays and the separator.
    const button = byId('personal-play'), message = byId('personal-status');
    button.onclick = async () => {
      button.disabled = true;
      clip.playbackRate = 1;
      try { await clip.play(); }
      catch {
        button.disabled = false;
        message.textContent = 'Playback interrupted. Tap to try again.';
      }
    };
    clip.ontimeupdate = () => {
      if (!clip.paused) message.textContent = clip.currentTime < clip.duration / 2 ? 'Listen 1 of 2' : 'Listen 2 of 2';
    };
    clip.onpause = () => {
      if (clip.ended) return;
      button.textContent = 'Resume listening';
      button.disabled = false;
    };
    clip.onended = () => {
      heard.value = 'yes';
      button.hidden = true;
      message.textContent = 'Both listens complete.';
      ready();
    };
  }
  ready();
}
const evidenceClips = document.querySelectorAll('.personal-evidence');
for (const audio of evidenceClips) audio.onplay = () => {
  for (const other of evidenceClips) if (other !== audio) other.pause();
};
const filters = byId('trend-filters');
if (filters) {
  filters.querySelector('button').hidden = true;
  filters.onchange = event => {
    if (event.target.name === 'track') {
      filters.elements.level.value = '';
      filters.elements.focus.value = '';
    }
    filters.requestSubmit();
  };
  const dots = document.querySelectorAll('#trends .trend-dot');
  for (const dot of dots) {
    dot.onclick = () => {
      for (const other of dots) other.setAttribute('aria-pressed', String(other === dot));
      byId('trend-score').textContent = dot.dataset.percent;
      byId('trend-summary').textContent = dot.dataset.summary;
      byId('trend-report').href = dot.dataset.report;
    };
  }
}
if (byId('copy-prompt')) byId('copy-prompt').onclick = async () =>{
  try {
    await navigator.clipboard.writeText(byId('article-prompt').textContent);
    byId('copy-status').textContent = 'Copied. Paste into ChatGPT.';
  } catch {
    byId('copy-status').textContent = 'Select and copy the request above.';
  }
};
const source = byId('source');
if (source) {
  source.onchange = () => {
    const news = source.value === 'news', ales = source.value === 'ales';
    byId('news').disabled = byId('news').hidden = !news;
    if (byId('retry')) byId('retry').hidden = !news;
    byId('ales').hidden = !ales;
    const select = byId('band');
    select.parentElement.hidden = select.disabled = ales;
    source.form.elements.namedItem('focus').disabled = ales;
  };
  source.onchange();
}
if (byId('teacher')) byId('teacher').onchange = e => e.target.form.requestSubmit();
if (byId('preview-audio')) byId('preview-audio').onplay=()=>{
  const body=new URLSearchParams({preview_play:'1',csrfmiddlewaretoken:document.querySelector('[name=csrfmiddlewaretoken]').value});
  fetch(location.href,{method:'POST',body,keepalive:true}).catch(()=>{});
};
const size = byId('drillSize');
if (size) {
  size.onchange = () => {
    byId('blockTip').hidden = size.value === '1';
    size.form.querySelector('button.primary').textContent = size.value === '5' ? 'Start 5-passage block' : 'Start drill';
  };
  size.onchange();
}
const task = byId('task');
const timed = task?.dataset.benchmark === 'yes';
let leaving = false;
function interrupt() {
  if (!timed || leaving) return;
  leaving = true;
  const body = new URLSearchParams({action:'interrupt', csrfmiddlewaretoken:task.elements.csrfmiddlewaretoken.value});
  fetch(location.pathname, {method:'POST', body, keepalive:true}).catch(()=>null)
    .finally(() => location.replace(location.pathname));
}
if (timed) {
  document.addEventListener('visibilitychange', () => {if (document.hidden) interrupt();});
  window.addEventListener('pagehide', interrupt);
  task.addEventListener('submit', event => { if (!event.defaultPrevented) leaving = true; });
  window.addEventListener('pageshow', event => { if (event.persisted) location.reload(); });
}
function track(kind) {
  const body=new URLSearchParams({kind,csrfmiddlewaretoken: task.elements.csrfmiddlewaretoken.value});
  return fetch('/events/'+task.dataset.log+'/', {method:'POST',body,keepalive:true}).catch(()=>null);
}
if (byId('transcript')) byId('transcript').ontoggle=e=>{if(e.target.open)track('transcript');};
for(const form of document.querySelectorAll('form.problem')) form.onsubmit=async e=>{
  e.preventDefault();
  const status=byId(form.id.replace('issue','sent'));
  status.textContent=' Sending…';
  try {
    const result=await fetch(form.action,{method:'POST',body:new FormData(form),headers:{'X-Report':'inline'}});
    if(result.status!==204) throw new Error();
    status.textContent=' Report received. Your score is unchanged.';
  } catch { status.textContent=' Report not confirmed. Please try again.'; }
};
if (task) task.addEventListener('submit', event => {
  if (task.dataset.busy) { event.preventDefault(); return; }
  if (event.submitter?.value === 'next' && event.submitter.textContent.startsWith('Next passage')) {
    task.dataset.busy = 'yes';
    event.submitter.textContent = 'Preparing next passage…';
  }
});
if (byId('speech')) {
  const skill = byId('drillSkill');
  skill.onchange = () => {
    const voice = skill.value === 'listening';
    byId('speech').hidden = !voice;
    byId('speech').querySelector('input').required = voice;
  };
  skill.onchange();
}
if (byId('setup')) byId('setup').onsubmit = e => {
  if (byId('drillSkill')) {
    if (e.target.dataset.busy) {e.preventDefault();return;}
    e.target.dataset.busy='yes';
    e.target.querySelector('button.primary').textContent='Preparing your drill…';
  }
  e.target.querySelectorAll('button').forEach(b => {b.style.pointerEvents='none'});
};
window.addEventListener('pageshow', event => {
  if (event.persisted && (byId('setup')?.dataset.busy || task?.dataset.busy)) location.reload();
});
const clock = byId('clock');
if (clock) {
  const tick = () => {
    const remaining = Math.ceil(Number(clock.dataset.deadline) - performance.now()/1000);
    if (remaining <= 0) {clock.textContent = 'Checking time…'; location.replace(location.pathname);return;}
    clock.textContent = Math.floor(remaining/60)+':'+String(remaining%60).padStart(2,'0')+' left';
    setTimeout(tick,1000);
  };
  tick();
}
const studyForm = byId('ales-session');
if (studyForm) {
  let elapsed = 0, start = performance.now();
  const update = () => {
    if (start !== null) elapsed += performance.now() - start;
    start = document.hidden ? null : performance.now();
  };
  document.addEventListener('visibilitychange', update);
  studyForm.addEventListener('submit', () => {
    update();
    studyForm.elements.seconds.value = Math.round(elapsed / 1000);
  });
}
const player = byId('controlled');
if (player) {
  let current = 1, count = Number(player.dataset.plays), context, receipt;
  const resume = byId('resume'), statusText = byId('status');
  const play = async () => {
    resume.hidden = true;
    try {
      if (count===2) {
        context ??= new AudioContext();
        await context.resume();
        if (context.state!=='running') throw new Error();
      }
      player.playbackRate=1;
      await player.play();
    } catch {
      resume.hidden=false;
      statusText.textContent='Select Continue listening to enable audio.';
    }
  };
  player.onplaying = () => {statusText.textContent='Listen '+current+' of '+count;if(current===2 && task)receipt=track('second_play');};
  player.onpause = () => {if (!player.ended) {if (timed) interrupt(); else resume.hidden=false;}};
  if (timed) {
    player.onerror = interrupt;
    player.onratechange = () => { if (player.playbackRate !== 1) interrupt(); };
  }
  player.onended = () => {
    if (current===count) {
      if (studyForm) {
        studyForm.elements.heard.value='yes';
        byId('ales-next').disabled=false;
        statusText.textContent='Both listens complete.';
        return;
      }
      if (personal) {
        if (personal.elements.seconds) personal.elements.seconds.value = String(player.duration * count);
        personal.elements.heard.value='yes';
        personal.onchange();
        statusText.textContent='Both listens complete.';
        return;
      }
      statusText.textContent=count===1?'Recording complete. Enabling answers…':'Both listens complete. Enabling answers…';
      if (timed) Promise.resolve(receipt).then(r => {
        if (!r?.ok) interrupt();
        else if (!leaving) byId('heard').click();
      });
      else byId('heard').click();
      return;
    }
    current++;
    statusText.textContent='Listen 2 begins after the beep.';
    const beep = context.createOscillator(), gain=context.createGain();
    beep.connect(gain); gain.connect(context.destination);
    const t=context.currentTime+0.35;
    beep.frequency.value=880;
    gain.gain.setValueAtTime(0,t);
    gain.gain.linearRampToValueAtTime(.12,t+.02);
    gain.gain.setValueAtTime(.12,t+.27);
    gain.gain.linearRampToValueAtTime(0,t+.30);
    beep.onended=()=>setTimeout(()=>{player.currentTime=0;play();},500);
    beep.start(t);beep.stop(t+.31);
  };
  resume.onclick=play;
  if (!personal && !studyForm) play();
}
const review=byId('review');
if (review) {
  review.onplay=()=>track('review_play');
  let timer;
  review.onpause=()=>clearInterval(timer);
  for(const button of document.querySelectorAll('[data-from]')) {
    button.onclick=async()=>{
      clearInterval(timer);
      review.currentTime=Number(button.dataset.from);
      await review.play();
      timer=setInterval(()=>{if (review.currentTime>=Number(button.dataset.to)) review.pause();},15);
    };
  }
}
