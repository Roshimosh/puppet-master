// SPIKE. One robot: its body, its scripted poses, and a small physics body for when it is knocked over.
import * as THREE from 'three';
import { M, add, box, cyl, ball } from './world.js';
import { SCRIPTED, STAND, REST, blend } from './clips.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), UP = V(0, 1, 0), HIP = .74, LIMB = .35;
export const TINTS = ['#f0b02c', '#e9e4d6', '#e5714a', '#58b795', '#7f8fd8', '#c9a0c9', '#8fc3d6', '#b9c25a'].map(c => { const m = M.shell.clone(); m.color.set(c); return m; });
const CORNERS = [V(.3, 1.02, .2), V(-.3, 1.02, .2), V(.3, 1.02, -.2), V(-.3, 1.02, -.2), V(.24, .04, .17), V(-.24, .04, .17), V(.24, .04, -.17), V(-.24, .04, -.17), V(.34, .82, 0), V(-.34, .82, 0)], COM = V(0, .52, 0);

export class Robot {
  constructor(scene, i) {
    this.i = i; this.root = new THREE.Group(); scene.add(this.root); const shell = TINTS[i % TINTS.length], r = this.root, t = this.torso = new THREE.Group(); r.add(t);
    add(t, box(.5, .5, .36, .12), shell, 0, .27, 0); add(t, box(.3, .2, .03, .015), M.light, 0, .3, .175); [M.red, M.gold, M.mint].forEach((m, n) => { add(t, cyl(.025, .025, .02), m, -.08 + n * .08, .3, .195).rotation.x = Math.PI / 2; });
    add(t, box(.3, .26, .05, .02), M.light, 0, .3, -.18); add(t, cyl(.09, .11, .1), M.hose, 0, .55, 0); for (const s of [-1, 1]) add(t, ball(.085), M.light, s * .27, .42, 0);
    const h = this.head = new THREE.Group(); t.add(h); add(h, box(.68, .5, .48, .15), shell, 0, .27, 0); add(h, box(.56, .38, .06, .03), M.dark, 0, .27, .225);
    for (const s of [-1, 1]) { add(h, cyl(.09, .09, .07), M.light, s * .36, .27, 0).rotation.z = Math.PI / 2; add(h, cyl(.05, .05, .1), M.red, s * .37, .27, 0).rotation.z = Math.PI / 2; }
    this.canvas = document.createElement('canvas'); this.canvas.width = 256; this.canvas.height = 170; this.tex = new THREE.CanvasTexture(this.canvas); this.tex.colorSpace = THREE.SRGBColorSpace;
    add(h, new THREE.PlaneGeometry(.52, .345), new THREE.MeshBasicMaterial({ map: this.tex, transparent: true, toneMapped: false }), 0, .27, .2565).castShadow = false;
    const a = this.antenna = new THREE.Group(); a.position.y = .52; h.add(a); add(a, cyl(.05, .07, .04), M.light); add(a, cyl(.012, .014, .17), M.hose, 0, .1, 0); add(a, ball(.05), M.red, 0, .21, 0);
    const seg = w => add(r, cyl(w, w, 1), M.hose), limb = w => ({ a: seg(w), b: seg(w), joint: add(r, ball(w * 1.12), M.hose) });
    this.limbs = [limb(.043), limb(.043), limb(.05), limb(.05)];
    this.ends = [0, 1, 2, 3].map(n => { const g = new THREE.Group(); r.add(g); if (n < 2) add(g, ball(.08), M.light).scale.set(1, .85, 1.1); else add(g, box(.17, .11, .27, .05), M.red, 0, -.01, .05); return g; });
    this.clip = 'sit'; this.t = i * 1.37; this.pose = { ...REST }; this.from = null; this.since = 9; this.pos = V(); this.yaw = 0; this.body = null;
  }
  play(clip, at = 0, hit = {}) {
    const upright = name => name === 'stand' || name === 'walk';
    this.reachBack = clip === "wait" || this.clip === "wait";
    this.transfer = upright(clip) - upright(this.clip);
    this.duration = clip === 'dazed' ? .055 : this.transfer ? .6 :
      clip === 'wait' || this.clip === 'wait' ? .72 : clip === 'walk' ? .18 : .36;
    if (clip === 'walk' && this.clip !== clip) {
      this.distance = 0;
      this.lastPos = this.pos.clone();
    }
    this.hit = hit;
    this.from = { ...this.pose }; this.since = 0; this.clip = clip; this.t = at;
  }
  aim(p, face, dt) {
    const target = this.clip === 'stand' && this.lookTarget || this.clip === 'walk' && this.path?.[0];
    let yaw = 0, pitch = 0;
    if (target) {
      const x = target.x-this.pos.x, z = target.z-this.pos.z;
      const angle = Math.atan2(x,z)-this.yaw;
      yaw = Math.max(-.8, Math.min(.8, Math.atan2(Math.sin(angle),Math.cos(angle))));
      if (this.clip === 'stand') pitch = Math.max(-.32,Math.min(.32,Math.atan2(1.53-target.y,Math.hypot(x,z))));
      face.look = yaw - (this.gaze || 0);
      p.hy = p.hp = 0;
    }
    const follow = 1-Math.exp(-dt*7);
    this.gaze = (this.gaze || 0)*(1-follow)+yaw*follow;
    this.gazePitch = (this.gazePitch || 0)*(1-follow)+pitch*follow;
    p.hy += this.gaze; p.hp += this.gazePitch;
  }
  sockets(p) { return [V(.29, .42, 0), V(-.29, .42, 0)].map(v => v.applyMatrix4(this.torso.matrix)).concat(V(.13, .03, .03), V(-.13, .03, .03)); }
  scripted(dt) {
    this.t += dt; this.since += dt;
    const t = this.t, lag = this.pose;
    if (this.clip === 'walk') {
      this.distance += this.pos.distanceTo(this.lastPos);
      this.lastPos.copy(this.pos);
    }
    const s = SCRIPTED[this.clip].at(t, this.i, this.clip === 'walk' ? this.distance : this.hit);
    let p = s.p;
    if (this.clip === 'wait') {
      this.raise = (this.raise || 0) + (Number(!!this.closePlayer)-(this.raise || 0))*(1-Math.exp(-5*dt));
      Object.assign(p,blend(p,{rhx:-.46,rhy:1.04,rhz:.12},this.raise));
      p.rhx -= .18*Math.sin(Math.PI*this.raise);
    } else this.raise = 0;
    if (this.nod != null) {
      this.nod += dt;
      if (this.nod >= .68) this.nod = null;
      else if (this.mode === 'desk' && this.clip !== 'dazed') p.hp += .19*Math.sin(Math.PI*this.nod/.68)**2;
    }
    this.aim(p, s.face, dt);
    if (this.from && this.since < this.duration) {
      const u = this.since / this.duration;
      const ease = a => a*a*(3-2*a);
      const v = ease(u);
      p = blend(this.from,p,v);
      if (this.reachBack) {
        // Take the hands around the shell on the way to the backrest.
        const arc = .23*Math.sin(Math.PI*v);
        p.lhx += arc; p.rhx -= arc;
      }
      if (this.transfer) {
        // Fold over the support foot, compress the knees, then straighten.
        const load = Math.sin(Math.PI*u)**2;
        p.lean += .32*load;
        p.hp -= .17*Math.sin(Math.PI*u*u)**2;
        p.y -= .076*load;
        p.lfy += .076*load; p.rfy += .076*load;
        p.lhx += .09*load; p.rhx -= .09*load;
        p.lhy += .12*load; p.rhy += .12*load;
      }
    }
    this.pose = p; this.sample = s;
    this.root.position.set(this.pos.x, HIP + p.y, this.pos.z);
    this.root.rotation.set(0, this.yaw + p.yaw, 0);
    this.root.translateX(p.x); this.root.translateZ(p.z);
    this.ends[2].rotation.x = p.lp; this.ends[3].rotation.x = p.rp;
    this.torso.rotation.set(p.lean, 0, p.side); const w = 1 / Math.sqrt(p.sq); this.torso.scale.set(w, p.sq, w); this.head.position.y = .58 - p.hd; this.head.rotation.set(p.hp, p.hy, p.hr); this.torso.updateMatrix();
    const lim = v => Math.max(-.9, Math.min(.9, v)); this.antenna.rotation.set(lim((lag.hp + lag.lean - p.hp - p.lean) * 2), 0, lim((lag.hr + lag.side - p.hr - p.side) * 2 + (lag.hy - p.hy) * .7));
    this.limbsTo([V(p.lhx, p.lhy, p.lhz), V(p.rhx, p.rhy, p.rhz), V(p.lfx, p.lfy, p.lfz), V(p.rfx, p.rfy, p.rfz)]); this.draw(s.face, t); this.root.updateMatrixWorld(true);
  }
  limbsTo(targets) {
    const from = this.sockets(), poles = [V(1, -.7, -.25), V(-1, -.7, -.25), V(.1, .3, 1), V(-.1, .3, 1)];
    targets.forEach((to, n) => { const d = to.clone().sub(from[n]), len = Math.min(Math.max(.02, d.length()), LIMB * 1.995); d.normalize(); const end = from[n].clone().addScaledVector(d, len), side = poles[n].addScaledVector(d, -poles[n].dot(d)).normalize(), mid = from[n].clone().addScaledVector(d, len / 2).addScaledVector(side, Math.sqrt(LIMB * LIMB - len * len / 4)), L = this.limbs[n];
      for (const [m, a, b] of [[L.a, from[n], mid], [L.b, mid, end]]) { const q = b.clone().sub(a); m.scale.y = q.length(); m.position.copy(a).addScaledVector(q, .5); m.quaternion.setFromUnitVectors(UP, q.normalize()); } L.joint.position.copy(mid); this.ends[n].position.copy(end); });
  }
  /** Knock the robot over. The push carries through the body and the limbs trail behind. */
  knock(push, spin) {
    this.ends[2].rotation.x = this.ends[3].rotation.x = 0;
    const q = this.root.quaternion.clone(), at = COM.clone().applyQuaternion(q).add(this.root.position), pts = this.ends.map(e => { const p = e.getWorldPosition(V()); return { p, v: push.clone().multiplyScalar(.35) }; });
    this.torso.rotation.set(0, 0, 0); this.torso.scale.set(1, 1, 1); this.torso.updateMatrix(); this.body = { q, at, v: push.clone(), w: spin.clone(), pts, time: 0, nod: V(), nodV: V(-push.z, 0, push.x).multiplyScalar(1.6) };
  }
  physics(dt, collide, thud) {
    const b = this.body, I = .16, n = 6, h = dt / n; b.time += dt;
    for (let s = 0; s < n; s++) {
      b.v.y -= 11 * h; b.at.addScaledVector(b.v, h); const w = b.w.length(); if (w > .001) b.q.premultiply(new THREE.Quaternion().setFromAxisAngle(b.w.clone().divideScalar(w), w * h)).normalize(); let deep = 0;
      for (const c of CORNERS) { const r = c.clone().sub(COM).applyQuaternion(b.q), y = b.at.y + r.y; if (y > .01) continue; deep = Math.max(deep, .01 - y); const v = b.w.clone().cross(r).add(b.v); if (v.y < 0) {
        const rn = r.clone().cross(UP), j = -(1 + (v.y < -1 ? .34 : 0)) * v.y / (1 + rn.lengthSq() / I); b.v.y += j; b.w.addScaledVector(rn, j / I); if (v.y < -1.1) thud(b.at, -v.y);
        const f = V(-v.x, 0, -v.z), slide = f.length(); if (slide > .001) { f.divideScalar(slide); const rf = r.clone().cross(f), jf = Math.min(slide / (1 + rf.lengthSq() / I), .55 * j + .02); b.v.addScaledVector(f, jf); b.w.addScaledVector(rf, jf / I); } } }
      b.at.y += deep * .5; if (deep) { b.w.multiplyScalar(1 - 1.8 * h); b.v.multiplyScalar(1 - .8 * h); }
    }
    collide(b.at, b.v); this.root.quaternion.copy(b.q); this.root.position.copy(COM).negate().applyQuaternion(b.q).add(b.at);
    b.nodV.addScaledVector(b.nod, -90 * dt).multiplyScalar(Math.exp(-5 * dt)); b.nod.addScaledVector(b.nodV, dt).clampLength(0, .55); this.head.rotation.set(b.nod.x, 0, b.nod.z); this.head.position.y = .58; this.antenna.rotation.set(b.nod.x * -1.5, 0, b.nod.z * -1.5); this.root.updateMatrixWorld(true);
    const sockets = this.sockets(); this.limbsTo(b.pts.map((e, i) => { e.v.y -= 11 * dt; e.v.multiplyScalar(Math.exp(-1.2 * dt)); const old = e.p.clone(); e.p.addScaledVector(e.v, dt); const s = sockets[i].applyMatrix4(this.root.matrixWorld), d = e.p.clone().sub(s), l = d.length(); if (l > LIMB * 1.95) e.p.copy(s).addScaledVector(d, LIMB * 1.95 / l); if (e.p.y < .08) e.p.y = .08; e.v.copy(e.p).sub(old).divideScalar(Math.max(dt, .001)).clampLength(0, 9); if (e.p.y < .09) { e.v.x *= .8; e.v.z *= .8; } return this.root.worldToLocal(e.p.clone()); }));
    this.sample = { face: {} }; this.draw({ eyes: b.time < .5 ? 'squeeze' : 'dizzy', mouth: b.time < .5 ? 'oh' : 'wavy', look: 0, blink: 0 }, b.time);
  }
  /** Stop the physics and stand up, starting from wherever the body came to rest. */
  recover() {
    const axis = UP.clone().applyQuaternion(this.body.q);
    this.pos.set(this.body.at.x,0,this.body.at.z);
    this.yaw = Math.atan2(axis.x,axis.z);
    this.body = null;
    this.rise = { t:0, q:this.root.quaternion.clone(), p:this.root.position.clone(),
      ends:this.ends.map(e=>e.position.clone()) };
    this.pose = {...STAND}; this.play('stand');
  }
  rising(dt) {
    const r = this.rise; r.t += dt;
    const ease = (a,b) => {
      const u = Math.min(1,Math.max(0,(r.t-a)/(b-a)));
      return u*u*(3-2*u);
    };
    // Roll onto palms, draw feet underneath, press through arms, then extend legs.
    const plant = ease(0,.55), tuck = ease(.46,.97), press = ease(.87,1.32), extend = ease(1.2,1.85);
    const height = .29+.045*tuck+.134*press+.215*extend;
    const pitch = 1.42-.38*tuck-.57*press-.47*extend;
    const yaw = new THREE.Quaternion().setFromAxisAngle(UP,this.yaw);
    const q = yaw.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V(1),pitch));
    const center = V(0,height,-.25*(1-tuck)).applyQuaternion(yaw).add(this.pos);
    this.root.position.lerpVectors(r.p,center,plant);
    this.root.quaternion.slerpQuaternions(r.q,q,plant);
    this.root.updateMatrixWorld(true);
    this.head.rotation.set(-.24*plant*(1-extend),0,0);
    this.antenna.rotation.x = .13*(press-extend);
    this.antenna.rotation.z = 0;
    this.limbsTo(r.ends.map((start,n)=>{
      const sign = n%2 ? -1 : 1;
      const goal = n<2 ? V(.36*sign,.08,.43) : V(.14*sign,.065,.02);
      goal.applyQuaternion(yaw).add(this.pos);
      this.root.worldToLocal(goal);
      if (n<2) goal.lerp(V(.38*sign,-.15,.06),ease(1.02,1.65));
      else this.ends[n].rotation.x = -pitch*plant;
      return start.clone().lerp(goal,n<2 ? plant : ease(.18,.97));
    }));
    this.draw({eyes:r.t<.52?'squeeze':'open',mouth:'flat'},r.t);
    if (extend === 1) this.rise = null;
  }
  draw({ eyes, mouth, look = 0, down = 0, blink }, t) {
    const key = [eyes, mouth, look.toFixed(1), down.toFixed(1), blink, eyes === 'dizzy' ? Math.floor(t * 20) : 0].join(); if (key === this.key) return; this.key = key;
    const g = this.canvas.getContext('2d'); g.setTransform(.5, 0, 0, .5, 0, 0); g.clearRect(0, 0, 512, 340); g.strokeStyle = g.fillStyle = '#c9fff0'; g.lineWidth = 19; g.lineCap = g.lineJoin = 'round'; const path = f => { g.beginPath(); f(); g.stroke(); };
    [-1, 1].forEach(s => { const x = 256 + s * 108 + look * 45, y = 140 + down*38; if (blink && eyes !== 'squeeze') return path(() => { g.moveTo(x - 32, y); g.lineTo(x + 32, y); });
      if (eyes === 'bored') { g.beginPath(); g.roundRect(x-32,y,64,28,12); g.fill(); path(()=>{g.moveTo(x-36,y-15);g.lineTo(x+36,y-15);}); }
      if (eyes === 'open') { g.beginPath(); g.ellipse(x, y, 31, 45, 0, 0, 7); g.fill(); }
      if (eyes === 'focus') { g.beginPath(); g.roundRect(x - 32, y - 8, 64, 42, 18); g.fill(); path(() => { g.moveTo(x - 36, y - 34 + s * -7); g.lineTo(x + 36, y - 34 + s * 7); }); }
      if (eyes === 'confused') { g.beginPath(); g.arc(x, y + 5, s < 0 ? 42 : 22, 0, 7); g.fill(); path(() => { g.moveTo(x - 34, y - 62 + (s < 0 ? 8 : 26)); g.lineTo(x + 34, y - 62 + (s < 0 ? -6 : 14)); }); }
      if (eyes === 'squeeze') path(() => { g.moveTo(x + s * 30, y - 32); g.lineTo(x - s * 24, y); g.lineTo(x + s * 30, y + 32); });
      if (eyes === 'happy') path(() => g.arc(x, y + 20, 36, Math.PI * 1.08, Math.PI * 1.92));
      if (eyes === 'dizzy') { g.lineWidth = 11; path(() => { for (let a = 0; a < 15; a += .25) g.lineTo(x + Math.cos(a * s + t * 7) * a * 3.1, y + Math.sin(a * s + t * 7) * a * 3.1); }); g.lineWidth = 19; } });
    const x = 256 + look * 30, y = 248; if (mouth === 'smile') path(() => g.arc(x, y - 26, 44, .5, Math.PI - .5)); if (mouth === 'flat') path(() => { g.moveTo(x - 26, y); g.lineTo(x + 26, y); });
    if (mouth === 'grin') { g.beginPath(); g.arc(x, y - 22, 56, 0, Math.PI); g.closePath(); g.fill(); } if (mouth === 'oh') { g.beginPath(); g.ellipse(x, y + 4, 24, 30, 0, 0, 7); g.fill(); } if (mouth === 'wavy') path(() => { for (let i = -48; i <= 48; i += 6) g.lineTo(x + i, y + Math.sin(i / 12) * 11); });
    this.tex.needsUpdate = true;
  }
}
