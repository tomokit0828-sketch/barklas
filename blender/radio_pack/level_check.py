"""Is the liquid in every capsule level?   python level_check.py radio_pack.blend"""
import math, sys
import bpy
import numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene; worst = 0; n = 37
for f in range(1, 241, 9):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    for i in range(1, 6):
        e = bpy.data.objects[f"Canister_Liquid_{i}"].evaluated_get(dg); me = e.to_mesh(); m = len(me.vertices) // n
        p = np.array([(e.matrix_world @ me.vertices[k * n + j].co)[:] for k in range(m) for j in (0, n - 1)]); e.to_mesh_clear()
        s = np.linalg.svd(p - p.mean(0))[2][2]; worst = max(worst, math.degrees(math.acos(min(1, abs(s[2])))))
print(f"liquid surface tilt from horizontal: at most {worst:.2f} deg")
