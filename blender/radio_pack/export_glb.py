"""Bake the procedural materials to one PBR atlas and write a GLB (metres, Y-up).

  python export_glb.py radio_pack.blend radio_pack.glb [atlas_px]
"""
import os, sys
import bpy
from mathutils import Matrix

src, dst = map(os.path.abspath, sys.argv[1:3])
SIZE = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
bpy.ops.wm.open_mainfile(filepath=src)
bpy.ops.preferences.addon_enable(module="cycles")
sc = bpy.context.scene
for o in list(bpy.data.collections["Studio"].objects): bpy.data.objects.remove(o)
objs = [o for o in sc.objects if o.type == "MESH"]


def pick(sel):
    bpy.ops.object.select_all(action="DESELECT")
    for o in sel: o.select_set(True)
    bpy.context.view_layer.objects.active = sel[0]


pick(objs); bpy.ops.object.convert(target="MESH")
objs = [o for o in sc.objects if o.type == "MESH"]
is_proc = lambda m: any(n.type == "ATTRIBUTE" for n in m.node_tree.nodes)
A = [o for o in objs if is_proc(o.data.materials[0])]
B = [o for o in objs if o not in A]
pick(A); bpy.ops.object.join(); A = bpy.context.object; A.name = A.data.name = "RadioPack_Textured"
for o in B:                      # joining drops UVs unless every part has the layer
    if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
pick(B); bpy.ops.object.join(); B = bpy.context.object; B.name = B.data.name = "RadioPack_Details"

pick([A])
while A.data.uv_layers: A.data.uv_layers.remove(A.data.uv_layers[0])
A.data.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0006, area_weight=.3)
bpy.ops.object.mode_set(mode="OBJECT")

img = {}
for k in ("color", "orm", "normal"):
    im = bpy.data.images.new("RadioPack_" + k, SIZE, SIZE)
    im.colorspace_settings.name = "sRGB" if k == "color" else "Non-Color"
    img[k] = im
sc.render.engine = "CYCLES"; sc.cycles.use_denoising = False
sc.render.bake.margin = 6

mats = [m for m in A.data.materials]
setup = []
for m in mats:
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); out = next(n for n in N if n.type == "OUTPUT_MATERIAL")
    em = N.new("ShaderNodeEmission"); tex = N.new("ShaderNodeTexImage"); N.active = tex
    comb = N.new("ShaderNodeCombineColor"); comb.inputs[0].default_value = 1
    for i, k in ((1, "Roughness"), (2, "Metallic")):
        s = b.inputs[k]
        if s.is_linked: L.new(s.links[0].from_socket, comb.inputs[i])
        else: comb.inputs[i].default_value = s.default_value
    setup.append((L, b, out, em, tex, comb))

for k, samples in (("color", 8), ("orm", 8), ("normal", 4)):
    for L, b, out, em, tex, comb in setup:
        tex.image = img[k]
        if k == "normal": L.new(b.outputs[0], out.inputs[0]); continue
        L.new(b.inputs["Base Color"].links[0].from_socket if k == "color" else comb.outputs[0], em.inputs[0])
        L.new(em.outputs[0], out.inputs[0])
    sc.cycles.samples = samples
    bpy.ops.object.bake(type="NORMAL" if k == "normal" else "EMIT")
    img[k].pack(); print("baked", k, flush=True)

m = bpy.data.materials.new("RadioPack_Atlas"); nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()
out, b = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs[0])
t = {}
for k in img: t[k] = N.new("ShaderNodeTexImage"); t[k].image = img[k]
sep, nm = N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeNormalMap")
L.new(t["color"].outputs[0], b.inputs["Base Color"]); L.new(t["orm"].outputs[0], sep.inputs[0])
L.new(sep.outputs[1], b.inputs["Roughness"]); L.new(sep.outputs[2], b.inputs["Metallic"])
L.new(t["normal"].outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], b.inputs["Normal"])
A.data.materials.clear(); A.data.materials.append(m)
A.data.polygons.foreach_set("material_index", [0] * len(A.data.polygons))

for o in (A, B):
    o.data.transform(Matrix.Scale(sc.unit_settings.scale_length, 4) @ o.matrix_world); o.matrix_world = Matrix.Identity(4)
    if "rest" in o.data.attributes: o.data.attributes.remove(o.data.attributes["rest"])
pick([A, B])
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_apply=False,
                          export_image_format="JPEG", export_image_quality=88)
print("GLB", round(os.path.getsize(dst) / 1e6, 1), "MB")
