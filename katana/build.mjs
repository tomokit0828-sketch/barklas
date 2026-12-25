// src/ -> index.html (self-contained) and artifact.html (same page without the download link)
import { build } from 'esbuild';
import { readFileSync, writeFileSync } from 'node:fs';
const r = await build({ entryPoints: ['src/viewer.js'], bundle: true, minify: true, format: 'esm', write: false, legalComments: 'none', charset: 'utf8' });
const js = r.outputFiles[0].text.replace(/<\/script/gi, '<\\/script'), page = readFileSync('src/page.html', 'utf8').replace('<!--SCRIPT-->', () => `<script type="module">${js}</script>`);
writeFileSync('index.html', page); writeFileSync('artifact.html', page.replace(/<!--DL-->.*?<!--\/DL-->/s, ''));
console.log('index.html', (page.length / 1024 | 0) + ' KB');
