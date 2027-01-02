// Exercise the shared player with no real network, media or speech credits.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const code = fs.readFileSync(require.resolve('../portal/assets/portal.js'), 'utf8');

async function run(personal, blocked, benchmark = false, stop = '') {
  const trace = [];
  const ui = {
    controlled: {
      dataset: {plays: '2'}, playbackRate: 2, duration: 22.5,
      async play() {
        assert.equal(this.playbackRate, 1);
        if (blocked) {blocked = false; throw Error('gesture required');}
        trace.push('play');
        this.onplaying();
      },
    },
    resume: {}, status: {},
  };
  if (personal) {
    ui['personal-block'] = {elements: {heard: {type: 'hidden', value: ''}, seconds:{}, q0: {value: '0'}, q1: {value: '2'}}};
    ui['personal-next'] = {};
  } else {
    ui.task = {addEventListener(){}, elements: {csrfmiddlewaretoken: {value: ''}},
               dataset: {benchmark:benchmark?'yes':'',log:12}};
    ui.heard = {click(){trace.push('submit');}};
  }
  let beep;
  class AudioContext {
    state = 'running';
    currentTime = 0;
    async resume() {}
    createGain() {return {gain: {setValueAtTime(){}, linearRampToValueAtTime(){}}, connect(){}};}
    createOscillator() {
      return beep = {connect(){}, frequency: {}, start(){
        assert.equal(this.frequency.value, 880);
        trace.push('beep');
      }, stop(){}};
    }
  }
  const doc = {getElementById: id => ui[id], querySelectorAll: () => [],
    addEventListener(name, fn) {this[name]=fn;}};
  vm.runInNewContext(code, {AudioContext, window: {addEventListener(){}}, document:doc,
    location: {pathname:'/practice/test/', replace(){}},
    fetch: async (url, options) => {
      assert(!personal);
      if (url==='/practice/test/') {
        assert.equal(options.body.get('action'),'interrupt');
        assert(options.keepalive);
        trace.push('interrupt');
      } else {
        assert.equal(url,'/events/12/');
        assert.equal(options.body.get('kind'),'second_play');
      }
      return {ok:stop!=='offline'};
    }, URLSearchParams, setTimeout: fn => fn()});
  const settle = () => new Promise(resolve => setImmediate(resolve));
  await settle();
  if (personal) {
    assert.deepEqual(trace, []);
    assert(ui['personal-next'].disabled);
    await ui.resume.onclick();
  }
  if (!trace.length) {
    assert.equal(ui.resume.hidden, false);
    await ui.resume.onclick();
  }
  assert.equal(ui.status.textContent, 'Listen 1 of 2');
  if (stop==='hidden' || stop==='paused') {
    if (stop==='hidden') { doc.hidden=true; doc.visibilitychange(); }
    else ui.controlled.onpause();
    await settle();
    assert.deepEqual(trace,['play','interrupt']);
    return;
  }
  ui.controlled.onended();
  assert.deepEqual(trace, ['play', 'beep']);
  if (personal) assert(ui['personal-next'].disabled);
  beep.onended();
  await settle();
  assert.equal(ui.status.textContent, 'Listen 2 of 2');
  ui.controlled.onended();
  await settle();
  assert.deepEqual(trace, personal ? ['play','beep','play'] : ['play','beep','play',stop?'interrupt':'submit']);
  if (personal) {
    assert.equal(ui['personal-next'].disabled, false);
    assert.equal(ui['personal-block'].elements.seconds.value,'45');
  }
}

(async () => {
  for (const personal of [true, false]) for (const blocked of [true, false]) await run(personal, blocked);
  for (const stop of ['','hidden','paused','offline']) await run(false, true, true, stop);
  console.log('Inbox, assessment and benchmark playback passed, including interruptions and blocked first plays.');
})();
