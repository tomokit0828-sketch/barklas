"""What holds the coat down, for ../lab_coat/drape.py.   python press.py gear.blend out.npz"""
import os, sys
import bpy, numpy as np
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); rng = np.random.default_rng(1); out = {"harness": [], "pack": []}
for o in bpy.data.objects:
    k = "harness" if o.name.startswith(("Belt", "Unit_Pad", "Strut_L", "Strut_R", "Back_Band", "Yoke", "Hook_Pad")) else "pack" if o.name.startswith(("Arm_L_Bracket", "Arm_R_Bracket", "Arm_L_Socket", "Arm_R_Socket")) else None
    if not k or o.type != "MESH": continue
    me = o.data; me.calc_loop_triangles(); v = np.array([(o.matrix_world @ q.co)[:] for q in me.vertices]); t = v[np.array([q.vertices[:] for q in me.loop_triangles])]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; n = max(20, int(ar.sum() * 1e4 * 6)); i = rng.choice(len(t), n, p=ar / ar.sum()); a, b = rng.random((2, n)); f = a + b > 1; a[f], b[f] = 1 - a[f], 1 - b[f]
    out[k].append(t[i, 0] + (t[i, 1] - t[i, 0]) * a[:, None] + (t[i, 2] - t[i, 0]) * b[:, None])
np.savez_compressed(sys.argv[2], **{k: np.concatenate(v) for k, v in out.items()}); print({k: sum(map(len, v)) for k, v in out.items()})
