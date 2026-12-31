// SPIKE. Every animation is a pure function of time, so any moment can be replayed exactly.
// Units are metres and seconds. Hand and foot targets are measured from the hips.
export const REST = {
  x:0, y:-.09, z:0, lp:0, rp:0, yaw:0, lean:0, side:0, sq:1, hp:0, hy:0, hr:0, hd:0,
  lhx:.24, lhy:.31, lhz:.45, rhx:-.24, rhy:.31, rhz:.45,
  lfx:.14, lfy:-.585, lfz:.25, rfx:-.14, rfy:-.585, rfz:.25,
};
const { sin, cos, PI, floor, min, max } = Math;
const clamp = (v, a = 0, b = 1) => min(b, max(a, v));
const smooth = v => v * v * (3 - 2 * v);
const EASE = { s: smooth, o: v => 1 - (1 - v) ** 3,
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
// Independent deterministic channels. Hold between glances, drift between postures.
const rand = n => { const a = sin(n * 73.71 + 4.2) * 43758.54; return a - floor(a); };
function noise(t, seed, hold = 0) {
  const i = floor(t), a = rand(seed+i);
  return 2*(a + (rand(seed+i+1)-a)*smooth(clamp((t-i-hold)/(1-hold))))-1;
}
const pulse = (t,a,b,c,d) => smooth(clamp((t-a)/(b-a))) * smooth(clamp((d-t)/(d-c)));
const breathe = (t,i) => 1 + .007*sin(t*1.48+i+noise(t/6,i));
function face(t,i,eyes='open',mouth='flat',look=0,down=0) {
  const u = t + i*2.73, blink = u%4.3 - (.35+3.35*rand(i+floor(u/4.3)));
  return {eyes,mouth,look,down,blink: blink>=0 && blink<.126 ? 1 : 0};
}
function sit(t,i=0) {
  const shift = noise(t/8,13+i,.74), glance = a=>noise(a/3.8,i+42,.86);
  return {p:{...REST,sq:breathe(t,i),lean:-.105+.022*shift,side:.037*shift,
    hy:.21*glance(t),hp:.19+.026*noise(t/4,i),hr:-.025*shift,
    lhx:.38,lhy:.413,lhz:.59,rhx:-.315,rhy:.383,rhz:.54},
    face:face(t,i,'open','smile',.52*glance(t+.16))};
}
function wait(t,i=0) {
  const u = t*(.94+.12*rand(i))%16, wrist=pulse(u,5,5.72,7,7.68);
  const aisle = a=>pulse(a,1,1.62,3.6,4.4)+.65*pulse(a,10,10.8,12,13);
  const turn = aisle(u)*(i%2?-1:1);
  return {p:{...REST,sq:breathe(t,i),lean:-.19+.088*wrist,hy:.52*turn+.16*wrist,
    hp:.1+.48*pulse(u,5.3,5.95,6.94,7.5),hr:-.07*turn,
    lhx:.26+.22*sin(PI*wrist)-.18*wrist,lhy:.73-.29*wrist,lhz:-.39+.75*wrist,
    rhx:-.26,rhy:.73,rhz:-.39},
    face:face(t,i,'bored','flat',.8*aisle(u+.17)*(i%2?-1:1),wrist)};
}
function work(t,i=0) {
  const u=t+i*3.47, n=floor(u/2.7), a=u%2.7;
  const mouse=pulse(u%17,10,10.46,12.1,12.55);
  const glance=a=>pulse(a%11,4.3,4.63,5.12,5.58);
  const burst=pulse(a,0,.13,1.1+rand(n+i),2.4)*(1-mouse);
  const p={...REST,sq:breathe(t,i),lean:.123+.019*noise(u/5,i),
    hp:.065+.31*glance(u),hy:-.045+.046*noise(u/1.6,i,.74)};
  let key=false;
  for(const h of ['l','r']) {
    const left=h==='l', beat=u*(left?3.72:3.27)+(left?0:.43), j=floor(beat);
    const phase=beat-j, start=.08+.27*rand(j+i);
    const tap=rand(j+(left?45:93))>.19 ? burst*pulse(phase,start,start+.23,start+.32,start+.63):0;
    const m=left?mouse:0;
    p[h+'hx']=(left?1:-1)*(.115+.034*noise(beat,i))*(1-m)+.38*m;
    p[h+'hy']=.445-.027*tap-.032*m+.043*sin(PI*m);
    p[h+'hz']=(.577+.022*noise(beat,i+3))*(1-m)+.62*m;
    key ||= tap>.72;
  }
  return {p,key,face:face(t,i,'focus','flat',.32*noise(u/.62,i,.88),glance(u+.14))};
}
export const STUCK_LOOP=8, BALL_RELEASE=2.5;
function stuck(t,i=0) {
  const u=t%STUCK_LOOP, s=work(t,i), p=s.p;
  const pause=pulse(u,.96,1.52,6.45,7.68), rub=pulse(u,1.68,2.48,4.08,4.92);
  const slump=pulse(u,4.22,5.19,5.86,6.97);
  p.lean+=.1*pause-.065*slump;
  p.hp+=.19*pulse(u,4.48,5.37,6,7.14);
  p.hr=-.09*rub; p.hd=.04*slump;
  Object.assign(p,blend(p,{lhx:.32,lhy:.383,lhz:.55,rhx:-.34,rhy:.383,rhz:.54},pause));
  Object.assign(p,blend(p,{lhx:.47,lhy:.83+.036*noise(t*3,i),lhz:.28+.042*noise(t*4,i+2)},rub));
  if(pause) {s.key=false; s.face=face(t,i,'confused','wavy',-.23*rub,slump);}
  return s;
}
function celebrate(t,i=0) {
  const s=sit(t,i), p=s.p;
  const pump=k(t,[[0,0],[.27,.12],[.64,1,'b'],[.86,.89],[1.55,0]]);
  p.lean+=k(t,[[0,0],[.25,.16],[.67,-.035],[1.3,0]]);
  p.hp+=k(t,[[0,0],[.41,-.13],[.76,.18],[1.06,-.035],[1.38,0]]);
  p.rhy+=.29*pump;p.rhz-=.22*pump;p.rhx-=.09*pump;
  if(t>.32&&t<1.48) s.face=face(t,i,'happy','grin');
  return s;
}
function bonk(t,i=0,{x=.5,z=-.86,whip=false}={}) {
  const s=sit(t,i), p=s.p, u=t*(whip?1.42:1);
  const recoil=a=>k(a,[[0,0],[.105,1,'o'],[.29,.48],[.55,-.16],[.98,.064],[1.57,0]]);
  const body=recoil(u)*(whip?.6:1), head=recoil(u-.055);
  p.side=-.26*x*body;p.lean+=.29*z*body;p.hr=-.25*x*head;
  p.hy=(whip?.52:.21)*x*head;p.hp+=.24*z*head;
  p.sq-=.09*body;p.rhy+=.19*recoil(u-.08);p.lhy+=.14*head;
  s.face=face(t,i,u<.32?'squeeze':u<1.35?'confused':'open',u<.3?'oh':'wavy');
  s.impact=t;return s;
}
export const STAND={...REST,y:-.056,lhx:.38,lhy:-.15,lhz:.06,rhx:-.38,rhy:-.15,rhz:.06,
  lfy:-.619,rfy:-.619,lfz:.02,rfz:.02};
function stand(t,i=0) {
  const shift=noise(t/8,i+86,.78);
  return {p:{...STAND,x:.057*shift,side:.05*shift,hr:-.035*shift,sq:breathe(t,i),
    hy:.13*noise(t/4,i,.85),hp:.035*noise(t/5,i+3)},face:face(t,i,'open','flat',.38*noise((t+.16)/4,i,.85))};
}
// One cycle covers 1.04 m. Stance retreats exactly one metre per metre travelled.
function walk(t,i=0,distance=t*1.55) {
  const cycle=distance/1.04, swing=sin(2*PI*cycle);
  const p={...STAND,x:.032*swing,y:-.106+.029*swing*swing,side:.034*swing,hr:-.024*swing,lean:.086};
  for(const h of ['l','r']) {
    const u=(cycle+(h==='l'?0:.5))%1, v=clamp((u-.5)*2);
    const pitch=k(u,[[0,-.12],[.1,0],[.39,0],[.55,.32],[.88,-.2],[1,-.12]]);
    p[h+'p']=pitch;
    p[h+'fx']-=p.x;
    p[h+'fz']=.26-1.04*u+1.04*smooth(v);
    p[h+'fy']=-.675-p.y+.102*sin(PI*v)**2+max(.17*pitch,-.08*pitch);
    p[h+'hz']=.04-.21*cos(2*PI*(u-.055));
  }
  return {p,face:face(t,i)};
}
export const blend=(a,b,v)=>{const o={};for(const key in b)o[key]=a[key]+(b[key]-a[key])*v;return o;};
export const SCRIPTED={
  sit:{length:6,at:sit},wait:{length:16,at:wait},work:{length:17,at:work},stuck:{length:16,at:stuck},
  celebrate:{length:4.8,at:celebrate},dazed:{length:2.28,at:bonk},walk:{length:1.04/1.55,at:walk},stand:{length:80,at:stand}
};

// Desk actions use elapsed phrase time. Only sustained gestures repeat.
function deskAction(kind,t,i) {
  const s=sit(t,i), p=s.p, u=t%5;
  const pose=(to,v=1)=>Object.assign(p,blend(p,to,v));
  const type=v=>{
    const w=work(kind==='search'?u*1.25:t,0);
    pose(w.p,v);
    s.key=v>.8 && w.key;
  };
  const scan=noise(t/1.7,i,.63);
  s.face.look=.42*scan;
  p.hy=.1*scan;
  switch(kind) {
    case 'read': case 'web': case 'tool': {
      const scroll=pulse(u,.4,1.3,1.6,2.2)+pulse(u,3,3.5,3.6,4);
      pose({lean:kind==='web'?.145:kind==='tool'?.025:-.14,hp:.12+.07*scroll,
        lhz:.59-.07*scroll,lhy:.41+.015*scroll,lhx:.38+(kind==='tool'?.065*sin(3*t):0)});
      break;
    }
    case 'search':
      pose({rhx:-.09,rhy:.65,rhz:.33,hy:.25*noise(t/.82,i,.5),lean:.045});
      type(pulse(u,0,.32,1.28,1.72));
      break;
    case 'test': case 'build': case 'install': case 'git': case 'send': case 'command':
      pose({lean:-.17,hp:.2});
      if(kind==='test'||kind==='build')
        pose({lhx:-.14,lhy:.54,lhz:.29,rhx:.14,rhy:.46,rhz:.33,hp:kind==='build'?.24:.17});
      if(kind==='install') pose({rhx:-.16,rhy:.63,rhz:.28});
      if(kind==='git') pose({lean:.03,hy:.18*scan});
      if(kind==='send') pose({lean:.07,rhx:-.18,rhy:.57,rhz:.71},pulse(t,1.18,1.74,1.94,2.56));
      type(1-smooth(clamp((t-.86)/.65)));
      break;
    case 'helper':
      pose({rhx:-.32,rhy:.58,rhz:.54,lhx:.32,lhy:.58,lhz:.54,lean:.02},pulse(u,.42,1.1,1.65,2.35));
      break;
    case 'message': pose({hp:.035,lean:.02,hr:.06}); break;
    case 'starting': pose({lean:.09,hp:.29},pulse(t,0,.55,1,1.65)); break;
    case 'done':
      pose({lean:-.22,hp:-.12,lhx:.47,rhx:-.47,lhy:1.04,rhy:1.04,lhz:.12,rhz:.12},pulse(t,0,.85,1.45,2.4));
      break;
  }
  return s;
}
for(const kind of ['read','web','tool','search','test','build','install','git','send','command','helper','message','starting','done'])
  SCRIPTED[kind]={length:5,at:(t,i)=>deskAction(kind,t,i)};
