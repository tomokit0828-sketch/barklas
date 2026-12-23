// CD腕時計の分解ビューア: cdwatch.glb のアニメーション (0 秒 = 組み立て, 4 秒 = 分解) をスライダーで動かす
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js'; import { RenderPass } from 'three/addons/postprocessing/RenderPass.js'; import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js'; import { OutputPass } from 'three/addons/postprocessing/OutputPass.js'; import { Pass, FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import glb from '/tmp/cdw_view.glb';      // prepare.mjs の出力。esbuild の binary ローダーで埋め込む
import cdURL from '../textures/cd.png'; import envURL from '../textures/env.png'; import hURL from '../textures/height.png'; import pcbURL from '/tmp/cdw_tex/pcb.webp'; import lcdURL from '/tmp/cdw_tex/lcd.webp';
import poN from '/tmp/cdw_tex/polish_n.webp'; import poR from '/tmp/cdw_tex/polish_r.webp'; import brN from '/tmp/cdw_tex/brushed_n.webp'; import brR from '/tmp/cdw_tex/brushed_r.webp'; import tuN from '/tmp/cdw_tex/turned_n.webp'; import tuR from '/tmp/cdw_tex/turned_r.webp'; import grN from '/tmp/cdw_tex/grain_n.webp'; import grR from '/tmp/cdw_tex/grain_r.webp'; import layout from '../layout.json';

async function main() {
const $ = (id) => document.getElementById(id), stage = $('stage'), renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.toneMapping = THREE.NoToneMapping; stage.prepend(renderer.domElement);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(); scene.background = new THREE.Color('#07080c'); const camera = new THREE.PerspectiveCamera(20, 1, .02, 4);
const B = (x, y, z) => new THREE.Vector3(x, z, -y).multiplyScalar(.001);       // Blender (mm, Z が上) → three (m, Y が上)

const img = (u) => new Promise((ok, ng) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ng(new Error('image')); i.src = u; });
const tex = async (u, color, repeat) => { const x = new THREE.Texture(await img(u)); if (color) x.colorSpace = THREE.SRGBColorSpace; x.flipY = false; if (repeat) x.wrapS = x.wrapT = THREE.RepeatWrapping; x.anisotropy = 8; x.needsUpdate = true; return x; };

// 映り込み: textures.py の studio_env (明るさ = 画素の3乗 x 16)。Blender と同じ照明
const pm = new THREE.PMREMGenerator(renderer), envT = await tex(envURL); envT.wrapS = THREE.RepeatWrapping; envT.generateMipmaps = false; envT.minFilter = THREE.LinearFilter;
const env = (() => { const s = new THREE.Scene(); s.add(new THREE.Mesh(new THREE.SphereGeometry(5, 64, 48), new THREE.ShaderMaterial({ side: THREE.BackSide, uniforms: { t: { value: envT } }, vertexShader: 'varying vec3 p; void main(){ p = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }', fragmentShader: 'varying vec3 p; uniform sampler2D t; void main(){ vec3 d = normalize(p); vec3 c = texture2D(t, vec2(atan(-d.z, d.x) / 6.2831853 + .5, acos(clamp(d.y, -1., 1.)) / 3.14159265)).rgb; gl_FragColor = vec4(c * c * c * 16., 1.); }' })));
  return pm.fromScene(s, 0, .1, 20, { size: 512 }).texture; })();
const soft = (() => { const s = new THREE.Scene(); s.background = new THREE.Color(.13, .145, .19); return pm.fromScene(s).texture; })(); scene.environment = soft;
const key = new THREE.DirectionalLight('#ffffff', 1.9); key.position.copy(B(-135, 150, 300)); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -.1, right: .1, top: .1, bottom: -.1, near: .1, far: .6 }); key.shadow.bias = -.0004; key.shadow.normalBias = .0002; scene.add(key);

const [cdT, hT, pcbT, lcdT, ...sf] = await Promise.all([tex(cdURL, 1), tex(hURL), tex(pcbURL, 1), tex(lcdURL, 1), ...[poN, poR, brN, brR, tuN, tuR, grN, grR].map((u) => tex(u, 0, 1))]);
const SURF = { polish: [sf[0], sf[1]], brushed: [sf[2], sf[3]], turned: [sf[4], sf[5]], grain: [sf[6], sf[7]] }, KIND = { Chrome: ['polish', .16], Panel_BlueGrey: ['brushed', .4], Deck_Grey: ['brushed', .5], Bracket: ['brushed', .4], LCD_Frame: ['brushed', .4], Platter_Grey: ['turned', .5], Gear_Brass: ['turned', .55], Gear_Steel: ['turned', .55], Battery: ['turned', .4], Dark_Plastic: ['grain', .5], Black: ['grain', .45], Keypad_Base: ['grain', .6], Key: ['grain', .35], Inner_Wall: ['grain', .5] };
// 円板の光の筋: 接線方向を画像にする
const ring = (() => { const n = 128, d = new Uint8Array(n * n * 4); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const a = x - n / 2 + .5, b = y - n / 2 + .5, l = Math.hypot(a, b), i = (y * n + x) * 4; d[i] = 127.5 - 127.5 * b / l; d[i + 1] = 127.5 + 127.5 * a / l; d[i + 2] = d[i + 3] = 255; } const t = new THREE.DataTexture(d, n, n); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t; })();
// 内部の奥まった所の影 (高さの地図から) と、見る向きで回る CD の虹
const U = { eT: { value: envT }, hT: { value: hT }, sp: { value: 0 }, cdC: { value: new THREE.Vector3() } };
const shade = (m, cd) => { m.onBeforeCompile = (s) => { Object.assign(s.uniforms, U); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <project_vertex>', '#include <project_vertex>\nvW = (modelMatrix * vec4(transformed, 1.)).xyz * 1000.;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vW; uniform sampler2D hT; uniform float sp; uniform vec3 cdC; uniform sampler2D eT;').replace('#include <aomap_fragment>', `#include <aomap_fragment>
      { vec2 q = vec2((vW.x + 22.) / 44., (vW.z + 27.) / 54.); vec2 e = smoothstep(vec2(-.01), vec2(.01), q) * smoothstep(vec2(-.01), vec2(.01), 1. - q); float in_ = e.x * e.y * step(vW.y, -.6) * smoothstep(-13.4, -12.8, vW.y);
        vec3 h = max(texture2D(hT, q).rgb * 12. - 12. - vW.y, 0.); float ao = 1. / (1. + .30 * h.r + .16 * h.g + .10 * h.b); ao = mix(1., ao, in_); reflectedLight.indirectDiffuse *= ao; reflectedLight.indirectSpecular *= ao; }`);
    if (cd) s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `{ vec3 V = normalize(cameraPosition * 1000. - vW); float a = sp + (V.x + .414) * 2.6; vec2 q = vMapUv - .5; float r = length(q) * 2.; if (r > .34) q = mat2(cos(a), -sin(a), sin(a), cos(a)) * q; vec3 rb = texture2D(map, q + .5).rgb; diffuseColor.rgb = mix(vec3(.93, .95, .98), rb, r > .34 ? .62 : .8);
      vec2 g = normalize(vW.xz - cdC.xz); vec2 h = normalize(V.xz + vec2(.35, -.6)); float fan = pow(abs(dot(g, h)), 14.) + .55 * pow(abs(dot(g, vec2(-h.y, h.x))), 30.); if (r > .34) cdGlow = rb * rb * (.10 + 1.0 * fan); }`).replace('#include <emissivemap_fragment>', `{ vec3 R = reflect(normalize(vW - cameraPosition * 1000.), inverseTransformDirection(normal, viewMatrix)); vec3 e = texture2D(eT, vec2(atan(-R.z, R.x) / 6.2831853 + .5, acos(clamp(R.y, -1., 1.)) / 3.14159265)).rgb; e = min(e * e * e * 16., 5.); totalEmissiveRadiance += cdGlow + e * mix(vec3(.93, .95, .98), diffuseColor.rgb, .6) * .62; }`).replace('void main() {', 'vec3 cdGlow = vec3(0.); void main() {'); }; m.customProgramCacheKey = () => (cd ? 'cd' : 'in'); };
const gltf = await new GLTFLoader().parseAsync(glb.buffer.slice(glb.byteOffset, glb.byteOffset + glb.byteLength), ''), model = gltf.scene; scene.add(model);
const line = new THREE.LineBasicMaterial({ color: '#14131f' }), meshes = [], lines = [], done = new Map(); model.traverse((o) => { if (o.isMesh) meshes.push(o); });
for (const o of meshes) { const n = o.material.name; o.castShadow = n !== 'Protector_Glass'; o.receiveShadow = true;
  if (!done.has(n)) { const m = new THREE.MeshPhysicalMaterial(); THREE.MeshStandardMaterial.prototype.copy.call(m, o.material); m.defines = { STANDARD: '', PHYSICAL: '' }; if (o.material.isMeshPhysicalMaterial) { m.clearcoat = o.material.clearcoat; m.clearcoatRoughness = o.material.clearcoatRoughness; } done.set(n, m);
    const [k, s] = KIND[n] || []; if (k) { [m.normalMap, m.roughnessMap] = SURF[k]; m.normalScale = new THREE.Vector2(s, -s); m.roughness = 1; }
    if (m.metalness > .3 || m.clearcoat) m.envMap = env;
    if (k === 'turned') { m.anisotropy = .75; m.anisotropyMap = ring; }
    if (n === 'PCB_Green') { m.map = pcbT; m.color.set('#fff'); } if (n === 'LCD_Green') { m.map = lcdT; m.color.set('#fff'); }
    if (n === 'CD_Rainbow') { m.map = cdT; m.color.set('#fff'); m.metalness = 1; m.roughness = .02; m.clearcoat = 0; m.envMapIntensity = 0; }
    if (n === 'Protector_Glass') done.set(n, new THREE.MeshPhysicalMaterial({ color: '#cfd8f0', transparent: true, opacity: .10, roughness: .02, envMap: env, envMapIntensity: 1.6, depthWrite: false })); else shade(m, n === 'CD_Rainbow'); }
  o.material = done.get(n); if (n === 'Protector_Glass' || /Solder|Label|Mark/.test(o.name)) continue;
  lines.push(o); }      // 輪郭線は「アニメ線」を押したときに作る
let ink = false; $('ink').onclick = () => { ink = !ink; lines.forEach((o) => { if (!o.userData.ink) { o.userData.ink = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 40), line); o.add(o.userData.ink); } o.userData.ink.visible = ink; }); $('ink').setAttribute('aria-pressed', ink); };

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
  const el = document.createElement('span'); el.textContent = s; $('tags').append(el); const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('stroke', '#dfe6f4'); p.setAttribute('stroke-width', '1.5'); p.setAttribute('fill', 'none'); svg.append(p); const o = model.getObjectByName(n); o.geometry.computeBoundingBox(); return { el, p, o, c: o.geometry.boundingBox.getCenter(new THREE.Vector3()), dx, dy }; });
const v = new THREE.Vector3(); function tags() { const w = stage.clientWidth, h = stage.clientHeight, k = Math.min(1, w / 900); $('tags').style.opacity = names && e > .97 ? 1 : 0; if (!names || e < .9) return;
  for (const t of TAG) { v.copy(t.c); t.o.localToWorld(v); v.project(camera); const x = (v.x + 1) / 2 * w, y = (1 - v.y) / 2 * h, tw = t.el.offsetWidth, L = Math.max(4, Math.min(w - tw - 4, x + t.dx * k - (t.dx < 0 ? tw : 0))), Y = Math.max(20, Math.min(h - 6, y + t.dy * k)); t.el.style.left = L + 'px'; t.el.style.top = Y - 18 + 'px'; const ex = t.dx < 0 ? L + tw : L; t.p.setAttribute('d', `M${ex} ${Y - .5}L${x} ${y}m-3 0a3 3 0 1 0 6 0a3 3 0 1 0 -6 0`); } }

const C = layout.cam, RT = (i) => C.R[0][i] * C.t[0] + C.R[1][i] * C.t[1] + C.R[2][i] * C.t[2], eye = B(-RT(0), -RT(1), -RT(2)), fwd = B(-C.R[2][0] * 1000, -C.R[2][1] * 1000, -C.R[2][2] * 1000), mid = eye.clone().addScaledVector(fwd, .342);
const VIEWS = { illust: [mid, eye.clone().sub(mid), .185], front: [B(0, 0, -26), B(-95, -190, 175), .17], side: [B(-10, 0, -14), B(-300, -40, 90), .19], back: [B(0, 0, -26), B(150, 190, 110), .17] };      // 中心, 向き, 映す幅 (m)
// 光のにじみと、いちばん強い光だけに出る十字の光条
const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }), composer = new EffectComposer(renderer, rt); composer.addPass(new RenderPass(scene, camera));
class Star extends Pass { constructor() { super(); this.needsSwap = false; this.t = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }); const vs = 'varying vec2 u; void main(){ u = uv; gl_Position = vec4(position.xy, 0., 1.); }';
    this.a = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { t: { value: null }, r: { value: new THREE.Vector2() } }, vertexShader: vs, fragmentShader: `varying vec2 u; uniform sampler2D t; uniform vec2 r; vec3 h(vec2 p){ vec3 c = min(texture2D(t, p).rgb, 12.); return c * smoothstep(4.2, 7., max(c.r, max(c.g, c.b))); }
      void main(){ vec3 s = vec3(0.); for (int i = -9; i <= 9; i++) { float f = float(i), w = exp(-abs(f) * .34); s += w * (h(u + f * r * vec2(.88, .48)) + h(u + f * r * vec2(-.48, .88))); } gl_FragColor = vec4(s * .007, 1.); }` }));
    this.b = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { t: { value: this.t.texture } }, vertexShader: vs, fragmentShader: 'varying vec2 u; uniform sampler2D t; void main(){ gl_FragColor = vec4(texture2D(t, u).rgb, 1.); }', blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false, transparent: true })); }
  setSize(w, h) { this.t.setSize(Math.ceil(w / 3), Math.ceil(h / 3)); const k = 2.4 / 700; this.a.material.uniforms.r.value.set(k * Math.min(1, h / w), k * Math.min(1, w / h)); }
  render(g, _, read) { this.a.material.uniforms.t.value = read.texture; g.setRenderTarget(this.t); this.a.render(g); const ac = g.autoClear; g.autoClear = false; g.setRenderTarget(read); this.b.render(g); g.autoClear = ac; } }
const star = new Star(), bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .035, .45, 2.2); composer.addPass(star); composer.addPass(bloom); composer.addPass(new OutputPass()); let glare = true;
$('glare').onclick = () => { glare = !glare; star.enabled = bloom.enabled = glare; $('glare').setAttribute('aria-pressed', glare); };

const controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.enablePan = false; controls.minDistance = .1; controls.maxDistance = 1.6; let name = 'illust', goal = null;
const target = () => { const [c, d, s] = VIEWS[name], a = camera.aspect, need = Math.max(s * (name === 'illust' ? .665 : .8), s / a); return { c, p: d.clone().setLength(need / 2 / Math.tan(camera.fov * Math.PI / 360)).add(c) }; };
controls.addEventListener('start', () => { goal = null; name = null; }); document.querySelectorAll('[data-view]').forEach((b) => { b.onclick = () => { name = b.dataset.view; goal = target(); }; });
const fit = () => { const w = stage.clientWidth, h = stage.clientHeight; renderer.setSize(w, h); composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); if (name) { const t = target(); goal = null; controls.target.copy(t.c); camera.position.copy(t.p); } };
new ResizeObserver(fit).observe(stage); fit(); $('load').remove(); document.body.dataset.ready = '1'; let last = performance.now();
renderer.setAnimationLoop((ms) => { const dt = Math.min(.1, (ms - last) / 1000); last = ms;
  if (e !== goalE) { const d = dt / 3.2; e = goalE > e ? Math.min(goalE, e + d) : Math.max(goalE, e - d); setE(); $('t').value = e * 1000; }
  if (spin) { clock += dt; for (const [o, k] of G) o.rotation.y = clock * .7 * k; if (e < .12) { disc.rotation.y -= dt * 5; U.sp.value = disc.rotation.y; } } drawLCD(clock);
  if (goal) { const k = 1 - Math.exp(-dt * 5), a = camera.position.clone().sub(controls.target), b = goal.p.clone().sub(goal.c), l = a.length() + (b.length() - a.length()) * k; controls.target.lerp(goal.c, k); a.normalize().lerp(b.normalize(), k); if (a.length() < .05) a.x += .1; camera.position.copy(controls.target).add(a.setLength(l)); if (camera.position.distanceTo(goal.p) < .0005) goal = null; }
  controls.update(); disc.getWorldPosition(U.cdC.value).multiplyScalar(1000); composer.render(); tags(); });
window.__cd = { model, camera, controls, get e() { return e; }, get settled() { return !goal && e === goalE; }, gear: () => G[0][0].rotation.y, pos: (n) => model.getObjectByName(n).position.toArray() };
}
main().catch((e) => { const m = document.getElementById('msg'); if (m) m.textContent = '3D表示を開始できませんでした。別のブラウザ (Safari / Chrome) で開いてみてください。(' + (e?.message || e) + ')'; console.error(e); });
