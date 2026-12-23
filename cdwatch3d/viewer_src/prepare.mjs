// ビューア用に glb を軽くする (画像は別に埋め込む)
import { createRequire } from 'node:module'; import { pathToFileURL } from 'node:url';
const req = createRequire((process.env.NODE_PATH || 'node_modules') + '/x.js'), im = (n) => import(pathToFileURL(req.resolve(n)));
const { NodeIO } = await im('@gltf-transform/core'), { ALL_EXTENSIONS } = await im('@gltf-transform/extensions'), { quantize, prune, dedup, weld } = await im('@gltf-transform/functions');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS), d = await io.read('../cdwatch.glb'), r = d.getRoot();
r.listTextures().forEach((t) => t.dispose());
// 画像を貼らない材質は UV を捨てて軽くする
for (const m of r.listMeshes()) for (const p of m.listPrimitives()) { if (p.getAttribute('TEXCOORD_1')) p.setAttribute('TEXCOORD_1', null); const n = p.getMaterial()?.getName() || ''; if (!/^(Chrome|Panel_BlueGrey|Deck_Grey|Bracket|LCD_Frame|Platter_Grey|Gear_|Battery|Dark_Plastic|Black|Keypad_Base|Key|Inner_Wall|PCB_Green|LCD_Green|CD_Rainbow)/.test(n)) p.setAttribute('TEXCOORD_0', null); }
await d.transform(dedup(), prune({ keepAttributes: true, keepLeaves: false }), quantize({ quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 14 }));
await io.write('/tmp/cdw_view.glb', d);
