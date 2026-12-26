// node tools/distinct.mjs: draws the outline of every finished form at the same size and compares all pairs.
// Two forms count as different when their outlines lie at least 2 of 128 pixels apart on average. Also writes the outlines the picker shows.
import { build } from 'esbuild'; import { spawnSync } from 'child_process'; import fs from 'fs'; import { stub } from './stub.mjs';
const here = new URL('.', import.meta.url).pathname, file = here + `.fit-${process.pid}.mjs`; await build({ entryPoints: [here + 'distinct-run.js'], bundle: true, platform: 'node', format: 'esm', outfile: file, banner: { js: stub }, logLevel: 'error' });
const r = spawnSync('node', ['--no-warnings', file], { stdio: 'inherit', env: { ...process.env, SIL: here + '../src/outlines.json' } }); fs.unlinkSync(file); process.exit(r.status);
