// Renders the page headlessly and writes katana.glb (needs playwright).
import { createRequire } from 'node:module'; import { writeFileSync } from 'node:fs'; import { resolve } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage({ viewport: { width: 200, height: 200 } });
await p.addInitScript(() => { window.__glb = true; window.__manual = true; });
await p.goto('file://' + resolve('index.html'), { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => window.exportGLB, null, { timeout: 120000 });
const s = await p.evaluate(async () => { const u = await exportGLB(); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); });
const small = pack(Buffer.from(s, 'base64')); writeFileSync('katana.glb', small); writeFileSync('blender/forms.json', JSON.stringify(await p.evaluate(() => katana.forms), null, 1)); console.log('katana.glb', (small.length / 1024 | 0) + ' KB'); await b.close();

// The forms share many identical tracks: keep one copy of each, and drop the accessor padding.
function pack(glb) {
  const jl = glb.readUInt32LE(12), G = JSON.parse(glb.subarray(20, 20 + jl)), B = glb.subarray(28 + jl), W = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }, Z = { 5121: 1, 5123: 2, 5125: 4, 5126: 4 };
  const views = [], bufs = [], seen = new Map(), acc = [], map = []; let at = 0;
  const view = (buf, target) => { const pad = -buf.length & 3; views.push({ buffer: 0, byteOffset: at, byteLength: buf.length, ...(target ? { target } : {}) }); bufs.push(buf, Buffer.alloc(pad)); at += buf.length + pad; return views.length - 1; };
  G.accessors.forEach((a, i) => { const v = G.bufferViews[a.bufferView], n = a.count * W[a.type] * Z[a.componentType], o = (v.byteOffset || 0) + (a.byteOffset || 0); if (v.byteStride && v.byteStride !== W[a.type] * Z[a.componentType]) throw Error('stride');
    const buf = B.subarray(o, o + n), key = a.type + a.componentType + (v.target || '') + buf.toString('latin1'); if (!seen.has(key)) { acc.push({ ...a, bufferView: view(buf, v.target), byteOffset: undefined }); seen.set(key, acc.length - 1); } map[i] = seen.get(key); });
  for (const im of G.images || []) { const v = G.bufferViews[im.bufferView]; im.bufferView = view(B.subarray(v.byteOffset || 0, (v.byteOffset || 0) + v.byteLength)); }
  for (const m of G.meshes) for (const p of m.primitives) { for (const o of [p.attributes, ...(p.targets || [])]) for (const k in o) o[k] = map[o[k]]; if (p.indices !== undefined) p.indices = map[p.indices]; }
  for (const an of G.animations || []) { const had = new Map(), ss = []; for (const c of an.channels) { const q = an.samplers[c.sampler], k = map[q.input] + '/' + map[q.output] + q.interpolation; if (!had.has(k)) { ss.push({ ...q, input: map[q.input], output: map[q.output] }); had.set(k, ss.length - 1); } c.sampler = had.get(k); } an.samplers = ss; }
  G.accessors = acc; G.bufferViews = views; G.buffers = [{ byteLength: at }];
  let j = Buffer.from(JSON.stringify(G)); j = Buffer.concat([j, Buffer.alloc(-j.length & 3, 32)]); const h = Buffer.alloc(20), b = Buffer.alloc(8); h.write('glTF'); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + j.length + at, 8); h.writeUInt32LE(j.length, 12); h.write('JSON', 16); b.writeUInt32LE(at, 0); b.write('BIN\0', 4);
  return Buffer.concat([h, j, b, ...bufs]);
}
