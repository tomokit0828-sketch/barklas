"""Bake the procedural materials to one PBR atlas and write an animated GLB (metres, Y-up).

  python export_glb.py radio_pack.blend radio_pack.glb [atlas_px]

Parts are merged per joint, so every JNT_* node stays movable and carries its animation clips.
"""
import os, re, sys
import bpy
from mathutils import Matrix

src, dst = map(os.path.abspath, sys.argv[1:3])
SIZE = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
bpy.ops.wm.open_mainfile(filepath=src)
bpy.ops.preferences.addon_enable(module="cycles")
sc = bpy.context.scene; sc.frame_set(1)
for o in sc.objects:
    if o.animation_data:
        for t in o.animation_data.nla_tracks: t.mute = False          # the Walk clip is muted in the .blend
for k in bpy.data.shape_keys:
    if k.animation_data:
        for t in k.animation_data.nla_tracks: t.mute = False
for o in list(bpy.data.collections["Studio"].objects): bpy.data.objects.remove(o)


def pick(sel):
    bpy.ops.object.select_all(action="DESELECT")
    for o in sel: o.select_set(True)
    bpy.context.view_layer.objects.active = sel[0]


objs = [o for o in sc.objects if o.type == "MESH" and not o.data.shape_keys]      # keep morphing parts as they are
pick(objs); bpy.ops.object.convert(target="MESH")
objs = [o for o in sc.objects if o.type == "MESH"]
is_proc = lambda m: any(n.type == "ATTRIBUTE" for n in m.node_tree.nodes)
TAGS = (("Helm_Lead", r"Helm_Lead_.*"), ("Helm_Head", r"Helm_(Clip|Plug|Port|Ring_Off)_.*"), ("Hip_Belt", r"(Hip_|Adjuster_Hip_|Tail_Hip_).*"))      # own nodes: a rig moves them with the head and the hips
tag = lambda o: next((t for t, p in TAGS if not o.parent and re.fullmatch(p, o.name)), "")
groups = {}                                 # (joint, textured?) -> parts
for o in objs:
    groups.setdefault((o.parent.name if o.parent else "", is_proc(o.data.materials[0]), o.name if o.data.shape_keys else "", tag(o)), []).append(o)
    if not o.data.uv_layers: o.data.uv_layers.new(name="UVMap")      # joining drops UVs unless every part has them
    w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w
A, final = [], []
for (jn, proc, morph, tg), g in groups.items():
    pick(g)
    if len(g) > 1: bpy.ops.object.join()
    o = bpy.context.object; o.name = o.data.name = (jn[4:] if jn else tg or "Body") + ("" if proc else f"_{morph}" if morph else "_Details")
    final.append((o, jn))
    if proc: A.append(o)

for o in A:                                 # fresh UVs, packed together into one atlas
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name="UVMap")
pick(A)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.0006, area_weight=.3)
bpy.ops.object.mode_set(mode="OBJECT")
uv = [c for o in A for l in o.data.uv_layers.active.data for c in l.uv]
print("UV range", min(uv), max(uv), "objects", len(A))

# bake on one merged copy (far faster than object by object); it shares the packed UVs
copies = []
for o in A:
    c = o.copy(); c.data = o.data.copy(); sc.collection.objects.link(c); copies.append(c)
    o.hide_render = True
pick(copies); bpy.ops.object.join(); baker = bpy.context.object

img = {}
for k in ("color", "orm", "normal"):
    im = bpy.data.images.new("RadioPack_" + k, SIZE, SIZE)
    im.colorspace_settings.name = "sRGB" if k == "color" else "Non-Color"
    img[k] = im
sc.render.engine = "CYCLES"; sc.cycles.use_denoising = False; sc.render.use_persistent_data = True
sc.render.bake.margin = 6

setup = []
for m in {m for o in A for m in o.data.materials}:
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

bpy.data.objects.remove(baker)
for o in A: o.hide_render = False
mb = bpy.data.materials.get("Membrane")     # plain alpha blending shows in every viewer; transmission does not
if mb:
    b = next(n for n in mb.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Transmission Weight"].default_value = 0; b.inputs["IOR"].default_value = 1.5; b.inputs["Alpha"].default_value = .34
for n, alpha, col in (("Glass", .16, None), ("Liquid_Dark", .85, (.12, .01, .5, 1)), ("Water", .8, (.3, .03, .85, 1)), ("Liquid", .86, (.11, .008, .5, 1)), ("Bubble", .45, None)):
    q = bpy.data.materials.get(n)
    if not q: continue
    b = next(k for k in q.node_tree.nodes if k.type == "BSDF_PRINCIPLED"); b.inputs["Transmission Weight"].default_value = 0; b.inputs["Alpha"].default_value = alpha
    if col: b.inputs["Base Color"].default_value = col
    b.inputs["IOR"].default_value = max(1.3, b.inputs["IOR"].default_value); b.inputs["Roughness"].default_value = .05
    for l in [l for l in q.node_tree.links if l.to_socket.name == "Volume"]: q.node_tree.links.remove(l)
q = bpy.data.materials.get("Jacket")        # clear wall: in Cycles a thin-glass mix, here plain alpha
if q: nt = q.node_tree; nt.links.new(next(k for k in nt.nodes if k.type == "BSDF_PRINCIPLED").outputs[0], next(k for k in nt.nodes if k.type == "OUTPUT_MATERIAL").inputs[0]); b = next(k for k in nt.nodes if k.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.01, .004, .03, 1); b.inputs["Alpha"].default_value = .14      # dark, so that daylight does not veil the fibres
q = bpy.data.materials.get("Light_Run")     # viewers have no film response: the picture already holds the falloff
if q: next(k for k in q.node_tree.nodes if k.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value = 10.
m = bpy.data.materials.new("RadioPack_Atlas"); nt = m.node_tree; N, L = nt.nodes, nt.links; N.clear()
out, b = N.new("ShaderNodeOutputMaterial"), N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs[0])
t = {}
for k in img: t[k] = N.new("ShaderNodeTexImage"); t[k].image = img[k]
sep, nm = N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeNormalMap")
L.new(t["color"].outputs[0], b.inputs["Base Color"]); L.new(t["orm"].outputs[0], sep.inputs[0])
L.new(sep.outputs[1], b.inputs["Roughness"]); L.new(sep.outputs[2], b.inputs["Metallic"])
L.new(t["normal"].outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], b.inputs["Normal"])
for o in A:
    o.data.materials.clear(); o.data.materials.append(m)
    o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))

# rebuild the joint hierarchy under one root that converts to metres
root = bpy.data.objects.new("RadioPack", None); sc.collection.objects.link(root)
for e in [e for e in sc.objects if e.type == "EMPTY" and e is not root and e.parent is None]: e.parent = root
bpy.context.view_layer.update()
for o, jn in final:
    if "rest" in o.data.attributes: o.data.attributes.remove(o.data.attributes["rest"])
    j = bpy.data.objects[jn] if jn else root
    o.data.transform(j.matrix_world.inverted() @ o.matrix_world, shape_keys=True); o.parent = j
    o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4)
root.scale = [sc.unit_settings.scale_length] * 3
bpy.context.view_layer.update()
pick([root] + [o for o in sc.objects if o is not root and o.type in ("MESH", "EMPTY")])
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_apply=False,
                          export_image_format="JPEG", export_image_quality=88,
                          export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_keep_anim_object=True, export_frame_step=1, export_extras=True)
# the exporter stores the Walk pose as the resting pose of these two; at rest the suspension is locked and its switch is down
import json, struct
b = open(dst, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); rest = b[20 + n:]
for q in j["nodes"]:
    if q["name"] in ("JNT_Toggle_1", "JNT_Suspension_Lock"): q.pop("rotation", None)
t_ = json.dumps(j, separators=(",", ":")).encode(); t_ += b" " * (-len(t_) % 4)
open(dst, "wb").write(b[:8] + struct.pack("<II", 20 + len(t_) + len(rest), len(t_)) + b[16:20] + t_ + rest)
print("GLB", round(os.path.getsize(dst) / 1e6, 1), "MB")
