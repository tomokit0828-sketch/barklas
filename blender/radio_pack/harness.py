"""Wearable harness fitted to the CloneX character (`use("clonex")`, measured surface) or to a 170 cm body (default, simple solids). Dimensions follow published load-carriage studies (see ERGONOMICS.md).

Body space is centimetres: x = sideways, y = forwards from the back pads, z = up from the shoulder top.
"""
import math, os
from mathutils import Vector as V

CM = 7.5                     # 1 Blender unit = 7.5 cm
CX, PAD_Y, SHOULDER_Z = -.1, 2.0, 7.6
MID = 10.8                   # body centre in front of the pads

# (kind, a, b/radii, r)   ellipsoid: centre, radii      capsule: end a, end b, radius
TORSO = [("ell", (0, MID, -19), (16.2, 10.8, 21)), ("ell", (0, MID, -36), (14, 9.5, 19)), ("ell", (0, MID, -50), (16.5, 10.8, 13.5)),
         ("cap", (-17, MID, -5.5), (17, MID, -5.5), 5.2), ("cap", (0, MID + 1, -3), (0, MID + 2, 9), 5.7), ("ell", (0, MID + 3.5, 19.5), (7.7, 9.5, 11.5))]
LIMBS = [q for s in (-1, 1) for q in (("cap", (s * 19.5, MID, -5.5), (s * 23.5, MID, -34), 4.0), ("cap", (s * 23.5, MID, -34), (s * 24, MID + 7, -58), 3.2),
                                      ("cap", (s * 8.5, MID, -54), (s * 9, MID, -92), 7.0), ("cap", (s * 9, MID, -92), (s * 9, MID, -135), 4.5))]


FIT, GRID, LET = "generic", None, 0.                # LET: cm the harness is let out at its adjusters to go over a coat
GUIDE, ADJUST = {}, {}                                          # shoulder strap centre lines, for the sync cables
ARM = ((19.5, MID, -5.5), (23.5, MID, -34), (24, MID + 7, -58), 4.0, 3.2)        # shoulder, elbow, hand, radii


def use(fit, let=0.):
    """Choose the wearer.  clonex: signed distance to the character's relaxed-pose surface, sampled every 1 cm (body_clonex_suit.npz: over the suit with the spine; SUIT=0 takes the plain body)."""
    global FIT, GRID, ARM, LIMBS, PAD_Y, LET
    LET = let
    if fit != "clonex": return
    import numpy as np
    d = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "body_clonex.npz" if os.environ.get("SUIT") == "0" else "body_clonex_suit.npz")); FIT, GRID = fit, (d["sd"].astype(float), [float(d[k][0]) for k in "xyz"])
    PAD_Y = 2.12                               # 9 mm more room, so the arms of this narrow body can swing past the frame
    ARM = ((11.9, 7.8, -5.7), (18.9, 6.6, -25.5), (25.5, 11.0, -46.), 4.2, 3.4)
    LIMBS = [("cap", tuple(s * v if i == 0 else v for i, v in enumerate(a)), tuple(s * v if i == 0 else v for i, v in enumerate(b)), r) for s in (-1, 1) for a, b, r in ((ARM[0], ARM[1], ARM[3]), (ARM[1], ARM[2], ARM[4]))]


def back_y(x, z):
    """Where the wearer's back begins at this spot (cm in front of the pad plane)."""
    y = -4.
    while y < 9 and sd(V((x, y, z))) > 0: y += .25
    return y


def world(p): return V((CX + p[0] / CM, PAD_Y + p[1] / CM, SHOULDER_Z + p[2] / CM))
def local(w): return V(((w[0] - CX) * CM, (w[1] - PAD_Y) * CM, (w[2] - SHOULDER_Z) * CM))


def sd(p, parts=TORSO):
    """Approximate signed distance (cm) to the body; negative = inside."""
    if GRID and parts is TORSO:
        g, o = GRID; c = [min(max(p[i] - o[i], 0), g.shape[i] - 1.001) for i in range(3)]; i, j, k = map(int, c); u, v, w = c[0] - i, c[1] - j, c[2] - k
        far = math.dist(p, [c[n] + o[n] for n in range(3)])
        return far - LET + sum(g[i + a, j + b, k + e] * (u if a else 1 - u) * (v if b else 1 - v) * (w if e else 1 - w) for a in (0, 1) for b in (0, 1) for e in (0, 1))
    best = 1e9
    for q in parts:
        if q[0] == "ell":
            d = p - V(q[1]); r = q[2]
            k0 = math.sqrt(sum((d[i] / r[i]) ** 2 for i in range(3))); k1 = math.sqrt(sum((d[i] / r[i] ** 2) ** 2 for i in range(3)))
            v = k0 * (k0 - 1) / k1 if k1 > 1e-9 else -min(r)
        else:
            a, b = V(q[1]), V(q[2]); e = b - a; t = max(0, min(1, (p - a).dot(e) / e.length_squared)); v = (p - a - e * t).length - q[3]
        best = min(best, v)
    return best


def grad(p):
    h = .2
    return V([sd(p + V([h * (i == j) for j in range(3)])) - sd(p - V([h * (i == j) for j in range(3)])) for i in range(3)]).normalized()


def drape(pts, gap, relax=30, snap=()):
    """Smooth a guide line, keeping it at least `gap` cm off the body."""
    P = [V(p) for p in pts]
    for it in range(relax):
        for i in range(1, len(P) - 1): P[i] = P[i] * .5 + (P[i - 1] + P[i + 1]) * .25
        for i in range(len(P)):
            d = sd(P[i])
            if d < gap or (snap and snap[0] <= i / len(P) <= snap[1]): P[i] = P[i] + grad(P[i]) * (gap - d)
    return P


def build(g):
    ribbon, box, tube, smooth, stitches, tangents, lathe, fillet, prism = (g[k] for k in ("ribbon", "box", "tube", "smooth", "stitches", "tangents", "lathe", "fillet", "prism"))

    def strap(name, P, width, thick, mat, off=0., stitch=0., normal=grad):
        """Ribbon lying on the body; width/thick/off in cm."""
        T = tangents(P, False); N = [normal(p) for p in P]
        for _ in range(6): N = [(N[max(0, i - 1)] + N[i] * 2 + N[min(len(N) - 1, i + 1)]).normalized() for i in range(len(N))]
        sd_ = [t.cross(n).normalized() for t, n in zip(T, N)]
        W = [w / CM for w in width] if isinstance(width, list) else width / CM
        ribbon(name, [world(p + n * off) for p, n in zip(P, N)], sd_, W, thick / CM, mat, bevel=.02 if thick > .8 else .006)
        if stitch:
            for q in (-1, 1): stitches(f"{name}_Stitch{'LR'[q > 0]}", [world(p + n * (off + thick / 2 + .04) + s * q * min(stitch, (width[i] if isinstance(width, list) else width) / 2 - .85)) for i, (p, n, s) in enumerate(zip(P, N, sd_))], .09, .011)

    def buckle(name, p, n, along, w, h, mat):
        from mathutils import Matrix
        n = n.normalized(); x = (along - n * along.dot(n)).normalized(); R = Matrix((x, n.cross(x), n)).transposed()
        box(name, (w / CM, h / CM, 1.1 / CM), world(p + n * .7), mat, .03, 3, rot=R)

    def adjuster(name, p, n, along, width, path, lift=1.):
        """Ladder lock: a frame with three bars; the webbing's spare end leaves it along `path` and ends in a pull tab."""
        from mathutils import Matrix
        n = n.normalized(); x = (along - n * along.dot(n)).normalized(); y = n.cross(x); R = Matrix((x, y, n)).transposed(); c = p + n * (lift + .35)
        for i, (dx, dy, a, b) in enumerate(((0, width / 2 + .3, 3.4, .45), (0, -width / 2 - .3, 3.4, .45), (-1.5, 0, .45, width + .8), (0, 0, .5, width + .8), (1.5, 0, .4, width + .8))):
            box(f"Adjuster_{name}_{i+1}", (a / CM, b / CM, (.55 if i != 3 else .4) / CM), world(c + x * dx + y * dy), "Metal_Dark", .012, 2, rot=R)
        N = [n if i < 1 else grad(q) for i, q in enumerate(path)]; Q = [q + m * (lift + .75 + .35 * math.sin(math.pi * i / len(path))) for i, (q, m) in enumerate(zip(path, N))]; Q = smooth([tuple(c + n * .15 - x * .3)] + [tuple(q) for q in Q[1:]], 3)
        T = tangents(Q, False); ribbon(f"Tail_{name}", [world(q) for q in Q], [(t.cross(n)).normalized() for t in T], (width - .3) / CM, .16 / CM, "Canvas_Strap", bevel=.004)
        x2 = T[-1]; y2 = n.cross(x2).normalized(); R2 = Matrix((x2, y2, x2.cross(y2))).transposed(); box(f"Tail_{name}_Tab", (1.5 / CM, (width + .1) / CM, .4 / CM), world(Q[-1]), "Paint_Body", .02, 3, rot=R2)
        ADJUST[name] = (world(c - x * 1.5 - n * .27), R, (Q[len(Q) // 2] - Q[0]).normalized())

    def slack(name, P, width, thick, off):
        """Second shape of a strap: let out, it bows away from the body."""
        import bpy
        k = len(P) - 1; strap("_tmp", [p + grad(p) * 1.5 * math.sin(math.pi * i / k) for i, p in enumerate(P)], width, thick, "Canvas_Strap", off); t, o = bpy.data.objects["_tmp"], bpy.data.objects[name]
        o.shape_key_add(name="Basis"); q = o.shape_key_add(name="Slack")
        for a, b in zip(q.data, t.data.vertices): a.co = b.co + t.location - o.location
        bpy.data.objects.remove(t)

    slim = FIT == "clonex"; sternum = []
    for s in (-1, 1):
        L = "LR"[s > 0]
        G = smooth([(s * 9.5, -2.5, -7.2), (s * 9.7, .8, -5), (s * 10.1, 5, 0), (s * 10.3, 10.8, 1.5), (s * 10.5, 17, -1.5), (s * 10.7, 20.5, -7), (s * 11.3, 21, -13.5), (s * 12.6, 18.7, -20.5)], 7)
        P = drape(G, 1.0, 12)
        if slim: P = drape(smooth([(s * x, y, z) for x, y, z in ((8., -1.6, -9), (8.1, -.6, -4.5), (8.2, 3, .6), (8.3, 8, 1.6), (8.5, 13, -1), (8.8, 18, -7), (9.4, 21, -13), (10.6, 20, -19.5))], 7), 1.3, 12, (.12, 1))
        GUIDE[L] = P
        k = len(P); w = [8.3 if i < k * .8 else 8.3 - 4.3 * (i / (k - 1) - .8) / .2 for i in range(k)]     # 8 cm: lowest shoulder pressure
        strap(f"Shoulder_Pad_{L}", P, w, 1.5, "Canvas", 0, 3.3)
        strap(f"Shoulder_Stiffener_{L}", P[2:-3], 5.6, .15, "PE_Sheet" if "PE_Sheet" in g["MAT"] else "Black", .83)      # stiff layer over the soft pad spreads the load
        strap(f"Shoulder_Webbing_{L}", P[3:], 2.6, .3, "Canvas_Strap", 1.06)
        e = P[-1]
        Q = drape(smooth([tuple(e), tuple(e.lerp(V((s * 16.6, 7.7, -39.5)), .5) + V((s * 1.2, 0, 0))), (s * 16.6, 7.7, -39.5)], 12), .6, 4)   # meets the belt just behind the body midline
        if slim: Q = drape(smooth([tuple(e), tuple(e.lerp(V((s * 14.4, 9, -37)), .5) + V((s * .8, 0, 0))), (s * 14.4, 9, -37)], 12), .6, 4)
        strap(f"Shoulder_Lower_{L}", Q, 2.4, .3, "Canvas_Strap", .1)
        if slim:                                # length adjusters: ladder locks with the spare webbing hanging out of them
            slack(f"Shoulder_Lower_{L}", Q, 2.4, .3, .1)
            adjuster(f"Shoulder_{L}", P[-2], grad(P[-2]), P[-1] - P[-3], 2.4, drape([P[-1] + V((-s * .6, .5, -1.2 * j)) for j in range(10)], 1.5, 3))
        else: buckle(f"Shoulder_Adjuster_{L}", P[-2], grad(P[-2]), P[-1] - P[-3], 3.4, 4.0, "Metal_Dark")
        # lateral stay: carries pack weight from the frame rail straight to the hip belt
        R_ = smooth([(s * 21.6, -4.1, -15), (s * 19.8, -3.2, -22), (s * 17.3, 1.2, -32), (s * 16.8, 6.4, -40.2)] if not slim else [(s * 21.6, -4.1, -15), (s * 18.2, -4.6, -22), (s * 14.6, -2.2, -31), (s * 15.2, 6.6, -37.6)], 10)
        tube(f"Stay_Rod_{L}", [world(q) for q in R_], .055, "Chrome" if "Chrome" in g["MAT"] else "Metal_Bright", 14)
        lathe(f"Stay_Clamp_{L}", [(-.13, .15), (-.13, .21), (.13, .21), (.13, .15)], world((s * 21.6, -4.1, -15)), (0, 0, 1), "Metal_Dark", 28, .012)
        lathe(f"Stay_Pivot_{L}", [(-.1, 0), (-.1, .15), (-.06, .19), (.06, .19), (.1, .15), (.1, 0)], world((s * 15.4, 7, -37.8) if slim else (s * 17, 6.8, -40.4)), (1, 0, 0), "Metal_Bright", 30, .012)
        # load lifter: shoulder crest to the upper crossbar
        i = min(range(k), key=lambda q: abs(P[q].y - 9)); a = P[i] + grad(P[i]) * 1.0; b = local((CX + s * 1.25, 1.5, 8.62))
        ribbon(f"Load_Lifter_{L}", [world(a.lerp(b, t / 6)) for t in range(7)], (1, 0, 0), 2.0 / CM, .3 / CM, "Canvas_Strap", bevel=.006)
        if slim: adjuster(f"Lifter_{L}", P[i], grad(P[i]), P[i + 2] - P[i], 2.0, P[i + 1:i + 9], 1.5)
        i = min(range(k), key=lambda q: abs(P[q].z + 13) + (99 if P[q].y < 12 else 0)); sternum.append(P[i] + grad(P[i]) * 1.1)
    a, b = sternum
    P = drape([a.lerp(b, t / 24) for t in range(25)], 1.4 if slim else .8, 4)
    if not slim: strap("Sternum_Strap", P, 2.2, .3, "Canvas_Strap"); buckle("Sternum_Buckle", P[12], grad(P[12]), V((1, 0, 0)), 5.2, 3.4, "Metal_Dark")
    else:                                   # two-clip buckle; its steel bar is the strap's length adjuster
        import maker
        from mathutils import Matrix
        S = [0.]
        for p, q in zip(P, P[1:]): S.append(S[-1] + (q - p).length)
        def at(u):                          # point and normal u cm from the middle, along the strap
            t = min(max(u + S[-1] / 2, 0), S[-1]); i = max(1, next(j for j, v in enumerate(S) if v >= t - 1e-9)); p = P[i - 1].lerp(P[i], (t - S[i - 1]) / (S[i] - S[i - 1])); return p, grad(p)
        m, n = at(0); n = V((0, n.y, n.z)).normalized(); x = V((1, 0, 0)); y = n.cross(x); R = Matrix((x, y, n)).transposed(); K = 1 / 68      # cm per pixel of the reference
        maker.cobra(g, "Sternum_Buckle", Matrix.Translation(world(m + n * .1)) @ R.to_4x4(), K / CM); E_ = S[-1] / 2; line = lambda a, b, n_=14: [a + (b - a) * i / n_ for i in range(n_ + 1)]
        def web(name, us, off, mat="Canvas_Strap"):
            q = [at(u) for u in us]; Q = [p + (m_ if abs(u) > 3 else n) * h for (p, m_), u, h in zip(q, us, off)]; T_ = tangents(Q, False); ribbon(name, [world(p) for p in Q], [V((0, y.y, y.z))] * len(Q), 3.3 / CM, .16 / CM, mat, bevel=.004)
        fold = lambda u: .2 + .75 * max(0, min(1, (3.9 - abs(u)) / 1.0))                       # the webbing rises over the buckle's outer bar
        web("Sternum_Strap", line(2.15, E_), [.0 + .0 * i for i in range(15)]); web("Sternum_Strap_Fold", line(2.1, 5.6, 20), [.25 if u < 2.2 else fold(u) for u in line(2.1, 5.6, 20)])
        web("Sternum_Strap_L", line(-1.5, -E_), [0.] * 15); r_ = [world(m + n * .5 + x * -1.412 + y * v) for v in (-2.12, 2.12)]
        tube("Adjuster_Sternum_1", r_, .2 / CM, "Metal_Bright", 16); us = line(-1.1, -6.2, 26); web("Tail_Sternum", us, [.35 + .5 * math.exp(-((u + 1.41) / .34) ** 2) if u > -1.85 else .02 + .3 for u in us])
        ADJUST["Sternum"] = (world(m + n * .5 + x * -1.412), R, V((-1, 0, 0)))
    # hip belt, resting on the hip bones
    z = -39 if slim else -42; G = []; rx, ry = (13.2, 9.8) if slim else (16.5, 10.8)
    flat = lambda p: V((p.x / rx ** 2, (p.y - MID) / ry ** 2, 0)).normalized()      # belt stands upright
    for i in range(61):
        a = math.radians(-128 + 256 * i / 60); G.append(V(((rx + 2) * math.sin(a), MID + (ry + 1.7) * math.cos(a), z - 1.5 * math.cos(a))))
    G = [V((-(rx + 4.5), -2.5, z))] + G + [V((rx + 4.5, -2.5, z))]
    P = drape(G, 1.7, 14, (.14, .86)); k = len(P); c = k // 3
    w = lambda i: 10. if i < c - 6 else 10 - 5.5 * (i - c + 6) / 6
    A, B = P[:c + 1], P[k - c - 1:]
    strap("Hip_Pad_L", A, [w(i) for i in range(len(A))], 1.7, "Canvas", 0, 2.1, flat)
    strap("Hip_Pad_R", B, [w(len(B) - 1 - i) for i in range(len(B))], 1.7, "Canvas", 0, 2.1, flat)
    if slim:                                    # past the pads the webbing and buckle lie on the body itself
        ease = lambda i: min(1, max(0, (min(i, k - 1 - i) - c + 2) / 5)); P = [p - flat(p) * 2.1 * ease(i) for i, p in enumerate(P)]
        P = [p + flat(p) * max(0, .05 - sd(p)) for p in P]       # the webbing is laid 1 cm outside this line
    strap("Hip_Webbing", P[4:-4], 3.6, .3, "Canvas_Strap", 1.0, 0, flat)
    m = k // 2; buckle("Hip_Buckle", P[m] + flat(P[m]) * 1.0, flat(P[m]), V((1, 0, 0)), 8.0, 5.2, "Paint_Body")
    if slim:                                    # one each side of the hip buckle, tails running back along the belt
        for L, j, st in (("R", m + 9, 1), ("L", m - 9, -1)):
            F = [P[j + st * i] + flat(P[j + st * i]) * 1.0 for i in range(9)]; adjuster(f"Hip_{L}", F[0], flat(F[0]), F[2] - F[0], 3.6, F, .4)
