import OUTLINES from './outlines.json' with { type: 'json' };
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { buildKatana, evaluate, clips, MODES, FORMS, pt, edgeN } from './model.js';
import { mechanics, gains } from './mechanics.js';

const $ = i => document.getElementById(i), calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: false, powerPreference: 'high-performance' });
renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(24, 1, .5, 120);

// studio: long softboxes make the flats of the blade read
{
  const env = new THREE.Scene(), box = (c, i, x, y, z, w, h) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(i), side: THREE.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m); };
  env.background = new THREE.Color(0x0c0d0f);
  box(0xffffff, 11, 0, 10, 3, 16, 1.6); box(0xeef4ff, 7, -9, 3, 6, 1.4, 11); box(0xffffff, 6, 9, 2, 6, 1.2, 11); box(0xffffff, 8, 0, 5, -10, 18, 1.4);
  box(0xf2f4f8, 2.3, 0, 3.4, 11, 22, 2.8); box(0xf2f4f8, 1.1, 0, -.6, 12, 22, 2.4); box(0xf2f4f8, 2.1, 0, -5, 10, 22, 1.6); box(0x2a6bff, 1.4, 0, -9, -3, 14, 2);
  const p = new THREE.PMREMGenerator(renderer); scene.environment = p.fromScene(env, .02).texture; scene.environmentIntensity = 1; p.dispose();
}
{ // backdrop
  const c = document.createElement('canvas'); c.width = 512; c.height = 512; const g = c.getContext('2d'), d = g.createRadialGradient(256, 250, 10, 256, 256, 370);
  d.addColorStop(0, '#7b7f86'); d.addColorStop(.5, '#43464c'); d.addColorStop(1, '#1d1f24'); g.fillStyle = d; g.fillRect(0, 0, 512, 512);
  scene.background = new THREE.CanvasTexture(c); scene.background.colorSpace = THREE.SRGBColorSpace; scene.backgroundIntensity = .5;
}
const key = new THREE.DirectionalLight(0xffffff, 1.5); key.position.set(-4, 9, 8); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -.0004; key.shadow.normalBias = .01;
Object.assign(key.shadow.camera, { left: -8, right: 8, top: 8, bottom: -8, near: 1, far: 30 }); scene.add(key);
const rim = new THREE.DirectionalLight(0xdce8ff, 1.4); rim.position.set(5, 2, -8); scene.add(rim);

const rig = buildKatana(); rig.hide = !window.__glb;
const tilt = new THREE.Group(); tilt.add(rig.root); const mech = mechanics(rig, pt, edgeN); scene.add(tilt);
// the core really lights the metal round it
const glowRig = new THREE.Group(), lamps = [[.45, 0, .62], [.45, 0, -.62], [1.1, -.55, .3], [3.2, -.1, .5], [3.2, -.1, -.5], [5.6, .1, .45]].map(([a, n, z]) => { const l = new THREE.PointLight(0x1f6dff, 1, 3.2, 1.8); l.position.copy(pt(a, n, z)); glowRig.add(l); return l; }); tilt.add(glowRig);
function show() {
  const p = evaluate(mode, t); p.gun = Math.max(p.gun, gun); p.flow = p.charge === 1 && !calm ? flow : 0; rig.pose(p);
  lamps.forEach((l, i) => { l.intensity = (i < 3 ? .22 + .3 * p.aim + .5 * p.gun : .08) + p.glow * (i < 3 ? .2 : .9); });
}
const controls = new OrbitControls(camera, $('view')); controls.enableDamping = true; controls.enablePan = true; controls.minDistance = 3; controls.maxDistance = 70; controls.autoRotateSpeed = 1.1;

const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }), composer = new EffectComposer(renderer, rt);
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), .34, .42, .5);
// Bloom only what is bluer than any reflection can be, so chrome never glows.
const hp = bloom.materialHighPassFilter; hp.fragmentShader = hp.fragmentShader.replace(/float v = [^;]+;/, 'float v = texel.b - 2.6 * max( texel.r, texel.g );');
composer.addPass(new RenderPass(scene, camera)); composer.addPass(bloom); composer.addPass(new OutputPass());

/* framing: silhouette of every finished form, measured from its parts */
// curved parts: use real vertices, thinned
const cloud = []; rig.root.traverse(o => { if (o.isMesh) { const a = o.geometry.attributes.position; for (let i = 0; i < a.count; i += o.parent.name.startsWith('Light_') ? 2 : 37) cloud.push([o, new THREE.Vector3().fromBufferAttribute(a, i)]); } });
const hulls = {};
function hull(id) { return hulls[id] ??= (() => { rig.pose(evaluate(id, 1)); tilt.updateMatrixWorld(true); const inv = rig.root.matrixWorld.clone().invert(), v = new THREE.Vector3(); const out = cloud.map(([o, q]) => { v.copy(q).applyMatrix4(o.matrixWorld).applyMatrix4(inv); return [v.x, v.y]; }); show(); return out; })(); }
const ROLE = { 斬: '引き斬り', 刺: '刺突', 重: '打ち込み', 連: '二連' }, x2 = v => v.toFixed(2) + '倍';
function stats(id) { const k = mech(id); show(); return [['間合い', x2(k.reach), k.reach > 1.05], ['打ち込みの重さ', x2(k.me), k.me > 1.05], ...('斬連'.includes(BY[id].role) ? [['押し切る力', x2(k.force), k.force < .95]] : []), ['振りの慣性', x2(k.inertia), k.inertia < .9], ['当たる刃', String(k.edges), k.edges > 1]]; }
let flow = 0, gun = 0, gunWant = 0, mode = 'uchigatana', want = 'uchigatana', t = 0, goal = 0, view = 'side', W = 1, H = 1, playing = false, hold = 0;
// one stroke when a form is ready: a cut, a thrust, a blow or a full turn, about the hand
let blow = 1; const grip0 = pt(-1.2, 0), kf = (x, K) => { let i = 1; while (i < K.length - 1 && K[i][0] < x) i++; const [a, p] = K[i - 1], [b, q] = K[i], k = Math.min(1, Math.max(0, (x - a) / (b - a))); return p + (q - p) * k * k * (3 - 2 * k); };
function strike() { const r = BY[mode].role, x = blow, a = x >= 1 ? 0 : r === '斬' ? kf(x, [[0, 0], [.35, .55], [.5, -.75], [.62, -.8], [1, 0]]) : r === '重' ? kf(x, [[0, 0], [.42, .95], [.54, -.35], [.6, -.25], [.68, -.33], [1, 0]]) : r === '連' ? kf(x, [[0, 0], [.15, .25], [.7, -2 * Math.PI], [1, -2 * Math.PI]]) : kf(x, [[0, 0], [.35, .06], [.5, 0], [1, 0]]), d = x < 1 && r === '刺' ? kf(x, [[0, 0], [.35, -1.3], [.47, 2.4], [.6, 2.3], [1, 0]]) : 0;
  rig.root.rotation.z = a; rig.root.position.copy(grip0).sub(grip0.clone().applyAxisAngle(new THREE.Vector3(0, 0, 1), a)); rig.root.position.x += d; }
const target = new THREE.Vector3(), eye = new THREE.Vector3();
function frame() {
  const portrait = W / H < .8, ang = portrait ? 1.13 : .16; tilt.rotation.z = ang;
  const p = v => v.applyAxisAngle(new THREE.Vector3(0, 0, 1), ang), tan = Math.tan(camera.fov * Math.PI / 360);
  if (view === 'side') {
    const c = Math.cos(ang), n = Math.sin(ang); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const [x, y] of hull(want)) { const u = x * c - y * n, v = x * n + y * c; x0 = Math.min(x0, u); x1 = Math.max(x1, u); y0 = Math.min(y0, v); y1 = Math.max(y1, v); }
    // free area between the header and the controls
    const top = (portrait ? 165 : 40) / H, bot = (portrait ? 244 : 239) / H, free = 1 - top - bot, d = 1.04 * Math.max((x1 - x0 + .8) / (2 * tan * W / H), (y1 - y0 + .5) / (2 * tan * free));
    target.set((x0 + x1) / 2, (y0 + y1) / 2 - (bot - top) * d * tan, 0); eye.set(target.x - d * .16, target.y + d * .1, d * .98);
  }
  if (view === 'hub') { p(target.set(.95, 0, 0)); const d = 1.75 / tan / Math.min(1, W / H); eye.set(target.x - d * .35, target.y + d * .22, d * .9); }
  if (view === 'tip') { p(target.set(tipAt().x - 1, tipAt().y - .15, 0)); const d = 1.7 / tan / Math.min(1, W / H); eye.set(target.x + d * .4, target.y + d * .2, d * .88); }
}
function tipAt() { rig.root.rotation.z = 0; rig.root.position.set(0, 0, 0); rig.pose(evaluate(want, 1)); const o = rig.root.getObjectByName('BladeA_Seg5'); tilt.updateMatrixWorld(true); const v = rig.root.worldToLocal(o.localToWorld(new THREE.Vector3(8.4, 1.8, 0))); show(); return v; }
let fly = 1; const move = () => { frame(); fly = 0; };
const BY = Object.fromEntries(FORMS.map(f => [f.id, f]));
$('forms').innerHTML = FORMS.map(f => `<button data-mode="${f.id}" aria-label="${f.name}" title="${f.name}"><canvas width="64" height="64"></canvas></button>`).join('');
for (const b of document.querySelectorAll('[data-mode]')) { const s = atob(OUTLINES[b.dataset.mode]), g = b.firstChild.getContext('2d'), d = g.createImageData(64, 64); for (let i = 0; i < 4096; i++) if (s.charCodeAt(i >> 3) >> (7 - (i & 7)) & 1) { d.data.fill(255, i * 4, i * 4 + 4); d.data[i * 4] = 214; d.data[i * 4 + 1] = 228; } g.putImageData(d, 0, 0); }
function ui() { const f = BY[want]; $('no').textContent = `${f.no} / ${FORMS.length}`; $('big').textContent = f.name; $('note').textContent = f.note; $('dname').textContent = `${f.name} — ${ROLE[f.role]}`; $('stats').innerHTML = stats(want).map(([a, b, c]) => `<div${c ? ' class="gain"' : ''}><dt>${a}</dt><dd>${b}</dd></div>`).join(''); for (const b of document.querySelectorAll('[data-mode]')) b.setAttribute('aria-pressed', b.dataset.mode === want); for (const b of document.querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', b.dataset.view === view); for (const b of document.querySelectorAll('[data-role]')) b.setAttribute('aria-pressed', b.dataset.role === f.role); $('scrub').disabled = want === 'uchigatana'; $('play').setAttribute('aria-pressed', playing); $('spin').setAttribute('aria-pressed', controls.autoRotate); $('gun').setAttribute('aria-pressed', gunWant === 1); }
const reveal = () => { const s = $('forms'), b = s.querySelector('[aria-pressed=true]'), x = b.offsetLeft - (s.clientWidth - b.offsetWidth) / 2; s.scrollTo({ left: x, behavior: calm || Math.abs(x - s.scrollLeft) > 2 * s.clientWidth ? 'auto' : 'smooth' }); };
const hop = k => { playing = false; go(MODES[(MODES.indexOf(want) + k + MODES.length) % MODES.length]); };
$('prev').onclick = () => hop(-1); $('next').onclick = () => hop(1);
addEventListener('keydown', e => { if (e.target.id !== 'scrub' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) hop(e.key === 'ArrowLeft' ? -1 : 1); });
function go(m, instant) { want = m; goal = m === 'uchigatana' ? 0 : 1; if (instant) { mode = m; t = goal; } ui(); reveal(); move(); }
document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => { playing = false; if (b.dataset.mode === want && ready) blow = 0; go(b.dataset.mode); });
document.querySelectorAll('[data-role]').forEach(b => b.onclick = () => { playing = false; go(FORMS.find(f => f.role === b.dataset.role && f.id !== 'uchigatana').id); });
document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => { view = b.dataset.view; ui(); move(); });
$('scrub').oninput = e => { playing = false; if (mode !== want) mode = want; t = goal = e.target.value / 1000; ui(); };
$('play').onclick = () => { playing = !playing; hold = 0; ui(); }; $('gun').onclick = () => { gunWant = 1 - gunWant; ui(); }; $('spin').onclick = () => { controls.autoRotate = !controls.autoRotate; ui(); };
controls.addEventListener('start', () => fly = 1);

function size() { W = innerWidth; H = innerHeight; const pr = Math.min(devicePixelRatio, 2); renderer.setPixelRatio(pr); renderer.setSize(W, H, false); composer.setPixelRatio(pr); composer.setSize(W, H); camera.aspect = W / H; camera.updateProjectionMatrix(); frame(); camera.position.copy(eye); controls.target.copy(target); }
addEventListener('resize', size);

let last = 0, ready = false;
function step(dt) {
  if (playing && t === goal && mode === want && (hold += dt) > 2) { hold = 0; go(want === 'uchigatana' ? MODES[1 + (step.k = ((step.k ?? -1) + 1) % (MODES.length - 1))] : 'uchigatana'); }
  if (mode !== want) { if (want === 'uchigatana' || t > 0) { t = Math.max(0, t - dt / (calm ? .01 : 1.7)); if (!t) mode = want; } else mode = want; }
  else if (t !== goal) t = goal > t ? Math.min(goal, t + dt / (calm ? .01 : 2.6)) : Math.max(goal, t - dt / 1.7);
  gun = calm ? gunWant : gunWant > gun ? Math.min(1, gun + dt / 1.6) : Math.max(0, gun - dt / 1.2);
  const was = ready; ready = t === 1 && mode === want && mode !== 'uchigatana'; if (ready && !was && !calm) blow = 0; if (!ready) blow = 1; blow = Math.min(1, blow + dt / 1.15); strike();
  flow = t === 1 || gun ? flow + dt * .45 : 0; show(); $('scrub').value = t * 1000;
  if (fly < 1) { fly = Math.min(1, fly + dt / 1.6); const k = 1 - Math.pow(1 - fly, 3); camera.position.lerp(eye, calm ? 1 : k * .16 + (fly === 1 ? 1 : 0)); controls.target.lerp(target, calm ? 1 : k * .16 + (fly === 1 ? 1 : 0)); }
  controls.update(dt); composer.render();
}
renderer.setAnimationLoop(ms => { if (window.__manual) return; const dt = Math.min(.05, (ms - last) / 1000); last = ms; step(dt); });
size(); ui(); $('load')?.remove();
window.katana = { evaluate, mech: () => FORMS.map(f => { const k = mech(f.id); return { id: f.id, name: f.name, role: f.role, ...k, gains: gains(k, f.role) }; }), forms: FORMS.map(({ id, role, name, note }) => ({ id, role, name, note })), rig, step, go, camera, controls, scene, THREE, setView: v => { view = v; ui(); frame(); camera.position.copy(eye); controls.target.copy(target); }, pose: (m, x, g = 0) => { gun = gunWant = g; want = mode = m; t = goal = x; ui(); frame(); camera.position.copy(eye); controls.target.copy(target); fly = 1; }, clips: () => clips(rig) };
if (window.__glb) import('three/addons/exporters/GLTFExporter.js').then(({ GLTFExporter }) => { window.exportGLB = async () => { const c = clips(rig); const M = rig.materials; M.glow.emissiveIntensity = 2.4; M.hot.emissiveIntensity = 3.4; return new Uint8Array(await new GLTFExporter().parseAsync(rig.root, { binary: true, animations: c })); }; });
