import * as T from 'three'; import { MeshBVH } from 'three-mesh-bvh'; import { parentPort, workerData as W } from 'worker_threads';
import { buildKatana } from '../src/model.js'; import { evaluate } from '../src/forms.js'; import { place } from './skin-place.js'; import { KINDS, kindOf, poses, STRIDE, unpack } from '../src/skin.js'; import DATA from '../src/skin.json' with { type: 'json' };
const rig = buildKatana({ groups: [] }), { root } = rig; rig.pose(evaluate('uchigatana', 0)); root.updateMatrixWorld(true);
const bvh = (P, plates) => { const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(P, 3)); g.setIndex(new T.BufferAttribute(Uint32Array.from({ length: P.length / 3 }, (_, i) => i), 1)); const b = new MeshBVH(g, { indirect: true }); g.computeBoundingBox(); return { b, box: g.boundingBox, plates }; };
const macro = []; root.traverse(g => { const ms = g.isGroup ? g.children.filter(o => o.isMesh && !['glow', 'laser', 'hot'].includes(o.material.name) || o.isMesh && /^(Wide|Laser)Edge/.test(g.name)) : []; if (!ms.length || g.name.startsWith('Light_')) return; const L = ms.map(o => [...(o.geometry.index ? o.geometry.toNonIndexed() : o.geometry).attributes.position.array]); macro.push({ g, name: g.name, ...bvh(Float32Array.from(L.flat())) }); });
const groups = W.check ? new Map(DATA.groups.map(([ch, host, b]) => [ch + '|' + host, unpack(b)])) : place(rig), P = [], SPAN = { 0: [0], .5: [0, .5, 1], 1: [1], 1.5: [1, 1.5, 2], 2: [2], 2.5: [2, 2.5, 3], 3: [3] };
// one tree for each stretch of the travel: every plate of the group at each pose of that stretch, 1.1 times its size
for (const [key, a] of groups) {
  const [ch, host] = key.split('|'), kind = kindOf(ch), [shape, L, w, h] = KINDS[kind], K = { 1: poses(kind, 1), [-1]: poses(kind, -1) }, n = a.length / STRIDE, C = shape.length, tri = [];
  for (let i = 1; i < C - 1; i++) tri.push(0, i + 1, i, C, C + i, C + i + 1); for (let i = 0; i < C; i++) { const j = (i + 1) % C; tri.push(i, j, C + j, i, C + j, C + i); }
  const f = new T.Matrix4, q = new T.Vector3, bodies = Array.from({ length: n }, (_, k) => { const v = i => a[k * STRIDE + i], N = new T.Vector3(v(3), v(4), v(5)).normalize(), F = new T.Vector3(v(6), v(7), v(8)); F.addScaledVector(N, -F.dot(N)).normalize(); f.makeBasis(F, N.clone().cross(F), N).setPosition(v(0) / 3000, v(1) / 3000, v(2) / 3000);
    const B = []; for (const z of [.0012, h]) for (const [x, y] of shape) B.push([x * L * (z === h ? .82 : 1.02), y * w * (z === h ? .82 : 1.02), z]); return K[v(10) < 0 ? -1 : 1].map(m => B.map(c => q.set(...c).applyMatrix4(m).applyMatrix4(f).clone())); });
  const trees = {}; for (const [k, xs] of Object.entries(SPAN)) { const p = [], id = []; bodies.forEach((b, i) => { for (const x of xs) { const l = Math.min(2, Math.floor(x)), t = x - l; for (const c of tri) p.push(...q.lerpVectors(b[l][c], b[l + 1][c], t).toArray()); for (let z = tri.length / 3; z--;) id.push(i); } }); trees[k] = bvh(Float32Array.from(p), id); }
  P.push({ key, ch, kind, host, g: root.getObjectByName(host), trees, dead: new Set });
}
// plates that ride home inside another part, as the part they sit on does: only while they are still locked flat
const HOME = { tooth: /^(BladeA_|WideEdge|Energy)/, wide: /^(BladeA_|Energy|Rail_A|LaserEdge)/, spineA: /^(Grip|Pommel|Tsuba|Pole)/, spineB: /^(Grip|Pommel|Tsuba|Pole)/ };
const home = (G, k, name) => k === 0 && HOME[G.ch.replace(/\d$/, '')]?.test(name);
const rel = new T.Matrix4, box = new T.Box3, seen = new Map; let news = [];
const kill = (G, i, why) => { if (!G.dead.has(i)) { G.dead.add(i); news.push([G.key, i, why.replace(/\d+/g, '').replace(/_[LR]\b/, '')]); } };
const run = (G, A, name, B, plates) => { // plates of tree A against tree B
  A.b.bvhcast(B.b, rel, { intersectsTriangles: (t1, t2, i1, i2) => { const i = A.plates[i1]; if (G.dead.has(i) || plates && plates.dead.has(B.plates[i2])) return false; if (t1.intersectsTriangle(t2)) kill(G, i, name); return false; } });
};
const state = (m, x) => { let s = x; for (const e of m.elements) s += ',' + Math.round(e * 4e3); return s; };
const span = x => x <= 0 ? 0 : x >= 3 ? 3 : Number.isInteger(x) ? x : Math.floor(x) + .5;
const inv = new Map, wb = new Map;
function check(p, gun) {
  root.updateMatrixWorld(true); for (const m of macro) { inv.set(m.name, m.g.matrixWorld.clone().invert()); wb.set(m.name, (wb.get(m.name) ?? new T.Box3).copy(m.box).applyMatrix4(m.g.matrixWorld)); }
  const lev = P.map(G => { const k = span(G.kind === 'fin' ? 3 * Math.min(1, Math.max(0, (gun - .6) / .4)) : p.sw[G.ch]); return { k, t: G.trees[k], wb: G.trees[k].box.clone().applyMatrix4(G.g.matrixWorld) }; });
  P.forEach((G, i) => { const A = lev[i], hi = G.g.matrixWorld.clone().invert();
    for (const m of macro) { if (m.name === G.host ? A.k === 0 : !A.wb.intersectsBox(wb.get(m.name))) continue; rel.copy(hi).multiply(m.g.matrixWorld); const key = i + '|' + m.name + '|' + state(rel, A.k); if (seen.has(key)) continue; seen.set(key, 1);
      if (m.name === G.host && A.k < 1 || home(G, A.k, m.name)) continue; run(G, A.t, m.name, m); }
    for (let j = i + 1; j < P.length; j++) { const H = P[j], B = lev[j]; if (H.host === G.host || home(G, A.k, H.host) || home(H, B.k, G.host) || !A.wb.intersectsBox(B.wb)) continue; rel.copy(hi).multiply(H.g.matrixWorld); const key = i + '|' + j + '|' + state(rel, A.k + '/' + B.k); if (seen.has(key)) continue; seen.set(key, 1); run(G, A.t, 'plate ' + H.key.replace(/\d+\|/, '|'), B.t, H); } });
}
if (W.k === 0) parentPort.postMessage({ groups: [...groups] });
{ const p = evaluate('uchigatana', 0); rig.pose(p); check(p, 0); }
parentPort.on('message', id => { const N = W.steps;
  for (let i = 1; i <= N; i++) { const p = evaluate(id, i / N); rig.pose(p); check(p, p.gun || 0); const q = { ...p, gun: 1 }; rig.pose(q); check(q, 1); }
  for (const [t, n] of [[1, 24]]) for (let i = 1; i < n; i++) { const p = { ...evaluate(id, t), gun: i / n }; rig.pose(p); check(p, p.gun); }
  parentPort.postMessage({ id, dead: news }); news = []; });
parentPort.postMessage({ dead: news }); news = [];
