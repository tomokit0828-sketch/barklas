"""Bones for the whole outfit.  RIG=dressed.blend (from dress.py) holds the character's own skeleton; its pose with the arms down becomes the rest pose.

  skinned   character, suit, coat (their own weights), notebook and pens (weights of the pocket), helmet leads (bend between chest and head)
  rigid     backpack -> chestLower (it has a frame), hip belt -> hip, headgear and plugs of the helmet leads -> head
  goggles   bones goggles, goggles_arm_L, goggles_arm_R (hinges) the shape "Lifted" of the foam, shapes "Band_*" of the strap (rubber band, rubber.py); clip Goggles_Up pushes them up on the forehead and back"""
import math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector as V
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "goggles")); import lift, rubber

PACK, BELT, HEAD = "chestLower", "hip", "head"


def turn(arm, bone, deg, axis):
    b = arm.pose.bones[bone]; M = arm.matrix_world @ b.matrix; h = M.translation.copy(); b.matrix = arm.matrix_world.inverted() @ Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ M; bpy.context.view_layer.update()


def skeleton(path, name):
    with bpy.data.libraries.load(os.path.abspath(path)) as (a, b): b.objects = [n for n in a.objects if n == "Genesis8_1Male"]
    arm = b.objects[0]; bpy.context.scene.collection.objects.link(arm); arm.animation_data_clear(); arm.data.pose_position = "POSE"; bpy.context.view_layer.update()
    for s, L in ((1, "l"), (-1, "r")): turn(arm, L + "ShldrBend", s * 27, "Y"); turn(arm, L + "ForearmBend", s * 8, "Y"); turn(arm, L + "ForearmBend", -14, "X")       # as in dress.py
    bpy.ops.object.select_all(action="DESELECT"); arm.hide_set(False); arm.hide_viewport = False; arm.select_set(True); bpy.context.view_layer.objects.active = arm
    for b in arm.pose.bones:
        for c in list(b.constraints): b.constraints.remove(c)
    bpy.ops.object.mode_set(mode="POSE"); bpy.ops.pose.armature_apply(selected=False); bpy.ops.object.mode_set(mode="OBJECT"); arm.data.transform(arm.matrix_world); arm.matrix_world = Matrix.Identity(4)
    for b in arm.pose.bones: b.custom_shape = None; b.rotation_mode = "QUATERNION"; b.matrix_basis = Matrix.Identity(4); b.lock_location = b.lock_rotation = b.lock_scale = (False,) * 3
    bpy.ops.object.mode_set(mode="EDIT"); E = arm.data.edit_bones; h = lift.HINGE
    for n, a, p in (("goggles", lift.CENTRE, HEAD), ("goggles_arm_L", h, "goggles"), ("goggles_arm_R", V((-h.x, h.y, h.z)), "goggles")): b = E.new(n); b.head = a; b.tail = a + V((0, -.03, 0)); b.parent = E[p]; b.use_deform = True
    bpy.ops.object.mode_set(mode="OBJECT"); arm.name = name; arm.data.name = name; arm.data.display_type = "STICK"; arm.show_in_front = True; bpy.context.view_layer.update(); return arm


def rigid(arm, o, bone):
    M = o.matrix_world.copy(); o.parent = arm; o.parent_type = "BONE"; o.parent_bone = bone; o.matrix_parent_inverse = Matrix.Identity(4); bpy.context.view_layer.update(); o.matrix_world = M; bpy.context.view_layer.update()


def skin(arm, o, W=None, names=None):
    """Bind; W = one row of weights per vertex for `names`, otherwise the object's own groups: the four strongest, adding up to one."""
    if names is None: names = [g.name for g in o.vertex_groups]; W = np.zeros((len(o.data.vertices), len(names))); [W.__setitem__((v.index, g.group), g.weight) for v in o.data.vertices for g in v.groups]
    W[:, [i for i, n in enumerate(names) if n not in arm.data.bones]] = 0
    if W.shape[1] > 4: W[W < np.sort(W, 1)[:, -4][:, None]] = 0
    t = W.sum(1); lost = int((t < 1e-6).sum()); W = W / np.maximum(t, 1e-9)[:, None]; o.vertex_groups.clear()
    for i, n in enumerate(names):
        k = np.nonzero(W[:, i] > 1e-5)[0]
        if not len(k): continue
        g = o.vertex_groups.new(name=n)
        for w in np.unique(np.round(W[k, i], 4)): g.add(k[np.round(W[k, i], 4) == w].tolist(), float(max(w, 1e-4)), "REPLACE")
    M = o.matrix_world.copy(); o.parent = None; o.data.transform(M, shape_keys=True); o.matrix_world = Matrix.Identity(4); o.modifiers.clear(); o.parent = arm; m = o.modifiers.new("Armature", "ARMATURE"); m.object = arm
    if lost: print("WARNING", o.name, lost, "vertices without a bone")


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    objs[0].name = objs[0].data.name = name; return objs[0]


def trim(coat, body, half=55, reach=.09):
    """Leave out what the coat hides, so that a bent elbow or knee cannot come through the cloth: a face goes when from all its corners
    every line within `half` degrees of the normal meets the coat."""
    import bmesh
    T = lift.tree(coat)
    for o in body:                           # fittings stand proud of the suit: a narrower look is enough for them
        h = half if o.name == "Wearer_Suit" else half * .6; ring = [(math.radians(a), 2 * math.pi * k / n) for a, n in ((0, 1), (h * .5, 6), (h, 10)) for k in range(n)]
        M = o.matrix_world; R = M.to_3x3().inverted().transposed(); hid = []
        for v in o.data.vertices:
            n = (R @ v.normal).normalized(); p = M @ v.co + n * .0002; x = n.orthogonal().normalized(); y = n.cross(x)
            hid.append(all(T.ray_cast(p, n * math.cos(a) + (x * math.cos(b) + y * math.sin(b)) * math.sin(a), reach / max(.35, math.cos(a)))[0] is not None for a, b in ring))
        bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); f = [q for q in bm.faces if all(hid[v.index] for v in q.verts)]; print("under the coat", o.name, len(f), "of", len(bm.faces), "faces left out"); bmesh.ops.delete(bm, geom=f, context="FACES"); bm.to_mesh(o.data); bm.free()


def dress(arm, hold):
    O = lambda f: [o for o in bpy.data.objects if o.type == "MESH" and f(o.name)]
    trim(O(lambda n: n.startswith(("Coat_Shell", "Collar", "Lapel"))), O(lambda n: n in ("Wearer_Suit", "Wearer_Suit_Parts", "Wearer_Spine")))
    pocket = next(o for o in O(lambda n: n.startswith("Pocket_Hip_R"))); nm = [g.name for g in pocket.vertex_groups]; w = np.zeros(len(nm))
    for v in pocket.data.vertices:
        for g in v.groups: w[g.group] += g.weight
    items = join(O(lambda n: n.startswith("Pk_")), "Pocket_Items"); skin(arm, items, np.tile(w / w.sum(), (len(items.data.vertices), 1)), nm)
    gog = O(lambda n: n.startswith("GOG_")); foam = [o for o in gog if o.name.startswith(lift.SOFT)]; cap = O(lambda n: n.startswith("ACC_") or n.startswith(("Wearer_Head_Visible", "Wearer_M_BLU_Shape_Up_Geo"))); T = lift.tree(cap); S = rubber.solve([bpy.data.objects["GOG_Strap"].matrix_world @ v.co for v in bpy.data.objects["GOG_Strap"].data.vertices], T); ways = {o: lift.squash(o, T)[0] for o in foam}
    for o, w_ in ways.items():
        o.shape_key_add(name="Basis"); k = o.shape_key_add(name="Lifted"); I = o.matrix_world.inverted()
        for d, p in zip(k.data, w_): d.co = I @ p
    P = [[o for o in gog if o not in foam and lift.part(o.name) == i] for i in range(5)]; foam = join(foam, "Goggles_Foam"); front = join(P[0], "Goggles"); sides = [join(P[1], "Goggles_Arm_L"), join(P[2], "Goggles_Arm_R")]; strap = join(P[3] + P[4], "Goggles_Strap")
    q = [strap.matrix_world @ v.co for v in strap.data.vertices]; f = np.array([lift.follow(p.y) for p in q]); s = np.array([p.x > 0 for p in q]); skin(arm, strap, np.c_[1 - f, f * s, f * ~s], [HEAD, "goggles_arm_L", "goggles_arm_R"]); strap.shape_key_add(name="Basis")
    for st in S[1:]:                         # the bones alone carry the strap roughly; these shapes make it the stretched band
        X = lift.place(st[0]); k = strap.shape_key_add(name=f"Band_{round(st[0] * 100):03d}"); go = rubber.bend(q, st, S[0])
        for d, p, a, left in zip(k.data, go, f, s):
            A = X[1 if left else 2]; M = Matrix([[(1 - a) * (i == j) + a * A[i][j] for j in range(4)] for i in range(4)]); d.co = M.inverted() @ p
    head = [join(O(lambda n: n.startswith("ACC_")), "Headgear")]
    lead = O(lambda n: n.startswith("Helm_Lead") or "Helm_Light" in n); plugs = O(lambda n: n.startswith("Helm_Head")) + [o for o in bpy.data.objects if o.name.startswith("MNT_Helm_Ring")]; belt = O(lambda n: n.startswith("Hip_Belt")); own = set(head + lead + belt + [items, foam, front, strap] + sides + [o for o in bpy.data.objects if o == hold or hold in o_parents(o)])
    for o in [o for o in O(lambda n: True) if o not in own]: skin(arm, o)
    z = [(o.matrix_world @ v.co).z for o in lead if o.name.startswith("Helm_Lead") for v in o.data.vertices]; z0, z1 = min(z), max(z)
    for o in lead:                           # by height: the reel's end stays with the chest, the plug's end goes with the head
        k = o.data.shape_keys; M = o.matrix_world; n = len(o.data.vertices)
        h = np.array([(M @ v.co).z for v in o.data.vertices]) if not k else np.linspace(z0, z1, n)
        if k:                                # running light: a vertex is somewhere else in every shape, so it takes the weight of the middle of its way
            h = np.mean([[(M @ q.co).z for q in s.data] for s in k.key_blocks[1:]], 0)
        u = np.clip((h - z0) / (z1 - z0), 0, 1); u = u * u * (3 - 2 * u); skin(arm, o, np.c_[1 - u, u], [PACK, HEAD])
    for o in head + plugs: rigid(arm, o, HEAD)
    for o in (foam, front): rigid(arm, o, "goggles")
    for o, n in zip(sides, ("goggles_arm_L", "goggles_arm_R")): rigid(arm, o, n)
    raise_goggles(arm, foam, strap)
    for o in belt: rigid(arm, o, BELT)
    rigid(arm, hold, PACK); return arm


def raise_goggles(arm, foam, strap, name="Goggles_Up"):
    """Clip: worn, up at 2 s, down again at 6 s; hold any frame in between to set the height."""
    u = lambda f: min(1, max(0, (f - 25) / 35)) if f < 121 else 1 - min(1, max(0, (f - 181) / 35)); B = [arm.data.bones[n] for n in ("goggles", "goggles_arm_L", "goggles_arm_R")]; K = foam.data.shape_keys; k = K.key_blocks["Lifted"]; Q = strap.data.shape_keys; bands = [b for b in Q.key_blocks if b.name.startswith("Band_")]
    for f in [1] + list(range(25, 61)) + list(range(181, 217)) + [241]:
        X = lift.place(u(f)); W = [X[0], *X[1:]]
        for i, b in enumerate(B):
            p = arm.pose.bones[b.name]; rest = b.matrix_local; up = b.parent.matrix_local; now = up if i == 0 else W[0] @ B[0].matrix_local; m = (up.inverted() @ rest).inverted() @ now.inverted() @ W[i] @ rest; p.location, p.rotation_quaternion = m.to_translation(), m.to_quaternion(); p.keyframe_insert("location", frame=f); p.keyframe_insert("rotation_quaternion", frame=f)
        k.value = max(0, min(1, (u(f) - .55) / .45)); k.keyframe_insert("value", frame=f)
        for i, b in enumerate(bands): b.value = max(0, 1 - abs(u(f) * 10 - i - 1)); b.keyframe_insert("value", frame=f)
    for ad in (arm.animation_data, K.animation_data, Q.animation_data):
        a, s = ad.action, ad.action_slot
        for c in a.layers[0].strips[0].channelbag(s).fcurves:
            for h in c.keyframe_points: h.interpolation = "LINEAR"
        a.name = name + ("_Foam" if ad is K.animation_data else "_Strap" if ad is Q.animation_data else ""); ad.action = None; t = ad.nla_tracks.new(); t.name = name; q = t.strips.new(name, 1, a)
        if q.action_slot is None: q.action_slot = s
    for b in B: arm.pose.bones[b.name].matrix_basis = Matrix.Identity(4)
    k.value = 0
    for b in bands: b.value = 0


def o_parents(o):
    out = []
    while o.parent: o = o.parent; out.append(o)
    return out
