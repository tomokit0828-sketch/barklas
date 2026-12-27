"""Put a suit on the character (both are the wearer's own files; nothing of them is stored in this repository).
python dress.py character.blend suit.glb out_dir [old_sdf.npz new_sdf.npz]
  dressed.blend  character's pose rig + suit, spine and fittings instead of the plain suit.  The plain suit and head stay as hidden proxies, swollen until
                 they cover everything that stands proud of the skin: drape.py and coat.py collide with those.
  posed.blend    the same with the arms relaxed, plain meshes named Wearer_*
  new_sdf.npz    distance grid of the dressed body for the backpack's harness"""
import math, os, sys
import bpy, numpy as np
from scipy.ndimage import gaussian_filter
from mathutils import Matrix
from scipy.spatial import cKDTree
OUT = os.path.abspath(sys.argv[3]); os.makedirs(OUT, exist_ok=True); SUIT = ("Suit", "Spine", "Suit_Parts"); PROXY = ("CloneX_Male_SuitGeo", "CloneX_HeadGeo"); old_new = [os.path.abspath(p) for p in sys.argv[4:6]]; suit_file = os.path.abspath(sys.argv[2])
try: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]), use_scripts=False, load_ui=False)
except RuntimeError: pass
sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); before = set(bpy.data.objects); O = bpy.data.objects
if arm.animation_data: arm.animation_data_clear()
bpy.ops.import_scene.gltf(filepath=suit_file); bpy.context.view_layer.update(); rig = next(o for o in O if o.type == "ARMATURE" and o not in before)


def read(o):
    n = len(o.data.vertices); v, N = np.zeros(n * 3), np.zeros(n * 3); o.data.vertices.foreach_get("co", v); o.data.vertex_normals.foreach_get("vector", N); M = np.array(o.matrix_world); N = N.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); return v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], N / np.maximum(1e-9, np.linalg.norm(N, axis=1))[:, None]


gear = np.concatenate([read(O[n])[0] for n in SUIT]); top = {}
for n in PROXY:                              # how far the suit stands off each point of the skin (highest point within 7 mm, then evened out)
    v, N = read(O[n]); t = cKDTree(v); j = t.query(gear)[1]; d = gear - v[j]; h = (d * N[j]).sum(1); side = np.linalg.norm(d - N[j] * h[:, None], axis=1); ok = (h > 0) & (h < .03) & (side < .012); g, h = cKDTree((gear - N[j] * h[:, None])[ok]), h[ok]
    k, q = g.query(v, k=60, distance_upper_bound=.007); H = np.r_[h, 0.][q].max(1); near = t.query(v, k=9)[1]
    for _ in range(3): H = np.maximum(H * .999, H[near].mean(1))
    top[n] = H; w = np.array(O[n].matrix_world); L = (v + N * H[:, None] - w[:3, 3]) @ np.linalg.inv(w[:3, :3]).T; o = O[n]
    if n == "CloneX_HeadGeo": q = o.copy(); q.data = o.data.copy(); q.name = "Head_Visible"; sc.collection.objects.link(q)
    if o.data.shape_keys: o.shape_key_clear()
    o.data.vertices.foreach_set("co", L.astype(np.float32).ravel()); o.data.update(); o.hide_render = True; print(n, "stands proud by at most %.1f mm, median %.1f mm" % (H.max() * 1e3, np.median(H) * 1e3))
for n in SUIT:                               # same skeleton: hand the suit to the character's rig; bones only the suit has pass their weight to their parent
    o = O[n]
    for b in rig.data.bones:
        if b.name in arm.data.bones or b.name not in o.vertex_groups: continue
        p = b
        while p and p.name not in arm.data.bones: p = p.parent
        a, z = o.vertex_groups[b.name], o.vertex_groups[p.name] if p.name in o.vertex_groups else o.vertex_groups.new(name=p.name)
        for v in o.data.vertices:
            for q in v.groups:
                if q.group == a.index and q.weight > 0: z.add([v.index], q.weight, "ADD")
        o.vertex_groups.remove(a)
    M = o.matrix_world.copy(); o.parent = None; o.matrix_world = M; m = next(m for m in o.modifiers if m.type == "ARMATURE"); m.object = arm
for o in [o for o in O if o not in before and o.name not in SUIT + ("Head_Visible",)]: O.remove(o)
for i in bpy.data.images:
    if not i.packed_file and i.has_data: i.pack()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "dressed.blend"))


def turn(bone, deg, axis):
    b = arm.pose.bones[bone]; M = arm.matrix_world @ b.matrix; h = M.translation.copy(); b.matrix = arm.matrix_world.inverted() @ Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ M; bpy.context.view_layer.update()


for s, L in ((1, "l"), (-1, "r")): turn(L + "ShldrBend", s * 27, "Y"); turn(L + "ForearmBend", s * 8, "Y"); turn(L + "ForearmBend", -14, "X")
dg = bpy.context.evaluated_depsgraph_get(); P, HH = [], []
for o in [o for o in O if o.type == "MESH"]:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world)
    if o.name in top: P += [v.co[:] for v in me.vertices]; HH.append(top[o.name]); o["drop"] = 1; continue
    o.modifiers.clear(); o.parent = None
    if o.data.shape_keys: o.shape_key_clear()
    o.data = me; o.matrix_world = Matrix.Identity(4)
for o in list(O):
    if o.type != "MESH" or o.get("drop"): O.remove(o)
    else: o.name = "Wearer_" + o.name
sc["ZS"], sc["Y0"] = 1.3371046, .063
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "posed.blend"))
if len(old_new) == 2:                        # the grid of the plain body, minus what the suit adds at the nearest point
    ZS, Y0 = 1.3371046, .063; d = np.load(old_new[0]); P = np.array(P); Q = np.c_[-P[:, 0], Y0 - P[:, 1], P[:, 2] - ZS] * 100; H = np.concatenate(HH) * 100
    G = np.stack(np.meshgrid(d["x"], d["y"], d["z"], indexing="ij"), -1).reshape(-1, 3); r, k = cKDTree(Q).query(G, k=4); add = (H[k] / np.maximum(r, .2)).sum(1) / (1 / np.maximum(r, .2)).sum(1); add = gaussian_filter(add.reshape(d["sd"].shape), 1.6); print("suit adds at most %.2f cm to the grid" % add.max())
    np.savez_compressed(old_new[1], sd=(d["sd"] - add.reshape(d["sd"].shape)).astype(np.float16), x=d["x"], y=d["y"], z=d["z"])
