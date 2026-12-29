"""The lab master as one rigged GLB (metres).  Contains the wearer's own files: do not commit the result.
WEARER=posed.blend RIG=dressed.blend NAME=... python glb.py gear.blend lab_master_coat.blend out.glb [texture_px]      SAVE=scene.blend keeps the scene"""
import os, sys
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; sc.frame_end = 241; NAME = os.environ.get("NAME", "LabMaster"); sc.name = NAME
HEAD = ("Wearer_Head", "Wearer_M_", "Wearer_CloneX_Inner", "Wearer_Clonex_Eyes")               # the helmet replaces the head
HELMET = os.environ.get("HELMET", os.path.join(HERE, "helmet.blend"))
for path, pre in ((os.environ["WEARER"], "Wearer_"), (sys.argv[1], ""), (sys.argv[2], ""), (HELMET, "")):
    with bpy.data.libraries.load(os.path.abspath(path)) as (a, b): b.objects = [n for n in a.objects if n.startswith(pre) and not n.startswith(HEAD)]
    for o in b.objects:
        sc.collection.objects.link(o)
        if o.type == "MESH" and o.data.shape_keys and "Pack" in o.data.shape_keys.key_blocks: q = o.data.shape_keys.key_blocks["Pack"]; co = [0.] * (3 * len(o.data.vertices)); q.data.foreach_get("co", co); o.shape_key_clear(); o.data.vertices.foreach_set("co", co)
import rig, materials; sys.path.append(os.path.join(HERE, "..", "lab_coat")); import suitlight; suitlight.recolour()
for m in bpy.data.materials:
    if m.name.startswith("H_Screen"): q = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs; q["Coat Weight"].default_value = 0; q["Roughness"].default_value = .6
    if m.name in ("M_Spine", "M_Suit_Parts"): next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value *= .5
import bmesh
for n in ("Wearer_Suit_Parts", "Wearer_Suit", "Wearer_Spine"):      # what would stick into the underside of the helmet
    o = bpy.data.objects[n]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); k = len(bm.verts)
    for s in (1, -1): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 1.396), plane_no=(.53 * s, 0, 1), clear_outer=True)       # clean edge, lower at the sides where the tabs hang
    if n == "Wearer_Suit_Parts": bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 1.3485), plane_no=(0, 0, 1), clear_outer=True)       # and no stubs of the head left above the collar
    bm.transform(o.matrix_world.inverted()); bm.to_mesh(o.data); bm.free(); print("cut off under the helmet", n, k - len(o.data.vertices))
bpy.context.view_layer.update(); arm = rig.dress(rig.skeleton(os.environ["RIG"], NAME))
[materials.apply(m) for m in bpy.data.materials]; materials.title(); [setattr(m, "name", m.name.replace("H_Screen", "Helmet_表示画面")) for m in bpy.data.materials if m.name.startswith("H_Screen")]
if os.environ.get("SAVE"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.environ["SAVE"]))
for m in bpy.data.materials:          # the lining is only seen from inside: at a distance it must not flicker through the seams
    if m.name in ("Lining", "Cloth") or m.name.startswith(("白衣_裏地", "白衣_綿")): m.use_backface_culling = True; print("one-sided", m.name)
px = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
for i in bpy.data.images:
    if max(i.size) > px and not i.name.startswith("Bake_"): i.scale(max(1, i.size[0] * px // max(i.size)), max(1, i.size[1] * px // max(i.size)))
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == "ARMATURE": m.show_viewport = False
for t in arm.animation_data.nla_tracks: t.mute = False
for m in bpy.data.materials:          # glTF has no weight for sheen and the exporter drops it: put it into the colour, or black rubber turns grey
    for n in (m.node_tree.nodes if m.node_tree else ()):
        if n.type == "BSDF_PRINCIPLED" and n.inputs["Sheen Weight"].default_value > 0: w = n.inputs["Sheen Weight"].default_value; n.inputs["Sheen Tint"].default_value = (w, w, w, 1)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(sys.argv[3]), export_format="GLB", export_image_format="JPEG", export_image_quality=88, export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True); print("GLB", round(os.path.getsize(sys.argv[3]) / 1e6, 1), "MB")
