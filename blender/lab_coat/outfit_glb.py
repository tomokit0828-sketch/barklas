"""Whole outfit as one animated GLB (metres, Y-up): character, suit, coat, headgear, and the backpack with its clips.   Contains the wearer's own files: do not commit the result.
WEARER=posed.blend GEAR=headgear.blend GOGGLES=goggles.blend python outfit_glb.py radio_pack.glb lab_coat.blend out.glb [texture_px]      add RIG=dressed.blend NAME=作業員 for a skeleton (rig.py)"""
import os, sys
import bpy
from mathutils import Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "radio_pack")); import harness as H
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; A = [os.path.abspath(p) for p in sys.argv[1:4]]; H.use("clonex"); ZS, Y0 = 1.3371046, .063; RIG = os.environ.get("RIG"); NAME = os.environ.get("NAME", "Outfit")
bpy.ops.import_scene.gltf(filepath=A[0]); root = bpy.data.objects["RadioPack"]
for o in [o for o in bpy.data.objects if o.name.startswith("Icosphere")]: bpy.data.objects.remove(o)
W = Matrix.Translation(H.world((0, Y0 * 100, -ZS * 100))) @ Matrix.Diagonal((-100 / H.CM, -100 / H.CM, 100 / H.CM, 1)); k = H.CM / 100; hold = bpy.data.objects.new("Outfit_Backpack", None); sc.collection.objects.link(hold); hold.matrix_world = W.inverted() @ Matrix.Scale(1 / k, 4); bpy.context.view_layer.update(); root.parent = hold; root.matrix_parent_inverse = Matrix.Identity(4)
for path, pre in ((os.environ["WEARER"], "Wearer_"), (os.environ["GEAR"], "ACC_"), (os.environ["GOGGLES"], "GOG_"), (A[1], "")):
    with bpy.data.libraries.load(os.path.abspath(path)) as (a, b): b.objects = [n for n in a.objects if n.startswith(pre)]
    for o in b.objects:
        sc.collection.objects.link(o)
        if not pre: q = o.data.shape_keys.key_blocks["Pack"]; co = [0.] * (3 * len(o.data.vertices)); q.data.foreach_get("co", co); o.shape_key_clear(); o.data.vertices.foreach_set("co", co)
        if not RIG: o.vertex_groups.clear()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pocket; pocket.build([o for o in bpy.data.objects if o.name.startswith("Pocket")], sc.collection)
import importlib.util
q = importlib.util.spec_from_file_location("goggles_glb", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "goggles", "export_glb.py")); g = importlib.util.module_from_spec(q); q.loader.exec_module(g); g.plain()
for m in bpy.data.materials:                 # indicator lamps, not neon
    if m.name.startswith("Glow"): e = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]; e.default_value *= .4
    if m.name in ("M_Spine", "M_Suit_Parts", "ACC_glow_purple"): e = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]; e.default_value *= .35
import suitlight; suitlight.recolour()
if RIG: import rig; bpy.context.view_layer.update(); sc.name = NAME; rig.dress(rig.skeleton(RIG, NAME), hold)
px = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
for i in bpy.data.images:
    if max(i.size) > px: i.scale(max(1, i.size[0] * px // max(i.size)), max(1, i.size[1] * px // max(i.size)))
for o in bpy.data.objects:                   # the exporter reads bones and weights itself; without this it bends every mesh on every frame
    for m in o.modifiers:
        if m.type == "ARMATURE": m.show_viewport = False
bpy.ops.export_scene.gltf(filepath=A[2], export_format="GLB", export_image_format="JPEG", export_image_quality=88, export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_optimize_animation_keep_anim_object=True); print("GLB", round(os.path.getsize(A[2]) / 1e6, 1), "MB")
