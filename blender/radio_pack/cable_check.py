"""Sync cables: do they run clear of everything they are not fastened to, and how much lead does a moving head need?   python cable_check.py radio_pack.blend"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import harness as H, sync
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; H.use(sc["wearer"]); own = ("Sync_", "Helm_", "Dock_"); worst = {}


def tree(o, dg): e = o.evaluated_get(dg); me = e.to_mesh(); v = [o.matrix_world @ q.co for q in me.vertices]; t = BVHTree.FromPolygons(v, [tuple(p.vertices) for p in me.polygons]); e.to_mesh_clear(); return t, v


parts = [o for c in bpy.data.collections if c.name not in ("Studio", "Joints") for o in c.objects if o.type == "MESH"]; low = 99
for f in (1, 54, 60, 66, 72, 100, 130, 188, 194, 200, 206):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); C = {o.name: tree(o, dg) for o in parts if o.name.startswith(("Sync_Cable", "Sync_Lead", "Helm_Lead"))}
    for n, (t, v) in C.items():
        if n.startswith("Sync_Lead"): low = min(low, min(H.sd(H.local(q)) for q in v))
        else: low = min(low, min(H.sd(H.local(q)) for q in v[::4]))
    for o in parts:
        if o.name.startswith(own): continue
        t, _ = tree(o, dg)
        for n, (c, v) in C.items():
            k = len(c.overlap(t))
            if k: worst[(n, o.name)] = max(k, worst.get((n, o.name), 0))
print("cables through other parts (triangles):", worst or "none"); print("smallest distance of a cable to the suit: %.1f cm" % low)
a, b = sync.BAND[0]; c = V(sync.BAND[1])
for s, L in ((-1, "L"), (1, "R")):
    o = bpy.data.objects[f"Helm_Outlet_{L}"]; A = H.local(o.matrix_world.translation); q = H.local(bpy.data.objects[f"Helm_Plug_{L}"].matrix_world.translation); neck = V((0, 6.5, 6.)); d = {}
    for n, ax, r in (("rest", "Z", (0,)), ("turn 60 deg", "Z", (-60, 60)), ("nod 35 deg", "X", (-35, 35)), ("tilt 25 deg", "Y", (-25, 25))): d[n] = round(max((neck + Matrix.Rotation(math.radians(g), 3, ax) @ (q - neck) - A).length for g in r), 1)
    v = [H.local(bpy.data.objects[f"Helm_Lead_{L}"].matrix_world @ w.co) for w in bpy.data.objects[f"Helm_Lead_{L}"].data.vertices]; m = len(v) // 14; mid = [sum(v[i * 14:i * 14 + 14], V()) / 14 for i in range(m)]; ln = sum((p - q_).length for p, q_ in zip(mid, mid[1:])); print(f"headgear lead {L}: {ln:.1f} cm out at rest; straight distance {d}; the reel must hold {max(0, max(d.values()) * 1.05 - ln):.1f} cm more")
