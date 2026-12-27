"""Coat with the arms relaxed as a GLB (metres, Y-up).   python export_glb.py lab_coat.blend out.glb [headgear.blend]"""
import os, sys
import bpy
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; col = {}
for o in list(sc.objects):
    if o.type != "MESH": continue
    k = o.data.shape_keys.key_blocks["Relaxed"]; co = [0.] * (3 * len(o.data.vertices)); k.data.foreach_get("co", co); o.shape_key_clear(); o.data.vertices.foreach_set("co", co); o.data.update(); o.vertex_groups.clear()
if len(sys.argv) > 3:
    with bpy.data.libraries.load(os.path.abspath(sys.argv[3])) as (a, b): b.objects = [n for n in a.objects if n.startswith("ACC_")]
    for o in b.objects: sc.collection.objects.link(o)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(sys.argv[2]), export_format="GLB", export_extras=True, export_image_format="AUTO"); print("GLB", round(os.path.getsize(sys.argv[2]) / 1e6, 1), "MB")
