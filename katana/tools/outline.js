import * as T from 'three'; import { buildKatana } from '../src/model.js'; import { evaluate } from '../src/forms.js';
export const W = 128; const rig = buildKatana({ groups: [] }), v = new T.Vector3; rig.hide = true; const loc = new Map;
rig.root.traverse(o => { if (o.isMesh) loc.set(o, o.geometry.attributes.position); });
export function raster(f, t = 1, gun = 0) { const p = evaluate(f, t); p.gun = Math.max(p.gun, gun); rig.pose(p); rig.root.updateMatrixWorld(true); const P = [];
  for (const [o, a] of loc) { if (o.parent.visible === false) continue; const e = o.matrixWorld.elements, r = a.array; for (let i = 0; i < r.length; i += 3) P.push(e[0] * r[i] + e[4] * r[i + 1] + e[8] * r[i + 2] + e[12], e[1] * r[i] + e[5] * r[i + 1] + e[9] * r[i + 2] + e[13]); }
  let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i < P.length; i += 2) { x0 = Math.min(x0, P[i]); x1 = Math.max(x1, P[i]); y0 = Math.min(y0, P[i + 1]); y1 = Math.max(y1, P[i + 1]); }
  const s = 122 / Math.max(x1 - x0, y1 - y0), ox = 64 - s * (x0 + x1) / 2, oy = 64 - s * (y0 + y1) / 2, m = new Uint8Array(W * W);
  for (let i = 0; i < P.length; i += 6) { const X = [P[i] * s + ox, P[i + 2] * s + ox, P[i + 4] * s + ox], Y = [P[i + 1] * s + oy, P[i + 3] * s + oy, P[i + 5] * s + oy], d = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0]);
    for (let y = Math.floor(Math.min(...Y)); y <= Math.max(...Y); y++) for (let x = Math.floor(Math.min(...X)); x <= Math.max(...X); x++) { if (m[y * W + x]) continue; if (Math.abs(d) < 1e-6) { m[y * W + x] = 1; continue; } const a = ((X[1] - x) * (Y[2] - y) - (X[2] - x) * (Y[1] - y)) / d, b = ((X[2] - x) * (Y[0] - y) - (X[0] - x) * (Y[2] - y)) / d; if (a > -.15 && b > -.15 && a + b < 1.15) m[y * W + x] = 1; } }
  return m; }
const dt = m => { const d = new Float32Array(W * W).fill(99); for (let i = 0; i < W * W; i++) if (m[i]) d[i] = 0; const R = (i, j, c) => { if (d[j] + c < d[i]) d[i] = d[j] + c; }; for (let y = 1; y < W; y++) for (let x = 1; x < W - 1; x++) { const i = y * W + x; R(i, i - 1, 1); R(i, i - W, 1); R(i, i - W - 1, 1.4); R(i, i - W + 1, 1.4); } for (let y = W - 2; y >= 0; y--) for (let x = W - 2; x > 0; x--) { const i = y * W + x; R(i, i + 1, 1); R(i, i + W, 1); R(i, i + W + 1, 1.4); R(i, i + W - 1, 1.4); } return d; };
export const shape = m => { const on = []; for (let i = 0; i < W * W; i++) if (m[i]) on.push(i); return { m, on, d: dt(m) }; };
export const gap = (a, b) => { let s = 0, t = 0; for (const i of a.on) s += b.d[i]; for (const i of b.on) t += a.d[i]; return Math.max(s / a.on.length, t / b.on.length); };
