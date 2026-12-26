import fs from 'fs'; import { raster, shape, gap, W } from './outline.js'; import { FORMS } from '../src/forms.js';
const L = FORMS.map(f => ({ id: f.id, ...shape(raster(f)), near: [99, ''] })); let bad = 0;
for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const g = gap(L[i], L[j]); if (g < L[i].near[0]) L[i].near = [g, L[j].id]; if (g < L[j].near[0]) L[j].near = [g, L[i].id]; if (g < 2) { bad++; console.log('alike', L[i].id, L[j].id, g.toFixed(2)); } }
const n = L.map(x => x.near[0]).sort((a, b) => a - b); console.log(`${L.length} forms; nearest neighbour: least ${n[0].toFixed(2)}, median ${n[n.length >> 1].toFixed(2)} px of ${W}; pairs under 2 px: ${bad}`);
// half-size outlines for the picker
const out = {}; for (const { id, m } of L) { const b = new Uint8Array(512); for (let y = 0; y < 64; y++) for (let x = 0; x < 64; x++) { let k = 0; for (const [u, v] of [[0, 0], [1, 0], [0, 1], [1, 1]]) k += m[(2 * y + v) * W + 2 * x + u]; if (k > 1) b[(63 - y) * 8 + (x >> 3)] |= 128 >> (x & 7); } out[id] = Buffer.from(b).toString('base64'); }
fs.writeFileSync(process.env.SIL, JSON.stringify(out)); process.exit(bad ? 1 : 0);
