"""Mixed-reality goggles whose details are drawn from the RTFKT mark, fitted to the wearer's face below the headgear band.
python goggles.py posed.blend goggles.blend      (posed.blend: the wearer, objects Wearer_*, metres, facing -Y; only measured, not stored)
Lengths in centimetres in the wearer's coordinates; objects GOG_* are written in metres."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polylabel, unary_union
HERE = os.path.dirname(os.path.abspath(__file__)); LOGO = [Polygon(p).buffer(0) for p in json.load(open(os.path.join(HERE, "..", "radio_pack", "logo_outline.json")))]
BOLT = LOGO[0]; WORD = LOGO[1]
for p in LOGO[2:]: WORD = WORD.symmetric_difference(p)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); vs, fs = [], []
for n in ("Wearer_Head_Visible", "Wearer_M_BLU_Shape_Up_Geo", "Wearer_M_Flutter_Eyelashes_Geo"):
    o = bpy.data.objects[n]; k = len(vs); vs += [(o.matrix_world @ v.co) * 100 for v in o.data.vertices]; fs += [tuple(k + i for i in p.vertices) for p in o.data.polygons]
HEAD = BVHTree.FromPolygons(vs, fs); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; MAT = {}


def mat(name, col, rough, metal=0., coat=0., glow=0., bump=None, grain=0.):
    m = bpy.data.materials.new("Gog_" + name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); c = [((int(col[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)] + [1]
    b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Coat Weight"].default_value = coat
    if glow: b.inputs["Emission Color"].default_value = c; b.inputs["Emission Strength"].default_value = glow
    if bump: t, q = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump"); t.inputs["Scale"].default_value = bump; q.inputs["Strength"].default_value = .25; q.inputs["Distance"].default_value = .0004; nt.links.new(t.outputs[0], q.inputs["Height"]); nt.links.new(q.outputs[0], b.inputs["Normal"])
    if grain:                               # fine moulded texture, uneven gloss; bare edges where hands and tables have been
        N, L = nt.nodes, nt.links; tc = N.new("ShaderNodeTexCoord"); a, c_, q = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeTexNoise"), N.new("ShaderNodeBump"); a.inputs["Scale"].default_value = 2600; c_.inputs["Scale"].default_value = 45; c_.inputs["Detail"].default_value = 8; q.inputs["Strength"].default_value = grain; q.inputs["Distance"].default_value = .00005
        for t in (a, c_): L.new(tc.outputs["Object"], t.inputs["Vector"])
        L.new(a.outputs[0], q.inputs["Height"]); L.new(q.outputs[0], b.inputs["Normal"]); k = N.new("ShaderNodeMapRange"); k.inputs[1].default_value, k.inputs[2].default_value, k.inputs[3].default_value, k.inputs[4].default_value = .35, .65, rough - .07, rough + .1; L.new(c_.outputs[0], k.inputs[0]); L.new(k.outputs[0], b.inputs["Roughness"])
        if metal: g = N.new("ShaderNodeNewGeometry"); w = N.new("ShaderNodeMath"); w.operation = "MULTIPLY_ADD"; L.new(c_.outputs[0], w.inputs[0]); w.inputs[1].default_value = .22; L.new(g.outputs["Pointiness"], w.inputs[2]); e = N.new("ShaderNodeMapRange"); e.inputs[1].default_value, e.inputs[2].default_value = .69, .76; L.new(w.outputs[0], e.inputs[0]); x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.inputs[6].default_value = c; x.inputs[7].default_value = (.33, .32, .34, 1); L.new(e.outputs[0], x.inputs[0]); L.new(x.outputs[2], b.inputs["Base Color"])
    MAT[name] = m


mat("Body", "1c1c1e", .55, grain=.35); mat("Armour", "55545a", .4, .9, grain=.2); mat("Strap", "161617", .85, bump=900); mat("Black", "121016", .45); mat("Glass", "08060d", .06, coat=1.); mat("Tint", "4a1fa0", .12, coat=1.); mat("Foam", "1b1822", .95, bump=1400); mat("Ring", "2c2a33", .25, 1.); mat("Lens", "2a1260", .03, coat=1.); mat("Pupil", "050308", .05, coat=1.); mat("Glow", "8f5cff", .4, glow=1.1); mat("Violet", "5b3aa6", .45); mat("Print", "b9b7bd", .6); mat("Gap", "050506", .8); mat("Screw", "77757a", .35, 1.)


def add(name, v, f, m, bevel=0., sharp=35):
    me = bpy.data.meshes.new("GOG_" + name); c = sum((V(p) for p in v), V()) / len(v); me.from_pydata([(V(p) - c) / 100 for p in v], [], f); me.materials.append(MAT[m]); o = bpy.data.objects.new("GOG_" + name, me); sc.collection.objects.link(o); o.location = c / 100; bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=2e-6); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT"); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    if bevel: q = o.modifiers.new("Bevel", "BEVEL"); q.width = bevel / 100; q.segments = 2; q.limit_method = "ANGLE"; q.angle_limit = math.radians(55); q.harden_normals = True; bpy.ops.object.modifier_apply(modifier="Bevel")
    o.select_set(False); return o


def plate(name, poly, on, top, bottom, m, bevel=0., step=.3):
    """Flat shape laid on a curved surface: on(x, z, height) -> point; closed solid between the two heights (top may be a function of the place)."""
    up = top if callable(top) else lambda x, z: top
    v, f = [], []
    for g in getattr(poly, "geoms", [poly]):
        g = g.simplify(.004); rings = [np.array(r.segmentize(step).coords)[:-1] for r in (g.exterior, *g.interiors)]; x0, y0, x1, y1 = g.bounds; inner = g.buffer(-step * .45); P, E = [], []
        for r in rings: k = len(P); P += [tuple(q) for q in r]; E += [(k + i, k + (i + 1) % len(r)) for i in range(len(r))]
        nb = len(P); P += [(x, y) for x in np.arange(x0, x1, step) for y in np.arange(y0, y1, step) if inner.contains(Point(x, y))]
        W, _, T, *_ = delaunay_2d_cdt([V(q) for q in P], E, [], 0, 1e-6); T = [t for t in T if g.contains(Point(sum(W[i][0] for i in t) / 3, sum(W[i][1] for i in t) / 3))]; n, k = len(W), len(v)
        v += [on(p[0], p[1], up(p[0], p[1])) for p in W] + [on(p[0], p[1], bottom) for p in W]; f += [tuple(k + i for i in t) for t in T] + [tuple(k + n + i for i in reversed(t)) for t in T]; cnt = {}
        for t in T:
            for i in range(3): e = (t[i], t[(i + 1) % 3]); cnt[tuple(sorted(e))] = None if tuple(sorted(e)) in cnt else e
        f += [(k + e[1], k + e[0], k + n + e[0], k + n + e[1]) for e in cnt.values() if e]
    return add(name, v, f, m, bevel)


def loft(name, rings, m, caps=False, closed=True, sharp=35, loop=False):
    n = len(rings[0]); v = [p for r in rings for p in r]; R = len(rings); f = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % R) * n + (j + 1) % n, ((i + 1) % R) * n + j) for i in range(R if loop else R - 1) for j in range(n if closed else n - 1)]
    if caps: f += [tuple(range(n))[::-1], tuple(range((R - 1) * n, R * n))]
    return add(name, v, f, m, sharp=sharp)


# ------------------------------------------------------------------ body
Z0, FRONT, N, BOW, CROWN = 146.6, -17.6, 200, 2.7, .85         # the front is domed both ways
bend = lambda x, k: k * (abs(x) / 9) ** 2.3


def outline(a, t, b, notch=0., n=3.3, wide=1.7):
    """Rounded pill, lower edge arched over the nose."""
    P = []
    for i in range(N):
        w = 2 * math.pi * i / N; c, s = math.cos(w), math.sin(w); x = a * math.copysign(abs(c) ** (2 / n), c); z = (t if s > 0 else b) * math.copysign(abs(s) ** (2 / n), s)
        if s < 0: z += notch * math.exp(-abs(x / wide) ** 2.6) * min(1, abs(z) / b)
        P.append((x, z))
    return P


def ring(o, d, k): return [(x, FRONT + d + bend(x, k) + CROWN * (z / 4) ** 2 * max(0, 1 - d / 2), Z0 + z) for x, z in o]


face = lambda x, z, h: (x, FRONT + bend(x, BOW) + CROWN * (z / 4) ** 2 - h, Z0 + z)       # the front surface; h towards the viewer
A = outline(9., 4.1, 4.1, .25); edge = Polygon(outline(8.72, 3.84, 3.84, .22)); 
k = 9.                                      # four bolts make an X: broad ends at the centre, tails to the corners, as large as the front allows
while True:
    g = affinity.scale(BOLT, k, k, origin=(0, 0)); x0, y0, x1, y1 = g.bounds; g = affinity.translate(g, -.34 - x1, .2 - y0)      # natural slope of the mark: upper left arm
    if edge.buffer(-.62).contains(g): break
    k -= .05
bolts = {"UR": g, "UL": affinity.scale(g, -1, 1, origin=(0, 0)), "LR": affinity.scale(g, 1, -1, origin=(0, 0)), "LL": affinity.scale(g, -1, -1, origin=(0, 0))}; print("bolt width %.1f cm" % (k * .98))       # wearer's left and right
SLOPE, RISE = .62, .55                      # each window sits in a chiselled frame: it climbs from the front to the rim of the window, then drops inside
X = unary_union([b.buffer(.1, join_style=1) for b in bolts.values()]); frame = X.buffer(SLOPE, join_style=2, mitre_limit=2.5).intersection(edge.buffer(-.08)); climb = lambda x, z: .04 + RISE * max(0, 1 - X.distance(Point(x, z)) / SLOPE) ** .85
rest = edge.buffer(-.55).difference(frame.buffer(.28)); cheeks = [q.buffer(-.18).buffer(.18, 12) for q in getattr(rest, "geoms", [rest]) if q.area > 2 and abs(q.centroid.x) > 3]; holes = unary_union([X, *cheeks])
plate("Front", edge.difference(holes), face, 0., -.5, "Body", .06, .35); plate("X_Frame", frame.difference(X), face, climb, -.45, "Armour", .025, .16);
for q in cheeks:                            # sunk side fields with ribs
    L = "L" if q.centroid.x > 0 else "R"; plate(f"Cheek_{L}", q.buffer(.05), face, -.34, -.5, "Black", 0, .3); x0, y0, x1, y1 = q.bounds
    if L == "R":
        ribs = unary_union([affinity.skew(box(x0 + .35 + i * .5, y0 - 1, x0 + .35 + i * .5 + .24, y1 + 1), xs=24, origin=(q.centroid.x, 0)) for i in range(int((x1 - x0) / .5) + 1)]).intersection(q.buffer(-.12)); plate("Vent", unary_union([g for g in getattr(ribs, "geoms", [ribs]) if g.area > .05]), face, -.14, -.4, "Body", .025, .2)
    else:
        plate("Depth_Window", q.buffer(-.1), face, -.12, -.4, "Glass", .04, .25); k = 1.7; w_ = affinity.scale(WORD, k, k, origin=(0, 0)); c = w_.envelope.centroid; plate("Word", affinity.translate(w_, q.centroid.x + .35 - c.x, q.centroid.y - c.y), face, -.115, -.16, "Print", 0, .2)
for x, z in ((-1.75, 3.3), (1.75, 3.3), (-1.75, -3.25), (1.75, -3.25)):          # screws that hold the front
    c = Point(x, z)
    if c.buffer(.2).distance(frame) < .02 or not edge.buffer(-.1).contains(c.buffer(.2)): continue
    a = 37 * x + 11 * z; star = unary_union([affinity.rotate(box(x - .085, z - .022, x + .085, z + .022), a + t, origin=c) for t in (0, 60, 120)]); plate(f"Screw_{'LR'[x < 0]}{'TB'[z < 0]}", c.buffer(.15).difference(star), face, .035, -.05, "Screw", .012, .1); plate(f"Screw_{'LR'[x < 0]}{'TB'[z < 0]}_Socket", c.buffer(.14), face, .004, -.05, "Gap", 0, .1)
for L, b in bolts.items():                  # sensor windows
    plate(f"Window_{L}", b.buffer(.14, join_style=1), face, -.12, -.5, "Tint", 0, .25); plate(f"Window_{L}_Light", b.buffer(.11, join_style=1).difference(b.buffer(.02)), face, .12, -.35, "Glow", 0, .25)
    free = b.buffer(-.1)                    # two sensors in the widest places: four cameras above, a camera and an infrared light in each lower arm
    for i in range(2):
        g = max(getattr(free, "geoms", [free]), key=lambda q: polylabel(q, .02).distance(q.exterior)); c = polylabel(g, .01); r = min(.62, c.distance(g.boundary)); free = free.difference(c.buffer(r + .1)); q = lambda r0, r1: c.buffer(r0, 40).difference(c.buffer(r1, 40)) if r1 else c.buffer(r0, 40)
        if i == 0 or L[0] == "U": plate(f"Sensor_{L}{i+1}", q(r, r * .72), face, .42, -.35, "Ring", .035, .15); plate(f"Sensor_{L}{i+1}_Step", q(r * .74, r * .46), face, .24, -.35, "Black", .02, .15); plate(f"Sensor_{L}{i+1}_Lens", q(r * .48, 0), lambda x, z, h, c=c, r=r: face(x, z, h + .16 * (1 - ((x - c.x) ** 2 + (z - c.y) ** 2) / (r * .48) ** 2)), .12, -.3, "Lens", 0, .08); plate(f"Sensor_{L}{i+1}_Pupil", q(r * .16, 0), face, .285, .1, "Pupil", 0, .05)
        else: plate(f"Sensor_{L}{i+1}", q(r, 0), face, .1, -.35, "Pupil", .05, .15)
plate("Status", Point(-.55, 3.1).buffer(.055), face, .01, -.05, "Glow", 0, .05)
shell = [ring(outline(8.78, 3.9, 3.9, .24), .5, BOW), ring(outline(8.8, 3.92, 3.92, .24), .1, BOW), ring(outline(8.9, 4.03, 4.03, .25), .02, BOW), ring(A, .1, BOW), ring(outline(9.12, 4.12, 4.16, .27), .3, BOW), ring(outline(9.2, 4.12, 4.2, .5), 1.2, 2.75), ring(outline(9.2, 4.1, 4.2, .7), 1.85, 2.8), ring(outline(9.15, 3.98, 4.18, .8), 2.02, 2.8), ring(outline(9.1, 2.95, 4.15, .9), 2.1, 2.85), ring(outline(9.08, 2.75, 4.1, 1.3), 2.35, 2.95), ring(outline(9., 2.7, 4., 1.8), 3.2, 3.3), ring(outline(8.85, 2.58, 3.88, 1.85), 3.25, 3.3), ring(outline(8.8, 2.5, 3.8, 1.85), 2.9, 3.2)]
loft("Shell", shell, "Body", sharp=40); loft("Seam", [ring(outline(8.79, 3.91, 3.91, .24), .2, BOW), ring(outline(8.7, 3.82, 3.82, .22), .2, BOW)], "Gap")
inner = lambda x, z, h: (x, FRONT + 3.1 + bend(x, 3.) + h, Z0 + z)            # eyepieces behind the light seal
plate("Inner", Polygon(outline(8.75, 2.45, 3.75, 1.9)), inner, 0., -.25, "Black", 0, .4)
for s, L in ((-1, "R"), (1, "L")): c = Point(s * 3.3, -.35); plate(f"Eyepiece_{L}_Ring", c.buffer(2.25, 48).difference(c.buffer(1.95, 48)), inner, .5, -.1, "Ring", .05, .3); plate(f"Eyepiece_{L}", c.buffer(1.97, 48), lambda x, z, h, c=c: inner(x, z, h + .3 * (1 - ((x - c.x) ** 2 + (z - c.y) ** 2) / 3.9)), .15, 0., "Lens", 0, .25)
# light seal: from the shell to the face, with a knitted cushion that follows the measured surface
rim, last = [], None
for x, z in outline(8.2, 2.6, 3.4, 2.15, 2.7, 1.9):
    h = HEAD.ray_cast(V((x, -40, Z0 + z)), V((0, 1, 0)))[0]; rim.append([x, h.y if h else 99., Z0 + z])
for p in rim: p[1] = min(p[1], -3.4)
y = np.array([p[1] for p in rim])
for _ in range(14): y = np.minimum(y, (np.roll(y, 1) + np.roll(y, -1)) / 2 * .5 + y * .5)
for p, q in zip(rim, y): p[1] = q
C = [V(p) for p in rim]; mid = V((0, 0, Z0))
def cushion(r0, m, name, n=14, ribs=0.):
    R = []
    for i, p in enumerate(C):
        t = (C[(i + 1) % N] - C[i - 1]).normalized(); o = V((p.x, 0, p.z - Z0)); o = (o - t * o.dot(t)).normalized(); b = t.cross(o); r = r0 * (1 + ribs * (i % 2)); R.append([p + V((0, -r0 * .82, 0)) + (o * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * r for k in range(n)])
    loft(name, R, m, sharp=180, loop=True)
cushion(.4, "Foam", "Cushion", ribs=.05); S0 = ring(outline(8.82, 2.52, 3.82, 1.85), 3.1, 3.25); S1 = [(p.x, p.y - .55, p.z) for p in C]
loft("Seal", [[tuple(V(a).lerp(V(b), t) + V((0, 0, .0))) for a, b in zip(S0, S1)] for t in (0, .25, .5, .75, 1)], "Black", sharp=60)
# lower lip: volume and power keys, slanted like the bolt
under = lambda x, d, h: (x, FRONT + d + bend(x, 2.75), min(p[1] for p in outline(9.2, 4.12, 4.2, .5) if abs(p[0] - x) < .4) + Z0 - h)
slant = lambda x, d, w, t: Polygon([(x - w / 2 + t * .6, d - t / 2), (x + w / 2 + t * .6, d - t / 2), (x + w / 2 - t * .6, d + t / 2), (x - w / 2 - t * .6, d + t / 2)]).buffer(.04)
plate("Key_Volume", slant(-5.0, 1.2, 1.9, .34), under, .07, -.2, "Body", .03, .15); plate("Key_Power", slant(-3.1, 1.2, .55, .34), under, .07, -.2, "Body", .03, .15)
for i in range(4): plate(f"Vent_{i+1}", slant(3.3 + .55 * i, 1.2, .16, .6), under, .015, -.1, "Black", 0, .15)

# ------------------------------------------------------------------ arms with speakers, strap
for s, L in ((-1, "R"), (1, "L")):
    K = [V(p) for p in ((9.0, -13.9, 146.9), (9.55, -12.0, 147.0), (10.0, -9.5, 147.15), (10.2, -6.5, 147.4), (10.15, -3.6, 147.9), (9.85, -1.2, 148.05))]; Q = [2 * K[0] - K[1]] + K + [2 * K[-1] - K[-2]]; path = []
    for i in range(1, len(Q) - 2): path += [.5 * (2 * Q[i] + (Q[i + 1] - Q[i - 1]) * t + (2 * Q[i - 1] - 5 * Q[i] + 4 * Q[i + 1] - Q[i + 2]) * t * t + (3 * Q[i] - Q[i - 1] - 3 * Q[i + 1] + Q[i + 2]) * t ** 3) for t in np.arange(0, 1, .125)]
    path.append(K[-1]); ln = np.r_[0, np.cumsum([(b - a).length for a, b in zip(path, path[1:])])]; T = ln[-1]
    def at(u): i = min(len(path) - 2, max(0, int(np.searchsorted(ln, u) - 1))); t = (path[i + 1] - path[i]).normalized(); return path[i] + t * (u - ln[i]), V((t.y, -t.x, 0)).normalized()
    side = lambda u, z, h: (lambda q: (s * (q[0].x + q[1].x * h), q[0].y + q[1].y * h, q[0].z + z))(at(u))
    if at(3)[1].x < 0: raise SystemExit("arm normal points inwards")
    hgt = lambda u: np.interp(u / T, (0, .12, .35, .6, .8, 1), (1.35, 1.62, 1.68, 1.5, 1.05, .8)); body = Polygon([(u, hgt(u)) for u in np.linspace(0, T, 40)] + [(u, -hgt(u) * (1.05 if u < T * .7 else 1)) for u in np.linspace(T, 0, 40)]).buffer(-.35).buffer(.35, 24)
    g = affinity.scale(BOLT, 4.6, 4.6, origin=(0, 0)); c = g.envelope.centroid; g = affinity.translate(g, T * .4 - c.x, -c.y)
    k2 = g.buffer(.05); fr = k2.buffer(.42, join_style=2, mitre_limit=2.5).intersection(body.buffer(-.12)); plate(f"Arm_{L}", body.difference(k2), side, .4, -.3, "Body", .12, .35); plate(f"Arm_{L}_Frame", fr.difference(k2), side, lambda x, z: .42 + .32 * max(0, 1 - k2.distance(Point(x, z)) / .42) ** .85, .1, "Armour", .02, .16); plate(f"Speaker_{L}", g.buffer(.06), side, .22, -.1, "Black", 0, .2); lines = unary_union([box(T * .4 - 3 + .28 * i, -2, T * .4 - 3 + .28 * i + .09, 2) for i in range(24)]); lines = affinity.skew(lines, xs=-24, origin=(T * .4, 0)).intersection(g.buffer(-.08))
    lines = [q for q in getattr(lines, "geoms", [lines]) if q.area > .012]; plate(f"Speaker_{L}_Light", unary_union(lines), side, .3, .1, "Body", 0, .2)
    if s < 0:
        c = V(side(T * .77, 0, .4)); n = (V(side(T * .77, 0, 1.4)) - c).normalized(); u = V((0, 0, 1)); w = n.cross(u); R = []
        for h, q in ((-.1, .62), (.28, .62), (.36, .56), (.36, .3), (.3, .26), (.3, .02)): R.append([c + n * h + (u * math.cos(2 * math.pi * k / 72) + w * math.sin(2 * math.pi * k / 72)) * q * (.955 if q == .62 and k % 3 == 0 else 1) for k in range(72)])
        loft("Dial", R, "Armour", caps=True, sharp=30)
rows = []; angs = np.linspace(-98, 98, 99); r = []
for a in angs:                               # strap round the back of the head, under the headgear band
    a = math.radians(a); d = V((math.sin(a), math.cos(a), 0)); hh = [HEAD.ray_cast(V((0, -1.6, z)) + d * 40, -d)[0] for z in (147.3, 148., 148.8)]; r.append(max((h - V((0, -1.6, h.z))).length for h in hh if h))
r = np.array(r); r[np.abs(angs) > 62] = np.minimum(r[np.abs(angs) > 62], 9.75); r0 = r.copy()
for _ in range(10): r = np.maximum(np.r_[r[0], (r[:-2] + r[1:-1] * 2 + r[2:]) / 4, r[-1]], r0 - .05)
def band(u, z, h): a = math.radians(u * 6); q = float(np.interp(u * 6, angs, r)) + .32 + h; return (q * math.sin(a), -1.6 + q * math.cos(a), 148.05 - .35 * math.cos(a / 2) ** 4 + z)
E_ = 97 / 6; plate("Strap", box(-E_, -.82, E_, .82), band, .1, -.1, "Strap", .04, .3)
for k, z in enumerate((.62, -.62)): plate(f"Strap_Line_{k+1}", box(-E_, z - .035, E_, z + .035), band, .108, .05, "Gap", 0, .3)
for s, L in ((-1, "R"), (1, "L")): plate(f"Slider_{L}", box(s * 3.9 - .55, -1.0, s * 3.9 + .55, 1.0).buffer(-.2).buffer(.2, 8), band, .3, -.12, "Body", .06, .25); c = affinity.scale(BOLT, 1.0 * s, 1.0, origin=(0, 0)); e = c.envelope.centroid; plate(f"Slider_{L}_Mark", affinity.translate(affinity.rotate(c, 55 * s, origin=e), s * 3.9 - e.x, -e.y), band, .305, .2, "Gap", 0, .2)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[2])); print("PARTS", len(sc.objects), "TRIS", sum(len(p.vertices) - 2 for o in sc.objects for p in o.data.polygons))
