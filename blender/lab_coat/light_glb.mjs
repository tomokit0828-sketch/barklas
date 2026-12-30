// Light version of a finished GLB.   node light_glb.mjs in.glb out.glb [error in mm] [meshopt]
// needs: npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer sharp
// Vertices are dropped only while the surface stays within the given error (real size).  A turn of the shading normal by .2 or a slip of the picture by
// .002 counts like the full error.  On a baked atlas the rims between two substances stay as they are, so no gap opens there.   Moving shapes, the face and the screen stay complete.
import { createRequire } from 'module'; import { pathToFileURL } from 'url'; import { statSync } from 'fs';
const req = createRequire(process.cwd() + '/'), load = n => import(pathToFileURL(req.resolve(n)).href);
const { NodeIO, getBounds } = await load('@gltf-transform/core'), { ALL_EXTENSIONS } = await load('@gltf-transform/extensions'), F = await load('@gltf-transform/functions'), M = await load('meshoptimizer'), sharp = (await load('sharp')).default;
const [, , src, out, mm = '.4', pack] = process.argv; await Promise.all([M.MeshoptSimplifier.ready, M.MeshoptEncoder.ready, M.MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': M.MeshoptEncoder, 'meshopt.decoder': M.MeshoptDecoder }), doc = await io.read(src), root = doc.getRoot();
const count = () => root.listMeshes().reduce((n, m) => n + m.listPrimitives().reduce((k, p) => k + p.getIndices().getCount() / 3, 0), 0), before = count(), KEEP = /Flutter|HeadGeo|Eye|Light_|_Core|Strap/;
await doc.transform(F.dedup({ keepUniqueNames: true }), F.weld());
for (const node of root.listNodes()) {
  const mesh = node.getMesh(); if (!mesh || mesh.getExtras().done || KEEP.test(mesh.getName()) || KEEP.test(node.getName())) continue;
  mesh.setExtras({ done: 1 }); const scale = node.getSkin() ? 1 : Math.max(...node.getWorldScale().map(Math.abs));
  for (const p of mesh.listPrimitives()) {
    if (p.listTargets().length || /Screen|Page|rtfkt|Display_[A-Z]/i.test(node.getName() + p.getMaterial()?.getName() + p.getMaterial()?.getEmissiveTexture()?.getName()) || p.getIndices().getCount() < 300) continue;
    const a = p.getAttribute('POSITION'), lo = a.getMinNormalized([]), hi = a.getMaxNormalized([]), size = Math.max(...hi.map((h, i) => h - lo[i])) * scale;
    const N = p.getAttribute('NORMAL'), U = p.getAttribute('TEXCOORD_0'), n = a.getCount(), w = U ? 5 : 3, P = new Float32Array(n * 3), A = new Float32Array(n * w), fine = /^Bake_/.test(p.getMaterial()?.getBaseColorTexture()?.getName() ?? ''), e = (fine ? Math.min(mm, .07) : mm) / 1000 / size, q = fine ? 8000 : 500, v = [];        // baked atlas: a slip of .0001 is already visible
    for (let i = 0; i < n; i++) { P.set(a.getElement(i, v), i * 3); A.set(N.getElement(i, v), i * w); if (U) A.set(U.getElement(i, v).slice(0, 2), i * w + 3); }
    const [ix] = M.MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(p.getIndices().getArray()), P, 3, A, w, [5 * e, 5 * e, 5 * e, q * e, q * e].slice(0, w), null, 0, Math.min(.02, e), fine ? ['LockBorder'] : []);
    p.setIndices(p.getIndices().clone().setArray(ix)); F.compactPrimitive(p);
  }
}
for (const m of root.listMeshes()) m.setExtras({});
const TEX = +(process.env.TEX ?? 2048), BIG = /^(RadioPack_color|RadioPack_normal|F_Cute_Human_Light_D|rtfkt_tank|Suit_Normal|Suit_Parts_Normal|Bake_\w+_(Base|Normal))$/;
for (const t of root.listTextures()) {
  if (t.getMimeType() !== 'image/jpeg' || /Screen/.test(t.getName())) continue; const max = BIG.test(t.getName()) ? TEX : TEX / 2, old = t.getImage();
  const im = await sharp(old).resize({ width: max, height: max, fit: 'inside', withoutEnlargement: true }).jpeg({ quality: /_N$|_[Nn]ormal$/.test(t.getName()) ? 88 : 82, chromaSubsampling: '4:4:4', mozjpeg: true }).toBuffer(); if (im.length < old.length) t.setImage(new Uint8Array(im));
}
await doc.transform(F.resample({ tolerance: 1e-5 }), F.prune({ keepLeaves: true, keepAttributes: true, keepSolidTextures: true }), F.quantize({ quantizePosition: 16, quantizeNormal: 8, quantizeTexcoord: 14, quantizeWeight: 8 }));
if (pack) await doc.transform(F.meshopt({ encoder: M.MeshoptEncoder, level: 'medium' }));
await io.write(out, doc); const mb = f => (statSync(f).size / 1e6).toFixed(1); console.log(`${mb(src)} -> ${mb(out)} MB, triangles ${before} -> ${count()}`);
