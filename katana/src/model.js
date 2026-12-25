// 可変刀 — procedural transforming katana.
// Flat design space: s = distance along the blade (tip +), n = toward the spine (edge is -), z = thickness.
// pt() bends that space onto one circle, so every sliding part travels exactly along the sori (curvature).
// 1 unit = 10 cm.
import * as THREE from 'three';
import { FORMS, MODES, evaluate } from './forms.js';
export { FORMS, MODES, evaluate };
import { mergeGeometries, toCreasedNormals } from 'three/addons/utils/BufferGeometryUtils.js';

const R = 24, SEAM = 4.9, TOP = 0.26, HUB = 0.45, FOLD_N = TOP + 0.05;
const V3 = THREE.Vector3, PI = Math.PI;
const lerp = (a, b, t) => a + (b - a) * t;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const pt = (s, n = 0, z = 0) => new V3((R - n) * Math.sin(s / R), R - (R - n) * Math.cos(s / R), z);

/* ---------- textures ---------- */
function rng(seed) { return () => (seed = (seed * 16807) % 2147483647) / 2147483647; }
function canvas(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); return c; }
function tex(c, srgb, rx = 1, ry = 1) {
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rx, ry);
  t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
}
// v: 0 = cutting edge, .8 = shinogi, 1 = top flat
function hamonLine(W) {
  const r = rng(77), f = Array.from({ length: 7 }, (_, i) => [3 + i * 5 + Math.floor(r() * 4), r() * 6.28, 1 / (1 + i * .55)]);
  return x => { let y = 0; for (const [k, p, a] of f) y += Math.abs(Math.sin(x / W * PI * k + p)) * a; return .17 + y * .055; };
}
function bladeMaps() {
  const W = 2048, H = 256, line = hamonLine(W);
  const color = canvas(W, H, (g) => {
    const r = rng(5);
    g.fillStyle = '#63666c'; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 2600; i++) { g.globalAlpha = .05 + r() * .07; g.fillStyle = r() > .5 ? '#8f949a' : '#25272a'; g.fillRect(r() * W, r() * H, 40 + r() * 260, 1); }
    g.globalAlpha = 1; g.fillStyle = '#46494e'; g.fillRect(0, 0, W, H * .2);
    const path = (o) => { g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W; x += 3) g.lineTo(x, H - (line(x) + o) * H); g.lineTo(W, H); g.closePath(); };
    for (let i = 9; i > 0; i--) { g.globalAlpha = .13; g.fillStyle = '#c9ced4'; path(i * .009); g.fill(); }
    g.globalAlpha = 1; g.fillStyle = '#c3c8ce'; path(0); g.fill();
    g.strokeStyle = '#ffffff'; g.lineWidth = 3; g.stroke();
    g.fillStyle = '#f7f9fb'; g.fillRect(0, H * .955, W, H * .045);
  });
  const rough = canvas(W, H, (g) => {
    g.fillStyle = 'rgb(0,84,255)'; g.fillRect(0, 0, W, H);
    g.fillStyle = 'rgb(0,58,255)'; g.fillRect(0, 0, W, H * .2);
    g.fillStyle = 'rgb(0,112,255)'; g.beginPath(); g.moveTo(0, H); for (let x = 0; x <= W; x += 3) g.lineTo(x, H - line(x) * H); g.lineTo(W, H); g.fill();
    g.fillStyle = 'rgb(0,84,255)'; g.fillRect(0, H * .955, W, H * .045);
  });
  return [tex(color, true), tex(rough, false)];
}
function noiseMap(base, spread, streak, seed) {
  return canvas(256, 256, (g, W, H) => {
    const r = rng(seed); g.fillStyle = `rgb(0,${base},255)`; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 3500; i++) { const v = clamp(base + (r() - .5) * spread, 0, 255) | 0; g.globalAlpha = .35; g.fillStyle = `rgb(0,${v},255)`; g.fillRect(r() * W, r() * H, 1 + r() * streak, 1 + r()); }
  });
}
function clothMap() { return canvas(64, 64, (g, W, H) => { for (let y = 0; y < H; y += 4) for (let x = 0; x < W; x += 4) { const v = ((x + y) / 4) % 2 ? 210 : 70; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(x, y, 4, 4); } }); }
function rayMap() { return canvas(256, 256, (g, W, H) => { const r = rng(9); g.fillStyle = '#555'; g.fillRect(0, 0, W, H); for (let i = 0; i < 1500; i++) { const x = r() * W, y = r() * H, q = 3 + r() * 4, d = g.createRadialGradient(x, y, 0, x, y, q); d.addColorStop(0, '#fff'); d.addColorStop(1, 'rgba(60,60,60,0)'); g.fillStyle = d; g.fillRect(x - q, y - q, q * 2, q * 2); } }); }

function materials() {
  const [bc, br] = bladeMaps(), S = THREE.MeshStandardMaterial, P = THREE.MeshPhysicalMaterial;
  const m = {
    blade: new S({ map: bc, metalness: 1, roughness: 1, roughnessMap: br, metalnessMap: br }),
    graphite: new S({ color: 0x54575d, metalness: 1, roughness: 1, roughnessMap: tex(noiseMap(108, 70, 34, 3), false, 1.2, 3) }),
    black: new S({ color: 0x17181a, metalness: .35, roughness: .52 }),
    steel: new S({ color: 0xc4c7cb, metalness: 1, roughness: .27 }),
    white: new P({ color: 0xb9bcbf, metalness: .1, roughness: .42, clearcoat: .5, clearcoatRoughness: .18 }),
    red: new P({ color: 0xb00d14, metalness: .55, roughness: .3, clearcoat: 1, clearcoatRoughness: .12 }),
    copper: new S({ color: 0xb98058, metalness: 1, roughness: .34 }),
    same: new S({ color: 0xe3ded3, metalness: 0, roughness: .55, bumpMap: tex(rayMap(), false, 1.4, 1), bumpScale: 1.5 }),
    ito: new S({ color: 0x1d1d20, metalness: 0, roughness: .8, bumpMap: tex(clothMap(), false, 6, 1), bumpScale: 1 }),
    glow: new S({ color: 0x180002, emissive: 0xff0a14, emissiveIntensity: 2.2, roughness: .4 }),
    hot: new S({ color: 0x200002, emissive: 0xff1c22, emissiveIntensity: 3, roughness: .4 }),
  };
  for (const k in m) m[k].name = k;
  return m;
}

/* ---------- geometry helpers ---------- */
function finish(g, crease = .5) {
  if (g.index) g = g.toNonIndexed();
  for (const k of Object.keys(g.attributes)) if (!['position', 'uv'].includes(k)) g.deleteAttribute(k);
  // drop zero-area triangles
  const p = g.attributes.position, u = g.attributes.uv, P = [], U = [], a = new V3, b = new V3, c = new V3;
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1); c.fromBufferAttribute(p, i + 2);
    if (b.clone().sub(a).cross(c.clone().sub(a)).lengthSq() < 1e-14) continue;
    for (let j = 0; j < 3; j++) { P.push(p.getX(i + j), p.getY(i + j), p.getZ(i + j)); U.push(u.getX(i + j), u.getY(i + j)); }
  }
  const o = new THREE.BufferGeometry();
  o.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); o.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  return toCreasedNormals(o, crease);
}
function densify(pts, step = .14) {
  const out = [];
  pts.forEach((a, i) => { const b = pts[(i + 1) % pts.length], k = Math.max(1, Math.ceil(Math.abs(b[0] - a[0]) / step)); for (let j = 0; j < k; j++) out.push([lerp(a[0], b[0], j / k), lerp(a[1], b[1], j / k)]); });
  return out;
}
const area = p => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0) / 2;
function offset(pts, d) { // + grows, - shrinks
  const q = area(pts) < 0 ? [...pts].reverse() : pts, N = q.length;
  return q.map((p, i) => {
    const a = q[(i + N - 1) % N], b = q[(i + 1) % N], nrm = (u, v) => { const x = v[0] - u[0], y = v[1] - u[1], l = Math.hypot(x, y); return [y / l, -x / l]; };
    const n1 = nrm(a, p), n2 = nrm(p, b), k = Math.min(2.2, 1 / Math.max(.2, 1 + n1[0] * n2[0] + n1[1] * n2[1]));
    return [p[0] + (n1[0] + n2[0]) * d * k, p[1] + (n1[1] + n2[1]) * d * k];
  });
}
const toPath = (pts, C = THREE.Path) => new C(pts.map(p => new THREE.Vector2(p[0], p[1])));
const circle = (s, n, r, k = 24) => Array.from({ length: k }, (_, i) => [s + r * Math.cos(i / k * 2 * PI), n + r * Math.sin(i / k * 2 * PI)]);
const slot = (a, b, n, h) => { const o = [], r = h / 2; for (let i = 0; i <= 8; i++) o.push([b - r + r * Math.sin(i / 8 * PI), n - r * Math.cos(i / 8 * PI)]); for (let i = 0; i <= 8; i++) o.push([a + r - r * Math.sin(i / 8 * PI), n + r * Math.cos(i / 8 * PI)]); return o; };
function extrude(pts, z0, z1, bev = .012, holes = []) {
  const sh = toPath(pts, THREE.Shape); sh.holes = holes.map(h => toPath(h));
  const g = new THREE.ExtrudeGeometry(sh, { depth: Math.max(1e-4, z1 - z0 - 2 * bev), bevelEnabled: bev > 0, bevelThickness: bev, bevelSize: bev, bevelOffset: -bev, bevelSegments: 1, curveSegments: 12 });
  g.translate(0, 0, z0 + bev); return g;
}
function plate(pts, z0, z1, bev, holes, bend = true) {
  const g = extrude(densify(pts), z0, z1, bev, holes), p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) {
    const s = p.getX(i), n = p.getY(i); uv.setXY(i, s, n);
    if (bend) { const q = pt(s, n, p.getZ(i)); p.setXYZ(i, q.x, q.y, q.z); }
  }
  return finish(g);
}
// Same plate on both faces of the sword.
const both = (pts, z0, z1, bev, holes) => [plate(pts, z0, z1, bev, holes), plate(pts, -z1, -z0, bev, holes)];
// rows: closed cross-sections [{p:Vector3,u,v}…] skinned in sequence, end-capped.
function loft(rows, crease = .35) {
  const P = [], U = [], push = a => { P.push(a.p.x, a.p.y, a.p.z); U.push(a.u, a.v); };
  const tri = (a, b, c) => { push(a); push(b); push(c); }, K = rows[0].length;
  for (let i = 0; i < rows.length - 1; i++) for (let k = 0; k < K; k++) {
    const a = rows[i][k], b = rows[i + 1][k], c = rows[i + 1][(k + 1) % K], d = rows[i][(k + 1) % K]; tri(a, b, c); tri(a, c, d);
  }
  for (let k = 1; k < K - 1; k++) { tri(rows[0][0], rows[0][k], rows[0][k + 1]); const e = rows[rows.length - 1]; tri(e[0], e[k + 1], e[k]); }
  // orient outward: signed volume must be positive
  let vol = 0; for (let i = 0; i < P.length; i += 9) vol += P[i] * (P[i + 4] * P[i + 8] - P[i + 5] * P[i + 7]) - P[i + 1] * (P[i + 3] * P[i + 8] - P[i + 5] * P[i + 6]) + P[i + 2] * (P[i + 3] * P[i + 7] - P[i + 4] * P[i + 6]);
  if (vol < 0) for (let i = 0, j = 0; i < P.length; i += 9, j += 6) { for (let k = 0; k < 3; k++) [P[i + 3 + k], P[i + 6 + k]] = [P[i + 6 + k], P[i + 3 + k]]; for (let k = 0; k < 2; k++) [U[j + 2 + k], U[j + 4 + k]] = [U[j + 4 + k], U[j + 2 + k]]; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  return finish(g, crease);
}
const stations = (a, b, step) => { const k = Math.max(1, Math.ceil((b - a) / step)); return Array.from({ length: k + 1 }, (_, i) => lerp(a, b, i / k)); };
// Disc / ring stack around z at a bent position. prof: [radius, z] pairs.
function turned(s, n, prof, seg = 48) {
  const g = new THREE.LatheGeometry(prof.map(([r, z]) => new THREE.Vector2(Math.max(r, 1e-4), z)), seg); g.rotateX(PI / 2);
  const q = pt(s, n); g.translate(q.x, q.y, 0); return finish(g, .5);
}
const disc = (s, n, r, z0, z1, b = .01) => turned(s, n, [[0, z0], [r - b, z0], [r, z0 + b], [r, z1 - b], [r - b, z1], [0, z1]], r > .1 ? 48 : 20);
const ring = (s, n, r0, r1, z0, z1) => turned(s, n, [[r0, z0], [r1, z0], [r1, z1], [r0, z1], [r0, z0]]);
const screws = (list, z) => list.flatMap(([s, n, r = .022]) => [disc(s, n, r, -z, z, .005)]);
function tube(points, r, seg = 40) { return finish(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), seg, r, 10), 1); }

/* ---------- blade profile ---------- */
const edgeN = s => lerp(-.30, -.25, clamp((s - 1.5) / 6.3));
const YOKOTE = 7.85, TIP = 8.65;
const bEdge = s => s < 6.85 ? .02 : .02 + (TOP - .02) * Math.pow(clamp((s - 6.85) / .8), 1.7);     // inner edge of the spine blade
const shear = s => .75 * (1 - smooth(6.62, 7.3, s));                       // diagonal seam
function sectionA(s) {
  const t = clamp((s - YOKOTE) / (TIP - YOKOTE)), top = s < 7.62 ? bEdge(s) - .02 : TOP;
  const e = lerp(edgeN(s), TOP, 1 - Math.pow(1 - t * t, .85)), sh = Math.min(lerp(-.05, .12, smooth(6.8, 7.8, s)) + .14 * t, top - .012 * (1 - t));
  const th = .062 * Math.pow(1 - t, .7);
  return { e, sh: Math.max(e, sh), top, th };
}
function bladeA(a, b, o = {}) {
  const S = b > YOKOTE ? [...stations(a, YOKOTE, .1), ...Array.from({ length: 26 }, (_, i) => YOKOTE + (TIP - YOKOTE) * (1 - Math.pow(1 - (i + 1) / 26, 1.7)))] : stations(a, b, .1);
  return loft(S.map(s => {
    const q = sectionA(s), k = (o.skew === false) ? 0 : shear(s) * (s > 3.5 ? smooth(3.5, 4.6, s) : 0), u = (s - 1.4) / 7.3;
    const f = (n, z, v) => ({ p: pt(s + k * n, n, z), u, v });
    return [f(q.e, 0, 0), f(q.sh, q.th, .8), f(q.top, q.th * .72, 1), f(q.top, -q.th * .72, 1), f(q.sh, -q.th, .8)];
  }), .22);
}
function energyWedge(a, b) { // sits wholly inside the steel section
  return loft(stations(a, b, .15).map(s => { const e = edgeN(s) + .012; return [[e, 0], [-.16, .016], [-.16, -.016]].map(([n, z]) => ({ p: pt(s, n, z), u: s, v: n })); }));
}
function edgeB(a, b) {
  return loft(stations(a, b, .15).map(s => [[.02, 0, 0], [.1, .05, .5], [.1, -.05, .5]].map(([n, z, v]) => ({ p: pt(s, n, z), u: (s - 1.4) / 7.3, v }))), .3);
}
function tipB(a, b) {
  return loft(stations(a, b, .04).map(s => { const e = bEdge(s), t = (e - .02) / (TOP - .02), m = Math.min(e + .08 * (1 - t), TOP), th = .05 * (1 - t); const f = (n, z, v) => ({ p: pt(s, n, z), u: (s - 1.4) / 7.3, v }); return [f(e, 0, 0), f(m, th, .5), f(TOP, th * .9, 1), f(TOP, -th * .9, 1), f(m, -th, .5)]; }), .25);
}
// Faceted white armour half-shell tapering to a spear point. side = ±1
function armour(side, a, b, k, lift, inner) {
  return loft(stations(a, b, .1).map(s => {
    const t = (s - a) / (b - a), f = 1 - Math.pow(t, 1.5), mid = lerp(-.13, -.055, t), w = f * k, pinch = lerp(.82, 1, smooth(0, .12, t));
    const lo = mid - .125 * w * pinch, hi = mid + .135 * w * pinch, zt = lerp(.055, .05, t);
    return [[lo, inner], [lo, zt * .8 + lift], [lerp(lo, hi, .38), zt + .075 * f + lift], [hi, zt + .018 * f + lift], [hi, inner]].map(([n, z]) => ({ p: pt(s, n, z * side), u: s, v: n }));
  }), .15);
}

/* ---------- grip ---------- */
const gripR = s => { const t = (s + .1) / -2.2; return [.165 - .018 * Math.sin(clamp(t) * PI), .122 - .012 * Math.sin(clamp(t) * PI)]; };
function gripSurf(s, a, o = 0) { // superellipse; returns point + normal
  const [h, w] = gripR(s), c = Math.cos(a), d = Math.sin(a), e = .82, n = Math.sign(c) * Math.pow(Math.abs(c), e) * h, z = Math.sign(d) * Math.pow(Math.abs(d), e) * w;
  const nn = new THREE.Vector2(n / h / h, z / w / w).normalize();
  return { p: pt(s, n + nn.x * o, z + nn.y * o), nrm: pt(s, 1, 0).sub(pt(s, 0, 0)).multiplyScalar(nn.x).add(new V3(0, 0, nn.y)) };
}
const gripTube = (a, b, o, k = 32) => loft(stations(a, b, .12).map(s => Array.from({ length: k }, (_, i) => ({ p: gripSurf(s, i / k * 2 * PI, o).p, u: -s, v: i / k }))), .7);
function itoBand(dir, phase, a, b) {
  const pitch = .62, N = 150, at = i => { const s = lerp(a, b, i / N), th = PI / 2 + phase + dir * (s - a) / pitch * 2 * PI; return gripSurf(s, th, .016 + .008 * dir * Math.sin(th * 1 + phase)); };
  const rows = [];
  for (let i = 0; i <= N; i++) {
    const c = at(i), T = at(Math.min(N, i + .5)).p.clone().sub(at(Math.max(0, i - .5)).p).normalize(), W = new V3().crossVectors(c.nrm, T).normalize();
    rows.push([[-.075, -.012], [-.066, .012], [.066, .012], [.075, -.012]].map(([w, h], k) => ({ p: c.p.clone().addScaledVector(W, w).addScaledVector(c.nrm, h), u: i / 25, v: k / 3 })));
  }
  return loft(rows, .9);
}
// plate standing across the grip axis (tsuba, seppa). fn(angle) -> radius
function cross(fn, s0, s1, bev, holes = [], K = 96) {
  const pts = Array.from({ length: K }, (_, i) => { const a = i / K * 2 * PI, r = fn(a); return [r * Math.cos(a), r * Math.sin(a)]; });
  const g = extrude(pts, s0, s1, bev, holes), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const q = pt(p.getZ(i), p.getX(i), p.getY(i)); p.setXYZ(i, q.x, q.y, q.z); }
  // (x,y,z)->(z,x,y) is a rotation, so winding is preserved
  return finish(g);
}

/* ---------- assembly ---------- */
export function buildKatana() {
  const M = materials(), root = new THREE.Group(); root.name = 'Katana';
  const buckets = [];
  const node = (name, parent = root) => { const g = new THREE.Group(); g.name = name; parent.add(g); g.userData.b = {}; buckets.push(g); return g; };
  const add = (g, mat, ...geos) => (g.userData.b[mat] ??= []).push(...geos.flat());
  // node whose origin sits on a joint; geometry is still authored in sword space
  const joint = (name, parent, s, n) => { const g = node(name, parent), q = pt(s, n); g.userData.o = q; g.position.copy(q); return g; };

  const A1 = node('BladeA_Base'), A2 = node('BladeA_Tip'), B = node('BladeB'), B2 = node('BladeB_Tip', B), A3 = node('BladeA_Seg3', A2), A4 = node('BladeA_Seg4', A3), pole1 = node('Pole_1'), pole2 = node('Pole_2'), wire = node('String'), probe = node('GlowProbe'), tang = node('BladeB_Tang', B), railA = node('Rail_A'), railB = node('Rail_B', B), postB = node('Posts_Base', B), postT = node('Posts_Tip', B2);
  const E1 = node('Energy_Base', A1), E2 = node('Energy_Tip', A2), E3 = node('Energy_Seg3', A3), E4 = node('Energy_Seg4', A4), rec = node('Receiver'), hook = joint('Hook', root, 1.0, -.36), drum = joint('Drum', root, HUB, 0), grip = joint('Grip', root, HUB, 0), pomN = node('Pommel');
  const shL = node('Armour_L', A1), shR = node('Armour_R', A1);

  /* A: the cutting blade */
  add(A1, 'blade', bladeA(1.45, SEAM - .006));
  const CUT = [5.75, 6.6], gapS = .005;
  add(A2, 'blade', bladeA(SEAM + .006, CUT[0] - gapS)); add(A3, 'blade', bladeA(CUT[0] + gapS, CUT[1] - gapS)); add(A4, 'blade', bladeA(CUT[1] + gapS, TIP));
  // core links hidden inside the neighbouring segment until the blade comes apart
  const link = c => [plate([[c - .62, -.165], [c - .62, -.115], [c + .12, -.115], [c + .12, -.165]], -.011, .011, .003)];
  add(A3, 'hot', link(CUT[0])); add(A4, 'hot', link(CUT[1]));
  const rail = [[2.75, -.15], [2.85, -.05], [SEAM + .2, -.05], [SEAM + .3, -.15]];
  add(railA, 'graphite', plate(rail, -.027, .027, .006, [0, 1, 2, 3, 4].map(i => slot(2.98 + i * .38, 3.24 + i * .38, -.1, .045))));
  add(railA, 'steel', plate([[2.8, -.055], [2.8, -.02], [SEAM + .2, -.02], [SEAM + .2, -.055]], -.03, .03, .006));
  add(railA, 'hot', energyWedge(2.85, SEAM + .05), plate([[2.9, -.125], [2.9, -.075], [SEAM, -.075], [SEAM, -.125]], -.012, .012, 0));
  const sheet = (a, b) => plate([[a, -.13], [a, .014], [b, .014], [b, -.13]], -.013, .013, 0);
  add(E1, 'glow', sheet(1.5, SEAM - .06)); add(E2, 'glow', sheet(SEAM + .06, CUT[0] - .02)); add(E3, 'glow', sheet(CUT[0] + .02, CUT[1] - .02)); add(E4, 'glow', sheet(CUT[1] + .02, 6.8));

  /* white armour over a red under-layer */
  for (const [g, d] of [[shL, 1], [shR, -1]]) {
    add(g, 'white', armour(d, 1.76, 4.0, 1, 0, .042));
    add(g, 'red', armour(d, 1.8, 4.32, 1.1, -.014, .03));
    const z = (a, b) => d > 0 ? [a, b] : [-b, -a];
    add(g, 'black', plate([[2.02, -.1], [2.1, -.065], [2.75, -.06], [2.68, -.095]], ...z(.09, .134), .004));
  }
  add(A1, 'black', plate([[1.7, -.27], [1.7, -.01], [2.5, -.01], [2.3, -.25]], -.07, .07, .01));
  add(A1, 'glow', [0, 1, 2, 3].map(i => plate([[1.79 + i * .1, -.23], [1.84 + i * .1, -.04], [1.875 + i * .1, -.04], [1.825 + i * .1, -.23]], -.074, .074, 0)));
  /* habaki */
  add(A1, 'copper', plate([[1.46, -.325], [1.46, .008], [1.74, .008], [1.7, -.06], [1.74, -.31]], -.088, .088, .014));
  add(A1, 'graphite', plate([[1.52, -.33], [1.52, .01], [1.545, .01], [1.545, -.33]], -.092, .092, .003));

  /* B: the spine blade, a second sword with its own hidden edge */
  const slotsB1 = [slot(3.42, 3.92, .175, .07), slot(4.02, 4.5, .175, .07)], slotsB2 = [circle(5.62, .165, .038), slot(5.76, 6.25, .165, .06), circle(6.42, .165, .03), circle(6.55, .165, .022)];
  add(B, 'blade', edgeB(3.1, SEAM - .006)); add(B2, 'blade', edgeB(SEAM + .006, 6.85), tipB(6.85, 7.65));
  add(B, 'graphite', plate([[3.05, .09], [3.05, .3], [3.25, TOP], [SEAM - .006, TOP], [SEAM - .006, .09]], -.054, .054, .012, slotsB1));
  add(B2, 'graphite', plate([[SEAM + .006, .09], [SEAM + .006, TOP], [5.2, TOP], [5.26, TOP - .045], [5.42, TOP - .045], [5.5, TOP], [6.86, TOP], [6.86, .1]], -.052, .052, .012, slotsB2));
  add(B, 'red', plate([[3.3, TOP - .025], [3.36, TOP + .012], [4.6, TOP + .012], [4.66, TOP - .025]], -.03, .03, .006));
  add(B2, 'red', plate([[5.56, TOP - .025], [5.62, TOP + .01], [6.6, TOP + .01], [6.8, TOP - .025]], -.024, .024, .005));
  const posts = (g, l) => add(g, 'steel', l.map(s => plate([[s, -.1], [s, .11], [s + .07, .11], [s + .07, -.1]], -.02, .02, .004)));
  posts(postB, [3.45, 4.45]); posts(postT, [5.15, 5.9, 6.6]);
  // telescoping rail
  add(railB, 'steel', plate([[2.9, .1], [2.9, .24], [SEAM + .1, .24], [SEAM + .1, .1]], -.022, .022, .005, [0, 1, 2, 3, 4].map(i => slot(3.0 + i * .38, 3.28 + i * .38, .17, .05))));
  add(railB, 'steel', plate([[SEAM - .12, .2], [SEAM - .08, FOLD_N + .04], [SEAM + .06, FOLD_N + .04], [SEAM + .1, .2]], -.024, .024, .005), disc(SEAM, FOLD_N, .04, -.05, .05));
  // fold hinge
  add(B, 'graphite', plate([[4.45, .14], [4.62, .3], [4.8, FOLD_N + .07], [4.97, FOLD_N + .05], [4.97, FOLD_N - .04], [4.86, .22], [4.86, .14]], -.074, .074, .012));
  add(B2, 'graphite', plate([[5.3, .15], [5.16, .3], [5.02, FOLD_N + .07], [4.84, FOLD_N + .04], [4.84, FOLD_N - .03], [4.95, .2], [4.95, .15]], -.04, .04, .008));
  add(B, 'steel', disc(SEAM, FOLD_N, .058, -.09, .09)); add(B, 'red', disc(SEAM, FOLD_N, .028, -.097, .097, .006));

  /* sub-grip on B: black ribs in a silver frame */
  const sg1 = [[1.46, .05], [1.46, .27], [1.6, .32], [2.18, .335], [2.3, .28], [2.36, .05]], sg2 = [[2.42, .05], [2.36, .28], [2.26, .335], [2.9, .33], [3.2, .28], [3.32, .05]];
  add(B, 'black', plate([[1.43, .03], [1.43, .29], [1.6, .335], [2.92, .345], [3.3, .28], [3.42, .03]], -.082, .082, .012));
  for (const sg of [sg1, sg2]) {
    add(B, 'steel', both(sg, .078, .104, .006, [offset(sg, -.026)]));
    const s0 = Math.min(...sg.map(p => p[0])) + .12, s1 = Math.max(...sg.map(p => p[0])) - .15;
    add(B, 'black', [0, 1, 2, 3].flatMap(i => both([[s0, .092 + i * .048], [s0, .12 + i * .048], [s1, .12 + i * .048], [s1, .092 + i * .048]], .07, .1, .007)));
  }
  add(B, 'steel', screws([[1.55, .11], [2.24, .1], [3.18, .1]], .11));
  add(tang, 'graphite', plate([[1.41, .07], [1.41, .27], [2.7, .27], [2.7, .07]], -.062, .062, .012, [0, 1, 2].map(i => slot(1.6 + i * .3, 1.82 + i * .3, .17, .07))));
  add(tang, 'white', plate([[1.4, .06], [1.39, .29], [1.45, .29], [1.45, .06]], -.07, .07, .008));

  /* receiver */
  const core = [[.14, -.2], [.3, -.34], [.62, -.37], [.86, -.41], [1.1, -.36], [1.5, -.345], [1.5, .0], [1.395, .02], [1.395, .34], [1.08, .39], [.86, .33], [.56, .37], [.27, .32], [.13, .18]];
  add(rec, 'black', plate(core, -.1, .1, .02));
  const up = [[.9, .1], [.92, .3], [1.09, .365], [1.375, .32], [1.375, .05], [1.12, .02]], lo = [[.92, -.12], [1.1, -.02], [1.48, -.02], [1.44, -.2], [1.48, -.325], [1.1, -.335], [.9, -.38]];
  for (const o of [up, lo]) { add(rec, 'red', both(offset(o, .02), .09, .124, .006)); }
  add(rec, 'white', both(up, .1, .158, .018)); add(rec, 'white', both(lo, .1, .158, .018, [slot(1.16, 1.4, -.11, .05)]));
  add(rec, 'steel', screws([[1.02, -.28], [1.3, .1, .016]], .166));
  add(rec, 'graphite', plate([[.5, .33], [.56, .43], [.98, .45], [1.1, .37], [1.0, .3]], -.06, .06, .012)); // spine housing
  add(rec, 'red', plate([[.5, .4], [.38, .56], [.43, .58], [.66, .43]], -.028, .028, .006));             // release lever
  add(hook, 'black', plate([[.86, -.38], [1.16, -.35], [1.13, -.46], [.97, -.6], [.7, -.73], [.56, -.75], [.74, -.62], [.86, -.5]], -.05, .05, .014)); // finger hook
  for (const z of [.055, -.055]) {
    const P = [pt(1.12, -.33, z), pt(1.2, -.43, z), pt(1.42, -.45, z), pt(1.6, -.4, z), pt(1.66, -.3, z * .9)];
    add(rec, 'black', tube(P, .026)); const c = new THREE.CatmullRomCurve3(P);
    for (const t of [.3, .72]) add(rec, 'copper', tube([c.getPointAt(t - .035), c.getPointAt(t), c.getPointAt(t + .035)], .034, 4));
  }

  /* drum */
  add(drum, 'graphite', disc(HUB, 0, .298, -.2, .2, .022));
  add(drum, 'steel', [1, -1].flatMap(d => [ring(HUB, 0, .235, .262, d > 0 ? .19 : -.214, d > 0 ? .214 : -.19), ring(HUB, 0, .03, .05, d > 0 ? .19 : -.216, d > 0 ? .216 : -.19)]));
  add(drum, 'black', disc(HUB, 0, .23, -.206, .206, .006));
  for (let i = 0; i < 3; i++) { const a = PI / 2 + i * 2 * PI / 3, q = [HUB + .135 * Math.cos(a), .135 * Math.sin(a)]; add(drum, 'steel', disc(...q, .058, -.213, .213, .006)); add(drum, 'glow', disc(...q, .042, -.22, .22, .012)); }
  for (let i = 0; i < 12; i++) { const a = (i + .5) / 12 * 2 * PI, c = Math.cos(a), d = Math.sin(a), f = (r, w) => [HUB + r * c - w * d, r * d + w * c]; add(drum, 'black', plate([f(.272, -.012), f(.272, .012), f(.292, .012), f(.292, -.012)], -.204, .204, 0)); }

  /* wing guards */
  const claw = [[-.09, -.07], [-.07, .08], [.16, .125], [.52, .1], [1.08, -.07], [.6, -.015], [.5, -.06], [.2, -.1]], root0 = [[-.1, -.06], [-.08, .07], [.13, .095], [.3, .055], [.22, -.08]];
  const wings = {};
  const wing = (name, parent, s, n, d, z0, flip, k = 1) => {
    const g = joint(name, parent, s, n), f = l => l.map(p => [s + p[0] * k, n + p[1] * k * flip]), z = (a, b) => d > 0 ? [z0 + a * k, z0 + b * k] : [-z0 - b * k, -z0 - a * k];
    add(g, 'graphite', plate(f(claw), ...z(0, .036), .015 * k)); add(g, 'white', plate(f(root0), ...z(.006, .046), .008)); add(g, 'red', disc(s, n, .042 * k, ...z(0, .06), .006));
    return wings[name] = g;
  };
  for (const d of [1, -1]) { const q = d > 0 ? 'L' : 'R'; wing('WingUp_' + q, root, 1.22, .22, d, .16, 1); wing('WingLow_' + q, root, 1.22, -.22, d, .16, -1); wing('FinUp_' + q, B, 3.2, .23, d, .056, 1, .5); wing('FinLow_' + q, B, 3.2, .1, d, .056, -1, .5); }

  /* grip: tsuba, tsuka-ito, mechanical pommel */
  const arm = [...Array.from({ length: 31 }, (_, i) => { const a = -PI * .78 + i / 30 * PI * 1.56; return [HUB + .385 * Math.cos(a), .385 * Math.sin(a)]; }), [.02, .2], [.02, -.2]];
  add(grip, 'white', both(arm, .1, .185, .02, [circle(HUB, 0, .308, 48)]));
  add(grip, 'red', both(arm.map(([s, n]) => [HUB + (s - HUB) * 1.035, n * 1.035]), .085, .125, .006, [circle(HUB, 0, .308, 48)]));
  add(grip, 'steel', screws([[.1, .12, .02], [.1, -.12, .02]], .192));
  const mokko = a => .43 + .075 * Math.pow(Math.abs(Math.cos(2 * a + PI / 2)), .8) - .03 * Math.pow(Math.abs(Math.sin(a)), 6);
  const arcHole = (a0, a1, r0, r1) => { const o = []; for (let i = 0; i <= 8; i++) { const a = lerp(a0, a1, i / 8); o.push([r1 * Math.cos(a), r1 * Math.sin(a)]); } for (let i = 8; i >= 0; i--) { const a = lerp(a0, a1, i / 8); o.push([r0 * Math.cos(a), r0 * Math.sin(a)]); } return o; };
  const suk = [0, 1, 2, 3].map(i => arcHole(PI / 4 + i * PI / 2 - .36, PI / 4 + i * PI / 2 + .36, .29, .40));
  add(grip, 'graphite', cross(mokko, -.035, .03, .012, suk)); add(grip, 'steel', cross(a => mokko(a) + .016, -.018, .012, .006, [Array.from({ length: 96 }, (_, i) => { const a = i / 96 * 2 * PI, r = mokko(a) - .02; return [r * Math.cos(a), r * Math.sin(a)]; })]));
  const oval = (h, w) => a => 1 / Math.sqrt((Math.cos(a) / h) ** 2 + (Math.sin(a) / w) ** 2);
  add(grip, 'copper', cross(oval(.235, .185), -.058, .05, .006));
  add(grip, 'same', gripTube(-2.3, -.06, 0));
  for (const d of [1, -1]) for (const ph of [0, PI]) add(grip, 'ito', itoBand(d, ph, -2.2, -.24));
  add(grip, 'graphite', gripTube(-.25, -.05, .032)); add(grip, 'steel', gripTube(-.27, -.235, .04), gripTube(-2.2, -2.165, .04));
  add(grip, 'red', both([[-1.32, -.02], [-1.26, .028], [-.98, .028], [-.92, -.02]], .1, .134, .012)); // menuki
  const pom = [[-2.18, .2], [-2.18, -.19], [-2.5, -.2], [-2.7, -.3], [-2.98, -.4], [-2.86, -.22], [-2.93, .04], [-2.8, .2]];
  // telescoping haft, stored inside the grip
  const rod = (a, b, r) => loft(stations(a, b, .12).map(s => Array.from({ length: 16 }, (_, i) => ({ p: pt(s, r * Math.cos(i / 8 * PI), r * Math.sin(i / 8 * PI)), u: s, v: i / 16 }))), .6);
  add(pole1, 'graphite', rod(-2.2, -.12, .088)); add(pole1, 'steel', rod(-2.2, -2.1, .096), rod(-.3, -.24, .096)); add(pole1, 'red', rod(-2.08, -2.03, .094));
  add(pole2, 'steel', rod(-2.3, -.16, .07)); add(pole2, 'black', [0, 1, 2, 3, 4, 5].map(i => rod(-2.05 + i * .3, -1.85 + i * .3, .076)));
  { const g = new THREE.BoxGeometry(1, .022, .022); add(wire, 'hot', finish(g)); }
  add(pomN, 'black', plate(pom, -.125, .125, .02, [circle(-2.79, .08, .036)]));
  const pf = [[-2.24, .16], [-2.24, -.15], [-2.48, -.16], [-2.62, -.05], [-2.62, .16]];
  add(pomN, 'steel', both(pf, .12, .145, .006, [offset(pf, -.024)])); add(pomN, 'graphite', [0, 1, 2, 3].flatMap(i => both([[-2.55, -.09 + i * .06], [-2.55, -.055 + i * .06], [-2.29, -.055 + i * .06], [-2.29, -.09 + i * .06]], .11, .14, .008)));
  add(pomN, 'red', both([[-2.68, -.27], [-2.62, -.21], [-2.76, -.23], [-2.86, -.3]], .11, .134, .006));

  for (const g of [pole1, pole2, pomN]) { grip.add(g); g.userData.o = pt(HUB, 0); }
  /* merge per node + material */
  let tris = 0;
  for (const g of buckets) {
    for (const [mat, list] of Object.entries(g.userData.b)) {
      const geo = mergeGeometries(list); if (g.userData.o) geo.translate(-g.userData.o.x, -g.userData.o.y, 0);
      const m = new THREE.Mesh(geo, M[mat]); m.name = `${g.name}_${mat}`; m.castShadow = m.receiveShadow = true; g.add(m); tris += geo.attributes.position.count / 3;
    }
    g.userData = {};
  }

  /* ---------- rig ---------- */
  const m1 = new THREE.Matrix4(), m2 = new THREE.Matrix4(), about = (q, a) => new THREE.Matrix4().makeTranslation(q.x, q.y, 0).multiply(m1.makeRotationZ(a)).multiply(m2.makeTranslation(-q.x, -q.y, 0));
  const C = new V3(0, R, 0), P = pt(SEAM, FOLD_N), up4 = pt(4.5, 1).sub(pt(4.5, 0)), hubB = pt(2.4, .17), hub = pt(HUB, 0);
  const Cg = C.clone().sub(hub), slideM = d => about(C, d / R), slideG = d => about(Cg, d / R), set = (g, m) => m.decompose(g.position, g.quaternion, g.scale);
  const fanP = pt(1.6, .05), segP = CUT.map(c => pt(c - .5, -.14)), shP = pt(1.95, -.06), axisB = pt(2.41, .17).sub(hubB).normalize();
  const M4 = () => new THREE.Matrix4(), T3 = (x, y, z) => M4().makeTranslation(x, y, z), around = (q, m) => T3(q.x, q.y, q.z).multiply(m).multiply(T3(-q.x, -q.y, -q.z));
  const tipA = pt(TIP, TOP), tipB2 = pt(7.65, TOP), poleEnd = pt(-2.2, 0).sub(hub), pomTop = pt(-2.25, 0).sub(hub);
  function pose(p) {
    set(A2, slideM(p.slide).multiply(about(P, p.fold))); set(B2, slideM(p.slide).multiply(about(P, p.foldB)));
    [A3, A4].forEach((g, i) => set(g, slideM(p.seg).multiply(about(segP[i], p.curl))));
    const rm = slideM(p.slide - p.stow * .42); set(railA, rm); set(railB, rm);
    postB.position.copy(up4).multiplyScalar(p.posts * .125); postT.position.copy(postB.position);
    const free = M4().makeRotationZ(p.br).multiply(M4().makeRotationY(p.yaw)).multiply(M4().makeRotationAxis(axisB, p.roll));
    set(B, T3(up4.x * p.lift + p.bx, up4.y * p.lift + p.by + p.hop, p.bz).multiply(around(hubB, free)).multiply(slideM(p.bslide)).multiply(about(fanP, p.bfan)));
    const e = Math.min(p.lift, .125); for (const g of [E1, E2, E3, E4]) g.position.copy(up4).multiplyScalar(e);
    const z = p.shell * .05 + p.sz;
    set(shL, slideM(p.shell * .42 + p.sfwd).multiply(about(shP, p.srot))); set(shR, slideM(p.shell * .42 + p.sfwd).multiply(about(shP, -p.srotR))); shL.position.z = z; shR.position.z = -z;
    set(tang, slideM(-p.tang));
    drum.rotation.z = p.drum; hook.rotation.z = p.hook * 1.35;
    grip.rotation.z = p.grip; grip.position.set(hub.x - p.gout, hub.y, 0);
    set(pole1, slideG(-1.8 * p.pole)); set(pole2, slideG(-3.7 * p.pole)); set(pomN, slideG(-3.7 * p.pole));
    if (p.pom) { pomN.position.x -= 1.5 * p.pom; pomN.position.y -= 2.3 * p.pom; }
    for (const q of ['L', 'R']) { wings['WingUp_' + q].rotation.z = p.wing; wings['WingLow_' + q].rotation.z = -p.wingLow; wings['FinUp_' + q].rotation.z = p.fin; wings['FinLow_' + q].rotation.z = -p.fin; }
    // energy string: tip to tip (弓) or grip to pommel (鎖鎌)
    if (p.str > 0) {
      root.updateMatrixWorld(true); const inv = root.matrixWorld.clone().invert(), at = (g, v) => v.clone().applyMatrix4(g.matrixWorld).applyMatrix4(inv);
      const a = p.bow ? at(A4, tipA) : at(grip, poleEnd), b = p.bow ? at(B2, tipB2) : at(pomN, pomTop), d = b.clone().sub(a);
      wire.position.copy(a).add(b).multiplyScalar(.5); wire.rotation.set(0, 0, Math.atan(d.y / d.x)); wire.scale.set(d.length() * p.str, 1, 1);
    } else { wire.position.set(3, -.12, 0); wire.rotation.set(0, 0, 0); wire.scale.set(.01, .1, .1); }
    probe.position.x = p.glow;
    M.glow.emissiveIntensity = 1.05 + p.glow * .45; M.hot.emissiveIntensity = p.glow * 1.6;
  }
  pose(evaluate('uchigatana', 0));
  return { root, materials: M, pose, tris };
}

export function clips(rig, fps = 30, dur = 2.6) {
  const out = [], nodes = []; rig.root.traverse(o => { if (o.isGroup && o !== rig.root) nodes.push(o); });
  for (const mode of MODES.slice(1)) {
    const N = Math.round(dur * fps), times = [], tr = nodes.map(() => [[], [], []]);
    for (let i = 0; i <= N; i++) { times.push(i / fps); rig.pose(evaluate(mode, i / N)); nodes.forEach((n, k) => { tr[k][0].push(...n.position.toArray()); tr[k][1].push(...n.quaternion.toArray()); tr[k][2].push(...n.scale.toArray()); }); }
    const moves = (a, w) => a.some((v, i) => Math.abs(v - a[i % w]) > 1e-5), tracks = [];
    nodes.forEach((n, k) => { if (moves(tr[k][0], 3)) tracks.push(new THREE.VectorKeyframeTrack(n.name + '.position', times, tr[k][0])); if (moves(tr[k][1], 4)) tracks.push(new THREE.QuaternionKeyframeTrack(n.name + '.quaternion', times, tr[k][1])); });
    nodes.forEach((n, k) => { if (n.name === 'String' && moves(tr[k][2], 3)) tracks.push(new THREE.VectorKeyframeTrack('String.scale', times, tr[k][2])); });
    out.push(new THREE.AnimationClip(mode, -1, tracks));
  }
  rig.pose(evaluate('uchigatana', 0)); return out;
}
