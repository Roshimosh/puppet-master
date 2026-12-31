// SPIKE. The room, drawn from simple shapes. Units are metres.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export const mat = (color, roughness = .7, metalness = 0) => new THREE.MeshStandardMaterial({ color, roughness, metalness });
export const M = {
  carpet: mat('#3a3fc0', 1), wall: mat('#e6e6e2', .9), trim: mat('#15181d', .6), navy: mat('#14234a', .85), slat: mat('#c08a58', .65), oak: mat('#d3a06a', .55),
  mint: mat('#58b795', .95), orange: mat('#e08a4a', .95), cabinet: mat('#eceae4', .5), panel: mat('#33434a', .95), panelEdge: mat('#1c262b', .6), black: mat('#17191d', .45),
  ceiling: mat('#3b3a3c', .95), steel: mat('#59666c', .4, .5), chair: mat('#1f2f55', .8), leaf: mat('#4f9a4a', .7), pot: mat('#e8e4da', .6), coral: mat('#dd5a3c', .7), cream: mat('#f4ecd8', .8), key: mat('#dfe3e2', .6),
  lamp: new THREE.MeshBasicMaterial({ color: '#ffffff' }), glass: new THREE.MeshStandardMaterial({ color: '#9fc3c4', transparent: true, opacity: .16, roughness: .1 }),
  shell: mat('#f0b02c', .32), light: mat('#fbf1d6', .45), dark: mat('#1d2a31', .5), hose: mat('#3b4c52', .6), red: mat('#d6452f', .4), paper: mat('#fffaf0', .95), bolt: mat('#aab4b8', .3, .8), glove: mat('#2b333c', .6), sleeve: mat('#151a24', .8), gold: mat('#d8a24a', .4, .3),
};
const cache = new Map(), once = (key, make) => cache.get(key) ?? cache.set(key, make()).get(key);
export const box = (w, h, d, r = .02) => once(`b${[w, h, d, r]}`, () => r ? new RoundedBoxGeometry(w, h, d, 2, Math.min(r, w / 2.01, h / 2.01, d / 2.01)) : new THREE.BoxGeometry(w, h, d));
export const cyl = (a, b, h, n = 18) => once(`c${[a, b, h, n]}`, () => new THREE.CylinderGeometry(a, b, h, n));
export const ball = r => once(`s${r}`, () => new THREE.SphereGeometry(r, 22, 16));
export function add(parent, geometry, material, x = 0, y = 0, z = 0) { const m = new THREE.Mesh(geometry, material); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; parent.add(m); return m; }
/** Merge everything that never moves, one mesh per material. */
export function bake(group) {
  group.updateMatrixWorld(true); const sets = new Map(), rest = [];
  group.traverse(o => { if (!o.isMesh) return; if (o.material.map || o.material.transparent) return rest.push(o); const g = (o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone()).applyMatrix4(o.matrixWorld); if (!sets.has(o.material)) sets.set(o.material, []); sets.get(o.material).push(g); });
  const out = new THREE.Group(); for (const o of rest) { o.matrixWorld.decompose(o.position, o.quaternion, o.scale); } rest.forEach(o => out.add(o));
  for (const [m, list] of sets) { const mesh = add(out, mergeGeometries(list), m); if (m === M.ceiling || m === M.lamp) mesh.castShadow = false; } return out;
}
export function picture(w, h, paint, unlit = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); paint(g, w, h); const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  return unlit ? new THREE.MeshBasicMaterial({ map }) : new THREE.MeshStandardMaterial({ map, roughness: .9 });
}
const FONT = '"Avenir Next","Segoe UI",system-ui,sans-serif';
export const sign = (lines, bg = '#101317', fg = '#eef0ea') => picture(768, 256, (g, w, h) => {
  g.fillStyle = bg; g.fillRect(0, 0, w, h); g.fillStyle = '#d8a24a'; g.fillRect(28, 44, 8, h - 88); g.fillStyle = fg; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.font = `600 84px ${FONT}`; g.fillText(lines[0], w / 2, lines[1] ? 92 : h / 2); if (lines[1]) { g.font = `500 54px ${FONT}`; g.fillText(lines[1], w / 2, 178); } });
const plane = (parent, w, h, m, x, y, z, ry = 0) => { const p = add(parent, once(`p${w},${h}`, () => new THREE.PlaneGeometry(w, h)), m, x, y, z); p.rotation.y = ry; p.castShadow = false; return p; };

const art = [
  (g, w, h) => { const s = g.createLinearGradient(0, 0, 0, h); s.addColorStop(0, '#2a1036'); s.addColorStop(.6, '#e2632f'); s.addColorStop(1, '#ffd27a'); g.fillStyle = s; g.fillRect(0, 0, w, h); g.fillStyle = '#fff0b8'; g.beginPath(); g.arc(w * .62, h * .62, 58, 0, 7); g.fill(); g.fillStyle = '#1b0d1c'; for (let i = 0; i < 7; i++) { g.beginPath(); g.moveTo(i * 90 - 70, h); g.lineTo(i * 90, h * (.62 + .1 * Math.sin(i * 2))); g.lineTo(i * 90 + 90, h); g.fill(); } },
  (g, w, h) => { g.fillStyle = '#12082c'; g.fillRect(0, 0, w, h); g.lineWidth = 5; for (let i = 0; i < 16; i++) { g.strokeStyle = `hsl(${265 + i * 5} 85% ${35 + i * 2.5}%)`; g.beginPath(); g.ellipse(w / 2, h / 2, 14 + i * 13, 7 + i * 9, i * .22, 0, 5.4); g.stroke(); } },
  (g, w, h) => { g.fillStyle = '#0f3c42'; g.fillRect(0, 0, w, h); for (let i = 0; i < 70; i++) { g.fillStyle = `hsl(${120 + i % 5 * 14} 45% ${18 + i % 7 * 5}%)`; g.save(); g.translate((i * 97) % w, h - (i * 53) % (h * .8)); g.rotate(i); g.beginPath(); g.ellipse(0, 0, 58, 15, 0, 0, 7); g.fill(); g.restore(); } g.fillStyle = '#f7b23b'; g.beginPath(); g.arc(w * .7, h * .28, 34, 0, 7); g.fill(); },
  (g, w, h) => { g.fillStyle = '#a9c4d4'; g.fillRect(0, 0, w, h); for (let l = 0; l < 4; l++) { g.fillStyle = ['#7fa0b4', '#56798f', '#34566c', '#eef4f5'][l]; g.beginPath(); g.moveTo(0, h); for (let x = 0; x <= w; x += 16) g.lineTo(x, h * (.42 + l * .15) + Math.sin(x * .02 * (l + 1) + l * 2) * 24); g.lineTo(w, h); g.fill(); } },
];
export const BOUNDS = { x: 7.5, z: 6, meetX: 13.5, meetZ: 3.6, door: .95 };
export const DESKS = [[-4.7, 1.3, 1], [-2.2, 1.3, 1], [2.2, 1.3, 1], [4.7, 1.3, 1], [-4.7, -1.3, 0], [-2.2, -1.3, 0], [2.2, -1.3, 0], [4.7, -1.3, 0]].map(([x, z, back]) => ({ x, z, yaw: back ? Math.PI : 0 }));
export const SOLID = [[-6.05, -.95, -.92, .92], [.95, 6.05, -.92, .92], [7.35, 7.65, -6, -.95], [7.35, 7.65, .95, 6], [9.9, 11.3, -2.2, 2.2], [8.65, 9.15, -.55, .55], [-7.5, -6.9, -5, 5], [-6.4, -2.4, -6, -5.4], [2.4, 6.4, -6, -5.4]];

export function buildRoom(scene) {
  const g = new THREE.Group(), X = BOUNDS.x, Z = BOUNDS.z, H = 3.5;
  const floor = add(g, box(21.2, .1, 12.2, 0), M.carpet, 3, -.05, 0); floor.castShadow = false;
  const ceil = (x0, x1, z) => { add(g, box(x1 - x0, .1, z * 2, 0), M.ceiling, (x0 + x1) / 2, H + .05, 0);
    for (let x = x0 + 1.25; x < x1 - .3; x += 2.5) for (let q = -z + 1.2; q < z - .3; q += 2.4) { add(g, box(1.55, .03, 1, 0), M.lamp, x, H - .005, q); add(g, box(1.66, .02, 1.11, 0), M.trim, x, H + .002, q); }
    for (let x = x0; x <= x1; x += 1.25) add(g, box(.025, .012, z * 2, 0), M.trim, x, H - .004, 0).castShadow = false; for (let q = -z; q <= z; q += 1.2) add(g, box(x1 - x0, .012, .025, 0), M.trim, (x0 + x1) / 2, H - .004, q).castShadow = false; };
  ceil(-X, X, Z); ceil(X, BOUNDS.meetX, BOUNDS.meetZ);
  const wall = (w, x, z, ry) => { const p = new THREE.Group(); p.position.set(x, 0, z); p.rotation.y = ry; g.add(p); add(p, box(w, H, .1, 0), M.wall, 0, H / 2, -.05); add(p, box(w, .16, .04, 0), M.trim, 0, .08, .02); add(p, box(w, .22, .05, 0), M.trim, 0, H - .11, .02); return p; };
  const slats = (p, x, w) => { add(p, box(w, H - .34, .03, 0), M.trim, x, H / 2 - .02, .02); for (let i = 0; i < w / .1; i++) add(p, box(.055, H - .36, .06, 0), M.slat, x - w / 2 + .05 + i * .1, H / 2 - .02, .06); };
  const cabinets = (p, x, n) => { for (let i = 0; i < n; i++) { add(p, box(1.27, .82, .5), M.cabinet, x + i * 1.3, .45, .29); add(p, box(1.24, .02, .02, 0), M.trim, x + i * 1.3, .47, .545); for (const y of [.66, .28]) add(p, box(.24, .025, .03), M.black, x + i * 1.3, y, .555); } add(p, box(n * 1.3 + .05, .05, .55), M.oak, x + (n - 1) * .65, .88, .29); };
  const frames = (p, list) => list.forEach(([x, a]) => { add(p, box(1.5, 1.12, .05), M.oak, x, 2.08, .04); add(p, box(1.42, 1.04, .05, 0), M.cream, x, 2.08, .052); plane(p, 1.24, .86, picture(512, 356, art[a]), x, 2.08, .082); });
  const north = wall(X * 2, 0, -Z, 0); add(north, box(3, H - .34, .08, 0), M.navy, 0, H / 2 - .02, .04); slats(north, -1.9, .8); slats(north, 1.9, .8);
  plane(north, 2.7, 1.35, picture(1080, 540, (c, w) => { c.fillStyle = '#14234a'; c.fillRect(0, 0, w, 540); c.fillStyle = '#f3f3ee'; c.textAlign = 'center'; c.font = `700 150px ${FONT}`; c.fillText('CLASSROOM', w / 2, 230); c.fillStyle = '#58b795'; c.fillRect(w / 2 - 260, 290, 520, 8); c.fillStyle = '#d5daea'; c.font = `500 62px ${FONT}`; c.fillText('8 desks', w / 2, 400); }), 0, 2.05, .09);
  frames(north, [[-5.6, 0], [-3.6, 1], [3.6, 2], [5.6, 3]]); cabinets(north, -5.7, 3); cabinets(north, 3.1, 3);
  const west = wall(Z * 2, -X, 0, Math.PI / 2); for (let i = 0; i < 9; i++) { const m = [M.navy, M.mint, M.navy, M.orange][i % 4]; for (let s = 0; s < 5; s++) add(west, box(.21, 1.5, .05, .01), m, -4.8 + i * 1.2 - .46 + s * .23, 2.12, .05); } cabinets(west, -4.4, 7);
  const south = wall(X * 2, 0, Z, Math.PI); frames(south, [[-5, 3], [-2.6, 2], [2.6, 1], [5, 0]]); slats(south, 0, 2);
  // Glass wall to the meeting room
  for (const s of [-1, 1]) { const len = Z - BOUNDS.door, z = s * (BOUNDS.door + len / 2); add(g, box(.12, 1.02, len, 0), M.wall, X, .51, z); add(g, box(.14, .05, len, 0), M.trim, X, 1.04, z); add(g, box(.14, .5, len, 0), M.navy, X, H - .25, z);
    const pane = add(g, box(.03, 2, len, 0), M.glass, X, 2.03, z); pane.castShadow = false; for (let i = 0; i <= 3; i++) add(g, box(.1, 2.1, .06, 0), M.steel, X, 2, s * (BOUNDS.door + .03 + i * (len - .06) / 3)); }
  add(g, box(.16, .9, BOUNDS.door * 2, 0), M.navy, X, H - .45, 0); plane(g, 1.6, .53, sign(['MEETING ROOM'], '#14234a'), X - .09, H - .47, 0, -Math.PI / 2);
  // Meeting room
  const mx = (X + BOUNDS.meetX) / 2, mw = BOUNDS.meetX - X; wall(mw, mx, -BOUNDS.meetZ, 0); wall(mw, mx, BOUNDS.meetZ, Math.PI);
  const east = wall(BOUNDS.meetZ * 2, BOUNDS.meetX, 0, -Math.PI / 2); slats(east, -2.1, 1.7); slats(east, 2.1, 1.7); add(east, box(2.5, H - .34, .06, 0), M.navy, 0, H / 2 - .02, .03);
  plane(east, 2.2, 1.24, picture(880, 496, (c, w, h) => { c.fillStyle = '#0d1522'; c.fillRect(0, 0, w, h); c.fillStyle = '#f3f3ee'; c.textAlign = 'center'; c.font = `600 62px ${FONT}`; c.fillText('Who deleted', w / 2, 215); c.fillText('the failing test?', w / 2, 295); c.fillStyle = '#dd5a3c'; c.fillRect(w / 2 - 80, 345, 160, 8); }), 0, 2.2, .08);
  add(g, box(1.25, .09, 4.2, .04), M.oak, 10.6, .92, 0); add(g, box(.6, .86, 2.6), M.navy, 10.6, .44, 0);
  add(g, box(.42, 1, .9), M.navy, 8.9, .5, 0); const top = plane(g, .84, .42, sign(['CALL A MEETING'], '#14234a'), 8.88, 1.07, 0); top.rotation.set(-Math.PI / 2, 0, -Math.PI / 2); add(g, box(.5, .05, .94), M.black, 8.9, 1.035, 0);
  // Bat rack
  add(south, box(1.5, .9, .06), M.panel, 0, 1.95, .12);
  // Cubicles
  for (const d of DESKS) {
    const c = new THREE.Group(); c.position.set(d.x, 0, d.z); c.rotation.y = d.yaw; g.add(c);
    add(c, box(2.2, .06, .74), M.oak, 0, .92, .82); add(c, box(.42, .84, .55), M.cabinet, .8, .46, .82); for (const y of [.3, .54, .78]) add(c, box(.16, .02, .02), M.black, .8, y, .54); add(c, box(.05, .88, .6), M.black, -1.02, .45, .82);
    add(c, box(2.42, 1.42, .06), M.panel, 0, .72, 1.25); add(c, box(2.44, .05, .09), M.panelEdge, 0, 1.44, 1.25); for (const s of [-1, 1]) add(c, box(.05, 1.42, .85), M.panel, s * 1.22, .72, .86);
    add(c, box(.95, .02, .34), M.black, .02, .955, .62); add(c, box(.52, .025, .17), M.key, 0, .972, .6); add(c, box(.5, .012, .15), M.black, 0, .984, .6); for (let r = 0; r < 4; r++) for (let i = 0; i < 12; i++) add(c, box(.032, .014, .028, 0), i === 0 || i === 11 ? M.coral : M.key, -.22 + i * .04, .994, .55 + r * .034); add(c, box(.06, .03, .1), M.key, .38, .98, .62);
    add(c, box(.3, .02, .2), M.black, -.05, .96, 1); add(c, box(.05, .24, .04), M.black, -.05, 1.07, 1.05); add(c, box(.86, .52, .04), M.black, -.05, 1.36, 1.02);
    add(c, box(.24, .5, .48), M.black, -.84, 1.2, .92); add(c, cyl(.075, .06, .13), M.pot, .92, 1.01, .98); for (let i = 0; i < 9; i++) { const l = add(c, box(.035, .26, .012), M.leaf, .92 + Math.cos(i * 2.4) * .05, 1.16, .98 + Math.sin(i * 2.4) * .05); l.rotation.set(Math.sin(i * 2.4) * .6, 0, -Math.cos(i * 2.4) * .6); }
    add(c, cyl(.04, .036, .09), M.cream, .6, .995, .78); add(c, box(.2, .025, .14), M.coral, -.48, .965, .7).rotation.y = .3; add(c, box(.2, .26, .01, 0), M.cream, .62, 1.24, 1.212).rotation.z = .06; add(c, box(.12, .12, .01, 0), M.coral, .84, 1.3, 1.212);
  }
  scene.add(bake(g));
}
/** Moving parts of one desk: chair, screen and name sign. */
export function buildStation(scene, d, name, task) {
  const at = new THREE.Group(); at.position.set(d.x, 0, d.z); at.rotation.y = d.yaw; scene.add(at);
  const holder = new THREE.Group(); holder.rotation.y = Math.PI; at.add(holder); const board = new THREE.Group(); board.position.set(0, 1.72, -1.24); board.rotation.x = -.04; holder.add(board);
  add(board, box(1.36, .48, .05, .01), M.black); plane(board, 1.32, .44, sign([name, task]), 0, 0, .03); plane(board, 1.32, .44, board.children[1].material, 0, 0, -.03, Math.PI);
  const screen = plane(at, .8, .46, null, -.05, 1.36, .995, Math.PI);
  const chair = new THREE.Group(); at.add(chair); const c = new THREE.Group();
  add(c, box(.56, .09, .5, .04), M.chair, 0, .6, -.02); add(c, box(.52, .5, .07, .04), M.chair, 0, .98, -.31); add(c, box(.08, .3, .05), M.black, 0, .75, -.31); add(c, cyl(.035, .035, .34), M.black, 0, .38, 0);
  for (let i = 0; i < 5; i++) { const a = i * Math.PI * .4, leg = add(c, box(.32, .035, .05), M.black, Math.cos(a) * .16, .13, Math.sin(a) * .16); leg.rotation.y = -a; add(c, ball(.04), M.black, Math.cos(a) * .31, .05, Math.sin(a) * .31); }
  chair.add(bake(c)); const rename = (who, task) => { if (task === undefined) { task = who; who = name; } const m = sign(who ? [who, task] : [task]); board.children[1].material = board.children[2].material = m; }; return { at, screen, chair, rename };
}
const code = same => (g, w, h) => { g.fillStyle = same ? '#241316' : '#0e1a22'; g.fillRect(0, 0, w, h); for (let r = 0; r < 16; r++) { let x = 26 + (same ? 0 : (r * 5 % 4) * 18); (same ? [60, 90, 46] : [30 + r * 37 % 70, 50 + r * 53 % 90, 24 + r * 29 % 60]).forEach((n, i) => { g.fillStyle = same ? '#ef6a55' : ['#58b795', '#dfe7e6', '#e6a75c'][(i + r) % 3]; g.fillRect(x, 10 + r * 18, n, 7); x += n + 12; }); } };
const message = (bg, fg, text) => (g, w, h) => { g.fillStyle = bg; g.fillRect(0, 0, w, h); g.fillStyle = fg; g.font = `600 52px ${FONT}`; g.textAlign = 'center'; g.fillText(text, w / 2, h / 2 + 16); };
export const SCREENS = { work: picture(500, 288, code(false)), stuck: picture(500, 288, code(true)), sit: picture(500, 288, message('#14234a', '#d5daea', 'Ready')), wait: picture(500, 288, message('#3a2c10', '#f2c46b', 'Waiting')), unknown: picture(500, 288, message('#22262b', '#8d96a0', 'No signal')), finished: picture(500, 288, message('#14234a', '#d5daea', 'Finished')), celebrate: picture(500, 288, message('#58b795', '#0d2b20', 'Tests passed')) };
SCREENS.work.map.wrapT = THREE.RepeatWrapping;
