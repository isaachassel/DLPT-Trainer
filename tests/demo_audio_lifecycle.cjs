// Run the actual browser controller against replacement hosts, as Gradio does.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const path = require('node:path');
const script = fs.readFileSync(path.join(__dirname, '../ui/demo_audio.js'), 'utf8');
const flush = () => new Promise(resolve => setImmediate(resolve));

class Audio extends EventTarget {
  constructor(passage) {
    super(); this.dataset = {session:'session', passage}; this.isConnected = true;
    this.plays = 0; this.ended = false;
  }
  async play() { this.plays++; this.ended = false; this.dispatchEvent(new Event('playing')); }
  pause() { this.dispatchEvent(new Event('pause')); }
  removeAttribute() {}
  end() { this.ended = true; this.dispatchEvent(new Event('ended')); }
}
class Button extends EventTarget {
  click() { this.dispatchEvent(new Event('click')); }
}
function host(passage) {
  const audio = new Audio(passage), button = new Button(), status = {
    setAttribute(name,value) { this[name] = value; }, removeAttribute(name) { delete this[name]; }
  };
  audio.src = passage + '.mp3';
  if (passage === 'third') audio.dataset.intro = 'intro-news.mp3';
  return {audio, button, status, querySelector: s => s.startsWith('audio') ? audio : s.includes('play') ? button : status};
}

test('every replacement passage gets two listens and current-passage events', async () => {
  const initial = host('first');
  let current = initial;
  const events = [], observers = [], input = {value:''};
  let beeps = 0;
  const bridge = {click: () => events.push(input.value), querySelector() { return this; }};
  const document = {
    body: {},
    getElementById: id => id === 'demo-audio-player' ? current : bridge,
    querySelector: () => input,
  };
  class MutationObserver {
    constructor(fn) { this.fn=fn; observers.push(this); }
    observe(target) { this.target=target; }
    disconnect() { this.target=null; }
  }
  class AudioContext {
    constructor() { this.state='running'; this.currentTime=0; }
    async resume() {}
    async close() {}
    createGain() { return {connect(){},disconnect(){},gain:{setValueAtTime(){},linearRampToValueAtTime(){}}}; }
    createOscillator() { return {frequency:{},connect(){},disconnect(){},start(){beeps++;},stop(){queueMicrotask(() => this.onended?.());}}; }
  }
  vm.runInNewContext(script, {element:initial, document, MutationObserver, AbortController, AudioContext,
    setTimeout: fn => {queueMicrotask(fn); return 1;}, clearTimeout(){}});
  for (const name of ['first', 'second', 'third']) {
    if (name !== 'first') {
      const old = current;
      old.audio.isConnected=false;
      current=host(name);
      for (const observer of observers) if (observer.target === document.body) observer.fn();
      old.button.click(); // Detached button must not restart the old recording.
      assert.equal(old.audio.plays, 2);
    }
    const before = events.length, tones = beeps;
    current.button.click(); await flush();
    assert.equal(current.audio.plays, 1, `${name}: Play button must bind after replacement`);
    const intro = Number(name === 'third');
    if (intro) {
      assert.equal(current.audio.src, 'intro-news.mp3');
      assert.equal(events.length, before);
      assert.equal(current.status.textContent, 'Audio Playing');
      current.audio.end(); await flush();
      assert.equal(current.status['data-playing'], 'true');
      assert.equal(current.status.textContent, 'Audio Playing');
    }
    assert.equal(beeps, tones);
    assert.equal(current.audio.src, name + '.mp3');
    current.audio.end(); await flush();
    assert.equal(current.audio.src, name + '.mp3');
    assert.equal(current.audio.plays, 2 + intro);
    current.audio.end(); await flush();
    current.button.click(); await flush();
    assert.equal(current.audio.plays, 2 + intro, 'No third play');
    assert.equal(beeps, tones + 1);
    assert.equal(events.length, before + 4);
    assert.equal(current.status['data-playing'], undefined);
    assert.deepEqual(events.slice(-4), ['start1','end1','start2','end2'].map(p => `session|${name}|${p}`));
  }
});
