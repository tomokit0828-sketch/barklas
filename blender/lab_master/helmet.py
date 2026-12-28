"""The lab master's helmet, modelled after the four pictures given for it (front, back, both sides).   python helmet.py helmet.blend
Skull shell with hexagon foam, blue steel ribs, headphones with aerials, a green eye and a red slit eye, respirator with two canisters, hoses.  Metres.  It takes the place of the head: closed below, carried by a bellows neck that stands in the collar of the suit."""
import json, math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector as V
from mathutils.geometry import delaunay_2d_cdt, intersect_point_line
from PIL import Image, ImageDraw
import shapely
from scipy.spatial import Delaunay, cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import arms as A
from kit import *
from kit import _up
import materials
bpy.ops.wm.read_factory_settings(use_empty=True); HD = "head"; rng = np.random.default_rng(4)

# ---- materials
N = 512; y, x = np.mgrid[0:N, 0:N] / N
def hexes(k=6):
    """Hexagon cells: distance to the nearest cell border."""
    u, v = x * k, y * k; best = np.full((2, N, N), 9.)
    for i in range(-1, k + 2):
        for j in range(-1, 2 * k + 2):
            d = np.hypot((u - i - (j % 2) * .5), (v - j * .5) * math.sqrt(3) / 1.0 * 1.0); best = np.sort(np.concatenate([best, d[None]]), 0)[:2]
    return np.clip((best[1] - best[0]) * 11, 0, 1)
def noise(scales, seed=1):
    r = np.random.default_rng(seed); out = 0
    for s, a in scales: f = np.fft.fft2(r.normal(size=(N, N))); q = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))) * N; h = np.real(np.fft.ifft2(f * np.exp(-(q / s) ** 2))); out = out + a * h / h.std()
    return out
hx, ham, gr = height_map("Hex_Foam", hexes(), 2.6), height_map("Hammered", noise(((5, 1.), (11, .35), (60, .03))), 2.2), height_map("Cast", noise(((60, .5), (200, .6)), 3), .28)
W = lambda *a, **k: material(*a, **k)
W("H_Skull", "b0b1a6", .36, .80, .10, normal=ham, strength=.24, note="Hammered steel, aged"); W("H_Blue", "545d7e", .36, .45, .15, normal=gr, strength=.25, note="Steel, blue-grey paint"); W("H_Foam", "1a1322", .78, normal=hx, strength=1., note="Hexagon foam"); W("H_Purple", "7212a4", .42, 0, .12, normal=gr, strength=.18, note="Purple paint")
W("H_Navy", "1b2036", .32, .3, .2, note="Rubber-coated stop"); W("H_GreenDim", "0a5a05", .5, emit=.25, note="Glow in the eye socket"); W("H_Lip", "5e0b10", .4, emit=.18, note="Slit, lit from inside"); W("H_PurpleHex", "5e1092", .46, 0, .1, normal=hx, strength=.55, note="Purple grip surface"); W("H_Can", "2b2b2f", .60, .15, normal=gr, strength=.45, note="Cast housing, matt black"); W("H_Magenta", "94307a", .42, 0, .25, normal=gr, strength=.18, note="Magenta polymer"); W("H_HoseM", "740f49", .38, 0, .2, note="Silicone hose, magenta"); W("H_HoseR", "cf1512", .36, 0, .2, note="Silicone hose, red"); W("H_Rubber", "131215", .62, normal=gr, strength=.3, note="Rubber, black"); W("H_Cushion", "0e0d10", .55, note="Leather cushion")
W("H_Gun", "837a7e", .40, .9, normal=gr, strength=.22, note="Gunmetal"); W("H_Dark", "26262a", .45, .6, normal=gr, strength=.4, note="Cast alloy, dark"); W("H_Chrome", "cfd6d2", .24, .95, note="Polished steel"); W("H_BlueTab", "17409c", .4, 0, .3, note="Blue polymer"); W("H_Black2", "0c0c0f", .22, 0, .5, note="Rubber sleeve, glossy"); W("H_White", "d6d4d2", .55, note="Print, white"); W("H_Grey", "8b8a8c", .5, note="Print, grey"); W("H_Black", "050506", .6, note="Opening")
W("H_Green", "0fd800", .3, emit=.6, note="Light guide, green"); W("H_Red", "f00a04", .3, emit=.7, note="Light guide, red"); W("H_RedDim", "a11410", .25, emit=.7, coat=1., note="Lamp glass, red"); W("H_Pink", "ff0a55", .40, emit=.45, note="Light band, pink"); W("H_Cord", "ff0f55", .45, emit=.35, note="Cord, pink"); W("H_Eye", "17213f", .40, .45, .2, note="Eye dome, dark glass")
[materials.apply(m) for m in bpy.data.materials]          # metal, gloss, index of refraction, coat, sheen: materials.py
LOGO = json.load(open(os.path.join(HERE, "..", "radio_pack", "logo_outline.json"))); BOLT = [c for c in LOGO if np.mean([p[1] for p in c]) > -.12]; LET = [c for c in LOGO if c not in BOLT]
def screen(name, draw):
    im = Image.new("RGB", (512, 512), (13, 17, 14)); d = ImageDraw.Draw(im); [d.line((0, q, 512, q), fill=(18, 24, 18)) for q in range(0, 512, 6)]; draw(d); a = np.asarray(im.transpose(Image.FLIP_TOP_BOTTOM), np.float32) / 255; i = bpy.data.images.new(name, 512, 512); i.pixels.foreach_set(np.dstack([a, np.ones((512, 512), np.float32)]).ravel()); i.pack()
    m = W(name, "101410", .6, note="Display"); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = i; nt.links.new(t.outputs[0], b.inputs["Base Color"]); nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.6
G_ = (90, 255, 30)
def low(d):
    pts = np.array(max(BOLT, key=len)); pts = pts - (pts.min(0) + pts.max(0)) / 2; d.polygon([(300 + p[0] * 470, 290 - p[1] * 640) for p in pts], fill=G_); d.rectangle((6, 6, 505, 505), outline=(60, 110, 50), width=4)
    for q, w in enumerate((120, 84, 100)): d.rectangle((34, 36 + 22 * q, 34 + w, 45 + 22 * q), fill=G_)
    d.line((34, 430, 478, 430), fill=(50, 140, 25), width=3); [d.rectangle((34 + 26 * q, 452, 48 + 26 * q, 452 + (q * 37) % 32 + 5), fill=G_) for q in range(17)]; d.line((400, 36, 478, 36, 478, 110), fill=G_, width=4)
def high(d):
    d.rectangle((10, 10, 501, 501), outline=G_, width=6); [d.line((k, 20, k, 490), fill=(34, 74, 24), width=2) for k in range(30, 500, 24)]
    for x0 in (30, 392): [d.rectangle((x0 + 24 * q, 440 - int(190 + 150 * math.sin(q * 1.9 + x0)), x0 + 14 + 24 * q, 440), fill=G_) for q in range(4)]
    [d.rectangle((150, 60 + 60 * q, 360, 84 + 60 * q), fill=(40, 120, 22)) for q in range(7)]
screen("H_Screen_Low", low); screen("H_Screen_High", high)

# ---- the skull: everything else is placed on it
C, RX, RY, RT, RB, PW = V((0, -.017, 1.478)), .131, .146, .168, .215, 2.55          # fuller than an ellipsoid: broad temples, high forehead
def grad(p): rz = RT if p.z > 0 else RB; return V([math.copysign((abs(c) / q) ** (PW - 1) / q, c) for c, q in zip(p, (RX, RY, rz))])
def sk(a, e, off=0.):
    """a = turn from the front to the wearer's left, e = height angle (radians)."""
    rz = RT if e > 0 else RB; u = (math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)); k = sum(abs(c) ** PW for c in u) ** (-1 / PW); p = V((RX * u[0] * k, RY * u[1] * k, rz * u[2] * k)); n = grad(p).normalized(); return C + p + n * off, n
def hit(o, d):
    """Where a line meets the skull from outside, with the normal there."""
    o, d = V(o) - C, V(d).normalized(); x = o + d * (-o.dot(d) - .6)
    for _ in range(60):
        rz = RT if x.z > 0 else RB; h = ((abs(x.x) / RX) ** PW + (abs(x.y) / RY) ** PW + (abs(x.z) / rz) ** PW) ** (1 / PW); m = grad(x) * h ** (1 - PW) @ d
        if m >= -1e-9: raise ValueError(f"misses the skull {tuple(o)}")
        x = x - d * ((h - 1) / m)
        if abs(h - 1) < 1e-7: break
    return C + x, grad(x).normalized()
FRONT = lambda x_, z_: hit((x_, -1, z_), (0, 1, 0)); BACK = lambda x_, z_: hit((x_, 1, z_), (0, -1, 0)); SIDE = lambda s: (lambda y_, z_: hit((s, y_, z_), (-s, 0, 0))); TOP = lambda x_, y_: hit((x_, y_, 3), (0, 0, -1))
def on(n, up=(0, 0, 1), p=(0, 0, 0)):
    n = V(n).normalized(); return frame(p, n, V(up).cross(n))
def _in(q, P_): return sum(((a.y > q.y) != (b.y > q.y)) and q.x < (b.x - a.x) * (q.y - a.y) / (b.y - a.y) + a.x for a, b in zip(P_, P_[1:] + P_[:1])) % 2 == 1
def wrap(name, ray, loops, off, th, mat, bevel=.0012, step=.007, uvs=12.):
    """Plate that follows the skull: outline(s) in the plane the rays start from, holes as further loops."""
    loops = [[V(p) for p in l] for l in (loops if hasattr(loops[0][0], "__len__") else [loops])]; P_, E_ = [], []
    for l in loops: k = len(P_); P_ += l; E_ += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
    lo, hi = np.min([p[:] for p in P_], 0), np.max([p[:] for p in P_], 0); ins = lambda q: sum(_in(q, l) for l in loops) % 2; g = [V((a, b)) for a in np.arange(lo[0], hi[0], step) for b in np.arange(lo[1], hi[1], step)]; g = [q for q in g if ins(q) and min((intersect_point_line(q, P_[a], P_[b])[0] - q).length for a, b in E_) > step * .4]
    q, _, T, *_ = delaunay_2d_cdt(P_ + g, E_, [], 0, 1e-7); T = [t for t in T if ins((q[t[0]] + q[t[1]] + q[t[2]]) / 3)]; n = len(q); h = [ray(p.x, p.y) for p in q]; ed = {}
    for t in T:
        for i in range(3): e = tuple(sorted((t[i], t[(i + 1) % 3]))); ed[e] = ed.get(e, 0) + 1
    return part(name, [p + m * (off + th) for p, m in h] + [p + m * off for p, m in h], [tuple(t) for t in T] + [tuple(n + i for i in t[::-1]) for t in T] + [(a, b, b + n, a + n) for (a, b), c in ed.items() if c == 1], mat, HD, [(p.x * uvs, p.y * uvs) for p in q] * 2, 40, bevel, 2)
def fil(P_, r=.004):
    P_ = [V(p) for p in P_]; n = len(P_); out = []
    for i in range(n):
        a, p, b = P_[i - 1], P_[i], P_[(i + 1) % n]; u, w = a - p, b - p; k = min(r, u.length * .48, w.length * .48); u.normalize(); w.normalize(); out += [tuple((p + u * k) * (1 - t) ** 2 + p * 2 * t * (1 - t) + (p + w * k) * t * t) for t in (0, .25, .5, .75, 1)]
    return out
def mir(P_, s): P_ = [(s * a, b) for a, b in P_]; return P_ if s > 0 else P_[::-1]
def strip(name, t0, t1, mid, hw, off, th, mat, n=60, cross=False, uvs=12., round_=.35):
    """Band over the skull: from the front over the crown to the back (angle t), or from ear to ear (cross); mid(u), hw(u) = sideways place and half width."""
    O = [(-1, 0), (-1, 1 - round_), (-1 + .06, 1), (-.5, 1.06), (0, 1.08), (.5, 1.06), (1 - .06, 1), (1, 1 - round_), (1, 0), (.5, -.02), (0, -.02), (-.5, -.02)]; v, uv = [], []
    for i in range(n + 1):
        u = i / n; t = math.radians(t0 + (t1 - t0) * u)
        for a, h in O:
            w = mid(u) + a * hw(u); R, r = (RY, RX) if not cross else (RX, RY); k = math.sqrt(max(.0, 1 - (w / r) ** 2)); rz = RT if math.sin(t) > 0 else RB; p = (V((w, -RY * k * math.cos(t), rz * k * math.sin(t))) if not cross else V((RX * k * math.cos(t), w, rz * k * math.sin(t)))); m = V((p.x / RX ** 2, p.y / RY ** 2, p.z / rz ** 2)).normalized(); v.append(C + p + m * (off + th * h)); uv.append((w * uvs, math.radians(t0 + (t1 - t0) * u) * .15 * uvs))
    k = len(O); return part(name, v, [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(n) for i in range(k)] + [tuple(range(k)), tuple(n * k + i for i in range(k))], mat, HD, uv, 40)
DG = math.radians(1) * .15          # one degree over the crown, in metres
def OVER(w, s_):
    """Rolled out from the front over the crown to the back: sideways place, way (metres)."""
    t = s_ / .15; k = max(0, 1 - (abs(w) / RX) ** PW) ** (1 / PW) * (abs(math.cos(t)) ** PW + abs(math.sin(t)) ** PW) ** (-1 / PW); rz = RT if math.sin(t) > 0 else RB; p = V((w, -RY * k * math.cos(t), rz * k * math.sin(t))); return C + p, grad(p).normalized()
def ACROSS(w, s_):
    """The same from ear to ear."""
    t = s_ / .15; k = max(0, 1 - (abs(w) / RY) ** PW) ** (1 / PW) * (abs(math.cos(t)) ** PW + abs(math.sin(t)) ** PW) ** (-1 / PW); rz = RT if math.sin(t) > 0 else RB; p = V((RX * k * math.cos(t), w, rz * k * math.sin(t))); return C + p, grad(p).normalized()
def aim(s, a, e, lean=0.):
    """Seen square on at one place of the skull: u = outwards, v = towards the crown (metres).  Hardly any distortion within a hand's breadth."""
    p, n = sk(s * math.radians(a), math.radians(e)); t = V((1, 0, 0)).cross(n).normalized(); t = t if t.z > 0 else -t; x_ = t.cross(n).normalized(); x_ = x_ if x_.x * s > 0 else -x_; t, x_ = t * math.cos(lean) + x_ * math.sin(lean), x_ * math.cos(lean) - t * math.sin(lean); return lambda u, v_: hit(p + x_ * u + t * v_ + n * .12, -n)
def plane(M): M = Matrix(M); n = (M.to_3x3() @ V((0, 0, 1))).normalized(); return lambda a, b: (M @ V((a, b, 0)), n)
def relief(name, ray, outline, th, mat, r=.003, feats=(), step=.002, off=0., skirt=.004, uvs=12., back=False, mats=None):
    """Solid moulding on a surface: height th, edge rounded with radius r.  feats = (outline, height change, width of the slope[, material]) for grooves, steps and recesses.  Real shape, not a map."""
    F = shapely.Polygon(outline).buffer(0); r = min(r, th * .95); layers, tol = [], []
    def ringpts(g, h):
        out = []
        for q in getattr(g, "geoms", [g]):
            if q.is_empty: continue
            l = q.exterior; m = max(8, int(math.ceil(l.length / h))); out.append(np.array([l.interpolate(i / m, normalized=True).coords[0] for i in range(m)]))
        return out
    fine_ = max(.0006, min(step * .8, r * .38)); edge = max(ringpts(F, fine_), key=len); layers.append(edge); tol.append(0)
    for d in (.13, .42, 1.): q = ringpts(F.buffer(-r * d), fine_ * (1 + d)); layers += q; tol += [min(fine_ * .55, r * .11)] * len(q)
    G = [(shapely.Polygon(f[0]).buffer(0), f[1], f[2], f[3] if len(f) > 3 else 0) for f in feats]
    for g, dz, w, _ in G:
        for d in (0., .33, .67, .98): q = ringpts(g.buffer(-w * d), max(.0004, min(step * .6, w * .6))); layers += q; tol += [w * .20] * len(q)
    lo, hi = edge.min(0), edge.max(0); st = step * 1.7; gx = [(a + (j % 2) * st / 2, b) for j, b in enumerate(np.arange(lo[1], hi[1], st * .87)) for a in np.arange(lo[0], hi[0] + st, st)]; layers.append(np.array(gx).reshape(-1, 2)); tol.append(step * .75)
    P_, lim = edge, [0]                          # thin out: earlier layers win
    for i, l in enumerate(layers[1:]):
        l = l[shapely.contains_xy(F.buffer(-r * .05), l[:, 0], l[:, 1])]
        if len(l): d = cKDTree(P_).query(l)[0]; P_ = np.concatenate([P_, l[d > tol[i + 1]]])
    T = Delaunay(P_).simplices; c = P_[T].mean(1); T = T[shapely.contains_xy(F, c[:, 0], c[:, 1])]; q0, q1, q2 = P_[T[:, 0]], P_[T[:, 1]], P_[T[:, 2]]; T = T[abs((q1[:, 0] - q0[:, 0]) * (q2[:, 1] - q0[:, 1]) - (q1[:, 1] - q0[:, 1]) * (q2[:, 0] - q0[:, 0])) > 1e-11]
    def height(Q):
        pt = shapely.points(Q); d = np.where(shapely.contains(F, pt), shapely.distance(F.exterior, pt), 0); x_ = np.clip(d / r, 0, 1); H = th - r + r * np.sqrt(np.clip(1 - (1 - x_) ** 2, 0, 1))
        for g, dz, w, _ in G: e = np.where(shapely.contains(g, pt), shapely.distance(g.boundary, pt), 0); e = np.clip(e / w, 0, 1); H = H + dz * e * e * (3 - 2 * e)
        return H
    H = height(P_); h_ = 1.2e-4; H[:len(edge)] = th - r
    R_ = [ray(float(a), float(b)) for a, b in P_]; n = len(P_); m = len(edge); v = [p + q * float(off + h) for (p, q), h in zip(R_, H)] + [p + q * (off - skirt) for p, q in (R_ if back else R_[:m])]; f = [tuple(t) for t in T] + [(i, (i + 1) % m, n + (i + 1) % m, n + i) for i in range(m)] + ([tuple(n + i for i in t[::-1]) for t in T] if back else [])
    ms = mats or (list(mat) if isinstance(mat, (list, tuple)) else [mat]); uv = np.r_[P_, P_ if back else edge] * np.asarray(uvs); o = part(name, v, f, ms, HD, uv, 38); c = P_[T].mean(1); mi = np.zeros(len(f), int)
    for g, dz, w, k in G:
        if k: mi[:len(T)][shapely.contains_xy(g.buffer(-w * .5), c[:, 0], c[:, 1])] = k
    p0_, n0_ = np.array([p[:] for p, _ in R_]), np.array([q[:] for _, q in R_]); far = 4e-4
    def slope(i):
        e = np.zeros(2); e[i] = far; out = []
        for (a, b), p in zip(P_, p0_):
            try: out.append(np.array(ray(float(a + e[0]), float(b + e[1]))[0]) - p)
            except ValueError: out.append(p - np.array(ray(float(a - e[0]), float(b - e[1]))[0]))
        e = np.zeros(2); e[i] = h_; return np.array(out) / far + n0_ * ((height(P_ + e) - height(P_ - e)) / (2 * h_))[:, None]
    N_ = np.cross(slope(0), slope(1)); N_ *= np.sign((N_ * n0_).sum(1))[:, None]; N_ /= np.linalg.norm(N_, axis=1)[:, None]; me = o.data; vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); lp = np.repeat(np.arange(len(me.polygons)), [len(p.vertices) for p in me.polygons])
    q = o.data.polygons[int(np.argmax(shapely.distance(F.exterior, shapely.points(P_[T].mean(1)))))]
    if q.normal.dot(ray(*map(float, P_[list(T[q.index])].mean(0)))[1]) < 0: o.data.flip_normals()
    cn = np.empty(len(me.loops) * 3, np.float32); me.loops.foreach_get("normal", cn); cn = cn.reshape(-1, 3); me.loops.foreach_get("vertex_index", vi); top = lp < len(T); cn[top] = N_[vi[top]]; me.normals_split_custom_set(cn.tolist())
    if mi.any(): o.data.polygons.foreach_set("material_index", mi)
    return o
def flat(name, M, loops, h, mat):
    """Print: filled outlines, a hair above the surface."""
    P_, E_ = [], []
    for l in loops: k = len(P_); P_ += [V(p) for p in l]; E_ += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
    L_ = [[V(p) for p in l] for l in loops]
    if callable(M): lo, hi = np.min([p[:] for p in P_], 0), np.max([p[:] for p in P_], 0); P_ = P_ + [V((a, b)) for a in np.linspace(lo[0], hi[0], 26)[1:-1] for b in np.linspace(lo[1], hi[1], 12)[1:-1] if sum(_in(V((a, b)), l) for l in L_) % 2]          # enough points to follow a curved surface
    q, _, T, *_ = delaunay_2d_cdt(P_, E_, [], 0, 1e-8); T = [t for t in T if sum(_in((q[t[0]] + q[t[1]] + q[t[2]]) / 3, l) for l in L_) % 2]; f = M if callable(M) else (lambda a, b: Matrix(M) @ V((a, b, h))); return part(name, [f(p.x, p.y) for p in q], [tuple(t) for t in T], mat, HD)
def letters(loops, w): P_ = np.concatenate([np.array(c) for c in loops]); lo, hi = P_.min(0), P_.max(0); k = w / (hi[0] - lo[0]); return [[tuple((np.array(p) - (lo + hi) / 2) * k) for p in c] for c in loops]
def word(txt, w):
    c = bpy.data.curves.new("t", "FONT"); c.body = txt; o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); c.fill_mode = "NONE"; c.resolution_u = 3; bpy.context.view_layer.update(); me = o.to_mesh(); adj = {}
    for e in me.edges: a, b = e.vertices; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen, L_ = set(), []
    for s in adj:
        if s in seen: continue
        l, p, prev = [], s, None
        while p not in seen: seen.add(p); l.append(tuple(me.vertices[p].co[:2])); nx = [q for q in adj[p] if q != prev and q not in seen]; prev = p; p = nx[0] if nx else s
        if len(l) > 2: L_.append(l)
    bpy.data.objects.remove(o); return letters(L_, w)
def plug(name, p, d, r, h, mats=("H_Gun", "H_Dark")):
    """Turned socket a hose goes into."""
    return lathe(name, frame(p, d), [(r * 1.5, -.004, 0), (r * 1.45, .001, 0), (r * 1.2, .0025, 0), (r * 1.06, h * .30, 0), (r * 1.0, h * .34, 1), (r * 1.0, h * .42, 1), (r * 1.10, h * .46, 0), (r * 1.10, h * .64, 0), (r * 1.0, h * .68, 1), (r * 1.0, h * .74, 1), (r * 1.12, h * .78, 0), (r * 1.12, h * .97, 0), (r * 1.05, h, 0), (r * .80, h, 0), (r * .78, h * .8, 1), (0, h * .8, 1)], list(mats), HD, 40, 25)
def pipe(name, P_, r, mat):
    """Hose: an even curve, no corners; both ends keep their direction."""
    X = spline(P_, 90)
    for _ in range(220): X[4:-4] = X[4:-4] * .4 + (X[5:-3] + X[3:-5]) * .3
    return tube(name, X, r, mat, HD, 18, 0)
def ribbed(name, P_, r, mat, n=17):
    P_ = spline(P_, n * 8 + 1); T = np.gradient(P_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; U = _up(P_); S_ = np.cross(T, U); L_ = 28; R = r * (1 + .17 * (np.abs(np.cos(np.arange(len(P_)) * math.pi / 8)) ** .6 * 2 - 1)); a = np.linspace(0, 2 * math.pi, L_, endpoint=False)[:, None]; v = np.concatenate([p + q * (np.cos(a) * s_ + np.sin(a) * u_) for p, s_, u_, q in zip(P_, S_, U, R)]); return part(name, v, [(j * L_ + i, j * L_ + (i + 1) % L_, (j + 1) * L_ + (i + 1) % L_, (j + 1) * L_ + i) for j in range(len(P_) - 1) for i in range(L_)], mat, HD, None, 80)
def bolt(name, p, n, r=.0038, mat="H_Gun"): return lathe(name, frame(p, n), [(0, .0012, 1), (r * .42, .0012, 1), (r * .5, .0030, 0), (r * .8, .0030, 0), (r, .0020, 0), (r, -.002, 0)], [mat, "H_Black"], HD, 24, 25)
def ring(o, prof, mats, n=64, name="Ring", sharp=25): return lathe(name, o, prof, mats, HD, n, sharp)

DENTS = [(rng.uniform(0, 2 * math.pi), rng.uniform(-.7, 1.2), rng.uniform(.07, .17), rng.uniform(.0020, .0050)) for _ in range(95)]
def dent(a, e):
    """Hammer marks: shallow bowls, only inwards."""
    p = np.array((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))); return max(k * max(0, 1 - (np.linalg.norm(p - q) / w) ** 2) ** 1.5 for q, w, k in DQ)
DQ = [(np.array((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))), w, k) for a, e, w, k in DENTS]
# shell: open below for the neck, higher at the back; a window in the forehead
WIN = [(-.030, 1.482), (.030, 1.482), (.030, 1.585), (-.030, 1.585)]; v, f = [], []; na, ne = 260, 150
cut = lambda p: 1.372 + .058 * min(1, max(0, (p.y + .05) / .13))
for d in (0, -.0045):
    for j in range(ne + 1):
        for i in range(na): a, e = 2 * math.pi * i / na, math.radians(-48 + 138 * j / ne) if j < ne else math.pi / 2 - 1e-4; v.append(sk(a, e, d - dent(a, e))[0])
k = na * (ne + 1); keep = {}
for j in range(ne):
    for i in range(na):
        q = [j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i]; c = sum((v[a] for a in q), V()) / 4
        if c.z > cut(c) and not (abs(c.x) < .0375 and c.y < -.05 and 1.476 < c.z < 1.596): f.append(tuple(q)); f.append(tuple(a + k for a in q[::-1])); [keep.__setitem__(tuple(sorted(e)), keep.get(tuple(sorted(e)), 0) + 1) for e in zip(q, q[1:] + q[:1])]
f += [(a, b, b + k, a + k) for (a, b), n in keep.items() if n == 1]; used = sorted({a for q in f for a in q}); ix = {a: i for i, a in enumerate(used)}; part("Skull", [v[a] for a in used], [tuple(ix[a] for a in q) for q in f], "H_Skull", HD, [((a % na) / na * 5, (a % k) // na / ne * 3) for a in used], 50)

# ---- forehead window: recess, two displays, red lamp on its arm
relief("Window_Sill", FRONT, fil([(-.040, 1.480), (.040, 1.480), (.040, 1.472), (-.040, 1.472)], .002), .0060, "H_Dark", .0015, [], .0024); Fz = None
def panel(name, x0, x1, z0, z1, y0, mat, tilt=0.):
    P_ = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]; return part(name, [(a, y0 + tilt * (b - z0), b) for a, b in P_], [(0, 1, 2, 3)], mat, HD, [(0, 0), (1, 0), (1, 1), (0, 1)])
part("Window_Box", [(a, y_, z_) for y_ in (-.137, -.152) for a, z_ in ((-.0385, 1.474), (.0385, 1.474), (.0385, 1.597), (-.0385, 1.597))], [(0, 1, 2, 3), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "H_Black", HD)
panel("Screen_Low", -.0360, .0360, 1.480, 1.529, -.1515, "H_Screen_Low", .12); panel("Screen_High", -.0360, .0360, 1.545, 1.592, -.1465, "H_Screen_High", .32); FX = lambda x_, z_, y_: Matrix(((1, 0, 0, x_), (0, 0, -1, y_), (0, 1, 0, z_), (0, 0, 0, 1)))
relief("Console", plane(FX(0, 1.5370, -.1430)), round_rect(.0760, .0150, .003), .0120, "H_Dark", .0022, [(round_rect(.0660, .0072, .002), -.0018, .0010)], .0018)
for i in range(6): slab(f"Console_Key{i}", FX(-.0275 + .0110 * i, 1.5370, -.1528), round_rect(.0070, .0042, .0012), .0030, "H_Grey" if i % 5 else "H_White", HD, .0009)
for z_ in (1.4805, 1.5290): slab(f"Screen_Rim{z_}", FX(0, z_, -.1490), round_rect(.0730, .0026, .0008), .0062, "H_Grey", HD, .0007)
for s in (1, -1): slab(f"Screen_Post{s}", FX(s * .0358, 1.5045, -.1480), round_rect(.0026, .0490, .0008), .0062, "H_Grey", HD, .0007)
p0, n0 = sk(0, math.radians(64)); M = frame(p0, n0, (1, 0, 0)); relief("Turret_Base", plane(M @ Matrix.Translation((0, 0, -.002))), round_rect(.0860, .0640, .0280, 10), .0120, "H_Gun", .0045, [(round_rect(.0700, .0500, .0230, 10), -.0025, .0012)], .0024, skirt=.012); relief("Turret_Step", plane(M @ Matrix.Translation((0, .001, .007))), round_rect(.0600, .0440, .0200, 10), .0110, "H_Gun", .0050, [], .0024)
lathe("Turret_Front", frame(p0 + n0 * .016, n0), [(.0245, -.002, 0), (.0245, .0030, 0), (.0228, .0050, 0), (.0212, .0056, 1), (.0212, .0090, 1), (.0232, .0100, 0), (.0236, .0120, 0), (.0236, .0190, 0), (.0225, .0202, 1), (.0225, .0216, 1), (.0238, .0226, 0), (.0238, .0290, 0), (.0224, .0306, 0), (.0190, .0306, 0), (.0184, .0240, 1), (0, .0240, 1)], ["H_Gun", "H_Black"], HD, 64, 25)
relief("Lamp_Arm", OVER, fil([(-.0165, 34 * DG), (-.0150, 58 * DG), (.0150, 58 * DG), (.0165, 34 * DG)], .003), .0060, "H_Gun", .0045, [([(x_ - .0022, 35 * DG), (x_ - .0022, 57 * DG), (x_ + .0022, 57 * DG), (x_ + .0022, 35 * DG)], -.0050, .0016) for x_ in (-.0055, .0055)], .0018, off=.0100, skirt=.0080)
p, n = sk(0, math.radians(31), .008); n = (n + V((0, -.25, 0))).normalized(); ring(frame(p, n), [(.0215, -.010, 0), (.0225, .0000, 0), (.0225, .0080, 0), (.0215, .0100, 0), (.0205, .0104, 1), (.0205, .0120, 1), (.0222, .0128, 0), (.0222, .0170, 0), (.0208, .0188, 0), (.0176, .0192, 0), (.0166, .0180, 0), (.0160, .0130, 1), (.0142, .0130, 2), (.0120, .0162, 2), (.0070, .0182, 2), (0, .0188, 2)], ["H_Gun", "H_Black", "H_Red"], name="Lamp_Front", n=72)
# ---- foam bands, blue ribs, headband
ov = lambda P_, s: [(s * a, b * DG) for a, b in P_][::s]
for s, L in ((1, "L"), (-1, "R")):
    relief(f"Foam_{L}", OVER, fil(ov([(.0365, -8), (.0365, 20), (.0400, 50), (.0430, 90), (.0400, 130), (.0340, 176), (.0660, 176), (.0720, 130), (.0740, 90), (.0740, 50), (.0760, 20), (.0760, -8)], s), .02), .0085, "H_Foam", .0045, [], .0036, uvs=(23., 13.3))
    X = spline([(lambda h: h[0] + h[1] * .0060)(OVER(s * a, b * DG))[:] for a, b in ((.0360, -8), (.0360, 20), (.0395, 50), (.0425, 90), (.0395, 130), (.0335, 176))], 120); tube(f"Foam_Piping_{L}", X, .0030, "H_Rubber", HD, 14)
    LEAN = .02
    for nm, A_ in (("", 43), ("Rear_", 138)):          # armour, front and back alike: long plate with bolt-shaped cuts, clip over the foam, stepped shoe with an open mouth
        R_ = aim(s, A_, 37, LEAN)
        relief(f"{nm}Rib_{L}", R_, fil([(-.0190, .078), (.0130, .078), (.0205, .046), (.0245, .012), (.0255, -.018), (-.0220, -.018), (-.0235, .010), (-.0215, .040)], .006), .0140, "H_Blue", .0030, [(fil([(-.0030, .058), (.0035, .036), (.0012, .0365), (.0070, .010), (-.0060, .031), (-.0030, .0305)], .0004), -.0034, .0016), (fil([(.0090, .056), (.0148, .034), (.0130, .0345), (.0190, .006), (.0060, .029), (.0090, .0285)], .0004), -.0034, .0016)], .0020)
        relief(f"{nm}Rib_Step_{L}", R_, fil([(-.0245, -.012), (.0275, -.012), (.0280, -.027), (-.0250, -.027)], .002), .0165, "H_Blue", .0022, [], .0020)
        relief(f"{nm}Rib_Shoe_{L}", R_, fil([(-.0265, -.0235), (.0295, -.0235), (.0310, -.044), (.0250, -.061), (-.0215, -.061), (-.0275, -.046)], .003), .0200, ["H_Blue", "H_Black"], .0034, [(fil([(-.0275, -.0400), (.0305, -.0400), (.0250, -.0640), (-.0215, -.0640)], .001), -.0034, .0060), (fil([(-.0175, -.0510), (.0205, -.0510), (.0190, -.0560), (-.0160, -.0560)], .0016), -.0080, .0010, 1)], .0018)
        relief(f"{nm}Rib_Clip_{L}", R_, fil([(-.0440, .042), (-.0400, .046), (-.0140, .044), (-.0120, .040), (-.0120, .026), (-.0150, .022), (-.0410, .022), (-.0450, .028)], .003), .0190, "H_Blue", .0036, [], .0018)
    # red hose laid round the side plate, sunk between rib and skull
    P_ = [SIDE(s)(y_, z_) for y_, z_ in ((-.112, 1.528), (-.100, 1.552), (-.084, 1.576), (-.066, 1.596), (-.042, 1.611), (-.006, 1.616), (.030, 1.606), (.056, 1.584), (.078, 1.556))]; pipe(f"Hose_Side_{L}", [(p + n * .0060)[:] for p, n in P_], .0088, "H_HoseR")
    # rear blue plate with a screw and an old round cover
    p, n = SIDE(s)(.078, 1.553); ring(frame(p + n * .008, n), [(.0200, -.012, 0), (.0200, .0000, 0), (.0185, .0030, 0), (.0150, .0035, 0), (.0140, .0015, 1), (.0128, .0015, 1), (.0120, .0040, 0), (.0100, .0050, 0), (0, .0052, 0)], ["H_Gun", "H_Black"], name=f"Rear_Cover_{L}"); p, n = SIDE(s)(.050, 1.566); bolt(f"Rear_Screw_{L}", p + n * .002, n, .0062)
    relief(f"Low_Plate_{L}", SIDE(s), fil([(.030, 1.532), (.062, 1.540), (.096, 1.520), (.100, 1.470), (.078, 1.452), (.036, 1.462)], .006), .0080, "H_Gun", .0030, [(fil([(.040, 1.522), (.062, 1.528), (.086, 1.512), (.088, 1.478), (.074, 1.464), (.044, 1.471)], .005), -.0026, .0014)], .0022); p, n = SIDE(s)(.066, 1.500); ring(frame(p + n * .0054, n), [(0, .0030, 0), (.0110, .0030, 0), (.0118, .0044, 0), (.0132, .0044, 0), (.0144, 0, 0)], ["H_Skull"], name=f"Low_Cover_{L}")
    # side bearing the headphone bracket turns in, purple dial with its square key
    p, n = SIDE(s)(.000, 1.548); ring(frame(p - n * .002, n), [(.0289, 0.0000, 0), (.0289, 0.0050, 0), (.0265, 0.0075, 0), (.0236, 0.0075, 0), (.0224, 0.0056, 1), (.0194, 0.0056, 1), (.0182, 0.0125, 0), (.0159, 0.0137, 0), (.0153, 0.0187, 0), (.0129, 0.0200, 0), (.0118, 0.0275, 0), (.0100, 0.0287, 0), (0, .0230, 0)], ["H_Gun", "H_Dark"], name=f"Bearing_{L}"); p, n = SIDE(s)(-.0640, 1.553); D_ = frame(p + n * .0075, n, (0, 0, 1)); ring(D_, [(.0225, -.014, 0), (.0265, 0.0075, 0), (.0247, 0.0106, 0), (.0230, 0.0112, 0), (.0219, 0.0112, 1), (.0205, 0.0112, 1), (.0194, 0.0112, 0), (.0159, 0.0125, 0), (.0147, 0.0169, 0), (0, .0140, 0)], ["H_Purple", "H_Grey"], name=f"Dial_{L}")
    slab(f"Dial_Key_{L}", D_ @ Matrix.Rotation(.18, 4, "Z") @ Matrix.Translation((0, 0, .0135)), round_rect(.0190, .0190, .0024), .0085, "H_White", HD, .0018); [slab(f"Dial_Slit_{L}{i}", D_ @ Matrix.Rotation(.18, 4, "Z") @ Matrix.Translation((0, (i - 1) * .0046, .0221)), round_rect(.0115, .0021, .0006), .0002, "H_Black", HD, .0) for i in range(3)]
# purple headband: two rails with a slot, ending in the bracket of the ear cups
for s, L in ((1, "L"), (-1, "R")):
    o_ = lambda P_: [(a, (b if s > 0 else 180 - b) * DG) for a, b in P_][::s]
relief(f"Band_{L}", ACROSS, fil(o_([(-.0150, 89.6), (.0070, 89.6), (.0085, 78), (.0170, 62), (.0210, 42), (-.0290, 42), (-.0250, 62), (-.0165, 78)]), .003), .0080, ["H_Purple", "H_Black"], .0028, [(fil(o_([(-.0080, 82), (.0000, 82), (.0078, 65), (.0092, 50), (-.0172, 50), (-.0158, 65)]), .004), -.0070, .0016, 1), (fil(o_([(-.0245, 46.4), (.0165, 46.4), (.0168, 45.2), (-.0248, 45.2)]), .0004), -.0020, .0008)], .0018, off=.0135, skirt=.0125)
# ---- headphones
for s, L in ((1, "L"), (-1, "R")):
    E = V((s * .1290, .002, 1.462)); n = V((s, -.10, -.04)).normalized(); F_ = on(n, (0, 0, 1), E); r_ = F_.to_3x3()
    ring(F_, [(.034, -.014, 0), (.050, -.015, 0), (.0565, -.012, 0), (.0590, -.006, 0), (.0585, .000, 0), (.0560, .0030, 0), (.0560, .0045, 1), (.0600, .0055, 1), (.0628, .0085, 1), (.0636, .0130, 1), (.0632, .0180, 1), (.0612, .0225, 1), (.0580, .0252, 1), (.0560, .0260, 2), (.0540, .0265, 2), (.0530, .0258, 1), (.0520, .0264, 1), (.0512, .0250, 4), (.0504, .0250, 4), (.0500, .0290, 3), (.0486, .0320, 3), (.0466, .0334, 3), (.0446, .0325, 3), (.0408, .0285, 3), (.0398, .0275, 3), (.0394, .0240, 4), (.0350, .0240, 4)], ["H_Cushion", "H_Purple", "H_Grey", "H_Chrome", "H_Black"], 96, f"Ear_{L}")
    circ = lambda r, cx=0., cy=0., k_=56: [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, k_, endpoint=False)]; g_ = s * .55; rot = lambda P_, a_, dx=0., dy=0.: [(math.cos(a_) * u - math.sin(a_) * v_ + dx, math.sin(a_) * u + math.cos(a_) * v_ + dy) for u, v_ in P_]
    relief(f"Ear_Disc_{L}", plane(F_ @ Matrix.Translation((0, 0, .0270))), circ(.0370), .0150, "H_PurpleHex", .0018, [(rot(round_rect(.0620, .0170, .0080, 8), g_), -.0035, .0022)], .0018, uvs=(30., 17.3)); bar(f"Ear_Grip_{L}", np.array([(F_ @ V((u * math.cos(g_), u * math.sin(g_), .0385)))[:] for u in np.linspace(-.027, .027, 12)]), .0042, .0050, np.array(n), "H_Purple", HD, 2.6, 18)
    dash = lambda dx, dy, k_, m_: [slab(f"Ear_Dash_{L}{k_}{i}", F_ @ Matrix.Translation((0, 0, .0414)) @ Matrix.Rotation(g_, 4, "Z") @ Matrix.Translation((dx + i * .0048, dy, 0)), round_rect(.0024, .0088, .0006, 2, .25), .0011, "H_Green", HD, 0) for i in range(m_)]
    dash(.0010 if s < 0 else -.0200, .0165, 0, 5); dash(-.0010 if s < 0 else -.0180, -.0165, 1, 5); ring(F_ @ Matrix.Translation((-s * .0190, -.0265, .0405)), [(0, .0030, 0), (.0036, .0028, 0), (.0046, .0014, 0), (.0046, -.001, 0)], ["H_Green"], 28, f"Ear_Lamp_{L}")
    # aerial: a thick blade on two rubber-sleeved pins, points up and back, away from the head
    b0 = E + V((0, .034, .016)) + n * .060; tip = b0 + V((s * .052, .118, .058)); d = (tip - b0).normalized(); na_ = V((s, -.62, .05)); wn = (na_ - d * na_.dot(d)).normalized(); up = wn.cross(d) if wn.cross(d).z > 0 else d.cross(wn); K = Matrix(((d.x, up.x, wn.x, b0.x), (d.y, up.y, wn.y, b0.y), (d.z, up.z, wn.z, b0.z), (0, 0, 0, 1))); LN = (tip - b0).length
    relief(f"Aerial_{L}", plane(K @ Matrix.Translation((0, 0, -.0070))), fil([(-.012, -.0160), (.000, -.0270), (.022, -.0260), (.062, -.0180), (LN - .004, -.0050), (LN + .002, .0050), (LN - .012, .0085), (-.004, .0190), (-.014, .0130), (-.017, .0000)], .0008), .0150, "H_Purple", .0022, [(fil([(.012, -.0050), (.050, -.0050), (.060, -.0150), (.026, -.0215), (.004, -.0225)], .001), -.0040, .0010, 1)], .0016, mats=["H_Purple", "H_Dark"], back=True)
    relief(f"Aerial_Light_{L}", plane(K @ Matrix.Translation((0, 0, -.0060))), fil([(.068, -.0185), (LN - .004, -.0072), (LN + .005, -.0056), (LN + .0055, .0062), (LN - .006, .0074), (LN - .010, .0005), (.068, -.0095)], .0008), .0146, "H_Green", .0020, [], .0016, back=True)
    sgn = 1 if (up.cross(wn) @ d) > 0 else -1; g = 1 if d.cross(up).dot(wn) > 0 else -1                              # which way the writing runs
    fl = lambda dx, dy, h, f_: (lambda a, b: K @ V((dx + f_ * a, dy + b, h))); rd = -1 if s > 0 else 1; rd = rd if (K.to_3x3() @ V((1, 0, 0))).cross(K.to_3x3() @ V((0, 1, 0))).dot(wn) * rd != 0 else 1; run = 1 if d.cross(up).dot(wn) > 0 else -1
    T_ = letters(LET, .056); flat(f"Aerial_Name_{L}", (lambda a, b: K @ V((.040 + run * a, .0060 + b, .0083))), T_, 0, "H_White"); B2 = letters(BOLT, .026); flat(f"Aerial_Bolt_{L}", (lambda a, b: K @ V((.030 + run * a, -.0130 + b * .60, .0044))), B2, 0, "H_Grey")
    for i in (-1, 1): P_ = np.array([(E + V((0, .021 + .006 * i, .011 + .008 * i)) + n * .040)[:], (E + V((0, .021 + .006 * i, .011 + .008 * i)) + n * .048)[:], (K @ V((-.002 + .008 * i, .005 * i, -.0060)))[:]]); tube(f"Aerial_Pin_{L}{i}", P_, .0074, "H_Black2", HD, 24, .5); ring(frame(P_[0], P_[1] - P_[0]), [(.0085, -.001, 0), (.0085, .0030, 0), (.0072, .0046, 0), (.0056, .0046, 0)], ["H_Gun"], 24, f"Aerial_Foot_{L}{i}")
    # bracket: two rods, engraved plate, pivot
    a_ = V((C.x + s * .1285, -.020 + .0, 1.570)); 
    for e in (-1, 1): P_ = [hit((s, C.y - .004 + e * .0110, 1.606), (-s, 0, 0))[0] + V((s * .0190, 0, 0)), V((s * .1330, C.y - .004 + e * .0110, 1.592)), V((s * .1440, -.016 + e * .0105, 1.568)), V((s * .1500, -.011 + e * .0095, 1.542)), V((s * .1510, -.007 + e * .0085, 1.520))]; pipe(f"Bracket_Rod_{L}{e}", [p[:] for p in P_], .0036, "H_Black2")
    Bp = on((s, 0, .10), (0, 0, 1), V((s * .1500, -.007, 1.527))); zig = [(-.011, -.007), (-.004, -.009), (-.001, -.003), (.004, -.005), (.006, .002), (.011, .001)]; relief(f"Bracket_Plate_{L}", plane(Bp @ Matrix.Translation((0, 0, -.003))), fil([(-.0155, -.0130), (.0155, -.0130), (.0155, .0150), (-.0155, .0150)], .0015), .0085, "H_Gun", .0014, [([(a, b + h_ + .0011) for a, b in zig] + [(a, b + h_ - .0011) for a, b in zig[::-1]], -.0026, .0007, 1) for h_ in (-.0015, .0045, .0105)], .0011, mats=["H_Gun", "H_Black"], back=True)
    ring(on((s, 0, .5), (0, 1, 0), V((s * .1490, -.016, 1.5165))), [(.0070, -.010, 0), (.0070, .006, 0), (.0084, .007, 0), (.0084, .012, 0), (.0070, .0138, 0), (.0040, .0135, 1), (0, .0125, 1)], ["H_Rubber", "H_Dark"], 28, f"Bracket_Pivot_{L}")

    # black can behind the ear: stepped lid with its grip slot
    Q = on((s, .14, -.02), (0, 0, 1), V((s * .1340, .076, 1.436))); o = fil([(-.048, -.028), (-.030, -.050), (.030, -.050), (.048, -.028), (.048, .026), (.034, .050), (-.034, .050), (-.048, .026)], .008); relief(f"Can_{L}", plane(Q), o, .0200, "H_Can", .0026, [(circ(.0440), -.0030, .0020)], .0026, skirt=.018); CS = 1 if (Q.to_3x3() @ V((1, 0, 0))).y < 0 else -1
    ring(Q @ Matrix.Translation((0, 0, .0170)), [(.0425, -.002, 0), (.0425, .0060, 0), (.0412, .0082, 0), (.0390, .0088, 0), (.0350, .0088, 0), (.0344, .0076, 1), (.0332, .0076, 1), (.0326, .0128, 0), (.0312, .0146, 0), (.0290, .0150, 0), (.0236, .0150, 0), (.0230, .0138, 1), (.0214, .0138, 1), (.0208, .0156, 0), (.0190, .0162, 0), (0, .0162, 0)], ["H_Can", "H_Black"], 80, f"Can_Lid_{L}"); relief(f"Can_Slot_{L}", plane(Q @ Matrix.Translation((.0165 * CS, 0, .0300))), round_rect(.0350, .0125, .0010), .0036, "H_Black", .0006, [], .0016); relief(f"Can_Key_{L}", plane(Q @ Matrix.Translation((.0175 * CS, 0, .0300))), round_rect(.0340, .0095, .0010), .0046, "H_Can", .0008, [], .0016)
    # magenta shell at the nape: three curved, stepped fins that shield the neck, and the blue pull tab in front of them
    for i, (y0, y1, z1, x_, tw) in enumerate(((.006, .050, 1.332, .1200, -.02), (.044, .084, 1.326, .1200, .22), (.074, .110, 1.332, .1120, .55))):
        nf = V((s * math.cos(tw), math.sin(tw), -.12)).normalized(); w_ = (y1 - y0) / 2; Q = on(nf, (0, 0, 1), V((s * x_, (y0 + y1) / 2, 1.392))); g = 1 if (Q.to_3x3() @ V((1, 0, 0))).y > 0 else -1; h1 = z1 - 1.392; O_ = [(-w_, .050), (w_, .050), (w_ + .010, h1 + .030), (w_ - .004, h1), (-w_ + .010, h1 + .005), (-w_ + .003, h1 + .030)]; O_ = [(g * a, b) for a, b in O_][::g]; sh = [(a * .74, b * .80 - .002) for a, b in O_]
        curl = lambda a, b, Q=Q, w_=w_, nf=nf: (Q @ V((a, b, -.10 * a * a / .05 * 4 * .05 - 1.2 * max(0, -b - .01) ** 2)), nf); relief(f"Fin_{L}{i}", curl, fil(O_, .004), .0085, "H_Magenta", .0024, [(fil(sh, .004), -.0032, .0016)], .0024, back=True)
    Q = on((s, -.12, -.10), (0, 0, 1), V((s * .1160, -.036, 1.378))); g = 1 if (Q.to_3x3() @ V((1, 0, 0))).y > 0 else -1; O_ = [(-.012, .036), (.012, .036), (.013, .004), (.022, -.018), (.014, -.044), (-.004, -.038), (-.013, .000)]; relief(f"Tab_{L}", plane(Q), fil([(g * a, b) for a, b in O_][::g], .002), .0110, "H_BlueTab", .0022, [(fil([(g * a, b) for a, b in ((-.007, .030), (.007, .030), (.008, .004), (.014, -.016), (.010, -.034), (.000, -.030), (-.008, .000))][::g], .002), -.0020, .0014)], .0020, back=True)
Q = frame((.1480, .060, 1.524), (.10, -1, 0), (1, 0, 0)) @ Matrix.Scale(.86, 4); relief("Box_L", plane(Q), fil([(-.022, -.050), (.022, -.050), (.024, .020), (.016, .034), (-.022, .034)], .002), .0100, "H_Can", .0022, [(round_rect(.0300, .0300, .003), -.0016, .0010)], .0020, skirt=.030, back=True); ring(Q @ Matrix.Translation((0, .002, .0080)), [(.0125, -.001, 0), (.0125, .0030, 0), (.0110, .0046, 0), (.0096, .0036, 0), (.0090, .0030, 1), (.0050, .0062, 1), (0, .0070, 1)], ["H_Dark", "H_Green"], 40, "Box_Lamp")
# ---- back: port plate, two cables down to the clips, hinge with louvres, round housings
relief("Port_Plate", BACK, fil([(-.036, 1.616), (.036, 1.616), (.042, 1.594), (.036, 1.562), (.026, 1.546), (.025, 1.508), (.018, 1.500), (-.018, 1.500), (-.025, 1.508), (-.026, 1.546), (-.036, 1.562), (-.042, 1.594)], .005), .0135, "H_Gun", .0030, [(fil([(-.030, 1.610), (.030, 1.610), (.0355, 1.594), (.031, 1.566), (.0205, 1.549), (.0205, 1.510), (-.0205, 1.510), (-.0205, 1.549), (-.031, 1.566), (-.0355, 1.594)], .004), -.0030, .0016)], .0018)
for s in (1, -1):
    p, n = BACK(s * .0205, 1.597); plug(f"Port_Red{s}", p + n * .006, (n + V((0, .0, .7))).normalized(), .0125, .024); p, n = BACK(s * .0110, 1.570); ring(frame(p + n * .0100, n), [(.0105, -.002, 0), (.0105, .0030, 0), (.0090, .0050, 0), (.0062, .0045, 0)], ["H_Gun"], 30, f"Port_Cable{s}"); p3, n3 = BACK(s * .030, 1.576); bolt(f"Port_Screw{s}", p3 + n3 * .0130, n3, .0056)
    G = lambda x_, z_, o: tuple((lambda h: h[0] + h[1] * o)(BACK(x_, z_))); P_ = [G(s * .0110, 1.570, .012), G(s * .0100, 1.560, .027), G(s * .0105, 1.546, .026), G(s * .0115, 1.524, .022), G(s * .0180, 1.500, .022), G(s * .0340, 1.474, .019), G(s * .0420, 1.452, .020), G(s * .0640, 1.434, .016), G(s * .0900, 1.430, .020)]
    pipe(f"Cable{s}", P_[:4], .0062, "H_Rubber"); [pipe(f"Cable{s}{e}", [np.array(p) + np.array((e * .0036, 0, 0)) for p in P_[3:]], .0036, "H_Rubber") for e in (-1, 1)]; d = V(P_[3]) - V(P_[2]); ring(frame(V(P_[2]), d), [(.0066, -0.0046, 0), (.0092, -0.0034, 0), (.0092, 0.0034, 0), (.0079, 0.0040, 1), (.0079, 0.0063, 1), (.0092, 0.0069, 0), (.0092, 0.0115, 0), (.0079, 0.0121, 1), (.0079, 0.0144, 1), (.0089, 0.0149, 0), (.0089, 0.0196, 0), (.0064, 0.0207, 0)], ["H_Gun", "H_Black"], 28, f"Cable_Joint{s}")
    for i, (x_, z_, o_) in enumerate(((.0385, 1.464, .0225), (.0720, 1.434, .0170))): p, n = BACK(s * x_, z_); Q = on(n, (0, 0, 1), p + n * (o_ - .003)) @ Matrix.Rotation(s * (.75 if i == 0 else .1), 4, "Z"); relief(f"Clip{s}{i}", plane(Q), round_rect(.0150, .0300, .003), .0050, "H_Gun", .0020, [], .0016, skirt=.012); bolt(f"Clip_Bolt{s}{i}", Q @ V((0, .0100, .0048)), n, .0042)
    # round blue housing: cone with the socket of the magenta hose
    p, n = BACK(s * .0800, 1.470); n = (n + V((s * .10, .35, 0))).normalized(); Q = on(n, (0, 0, 1), p); relief(f"Hub{s}", plane(Q), fil([(-.034, -.026), (-.018, -.046), (.018, -.046), (.034, -.026), (.036, .020), (.020, .044), (-.020, .044), (-.036, .020)], .007), .0140, "H_Blue", .0050, [(fil([(-.0275, .0060), (-.0245, .0060), (-.0245, -.0080), (-.0275, -.0080)], .0008), -.0030, .0008, 1), ([(.0285 * math.cos(t), .0285 * math.sin(t) - .004) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)], -.0030, .0015)], .0022, mats=["H_Blue", "H_Black"], skirt=.022)
    ring(Q @ Matrix.Translation((0, -.004, .0100)), [(.0265, -.002, 0), (.0265, .0040, 0), (.0250, .0064, 0), (.0225, .0072, 0), (.0215, .0060, 1), (.0200, .0060, 1), (.0190, .0130, 0), (.0160, .0165, 0), (.0150, .0150, 1), (.0128, .0150, 1), (.0120, .0200, 0), (0, .0200, 0)], ["H_Gun", "H_Black"], name=f"Hub_Cone{s}", n=72); [slab(f"Hub_Notch{s}{i}", Q @ Matrix.Translation((0, -.004, .0125)) @ Matrix.Rotation(2 * math.pi * i / 6 + .3, 4, "Z") @ Matrix.Translation((.0208, 0, 0)), round_rect(.0090, .0060, .001), .0060, "H_Gun", HD, .0010) for i in range(6)]; bolt(f"Hub_Screw{s}", Q @ V((0, .0325, .0140)), n, .0060); bolt(f"Hub_Rivet{s}", Q @ V((0, -.0400, .0136)), n, .0026)
    hub = Q @ V((0, -.004, .027)); plug(f"Hub_Plug{s}", hub, n, .0085, .015)
    # hoses, magenta and red, in front as in the pictures
    pp, pn = SIDE(s)(.040, 1.540); pd = V((s, .10, .1)).normalized(); plug(f"Side_Plug{s}", pp, pd, .0072, .016); e_ = hub + n * .010; pipe(f"Hose_Low_M{s}", [(pp + pd * .012)[:], (pp + pd * .034 + V((0, .010, .002)))[:], (s * .196, .092, 1.532), (s * .205, .128, 1.500), (s * .176, .152, 1.472), (e_ + n * .022)[:], e_[:]], .0066, "H_HoseM")
    q0, qn = BACK(s * .078, 1.556); pipe(f"Hose_Low_R{s}", [(q0 - qn * .002)[:], (q0 + qn * .016 + V((s * .010, 0, .003)))[:], (s * .140, .122, 1.552), (s * .148, .150, 1.515), (s * .122, .156, 1.484), (Q @ V((s * .020 * (1 if (Q.to_3x3() @ V((1, 0, 0))).x > 0 else -1), -.008, .004)))[:]], .0060, "H_HoseR"); plug(f"Red_Plug{s}", q0 - qn * .003, qn, .0068, .010)
    tp, tn = TOP(s * .080, .046); td = (tn + V((s * .25, .1, .25))).normalized(); plug(f"Top_Plug{s}", tp - tn * .002, td, .0155, .030); fr_ = p0 + n0 * .030; pipe(f"Hose_Top_M{s}", [(tp + td * .022)[:], (tp + td * .050)[:], (s * .118, .022, 1.702), (s * .086, -.030, 1.722), (s * .036, -.074, 1.708), (fr_ + n0 * .012 + V((s * .0080, 0, 0)))[:], (fr_ - n0 * .006 + V((s * .0080, 0, 0)))[:]], .0068, "H_HoseM")
    rp, rn = BACK(s * .0205, 1.597); rd_ = (rn + V((0, 0, .7))).normalized(); a0 = rp + rn * .006 + rd_ * .016; gp, gn = TOP(s * .0720, -.036); pipe(f"Hose_Top_R{s}", [a0[:], (a0 + rd_ * .028)[:], (s * .062, .104, 1.688), (s * .118, .066, 1.708), (s * .132, .010, 1.700), (s * .100, -.026, 1.690), (gp + gn * .040)[:], (gp + gn * .024)[:]], .0070, "H_HoseR"); plug(f"Red_Collar{s}", gp + gn * .012, gn, .0120, .020)
p, n = BACK(0, 1.476); Q = on(n, (0, 0, 1), p); H_ = Q @ Matrix.Scale(1.30, 4)                                          # hinge: bracket right across, two ears, pin, block with louvres
relief("Hinge_Plate", BACK, fil([(-.048, 1.494), (.048, 1.494), (.050, 1.478), (.046, 1.456), (-.046, 1.456), (-.050, 1.478)], .003), .0090, "H_Gun", .0020, [(fil([(-.044, 1.4895), (.044, 1.4895), (.044, 1.4870), (-.044, 1.4870)], .0008), -.0018, .0007)], .0020)
for a in (-1, 1): slab(f"Hinge_Ear{a}", H_ @ Matrix.Translation((a * .0085, .0120, .004)) @ Matrix(((0, 0, 1, -.0024), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), fil([(-.013, -.001), (.013, -.001), (.0075, .0150), (-.0075, .0150)], .004), .0050, "H_Gun", HD, .0014); bolt(f"Hinge_Screw{a}", (lambda h: h[0] + h[1] * .0085)(BACK(a * .036, 1.4800)), BACK(a * .036, 1.4800)[1], .0052)
lathe("Hinge_Pin", H_ @ Matrix.Translation((0, .0120, .0145)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), [(0, -.019), (.0040, -.019), (.0052, -.0175), (.0052, .0175), (.0040, .019), (0, .019)], "H_Chrome", HD, 32); lathe("Hinge_Barrel", H_ @ Matrix.Translation((0, .0120, .0145)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), [(.0066, -.0055), (.0074, -.0045), (.0074, .0045), (.0066, .0055)], "H_Gun", HD, 32)
relief("Hinge_Tongue", plane(H_ @ Matrix.Translation((0, .0240, .003))), round_rect(.0110, .0240, .0020), .0100, "H_Gun", .0018, [], .0016); relief("Hinge_Block", plane(H_ @ Matrix.Translation((0, -.0130, .0035))), fil([(-.0170, .0190), (.0170, .0190), (.0170, -.0170), (.0140, -.0200), (-.0140, -.0200), (-.0170, -.0170)], .002), .0150, "H_Dark", .0022, [(round_rect(.0240, .0270, .0015), -.0040, .0012)], .0014, skirt=.010)
for i in range(7): slab(f"Hinge_Louvre{i}", H_ @ Matrix.Translation((0, -.0030 - i * .0035, .0145)) @ Matrix.Rotation(-.5, 4, "X"), round_rect(.0220, .0026, .0006), .0012, "H_Gun", HD, .0004)
# magenta rim round the opening for the neck
P_ = [sk(math.radians(a), 0)[0] for a in ()]; rim = []
for a in np.linspace(math.radians(24), math.radians(336), 130):
    lo, hi = -1.2, .2
    for _ in range(40):
        m_ = (lo + hi) / 2; q = sk(a, m_)[0]; lo, hi = (m_, hi) if q.z < cut(q) else (lo, m_)
    rim.append(sk(a, hi, .001))
RP, RN = np.array([p[:] for p, _ in rim]), np.array([n[:] for _, n in rim]); RP[:, 2] -= .004; JP, JN = RP, RN; [pipe(f"Jaw_Pipe{q}", (JP + JN * .003 + np.array((0, 0, .005)))[::1 if q > 0 else -1][:42:5], .0110, "H_Rubber") for q in (1, -1)]; h_ = [(0, .132, 1.434), (.045, .124, 1.433), (.084, .098, 1.426), (.108, .064, 1.405), (.1160, .040, 1.376), (.1170, .022, 1.352)]; RP = spline(np.array([(-a, b, c) for a, b, c in h_[:0:-1]] + h_), 130); RN = np.array([(x_, (y_ - .0) * 1., 0) for x_, y_, _ in RP]); RN /= np.linalg.norm(RN, axis=1)[:, None];  bar("Neck_Rim", RP + RN * .003, .0165, .0080, RN, "H_Magenta", HD, 4.6, 36); ar_ = np.gradient(RP, axis=0); ar_ /= np.linalg.norm(ar_, axis=1)[:, None]; SD = np.cross(ar_, RN); [bar(f"Neck_Rim_Bead{q}", RP + RN * .0095 + SD * q, .0016, .0016, RN, "H_Magenta", HD, 2.4, 12) for q in (.0105, -.0105)]; bar("Neck_Rim_Lip", RP - RN * .0050, .0130, .0070, RN, "H_Cushion", HD, 2.6, 20)
for s in (1, -1): i_ = 65 + s * 34; bolt(f"Rim_Screw{s}", V(RP[i_] + RN[i_] * .0105), V(RN[i_]), .0055)
tp, tn = TOP(0, -.018); lathe("Crown_Seat", frame(tp - tn * .002, tn), [(.0300, 0, 0), (.0290, .0040, 0), (.0230, .0060, 0), (.0215, .0120, 0)], "H_Gun", HD, 48, 25); plug("Crown_Plug", tp + tn * .006, tn, .0170, .036); bp, bn = TOP(0, .070); lathe("Nape_Seat", frame(bp - bn * .002, bn), [(.0290, 0, 0), (.0280, .0045, 0), (.0215, .0070, 0), (.0205, .0120, 0), (.0170, .0140, 0)], "H_Gun", HD, 48, 25)
ribbed("Ribbed_Hose", [(tp + tn * .032)[:], (tp + tn * .052)[:], (0, .008, 1.735), (0, .046, 1.732), (bp + bn * .038)[:], (bp + bn * .010)[:]], .0145, "H_Rubber", 17)

# ---- face: jaw, eyes, respirator
relief("Jaw", FRONT, fil([(-.110, 1.478), (-.050, 1.500), (0, 1.480), (.030, 1.446), (.048, 1.430), (.104, 1.432), (.100, 1.408), (.084, 1.386), (.045, 1.374), (-.045, 1.374), (-.084, 1.386), (-.106, 1.425)], .008), .0105, "H_Blue", .0045, [(fil([(.050, 1.424), (.098, 1.426), (.094, 1.412), (.080, 1.396), (.052, 1.390)], .004), -.0025, .0015), (fil([(-.050, 1.386), (-.080, 1.396), (-.098, 1.424), (-.094, 1.424), (-.078, 1.400), (-.050, 1.390)], .001), -.0022, .0008)], .0026)
def dome(name, F_, r, h, mat, n=56, m=18, x2=1.): return part(name, [F_ @ V((r * math.sin(b) * math.cos(a) * x2, r * math.sin(b) * math.sin(a), h * math.cos(b))) for b in np.linspace(.0001, math.pi / 2, m) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)], mat, HD, None, 80)
def on_dome(F_, r, h, a, b, off): k = math.sqrt(max(0, 1 - (a * a + b * b) / r / r)); nn_ = V((a / r ** 2, b / r ** 2, k / h)).normalized(); return F_ @ (V((a, b, h * k)) + nn_ * off)
def slit(name, F_, r, h, loops, off, mat):
    loops = [tuple(np.array(a) + (np.array(b) - np.array(a)) * i / m) for a, b in zip(loops, loops[1:] + loops[:1]) for m in [max(1, int(np.hypot(*(np.array(b) - np.array(a))) / .0015))] for i in range(m)]
    q, _, T, *_ = delaunay_2d_cdt([V(p) for p in loops] + [V((a, b)) for a in np.arange(-.03, .03, .0017) for b in np.arange(-.03, .03, .0017) if _in(V((a, b)), [V(p) for p in loops])], [(i, (i + 1) % len(loops)) for i in range(len(loops))], [], 1, 1e-8); return part(name, [on_dome(F_, r, h, p.x, p.y, off) for p in q], [tuple(t) for t in T], mat, HD, None, 80)
p, n = FRONT(-.056, 1.468); EG = on(V((-.30, -1, .02)), (0, 0, 1), V((-.0625, p.y - .001, 1.466))) @ Matrix.Scale(.90, 4)                      # green eye, wearer's right: a full, painted eyeball in a wide funnel
lathe("EyeG_Housing", EG, [(.0860, -.055, 0), (.0840, -.020, 0), (.0800, -.0080, 0), (.0740, -.0010, 0), (.0680, .0040, 0), (.0640, .0066, 0), (.0632, .0050, 1), (.0622, .0050, 1), (.0615, .0080, 0), (.0600, .0102, 0), (.0520, .0136, 0), (.0500, .0140, 0), (.0486, .0132, 0), (.0474, .0100, 1), (.0466, .0050, 2), (.0440, .0010, 2)], ["H_Blue", "H_Black", "H_GreenDim"], HD, 128, 22)
dome("EyeG_Dome", EG @ Matrix.Translation((0, 0, -.0010)), .0446, .0370, "H_Eye", 80, 28)
lens = lambda L_, w_, a_: [(math.cos(a_) * u - math.sin(a_) * v_, math.sin(a_) * u + math.cos(a_) * v_) for u, v_ in [(L_ * c_, w_ * (1 - c_ * c_) * (1 if t < math.pi else -1)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False) for c_ in [math.cos(t)]]]
fx = 1 if (EG.to_3x3() @ V((1, 0, 0))).x < 0 else -1; G2 = EG @ Matrix.Translation((0, 0, -.0010)); lid = lambda P_, a_: [(math.cos(a_) * u - math.sin(a_) * v_, math.sin(a_) * u + math.cos(a_) * v_) for u, v_ in P_]
cut_ = lambda k: [(.0272 * k * math.cos(t), (.0058 if t < math.pi else .0070) * k * math.copysign(abs(math.sin(t)) ** .82, math.sin(t))) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
slit("EyeG_Rim", G2, .0446, .0370, lid([(u * 1.0, v_ * 1.0) for u, v_ in cut_(1.12)], fx * .27), .0003, "H_Black"); slit("EyeG_Light", G2, .0446, .0370, lid(cut_(1.), fx * .27), .0008, "H_Green")
pol = lambda P_: [(-fx * r_ * math.cos(math.radians(a_)), r_ * math.sin(math.radians(a_))) for r_, a_ in P_]          # angle from the nose side over the top to the temple
arc = lambda r0, a0, a1, k_=40: [(r0, a) for a in np.linspace(a0, a1, k_)]
BROW = [(.0690, -4), (.0755, 14), (.0815, 34), (.0880, 56), (.0915, 78), (.0925, 99), (.0905, 118), (.0885, 134), (.0800, 150)]
relief("EyeG_Brow", plane(EG @ Matrix.Translation((0, 0, -.0030))), pol(BROW + [(.0640, 158)] + arc(.0640, 150, 4) + [(.0650, -4)]), .0165, "H_Blue", .0034, [(pol([(r_ - .0050, a_ + (3 if a_ < 0 else 0)) for r_, a_ in BROW[1:-1]] + arc(.0705, 128, 20, 30)), -.0018, .0030)], .0018, skirt=.050)
for i, a_ in enumerate((214, 250, 286)):          # three stops, each lying in its own hollow
    d = V((-fx * math.cos(math.radians(a_)), math.sin(math.radians(a_)), 0)); bar(f"EyeG_Grip{i}", np.array([(EG @ (d * r_ + V((0, 0, h_))))[:] for r_, h_ in ((.0660, .0080), (.0700, .0062), (.0750, .0022), (.0800, -.0040), (.0830, -.0100))]), .0050, .0046, np.array(EG.to_3x3() @ V((0, 0, 1))), "H_Navy", HD, 2.2, 20)
p, n = SIDE(-1)(-.0720, 1.505); Q = on(V((-1.0, -.50, .1)), (0, 0, 1), p + n * .010); ring(Q, [(.0275, -.020, 0), (.0275, .0060, 0), (.0262, .0095, 0), (.0230, .0125, 0), (.0190, .0140, 0), (.0182, .0128, 1), (.0168, .0128, 1), (.0160, .0144, 0), (.0110, .0156, 0), (.0100, .0150, 1), (.0090, .0150, 1), (.0084, .0166, 0), (0, .0172, 0)], ["H_Blue", "H_Black"], name="Knob_R"); slab("Knob_R_Slot", Q @ Matrix.Rotation(.6, 4, "Z") @ Matrix.Translation((0, 0, .0169)), round_rect(.0120, .0030, .001), .0005, "H_Black", HD, 0)
Q = on(V((-.75, -1, .15)), (0, 0, 1), EG @ V((fx * .0770, .0330, -.0070))); ring(Q, [(.0150, -.030, 0), (.0150, .0060, 0), (.0140, .0080, 0), (.0118, .0086, 0), (.0108, .0076, 0), (.0100, .0040, 1), (.0060, .0064, 1), (0, .0072, 1)], ["H_Gun", "H_Red"], 48, "Lamp_R"); [slab(f"Lamp_R_Tab{i}", Q @ Matrix.Rotation(a_, 4, "Z") @ Matrix.Translation((.0160, 0, -.002)), round_rect(.0100, .0085, .002), .0075, "H_Gun", HD, .0014) for i, a_ in enumerate((.5, 3.6))]
for i, (y_, z_) in enumerate(((-.0700, 1.466),)): p, n = SIDE(1 if i else -1)(y_, z_); ring(frame(p + n * .0098, n), [(.0062, -.004, 1), (.0060, .0030, 1), (.0044, .0032, 0), (.0030, .0052, 0), (0, .0060, 0)], ["H_Red", "H_Gun"], 26, f"Lamp_Small{i}")
p, n = FRONT(.066, 1.470); ER = on(V((.32, -1, .02)), (0, 0, 1), V((.066, p.y + .010, 1.470))); lathe("EyeR_Seat", ER, [(.0440, -.016, 0), (.0440, .0040, 0), (.0428, .0064, 0), (.0400, .0074, 0), (.0385, .0060, 0)], "H_Dark", HD, 64, 25); dome("EyeR_Dome", ER @ Matrix.Translation((0, 0, .0040)), .0400, .0350, "H_Blue", 80, 28); G2 = ER @ Matrix.Translation((0, 0, .0040)); fy = 1 if (ER.to_3x3() @ V((1, 0, 0))).x > 0 else -1; ro = lambda P_, a, y0=0.: [(math.cos(a) * u - math.sin(a) * (v_ + y0), math.sin(a) * u + math.cos(a) * (v_ + y0)) for u, v_ in P_]     # red slit eye: a steel shutter
slit("EyeR_Slot", G2, .0400, .0350, ro([(-.0265, -.0085), (.0255, -.0080), (.0265, .0050), (-.0255, .0050)], fy * .14, -.004), .0003, "H_Black"); slit("EyeR_Lip", G2, .0400, .0350, ro([(-.0250, -.0072), (.0242, -.0068), (.0246, -.0012), (-.0248, -.0012)], fy * .14, -.004), .0007, "H_Lip"); slit("EyeR_Light", G2, .0400, .0350, ro(round_rect(.0480, .0052, .0022), fy * .14, -.0022), .0012, "H_Red")
for i in (0, 1): slit(f"EyeR_Vent{i}", G2, .0400, .0350, ro(round_rect(.0036, .0090, .0008), 0, .0135) if i == 0 else [(a + fy * .0070, b) for a, b in ro(round_rect(.0036, .0090, .0008), 0, .0135)], .0004, "H_Black")
for i, (y0, h_, w_) in enumerate(((.0450, .0360, .0265), (-.0430, .0180, .0150))): relief(f"EyeR_Tab{i}", plane(ER @ Matrix.Translation((0, y0, -.002))), round_rect(w_, h_, .0065), .0260 if i == 0 else .0170, "H_Blue", .0050, [], .0020, skirt=.006)
lathe("EyeR_Band", G2, [(.0404, -.002, 0), (.0412, .0010, 0), (.0412, .0040, 0), (.0400, .0056, 0)], "H_Gun", HD, 72, 25)
relief("Cheek_L", FRONT, fil([(.038, 1.438), (.104, 1.440), (.098, 1.418), (.062, 1.412), (.038, 1.416)], .003), .0135, "H_Magenta", .0020, [(fil([(.066, 1.434), (.098, 1.435), (.094, 1.423), (.066, 1.419)], .002), -.0014, .0008)], .0020)
p, n = FRONT(.084, 1.424); ring(frame(p + n * .012, n), [(.0112, -.003, 0), (.0112, .0100, 0), (.0100, .0118, 0), (.0076, .0118, 0), (.0068, .0098, 1), (0, .0112, 1)], ["H_Gun", "H_RedDim"], 32, "Cheek_Button"); q, m_ = FRONT(.050, 1.414); [tube(f"Cheek_Arm{i}", np.array([(p + n * (.015 + .004 * i))[:], ((p + q) / 2 + n * .017 + V((0, 0, .004 * i)))[:], (q + m_ * .015 + V((0, 0, -.008 * i)))[:]]), .0036, "H_Gun", HD, 12, .3) for i in (0, 1)]
for s, L in ((1, "L"), (-1, "R")):          # side of the jaw: thick plate, three rubber stops over its lower edge
    JF = aim(s, 50, -14); relief(f"Jaw_Side_{L}", JF, fil([(-.066, .034), (.012, .072), (.052, .074), (.070, .040), (.076, .000), (.072, -.037), (-.050, -.039), (-.068, -.010)] if s < 0 else [(-.060, .002), (.004, .006), (.018, .018), (.040, .012), (.070, .018), (.074, -.037), (-.050, -.039)], .005), .0095, "H_Blue", .0030, [(fil([(-.040, -.024), (.062, -.022), (.062, -.0245), (-.040, -.0265)], .0006), -.0026, .0009)] + ([(fil([(.026, -.002), (.066, .002), (.066, -.0155), (.030, -.0175)], .003), -.0024, .0012)] if s > 0 else []), .0024)
    for i, (u0, v0) in enumerate(((-.020, -.002), (.012, -.002)) if s > 0 else ((.050, -.002),)):
        P_ = [JF(u0 + .004 * k_, v0 - .008 * k_) for k_ in range(4)]; bar(f"Jaw_Stop_{L}{i}", np.array([(q + m_ * (.0105 if k_ < 3 else .008))[:] for k_, (q, m_) in enumerate(P_)]), .0056, .0052, np.array(P_[1][1]), "H_Navy", HD, 2.2, 18)
    p, n = JF(.058, .008) if s > 0 else JF(.030, .062); bolt(f"Jaw_Screw_{L}", p + n * .0095, n, .0050)
CK = aim(1, 45, -6); relief("Foam_Cheek", CK, fil([(-.078, .080), (-.010, .092), (.022, .082), (.046, .050), (.056, .010), (.052, -.020), (.036, -.044), (-.074, -.044)], .008), .0075, "H_Foam", .0040, [], .0036, uvs=(23., 13.3))          # beside the red eye the foam lies open, framed by a steel gasket
GK = [CK(*q) for q in ((.006, .092), (.034, .072), (.0550, .034), (.0575, -.008), (.048, -.030), (.032, -.046))]; X = spline([(q + m_ * .007)[:] for q, m_ in GK], 60); XN = np.array([V(np.interp(i / 59 * 5, range(6), [m_[c_] for _, m_ in GK]) for c_ in range(3)).normalized()[:] for i in range(60)]); bar("Gasket", X[:36], .0088, .0085, XN[:36], "H_Blue", HD, 4., 28); bar("Gasket_Low", X[34:], .0080, .0078, XN[34:], "H_Dark", HD, 4., 28); ring(frame(X[35], X[37] - X[33]), [(.0108, -.006, 0), (.0118, -.004, 0), (.0118, .004, 0), (.0108, .006, 0)], ["H_Gun"], 32, "Gasket_Joint")
p, n = CK(.030, .000); ring(frame(p + n * .008, n), [(.0145, -.006, 0), (.0145, .0030, 0), (.0132, .0052, 0), (.0112, .0056, 0), (.0104, .0040, 1), (.0094, .0040, 1), (.0090, .0064, 2), (.0054, .0074, 2), (0, .0076, 2)], ["H_Purple", "H_Black", "H_Gun"], 40, "Stud"); slab("Stud_Slot", frame(p + n * .0155, n, (0, .4, 1)), round_rect(.0110, .0022, .0006), .0005, "H_Black", HD, 0)
# respirator: soft body lofted from the bridge of the nose to the chin, valve in front
YV, ZV = -.196, 1.392; rows = []
for z_, w_, yf, yb in ((1.472, .006, -.172, -.160), (1.464, .015, -.183, -.150), (1.448, .026, -.190, -.142), (1.430, .037, -.193, -.136), (1.412, .046, -.194, -.130), (1.392, .051, -.193, -.126), (1.372, .050, -.189, -.124), (1.356, .042, -.182, -.124), (1.346, .028, -.172, -.126)):
    rows.append([(w_ * math.copysign(abs(math.cos(t)) ** .82, math.cos(t)), yb + (yf - yb) * abs(math.sin(t)) ** .80, z_) for t in np.linspace(0, math.pi, 29)] + [(-w_ * .6, yb + .006, z_), (0, yb + .008, z_), (w_ * .6, yb + .006, z_)])
rows = spline(np.array(rows).reshape(len(rows), -1), 40).reshape(40, -1, 3); k = rows.shape[1]; part("Mask", rows.reshape(-1, 3), [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(39) for i in range(k)] + [tuple(range(k)), tuple(39 * k + i for i in range(k))], "H_Rubber", HD, [(i * .3, j * .3) for j in range(40) for i in range(k)], 60)
edge = np.array([rows[j][0] for j in range(39, -1, -1)] + [rows[j][28] for j in range(40)]); tube("Mask_Lip", spline(edge[::3], 90), .0042, "H_Rubber", HD, 12)
VF = Matrix(((1, 0, 0, 0), (0, .05, -1, YV), (0, 1, .05, ZV), (0, 0, 0, 1))); lathe("Valve", VF, [(.0455, -.016, 0), (.0450, .0020, 0), (.0435, .0060, 0), (.0415, .0072, 1), (.0400, .0072, 1), (.0390, .0060, 0), (.0375, .0010, 2), (.0370, -.0060, 2), (0, -.0060, 2)], ["H_Rubber", "H_Gun", "H_Black"], HD, 72, 25)
for s in (1, -1):
    for i, y_ in enumerate((.0185, .0000, -.0170)): slab(f"Valve_Light{s}{i}", VF @ Matrix.Translation((s * .0225, y_, -.0050)), round_rect(.0190 if i == 1 else .0150, .0072, .0012), .0030, "H_Pink", HD, .0005)
    for i, (y0, y1) in enumerate(((.0125, .0085), (-.0070, -.0090), (-.0230, -.0260))): bar(f"Valve_Bar{s}{i}", np.array([(VF @ V((s * a, b, c_)))[:] for a, b, c_ in ((.008, y0, .0070), (.020, (y0 + y1) / 2, .0062), (.0365 if i < 2 else .0290, y1, .0010))]), .0036, .0034, np.array(VF.to_3x3() @ V((0, 0, 1))), "H_Dark", HD, 3., 14)
slab("Valve_Spine", VF @ Matrix.Translation((0, 0, -.004)), fil([(-.0070, -.0360), (.0070, -.0360), (.0105, -.0130), (.0125, .0100), (.0165, .0330), (-.0165, .0330), (-.0125, .0100), (-.0105, -.0130)], .003), .0150, "H_Dark", HD, .0022); slab("Valve_Grille_Frame", VF @ Matrix.Translation((0, .0215, .0100)), [(-.0088, -.0095), (.0088, -.0095), (.0135, .0100), (-.0135, .0100)], .0026, "H_Gun", HD, .0008)
for i in range(6): slab(f"Valve_Grille{i}", VF @ Matrix.Translation((0, .0146 + i * .0028, .0122)), round_rect(.0145 + i * .0012, .0014, .0005), .0014, "H_Chrome", HD, .0004)
for i, y_ in enumerate((-.0040, -.0220)): ring(VF @ Matrix.Translation((0, y_, .0100)), [(.0066, 0, 0), (.0066, .0040, 0), (.0054, .0052, 0), (.0042, .0050, 0), (.0036, .0030, 1), (0, .0030, 1)], ["H_Rubber", "H_RedDim" if i else "H_Black"], 28, f"Valve_Socket{i}")
# prints and small openings of the mask
def on_mask(x_, z_):
    o = MASK.ray_cast(V((x_, -.4, z_)), V((0, 1, 0))); return o[0], o[1]
MASK = ground([o for o in PARTS if o.name == "Mask"]); pm = lambda x0, z0: (lambda a, b: (lambda h: h[0] + h[1] * .0004)(on_mask(x0 + a, z0 + b))); star = [[(math.cos(t) * u - math.sin(t) * w_, math.sin(t) * u + math.cos(t) * w_) for u, w_ in ((-.0006, -.0014), (.0080, -.0021), (.0080, .0021), (-.0006, .0014))] for t in [math.pi / 2 + 2 * math.pi * i / 5 for i in range(5)]]
for i, l in enumerate(star): flat(f"Mask_Star{i}", pm(0, 1.4555), [l], 0, "H_White")
slabp = round_rect(.0230, .0056, .0005); flat("Mask_Label", pm(0, 1.4400), [slabp], 0, "H_Grey")
for s in (1, -1):
    h, n = on_mask(s * .0290, 1.4330); Q = frame(h, n, (0, 0, 1)); ring(Q, [(.0100, -.003, 0), (.0100, .0030, 0), (.0088, .0042, 0), (.0076, .0042, 0), (.0072, .0010, 1), (0, .0010, 1)], ["H_Rubber", "H_Black"], 40, f"Mask_Vent{s}"); ring(Q, [(.0026, .001, 0), (.0026, .0036, 0), (0, .0040, 0)], ["H_Chrome"], 18, f"Mask_VentHub{s}"); [bar(f"Mask_VentArm{s}{i}", np.array([(Q @ V((math.cos(a) * r_, math.sin(a) * r_, .0024)))[:] for r_ in (-.0078, 0, .0078)]), .0008, .0008, n, "H_Rubber", HD, 3., 8, 0) for i, a in enumerate((.6, .6 + math.pi / 2))]
    for i, z_ in enumerate((1.4120, 1.4000)): h, n = on_mask(s * .0405, z_); slab(f"Mask_Hole{s}{i}", frame(h - n * .0006, n, (0, 0, 1)), round_rect(.0085, .0050, .0024), .0010, "H_Black", HD, 0)
for off, r_, nm in ((.0125, .0021, "A"), (.0200, .0015, "B")):          # raised seams that run with the edge from the bridge of the nose down both sides
    for s in (1, -1):
        P_ = []
        for z_ in np.linspace(1.4560 - off * .5, 1.3660, 26):
            for x_ in np.arange(.056, .0, -.0004):
                h, n = on_mask(s * x_, z_)
                if h is not None: break
            h, n = on_mask(s * max(.0015, x_ - off), z_)
            if h is not None: P_.append((h + n * r_ * .25)[:])
        X = spline(P_, 60)
        for _ in range(12): X[1:-1] = X[1:-1] * .5 + (X[2:] + X[:-2]) * .25
        tube(f"Mask_Seam{nm}{s}", X, r_, "H_Rubber", HD, 12)
# canisters: grip ring, drum between two light bands with polished lips, stepped end with its button
for s, L in ((1, "L"), (-1, "R")):
    d = V((s * .80, -.42, -.40)).normalized(); o = V((s * .046, -.166, 1.380)); Q = on(d, (0, 0, 1), o) @ Matrix.Scale(1.08, 4)
    prof = [(.0230, -.012, 0), (.0285, -.004, 0), (.0300, .0000, 0), (.0300, .0110, 0), (.0285, .0125, 1), (.0285, .0150, 1), (.0310, .0155, 3), (.0322, .0165, 3), (.0322, .0180, 3), (.0310, .0188, 1), (.0300, .0190, 1), (.0300, .0225, 3), (.0318, .0230, 3), (.0322, .0240, 0), (.0318, .0252, 0), (.0305, .0258, 0), (.0302, .0480, 0), (.0290, .0486, 1), (.0290, .0520, 3), (.0308, .0524, 3), (.0318, .0534, 3), (.0318, .0560, 3), (.0304, .0572, 0), (.0290, .0574, 0), (.0286, .0610, 2), (.0268, .0638, 2), (.0236, .0644, 0), (.0230, .0628, 0), (.0196, .0628, 2), (.0190, .0656, 2), (.0164, .0662, 0), (.0158, .0644, 0), (.0144, .0644, 1), (.0140, .0668, 1), (.0120, .0682, 1), (0, .0686, 1)]
    lathe(f"Canister_{L}", Q, prof, ["H_Rubber", "H_Pink", "H_Gun", "H_Chrome"], HD, 88, 25)
    for i in range(16): a = 2 * math.pi * i / 16; slab(f"Canister_Grip_{L}{i}", Q @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.0292, 0, .0055)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), round_rect(.0070, .0110, .0018), .0034, "H_Rubber", HD, .0012)
    T_ = word("DANGER", .0400); front = max(range(72), key=lambda i: (Q.to_3x3() @ V((math.cos(i / 72 * 2 * math.pi), math.sin(i / 72 * 2 * math.pi), 0))).dot(V((0, -1, .10)))) / 72 * 2 * math.pi
    def rnd(a, b, Q=Q, fr=front, s=s): a, b = (-a, -b) if s > 0 else (a, b); t = fr + a / .0306; return Q @ V((.0306 * math.cos(t), .0306 * math.sin(t), .0370 + b))
    flat(f"Canister_Text_{L}", rnd, T_, 0, "H_Grey")
# cords: from the valve down and back up to the right canister; they hang freely
a = VF @ V((0, -.0040, .013)); b_ = V((-.085, -.198, 1.342)); 
for i, L_ in enumerate((.300, .322)): X = A.hang(np.array(a), np.array(A.unit((0, -.6, -.8))), np.array(b_) + np.array((.004 * i, 0, 0)), np.array(A.unit((0, -.2, -1.))), L_, n=20); tube(f"Cord{i}", spline(X, 120), .0021, "H_Cord", HD, 10); 
ring(frame(b_ + V((.002, .004, .010)), (0, -.2, -1)), [(.0050, -.006, 0), (.0062, .000, 0), (.0062, .0080, 0), (.0050, .0105, 0), (0, .0105, 0)], ["H_Rubber"], 24, "Cord_Socket")
# ---- underside and neck
loop = []
for a in np.linspace(0, 2 * math.pi, 96, endpoint=False):
    lo, hi = -1.2, .2
    for _ in range(40):
        m_ = (lo + hi) / 2; q = sk(a, m_)[0]; lo, hi = (m_, hi) if q.z < cut(q) else (lo, m_)
    loop.append(np.array(sk(a, hi, -.004)[0]))
loop = np.array(loop); NC = np.array((0, -.020, 1.392)); t_ = np.linspace(0, 2 * math.pi, 96, endpoint=False); inner = NC + np.c_[np.sin(t_) * .050, -np.cos(t_) * .046, np.zeros(96)]; rows = []
for u, h_ in ((0, .010), (0, .002), (.12, .001), (.16, .006), (.40, .007), (.44, .003), (.52, .003), (.56, .007), (.80, .008), (.84, .003), (1, .003), (1, .012)): rows.append(loop * (1 - u) + inner * u + np.array((0, 0, h_)))
part("Base_Plate", np.concatenate(rows), [(j * 96 + i, j * 96 + (i + 1) % 96, (j + 1) * 96 + (i + 1) % 96, (j + 1) * 96 + i) for j in range(len(rows) - 1) for i in range(96)], "H_Dark", HD, None, 30)
for i in range(10): a = 2 * math.pi * (i + .5) / 10; q = NC + np.array((math.sin(a) * .060, -math.cos(a) * .055, .0)); bolt(f"Base_Bolt{i}", (q[0], q[1], q[2] + .003), (0, 0, -1), .0032)
lathe("Neck_Ring", Matrix.Translation(V(NC)) @ Matrix.Diagonal((1, .92, 1, 1)), [(.0500, .008, 0), (.0530, .006, 0), (.0530, -.003, 0), (.0515, -.005, 1), (.0490, -.005, 1), (.0480, -.008, 0), (.0440, -.010, 0), (.0430, -.004, 2)], ["H_Gun", "H_Purple", "H_Black"], HD, 72, 25)
n_, L_ = 72, 72; rows = []                                                                                     # bellows; its lower end stands inside the collar of the suit
for j in range(n_ + 1):
    u = j / n_; z_ = 1.312 + (1.388 - 1.312) * u; c_ = V((0, -.017 - .003 * u, z_)); k_ = .0425 + .0030 * (abs(math.cos(u * math.pi * 7)) ** .7 * 2 - 1); rows += [c_ + V((math.cos(2 * math.pi * i / L_) * k_, math.sin(2 * math.pi * i / L_) * k_ * .86, 0)) for i in range(L_)]
part("Neck_Bellows", rows, [(j * L_ + i, j * L_ + (i + 1) % L_, (j + 1) * L_ + (i + 1) % L_, (j + 1) * L_ + i) for j in range(n_) for i in range(L_)], "H_Rubber", "neck", None, 80)
for s in (1, -1): tube(f"Neck_Lead{s}", spline([(s * .030, .030, 1.318), (s * .034, .036, 1.345), (s * .036, .034, 1.372), (s * .038, .026, 1.396)], 40), .0036, "H_HoseM", "neck", 14, 0)
# ---- size: modelled at the size that would fit over a head; as the head itself it is smaller and stands a little higher, clear of the collar.  The bellows narrow and stretch to meet it
SIZE, LIFT = float(os.environ.get("SIZE", .80)), float(os.environ.get("LIFT", .022))
for o in PARTS:
    P_ = np.array([o.matrix_world @ v.co for v in o.data.vertices]); I_ = o.matrix_world.inverted()
    if o["bone"] == "head": P_ = NC + (P_ - NC) * SIZE + np.array((0, 0, LIFT))
    else: u = np.clip((P_[:, 2] - 1.325) / .060, 0, 1); u = u * u * (3 - 2 * u); P_[:, :2] = NC[:2] + (P_[:, :2] - NC[:2]) * (1 - (1 - SIZE) * u)[:, None]; P_[:, 2] += LIFT * u
    for v, q in zip(o.data.vertices, P_): v.co = I_ @ V(q)
    o.data.update()
bpy.ops.outliner.orphans_purge(do_recursive=True)
for m in list(bpy.data.materials): m.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1])); print("PARTS", len(PARTS), "TRIS", sum(len(p.vertices) - 2 for o in PARTS for p in o.data.polygons))
