// 可変刀 — procedural transforming katana.
// Flat design space: s = distance along the blade (tip +), n = toward the spine (edge is -), z = thickness.
// pt() bends that space onto one circle, so every sliding part travels exactly along the sori (curvature).
// 1 unit = 10 cm.
import * as THREE from 'three';
import { FORMS, MODES, evaluate } from './forms.js';
export { FORMS, MODES, evaluate };
import { LINKS, LEN, HOME, BASE, LAYER, Z0 } from './rule.js'; import { attachSkin } from './skin.js'; import SKIN_DATA from './skin.json' with { type: 'json' };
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
    g.fillStyle = '#5a5e66'; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 2600; i++) { g.globalAlpha = .05 + r() * .07; g.fillStyle = r() > .5 ? '#8f949a' : '#25272a'; g.fillRect(r() * W, r() * H, 40 + r() * 260, 1); }
    g.globalAlpha = 1; g.fillStyle = '#3a3d43'; g.fillRect(0, 0, W, H * .2);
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
function wearMap() { // green scales roughness: soft handling smudges under hairline scratches
  return canvas(512, 512, (g, W, H) => {
    const r = rng(41), at = (f) => { for (const x of [-W, 0, W]) for (const y of [-H, 0, H]) f(x, y); };
    g.fillStyle = 'rgb(0,150,255)'; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 60; i++) { const x = r() * W, y = r() * H, q = 30 + r() * 80, v = r() > .5 ? 235 : 95; at((X, Y) => { const d = g.createRadialGradient(x + X, y + Y, 0, x + X, y + Y, q); d.addColorStop(0, `rgba(0,${v},255,.3)`); d.addColorStop(1, `rgba(0,${v},255,0)`); g.fillStyle = d; g.fillRect(x + X - q, y + Y - q, q * 2, q * 2); }); }
    for (let i = 0; i < 520; i++) { const x = r() * W, y = r() * H, a = (r() - .5) * (r() > .85 ? 3 : .35), l = 10 + r() * 90; g.strokeStyle = `rgba(0,${r() > .3 ? 255 : 80},255,${.15 + r() * .4})`; g.lineWidth = .5 + r() * .7; at((X, Y) => { g.beginPath(); g.moveTo(x + X, y + Y); g.lineTo(x + X + l * Math.cos(a), y + Y + l * Math.sin(a)); g.stroke(); }); }
  });
}

function materials() {
  const [bc, br] = bladeMaps(), S = THREE.MeshStandardMaterial, P = THREE.MeshPhysicalMaterial;
  const wear = tex(wearMap(), false, .8, .8), metal = (color, roughness, o) => new P({ color, metalness: 1, roughness, roughnessMap: wear, metalnessMap: wear, ...o });
  const m = { // real finishes, all black-iron in hue; parts separate by tone and polish
    blade: new S({ map: bc, metalness: 1, roughness: .62, roughnessMap: br, metalnessMap: br }),   // polished tool steel
    graphite: metal(0x4a4f57, .62),                                                              // blued forging
    black: metal(0x202327, .5),                                                                  // black oxide
    steel: metal(0xc2c6cc, .2),                                                                  // hard chrome
    white: metal(0x5b616a, .24),                                                                 // black chrome plate
    red: metal(0x2b313c, .36),                                                                   // temper-blued steel
    copper: metal(0x7d848e, .42),                                                                // brushed nickel
    onyx: new P({ color: 0x030304, metalness: 0, roughness: .05, ior: 1.7, clearcoat: 1, clearcoatRoughness: .01 }), // the sphere: polished black glass
    lacquer: new P({ color: 0x050608, metalness: 0, roughness: .2, ior: 1.6, clearcoat: 1, clearcoatRoughness: .04 }), // smooth black outer shell
    hilt: new P({ color: 0x0b0c0e, metalness: 0, roughness: .5, roughnessMap: wear, clearcoat: .35, clearcoatRoughness: .3 }), // moulded black polymer
    glow: new S({ color: 0x000410, emissive: 0x0058ff, emissiveIntensity: 3, roughness: .25 }),
    hot: new S({ color: 0x000614, emissive: 0x2484ff, emissiveIntensity: 4, roughness: .25 }),
  };
  m.laser = new S({ color: 0x000814, emissive: 0x1f78ff, emissiveIntensity: 2.8, roughness: .3 });
  // light sits inside the lens: the middle runs hotter than the rim
  for (const k of ['glow', 'hot']) m[k].onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  { float q = abs(dot(normalize(vNormal), normalize(vViewPosition))); totalEmissiveRadiance *= .55 + .75 * q * q; totalEmissiveRadiance.g += totalEmissiveRadiance.b * .1 * pow(q, 6.); }'); };
  // the charge: uv.x is the distance along the sword, and light stands only as far as the front has come
  const front = m.laser.front = { value: 0 };
  m.laser.onBeforeCompile = sh => { sh.uniforms.uFront = front; sh.vertexShader = 'varying float vS;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vS = uv.x;');
    sh.fragmentShader = 'varying float vS; uniform float uFront;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n { float q = abs(dot(normalize(vNormal), normalize(vViewPosition))), d = vS - uFront; totalEmissiveRadiance *= (.55 + .75 * q * q) * (mix(1., .3, smoothstep(-.35, .1, d)) + 1.6 * exp(-d * d * 14.) * step(1.6, uFront) * step(uFront, 8.6)); }'); };
  // the skin has no normals: every plate is flat
  m.plate = metal(0x23272e, .3, { flatShading: true }); m.spark = new S({ color: 0x000814, emissive: 0x1460ff, emissiveIntensity: 1.1, roughness: .3, flatShading: true });
  m.spark.onBeforeCompile = sh => { sh.uniforms.uFront = front; sh.vertexShader = 'varying float vS;\n' + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n vS = uv.x;');
    sh.fragmentShader = 'varying float vS; uniform float uFront;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance *= mix(1., .3, smoothstep(-.35, .1, vS - uFront));'); };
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
export const FRAME = { pt: (s, n = 0, z = 0) => pt(s, n, z), sectionA: s => sectionA(s) };
export const edgeN = s => lerp(-.30, -.25, clamp((s - 1.5) / 6.3));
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
function bar(pts, s0, s1, bev, holes = []) {
  const g = extrude(pts, s0, s1, bev, holes), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) { const q = pt(p.getZ(i), p.getX(i), p.getY(i)); p.setXYZ(i, q.x, q.y, q.z); }
  return finish(g);
}
// plate standing across the grip axis (tsuba, seppa). fn(angle) -> radius

/* ---------- assembly ---------- */
export function buildKatana(skinData = SKIN_DATA) {
  const M = materials(), root = new THREE.Group(); root.name = 'Katana';
  const buckets = [];
  const node = (name, parent = root) => { const g = new THREE.Group(); g.name = name; parent.add(g); g.userData.b = {}; buckets.push(g); return g; };
  const add = (g, mat, ...geos) => (g.userData.b[mat] ??= []).push(...geos.flat());
  // node whose origin sits on a joint; geometry is still authored in sword space
  const joint = (name, parent, s, n) => { const g = node(name, parent), q = pt(s, n); g.userData.o = q; g.position.copy(q); if (parent.userData.o) g.position.sub(parent.userData.o); return g; };

  const A1 = node('BladeA_Base'), A2 = node('BladeA_Tip'), B = node('BladeB'), B2 = node('BladeB_Tip', B), A3 = node('BladeA_Seg3', A2), A4 = node('BladeA_Seg4', A3), A5 = node('BladeA_Seg5', A4), pole1 = node('Pole_1'), pole2 = node('Pole_2'), knee = node('Knee'), probe = node('GlowProbe'), own = node('Probe_state'), tang = node('BladeB_Tang', B), railA = node('Rail_A'), railB = node('Rail_B', B), postB = node('Posts_Base', B), postT = node('Posts_Tip', B2);
  const E1 = node('Energy_Base', A1), E2 = node('Energy_Tip', A2), E3 = node('Energy_Seg3', A3), E4 = node('Energy_Seg4', A4), E5 = node('Energy_Seg5', A5), rec = node('Receiver'), hook = joint('Hook', root, 1.0, -.36), drum = joint('Drum', root, HUB, 0), grip = joint('Grip', root, HUB, 0), latch = joint('Latch', root, 1.2, .39), guard = joint('GuardBlade', hook, .62, -.7), trig = joint('Trigger', grip, -.66, -.17), lock = joint('TriggerLock', grip, -.46, -.17), mon = joint('Monitor', root, .93, .47), pomN = node('Pommel'), claws = [0, 1, 2].map(i => joint('Anchor_' + i, pomN, -2.42, i ? -.06 : .19));
  const shL = node('Armour_L', A1), shR = node('Armour_R', A1);
  const subL = joint('Feather_L', shL, 1.95, -.06), subR = joint('Feather_R', shR, 1.95, -.06), spL = node('ArmourPin_L', A1), spR = node('ArmourPin_R', A1);
  const boltA = node('Bolt_Seam', A1), lever = joint('Lever', root, .54, .41), tsuba = node('Tsuba'), dial = joint('Dial', root, HUB, 0), balls = [1, -1].map(d => joint('Sphere_' + (d > 0 ? 'L' : 'R'), root, HUB, 0)), CYL = [.84, 1.34], cyl = joint('Cylinder', root, 1.09, 0);
  const lowB = node('PostsLow_Base', B), lowT = node('PostsLow_Tip', B2);
  const shoe = node('MastShoe'), mast = node('MastStage'), fanL = node('FanLink'), tether = node('Tether', grip);

  const meter = (g, s, n, z, w, sides = [1, -1]) => { for (const d of sides) { const f = l => turned(s, n, d > 0 ? l.map(([a, b]) => [a * w, z + b * w]) : l.map(([a, b]) => [a * w, -z - b * w]).reverse(), 40), eye = Array.from({ length: 10 }, (_, k) => [.6 * Math.cos(k / 9 * PI / 2), .1 + .34 * Math.sin(k / 9 * PI / 2)]);
    add(g, 'steel', f([[.84, -.1], [1, -.1], [1, .16], [.94, .24], [.86, .2], [.84, -.1]])); add(g, 'black', f([[0, -.1], [.85, -.1], [.85, .05], [0, .05]])); add(g, 'glow', f([[.64, .04], [.78, .04], [.78, .12], [.64, .12], [.64, .04]])); add(g, 'onyx', f([[0, .04], [.6, .04], ...eye])); add(g, 'glow', f([[0, .4], [.17, .4], [.15, .44], [0, .465]])); } };
  const turnX = (prof, seg = 20) => { const g = new THREE.LatheGeometry(prof.map(([x, w]) => new THREE.Vector2(Math.max(w, 1e-4), x)), seg); g.rotateZ(-PI / 2); return finish(g, .5); };
  /* A: the cutting blade */
  add(A1, 'blade', bladeA(1.45, SEAM - .006));
  const CUT = [5.5, 6.1, 6.7], gapS = .005;
  add(A2, 'blade', bladeA(SEAM + .006, CUT[0] - gapS)); add(A3, 'blade', bladeA(CUT[0] + gapS, CUT[1] - gapS)); add(A4, 'blade', bladeA(CUT[1] + gapS, CUT[2] - gapS)); add(A5, 'blade', bladeA(CUT[2] + gapS, TIP));
  // core links hidden inside the neighbouring segment until the blade comes apart
  const link = c => [plate([[c - .62, -.165], [c - .62, -.115], [c + .1, -.115], [c + .1, -.165]], -.009, .009, .002)];
  [A3, A4, A5].forEach((g, i) => { const c = CUT[i]; add(g, 'hot', link(c)); add(g, 'steel', plate([[c - .6, -.2], [c - .6, -.175], [c + .1, -.175], [c + .1, -.2]], -.012, .012, .002), plate([[c - .6, -.105], [c - .6, -.08], [c + .1, -.08], [c + .1, -.105]], -.02, .02, .002), disc(c - .5, -.14, .032, -.07, .07, .004)); meter(g, c - .5, -.14, .066, .06); });
  const rail = [[2.75, -.15], [2.85, -.05], [SEAM + .2, -.05], [SEAM + .3, -.15]];
  add(railA, 'graphite', plate(rail, -.027, .027, .006, [0, 1, 2, 3, 4].map(i => slot(2.98 + i * .38, 3.24 + i * .38, -.1, .045))));
  // when the spine blade is away the lower rail carries the fold: its end takes the pin between two cheeks of the point section
  add(railA, 'steel', disc(5.14, -.1, .05, -.03, .03, .004)); add(A2, 'steel', disc(4.84, -.1, .03, -.1, .1, .004)); add(A2, 'black', both([[4.76, -.16], [4.75, -.05], [4.82, .0], [5.2, .0], [5.24, -.03], [5.2, -.065], [4.94, -.07], [4.92, -.16], [4.84, -.19]], .07, .092, .006)); meter(A2, 4.84, -.1, .092, .085);
  add(railA, 'steel', plate([[2.8, -.055], [2.8, -.02], [SEAM + .2, -.02], [SEAM + .2, -.055]], -.03, .03, .006));
  add(railA, 'hot', energyWedge(2.85, SEAM + .05), plate([[2.9, -.125], [2.9, -.075], [SEAM, -.075], [SEAM, -.125]], -.012, .012, 0));
  const sheet = (a, b) => plate([[a, -.13], [a, .014], [b, .014], [b, -.13]], -.013, .013, 0);
  const grille = (a, b) => { const k = Math.max(1, Math.round((b - a) / .27)), w = (b - a) / k; return plate([[a, -.128], [a, .012], [b, .012], [b, -.128]], -.017, .017, .002, Array.from({ length: k }, (_, i) => slot(a + i * w + .035, a + (i + 1) * w - .055, -.058, .05))); };
  add(E1, 'black', grille(1.5, SEAM - .06)); [[E2, SEAM, CUT[0]], [E3, CUT[0], CUT[1]], [E4, CUT[1], CUT[2]], [E5, CUT[2], 6.88]].forEach(([g, a, b]) => add(g, 'black', grille(a + .02, b - .02)));
  add(E1, 'laser', sheet(1.5, SEAM - .06)); add(E2, 'laser', sheet(SEAM + .06, CUT[0] - .02)); add(E3, 'laser', sheet(CUT[0] + .02, CUT[1] - .02)); add(E4, 'laser', sheet(CUT[1] + .02, CUT[2] - .02)); add(E5, 'laser', sheet(CUT[2] + .02, 6.86));

  /* white armour over a red under-layer */
  for (const [g, d] of [[shL, 1], [shR, -1]]) {
    add(g, 'white', armour(d, 1.76, 4.0, 1, 0, .042));
    add(d > 0 ? subL : subR, 'red', armour(d, 1.8, 4.32, 1.1, -.014, .03)); add(d > 0 ? subL : subR, 'glow', plate([[3.3, -.075], [3.3, -.055], [4.0, -.05], [4.0, -.06]], ...(d > 0 ? [.05, .078] : [-.078, -.05]), 0));
    add(d > 0 ? spL : spR, 'steel', disc(1.95, -.06, .036, ...(d > 0 ? [0, .1] : [-.1, 0]), .005), disc(1.95, -.06, .05, ...(d > 0 ? [.045, .058] : [-.058, -.045]), .003));
    const z = (a, b) => d > 0 ? [a, b] : [-b, -a];
    add(g, 'lacquer', plate([[2.3, -.1], [2.36, -.065], [3.0, -.06], [2.94, -.095]], ...z(.09, .13), .008));
  }
  add(A1, 'black', plate([[1.7, -.27], [1.7, -.01], [2.5, -.01], [2.3, -.25]], -.07, .07, .01));
  for (const [x, w] of [[1.84, .056], [1.98, .046], [2.1, .037]]) meter(A1, x, -.2, .07, w);
  add(A1, 'steel', plate([[2.5, -.082], [2.5, -.05], [4.68, -.05], [4.68, -.082]], -.066, .066, .004));
  add(A1, 'glow', plate([[2.6, -.0695], [2.6, -.0625], [4.6, -.0625], [4.6, -.0695]], -.068, .068, 0));
  // seam bolts: withdraw before anything moves, shoot home when it stops
  add(A1, 'black', both([[4.3, -.17], [4.36, -.1], [4.72, -.1], [4.72, -.17]], .036, .07, .006));
  add(boltA, 'steel', both([[4.4, -.152], [4.4, -.118], [5.02, -.118], [5.06, -.135], [5.02, -.152]], .052, .078, .005)); add(boltA, 'glow', both([[4.46, -.14], [4.46, -.13], [4.62, -.13], [4.62, -.14]], .07, .081, 0));
  /* habaki */
  add(A1, 'copper', plate([[1.46, -.325], [1.46, .008], [1.74, .008], [1.7, -.06], [1.74, -.31]], -.088, .088, .014));
  add(A1, 'graphite', plate([[1.52, -.33], [1.52, .01], [1.545, .01], [1.545, -.33]], -.092, .092, .003));

  // laser edge: a thin blade of light sheathed in the steel; it stands proud of the edge as the lock opens
  const LASER = [[A1, 1.8, SEAM - .01], [A2, SEAM + .01, CUT[0] - .01], [A3, CUT[0] + .01, CUT[1] - .01], [A4, CUT[1] + .01, CUT[2] - .01], [A5, CUT[2] + .01, 8.32]].map(([g, a, b], i) => {
    const L = node('CutEdge_' + (i + 1), g), m = (a + b) / 2; if (i < 4) b -= .02; // room for the straight stroke on a curved edge
    add(L, 'steel', loft(stations(a, b, .12).map(x => { const e = sectionA(x).e, k = Math.min(1, (x - 1.7) / .5, (8.34 - x) / .5 + .04), q = shear(x) * (x > 3.5 ? smooth(3.5, 4.6, x) : 0); return [[e - .072 * k, 0], [e - .01, .0075], [e + .03, .0055], [e + .03, -.0055], [e - .01, -.0075]].map(([n, z]) => ({ p: pt(x + q * n, n, z), u: x, v: n })); })));
    const W = node('WideEdge_' + (i + 1), g); // lies inside the blade, moves out with the light on its edge
    add(W, 'steel', loft(stations(a, b, .12).map(x => { const e = sectionA(x).e, k = Math.min(1, (x - 1.76) / .4, (8.36 - x) / .3 + .1), q = shear(x) * (x > 3.5 ? smooth(3.5, 4.6, x) : 0), lo = e + .26 - .225 * k; return [[lo, 0], [lo + .05 * k, .009], [e + .265, .009], [e + .265, -.009], [lo + .05 * k, -.009]].map(([n, z]) => ({ p: pt(x + q * n, n, z), u: x, v: n })); }), .2));
    { const u = Math.max(a + .06, 1.95), v = Math.min(b - .06, 7.5), M = Math.max(2, Math.round((v - u) / .34)), w = (v - u) / M; for (let k = 0; k < M; k++) add(W, 'laser', loft([u + k * w + .05, u + (k + 1) * w - .05].map(x => { const e = sectionA(x).e, q = shear(x) * (x > 3.5 ? smooth(3.5, 4.6, x) : 0); return [[e + .165, .0105], [e + .182, .0105], [e + .182, -.0105], [e + .165, -.0105]].map(([n, z]) => ({ p: pt(x + q * n, n, z), u: x, v: n })); }))); }
    return { L, W, up: pt(m + .26 * shear(a), .26).sub(pt(m, 0)).divideScalar(.26) }; }); // each edge slides out along the diagonal of its seams, so they stay closed
  /* B: the spine blade, a second sword with its own hidden edge */
  const slotsB1 = [slot(3.42, 3.92, .175, .1), slot(4.0, 4.22, .165, .06)], slotsB2 = [circle(5.62, .165, .038), slot(5.74, 6.16, .172, .1), slot(6.24, 6.62, .172, .1)];
  add(B, 'blade', edgeB(3.1, SEAM - .006)); add(B2, 'blade', edgeB(SEAM + .006, 6.85), tipB(6.85, 7.65));
  { const lit = (a, b) => loft(stations(a, b, .15).map(x => [[-.045, 0], [.02, .007], [.05, 0], [.02, -.007]].map(([n, z]) => ({ p: pt(x, n, z), u: x, v: n })))); add(B, 'steel', lit(3.12, SEAM - .01)); add(B2, 'steel', lit(SEAM + .01, 6.85)); } // sheathed in the main blade until it leaves
  add(B, 'graphite', plate([[3.05, .09], [3.05, .3], [3.25, TOP], [4.24, TOP], [4.27, .215], [4.43, .215], [4.46, TOP], [SEAM - .006, TOP], [SEAM - .006, .09]], -.054, .054, .012, slotsB1));
  add(B2, 'graphite', plate([[SEAM + .006, .09], [SEAM + .006, TOP], [5.2, TOP], [5.26, TOP - .045], [5.42, TOP - .045], [5.5, TOP], [6.86, TOP], [6.86, .1]], -.052, .052, .012, slotsB2));
  add(B, 'red', plate([[3.3, TOP - .025], [3.36, TOP + .012], [4.1, TOP + .012], [4.16, TOP - .025]], -.03, .03, .006));
  add(B2, 'red', plate([[5.56, TOP - .025], [5.62, TOP + .01], [6.6, TOP + .01], [6.8, TOP - .025]], -.024, .024, .005));
  const post = (r, l) => l.map(s => { const a = pt(s, -.1), b = pt(s, .11), g = new THREE.CylinderGeometry(r, r, a.distanceTo(b), 14); g.rotateZ(Math.atan2(b.y - a.y, b.x - a.x) - PI / 2); g.translate((a.x + b.x) / 2, (a.y + b.y) / 2, 0); return finish(g); });
  const LB = [3.45, 3.95, 4.6], LT = [5.15, 5.85, 6.55];
  add(postB, 'steel', post(.026, LB)); add(postT, 'steel', post(.024, LT)); add(lowB, 'white', post(.016, LB)); add(lowT, 'white', post(.015, LT));
  // telescoping rail
  add(railB, 'steel', plate([[2.9, .1], [2.9, .24], [SEAM + .1, .24], [SEAM + .1, .1]], -.022, .022, .005, [0, 1, 2, 3, 4].map(i => slot(3.0 + i * .38, 3.28 + i * .38, .17, .05))));
  add(B, 'white', plate(circle(4.35, .288, .05, 28), -.03, .03, .006)); add(B, 'glow', disc(4.35, .288, .02, -.062, .062, .004));
  add(B, 'black', both([[4.22, .2], [4.28, .33], [4.42, .33], [4.48, .2]], .034, .056, .006, [circle(4.35, .288, .024)]));
  add(railB, 'steel', plate([[SEAM - .12, .2], [SEAM - .08, FOLD_N + .04], [SEAM + .06, FOLD_N + .04], [SEAM + .1, .2]], -.024, .024, .005), disc(SEAM, FOLD_N, .04, -.05, .05));
  // fold hinge
  add(B, 'graphite', plate([[4.45, .14], [4.62, .3], [4.8, FOLD_N + .05], [4.97, FOLD_N + .04], [4.97, FOLD_N - .04], [4.86, .22], [4.86, .14]], -.074, .074, .012));
  add(B2, 'graphite', plate([[5.3, .15], [5.16, .3], [5.02, FOLD_N + .05], [4.84, FOLD_N + .04], [4.84, FOLD_N - .03], [4.95, .2], [4.95, .15]], -.04, .04, .008));
  add(B2, 'white', disc(SEAM, FOLD_N, .055, -.1, .1, .012)); add(B, 'steel', ring(SEAM, FOLD_N, .036, .046, -.104, .104)); add(B, 'glow', disc(SEAM, FOLD_N, .026, -.106, .106, .006));

  // mast: a shoe on the back of the cutting blade, two stages, and the fork that carries the spine blade
  add(shoe, 'black', plate([[1.38, .004], [1.38, .13], [1.84, .13], [1.84, .004]], -.026, .026, .004), plate([[1.36, .118], [1.4, .165], [1.46, .19], [1.74, .19], [1.82, .165], [1.86, .118]], -.072, .072, .01)); add(shoe, 'graphite', plate([[1.49, .1], [1.49, .32], [1.71, .32], [1.71, .1]], -.05, .05, .008)); add(shoe, 'glow', plate([[1.44, .142], [1.44, .15], [1.78, .15], [1.78, .142]], -.0735, .0735, 0));
  add(mast, 'steel', plate([[1.515, -.02], [1.515, .3], [1.685, .3], [1.685, -.02]], -.038, .038, .006)); add(mast, 'glow', plate([[1.51, .27], [1.51, .278], [1.69, .278], [1.69, .27]], -.0395, .0395, 0));
  add(fanL, 'white', plate([[1.54, -.05], [1.54, .05], [1.56, .12], [1.64, .12], [1.66, .05], [1.66, -.05]], -.026, .026, .005)); add(fanL, 'steel', disc(1.6, .05, .04, -.12, .12, .006)); meter(fanL, 1.6, .05, .115, .085);
  /* sub-grip on B: black ribs in a silver frame */
  const sg1 = [[1.46, .05], [1.46, .27], [1.6, .32], [2.18, .335], [2.3, .28], [2.36, .05]], sg2 = [[2.42, .05], [2.36, .28], [2.26, .335], [2.9, .33], [3.2, .28], [3.32, .05]];
  add(B, 'black', plate([[1.43, .03], [1.43, .29], [1.6, .335], [2.92, .345], [3.3, .28], [3.42, .03]], -.082, .082, .012));
  for (const sg of [sg1, sg2]) {
    add(B, 'steel', both(sg, .078, .104, .006, [offset(sg, -.026)]));
    add(B, 'lacquer', both(offset(sg, -.022), .07, .118, .02));
  }
  add(B, 'steel', screws([[1.55, .11], [2.24, .1], [3.18, .1]], .11));
  add(tang, 'graphite', plate([[1.8, .07], [1.8, .27], [2.7, .27], [2.7, .07]], -.062, .062, .012, [1, 2].map(i => slot(1.6 + i * .3, 1.82 + i * .3, .17, .07))), ...both([[1.41, .07], [1.41, .27], [1.81, .27], [1.81, .07]], .04, .062, .006)); // forked, so it straddles what is stowed in the pommel
  add(tang, 'white', both([[1.4, .06], [1.39, .29], [1.45, .29], [1.45, .06]], .04, .07, .006));

  /* receiver */
  const core = [[.14, -.2], [.3, -.3], [.62, -.325], [.86, -.335], [1.1, -.35], [1.5, -.345], [1.5, .0], [1.395, .02], [1.395, .34], [1.08, .39], [.86, .33], [.56, .37], [.27, .32], [.13, .18]];
  add(rec, 'black', plate(core, -.1, .1, .012, [[[.822, -.255], [.822, .255], [1.358, .255], [1.358, -.255]]]));
  add(rec, 'graphite', plate([[.5, .33], [.56, .43], [.98, .45], [1.1, .37], [1.0, .3]], -.06, .06, .012)); // spine housing
  add(lever, 'steel', plate([[.5, .4], [.38, .56], [.43, .58], [.66, .43]], -.028, .028, .006));             // release lever
  // ring lever: draws the drum lock; its guard blade swings out when the lever is thrown
  add(hook, 'graphite', plate([[.92, -.29], [1.08, -.29], [1.1, -.42], [.98, -.5], [.84, -.56], [.76, -.6], [.66, -.56], [.72, -.5], [.86, -.44]], -.052, .052, .012));
  add(hook, 'white', plate(circle(.62, -.7, .165, 40), -.045, .045, .012, [circle(.62, -.7, .108, 32)]), plate([[.5, -.8], [.44, -.72], [.3, -.8], [.4, -.88]], -.036, .036, .01));
  add(hook, 'steel', disc(1.0, -.36, .05, -.115, .115, .012), disc(.8, -.56, .032, -.13, .13, .006)); add(hook, 'glow', ring(1.0, -.36, .052, .068, -.1, .1));
  add(guard, 'graphite', plate([[.66, -.86], [.72, -.9], [1.0, -.86], [1.34, -.72], [1.44, -.62], [1.2, -.7], [.94, -.78], [.72, -.8]], -.03, .03, .01)); add(guard, 'steel', disc(.7, -.85, .034, -.05, .05, .006));
  add(mon, 'black', bar([[.485, -.13], [.485, .13], [.51, .15], [.655, .15], [.68, .13], [.68, -.13], [.655, -.15], [.51, -.15]], .915, .945, .006)); // x-ray monitor, faces the wielder
  { const box = (n0, n1, z0, z1, x = .909) => bar([[n0, z0], [n0, z1], [n1, z1], [n1, z0]], x, .93, 0); add(mon, 'glow', box(.507, .511, -.115, .115), box(.655, .659, -.115, .115), box(.507, .659, -.119, -.115), box(.507, .659, .115, .119), box(.581, .585, -.1, -.045), box(.581, .585, .045, .1), box(.6, .645, -.002, .002), box(.52, .565, -.002, .002), bar(circle(.583, 0, .034, 28), .909, .93, 0, [circle(.583, 0, .028, 28)]), box(.52, .526, -.1, -.06), box(.532, .538, -.1, -.075)); }
  add(mon, 'steel', bar(circle(.47, 0, .016, 14), .9, .95, .003)); add(rec, 'black', plate([[.88, .43], [.88, .485], [.98, .485], [.98, .43]], -.06, .06, .006));
  claws.forEach((g, i) => { const n = i ? -.06 : .215, z = [0, .165, -.165][i]; add(g, 'steel', bar(circle(n, z, .02, 14), -2.92, -2.4, .004), bar(circle(n, z, .034, 14), -2.99, -2.86, .01)); add(g, 'glow', bar(circle(n, z, .036, 14), -2.95, -2.935, 0)); });
  add(lock, 'steel', plate([[-.49, -.1], [-.38, -.1], [-.35, -.24], [-.38, -.34], [-.45, -.43], [-.51, -.46], [-.47, -.36], [-.49, -.26]], -.03, .03, .008));
  // docking hook: bites over the back of the spine blade's grip
  add(latch, 'graphite', plate([[1.12, .33], [1.12, .45], [1.24, .5], [1.52, .5], [1.78, .44], [1.9, .33], [1.74, .375], [1.5, .41], [1.3, .4], [1.27, .33]], -.05, .05, .012)); add(latch, 'steel', disc(1.2, .39, .042, -.11, .11, .01), disc(1.2, .39, .062, -.075, .075, .008));
  add(rec, 'black', both([[1.02, .28], [1.06, .44], [1.2, .47], [1.32, .42], [1.34, .28]], .056, .086, .01));
  // lower trigger: acts on what the upper one has locked
  add(trig, 'steel', plate([[-.69, -.1], [-.58, -.1], [-.55, -.24], [-.58, -.34], [-.65, -.43], [-.71, -.46], [-.67, -.36], [-.69, -.26]], -.03, .03, .008));
  for (const z of [.055, -.055]) {
    const P = [pt(1.12, -.33, z), pt(1.2, -.43, z), pt(1.42, -.45, z), pt(1.6, -.4, z), pt(1.66, -.3, z * .9)];
    add(rec, 'black', tube(P, .026)); const c = new THREE.CatmullRomCurve3(P);
    for (const t of [.3, .72]) add(rec, 'copper', tube([c.getPointAt(t - .035), c.getPointAt(t), c.getPointAt(t + .035)], .034, 4));
  }

  for (const z of []) { const Q = [pt(1.06, -.34, z), pt(1.16, -.5, z), pt(1.44, -.53, z), pt(1.68, -.46, z), pt(1.78, -.31, z * .85)], c = new THREE.CatmullRomCurve3(Q); add(rec, 'black', tube(Q, .017)); for (const t of [.12, .5, .88]) add(rec, 'steel', tube([c.getPointAt(t - .03), c.getPointAt(t), c.getPointAt(t + .03)], .023, 4)); }
  /* drum */
  add(drum, 'graphite', disc(HUB, 0, .298, -.2, .2, .022));
  add(drum, 'black', disc(HUB, 0, .23, -.203, .203, .004));
  // a black sphere, split down the middle. Its halves ride out on racks when the lock is released. The dial round it follows the output.
  add(drum, 'white', ring(HUB, 0, .242, .262, -.212, .212)); add(drum, 'glow', disc(HUB, 0, .19, -.216, .216, .002)); add(drum, 'black', ring(HUB, 0, .06, .075, -.219, .219), ring(HUB, 0, .125, .14, -.219, .219));
  add(dial, 'steel', ring(HUB, 0, .21, .238, -.226, .226));
  for (let i = 0; i < 9; i++) { const a = PI * (.75 + i * .1875), c = Math.cos(a), q = Math.sin(a), w = i === 8 ? .008 : .004, f = (x, y) => [HUB + x * c - y * q, x * q + y * c]; add(dial, i === 8 ? 'glow' : 'black', plate([f(.214, -w), f(.234, -w), f(.234, w), f(.214, w)], -.228, .228, 0)); }
  balls.forEach((g, i) => { const cap = [[0, .22], [.2, .22], ...Array.from({ length: 19 }, (_, k) => { const a = k / 18 * PI / 2; return [.206 * Math.cos(a), .226 + .15 * Math.sin(a)]; })], f = l => i ? l.map(([w, z]) => [w, -z]).reverse() : l;
    add(g, 'onyx', turned(HUB, 0, f(cap), 64)); add(g, 'steel', [0, 1, 2].map(k => { const a = PI / 2 + k * 2 * PI / 3; return disc(HUB + .1 * Math.cos(a), .1 * Math.sin(a), .017, ...(i ? [-.225, 0] : [0, .225]), .003); }));
    const Z = (a, b) => i ? [-b, -a] : [a, b]; add(g, 'black', ring(HUB, 0, .118, .184, ...Z(.07, .084)), ring(HUB, 0, .118, .184, ...Z(.14, .154))); add(g, 'glow', disc(HUB, 0, .05, ...Z(.02, .222), 0), ring(HUB, 0, .176, .188, ...Z(.074, .08)), ring(HUB, 0, .176, .188, ...Z(.144, .15)));
    for (let k = 0; k < 10; k++) { const a = k * PI / 5, x = HUB + .152 * Math.cos(a), y = .152 * Math.sin(a), w = k % 2 ? .009 : .014; add(g, 'steel', disc(x, y, w, ...Z(.03, k % 2 ? .205 : .13), .003)); add(g, 'black', disc(x, y, w * 1.35, ...Z(.03, .062), .003)); } }); // arms racked round a lit core
  for (let i = 0; i < 8; i++) { const a = i * PI / 4, A = []; for (let k = 0; k <= 6; k++) A.push([a + .06 + k / 6 * (PI / 4 - .12), .291]); for (let k = 6; k >= 0; k--) A.push([a + .06 + k / 6 * (PI / 4 - .12), .268]); add(drum, 'glow', plate(A.map(([q, w]) => [HUB + w * Math.cos(q), w * Math.sin(q)]), -.204, .204, 0)); }

  /* wing guards */
  const claw = [[-.09, -.07], [-.07, .08], [.16, .125], [.52, .1], [1.08, -.07], [.6, -.015], [.5, -.06], [.2, -.1]], root0 = [[-.1, -.06], [-.08, .07], [.13, .095], [.3, .055], [.22, -.08]];
  const wings = {};
  const wing = (name, parent, s, n, d, z0, flip, k = 1) => {
    const g = joint(name, parent, s, n), f = l => l.map(p => [s + p[0] * k, n + p[1] * k * flip]), z = (a, b) => d > 0 ? [z0 + a * k, z0 + b * k] : [-z0 - b * k, -z0 - a * k];
    add(g, 'graphite', plate(f(claw), ...z(0, .036), .015 * k)); add(g, 'white', plate(f(root0), ...z(.006, .046), .008)); add(g, 'red', disc(s, n, .042 * k, ...z(0, .06), .006));
    return wings[name] = g;
  };
  for (const d of [1, -1]) { const q = d > 0 ? 'L' : 'R'; wing('FinUp_' + q, B, 3.2, .23, d, .056, 1, .5); wing('FinLow_' + q, B, 3.2, .1, d, .056, -1, .5); }

  // six-chamber cylinder in the window: steps 60 degrees at a time through a change
  {
    const [c0, c1] = CYL, at = (a, w) => [w * Math.cos(a), w * Math.sin(a)], rim = (w, d, k = 96) => Array.from({ length: k }, (_, i) => { const a = i / k * 2 * PI; return at(a, w - d * Math.pow(Math.max(0, Math.cos(6 * a)), 3)); });
    const hole = (a, w, h) => Array.from({ length: 14 }, (_, i) => { const [x, y] = at(a, w), q = i / 14 * 2 * PI; return [x + h * Math.cos(q), y + h * Math.sin(q)]; }), six = [0, 1, 2, 3, 4, 5].map(i => (i + .5) * PI / 3);
    const bores = six.map(a => hole(a, .158, .046));
    add(cyl, 'graphite', bar(rim(.236, .034), c0 + .05, c1 - .05, .01, bores)); add(cyl, 'white', bar(rim(.242, 0, 72), c0, c0 + .045, .008, bores), bar(rim(.242, 0, 72), c1 - .045, c1, .008, bores));
    for (const a of six) {
      add(cyl, 'glow', bar(hole(a, .158, .034), c0 + .012, c1 - .012, 0));                                     // charge in each chamber
      const w = .07; add(cyl, 'glow', ...[.98, 1.06, 1.14].map(x => bar([at(a - w, .2), at(a - w, .2395), at(a, .2405), at(a + w, .2395), at(a + w, .2)], x, x + .05, 0)));
    }
    add(cyl, 'steel', bar(rim(.045, 0, 24), c0 - .014, c1 + .014, .006));
  }
  // four curved shells wrap the cylinder; hinged on the outer edge, open only while the lock is released
  const covers = [], sector = (r0, r1, a0, a1, f, d) => { const o = [], N = 8, e = (a, w) => [f * w * Math.sin(a), d * w * Math.cos(a)]; for (let i = 0; i <= N; i++) o.push(e(lerp(a0, a1, i / N), r1)); for (let i = N; i >= 0; i--) o.push(e(lerp(a0, a1, i / N), r0)); return o; };
  for (const e of [0, 1]) for (const f of [1, -1]) for (const d of [1, -1]) {
    const g = joint(`Cover${e ? 'Front' : 'Rear'}${f > 0 ? 'Up' : 'Low'}_${d > 0 ? 'L' : 'R'}`, root, 1.1, f * .24), sec = (r0, r1, a, b, s0, s1, bev) => bar(sector(r0, r1, a, b, f, d), s0, s1, bev);
    const x = .875 + e * .235;
    add(g, 'lacquer', sec(.26, .305, .27, .985, x, x + .228, .018)); add(g, 'steel', sec(.27, .3085, .3, .95, x + (e ? .19 : .02), x + (e ? .202 : .032), .002)); // chrome line near the outer end
    add(g, 'glow', sec(.2545, .2605, .36, .92, x + .03, x + .198, 0)); add(g, 'black', ...[.075, .115, .155].map(q => sec(.252, .2605, .34, .94, x + q - .004, x + q + .004, 0))); add(g, 'steel', bar(circle(f * .24, d * .154, .018, 14), x + .02, x + .19, .004));
    for (const q of [x + .012, x + .186]) add(rec, 'black', bar([[f * .24 - .016, d * .085], [f * .24 + .016, d * .085], [f * .24 + .016, d * .168], [f * .24 - .016, d * .168]], q, q + .014, .002)); // hinge lugs
    covers.push([g, f * d, d * .154, g.position.clone(), e]);
  }
  // framed lamps, and light traces that jog at 45 degrees
  const lamp = (g, s, n, z, k = 1) => { k *= 1.35; add(g, 'steel', ring(s, n, .019 * k, .027 * k, -z - .012, z + .012)); add(g, 'black', disc(s, n, .02 * k, -z - .003, z + .003, .002)); add(g, 'glow', turned(s, n, [[0, -z - .013], [.009 * k, -z - .011], [.015 * k, -z - .004], [.015 * k, z + .004], [.009 * k, z + .011], [0, z + .013]], 24)); };
  const trace = (g, L, z, w = .007) => { for (let i = 0; i < L.length - 1; i++) { const [a, b] = [L[i], L[i + 1]], q = Math.atan2(b[1] - a[1], b[0] - a[0]), x = -Math.sin(q) * w, y = Math.cos(q) * w; add(g, 'glow', plate([[a[0] - x, a[1] - y], [a[0] + x, a[1] + y], [b[0] + x, b[1] + y], [b[0] - x, b[1] - y]], -z, z, 0)); } };
  trace(B, [[3.5, .105], [4.5, .105], [4.56, .165], [4.72, .165]], .0565); trace(B, [[3.3, .245], [4.2, .245]], .0565);
  trace(B2, [[5.28, .115], [6.8, .115]], .0545); trace(B2, [[5.56, .243], [6.7, .243], [6.76, .19]], .0545);
  for (const x of [4.3, 4.42]) lamp(B, x, .16, .058, .8); for (const x of [5.5, 5.62]) lamp(B2, x, .172, .056, .8);
  meter(rec, 1.43, -.2, .1, .058);
  /* grip, guard, pommel */
  const arm = [...Array.from({ length: 31 }, (_, i) => { const a = -PI * .78 + i / 30 * PI * 1.56; return [HUB + .355 * Math.cos(a), .355 * Math.sin(a)]; }), [.02, .2], [.02, -.2]];
  add(grip, 'white', both(arm, .1, .185, .02, [circle(HUB, 0, .308, 48)]));
  add(grip, 'steel', both(arm.map(([s, n]) => [HUB + (s - HUB) * .965, n * .965]), .17, .19, .005, [circle(HUB, 0, .322, 48)]));
  add(grip, 'red', both(arm.map(([s, n]) => [HUB + (s - HUB) * 1.03, n * 1.03]), .085, .112, .006, [circle(HUB, 0, .308, 48)]));
  for (const n of [.13, -.13]) lamp(grip, .1, n, .19);
  // guard: a thick two-step disc with a segmented lamp, eight points and four clips; its back tapers into the grip
  const O = (w, k = 64) => circle(0, 0, w, k), polar = (a, w) => [w * Math.cos(a), w * Math.sin(a)], arcs = (a0, a1, r0, r1, k = 8) => Array.from({ length: k + 1 }, (_, i) => polar(lerp(a0, a1, i / k), r1)).concat(Array.from({ length: k + 1 }, (_, i) => polar(lerp(a1, a0, i / k), r0)));
  const oval = (s, up, low, w, k = 36, m = 2) => Array.from({ length: k }, (_, i) => { const a = i / k * 2 * PI, c = Math.cos(a), q = Math.sin(a), e = 2 / m; return { p: pt(s, Math.sign(c) * Math.pow(Math.abs(c), e) * (c > 0 ? up : low), Math.sign(q) * Math.pow(Math.abs(q), e) * w), u: -s, v: i / k }; });
  const tsubaF = node('GuardFront', tsuba), tsubaR = node('GuardRing', tsubaF), clips4 = [], sections = [];
  add(tsubaF, 'graphite', bar(O(.5), -.0, .07, .02)); add(tsuba, 'graphite', bar(O(.5), -.11, -.03, .018)); add(tsuba, 'glow', bar(O(.462), -.02, .012, 0)); add(tsuba, 'black', bar(O(.455), -.04, .05, 0), loft([[-.105, .475], [-.15, .43], [-.25, .26], [-.31, .19], [-.36, .165]].map(([x, w]) => oval(x, w, w, Math.max(w * .93, .13), 48)), .5));
  add(tsubaF, 'white', bar(O(.468), .06, .076, .005, [O(.455)]), bar(O(.392), .06, .076, .005, [O(.38)]), bar(O(.325), .06, .08, .006, [O(.3)]));
  for (let i = 0; i < 8; i++) { const a = i * PI / 4; add(tsubaR, 'glow', bar(arcs(a + .045, a + PI / 4 - .045, .4, .447), .066, .0735, 0), bar(circle(...polar(a + PI / 8, .353), .011, 14), .066, .0745, .001)); }
  for (let i = 0; i < 4; i++) { const a = PI / 4 + i * PI / 2, box = (r0, r1, w) => [[r0, -w], [r1, -w], [r1, w], [r0, w]].map(([x, y]) => [x * Math.cos(a) - y * Math.sin(a), x * Math.sin(a) + y * Math.cos(a)]); const g = node('GuardClip_' + i, tsuba); add(g, 'black', bar(box(.47, .53, .042), -.125, -.043, .01), bar(box(.47, .53, .042), .003, .085, .01)); add(g, 'steel', bar(box(.44, .5, .02), -.1, -.06, .003)); add(g, 'glow', bar(box(.52, .5335, .013), -.105, -.06, 0), bar(box(.52, .5335, .013), .02, .065, 0)); clips4.push({ g, a }); }
  // guard blades: four sickles that lie in the slot of the disc and swing out of it
  const iris = [0, 1, 2, 3].map(i => { const a = i * PI / 2, g = joint('GuardIris_' + i, tsuba, i % 2 ? -.029 : -.013, .4 * Math.cos(a)), L = [], K = 14, x0 = i % 2 ? -.037 : -.021;
    for (let k = 0; k <= K; k++) L.push(polar(a - .12 + k / K * 1.75, .462 - .012 * k / K)); for (let k = K - 1; k >= 0; k--) L.push(polar(a - .12 + k / K * 1.75, lerp(.33, .44, Math.pow(k / K, 1.3))));
    add(g, 'steel', bar(L, x0, x0 + .015, .005)); add(g, 'laser', bar(arcs(a - .04, a + 1.66, .448, .488, 16), x0 + .004, x0 + .011, 0)); add(g, 'white', bar(circle(...polar(a, .4), .036, 18), x0 - .002, x0 + .017, .003)); return { g, a, y: .4 * Math.cos(a), z: .4 * Math.sin(a) }; });
  for (const d of [1, -1]) add(tsuba, 'steel', loft([-.13, -.15, -.24, -.26].map((x, i) => { const w = i % 3 ? .036 : .02, c = lerp(.44, .29, (-.13 - x) / .13); return Array.from({ length: 10 }, (_, j) => ({ p: pt(x, w * Math.cos(j / 5 * PI), d * (c + w * Math.sin(j / 5 * PI))), u: x, v: j / 10 })); }), .5));
  // grip: smooth black, one groove for each finger on the edge side, a fine wavy joint between the sections
  const G0 = -.34, GP = .272, GN6 = 6, wave = (k, c) => G0 - k * GP - (k > 0 && k < GN6 ? .045 * c : 0);
  add(grip, 'black', loft(stations(-2.25, -.3, .15).map(x => oval(x, .145, .128, .112)), .7));
  for (let k = 1; k < GN6; k++) add(grip, 'glow', loft([.012, -.012].map(d => oval(G0 - k * GP + d, .15, .15, .117)), .5));
  for (let k = 0; k < GN6; k++) { const sec6 = node('GripSection_' + (k + 1), grip); sections.push(sec6); add(sec6, 'hilt', loft(Array.from({ length: 11 }, (_, j) => { const u = j / 10, dip = .046 * Math.pow(Math.sin(PI * u), 1.4), lip = j % 10 ? 0 : .006; return oval(0, 1, 1, 1, 40).map((_, i) => { const a = i / 40 * 2 * PI, c = Math.cos(a), q = Math.sin(a), x = lerp(wave(k, c) - (k ? .011 : 0), wave(k + 1, c) + (k < GN6 - 1 ? .011 : 0), u); return { p: pt(x, c * (c > 0 ? .165 : .192 - dip * -c) - Math.sign(c) * lip, q * (.128 - lip - (c < 0 ? dip * .25 * c * c : 0))), u: -x, v: i / 40 }; }); }), .7)); }
  add(grip, 'hilt', loft([[-1.976, .165, .19, .128], [-2.03, .2, .225, .15], [-2.08, .215, .24, .16], [-2.2, .215, .24, .16]].map(([x, a, b, w]) => oval(x, a, b, w, 40, 2.8)), .5)); add(grip, 'white', loft([-2.1, -2.12].map(x => oval(x, .221, .246, .166, 40, 2.8)), .5));
  // telescoping haft, stored inside the grip
  const rod = (a, b, r) => loft(stations(a, b, .12).map(s => Array.from({ length: 16 }, (_, i) => ({ p: pt(s, r * Math.cos(i / 8 * PI), r * Math.sin(i / 8 * PI)), u: s, v: i / 16 }))), .6);
  add(pole1, 'graphite', rod(-2.2, -.12, .088)); add(pole1, 'steel', rod(-2.2, -2.1, .096), rod(-.3, -.24, .096)); add(pole1, 'red', rod(-2.08, -2.03, .094));
  add(pole2, 'steel', rod(-2.3, -.16, .07)); add(pole2, 'black', [0, 1, 2, 3, 4, 5].map(i => rod(-2.05 + i * .3, -1.85 + i * .3, .076)));
  add(knee, 'steel', rod(-.14, .06, .045)); { const q = new THREE.SphereGeometry(.062, 24, 16), o = pt(-.14, 0); q.translate(o.x, o.y, 0); add(knee, 'steel', finish(q)); for (const d of [1, -1]) add(knee, 'glow', disc(-.14, 0, .022, ...(d > 0 ? [.056, .066] : [-.066, -.056]), .002)); } // ball joint between the two tubes
  add(pomN, 'hilt', loft([[-2.205, .212, .238, .157], [-2.45, .2, .235, .15], [-2.72, .165, .215, .125], [-2.84, .12, .2, .1]].map(([x, a, b, w]) => oval(x, a, b, w, 40, 2.8).map(q => ({ ...q, p: q.p.clone().add(new V3(x < -2.5 ? -.12 * (q.v > .25 && q.v < .75 ? 1 : 0) : 0, 0, 0)) }))), .5));
  meter(pomN, -2.42, .02, .15, .1);

  // butt dagger: two stages kept inside the pommel
  const spike1 = node('Spike_1', pomN), spike2 = node('Spike_2', spike1), dagger = (a, b, h, w, tip) => loft([[a, 1], [b + tip, 1], ...[.75, .5, .25, .04].map(k => [b + tip * k, k])].map(([x, k]) => [[h * k, 0], [0, w * k], [-h * k, 0], [0, -w * k]].map(([n, z]) => ({ p: pt(x, n, z), u: -x, v: n }))), .2);
  add(spike1, 'graphite', bar([[.062, -.022], [.062, .022], [.042, .034], [-.03, .034], [-.046, .022], [-.046, -.022], [-.03, -.034], [.042, -.034]], -2.78, -2.24, .008)); add(spike1, 'glow', bar([[-.03, -.0365], [-.03, .0365], [-.018, .0365], [-.018, -.0365]], -2.72, -2.4, 0));
  add(spike2, 'steel', dagger(-2.24, -2.8, .044, .026, .34)); add(spike2, 'steel', dagger(-2.3, -2.84, .054, .011, .36));
  // arms on the spine: a carriage on a rail, two stacks of sword segments, see rule.js
  for (const [g, a, b] of [[B, 3.0, 4.74], [B2, 5.08, 7.5]]) { add(g, 'black', plate([[a, .23], [a + .05, .372], [b - .03, .372], [b, .23]], -.02, .02, .004)); add(g, 'steel', plate([[a + .02, .366], [a + .06, .392], [b - .06, .392], [b - .02, .366]], -.046, .046, .004)); }
  const ruler = node('RuleCarriage', B), rules = [1, -1].map(d => { const L = []; for (let i = 0; i < LINKS; i++) {
    const back = i % 2, x = back ? HOME + LEN : HOME, e = back ? -1 : 1, g = joint(`Rule_${d > 0 ? 'L' : 'R'}${i}`, i ? L[i - 1].g : ruler, x, BASE), z = Z0 + i * LAYER, z1 = z + LAYER - .004, w = .165 - .01 * i, last = i === LINKS - 1, q = (a, b) => d > 0 ? [a, b] : [-b, -a];
    const at = l => l.map(([u, v]) => [x + e * u, BASE + e * d * v]), arc = (c, r, a0, a1, k = 8) => Array.from({ length: k + 1 }, (_, m) => { const a = (a0 + (a1 - a0) * m / k) * PI / 180; return [c + r * Math.cos(a), r * Math.sin(a)]; }); // v: outwards
    const body = last ? [...arc(0, .09, 235, 125), [.14, w * .82], [LEN * .62, w * .7], [LEN * .98, .01], [LEN + .1, -.075], [LEN * .7, -w * .8], [.14, -w * .8]] : [...arc(0, .09, 235, 125), [.14, w * .82], [LEN - .14, w * .82], ...arc(LEN, .09, 55, -55), [LEN - .14, -w * .8], [.14, -w * .8]];
    add(g, 'lacquer', plate(at(body), ...q(z, z1), .009)); // smooth black shell
    add(g, 'steel', plate(at(last ? [[-.03, w * .55], [-.03, w], [LEN * .62, w * .97], [LEN * .95, .05], [LEN + .13, -.08], [LEN * .95, -.005], [LEN * .62, w * .55]] : [[-.03, w * .55], [-.03, w], [LEN + .03, w], [LEN + .03, w * .55]]), ...q(z + .01, z1 - .01), .003)); // ground edge, unbroken from segment to segment
    { const r = (k, a, b, m) => add(g, m, disc(x, BASE, k, ...q(a, b), .003)); r(.078, z - .001, z1 + .001, 'steel'); r(.064, z - .0014, z1 + .0014, 'glow'); r(.05, z - .0018, z1 + .0018, 'onyx'); } // lens on the pivot
    for (const f of [z - .0012, z1 - .0006]) add(g, 'glow', plate(at([[.16, -.028], [.16, -.022], [LEN - .2, -.022], [LEN - .2, -.028]]), ...q(f, f + .0018), 0)); // a hairline, off the edge
    const leaf = node(`RuleLeaf_${d > 0 ? 'L' : 'R'}${i}`, g); leaf.userData.o = g.userData.o; add(leaf, 'steel', plate(at(last ? [[.0, .0], [.0, w - .012], [LEN * .6, w * .8], [LEN * .5, .0]] : [[.0, .0], [.0, w - .012], [LEN, w - .012], [LEN, .0]]), ...q(z + .013, z1 - .013), .003)); // second edge
    const up = pt(x, BASE + e * d).sub(pt(x, BASE)); L.push({ g, leaf, d, up }); }
    return L; });
  { const s0 = HOME, s1 = HOME + LEN, z1 = Z0 + LINKS * LAYER; // the saddle hooks under the head of the rail; the pod stands between the stacks
    add(ruler, 'black', both([[s0 - .2, .368], [s0 - .24, .4], [s0 - .16, .44], [s1 - .02, .44], [s1 + .1, .4], [s1 + .06, .368]], .05, .078, .006)); add(ruler, 'black', plate([[s0 - .24, .396], [s0 - .2, .45], [s1 + .02, .45], [s1 + .1, .396]], -.078, .078, .006));
    add(ruler, 'lacquer', plate([[s0 - .22, .43], [s0 - .24, .5], [s0 - .17, .6], [s0 - .04, .655], [s0 + .2, .65], [s1 - .1, .56], [s1 + .06, .47], [s1 + .06, .43]], -.08, .08, .02));
    add(ruler, 'glow', plate([[s0 - .15, .462], [s0 - .15, .468], [s1 - .06, .468], [s1 - .06, .462]], -.0815, .0815, 0)); add(ruler, 'steel', disc(s0, BASE, .034, -z1 - .012, z1 + .012, .004)); meter(ruler, s0, BASE, z1 + .006, .052); }



  // laser tether between grip and anchor, with an emitter at each end; at rest it is hidden inside the joint
  const TETHER = pt(-2.2).distanceTo(pt(-2.25)); add(tether, 'hot', turnX([[0, .013], [TETHER, .013]], 12)); add(tether, 'glow', ...[0, 1, 2].map(i => { const a = i * 2 * PI / 3, g = turnX([[0, .0045], [TETHER, .0045]], 8); g.translate(0, .034 * Math.cos(a), .034 * Math.sin(a)); return g; }));
  add(grip, 'steel', bar(circle(0, 0, .13, 32), -2.206, -2.19, .003, [circle(0, 0, .104, 32)])); add(grip, 'glow', bar(circle(0, 0, .122, 32), -2.209, -2.2, 0, [circle(0, 0, .108, 32)]));
  add(pomN, 'steel', bar(circle(0, 0, .09, 28), -2.206, -2.19, .003, [circle(0, 0, .06, 28)])); add(pomN, 'glow', bar(circle(0, 0, .055, 28), -2.206, -2.194, 0));

  for (const g of [pole1, pole2, knee, pomN, tsuba]) { grip.add(g); g.userData.o = pt(HUB, 0); }
  for (const g of [spike1, spike2, tsubaF, tsubaR, ...clips4.map(c => c.g), ...sections]) g.userData.o = pt(HUB, 0);
  for (const g of [...claws, ...iris.map(i => i.g)]) g.position.sub(pt(HUB, 0));
  /* ---------- working hardware ---------- */
  const coil = (len, w, wire, turns) => finish(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({ length: turns * 10 + 1 }, (_, i) => { const a = i / 10 * 2 * PI; return new V3(i / (turns * 10) * len, w * Math.cos(a), w * Math.sin(a)); })), turns * 12, wire, 6), 1);
  // damper: sleeve on one part, rod on the other, spring between them. pose() aims them at each other.
  const struts = [];
  const strut = (name, gA, a, gB, b, w, Ls, Lr, restZ = b[2]) => {
    const A = pt(...a), B = pt(...b), d = A.distanceTo(pt(b[0], b[1], restZ)), sl = node(name + '_Sleeve'), ro = node(name + '_Rod'), sp = node(name + '_Spring'), at = (g, q) => g.userData.o ? q.clone().sub(g.userData.o) : q.clone();
    add(sl, 'black', turnX([[0, 0], [0, w], [Ls, w], [Ls, w * .55], [Ls, 0]])); add(sl, 'white', turnX([[Ls * .62, w], [Ls * .62, w * 1.18], [Ls * .86, w * 1.18], [Ls * .86, w]])); add(sl, 'glow', turnX([[Ls * .3, w * .9], [Ls * .3, w * 1.06], [Ls * .4, w * 1.06], [Ls * .4, w * .9]]));
    add(ro, 'steel', turnX([[0, 0], [0, w * 1.15], [w * .9, w * 1.15], [w * .9, w * .5], [Lr, w * .5], [Lr, 0]])); add(sp, 'steel', coil(d, w * 1.42, w * .2, 7));
    for (const [g, k] of [[sl, 1], [ro, 1]]) { const q = new THREE.CylinderGeometry(w * .75, w * .75, w * 3.4, 16); q.rotateX(PI / 2); add(g, 'graphite', finish(q)); }
    struts.push({ name, sl, ro, sp, d, gA, gB, a: at(gA, A), b: at(gB, B), Ls, Lr });
  };
  for (const [q, z] of [['L', .084], ['R', -.084]]) {
    strut('HookDamper_' + q, rec, [1.43, -.4, z * 1.43], hook, [.8, -.56, z * 1.43], .024, .3, .365); add(rec, 'black', plate([[1.37, -.32], [1.37, -.41], [1.41, -.44], [1.46, -.43], [1.49, -.38], [1.49, -.32]], ...(z > 0 ? [.075, .15] : [-.15, -.075]), .008)); strut('LatchDamper_' + q, rec, [.66, .36, z * 1.35], latch, [1.36, .42, z * 1.35], .021, .42, .32);
  }
  // push rods over and under the cylinder: one stroke for each chamber that comes round
  const pushes = [];
  for (const [q, f, d] of [['UpL', 1, 1], ['UpR', 1, -1], ['LowL', -1, 1], ['LowR', -1, -1]]) {
    const n = f * .318, c = circle(n, d * .118, .014, 14), g = joint('PushRod_' + q, root, .82, n), sp = joint('PushSpring_' + q, root, 1.34, n), e = pt(1.34, n).x - pt(1.12, n).x;
    add(g, 'steel', bar(c, .8, 1.42, .003)); add(g, 'white', bar(circle(n, d * .118, .024, 16), 1.09, 1.12, .004)); add(g, 'glow', bar(circle(n, d * .118, .0245, 16), .9, .915, 0));
    const k = coil(e, .022, .0045, 7); k.rotateZ(PI); k.translate(pt(1.34, n).x, pt(1.34, n).y, d * .118); add(sp, 'steel', k);
    for (const x of [.835, 1.34]) add(rec, 'graphite', bar([[n - .03, d * .09], [n - .03, d * .146], [n + .03, d * .146], [n + .03, d * .09]], x, x + .03, .005));
    pushes.push([g, sp, e]);
  }
  // cooling flaps along the spine
  const flaps = [0, 1, 2, 3].map(i => { const x = 5.68 + i * .225, g = joint('Vent_' + i, B2, x + .2, TOP + .012); add(g, 'white', plate([[x, TOP + .008], [x + .015, TOP + .03], [x + .2, TOP + .022], [x + .2, TOP + .008]], -.027, .027, .003)); add(g, 'glow', plate([[x + .03, TOP + .002], [x + .03, TOP + .007], [x + .18, TOP + .007], [x + .18, TOP + .002]], -.02, .02, 0)); return g; });
  // gills on the spine blade, pumps on its back, a shutter round the sphere
  const gills = [0, 1, 2, 3].flatMap(i => [1, -1].map(d => { const x = 5.62 + i * .29, g = joint(`Gill_${d > 0 ? 'L' : 'R'}${i}`, B2, x + .26, .175), z = d > 0 ? [.056, .068] : [-.068, -.056], o = [[x, .125], [x + .03, .228], [x + .27, .228], [x + .24, .125]];
    add(g, 'white', plate(o, ...z, .003)); add(g, 'black', plate([[x + .06, .165], [x + .066, .188], [x + .2, .188], [x + .194, .165]], ...(d > 0 ? [.06, .071] : [-.071, -.06]), .002)); add(B2, 'glow', plate(offset(o, -.018), ...(d > 0 ? [.05, .0545] : [-.0545, -.05]), 0));
    return { g, d, i, ax: pt(x, 1).sub(pt(x, 0)).normalize() }; }));
  const pumps = [0, 1, 2, 3, 4].map(i => { const x = 2.12 + i * .15, TOP = .338, g = joint('Pump_' + i, B, x, TOP); add(B, 'black', plate([[x - .055, TOP], [x - .045, TOP + .045], [x + .045, TOP + .045], [x + .055, TOP]], -.04, .04, .005)); add(g, 'steel', plate([[x - .022, TOP], [x - .022, TOP + .062], [x + .022, TOP + .062], [x + .022, TOP]], -.022, .022, .004)); add(g, 'glow', plate([[x - .024, TOP + .03], [x - .024, TOP + .04], [x + .024, TOP + .04], [x + .024, TOP + .03]], -.024, .024, 0)); return g; });
  const shutter = [0, 1, 2, 3, 4, 5].map(i => { const a = i * PI / 3 + PI / 6, g = joint('Shutter_' + i, root, HUB, 0), A = (w0, w1, h) => Array.from({ length: 9 }, (_, k) => { const q = a + (k / 8 - .5) * h; return [HUB + w1 * Math.cos(q), w1 * Math.sin(q)]; }).concat(Array.from({ length: 9 }, (_, k) => { const q = a - (k / 8 - .5) * h; return [HUB + w0 * Math.cos(q), w0 * Math.sin(q)]; }));
    add(g, 'white', both(A(.258, .312, .94), .206, .224, .004)); add(g, 'black', both(A(.274, .294, .5), .215, .228, .002)); add(g, 'steel', both(A(.19, .27, .16), .198, .208, .002)); return { g, a }; });
  // spine wing: ten blades folded into the back of the sword
  // blades under the armour, four a side, pivoted on the armour pin
  const sweep = [1, -1].flatMap(d => [0, 1, 2, 3].map(i => { const g = joint(`Sweep_${d > 0 ? 'L' : 'R'}${i}`, d > 0 ? shL : shR, 1.95, -.06), z = (a, b) => d > 0 ? [a, b] : [-b, -a], q = .05 + i * .0075, o = [[1.9, -.17], [1.9, -.035], [2.6, -.032], [3.3, -.04], [3.92, -.06], [3.2, -.105], [2.6, -.15]];
    add(g, 'steel', plate(o, ...z(q, q + .0065), .002)); add(g, 'steel', plate([[2.1, -.166], [2.6, -.146], [3.2, -.101], [3.95, -.058], [3.2, -.116], [2.6, -.163], [2.1, -.184]], ...z(q + .001, q + .005), 0)); return { g, i }; }));
  // six crescents a side round the sphere, each on a sliding arm
  const bloom6 = [1, -1].flatMap(d => [0, 1, 2, 3, 4, 5].map(i => { const a = i * PI / 3 + PI / 6, q = d > 0 ? 'L' : 'R', z = (u, v) => d > 0 ? [u, v] : [-v, -u], at = (w, b) => [HUB + w * Math.cos(b), w * Math.sin(b)], K = 12, o = [], l = [];
    const up = i < 3 ? 1 : -1, near = [.671, 1.71][i % 5 === 1 || i === 4 ? 0 : 1], piv = i % 3 === 0 && (i === 0) || i === 5 ? a : up * near, g = joint(`Bloom_${q}${i}`, root, ...at(.345, a)), arm = joint(`BloomArm_${q}${i}`, root, ...at(.345, piv)), top = k => .345 + (i > 1 && i < 5 ? .004 : .035) * Math.sin(PI * k), low = k => .345 - .03 * Math.sin(PI * k), A = k => a + (k - .5) * 1.0;
    for (let k = 0; k <= K; k++) { o.push(at(top(k / K), A(k / K))); l.push(at(top(k / K) + .013, A(k / K))); } for (let k = K; k >= 0; k--) { o.push(at(low(k / K), A(k / K))); l.push(at(top(k / K) - .006, A(k / K))); }
    add(g, 'steel', plate(o, ...z(.24, .256), .004)); add(g, 'laser', plate(l, ...z(.245, .251), 0)); add(g, 'black', disc(...at(.345, a), .022, ...z(.24, .262), .003));
    const still = i === 0 || i === 5, [px, pn] = at(.345, piv), [cx, cn] = at(.345, a), L = Math.hypot(cx - px, cn - pn), ux = (cx - px) / (L || 1), un = (cn - pn) / (L || 1), f = (u, v) => [px + u * ux - v * un, pn + u * un + v * ux];
    if (!still) add(arm, 'white', plate([f(-.02, -.012), f(L + .015, -.009), f(L + .015, .009), f(-.02, .012)], ...z(.2305, .238), .001), disc(px, pn, .02, ...z(.2295, .239), .002), disc(px, pn, .013, ...z(.09, .235), .002)); else add(arm, 'white', disc(px, pn, .018, ...z(.2295, .239), .002), disc(px, pn, .013, ...z(.09, .235), .002)); // pins into the receiver
    let turn = still ? 0 : (i === 1 || i === 4 ? up * 1.396 : up * 1.745) - Math.atan2(un, ux); turn = Math.atan2(Math.sin(turn), Math.cos(turn));
    return { g, arm, still, low: up < 0, turn, d: pt(px + ux * L, pn + un * L).sub(pt(px, pn)), spin: up * (i === 1 || i === 4 ? .15 : .9) }; }));
  // twin gravity barrels: lie along both sides of the blade, swing out on their dampers and open. They work in every form.
  const GN = .16, guns = [1, -1].map(d => {
    const q = d > 0 ? 'L' : 'R', g = joint('Barrel_' + q, root, 1.46, GN), inn = joint('BarrelInner_' + q, g, 1.46, GN), sp = joint('BarrelSpring_' + q, g, 2.75, GN), c = (w, k = 28) => circle(GN, 0, w, k), rot = (a, w) => [GN + w * Math.cos(a), w * Math.sin(a)];
    add(g, 'lacquer', bar(c(.09), 1.4, 1.72, .02), bar(c(.09), 1.72, 2.75, .012, [c(.073)])); meter(g, 1.61, GN, .082, .072, [d]); meter(g, 1.81, GN, .084, .055, [d]);
    add(g, 'white', ...[[1.45, .03], [2.66, .07]].map(([x, l]) => bar(c(.1), x, x + l, .006, [c(.08)])));
    for (let i = 0; i < 6; i++) { const a = i * PI / 3 + PI / 6, w = .07, box = (x0, x1, h) => bar([rot(a - w, .08), rot(a - w, h), rot(a + w, h), rot(a + w, .08)], x0, x1, 0); if (i % 3 !== 1) continue; add(g, 'glow', box(1.9, 2.6, .0915)); }
    add(inn, 'steel', bar(c(.066), 1.8, 2.8, .004, [c(.05)])); add(inn, 'black', bar(c(.096, 8), 2.78, 2.95, .012, [c(.052)])); add(inn, 'white', bar(c(.1, 8), 2.84, 2.87, .004, [c(.06)]));
    add(inn, 'glow', bar(c(.05), 2.9, 2.93, 0, [c(.03)]), bar(c(.018), 2.88, 2.935, .004)); add(inn, 'black', bar(c(.055), 2.86, 2.9, 0));
    const k = coil(1, .078, .009, 9); k.scale(.8, 1, 1); k.translate(pt(2.75, GN).x, pt(2.75, GN).y, 0); add(sp, 'steel', k);
    const pile1 = joint('Pile_' + q, inn, 1.46, GN), pile2 = joint('PileTip_' + q, pile1, 1.46, GN), cone = (w0, a, b) => loft([[a, w0], [b - .3, w0], [b, .002]].map(([x, w]) => Array.from({ length: 12 }, (_, k) => ({ p: pt(x, GN + w * Math.cos(k / 6 * PI), w * Math.sin(k / 6 * PI)), u: x, v: k / 12 }))), .5);
    add(pile1, 'graphite', bar(c(.04, 16), 1.78, 2.86, .004)); add(pile1, 'white', bar(c(.044, 16), 2.8, 2.85, .004)); add(pile2, 'steel', cone(.028, 1.78, 2.86)); add(pile2, 'steel', cone(.03, 2.5, 2.88));
    const petals = [0, 1, 2, 3].map(i => { const a = i * PI / 2 + PI / 4, h = [GN + .08 * Math.cos(a), .08 * Math.sin(a)], pg = joint(`Muzzle_${q}_${i}`, inn, 2.95, h[0]), arc = (w, l) => Array.from({ length: 9 }, (_, j) => rot(a + (j / 8 - .5) * 1.42, w)).concat(Array.from({ length: 9 }, (_, j) => rot(a + (.5 - j / 8) * 1.42, l)));
      add(pg, 'lacquer', bar(arc(.098, .076), 2.955, 3.24, .008)); add(pg, 'steel', bar(arc(.1, .09), 3.17, 3.185, .002)); add(pg, 'glow', bar(arc(.0762, .072).filter((_, j) => j % 9 > 2 && j % 9 < 6), 2.99, 3.21, 0));
      return { g: pg, z: h[1], ax: new V3(0, Math.cos(a), Math.sin(a)) }; });
    strut('BarrelArm_' + q, rec, [1.44, 0, d * .1], g, [1.46, GN, 0], .036, .15, .4, d * .215);
    const cuff = joint('BarrelCuff_' + q, g, 1.46, GN); add(cuff, 'white', bar(c(.108, 12), 2.17, 2.27, .008, [c(.093)])); add(cuff, 'glow', bar(c(.109, 24), 2.21, 2.225, 0, [c(.1)]));
    return { d, g, inn, sp, petals, cuff, piles: [pile1, pile2] };
  });

  // charging cables. Each is a string of rigid links paid out of its housing; the plug crosses to the blade, seats, and the charge runs along it.
  const bez = (a, b, c, d, t) => { const u = 1 - t; return new V3().addScaledVector(a, u * u * u).addScaledVector(b, 3 * u * u * t).addScaledVector(c, 3 * u * t * t).addScaledVector(d, t * t * t); };
  const LINK = .17, cables = [], cable = (name, key, gA, a, ta, dock, td, ports, N, w, lift) => {
    const at = (g, q) => g.userData.o ? q.clone().sub(g.userData.o) : q.clone(), A = pt(...a), D = pt(...dock), v = q => new V3(...q).normalize();
    const links = Array.from({ length: N }, (_, i) => { const g = node(`${name}_Link${i}`); add(g, i % 4 === 3 ? 'white' : 'black', turnX(i % 4 === 3 ? [[-.01, 0], [-.01, w * 1.22], [LINK * .5, w * 1.22], [LINK * .55, w], [LINK + .01, w], [LINK + .01, 0]] : [[-.01, 0], ...[0, 1, 2, 3].flatMap(k => [[k * LINK / 4, w * .86], [(k + .3) * LINK / 4, w], [(k + .7) * LINK / 4, w]]), [LINK + .01, w * .86], [LINK + .01, 0]], 12)); return g; });
    const plug = node(name + '_Plug'), beads = [0, 1, 2].map(i => { const g = node(`${name}_Charge${i}`); add(g, 'hot', turnX([[-.07, w * .9], [-.045, w * 1.32], [.045, w * 1.32], [.07, w * .9]], 16)); return g; });
    add(plug, 'steel', turnX([[-.02, 0], [-.02, w * 1.2], [.04, w * 1.45], [.16, w * 1.45], [.17, w * 1.25], [.22, w * 1.25], [.22, 0]], 20)); add(plug, 'glow', turnX([[.085, w * 1.4], [.085, w * 1.53], [.11, w * 1.53], [.11, w * 1.4]], 20));
    for (const [g, q, t] of ports.map(([g, b, t]) => [g, pt(...b), v(t)])) { const base = turnX([[-.02, 0], [-.02, w * 1.9], [.012, w * 1.9], [.02, w * 1.7], [.02, 0]], 20); base.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(X0, t)); base.translate(q.x, q.y, q.z); add(g, 'black', base); }
    cables.push({ key, gA, a: at(gA, A), ta: v(ta), d: at(gA, D), td: v(td), ports: ports.map(([g, b, t]) => ({ gB: g, b: at(g, pt(...b)), tb: v(t) })), links, plug, beads, lift: new V3(...lift) });
  }, X0 = new V3(1, 0, 0);
  add(rec, 'black', plate([[.53, .37], [.55, .445], [.7, .445], [.72, .4], [.7, .395], [.6, .395]], -.1, .1, .008)); // cable housing on the back of the receiver
  for (const [q, d] of [['L', 1], ['R', -1]]) cable('Cable_' + q, 'plug', rec, [.62, .4, d * .062], [.02, 1, d * .12], [.62, .455, d * .062], [.02, 1, d * .05], [[A2, [5.2, .055, d * .076], [-.25, .2, d]], [d > 0 ? shL : shR, [2.14, -.1, d * .118], [-.35, .9, d * .4]]], 32, .025, [0, .7, d * .12]);
  cable('Cable_Hilt', 'plugP', pomN, [-2.5, .12, .085], [.02, 1, .5], [-2.5, .185, .11], [.02, 1, .5], [[tsuba, [-.2, .345, 0], [-.86, .5, 0]]], 30, .03, [0, .7, .25]);


  /* merge per node + material */
  let tris = 0; const origin = {}, rig = {};
  for (const g of buckets) {
    for (const [mat, list] of Object.entries(g.userData.b)) {
      const geo = mergeGeometries(list); if (g.userData.o) geo.translate(-g.userData.o.x, -g.userData.o.y, 0);
      const m = new THREE.Mesh(geo, M[mat]); m.name = `${g.name}_${mat}`; m.castShadow = m.receiveShadow = true; g.add(m); tris += geo.attributes.position.count / 3;
    }
    if (g.userData.o) origin[g.name] = g.userData.o; g.userData = {};
  }

  const skin = attachSkin(root, M, skinData); tris += skin.tris;
  /* ---------- rig ---------- */
  const m1 = new THREE.Matrix4(), m2 = new THREE.Matrix4(), about = (q, a) => new THREE.Matrix4().makeTranslation(q.x, q.y, 0).multiply(m1.makeRotationZ(a)).multiply(m2.makeTranslation(-q.x, -q.y, 0));
  const C = new V3(0, R, 0), P = pt(SEAM, FOLD_N), PA = pt(4.84, -.1), up4 = pt(4.5, 1).sub(pt(4.5, 0)), hubB = pt(2.4, .17), hub = pt(HUB, 0);
  const Cg = C.clone().sub(hub), slideM = d => about(C, d / R), slideG = d => about(Cg, d / R), set = (g, m) => m.decompose(g.position, g.quaternion, g.scale);
  const Z1 = new V3(0, 0, 1), X = new V3(1, 0, 0), gunO = pt(1.46, GN), toRoot = (g, v) => { for (; g !== root; g = g.parent) { g.updateMatrix(); v.applyMatrix4(g.matrix); } return v; };
  const clawO = claws.map(g => g.position.clone());
  const fanP = pt(1.6, .05), segP = CUT.map(c => pt(c - .5, -.14)), cylAxis = pt(1.2, 0).sub(pt(.98, 0)).normalize(), tAxis = new V3(0, -pt(HUB, 0).y, 0), shP = pt(1.95, -.06), axisB = pt(2.41, .17).sub(hubB).normalize();
  const M4 = () => new THREE.Matrix4(), T3 = (x, y, z) => M4().makeTranslation(x, y, z), around = (q, m) => T3(q.x, q.y, q.z).multiply(m).multiply(T3(-q.x, -q.y, -q.z));
  const at0 = {}, nodeAt = n => { const g = root.getObjectByName(n), o = new V3(0, 0, 0); if (origin[n]) o.copy(origin[n]); return { g, o }; };
  const kneeP = pt(-.14, 0).sub(hub), tipA = pt(TIP, TOP), tipB2 = pt(7.65, TOP), poleEnd = pt(-2.2, 0).sub(hub), pomTop = pt(-2.25, 0).sub(hub);
  function pose(p) {
    const vis = smooth(0, .3, p.gun || 0), U = p.unlock + (1 - p.unlock) * vis, U2 = p.unlock2 + (1 - p.unlock2) * vis; // the shells stay open as an X, and the sphere on its racks, while the barrels are out
    set(A2, slideM(p.slide).multiply(about(p.hingeA ? PA : P, p.fold))); set(B2, slideM(p.slideB).multiply(about(P, p.foldB)));
    [A3, A4, A5].forEach((g, i) => set(g, slideM(p.seg).multiply(about(segP[i], p.curl + p['c' + (i + 3)]))));
    const rm = slideM(p.slideB - p.stowB * .42); set(railA, slideM(p.hingeA ? p.slide - p.stow * .3 : p.slide * (1 - p.stow) - p.stow * .42)); set(railB, rm); // before a fold the lower rail stays home and the upper one carries the hinge
    postB.position.copy(up4).multiplyScalar(p.posts * .125); postT.position.copy(postB.position);

    set(B, T3(up4.x * p.lift, up4.y * p.lift, 0).multiply(slideM(p.bslide)).multiply(about(fanP, p.bfan)));
    for (const { L, W, up } of LASER) { L.position.copy(up).multiplyScalar(.09 * (1 - p.laser) - .19 * p.wide); W.position.copy(up).multiplyScalar(-.22 * p.wide); }
    { const q = p.rule, m = q && q.ride > SEAM - HOME - .2 ? slideM(p.slideB).multiply(about(P, p.foldB)) : M4(); set(ruler, m.multiply(slideM(q ? q.ride * q.go : 0)));
      rules.forEach((L, j) => { const c = q && q.arms[j], k = c ? smooth(.16, 1, q.k) : 0, up = c ? Math.min(1, q.k / .22) * PI / 2 : 0; L.forEach(({ g, leaf, up: up2 }, i) => { g.rotation.z = !c ? 0 : i ? k * (c.th[i] + (i % 2 ? PI : -PI)) : up + (c.phi - PI / 2) * smooth(.3, .95, q.k); leaf.position.copy(up2).multiplyScalar(c ? .075 * q.leaf : 0); }); }); }
    const e = Math.min(p.lift, .125); for (const g of [E1, E2, E3, E4, E5]) g.position.copy(up4).multiplyScalar(e);
    const z = p.shell * .05 + p.sz;
    set(shL, slideM(p.shell * .42 + p.sfwd).multiply(about(shP, p.srot))); set(shR, slideM(p.shell * .42 + p.sfwd).multiply(about(shP, -p.srotR))); shL.position.z = z; shR.position.z = -z;
    subL.rotation.z = p.fan2; subR.rotation.z = -p.fan2; set(spL, slideM(p.shell * .42 + p.sfwd)); set(spR, slideM(p.shell * .42 + p.sfwd)); spL.position.z = z * .6; spR.position.z = -z * .6;
    const low = Math.max(0, p.lift - .1) * (1 - p.posts); lowB.position.copy(up4).multiplyScalar(p.posts * .125 - low); lowT.position.copy(lowB.position);
    set(boltA, slideM(-.4 * p.unlock)); lever.rotation.z = p.lever * .75; lock.rotation.z = -p.aim * .22; mon.rotation.z = (1 - p.aim) * PI / 2;
    claws.forEach((g, i) => { const a = 1.9 * Math.min(1, p.pom * 2.5), z = [0, .165, -.165][i], o = clawO[i]; if (!i) g.rotation.z = -a; else { const b = Math.sign(z) * a; g.rotation.y = b; g.position.set(o.x - z * Math.sin(b), o.y, z * (1 - Math.cos(b))); } });
    for (const [g, k, z, o, e] of covers) { const a = -k * 1.78 * (e ? U : U2); g.rotation.x = a; g.position.set(o.x, o.y + z * Math.sin(a), z * (1 - Math.cos(a))); } trig.rotation.z = -p.lever * .22; latch.rotation.z = p.latch * 1.48; guard.rotation.z = -p.hook * 1.1; set(tsuba, around(tAxis, M4().makeRotationX(p.ring * PI / 2)));
    dial.rotation.z = -p.glow * PI * .75; balls.forEach((g, i) => { g.position.z = (i ? -.2 : .2) * U; }); cyl.quaternion.setFromAxisAngle(cylAxis, p.cyl * PI / 3);
    { const m = slideM(p.bslide); for (const [g, k] of [[shoe, 0], [mast, .5], [fanL, 1]]) { set(g, m); if (p.mast) g.position.addScaledVector(up4, p.lift * k); } }
    set(tang, slideM(-p.tang));
    drum.rotation.z = p.drum; hook.rotation.z = p.hook * 1.35;
    grip.rotation.z = p.grip;
    set(pole1, slideG(-1.8 * p.pole)); const kn = slideG(-3.7 * p.pole - p.neck); set(knee, kn); kn.multiply(about(kneeP, p.knee)); set(pole2, kn); set(pomN, kn);
    if (p.pom) { pomN.position.x -= 1.5 * p.pom; pomN.position.y -= 2.3 * p.pom; }
    for (const q of ['L', 'R']) { wings['FinUp_' + q].rotation.z = p.fin; wings['FinLow_' + q].rotation.z = -p.fin; }
    // the tether runs from the hollow grip to the flying anchor
    { const a = poleEnd, u = pomTop.clone().add(new V3(-1.5 * p.pom, -2.3 * p.pom, 0)).sub(a), L = u.length(); tether.position.copy(a); tether.quaternion.setFromUnitVectors(X, u.divideScalar(L)); tether.scale.x = p.pom ? L / TETHER : 1; }
    { const c = p.cyl % 1, k = .09 * Math.sin(PI * c); for (const [g, sp, e] of pushes) { g.position.copy(g.userData.r ??= g.position.clone()).add(new V3(k, .045 * k, 0)); sp.scale.x = 1 - k / e; } }
    // everything below opens in a wave, one part after the next
    { const w = (i, n) => smooth(i / n * .5, i / n * .5 + .5, p.vent), step = i => Math.max(0, Math.sin(PI * ((p.cyl + 1 - i * .16) % 1)));
      tsubaF.position.x = .012 * smooth(.7, 1, p.vent); tsubaR.quaternion.setFromAxisAngle(X, -p.cyl * PI / 4);
      clips4.forEach(({ g, a }, i) => { const h = .05 * w(i, 4); g.position.set(0, h * Math.cos(a), h * Math.sin(a)); });
      sections.forEach((g, i) => { g.position.x = (i % 2 ? -.0095 : i ? .0095 : 0) * w(i, 6); });
      for (const { g, d, i, ax } of gills) { const a = d * .55 * w(i, 4) * (1 - Math.min(1, p.sfwd * 2)), z = d * .062; g.quaternion.setFromAxisAngle(ax, a); const h = new V3(0, 0, z).applyQuaternion(g.quaternion); g.position.copy(g.userData.r ??= g.position.clone()).sub(h); g.position.z += z; }
      pumps.forEach((g, i) => { g.position.copy(g.userData.r ??= g.position.clone()).addScaledVector(up4, .05 * step(i)); });
      shutter.forEach(({ g, a }, i) => { const h = .017 * w(i, 6); g.position.copy(g.userData.r ??= g.position.clone()); g.position.x += h * Math.cos(a); g.position.y += h * Math.sin(a); }); }

    for (const { g, i } of sweep) g.rotation.z = -(.24 + .26 * i) * p.sweep;
    bloom6.forEach(({ g, arm, still, low, turn, d, spin }) => { if (still) return; const k = low ? p.bloomLow : p.bloom, o = g.userData.r ??= g.position.clone(), v = d.clone().applyAxisAngle(Z1, turn * k); arm.rotation.z = turn * k; g.position.copy(o).add(v).sub(d); g.rotation.z = spin * k; });

    // out along the slot, round, then raked forward so that they catch what slides down the blade
    for (const { g, a, y, z } of iris) { const o = g.userData.r ??= g.position.clone(), h = Math.min(1, p.iris * 2), k = p.iris, q = new THREE.Quaternion().setFromAxisAngle(new V3(0, Math.sin(a), -Math.cos(a)), .62 * Math.max(0, 2 * k - 1)).multiply(new THREE.Quaternion().setFromAxisAngle(X, -1.3 * k)), u = new V3(0, 0, z).applyQuaternion(q); g.quaternion.copy(q); g.position.set(o.x - u.x, o.y + .11 * h * y / .4 - u.y, z + .11 * h * z / .4 - u.z); }
    set(spike1, slideG(-.52 * p.spike)); set(spike2, slideG(-.54 * p.spike));
    for (const g of flaps) g.rotation.z = -.62 * p.unlock;
    { const G = p.gun || 0, seg = (a, b) => smooth(a, b, G), out = seg(0, .35), orb = seg(.28, .66), ext = seg(.55, .88), open = seg(.8, 1);
      for (const { d, g, inn, sp, petals, cuff, piles } of guns) {
        const f = lerp(.31, d * PI / 4, orb), w = lerp(.525, .6, orb), n = out < 1 ? GN : w * Math.sin(f), z = d * (out < 1 ? lerp(.215, .5, out) : w * Math.cos(f)), q = pt(1.46, n);
        g.position.set(q.x, q.y, z); const m = about(C, .8 * ext / R); // slide along the sori, seen from the barrel's own origin
        inn.position.copy(gunO.clone().applyMatrix4(m).sub(gunO)); inn.quaternion.setFromRotationMatrix(m); sp.scale.x = Math.max(.03, ext); { const cm = about(C, .36 * ext / R); cuff.position.copy(gunO.clone().applyMatrix4(cm).sub(gunO)); cuff.quaternion.setFromRotationMatrix(cm); }
        const pm = about(C, 1.02 * p.pile / R); for (const k of piles) { k.position.copy(gunO.clone().applyMatrix4(pm).sub(gunO)); k.quaternion.setFromRotationMatrix(pm); }
        for (const { g: k, z: pz, ax } of petals) { const a = (Math.sign(pz) === d ? 1.05 : .4) * open, h = k.userData.r ??= k.position.clone(); k.quaternion.setFromAxisAngle(new V3(0, -ax.z, ax.y), a); k.position.copy(h).add(new V3(0, 0, pz).sub(new V3(0, 0, pz).applyQuaternion(k.quaternion))); }
      } }
    for (const k of struts) {
      const a = toRoot(k.gA, k.a.clone()), b = toRoot(k.gB, k.b.clone()), u = b.clone().sub(a), L = u.length(); u.divideScalar(L); k.L = L;
      k.sl.position.copy(a); k.sl.quaternion.setFromUnitVectors(X, u); k.sp.position.copy(a); k.sp.quaternion.copy(k.sl.quaternion); k.sp.scale.x = L / k.d; k.ro.position.copy(b); k.ro.quaternion.setFromUnitVectors(X, u.negate());
    }
    for (const k of cables) {
      const { gB, b, tb: tb0 } = k.ports[k.ports[p.port] ? p.port : 0], go = p[k.key] || 0, A = toRoot(k.gA, k.a.clone()), dir = (g, q, t) => toRoot(g, q.clone().add(t)).sub(toRoot(g, q.clone())), ta = dir(k.gA, k.a, k.ta), D = toRoot(k.gA, k.d.clone()), E = toRoot(gB, b.clone()); const arm = p.port && k.ports[1], lift = arm ? new V3(0, .9, 0) : k.lift; // over the spine, between the barrels, when it goes to the armour
      const end = D.lerp(E, go ** (arm ? 2.1 : 1.4)).addScaledVector(lift, (arm ? .5 : 1.45) * Math.sqrt(Math.max(0, Math.sin(PI * go)))), tb = dir(k.gA, k.d, k.td).lerp(arm ? new V3(-.35, .9, Math.sign(b.z) * .08) : dir(gB, b, tb0), go).normalize(), h = end.distanceTo(A) * .34 + .06, c1 = A.clone().addScaledVector(ta, h), c2 = end.clone().addScaledVector(tb, h).addScaledVector(lift, .25 * go);
      const S = 40, pts = [A], len = [0]; for (let i = 1; i <= S; i++) { pts.push(bez(A, c1, c2, end, i / S)); len.push(len[i - 1] + pts[i].distanceTo(pts[i - 1])); }
      const L = len[S], N = k.links.length, pitch = Math.max(LINK, L / N), at = x => { if (x <= 0) return A.clone().addScaledVector(ta, x); let i = 1; while (i < S && len[i] < x) i++; return pts[i - 1].clone().lerp(pts[i], (x - len[i - 1]) / (len[i] - len[i - 1])); };
      const lay = (g, x, l) => { x = Math.max(-LINK * .8, x); const a = at(x); g.position.copy(a); g.quaternion.setFromUnitVectors(X, at(x + l).sub(a).normalize()); };
      k.links.forEach((g, i) => { lay(g, L - (i + 1) * pitch, pitch); g.scale.x = pitch / LINK; });
      k.beads.forEach((g, i) => lay(g, go < 1 ? -1 : (L - .22) * ((p.charge * 3 + (p.flow || 0) + i / 3) % 1), .04)); k.plug.position.copy(end); k.plug.quaternion.setFromUnitVectors(X, tb);
    }
    skin.pose(p.sw, p.gun || 0); own.position.set(p.own || 0, p.unlock, p.unlock2);
    probe.position.x = p.glow; probe.position.y = p.charge; M.laser.front.value = 1.2 + 7.8 * p.charge;
    M.glow.emissiveIntensity = 1.5 + p.aim * .7 + p.glow * 1.6 + (p.gun || 0) * 1.1; M.hot.emissiveIntensity = p.glow * 2.6; M.laser.emissiveIntensity = 2.6 + 1.2 * p.laser;
  }
  pose(evaluate('uchigatana', 0));
  return Object.assign(rig, { root, materials: M, pose, tris, struts, skin });
}

// keys that a straight line between their neighbours already gives, within eps, are left out
function thin(a, w, eps, quat) {
  const n = a.length / w, keep = new Uint8Array(n); keep[0] = keep[n - 1] = 1; const todo = [[0, n - 1]];
  while (todo.length) { const [i, j] = todo.pop(); let worst = eps, at = 0;
    for (let k = i + 1; k < j; k++) { const f = (k - i) / (j - i), v = []; let l = 0; for (let c = 0; c < w; c++) { v[c] = a[i * w + c] * (1 - f) + a[j * w + c] * f; l += v[c] * v[c]; } l = quat ? Math.sqrt(l) : 1; for (let c = 0; c < w; c++) { const d = Math.abs(a[k * w + c] - v[c] / l); if (d > worst) { worst = d; at = k; } } }
    if (at) { keep[at] = 1; todo.push([i, at], [at, j]); } }
  return [...keep.keys()].filter(k => keep[k]);
}
export function clips(rig, fps = 20, dur = 2.6) {
  const out = [], nodes = []; rig.root.traverse(o => { if (o.isGroup && o !== rig.root) nodes.push(o); });
  const read = [[n => n.position.toArray(), 3, 1.5e-4, '.position', THREE.VectorKeyframeTrack], [n => n.quaternion.toArray(), 4, 1e-4, '.quaternion', THREE.QuaternionKeyframeTrack], [n => n.scale.toArray(), 3, 1.5e-4, '.scale', THREE.VectorKeyframeTrack]];
  rig.pose(evaluate('uchigatana', 0)); const skin = rig.skin.list.map(x => x.m), rest = nodes.map(n => read.map(r => r[0](n))), srest = skin.map(m => [...m.morphTargetInfluences]);
  for (const mode of [...MODES.slice(1), 'zgun']) { // zgun: the barrels alone, to be layered over any form
    const N = Math.round(dur * fps), tr = nodes.map(() => [[], [], []]), sw = skin.map(() => []), tracks = [];
    for (let i = 0; i <= N; i++) { rig.pose(mode === 'zgun' ? { ...evaluate('uchigatana', 0), gun: i / N } : evaluate(mode, i / N)); nodes.forEach((n, k) => read.forEach((r, j) => { const v = r[0](n), a = tr[k][j]; if (j === 1 && i && v.reduce((s, x, c) => s + x * a[a.length - 4 + c], 0) < 0) v.forEach((x, c) => v[c] = -x); a.push(...v); })); skin.forEach((m, k) => sw[k].push(...m.morphTargetInfluences)); }
    const put = (a, w, eps, name, Track, r) => { if (!a.some((v, i) => Math.abs(v - r[i % w]) > 1e-5)) return; const k = thin(a, w, eps, name.endsWith('.quaternion')); tracks.push(new Track(name, k.map(i => i / fps), k.flatMap(i => a.slice(i * w, i * w + w)))); };
    for (const j of [0, 1, 2]) nodes.forEach((n, k) => { const [, w, eps, end, Track] = read[j]; put(tr[k][j], w, eps, n.name + end, Track, rest[k][j]); });
    skin.forEach((m, k) => put(sw[k], 3, .004, m.name + '.morphTargetInfluences', THREE.NumberKeyframeTrack, srest[k]));
    out.push(new THREE.AnimationClip(mode, dur, tracks));
  }
  rig.pose(evaluate('uchigatana', 0)); return out;
}
