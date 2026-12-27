"""Do the layers stay in order: suit, coat, harness, pack?   python layers_check.py lab_coat.blend posed.blend radio_pack.blend
Distances in mm between the coat in its shape "Pack", the dressed body and the backpack in its wearing pose."""
import os, sys
import bpy, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "radio_pack")); import harness as H
A = [os.path.abspath(p) for p in sys.argv[1:4]]; ZS, Y0 = 1.3371046, .063
bpy.ops.wm.open_mainfile(filepath=A[0]); shell = next(o for o in bpy.data.objects if o.name.startswith("Coat_Shell")); k = shell.data.shape_keys.key_blocks["Pack"]; n = len(k.data) // 2; C = [shell.matrix_world @ k.data[i].co for i in range(n)]; cf = [tuple(p.vertices) for p in shell.data.polygons if all(v < n for v in p.vertices)]
names = [g.name for g in shell.vertex_groups]; ARM = ("Shldr", "Forearm", "Hand"); sleeve = [sum(q.weight for q in v.groups if any(a in names[q.group] for a in ARM)) > .5 for v in shell.data.vertices[:n]]
assert any(sleeve), "the coat has no bone weights: give coat.py the character"
bpy.ops.wm.open_mainfile(filepath=A[1]); body = {}
for o in bpy.data.objects:
    if any(s in o.name for s in ("Suit", "Spine")): g = [any(a in x.name for a in ARM) for x in o.vertex_groups]; body[o.name[7:]] = ([o.matrix_world @ v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons], [sum(q.weight for q in v.groups if g[q.group]) for v in o.data.vertices])
bpy.ops.wm.open_mainfile(filepath=A[2]); sc = bpy.context.scene; sc.frame_set(1); H.use(sc["wearer"]); dg = bpy.context.evaluated_depsgraph_get(); gear = {}
back = lambda w: (lambda p: V((-p.x / 100, Y0 - p.y / 100, ZS + p.z / 100)))(H.local(w))
for c in bpy.data.collections:
    if c.name in ("Studio", "Joints"): continue
    for o in c.objects:
        if o.type == "MESH" and "Stitch" not in o.name: e = o.evaluated_get(dg); me = e.to_mesh(); gear[o.name] = ([back(o.matrix_world @ v.co) for v in me.vertices], [tuple(p.vertices) for p in me.polygons], c.name); e.to_mesh_clear()
cnt = {}
for f in cf:
    for i in range(3): e = tuple(sorted((f[i], f[(i + 1) % 3]))); cnt[e] = cnt.get(e, 0) + 1
rim = {v for e, c in cnt.items() if c == 1 for v in e}; cloth = BVHTree.FromPolygons(C, cf); mid = sum(C, V()) / n
nor = [cloth.find_nearest(p)[1] for p in C[:1]]; far = max(range(n), key=lambda i: C[i].y); q = cloth.find_nearest(C[far] + V((0, .01, 0))); SIGN = 1 if q[1].y > 0 else -1
half = {k: [f for f in cf if (sum(sleeve[v] for v in f) > 1) == k] for k in (False, True)}; trees = {k: BVHTree.FromPolygons(C, f) for k, f in half.items()}
for name, (vs, fs, w) in body.items():        # arms against the sleeves, the rest against the body of the coat; the armhole belongs to both
    bad, seen = [], 0
    for p, a in zip(vs[::2], w[::2]):
        if .2 < a < .8: continue
        q, nn, i, d = trees[a > .5].find_nearest(p, .03)
        if q is None or any(v in rim for v in half[a > .5][i]): continue
        seen += 1; h = (p - q).dot(nn) * SIGN * 1000
        if h > .5: bad.append((h, p))
    print(f"{name}: {len(bad)} of {seen} points outside the coat" + (f", median {sorted(b[0] for b in bad)[len(bad) // 2]:.1f}, most {max(b[0] for b in bad):.1f} mm, there: {[round(x, 2) for x in max(bad, key=lambda b: b[0])[1]]}" if bad else ""), flush=True)
tot = 0
for name, (vs, fs, c) in gear.items():       # cloth inside a part: cloth faces that cut its surface
    if name.startswith(("Dock_",)): continue
    hit = BVHTree.FromPolygons(vs, fs).overlap(cloth)
    if hit:
        dep = []; t = BVHTree.FromPolygons(vs, fs)
        for i in {v for _, f in hit for v in cf[f]}:
            q, nn, _, d = t.find_nearest(C[i])
            if (C[i] - q).dot(nn) < 0: dep.append(d * 1000)
        tot += 1; print(f"  {name} ({c}) meets {len({f for _, f in hit})} cloth triangles, deepest {max(dep, default=0):.1f} mm" + (" sleeve" if any(sleeve[v] for _, f in hit for v in cf[f]) else ""))
print("parts that meet the cloth:", tot)
