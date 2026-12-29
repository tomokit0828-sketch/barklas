"""Skeleton for the lab master, on top of ../lab_coat/rig.py.
  coat, suit, character: skinned     frame: skinned along the spine     belt, hip unit -> hip     helmet -> head     helper arms: seven bones each, children of the hip     cords of the mask: a chain of bones each, children of the head
Clips  Work: the head turns to the sample, one arm shows it, the other scans it     Stow: both arms fold away behind the back and return"""
import importlib.util, math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector as V
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import arms as A, cords
_s = importlib.util.spec_from_file_location("coat_rig", os.path.join(HERE, "..", "lab_coat", "rig.py")); R = importlib.util.module_from_spec(_s); _s.loader.exec_module(R)
CHAIN = ("turret", "upper", "fore", "roll", "hand"); LEVEL = (("hip", 1.035), ("abdomenUpper", 1.11), ("chestLower", 1.19), ("chestUpper", 1.285))


LEG = .782                                    # hip joint to ankle
SPAN = {"sprA": "upper", "coil": "upper", "sprB": "turret", "actA": "upper", "actB": "fore", **{f"hoseE{i}": "upper" for i in range(A.SEG)}, **{f"hoseW{i}": "fore" for i in range(A.SEG)}}        # parts that span a joint, and the link they hang on


def skeleton(path, name):
    arm = R.skeleton(path, name); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); E = arm.data.edit_bones
    for n in ("goggles_arm_L", "goggles_arm_R", "goggles"): E.remove(E[n])
    for s, L in ((1, "L"), (-1, "R")):
        m = A.solve(A.REST, s); par = E["hip"]
        for k in CHAIN:
            b = E.new(f"arm_{L}_{k}"); M = m[k]; b.head = M[:3, 3]; b.tail = M[:3, 3] + M[:3, 2] * {"turret": .05, "upper": A.L1, "fore": A.L2 * .57, "roll": A.L2, "hand": .06}[k]; b.align_roll(V(M[:3, 1])); b.parent = par; par = b
        w, c, _, _ = A.spans(m, s)
        for k, p in SPAN.items(): b = E.new(f"arm_{L}_{k}"); M = w["sprA" if k == "coil" else k]; b.head = M[:3, 3]; b.tail = M[:3, 3] + M[:3, 2] * (A.HOSE[k[4]] / A.SEG if k.startswith("hose") else .04); b.align_roll(V(M[:3, 1])); b.parent = E[f"arm_{L}_{p}"]
        if s > 0:
            for q, j in ((1, "A"), (-1, "B")): b = E.new(f"arm_{L}_jaw{j}"); b.head = (Matrix(m["hand"]) @ V((q * .0155, 0, .0685))); b.tail = Matrix(m["hand"]) @ V((q * .0155, 0, .115)); b.align_roll(V(m["hand"][:3, 1])); b.parent = E[f"arm_{L}_hand"]
    bpy.ops.object.mode_set(mode="OBJECT"); return arm


def dress(arm, trim=True):
    O = [o for o in bpy.data.objects if o.type == "MESH"]; body = [o for o in O if o.name.startswith("Wearer_")]; gear = [o for o in O if "bone" in o]
    if trim: R.trim([o for o in O if o.name.startswith(("Coat_Shell", "Collar"))], [o for o in body if o.name in ("Wearer_Suit", "Wearer_Suit_Parts", "Wearer_Spine")])
    for o in O:
        if o not in gear: R.skin(arm, o)
    LINES.clear(); LINES.update({o["bone"]: cords.resample(o["line"]) for o in gear if o["bone"].startswith("cord")}); TURN = {b: cords.frames(x, (1, 0, 0)) for b, x in LINES.items()}
    if LINES:
        bpy.ops.object.select_all(action="DESELECT"); arm.select_set(True); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT"); E = arm.data.edit_bones
        for c, x in LINES.items():
            for i, M in enumerate(TURN[c]): b = E.new(f"{c}_{i}"); b.head = x[i]; b.tail = x[i + 1]; b.align_roll(V(M[:3, 2])); b.parent = E["head"]
        bpy.ops.object.mode_set(mode="OBJECT")
    groups = {}
    for o in gear: groups.setdefault(o["bone"], []).append(o)
    for b, q in groups.items():
        o = R.join(q, {"hip": "Hip_Unit", "head": "Helmet", "chestUpper": "Yoke_Hooks", "strut": "Back_Frame", "neck": "Neck"}.get(b, b[0].upper() + b[1:]))
        for u in o.data.uv_layers[:1]: u.active = u.active_render = True          # joining forgets which map the textures use
        if b.startswith("skin:"): o.name = o.data.name = b[5:]; R.skin(arm, o)
        elif b in LINES: v = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]); o.name = o.data.name = f"Mask_{b.capitalize()}"; R.skin(arm, o, cords.weights(v, LINES[b]), [f"{b}_{i}" for i in range(cords.SEG)])
        elif b == "neck": z = np.array([(o.matrix_world @ v.co).z for v in o.data.vertices]); u = np.clip((z - 1.318) / .066, 0, 1); u = u * u * (3 - 2 * u); R.skin(arm, o, np.stack([np.interp(u, (0, .5, 1), q) for q in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], 1), ["chestUpper", "neckLower", "head"])
        elif b == "strut":                     # bends with the spine
            z = np.array([(o.matrix_world @ v.co).z for v in o.data.vertices]); n = [k for k, _ in LEVEL]; h = [q for _, q in LEVEL]; R.skin(arm, o, np.stack([np.interp(z, h, np.eye(4)[i]) for i in range(4)], 1), n)
        else: R.rigid(arm, o, b)
    clip(arm, "Work", A.moment, look); clip(arm, "Stow", A.folded, None); return arm


SWUNG = {}
LINES = {}                                    # centre lines of the cords at rest


def look(f):
    """Head: turn to the wearer's left, down (degrees); it goes first and the arms follow, as with a gaze-led machine."""
    t = (f - 1) / 30; u = A.ease((t - .75) / 1.3) * (1 - A.ease((t - 5.1) / 1.6)); return 13 * u, 9 * u


def alive(f):
    """Quiet standing: two breaths in 8 s (15 a minute, in shorter than out) and one slow shift of weight.   {bone: degrees about the room's x, y, z}, hip shift in metres.
    The chest leans back and the shoulders rise while breathing in; neck and head turn back by as much, so the helmet stays level; thighs and feet undo the shift, so the soles stay put."""
    t = (f - 1) / 30; u = (t / 4) % 1; b = A.ease(u / .42) if u < .42 else 1 - A.ease((u - .42) / .52); s = math.sin(2 * math.pi * t / 8); dx = .0045 * s; w = math.degrees(dx / LEG)
    q = {"abdomenUpper": (-.35 * b, -.55 * s, 0), "chestLower": (-.70 * b, 0, 0), "chestUpper": (-.75 * b, .25 * s, 0), "neckLower": (.8 * b, .3 * s, 0), "head": (.85 * b, 0, 0)}
    for L, k in (("l", 1), ("r", -1)): q[L + "Collar"] = (0, -.9 * b * k, 0); q[L + "ShldrBend"] = (1.1 * b + .35 * s, .7 * b * k, 0); q[L + "ForearmBend"] = (-.8 * b, 0, 0); q[L + "ThighBend"] = (0, w, 0); q[L + "Foot"] = (0, -w, 0)
    return q, (dx, 0, 0)


def turn(arm, n, deg, f):
    """Key bone n turned by deg about the room's axes, measured from the rest pose."""
    L_ = arm.data.bones[n].matrix_local.to_3x3(); q = Matrix.Rotation(math.radians(deg[2]), 3, "Z") @ Matrix.Rotation(math.radians(deg[1]), 3, "Y") @ Matrix.Rotation(math.radians(deg[0]), 3, "X"); p = arm.pose.bones[n]; p.rotation_mode = "QUATERNION"; p.rotation_quaternion = (L_.inverted() @ q @ L_).to_quaternion(); p.keyframe_insert("rotation_quaternion", frame=f)


def clip(arm, name, poses, head):
    B = arm.data.bones; rest = {L: A.solve(A.REST, s) for s, L in ((1, "L"), (-1, "R"))}; last = {}; first = {L: A.spans(rest[L], s) for s, L in ((1, "L"), (-1, "R"))}; curve = {L: first[L][1] for L in first}
    for f in range(1, 242, 2):
        q = poses(f)
        for i, (s, L) in enumerate(((1, "L"), (-1, "R"))):
            m = A.solve(q[i], s); up = None; W = {}
            for k in CHAIN:
                b = B[f"arm_{L}_{k}"]; now = Matrix(m[k] @ np.linalg.inv(rest[L][k])) @ b.matrix_local; pn, pr = (b.parent.matrix_local, b.parent.matrix_local) if up is None else up; d = (pr.inverted() @ b.matrix_local).inverted() @ pn.inverted() @ now; up = W[k] = now, b.matrix_local; r = d.to_quaternion(); p = arm.pose.bones[b.name]
                if b.name in last and last[b.name].dot(r) < 0: r.negate()
                last[b.name] = r.copy(); p.rotation_quaternion = r; p.keyframe_insert("rotation_quaternion", frame=f)
                if f == 1 or d.to_translation().length > 1e-5: assert d.to_translation().length < 1e-4, (name, f, b.name, d.to_translation())
            w, curve[L], ls, _ = A.spans(m, s, curve[L] if f > 1 else first[L][1])
            for k, par in SPAN.items():
                k_ = "sprA" if k == "coil" else k; b = B[f"arm_{L}_{k}"]; now = Matrix(w[k_] @ np.linalg.inv(first[L][0][k_])) @ b.matrix_local; pn, pr = W[par]; d = (pr.inverted() @ b.matrix_local).inverted() @ pn.inverted() @ now; r = d.to_quaternion(); p = arm.pose.bones[b.name]
                if b.name in last and last[b.name].dot(r) < 0: r.negate()
                last[b.name] = r.copy(); p.rotation_quaternion = r; p.keyframe_insert("rotation_quaternion", frame=f)
                if k.startswith("hose"): p.location = d.to_translation(); p.keyframe_insert("location", frame=f)
                if k == "coil": p.scale = (1, (ls - .028) / (first[L][2] - .028), 1); p.location = (0, .016 * (1 - p.scale[1]), 0); p.keyframe_insert("scale", frame=f); p.keyframe_insert("location", frame=f)
        q_, shift = alive(f); a, d = head(f) if head else (0, 0)
        for n, w in (("neckLower", .3), ("head", .7)): x, y, z = q_[n]; q_[n] = (x + d * w, y, z + a * w)
        for n, w in q_.items(): turn(arm, n, w, f)
        p = arm.pose.bones["hip"]; p.location = B["hip"].matrix_local.to_3x3().inverted() @ V(shift); p.keyframe_insert("location", frame=f)
    if LINES:                                  # the cords follow the finished movement of the head
        sc = bpy.context.scene; H = []; K = sorted(LINES)
        for f in range(1, 242): sc.frame_set(f); H.append(np.array(arm.pose.bones["head"].matrix))
        shape, M = cords.swing([LINES[c] for c in K], H, np.array(B["head"].matrix_local)); SWUNG[name] = shape, M
        for f in range(1, 242, 2):
            for c, x in zip(K, shape[f - 1]):
                for i, (m, r0) in enumerate(zip(cords.frames(x, M[f - 1][:3, 0]), cords.frames(LINES[c], (1, 0, 0)))):
                    b = B[f"{c}_{i}"]; d = (B["head"].matrix_local.inverted() @ b.matrix_local).inverted() @ Matrix(H[f - 1]).inverted() @ Matrix(m @ np.linalg.inv(r0)) @ b.matrix_local; r = d.to_quaternion(); p = arm.pose.bones[b.name]; p.rotation_mode = "QUATERNION"
                    if b.name in last and last[b.name].dot(r) < 0: r.negate()
                    last[b.name] = r.copy(); p.rotation_quaternion = r; p.location = d.to_translation(); p.keyframe_insert("rotation_quaternion", frame=f); p.keyframe_insert("location", frame=f)
        for j, c in enumerate(K): q = np.array([(x[j] - m[:3, 3]) @ m[:3, :3] - LINES[c] for x, m in zip(shape, M)]); print("SWING", name, c, "against the head up to", round(float(np.linalg.norm(q, axis=2).max()) * 1000, 1), "mm; from side to side", np.round(np.ptp(q, axis=0).max(0) * 1000, 1), "mm; loop closes to", round(float(np.linalg.norm(shape[0][j] - shape[-1][j], axis=1).max()) * 1000, 2), "mm")
    ad = arm.animation_data; a, s = ad.action, ad.action_slot; a.name = name; ad.action = None; t = ad.nla_tracks.new(); t.name = name; q = t.strips.new(name, 1, a); t.mute = name != "Work"
    if q.action_slot is None: q.action_slot = s
    for p in arm.pose.bones: p.matrix_basis = Matrix.Identity(4)
