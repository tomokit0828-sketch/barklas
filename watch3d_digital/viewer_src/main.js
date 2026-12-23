// デジタル腕時計ビューア: watch_digital.glb を表示し、液晶を canvas に描いて時刻に連動させる
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import glb from '/tmp/watchd_view.glb';      // prepare.mjs の出力。esbuild の binary ローダーで埋め込む
import lcdURL from '../textures/lcd.png'; import weaveURL from '../textures/weave.png'; import weaveNURL from '../textures/weave_n.png';   // data: URI (img 経由で読むので、fetch を禁じる表示環境でも動く)

async function main() {
const $ = (id) => document.getElementById(id), stage = $('stage');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.NoToneMapping;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap; stage.append(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#ffffff');
const camera = new THREE.PerspectiveCamera(24, 1, .01, 2);

// 映り込み用スタジオ (studio.py の照明配置と同じ向き。単位は 1/50 mm)
const env = new THREE.Scene(), k = 1 / 50;
{ const c = document.createElement('canvas'); c.width = 4; c.height = 256; const g = c.getContext('2d'), l = g.createLinearGradient(0, 256, 0, 0);
  [[0, 150], [.3, 70], [.45, 105], [.55, 60], [.7, 70], [.88, 120], [1, 170]].forEach(([p, v]) => l.addColorStop(p, `rgb(${v},${v},${Math.min(255, v * 1.05)})`));
  g.fillStyle = l; g.fillRect(0, 0, 4, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Mesh(new THREE.SphereGeometry(20, 48, 48), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide })); s.rotation.x = Math.PI / 2; env.add(s); }
const panel = (x, y, z, w, h, i, ty = 0) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w * k, h * k), new THREE.MeshBasicMaterial({ color: new THREE.Color(i, i, i * 1.02), side: THREE.DoubleSide }));
  m.position.set(x * k, y * k, z * k); m.up.set(0, 0, 1); m.lookAt(0, ty * k, 0); env.add(m); };
panel(-120, 90, 120, 100, 130, 4.2); panel(150, 40, 90, 60, 130, 2.6); panel(20, -150, 60, 170, 45, 1.6); panel(10, 170, 110, 170, 60, 2.4);
const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(env, 0, .1, 100).texture; scene.environmentIntensity = 1.3;
// 風防専用の映り込み
{ env.children.slice(1).forEach((c) => env.remove(c)); panel(-150, 120, 150, 60, 10, 9); panel(150, 120, 110, 12, 50, 3); }
const glassEnv = pm.fromScene(env, 0, .1, 100).texture;

const key = new THREE.DirectionalLight('#ffffff', 1.25); key.position.set(-.045, .07, .19); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -.02, right: .02, top: .02, bottom: -.02, near: .1, far: .3 }); key.shadow.bias = -.0002; key.shadow.radius = 4; scene.add(key);

const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.enablePan = false; controls.minDistance = .09; controls.maxDistance = .45;
const VIEWS = { front: [-.004, -.045, .25], left: [-.16, -.05, .18], right: [.16, -.05, .18], back: [.13, .15, -.15] };
let goal = null;
const view = (n) => { const p = new THREE.Vector3(...VIEWS[n]); goal = p; };
controls.addEventListener('start', () => { goal = null; });

// ── 液晶: 7セグメント配置のドット (build_digital.py と同じ寸法, mm)
const LX0 = -15.5, LY1 = 9.6, LW = 31, LH = 17.2, PX = 44, cv = document.createElement('canvas'); cv.width = LW * PX; cv.height = LH * PX; const g2 = cv.getContext('2d');
const SEGS = ['abcdef', 'I', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgecd', 'abc', 'abcdefg', 'abcdfg'];
// 数字は扇形に並ぶ: 中心 (FX, FY)、桁の中心の角度 a0、マスの角度 FP、行の境目の半径 fr
const FX = 1.086, FY = 43.869, FP = [.0107, .01086], fr = (j, big) => big ? 40.815 + .7917 * j - .00498 * j * j : 36.5 + .58 * j;
const SLOT = [[-.2010, 1], [-.1036, 1], [.0218, 1], [.1256, 1], [-.0577, 0], [.0190, 0]], COLON = -.0408;
const cell = (a0, n, i, j, big) => { const a = [.07, .93].map((e) => a0 + (i + e - n / 2) * FP[big]), r = [.05, .95].map((e) => fr(j + e, big)); return [[a[0], r[0]], [a[0], r[1]], [a[1], r[1]], [a[1], r[0]]]; };
const cells = (d, big) => { const [W, H, w, mid] = big ? [7, 10, 2, 4] : [5, 5, 1, 2], has = (s) => SEGS[d].includes(s), r = [];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if ((has('a') && y < w) || (has('d') && y >= H - w) || (has('g') && y === mid) || (has('f') && x < w && y <= mid) || (has('e') && x < w && y >= mid)
    || (has('b') && x >= W - w && y <= mid) || (has('c') && x >= W - w && y >= mid) || (has('I') && (big ? x === 3 || x === 4 : x === 2 || (x === 1 && y === 0)))) r.push([x, y]); return r; };
function lit(sec) { const h = Math.floor(sec / 3600), m = Math.floor(sec / 60) % 60, s = sec % 60, out = [];
  [h / 10, h % 10, m / 10, m % 10, s / 10, s % 10].forEach((v, i) => { const [a0, big] = SLOT[i]; for (const [x, y] of cells(Math.floor(v), big)) out.push(cell(a0, big ? 7 : 5, x, y, big)); });
  for (const x of [0, 1]) for (const y of [1, 2, 5, 6]) out.push(cell(COLON, 2, x, y, 1)); return out; }
let lcdImg, lcdTex, burst = null; const rnd = (i, k) => { const v = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return v - Math.floor(v); };
function drawLCD(sec, k = 0, phase = 0) {       // k = 0: 時刻, 1: ドットがばらばら
  g2.drawImage(lcdImg, 0, 0, cv.width, cv.height); const D = lit(sec);
  for (const [dx, dy, col] of [[.13, -.17, 'rgba(10,45,8,.28)'], [0, 0, '#0a1a12']]) { g2.fillStyle = col;
    D.forEach((q, i) => { let da = 0, dr = 0; if (k > 0) { if (rnd(i, 9) < k * .55) return; const tx = -11 + 22 * rnd(i, 1 + phase), ty = 5.2 - 9.2 * rnd(i, 2 + phase); da = (Math.atan2(tx - FX, FY - ty) - q[0][0]) * k; dr = (Math.hypot(tx - FX, FY - ty) - q[0][1]) * k; }
      g2.beginPath(); for (const [a, r] of q) g2.lineTo((FX + (r + dr) * Math.sin(a + da) + dx - LX0) * PX, (LY1 - FY + (r + dr) * Math.cos(a + da) - dy) * PX); g2.fill(); }); }
  lcdTex.needsUpdate = true; }
const startBurst = () => { burst = performance.now(); };
const now = () => { const d = new Date(); return d.getHours() + d.getMinutes() / 60 + (d.getSeconds() + d.getMilliseconds() / 1000) / 3600; };
let mode = 'now', t = now(), shown = null;
function setMode(m) { mode = m; $('now').setAttribute('aria-pressed', m === 'now'); $('fast').setAttribute('aria-pressed', m === 'fast'); }
$('burst').onclick = startBurst; $('now').onclick = () => setMode('now'); $('fast').onclick = () => setMode(mode === 'fast' ? 'hold' : 'fast');
$('time').oninput = (e) => { setMode('hold'); t = e.target.value / 60; };
document.querySelectorAll('[data-view]').forEach((b) => { b.onclick = () => view(b.dataset.view); });

const img = (u) => new Promise((ok, ng) => { const i = new Image(); i.onload = () => ok(i); i.onerror = ng; i.src = u; });
const [li, w1, w2] = await Promise.all([img(lcdURL), img(weaveURL), img(weaveNURL)]); lcdImg = li;
lcdTex = new THREE.CanvasTexture(cv); lcdTex.colorSpace = THREE.SRGBColorSpace; lcdTex.flipY = false; lcdTex.anisotropy = renderer.capabilities.getMaxAnisotropy(); drawLCD(0);
const tile = (i, srgb) => { const t = new THREE.Texture(i); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.needsUpdate = true; return t; };
// 見る角度で色が変わる塗装・樹脂 (face: 正面の色, edge: 斜めの色) + メタリックの粒
const tint = (m, face, edge, pow, flake, glow) => { if (m.userData.tint) return; m.userData.tint = 1; m.color.set('#ffffff'); const f = new THREE.Color(face), e = new THREE.Color(edge), v = (c) => `vec3(${c.r.toFixed(4)}, ${c.g.toFixed(4)}, ${c.b.toFixed(4)})`;
  m.customProgramCacheKey = () => [face, edge, pow, flake, glow].join(); m.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vFp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvFp = (modelMatrix * vec4(position, 1.)).xyz * 7500.;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vFp;\nvec3 fh(vec3 p){ p = fract(p * vec3(.1031, .1030, .0973)); p += dot(p, p.yxz + 33.33); return fract((p.xxy + p.yxx) * p.zyx); }')
      .replace('#include <color_fragment>', `#include <color_fragment>\nfloat tn = pow(1. - abs(dot(normalize(vNormal), normalize(vViewPosition))), ${pow.toFixed(2)}); vec3 tc = mix(${v(f)}, ${v(e)}, clamp(tn * 1.5, 0., 1.)); diffuseColor.rgb = tc;`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>\ntotalEmissiveRadiance += tc * ${glow.toFixed(3)};`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>\nfloat fk = 1. / (1. + pow(length(fwidth(vFp)) * .55, 2.)); normal = normalize(normal + ${flake.toFixed(3)} * mix(.35, 1., fk) * (fh(floor(vFp) + 500.) - .5));`); }; };
const gltf = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), '');
const model = gltf.scene; model.rotation.x = Math.PI / 2; model.position.z = .004; scene.add(model);
model.traverse((o) => { if (!o.isMesh) return; const m = o.material, n = m.name;
  if (n === 'Crystal') { o.material = new THREE.MeshPhysicalMaterial({ color: 0, roughness: 0, metalness: 0, envMap: glassEnv, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }); return; }
  if (o.userData.done) return;
  if (n === 'LCD') { m.map = lcdTex; m.color.set('#ffffff'); m.emissive = new THREE.Color('#ffffff'); m.emissiveMap = lcdTex; m.emissiveIntensity = .2; m.envMapIntensity = .5; m.roughness = 1; }
  if (n === 'Nylon_Black') { m.map = tile(w1, true); m.normalMap = tile(w2); m.color.set('#ffffff'); m.roughness = .9; m.envMapIntensity = .7; }
  if (n === 'Case_Translucent_Purple') { m.transmission = 0; m.roughness = .36; m.emissiveIntensity = 1; tint(m, '#74548f', '#54169f', 1.6, 0, .10); }
  if (n === 'Button_Lavender') { m.emissive = m.color.clone(); m.emissiveIntensity = .14; }
  if (n === 'Paint_Purple_Metallic') tint(m, '#6a48b0', '#6c2e54', 1.3, .22, 0);
  if (n === 'Paint_Purple_Inner') tint(m, '#482258', '#3a1a3c', 1.5, .16, 0); });
const ray = new THREE.Raycaster(); let down = null;      // 時計の稲妻ボタンを押しても散る
renderer.domElement.addEventListener('pointerdown', (e) => { down = [e.clientX, e.clientY]; });
renderer.domElement.addEventListener('pointerup', (e) => { if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6) return; const b = renderer.domElement.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((e.clientX - b.left) / b.width * 2 - 1, 1 - (e.clientY - b.top) / b.height * 2), camera); const h = ray.intersectObject(model, true)[0]; if (h && /Bolt/.test(h.object.name)) startBurst(); });
camera.position.set(...VIEWS.front); view('front'); camera.position.copy(goal); goal = null; $('load').remove(); document.body.dataset.ready = '1';

const fit = () => { const w = stage.clientWidth, h = stage.clientHeight; renderer.setSize(w, h); camera.aspect = w / h; camera.fov = 2 * Math.atan(Math.max(.088, .078 / camera.aspect) / 2 / .25) * 180 / Math.PI; camera.updateProjectionMatrix(); };
new ResizeObserver(fit).observe(stage); fit();
let last = performance.now();
renderer.setAnimationLoop((ms) => { const dt = Math.min(.1, (ms - last) / 1000); last = ms;
  if (mode === 'now') t = now(); else if (mode === 'fast') t = (t + dt * .4) % 24;   // 30秒で12時間
  const ss = Math.floor(t * 3600 + 1e-4) % 86400;
  if (burst !== null) { const e = (ms - burst) / 1000; if (e > 3) { burst = null; shown = null; } else drawLCD(ss, Math.max(0, Math.min(1, e / .35, (3 - e) / .5)), Math.floor(Math.max(0, e) / .45) * 3); }
  if (ss !== shown) { shown = ss; if (burst === null) drawLCD(ss); const s = [ss / 3600, ss / 60 % 60, ss % 60].map((v) => String(Math.floor(v)).padStart(2, '0')).join(':'); $('clock').textContent = s; $('time').value = Math.floor(ss / 60); $('time').setAttribute('aria-valuetext', s); }
  if (goal) { const r = camera.position.length(), g = goal.length(); camera.position.lerp(goal, 1 - Math.exp(-dt * 5)).setLength(r + (g - r) * (1 - Math.exp(-dt * 5))); if (camera.position.distanceTo(goal) < .001) goal = null; }
  controls.update(); renderer.render(scene, camera); });
window.__watch = { get t() { return t; }, set t(v) { setMode('hold'); t = v; }, burst: startBurst, get bursting() { return burst !== null; }, lit, model, camera, view };
}
main().catch((e) => { const m = document.getElementById('msg'); if (m) m.textContent = '3D表示を開始できませんでした。別のブラウザ (Safari / Chrome) で開いてみてください。(' + (e?.message || e) + ')'; console.error(e); });
