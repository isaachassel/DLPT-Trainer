'use strict';
const byId = id => document.getElementById(id);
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
  const dots = document.querySelectorAll('.trend-dot');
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
function track(kind) {
  const body=new URLSearchParams({kind,csrfmiddlewaretoken: task.elements.csrfmiddlewaretoken.value});
  fetch('/events/'+task.dataset.log+'/', {method:'POST',body,keepalive:true}).catch(()=>{});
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
const player = byId('controlled');
if (player) {
  let current = 1, count = Number(player.dataset.plays), context;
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
  player.onplaying = () => {statusText.textContent='Listen '+current+' of '+count;if(current===2)track('second_play');};
  player.onpause = () => {if (!player.ended) resume.hidden=false;};
  player.onended = () => {
    if (current===count) {
      statusText.textContent=count===1?'Recording complete. Enabling answers…':'Both listens complete. Enabling answers…';
      byId('heard').click();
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
  play();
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
