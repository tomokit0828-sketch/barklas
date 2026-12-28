"""Do the helper arms touch anything?   python check.py scene.blend [step]     scene from glb.py SAVE=...
Every link against wearer, coat, frame, hip unit, visor, the other arm and the non-neighbouring links of its own arm, over both clips."""
import os, sys
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); step = int(sys.argv[2]) if len(sys.argv) > 2 else 8; sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); M = [o for o in bpy.data.objects if o.type == "MESH"]
link = {o: o.parent_bone for o in M if o.parent_type == "BONE" and o.parent_bone.startswith("arm_")}; link.update({o: o.name.replace("Arm_", "arm_").replace("Hose", "hose") for o in M if "_Hose" in o.name}); fixed = [o for o in M if o not in link and not (o.name.startswith("Topst"))]; ORD = ("turret", "sprB", "coil", "sprA", "upper", "actA", "actB", "hoseE", "fore", "hoseW", "roll", "hand", "jawA", "jawB"); worst = {}; hits = {}


def mesh(o, dg):
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); W = np.array(o.matrix_world); v = v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]; e.to_mesh_clear(); return v, t.reshape(-1, 3)


from scipy.spatial import cKDTree
for tr in arm.animation_data.nla_tracks:
    for q in arm.animation_data.nla_tracks: q.mute = q != tr
    keep = None
    for f in range(1, 242, step):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); L = {o: mesh(o, dg) for o in link}
        if keep is None or tr.name == "Work" and f % (step * 4) == 1: keep = {o: mesh(o, dg) for o in fixed}; keep = {o: (BVHTree.FromPolygons(v.tolist(), t.tolist()), cKDTree(v)) for o, (v, t) in keep.items()}
        B = {o: BVHTree.FromPolygons(v.tolist(), t.tolist()) for o, (v, t) in L.items()}
        for o in link:
            a = link[o].split("_")
            for p, (b, k) in keep.items():
                if p.name.startswith("Hip_Unit") and a[2] in ("turret", "upper"): continue        # turned joint
                n = len(B[o].overlap(b)); d = k.query(L[o][0][::7], distance_upper_bound=.3)[0].min(); key = (tr.name, link[o], p.name)
                if d < worst.get(key, (9, 0))[0]: worst[key] = (d, f)
                if n: hits[key] = max(hits.get(key, (0, 0)), (n, f))
            for p in link:
                c = link[p].split("_"); i, j = ORD.index(a[2]), ORD.index(c[2])
                if p.name <= o.name or a[1] == c[1] and {a[2], c[2]} != {"upper", "fore"} and (abs(i - j) < 6 or min(i, j) >= 8): continue
                n = B[o].overlap(B[p])
                if {a[2], c[2]} == {"upper", "fore"} and a[1] == c[1]:          # round the elbow itself they interlock
                    e = np.array((arm.matrix_world @ arm.pose.bones[f"arm_{a[1]}_fore"].head)[:]); v, t = L[o]; n = [q for q in n if np.linalg.norm(v[t[q[0]]].mean(0) - e) > .036]
                n = len(n); key = (tr.name, link[o], link[p]); d = cKDTree(L[p][0]).query(L[o][0][::7], distance_upper_bound=.3)[0].min()
                if d < worst.get(key, (9, 0))[0]: worst[key] = (d, f)
                if n: hits[key] = max(hits.get(key, (0, 0)), (n, f))
H = bpy.data.objects.get("Helmet")
if H:                                        # helmet: against the head it sits on, and against everything below while the head turns
    for q in arm.animation_data.nla_tracks: q.mute = q.name != "Work"
    for f in (1, 45, 70, 120, 170):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); v, t = mesh(H, dg); hb = BVHTree.FromPolygons(v.tolist(), t.tolist())
        for o in fixed:
            if o == H: continue
            a, b = mesh(o, dg)
            if a[:, 2].max() < 1.15: continue
            n = hb.overlap(BVHTree.FromPolygons(a.tolist(), b.tolist()))
            if n: p = v[t[[q[0] for q in n]]].mean(1); print("HELMET", f, o.name, len(n), "faces, x", p[:, 0].min().round(3), p[:, 0].max().round(3), "y", p[:, 1].min().round(3), p[:, 1].max().round(3), "z", p[:, 2].min().round(3), p[:, 2].max().round(3))
for k, (n, f) in sorted(hits.items()): print("TOUCH", *k, "faces", n, "frame", f)
for k, (d, f) in sorted(worst.items(), key=lambda q: q[1][0])[:14]: print(*k, f"{d * 100:.1f} cm at frame {f}")
