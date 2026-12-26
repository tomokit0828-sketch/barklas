// node tools/skin-gen.mjs [steps]: sows the plates of the skin on the model, runs all 180 forms with the barrels in and out,
// drops every plate that touches another part on the way, and writes src/skin.json.
// node tools/skin-gen.mjs steps check: runs the plates in src/skin.json instead and only reports what they touch; trim also takes those out.
import { Worker } from 'worker_threads'; import { fileURLToPath } from 'url'; import fs from 'fs'; import { build } from 'esbuild';
export const here = fileURLToPath(new URL('.', import.meta.url));
// the textures are drawn on a canvas; off the page nothing needs them
export const stub = `globalThis.document={createElement:()=>({width:0,height:0,getContext:()=>new Proxy({},{get:(t,k)=>k in t?t[k]:(k==='getImageData'||k==='createImageData')?(x,y,w,h)=>({data:new Uint8ClampedArray(4*(w||x||1)*(h||y||1))}):()=>({addColorStop(){}}),set:(t,k,v)=>(t[k]=v,1)})})};import{createRequire as __c}from'module';`;
const steps = +(process.argv[2] || 40), check = !!process.argv[3], trim = process.argv[3] === 'trim', file = here + `.fit-${process.pid}.mjs`;
await build({ entryPoints: [here + 'skin-fit.js'], bundle: true, platform: 'node', format: 'esm', outfile: file, banner: { js: stub }, logLevel: 'error' });
const { FORMS } = await import('../src/forms.js'), jobs = FORMS.map(f => f.id), dead = {}; let groups, q = 0, done = 0; const t0 = Date.now();
const kill = l => { for (const [k, i, why] of l) (dead[k] ??= new Map()).set(i, why); };
await new Promise((res, rej) => { for (let k = 0; k < 4; k++) { const w = new Worker(file, { workerData: { k, steps, check }, execArgv: ['--no-warnings'] }); w.on('error', rej); w.on('message', r => { if (r.groups) return void (groups = r.groups); if (r.dead) { kill(r.dead); if (r.id) done++; } if (done === jobs.length) return res(); if (q < jobs.length) w.postMessage(jobs[q++]); }); } });
fs.unlinkSync(file);
const S = 11, out = [], stat = {}, why = {}; let n = 0, all = 0;
for (const [k, a] of groups) { const [ch, host] = k.split('|'), d = dead[k] ?? new Map(), keep = []; for (let i = 0; i < a.length / S; i++) if (!d.has(i)) keep.push(...a.slice(i * S, i * S + S)); else { const e = k.replace(/\d+\|/, '|') + ' < ' + d.get(i); why[e] = (why[e] || 0) + 1; }
  const m = keep.length / S; all += a.length / S; n += m; const f = k.replace(/\d+\|/, '|'); stat[f] ??= [0, 0]; stat[f][0] += m; stat[f][1] += a.length / S; if (m) out.push([ch, host, Buffer.from(Int16Array.from(keep).buffer).toString('base64')]); }
if (!check || trim) fs.writeFileSync(here + '../src/skin.json', JSON.stringify({ groups: out }));
console.log(`${n} of ${all} plates, ${out.length} groups, ${Math.round((Date.now() - t0) / 1000)} s`); console.log(Object.entries(stat).map(([k, v]) => `${k} ${v.join('/')}`).join('; ')); console.log(Object.entries(why).sort((a, b) => b[1] - a[1]).slice(0, 40).map(e => e.join(' ')).join('\n')); process.exit(0);
