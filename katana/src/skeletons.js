import { RULES } from './rule.js';
// What the steel does. A form is haft.blade.spine blade.attachment; the attachment is the folding rule (shape@how far the carriage rides) or the armour, wings, teeth.
const PI = Math.PI, T = 2 * PI / 3;
// haft: name, params
export const H = { S: {}, P: { pole: 1 }, M: { pole: .6 }, G: { hook: 1, grip: 1.47 }, PG: { pole: 1, hook: 1, grip: 1.42 }, K: { pole: 1, neck: .245, knee: 1.3 }, J: { pole: 1, neck: .245, knee: -1.3 }, KG: { pole: 1, neck: .245, knee: -1.4, hook: 1, grip: 1.42 }, LG: { pole: 1, neck: .245, knee: 1.4, hook: 1, grip: 1.42 }, A: { pom: 1 } };
const f = (fold, slide = 1.06, o = {}) => ({ slide, stow: 1, fold, ...o }), c = (a, b, d, fold = 0, seg = .46, o = {}) => ({ seg, ...(fold ? { slide: 1.06, stow: 1, fold } : {}), c3: a, c4: b, c5: d, ...o });
export const A = { choku: {}, long: { lift: .07, slide: 1.85 }, sori: f(.5), so2: f(.95), tate: f(1.42), ue: f(1.9), uchi: f(-.6), kama: f(-1.1), kama2: f(-1.6), modori: f(-1.95),
  hebi: c(-.42, -.42, -.42), kagi: c(-.8, -.8, -.8), kagi2: c(-.8, -.8, -.8, -1.1), uzu: c(-.8, -.8, -.8, -.5), sao: c(0, 0, -.8), ku: c(0, -.8, 0), nami: c(-.8, .5, .5, .5), nami2: c(.5, -.8, -.8, .8), inazuma: c(-.8, .7, -.8, 1.2), inazuma2: c(.7, -.8, .7, -1.2), crank: c(.75, .75, 0, -1.42), crank2: c(-.8, -.8, 0, 1.42), ryu: c(.5, .5, .5, .4), ryu2: c(.75, .75, .75, .9), sasori: c(.7, .7, .7, 1.2), tori: c(-.8, -.8, -.8, 1.42), tori2: c(-.8, -.8, -.8, .9), tsuri: c(.75, .75, .75, -1.42), tsuri2: c(.75, .75, .75, -.8), saki: c(0, 0, .75), sakiu: c(0, 0, .75, 1.42), sakid: c(0, 0, -.8, 1.42), naga: c(-.8, -.8, -.8, 0, .46, { slide: 1.85 }), nagau: c(.75, .75, .75, 0, .46, { slide: 1.85 }) };
// the spine blade on its mast: angle, how far the shoe has run (1 behind the middle, 2 middle, 3 at the end of the lower blade), height
const RUN = [0, .9, 1.9, 2.8], fan = (a, run, o = {}) => ({ lift: .4, bslide: RUN[run], bfan: a, foldB: 0, ...o }), up = { foldB: 1.2 }, dn = { foldB: -1, slideB: 1.06 }, tall = { lift: .66 };
export const B = { with: {}, stay: { foldB: 0 }, up: { foldB: 1.42 }, upd: { foldB: .7 } };
for (const r of [1, 2, 3]) for (const [n, a] of [[3, .35], [7, .7], [10, 1.05], [14, 1.45], [18, 1.8], [21, 2.1], [25, 2.5]]) for (const [k, o] of [['', {}], ['u', up], ['d', dn], ['t', tall]]) B[`f${n}${k}${r}`] = fan(a, r, o);
export const C = { none: {} };
for (const n in RULES) for (const r of [0, 1.7, 3.9]) C[n + '@' + r] = { rule: n + '@' + r };
export const mk = (h, a, b, c) => { const p = { drum: T, ...H[h], ...A[a], ...B[b], ...C[c] }; if (p.seg) p.wide = 0; const w = {};
  if (p.neck) w.pole = [.3, .66]; if (p.slide > 1.8 && !p.seg) w.slide = [.5, .95]; if (p.seg && p.slide > 1) { w.slide = [.3, .6]; w.seg = [.45, .72]; } if (p.sfwd) { w.bloom = [.1, .3]; w.sfwd = [.26, .52]; }
  if (p.rule && (p.bfan || p.fold || p.seg)) w.rule = [.5, .96]; const wide = ((p.fold || 0) <= -1.9 || p.seg) ? 0 : 1; return [{ bloom: 1, wide, ...p }, w]; };
