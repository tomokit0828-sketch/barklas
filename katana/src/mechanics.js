// Published cutting and swing mechanics applied to the posed model. Everything is reported relative to the 打刀 form.
//  force  Atkins, Xu & Jeronimidis 2004, J. Mater. Sci. 39:2761, eqs 9 and 12:
//         V / Rw = (1 + M sqrt(1 + x^2)) / (1 + x^2), x = slice/push ratio (blade speed along the edge / across it).
//         M = friction term; the paper's cutting tests give about 0.5 to 2, 1 is used here.
//  me     effective mass at the strike point, I / r^2 (Cross & Nathan 2009, Sports Technol., doi 10.1002/jst.88)
//  cop    centre of percussion, I / (m d) from the hand (Cross 2004, Am. J. Phys. 72:622; Denny 2006, Eur. J. Phys. 27:943)
//  strike 10 cm from the tip, the 物打ち used by Daimaruya & Kobayashi 2012 in their impact tests.
import * as THREE from 'three';
import { evaluate, FORMS } from './forms.js'; import { BEAMS } from './beams.js';
const V = THREE.Vector3, M_FRICTION = 1, rho = { hilt: .2, onyx: .3, lacquer: .5, glow: .3, hot: .3, laser: 0 }; // relative to steel
export const cutForce = x => (1 + M_FRICTION * Math.sqrt(1 + x * x)) / (1 + x * x) / (1 + M_FRICTION);

// mass, first and second moments of each closed mesh, from signed tetrahedra
function moments(mesh) {
  const p = mesh.geometry.attributes.position, a = new V, b = new V, c = new V, s = new V; let m = 0; const f = [0, 0, 0], S = Array(9).fill(0), k = rho[mesh.material.name] ?? 1;
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
    const v = a.dot(s.crossVectors(b, c)) / 6 * k, A = a.toArray(), B = b.toArray(), C = c.toArray(); m += v;
    for (let r = 0; r < 3; r++) { const t = A[r] + B[r] + C[r]; f[r] += v * t / 4; for (let q = 0; q < 3; q++) S[r * 3 + q] += v / 20 * (A[r] * A[q] + B[r] * B[q] + C[r] * C[q] + t * (A[q] + B[q] + C[q])); }
  }
  return { mesh, m, f, S };
}
export function mechanics(rig, pt, edgeN) {
  const { root } = rig, list = []; root.updateMatrixWorld(true); root.traverse(o => { if (o.isMesh && !o.userData.skin && !o.parent.name.startsWith('Light_')) list.push(moments(o)); });
  const get = n => root.getObjectByName(n), rest = {}, inv0 = root.matrixWorld.clone().invert();
  for (const n of ['Grip', 'Pole_2', 'BladeA_Base', 'BladeA_Seg5', 'BladeB_Tip']) rest[n] = inv0.clone().multiply(get(n).matrixWorld).invert(); // sword space -> node space, 打刀
  const cache = {}, STRIKE = Object.fromEntries(FORMS.filter(f => f.p.fold > 2).map(f => [f.id, ['BladeA_Base', 4.4]])); // folded forms strike with the lower blade
  const raw = id => {
    const p = evaluate(id, 1); rig.pose(p); root.updateMatrixWorld(true); const inv = root.matrixWorld.clone().invert(), T = new THREE.Matrix4();
    const at = (n, q) => q.clone().applyMatrix4(rest[n]).applyMatrix4(T.multiplyMatrices(inv, get(n).matrixWorld));
    let m = 0, x = 0, y = 0, I = 0; const away = p.tang > .9 || p.pom;
    const H = p.pole > .3 ? at('Pole_2', pt(-1.7, 0)) : at('Grip', pt(-1.2, 0)); // rear hand
    for (const q of list) {
      if (away) { let o = q.mesh, skip = false; for (; o; o = o.parent) if (o.name === (p.pom ? 'Pommel' : 'BladeB')) skip = true; if (skip) continue; } // carried in the other hand
      const e = T.multiplyMatrices(inv, q.mesh.matrixWorld).elements; m += q.m; const o = [e[12] - H.x, e[13] - H.y];
      const row = r => [e[r], e[4 + r], e[8 + r]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
      for (let r = 0; r < 2; r++) { const R = row(r), l = dot(R, q.f); let s = 0; for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) s += R[i] * R[j] * q.S[i * 3 + j]; I += s + 2 * o[r] * l + o[r] * o[r] * q.m; if (r) y += l + o[r] * q.m; else x += l + o[r] * q.m; }
    }
    // strike point and edge tangent on the cutting blade, taken as a rigid swing about the rear hand
    const [n, s] = STRIKE[id] || ['BladeA_Seg5', 7.65], X = at(n, pt(s, edgeN(s))), X2 = at(n, pt(s + .1, edgeN(s + .1))), u = X2.sub(X).normalize(), w = X.clone().sub(H); w.z = 0;
    const len = w.length(), slice = Math.abs(w.x * u.y - w.y * u.x) / Math.max(1e-3, Math.abs(w.x * u.x + w.y * u.y)); // speed is perpendicular to w
    const reach = Math.max(...[['BladeA_Seg5', 8.65, .26], ['BladeB_Tip', 7.65, .26], ['BladeA_Base', 4.8, -.27]].map(([n, s, q]) => at(n, pt(s, q)).sub(H).length()));
    return { reach, I, me: I / len ** 2, slice, force: cutForce(slice), cop: I / Math.hypot(x, y), len, m };
  };
  // Working edges or points that meet the target in one stroke: a count of what the joints bring out, not a calculation.
  const count = id => { const p = FORMS.find(f => f.id === id).p, folded = Math.abs(p.fold || 0) > 2; let n = 1; if (p.by || p.bx || p.bfan || (p.lift && p.bslide) || ('foldB' in p && p.foldB !== p.fold)) n++;
    for (const w of p.lights || []) n += BEAMS[w.split('@')[0]][0]; if (p.wing) n += 10; if (p.sweep) n += 6; return n + (p.srot && !folded ? 2 : 0) + (p.iris ? 4 : 0) + (p.spike ? 1 : 0) + (p.fang ? 8 : 0) + (p.pile ? (folded ? 1 : 2) : 0) + (p.pom ? 1 : 0); };
  return id => cache[id] ??= (() => { const a = raw(id), b = cache.__ ??= raw('uchigatana'); return { reach: a.reach / b.reach, inertia: a.I / b.I, me: a.me / b.me, force: a.force / b.force, slice: a.slice, cop: (a.len - a.cop) * 10, edges: count(id), mass: a.m }; })();
}
// What a form gains over the 打刀; an empty list means the transformation is useless.
export function gains(k, role) {
  const g = []; if (k.reach > 1.05) g.push('reach'); if (k.me > 1.05) g.push('me'); if ('斬連'.includes(role) && k.force < .95) g.push('force'); if (k.inertia < .9) g.push('inertia'); if (k.edges > 1) g.push('edges'); return g;
}
export { FORMS };
