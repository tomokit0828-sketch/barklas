"""Wearable harness fitted to a 170 cm body.

Body space is centimetres: x = sideways, y = forwards from the back pads, z = up from the shoulder top.
"""
import math
from mathutils import Vector as V

CM = 7.5                     # 1 Blender unit = 7.5 cm
CX, PAD_Y, SHOULDER_Z = -.1, 2.0, 7.6
MID = 10.8                   # body centre in front of the pads

# (kind, a, b/radii, r)   ellipsoid: centre, radii      capsule: end a, end b, radius
TORSO = [("ell", (0, MID, -19), (16.2, 10.8, 21)), ("ell", (0, MID, -36), (14, 9.5, 19)), ("ell", (0, MID, -50), (16.5, 10.8, 13.5)),
         ("cap", (-17, MID, -5.5), (17, MID, -5.5), 5.2), ("cap", (0, MID + 1, -3), (0, MID + 2, 9), 5.7), ("ell", (0, MID + 3.5, 19.5), (7.7, 9.5, 11.5))]
LIMBS = [q for s in (-1, 1) for q in (("cap", (s * 19.5, MID, -5.5), (s * 23.5, MID, -34), 4.0), ("cap", (s * 23.5, MID, -34), (s * 24, MID + 7, -58), 3.2),
                                      ("cap", (s * 8.5, MID, -54), (s * 9, MID, -92), 7.0), ("cap", (s * 9, MID, -92), (s * 9, MID, -135), 4.5))]


def world(p): return V((CX + p[0] / CM, PAD_Y + p[1] / CM, SHOULDER_Z + p[2] / CM))
def local(w): return V(((w[0] - CX) * CM, (w[1] - PAD_Y) * CM, (w[2] - SHOULDER_Z) * CM))


def sd(p, parts=TORSO):
    """Approximate signed distance (cm) to the body; negative = inside."""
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
        T = tangents(P, False); N = [normal(p) for p in P]; sd_ = [t.cross(n).normalized() for t, n in zip(T, N)]
        W = [w / CM for w in width] if isinstance(width, list) else width / CM
        ribbon(name, [world(p + n * off) for p, n in zip(P, N)], sd_, W, thick / CM, mat, bevel=.02 if thick > .8 else .006)
        if stitch:
            for q in (-1, 1): stitches(f"{name}_Stitch{'LR'[q > 0]}", [world(p + n * (off + thick / 2 + .04) + s * q * stitch) for p, n, s in zip(P, N, sd_)], .09, .011)

    def buckle(name, p, n, along, w, h, mat):
        from mathutils import Matrix
        n = n.normalized(); x = (along - n * along.dot(n)).normalized(); R = Matrix((x, n.cross(x), n)).transposed()
        box(name, (w / CM, h / CM, 1.1 / CM), world(p + n * .7), mat, .03, 3, rot=R)

    sternum = []
    for s in (-1, 1):
        L = "LR"[s > 0]
        G = smooth([(s * 8.5, -2.5, -7.2), (s * 8.6, .8, -5), (s * 9, 5, 0), (s * 9.2, 10.8, 1.5), (s * 9.5, 17, -1.5), (s * 10, 21, -7), (s * 10.5, 23, -14), (s * 12, 22, -21), (s * 14.5, 17.5, -27)], 7)
        P = drape(G, 1.0, 12)
        k = len(P); w = [6.6 if i < k * .8 else 6.6 - 3 * (i / (k - 1) - .8) / .2 for i in range(k)]
        strap(f"Shoulder_Pad_{L}", P, w, 1.5, "Canvas", 0, 2.7)
        strap(f"Shoulder_Webbing_{L}", P[3:], 2.6, .3, "Canvas_Strap", .9)
        e = P[-1]
        Q = drape(smooth([tuple(e), (s * 16.3, 11.5, -31), (s * 17, 5, -35), (s * 20.2, -.2, -39), (s * 21.7, -5.2, -42)], 8), .6, 6)
        strap(f"Shoulder_Lower_{L}", Q, 2.4, .3, "Canvas_Strap", .1)
        buckle(f"Shoulder_Adjuster_{L}", P[-2], grad(P[-2]), P[-1] - P[-3], 3.4, 4.0, "Metal_Dark")
        # load lifter: shoulder crest to the upper crossbar
        i = min(range(k), key=lambda q: abs(P[q].y - 9)); a = P[i] + grad(P[i]) * 1.0; b = local((CX + s * 1.25, 1.27, 8.62))
        ribbon(f"Load_Lifter_{L}", [world(a.lerp(b, t / 6)) for t in range(7)], (1, 0, 0), 2.0 / CM, .3 / CM, "Canvas_Strap", bevel=.006)
        i = min(range(k), key=lambda q: abs(P[q].z + 13) + (99 if P[q].y < 12 else 0)); sternum.append(P[i] + grad(P[i]) * 1.1)
    a, b = sternum
    P = drape([a.lerp(b, t / 24) for t in range(25)], .8, 4)
    strap("Sternum_Strap", P, 2.2, .3, "Canvas_Strap")
    buckle("Sternum_Buckle", P[12], grad(P[12]), V((1, 0, 0)), 5.2, 3.4, "Metal_Dark")
    # hip belt, resting on the hip bones
    z = -42; G = []
    flat = lambda p: V((p.x / 16.5 ** 2, (p.y - MID) / 10.8 ** 2, 0)).normalized()      # belt stands upright
    for i in range(61):
        a = math.radians(-128 + 256 * i / 60); G.append(V((18.5 * math.sin(a), MID + 12.5 * math.cos(a), z - 1.5 * math.cos(a))))
    G = [V((-20.5, -1.5, z))] + G + [V((20.5, -1.5, z))]
    P = drape(G, 1.7, 14, (.14, .86)); k = len(P); c = k // 3
    w = lambda i: 8.5 if i < c - 6 else 8.5 - 4 * (i - c + 6) / 6
    A, B = P[:c + 1], P[k - c - 1:]
    strap("Hip_Pad_L", A, [w(i) for i in range(len(A))], 1.7, "Canvas", 0, 1.9, flat)
    strap("Hip_Pad_R", B, [w(len(B) - 1 - i) for i in range(len(B))], 1.7, "Canvas", 0, 1.9, flat)
    strap("Hip_Webbing", P[4:-4], 3.6, .3, "Canvas_Strap", 1.0, 0, flat)
    m = k // 2; buckle("Hip_Buckle", P[m] + flat(P[m]) * 1.0, flat(P[m]), V((1, 0, 0)), 8.0, 5.2, "Paint_Body")
