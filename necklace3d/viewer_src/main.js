// ネックレスのビューア: necklace.glb を表示し、画面の縞を canvas に描いてゆっくり動かす
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import glb from '/tmp/neck_view.glb';      // prepare.mjs の出力。esbuild の binary ローダーで埋め込む

async function main() {
const $ = (id) => document.getElementById(id), stage = $('stage');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.NoToneMapping; stage.append(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color('#ffffff'); const camera = new THREE.PerspectiveCamera(24, 1, .01, 4);

// 映り込み用スタジオ (studio.py の照明と同じ向き。単位は 1/50 mm)
const env = new THREE.Scene(), k = 1 / 50, pm = new THREE.PMREMGenerator(renderer);
env.add(new THREE.Mesh(new THREE.SphereGeometry(20, 32, 32), new THREE.MeshBasicMaterial({ color: new THREE.Color(.34, .35, .37), side: THREE.BackSide })));
const panel = (x, y, z, w, h, i) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w * k, h * k), new THREE.MeshBasicMaterial({ color: new THREE.Color(i, i, i * 1.01), side: THREE.DoubleSide })); m.position.set(x * k, y * k, z * k); m.up.set(0, 0, 1); m.lookAt(0, 0, 0); env.add(m); };
panel(-170, 40, 290, 170, 170, 3.6); panel(240, 60, 130, 70, 200, 2.2); panel(0, -230, 90, 220, 50, 1.8);
scene.environment = pm.fromScene(env, 0, .1, 100).texture;
{ env.children.slice(1).forEach((c) => env.remove(c)); env.children[0].material.color.set('#16181b'); panel(-190, 150, 150, 30, 160, 1.5); panel(190, 60, 170, 14, 120, .8); }      // ガラス専用: 細い映り込みだけ
const glassEnv = pm.fromScene(env, 0, .1, 100).texture;
const key = new THREE.DirectionalLight('#ffffff', .9); key.position.set(-.17, .1, .29); scene.add(key);

// ── 画面の柄 (u: 左→右, v: 上→下)。色と位置は写真から。t = 0 が写真の状態
const W = 96, H = 64, cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d'), im = g.createImageData(W, H);
const BANDS = [[.075, .088, [[168, 124, 226], [126, 88, 236], [90, 90, 228]]], [.415, .092, [[168, 224, 184], [134, 228, 182], [82, 220, 172]]], [.752, .084, [[180, 142, 236], [150, 118, 232], [114, 96, 234]]]];
function draw(t) {
  const c = BANDS.map(([x, w], i) => [x + .07 * Math.sin(t * .5 + i * 2.1) - .07 * Math.sin(i * 2.1), w * (1 + .35 * Math.sin(t * .37 + i * 1.7) - .35 * Math.sin(i * 1.7))]), dv = .3 * Math.sin(t * .45);
  for (let y = 0; y < H; y++) { const v = Math.max(0, Math.min(1, (y + .5) / H + dv)), a = v < .52 ? 0 : 1, f = a ? (v - .52) / .48 : v / .52;
    for (let x = 0; x < W; x++) { const u = (x + .5) / W, s = Math.cos(u * 2 * Math.PI * 3 - .6), q = [200 + 6 * s, 213 - 3 * s, 224 + 4 * s];
      BANDS.forEach((b, i) => { const m = Math.exp(-Math.pow(Math.abs(u - c[i][0]) / c[i][1], 3.2)); for (let j = 0; j < 3; j++) q[j] += (b[2][a][j] * (1 - f) + b[2][a + 1][j] * f - q[j]) * m; });
      const o = (y * W + x) * 4; im.data[o] = q[0]; im.data[o + 1] = q[1]; im.data[o + 2] = q[2]; im.data[o + 3] = 255; } }
  g.putImageData(im, 0, 0); tex.needsUpdate = true; }
// 好きな画像を映す (端末の中だけで処理し、どこにも送らない)。中央を切り抜いて画面いっぱいに
let photo = false; function show(img) { photo = true; const w = 768, h = 731, s = Math.max(w / img.naturalWidth, h / img.naturalHeight); cv.width = w; cv.height = h;
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.drawImage(img, (w - img.naturalWidth * s) / 2, (h - img.naturalHeight * s) / 2, img.naturalWidth * s, img.naturalHeight * s); tex.dispose(); tex.needsUpdate = true; $('move').textContent = '縞に戻す'; $('move').setAttribute('aria-pressed', false); }
const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false; draw(0);

const gltf = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), '');
const model = gltf.scene; model.rotation.x = Math.PI / 2; scene.add(model);
model.traverse((o) => { if (!o.isMesh) return; const m = o.material;
  if (m.name === 'Crystal') o.material = new THREE.MeshPhysicalMaterial({ color: 0, roughness: 0, metalness: 0, envMap: glassEnv, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
  if (m.name === 'Bezel_Gloss') { m.color.set('#1b222a'); m.roughness = .16; m.envMapIntensity = 1.5; }
  if (m.name === 'Screen') o.material = new THREE.MeshBasicMaterial({ map: tex }); });

const mid = new THREE.Vector3(0, .0735, -.006), pend = new THREE.Vector3(0, .001, -.004);
const VIEWS = { front: [mid, [0, -.08, .52], 0], close: [pend, [-.03, -.05, .15], 1], side: [mid, [.4, -.03, .32], 0], back: [mid, [-.2, .05, -.48], 0] };      // 中心, そこからの向き, 1 = 寄り
const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.enablePan = false; controls.minDistance = .06; controls.maxDistance = 1.6;
let goal = null, name = 'front'; const len = (close) => close ? .15 * Math.max(1, .95 / camera.aspect) : .21 / 2 / Math.tan(camera.fov * Math.PI / 360) * Math.max(1.13, .88 / camera.aspect);
const target = () => { const [c, d, z] = VIEWS[name]; return { c, p: new THREE.Vector3(...d).setLength(len(z)).add(c) }; };
const view = (n) => { name = n; goal = target(); }; controls.addEventListener('start', () => { goal = null; name = null; });
document.querySelectorAll('[data-view]').forEach((b) => { b.onclick = () => view(b.dataset.view); });
let moving = !matchMedia('(prefers-reduced-motion: reduce)').matches, clock = 0; const press = () => $('move').setAttribute('aria-pressed', moving); press(); $('move').onclick = () => { if (photo) { photo = false; cv.width = W; cv.height = H; tex.dispose(); draw(clock); $('move').textContent = '画面の柄を動かす'; press(); return; } moving = !moving; press(); };
const fit = () => { const w = stage.clientWidth, h = stage.clientHeight; renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); if (name) { const t = target(); goal = null; controls.target.copy(t.c); camera.position.copy(t.p); } };
$('pick').onclick = () => $('file').click(); $('file').onchange = (e) => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; $('err').textContent = '';
  const bad = () => { $('err').textContent = 'この画像は開けませんでした。JPEG か PNG を選んでください。'; }, rd = new FileReader(); rd.onerror = bad; rd.onload = () => { const i = new Image(); i.onerror = bad; i.onload = () => { show(i); view('close'); }; i.src = rd.result; }; rd.readAsDataURL(f); };
new ResizeObserver(fit).observe(stage); fit(); $('load').remove(); document.body.dataset.ready = '1';
let last = performance.now();
renderer.setAnimationLoop((ms) => { const dt = Math.min(.1, (ms - last) / 1000); last = ms; if (moving && !photo) { clock += dt; draw(clock); }
  if (goal) { const e = 1 - Math.exp(-dt * 5), a = camera.position.clone().sub(controls.target), b = goal.p.clone().sub(goal.c), l = a.length() + (b.length() - a.length()) * e;
    controls.target.lerp(goal.c, e); a.normalize().lerp(b.clone().normalize(), e); if (a.length() < .05) a.x += .1; camera.position.copy(controls.target).add(a.setLength(l)); if (camera.position.distanceTo(goal.p) < .0005) goal = null; }
  controls.update(); renderer.render(scene, camera); });
window.__neck = { controls, get photo() { return photo; }, sample: (x, y) => Array.from(g.getImageData(x * cv.width | 0, y * cv.height | 0, 1, 1).data), model, camera, view, get clock() { return clock; }, get settled() { return !goal; }, pixels: () => Array.from(im.data.slice(0, 400)) };
}
main().catch((e) => { const m = document.getElementById('msg'); if (m) m.textContent = '3D表示を開始できませんでした。別のブラウザ (Safari / Chrome) で開いてみてください。(' + (e?.message || e) + ')'; console.error(e); });
