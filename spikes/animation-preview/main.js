// SPIKE. Office preview for real sessions.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { M, mat, add, box, cyl, ball, picture, BOUNDS, DESKS, SOLID, buildRoom, buildStation } from './world.js';
import { Robot } from './robot.js';
import { STUCK_LOOP, BALL_RELEASE } from './clips.js';
import { startSound, setMuted, listen, sfx, speak } from './sound.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), $ = id => document.getElementById(id), pick = a => a[Math.floor(Math.random() * a.length)];
const renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5)); renderer.shadowMap.enabled = true; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .95; document.body.prepend(renderer.domElement);
const view = renderer.domElement, scene = new THREE.Scene(); scene.background = new THREE.Color('#0c0e12'); scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .42;
const camera = new THREE.PerspectiveCamera(68, 1, .04, 60); camera.rotation.order = 'YXZ'; scene.add(camera);
scene.add(new THREE.HemisphereLight('#f3f5ff', '#4a4a86', 1.25)); const lamp = new THREE.DirectionalLight('#fff6e6', 2); lamp.position.set(1, 12, 2.5); lamp.target.position.set(3, 0, 0); scene.add(lamp, lamp.target); lamp.castShadow = true; lamp.shadow.mapSize.set(2048, 2048); lamp.shadow.radius = 6; lamp.shadow.bias = -.0005; lamp.shadow.normalBias = .03; Object.assign(lamp.shadow.camera, { left: -11.5, right: 11.5, top: 7, bottom: -7, far: 20 });
buildRoom(scene);
const LABEL = { work: 'Working', wait: 'Waiting for you', sit: 'Free', finished: 'Finished', unknown: "Can't see", stuck: 'Stuck' };
const OUCH = ['Ow! Are you serious?', "Ow! I'm calling human resources!", 'Hey! Knock it off!', 'Ow! What was that for?'];

// Every desk can hold one real session. crew holds only the desks that have one.
const ALL = DESKS.map((d, i) => { const r = new Robot(scene, i); Object.assign(r, { name: '', task: 'Empty desk', state: 'sit', desk: d, mode: 'desk', ...buildStation(scene, d, 'Empty desk', ''), roll: V(), rollV: V(), spin: 0, spinV: 0, path: [], real: null, aliases: [] }); r.pos.set(d.x, 0, d.z); r.yaw = d.yaw; r.play('sit', i * 1.37); r.root.visible = false; r.screen.material = M.black; return r; });
const crew = [];
function parseActivity(phrase) {
  const exact = new Map([
    ['searching the code','search'], ['reading the web','web'], ['starting a helper','helper'],
    ['reading a new message','message'], ['done with the turn','done'],
    ['waiting for an answer','waiting'], ['just starting','starting']
  ]);
  if (exact.has(phrase)) return {kind:exact.get(phrase), target:''};
  const failure = /^fixing a failed step \((.+)\)$/.exec(phrase);
  if (failure) return {kind:'fixing', target:failure[1]};
  const match = /^(editing|reading|using|running) (.+)$/.exec(phrase);
  if (!match) return {kind:'unknown', target:''};
  const [,verb,target] = match;
  if (verb !== 'running') return {kind:({editing:'edit',reading:'read',using:'tool'})[verb], target};
  const [program, action=''] = target.split(' ');
  if (program === 'git') return {kind:'git', target:action};
  const kind = ['test','build','install'].includes(action) ? action :
    program === 'pytest' ? 'test' : program === 'tsc' ? 'build' : 'command';
  return {kind,target};
}
function deskClip(r) {
  if (r.state === 'stuck' || r.activity?.kind === 'fixing') return 'stuck';
  if (r.state === 'wait') return 'wait';
  const {kind,target} = r.activity || {kind:'unknown'};
  if (kind === 'done' && r.stretched) return 'sit';
  if (kind === 'git' && ['push','commit'].includes(target)) return 'send';
  return ({unknown:'sit',edit:'work',waiting:'wait'})[kind] || kind;
}
function chairTurn(r) {
  if (r.clip === 'wait') return r.desk.yaw ? -.42 : .42;
  if (r.clip === 'message') {
    const dx = camera.position.x-r.pos.x, dz = camera.position.z-r.pos.z;
    const angle = Math.atan2(dx,dz)-r.desk.yaw;
    return r.spin + Math.atan2(Math.sin(angle-r.spin),Math.cos(angle-r.spin));
  }
  if (r.clip === 'helper') {
    const empty = ALL.filter(c => !c.real && c.desk.z === r.desk.z)
      .sort((a,b)=>Math.abs(a.desk.x-r.desk.x)-Math.abs(b.desk.x-r.desk.x))[0];
    return Math.sign((empty?.desk.x ?? 0)-r.desk.x)*Math.cos(r.desk.yaw)*1.22;
  }
  return 0;
}
const STATUS = a => ({ busy: 'work', working: 'work', idle: 'sit', done: 'sit', completed: 'sit', 'needs input': 'wait', waiting: 'wait', failed: 'stuck', stuck: 'stuck', finished: 'finished' })[a.status] || 'unknown';
let roster = [];
function applyAgents(list) { list = list.filter(a => a.status !== 'finished' && a.status !== 'ended');
  roster = list;
  const assigned = list.slice(0, ALL.length);
  const byId = new Map(ALL.filter(r => r.real).map(r => [r.real.id, r]));
  for (const r of ALL) if (r.real && !assigned.some(a => a.id === r.real.id)) { if (inspecting === r) inspect(null);
    if (target === r) target = null;
    if (lineSpeaker === r) lineSpeaker = null;
    r.lookTarget = null;
    if (lastTalked === r) lastTalked = null;
    if (talking === r) { closeTalk(); talking = null; }
    Object.assign(r, { real: null, mode: 'desk', body: null, rise: null, spot: null, after: null, events: [], name: '', task: '' });
    r.balls.forEach(b => b.visible = false); r.screen.material = M.black; r.root.visible = false; r.held.visible = false; r.rename('', 'Empty desk'); }
  for (const a of assigned) {
    const r = byId.get(a.id) || ALL.find(x => !x.real); if (!r) break; const fresh = !r.real;
    const name = a.display || a.name || 'Name unknown';
    const role = a.role || 'Task unknown';
    r.real = a; r.root.visible = true; if (r.name !== name || r.task !== role) { r.name = name; r.task = role; r.rename(name, role); }
    r.aliases = [name, a.name, a.role, a.self ? 'game manager' : '', a.role === 'Simulator' ? 'simulator' : '', a.role === 'Backend' ? 'backend' : '', a.formerly || ''].filter(Boolean).map(x => x.toLowerCase());
    if (fresh) { r.pos.set(r.desk.x, 0, r.desk.z); r.notes = Array.isArray(store[r.name]) ? store[r.name] : []; }
    const previousPhrase = r.phrase;
    const previous = r.activity, changed = fresh || r.phrase !== a.doing;
    const stateChanged = r.state !== STATUS(a);
    r.state = STATUS(a);
    if (changed) r.stretched = false;
    r.phrase = a.doing;
    r.activity = parseActivity(a.doing);
    if (changed || stateChanged) {
      const clip = deskClip(r);
      const history = recent(a);
      const lastTest = history.indexOf(previousPhrase);
      const failed = clip === 'stuck' || (lastTest > 0 && history.slice(0,lastTest)
        .some(x => x === 'fixing a failed step (' + previousPhrase + ')'));
      r.nod = !fresh && changed && previous?.kind === 'test' && !failed &&
        (a.doing || r.state === 'sit') && r.mode === 'desk' ? 0 : null;
      if (!r.showing && ['desk','sitting'].includes(r.mode) && !r.body && r.clip !== 'dazed') r.play(clip);
    }
    monitor(r);
  }
  crew.splice(0, crew.length, ...ALL.filter(r => r.real)); if (!crew.includes(hero)) hero = crew[0] || ALL[0];
  if (inspecting) report(0);
  if (!$('directory').hidden) directory(true);
}
async function poll() { try { const j = await (await fetch('/api/agents')).json(); applyAgents(j.agents); $('note').textContent = `Active sessions · ${roster.length}`; } catch { $('note').textContent = 'The live list could not be read.'; } }

// Paper balls, bolts and confetti
const paper = new THREE.IcosahedronGeometry(.07, 1); ALL.forEach(r => { r.held = add(scene, paper, M.paper); r.balls = [0, 1, 2, 3].map(() => add(scene, paper, M.paper)); });
const bolts = Array.from({ length: 36 }, (_, i) => { const m = add(scene, i % 3 ? cyl(.018, .018, .06, 6) : cyl(.04, .04, .018, 6), i % 5 ? M.bolt : M.gold); m.visible = false; return { m, v: V(), life: 0 }; }); let nextBolt = 0;
const rand = i => { const s = Math.sin(i * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); }, COUNT = 110, dummy = new THREE.Object3D();
const confetti = new THREE.InstancedMesh(new THREE.BoxGeometry(.05, .004, .032), mat('#fff'), COUNT); confetti.frustumCulled = false; scene.add(confetti); for (let i = 0; i < COUNT; i++) confetti.setColorAt(i, new THREE.Color(['#d6452f', '#f0b02c', '#58b795', '#fbf1d6', '#7f8fd8'][i % 5]));
function burst(at, dir, n) { for (let i = 0; i < n; i++) { const b = bolts[nextBolt++ % bolts.length]; b.m.position.copy(at); b.v.copy(dir).multiplyScalar(.4 + Math.random() * .6).add(V((Math.random() - .5) * 3.4, 1.5 + Math.random() * 2.6, (Math.random() - .5) * 3.4)); b.life = 9; b.m.visible = true; } }

// Hands
const hands = new THREE.Group(); camera.add(hands);
function glove(s) { const g = new THREE.Group(); hands.add(g); add(g, box(.1, .06, .12, .025), M.glove); for (let i = 0; i < 4; i++) { const f = add(g, box(.023, .05, .07, .011), M.glove, -.037 + i * .025, -.008, -.075); f.rotation.x = -.6; add(g, box(.022, .024, .06, .01), M.glove, -.037 + i * .025, -.04, -.062); } const th = add(g, box(.026, .03, .08, .012), M.glove, -s * .055, -.005, -.03); th.rotation.y = s * .5;
  add(g, cyl(.047, .052, .09), M.sleeve, 0, 0, .09).rotation.x = Math.PI / 2; for (const z of [.075, .1]) add(g, cyl(.054, .054, .007), M.gold, 0, 0, z).rotation.x = Math.PI / 2; add(g, cyl(.056, .075, .36), M.sleeve, 0, 0, .3).rotation.x = Math.PI / 2; g.traverse(o => { o.castShadow = false; }); return g; }
const left = glove(-1), right = glove(1);
function makeBat() { const b = new THREE.Group(); add(b, cyl(.016, .016, .2), M.black, 0, .02, 0); add(b, cyl(.024, .024, .02), M.slat, 0, -.09, 0); add(b, cyl(.036, .017, .32), M.oak, 0, .28, 0); add(b, cyl(.038, .036, .26), M.oak, 0, .57, 0); add(b, ball(.0375), M.oak, 0, .7, 0); return b; }
const LEATHER = mat('#5a321c', .55); const whip = new THREE.Group(); whip.position.set(0, -.02, -.05); whip.rotation.set(-1.15, 0, -.2); right.add(whip); add(whip, cyl(.017, .02, .24), M.sleeve, 0, .08, 0); add(whip, cyl(.021, .021, .03), M.gold, 0, -.04, 0); add(whip, cyl(.012, .016, .05), LEATHER, 0, .22, 0); whip.traverse(o => { o.castShadow = false; });
const tipAnchor = new THREE.Object3D(); tipAnchor.position.set(0, .25, 0); whip.add(tipAnchor);
const LASH = 18, SEG = .072, lash = Array.from({ length: LASH }, (_, i) => ({ p: V(.25, -.25 - i * SEG, -.6), q: V(.25, -.25 - i * SEG, -.6) }));
const cords = Array.from({ length: LASH - 1 }, (_, i) => { const m = add(hands, cyl(1, 1, 1, 8), LEATHER); const r = .017 - i * .0006; m.scale.set(r, 1, r); m.castShadow = false; return m; });
const popper = add(hands, ball(.012), M.cream); popper.castShadow = false;
function stepLash(dt, swingSpeed) {
  const anchor = hands.worldToLocal(tipAnchor.getWorldPosition(V())), g = V(0, -9.8, 0).applyQuaternion(camera.quaternion.clone().invert()), n = 4, h = dt / n;
  for (let s = 0; s < n; s++) { for (let i = 1; i < LASH; i++) { const c = lash[i], v = c.p.clone().sub(c.q).multiplyScalar(.985); c.q.copy(c.p); c.p.add(v).addScaledVector(g, h * h); }
    lash[0].q.copy(lash[0].p); lash[0].p.copy(anchor);
    for (let k = 0; k < 10; k++) for (let i = 1; i < LASH; i++) { const a = lash[i - 1].p, b = lash[i].p, d = b.clone().sub(a), l = d.length() || 1e-6, f = (l - SEG) / l; if (i === 1) b.addScaledVector(d, -f); else { a.addScaledVector(d, f * .5); b.addScaledVector(d, -f * .5); } } }
  const show = me.weapon === 2; cords.forEach((m, i) => { m.visible = show; if (show) { const a = lash[i].p, b = lash[i + 1].p, d = b.clone().sub(a); m.position.copy(a).addScaledVector(d, .5); m.scale.y = d.length(); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); } }); popper.visible = show; popper.position.copy(lash[LASH - 1].p);
  return lash[LASH - 1].p.distanceTo(lash[LASH - 1].q) / h;
}
const bat = makeBat(); bat.position.set(0, -.02, -.055); bat.rotation.set(-.95, 0, -.55); right.add(bat); const spare = makeBat(); spare.position.set(-.35, 1.95, BOUNDS.z - .2); spare.rotation.z = -Math.PI / 2; scene.add(spare);

// Player
const me = { at: V(0, 0, 4.9), v: V(), yaw: 0, pitch: -.06, step: 0, weapon: 0, swing: 0, side: 1, struck: true, shake: 0, swayX: 0, swayY: 0, kick: 0 }, held = new Set();
let mode = 'intro', speed = 1, freeze = 0, target = null, inspecting = null, hero = ALL[0], meeting = null, muted = false, lineUntil = 0;
const orbit = new OrbitControls(camera, view); orbit.enablePan = false; orbit.minDistance = 1.8; orbit.maxDistance = 4.2; orbit.maxPolarAngle = 1.6; orbit.enabled = false;
let lineSpeaker = null;
function say(r, text, aloud = false, source = '') {
  $('bubble').textContent = source + ' · ' + text;
  lineSpeaker = r;
  $('source').textContent = source; $('line').hidden = false; $('line-name').textContent = r ? r.name : 'You'; $('line-text').textContent = text; lineUntil = performance.now() + Math.max(3200, text.length * 70); $('line').scrollTop = 0; if (r && aloud) speak(text, r.i); }
function keepOut(p, r, v) { // Keep a circle out of the furniture and inside the rooms.
  for (const [x0, x1, z0, z1] of SOLID) { const cx = Math.max(x0, Math.min(x1, p.x)), cz = Math.max(z0, Math.min(z1, p.z)), dx = p.x - cx, dz = p.z - cz, d = Math.hypot(dx, dz); if (d >= r) continue;
    if (d > 0) { p.x = cx + dx / d * r; p.z = cz + dz / d * r; if (v) { const n = (v.x * dx + v.z * dz) / d; if (n < 0) { v.x -= 1.5 * n * dx / d; v.z -= 1.5 * n * dz / d; } } } else { const out = [[p.x - x0, -1, 0], [x1 - p.x, 1, 0], [p.z - z0, 0, -1], [z1 - p.z, 0, 1]].sort((a, b) => a[0] - b[0])[0]; p.x += out[1] * (out[0] + r); p.z += out[2] * (out[0] + r); } }
  const meet = p.x > BOUNDS.x, lx = meet ? BOUNDS.meetX : 99, lz = (meet ? BOUNDS.meetZ : BOUNDS.z) - r; if (p.x < -BOUNDS.x + r) { p.x = -BOUNDS.x + r; if (v) v.x *= -.4; } if (p.x > lx - r) { p.x = lx - r; if (v) v.x *= -.4; } if (Math.abs(p.z) > lz) { p.z = Math.sign(p.z) * lz; if (v) v.z *= -.4; }
}
function strike(r, kind, dir) {
  if (mode === 'walk' && r.real) offerFeedback(r);
  const power = kind === 1; note(r, ['got punched', 'got knocked over with the bat', 'got whipped'][kind]);
  const at = r.head.getWorldPosition(V()).add(V(0, .25, 0)); me.shake = power ? 1 : .55; freeze = power ? .075 : .045; if (inspecting) inspect(null); say(r, pick(OUCH)); if (power) { r.path = []; r.after = null; r.spot = null; }
  const { x, z } = dir.clone().applyQuaternion(r.root.getWorldQuaternion(new THREE.Quaternion()).invert());
  r.play('dazed', 0, { x, z, whip: kind === 2 });
  if (power) { sfx.bat(at); r.rise = null; if (r.body) { r.body.v.add(dir.clone().multiplyScalar(4)).add(V(0, 2.5, 0)); r.body.w.add(V(dir.z * 8, 2, -dir.x * 8)); r.body.time = 0; } else r.knock(dir.clone().multiplyScalar(4.4).add(V(0, 3.1, 0)), V(dir.z * 7.5, (Math.random() - .5) * 8, -dir.x * 7.5)); burst(at, dir, 11); r.mode = 'down'; r.spoken = false; r.rollV.copy(dir).multiplyScalar(2.2); r.spinV = 9; }
  else { if (kind === 2) { sfx.crack(at); burst(at, dir, 2); } else { sfx.punch(at); burst(at, dir, 3); } if (r.mode === 'desk') { r.spinV += kind === 2 ? 6 : 3.5; r.rollV.addScaledVector(dir, kind === 2 ? .4 : .7); } }
}
function walk(r, points, after) { r.path = points.map(([x, z]) => V(x, 0, z)); r.after = after; r.mode = 'walk'; r.play('walk'); }
const aisle = r => Math.sign(r.desk.z) * 2.35;
/** Waypoints from one floor point to another that go round the desk block and through the meeting-room door. */
function route(from, to) {
  const pts = [], side = p => Math.abs(p.z) < .95 && Math.abs(p.x) > .95 && p.x < BOUNDS.x ? Math.sign(p.z) || 1 : Math.sign(p.z) || 1, inMeet = p => p.x > BOUNDS.x;
  let cur = from.clone();
  if (inMeet(cur) && !inMeet(to)) { const s = Math.sign(cur.z) || 1; if (Math.abs(cur.z) < 2.6) pts.push([cur.x, Math.abs(cur.z) < .6 ? cur.z : s * 2.85]); pts.push([8.2, Math.abs(cur.z) < .6 ? 0 : s * 2.85], [8.2, 0], [6.7, 0]); cur = V(6.7, 0, 0); }
  if (!inMeet(cur) && inMeet(to)) { const z = 2.35 * side(cur); if (Math.abs(cur.z) < .95 && Math.abs(cur.x) > .95) pts.push([cur.x, z]); pts.push([6.7, Math.abs(cur.z) < .95 && Math.abs(cur.x) > .95 ? z : cur.z], [6.7, 0], [8.2, 0]); const s = Math.sign(to.z) || 1; if (Math.abs(to.z) > .6) pts.push([8.2, s * 2.85], [to.x, s * 2.85]); pts.push([to.x, to.z]); return pts; }
  if (!inMeet(to)) { const a = side(cur), b = side(to), blockX = p => Math.abs(p.x) > .95 && Math.abs(p.x) < 6.3;
    if (a !== b && (blockX(cur) || blockX(to))) { pts.push([cur.x, a * 2.35], [0, a * 2.35], [0, b * 2.35], [to.x, b * 2.35]); }
    else if (Math.abs(cur.z) < 2 || Math.abs(to.z) < 2) { const z = a * 2.35; pts.push([cur.x, z], [to.x, z]); } }
  pts.push([to.x, to.z]); return pts;
}
function home(r) { r.spot = null; walk(r, route(r.pos, V(r.desk.x, 0, r.desk.z + Math.sign(r.desk.z) * .3)), () => { r.mode = 'sitting'; r.hop = { t: 0, x: r.pos.x, z: r.pos.z, yaw: r.yaw }; r.play(deskClip(r)); }); }
const SPOTS = [-2.45, -1.75, -1.05, -.35, .35, 1.05, 1.75, 2.45]; // room for every desk
function comeHere(r, n = 0) { const f = facing(), side = V(-f.z, 0, f.x), to = me.at.clone().addScaledVector(f, 1.3).addScaledVector(side, (n % 2 ? 1 : -1) * Math.ceil(n / 2) * .8); keepOut(to, .35); r.spot = null; walk(r, route(r.pos, to), () => { r.mode = 'with'; r.play('stand'); }); }
function stopHere(r) { if (r.mode === 'walk' || r.mode === 'with' || r.mode === 'meet') { r.spot = null; r.path = []; r.after = null; r.mode = 'with'; r.play('stand'); } else if (r.mode === 'desk' && r.clip !== deskClip(r)) r.play(deskClip(r)); }
function toMeeting(r) { const used = crew.filter(o => o.spot != null).map(o => o.spot), spot = SPOTS.map((_, i) => i).find(s => !used.includes(s)); if (spot == null) return false; r.spot = spot; const z = aisle(r), q = SPOTS[spot], s = Math.sign(q); walk(r, [[r.desk.x, z], [6.7, z], [6.7, 0], [8.2, 0], [8.2, s * 2.85], [11.95, s * 2.85], [11.95, q]], () => { r.mode = 'meet'; r.play('stand'); }); return true; }
function callMeeting() {
  if (meeting) { crew.filter(r => r.spot != null).forEach(home); meeting = null; updateBar(); return say(null, 'Back to your desks.'); }
  if (!crew.some(r => r.mode === 'desk')) return say(null, 'No one at a desk.');
  round = null; $('answer-count').textContent = '';
  meeting = { turn: 0 }; crew.filter(r => r.mode === 'desk').forEach(toMeeting); say(null, 'Stand-up. Everybody in the meeting room.');
}

// Browser history and session relay
const SAVED = 'preview-instructions', store = Object.assign(Object.create(null), JSON.parse(localStorage.getItem(SAVED) || '{}'));
let talking = null, hearing = null; const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
function saveNote(r, kind, text) {
  r.notes.push({ text, kind, at: Date.now() });
  store[r.name] = r.notes;
  localStorage.setItem(SAVED, JSON.stringify(store));
}

const clean = t => t.trim().replace(/^(please|pls|hey|ok|okay|so)[,\s]+/i, '').replace(/[.!?]+$/, '');

/** Understand everyday commands and questions. Anything else is kept as an instruction. Returns the reply. */
function understand(r, raw, n = 0) {
  const t = clean(raw), q = t.toLowerCase(), save = (kind, text) => saveNote(r, kind, text);
  if (!q) return 'Yes?';
  if (/^(stop|freeze|wait|hold on|enough|calm down|quit it)\b|\bstop (dancing|running|walking|moving|that|it)\b/.test(q)) { stopHere(r); return pick(['Okay, stopping.', 'Sure, I\'ll stop.', 'Stopped.']); }
  if (/\b(come|get) (back )?(here|over here|to me)\b|^come( on| back)?$|\bfollow me\b/.test(q)) { comeHere(r, n); return pick(['Coming.', 'On my way.', 'Be right there.']); }
  if (/\b(go|get) back to (your )?(desk|work|seat)\b|\bback to (work|your desk)\b|\bsit down\b|\bgo sit\b/.test(q)) { home(r); return pick(['Okay, heading back.', 'Back to my desk.', 'Going.']); }
  const task = t.match(/(?:this is |here'?s |that'?s )?(?:your|ur|a) new task(?: is)?[:,\s-]*(.+)|^new task[:,\s-]+(.+)|^(?:your task is|work on|start on|switch to)[:\s]+(.+)/i);
  if (task) { save('task', raw); return 'Task saved in this browser.'; }
  if (/\?\s*$/.test(raw) || /^(what|why|how|who|where|when|is|are|was|were|do|does|did|can|could|have|has|any)\b/.test(q)) return answer(r, q);
  if (/^(hi|hello|hey|yo|morning|good morning)\b/.test(q)) return pick(['Hi.', 'Hey. What do you need?', 'Hello.']);
  if (/\b(thanks|thank you|cheers)\b/.test(q)) return pick(['Sure.', 'Any time.', 'No problem.']);
  if (/\b(good job|well done|nice work|great work|good work|nice one)\b/.test(q)) { save('praise', t); return pick(['Thanks.', 'Thank you.', 'Appreciate it.']); }
  save('instruction', raw); return 'Instruction saved in this browser.';
}
let lastTalked = null;
function note(r, what) { (r.events ||= []).push({ what, at: performance.now() }); if (r.events.length > 8) r.events.shift(); }
const ago = ms => { const s = Math.round((performance.now() - ms) / 1000); return s < 5 ? 'just now' : s < 60 ? `${s} seconds ago` : `${Math.round(s / 60)} minutes ago`; };
const WHERE = r => r.body ? 'on the floor' : r.mode === 'desk' || r.mode === 'sitting' ? 'at their desk' : r.mode === 'meet' ? 'in the meeting room' : r.mode === 'with' ? 'standing with you' : 'walking';
const doing = s => s.real.summary || s.real.doing || LABEL[s.state];
/** Answer a question truthfully from what the preview knows. Questions are never saved as instructions. */
const activityQuestion = /\b(doing|working on|up to|status|progress)\b/i;
function answer(r, q) {
  const other = crew.find(c => c !== r && c.aliases.some(al => q.includes(al))), s = other || r, me1 = s === r, name = me1 ? 'I' : s.name, is = me1 ? "I'm" : `${s.name} is`, has = me1 ? 'I' : s.name;
  if (activityQuestion.test(q)) {
    const past = recent(s.real).slice(0,2).map(phrase => {
      const verbs = {editing:'edited',reading:'read',running:'ran',searching:'searched',starting:'started',
        using:'used',fixing:'worked on a failed step',waiting:'waited',done:'finished',just:'started'};
      return phrase.replace(/^fixing a failed step|^done with|^just starting|^\w+/, word => verbs[word.split(' ')[0]] || word);
    });
    const now = s.real.doing;
    if (now || past.length) return [
      now && `Right now ${is} ${now}.`,
      past.length && `${now ? 'Before that' : 'Earlier'} ${name} ${past.join(' and ')}.`
    ].filter(Boolean).join(' ');
  }
  const last = s.events?.at(-1), why = s.state === 'stuck' ? s.real.summary || s.real.doing || 'reason unknown' : null;
  if (/\bwhat('?s| is)? ?(happened|wrong|going on|up)\b|\bwhy\b|\bwhat happened\b|\bwhat'?s the matter\b/.test(q)) {
    if (s.body) return `${is} on the floor. ${me1 ? 'You' : 'Someone'} just hit ${me1 ? 'me' : 'them'} with the bat.`;
    if (last && performance.now() - last.at < 120000) return `${has} ${last.what} ${ago(last.at)}.${why ? ` And ${me1 ? "I'm" : 'they are'} stuck: ${why}.` : ''}`;
    if (why) return `${is} stuck on ${s.task.toLowerCase()}: ${why}.`;
    return doing(s); }
  if (/\bwhere\b/.test(q)) return `${is} ${WHERE(s)}.`;
  if (/\bwho('?s| is)? (stuck|free|idle|working|busy)\b/.test(q)) { const want = /stuck/.test(q) ? ['stuck'] : /free|idle/.test(q) ? ['sit'] : ['work']; const names = crew.filter(c => want.includes(c.state)).map(c => c.name); return names.length ? `${names.join(', ')}.` : 'Nobody right now.'; }
  if (/ok|stuck|done|finished|busy|free|doing|working|task|status|progress|summary|update|waiting/.test(q)) return doing(s);

  if (/\b(your name|who are you)\b/.test(q)) return `${r.name}. I do ${r.task.toLowerCase()}.`;
  return "I'm not sure. Ask me what happened, what I'm doing, or where someone is.";
}
function openTalk(r, listen) { if (r?.body) return; if (!r) { let best = 2.6; for (const c of crew) { const d = c.root.position.distanceTo(camera.position.clone().setY(c.root.position.y)); if (!c.body && d < best) { best = d; r = c; } } } if (!r && lastTalked && !lastTalked.body && lastTalked.root.position.distanceTo(me.at) < 7) r = lastTalked; talking = r || null; document.body.dataset.talking = ''; held.clear(); if (document.pointerLockElement) document.exitPointerLock(); $('talk').hidden = false; $('talk-label').textContent = r ? `Ask ${r.name} (${r.task})` : 'Talk: start with a name, or say "everyone"'; $('mic').hidden = !Recognition; $('talk-text').value = ''; $('talk-text').focus(); if (listen) startListening(); }
function closeTalk() { stopListening(); delete document.body.dataset.talking; $('talk').hidden = true; if (mode === 'walk') { try { view.requestPointerLock?.()?.catch?.(() => {}); } catch { /* dragging still works */ } } }
function sendTalk() { let text = $('talk-text').value.trim(); closeTalk(); if (!text) return;
  // Names and group commands can reach distant desks.
  const low = text.toLowerCase(), hit = crew.flatMap(c => c.aliases.map(al => [c, al])).sort((x, y) => y[1].length - x[1].length).find(([, al]) => low.startsWith(al) && /^[,:\s]/.test(low.slice(al.length))), named = hit ? [null, hit[1], text.slice(hit[1].length).replace(/^[,:\s]+/, '')] : text.match(/^(\w+)[,:\s]+(.+)$/), all = named && /^(everyone|everybody|all|guys|team)$/i.test(named[1]), who = hit && hit[0];
  let list = talking ? [talking] : []; if (all) { list = crew.filter(c => !c.body); text = named[2]; } else if (who) { list = [who]; text = named[2]; }
  if (!list.length) { const m = crew.find(c => c.aliases.some(al => low.includes(al))); if (m) list = [m]; }
  if (!list.length) return say(null, 'Start with a name or “everyone”.');
  const moving = /^(come( here| over here| to me| back)?|stop( moving| walking| dancing| running)?|go back( to (your )?(desk|work|seat))?|back to (work|your desk)|sit( down)?|follow( me)?|wait here|freeze)$/i.test(clean(text));
  const asking = /\?\s*$/.test(text) || /^(what|why|how|who|where|when|is|are|was|were|do|does|did|can|could|have|has|any)\b/i.test(clean(text));
  if (list.length === 1) lastTalked = list[0];
  talking = null;
  list.forEach((r, i) => {
    if (moving && !asking) {
      const caption = understand(r, text, i);
      if (!i) say(r, caption, false, 'Office animation');
      return;
    }
    if (asking && !i) say(r, answer(r, clean(text).toLowerCase()), false, 'From its last update');
    relay(r.real, text, asking);
  });
}

let round, correction, whyTimer;
function offerFeedback(r) {
  correction = r.real;
  $('reason').value = '';
  $('why').hidden = false;
  clearTimeout(whyTimer);
  whyTimer = setTimeout(() => { if (document.activeElement !== $('reason')) finishFeedback(); }, 3000);
}

function finishFeedback(reason = '') {
  clearTimeout(whyTimer);
  const agent = correction;
  correction = null;
  $('why').hidden = true;
  $('reason').blur();
  if (agent && reason.trim()) relay(agent, reason.trim(), false, true);
}
$('why').onsubmit = e => { e.preventDefault(); finishFeedback($('reason').value); };
$('why').onkeydown = e => { e.stopPropagation(); if (e.key === 'Escape') finishFeedback(); };

async function relay(agent, text, quiet = false, feedback = false) {
  const r = crew.find(c => c.real.id === agent.id);
  try {
    const res = await fetch('/api/talk', { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, agent: agent.id, to: agent.name, feedback }) });
    if (!res.ok) throw new Error(res.status);
    const m = await res.json();
    if (r?.real?.id === agent.id) {
      if (!quiet) say(r, m.via ? 'Waiting to send' : 'Queued', false, 'Talk relay');
      try { saveNote(r, 'message', m.text); } catch { /* storage disabled */ }
    }
    return m.id;
  } catch {
    say(null, 'Message could not be confirmed for ' + agent.name, false, 'Talk relay');
  }
}

const began = Date.now(), heard = new Set(), pending = [];
async function replies() {
  try {
    const { messages } = await (await fetch('/api/messages')).json();
    const { replies } = await (await fetch('/api/replies')).json();
    const byId = new Map(messages.map(m => [m.id, m]));
    const answers = new Map(replies.filter(x => x.id).map(x => [x.id, x]));
    $('history').replaceChildren(...messages.slice().reverse().map(m => {
      const a = roster.find(a => a.id === m.agent);
      const idle = a?.status === 'idle' && ['Queued', 'Sent', 'Waiting to send'].includes(m.state);
      const row = document.createElement('p');
      row.textContent = m.to + ' · ' + m.state + (idle ? ' · Waits for its next step' : '') + ' — ' + m.text +
        (answers.has(m.id) ? ' · From ' + (answers.get(m.id).from || m.to) + ' — ' + answers.get(m.id).text : '');
      return row;
    }));
    if (round) {
      const count = round.ids.filter(id => byId.get(id)?.state === 'Answered').length;
      $('answer-count').textContent = count + ' of ' + round.total + ' answered' + (round.failed ? ' · ' + round.failed + ' unconfirmed' : '');
    }
    for (const x of replies) {
      const key = JSON.stringify(x);
      if (x.at < began || heard.has(key)) continue;
      heard.add(key);
      pending.push({ ...x, agent: x.agent || byId.get(x.id)?.agent });
    }
  } catch { /* retry after restart */ }
  setTimeout(replies, 1800);
}
replies();
setInterval(() => {
  if (mode !== 'walk' || !$('talk').hidden || performance.now() < lineUntil || !pending.length) return;
  const x = pending.shift();
  const r = crew.find(c => x.agent ? c.real.id === x.agent : x.from ? c.aliases.includes(x.from.toLowerCase()) : c.real.self);
  say(r, x.text, false, 'From ' + (x.from || r?.name || 'Talk relay'));
  lineUntil = Math.min(lineUntil, performance.now() + 9500);
}, 250);
function startListening() { if (!Recognition || hearing) return; hearing = new Recognition(); hearing.lang = 'en-US'; hearing.interimResults = true; hearing.continuous = false; const before = $('talk-text').value; $('mic').setAttribute('aria-pressed', 'true'); $('mic').textContent = 'Listening';
  hearing.onresult = e => { const said = [...e.results].map(x => x[0].transcript).join(''); $('talk-text').value = (before ? before + ' ' : '') + said; if (e.results[e.results.length - 1].isFinal) { stopListening(); sendTalk(); } };
  hearing.onerror = e => { $('talk-note').textContent = e.error === 'not-allowed' ? 'The browser blocked the microphone. Allow it for this page, or type instead.' : `Could not hear that (${e.error}). Type instead, or try again.`; stopListening(); }; hearing.onend = () => stopListening(); try { hearing.start(); } catch { stopListening(); } }
function stopListening() { if (!hearing) return; const h = hearing; hearing = null; try { h.stop(); } catch { /* already stopped */ } $('mic').setAttribute('aria-pressed', 'false'); $('mic').textContent = 'Speak'; }
$('talk').onsubmit = e => { e.preventDefault(); sendTalk(); }; $('mic').onclick = () => hearing ? stopListening() : startListening(); $('talk-text').addEventListener('keydown', e => { if (e.key === 'Escape') { closeTalk(); talking = null; } e.stopPropagation(); }); $('talk-text').addEventListener('keyup', e => e.stopPropagation());

// Animation list: each animation by name on one robot
const LIST = [['Idle', 'sit'], ['Waiting', 'wait'], ['Working', 'work'], ['Stuck', 'stuck'], ['Punched', 'dazed'], ['Hit with the bat', 'bat'], ['Whipped', 'whip'], ['Walking', 'walk'], ['Finished', 'celebrate']];
function show(id) {
  document.querySelectorAll('#clips button').forEach(b => b.setAttribute('aria-pressed', b.dataset.id === id)); const r = hero, d = r.desk; Object.assign(r, { body: null, rise: null, path: [], mode: 'desk', spot: null, showing: id }); r.pos.set(d.x, 0, d.z); r.yaw = d.yaw; r.roll.set(0, 0, 0); r.rollV.set(0, 0, 0); r.spin = r.spinV = 0;
  if (['sit', 'wait', 'work', 'stuck', 'celebrate'].includes(id)) { r.state = id; r.play(id); } else { r.state = 'work'; r.play('work'); if (id === 'walk') { const loop = () => walk(r, [[-4.7, 2.5], [-1.5, 2.5], [-1.5, 3.6], [-4.7, 3.6]], loop); loop(); } else setTimeout(() => { if (mode === 'list' && r.showing === id) strike(r, id === 'bat' ? 1 : id === 'whip' ? 2 : 0, V(.35, 0, .94)); }, 650); }
}
function setMode(m) {
  mode = m; document.body.dataset.mode = m; orbit.enabled = m === 'list'; hands.visible = m !== 'list'; inspect(null); held.clear(); camera.fov = innerWidth < innerHeight ? 78 : m === 'list' ? 48 : 68; camera.updateProjectionMatrix();
  if (m === 'list') { if (document.pointerLockElement) document.exitPointerLock(); const d = hero.desk; camera.position.set(d.x - 2.05, 2.2, d.z - 1.45); orbit.target.set(d.x, 1.2, d.z); orbit.update(); show('work'); }
  if (m === 'walk') { hero.showing = null; if (hero.mode === 'walk') home(hero); if (hero.real && hero.mode === 'desk') { hero.state = STATUS(hero.real); hero.play(deskClip(hero)); } startSound(); try { view.requestPointerLock?.()?.catch?.(() => {}); } catch { /* dragging still works */ } }
}
LIST.forEach(([name, id]) => { const b = document.createElement('button'); b.textContent = name; b.dataset.id = id; b.onclick = () => { startSound(); show(id); }; $('clips').append(b); });
[1, .5, .25].forEach(v => { const b = document.createElement('button'); b.textContent = `${v}×`; b.ariaLabel = `Speed ${v}`; b.setAttribute('aria-pressed', v === 1); b.onclick = () => { speed = v; for (const o of $('speeds').children) o.setAttribute('aria-pressed', o === b); }; $('speeds').append(b); });
$('enter').onclick = $('to-walk').onclick = () => { speed = 1; [...$('speeds').children].forEach((o, i) => o.setAttribute('aria-pressed', !i)); setMode('walk'); }; $('to-list').onclick = $('list2').onclick = () => { startSound(); setMode('list'); }; $('mute').onclick = () => { muted = !muted; setMuted(muted); $('mute').textContent = muted ? 'Sound off' : 'Sound on'; };
let dragging = false, moved = 0;
view.addEventListener('mousedown', () => { if (mode !== 'walk' || blocked()) return; dragging = true; moved = 0; if (document.pointerLockElement === view) swing(); }); addEventListener('mouseup', () => { if (dragging && moved < 5 && document.pointerLockElement !== view) { swing(); try { view.requestPointerLock?.()?.catch?.(() => {}); } catch { /* dragging still works */ } } dragging = false; });
addEventListener('mousemove', e => { if (mode !== 'walk' || blocked() || !(document.pointerLockElement === view || dragging)) return; moved += Math.abs(e.movementX) + Math.abs(e.movementY); me.yaw -= e.movementX * .0023; me.pitch = Math.max(-1.3, Math.min(1.2, me.pitch - e.movementY * .0023)); me.swayX += e.movementX * .0005; me.swayY += e.movementY * .0005; });
function swing() { if (me.swing > 0 || blocked()) return; me.swing = [.34, .5, .78][me.weapon]; me.total = me.swing; me.struck = false; me.side *= -1; if (me.weapon) me.side = 1; if (me.weapon === 2) sfx.lashSwing(); else sfx.swing(me.weapon === 1); }
const facing = () => V(-Math.sin(me.yaw), 0, -Math.cos(me.yaw));
function nearest(reach, cone) { const f = facing(); let best = null, score = reach; for (const r of crew) { const p = r.root.position, d = V(p.x - me.at.x, 0, p.z - me.at.z), l = d.length(); if (l < score && d.divideScalar(l || 1).dot(f) > cone) { best = r; score = l; } } return best; }
const atPodium = () => Math.hypot(me.at.x - 8.9, me.at.z) < 2.4;
addEventListener('keydown', e => { if (mode !== 'walk' || !$('talk').hidden || e.metaKey || e.ctrlKey || e.altKey) return; const k = e.key.toLowerCase(); if (k === 'tab' || inspecting || !$('directory').hidden) {
    e.preventDefault(); if (e.repeat) return;
    if (inspecting && k !== 'tab') {
      if (k === 'escape' || k === 'e') inspect(null);
      if (k === 'a' || k === 'd') report(k === 'a' ? -1 : 1);
    } else if (k === 'tab' || k === 'escape') { inspect(null); directory($('directory').hidden); }
    else if (k === 'enter') $('people').children[selected]?.click();
    else if (k === 'arrowdown' || k === 'arrowup') select(selected + (k === 'arrowdown' ? 1 : -1));
    return;
  }
  if (!$('bar').hidden && 'qr12345'.includes(k)) { if (!e.repeat) discuss(k); return; }
  held.add(k); if (k.startsWith('arrow') || k === ' ') e.preventDefault(); if (e.repeat) return; if (k === '1') me.weapon = 0; if (k === '2') me.weapon = 1; if (k === '3') me.weapon = 2; if (k === 'm') $('mute').click(); if (k === 'l') setMode('list');
  if (k === 'e') { if (atPodium()) callMeeting(); else if (target && LABEL[target.state]) inspect(target); } if (k === 'f' && correction) {
    e.preventDefault();
    pauseInput();
    $('reason').focus();
    return;
  }
  if (k === 'f') { e.preventDefault(); openTalk(target && !target.body ? target : null, false); } if (k === 'v') { e.preventDefault(); openTalk(target && !target.body ? target : null, true); } if (k === 'c' && target?.mode === 'desk') { if (toMeeting(target)) { meeting ??= { turn: 0 }; say(target, 'On my way.'); } } });
addEventListener('keyup', e => held.delete(e.key.toLowerCase())); addEventListener('blur', () => held.clear());

function stepPlayer(dt) {
  const f = facing(), s = V(-f.z, 0, f.x), go = V(), on = (...k) => k.some(x => held.has(x)); if (!blocked()) { if (on('w', 'arrowup')) go.add(f); if (on('s', 'arrowdown')) go.sub(f); if (on('d', 'arrowright')) go.add(s); if (on('a', 'arrowleft')) go.sub(s); } if (go.lengthSq()) go.normalize().multiplyScalar(on('shift') ? 5.4 : 3.3);
  me.v.lerp(go, 1 - Math.exp(-(go.lengthSq() ? 9 : 7) * dt)); me.at.addScaledVector(me.v, dt); keepOut(me.at, .32); for (const r of crew) if (!r.body) { const dx = me.at.x - r.root.position.x, dz = me.at.z - r.root.position.z, l = Math.hypot(dx, dz); if (l < .62 && l > 0) { me.at.x += dx / l * (.62 - l); me.at.z += dz / l * (.62 - l); } }
  const pace = me.v.length(), before = Math.floor(me.step); me.step += pace * dt / 1.55; if (Math.floor(me.step) !== before && pace > .5) sfx.step(); const bob = Math.min(1, pace / 3), a = me.step * Math.PI * 2; me.shake *= Math.exp(-7 * dt); me.kick *= Math.exp(-9 * dt); const j = () => (Math.random() - .5) * me.shake * .035;
  camera.position.set(me.at.x + j(), 1.86 + Math.sin(a) * .028 * bob + j(), me.at.z + j()); camera.rotation.set(me.pitch + j(), me.yaw + j(), -me.v.dot(s) * .004 + j()); me.swayX *= Math.exp(-9 * dt); me.swayY *= Math.exp(-9 * dt);
  hands.position.set(-me.swayX * .5 + Math.cos(a / 2) * .012 * bob, me.swayY * .5 - Math.abs(Math.sin(a / 2)) * .014 * bob, 0);
  left.position.set(-.25, -.23, -.46); left.rotation.set(.35, -.35, .35); right.position.set(.25, -.23, -.46); right.rotation.set(.35, .35, -.35); bat.visible = me.weapon === 1; spare.visible = me.weapon !== 1; whip.visible = me.weapon === 2; whip.rotation.set(-1.15, 0, -.2);
  if (me.swing > 0) { me.swing -= dt; const u = 1 - Math.max(0, me.swing) / me.total, ease = v => v * v * (3 - 2 * v), seg = (a0, b0) => ease(Math.min(1, Math.max(0, (u - a0) / (b0 - a0))));
    if (me.weapon === 2) { const wind = seg(0, .4) - seg(.4, .55), hit = seg(.4, .55) * (1 - seg(.7, 1)); right.position.x += .05 * wind - .2 * hit; right.position.y += .07 * wind + .02 * hit; right.position.z += .02 * wind - .08 * hit; right.rotation.z += -.25 * wind + .3 * hit; whip.rotation.x = -1.15 - .5 * wind + .75 * hit; whip.rotation.z = -.2 - 1.05 * wind + 1.9 * hit; camera.rotation.x += .01 * wind - .02 * hit; }
    else if (me.weapon === 1) { const wind = seg(0, .22) - seg(.22, .44), hit = seg(.22, .46) * (1 - seg(.62, 1)); right.position.x += .1 * wind - .34 * hit; right.position.y += .16 * wind + .12 * hit; right.position.z -= .2 * hit; right.rotation.y += -.5 * wind + 1.1 * hit; right.rotation.z += -.7 * wind + 1.35 * hit; right.rotation.x -= .5 * hit; camera.rotation.y += .035 * wind - .05 * hit; camera.rotation.z += .05 * hit; }
    else { const h = me.side > 0 ? right : left, wind = seg(0, .2) - seg(.2, .42), hit = seg(.2, .42) * (1 - seg(.5, 1)); h.position.z += .1 * wind - .36 * hit; h.position.x -= me.side * .2 * hit; h.position.y += .15 * hit; h.rotation.x -= .35 * hit; camera.rotation.z += me.side * .02 * hit; }
    if (!me.struck && u > (me.weapon === 2 ? .56 : .42)) { me.struck = true; if (me.weapon === 2) sfx.crack(); const r = nearest([2.1, 2.5, 3.4][me.weapon], .72); if (r) strike(r, me.weapon, r.root.position.clone().sub(me.at).setY(0).normalize().lerp(V(-f.z, 0, f.x).multiplyScalar(-1), me.weapon ? .35 : 0).normalize()); } }
  hands.updateMatrixWorld(true); stepLash(dt);
  target = nearest(2.7, .8); const podium = atPodium(), p = $('prompt'); p.hidden = !!inspecting || !(podium || target); if (podium) { $('p-name').textContent = meeting ? 'The meeting is running' : 'Call a meeting'; $('p-keys').textContent = meeting ? 'E  Send everyone back' : 'E  Call everyone in'; } else if (target) { $('p-name').textContent = `${target.name} / ${target.task} · ${LABEL[STATUS(target.real)]}`; $('p-keys').textContent = 'E Inspect    F Talk    C Invite to meeting'; }
}
const speakerHead = V();
function updateGaze(now) {
  const bubble = $('bubble');
  bubble.hidden = true;
  if (lineSpeaker && now < lineUntil && $('talk').hidden && $('source').textContent.startsWith('From ')) {
    const pos = lineSpeaker.head.getWorldPosition(V()).add(V(0, .35, 0)).project(camera);
    if (Math.abs(pos.x) < 1 && Math.abs(pos.y) < 1 && Math.abs(pos.z) < 1) {
      bubble.hidden = false;
      bubble.style.left = (50 + 50 * pos.x) + '%';
      bubble.style.top = (50 - 50 * pos.y) + '%';
    }
  }
  const speaker = mode === 'walk' && now < lineUntil && lineSpeaker &&
    lineSpeaker === meeting?.speaker && lineSpeaker.mode === 'meet' ? lineSpeaker : null;
  if (speaker) speaker.head.getWorldPosition(speakerHead);
  for (const r of crew) {
    const addressed = !$('talk').hidden ? talking === r : now < lineUntil && lineSpeaker === r;
    if (speaker && r !== speaker && r.mode === 'meet') r.lookTarget = speakerHead;
    else r.lookTarget = mode === 'walk' && (addressed || r === target) ? camera.position : null;
  }
}

let typist = null, nextClick = 0;
function stepRobot(r, dt) {
  if (r.body) { r.physics(dt, (p, v) => keepOut(p, .42, v), (at, v) => { if (performance.now() - (r.lastThud || 0) > 90) { r.lastThud = performance.now(); sfx.thud(at.clone(), v); } }); if (r.body.time > 3) { r.recover(); r.mode = 'up'; } }
  else if (r.rise) { r.rising(dt); if (!r.rise) { r.spot = null; home(r); } }
  else {
    if (r.mode === 'walk') { const p = r.path[0]; if (!p) { const f = r.after; r.after = null; if (f) f(); } else { const d = p.clone().sub(r.pos), l = d.length(), go = 1.55 * dt; let turn = Math.atan2(d.x, d.z) - r.yaw; turn = Math.atan2(Math.sin(turn), Math.cos(turn)); r.yaw += turn * (1 - Math.exp(-9 * dt)); if (l <= go) { r.pos.copy(p); r.path.shift(); } else r.pos.addScaledVector(d, go / l); } }
    if (r.mode === 'with') { let turn = Math.atan2(me.at.x - r.pos.x, me.at.z - r.pos.z) - r.yaw; turn = Math.atan2(Math.sin(turn), Math.cos(turn)); r.yaw += turn * (1 - Math.exp(-5 * dt)); }
    if (r.mode === 'meet') { let turn = -Math.PI / 2 - r.yaw; turn = Math.atan2(Math.sin(turn), Math.cos(turn)); r.yaw += turn * (1 - Math.exp(-6 * dt)); }
    if (r.mode === 'sitting') { const h = r.hop; h.t += dt / .6; const v = Math.min(1, h.t); let turn = r.desk.yaw - h.yaw; turn = Math.atan2(Math.sin(turn), Math.cos(turn)); r.pos.set(h.x + (r.desk.x - h.x) * v, 0, h.z + (r.desk.z - h.z) * v); r.yaw = h.yaw + turn * v; if (v >= 1) { r.mode = 'desk'; r.yaw = r.desk.yaw; } }
    if (r.mode === 'desk') { const rest = chairTurn(r); r.spinV += ((rest - r.spin) * 26 - r.spinV * 5) * dt; r.pos.set(r.desk.x + r.roll.x, 0, r.desk.z + r.roll.z); r.yaw = r.desk.yaw + r.spin; if (r.clip === 'dazed' && r.t > 2.2) r.play(deskClip(r)); if (r.clip === 'celebrate' && r.t > 4.6) { r.state = 'sit'; r.play('sit'); } }
    if (r.clip === 'dazed' && r.mode !== 'desk' && r.t > .55) {
      r.play(r.mode === 'walk' ? 'walk' : r.mode === 'sitting' ? deskClip(r) : 'stand');
    }
    if (r.clip === 'done' && r.t >= 2.4) { r.stretched = true; r.play('sit'); }
    const old = r.t, wasPressed = r.sample?.key;
    r.closePlayer = mode === 'walk' && r.pos.distanceToSquared(camera.position) < 8;
    r.scripted(dt);
    if (r.mode === 'desk') {
      const at = r.root.position;
      if (r === typist && r.sample.key && !wasPressed) {
        const now = performance.now();
        if (now >= nextClick) {
          sfx.key(at);
          nextClick = now + 250;
        }
      }
      if (r === typist && r.clip === 'stuck' && r.t % STUCK_LOOP > .98 && old % STUCK_LOOP <= .98) sfx.error(at);
      if (r.clip === 'celebrate' && r.t % 4.8 > .62 && old % 4.8 <= .62) sfx.cheer(at);
    }
  }
  if (r.mode !== 'desk') r.spinV += ((0 - r.spin) * (r.mode === 'sitting' ? 60 : 2) - r.spinV * 3) * dt; r.spin += r.spinV * dt; r.rollV.addScaledVector(r.roll, -(r.mode === 'desk' || r.mode === 'sitting' ? 34 : 3) * dt).multiplyScalar(Math.exp(-4 * dt)); r.roll.addScaledVector(r.rollV, dt).clampLength(0, .7); const back = r.desk.yaw ? -1 : 1; r.chair.position.set(r.roll.x * back, 0, r.roll.z * back); r.chair.rotation.y = r.spin;
  const s = r.body || r.mode !== 'desk' ? {} : r.sample; r.held.visible = !!s.ballInHand; if (r.held.visible) r.ends[1].getWorldPosition(r.held.position).add(V(0, .06, 0));
  r.balls.forEach((m, i) => { const a = r.clip === 'stuck' && r.mode === 'desk' && s.throws != null ? s.throws - (i * STUCK_LOOP + BALL_RELEASE) : -1; if (a <= 0) { if (r.clip !== 'stuck') m.visible = false; else if (i * STUCK_LOOP + BALL_RELEASE > (s.throws ?? 99)) m.visible = false; return; } m.visible = true; const u = Math.min(1, a / .6), q = back; m.position.set(r.desk.x + q * (-.42 - u * (.35 + rand(i) * .5)), 1.6 + (.07 - 1.6) * u + Math.sin(u * Math.PI) * .55, r.desk.z + q * (-.05 - u * (.7 + rand(i + 9) * .7))); m.rotation.set(u * 9 + i, u * 6, i); });
}
function stepProps(dt) {
  for (const b of bolts) if (b.life > 0) { b.life -= dt; b.v.y -= 10 * dt; b.m.position.addScaledVector(b.v, dt); if (b.m.position.y < .02) { b.m.position.y = .02; if (b.v.y < -.8) sfx.bolt(b.m.position); b.v.y *= -.38; b.v.x *= .6; b.v.z *= .6; if (Math.abs(b.v.y) < .3) b.v.y = 0; } b.m.rotation.x += b.v.length() * dt * 5; b.m.rotation.z += b.v.length() * dt * 4; b.m.scale.setScalar(Math.min(1, b.life)); if (b.life <= 0) b.m.visible = false; }
  const r = crew.filter(c => c.clip === 'celebrate' && c.mode === 'desk').sort((a, b) => a.pos.distanceToSquared(camera.position) - b.pos.distanceToSquared(camera.position))[0]; confetti.visible = !!r; if (r) { const t = r.t % 4.8; for (let i = 0; i < COUNT; i++) { const a = t - (i % 2 ? .62 : 2.7), x = i % 4 < 2 ? 1 : -1, f = Math.max(0, a), d = (1 - Math.exp(-1.6 * f)) / 1.6, y = 1 + (2.6 + rand(i + 300) * 1.6) * d - .95 * (f - d), low = y < .012; dummy.position.set(r.desk.x + x * .8 - x * (.4 + rand(i) * 1.5) * d, low ? .012 : y, r.desk.z + (rand(i + 600) - .5) * 1.8 * d); dummy.rotation.set(low ? 0 : f * (3 + rand(i) * 5), rand(i) * 6, 0); dummy.scale.setScalar(a > 0 ? 1 : 0); dummy.updateMatrix(); confetti.setMatrixAt(i, dummy.matrix); } confetti.instanceMatrix.needsUpdate = true; }
  updateBar();

}
function size() { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.fov = innerWidth < innerHeight ? 78 : mode === 'list' ? 48 : 68; camera.updateProjectionMatrix(); } size(); addEventListener('resize', size);
const look = V();
function tick(dt) {
  updateGaze(performance.now());
  if (freeze > 0) { freeze -= dt; dt *= .06; } dt *= speed; { let best = 16; typist = null; for (const r of crew) { if (r.mode !== 'desk' || !['work', 'stuck'].includes(r.clip)) continue; const d = r.root.position.distanceToSquared(camera.position); if (d < best) { best = d; typist = r; } } } crew.forEach(r => stepRobot(r, dt)); stepProps(dt); if (mode === 'walk') stepPlayer(dt); else if (mode === 'list') { const p = hero.root.position; look.set(p.x, Math.max(.55, Math.min(1.7, p.y + .45)), p.z); const d = look.sub(orbit.target).multiplyScalar(1 - Math.exp(-6 * dt)); orbit.target.add(d); if (hero.showing === 'walk') camera.position.addScaledVector(d, .6); orbit.update(); } else { me.yaw = Math.sin(performance.now() / 9000) * .25; stepPlayer(dt); $('prompt').hidden = true; } listen(camera.position, camera.getWorldDirection(V())); if (performance.now() > lineUntil) $('line').hidden = true; }
// Touch equivalents for walking, looking and interacting.
for (const button of $('touch').children) {
  const key = button.dataset.key;
  if (key === 'w') {
    button.onpointerdown = e => { button.setPointerCapture(e.pointerId); held.add(key); };
    button.onlostpointercapture = () => held.delete(key);
  } else button.onclick = () => window.dispatchEvent(new KeyboardEvent('keydown', { key }));
}
let touchPoint;
view.addEventListener('pointerdown', e => { if (e.pointerType === 'touch') touchPoint = e; });
view.addEventListener('pointermove', e => {
  if (e.pointerType !== 'touch' || mode !== 'walk' || blocked()) return;
  if (touchPoint?.pointerId !== e.pointerId) return;
  me.yaw -= (e.clientX - touchPoint.clientX) * .007;
  me.pitch = Math.max(-1.3, Math.min(1.2, me.pitch - (e.clientY - touchPoint.clientY) * .007));
  touchPoint = e;
});
const blocked = () => document.activeElement === $('reason') || inspecting || !$('directory').hidden || !$('talk').hidden;
function recent(a) { return (a.recent || []).map(x => typeof x === 'string' ? x : x?.doing).filter(Boolean); }
const sourceOf = a => a.where || 'Source unknown';
const dateText = at => at && !isNaN(new Date(at)) ? new Date(at).toLocaleString() : 'Time unknown';

function draw(g, title, action, rows, state) {
  const amber = state === 'wait', grey = state === 'unknown';
  g.fillStyle = grey ? '#303840' : amber ? '#493313' : '#10212a';
  g.fillRect(0, 0, 500, 288);
  g.fillStyle = grey ? '#ccd2da' : amber ? '#ffca65' : state === 'stuck' ? '#ff9277' : '#83ebc4';
  g.font = 'bold 40px system-ui';
  g.fillText(title, 22, 57, 455);
  g.fillRect(22, 78, 456, 2);
  g.fillStyle = '#fff';
  g.font = '600 27px system-ui';
  const short = (t, n) => t.length > n ? t.slice(0, n - 1) + '…' : t;
  g.fillText(short(action, 36), 22, 125, 455);
  g.font = '21px monospace';
  g.fillStyle = '#c0d2d7';
  rows.forEach((line, i) => g.fillText(short(line, 38), 22, 177 + i * 39, 455));
}
function paintActivity(g, phrase, kind) {
  const rect = (x,y,w,h,color='#376274') => { g.fillStyle=color; g.fillRect(x,y,w,h); };
  rect(0,0,500,288,'#10212a');
  g.font='bold 22px monospace';
  let title = kind === 'unknown' ? 'No signal' : phrase;
  if (g.measureText(title).width > 464) {
    const chars = Array.from(title).slice(0,50);
    while (chars.length && g.measureText(chars.join('')+'…').width > 464) chars.pop();
    title = chars.join('')+'…';
  }
  g.fillStyle=kind==='fixing'?'#ff9277':'#83ebc4';
  g.fillText(title,18,36);
  if (kind==='unknown') return;
  rect(16,54,468,2);
  if (['test','build','git','install','command','fixing'].includes(kind)) {
    for (let i=0;i<4;i++) {
      rect(25,85+i*46,12,12,'#83ebc4');
      rect(51,85+i*46,120+i*48,12);
    }
    for (let i=0;i<3;i++) rect(340+i*25,224,10,10,'#ffca65');
    return;
  }
  if (kind==='web' || kind==='search') {
    rect(24,74,452,42,'#adcbd3');
    rect(64,90,236,10);
    if (kind==='web') { rect(24,122,135,143); rect(166,122,310,69,'#548d91'); }
    else { g.beginPath(); g.arc(43,92,8,0,Math.PI*2); g.strokeStyle='#10212a'; g.lineWidth=4; g.stroke(); rect(49,99,6,8,'#10212a'); }
  }
  for (let i=0;i<8;i++) {
    const y=76+i*25, x=kind==='web'?170:28+(i%4)*22;
    if ((kind==='web' && y<200) || (kind==='search' && y<130)) continue;
    rect(x,y,62,10,i%2?'#83ebc4':'#8ca7ff');
    rect(x+75,y,75+(i*47)%145,10);
  }
}
function monitor(r) {
  const key = r.phrase || '';
  if (key !== r.screenKey) {
    r.screenMat ||= picture(500, 288, () => {});
    const map = r.screenMat.map;
    paintActivity(map.image.getContext('2d'), key, r.activity.kind);
    map.needsUpdate = true;
    r.screenKey = key;
  }
  r.screen.material = r.screenMat;
}

let page = 0, selected = 0;
function pauseInput() {
  held.clear(); dragging = false;
  if (document.pointerLockElement) document.exitPointerLock();
}
function inspect(r) {
  inspecting = r;
  $('inspect').hidden = !r;
  if (!r) return;
  pauseInput(); sfx.panel(); page = 0; report(0);
}
function historyOf(r) {
  const a = r.real;
  const pages = [['Current activity', a.doing || 'Activity unknown', a.summary || (a.doing ? 'Reported activity: ' + a.doing : 'No summary available.'), a.publishedAt]];
  recent(a).forEach((text, i) => pages.push(['Recent activity', text, 'Reported activity: ' + text, a.recent[i]?.at]));
  if (a.lastCommit) pages.push(['Last commit', a.lastCommit.subject || 'Subject unknown', 'Last commit: ' + (a.lastCommit.subject || 'subject unknown'), a.lastCommit.at]);
  for (const n of [...r.notes].reverse()) pages.push([n.kind === 'message' ? 'Office message' : n.kind === 'praise' ? 'Praise' : 'Saved instruction', n.text, n.text, n.sent ? null : n.at]);
  return pages;
}
function report(delta) {
  const r = inspecting, a = r.real, pages = historyOf(r);
  page = (page + delta + pages.length) % pages.length;
  const [type, action, text, at] = pages[page], state = STATUS(a);
  $('i-title').textContent = r.name + ' / ' + r.task;
  $('i-src').textContent = ['Office message', 'Praise', 'Saved instruction'].includes(type) ? 'Saved here' : sourceOf(a);
  $('tag').textContent = a.branch || 'Project unknown';
  const hue = [...(a.branch || '')].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 0);
  $('tag').style.background = a.branch ? 'hsl(' + hue + ' 75% 77%)' : '#c0d2d7';
  $('i-state').textContent = a.permission ? 'It is asking for permission in its own terminal. Answer it there.' : LABEL[state];
  $('i-state').dataset.state = state;
  $('time').textContent = (!page && at ? 'Published · ' : '') + dateText(at);
  $('i-text').textContent = text;
  $('activity').textContent = page ? '' : [
    a.doing && 'Now: ' + a.doing,
    ...recent(a).map(x => 'Earlier: ' + x)
  ].filter(Boolean).join('\n') || 'No activity reported yet.';
  $('count').textContent = (page + 1) + ' / ' + pages.length;
  draw($('i-screen').getContext('2d'), type, action, ['Now · ' + LABEL[state]], state);
}
$('prev').onclick = () => report(-1);
$('next').onclick = () => report(1);
$('back').onclick = () => inspect(null);

function select(i) {
  const items = $('people').children;
  if (!items.length) return;
  selected = (i + items.length) % items.length;
  Array.from(items).forEach((item, j) => item.setAttribute('aria-pressed', selected === j));
  items[selected].scrollIntoView({ block: 'nearest' });
}
function directory(open) {
  $('directory').hidden = !open;
  if (!open) return;
  pauseInput();
  $('people').replaceChildren(...roster.map(a => {
    const r = crew.find(c => c.real.id === a.id), b = document.createElement('button');
    b.textContent = [r?.name || a.name, a.role || 'Task unknown', LABEL[STATUS(a)], sourceOf(a), r ? WHERE(r) : 'No desk assigned'].join(' · ');
    b.onclick = () => {
      if (!r) { directory(false); return say(null, b.textContent); }
      const p = r.root.position;
      me.yaw = Math.atan2(me.at.x - p.x, me.at.z - p.z);
      me.pitch = -.08;
      directory(false);
      say(null, r.name + ' · ' + WHERE(r));
    };
    return b;
  }));
  $('empty').hidden = roster.length > 0;
  select(selected);
}
$('close-dir').onclick = () => directory(false);
$('browse').onclick = () => directory(true);

function updateBar() {
  const bar = $('bar');
  if (!meeting || mode !== 'walk' || blocked()) { bar.hidden = true; return; }
  const group = crew.filter(r => r.spot != null);
  if (!group.length) { meeting = null; bar.hidden = true; return; }
  if (group.some(r => r.mode !== 'meet')) { bar.hidden = true; return; }
  meeting.turn %= group.length;
  const r = group[meeting.turn];
  const title = r.name + ' / ' + r.task + ' · Speaker ' + (meeting.turn + 1) + ' of ' + group.length;
  if (bar.hidden) pauseInput();
  if (bar.hidden || $('speaker').textContent !== title) $('speaker').textContent = title;
  bar.hidden = false;
  if (meeting.speaker !== r || meeting.id !== r.real.id) { meeting.id = r.real.id; meeting.speaker = r; say(r, r.real.summary || 'Summary unknown.', false, 'From its last update'); }
}
function discuss(k) {
  const r = meeting?.speaker;
  if (!r?.real || r.real.id !== meeting.id || r.mode !== 'meet') return;
  if (k === 'q' || k === 'r') {
    const count = crew.filter(c => c.mode === 'meet').length;
    meeting.turn = (meeting.turn + count + (k === 'q' ? -1 : 1)) % count;
    updateBar(); return;
  }
  const prompts = {
    1: 'Stand-up: in two sentences, what did you finish and what are you doing next?',
    2: 'Stand-up: what is blocking you, if anything?',
    3: 'Stand-up: what should someone review in your latest change?',
  };
  let text = prompts[k];
  if (k === '4') text = window.prompt('Challenge everyone')?.trim();
  if (k === '5') {
    const praise = window.prompt('Praise everyone (optional text)');
    if (praise !== null) text = ('The owner praised your work: ' + praise).trim();
  }
  if (!text) return;
  const current = round = { ids: [], total: roster.length, failed: 0 };
  $('answer-count').textContent = '0 of ' + current.total + ' answered';
  roster.forEach(async agent => {
    const id = await relay(agent, text, true);
    if (id) current.ids.push(id);
    else current.failed++;
  });
}
new ResizeObserver(() => {
  $('line').style.setProperty('--bar-clearance', ($('bar').offsetHeight + 20) + 'px');
}).observe($('bar'));
$('end').onclick = callMeeting;
for (const b of $('bar').querySelectorAll('[data-key]')) b.onclick = () => discuss(b.dataset.key);

let last = performance.now(); renderer.setAnimationLoop(now => { const dt = Math.min(.05, Math.max(0, now - last) / 1000); last = now; tick(dt); renderer.render(scene, camera); });
setMode(sessionStorage.getItem('preview-mode') === 'list' ? 'list' : 'intro'); window.preview = { openTalk, sendTalk, closeTalk, crew, me, held, setMode, show, swing, strike, callMeeting, inspect, renderer, camera, get meeting() { return meeting; } };
poll(); setInterval(poll, 5000);
let stamp; setInterval(async () => { try { const now = (await Promise.all(['index.html', 'main.js', 'world.js', 'robot.js', 'clips.js', 'sound.js'].map(f => fetch(f, { method: 'HEAD' })))).map(r => r.headers.get('last-modified')).join(); if (stamp && now !== stamp) { sessionStorage.setItem('preview-mode', mode); location.reload(); } stamp = now; } catch { /* the server is restarting */ } }, 1500);
