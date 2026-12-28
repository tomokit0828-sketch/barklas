"""Reports parts that newly intersect while moving, compared with frame 1.   python motion_check.py radio_pack.blend"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene
objs = [o for c in bpy.data.collections if c.name not in ("Studio", "Joints") for o in c.objects if o.type == "MESH" and "Stitch" not in o.name and not o.name.endswith("_Halo")]
dg = bpy.context.evaluated_depsgraph_get(); G = {}
for o in objs:
    me = o.evaluated_get(dg).to_mesh(); G[o] = ([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons]); o.evaluated_get(dg).to_mesh_clear()
def jnt(o): return o.parent.name if o.parent else ""
moving = [o for o in objs if o.parent]
def pose(f):
    sc.frame_set(f); W = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.data.shape_keys: e = o.evaluated_get(dg); G[o] = ([v.co.copy() for v in e.to_mesh().vertices], G[o][1]); e.to_mesh_clear()      # breathing skins, moving liquids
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
for f in map(int, os.environ.get("FRAMES", "24,48,72,90,100,120,145,158,170,200").split(",")):
    for k, n in pose(f).items():
        if k not in base: seen.setdefault(k, []).append((f, n))
J = bpy.data.objects.get("JNT_Suspension")
if J:                                      # payload at both ends of its travel, pack closed
    import motion
    for o in objs:
        if o.name.startswith("Elastic_Cord"): o.parent.scale.z = 1
    for h in (-motion.SWAY, motion.SWAY):
        J.location.z = h
        for k, n in pose(1).items():
            if k not in base: seen.setdefault(k, []).append((f"travel {h:+}", n))
print("rest contacts", len(base), " new contacts", len(seen))
for k, v in sorted(seen.items()): print("NEW", k, v)
