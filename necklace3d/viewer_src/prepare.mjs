// ビューア用に glb を軽くする (頂点の量子化。画面の柄は main.js で描く)
import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';
const req = createRequire((process.env.NODE_PATH || 'node_modules') + '/x.js'), im = (n) => import(pathToFileURL(req.resolve(n)));
const { NodeIO } = await im('@gltf-transform/core'), { ALL_EXTENSIONS } = await im('@gltf-transform/extensions'), { quantize, prune, dedup, weld } = await im('@gltf-transform/functions');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), d = await io.read('../necklace.glb'), r = d.getRoot();
r.listAnimations().forEach((a) => a.dispose()); r.listTextures().forEach((t) => t.dispose());
await d.transform(weld(), dedup(), prune({ keepAttributes: true, keepLeaves: false }), quantize({ quantizePosition: 16, quantizeNormal: 12, quantizeTexcoord: 16 }));
await io.write('/tmp/neck_view.glb', d);
