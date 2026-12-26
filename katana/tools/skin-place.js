// Candidate plates, measured on the resting model by casting rays at it.
import * as T from 'three'; import { MeshBVH } from 'three-mesh-bvh';
import { FRAME } from '../src/model.js'; import { KINDS, kindOf, STRIDE } from '../src/skin.js';
const { pt, sectionA } = FRAME, V = T.Vector3, LIT = ['glow', 'hot', 'laser', 'onyx', 'spark'];
const range = (a, b, d) => { const n = Math.max(1, Math.round((b - a) / d)); return Array.from({ length: n + 1 }, (_, i) => a + (b - a) * i / n); };
export function place(rig) {
  const { root } = rig, groups = new Map(), ray = new T.Ray(), cache = {}; root.updateMatrixWorld(true);
  const host = n => cache[n] ??= (() => { const g = root.getObjectByName(n), M = g.matrixWorld.clone(); return { g, inv: M.clone().invert(), M, bv: g.children.filter(o => o.isMesh && !o.userData.skin).map(o => { const q = o.geometry.clone().applyMatrix4(M); return { lit: LIT.includes(o.material.name), b: new MeshBVH(q) }; }) }; })();
  const cast = (H, o, d) => { ray.origin.copy(o); ray.direction.copy(d); let best = null; for (const { b, lit } of H.bv) { const h = b.raycastFirst(ray, T.DoubleSide); if (h && (!best || h.distance < best.distance)) best = { distance: h.distance, p: h.point.clone(), lit }; } return best; };
  const put = (ch, name, p, N, F, s, sg = 1) => { const H = host(name), k = ch + '|' + name, a = groups.get(k) ?? groups.set(k, []).get(k), q = p.clone().applyMatrix4(H.inv), n = N.clone().transformDirection(H.inv), f = F.clone().transformDirection(H.inv); a.push(Math.round(q.x * 3000), Math.round(q.y * 3000), Math.round(q.z * 3000), ...[n, f].flatMap(v => v.toArray().map(x => Math.round(x * 30000))), Math.round(s * 3000), sg); };
  // o: a point outside the surface, d: the way in, F: forward. The plate goes down only where its whole footprint is flat, bare metal.
  const drop = (ch, name, o, d, F, s, tol = .006) => {
    const H = host(name), [, L, w] = KINDS[kindOf(ch)], S = d.clone().negate().cross(F).normalize(), h = [[0, 0], [.5, .5], [-.5, .5], [-.5, -.5], [.5, -.5]].map(([x, y]) => cast(H, o.clone().addScaledVector(F, x * L).addScaledVector(S, y * w), d));
    if (h.some(x => !x || x.lit)) return; const N = h[1].p.clone().sub(h[3].p).cross(h[2].p.clone().sub(h[4].p)).normalize(); if (N.dot(d) > 0) N.negate(); if (N.dot(d) > -.35) return;
    const c = h.slice(1).reduce((a, x) => a.add(x.p), new V).multiplyScalar(.25); if (Math.abs(h[0].p.clone().sub(c).dot(N)) > tol || Math.abs(h[1].p.clone().sub(c).dot(N)) > tol) return;
    const f = F.clone().addScaledVector(N, -F.dot(N)).normalize(); put(ch, name, c.addScaledVector(N, -.001), N, f, s);
  };
  const tan = s => pt(s + .01).sub(pt(s - .01)).normalize(), up = s => pt(s, 1).sub(pt(s, 0)).normalize();
  const flat = (ch, name, a, b, n0, n1, dx, dn, ds = [1, -1]) => { for (const d of ds) range(a, b, dx).forEach((s, i) => range(n0(s), n1(s), dn).forEach(n => drop(ch(s), name, pt(s + (Math.round((n + 1) / dn) % 2 ? dx / 2 : 0), n, d * 1.5), new V(0, 0, -d), tan(s), s))); };
  const round = (ch, name, a, b, dx, k, n = 0, z = 0, r = .6) => range(a, b, dx).forEach((s, i) => { for (let j = 0; j < k; j++) { const q = (j + (kindOf(ch(s)) === 'pad' ? 0 : i % 2 / 2)) / k * 2 * Math.PI, o = up(s).multiplyScalar(Math.cos(q)).add(new V(0, 0, Math.sin(q))); drop(ch(s), name, pt(s, n, z).addScaledVector(o, r), o.negate(), tan(s), s, .008); } });
  const D = .0385, W = .029, e = s => sectionA(s).e, bands = (k, a, b, n) => s => k + Math.min(n - 1, Math.max(0, Math.floor((s - a) / (b - a) * n)));
  const SEG = [['BladeA_Base', 1.8, 4.88], ['BladeA_Tip', 4.7, 5.48], ['BladeA_Seg3', 5.35, 6.08], ['BladeA_Seg4', 5.95, 6.68], ['BladeA_Seg5', 6.55, 8.45]], A = bands('scaleA', 1.8, 8.4, 8);
  for (const [h, a, b] of SEG) flat(A, h, a, b, s => e(s) + .06, s => sectionA(s).top - .015, D, W);
  flat(bands('scaleB', 2.4, 7.4, 4), 'BladeB', 2.4, 4.85, () => .06, () => .31, D, W); flat(bands('scaleB', 2.4, 7.4, 4), 'BladeB_Tip', 4.95, 7.4, () => .06, () => .25, D, W);
  SEG.forEach(([, a, b], i) => flat(() => 'wide' + i, 'WideEdge_' + (i + 1), a, Math.min(b, 8.2), s => e(s) + .1, s => e(s) + .25, .042, W));
  SEG.forEach(([, a, b], i) => { for (const d of [1, -1]) range(a + .04, Math.min(b, 8.2), .022).forEach(s => { const E = x => { const k = (.75 * (1 - T.MathUtils.smoothstep(x, 6.62, 7.3))) * (x > 3.5 ? T.MathUtils.smoothstep(x, 3.5, 4.6) : 0); return pt(x + k * e(x), e(x) + .022, d * .0052); }; put('tooth' + i, 'LaserEdge_' + (i + 1), E(s), new V(0, 0, d), E(s + .01).sub(E(s - .01)).normalize(), s, d); }); });
  for (const [n, d] of [['L', 1], ['R', -1]]) { flat(bands('mail', 1.76, 3.95, 4), 'Armour_' + n, 1.8, 3.9, () => -.24, () => .12, .056, .042, [d]); flat(bands('mail', 1.76, 4.3, 4), 'Feather_' + n, 1.85, 4.25, () => -.26, () => .13, .056, .042, [d]); }
  const top = (ch, name, a, b) => { for (const z of [-.036, -.012, .012, .036]) range(a, b, .075).forEach((s, i) => drop(ch(s), name, pt(s + (z > 0 ? .05 : 0), 1, z), up(s).negate(), tan(s), s)); };
  top(bands('quill', 2.4, 7.5, 4), 'BladeB', 2.5, 4.85); top(bands('quill', 2.4, 7.5, 4), 'BladeB_Tip', 5, 7.45);
  for (let k = 0; k < 6; k++) round(() => 'pad' + k, 'GripSection_' + (k + 1), -.4 - k * .272, -.56 - k * .272, .045, 26);
  round(() => 'pad5', 'Pommel', -2.3, -2.8, .048, 26); round(() => 'pad0', 'Tsuba', -.14, -.34, .045, 40, 0, 0, .9);
  round(bands('spineA', -.15, -2.1, 6), 'Pole_1', -.32, -1.98, .085, 20); round(bands('spineB', -.15, -2.1, 6), 'Pole_2', -.32, -2.0, .085, 18);
  // guard rims: plates lie round the disc and rise like a saw
  for (const [h, s] of [['GuardFront', .035], ['Tsuba', -.07]]) for (let j = 0; j < 80; j++) { const q = j / 80 * 2 * Math.PI, o = up(s).multiplyScalar(Math.cos(q)).add(new V(0, 0, Math.sin(q))), F = up(s).multiplyScalar(-Math.sin(q)).add(new V(0, 0, Math.cos(q))); drop('rim' + (h === 'Tsuba' ? 0 : 1), h, pt(s).addScaledVector(o, 1), o.negate(), F, .4, .008); }
  for (const e of ['Front', 'Rear']) for (const f of ['Up', 'Low']) for (const d of ['L', 'R']) round(() => 'louvre' + (e === 'Front' ? 1 : 0), `Cover${e}${f}_${d}`, .9, 1.33, .046, 60);
  for (const h of ['Receiver', 'Hook', 'GuardBlade']) flat(() => 'mail0', h, .5, 1.75, () => -.75, () => .44, .056, .042);
  for (const d of [1, -1]) for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3 + Math.PI / 6; for (let j = -6; j <= 6; j++) { const q = a + j * .075, c = [.45 + .347 * Math.cos(q), .347 * Math.sin(q)]; drop('petal' + i % 2, `Bloom_${d > 0 ? 'L' : 'R'}${i}`, pt(...c, d), new V(0, 0, -d), pt(c[0] - Math.sin(q) * .01, c[1] + Math.cos(q) * .01).sub(pt(...c)).normalize(), .5); } }
  for (const [n, d] of [['L', 1], ['R', -1]]) { round(bands('fin', 1.4, 2.75, 2), 'Barrel_' + n, 1.5, 2.7, .09, 20, .16, d * .215, .3); round(() => 'fin1', 'BarrelInner_' + n, 1.9, 2.7, .09, 16, .16, d * .215, .3); }
  return groups;
}
