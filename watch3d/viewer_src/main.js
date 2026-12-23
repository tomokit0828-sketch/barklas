// 腕時計ビューア: watch.glb を表示し、針を時刻に連動させる
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import glb from '/tmp/watch_view.glb';      // prepare.mjs の出力。esbuild の binary ローダーで埋め込む
import dialURL from './dial.jpg';           // data: URI (img 経由で読むので、fetch を禁じる表示環境でも動く)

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
  [[0, 188], [.28, 90], [.42, 134], [.52, 64], [.64, 50], [.78, 92], [.9, 148], [1, 205]].forEach(([p, v]) => l.addColorStop(p, `rgb(${v},${v},${Math.min(255, v * 1.05)})`));
  g.fillStyle = l; g.fillRect(0, 0, 4, 256); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Mesh(new THREE.SphereGeometry(20, 48, 48), new THREE.MeshBasicMaterial({ map: t, side: THREE.BackSide })); s.rotation.x = Math.PI / 2; env.add(s); }
const panel = (x, y, z, w, h, i, ty = 0) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w * k, h * k), new THREE.MeshBasicMaterial({ color: new THREE.Color(i, i, i * 1.02), side: THREE.DoubleSide }));
  m.position.set(x * k, y * k, z * k); m.up.set(0, 0, 1); m.lookAt(0, ty * k, 0); env.add(m); };
panel(-130, 95, 95, 90, 120, 5); panel(-85, 178, 60, 130, 70, 4); panel(0, -175, -68, 230, 85, 1.5); panel(170, 90, 20, 20, 110, 1.6);
const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(env, 0, .1, 100).texture; scene.environmentIntensity = 1.3;
// 風防専用の映り込み
{ env.children.slice(1).forEach((c) => env.remove(c)); panel(-150, 108, 168, 42, 11, 12); panel(197, 6, 148, 85, 13, 12); }
const glassEnv = pm.fromScene(env, 0, .1, 100).texture;

const key = new THREE.DirectionalLight('#ffffff', 1.25); key.position.set(-.045, .07, .19); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
Object.assign(key.shadow.camera, { left: -.02, right: .02, top: .02, bottom: -.02, near: .1, far: .3 }); key.shadow.bias = -.0002; key.shadow.radius = 4; scene.add(key);

const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.enablePan = false; controls.minDistance = .09; controls.maxDistance = .45;
const VIEWS = { front: [-.02, -.01, .25], left: [-.135, -.02, .19], right: [.15, -.03, .16], back: [.14, .15, -.13] };
let goal = null;
const view = (n) => { const p = new THREE.Vector3(...VIEWS[n]); goal = p; };
controls.addEventListener('start', () => { goal = null; });

const DIAL_ROT = 7.77 * Math.PI / 180; let hour, minute;
function setHands(h) { hour.rotation.set(0, -(DIAL_ROT + h / 12 * 2 * Math.PI), 0); minute.rotation.set(0, -(DIAL_ROT + h * 2 * Math.PI), 0); }
const now = () => { const d = new Date(); return d.getHours() + d.getMinutes() / 60 + (d.getSeconds() + d.getMilliseconds() / 1000) / 3600; };
let mode = 'now', t = now(), shown = null;
function setMode(m) { mode = m; $('now').setAttribute('aria-pressed', m === 'now'); $('fast').setAttribute('aria-pressed', m === 'fast'); }
$('now').onclick = () => setMode('now'); $('fast').onclick = () => setMode(mode === 'fast' ? 'hold' : 'fast');
$('time').oninput = (e) => { setMode('hold'); t = e.target.value / 60; };
document.querySelectorAll('[data-view]').forEach((b) => { b.onclick = () => view(b.dataset.view); });

const dialTex = await new Promise((ok, ng) => new THREE.TextureLoader().load(dialURL, ok, undefined, ng)); dialTex.colorSpace = THREE.SRGBColorSpace; dialTex.flipY = false;
const gltf = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), '');
const model = gltf.scene; model.rotation.x = Math.PI / 2; model.position.z = .012; scene.add(model);
hour = model.getObjectByName('Hand_Hour'); minute = model.getObjectByName('Hand_Minute');
model.traverse((o) => { if (!o.isMesh) return; const m = o.material, n = m.name;
  if (n === 'Crystal') { o.material = new THREE.MeshPhysicalMaterial({ color: 0, roughness: 0, metalness: 0, envMap: glassEnv, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }); return; }
  o.castShadow = /^(Hand_|Mode_)/.test(o.name); o.receiveShadow = n === 'Dial';
  if (n === 'Dial') { m.map = dialTex; m.color.set('#ffffff'); m.map.anisotropy = renderer.capabilities.getMaxAnisotropy(); m.emissive = new THREE.Color('#ffffff'); m.emissiveMap = m.map; m.emissiveIntensity = .1; m.envMap = scene.environment; m.envMapIntensity = .75; m.roughness = 1; }
  if (n === 'Hand_Orange') { m.emissive = m.color.clone(); m.emissiveIntensity = .12; } });
camera.position.set(...VIEWS.front); view('front'); camera.position.copy(goal); goal = null; $('load').remove(); document.body.dataset.ready = '1';

const fit = () => { const w = stage.clientWidth, h = stage.clientHeight; renderer.setSize(w, h); camera.aspect = w / h; camera.fov = 2 * Math.atan(Math.max(.088, .078 / camera.aspect) / 2 / .25) * 180 / Math.PI; camera.updateProjectionMatrix(); };
new ResizeObserver(fit).observe(stage); fit();
let last = performance.now();
renderer.setAnimationLoop((ms) => { const dt = Math.min(.1, (ms - last) / 1000); last = ms;
  if (mode === 'now') t = now(); else if (mode === 'fast') t = (t + dt * .4) % 24;   // 30秒で12時間
  setHands(t); const mm = Math.floor(t * 60 + 1e-6) % 1440;
  if (mm !== shown) { shown = mm; const s = `${String(Math.floor(mm / 60)).padStart(2, '0')}:${String(mm % 60).padStart(2, '0')}`; $('clock').textContent = s; $('time').value = mm; $('time').setAttribute('aria-valuetext', s); }
  if (goal) { const r = camera.position.length(), g = goal.length(); camera.position.lerp(goal, 1 - Math.exp(-dt * 5)).setLength(r + (g - r) * (1 - Math.exp(-dt * 5))); if (camera.position.distanceTo(goal) < .001) goal = null; }
  controls.update(); renderer.render(scene, camera); });
window.__watch = { get t() { return t; }, set t(v) { setMode('hold'); t = v; }, hour, minute, view };
}
main().catch((e) => { const m = document.getElementById('msg'); if (m) m.textContent = '3D表示を開始できませんでした。別のブラウザ (Safari / Chrome) で開いてみてください。(' + (e?.message || e) + ')'; console.error(e); });
