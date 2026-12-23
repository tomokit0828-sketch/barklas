// ビューア用に watch.glb を軽くする: テクスチャとアニメーションを外し、頂点を量子化する
import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';
const req = createRequire((process.env.NODE_PATH || 'node_modules') + '/x.js'), im = (n) => import(pathToFileURL(req.resolve(n)));
const { NodeIO } = await im('@gltf-transform/core'), { ALL_EXTENSIONS } = await im('@gltf-transform/extensions'), { quantize, prune, dedup, weld } = await im('@gltf-transform/functions');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), d = await io.read('../watch.glb'), r = d.getRoot();
r.listAnimations().forEach((a) => a.dispose()); r.listTextures().forEach((t) => t.dispose());
for (const m of r.listMeshes()) for (const p of m.listPrimitives()) if (p.getMaterial()?.getName() !== 'Dial') for (const s of p.listSemantics()) if (s.startsWith('TEXCOORD')) p.setAttribute(s, null);
await d.transform(weld(), dedup(), prune({ keepAttributes: true, keepLeaves: true }), quantize({ quantizePosition: 16, quantizeNormal: 12, quantizeTexcoord: 16 }));
await io.write('/tmp/watch_view.glb', d);
