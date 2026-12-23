// 文字盤テクスチャ (textures/dial.png) を SVG から生成する:  node make_dial.js
// 座標系: 45.5 px/mm、原点 = 針の軸。
const { chromium } = require('playwright'); const path = require('path');
// 数値は、参考写真1枚目を真正面に補正した画像から採寸した値。
const R = 860, rot = 7.77, CX = 28.8, CY = -4.6, D = Math.PI / 180;      // rot: 文字盤の傾き (時計回り)、CX, CY: 針の軸 (build_watch.py の HX, HY と同じ)
const INK = '#17200a', P = (a, r, cx = 0, cy = 0) => [cx + r * Math.sin(a * D), cy - r * Math.cos(a * D)];
const L = (p, q, w, c = INK) => `<line x1="${p[0]}" y1="${p[1]}" x2="${q[0]}" y2="${q[1]}" stroke="${c}" stroke-width="${w}"/>`;
const poly = (pts, w, c = INK, id) => `<path ${id ? `id="${id}"` : ''} d="M${pts.map((p) => p.map((v) => v.toFixed(2)).join(' ')).join('L')}" fill="none" stroke="${c}" stroke-width="${w}"/>`;
// [角度, 値] の表をなめらかに補間 (Catmull-Rom, 360°で一周)
const table = (T) => (a) => { a = ((a % 360) + 360) % 360; const n = T.length; let i = T.findIndex((p) => p[0] > a); if (i < 0) i = n; const g = (k) => { const q = Math.floor(k / n); return [T[((k % n) + n) % n][0] + 360 * q, T[((k % n) + n) % n][1]]; };
  const [p0, p1, p2, p3] = [g(i - 2), g(i - 1), g(i), g(i + 1)], h = p2[0] - p1[0], u = (a - p1[0]) / h, m1 = (p2[1] - p0[1]) / (p2[0] - p0[0]) * h, m2 = (p3[1] - p1[1]) / (p3[0] - p1[0]) * h;
  return (2 * u ** 3 - 3 * u ** 2 + 1) * p1[1] + (u ** 3 - 2 * u ** 2 + u) * m1 + (3 * u ** 2 - 2 * u ** 3) * p2[1] + (u ** 3 - u ** 2) * m2; };
const range = (a, b, st) => Array.from({ length: Math.floor((b - a) / st + 1e-6) + 1 }, (_, i) => a + i * st);
let s = '';
// 淡色の楕円、内側サークル、放射線
const RX = 9, RY = -1, RI = 288, N0 = 5.714;
s += `<ellipse cx="66" cy="-30" rx="435" ry="379" fill="#cdf57c"/><circle cx="${RX}" cy="${RY}" r="${RI}" fill="#b8ea16"/>`;
for (let i = 0; i < 63; i++) s += L([RX, RY], P(-18.2 + i * N0, 268, RX, RY), 5, '#d2f774');
s += `<circle cx="${RX}" cy="${RY}" r="215" fill="url(#g)"/><circle cx="${RX}" cy="${RY}" r="${RI}" fill="none" stroke="#4c6414" stroke-width="2.4"/>`;
// 内側スケール: 5.7°ごとの目盛り。値は外端の半径 (0 = 線まで)
const OUT = [0, 296, 0, 316, 0, 330, 0, 347, 310, 362, 324, 375, 334, 386, 338, 388, 336, 380, 326, 367, 318, 351, 304, 333, 0, 318, 0, 305, 0], A0 = -18.2, A1 = A0 + 28 * N0;
s += poly(range(A0, A1, 1).concat(A1).map((a) => P(a, 274, RX, RY)), 1.8, '#4c6414') + `<path d="M${range(A0, A1, 1).concat(A1).map((a) => P(a, 291, RX, RY)).concat(range(A0, A1, 1).concat(A1).reverse().map((a) => P(a, 275, RX, RY))).join('L')}Z" fill="#cdf57c"/>`
  + poly(range(A0, A1, 1).concat(A1).map((a) => P(a, 291, RX, RY)), 4.2);
OUT.forEach((o, i) => { const a = A0 + i * N0; s += L(P(a, i % 28 ? 275 : 272, RX, RY), P(a, o || 293, RX, RY), i % 28 ? 3.4 : 4.4); });
// 外周スケール: 針の軸 (CX, CY) まわりに 6°ごと。半径は採寸した非円形の輪郭
const TR = table([[0, 542], [11, 545], [20, 551], [30, 565], [40, 581], [51, 601], [60, 616], [68, 631], [80, 643], [91, 648], [96.6, 648], [110, 639], [125.6, 612], [137, 591], [149, 572], [155, 561], [167, 545], [180, 536], [197, 537], [210, 541], [222, 551], [234, 562], [247, 576], [260, 586], [272, 592], [278, 593], [290, 589], [310, 575], [322, 564], [334, 553], [341, 548], [350, 543]]);
const onTrack = (a) => { let r = 560; for (let k = 0; k < 40; k++) { const p = P(a, r, CX, CY); r += TR(Math.atan2(p[0], -p[1]) / D) - Math.hypot(...p); } return r; };       // 軸まわりの角度 → 軸からの半径
const tick = (a, len, w, o = 0) => L(P(a, onTrack(a) + o, CX, CY), P(a, onTrack(a) - len, CX, CY), w);
s += poly(range(236, 435, 1).map((a) => P(a, onTrack(a) - 1.5, CX, CY)), 4);
for (let i = 0; i < 300; i++) { const m = i / 5, a = rot + m * 6; if (m > 27.95 && m < 31.55) continue;                // サブダイヤルのところは空く
  if (i % 5 === 0) { const M = m % 5 === 0, big = m === 15 || m === 45, left = m > 30;
    s += tick(a, big ? 54 : M ? (left && m < 45 ? 32 : 24) : m > 31 && m < 40 ? 30 : 23, M ? 8.5 : 4.6); }
  else if (m > 8 && m < 27.9) s += tick(a, 10, 3.6);
  else if (m > 31) s += tick(a, m < 37 ? 18 : m < 42 ? 15 : 12, 3.8); }
s += tick(rot + 27.95 * 6, 28, 3.6) + tick(rot + 31.55 * 6, 34, 3.6);
// 数字 7〜12 (細い角丸ストローク)
const G = { 0: 'M0 9Q0 0 9 0T18 9V61Q18 70 9 70T0 61Z', 1: 'M4 6L10 0V70', 2: 'M0 14V9Q0 0 9 0T18 9V22Q18 32 9 42T0 60V70H18', 7: 'M0 0H18L8 70',
  8: 'M9 32Q1 32 1 24V9Q1 0 9 0T17 9V24Q17 32 9 32Q0 32 0 42V60Q0 70 9 70T18 60V42Q18 32 9 32Z', 9: 'M18 28Q18 38 9 38T0 28V9Q0 0 9 0T18 9V58Q18 70 9 70T0 61' };
const num = (t, x, y, a) => `<g transform="translate(${x} ${y}) rotate(${a}) translate(${t.length > 1 ? -22 : -9} -35)" fill="none" stroke="#eaffb8" stroke-width="6.4">` +
  [...t].map((c, i) => `<path d="${G[c]}" transform="translate(${i * 26} 0)"/>`).join('') + '</g>';
[['12', 98, -463, 5], ['11', -139, -411, -17], ['10', -321, -273, -46], ['9', -419, -66, -82], ['8', -402, 175, -112], ['7', -263, 349, -141]].forEach((n) => { s += num(...n); });
// 一段高い縁の文字: [角度, 基線の半径]
const arcPath = (id, T, a, b) => { const f = table(T), A = range(0, 60, 1).map((i) => a + (b - a) * i / 60); return poly(A.map((v) => P(v, f(v))), 0, 'none', id); };
s += '<defs>' + arcPath('p1', [[280, 611], [291, 608], [300, 603], [310, 596], [320, 587], [329, 579], [340, 572]], 291, 330) + arcPath('p2', [[220, 610], [227.5, 617], [236, 628], [245, 638], [254, 645], [261.5, 649], [270, 652]], 262, 226.5)
  + arcPath('p3', [[75, 654], [83, 657], [90, 659], [97, 659], [104, 656], [112, 650], [120, 643]], 82.5, 113) + '</defs>';
const T = (id, t, w) => `<text font-family="Liberation Sans" font-size="57" stroke="${INK}" stroke-width="2" stroke-linejoin="round" fill="${INK}" textLength="${w}"><textPath href="#${id}" textLength="${w}">${t}</textPath></text>`;
s += T('p1', 'START/STOP', 390) + T('p2', 'LAP/RESET', 378) + T('p3', 'SET MODE', 336);
// サブダイヤル
const SX = -19.6, SY = 336;
s += `<g transform="translate(${SX} ${SY})"><circle r="183" fill="#bcee10" stroke="${INK}" stroke-width="8"/>`;
[-22, 38.6, 97, 157.6, 218, 276.5].forEach((a) => { s += L(P(a, 126), P(a, 181), 4); });
const lab = (t, a, up, w, r = 148) => { const h = 12.5, q = up ? r - h : r + h, k = w / q / D / 2, A = range(0, 24, 1).map((i) => up ? a - k + 2 * k * i / 24 : a + k - 2 * k * i / 24), id = 'l' + Math.round(a + 360); A.push(A[24] + (A[24] - A[23]));
  return `<defs>${poly(A.map((v) => P(v, q)), 0, 'none', id)}</defs><text font-family="Liberation Sans" font-weight="700" font-size="35" fill="${INK}"><textPath href="#${id}" textLength="${w}">${t}</textPath></text>`; };
s += lab('TIME', 8.5, 1, 96) + lab('TIME', 63, 1, 92, 152) + lab('SET', 121.5, 1, 74, 153) + lab('TIMER', 188.5, 0, 114, 148) + lab('STOP W', -55.5, 1, 128, 149);
const arrow = (a, r) => `<path transform="translate(${P(a, r)}) rotate(${a})" d="M-7 -4H1V-9L9 0L1 9V4H-7Z" fill="none" stroke="${INK}" stroke-width="2.6"/>`;
s += arrow(88.3, 160) + arrow(141.7, 155);
{ const p = P(248, 151); s += `<g transform="translate(${p}) rotate(-20)"><ellipse rx="8.5" ry="12" fill="none" stroke="${INK}" stroke-width="5"/>${L([-7, 9], [7, -9], 3)}</g>` + poly(range(255, 271, 1).map((a) => P(a, 152)), 4) + poly(range(224, 240, 1).map((a) => P(a, 152)), 4); }
s += '</g>';
// 縁が落とす左上の影 (写真3枚とも同じ側にある)
s += `<path d="M-860 -860H860V860H-860ZM-590 150a740 590 0 0 0 1480 0a740 590 0 0 0 -1480 0Z" fill="#3a4e00" fill-rule="evenodd" opacity=".5" filter="url(#blur)"/>`;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="2048" height="2048" viewBox="${-R} ${-R} ${2 * R} ${2 * R}"><defs><filter id="blur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="20"/></filter><radialGradient id="g"><stop offset="0" stop-color="#d2f7b4"/><stop offset=".3" stop-color="#cdf69a" stop-opacity=".85"/><stop offset="1" stop-color="#b8ea16" stop-opacity="0"/></radialGradient></defs><rect x="${-R}" y="${-R}" width="${2 * R}" height="${2 * R}" fill="#b8ea0a"/>${s}</svg>`;
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 2048, height: 2048 }, deviceScaleFactor: 2 });
  await p.setContent(`<body style="margin:0">${svg}</body>`); await p.screenshot({ path: path.join(__dirname, 'textures/dial.png') }); await b.close(); })();
