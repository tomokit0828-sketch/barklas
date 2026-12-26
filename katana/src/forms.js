import { RULES, LEAF } from './rule.js'; import { MORE } from './forms-more.js';
// 打刀 and what the joints do; the other 179 forms are in forms-more.js. Each is a set of joint targets; evaluate() staggers them so parts clear each other.
const PI = Math.PI, clamp = x => Math.min(1, Math.max(0, x));
const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const snap = x => 1 + 2.1 * Math.pow(x - 1, 3) + 1.1 * Math.pow(x - 1, 2);
// joint: [start, end, easing]
const WIN = {
  drum: [.08, .3], stow: [.05, .3], hook: [.1, .26, snap], sz: [.12, .28], posts: [.2, .42], glow: [.2, .85],
  lift: [.15, .38, snap], grip: [.18, .58], by: [.2, .55], hop: [.2, .92], bz: [.2, .42], bslide: [.3, .62], bfan: [.45, .9, snap],
  bx: [.36, .86], br: [.36, .86], yaw: [.36, .86], roll: [.36, .86], slide: [.3, .66, snap], sfwd: [.28, .6], srot: [.42, .85, snap], shell: [.2, .5, snap],
  fold: [.6, 1], foldB: [.6, 1], seg: [.45, .8], curl: [.55, 1], c3: [.55, .9], c4: [.6, .95], c5: [.65, 1], neck: [.45, .7], knee: [.7, 1], pole: [.45, .95, snap], tang: [.62, .92, snap], fin: [.74, 1, snap], pom: [.5, .95], fan2: [.6, .95, snap],
  fang: [.72, .96, snap], iris: [.3, .62, snap], spike: [.55, .95, snap], gun: [.14, .74], pile: [.76, 1, snap],
  wide: [.46, .78, snap], wing: [.55, .95, snap], bloom: [.3, .6, snap], sweep: [.5, .92, snap],
};
// Only the edge moves out by itself, and only where it has the room; the crescents round the sphere open in all, the guard blades with two edges; wings and armour blades in the forms that are about them.
function extra(id, role, p) { return { bloom: 1, ...(role === '連' && !(p.grip > .3) ? { iris: 1 } : {}), ...(p.fang || (p.fold || 0) <= -1.9 || p.curl > .3 ? {} : { wide: 1 }) }; }
// Every form states what it is for. role: 斬 slice, 刺 thrust, 重 mass, 連 two edges at once.
// Slice/push, effective mass, percussion centre: see mechanics.js. No joint moves unless the form needs it.
export const FORMS = [
  ['uchigatana', '斬', '打刀', '基準の形。反りだけで引き斬りの成分を生む。', {}],
  ...MORE,
].map(([id, role, name, note, p, w]) => [id, role, name, note, id === 'uchigatana' ? p : { ...extra(id, role, p), ...p }, p.sfwd ? { bloom: [.1, .3], sfwd: [.26, .52], ...w } : w]).sort((a, b) => '斬刺重連'.indexOf(a[1]) - '斬刺重連'.indexOf(b[1])).map(([id, role, name, note, p, w], i) => ({ id, role, name, note, p, w: w || {}, no: i + 1 }));
export const MODES = FORMS.map(f => f.id);
const BY = Object.fromEntries(FORMS.map(f => [f.id, f])), ZERO = Object.fromEntries(Object.keys(WIN).map(k => [k, 0]));
export function evaluate(id, t) {
  const f = typeof id === 'object' ? id : BY[id], out = { ...ZERO, srotR: 0, latch: 0 };
  const u = k => { const [a, b, e = ease] = f.w[k] || WIN[k]; return e(clamp((t - a) / (b - a))); };
  for (const k in WIN) if (f.p[k]) out[k] = u(k) * f.p[k];
  out.srotR = u('srot') * (f.p.srotR ?? f.p.srot ?? 0);
  if (f.p.foldB === undefined) out.foldB = out.fold;
  if (f.p.hop) { const [a, b] = WIN.hop; out.hop = f.p.hop * Math.sin(PI * clamp((t - a) / (b - a))) ** 1; }
  // interlock: upper trigger locks on -> lower trigger acts -> shells vent, bolts out -> parts travel -> bolts home
  const on = (a, b) => ease(clamp((t - a) / (b - a))), locks = f.id !== 'uchigatana';
  out.stowB = f.p.slide ? 0 : out.stow; // the hinge travels with a blade that slides out before it folds
  out.vent = locks ? on(.06, .5) : 0; out.laser = locks ? .45 + .55 * on(.1, .4) : .45;
  // cables plug in first, then the charge fills the blade from the hilt to the point
  out.port = f.p.sfwd ? 1 : 0; out.bloomLow = (f.p.grip || 0) > .15 ? 0 : out.bloom; // which socket the cables take; crescents under a turned grip stay shut
  const late = out.port ? .38 : 0; // armour that travels is plugged in once it is past the barrels
  out.plug = locks ? on(.02 + late, .2 + late) : 0; out.plugP = f.p.pom || !locks ? 0 : on(.02, .2); out.charge = locks ? clamp((t - .14 - late) / (.56 - late * .4)) : 0;
  out.aim = locks ? on(0, .05) : 0; out.unlock2 = locks ? on(.08, .16) - (f.p.fold || f.p.seg ? 0 : on(.9, .97)) : 0;
  out.unlock = locks ? on(.05, .13) - (f.p.fold || f.p.seg ? 0 : on(.93, 1)) : 0; out.lever = locks ? on(.04, .09) - on(.13, .26) : 0; out.ring = locks ? on(.07, .22) : 0;
  out.cyl = locks ? [0, 1, 2, 3].reduce((n, i) => n + on(.08 + i * .21, .2 + i * .21), 0) : 0; // indexed, one chamber at a time
  // the docking hook lets go before the spine blade moves; two forms bite it again
  if (['by', 'bx', 'lift', 'bslide', 'roll'].some(k => f.p[k])) out.latch = on(.09, .2) - (f.p.latch ? (1 - f.p.latch) * on(.9, 1) : 0);
  if (['by', 'bx', 'roll', 'yaw', 'bfan'].some(k => f.p[k])) out.posts = u('posts');
  if (f.p.rule) { const [name, ride] = f.p.rule.split('@'), g = f.w.ride || [.18, .42], o = f.w.rule || [.42, .92]; out.rule = { arms: RULES[name], ride: +ride, go: ease(clamp((t - g[0]) / (g[1] - g[0]))), k: clamp((t - o[0]) / (o[1] - o[0])), leaf: (LEAF[name] ?? .35) * snap(clamp((t - o[1] + .06) / .1)) }; } else out.rule = null;
  out.sw = skin(f, t); out.own = f.p.gun ? 1 : 0;
  return out;
}

// The skin: thousands of small plates in channels. A channel runs 0-3: 1 unlocked, 2 slid clear of its neighbour, 3 stood up.
// scale: barbs on the flats. wide: the same on the wide edge. tooth: saw teeth on the light. mail: armour. quill: spine. pad: grip. rim: guard.
// spine: haft, so that it cannot be seized. louvre: heat shells. petal: crescents. fin: barrels, driven by the barrels themselves.
const line = (k, n, a, step, dur) => Array.from({ length: n }, (_, i) => [k + i, a + i * step, dur]);
export const CHANNELS = [...line('scaleA', 8, .3, .055, .3), ...line('scaleB', 4, .5, .06, .3), ...line('wide', 5, .78, .012, .17), ...line('tooth', 5, .56, .05, .22), ...line('mail', 4, .6, .06, .22), ...line('quill', 4, .56, .06, .24),
  ...line('pad', 6, .04, .05, .22), ...line('rim', 2, .16, .06, .24), ...line('spineA', 6, .84, .012, .1), ...line('spineB', 6, .84, .012, .1), ...line('louvre', 2, .12, .05, .2), ...line('petal', 2, .66, .06, .24), ...line('fin', 2, 0, 0, 1)];
const SKIN = { 斬: { scale: 2, wide: 2, tooth: 3, mail: 2.4, quill: 2.4 }, 刺: { scale: 3, wide: 3, tooth: 1.6, mail: 3, quill: 3 }, 重: { scale: 2.5, wide: 3, tooth: 2.2, mail: 3, quill: 2.7 }, 連: { scale: 2.7, wide: 2.6, tooth: 3, mail: 2.7, quill: 3 } };
function skin(f, t) {
  const o = {}, pole = f.p.pole || 0;
  for (const [ch, a, d] of CHANNELS) {
    const k = ch.match(/^[a-z]+/)[0], i = +ch.at(-1); let x = f.id === 'uchigatana' || k === 'fin' ? 0 : SKIN[f.role][k] ?? 3;
    if (k === 'wide' && !f.p.wide || k === 'petal' && !f.p.bloom) x = 0;
    if (k === 'spine') { const s = -.3 - i * .3; if (!pole || (ch[5] === 'A' ? s - 1.8 * pole > -2.35 : s - 1.9 * pole > -2.35)) x = 0; } // only what stands clear of the grip and of the outer tube
    o[ch] = x ? x * ease(clamp((t - a) / d)) : 0;
  }
  return o;
}
