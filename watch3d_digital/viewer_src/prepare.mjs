// ビューア用に glb を軽くする: 液晶の数字は canvas で描くので外し、頂点を量子化する
import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';
const req = createRequire((process.env.NODE_PATH || 'node_modules') + '/x.js'), im = (n) => import(pathToFileURL(req.resolve(n)));
const { NodeIO } = await im('@gltf-transform/core'), { ALL_EXTENSIONS } = await im('@gltf-transform/extensions'), { quantize, prune, dedup, weld } = await im('@gltf-transform/functions');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), d = await io.read('../watch_digital.glb'), r = d.getRoot();
r.listAnimations().forEach((a) => a.dispose()); r.listTextures().forEach((t) => t.dispose());
for (const n of r.listNodes()) if (/^(Digit_|LCD_Colon)/.test(n.getName())) n.dispose();
await d.transform(weld(), dedup(), prune({ keepAttributes: true, keepLeaves: false }), quantize({ quantizePosition: 16, quantizeNormal: 12, quantizeTexcoord: 16 }));
await io.write('/tmp/watchd_view.glb', d);
