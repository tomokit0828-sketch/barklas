// node tools/count.mjs: how many parts move in each form, the plates of the skin included
import { FORMS, evaluate, CHANNELS } from '../src/forms.js'; import fs from 'fs';
const { groups } = JSON.parse(fs.readFileSync(new URL('../src/skin.json', import.meta.url))), n = {}; let all = 0; for (const [ch, , b] of groups) { const k = Buffer.from(b, 'base64').length / 22; n[ch] = (n[ch] || 0) + k; all += k; }
const c = FORMS.slice(1).map(f => { const w = evaluate(f.id, 1).sw; return [f.id, CHANNELS.reduce((s, [k]) => s + (w[k] ? n[k] || 0 : 0), 0)]; }).sort((a, b) => a[1] - b[1]);
console.log(`plates ${all}; moving in a form: mean ${(c.reduce((s, x) => s + x[1], 0) / c.length).toFixed(0)}, least ${c[0]}, most ${c.at(-1)}`);
