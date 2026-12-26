// Blades of light. Each is drawn round (0, 0), the emitter it grows from, with +x pointing away from it. Sizes in units of 10 cm.
// A shape is a list of bands: a centre line and a half width along it. n counts the cutting edges or points it puts on the target.
const PI = Math.PI, D = PI / 180, sin = Math.sin, cos = Math.cos;
const run = (f, w, n = 24) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n, [x, y] = f(t), [a, b] = f(Math.min(1, t + .002)), [c, d] = f(Math.max(0, t - .002)), l = Math.hypot(a - c, b - d) || 1, h = Math.max(.004, w(t)); return [[x - (b - d) / l * h, y + (a - c) / l * h], [x + (b - d) / l * h, y - (a - c) / l * h]]; });
const arc = (cx, cy, r, a0, a1, w, n) => run(t => { const a = (a0 + (a1 - a0) * t) * D; return [cx + r * cos(a), cy + r * sin(a)]; }, w, n);
const bar = (x0, y0, x1, y1, w, n = 8) => run(t => [x0 + (x1 - x0) * t, y0 + (y1 - y0) * t], typeof w === 'function' ? w : () => w, n);
const taper = (w, p = 1) => t => w * Math.pow(1 - t, p), belly = w => t => w * Math.pow(sin(PI * Math.min(1, t * .97 + .015)), .7), thorn = (x, y, a, l, w = .11) => bar(x, y, x + l * cos(a * D), y + l * sin(a * D), taper(w));
const poly = (P, w) => run(t => { const k = Math.min(P.length - 2, Math.floor(t * (P.length - 1))), f = t * (P.length - 1) - k; return [P[k][0] + (P[k + 1][0] - P[k][0]) * f, P[k][1] + (P[k + 1][1] - P[k][1]) * f]; }, w, (P.length - 1) * 4);
const both = f => [f(1), f(-1)];
const span = (y0, y1, f, n = 28) => Array.from({ length: n + 1 }, (_, i) => { const y = y0 + (y1 - y0) * i / n, [a, b] = f(y); return [[a, y], [b, y]]; });
export const BEAMS = {
  kama: [1, [arc(0, -1.9, 1.9, 90, -8, t => .3 * Math.pow(1 - t, .7) + .02)]],
  ogama: [1, [arc(0, -3, 3, 90, 2, t => .42 * Math.pow(1 - t, .6) + .02, 32)]],
  moon: [1, [arc(-.5, 0, 1.75, -88, 88, belly(.42), 32), bar(0, 0, 1, 0, .1)]],
  ring: [1, [arc(1.75, 0, 1.45, -180, 180, () => .2, 48)]],
  halo: [1, [arc(0, 0, 2.3, -180, 180, () => .17, 64), ...[45, 135, 225, 315].map(a => thorn(2.4 * cos(a * D), 2.4 * sin(a * D), a - 50, 1.1, .16))]],
  axe: [1, [span(-2.05, 2.05, y => { const e = 2.15 - .2 * y * y; return [Math.max(0, e - .16 - 2 * Math.exp(-((y / .8) ** 2))), e]; }, 36)]],
  cleaver: [1, [run(t => [3.5 * t, -.25], t => t > .82 ? .6 * (1 - (t - .82) * 3) : .6)]],
  leaf: [2, [run(t => [3.4 * t, 0], t => .62 * Math.pow(sin(PI * Math.pow(t, .6)), .8) + .07 * (1 - t))]],
  lance: [1, [run(t => [4.8 * t, 0], t => .5 * (1 - t) ** .9)]],
  mitsumata: [3, [bar(0, 0, 3.1, 0, taper(.17, .6)), ...both(d => run(t => [.35 + 2.1 * t ** 1.4, d * 1.05 * Math.pow(t, .32)], taper(.15, .5)))]],
  jumonji: [3, [bar(0, 0, 2.7, 0, taper(.24, .5)), ...both(d => arc(1.9, 0, 1.1, 180 - d * 8, 180 - d * 100, taper(.24, .6)))]],
  wave: [2, [run(t => [4.6 * t, .26 * sin(t * 5.5 * PI)], t => .27 * Math.pow(1 - t, .35), 60)]],
  bolt: [3, [poly([[0, 0], [1.25, .75], [1.05, -.35], [2.7, .55], [2.45, -.5], [4.5, .1]], t => .2 * Math.pow(1 - t, .5) + .02)]],
  hook: [1, [run(t => t < .4 ? [t * 4.2, 0] : [1.68 + .95 * sin((t - .4) / .6 * 3.9), -.95 + .95 * cos((t - .4) / .6 * 3.9)], t => .22 * Math.pow(1 - t, .5) + .01, 40)]],
  star: [4, [0, 90, 180, 270].flatMap(a => [run(t => [1.75 + 1.8 * t * cos((a + 28 * t) * D), 1.8 * t * sin((a + 28 * t) * D)], taper(.42, .8), 14)])],
  wing: [6, [0, 1, 2, 3, 4, 5].map(i => run(t => [(.1 + i * .06) + (3.4 - i * .3) * t * cos((62 - i * 24 + 26 * t) * D), (3.4 - i * .3) * t * sin((62 - i * 24 + 26 * t) * D)], belly(.15), 18))],
  whip: [1, [run(t => [7.6 * t, .95 * Math.pow(t, .7) * sin(t * 3.6 * PI)], t => .13 * (1 - t) + .025, 80)]],
  coil: [1, [run(t => { const a = t * 3.6 * PI, r = 1.65 * (1 - t) + .25; return [1.9 - r * cos(a), r * sin(a)]; }, t => .15 * (1 - t) + .03, 80)]],
  hammer: [2, [run(t => [.75 + 1.35 * t, 0], () => 1.35, 4), bar(0, 0, .75, 0, .2, 2), bar(2.1, 0, 3, 0, taper(.5), 4), ...both(d => thorn(1.42, d * 1.35, d * 90, .8, .5))]],
  rake: [5, [bar(1, -1.5, 1, 1.5, .1), bar(0, 0, 1, 0, .12), ...[-2, -1, 0, 1, 2].map(i => arc(1, i * .7 - .55, .55, 90, -40, taper(.11, .5), 12))]],
  hasami: [2, both(d => run(t => [3.6 * t, d * (.12 + 1.35 * sin(2.5 * Math.pow(t, .8)))], taper(.24, .45), 28))],
  hibana: [8, [0, 1, 2, 3, 4, 5, 6, 7].map(i => bar(.75 * cos((i * 45 + 22) * D), .75 * sin((i * 45 + 22) * D), (i % 2 ? 2.6 : 3.7) * cos((i * 45 + 22) * D), (i % 2 ? 2.6 : 3.7) * sin((i * 45 + 22) * D), taper(.3, .8)))],
  thorns: [9, [bar(0, 0, 4.2, 0, taper(.13, .4)), ...[0, 1, 2, 3, 4, 5, 6, 7].map(i => thorn(.5 + i * .42, 0, i % 2 ? 138 : -138, .85))]],
  arrow: [1, [...both(d => run(t => [2.7 - 2.3 * t, d * 1.35 * t], t => .06 + .26 * sin(PI * Math.min(1, t * .8 + .1)))), bar(0, 0, 2.6, 0, .1)]],
  ikari: [2, [bar(0, 0, 2.5, 0, .15), arc(.75, 0, 1.75, -78, 78, belly(.17), 30), ...both(d => thorn(1.1, d * 1.72, 180 - d * 38, .75, .2))]],
  sasumata: [2, [bar(0, 0, .9, 0, .13), ...both(d => run(t => [2.05 - 1.15 * cos(t * 1.9), d * 1.15 * sin(t * 1.9) * (1 + .35 * t)], taper(.19, .35), 20))]],
  tsukubo: [7, [bar(0, 0, 1.2, 0, .13), bar(1.2, -1.9, 1.2, 1.9, .13), ...[-3, -2, -1, 0, 1, 2, 3].map(i => thorn(1.25, i * .6, 0, .6, .13))]],
  bow: [2, [...both(d => run(t => [1.35 - 2.1 * t ** 1.7 + .5 * Math.max(0, t - .8) * 5, d * 4.3 * t], t => .2 * (1 - t) + .05, 30)), bar(-.3, -4.25, -.3, 4.25, .025, 2), bar(-.3, 0, 4.6, 0, t => t > .86 ? 1.5 * (1 - t) : .035, 28)]],
  comb: [8, [bar(0, 0, 4, 0, .12), ...[0, 1, 2, 3, 4, 5, 6, 7].map(i => thorn(.45 + i * .5, 0, -90, 1.5 - Math.abs(i - 3.5) * .16, .13))]],
  flame: [5, [0, 1, 2, 3, 4].map(i => run(t => [(3.3 - Math.abs(i - 2) * .75) * t, (i - 2) * .55 * t ** .6 + .14 * sin(t * 7 + i)], belly(.24), 22))],
  tsuki: [2, [bar(0, 0, 1, 0, .12), arc(2.75, 0, 1.75, 105, 255, belly(.36), 34)]],
  ken: [2, [run(t => [5.4 * t, 0], t => t > .9 ? .26 * (1 - t) * 10 : .26, 30), ...both(d => thorn(.25, 0, d * 78, 1.1, .16))]],
  ko: [2, [run(t => [.2 * sin(PI * t), -2.6 * t], taper(.36, .45), 18), run(t => [1.9 * t, .1 * t], taper(.26, .6), 12)]],
  sen: [8, [0, 1, 2, 3, 4, 5, 6, 7].map(i => bar(1.75 + .5 * cos(i * 45 * D), .5 * sin(i * 45 * D), 1.75 + 1.75 * cos((i * 45 + 30) * D), 1.75 * sin((i * 45 + 30) * D), taper(.26, .8)))],
};
// emitters: node, s, n, and the way the light leaves (degrees from the direction of the blade there)
export const PORTS = { tip: ['BladeA_Seg5', 8.42, .1, 0], head: ['BladeA_Seg5', 7.2, -.2, -90], headU: ['BladeB_Tip', 7.1, .25, 90], neck: ['BladeA_Base', 4.4, -.3, -90], neckU: ['BladeB', 4.2, .36, 90], base: ['BladeA_Base', 2.1, -.3, -90], hub: ['BladeA_Base', .45, 0, 0], tipB: ['BladeB_Tip', 7.55, .2, 0], butt: ['Pommel', -2.9, .02, 180], fist: ['BladeA_Base', 1.6, 0, 0], mid: ['BladeA_Tip', 5.3, .05, 0] };
export const SPIN = ['ring', 'halo', 'star', 'sen'], AXIS = { ring: 1.75, star: 1.75, sen: 1.75, halo: 0 };
// "moon@head*1.2^30~": shape, emitter, size, extra angle, ~ mirrored
export const parse = w => { const m = w.match(/^([a-z]+)@([a-z]+)(?:\*([\d.]+))?(?:\^(-?\d+))?(~)?$/i); if (!m || !BEAMS[m[1]] || !PORTS[m[2]]) throw Error('beam ' + w); return { shape: m[1], port: m[2], size: +(m[3] || 1), turn: +(m[4] || 0) * D, flip: !!m[5] }; };
