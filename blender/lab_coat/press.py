"""Surface samples of the backpack in the character's coordinates, for drape.py.   python press.py radio_pack.blend out.npz
harness: pads, straps and rods that hold the coat down; pack: everything behind it."""
import os, sys
import bpy, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "radio_pack")); import harness as H
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; sc.frame_set(1); dg = bpy.context.evaluated_depsgraph_get(); H.use(sc["wearer"]); ZS, Y0 = 1.3371046, .063; rng = np.random.default_rng(1); out = {"harness": [], "pack": []}
for c in bpy.data.collections:
    if c.name in ("Studio", "Joints"): continue
    for o in c.objects:
        if o.type != "MESH" or o.name.startswith(("Tail_", "Sync_", "Adjuster_", "Dock_", "Helm_")) or "Stitch" in o.name: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); v = np.array([H.local(o.matrix_world @ q.co)[:] for q in me.vertices]); t = v[np.array([q.vertices[:] for q in me.loop_triangles])]; e.to_mesh_clear()
        ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; k = max(20, int(ar.sum() * (6 if c.name == "Back_Harness" else 1.5))); i = rng.choice(len(t), k, p=ar / ar.sum()); a, b = rng.random((2, k)); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]
        p = t[i, 0] + (t[i, 1] - t[i, 0]) * a[:, None] + (t[i, 2] - t[i, 0]) * b[:, None]; out["harness" if c.name == "Back_Harness" else "pack"].append(np.c_[-p[:, 0] / 100, Y0 - p[:, 1] / 100, ZS + p[:, 2] / 100])
np.savez_compressed(sys.argv[2], **{k: np.concatenate(v) for k, v in out.items()}); print({k: sum(map(len, v)) for k, v in out.items()})
