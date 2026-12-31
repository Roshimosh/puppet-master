// SPIKE. A throwaway preview with sample robots. No agent is connected, and this is not product code.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { M, mat, add, box, cyl, ball, BOUNDS, DESKS, SOLID, SCREENS, buildRoom, buildStation } from './world.js';
import { Robot } from './robot.js';
import { STUCK_LOOP, BALL_RELEASE } from './clips.js';
import { startSound, setMuted, listen, sfx, speak } from './sound.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), $ = id => document.getElementById(id), pick = a => a[Math.floor(Math.random() * a.length)];
const renderer = new THREE.WebGLRenderer({ antialias: true }); renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5)); renderer.shadowMap.enabled = true; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .95; document.body.prepend(renderer.domElement);
const view = renderer.domElement, scene = new THREE.Scene(); scene.background = new THREE.Color('#0c0e12'); scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture; scene.environmentIntensity = .42;
const camera = new THREE.PerspectiveCamera(68, 1, .04, 60); camera.rotation.order = 'YXZ'; scene.add(camera);
scene.add(new THREE.HemisphereLight('#f3f5ff', '#4a4a86', 1.25)); const lamp = new THREE.DirectionalLight('#fff6e6', 2); lamp.position.set(1, 12, 2.5); lamp.target.position.set(3, 0, 0); scene.add(lamp, lamp.target); lamp.castShadow = true; lamp.shadow.mapSize.set(2048, 2048); lamp.shadow.radius = 6; lamp.shadow.bias = -.0005; lamp.shadow.normalBias = .03; Object.assign(lamp.shadow.camera, { left: -11.5, right: 11.5, top: 7, bottom: -7, far: 20 });
buildRoom(scene);

const PEOPLE = [['Nora', 'Login tests', 'work'], ['Otis', 'Search page', 'stuck'], ['Mabel', 'Data import', 'work'], ['Felix', 'Release notes', 'sit'], ['Ingrid', 'Error logs', 'work'], ['Hugo', 'Payment form', 'sit'], ['Priya', 'Image upload', 'celebrate'], ['Sol', 'Settings page', 'work']];
const LABEL = { work: 'Working', stuck: 'Stuck', sit: 'Idle', celebrate: 'Finished', dazed: 'Dazed', walk: 'Walking', stand: 'In a meeting' };
const DETAIL = { work: 'Writing the next test. Two of five are done.', stuck: 'The same command has failed four times in a row.', sit: 'Waiting for a task.', celebrate: 'All five tests pass.' };
const OUCH = ['Ow! That is going in my log!', 'Hey! I was mid-thought!', 'Rude. I am opening a ticket about you.', 'My warranty does not cover this!', 'I just calibrated that!'];
const DOWN = ['I can see the ceiling from here.', 'Telling the other robots about this.', 'That is my good antenna!', 'Restarting. Thanks for that.'];
const TALK = { work: 'Two tests done, three to go.', stuck: 'Same error, fourth time. I am completely fine.', sit: 'Ready when you are.', celebrate: 'All green! Did you see that?', stand: 'I would rather be working.' };
const EXCUSES = ['It was failing when I got here.', 'I saw Otis near the test folder.', 'Deleted is a strong word.', 'Technically, it is not failing any more.'];
const crew = PEOPLE.map(([name, task, state], i) => { const r = new Robot(scene, i), d = DESKS[i]; Object.assign(r, { name, task, state, desk: d, mode: 'desk', ...buildStation(scene, d, name, task), roll: V(), rollV: V(), spin: 0, spinV: 0, path: [] }); r.pos.set(d.x, 0, d.z); r.yaw = d.yaw; r.play(state, i * 1.37); return r; });

// Paper balls, bolts and confetti
const paper = new THREE.IcosahedronGeometry(.07, 1); crew.forEach(r => { r.held = add(scene, paper, M.paper); r.balls = [0, 1, 2, 3].map(() => add(scene, paper, M.paper)); });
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
const bat = makeBat(); bat.position.set(0, -.02, -.055); bat.rotation.set(-.95, 0, -.55); right.add(bat); const spare = makeBat(); spare.position.set(-.35, 1.95, BOUNDS.z - .2); spare.rotation.z = -Math.PI / 2; scene.add(spare);

// Player
const me = { at: V(0, 0, 4.9), v: V(), yaw: 0, pitch: -.06, step: 0, weapon: 0, swing: 0, side: 1, struck: true, shake: 0, swayX: 0, swayY: 0, kick: 0 }, held = new Set();
let mode = 'intro', speed = 1, freeze = 0, target = null, inspecting = null, hero = crew[0], meeting = null, muted = false, lineUntil = 0;
const orbit = new OrbitControls(camera, view); orbit.enablePan = false; orbit.minDistance = 1.8; orbit.maxDistance = 4.2; orbit.maxPolarAngle = 1.6; orbit.enabled = false;
function say(r, text) { $('line').hidden = false; $('line-name').textContent = r ? r.name : 'You'; $('line-text').textContent = text; lineUntil = performance.now() + 3200; if (r) speak(text, r.i); }
function keepOut(p, r, v) { // Keep a circle out of the furniture and inside the rooms.
  for (const [x0, x1, z0, z1] of SOLID) { const cx = Math.max(x0, Math.min(x1, p.x)), cz = Math.max(z0, Math.min(z1, p.z)), dx = p.x - cx, dz = p.z - cz, d = Math.hypot(dx, dz); if (d >= r) continue;
    if (d > 0) { p.x = cx + dx / d * r; p.z = cz + dz / d * r; if (v) { const n = (v.x * dx + v.z * dz) / d; if (n < 0) { v.x -= 1.5 * n * dx / d; v.z -= 1.5 * n * dz / d; } } } else { const out = [[p.x - x0, -1, 0], [x1 - p.x, 1, 0], [p.z - z0, 0, -1], [z1 - p.z, 0, 1]].sort((a, b) => a[0] - b[0])[0]; p.x += out[1] * (out[0] + r); p.z += out[2] * (out[0] + r); } }
  const meet = p.x > BOUNDS.x, lx = meet ? BOUNDS.meetX : 99, lz = (meet ? BOUNDS.meetZ : BOUNDS.z) - r; if (p.x < -BOUNDS.x + r) { p.x = -BOUNDS.x + r; if (v) v.x *= -.4; } if (p.x > lx - r) { p.x = lx - r; if (v) v.x *= -.4; } if (Math.abs(p.z) > lz) { p.z = Math.sign(p.z) * lz; if (v) v.z *= -.4; }
}
function strike(r, power, dir) {
  const at = r.head.getWorldPosition(V()).add(V(0, .25, 0)); me.shake = power ? 1 : .55; freeze = power ? .075 : .045; if (inspecting) inspect(null); r.path = []; r.after = null;
  if (power) { sfx.bat(at); r.rise = null; if (r.body) { r.body.v.add(dir.clone().multiplyScalar(4)).add(V(0, 2.5, 0)); r.body.w.add(V(dir.z * 8, 2, -dir.x * 8)); r.body.time = 0; } else r.knock(dir.clone().multiplyScalar(4.4).add(V(0, 3.1, 0)), V(dir.z * 7.5, (Math.random() - .5) * 8, -dir.x * 7.5)); burst(at, dir, 11); r.mode = 'down'; r.spoken = false; r.rollV.copy(dir).multiplyScalar(2.2); r.spinV = 9; }
  else { sfx.punch(at); burst(at, dir, 3); say(r, pick(OUCH)); if (r.mode === 'desk') { r.play('dazed'); r.spinV += 3.5; r.rollV.addScaledVector(dir, .7); } }
}
function walk(r, points, after) { r.path = points.map(([x, z]) => V(x, 0, z)); r.after = after; r.mode = 'walk'; r.play('walk'); }
const aisle = r => Math.sign(r.desk.z) * 2.35;
function home(r) { const inside = r.pos.x > BOUNDS.x, s = Math.sign(r.pos.z) || 1, z = aisle(r); walk(r, [...(inside ? [[r.pos.x, s * 2.85], [8.2, s * 2.85], [8.2, 0], [6.7, 0], [6.7, z], [r.desk.x, z]] : Math.abs(r.pos.x - r.desk.x) > 1.4 ? [[r.pos.x, z], [r.desk.x, z]] : []), [r.desk.x, r.desk.z + Math.sign(r.desk.z) * .3]], () => { r.mode = 'sitting'; r.hop = { t: 0, x: r.pos.x, z: r.pos.z, yaw: r.yaw }; r.play(r.state); }); }
const SPOTS = [-1.65, -.55, .55, 1.65];
function toMeeting(r) { const used = crew.filter(o => o.spot != null).map(o => o.spot), spot = [0, 1, 2, 3].find(s => !used.includes(s)); if (spot == null) return false; r.spot = spot; const z = aisle(r), q = SPOTS[spot], s = Math.sign(q); walk(r, [[r.desk.x, z], [6.7, z], [6.7, 0], [8.2, 0], [8.2, s * 2.85], [11.95, s * 2.85], [11.95, q]], () => { r.mode = 'meet'; r.play('stand'); }); return true; }
function callMeeting() {
  if (meeting) { crew.filter(r => r.spot != null).forEach((r, i) => { r.spot = null; if (r.mode === 'meet' || r.mode === 'walk') setTimeout(() => home(r), i * 350); }); meeting = null; return say(null, 'Back to your desks.'); }
  const free = crew.filter(r => r.mode === 'desk').slice(0, 4 - crew.filter(r => r.spot != null).length); free.forEach((r, i) => { r.spot ??= null; setTimeout(() => r.mode === 'desk' && toMeeting(r), i * 450); }); meeting = { asked: false, turn: 0, next: 0 }; say(null, 'Everybody in the meeting room.');
}
function inspect(r) { inspecting = r; $('inspect').hidden = !r; if (!r) return; sfx.panel(); $('i-title').textContent = `${r.name} / ${r.task}`; $('i-state').textContent = LABEL[r.state]; $('i-state').dataset.state = r.state; $('i-text').textContent = DETAIL[r.state]; const c = $('i-screen').getContext('2d'); c.drawImage(SCREENS[r.state].map.image, 0, 0, 500, 288); }

// Animation list: each animation by name on one robot
const LIST = [['Idle', 'sit'], ['Working', 'work'], ['Stuck', 'stuck'], ['Punched', 'dazed'], ['Hit with the bat', 'bat'], ['Walking', 'walk'], ['Finished', 'celebrate']];
function show(id) {
  document.querySelectorAll('#clips button').forEach(b => b.setAttribute('aria-pressed', b.dataset.id === id)); const r = hero, d = r.desk; Object.assign(r, { body: null, rise: null, path: [], mode: 'desk', spot: null, showing: id }); r.pos.set(d.x, 0, d.z); r.yaw = d.yaw; r.roll.set(0, 0, 0); r.rollV.set(0, 0, 0); r.spin = r.spinV = 0;
  if (['sit', 'work', 'stuck', 'celebrate'].includes(id)) { r.state = id; r.play(id); } else { r.state = 'work'; r.play('work'); if (id === 'walk') { const loop = () => walk(r, [[-4.7, 2.5], [-1.5, 2.5], [-1.5, 3.6], [-4.7, 3.6]], loop); loop(); } else setTimeout(() => { if (mode === 'list' && r.showing === id) strike(r, id === 'bat' ? 1 : 0, V(.35, 0, .94)); }, 650); }
}
function setMode(m) {
  mode = m; document.body.dataset.mode = m; orbit.enabled = m === 'list'; hands.visible = m !== 'list'; inspect(null); held.clear(); camera.fov = innerWidth < innerHeight ? 78 : m === 'list' ? 48 : 68; camera.updateProjectionMatrix();
  if (m === 'list') { if (document.pointerLockElement) document.exitPointerLock(); const d = hero.desk; camera.position.set(d.x - 2.05, 2.2, d.z - 1.45); orbit.target.set(d.x, 1.2, d.z); orbit.update(); show('work'); }
  if (m === 'walk') { hero.showing = null; if (hero.mode === 'walk') home(hero); startSound(); try { view.requestPointerLock?.()?.catch?.(() => {}); } catch { /* dragging still works */ } }
}
LIST.forEach(([name, id]) => { const b = document.createElement('button'); b.textContent = name; b.dataset.id = id; b.onclick = () => { startSound(); show(id); }; $('clips').append(b); });
[1, .5, .25].forEach(v => { const b = document.createElement('button'); b.textContent = `${v}×`; b.ariaLabel = `Speed ${v}`; b.setAttribute('aria-pressed', v === 1); b.onclick = () => { speed = v; for (const o of $('speeds').children) o.setAttribute('aria-pressed', o === b); }; $('speeds').append(b); });
$('enter').onclick = $('to-walk').onclick = () => { speed = 1; [...$('speeds').children].forEach((o, i) => o.setAttribute('aria-pressed', !i)); setMode('walk'); }; $('to-list').onclick = $('list2').onclick = () => { startSound(); setMode('list'); }; $('mute').onclick = () => { muted = !muted; setMuted(muted); $('mute').textContent = muted ? 'Sound off' : 'Sound on'; };
let dragging = false, moved = 0;
view.addEventListener('mousedown', () => { if (mode !== 'walk') return; dragging = true; moved = 0; if (document.pointerLockElement === view) swing(); }); addEventListener('mouseup', () => { if (dragging && moved < 5 && document.pointerLockElement !== view) { swing(); try { view.requestPointerLock?.()?.catch?.(() => {}); } catch { /* dragging still works */ } } dragging = false; });
addEventListener('mousemove', e => { if (mode !== 'walk' || !(document.pointerLockElement === view || dragging)) return; moved += Math.abs(e.movementX) + Math.abs(e.movementY); me.yaw -= e.movementX * .0023; me.pitch = Math.max(-1.3, Math.min(1.2, me.pitch - e.movementY * .0023)); me.swayX += e.movementX * .0005; me.swayY += e.movementY * .0005; });
function swing() { if (me.swing > 0 || inspecting) return; me.swing = me.weapon ? .5 : .34; me.total = me.swing; me.struck = false; me.side *= -1; if (me.weapon) me.side = 1; sfx.swing(me.weapon); }
const facing = () => V(-Math.sin(me.yaw), 0, -Math.cos(me.yaw));
function nearest(reach, cone) { const f = facing(); let best = null, score = reach; for (const r of crew) { const p = r.root.position, d = V(p.x - me.at.x, 0, p.z - me.at.z), l = d.length(); if (l < score && d.divideScalar(l || 1).dot(f) > cone) { best = r; score = l; } } return best; }
const atPodium = () => Math.hypot(me.at.x - 8.9, me.at.z) < 2.4;
addEventListener('keydown', e => { if (mode !== 'walk' || e.metaKey || e.ctrlKey || e.altKey) return; const k = e.key.toLowerCase(); held.add(k); if (k.startsWith('arrow') || k === ' ') e.preventDefault(); if (e.repeat) return; if (k === '1') me.weapon = 0; if (k === '2') me.weapon = 1; if (k === 'm') $('mute').click(); if (k === 'l') setMode('list');
  if (k === 'e') { if (inspecting) inspect(null); else if (atPodium()) callMeeting(); else if (target && LABEL[target.state]) inspect(target); } if (k === 'f' && target && !target.body) say(target, TALK[target.mode === 'meet' ? 'stand' : target.state]); if (k === 'c' && target?.mode === 'desk') { if (toMeeting(target)) { meeting ??= { asked: false, turn: 0, next: 0 }; say(target, 'On my way.'); } } });
addEventListener('keyup', e => held.delete(e.key.toLowerCase())); addEventListener('blur', () => held.clear());

function stepPlayer(dt) {
  const f = facing(), s = V(-f.z, 0, f.x), go = V(), on = (...k) => k.some(x => held.has(x)); if (!inspecting) { if (on('w', 'arrowup')) go.add(f); if (on('s', 'arrowdown')) go.sub(f); if (on('d', 'arrowright')) go.add(s); if (on('a', 'arrowleft')) go.sub(s); } if (go.lengthSq()) go.normalize().multiplyScalar(on('shift') ? 5.4 : 3.3);
  me.v.lerp(go, 1 - Math.exp(-(go.lengthSq() ? 9 : 7) * dt)); me.at.addScaledVector(me.v, dt); keepOut(me.at, .32); for (const r of crew) if (!r.body) { const dx = me.at.x - r.root.position.x, dz = me.at.z - r.root.position.z, l = Math.hypot(dx, dz); if (l < .62 && l > 0) { me.at.x += dx / l * (.62 - l); me.at.z += dz / l * (.62 - l); } }
  const pace = me.v.length(), before = Math.floor(me.step); me.step += pace * dt / 1.55; if (Math.floor(me.step) !== before && pace > .5) sfx.step(); const bob = Math.min(1, pace / 3), a = me.step * Math.PI * 2; me.shake *= Math.exp(-7 * dt); me.kick *= Math.exp(-9 * dt); const j = () => (Math.random() - .5) * me.shake * .035;
  camera.position.set(me.at.x + j(), 1.86 + Math.sin(a) * .028 * bob + j(), me.at.z + j()); camera.rotation.set(me.pitch + j(), me.yaw + j(), -me.v.dot(s) * .004 + j()); me.swayX *= Math.exp(-9 * dt); me.swayY *= Math.exp(-9 * dt);
  hands.position.set(-me.swayX * .5 + Math.cos(a / 2) * .012 * bob, me.swayY * .5 - Math.abs(Math.sin(a / 2)) * .014 * bob, 0);
  left.position.set(-.25, -.23, -.46); left.rotation.set(.35, -.35, .35); right.position.set(.25, -.23, -.46); right.rotation.set(.35, .35, -.35); bat.visible = !!me.weapon; spare.visible = !me.weapon;
  if (me.swing > 0) { me.swing -= dt; const u = 1 - Math.max(0, me.swing) / me.total, ease = v => v * v * (3 - 2 * v), seg = (a0, b0) => ease(Math.min(1, Math.max(0, (u - a0) / (b0 - a0))));
    if (me.weapon) { const wind = seg(0, .22) - seg(.22, .44), hit = seg(.22, .46) * (1 - seg(.62, 1)); right.position.x += .1 * wind - .34 * hit; right.position.y += .16 * wind + .12 * hit; right.position.z -= .2 * hit; right.rotation.y += -.5 * wind + 1.1 * hit; right.rotation.z += -.7 * wind + 1.35 * hit; right.rotation.x -= .5 * hit; camera.rotation.y += .035 * wind - .05 * hit; camera.rotation.z += .05 * hit; }
    else { const h = me.side > 0 ? right : left, wind = seg(0, .2) - seg(.2, .42), hit = seg(.2, .42) * (1 - seg(.5, 1)); h.position.z += .1 * wind - .36 * hit; h.position.x -= me.side * .2 * hit; h.position.y += .15 * hit; h.rotation.x -= .35 * hit; camera.rotation.z += me.side * .02 * hit; }
    if (!me.struck && u > .42) { me.struck = true; const r = nearest(me.weapon ? 2.5 : 2.1, .72); if (r) strike(r, me.weapon, r.root.position.clone().sub(me.at).setY(0).normalize().lerp(V(-f.z, 0, f.x).multiplyScalar(-1), me.weapon ? .35 : 0).normalize()); } }
  target = nearest(2.7, .8); const podium = atPodium(), p = $('prompt'); p.hidden = !!inspecting || !(podium || target); if (podium) { $('p-name').textContent = meeting ? 'The meeting is running' : 'Call a meeting'; $('p-keys').textContent = meeting ? 'E  Send everyone back' : 'E  Call four robots in'; } else if (target) { $('p-name').textContent = `${target.name} / ${target.task} · ${target.body ? 'Down' : LABEL[target.mode === 'desk' ? target.clip : target.mode === 'meet' ? 'stand' : 'walk']}`; $('p-keys').textContent = `E  Inspect    F  Talk${target.mode === 'desk' ? '    C  Invite to meeting' : ''}`; }
}
function stepRobot(r, dt) {
  if (r.body) { r.physics(dt, (p, v) => keepOut(p, .42, v), (at, v) => { if (performance.now() - (r.lastThud || 0) > 90) { r.lastThud = performance.now(); sfx.thud(at.clone(), v); } }); if (r.body.time > 1.5 && !r.spoken) { r.spoken = true; say(r, pick(DOWN)); } if (r.body.time > 3) { r.recover(); r.mode = 'up'; } }
  else if (r.rise) { r.rising(dt); if (!r.rise) { r.spot = null; home(r); } }
  else {
    if (r.mode === 'walk') { const p = r.path[0]; if (!p) { const f = r.after; r.after = null; if (f) f(); } else { const d = p.clone().sub(r.pos), l = d.length(), go = 1.55 * dt; let turn = Math.atan2(d.x, d.z) - r.yaw; turn = Math.atan2(Math.sin(turn), Math.cos(turn)); r.yaw += turn * (1 - Math.exp(-9 * dt)); if (l <= go) { r.pos.copy(p); r.path.shift(); } else r.pos.addScaledVector(d, go / l); } }
    if (r.mode === 'meet') { let turn = -Math.PI / 2 - r.yaw; turn = Math.atan2(Math.sin(turn), Math.cos(turn)); r.yaw += turn * (1 - Math.exp(-6 * dt)); }
    if (r.mode === 'sitting') { const h = r.hop; h.t += dt / .6; const v = Math.min(1, h.t); let turn = r.desk.yaw - h.yaw; turn = Math.atan2(Math.sin(turn), Math.cos(turn)); r.pos.set(h.x + (r.desk.x - h.x) * v, 0, h.z + (r.desk.z - h.z) * v); r.yaw = h.yaw + turn * v; if (v >= 1) { r.mode = 'desk'; r.yaw = r.desk.yaw; } }
    if (r.mode === 'desk') { const c = r.chair, rest = r.state === 'sit' ? 1.15 * (r.i % 2 ? 1 : -1) : r.state === 'celebrate' ? .7 : 0; r.spinV += ((rest - r.spin) * 26 - r.spinV * 5) * dt; r.pos.set(r.desk.x + r.roll.x, 0, r.desk.z + r.roll.z); r.yaw = r.desk.yaw + r.spin; if (r.clip === 'dazed' && r.t > 2.2) r.play(r.state); }
    const old = r.t; r.scripted(dt); if (r.mode === 'sitting') r.root.position.y += Math.sin(Math.min(1, r.hop.t) * Math.PI) * .32;
    if (r.mode === 'desk') { const at = r.root.position; if (r.clip === 'work' && r.t % 2 < 1.6 && Math.floor(r.t * 5) !== Math.floor(old * 5)) sfx.key(at); if (r.clip === 'stuck') { const u = r.t % STUCK_LOOP, w = old % STUCK_LOOP; if (u < .96 && Math.floor(u / .32) !== Math.floor(w / .32)) sfx.key(at); if (u > .98 && w <= .98) sfx.error(at); } if (r.clip === 'celebrate' && r.t % 4.8 > .62 && old % 4.8 <= .62) sfx.cheer(at); }
  }
  if (r.mode !== 'desk') r.spinV += ((0 - r.spin) * (r.mode === 'sitting' ? 60 : 2) - r.spinV * 3) * dt; r.spin += r.spinV * dt; r.rollV.addScaledVector(r.roll, -(r.mode === 'desk' || r.mode === 'sitting' ? 34 : 3) * dt).multiplyScalar(Math.exp(-4 * dt)); r.roll.addScaledVector(r.rollV, dt).clampLength(0, .7); const back = r.desk.yaw ? -1 : 1; r.chair.position.set(r.roll.x * back, 0, r.roll.z * back); r.chair.rotation.y = r.spin; r.screen.material = SCREENS[r.state];
  const s = r.body || r.mode !== 'desk' ? {} : r.sample; r.held.visible = !!s.ballInHand; if (r.held.visible) r.ends[1].getWorldPosition(r.held.position).add(V(0, .06, 0));
  r.balls.forEach((m, i) => { const a = r.state === 'stuck' && r.mode === 'desk' && s.throws != null ? s.throws - (i * STUCK_LOOP + BALL_RELEASE) : -1; if (a <= 0) { if (r.state !== 'stuck') m.visible = false; else if (i * STUCK_LOOP + BALL_RELEASE > (s.throws ?? 99)) m.visible = false; return; } m.visible = true; const u = Math.min(1, a / .6), q = back; m.position.set(r.desk.x + q * (-.42 - u * (.35 + rand(i) * .5)), 1.6 + (.07 - 1.6) * u + Math.sin(u * Math.PI) * .55, r.desk.z + q * (-.05 - u * (.7 + rand(i + 9) * .7))); m.rotation.set(u * 9 + i, u * 6, i); });
}
function stepProps(dt) {
  for (const b of bolts) if (b.life > 0) { b.life -= dt; b.v.y -= 10 * dt; b.m.position.addScaledVector(b.v, dt); if (b.m.position.y < .02) { b.m.position.y = .02; if (b.v.y < -.8) sfx.bolt(b.m.position); b.v.y *= -.38; b.v.x *= .6; b.v.z *= .6; if (Math.abs(b.v.y) < .3) b.v.y = 0; } b.m.rotation.x += b.v.length() * dt * 5; b.m.rotation.z += b.v.length() * dt * 4; b.m.scale.setScalar(Math.min(1, b.life)); if (b.life <= 0) b.m.visible = false; }
  const r = crew.filter(c => c.clip === 'celebrate' && c.mode === 'desk').sort((a, b) => a.pos.distanceToSquared(camera.position) - b.pos.distanceToSquared(camera.position))[0]; confetti.visible = !!r; if (r) { const t = r.t % 4.8; for (let i = 0; i < COUNT; i++) { const a = t - (i % 2 ? .62 : 2.7), x = i % 4 < 2 ? 1 : -1, f = Math.max(0, a), d = (1 - Math.exp(-1.6 * f)) / 1.6, y = 1 + (2.6 + rand(i + 300) * 1.6) * d - .95 * (f - d), low = y < .012; dummy.position.set(r.desk.x + x * .8 - x * (.4 + rand(i) * 1.5) * d, low ? .012 : y, r.desk.z + (rand(i + 600) - .5) * 1.8 * d); dummy.rotation.set(low ? 0 : f * (3 + rand(i) * 5), rand(i) * 6, 0); dummy.scale.setScalar(a > 0 ? 1 : 0); dummy.updateMatrix(); confetti.setMatrixAt(i, dummy.matrix); } confetti.instanceMatrix.needsUpdate = true; }
  SCREENS.work.map.offset.y -= dt * .06;
  if (meeting && mode === 'walk') { const here = crew.filter(c => c.mode === 'meet'), coming = crew.filter(c => c.spot != null); meeting.next -= dt; if (here.length && here.length === coming.length && meeting.next <= 0) { if (!meeting.asked) { meeting.asked = true; say(null, 'Who deleted the failing test?'); meeting.next = 2.6; } else if (meeting.turn < here.length) { say(here[meeting.turn], EXCUSES[here[meeting.turn].spot]); meeting.turn++; meeting.next = 3.4; } } else if (!coming.length && meeting.next < -4) meeting = null; }
}
function size() { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.fov = innerWidth < innerHeight ? 78 : mode === 'list' ? 48 : 68; camera.updateProjectionMatrix(); } size(); addEventListener('resize', size);
const look = V();
function tick(dt) { if (freeze > 0) { freeze -= dt; dt *= .06; } dt *= speed; crew.forEach(r => stepRobot(r, dt)); stepProps(dt); if (mode === 'walk') stepPlayer(dt); else if (mode === 'list') { const p = hero.root.position; look.set(p.x, Math.max(.55, Math.min(1.7, p.y + .45)), p.z); const d = look.sub(orbit.target).multiplyScalar(1 - Math.exp(-6 * dt)); orbit.target.add(d); if (hero.showing === 'walk') camera.position.addScaledVector(d, .6); orbit.update(); } else { me.yaw = Math.sin(performance.now() / 9000) * .25; stepPlayer(dt); $('prompt').hidden = true; } listen(camera.position, camera.getWorldDirection(V())); if (performance.now() > lineUntil) $('line').hidden = true; }
let last = performance.now(); renderer.setAnimationLoop(now => { const dt = Math.min(.05, Math.max(0, now - last) / 1000); last = now; tick(dt); renderer.render(scene, camera); });
setMode(sessionStorage.getItem('preview-mode') === 'list' ? 'list' : 'intro'); window.preview = { crew, me, held, setMode, show, swing, strike, callMeeting, inspect, renderer, camera, get meeting() { return meeting; } };
let stamp; setInterval(async () => { try { const now = (await Promise.all(['index.html', 'main.js', 'world.js', 'robot.js', 'clips.js', 'sound.js'].map(f => fetch(f, { method: 'HEAD' })))).map(r => r.headers.get('last-modified')).join(); if (stamp && now !== stamp) { sessionStorage.setItem('preview-mode', mode); location.reload(); } stamp = now; } catch { /* the server is restarting */ } }, 1500);
