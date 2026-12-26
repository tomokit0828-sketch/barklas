"""Reports parts that newly intersect while moving, compared with frame 1.   python motion_check.py radio_pack.blend"""
import sys
import bpy
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene
objs = [o for c in bpy.data.collections if c.name not in ("Studio", "Joints") for o in c.objects if o.type == "MESH" and "Stitch" not in o.name]
dg = bpy.context.evaluated_depsgraph_get(); G = {}
for o in objs:
    me = o.evaluated_get(dg).to_mesh(); G[o] = ([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); o.evaluated_get(dg).to_mesh_clear()
def jnt(o): return o.parent.name if o.parent else ""
moving = [o for o in objs if o.parent]
def pose(f):
    sc.frame_set(f); W = {}
    for o in objs:
        M = o.matrix_world; v = [M @ c for c in G[o][0]]
        W[o] = (BVHTree.FromPolygons(v, G[o][1]), [min(c[i] for c in v) for i in range(3)], [max(c[i] for c in v) for i in range(3)])
    hit = {}
    for a in moving:
        for b in objs:
            if jnt(a) == jnt(b) or (b.parent and b.name < a.name): continue
            if all(W[a][1][i] < W[b][2][i] and W[b][1][i] < W[a][2][i] for i in range(3)):
                n = len(W[a][0].overlap(W[b][0]))
                if n: hit[(a.name, b.name)] = n
    return hit
base = pose(1); seen = {}
for f in (24, 48, 72, 100, 120, 170, 200):
    for k, n in pose(f).items():
        if k not in base: seen.setdefault(k, []).append((f, n))
print("rest contacts", len(base), " new contacts", len(seen))
for k, v in sorted(seen.items()): print("NEW", k, v)
