// The skin: thousands of small plates that stand up in waves, channel by channel (forms.js, CHANNELS).
// Each plate moves rigidly through three poses: unlocked, slid clear, stood up. The poses are morph targets, so one mesh carries a whole patch.
// Where the plates sit is measured on the model by tools/skin-gen.mjs, which also leaves out any plate that would touch another part.
import * as THREE from 'three';
const V3 = THREE.Vector3;
// outline (points back, toward the grip), length, width, height, then [lift, slide, tilt, twist] of the three poses
const PT = [[.5, -.5], [.5, .5], [-.12, .5], [-.5, 0], [-.12, -.5]], NEEDLE = [[.5, -.5], [.5, .5], [-.5, .1], [-.5, -.1]], TRI = [[.5, -.5], [.5, .5], [-.5, 0]], BOX = [[.5, -.5], [.5, .5], [-.5, .4], [-.5, -.4]];
export const KINDS = {
  scale: [PT, .035, .0245, .0045, [.006, 0, 0, 0], [.008, .3, .14, 0], [.01, .3, .62, 0]],
  wide: [PT, .038, .026, .0035, [.003, 0, 0, 0], [.004, .3, .12, 0], [.005, .3, .5, 0]],
  tooth: [TRI, .032, .018, .004, [.002, 0, 0, 0], [.003, .2, 0, .5], [.003, .2, 0, 1.2]],
  mail: [PT, .05, .036, .006, [.007, 0, 0, 0], [.01, .3, .2, 0], [.012, .3, .8, 0]],
  quill: [NEEDLE, .09, .015, .008, [.006, 0, 0, 0], [.008, .1, .4, 0], [.01, .1, .95, 0]],
  pad: [BOX, .034, .03, .004, [.004, 0, 0, 0], [.006, .2, .08, 0], [.008, .2, .2, 0]],
  rim: [TRI, .036, .036, .008, [.006, 0, 0, 0], [.008, .2, .3, 0], [.01, .2, .85, 0]],
  spine: [NEEDLE, .075, .018, .006, [.004, 0, 0, 0], [.006, .1, .35, 0], [.008, .1, .85, 0]],
  louvre: [BOX, .04, .032, .006, [.005, 0, 0, 0], [.007, .1, .3, 0], [.008, .1, .75, 0]],
  petal: [TRI, .024, .02, .005, [.004, 0, 0, 0], [.005, .2, .2, 0], [.006, .2, .6, 0]],
  fin: [BOX, .075, .018, .005, [.004, 0, 0, 0], [.006, .1, .25, 0], [.008, .1, .6, 0]],
};
export const kindOf = ch => ch.match(/^[a-z]+/)[0];
export const STRIDE = 11; // position, normal, forward, s, side
const TWO = new THREE.Matrix4(), one = new THREE.Matrix4();
// four matrices of one plate in its own frame: x forward, y across, z out
export function poses(kind, sg) {
  const [, L, , , ...K] = KINDS[kind], piv = L / 2;
  return [[0, 0, 0, 0], ...K].map(([lift, slide, tilt, twist]) => new THREE.Matrix4().makeTranslation(piv + slide * L, 0, lift).multiply(TWO.makeRotationZ(twist * sg)).multiply(one.makeRotationY(tilt)).multiply(new THREE.Matrix4().makeTranslation(-piv, 0, 0)));
}
export function weights(x) { x = Math.min(3, Math.max(0, x)); const i = Math.min(2, Math.floor(x)), f = x - i, w = [0, 0, 0]; if (i) w[i - 1] = 1 - f; w[i] = f; return w; }

export const unpack = b => { const s = atob(b), u = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return new Int16Array(u.buffer); };
export function attachSkin(root, M, data) {
  const list = [], probes = {}; let tris = 0, count = 0; const q = new V3, frame = new THREE.Matrix4;
  const mesh = (name, host, mat, P, U, I, morph) => {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I);
    if (morph) { g.morphAttributes.position = morph.map((a, i) => { const b = new THREE.Float32BufferAttribute(a, 3); b.name = 'K' + (i + 1); return b; }); g.morphTargetsRelative = true; }
    const m = new THREE.Mesh(g, mat); m.name = name; m.userData.skin = true; m.receiveShadow = true; host.add(m); tris += I.length / 3; return m;
  };
  for (const [ch, host, b64] of data.groups) {
    const D = unpack(b64), kind = kindOf(ch), [shape, L, w, h] = KINDS[kind], g = root.getObjectByName(host), n = D.length / STRIDE, C = shape.length;
    probes[ch] ??= (() => { const o = new THREE.Group(); o.name = 'Probe_' + ch; root.add(o); return o; })();
    const P = [], U = [], I = [], T = [[], [], []], bP = [], bU = [], bI = [], K = { 1: poses(kind, 1), [-1]: poses(kind, -1) };
    for (let k = 0; k < n; k++) {
      const v = i => D[k * STRIDE + i], pos = [v(0) / 3000, v(1) / 3000, v(2) / 3000], N = new V3(v(3), v(4), v(5)).normalize(), F = new V3(v(6), v(7), v(8)); F.addScaledVector(N, -F.dot(N)).normalize();
      frame.makeBasis(F, N.clone().cross(F), N).setPosition(...pos); const s = v(9) / 3000, o = P.length / 3, B = [];
      for (const [z, k] of [[0, 1], [h, .74]]) for (const [x, y] of shape) B.push([x * L * k, y * w * k, z]);
      const at = K[v(10) < 0 ? -1 : 1].map(m => B.map(c => q.set(...c).applyMatrix4(m).applyMatrix4(frame).toArray()));
      at[0].forEach((c, i) => { P.push(...c); U.push(s + B[i][0], B[i][1]); for (let j = 0; j < 3; j++) T[j].push(at[j + 1][i][0] - c[0], at[j + 1][i][1] - c[1], at[j + 1][i][2] - c[2]); });
      for (let i = 1; i < C - 1; i++) I.push(o, o + i + 1, o + i, o + C, o + C + i, o + C + i + 1);
      for (let i = 0; i < C; i++) { const j = (i + 1) % C; I.push(o + i, o + j, o + C + j, o + i, o + C + j, o + C + i); }
      if (kind !== 'tooth') { const c = bP.length / 3; shape.forEach(([x, y]) => { bP.push(...q.set(x * L * .8, y * w * .8, .0012).applyMatrix4(frame).toArray()); bU.push(s, y); }); for (let i = 1; i < C - 1; i++) bI.push(c, c + i, c + i + 1); } // the light under it
    }
    const m = mesh(`Skin_${ch}_${host}`, g, kind === 'tooth' ? M.spark : M.plate, P, U, I, T); if (bI.length) mesh(`Bed_${ch}_${host}`, g, M.spark, bP, bU, bI);
    list.push({ ch, m, n, kind, host }); count += n;
  }
  return { list, probes, tris, count, pose(sw, gun) {
    const w = {}; for (const ch in probes) { const x = kindOf(ch) === 'fin' ? 3 * Math.min(1, Math.max(0, (gun - .6) / .4)) : sw?.[ch] || 0; w[ch] = weights(x); probes[ch].position.set(...w[ch]); }
    for (const { ch, m } of list) for (let i = 0; i < 3; i++) m.morphTargetInfluences[i] = w[ch][i];
  } };
}
