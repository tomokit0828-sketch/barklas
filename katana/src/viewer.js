import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { buildKatana, evaluate, clips, sent, TRANSFER, MODES, FORMS, pt, edgeN } from './model.js';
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

const rig = buildKatana(), tilt = new THREE.Group(); tilt.add(rig.root); const mech = mechanics(rig, pt, edgeN); scene.add(tilt);
// the core really lights the metal round it
const glowRig = new THREE.Group(), lamps = [[.45, 0, .62], [.45, 0, -.62], [1.1, -.55, .3], [3.2, -.1, .5], [3.2, -.1, -.5], [5.6, .1, .45]].map(([a, n, z]) => { const l = new THREE.PointLight(0x1f6dff, 1, 3.2, 1.8); l.position.copy(pt(a, n, z)); glowRig.add(l); return l; }); tilt.add(glowRig);
/* transfer: a laser line wipes the spine blade away, then draws it again where it is needed */
const scan = { uInv: { value: new THREE.Matrix4() }, uCut: { value: 99 } }, spine = rig.root.getObjectByName('BladeB'), own = {};
if (!window.__glb) spine.traverse(o => { if (!o.isMesh) return; o.material = own[o.material.name] ??= (() => { const src = o.material, m = src.clone(), was = src.onBeforeCompile; m.userData.src = src;
  m.onBeforeCompile = (sh, r) => { was.call(m, sh, r); Object.assign(sh.uniforms, scan); sh.vertexShader = 'uniform mat4 uInv; varying float vCut;\n' + sh.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\n  vCut = (uInv * modelMatrix * vec4(transformed, 1.)).x;');
    sh.fragmentShader = 'uniform float uCut; varying float vCut;\n' + sh.fragmentShader.replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n  if (vCut > uCut) discard;').replace('#include <opaque_fragment>', 'outgoingLight += vec3(.05, .5, 4.) * smoothstep(.16, 0., uCut - vCut);\n#include <opaque_fragment>'); };
  m.customProgramCacheKey = () => 'cut' + src.name; m.side = THREE.DoubleSide; return m; })(); });
const laser = new THREE.Group(); { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(.1, .9, 6), toneMapped: false }); for (const [w, h, d] of [[.012, 1.5, .012], [.012, .012, 1.1]]) laser.add(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m)); } if (!window.__glb) spine.add(laser);
function show() {
  const p = evaluate(mode, t, true), [a, b, c] = TRANSFER, on = sent(mode) && t > a && t < c, k = t < b ? 1 - (t - a) / (b - a) : (t - b) / (c - b), lo = t < b ? .9 : .9 - p.tang, hi = 7.9 + p.slide;
  rig.pose(p); scan.uCut.value = on ? lo + (hi - lo) * k : 99; laser.visible = on; if (on) laser.position.set(scan.uCut.value, pt(scan.uCut.value, .15).y, 0); else laser.position.set(3, 0, 0);
  spine.updateWorldMatrix(true, false); scan.uInv.value.copy(spine.matrixWorld).invert();
  for (const m of Object.values(own)) if (m.emissiveIntensity !== undefined) m.emissiveIntensity = m.userData.src.emissiveIntensity;
  lamps.forEach((l, i) => { l.intensity = (i < 3 ? .22 + .3 * p.aim : .08) + p.glow * (i < 3 ? .2 : .9); });
}
const controls = new OrbitControls(camera, $('view')); controls.enableDamping = true; controls.enablePan = true; controls.minDistance = 3; controls.maxDistance = 70; controls.autoRotateSpeed = 1.1;

const rt = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4 }), composer = new EffectComposer(renderer, rt);
const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), .42, .42, .5);
// Bloom only what is bluer than any reflection can be, so chrome never glows.
const hp = bloom.materialHighPassFilter; hp.fragmentShader = hp.fragmentShader.replace(/float v = [^;]+;/, 'float v = texel.b - 2.6 * max( texel.r, texel.g );');
composer.addPass(new RenderPass(scene, camera)); composer.addPass(bloom); composer.addPass(new OutputPass());

/* framing: silhouette of every finished form, measured from its parts */
// curved parts: use real vertices, thinned
const cloud = []; rig.root.traverse(o => { if (o.isMesh && o.parent !== laser) { const a = o.geometry.attributes.position; for (let i = 0; i < a.count; i += 37) cloud.push([o, new THREE.Vector3().fromBufferAttribute(a, i)]); } });
const hulls = {};
function hull(id) { return hulls[id] ??= (() => { rig.pose(evaluate(id, 1)); tilt.updateMatrixWorld(true); const inv = rig.root.matrixWorld.clone().invert(), v = new THREE.Vector3(); const out = cloud.map(([o, q]) => { v.copy(q).applyMatrix4(o.matrixWorld).applyMatrix4(inv); return [v.x, v.y]; }); show(); return out; })(); }
const ROLE = { 斬: '引き斬り', 刺: '刺突', 重: '打ち込み', 連: '二連' }, x2 = v => v.toFixed(2) + '倍';
function stats(id) { const k = mech(id); show(); return [['間合い', x2(k.reach), k.reach > 1.05], ['打ち込みの重さ', x2(k.me), k.me > 1.05], ...('斬連'.includes(BY[id].role) ? [['押し切る力', x2(k.force), k.force < .95]] : []), ['振りの慣性', x2(k.inertia), k.inertia < .9], ['当たる刃', String(k.edges), k.edges > 1]]; }
let mode = 'uchigatana', want = 'uchigatana', t = 0, goal = 0, view = 'side', W = 1, H = 1, playing = false, hold = 0;
const target = new THREE.Vector3(), eye = new THREE.Vector3();
function frame() {
  const portrait = W / H < .8, ang = portrait ? 1.13 : .16; tilt.rotation.z = ang;
  const p = v => v.applyAxisAngle(new THREE.Vector3(0, 0, 1), ang), tan = Math.tan(camera.fov * Math.PI / 360);
  if (view === 'side') {
    const c = Math.cos(ang), n = Math.sin(ang); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const [x, y] of hull(want)) { const u = x * c - y * n, v = x * n + y * c; x0 = Math.min(x0, u); x1 = Math.max(x1, u); y0 = Math.min(y0, v); y1 = Math.max(y1, v); }
    // free area between the header and the controls
    const top = (portrait ? 225 : 40) / H, bot = (portrait ? 190 : 185) / H, free = 1 - top - bot, d = 1.04 * Math.max((x1 - x0 + .8) / (2 * tan * W / H), (y1 - y0 + .5) / (2 * tan * free));
    target.set((x0 + x1) / 2, (y0 + y1) / 2 - (bot - top) * d * tan, 0); eye.set(target.x - d * .16, target.y + d * .1, d * .98);
  }
  if (view === 'hub') { p(target.set(.95, 0, 0)); const d = 1.75 / tan / Math.min(1, W / H); eye.set(target.x - d * .35, target.y + d * .22, d * .9); }
  if (view === 'tip') { p(target.set(tipAt().x - 1, tipAt().y - .15, 0)); const d = 1.7 / tan / Math.min(1, W / H); eye.set(target.x + d * .4, target.y + d * .2, d * .88); }
}
function tipAt() { rig.pose(evaluate(want, 1)); const o = rig.root.getObjectByName('BladeA_Seg5'); tilt.updateMatrixWorld(true); const v = rig.root.worldToLocal(o.localToWorld(new THREE.Vector3(8.4, 1.8, 0))); show(); return v; }
let fly = 1; const move = () => { frame(); fly = 0; };
const BY = Object.fromEntries(FORMS.map(f => [f.id, f]));
$('forms').innerHTML = FORMS.map(f => `<button data-mode="${f.id}">${f.name}</button>`).join('');
function ui() { const f = BY[want]; $('no').textContent = `${f.no} / ${FORMS.length}`; $('big').textContent = f.name; $('note').textContent = f.note; $('role').textContent = ROLE[f.role]; $('stats').innerHTML = stats(want).map(([a, b, c]) => `<div${c ? ' class="gain"' : ''}><dt>${a}</dt><dd>${b}</dd></div>`).join(''); for (const b of document.querySelectorAll('[data-mode]')) b.setAttribute('aria-pressed', b.dataset.mode === want); for (const b of document.querySelectorAll('[data-view]')) b.setAttribute('aria-pressed', b.dataset.view === view); $('scrub').disabled = want === 'uchigatana'; $('play').setAttribute('aria-pressed', playing); $('spin').setAttribute('aria-pressed', controls.autoRotate); }
const reveal = () => { const s = $('forms'), b = s.querySelector('[aria-pressed=true]'); s.scrollTo({ left: b.offsetLeft - (s.clientWidth - b.offsetWidth) / 2, behavior: calm ? 'auto' : 'smooth' }); };
const hop = k => { playing = false; go(MODES[(MODES.indexOf(want) + k + MODES.length) % MODES.length]); };
$('prev').onclick = () => hop(-1); $('next').onclick = () => hop(1);
addEventListener('keydown', e => { if (e.target.id !== 'scrub' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) hop(e.key === 'ArrowLeft' ? -1 : 1); });
function go(m, instant) { want = m; goal = m === 'uchigatana' ? 0 : 1; if (instant) { mode = m; t = goal; } ui(); reveal(); move(); }
document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => { playing = false; go(b.dataset.mode); });
document.querySelectorAll('[data-view]').forEach(b => b.onclick = () => { view = b.dataset.view; ui(); move(); });
$('scrub').oninput = e => { playing = false; if (mode !== want) mode = want; t = goal = e.target.value / 1000; ui(); };
$('play').onclick = () => { playing = !playing; hold = 0; ui(); }; $('spin').onclick = () => { controls.autoRotate = !controls.autoRotate; ui(); };
controls.addEventListener('start', () => fly = 1);

function size() { W = innerWidth; H = innerHeight; const pr = Math.min(devicePixelRatio, 2); renderer.setPixelRatio(pr); renderer.setSize(W, H, false); composer.setPixelRatio(pr); composer.setSize(W, H); camera.aspect = W / H; camera.updateProjectionMatrix(); frame(); camera.position.copy(eye); controls.target.copy(target); }
addEventListener('resize', size);

let last = 0;
function step(dt) {
  if (playing && t === goal && mode === want && (hold += dt) > 1.3) { hold = 0; go(want === 'uchigatana' ? MODES[1 + (step.k = ((step.k ?? -1) + 1) % (MODES.length - 1))] : 'uchigatana'); }
  if (mode !== want) { if (want === 'uchigatana' || t > 0) { t = Math.max(0, t - dt / (calm ? .01 : 1.7)); if (!t) mode = want; } else mode = want; }
  else if (t !== goal) t = goal > t ? Math.min(goal, t + dt / (calm ? .01 : 2.6)) : Math.max(goal, t - dt / 1.7);
  show(); $('scrub').value = t * 1000; { const ms = Math.round((want === 'uchigatana' ? t * 1.7 : (mode === want ? 1 - t : 1) * 2.6) * 1000); $('clock').textContent = `${String(ms / 1000 | 0).padStart(2, '0')}:${String(ms % 1000).padStart(3, '0')}`; }
  if (fly < 1) { fly = Math.min(1, fly + dt / 1.6); const k = 1 - Math.pow(1 - fly, 3); camera.position.lerp(eye, calm ? 1 : k * .16 + (fly === 1 ? 1 : 0)); controls.target.lerp(target, calm ? 1 : k * .16 + (fly === 1 ? 1 : 0)); }
  controls.update(dt); composer.render();
}
renderer.setAnimationLoop(ms => { if (window.__manual) return; const dt = Math.min(.05, (ms - last) / 1000); last = ms; step(dt); });
size(); ui(); $('load')?.remove();
window.katana = { mech: () => FORMS.map(f => { const k = mech(f.id); return { id: f.id, name: f.name, role: f.role, ...k, gains: gains(k, f.role) }; }), forms: FORMS.map(({ id, role, name, note }) => ({ id, role, name, note })), rig, step, go, camera, controls, scene, THREE, setView: v => { view = v; ui(); frame(); camera.position.copy(eye); controls.target.copy(target); }, pose: (m, x) => { want = mode = m; t = goal = x; ui(); frame(); camera.position.copy(eye); controls.target.copy(target); fly = 1; }, clips: () => clips(rig) };
if (window.__glb) import('three/addons/exporters/GLTFExporter.js').then(({ GLTFExporter }) => { window.exportGLB = async () => { const c = clips(rig); const M = rig.materials; M.glow.emissiveIntensity = 2.4; M.hot.emissiveIntensity = 3.4; return new Uint8Array(await new GLTFExporter().parseAsync(rig.root, { binary: true, animations: c })); }; });
