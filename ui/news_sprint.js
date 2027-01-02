// Gradio can replace the HTML host when the server changes phase.
window.newsSprintObserver?.disconnect();
function bindSprint() {
  const panel = document.querySelector('#news-sprint .sprint');
  const prior = window.newsSprintBinding;
  if (prior?.panel === panel && prior?.render === panel?.dataset.render) return;
  prior?.dispose();
  window.newsSprintBinding = null;
  if (!panel) return;
  const audio = panel.querySelector('audio');
  const status = panel.querySelector('[role=status]');
  const progress = panel.querySelector('progress');
  const resume = panel.querySelector('[data-resume]');
  const message = panel.querySelector('[role=alert]');
  let sending = false, stopAt = Infinity, stopTimer;
  const controller = new AbortController();
  window.newsSprintBinding = {panel, render:panel.dataset.render, dispose() {
    controller.abort();
    clearInterval(stopTimer);
    if (audio) {
      audio.onended = audio.onplaying = audio.ontimeupdate = audio.onpause = audio.onerror = null;
      audio.pause();
    }
  }};
  const send = action => {
    if (!panel.isConnected || controller.signal.aborted || sending) return;
    const event = {action, ticket:panel.dataset.ticket};
    for (const input of panel.querySelectorAll('select, input:checked')) event[input.name] = input.value;
    if (action === 'submit' && !(event.q0 && event.q1)) {
      message.textContent = 'Choose one answer to each question.';
      panel.querySelector('input[name=' + (!event.q0 ? 'q0' : 'q1') + ']').focus();
      return;
    }
    sending = true;
    audio?.pause();
    document.querySelector('#news-event textarea, #news-event input').value = JSON.stringify(event);
    const bridge = document.getElementById('news-send');
    (bridge.querySelector('button') || bridge).click();
    setTimeout(() => {sending = false;}, 1800);
  };
  const playOnce = async () => {
    resume.hidden = true;
    try {
      audio.playbackRate = 1;
      await audio.play();
    } catch {
      resume.hidden = false;
      status.textContent = 'Select Continue listening to enable audio.';
    }
  };
  if (progress) {
    audio.onplaying = () => {status.textContent = 'Listening at original speed…'; resume.hidden = true;};
    audio.ontimeupdate = () => {progress.value = audio.currentTime / audio.duration || 0;};
    audio.onpause = () => {
      if (!audio.ended && !sending) {
        status.textContent = 'Audio paused.';
        resume.hidden = false;
      }
    };
    audio.onended = () => {
      resume.hidden = true;
      status.textContent = 'Loading questions…';
      send('ended');
    };
    resume.onclick = () => {if (audio.paused && !audio.ended) playOnce();};
    playOnce();
  }
  if (audio) audio.onerror = () => {status.textContent = 'Audio unavailable. Check your local installation.';};
  function stopReplay() {
    clearInterval(stopTimer);
    audio.pause();
    status.textContent = ' Replay finished';
  }
  if (audio && !progress) audio.onended = stopReplay;
  panel.addEventListener('click', async e => {
    const btn = e.target.closest('button');
    if (!btn) return;
    if (btn.dataset.action) return send(btn.dataset.action);
    if (!btn.hasAttribute('data-from') || progress) return;
    clearInterval(stopTimer);
    audio.pause();
    stopAt = Number(btn.dataset.to || Infinity);
    audio.currentTime = Number(btn.dataset.from);
    try {
      await audio.play();
      status.textContent = ' Replaying…';
      clearInterval(stopTimer);
      stopTimer = setInterval(() => {
        if (!panel.isConnected || audio.currentTime >= stopAt || audio.paused) stopReplay();
      }, 15);
    } catch {status.textContent = ' Select replay to try again.';}
  }, {signal:controller.signal});
  if (panel.getBoundingClientRect().top < 0) panel.scrollIntoView({block:'start'});
}
window.newsSprintObserver = new MutationObserver(bindSprint);
window.newsSprintObserver.observe(document.body, {
  childList:true,subtree:true,attributes:true,attributeFilter:['data-render']
});
bindSprint();
