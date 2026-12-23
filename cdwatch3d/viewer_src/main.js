// CD腕時計の分解ビューア: cdwatch.glb のアニメーション (0 秒 = 組み立て, 4 秒 = 分解) をスライダーで動かす
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import glb from '/tmp/cdw_view.glb';      // prepare.mjs の出力。esbuild の binary ローダーで埋め込む
import cdURL from '../textures/cd.png'; import layout from '../layout.json';

async function main() {
const $ = (id) => document.getElementById(id), stage = $('stage'), renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.NoToneMapping; stage.prepend(renderer.domElement);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(); scene.background = new THREE.Color('#ffffff'); const camera = new THREE.PerspectiveCamera(20, 1, .02, 4);
const B = (x, y, z) => new THREE.Vector3(x, z, -y).multiplyScalar(.001);       // Blender (mm, Z が上) → three (m, Y が上)

// 映り込み: アニメの金属のような帯 (studio.py の BAND と同じ)
const BAND = [[0, 40, 38, 60], [.07, 120, 124, 184], [.12, 232, 242, 250], [.17, 214, 228, 242], [.20, 124, 128, 190], [.29, 84, 84, 124], [.36, 170, 174, 214], [.44, 226, 232, 246], [.485, 16, 15, 26], [.535, 14, 13, 24], [.56, 134, 140, 196], [.60, 206, 226, 240], [.63, 252, 254, 255], [.71, 250, 253, 255], [.745, 172, 178, 222], [.80, 196, 222, 236], [.84, 250, 253, 255], [.93, 252, 254, 255], [1, 196, 200, 232]];
const pm = new THREE.PMREMGenerator(renderer), env = (() => { const c = document.createElement('canvas'); c.width = 1024; c.height = 4; const g = c.getContext('2d'), l = g.createLinearGradient(0, 0, 1024, 0); BAND.forEach(([p, ...k]) => l.addColorStop(p, `rgb(${k})`)); g.fillStyle = l; g.fillRect(0, 0, 1024, 4);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; const s = new THREE.Scene();
  s.add(new THREE.Mesh(new THREE.SphereGeometry(5, 64, 48), new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { t: { value: t }, a: { value: B(-350, -350, 870) } }, vertexShader: 'varying vec3 p; void main(){ p = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 p; uniform vec3 a; uniform sampler2D t; void main(){ gl_FragColor = vec4(texture2D(t, vec2(dot(normalize(p), a) * .5 + .5, .5)).rgb, 1.); }' })));
  return pm.fromScene(s, 0, .1, 20).texture; })();
const soft = (() => { const s = new THREE.Scene(); s.background = new THREE.Color(.74, .75, .79); return pm.fromScene(s).texture; })(); scene.environment = soft;
const key = new THREE.DirectionalLight('#ffffff', 1.5); key.position.copy(B(-135, 150, 300)); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -.1, right: .1, top: .1, bottom: -.1, near: .1, far: .6 }); key.shadow.bias = -.0004; key.shadow.normalBias = .0002; scene.add(key);

const img = (u) => new Promise((ok, ng) => { const i = new Image(); i.onload = () => ok(i); i.onerror = ng; i.src = u; });
const cdT = new THREE.Texture(await img(cdURL)); cdT.colorSpace = THREE.SRGBColorSpace; cdT.flipY = false; cdT.anisotropy = 8; cdT.needsUpdate = true;
const gltf = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), ''), model = gltf.scene; scene.add(model);
const line = new THREE.LineBasicMaterial({ color: '#14131f' }), meshes = []; model.traverse((o) => { if (o.isMesh) meshes.push(o); });
for (const o of meshes) { const m = o.material, n = m.name; o.castShadow = n !== 'Protector_Glass'; o.receiveShadow = true;
  if (/^(Chrome|Gear_|Battery)/.test(n)) { m.envMap = env; if (n !== 'Chrome') m.envMapIntensity = .95; }
  if (n === 'CD_Rainbow') { m.map = cdT; m.color.set('#ffffff'); m.metalness = .1; }
  if (n === 'Protector_Glass') { o.material = new THREE.MeshPhysicalMaterial({ color: '#cfd8f0', transparent: true, opacity: .16, roughness: .02, envMap: env, depthWrite: false }); continue; }
  if (/Solder|Label|Mark/.test(o.name)) continue;
  o.add(new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 40), line)); }      // 黒い輪郭線

// 液晶: 分解中は絵と同じ無地、組み立てると曲の番号と経過時間
const lc = document.createElement('canvas'); lc.width = 728; lc.height = 408; const lg = lc.getContext('2d'), lt = new THREE.CanvasTexture(lc); lt.colorSpace = THREE.SRGBColorSpace; let shown = '';
const lcd = new THREE.Mesh(new THREE.PlaneGeometry(36.4, 20.4), new THREE.MeshBasicMaterial({ map: lt, transparent: true })); lcd.rotation.x = -Math.PI / 2; lcd.position.y = .34; model.getObjectByName('LCD').add(lcd);
function drawLCD(sec) { const s = `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(Math.floor(sec % 60)).padStart(2, '0')}`; if (s === shown) return; shown = s; lg.clearRect(0, 0, 728, 408); lg.fillStyle = '#1c3226'; lg.font = '600 44px ui-monospace, Menlo, monospace'; lg.fillText('CD  TRACK 01', 48, 82); lg.textAlign = 'right'; lg.fillText('PLAY', 680, 82); lg.textAlign = 'left'; lg.font = '700 190px ui-monospace, Menlo, monospace'; lg.fillText(s, 60, 268);
  lg.fillRect(48, 330, 632, 6); lg.fillRect(48 + 616 * (sec % 240) / 240, 316, 16, 34); lt.needsUpdate = true; }

const mixer = new THREE.AnimationMixer(model), act = mixer.clipAction(gltf.animations[0]); act.play(); act.paused = true; const t0 = 4;
let e = 1, goalE = 1; const setE = () => { act.time = e * t0; mixer.update(0); lcd.material.opacity = Math.max(0, 1 - e * 6); }; setE();
const moving = matchMedia('(prefers-reduced-motion: reduce)'); let spin = !moving.matches, clock = 0;
const label = () => { $('go').textContent = goalE > .5 ? '組み立てる' : '分解する'; };
$('go').onclick = () => { goalE = goalE > .5 ? 0 : 1; if (moving.matches) { e = goalE; setE(); $('t').value = e * 1000; } label(); };
$('t').oninput = (v) => { e = goalE = v.target.value / 1000; setE(); label(); };
$('spin').onclick = () => { spin = !spin; $('spin').setAttribute('aria-pressed', spin); }; $('spin').setAttribute('aria-pressed', spin);
const G = [['Gear_Gold_L', 1], ['Gear_Steel', -32 / 22], ['Gear_Gold_S', -32 / 9], ['Gear_Gold_M', 32 / 24]].map(([n, k]) => [model.getObjectByName(n), k]), disc = model.getObjectByName('CD_Disc');

// 部品名 (イラストの表記のまま)
let names = true; $('names').onclick = () => { names = !names; $('names').setAttribute('aria-pressed', names); };
const svg = $('tags').querySelector('svg'), TAG = [['LASER PICKUP', 'Pickup_Body', -70, -78], ['LCD PROTECTOR', 'Protector_Frame', -120, -10], ['BATTERY', 'Battery', 10, -104], ['LCD SCREEN', 'LCD_Panel', 60, -78], ['KEYPAD MEMBRANE', 'Keypad_Base', 70, -52]].map(([s, n, dx, dy]) => {
  const el = document.createElement('span'); el.textContent = s; $('tags').append(el); const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('stroke', '#14131f'); p.setAttribute('stroke-width', '1.5'); p.setAttribute('fill', 'none'); svg.append(p); const o = model.getObjectByName(n); o.geometry.computeBoundingBox(); return { el, p, o, c: o.geometry.boundingBox.getCenter(new THREE.Vector3()), dx, dy }; });
const v = new THREE.Vector3(); function tags() { const w = stage.clientWidth, h = stage.clientHeight, k = Math.min(1, w / 900); $('tags').style.opacity = names && e > .97 ? 1 : 0; if (!names || e < .9) return;
  for (const t of TAG) { v.copy(t.c); t.o.localToWorld(v); v.project(camera); const x = (v.x + 1) / 2 * w, y = (1 - v.y) / 2 * h, tw = t.el.offsetWidth, L = Math.max(4, Math.min(w - tw - 4, x + t.dx * k - (t.dx < 0 ? tw : 0))), Y = Math.max(20, Math.min(h - 6, y + t.dy * k)); t.el.style.left = L + 'px'; t.el.style.top = Y - 18 + 'px'; const ex = t.dx < 0 ? L + tw : L; t.p.setAttribute('d', `M${ex} ${Y - .5}L${x} ${y}m-3 0a3 3 0 1 0 6 0a3 3 0 1 0 -6 0`); } }

const C = layout.cam, RT = (i) => C.R[0][i] * C.t[0] + C.R[1][i] * C.t[1] + C.R[2][i] * C.t[2], eye = B(-RT(0), -RT(1), -RT(2)), fwd = B(-C.R[2][0] * 1000, -C.R[2][1] * 1000, -C.R[2][2] * 1000), mid = eye.clone().addScaledVector(fwd, .342);
const VIEWS = { illust: [mid, eye.clone().sub(mid), .185], front: [B(0, 0, -26), B(-95, -190, 175), .17], side: [B(-10, 0, -14), B(-300, -40, 90), .19], back: [B(0, 0, -26), B(150, 190, 110), .17] };      // 中心, 向き, 映す幅 (m)
const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.enablePan = false; controls.minDistance = .1; controls.maxDistance = 1.6; let name = 'illust', goal = null;
const target = () => { const [c, d, s] = VIEWS[name], a = camera.aspect, need = Math.max(s * (name === 'illust' ? .665 : .8), s / a); return { c, p: d.clone().setLength(need / 2 / Math.tan(camera.fov * Math.PI / 360)).add(c) }; };
controls.addEventListener('start', () => { goal = null; name = null; }); document.querySelectorAll('[data-view]').forEach((b) => { b.onclick = () => { name = b.dataset.view; goal = target(); }; });
const fit = () => { const w = stage.clientWidth, h = stage.clientHeight; renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); if (name) { const t = target(); goal = null; controls.target.copy(t.c); camera.position.copy(t.p); } };
new ResizeObserver(fit).observe(stage); fit(); $('load').remove(); document.body.dataset.ready = '1'; let last = performance.now();
renderer.setAnimationLoop((ms) => { const dt = Math.min(.1, (ms - last) / 1000); last = ms;
  if (e !== goalE) { const d = dt / 3.2; e = goalE > e ? Math.min(goalE, e + d) : Math.max(goalE, e - d); setE(); $('t').value = e * 1000; }
  if (spin) { clock += dt; for (const [o, k] of G) o.rotation.y = clock * .7 * k; if (e < .12) disc.rotation.y = -clock * 5; } drawLCD(clock);
  if (goal) { const k = 1 - Math.exp(-dt * 5), a = camera.position.clone().sub(controls.target), b = goal.p.clone().sub(goal.c), l = a.length() + (b.length() - a.length()) * k; controls.target.lerp(goal.c, k); a.normalize().lerp(b.normalize(), k); if (a.length() < .05) a.x += .1; camera.position.copy(controls.target).add(a.setLength(l)); if (camera.position.distanceTo(goal.p) < .0005) goal = null; }
  controls.update(); renderer.render(scene, camera); tags(); });
window.__cd = { model, camera, controls, get e() { return e; }, get settled() { return !goal && e === goalE; }, gear: () => G[0][0].rotation.y, pos: (n) => model.getObjectByName(n).position.toArray() };
}
main().catch((e) => { const m = document.getElementById('msg'); if (m) m.textContent = '3D表示を開始できませんでした。別のブラウザ (Safari / Chrome) で開いてみてください。(' + (e?.message || e) + ')'; console.error(e); });
