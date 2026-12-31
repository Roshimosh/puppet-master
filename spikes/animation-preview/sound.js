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
// Every effect is built from noise and short impacts, so nothing sounds like a beep.
export const sfx = {
  step: () => { hiss({ type: 'lowpass', from: 380, to: 110, gain: .2, time: .09 }); hiss({ type: 'bandpass', from: 1800, q: 1.2, gain: .025, time: .04, delay: .01 }); },
  key: at => { hiss({ at, from: 2200 + Math.random() * 900, q: 1.6, gain: .07, time: .025 }); hiss({ at, type: 'lowpass', from: 420, to: 160, gain: .05, time: .03, delay: .004 }); },
  swing: bat => hiss({ from: 380, to: bat ? 1500 : 1100, q: 1.1, gain: bat ? .45 : .26, time: bat ? .26 : .17 }),
  lashSwing: () => hiss({ from: 260, to: 2400, q: 2.2, gain: .28, time: .34, delay: .12 }),
  crack: at => { hiss({ at, type: 'highpass', from: 2400, to: 1400, gain: 2.4, time: .022 }); hiss({ at, from: 4200, to: 1300, q: .9, gain: .7, time: .11, delay: .004 }); hiss({ at, from: 2600, to: 900, q: .8, gain: .12, time: .2, delay: .09 }); },
  punch: at => { hiss({ at, type: 'lowpass', from: 1600, to: 160, gain: 1.1, time: .09 }); thump(at, 130, .8, .14); knock(at, .12); },
  bat: at => { hiss({ at, type: 'lowpass', from: 3800, to: 260, gain: 1.4, time: .08 }); thump(at, 160, 1.1, .2); knock(at, .45); },
  thud: (at, v) => { thump(at, 95, Math.min(.9, v * .24), .15); hiss({ at, type: 'lowpass', from: 700, to: 120, gain: Math.min(.5, v * .12), time: .09 }); knock(at, Math.min(.18, v * .04)); },
  bolt: at => { const f = 3100 + Math.random() * 1800; [1, 2.76, 5.4].forEach((r, i) => tone({ at, from: f * r, gain: .045 / (i + 1), time: .06 - i * .015 })); },
  error: at => { thump(at, 85, .35, .2); hiss({ at, type: 'lowpass', from: 900, to: 140, gain: .5, time: .12 }); hiss({ at, from: 700, to: 300, q: .7, gain: .05, time: .5, delay: .18 }); },
  cheer: at => { hiss({ at, type: 'highpass', from: 1500, gain: 1.3, time: .045 }); thump(at, 200, .3, .06); hiss({ at, from: 3800, to: 6500, q: .6, gain: .09, time: 1.1, delay: .05 }); },
  panel: () => hiss({ from: 2600, q: 2, gain: .14, time: .02 }),
};
/** A soft body impact: a falling sine with no attack click. */
function thump(at, f, gain, time) { tone({ at, from: f, to: f * .4, gain, time }); }
/** Hollow metal casing: inharmonic partials that die quickly, like a knock on a robot's shell. */
function knock(at, gain) { [370, 1012, 1730].forEach((f, i) => tone({ at, from: f * (1 + Math.random() * .05), gain: gain / (i + 1.6), time: .16 - i * .04 })); }
// Natural-sounding voices only. macOS also ships joke voices (Zarvox, Trinoids, Bells and so on), which are skipped.
const NOVELTY = /albert|bad news|bahh|bells|boing|bubbles|cellos|wobble|fred|good news|jester|junior|kathy|organ|superstar|ralph|trinoids|whisper|zarvox|grandma|grandpa|eddy|flo|reed|rocko|sandy|shelley/i;
const NATURAL = ['samantha', 'daniel', 'karen', 'moira', 'tessa', 'rishi', 'alex', 'ava', 'evan', 'zoe', 'nathan', 'allison', 'susan', 'tom', 'serena', 'fiona', 'arthur', 'martha', 'catherine', 'gordon', 'lee'];
const rank = v => /premium|enhanced|siri|natural|neural/i.test(v.name) ? 0 : NATURAL.some(n => v.name.toLowerCase().startsWith(n)) ? 1 : 2;
let voices = []; const load = () => { voices = speechSynthesis.getVoices().filter(v => v.lang.startsWith('en') && !NOVELTY.test(v.name)).sort((a, b) => rank(a) - rank(b)); const best = voices.filter(v => rank(v) < 2); if (best.length >= 3) voices = best; };
if ('speechSynthesis' in window) { load(); speechSynthesis.addEventListener?.('voiceschanged', load); }
// The owner turned spoken voices off: robots talk in captions only (they found every voice robotic).
const VOICES_ON = false;
export function speak(text, who) {
  if (!VOICES_ON || muted || !('speechSynthesis' in window)) return; speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text); if (voices.length) u.voice = voices[who * 7 % voices.length]; u.pitch = [1, .94, 1.06, .98][who % 4] * (.98 + Math.random() * .04); u.rate = [1, 1.04, .97, 1.02][who % 4] * (.97 + Math.random() * .06); speechSynthesis.speak(u);
}
