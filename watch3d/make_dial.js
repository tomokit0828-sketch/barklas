// 文字盤テクスチャ (textures/dial.png) を SVG から生成する:  node make_dial.js
// 座標系: 45.5 px/mm、原点 = 針の軸。
const { chromium } = require('playwright'); const path = require('path');
const R = 860, rot = 9.5, D = Math.PI / 180;            // 文字盤は 9.5°時計回りに傾いている
const P = (a, rx, ry = rx, cx = 0, cy = 0) => [cx + rx * Math.sin(a * D), cy - ry * Math.cos(a * D)];
const L = (p, q, w, c = '#17200a') => `<line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="${c}" stroke-width="${w}"/>`;
let s = '';
// 淡色の楕円、内側サークル、放射線
s += `<ellipse cx="52" cy="-22" rx="430" ry="378" fill="#d0f45e"/><circle r="287" fill="#b8ea16"/><circle r="287" fill="url(#g)"/>`;
for (let i = 0; i < 80; i++) s += L(P(i * 4.5, 40), P(i * 4.5, 278), 3.6, '#e6fbb4');
s += `<circle r="287" fill="none" stroke="#3c4d10" stroke-width="2.5"/>`;
// 内側スケール
const a0 = -17, a1 = 142, len = [297, 308, 324, 345, 362, 378, 389, 393, 388, 374, 358, 341, 326, 312];
const arc = (r) => { const p = P(a0, r), q = P(a1, r); return `<path d="M${p}A${r} ${r} 0 0 1 ${q}" fill="none" stroke="#17200a" stroke-width="4"/>`; };
s += arc(274) + arc(292);
for (let i = 0; i <= 52; i++) { const a = a0 + (a1 - a0) * i / 52; let r = 292;
  if (i % 4 === 0) r = len[i / 4]; else if (i % 4 === 2) r = 292 + Math.max(0, 34 * Math.sin(i / 52 * Math.PI));
  s += L(P(a, 274), P(a, r), i % 4 ? 2.6 : 4); }
// 外周スケール
const X = 20, rx = 610, ry = 537, O = (a, d) => P(a, rx - d, ry - d, X, 0);
{ const p = O(rot + 187.2, 0), q = O(rot + 372, 0); s += `<path d="M${p}A${rx} ${ry} 0 1 1 ${q}" fill="none" stroke="#17200a" stroke-width="4"/>`; }
for (let i = 0; i < 300; i++) { const m = i / 5; if (m > 27.4 && m < 31.2) continue; const a = rot + m * 6;
  if (i % 75 === 0 && m) s += L(O(a, -8), O(a, 46), 9);
  else if (i % 25 === 0) s += L(O(a, 0), O(a, 27), 9);
  else if (i % 5 === 0) s += L(O(a, 0), O(a, 23), 4.5);
  else if (m > 12) s += L(O(a, 0), O(a, m > 33 ? 13 : 10), 3); }
s += L(O(rot + 27.4 * 6, -4), O(rot + 27.4 * 6, 30), 4) + L(O(rot + 31.2 * 6, -4), O(rot + 31.2 * 6, 30), 4);
// 数字 7〜12 (細い角丸ストローク)
const G = { 0: 'M0 9Q0 0 9 0T18 9V61Q18 70 9 70T0 61Z', 1: 'M2 8L10 0V70', 2: 'M0 14V9Q0 0 9 0T18 9V22Q18 32 9 42T0 60V70H18', 7: 'M0 0H18L6 70',
  8: 'M9 32Q1 32 1 24V9Q1 0 9 0T17 9V24Q17 32 9 32Q0 32 0 42V60Q0 70 9 70T18 60V42Q18 32 9 32Z', 9: 'M18 28Q18 38 9 38T0 28V9Q0 0 9 0T18 9V58Q18 70 9 70T0 61' };
const num = (t, x, y, a) => `<g transform="translate(${x} ${y}) rotate(${a}) translate(${t.length > 1 ? -22 : -9} -35)" fill="none" stroke="#f2ffd2" stroke-width="7">` +
  [...t].map((c, i) => `<path d="${G[c]}" transform="translate(${i * 26} 0)"/>`).join('') + '</g>';
[['12', 0], ['11', -30], ['10', -60], ['9', -90], ['8', -120], ['7', -150]].forEach(([t, a]) => { const p = P(a + rot, 436, 440, 4, 0); s += num(t, p[0], p[1], a + rot); });
// フランジの文字: 楕円に沿わせる
const eps = (id, k, a, b, sw) => { const p = P(a, rx + k, ry + k, X), q = P(b, rx + k, ry + k, X); return `<path id="${id}" d="M${p}A${rx + k} ${ry + k} 0 0 ${sw} ${q}" fill="none"/>`; };
s += `<defs>${eps('p1', 20, 285, 345, 1)}${eps('p2', 66, 268, 205, 0)}${eps('p3', 24, 70, 140, 1)}</defs>`;
const T = (id, t) => `<text font-family="Liberation Sans" font-weight="600" font-size="60" stroke="#17200a" stroke-width="1.4" fill="#17200a" letter-spacing="1"><textPath href="#${id}">${t}</textPath></text>`;
s += T('p1', 'START/STOP') + T('p2', 'LAP/RESET') + T('p3', 'SET MODE');
// サブダイヤル
s += `<g transform="translate(-23 335)"><circle r="183" fill="#bcee10" stroke="#17200a" stroke-width="9"/>`;
[-22, 40, 98, 157, 218, 278].forEach(a => s += L(P(a, 142), P(a, 181), 4.5));
const lab = (t, a, up, sz = 40) => { const p = P(a, 160); return `<text font-family="Liberation Sans Narrow, Liberation Sans" font-weight="700" font-size="${sz}" fill="#17200a" text-anchor="middle" transform="translate(${p}) rotate(${up ? a : a - 180}) scale(.88 1)" dy="${sz * .36}">${t}</text>`; };
s += lab('TIME', 9, 1) + lab('TIME', 63, 1, 37) + lab('⇨', 88, 1, 26) + lab('SET', 121, 1, 37) + lab('⇨', 144, 1, 26) + lab('TIMER', 188, 0) + lab('STOP W.', -52, 1, 34) + lab('0', 248, 0, 34);
{ const p = P(248, 160); s += L([p[0] - 14, p[1] + 5], [p[0] + 14, p[1] - 5], 3) + L(P(226, 160), P(239, 160), 4) + L(P(257, 160), P(270, 160), 4); }
s += '</g>';
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="2048" viewBox="${-R} ${-R} ${2 * R} ${2 * R}"><defs><radialGradient id="g"><stop offset="0" stop-color="#e4fbb8"/><stop offset=".3" stop-color="#cdf57a" stop-opacity=".8"/><stop offset="1" stop-color="#b8ea16" stop-opacity="0"/></radialGradient></defs><rect x="${-R}" y="${-R}" width="${2 * R}" height="${2 * R}" fill="#b8ea0a"/>${s}</svg>`;
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 2048, height: 2048 }, deviceScaleFactor: 2 });
  await p.setContent(`<body style="margin:0">${svg}</body>`); await p.screenshot({ path: path.join(__dirname, 'textures/dial.png') }); await b.close(); })();
