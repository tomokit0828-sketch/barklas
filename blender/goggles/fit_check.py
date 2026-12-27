"""Goggles against the face, the headgear, the pack and its cables.   python fit_check.py goggles.blend posed.blend headgear.blend outfit_scene.blend"""
import os, sys
import bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "radio_pack")); import harness as H
def load(path, pick, M=Matrix.Identity(4)):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path)); bpy.context.view_layer.update(); return {o.name: ([M @ o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons]) for o in bpy.data.objects if o.type == "MESH" and pick(o)}
A = sys.argv; G = load(A[1], lambda o: True); W = load(A[2], lambda o: not any(k in o.name for k in ("Suit", "Spine", "Mouth"))); W.update(load(A[3], lambda o: o.name.startswith("ACC_"))); k = 100 / H.CM; H.use("clonex")
T = (Matrix.Translation(H.world((0, 6.3, -133.71046))) @ Matrix.Diagonal((-k, -k, k, 1))).inverted(); W.update(load(A[4], lambda o: o.users_collection and o.users_collection[0].name not in ("Studio", "Joints", "Wearer"), T)); n = 0
low = V([min(p[i] for v, _ in G.values() for p in v) - .01 for i in range(3)]); high = V([max(p[i] for v, _ in G.values() for p in v) + .01 for i in range(3)]); trees = {n_: BVHTree.FromPolygons(*g) for n_, g in G.items()}
for name, (v, f) in W.items():
    if any(max(p[i] for p in v) < low[i] or min(p[i] for p in v) > high[i] for i in range(3)): continue
    t = BVHTree.FromPolygons(v, f)
    for g, u in trees.items():
        c = u.overlap(t)
        if c:
            deep = 0
            for i in {q for a, _ in c for q in G[g][1][a]}:
                q, nn, _, d = t.find_nearest(G[g][0][i])
                if (G[g][0][i] - q).dot(nn) < 0: deep = max(deep, d * 1000)
            n += 1; print(f"  {g} meets {name}: {len(c)} triangle pairs, deepest {deep:.1f} mm")
print("contacts:", n)
