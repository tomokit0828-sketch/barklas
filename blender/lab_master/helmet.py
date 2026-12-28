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
from shapely.geometry import LineString, box as shbox
from photo import tri, tris, at, pp, px, line, flipx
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
W("H_Skull", "868878", .36, .80, .10, normal=ham, strength=.55, note="Hammered steel, aged"); W("H_Blue", "3d4662", .36, .45, .15, normal=gr, strength=.25, note="Steel, blue-grey paint"); W("H_Foam", "150e1b", .78, normal=hx, strength=1., note="Hexagon foam"); W("H_Purple", "7212a4", .42, 0, .12, normal=gr, strength=.18, note="Purple paint")
W("H_Cloth", "b01018", .8, emit=.25, note="Red cloth"); W("H_Key", "e2e2e0", .30, .2, note="White key"); W("H_Pale", "8d8480", .42, .8, normal=gr, strength=.3, note="Pale steel"); W("H_Pleat", "6a1656", .40, 0, .2, normal=gr, strength=.18, note="Dark magenta polymer"); W("H_Pipe", "261a1b", .45, .2, note="Rubber hose, brown black"); W("H_Lamp", "ff3a3e", .3, emit=.9, note="Lamp glass, front"); W("H_Teal", "0c7f84", .4, emit=.3, note="Indicator, teal"); W("H_Rod", "15171b", .42, .3, note="Strap, dark"); W("H_Navy", "1b2036", .32, .3, .2, note="Rubber-coated stop"); W("H_GreenDim", "0a5a05", .5, emit=.25, note="Glow in the eye socket"); W("H_Lip", "96404c", .4, emit=.10, note="Slit, lit from inside"); W("H_PurpleHex", "5e1092", .46, 0, .1, normal=hx, strength=.55, note="Purple grip surface"); W("H_Can", "1d1d20", .60, .15, normal=gr, strength=.45, note="Cast housing, matt black"); W("H_Magenta", "94307a", .42, 0, .25, normal=gr, strength=.18, note="Magenta polymer"); W("H_HoseM", "740f49", .38, 0, .2, note="Silicone hose, magenta"); W("H_HoseR", "cf1512", .36, 0, .2, note="Silicone hose, red"); W("H_Rubber", "121114", .62, normal=gr, strength=.3, note="Rubber, black"); W("H_Cushion", "0e0d10", .55, note="Leather cushion")
W("H_Gun", "5f565a", .40, .9, normal=gr, strength=.22, note="Gunmetal"); W("H_Dark", "26262a", .45, .6, normal=gr, strength=.4, note="Cast alloy, dark"); W("H_Chrome", "8e9a93", .24, .95, note="Polished steel"); W("H_BlueTab", "17409c", .4, 0, .3, note="Blue polymer"); W("H_Black2", "0c0c0f", .22, 0, .5, note="Rubber sleeve, glossy"); W("H_White", "d6d4d2", .55, note="Print, white"); W("H_Grey", "8b8a8c", .5, note="Print, grey"); W("H_Black", "010101", .6, note="Opening")
W("H_Green", "0fd800", .3, emit=.6, note="Light guide, green"); W("H_Red", "f00a04", .3, emit=.7, note="Light guide, red"); W("H_RedDim", "a11410", .25, emit=.7, coat=1., note="Lamp glass, red"); W("H_Pink", "ff0a55", .40, emit=.45, note="Light band, pink"); W("H_Cord", "ff0f55", .45, emit=.35, note="Cord, pink"); W("H_Eye", "17213f", .40, .45, .2, note="Eye dome, dark glass")
[materials.apply(m) for m in bpy.data.materials]          # metal, gloss, index of refraction, coat, sheen: materials.py
LOGO = json.load(open(os.path.join(HERE, "..", "radio_pack", "logo_outline.json"))); BOLT = [c for c in LOGO if np.mean([p[1] for p in c]) > -.12]; LET = [c for c in LOGO if c not in BOLT]
def screen(name, draw):
    im = Image.new("RGB", (512, 512), (13, 17, 14)); d = ImageDraw.Draw(im); [d.line((0, q, 512, q), fill=(18, 24, 18)) for q in range(0, 512, 6)]; draw(d); a = np.asarray(im.transpose(Image.FLIP_TOP_BOTTOM), np.float32) / 255; i = bpy.data.images.new(name, 512, 512); i.pixels.foreach_set(np.dstack([a, np.ones((512, 512), np.float32)]).ravel()); i.pack()
    m = W(name, "101410", .6, note="Display"); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = i; nt.links.new(t.outputs[0], b.inputs["Base Color"]); nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.6
G_ = (90, 255, 30)
def low(d):
    pts = np.array(max(BOLT, key=len)); pts = (pts - pts.min(0)) / (pts.max(0) - pts.min(0)); d.polygon([(165 + p[0] * 260, 335 - p[1] * 175) for p in pts], fill=G_)
    for q, w in enumerate((104, 52)): [d.rectangle((58 + 13 * i, 56 + 26 * q, 66 + 13 * i, 70 + 26 * q), fill=G_) for i in range(w // 13)]
    d.line((62, 120, 150, 120, 172, 160), fill=G_, width=4); [d.rectangle((262 + 14 * i, 392, 270 + 14 * i, 396), fill=(50, 150, 28)) for i in range(9)]; [d.rectangle((262 + 14 * i, 478, 270 + 14 * i, 482), fill=(50, 150, 28)) for i in range(9)]
def high(d):
    d.rectangle((0, 0, 511, 46), fill=(52, 84, 20)); [d.line((k, 60, k, 500), fill=(26, 52, 20), width=2) for k in range(16, 160, 9)]; d.line((150, 60, 150, 500), fill=(60, 110, 30), width=3)
    for q in range(8): d.line((372, 96 + 46 * q, 470, 96 + 46 * q), fill=(70, 110, 60), width=5)
    [d.rectangle((424, 70 + 34 * q, 434, 92 + 34 * q), fill=(210, 235, 200)) for q in range(12)]
screen("H_Screen_Low", low); screen("H_Screen_High", high)

# ---- the skull: everything else is placed on it
C, RX, RY, RT, RB, PW = V((0, .008, 1.530)), .141, .146, .128, .178, 2.6          # fuller than an ellipsoid: broad temples, high forehead
def grad(p): rz = RT if p.z > 0 else RB; return V([math.copysign((abs(c) / q) ** (PW - 1) / q, c) for c, q in zip(p, (RX, RY, rz))])
def sk(a, e, off=0.):
    """a = turn from the front to the wearer's left, e = height angle (radians)."""
    rz = RT if e > 0 else RB; u = (math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)); k = sum(abs(c) ** PW for c in u) ** (-1 / PW); p = V((RX * u[0] * k, RY * u[1] * k, rz * u[2] * k)); n = grad(p).normalized(); return C + p + n * off, n
def hit(o, d):
    """Where a line meets the skull from outside, with the normal there."""
    o, d = V(o) - C, V(d).normalized(); x = o + d * (-o.dot(d) - .6)
    for _ in range(60):
        rz = RT if x.z > 0 else RB; h = ((abs(x.x) / RX) ** PW + (abs(x.y) / RY) ** PW + (abs(x.z) / rz) ** PW) ** (1 / PW); m = grad(x) * h ** (1 - PW) @ d
        if m >= -.02:                         # just past the edge as seen from there: the nearest place on the rim
            f_ = lambda q: ((abs(q.x) / RX) ** PW + (abs(q.y) / RY) ** PW + (abs(q.z) / (RT if q.z > 0 else RB)) ** PW) ** (1 / PW); a_, b_ = -.3, .3; x0 = o + d * -o.dot(d)
            for _ in range(50):
                c_, e_ = a_ + (b_ - a_) * .382, a_ + (b_ - a_) * .618
                if f_(x0 + d * c_) < f_(x0 + d * e_): b_ = e_
                else: a_ = c_
            x = x0 + d * a_; h = f_(x)
            if h > 1.30: raise ValueError(f"misses the skull {h:.2f}")
            x = x / h; break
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
def trace(view, h=0., flip=False):
    """Outlines read off a picture, laid on the skull; h = height of the part, so that its top is what lines up with the picture.  flip: for the other side of the head."""
    def ray(u, w):
        o, d = line(view, *px(u, w)); n = V()
        for _ in range(3 if h else 1): p, n = hit(o - n * h, d)
        return (flipx(p), flipx(n)) if flip else (p, n)
    return ray
def onplane(view, p0_, n_, flip=False):
    """The same on a flat face through p0_."""
    p0_, n_ = V(p0_), V(n_).normalized()
    def ray(u, w): o, d = line(view, *px(u, w)); q = o + d * ((p0_ - o).dot(n_) / d.dot(n_)); return (flipx(q), flipx(n_)) if flip else (q, n_)
    return ray
def spot(view, x, y, flip=False, h=0.): return trace(view, h, flip)((x - 478) / 2150., (544 - y) / 2150.)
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
    for _ in range(60): X[4:-4] = X[4:-4] * .4 + (X[5:-3] + X[3:-5]) * .3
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
        for i in range(na): a, e = 2 * math.pi * i / na, math.radians(-66 + 156 * j / ne) if j < ne else math.pi / 2 - 1e-4; v.append(sk(a, e, d - dent(a, e))[0])
k = na * (ne + 1); keep = {}
for j in range(ne):
    for i in range(na):
        q = [j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i]; c = sum((v[a] for a in q), V()) / 4
        if c.z > cut(c) and not (abs(c.x) < .0400 and c.y < -.05 and 1.462 < c.z < 1.618): f.append(tuple(q)); f.append(tuple(a + k for a in q[::-1])); [keep.__setitem__(tuple(sorted(e)), keep.get(tuple(sorted(e)), 0) + 1) for e in zip(q, q[1:] + q[:1])]
f += [(a, b, b + k, a + k) for (a, b), n in keep.items() if n == 1]; used = sorted({a for q in f for a in q}); ix = {a: i for i, a in enumerate(used)}; part("Skull", [v[a] for a in used], [tuple(ix[a] for a in q) for q in f], "H_Skull", HD, [((a % na) / na * 5, (a % k) // na / ne * 3) for a in used], 50)

# ---- forehead window: dark recess, upper and lower display, lamp on its arm
Yf = lambda z_: FRONT(0, z_)[0].y
zz = np.linspace(1.455, 1.624, 24); v = [(x_, Yf(z_) + d_, z_) for z_ in zz for x_, d_ in ((-.0415, .003), (-.0415, .034), (.0415, .034), (.0415, .003))]; part("Window_Box", v, [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(23) for i in range(3)] + [(0, 1, 2, 3), (92, 93, 94, 95)], "H_Black", HD)
def panel(name, x0, x1, z0, z1, d0, d1, mat): return part(name, [(a, Yf(b) + d_, b) for a, b, d_ in ((x0, z0, d0), (x1, z0, d0), (x1, z1, d1), (x0, z1, d1))], [(0, 1, 2, 3)], mat, HD, [(0, 0), (1, 0), (1, 1), (0, 1)])
Zf = lambda y_: at("F", 500, y_, 1, -.130).z
Xf = lambda x_: at("F", x_, 500, 1, -.130).x
FX = lambda x_, z_, y_: Matrix(((1, 0, 0, x_), (0, 0, -1, y_), (0, 1, 0, z_), (0, 0, 0, 1)))
panel("Screen_Low", Xf(438), Xf(572), Zf(566), Zf(452), .010, .010, "H_Screen_Low"); panel("Screen_High", Xf(412), Xf(582), Zf(426), Zf(340), .012, .016, "H_Screen_High")
z0_, z1_ = Zf(341), Zf(316); v = [(x_, Yf(z_) + .020 + .0035 * math.sin(x_ * 420), z_) for z_ in (z0_, z1_) for x_ in np.linspace(-.041, .041, 60)]; part("Window_Red", v, [(i, i + 1, 61 + i, 60 + i) for i in range(59)], "H_Cloth", HD)          # red cloth behind the lamp
relief("Window_Beam", plane(FX(0, Zf(292), Yf(Zf(292)) + .014)), round_rect(.0820, .0190, .002), .0080, "H_Dark", .0030, [], .0024)
relief("Console", plane(FX(0, Zf(433), Yf(Zf(433)) + .010)), round_rect(.0820, .0078, .001), .0070, "H_Dark", .0016, [], .0016)
for i, x_ in enumerate((458, 549)): slab(f"Console_Key{i}", FX(Xf(x_), Zf(430), Yf(Zf(430)) + .0025), round_rect(.0062, .0036, .0008), .0016, "H_Grey", HD, .0006)
slab("Screen_Rim", FX((Xf(440) + Xf(572)) / 2, Zf(451), Yf(Zf(451)) + .008), round_rect(Xf(572) - Xf(440), .0016, .0004), .0020, "H_White", HD, .0004); slab("Screen_Post", FX(Xf(440), Zf(508), Yf(Zf(508)) + .008), round_rect(.0016, Zf(451) - Zf(566), .0004), .0020, "H_White", HD, .0004)
n0 = V((0, -.60, .80)); p0 = V((0, -.122, 1.655)) - n0 * .030; M = frame(p0, n0, (1, 0, 0)); T_ = lambda h_: plane(M @ Matrix.Translation((0, 0, h_)))
relief("Turret_Base", T_(-.004), round_rect(.0740, .0660, .0290, 10), .0110, "H_Gun", .0040, [(round_rect(.0610, .0540, .0240, 10), -.0022, .0012)], .0022, skirt=.034); relief("Turret_Step", T_(.004), round_rect(.0560, .0560, .0250, 10), .0090, "H_Gun", .0040, [], .0022)
relief("Turret_Tower", T_(.008), round_rect(.0400, .0490, .0190, 10), .0200, "H_Gun", .0014, [(round_rect(.0310, .0400, .0145, 10), -.0120, .0010, 1)], .0014, mats=["H_Gun", "H_Black"]); relief("Turret_Lip", T_(.0165), round_rect(.0425, .0515, .0200, 10), .0050, "H_Gun", .0012, [(round_rect(.0380, .0470, .0180, 10), -.0040, .0005)], .0014)
a0, a1 = Zf(338), Zf(258); arm_ = lambda u, w: (lambda h: h)(FRONT(u, w)); relief("Lamp_Arm", arm_, [(-.0165, a0), (.0165, a0), (.0155, a1), (-.0155, a1)], .0100, "H_Gun", .0030, [([(x_ - .0018, a0 - .001), (x_ + .0018, a0 - .001), (x_ + .0018, a1 + .001), (x_ - .0018, a1 + .001)], -.0040, .0014) for x_ in (-.0060, .0060)], .0014, off=.0060, skirt=.0090)
lc = tri(F=(510, 378), L=(234, 392), R=(785, 388)); ring(frame((0, lc.y + .020, lc.z), (0, -1, 0)), [(.0185, -.012, 0), (.0205, -.0100, 0), (.0215, -.0060, 0), (.0215, .0040, 0), (.0205, .0056, 1), (.0205, .0068, 1), (.0222, .0078, 0), (.0225, .0100, 0), (.0225, .0190, 0), (.0215, .0214, 0), (.0190, .0222, 0), (.0160, .0216, 0), (.0136, .0190, 0), (.0130, .0170, 1), (.0122, .0170, 2), (.0110, .0190, 2), (.0070, .0205, 2), (0, .0210, 2)], ["H_Gun", "H_Black", "H_Lamp"], name="Lamp_Front", n=72)
# ---- foam bands, blue ribs, headband
ov = lambda P_, s: [(s * a, b * DG) for a, b in P_][::s]
pick = lambda V_, P_: pp(P_)
for s, L in ((1, "L"), (-1, "R")):
    inn, out_ = ((.0385, -34), (.0400, 0), (.0415, 30), (.0430, 60), (.0425, 90), (.0410, 120), (.0385, 160), (.0360, 194)), ((.0760, 194), (.0840, 160), (.0800, 120), (.0760, 90), (.0740, 60), (.0760, 30), (.0800, 0), (.0760, -34))
    relief(f"Foam_{L}", OVER, fil(ov(inn + out_, s), .02), .0085, "H_Foam", .0045, [], .0036, uvs=(15.6, 9.))
    X = spline([(lambda h: h[0] + h[1] * .0060)(OVER(s * (a - .0005), b * DG))[:] for a, b in inn], 140); tube(f"Foam_Piping_{L}", X, .0030, "H_Rubber", HD, 14)
    fl, fr = s < 0, s > 0                     # L and B show the wearer's left, R the right
    Rf = lambda h_: trace("L", h_, fl); Rb = lambda h_: trace("B", h_, fl); Rr = lambda h_: trace("R", h_, fr)
    relief(f"Rib_{L}", Rf(.014), fil(pp([(440, 224), (500, 200), (556, 205), (556, 240), (530, 254), (500, 268), (465, 305), (443, 341), (366, 326), (383, 283), (424, 284), (432, 262), (428, 240)]), .003), .0140, "H_Blue", .0030, [(pp([(498, 226), (472, 246), (454, 276), (474, 256)]), -.0034, .0014), (pp([(480, 250), (454, 284), (436, 312), (464, 284)]), -.0034, .0014), (pp([(516, 218), (488, 230), (466, 254), (494, 240)]), -.0028, .0014)], .0018)
    relief(f"Rib_Step_{L}", Rf(.0155), fil(pp([(366, 320), (446, 336), (458, 362), (456, 370), (363, 345)]), .002), .0155, "H_Blue", .0020, [], .0018)
    relief(f"Rib_Shoe_{L}", Rf(.019), fil(pp([(363, 341), (457, 366), (444, 427), (426, 438), (354, 405), (351, 390)]), .004), .0190, ["H_Blue", "H_Black"], .0030, [(pp([(348, 388), (450, 421), (440, 446), (346, 412)]), -.0030, .0030), (fil(pp([(369, 404), (424, 429), (422, 437), (367, 412)]), .0012), -.0080, .0010, 1)], .0016)
    relief(f"Rib_Clip_{L}", Rf(.019), fil(pp([(364, 252), (378, 240), (412, 238), (431, 254), (414, 284), (400, 286), (370, 266)]), .003), .0190, "H_Blue", .0036, [], .0018)
    relief(f"Rear_Rib_{L}", Rb(.014), fil(pp([(252, 262), (264, 243), (322, 212), (327, 224), (322, 254), (318, 297), (320, 354), (245, 388), (249, 330)]), .003), .0140, "H_Blue", .0030, [(pp([(281, 262), (264, 292), (257, 332), (270, 296)]), -.0034, .0014), (pp([(274, 256), (262, 268), (256, 296), (266, 276)]), -.0030, .0012)], .0018)
    relief(f"Rear_Step_{L}", Rb(.0155), fil(pp([(320, 347), (321, 360), (242, 394), (245, 379)]), .002), .0155, "H_Blue", .0020, [], .0018)
    relief(f"Rear_Shoe_{L}", Rb(.019), fil(pp([(321, 355), (321, 420), (256, 453), (242, 434), (242, 390)]), .004), .0190, ["H_Blue", "H_Black"], .0030, [(pp([(326, 398), (326, 430), (252, 464), (236, 436)]), -.0030, .0030), (fil(pp([(256, 439), (296, 421), (299, 427), (258, 447)]), .0012), -.0080, .0010, 1)], .0016)
    relief(f"Rear_Clip_{L}", Rb(.019), fil(pp([(290, 268), (350, 251), (358, 262), (350, 276), (324, 283), (318, 294), (293, 303), (288, 290)]), .003), .0190, "H_Blue", .0036, [], .0018)
    # side plate behind the temple with its round cover and screw; pale steel plate with a round cover below it
    if s < 0: relief(f"Rear_Side_{L}", Rr(.012), fil(pp([(268, 250), (300, 236), (306, 330), (313, 346), (310, 363), (252, 376), (224, 394), (196, 392), (178, 362), (196, 322), (226, 300)]), .003), .0120, "H_Blue", .0026, [(pp([(188, 352), (246, 322), (246, 326), (196, 356)]), -.0026, .0010)], .0020)
    if s < 0: p, n = spot("R", 236, 290, fr, .012); ring(frame(p + n * .010, n), [(.0165, -.008, 0), (.0165, .0020, 0), (.0150, .0036, 0), (.0130, .0036, 0), (.0122, .0024, 1), (.0114, .0024, 1), (.0106, .0036, 0), (0, .0040, 0)], ["H_Skull", "H_Black"], name=f"Rear_Cover_{L}"); 
    if s < 0: p, n = spot("R", 275, 300, fr, .012); bolt(f"Rear_Screw_{L}", p + n * .0115, n, .0062)
    if s < 0: relief(f"Low_Plate_{L}", Rr(.008), fil(pp([(200, 388), (250, 376), (292, 372), (318, 420), (344, 486), (300, 494), (236, 480), (190, 466), (180, 420)]), .004), .0080, "H_Pale", .0026, [], .0022)
    if s < 0: p, n = spot("R", 243, 426, fr, .008); ring(frame(p + n * .0070, n), [(0, .0036, 0), (.0118, .0036, 0), (.0124, .0024, 1), (.0132, .0024, 1), (.0140, .0040, 0), (.0152, .0036, 0), (.0160, 0, 0)], ["H_Pale", "H_Black"], name=f"Low_Cover_{L}")
    if s > 0: relief("Rear_Panel", trace("L", .012), fil(pp([(735, 270), (757, 280), (797, 348), (793, 400), (756, 450), (738, 447), (720, 409), (716, 379), (742, 326)]), .003), .0120, ["H_Pale", "H_Black"], .0026, [(fil(pp([(748, 374), (757, 430), (749, 440), (737, 384)]), .001), -.0026, .0010), (pp([(764, 326), (770, 330), (762, 356), (757, 350)]), -.0024, .0008), (pp([(778, 344), (784, 350), (772, 380), (767, 374)]), -.0024, .0008)], .0020)
    # red hose laid round the side of the skull
    P_ = [spot("R", x_, y_, fr, .004) for x_, y_ in ((308, 324), (345, 296), (395, 272), (450, 260), (505, 263), (558, 291), (598, 328), (612, 350))]; pipe(f"Hose_Side_{L}", [(p + n * .0035)[:] for p, n in P_], .0068, "H_HoseR")
    # bearing of the bracket, purple dial with its square key, socket of the magenta side hose
    p, n = spot("R", 462, 403, fr); n = V((s, .0, .0)); ring(frame(p - n * .006, n), [(.0262, 0.0000, 0), (.0262, 0.0070, 0), (.0245, 0.0095, 0), (.0218, 0.0095, 0), (.0208, 0.0076, 1), (.0190, 0.0076, 1), (.0180, 0.0125, 0), (.0172, 0.0137, 0), (.0166, 0.0170, 0), (.0172, 0.0180, 0), (.0172, 0.0205, 0), (.0160, 0.0215, 0), (0, .0215, 0)], ["H_Gun", "H_Dark"], name=f"Bearing_{L}")
    p, n = spot("R", 556, 389, fr); D_ = frame(p + n * .0070, n, (0, 0, 1)); ring(D_, [(.0190, -.014, 0), (.0232, .0000, 0), (.0232, 0.0060, 0), (.0218, 0.0090, 0), (.0206, 0.0096, 0), (.0202, 0.0096, 1), (.0190, 0.0096, 1), (.0186, 0.0096, 0), (.0140, 0.0108, 0), (.0128, 0.0140, 0), (0, .0140, 0)], ["H_Purple", "H_White"], name=f"Dial_{L}")
    slab(f"Dial_Key_{L}", D_ @ Matrix.Rotation(.26 * s, 4, "Z") @ Matrix.Translation((0, 0, .0130)), round_rect(.0165, .0165, .0020), .0085, "H_Key", HD, .0018); [slab(f"Dial_Slit_{L}{i}", D_ @ Matrix.Rotation(.26 * s, 4, "Z") @ Matrix.Translation(((i - 1) * .0036, 0, .0216)), round_rect(.0019, .0092, .0005), .0002, "H_Black", HD, .0) for i in range(3)]
# purple headband: two rails with a slot over the crown, held off the skull, ending over the temples
def crown(z_):
    lo, hi = 0., math.pi / 2
    for _ in range(40):
        m_ = (lo + hi) / 2; lo, hi = (m_, hi) if ACROSS(-.030, m_ * .15)[0].z < z_ else (lo, m_)
    return math.degrees(lo)
eA, eS, eT = crown(1.600), crown(1.612), crown(1.650)
for s, L in ((1, "L"), (-1, "R")):
    o_ = lambda P_: [(a - .032, (b if s > 0 else 180 - b) * DG) for a, b in P_][::s]
    relief(f"Band_{L}", ACROSS, fil(o_([(-.0110, 90.4), (.0110, 90.4), (.0120, eT + 6), (.0130, eS), (.0150, eA), (-.0150, eA), (-.0140, eS), (-.0125, eT + 6)]), .003), .0060, ["H_Purple", "H_Black"], .0022, [(fil(o_([(-.0050, eT + 8), (.0050, eT + 8), (.0068, eS + 1), (-.0072, eS + 1)]), .004), -.0050, .0012, 1)], .0016, off=.0070, skirt=.0050, back=True)
# ---- headphones
for s, L in ((1, "L"), (-1, "R")):
    E = V((s * .1170, -.023, 1.462)); n = V((s * .95, .0, -.30)).normalized(); F_ = on(n, (0, 0, 1), E); r_ = F_.to_3x3()
    ring(F_, [(.034, -.014, 0), (.050, -.015, 0), (.0565, -.012, 0), (.0590, -.006, 0), (.0585, .000, 0), (.0560, .0030, 0), (.0560, .0045, 1), (.0600, .0055, 1), (.0628, .0085, 1), (.0636, .0130, 1), (.0632, .0180, 1), (.0612, .0225, 1), (.0580, .0252, 1), (.0560, .0260, 2), (.0540, .0265, 2), (.0530, .0258, 1), (.0520, .0264, 1), (.0512, .0250, 4), (.0504, .0250, 4), (.0502, .0280, 3), (.0494, .0305, 3), (.0480, .0315, 3), (.0466, .0308, 3), (.0430, .0290, 3), (.0402, .0268, 3), (.0394, .0240, 4), (.0350, .0240, 4)], ["H_Cushion", "H_Purple", "H_Grey", "H_Chrome", "H_Black"], 96, f"Ear_{L}")
    circ = lambda r, cx=0., cy=0., k_=56: [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, k_, endpoint=False)]; g_ = s * .92; rot = lambda P_, a_, dx=0., dy=0.: [(math.cos(a_) * u - math.sin(a_) * v_ + dx, math.sin(a_) * u + math.cos(a_) * v_ + dy) for u, v_ in P_]
    relief(f"Ear_Disc_{L}", plane(F_ @ Matrix.Translation((0, 0, .0270))), circ(.0355), .0135, "H_PurpleHex", .0018, [(rot(round_rect(.0620, .0170, .0080, 8), g_), -.0035, .0022)], .0018, uvs=(26., 15.)); bar(f"Ear_Grip_{L}", np.array([(F_ @ V((u * math.cos(g_), u * math.sin(g_), .0372)))[:] for u in np.linspace(-.024, .020, 12) * (-s)]), .0042, .0050, np.array(n), "H_Purple", HD, 2.6, 18)
    dash = lambda dx, dy, k_, m_: [slab(f"Ear_Dash_{L}{k_}{i}", F_ @ Matrix.Translation((0, 0, .0401)) @ Matrix.Rotation(g_, 4, "Z") @ Matrix.Translation((dx + i * .0048, dy, 0)), round_rect(.0024, .0088, .0006, 2, .25), .0011, "H_Green", HD, 0) for i in range(m_)]
    dash(-.0040 if s < 0 else -.0090, .0135, 0, 4); dash(-.0060 if s < 0 else -.0070, -.0112, 1, 4); (s < 0 and dash(-.0040, -.0212, 2, 4)); ring(F_ @ Matrix.Translation((-s * .0290, -.0170, .0328)), [(0, .0030, 0), (.0036, .0028, 0), (.0046, .0014, 0), (.0046, -.001, 0)], ["H_Green"], 28, f"Ear_Lamp_{L}")
    # aerial: thick blade on two rubber-sleeved pins; its face is laid out on the picture from the right
    A0, A1, A2 = tri(F=(133, 546), R=(405, 543)), tri(F=(90, 612), R=(353, 610)), tri(F=(10, 440), R=(122, 426), B=(948, 435)); wn = (A1 - A0).cross(A2 - A0).normalized(); wn = wn if wn.x < 0 else -wn; fr = s > 0; AP = onplane("R", A0, wn, fr); wn = flipx(wn) if fr else wn
    relief(f"Aerial_{L}", AP, pp([(136, 423), (388, 520), (406, 543), (369, 549), (352, 613), (339, 606), (240, 520), (121, 442), (118, 430)]), .0130, "H_Purple", .0016, [(pp([(264, 514), (313, 545), (337, 587), (292, 561)]), -.0040, .0010, 1)], .0016, off=-.0130, skirt=0, mats=["H_Purple", "H_Dark"], back=True)
    relief(f"Aerial_Light_{L}", AP, pp([(116, 436), (121, 418), (137, 423), (137, 437), (245, 503), (243, 518), (232, 521), (152, 463)]), .0136, "H_Green", .0014, [], .0014, off=-.0132, skirt=0, back=True)
    run = -1 if fr else 1; c_, d_ = np.array((306., 505.)), np.array((127., 53.)); d_ /= np.linalg.norm(d_); e_ = np.array((d_[1], -d_[0])); pr = lambda c0, dx, dy: (lambda a, b: (lambda h: h[0] + h[1] * .0004)(AP(*[(q - o_) / 2150. * g_ for q, o_, g_ in zip(c0 + dx * run * a * 2150 + dy * b * 2150, (478, 544), (1, -1))])))
    flat(f"Aerial_Name_{L}", pr(c_, d_, e_), letters(LET, .0610), 0, "H_White"); flat(f"Aerial_Bolt_{L}", (lambda f_: lambda a, b: f_(a, b) - wn * .0036)(pr(np.array((300., 550.)), d_, e_)), letters(BOLT, .0200), 0, "H_Grey")
    for i, q in enumerate((tri(F=(114, 577), R=(383, 572)), tri(F=(114, 604), R=(362, 598)))): q = flipx(q) if fr else q; d_ = V((s * .85, .30, .10)).normalized(); tube(f"Aerial_Pin_{L}{i}", np.array([(q + d_ * k_)[:] for k_ in (-.014, 0, .012)]), .0066, "H_Black2", HD, 24, .5)
    # bracket: two straps out of the band, engraved plate, pivot on the ear cup
    PX = .1640
    for e, x_ in ((0, 408), (1, 446)): P_ = [at("R", x_ + dx_, y_, 0, -X_) for dx_, y_, X_ in ((0, 250, .1290), (0, 290, .1420), (0, 330, .1530), (1, 365, .1600), (2, 396, PX))]; X = spline([(flipx(p) if fr else p)[:] for p in P_], 60); bar(f"Bracket_Rod_{L}{e}", X, .0034, .0024, (s, 0, 0), "H_Rod", HD, 3., 16, 0)
    q = at("R", 432, 422, 0, -PX); q = flipx(q) if fr else q; Bp = on((s, 0, .0), (0, 0, 1), q); g = s if (Bp.to_3x3() @ V((1, 0, 0))).y > 0 else -s; g = 1
    wave = [LineString([(a, b - d_) for a, b in ((-.016, .0050), (-.0085, .0105), (-.0030, .0030), (.0020, .0085), (.0062, .0030), (.016, .0085))]).buffer(.0014, join_style="mitre") for d_ in (-.0075, 0, .0075, .0150)]; lab = [list(q.exterior.coords)[:-1] for w_ in wave for q in [w_.intersection(shbox(-.0122, -.0120, .0122, .0120))] if not q.is_empty and q.geom_type == "Polygon"]
    relief(f"Bracket_Plate_{L}", plane(Bp @ Matrix.Translation((0, 0, -.004))), round_rect(.0310, .0300, .0014), .0080, "H_Gun", .0012, [(l_, -.0022, .0006, 1) for l_ in lab], .0009, mats=["H_Gun", "H_Black"], back=True)
    q = at("R", 456, 458, 0, -.1560); q = flipx(q) if fr else q; ring(frame(q - V((0, 0, .006)), (s * .2, 0, 1)) @ Matrix.Scale(.85, 4), [(.0075, -.012, 0), (.0075, .0060, 0), (.0090, .0070, 0), (.0090, .0120, 0), (.0076, .0138, 0), (.0052, .0138, 0), (.0046, .0110, 1), (0, .0110, 1)], ["H_Dark", "H_Black"], 28, f"Bracket_Pivot_{L}")

    # black can behind the ear: stepped lid with its grip slot
    Q = on((s, .14, -.02), (0, 0, 1), V((s * .1740, .060, 1.437)) - V((s, .14, -.02)).normalized() * .0320); o = fil([(-.048, -.028), (-.030, -.050), (.030, -.050), (.048, -.028), (.048, .026), (.034, .050), (-.034, .050), (-.048, .026)], .008); relief(f"Can_{L}", plane(Q), o, .0200, "H_Can", .0026, [(circ(.0440), -.0030, .0020)], .0026, skirt=.030); CS = 1 if (Q.to_3x3() @ V((1, 0, 0))).y < 0 else -1
    ring(Q @ Matrix.Translation((0, 0, .0170)), [(.0425, -.002, 0), (.0425, .0060, 0), (.0412, .0082, 0), (.0390, .0088, 0), (.0350, .0088, 0), (.0344, .0076, 1), (.0332, .0076, 1), (.0326, .0128, 0), (.0312, .0146, 0), (.0290, .0150, 0), (.0236, .0150, 0), (.0230, .0138, 1), (.0214, .0138, 1), (.0208, .0156, 0), (.0190, .0162, 0), (0, .0162, 0)], ["H_Can", "H_Black"], 80, f"Can_Lid_{L}"); relief(f"Can_Slot_{L}", plane(Q @ Matrix.Translation((.0165 * CS, 0, .0300))), round_rect(.0350, .0125, .0010), .0036, "H_Black", .0006, [], .0016); relief(f"Can_Key_{L}", plane(Q @ Matrix.Translation((.0175 * CS, 0, .0300))), round_rect(.0340, .0095, .0010), .0046, "H_Can", .0008, [], .0016)
    # nape: flat panel in front, pleated shield behind it
    slope = lambda v, p1, x1, p2, x2: (lambda a, b: (a, V((b.z - a.z, 0, a.x - b.x)).normalized() * (1 if (b.z - a.z) * a.x > 0 else -1)))(at(v, *p1, 0, x1), at(v, *p2, 0, x2))          # flat piece seen edge-on from behind, where it follows the arch
    if s < 0:
        relief("Fin_R", onplane("R", *slope("R", (300, 730), -.112, (370, 886), -.066)), fil(pp([(262, 728), (350, 728), (377, 884), (359, 894), (285, 849), (257, 800)]), .003), .0080, "H_Magenta", .0018, [], .0024, back=True, off=-.0080, skirt=0)
        relief("Pleats_R", onplane("R", *slope("R", (190, 740), -.124, (270, 884), -.093)), fil(pp([(115, 746), (165, 712), (262, 728), (268, 800), (293, 874), (281, 885), (256, 889), (190, 826)]), .002), .0110, "H_Pleat", .0016, [(pp(l_), -.0040, .0016) for l_ in ([(135, 726), (141, 721), (190, 800), (264, 880), (258, 886), (184, 806)], [(156, 716), (161, 714), (206, 796), (274, 880), (269, 884), (200, 801)], [(198, 716), (203, 718), (234, 796), (285, 868), (281, 874), (228, 800)])], .0020, back=True, off=-.0110, skirt=0)
    else:
        a, b, c = at("L", 473, 888, 0, .057), at("L", 585, 836, 0, .080), at("L", 653, 724, 0, .112); n_ = (b - a).cross(c - a).normalized(); n_ = n_ if n_.x > 0 else -n_
        relief("Fin_L", onplane("L", a, n_), fil(pp([(470, 889), (478, 806), (548, 726), (655, 720), (650, 740), (587, 838)]), .003), .0080, "H_Magenta", .0018, [(fil(pp([(518, 813), (550, 742), (606, 738), (566, 806)]), .002), -.0055, .0030)], .0020, back=True, off=-.0080, skirt=0)
        relief("Pleats_L", onplane("L", *slope("L", (715, 740), .122, (640, 888), .092)), fil(pp([(655, 725), (778, 722), (774, 750), (740, 820), (690, 888), (668, 884), (650, 892), (583, 891), (626, 814)]), .002), .0110, "H_Pleat", .0016, [(pp(l_), -.0040, .0016) for l_ in ([(700, 720), (708, 720), (690, 800), (632, 892), (622, 892), (682, 800)], [(738, 720), (744, 720), (722, 810), (672, 886), (666, 884), (714, 808)])], .0020, back=True, off=-.0110, skirt=0)
    X = [at("L", x_, y_, 0, .100) for x_, y_ in ((550, 728), (556, 758), (582, 784), (606, 784), (628, 754), (633, 716))] if s > 0 else [at("R", x_, y_, 0, -.100) for x_, y_ in ((424, 728), (438, 760), (462, 780), (490, 786), (526, 762), (541, 730))]; tube(f"Lead_{L}", spline([p[:] for p in X], 60), .0011, "H_Rubber", HD, 8)          # thin black lead looped under the ear cup
a = tri(F=(625, 900), L=(445, 880)); Q = onplane("L", a, (.80, -.60, 0)); relief("Tab_L", Q, fil(pp([(456, 815), (475, 816), (470, 880), (446, 950), (424, 948), (405, 925), (430, 868)]), .002), .0120, "H_BlueTab", .0018, [(pp([(434, 872), (437, 872), (412, 924), (409, 922)]), -.0010, .0006)], .0018, off=-.0120, skirt=0, back=True)
a = tri(F=(342, 900), R=(400, 880)); Q = onplane("R", a, (-.80, -.60, 0)); relief("Tab_R", Q, fil(pp([(362, 794), (386, 795), (402, 822), (416, 846), (440, 920), (424, 944), (398, 948), (365, 896), (372, 850)]), .002), .0120, "H_BlueTab", .0018, [(pp([(390, 830), (393, 829), (408, 868), (405, 869)]), -.0010, .0006)], .0018, off=-.0120, skirt=0, back=True)
relief("Box_L", onplane("F", (.180, .072, 1.50), (0, -1, 0)), fil(pp([(806, 424), (872, 421), (882, 432), (880, 540), (806, 540)]), .002), .0080, "H_Can", .0022, [], .0020, skirt=.030, back=True); Q = frame(at("F", 843, 462, 1, .0645), (0, -1, 0), (1, 0, 0)) @ Matrix.Translation((0, -.002, -.0080)); ring(Q @ Matrix.Translation((0, .002, .0080)), [(.0125, -.001, 0), (.0125, .0030, 0), (.0110, .0046, 0), (.0096, .0036, 0), (.0090, .0030, 1), (.0050, .0062, 1), (0, .0070, 1)], ["H_Dark", "H_Green"], 40, "Box_Lamp")
# ---- back: port plate, two cables down to the clips, hinge with louvres, round housings
bz = lambda P_: fil(pp(P_), .004); Tb = trace("B", .0135)
relief("Port_Plate", Tb, bz([(405, 258), (552, 258), (564, 284), (560, 346), (541, 370), (541, 468), (526, 480), (429, 480), (414, 468), (414, 370), (394, 346), (393, 284)]), .0135, "H_Gun", .0030, [(bz([(415, 268), (542, 268), (553, 288), (549, 340), (531, 364), (531, 462), (521, 470), (434, 470), (424, 462), (424, 364), (405, 340), (404, 288)]), -.0030, .0016)], .0018)
for s in (1, -1):
    mx = lambda x_: x_ if s > 0 else 957 - x_; sb = lambda x_, y_, o: (lambda h: h[0] + h[1] * o)(spot("B", mx(x_), y_, False, o))
    p, n = spot("B", mx(437), 280, False, .0135); plug(f"Port_Red{s}", p + n * .006, (n + V((0, .0, 1.1))).normalized(), .0150, .024); p, n = spot("B", mx(452), 340, False, .0135); ring(frame(p + n * .0100, n), [(.0100, -.002, 0), (.0100, .0030, 0), (.0088, .0050, 0), (.0066, .0045, 0)], ["H_Gun"], 30, f"Port_Cable{s}"); p3, n3 = spot("B", mx(414), 327, False, .0135); bolt(f"Port_Screw{s}", p3 + n3 * .0125, n3, .0056)
    P_ = [sb(x_, y_, o)[:] for x_, y_, o in ((452, 340, .012), (455, 352, .024), (455, 385, .025), (454, 445, .022), (440, 480, .018), (415, 530, .018), (401, 590, .017), (394, 625, .017), (368, 660, .016), (322, 679, .016), (270, 684, .016), (234, 692, .014))]
    pipe(f"Cable{s}", P_[:4], .0066, "H_Rubber"); [pipe(f"Cable{s}{e}", [np.array(p) + np.array((e * .0034, 0, 0)) for p in P_[3:9]], .0029, "H_Rubber") for e in (-1, 1)]; pipe(f"Cable_End{s}", P_[8:], .0072, "H_Rubber"); q = V(P_[8]); q1 = V(P_[9]); ring(frame(q, q1 - q), [(.0074, -.0032, 0), (.0079, -.0022, 0), (.0079, .0022, 0), (.0074, .0032, 0)], ["H_HoseR"], 28, f"Cable_Tie{s}")
    a_, b_ = V(sb(455, 392, .025)), V(sb(454, 446, .022)); d = b_ - a_; k_ = d.length / .0253; ring(frame(a_, d) @ Matrix.Scale(k_, 4), [(.0066, -0.0046, 0), (.0092, -0.0034, 0), (.0092, 0.0034, 0), (.0079, 0.0040, 1), (.0079, 0.0063, 1), (.0092, 0.0069, 0), (.0092, 0.0115, 0), (.0079, 0.0121, 1), (.0079, 0.0144, 1), (.0089, 0.0149, 0), (.0089, 0.0196, 0), (.0064, 0.0207, 0)], ["H_Gun", "H_Black"], 28, f"Cable_Joint{s}")
    relief(f"Clip{s}0", trace("B", .024), bz([(mx(x_), y_) for x_, y_ in ((352, 580), (384, 580), (392, 584), (416, 586), (418, 612), (390, 611), (384, 603), (354, 602))]), .0240, "H_Gun", .0030, [], .0016); p, n = spot("B", mx(367), 593, False, .024); bolt(f"Clip_Bolt{s}0", p + n * .0236, n, .0056)
    relief(f"Clip{s}1", trace("B", .026), bz([(mx(x_), y_) for x_, y_ in ((278, 668), (318, 668), (320, 700), (332, 706), (296, 718), (292, 704), (277, 698))]), .0260, "H_Gun", .0040, [], .0018)
    # round blue housing: cone with the socket of the hoses
    T_ = trace("B", .014, s < 0); relief(f"Hub{s}", T_, bz([(268, 480), (325, 463), (365, 489), (385, 562), (371, 578), (373, 608), (386, 626), (370, 657), (352, 668), (262, 663), (240, 626), (223, 560), (240, 520)]), .0140, "H_Blue", .0040, [(pp([(337, 545), (341, 544), (346, 567), (342, 568)]), -.0030, .0008, 1)], .0022, mats=["H_Blue", "H_Black"], skirt=.016)
    p, n = spot("B", 268, 580, s < 0, .014); n = V((s * .42, .90, 0)).normalized(); Q = on(n, (0, 0, 1), p + n * .008)
    ring(Q, [(.0275, -.006, 0), (.0275, .0030, 0), (.0262, .0044, 0), (.0252, .0044, 1), (.0244, .0044, 1), (.0240, .0070, 0), (.0215, .0120, 0), (.0205, .0110, 1), (.0195, .0110, 1), (.0190, .0140, 0), (.0150, .0170, 0), (.0140, .0150, 1), (.0128, .0150, 1), (.0120, .0190, 0), (0, .0190, 0)], ["H_Gun", "H_Black"], name=f"Hub_Cone{s}", n=72); [slab(f"Hub_Notch{s}{i}", Q @ Matrix.Rotation(2 * math.pi * i / 4 + .75, 4, "Z") @ Matrix.Translation((.0222, 0, .0098)) @ Matrix.Rotation(1.05, 4, "Y"), round_rect(.0075, .0095, .001), .0016, "H_Black", HD, .0004) for i in range(4)]
    for nm_, x_, y_, r_ in (("Screw", 335, 511, .0072), ("Rivet", 331, 645, .0026)): p, n1 = spot("B", x_, y_, s < 0, .014); bolt(f"Hub_{nm_}{s}", p + n1 * .0135, n1, r_)
    hub = Q @ V((0, 0, .018)); plug(f"Hub_Plug{s}", hub, n, .0098, .016)
    # hoses: every point is read off two pictures
    fr = s > 0; wr = lambda P_: [(flipx(p) if fr else p)[:] for p in P_]
    sp, sn = spot("R", 360, 398, fr); sd = V((s * .62, .78, .05)).normalized(); plug(f"Side_Plug{s}", sp - sd * .006, sd, .0092, .022); pipe(f"Hose_Low_M{s}", [(sp + sd * .010)[:]] + wr([tri(R=(x_, y_), B=(b_, y_)) for x_, b_, y_ in ((290, 832, 398), (230, 868, 408), (160, 912, 445), (100, 916, 510), (90, 872, 560), (106, 790, 590))]) + [(hub + n * .026)[:], (hub + n * .010)[:]], .0062, "H_HoseM")
    pipe(f"Hose_Low_R{s}", wr([tri(R=(x_, y_), B=(b_, y_)) for x_, b_, y_ in ((160, 700, 330), (138, 722, 333), (112, 766, 350), (92, 800, 420), (90, 803, 480), (99, 788, 530), (112, 762, 562), (124, 726, 578))]) + [(hub + n * .006)[:]], .0055, "H_HoseR"); q = tri(R=(140, 338), B=(718, 331)); q = flipx(q) if fr else q; rp0, rn0 = spot("B", mx(256), 322, False, .014); plug(f"Red_Plug{s}", rp0 + rn0 * .012, V((s * .75, .65, 0)), .0082, .012)
    rt = tri(R=(318, 188), B=(712, 190)); rt = flipx(rt) if fr else rt; rd = V((s * .70, .10, .70)).normalized(); plug(f"Top_Plug{s}", rt - rd * .030, rd, .0158, .030)
    pipe(f"Hose_Top_M{s}", [(rt - rd * .006)[:], (rt + rd * .010)[:]] + wr([tri(R=(x_, y_), F=(f_, y_)) for x_, f_, y_ in ((306, 211, 160), (315, 200, 125), (350, 212, 85), (420, 255, 52), (510, 312, 43), (570, 365, 50), (640, 412, 68), (700, 452, 98), (728, 482, 130))]) + [(p0 + n0 * .030 + V((s * .0060, 0, 0)))[:], (p0 + n0 * .014 + V((s * .0060, 0, 0)))[:]], .0063, "H_HoseM")
    if s > 0: ft = tri(F=(712, 190), L=(537, 183)); fd = V((.70, -.05, .70)).normalized(); plug("Red_Collar", ft - fd * .032, fd, .0150, .032)
    else: ft = tri(F=(308, 192), R=(545, 193)); fd = V((-.45, -.05, .9)).normalized(); plug("Red_Seat", ft - fd * .006, fd, .0105, .006)
    rp_, rn_ = spot("B", mx(437), 280, False, .0135); rq = rp_ + rn_ * .006; rv = (rn_ + V((0, 0, 1.1))).normalized()
    pipe(f"Hose_Top_R{s}", [(ft - fd * .004)[:], (ft + fd * .008)[:]] + wr([tri(R=(x_, y_), F=(f_, y_)) for x_, f_, y_ in ((533, 282, 150), (505, 252, 110), (425, 212, 78))] + [at("R", 345, 60, 0, -.146), at("R", 275, 71, 0, -.150)] + [tri(R=(x_, y_), B=(b_, y_)) for x_, b_, y_ in ((243, 706, 95), (239, 655, 118), (247, 598, 152), (266, 552, 198))]) + [(rq + rv * .032)[:], (rq + rv * .018)[:]], .0056, "H_HoseR")
p, n = BACK(0, 1.455); Q = on(n, (0, 0, 1), p); H_ = Q @ Matrix.Scale(1.30, 4)                                          # hinge: bracket right across, two ears, pin, block with louvres
relief("Hinge_Plate", trace("B", .009), fil(pp([(378, 518), (580, 518), (573, 654), (384, 654)]), .002), .0090, "H_Dark", .0020, [], .0020)
for a in (-1, 1): slab(f"Hinge_Ear{a}", H_ @ Matrix.Translation((a * .0155, .0120, .004)) @ Matrix(((0, 0, 1, -.0024), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), fil([(-.013, -.001), (.013, -.001), (.0075, .0150), (-.0075, .0150)], .004), .0050, "H_Gun", HD, .0014); bolt(f"Hinge_Screw{a}", (lambda h: h[0] + h[1] * .0085)(spot("B", 478 - a * 82, 535, False, .009)), BACK(a * .036, 1.4800)[1], .0062)
lathe("Hinge_Pin", H_ @ Matrix.Translation((0, .0120, .0145)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), [(0, -.026), (.0050, -.026), (.0062, -.0245), (.0062, -.0185), (.0088, -.0180), (.0088, .0180), (.0062, .0185), (.0062, .0245), (.0050, .026), (0, .026)], "H_Gun", HD, 32); lathe("Hinge_Barrel", H_ @ Matrix.Translation((0, .0120, .0145)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), [(.0066, -.0055), (.0074, -.0045), (.0074, .0045), (.0066, .0055)], "H_Gun", HD, 32)
relief("Hinge_Tongue", plane(H_ @ Matrix.Translation((0, .0240, .003))), round_rect(.0230, .0240, .0020), .0100, "H_Gun", .0018, [], .0016); relief("Hinge_Block", plane(H_ @ Matrix.Translation((0, -.0130, .0035))), fil([(-.0170, .0190), (.0170, .0190), (.0170, -.0170), (.0140, -.0200), (-.0140, -.0200), (-.0170, -.0170)], .002), .0150, "H_Dark", .0022, [(round_rect(.0240, .0270, .0015), -.0040, .0012)], .0014, skirt=.010)
for i in range(7): slab(f"Hinge_Louvre{i}", H_ @ Matrix.Translation((0, -.0030 - i * .0035, .0145)) @ Matrix.Rotation(-.5, 4, "X"), round_rect(.0220, .0026, .0006), .0012, "H_Dark", HD, .0004)
# magenta rim round the opening for the neck
P_ = [sk(math.radians(a), 0)[0] for a in ()]; rim = []
for a in np.linspace(math.radians(24), math.radians(336), 130):
    lo, hi = -1.2, .2
    for _ in range(40):
        m_ = (lo + hi) / 2; q = sk(a, m_)[0]; lo, hi = (m_, hi) if q.z < cut(q) else (lo, m_)
    rim.append(sk(a, hi, .001))
RP, RN = np.array([p[:] for p, _ in rim]), np.array([n[:] for _, n in rim]); h_ = [at("B", x_, y_, 1, Y_)[:] for x_, y_, Y_ in ((478, 690, .146), (400, 691, .142), (320, 702, .126), (262, 722, .106), (238, 756, .092), (246, 800, .080), (268, 842, .068), (300, 884, .058))]; RP = spline(np.array([(-a, b, c) for a, b, c in h_[:0:-1]] + h_), 130); w_ = np.clip((1.392 - RP[:, 2]) / .050, 0, 1); RP[:, 1] += np.where(RP[:, 0] > 0, -.026, .034) * w_ * w_ * (3 - 2 * w_)          # its ends lie behind the pleated pieces, as far back on each side as its picture shows
RN = np.array([(x_ * .8, .10, 0) for x_, y_, _ in RP]); RN /= np.linalg.norm(RN, axis=1)[:, None];  bar("Neck_Rim", RP + RN * .003, .0150, .0075, RN, "H_Magenta", HD, 4.6, 36); ar_ = np.gradient(RP, axis=0); ar_ /= np.linalg.norm(ar_, axis=1)[:, None]; SD = np.cross(ar_, RN); [bar(f"Neck_Rim_Bead{q}", RP + RN * .0090 + SD * q, .0014, .0014, RN, "H_Magenta", HD, 2.4, 12) for q in (.0100, -.0100)]; bar("Neck_Rim_Lip", RP - RN * .0050, .0130, .0070, RN, "H_Cushion", HD, 2.6, 20)
for s in (1, -1): i_ = 65 + s * 34; bolt(f"Rim_Screw{s}", V(RP[i_] + RN[i_] * .0105), V(RN[i_]), .0055)
tp, tn = TOP(0, -.027); tn = V((0, 0, 1)); lathe("Crown_Seat", frame(tp - tn * .002, tn), [(.0300, 0, 0), (.0290, .0040, 0), (.0230, .0060, 0), (.0215, .0120, 0)], "H_Gun", HD, 48, 25); plug("Crown_Plug", tp + tn * .004, tn, .0136, .038); bp, bn = TOP(0, .080); lathe("Nape_Seat", frame(bp - bn * .002, bn), [(.0290, 0, 0), (.0280, .0045, 0), (.0215, .0070, 0), (.0205, .0120, 0), (.0170, .0140, 0)], "H_Gun", HD, 48, 25)
ribbed("Ribbed_Hose", [(0, y_, z_) for y_, z_ in ((-.027, 1.693), (-.024, 1.711), (-.003, 1.731), (.026, 1.738), (.058, 1.730), (.078, 1.706), (.084, 1.680), (.083, 1.655))], .0122, "H_Rubber", 17)

X = spline([spot("L", x_, y_, False, .004)[0][:] for x_, y_ in ((588, 176), (612, 196), (636, 224), (649, 262), (654, 316))], 60); tube("Lead_Crown", X, .0021, "H_HoseM", HD, 10)          # thin lead from the front socket over the red hose
# ---- face: jaw, eyes, respirator
def dome(name, F_, r, h, mat, n=56, m=18, x2=1.): return part(name, [F_ @ V((r * math.sin(b) * math.cos(a) * x2, r * math.sin(b) * math.sin(a), h * math.cos(b))) for b in np.linspace(.0001, math.pi / 2, m) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)], mat, HD, None, 80)
def on_dome(F_, r, h, a, b, off): k = math.sqrt(max(0, 1 - (a * a + b * b) / r / r)); nn_ = V((a / r ** 2, b / r ** 2, k / h)).normalized(); return F_ @ (V((a, b, h * k)) + nn_ * off)
def slit(name, F_, r, h, loops, off, mat):
    loops = [tuple(np.array(a) + (np.array(b) - np.array(a)) * i / m) for a, b in zip(loops, loops[1:] + loops[:1]) for m in [max(1, int(np.hypot(*(np.array(b) - np.array(a))) / .0015))] for i in range(m)]
    q, _, T, *_ = delaunay_2d_cdt([V(p) for p in loops] + [V((a, b)) for a in np.arange(-.03, .03, .0017) for b in np.arange(-.03, .03, .0017) if _in(V((a, b)), [V(p) for p in loops])], [(i, (i + 1) % len(loops)) for i in range(len(loops))], [], 1, 1e-8); return part(name, [on_dome(F_, r, h, p.x, p.y, off) for p in q], [tuple(t) for t in T], mat, HD, None, 80)
eg = tri(F=(346, 559), R=(727, 561)); EG = on(V((-.42, -1, .0)), (0, 0, 1), eg)                      # green eye, wearer's right: a full, painted eyeball in a wide funnel
lathe("EyeG_Housing", EG, [(.0600, -.050, 0), (.0565, -.014, 0), (.0545, -.0030, 0), (.0515, .0040, 0), (.0498, .0060, 0), (.0490, .0048, 1), (.0482, .0048, 1), (.0474, .0078, 0), (.0452, .0100, 0), (.0425, .0100, 0), (.0405, .0080, 0), (.0396, .0040, 1), (.0390, .0000, 2), (.0380, -.0030, 2)], ["H_Blue", "H_Black", "H_GreenDim"], HD, 128, 22)
iv = EG.inverted()
for v in PARTS[-1].data.vertices: v.co.x -= max(0, -.012 - (iv @ v.co).z) * .62          # its foot leans over to the temple, clear of the display
dome("EyeG_Dome", EG, .0378, .0290, "H_Eye", 80, 28)
lens = lambda L_, w_, a_: [(math.cos(a_) * u - math.sin(a_) * v_, math.sin(a_) * u + math.cos(a_) * v_) for u, v_ in [(L_ * c_, w_ * (1 - c_ * c_) * (1 if t < math.pi else -1)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False) for c_ in [math.cos(t)]]]
fx = 1 if (EG.to_3x3() @ V((1, 0, 0))).x < 0 else -1; G2 = EG; lid = lambda P_, a_: [(math.cos(a_) * u - math.sin(a_) * v_, math.sin(a_) * u + math.cos(a_) * v_) for u, v_ in P_]
cut_ = lambda k: [(.0232 * k * math.cos(t), (.0050 if t < math.pi else .0060) * k * math.copysign(abs(math.sin(t)) ** .82, math.sin(t))) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
slit("EyeG_Rim", G2, .0378, .0290, lid([(u * 1.0, v_ * 1.0) for u, v_ in cut_(1.12)], fx * .27), .0003, "H_Black"); slit("EyeG_Light", G2, .0378, .0290, lid(cut_(1.), fx * .27), .0008, "H_Green")
pol = lambda P_: [(-fx * r_ * math.cos(math.radians(a_)), r_ * math.sin(math.radians(a_))) for r_, a_ in P_]          # angle from the nose side over the top to the temple
arc = lambda r0, a0, a1, k_=40: [(r0, a) for a in np.linspace(a0, a1, k_)]
BROW = [tuple(q) for q in spline([(.0590, -30), (.0598, -6), (.0612, 18), (.0650, 45), (.0705, 66), (.0745, 90), (.0762, 112), (.0768, 130)], 60)] + [(.0755, 134)]
relief("EyeG_Brow", plane(EG @ Matrix.Translation((0, 0, -.0030))), pol(BROW + arc(.0505, 138, -30)), .0110, "H_Blue", .0034, [(pol([(r_ - .0050, a_) for r_, a_ in BROW[1:-1]] + arc(.0535, 130, -20, 30)), -.0016, .0020)], .0018, skirt=.016)
q = tri(F=(197, 508), R=(595, 505)); Q = on(V((-1.0, -.22, .0)), (0, 0, 1), q - V((-1.0, -.22, 0)).normalized() * .0140) @ Matrix.Scale(.86, 4); ring(Q, [(.0275, -.020, 0), (.0275, .0060, 0), (.0262, .0095, 0), (.0230, .0125, 0), (.0190, .0140, 0), (.0182, .0128, 1), (.0168, .0128, 1), (.0160, .0144, 0), (.0110, .0156, 0), (.0100, .0150, 1), (.0090, .0150, 1), (.0084, .0166, 0), (0, .0172, 0)], ["H_Blue", "H_Black"], name="Knob_R"); slab("Knob_R_Slot", Q @ Matrix.Rotation(.6, 4, "Z") @ Matrix.Translation((0, 0, .0169)), round_rect(.0120, .0030, .001), .0005, "H_Black", HD, 0)
q = tri(F=(237, 500), R=(660, 502)); n = V((-.55, -.84, 0)).normalized(); Q = on(n, (0, 0, 1), q + n * .0010) @ Matrix.Scale(.92, 4); ring(Q, [(.0150, -.030, 0), (.0150, .0060, 0), (.0140, .0080, 0), (.0118, .0086, 0), (.0108, .0076, 0), (.0100, .0040, 1), (.0060, .0064, 1), (0, .0072, 1)], ["H_Gun", "H_RedDim"], 48, "Lamp_R"); [slab(f"Lamp_R_Tab{i}", Q @ Matrix.Rotation(a_, 4, "Z") @ Matrix.Translation((.0160, 0, -.002)), round_rect(.0100, .0085, .002), .0075, "H_Gun", HD, .0014) for i, a_ in enumerate((.5, 3.6))]
for i in (0,): p, n = spot("R", 595, 583, False, .012); ring(frame(p + n * .0112, n), [(.0062, -.004, 1), (.0060, .0030, 1), (.0044, .0032, 0), (.0030, .0052, 0), (0, .0060, 0)], ["H_Red", "H_Gun"], 26, f"Lamp_Small{i}")
ER = on(V((.40, -1, .0)), (0, 0, 1), tri(F=(638, 560), L=(339, 562))); lathe("EyeR_Seat", ER, [(.0390, -.030, 0), (.0412, -.010, 0), (.0412, -.0040, 0), (.0395, .0000, 0)], "H_Blue", HD, 64, 25); dome("EyeR_Dome", ER, .0394, .0300, "H_Blue", 80, 28); G2 = ER; fy = 1 if (ER.to_3x3() @ V((1, 0, 0))).x > 0 else -1; ro = lambda P_, a, y0=0.: [(math.cos(a) * u - math.sin(a) * (v_ + y0), math.sin(a) * u + math.cos(a) * (v_ + y0)) for u, v_ in P_]     # red slit eye: a steel shutter
slit("EyeR_Slot", G2, .0394, .0300, ro(fil([(-.0262, -.0122), (.0262, -.0112), (.0262, .0050), (-.0262, .0050)], .003), fy * .16, .000), .0003, "H_Navy"); slit("EyeR_Lip", G2, .0394, .0300, ro(fil([(-.0245, -.0106), (.0245, -.0096), (.0245, .0000), (-.0245, .0000)], .0025), fy * .16, .000), .0007, "H_Lip"); slit("EyeR_Light", G2, .0394, .0300, ro(round_rect(.0480, .0056, .0024), fy * .16, .0010), .0012, "H_Red")
for i in (0, 1): slit(f"EyeR_Vent{i}", G2, .0394, .0300, [(a + fy * (.0020 + .0085 * i), b + .0165 + .0018 * i) for a, b in round_rect(.0046, .0098, .0008)], .0004, "H_Black")
for i, (y0, h_, w_) in enumerate(((.0470, .0330, .0262), (-.0400, .0150, .0125))): relief(f"EyeR_Tab{i}", plane(ER @ Matrix.Translation((0 if i == 0 else -fy * .011, y0, -.010))), round_rect(w_, h_, .0065), .0250 if i == 0 else .0180, "H_Blue", .0050, [], .0020, skirt=.006)
p, n = ER @ V((fy * .0410, -.0110, -.004)), ER.to_3x3() @ V((0, 0, 1)); ring(frame(p, n), [(.0075, -.010, 0), (.0075, .0030, 0), (.0062, .0045, 0), (.0040, .0045, 0), (.0034, .0030, 1), (0, .0030, 1)], ["H_Blue", "H_Black"], 28, "EyeR_Hook")
TL = lambda h_: trace("L", h_); TR = lambda h_: trace("R", h_)
relief("Cheek_L", TL(.012), fil(pp([(300, 660), (415, 661), (398, 698), (318, 696)]), .001), .0120, "H_Magenta", .0016, [], .0018)
q = tri(F=(662, 688), L=(350, 690)); n = V((.45, -.88, .1)).normalized(); ring(frame(q - n * .008, n), [(.0112, -.012, 0), (.0118, .0000, 0), (.0118, .0050, 0), (.0104, .0080, 0), (.0080, .0092, 0), (.0056, .0090, 0), (.0044, .0074, 1), (0, .0080, 1)], ["H_Gun", "H_RedDim"], 40, "Cheek_Button"); [tube(f"Cheek_Arm{i}", np.array([(q - n * .006)[:], tri(F=(640, y1), L=(332, y1 + 2))[:], at("F", x0, y0, 1, -.150)[:]]), .0034, "H_Gun", HD, 14, .3) for i, (x0, y0, y1) in enumerate(((612, 704, 692), (616, 746, 712)))]
# wearer's left: blue jaw with two rubber stops, dark plate with a screw, open foam in a steel gasket, stud
relief("Jaw_L", TL(.0105), fil(pp([(482, 602), (494, 640), (501, 688), (462, 722), (400, 748), (368, 738), (350, 718), (400, 702), (440, 664), (456, 628)]), .003), .0105, "H_Blue", .0028, [(pp([(404, 708), (408, 704), (446, 672), (462, 632), (466, 634), (450, 676)]), -.0020, .0010)], .0020)
relief("Cheek_Plate", TL(.010), fil(pp([(476, 583), (452, 583), (430, 615), (394, 627), (396, 649), (445, 653), (480, 616)]), .003), .0100, "H_Dark", .0020, [], .0018); p, n = spot("L", 447, 626, False, .010); bolt("Cheek_Screw", p + n * .0096, n, .0046)
relief("Foam_Cheek", TL(.008), fil(pp([(300, 395), (440, 400), (497, 480), (497, 560), (470, 590), (430, 625), (300, 640), (284, 560), (286, 470)]), .008), .0080, "H_Foam", .0040, [], .0036, uvs=(15.6, 9.))
gs = lambda P_: ((lambda H_: (spline([(q + m_ * .006)[:] for q, m_ in H_], 40), np.array([V(np.interp(i / 39 * (len(H_) - 1), range(len(H_)), [m_[c_] for _, m_ in H_]) for c_ in range(3)).normalized()[:] for i in range(40)])))([spot("L", x_, y_, False, .010) for x_, y_ in P_])); X, XN = gs([(436, 412), (468, 440), (492, 474), (500, 486)]); bar("Gasket", X, .0088, .0085, XN, "H_Blue", HD, 4., 28); X, XN = gs([(500, 480), (512, 535), (510, 595), (504, 640)]); bar("Gasket_Low", X, .0074, .0074, XN, "H_Dark", HD, 4., 28); ring(frame(X[24], X[26] - X[22]), [(.0100, -.005, 0), (.0108, -.003, 0), (.0108, .003, 0), (.0100, .005, 0)], ["H_Gun"], 32, "Gasket_Joint")
p, n = spot("L", 470, 548, False, .014); Q = frame(p + n * .008, n) @ Matrix.Scale(.86, 4); ring(Q, [(.0145, -.006, 0), (.0145, .0030, 0), (.0132, .0052, 0), (.0116, .0054, 0), (.0108, .0040, 1), (.0100, .0040, 1), (.0096, .0070, 2), (.0080, .0078, 2), (.0070, .0066, 2), (0, .0066, 2)], ["H_Purple", "H_Black", "H_Chrome"], 40, "Stud"); slab("Stud_Slot", frame(Q @ V((0, 0, .0062)), n, (.3, .4, 1)), round_rect(.0110, .0024, .0006), .0006, "H_Dark", HD, 0)
# wearer's right: one blue housing from the brow down to the jaw, three rubber stops, chrome lever
relief("Cheek_R", TR(.012), fil(pp([(604, 425), (655, 405), (700, 420), (705, 640), (748, 688), (702, 742), (655, 748), (560, 706), (552, 640), (566, 590), (560, 520), (551, 472), (570, 440)]), .004), .0120, "H_Blue", .0030, [(fil(pp([(549, 690), (600, 713), (594, 730), (546, 706)]), .001), -.0030, .0012, 1)], .0022, mats=["H_Blue", "H_Black"])
for nm_, T_, P_ in (("R0", "R", ((598, 640), (582, 654), (564, 668))), ("R1", "R", ((651, 684), (638, 704), (621, 724))), ("L0", "L", ((470, 640), (480, 660), (493, 678))), ("L1", "L", ((420, 686), (424, 706), (431, 726)))): H_ = [spot(T_, x_, y_, False, .014) for x_, y_ in P_]; bar(f"Stop_{nm_}", np.array([(q + m_ * .0120)[:] for q, m_ in H_]), .0056, .0056, np.array(H_[1][1]), "H_Navy", HD, 2.2, 20, .9)
a_, b_ = [(lambda h: h[0] + h[1] * .012)(spot("R", 541, y_, False, .010)) for y_ in (482, 531)]; tube("Lever", np.array([a_[:], ((a_ + b_) / 2)[:], b_[:]]), .0034, "H_Gun", HD, 14, .6); ring(frame(a_, (-1, 0, 0)), [(.0050 * math.sin(k_), .0050 * math.cos(k_)) for k_ in np.linspace(.01, math.pi - .01, 12)], ["H_Chrome"], 20, "Lever_Ball")
# dark pipes under the jaw
for s in (1, -1): X = [at("R", x_, y_, 0, -X_) for x_, y_, X_ in ((492, 706, .118), (510, 730, .114), (545, 768, .104), (590, 795, .092), (640, 806, .080), (700, 806, .062))]; pipe(f"Jaw_Pipe{s}", [(flipx(p) if s > 0 else p)[:] for p in X], .0074, "H_Pipe"); ring(frame((flipx(X[3]) if s > 0 else X[3]), (flipx(X[4]) - flipx(X[3])) if s > 0 else X[4] - X[3]), [(.0078, -.010, 0), (.0088, -.008, 0), (.0088, .006, 0), (.0078, .008, 0)], ["H_Dark"], 28, f"Jaw_Pipe_Joint{s}")
# respirator: soft body lofted from the bridge of the nose to the chin, valve in front
YV, ZV = -.1800, 1.374; rows = []
MR = ((1.4700, .004, -.180, -.170), (1.4635, .0134, -.182, -.168), (1.4535, .0230, -.186, -.164), (1.4375, .0325, -.189, -.160), (1.4220, .0450, -.189, -.155), (1.4065, .0520, -.179, -.153), (1.3910, .0550, -.174, -.152), (1.3755, .0545, -.172, -.150), (1.3585, .0480, -.171, -.146), (1.3400, .0360, -.169, -.140), (1.3310, .0240, -.164, -.135))
def loft(name, rs, mat):
    rows = [[(w_ * math.copysign(abs(math.cos(t)) ** .82, math.cos(t)), yb + (yf - yb) * abs(math.sin(t)) ** .80, z_) for t in np.linspace(0, math.pi, 29)] + [(-w_ * .6, yb + .006, z_), (0, yb + .008, z_), (w_ * .6, yb + .006, z_)] for z_, w_, yf, yb in rs]
    rows = spline(np.array(rows).reshape(len(rows), -1), 40).reshape(40, -1, 3); k = rows.shape[1]; part(name, rows.reshape(-1, 3), [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(39) for i in range(k)] + [tuple(range(k)), tuple(39 * k + i for i in range(k))], mat, HD, [(i * .3, j * .3) for j in range(40) for i in range(k)], 60); return rows
loft("Mask_Seal", [(z_ - .002, w_ * .90, yb - .002, -.100) for z_, w_, yf, yb in MR], "H_Blue"); rows = loft("Mask", MR, "H_Rubber")          # front plate with its bead; the cheek housing runs up to its edge
SEAL_ = ground([o for o in PARTS if o.name == "Mask_Seal"]); H_ = [SEAL_.ray_cast(*line("R", x_, y_))[:2] for x_, y_ in ((716, 690), (709, 709), (702, 728))]
if any(h is None for h, _ in H_): raise ValueError("third stop misses the housing")
bar("Stop_R2", np.array([(h + n * .0010)[:] for h, n in H_]), .0056, .0056, np.array(H_[1][1]), "H_Navy", HD, 2.2, 20, .9)
edge = np.array([rows[j][0] for j in range(39, -1, -1)] + [rows[j][28] for j in range(40)]); tube("Mask_Lip", spline(edge[::3], 90), .0046, "H_Rubber", HD, 16)
VF = Matrix(((1, 0, 0, 0), (0, .0, -1, YV), (0, 1, .0, ZV), (0, 0, 0, 1))) @ Matrix.Scale(.955, 4); lathe("Valve", VF, [(.0490, -.030, 0), (.0490, .0010, 0), (.0478, .0040, 0), (.0466, .0046, 0), (.0460, .0036, 2), (.0452, .0036, 2), (.0448, .0058, 1), (.0440, .0062, 1), (.0434, .0056, 0), (.0428, .0056, 0), (.0424, .0074, 0), (.0410, .0078, 0), (.0392, .0060, 0), (.0375, .0010, 2), (.0370, -.0060, 2), (0, -.0060, 2)], ["H_Rubber", "H_Gun", "H_Black"], HD, 72, 25)
for s in (1, -1):
    for i, y_ in enumerate((.0185, .0000, -.0170)): slab(f"Valve_Light{s}{i}", VF @ Matrix.Translation((s * .0225, y_, -.0050)), round_rect(.0190 if i == 1 else .0150, .0072, .0012), .0030, "H_Pink", HD, .0005)
    for i, (y0, y1) in enumerate(((.0125, .0085), (-.0070, -.0090), (-.0230, -.0260))): bar(f"Valve_Bar{s}{i}", np.array([(VF @ V((s * a, b, c_)))[:] for a, b, c_ in ((.008, y0, .0070), (.020, (y0 + y1) / 2, .0062), (.0365 if i < 2 else .0290, y1, .0010))]), .0036, .0034, np.array(VF.to_3x3() @ V((0, 0, 1))), "H_Dark", HD, 3., 14)
slab("Valve_Spine", VF @ Matrix.Translation((0, 0, -.004)), fil([(-.0070, -.0360), (.0070, -.0360), (.0105, -.0130), (.0125, .0100), (.0165, .0330), (-.0165, .0330), (-.0125, .0100), (-.0105, -.0130)], .003), .0150, "H_Dark", HD, .0022); slab("Valve_Grille_Frame", VF @ Matrix.Translation((0, .0215, .0100)), [(-.0088, -.0095), (.0088, -.0095), (.0135, .0100), (-.0135, .0100)], .0026, "H_Gun", HD, .0008)
for i in range(6): slab(f"Valve_Grille{i}", VF @ Matrix.Translation((0, .0146 + i * .0028, .0122)), round_rect(.0145 + i * .0012, .0014, .0005), .0014, "H_Chrome", HD, .0004)
for i, y_ in enumerate((-.0040, -.0220)): ring(VF @ Matrix.Translation((0, y_, .0100)), [(.0066, 0, 0), (.0066, .0040, 0), (.0054, .0052, 0), (.0042, .0050, 0), (.0036, .0030, 1), (0, .0030, 1)], ["H_Rubber", "H_Dark" if i else "H_Black"], 28, f"Valve_Socket{i}")
# prints and small openings of the mask
def on_mask(x_, z_):
    o = MASK.ray_cast(V((x_, -.4, z_)), V((0, 1, 0))); return o[0], o[1]
def pocket(name, M, outline, depth):
    """Cut a pocket with black walls into a finished part."""
    o = next(q for q in PARTS if q.name == name); M = Matrix(M); n = len(outline); me = bpy.data.meshes.new("Cutter"); me.from_pydata([M @ V((x, y, z)) for z in (-depth, .006) for x, y in outline], [], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); me.materials.append(bpy.data.materials["H_Black"]); c = bpy.data.objects.new("Cutter", me); bpy.context.scene.collection.objects.link(c)
    m = o.modifiers.new("Cut", "BOOLEAN"); m.operation, m.solver, m.material_mode, m.object = "DIFFERENCE", "MANIFOLD", "TRANSFER", c; bpy.context.view_layer.update(); new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); o.modifiers.clear(); o.data = new
    if len(new.vertices) < 100: raise ValueError(f"cutting {name} failed")
    bpy.data.objects.remove(c)


MASK = ground([o for o in PARTS if o.name == "Mask"]); pm = lambda x0, z0: (lambda a, b: (lambda h: h[0] + h[1] * .0004)(on_mask(x0 + a, z0 + b))); star = [[(math.cos(t) * u - math.sin(t) * w_, math.sin(t) * u + math.cos(t) * w_) for u, w_ in ((-.0006, -.0014), (.0080, -.0021), (.0080, .0021), (-.0006, .0014))] for t in [math.pi / 2 + 2 * math.pi * i / 5 for i in range(5)]]
for i, l in enumerate(star): flat(f"Mask_Star{i}", pm(0, 1.4450), [l], 0, "H_White")
slabp = round_rect(.0300, .0072, .0005); flat("Mask_Label", pm(0, 1.4322), [slabp], 0, "H_Grey")
for s in (1, -1):
    h, n, *_ = MASK.ray_cast(*(lambda l_: l_ if s > 0 else [flipx(q) for q in l_])(line("L", 235, 637))); Q = frame(h, n, (0, 0, 1)) @ Matrix.Scale(1.18, 4); ring(Q, [(.0100, -.003, 0), (.0100, .0030, 0), (.0088, .0042, 0), (.0076, .0042, 0), (.0072, .0010, 1), (0, .0010, 1)], ["H_Rubber", "H_Black"], 40, f"Mask_Vent{s}"); ring(Q, [(.0026, .001, 0), (.0026, .0036, 0), (0, .0040, 0)], ["H_Chrome"], 18, f"Mask_VentHub{s}"); [bar(f"Mask_VentArm{s}{i}", np.array([(Q @ V((math.cos(a) * r_, math.sin(a) * r_, .0024)))[:] for r_ in (-.0078, 0, .0078)]), .0008, .0008, n, "H_Rubber", HD, 3., 8, 0) for i, a in enumerate((.6, .6 + math.pi / 2))]
    for i, (x_, y_) in enumerate(((595, 688), (602, 722), (608, 713)) if s > 0 else ((390, 688), (381, 722), (374, 713))):       # two slots cut right into the rubber, and the framed light at the edge
        h, n, *_ = MASK.ray_cast(*line("F", x_, y_))
        if h is None: raise ValueError(f"mask opening {s} {i} misses the mask")
        Q = frame(h, n, (0, 0, 1)); w_, h_ = ((.0078, .0130), (.0074, .0115), (.0180, .0060))[i]
        if i < 2: pocket("Mask", Q, round_rect(w_, h_, .0034), .0045)
        else: Q = Q @ Matrix.Translation((0, 0, -.0008)); slab(f"Mask_Hole_Rim{s}{i}", Q, round_rect(w_ + .0024, h_ + .0024, .0024), .0016, "H_Gun", HD, .0006); slab(f"Mask_Hole{s}{i}", Q, round_rect(w_, h_, .0014), .0020, "H_Black", HD, 0); slab(f"Mask_Light{s}", Q, round_rect(.0145, .0036, .0008), .0024, "H_Teal", HD, .0003)
P_ = []                                                                                # hood over the valve
for a in np.linspace(-.05, math.pi + .05, 60):
    h, n = on_mask(.0470 * math.cos(a), ZV + .0500 * math.sin(a))
    if h is not None: P_.append((h - n * .0010)[:])
X = spline(P_, 90)
for _ in range(30): X[1:-1] = X[1:-1] * .5 + (X[2:] + X[:-2]) * .25
tube("Mask_Hood", X, .0036, "H_Rubber", HD, 16)
# canisters: grip ring, drum between two light bands with polished lips, stepped end with its button
for s, L in ((1, "L"), (-1, "R")):
    d = V((s * .80, .27, -.47)).normalized(); o = V((s * .1125, -.1465, 1.3255)) - d * .0741; Q = on(d, (0, 0, 1), o) @ Matrix.Scale(1.08, 4)
    prof = [(0, -.012, 0), (.0225, -.012, 0), (.0225, .0010, 0), (.0290, .0020, 0), (.0312, .0040, 0), (.0312, .0110, 0), (.0312, .0122, 1), (.0316, .0136, 1), (.0312, .0152, 1), (.0318, .0158, 3), (.0342, .0166, 3), (.0350, .0182, 3), (.0350, .0212, 3), (.0340, .0226, 3), (.0320, .0232, 0), (.0308, .0240, 0), (.0302, .0480, 0), (.0310, .0482, 1), (.0314, .0500, 1), (.0310, .0522, 1), (.0312, .0526, 0), (.0318, .0534, 2), (.0318, .0560, 2), (.0304, .0572, 0), (.0290, .0574, 0), (.0286, .0610, 2), (.0268, .0638, 2), (.0236, .0644, 0), (.0230, .0628, 0), (.0196, .0628, 2), (.0190, .0656, 2), (.0164, .0662, 0), (.0158, .0644, 0), (.0144, .0644, 1), (.0140, .0668, 1), (.0120, .0682, 1), (0, .0686, 1)]
    lathe(f"Canister_{L}", Q, prof, ["H_Rubber", "H_Pink", "H_Gun", "H_Chrome"], HD, 88, 25)
    for i in range(16): a = 2 * math.pi * i / 16; slab(f"Canister_Grip_{L}{i}", Q @ Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((.0302, 0, .0078)) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), round_rect(.0074, .0066, .0018), .0034, "H_Rubber", HD, .0012)
    T_ = word("DANGER", .0400); front = max(range(72), key=lambda i: (Q.to_3x3() @ V((math.cos(i / 72 * 2 * math.pi), math.sin(i / 72 * 2 * math.pi), 0))).dot(V((0, -1, .10)))) / 72 * 2 * math.pi
    def rnd(a, b, Q=Q, fr=front, s=s): a, b = (-a, -b); t = fr + a / .0306; return Q @ V((.0306 * math.cos(t), .0306 * math.sin(t), .0360 + b))
    flat(f"Canister_Text_{L}", rnd, T_, 0, "H_Grey")
# cords: from the valve down and back up to the right canister; they hang freely
a = VF @ V((0, -.0040, .013)); b_ = at("R", 580, 846, 0, -.074); 
for i, L_ in enumerate((.330, .358)): X = A.hang(np.array(a), np.array(A.unit((0, -.6, -.8))), np.array(b_) + np.array((.004 * i, 0, 0)), np.array(A.unit((0, -.2, -1.))), L_, n=20); tube(f"Cord{i}", spline(X, 120), .0018, "H_Cord", HD, 10); 
ring(frame(b_ + V((.002, .0, .010)), (0, -.1, -1)), [(.0050, -.006, 0), (.0062, .000, 0), (.0062, .0080, 0), (.0050, .0105, 0), (0, .0105, 0)], ["H_Rubber"], 24, "Cord_Socket")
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
bar("Base_Edge", np.r_[loop, loop[:2]], .0060, .0060, (0, 0, 1), "H_Cushion", HD, 2.2, 14, 0)
lathe("Neck_Ring", Matrix.Translation(V(NC)) @ Matrix.Diagonal((1, .92, 1, 1)), [(.0500, .008, 0), (.0530, .006, 0), (.0530, -.003, 0), (.0515, -.005, 1), (.0490, -.005, 1), (.0480, -.008, 0), (.0440, -.010, 0), (.0430, -.004, 2)], ["H_Dark", "H_Dark", "H_Black"], HD, 72, 25)
n_, L_ = 72, 72; rows = []                                                                                     # bellows; its lower end stands inside the collar of the suit
for j in range(n_ + 1):
    u = j / n_; z_ = 1.312 + (1.388 - 1.312) * u; c_ = V((0, -.017 - .003 * u, z_)); k_ = .0425 + .0030 * (abs(math.cos(u * math.pi * 7)) ** .7 * 2 - 1); rows += [c_ + V((math.cos(2 * math.pi * i / L_) * k_, math.sin(2 * math.pi * i / L_) * k_ * .86, 0)) for i in range(L_)]
part("Neck_Bellows", rows, [(j * L_ + i, j * L_ + (i + 1) % L_, (j + 1) * L_ + (i + 1) % L_, (j + 1) * L_ + i) for j in range(n_) for i in range(L_)], "H_Rubber", "neck", None, 80)
# ---- size: modelled at the size that would fit over a head; as the head itself it is smaller and stands a little higher, clear of the collar.  The bellows narrow and stretch to meet it
SIZE, LIFT = float(os.environ.get("SIZE", .80)), float(os.environ.get("LIFT", .046))
for o in PARTS:
    P_ = np.array([o.matrix_world @ v.co for v in o.data.vertices]); I_ = o.matrix_world.inverted()
    if SIZE != 1:          # worn: the right tab stands clear of the suit's neck ring, the cords hang in front of the chest
        if o.name == "Tab_R": P_[:, 2] += .034
        if o.name in ("Cord0", "Cord1"): w_ = np.clip((1.345 - P_[:, 2]) / .09, 0, 1); P_[:, 1] -= .075 * w_ * w_ * (3 - 2 * w_) * np.clip((P_[:, 1] + .20) / .06, 0, 1)
    if o["bone"] == "head": P_ = NC + (P_ - NC) * SIZE + np.array((0, 0, LIFT))
    else: u = np.clip((P_[:, 2] - 1.325) / .060, 0, 1); u = u * u * (3 - 2 * u); P_[:, :2] = NC[:2] + (P_[:, :2] - NC[:2]) * (1 - (1 - SIZE) * u)[:, None]; P_[:, 2] += LIFT * u
    if SIZE != 1 and o.name == "Neck_Bellows": u = np.clip((P_[:, 2] - 1.360) / .030, 0, 1); u = 1 - u * u * (3 - 2 * u); P_[:, :2] = NC[:2] + (P_[:, :2] - NC[:2]) * (1 - .38 * u)[:, None]; P_[:, 1] += .006 * u          # slips into the neck ring of the suit
    for v, q in zip(o.data.vertices, P_): v.co = I_ @ V(q)
    o.data.update()
bpy.ops.outliner.orphans_purge(do_recursive=True)
for m in list(bpy.data.materials): m.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1])); print("PARTS", len(PARTS), "TRIS", sum(len(p.vertices) - 2 for o in PARTS for p in o.data.polygons))
