"""RTFKT-edition parts. build.py calls these with its own helpers injected via setup()."""
import json, math, os
from mathutils import Matrix, Vector as V
from mathutils.geometry import delaunay_2d_cdt
pi = math.pi
PIVOTS = []                 # (blade id, side, hinge point, fold-back yaw) for motion.py
# logo bolt with every point rounded to a ~2 mm radius
BLADE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blade_outline.json")))


def setup(ns):
    globals().update({k: ns[k] for k in ("add", "box", "prism", "frame", "tube", "lathe", "ribbon", "fillet", "smooth", "rrect", "screw",
                                         "group", "XF", "LOGO", "bmesh", "inside", "logo", "CZ", "CY", "CR", "FY", "TL", "TR")})


# ------------------------------------------------------------ solid lightning bolt
def bolt(name, M, size, thick, mat, flip=False, cell=.016, rim=.006, outline=None):
    """Logo bolt as a ridged blade: thickness grows with distance from the outline."""
    P = [V((u, v, 0)) for u, v in outline or LOGO[0]]
    mid = V((0, sum(p.y for p in P) / len(P), 0)); mid.y = (max(p.y for p in P) + min(p.y for p in P)) / 2
    P = [p - mid for p in P]

    def dist(p):
        d = 9.
        for a, b in zip(P, P[1:] + P[:1]):
            e = b - a; t = max(0, min(1, (p - a).dot(e) / max(1e-12, e.length_squared))); d = min(d, (p - a - e * t).length)
        return d

    # evenly spaced outline + hexagonal interior points -> well-shaped triangles
    rim_pts = []
    for a, b in zip(P, P[1:] + P[:1]):
        k = max(1, round((b - a).length / cell)); rim_pts += [a.lerp(b, q / k) for q in range(k)]
    m = len(rim_pts); pts = [p.xy for p in rim_pts]
    for r in range(-60, 60):
        for q in range(-60, 60):
            p = V(((q + .5 * (r % 2)) * cell, r * cell * .866, 0))
            if abs(p.x) < .5 and abs(p.y) < .3 and inside(p, P) and dist(p) > cell * .55: pts.append(p.xy)
    co, _, tri, *_ = delaunay_2d_cdt(pts, [], [list(range(m))], 1, 1e-6)
    bm = bmesh.new(); vs = [bm.verts.new((*c, 0)) for c in co]
    for t in tri: bm.faces.new([vs[k] for k in t])
    bm.verts.index_update()
    n = len(bm.verts); D = [min(1, dist(v.co) / .085) for v in bm.verts]; out = []
    D = [1 - (1 - d) ** 1.7 for d in D]
    nb = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]; edge = [v.is_boundary for v in bm.verts]
    for _ in range(14):                     # relax the crease so chrome reflects cleanly
        D = [0. if edge[i] else .4 * D[i] + .6 * sum(D[j] for j in nb[i]) / len(nb[i]) for i in range(n)]
    for sg in (1, -1):
        for v, d in zip(bm.verts, D):
            h = rim + thick * d
            out.append(M @ V(((-1 if flip else 1) * v.co.x * size, v.co.y * size, sg * h * size)))
    fs = [[v.index + n * t for v in f.verts] for t in (0, 1) for f in bm.faces]
    fs += [(e.verts[0].index, e.verts[1].index, e.verts[1].index + n, e.verts[0].index + n) for e in bm.edges if e.is_boundary]
    bm.free()
    return add(name, out, fs, mat, sharp=60)


# ------------------------------------------------------------ VOID vial
def loft(name, secs, mat, bevel=.012):
    """Stack of chamfered octagons [(z, half width, front-face half width)]."""
    vs, fs = [], []
    for z, w, c in secs:
        vs += [(c, -w, z), (w, -c, z), (w, c, z), (c, w, z), (-c, w, z), (-w, c, z), (-w, -c, z), (-c, -w, z)]
    for i in range(len(secs) - 1):
        fs += [(i * 8 + k, i * 8 + (k + 1) % 8, i * 8 + 8 + (k + 1) % 8, i * 8 + 8 + k) for k in range(8)]
    fs += [tuple(range(8)), tuple(range(len(vs) - 8, len(vs)))]
    return add(name, vs, fs, mat, bevel)


def vial(tag, origin, H):
    base = XF[0]; XF[0] = Matrix.Translation(origin) @ Matrix.Scale(H, 4)
    b = .012 / H * 1.2
    loft(f"{tag}_Base", [(0, .125, .068), (.02, .142, .076), (.13, .142, .076), (.158, .122, .068), (.158, .1, .06)], "Paint_Body", .012)
    loft(f"{tag}_Body", [(.15, .107, .076), (.74, .107, .076)], "Metal_Dark", .01)
    loft(f"{tag}_Head", [(.735, .1, .07), (.745, .118, .08), (.775, .153, .095), (.795, .156, .1), (.81, .167, .102), (.935, .167, .102),
                         (.968, .125, .1), (.982, .085, .07), (1., .07, .06)], "Paint_Body", .014)
    N = XF[0]; XF[0] = N @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))    # x, z, outwards
    a, z0, z1, y = .062, .185, .71, .1105
    add(f"{tag}_Panel", [(-a, z0, y), (a, z0, y), (a, z1, y), (-a, z1, y)], [(0, 1, 2, 3)], "Vial_Panel", uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    frame(f"{tag}_Panel_Frame", rrect(.15, .555, .018, 0, .4475), rrect(.124, .525, .012, 0, .4475), .104, .12, "Metal_Fin", .008)
    prism(f"{tag}_Slot", [(-.021, .975 - .02), (.021, .975 - .02), (.017, .868), (-.017, .868)], .15, .176, "Glow", .006)
    c = (0, .802)
    prism(f"{tag}_Chevron", [(0, c[1] - .013), (.041, .827), (.026, .842), (0, .816), (-.026, .842), (-.041, .827)], .16, .176, "White_Plastic", .006)
    prism(f"{tag}_Foot_Notch", rrect(.1, .032, .005, 0, .018), .125, .146, "Black", .004)
    XF[0] = base


# ------------------------------------------------------------ clone tank
def tank():
    x0, x1, R = -2.02, 1.38, 1.12
    vs, fs, uv = [], [], []; nx, na = 10, 96
    for i in range(nx + 1):
        for k in range(na + 1):
            a = 2 * pi * k / na                # 0 = back, pi = front; v rises towards the top at the front
            vs.append((x0 + (x1 - x0) * i / nx, CY + R * math.cos(a), CZ - R * math.sin(a))); uv.append((i / nx, 1 - k / na))
    fs = [(i * (na + 1) + k, i * (na + 1) + k + 1, (i + 1) * (na + 1) + k + 1, (i + 1) * (na + 1) + k) for i in range(nx) for k in range(na)]
    for q in range(len(uv)): uv[q] = (uv[q][0], 1 - uv[q][1])
    add("Tank_Fluid", vs, fs, "Tank_Fluid", uv=uv, sharp=180)
    o, X = (0, CY, CZ), (1, 0, 0)
    for nme, a, s in (("Left", x0 - .06, 1), ("Right", x1 + .06, -1)):
        XF[0] = Matrix.Identity(4)
        lathe(f"Tank_Cap_{nme}", [(a - s * .1, 1.0), (a - s * .1, 1.24), (a - s * .06, 1.27), (a + s * .08, 1.27), (a + s * .12, 1.22), (a + s * .12, 1.0)], o, X, "Paint_Body", 96, .014, True)
        for k in range(26):                     # crenellated teeth
            XF[0] = Matrix.Translation(V((a + s * .2, CY, CZ))) @ Matrix.Rotation(2 * pi * k / 26, 4, "X")
            box(f"Tank_Tooth_{nme}_{k+1:02d}", (.2, .15, .09), (0, 0, 1.17), "Paint_Body", .014)
    XF[0] = Matrix.Identity(4)
    # canisters clustered on the right end, as on the clone capsule
    lathe("Canister_Hub", [(-.1, 0), (-.1, .84), (-.04, .88), (.04, .88), (.08, .8), (.08, 0)], (3.03, CY, CZ), (1, 0, 0), "Metal_Dark", 48, .015)
    cans = []
    for i, (a, L, r, tilt) in enumerate(((.5, .85, .25, .30), (1.9, .7, .22, .34), (3.3, .8, .25, .3), (4.6, .62, .2, .36), (5.6, .72, .2, .32))):
        rad = V((0, math.cos(a), math.sin(a))); ax = (V((1, 0, 0)) + rad * tilt).normalized(); p = V((2.9, CY, CZ)) + rad * .56; cans.append((p, ax))
        lathe(f"Canister_{i+1}", [(0, r * .8), (.12, r * .8), (.14, r * 1.12), (.26, r * 1.12), (.28, r), (L - .12, r), (L - .1, r * 1.08), (L - .02, r * 1.08), (L, r * .95), (L, r * .72), (L - .06, r * .68), (L - .06, 0)],
              p, ax, "Metal_Dark" if i % 2 else "Paint_Body", 36, .01)
        lathe(f"Canister_Glow_{i+1}", [(L - .055, r * .66), (L - .045, 0)], p, ax, "Glow", 28)
    for i, a in enumerate((-1.0, -.35)):
        n = V((0, -math.cos(a), math.sin(a)))
        c = V((0, CY, CZ))
        P = [c + V((1.85, 0, 0)) + n * 1.05, c + V((1.95, 0, 0)) + n * 1.36, c + V((2.35, 0, 0)) + n * 1.5, c + V((2.8, 0, 0)) + n * 1.38, c + V((2.92, 0, 0)) + n * 1.12]
        tube(f"Tank_Hose_{i+1}", smooth(P, 10), .075, "Hose_Violet" if i else "Rubber", 14)
        for j in (1, 3): lathe(f"Tank_Hose_Ring_{i+1}{'AB'[j > 1]}", [(-.05, .078), (-.05, .1), (.05, .1), (.05, .078)], P[j], P[j + 1 if j < 4 else j] - P[j - 1], "Chrome", 20, 0, True)
    return cans


# ------------------------------------------------------------ chrome spine and blades
def spine():
    group("Mech_Spine")
    sx, sy = -.1, 1.36; n = 9        # sunk in the channel between the back pads
    zs = [8.05 - i * .72 for i in range(n)]
    lathe("Spine_Cord", [(1.6, 0), (1.6, .16), (8.3, .22), (8.3, 0)], (sx, sy, 0), (0, 0, 1), "Rubber", 28)
    for i, z in enumerate(zs):
        k = 1 - .045 * i; r = .33 * k; h = .22 * k
        lathe(f"Vertebra_{i+1}", [(-h, r * .7), (-h, r), (-h * .75, r * 1.05), (-h * .3, r * .84), (h * .3, r * .84), (h * .75, r * 1.05), (h, r), (h, r * .7)], (sx, sy, z), (0, 0, 1), "Chrome", 40, .008)
        for s in (-1, 1):
            tube(f"Vertebra_Wing_{i+1}{'LR'[s > 0]}", [(sx + s * r * .7, sy, z), (sx + s * r * 1.05, sy - .02, z + .05), (sx + s * r * 1.3, sy - .06, z + .17)], [.13 * k, .085 * k, .06 * k], "Chrome", 16, cap_round=True)
        for q in (-1, 1): screw(f"Vertebra_Bolt_{i+1}{'AB'[q > 0]}", (sx + q * .12 * k, sy + r * .93, z), (0, 1, 0), .035, "Metal_Dark")
        if i < n - 1: lathe(f"Spine_Disc_{i+1}", [(-.09, r * .72), (-.09, r * .82), (.09, r * .82), (.09, r * .72)], (sx, sy, z - .36), (0, 0, 1), "Black", 32, .01, True)
    for s in (-1, 1):
        L = "LR"[s > 0]
        P = [(sx + s * (.41 + .035 * math.sin(k * 1.9)), sy - .05 + .04 * math.cos(k * 1.9), 8.2 - k * .42) for k in range(16)]
        tube(f"Spine_Hose_{L}", smooth(P, 6), .06, "Hose_Violet" if s > 0 else "Rubber", 12)
    tip = [(1.62, .2)]
    for i in range(5):
        z, r = 1.55 - i * .15, .23 - i * .036; tip += [(z, r), (z - .1, r * .9), (z - .1, r * .62), (z - .14, r * .62)]
    lathe("Spine_Tip", tip[::-1][0:0] + [(.72, 0)] + tip[::-1], (sx, sy, 0), (0, 0, 1), "Chrome", 36)
    # blades ride on the frame rails, folded up and away from the wearer's arms
    for i, z in enumerate((7.7, 6.2, 4.7)):
        size = 2.4 - .25 * i
        for s in (-1, 1):
            L = "LR"[s > 0]; rail = TL if s < 0 else TR
            root = V((rail, FY - .04, z)); PIVOTS.append((f"{i+1}{L}", s, root + Matrix.Rotation(-s * math.radians(28), 3, "Z") @ V((s * .32, 0, 0)), 28)); F = Matrix.Rotation(-s * math.radians(28), 4, "Z"); o = F.to_3x3() @ V((s, 0, 0))
            lathe(f"Blade_Clamp_{i+1}{L}", [(-.16, .15), (-.16, .22), (.16, .22), (.16, .15)], (rail, FY, z), (0, 0, 1), "Metal_Dark", 30, .012)
            lathe(f"Blade_Joint_{i+1}{L}", [(-.14, 0), (-.14, .13), (-.08, .16), (.08, .16), (.14, .13), (.14, 0)], root + o * .32, o.cross(V((0, 0, 1))), "Chrome", 28, .01)
            tube(f"Blade_Arm_{i+1}{L}", [root + o * .1, root + o * .32, root + o * .46 + V((0, 0, .12))], [.09, .1, .07], "Metal_Dark", 14)
            M = (Matrix.Translation(root + o * .36) @ F @ Matrix.Rotation(-s * math.radians(33), 4, "Y") @ Matrix.Translation((s * size * .47, 0, size * .2))
                 @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
            bolt(f"Blade_{i+1}{L}", M, size, .05, "Chrome", flip=s > 0, rim=.013, outline=BLADE)
            if i < 2:
                P = [root + o * .2 + V((0, 0, -.12)), root + o * .34 + V((0, 0, -.4)), root + o * .3 + V((0, 0, -.95)), root + o * .2 + V((0, 0, -1.28))]
                tube(f"Blade_Hose_{i+1}{L}", smooth(P, 8), .05, "Hose_Violet" if i % 2 else "Rubber", 12)


# ------------------------------------------------------------ forging hammer
def hammer():
    group("Forge_Hammer")
    x, y, Z = 3.02, .45, 10.35
    lathe("Hammer_Holster", [(5.62, .15), (5.62, .2), (5.7, .24), (6.6, .24), (6.68, .2), (6.68, .15)], (x, y, 0), (0, 0, 1), "Leather_Strap", 32, .01, True)
    for i, z in enumerate((6.0, 8.3)):
        lathe(f"Hammer_Clip_{i+1}", [(-.1, .15), (-.1, .2), (.1, .2), (.1, .15)], (x, y, z), (0, 0, 1), "Metal_Bright", 28, .01, True)
        box(f"Hammer_Clip_Arm_{i+1}", (.36, .1, .14), (x - .37, y, z), "Metal_Dark", .015)
    lathe("Hammer_Handle", [(5.4, 0), (5.4, .1), (5.5, .13), (6.9, .11), (7.0, .13), (7.1, .11), (9.0, .1), (9.05, .15), (9.2, .15), (9.25, .11), (9.4, .11), (9.45, .2), (9.68, .26), (9.72, .22), (9.8, .22)], (x, y, 0), (0, 0, 1), "Metal_Dark", 32)
    lathe("Hammer_Grip", [(7.25, .1), (7.25, .14), (8.0, .145), (8.05, .13), (8.05, .1)], (x, y, 0), (0, 0, 1), "Leather_Grip", 28, 0, True)
    prism("Hammer_Head", rrect(1.05, 1.15, .22, x, Z), y - .42, y + .42, "Paint_Body", .05, "y", 3)
    prism("Hammer_Neck", rrect(1.5, .72, .05, x, Z), y - .3, y + .3, "Metal_Dark", .03, "y")
    lathe("Hammer_Face", [(.72, .2), (.72, .56), (.78, .62), (.98, .62), (1.02, .58), (1.02, 0)], (x, y, Z), (1, 0, 0), "Chrome", 8, .02)
    for i, (a, r) in enumerate(((-.66, .52), (-.8, .45), (-.94, .37))):
        lathe(f"Hammer_Heel_{i+1}", [(a - .05, 0), (a - .05, r), (a + .05, r + .03), (a + .05, 0)], (x, y, Z), (1, 0, 0), "Chrome" if i % 2 == 0 else "Metal_Dark", 8, .012)
    for nme, s in (("Front", -1), ("Back", 1)):
        lathe(f"Hammer_Emblem_{nme}", [(.4, .36), (.46, .36), (.46, .31), (.435, .31), (.435, 0)], (x, y, Z), (0, s, 0), "Metal_Dark", 48, .008)
        M = Matrix.Translation(V((x, y + s * .45, Z))) @ Matrix(((-s, 0, 0, 0), (0, 0, s, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
        bolt(f"Hammer_Bolt_{nme}", M, .56, .05, "Glow")
