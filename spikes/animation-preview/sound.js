// SPIKE. Every sound is generated here. No audio file is used.
let ac, out, noise, muted = false;
export function startSound() {
  if (ac) return ac.resume();
  ac = new AudioContext(); out = ac.createGain(); const squeeze = ac.createDynamicsCompressor(); out.connect(squeeze).connect(ac.destination);
  noise = ac.createBuffer(1, ac.sampleRate * 2, ac.sampleRate); const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  const air = ac.createBufferSource(), low = ac.createBiquadFilter(), g = ac.createGain(); air.buffer = noise; air.loop = true; low.type = 'lowpass'; low.frequency.value = 260; g.gain.value = .035; air.connect(low).connect(g).connect(out); air.start();
}
export function setMuted(v) { muted = v; if (out) out.gain.value = v ? 0 : 1; if (v) speechSynthesis?.cancel(); }
export function listen(p, f) { if (!ac) return; const l = ac.listener; if (l.positionX) { l.positionX.value = p.x; l.positionY.value = p.y; l.positionZ.value = p.z; l.forwardX.value = f.x; l.forwardY.value = f.y; l.forwardZ.value = f.z; } else { l.setPosition(p.x, p.y, p.z); l.setOrientation(f.x, f.y, f.z, 0, 1, 0); } }
function dest(at) { if (!at) return out; const p = ac.createPanner(); p.panningModel = 'equalpower'; p.refDistance = 1.6; p.rolloffFactor = 1.3; p.positionX.value = at.x; p.positionY.value = at.y; p.positionZ.value = at.z; p.connect(out); return p; }
function hiss({ at, type = 'bandpass', from, to = from, q = 1, gain, time, delay = 0 }) {
  if (!ac || muted) return; const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(), t = ac.currentTime + delay;
  s.buffer = noise; f.type = type; f.Q.value = q; f.frequency.setValueAtTime(from, t); f.frequency.exponentialRampToValueAtTime(to, t + time);
  g.gain.setValueAtTime(gain, t); g.gain.exponentialRampToValueAtTime(.0001, t + time); s.connect(f).connect(g).connect(dest(at)); s.start(t, Math.random()); s.stop(t + time);
}
function tone({ at, type = 'sine', from, to = from, gain, time, delay = 0 }) {
  if (!ac || muted) return; const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime + delay; o.type = type; o.frequency.setValueAtTime(from, t); o.frequency.exponentialRampToValueAtTime(to, t + time);
  g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(gain, t + .004); g.gain.exponentialRampToValueAtTime(.0001, t + time); o.connect(g).connect(dest(at)); o.start(t); o.stop(t + time);
}
export const sfx = {
  step: () => hiss({ type: 'lowpass', from: 420, to: 120, gain: .16, time: .11 }),
  key: at => hiss({ at, from: 2600 + Math.random() * 1400, q: 3, gain: .22, time: .035 }),
  swing: bat => hiss({ from: 500, to: bat ? 1900 : 1300, q: 1.4, gain: bat ? .5 : .3, time: bat ? .24 : .16 }),
  punch: at => { hiss({ at, type: 'lowpass', from: 2400, to: 200, gain: 1, time: .1 }); tone({ at, from: 170, to: 48, gain: .9, time: .17 }); clank(at, .16); },
  bat: at => { hiss({ at, type: 'lowpass', from: 5000, to: 300, gain: 1.3, time: .09 }); tone({ at, from: 210, to: 40, gain: 1.2, time: .26 }); clank(at, .5); },
  thud: (at, v) => { tone({ at, from: 120, to: 42, gain: Math.min(.9, v * .22), time: .16 }); clank(at, Math.min(.22, v * .05)); },
  bolt: at => tone({ at, type: 'triangle', from: 2300 + Math.random() * 2200, gain: .07, time: .09 }),
  error: at => { tone({ at, type: 'square', from: 196, gain: .09, time: .13 }); tone({ at, type: 'square', from: 147, gain: .09, time: .2, delay: .14 }); },
  cheer: at => { [523, 659, 784, 1047].forEach((f, i) => tone({ at, type: 'triangle', from: f, gain: .24, time: .24, delay: i * .085 })); hiss({ at, from: 1800, to: 600, gain: .7, time: .12 }); },
  panel: () => tone({ type: 'triangle', from: 620, to: 880, gain: .1, time: .09 }),
};
function clank(at, gain) { [413, 971, 1630, 2480].forEach((f, i) => tone({ at, type: 'triangle', from: f * (1 + Math.random() * .04), gain: gain / (i + 1.4), time: .32 - i * .05 })); }
// Natural-sounding voices only. macOS also ships joke voices (Zarvox, Trinoids, Bells and so on), which are skipped.
const NOVELTY = /albert|bad news|bahh|bells|boing|bubbles|cellos|wobble|fred|good news|jester|junior|kathy|organ|superstar|ralph|trinoids|whisper|zarvox|grandma|grandpa|eddy|flo|reed|rocko|sandy|shelley/i;
const NATURAL = ['samantha', 'daniel', 'karen', 'moira', 'tessa', 'rishi', 'alex', 'ava', 'evan', 'zoe', 'nathan', 'allison', 'susan', 'tom', 'serena', 'fiona', 'arthur', 'martha', 'catherine', 'gordon', 'lee'];
const rank = v => /premium|enhanced|siri|natural|neural/i.test(v.name) ? 0 : NATURAL.some(n => v.name.toLowerCase().startsWith(n)) ? 1 : 2;
let voices = []; const load = () => { voices = speechSynthesis.getVoices().filter(v => v.lang.startsWith('en') && !NOVELTY.test(v.name)).sort((a, b) => rank(a) - rank(b)); const best = voices.filter(v => rank(v) < 2); if (best.length >= 3) voices = best; };
if ('speechSynthesis' in window) { load(); speechSynthesis.addEventListener?.('voiceschanged', load); }
export function speak(text, who) {
  if (muted || !('speechSynthesis' in window)) return; speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text); if (voices.length) u.voice = voices[who * 7 % voices.length]; u.pitch = [1, .94, 1.06, .98][who % 4]; u.rate = [1, 1.04, .97, 1.02][who % 4]; speechSynthesis.speak(u);
}
