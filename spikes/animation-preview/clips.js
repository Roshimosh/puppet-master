// SPIKE. Every animation is a pure function of time, so any moment can be replayed exactly.
// Units are metres and seconds. Hand and foot targets are measured from the hips.
export const REST = {
  x:0, y:0, z:0, yaw:0, lean:0, side:0, sq:1, hp:0, hy:0, hr:0, hd:0,
  lhx:.24, lhy:.31, lhz:.45, rhx:-.24, rhy:.31, rhz:.45,
  lfx:.14, lfy:-.55, lfz:.3, rfx:-.14, rfy:-.55, rfz:.3,
};
const { sin, cos, PI, floor, min, max, exp, abs } = Math;
const clamp = (v, a = 0, b = 1) => min(b, max(a, v));
const smooth = v => v * v * (3 - 2 * v);
const EASE = { s: smooth, i: v => v * v * v, o: v => 1 - (1 - v) ** 3, l: v => v,
  b: v => 1 + 2.7 * (v - 1) ** 3 + 1.7 * (v - 1) ** 2 };
/** Keyframes: [time, value, ease into this key]. */
function k(t, keys) {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [t1, v1, e = 's'] = keys[i], [t0, v0] = keys[i - 1];
    if (t <= t1) return v0 + (v1 - v0) * EASE[e]((t - t0) / (t1 - t0));
  }
  return keys.at(-1)[1];
}
const blinkAt = (t, times) => times.some(b => t > b && t < b + .13) ? 1 : 0;
const breathe = t => 1 + .012 * sin(t * PI * 2 / 3);

function sit(t) {
  const look = k(t, [[0,0],[1.2,0],[1.8,.3],[2.9,.3],[3.5,-.22],[4.4,-.22],[5,0],[6,0]]);
  const swing = t * PI * 2 / 1.5;
  return { p: { ...REST, sq: breathe(t), hy: look, hr: look * -.16, hp: .03 * sin(t * PI * 2 / 3),
      side: look * -.05, lfz: .3 + .025 * sin(swing), rfz: .3 - .025 * sin(swing),
      lfy: -.55, rfy: -.55 },
    face: { eyes:'open', mouth:'smile', look: look * .6, blink: blinkAt(t, [.8, 2.1, 3.0, 5.2]) }, };
}

// Waiting for someone else: leaned back with both hands behind its head, chair turned a little to
// the aisle, one foot tapping. Once a loop it brings an arm down to check the time on its wrist.
function wait(t) {
  const look = k(t, [[0,0],[1.6,0],[2.2,.4],[3.6,.4],[4.2,0],[8,0]]);
  const wrist = k(t, [[0,0],[5.2,0],[5.6,1],[6.6,1],[7,0],[8,0]]);
  const tap = max(0, sin(t * PI * 2 / .55)) ** 3 * .05;
  const up = { x: .13, y: .74, z: -.1 }, check = { x: .02, y: .42, z: .3 };
  return { p: { ...REST, sq: breathe(t), lean: -.2, hp: -.1 + wrist * .26, hy: look + wrist * .25, hr: look * -.1,
      lhx: up.x + (check.x - up.x) * wrist, lhy: up.y + (check.y - up.y) * wrist, lhz: up.z + (check.z - up.z) * wrist,
      rhx: -up.x, rhy: up.y, rhz: up.z,
      lfz: .34, rfz: .42, rfy: -.55 + tap, lfy: -.55 },
    face: { eyes: 'open', mouth: 'flat', look: wrist ? .5 : look * .7, blink: blinkAt(t, [1, 3.1, 4.6, 7.4]) }, };
}

function work(t) {
  // Eight keys a line, then a carriage return. Two lines make one loop.
  const line = t % 2, typing = line < 1.6, beat = line * 5;
  const tap = o => typing ? max(0, sin((beat + o) * PI)) ** 2 * .1 : 0;
  const ret = typing ? 0 : sin((line - 1.6) / .4 * PI);
  const carriage = typing ? .09 - .18 * line / 1.6 : -.09 + .18 * smooth((line - 1.6) / .4);
  return { p: { ...REST, sq: 1 + .012 * abs(sin(beat * PI)), lean: .13, hp: .16 + .025 * sin(beat * PI),
      hy: -carriage * 1.3, side: .02 * sin(beat * PI / 2),
      lhx: .1 + ret * .16, lhy: .29 + tap(0) + ret * .13, lhz: .46 + ret * .06,
      rhx: -.1, rhy: .29 + tap(1), rhz: .46,
      lfy: -.55 + .035 * abs(sin(beat * PI / 2)) },
    face: { eyes:'focus', mouth:'flat', look: -carriage * 3, blink: blinkAt(t, [1.65, 3.7]) }, };
}

export const STUCK_LOOP = 3.2, BALL_RELEASE = 2.5;
function stuck(t) {
  const u = t % STUCK_LOOP;
  const stab = u < .96 ? max(0, sin(u / .32 * PI * 2 - PI / 2)) : 0;
  const scratch = u > 1.45 && u < 1.95 ? sin(u * 40) * .035 : 0;
  return { p: { ...REST,
      lean: k(u, [[0,.1],[.96,.12],[1.2,.24],[1.45,.24],[1.7,-.02],[2.05,.12],[2.3,.1],[2.5,-.12,'o'],[3,.1],[3.2,.1]]),
      hp: k(u, [[0,.15],[.96,.15],[1.2,.26],[1.45,.26],[1.7,0],[2.1,.12],[2.5,-.1],[3,.15],[3.2,.15]]) + stab * -.05,
      hr: k(u, [[0,0],[1,0],[1.2,.24],[1.45,.24],[1.65,-.3],[2,-.3],[2.25,0],[3.2,0]]),
      hy: k(u, [[0,0],[2.2,0],[2.45,-.3],[2.8,0],[3.2,0]]),
      rhx: k(u, [[0,-.04],[2,-.06],[2.15,-.06],[2.32,-.22],[2.5,-.42,'i'],[2.85,-.2],[3.2,-.04]]),
      rhy: k(u, [[0,.29],[1.95,.29],[2.12,.6],[2.32,.62],[2.5,.86,'i'],[2.85,.4],[3.2,.29]]) + stab * .17,
      rhz: k(u, [[0,.46],[1.95,.46],[2.12,.5],[2.32,.34],[2.5,-.1,'i'],[2.85,.36],[3.2,.46]]),
      lhx: k(u, [[0,.24],[1.2,.24],[1.45,.4],[1.95,.4],[2.25,.24],[3.2,.24]]) + scratch,
      lhy: k(u, [[0,.31],[1.2,.31],[1.45,.88],[1.95,.88],[2.25,.31],[3.2,.31]]),
      lhz: k(u, [[0,.45],[1.2,.45],[1.45,.06],[1.95,.06],[2.25,.45],[3.2,.45]]) },
    face: { eyes: u < .96 || u > 2.9 ? 'focus' : 'confused', mouth: u < .96 ? 'flat' : 'wavy', look: 0, blink: blinkAt(u, [1.3, 2.7]) },
    ballInHand: u > 2.12 && u < BALL_RELEASE, throws: t };
}

const HIT = .62;
function bonk(t) {
  const a = t - HIT, after = a > 0 ? exp(-a * 3.2) : 0, wob = a > 0 ? sin(a * 15) * after : 0;
  const shake = a > 1.35 && a < 1.95 ? sin((a - 1.35) / .6 * PI * 4) * sin((a - 1.35) / .6 * PI) : 0;
  const squash = k(a, [[0,0],[.05,.3,'o'],[.14,.3],[.34,-.1,'o'],[.5,.05],[.65,0]]);
  const flinch = k(a, [[-.25,0],[-.06,1,'o'],[0,1],[.12,0]]);
  const dizzy = clamp((a - .3) / .25) * clamp((1.4 - a) / .25);
  return { p: { ...REST, sq: (1 - squash) * breathe(t), hd: max(0, squash) * .22 , lean: .1 * flinch + .05 * wob,
      side: .16 * wob + .07 * dizzy * sin(a * 6), hr: .3 * wob + .16 * dizzy * sin(a * 6 + 1),
      hy: shake * .5, hp: .1 * flinch + .12 * dizzy * cos(a * 6) - .05 * clamp((a - 2) / .2),
      lhx: .24 + .2 * after, lhy: .31 + k(a, [[0,0],[.12,.36,'o'],[.5,0]]), rhx: -.24 - .2 * after, rhy: .31 + k(a, [[0,0],[.12,.36,'o'],[.5,0]]),
      lfz: .3 + k(a, [[0,0],[.1,.22,'o'],[.5,0]]), rfz: .3 + k(a, [[0,0],[.1,.22,'o'],[.5,0]]),
      lfy: -.55 + k(a, [[0,0],[.1,.24,'o'],[.5,0]]), rfy: -.55 + k(a, [[0,0],[.1,.24,'o'],[.5,0]]) },
    face: { eyes: a < -.25 ? 'open' : a < .3 ? 'squeeze' : a < 1.4 ? 'dizzy' : a < 1.95 ? 'squeeze' : 'open',
      mouth: a < 0 ? 'flat' : a < .3 ? 'oh' : a < 1.95 ? 'wavy' : 'smile', look: 0, blink: blinkAt(a, [2.15]) },
    stars: { amount: dizzy, turn: a * 4.5 }, impact: a };
}

function celebrate(t) {
  const hop = (a, b, h) => t > a && t < b ? 4 * h * ((t - a) / (b - a)) * (1 - (t - a) / (b - a)) : 0;
  const stand = k(t, [[0,0],[.35,0],[.78,1,'o'],[3.75,1],[4.1,0,'i']]);
  const up = k(t, [[0,0],[.3,0],[.55,1,'b'],[3.7,1],[4.15,0]]);
  const pump = t > 1 && t < 2.2 ? sin((t - 1) / .4 * PI * 2) : 0;
  const mix = (a, b, v = stand) => a + (b - a) * v;
  const air = hop(.35, .85, .42) + hop(1, 1.4, .14) + hop(1.4, 1.8, .14) + hop(1.8, 2.2, .14) + hop(2.45, 3.1, .5);
  const tuck = clamp(air * 1.4) * .22;
  return { p: { ...REST, y: .57 * stand + air,
      sq: k(t, [[0,1],[.28,.82],[.45,1.12,'o'],[.8,1],[.9,.86],[1,1],[2.25,1],[2.42,.84],[2.6,1.12,'o'],[3.02,1.02],[3.14,.82],[3.34,1.05],[3.5,1],[4.1,1],[4.2,.87],[4.45,1.03],[4.7,1]]),
      yaw: k(t, [[0,0],[2.45,0],[3.05,PI * 2]]) % (PI * 2), side: pump * .1, hr: -pump * .14,
      lean: k(t, [[0,0],[.28,.2],[.5,-.08],[2.25,-.04],[2.42,.14],[2.6,-.08],[4,0]]),
      hp: k(t, [[0,0],[.28,.16],[.5,-.2],[2.25,-.12],[2.42,.12],[2.6,-.2],[3.7,-.12],[4.2,0]]),
      lhx: mix(.24, .4 + .05 * pump, up), lhy: mix(.31, .92 + .09 * pump, up), lhz: mix(.45, .08, up),
      rhx: mix(-.24, -.4 + .05 * pump, up), rhy: mix(.31, .92 - .09 * pump, up), rhz: mix(.45, .08, up),
      lfx: mix(.14, .15), rfx: mix(-.14, -.15), lfy: mix(-.55, -.6) + tuck, rfy: mix(-.55, -.6) + tuck * .6,
      lfz: mix(.3, .02), rfz: mix(.3, .02) },
    face: { eyes: t < .28 ? 'open' : 'happy', mouth: t < .28 ? 'smile' : 'grin', look: 0, blink: 0 },
    confetti: t };
}


/** A walk cycle. The phase moves with distance covered, so the feet do not slide. */
function walk(t) {
  const a = t * PI * 2 / .72, foot = o => ({ y: -.6 + max(0, cos(a + o)) * .13, z: sin(a + o) * .21 });
  const l = foot(0), r = foot(PI);
  return { p: { ...REST, y: -.03 + .035 * abs(cos(a)), sq: 1 + .025 * cos(a * 2), lean: .07, side: .05 * sin(a), hr: -.06 * sin(a), hp: .04 * cos(a * 2),
      lhx: .4, lhy: .1, lhz: -.22 * sin(a), rhx: -.4, rhy: .1, rhz: .22 * sin(a), lfy: l.y, lfz: l.z, rfy: r.y, rfz: r.z },
    face: { eyes: 'open', mouth: 'flat', look: 0, blink: blinkAt(t % 3, [1.2]) } };
}
export const STAND = { ...REST, y: -.03, lhx: .37, lhy: .08, lhz: .04, rhx: -.37, rhy: .08, rhz: .04, lfy: -.6, rfy: -.6, lfz: .02, rfz: .02 };
function stand(t) {
  return { p: { ...STAND, sq: breathe(t), hy: .25 * sin(t * .9), side: .02 * sin(t * 1.3) },
    face: { eyes: 'open', mouth: 'flat', look: .3 * sin(t * .9), blink: blinkAt(t % 4, [1, 3.1]) } };
}
export const blend = (a, b, v) => { const o = {}; for (const key in b) o[key] = a[key] + (b[key] - a[key]) * v; return o; };
export const SCRIPTED = {
  sit: { length: 6, at: sit }, wait: { length: 8, at: wait }, work: { length: 4, at: work }, stuck: { length: 12.8, at: stuck }, celebrate: { length: 4.8, at: celebrate },
  dazed: { length: 2.28, at: t => bonk(t + HIT) }, walk: { length: 2.16, at: walk }, stand: { length: 80, at: stand },
};
