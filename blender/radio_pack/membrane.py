"""Translucent membrane cover on the front of the bag: four inflated cells over a Y-shaped skeleton,
held by a four-way webbing harness with a central quick-release hub."""
import math
from mathutils import Matrix, Vector as V, noise
from mathutils.geometry import delaunay_2d_cdt

BULGE, ARMS = .34, []                        # rise of a cell's middle on a full breath; skeleton arms (name, tip, node)
PLATE, HUB = -1.47, (-.03, 3.8)             # front face of the back plate (y); hub centre (x, z)
RISE, WALL = .30, .42                       # cell height and how far in from the seam it takes to reach it
UP = [(-2.2, 5.0), (-1.85, 5.38), (-1.15, 5.38), (-.55, 5.08), (-.24, 5.02), (-.24, 4.3), (-.45, 4.12), (-2.2, 4.58)]
LOW = [(-2.2, 4.12), (-.62, 3.66), (-.24, 3.3), (-.24, 2.55), (-.5, 2.28), (-1.9, 2.28), (-2.2, 2.55)]
# per cell: outline, skeleton node, skeleton arm ends, grommets, slot (centre, angle), weld line, logo
CELLS = {"Upper": (UP, (-.95, 4.72), [(-1.85, 5.12), (-.42, 4.72), (-1.0, 4.42)], [(-2.05, 4.75), (-1.75, 4.61), (-.42, 4.42), (-.42, 4.92), (-1.2, 5.24)], ((-1.62, 5.1), -40),
                   [(-2.1, 5.0), (-1.75, 4.88), (-1.5, 4.7), (-1.42, 4.42)]),
         "Lower": (LOW, (-.85, 2.98), [(-1.9, 2.5), (-.42, 2.98), (-.85, 3.62)], [(-2.05, 3.9), (-.98, 3.62), (-.42, 3.2), (-.42, 2.6), (-2.05, 2.95)], ((-1.45, 2.47), 0),
                   [(-1.72, 3.94), (-1.72, 3.3), (-1.8, 2.95), (-2.14, 2.75)])}


def build(g):
    add, prism, lathe, tube, ribbon, fillet, smooth, box, stitches, logo, inside, rrect, bmesh = (g[k] for k in
        ("add", "prism", "lathe", "tube", "ribbon", "fillet", "smooth", "box", "stitches", "logo", "inside", "rrect", "bmesh"))
    out = (0, -1, 0)

    def flat(name, poly, a, b, mat, bevel=.012):
        """Extrude an (x, z) outline from depth a to b in front of the plate."""
        return prism(name, [V((x, z)) for x, z in poly], PLATE - b, PLATE - a, mat, bevel, "y")

    def capsule(a, b, r, n=10):
        a, b = V(a), V(b); t = math.atan2(b.y - a.y, b.x - a.x)
        return [(c.x + r * math.cos(t + s + math.pi * k / n), c.y + r * math.sin(t + s + math.pi * k / n)) for c, s in ((b, -math.pi / 2), (a, math.pi / 2)) for k in range(n + 1)]

    o = [(-2.32, 4.95), (-1.92, 5.48), (-1.1, 5.48), (-.5, 5.2), (.44, 5.2), (1.04, 5.48), (1.86, 5.48), (2.26, 4.95), (2.26, 2.5), (1.95, 2.18), (-2.01, 2.18), (-2.32, 2.5)]
    flat("Cover_Plate", [p.to_2d() for p in fillet([V((x, z, 0)) for x, z in o], .16, 6, True)], -.05, 0, "Carbon", .015)

    for cell, (line, node, ends, grom, slot, weld) in CELLS.items():
        for L, s in (("L", 1), ("R", -1)):
            tag = f"{cell}_{L}"; mir = lambda p: V((HUB[0] + s * (p[0] - HUB[0]), p[1]))
            P = [p.to_2d() for p in fillet([mir(p).to_3d() for p in line], .2, 7, True)]
            if s < 0: P = P[::-1]
            seg = list(zip(P, P[1:] + P[:1])); pins = [mir(p) for p in grom]

            def edge(p):
                d = 9.
                for a, b in seg:
                    e = b - a; t = max(0, min(1, (p - a).dot(e) / max(1e-12, e.length_squared))); d = min(d, (p - a - e * t).length)
                return d

            def height(p):
                q = min(1, edge(p) / WALL); h = RISE * math.sqrt(max(0, 1 - (1 - q) ** 2))
                h += .035 * noise.noise(V((p.x * 6, p.y * 6, s))) * (1 - q) * min(1, q * 6)        # puckers beside the weld
                for c in pins: h -= (h - .09) * math.exp(-((p - c).length / .12) ** 2) if h > .09 else 0
                return .02 + max(0, h)

            at = lambda p, off=0.: V((p[0], PLATE - height(V((p[0], p[1]))) - off, p[1]))
            rim = []
            for a, b in seg:
                k = max(1, round((b - a).length / .05)); rim += [a.lerp(b, i / k) for i in range(k)]
            pts = list(rim)
            for j in range(80):
                for i in range(60):
                    p = V((-2.4 + (i + .5 * (j % 2)) * .055 * 1.5, 2.2 + j * .0475))
                    if inside(p, P) and edge(p) > .03: pts.append(p)
            co, _, tri, *_ = delaunay_2d_cdt(pts, [], [list(range(len(rim)))], 1, 1e-6)
            bm = bmesh.new(); bv = [bm.verts.new((*c, 0)) for c in co]
            for t in tri: bm.faces.new([bv[i] for i in t])
            n = len(bv); bm.verts.index_update()
            vs = [at(c) for c in co] + [at(c, .014) for c in co]
            fs = [[v.index + n * k for v in f.verts] for k in (0, 1) for f in bm.faces]
            fs += [(e.verts[0].index, e.verts[1].index, e.verts[1].index + n, e.verts[0].index + n) for e in bm.edges if e.is_boundary]
            # pressurised membrane clamped at the seam: tension * laplacian(w) = -pressure, solved on the triangles
            nb = [[(e.other_vert(v).index, 1 / e.calc_length()) for e in v.link_edges] for v in bm.verts]; free = [not v.is_boundary for v in bm.verts]; w = [0.] * n
            for _ in range(500):
                for i in range(n):
                    if free[i]: w[i] += 1.7 * ((sum(k * w[j] for j, k in nb[i]) + .01) / sum(k for _, k in nb[i]) - w[i])       # over-relaxed Gauss-Seidel
            top = max(w); skin = add(f"Membrane_{tag}", vs, fs, "Membrane", sharp=80); bm.free()
            skin.shape_key_add(name="Basis"); sk = skin.shape_key_add(name="Breath"); sk.slider_min = -1
            for i in range(2 * n): sk.data[i].co.y -= BULGE * w[i % n] / top
            tube(f"Cell_Rim_{tag}", [V((p.x, PLATE - .015, p.y)) for p in rim], .03, "Rubber", 8, True)
            w = [at(p, .02) for p in smooth([mir(p).to_3d() for p in weld], 10)]
            stitches(f"Membrane_Weld_{tag}A", w, .05, .008)
            stitches(f"Membrane_Weld_{tag}B", [p + V((.05, 0, .02)) for p in w], .05, .008)
            # skeleton seen through the membrane
            c = mir(node)
            for i, e in enumerate(ends):
                ARMS.append((f"{tag}{i+1}", mir(e), c))
                flat(f"Bone_{tag}{i+1}", capsule(c, mir(e), .115 - .012 * i), .02, .115 + .008 * i, "Bone", .02)
                for j, q in enumerate((mir(e), c.lerp(mir(e), .55))):
                    lathe(f"Bone_Peg_{tag}{i+1}{j+1}", [(.05, 0), (.05, .062 - .02 * j), (.15, .062 - .02 * j), (.15, 0)], (q.x, PLATE, q.y), out, "Black", 20, .008)
            lathe(f"Bone_Node_{tag}", [(.05, 0), (.05, .085), (.165, .085), (.175, .06), (.175, 0)], (c.x, PLATE, c.y), out, "Black", 28, .008)
            for i, q in enumerate(pins):
                y = at(q).y
                lathe(f"Grommet_{tag}{i+1}", [(-.03, 0), (-.03, .07), (.02, .07), (.035, .055), (.035, .034), (.01, .03), (.01, 0)], (q.x, y, q.y), out, "Rubber", 28)
                lathe(f"Grommet_Pin_{tag}{i+1}", [(.0, .032), (.03, .032), (.03, .016), (.012, .014), (.012, 0)], (q.x, y, q.y), out, "Chrome", 20)
            q, a = mir(slot[0]), math.radians(slot[1]) * s; d = V((math.cos(a), math.sin(a))) * .17
            cap = capsule(q - d, q + d, .055); k = len(cap)
            vs = [at(p, h) for h in (.005, .05) for p in cap]
            add(f"Membrane_Slot_{tag}", vs, [tuple(range(k))[::-1], tuple(range(k, 2 * k))] + [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)], "Black", .01)
            if tag == "Lower_L": logo("Membrane_Logo", lambda u, v, t: at((-1.2 + u * 1.15, 3.2 + v * 1.15), .02 + .012 * t), "Print_White")

    # four-way harness
    hx, hz = HUB; y = PLATE - .1
    arms = {"Up": [(hx, y - .02, hz + .3), (hx, y, hz + .7), (hx, y, 5.12), (hx, PLATE - .03, 5.27), (hx, -1.3, 5.3)],
            "Down": [(hx, y - .02, hz - .3), (hx, y, hz - .7), (hx, y, 2.32), (hx, PLATE - .03, 2.12), (hx, -1.36, 2.1)]}
    for L, s in (("L", -1), ("R", 1)):
        e = 2.29
        arms[L] = [(hx + s * .3, y - .02, hz + .075), (hx + s * .8, y, hz + .2), (hx + s * (e - .15), y, hz + .56), (hx + s * e, PLATE - .02, hz + .6), (hx + s * (e + .02), -1.3, hz + .61)]
    for n, p in arms.items():
        side = (1, 0, 0) if n in ("Up", "Down") else V((-.24 * (1 if n == "R" else -1), 0, 1))
        ribbon(f"Cross_Strap_{n}", smooth(p, 8), side, .27, .045, "Canvas_Strap", bevel=.01)
        a, b = V(p[1]), V(p[2]); c = a.lerp(b, .62); d = (b - a).normalized(); w = V((0, -1, 0)); R = Matrix((d.cross(w), d, w)).transposed()
        for j, (u, v, sx, sy) in enumerate(((-.18, 0, .06, .36), (.18, 0, .06, .36), (0, .16, .4, .06), (0, -.16, .4, .06), (0, 0, .4, .05))):
            box(f"Cross_Buckle_{n}{j+1}", (sx, sy, .07), c + R @ V((u, v, .04)), "Hub" if n == "Down" else "Black", .015, rot=R)
    star = [(hx + r * math.cos(t), hz + r * math.sin(t)) for t in (2 * math.pi * k / 96 for k in range(96)) for r in (.345 + .062 * math.cos(6 * t),)]
    flat("Hub_Star", star, .1, .23, "Hub", .035)
    lathe("Hub_Ring", [(.2, .1), (.2, .2), (.27, .2), (.285, .18), (.285, .15), (.255, .14), (.255, .1)], (hx, PLATE, hz), out, "Chrome", 48, .006)
    lathe("Hub_Button", [(.2, 0), (.2, .125), (.28, .12), (.29, .1), (.29, 0)], (hx, PLATE, hz), out, "Glow", 40)
    logo("Hub_Bolt", lambda u, v, t: V((hx + u * .17, PLATE - .291 - .012 * t, hz + (v - .12) * .17)), "Black", parts=1)
