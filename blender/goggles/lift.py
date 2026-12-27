"""Pushing the goggles up on the forehead, like ski goggles: the front goes out, up and tips back against the headgear, the arms fold down at their
hinges as far as the headgear lets them (the strap pulls them up against it), the strap stretches like a rubber band (rubber.py), and the foam gives way where the headgear presses into it.

place(u): u = 0 worn .. 1 pushed up.  Body metres, wearer faces -y."""
import math
import bpy
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

CENTRE, HINGE = V((0, -.145, 1.465)), V((.095, -.136, 1.472))
UP, OUT, TIP, FOLD, SWING = .078, .028, -12, -50, .05          # m, m, deg, deg, m: extra way out in the middle of the movement
STRAP = (-.026, .045)                                            # y where the strap leaves the arm .. where it lies still
SOFT = ("GOG_Cushion", "GOG_Seal")


def ease(u): u = min(1, max(0, u)); return u * u * (3 - 2 * u)


def place(u):
    """Matrices of the front and of the left and right arm."""
    a = ease(u); d = OUT * ease(u * 1.6) + SWING * math.sin(math.pi * min(1, max(0, u))) ** 2; rx = lambda q: Matrix.Rotation(math.radians(q), 4, "X")
    F = Matrix.Translation(CENTRE + V((0, -d, UP * a))) @ rx(TIP * a) @ Matrix.Translation(-CENTRE); out = [F]
    for s in (1, -1): h = V((s * HINGE.x, HINGE.y, HINGE.z)); out.append(Matrix.Translation(F @ h) @ rx(FOLD * a) @ Matrix.Translation(-h))
    return out


def part(name):
    """0 front, 1 left arm, 2 right arm, 3 strap, 4 stays on the head"""
    if name.startswith(("GOG_Strap",)): return 3
    if name.startswith("GOG_Slider"): return 4
    return 0 if not name.startswith(("GOG_Arm", "GOG_Speaker")) else 1 if "_L" in name else 2


def follow(y): return 1 - ease((y - STRAP[0]) / (STRAP[1] - STRAP[0]))          # how far a point of the strap goes with the arm


def squash(o, tree, M=None):
    """Where the foam's vertices go (in the worn position) so that, pushed up, they lie on the headgear instead of in it."""
    M = M or o.matrix_world; X = place(1)[0]; I = X.inverted(); f = X.to_3x3() @ V((0, -1, 0)); out = []; most = 0
    for v in o.data.vertices:
        p = M @ v.co; q = X @ p; at = q.copy(); go = 0.
        for _ in range(12):
            h, n, i, d = tree.ray_cast(at, f, .12 - go)
            if h is None: break
            step = (h - at).length + 1e-5; at = h + f * 1e-5; go += step
            if n.dot(f) > 0: q = at + f * .001
        r = I @ q; r.y = max(r.y, min(p.y, -.1445)); most = max(most, (r - p).length); out.append(r)
    return out, most


def tree(objs):
    v, f = [], []
    for o in objs: k = len(v); v += [o.matrix_world @ q.co for q in o.data.vertices]; f += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f)


def clip(objs, headgear, height):
    """Shape keys for a film: eleven steps of apply(), played by height = [u per frame from frame 1]."""
    keep = {o: [v.co.copy() for v in o.data.vertices] for o in objs}; S = None; keys = {}
    for i in range(11):
        S = apply(objs, headgear, i / 10, S)
        for o in objs:
            keys.setdefault(o, []).append([v.co.copy() for v in o.data.vertices])
            for v, c in zip(o.data.vertices, keep[o]): v.co = c
    for o, K in keys.items():
        o.shape_key_add(name="Basis")
        for i, co in enumerate(K[1:], 1):
            k = o.shape_key_add(name=f"Up_{i:02d}")
            for d, c in zip(k.data, co): d.co = c
            for f, u in enumerate(height, 1): k.value = max(0, 1 - abs(u * 10 - i)); k.keyframe_insert("value", frame=f)


def apply(objs, headgear, u=1., S=None):
    """Move the meshes themselves (for pictures).  All objects in body metres."""
    import rubber
    X = place(u); t = tree(headgear); band = next(o for o in objs if o.name == "GOG_Strap"); S = S or rubber.solve([band.matrix_world @ v.co for v in band.data.vertices], t); now = min(S, key=lambda s: abs(s[0] - u))
    for o in objs:
        k = part(o.name); M = o.matrix_world.copy(); N = M.inverted(); new, _ = (rubber.bend([M @ v.co for v in o.data.vertices], now, S[0]), 0) if k > 2 else squash(o, t) if o.name.startswith(SOFT) and u == 1 else ([M @ v.co for v in o.data.vertices], 0)
        for v, p in zip(o.data.vertices, new):
            if k < 3: p = X[k] @ p
            v.co = N @ p
        o.data.update()
    return S
