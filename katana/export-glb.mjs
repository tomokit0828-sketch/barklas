// Renders the page headlessly and writes katana.glb (needs playwright).
import { createRequire } from 'node:module'; import { writeFileSync } from 'node:fs'; import { resolve } from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage({ viewport: { width: 200, height: 200 } });
await p.addInitScript(() => { window.__glb = true; window.__manual = true; });
await p.goto('file://' + resolve('index.html'), { waitUntil: 'domcontentloaded' }); await p.waitForFunction(() => window.exportGLB, null, { timeout: 120000 });
const s = await p.evaluate(async () => { const u = await exportGLB(); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); });
writeFileSync('katana.glb', Buffer.from(s, 'base64')); writeFileSync('blender/forms.json', JSON.stringify(await p.evaluate(() => katana.forms), null, 1)); console.log('katana.glb', (s.length * .75 / 1024 | 0) + ' KB'); await b.close();
