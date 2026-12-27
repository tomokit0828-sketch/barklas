"""Tailor the draped cloth into the finished lab coat.   python coat.py draped.npz lab_coat.blend [character.blend]
Everything is laid out on the flat pattern and carried onto the cloth, so each part has the same topology in both shapes:
Basis = the character's own pose (for the rig), shape keys "Relaxed" = arms down, "Pack" = arms down and held by the backpack's harness.  With the character given, its bone weights are copied as vertex groups."""
import json, math, os, sys
import bpy, numpy as np
from matplotlib.path import Path
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pattern as pt
D = np.load(sys.argv[1]); flat, F, panel, sew = D["flat"], D["faces"], D["panel"], D["sew"]; SHAPES = ("bind", "relaxed") + (("pack",) if "pack" in D else ())
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

# ---- cloth surface, smoothed, with normals
root = np.arange(len(flat))
def find(i):
    while root[i] != i: i = root[i]
    return i
for a, b in sew: root[find(b)] = find(a)
root = np.array([find(i) for i in range(len(root))]); U, weld = np.unique(root, return_inverse=True); WF = weld[F]; first = np.array([np.where(weld == i)[0][0] for i in range(len(U))])
E = np.unique(np.sort(np.r_[WF[:, :2], WF[:, 1:], WF[:, ::2]], axis=1), axis=0); cnt = {}
for t in WF:
    for k in range(3): e = tuple(sorted((t[k], t[(k + 1) % 3]))); cnt[e] = cnt.get(e, 0) + 1
rim = np.array([e for e, c in cnt.items() if c == 1]); on_rim = np.zeros(len(U), bool); on_rim[rim] = True


def normals(P):
    n = np.zeros_like(P); f = np.cross(P[WF[:, 1]] - P[WF[:, 0]], P[WF[:, 2]] - P[WF[:, 0]])
    for k in range(3): np.add.at(n, WF[:, k], f)
    return n / np.linalg.norm(n, axis=1)[:, None]


POS, NOR = {}, {}
for s in SHAPES:
    P = D[s][first].copy(); deg_ = np.bincount(E.ravel(), minlength=len(U))[:, None]
    for lam in (.5, -.52) * 3:              # Taubin smoothing: takes out jitter, keeps the folds
        q = np.zeros_like(P); np.add.at(q, E[:, 0], P[E[:, 1]]); np.add.at(q, E[:, 1], P[E[:, 0]]); step = lam * (q / deg_ - P); step[on_rim] = 0; P = P + step
    POS[s], NOR[s] = P, normals(P)
i = np.argmax(POS["bind"][:, 1]); SIGN = 1 if NOR["bind"][i, 1] > 0 else -1           # rearmost point: outward is +y
for s in SHAPES: NOR[s] *= SIGN


PRESS = np.ones(len(U))                      # under straps and pads everything sewn onto the cloth lies flatter: share of its normal height
if "pack" in D:
    P = POS["pack"]; j = cKDTree(D["skin"]).query(P)[1]; n = D["skin_n"][j]; d = ((P - D["skin"][j]) * n).sum(1); L = np.r_[D["height"], 9.][cKDTree(D["foot"]).query(P - n * d[:, None], k=16, distance_upper_bound=.014)[1]].min(1)
    slv = np.char.startswith(panel[first], "sleeve"); PRESS = np.where(slv | (d > .1), 1, np.clip((L - d) / .0055, .12, 1)); deg_ = np.bincount(E.ravel(), minlength=len(U))
    for k in range(5): q = np.zeros(len(U)); np.add.at(q, E[:, 0], PRESS[E[:, 1]]); np.add.at(q, E[:, 1], PRESS[E[:, 0]]); PRESS = np.minimum(PRESS, .4 * PRESS + .6 * q / deg_) if k < 2 else .4 * PRESS + .6 * q / deg_


def phong(s, tri, b):
    """Curved point and normal inside welded triangles."""
    P, N = POS[s][tri], NOR[s][tri]; p = (P * b[..., None]).sum(1); d = ((p[:, None] - P) * N).sum(2, keepdims=True); q = ((p[:, None] - d * N) * b[..., None]).sum(1)
    n = (N * b[..., None]).sum(1); return .4 * p + .6 * q, n / np.linalg.norm(n, axis=1)[:, None]


SIDE = {}
for name in np.unique(panel):
    t = np.where(panel[F[:, 0]] == name)[0]; SIDE[name] = (t, cKDTree(flat[F[t]].mean(1)))
_a, _b = np.array([pt.NECK, 0.]), np.array(pt.SP); _d = (_b - _a) / np.linalg.norm(_b - _a)


def locate(p, side, xy):
    """Triangle and weights for pattern points; past the shoulder seam a point continues on the neighbouring panel, past the centre back on the other half."""
    xy = np.array(xy, float).reshape(-1, 2); T, B = np.zeros(len(xy), int), np.zeros((len(xy), 3))
    for i, q in enumerate(xy):
        pp, ss = p, side
        if pp == "back" and q[0] < 0: q, ss = np.array((-q[0], q[1])), -ss
        over = _d[0] * (q[1] - _a[1]) - _d[1] * (q[0] - _a[0])
        if pp != "sleeve" and over > 0 and q[0] > pt.NECK - 3: r = q - _a; q = _a + 2 * (r @ _d) * _d - r; pp = "front" if pp == "back" else "back"
        t, tree = SIDE[pp + ("L" if ss > 0 else "R")]; q = np.array((q[0] * ss, q[1])); c = t[tree.query(q, k=10)[1]]; a, b, d = (flat[F[c, k]] for k in range(3))
        den = (b[:, 0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (d[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
        v = ((q[0] - a[:, 0]) * (d[:, 1] - a[:, 1]) - (d[:, 0] - a[:, 0]) * (q[1] - a[:, 1])) / den; w = ((b[:, 0] - a[:, 0]) * (q[1] - a[:, 1]) - (q[0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / den
        g = np.c_[1 - v - w, v, w]; k = g.min(1).argmax(); T[i] = c[k]; B[i] = np.clip(g[k], -.6, 1.6) if g[k].min() > -.6 else np.clip(g[k], 0, 1) / np.clip(g[k], 0, 1).sum()
    return T, B


def surf(p, side, xy, off=0.):
    """{shape: positions} at `off` cm above the cloth."""
    T, B = locate(p, side, xy); out = {}
    for s in SHAPES: q, n = phong(s, WF[T], B); out[s] = q + n * np.reshape(off, (-1, 1)) / 100 * ((PRESS[WF[T]] * np.clip(B, 0, 1)).sum(1) / np.clip(B, 0, 1).sum(1))[:, None] if s == "pack" else q + n * np.reshape(off, (-1, 1)) / 100
    return out


# ---- materials
def mat(name, col, rough, weave=0., sheen=0., metal=0., note=""):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in bytes.fromhex(col)], 1)
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Sheen Weight"].default_value = sheen; m["material"] = note
    if weave:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = twill(); n = nt.nodes.new("ShaderNodeNormalMap"); n.inputs[0].default_value = weave; nt.links.new(t.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs["Normal"])
    return m


def twill(n=512, cm=1.6, ribs=16):
    """2/1 twill, tiling normal map: 16 diagonal ribs over 1.6 cm."""
    if "Twill" in bpy.data.images: return bpy.data.images["Twill"]
    y, x = np.mgrid[0:n, 0:n] / n; a = 2 * np.pi * ribs; h = .6 * np.abs(np.sin(a * (x + y) / 2)) + .4 * np.abs(np.sin(a * x)) * np.abs(np.sin(a * y)); h += .12 * np.sin(2 * np.pi * (3 * x + 2 * y)) * np.sin(2 * np.pi * 5 * x)
    dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 6, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 6; v = np.dstack([-dx, -dy, np.ones_like(h)]); v /= np.linalg.norm(v, axis=2)[..., None]
    im = bpy.data.images.new("Twill", n, n); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([v * .5 + .5, np.ones_like(h)]).astype(np.float32).ravel()); im.pack(); return im


M = {"Cloth": mat("Cloth", "f2f1ee", .82, .9, .25, note="Cotton/polyester twill 240 g/m2, white"), "Lining": mat("Lining", "bdb9b1", .6, .25, .2, note="Cupro twill lining, grey"),
     "Thread": mat("Thread", "cdcbc6", .7, note="Polyester thread, tone on tone"), "Button": mat("Button", "0d0b12", .28, note="Urea resin, black"),
     "Emblem": mat("Emblem", "dcdad5", .5, .4, .5, note="Piping and satin stitch, tone on tone")}


def add(name, shapes, faces, m, uv=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(shapes["bind"].tolist(), [], [list(map(int, f)) for f in faces]); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for k in m if isinstance(m, (list, tuple)) else [m]: me.materials.append(M[k])
    if smooth: me.shade_smooth()
    if uv is not None:
        lay = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx); lay.data.foreach_set("uv", (np.asarray(uv)[idx] if len(uv) == len(me.vertices) else np.asarray(uv)).astype(np.float32).ravel())
    o.shape_key_add(name="Basis"); k = o.shape_key_add(name="Relaxed"); k.data.foreach_set("co", shapes["relaxed"].astype(np.float32).ravel()); k.value = 1
    if "pack" in shapes: k = o.shape_key_add(name="Pack"); k.value = 0; k.data.foreach_set("co", shapes["pack"].astype(np.float32).ravel())
    return o


# ---- shell: every triangle in four, white outside, violet lining inside, folded edge between them
TH = .17
tris, uvs = [], []; V_t, V_b = [], []; idx = {}
for i in range(len(U)): V_t.append(None); V_b.append(None)
for f, t in enumerate(WF):
    m_ = []
    for k in range(3):
        V_t[t[k]] = f; V_b[t[k]] = np.eye(3)[k]; e = tuple(sorted((t[k], t[(k + 1) % 3])))
        if e not in idx: idx[e] = len(V_t); V_t.append(f); V_b.append((np.eye(3)[k] + np.eye(3)[(k + 1) % 3]) / 2)
        m_.append(idx[e])
    q = flat[F[f]] / 1.6; h = [(q[k] + q[(k + 1) % 3]) / 2 for k in range(3)]
    tris += [(t[0], m_[0], m_[2]), (m_[0], t[1], m_[1]), (m_[2], m_[1], t[2]), tuple(m_)]; uvs += [q[0], h[0], h[2], h[0], q[1], h[1], h[2], h[1], q[2], *h]
V_t, V_b, tris = np.array(V_t), np.array(V_b), np.array(tris); seam_ = np.zeros(len(V_t)); sv = set(weld[sew].ravel())
for i in sv: seam_[i] = 1
for k, i in idx.items():                    # midpoints of edges that run along a seam
    if k[0] in sv and k[1] in sv: seam_[i] = 1
rim2 = [(a, idx[tuple(sorted((a, b)))]) for a, b in rim] + [(idx[tuple(sorted((a, b)))], b) for a, b in rim]; ori = {}
for t in tris:
    for k in range(3): ori[t[k], t[(k + 1) % 3]] = 1
shell = {}
for s in SHAPES:
    P, N = phong(s, WF[V_t], V_b); shell[s] = np.r_[P + N * (TH / 2 - .1 * seam_[:, None]) / 100, P - N * TH / 200]
n = len(V_t); out, inn = (tris, tris[:, ::-1] + n) if SIGN > 0 else (tris[:, ::-1], tris + n); uvs = np.array(uvs).reshape(-1, 3, 2); u1, u2 = (uvs, uvs[:, ::-1]) if SIGN > 0 else (uvs[:, ::-1], uvs)
edge = [((a, b) if (a, b) in ori else (b, a)) for a, b in rim2]; rimf = [(b, a, a + n, b + n) if SIGN > 0 else (a, b, b + n, a + n) for a, b in edge]
me_f = [*out.tolist(), *inn.tolist(), *rimf]; uv = np.r_[u1.reshape(-1, 2), u2.reshape(-1, 2), np.zeros((4 * len(rimf), 2))]
o = add("Coat_Shell", shell, me_f, ("Cloth", "Lining"), uv); mi = np.zeros(len(me_f), int); mi[len(out):len(out) + len(inn)] = 1; o.data.polygons.foreach_set("material_index", mi)


# ---- parts cut on the pattern and laid on the cloth
PIPE = .24


def grid(outline, step=.55, pipe=False):
    """Fill an outline: rim points first, then an inner lattice.  Returns points, triangles, rim count, distance to the rim."""
    c = np.r_[outline, outline[:1]]; r = np.concatenate([a + (b - a) * np.linspace(0, 1, max(1, round(np.linalg.norm(b - a) / step)) + 1)[:-1, None] for a, b in zip(c, c[1:]) if np.linalg.norm(b - a) > 1e-6])      # corners stay sharp
    path = Path(r); lo, hi = r.min(0), r.max(0)
    g = np.array([(x + (j % 2) * step / 2, y) for j, y in enumerate(np.arange(lo[1], hi[1], step * .866)) for x in np.arange(lo[0], hi[0], step)]); d = cKDTree(r).query(g)[0]; g = g[path.contains_points(g) & (d > step * .6)]
    k = len(r); ed = [(i, (i + 1) % k) for i in range(k)]; ring = np.zeros((0, 2))
    if pipe:                                # a ring just inside the rim, so that the piping has a clean edge
        t = np.roll(r, -1, 0) - np.roll(r, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; w = np.c_[-t[:, 1], t[:, 0]] * PIPE; w = w if path.contains_points(r + w * .5).mean() > .5 else -w
        q = r + w; ok = np.where(path.contains_points(q) & (cKDTree(pt.resample(c, 1500)).query(q)[0] > PIPE * .93))[0]; ring = q[ok]
        ed += [(k + i, k + (i + 1) % len(ok)) for i in range(len(ok)) if np.linalg.norm(ring[(i + 1) % len(ok)] - ring[i]) < step * 1.8]; g = g[cKDTree(ring).query(g)[0] > step * .45]
    P = np.r_[r, ring, g]; V_, _, T, ov, *_ = delaunay_2d_cdt([Vector(p) for p in P], ed, [list(range(k))], 1, 1e-6); assert all(i in o[:1] or i in o for i, o in enumerate(ov[:len(P)])) and len(V_) >= len(P), "outline crosses itself"
    P = np.array([v[:] for v in V_]); T = np.array(T); a = P[T]; e, f = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; ar = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]; T = T[abs(ar) > 1e-7]; ar = ar[abs(ar) > 1e-7]; T[ar < 0] = T[ar < 0][:, ::-1]
    return P, T, len(r)


def patch(name, p, side, outline, lift, thick=.22, m=("Cloth", "Cloth"), step=.55, piped=None):
    """Slab of cloth: `lift(points)` cm above the surface, with rounded edges."""
    P, T, k = grid(np.array(outline, float), step, piped is not None); r = P[:k]; nr = cKDTree(r).query(P)[1]; d = cKDTree(pt.resample(np.r_[r, r[:1]], 3000)).query(P)[0]; h = lift(P) if callable(lift) else np.full(len(P), float(lift))
    top = surf(p, side, P, TH / 2 + h + thick * (.45 + .55 * np.sqrt(np.clip(1 - (1 - np.clip(d / .3, 0, 1)) ** 2, 0, 1)))); bot = surf(p, side, P, TH / 2 + h - .02); n = len(P); sh = {s: np.r_[top[s], bot[s]] for s in SHAPES}
    flip = orient(p, side); A = T if flip > 0 else T[:, ::-1]; R = [(i, (i + 1) % k) for i in range(k)]
    f = [*A.tolist(), *(A[:, ::-1] + n).tolist(), *[((b, a, a + n, b + n) if flip > 0 else (a, b, b + n, a + n)) for a, b in R]]
    o = add(name, sh, f, m, np.r_[P, P] / 1.6); mi = np.zeros(len(f), int); mi[len(A):2 * len(A)] = 1; 
    if piped:
        o.data.materials.append(M["Emblem"]); on = np.array([piped(q) for q in r]); mi[2 * len(A):] = np.where(on, 2, 0); mi[:len(A)] = np.where(((d[A] < PIPE * 1.15) & on[nr[A]]).all(1), 2, 0)
    o.data.polygons.foreach_set("material_index", mi); return o


def orient(p, side):
    """+1 when a counter-clockwise loop on the pattern (left-half coordinates) faces outwards on the cloth."""
    c = {"front": (8, -45), "back": (8, -40), "sleeve": (0, -20)}[p]; q = surf(p, side, [c, (c[0] + 1, c[1]), (c[0], c[1] + 1)])["bind"]; T, B = locate(p, side, [c]); n = phong("bind", WF[T], B)[1][0]
    return 1 if np.cross(q[1] - q[0], q[2] - q[0]) @ n > 0 else -1


stitch_V, stitch_F = {s: [] for s in SHAPES}, []
def stitch(p, side, path, lift=0., pitch=.42, dash=.27, r=.032):
    """Row of topstitching along a pattern path; lift is a number or a function of the points."""
    path = np.array(path, float); c = pt.resample(path, max(2, round(pt.length(path) / pitch))); a = c[:-1] + (c[1:] - c[:-1]) * (1 - dash / pitch) / 2; b = c[1:] - (c[1:] - c[:-1]) * (1 - dash / pitch) / 2; t = b - a; t /= np.linalg.norm(t, axis=1)[:, None]; w = np.c_[-t[:, 1], t[:, 0]] * r
    h = (lambda q: lift(q)) if callable(lift) else (lambda q: np.full(len(q), float(lift))); base = sum(len(v) for v in stitch_V["bind"]); k = len(a)
    rows = [(a + w, 0.), (b + w, 0.), (b - w, 0.), (a - w, 0.), (a + t * .05, .05), (b - t * .05, .05)]; S_ = [surf(p, side, q, TH / 2 + h(q) + z) for q, z in rows]
    for s in SHAPES: stitch_V[s].append(np.stack([q[s] for q in S_], 1).reshape(-1, 3))
    for i in range(k): j = base + 6 * i; stitch_F.extend([(j, j + 1, j + 5, j + 4), (j + 2, j + 3, j + 4, j + 5), (j + 1, j + 2, j + 5), (j + 3, j, j + 4)])


def inset(line_, d):
    """Shift a path sideways by d (to its left)."""
    q = np.array(line_, float); t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return q + np.c_[-t[:, 1], t[:, 0]] * d


EB, EF, ES = pt.EDGE["back"], pt.EDGE["front"], pt.EDGE["sleeve"]; roll = EF["roll"]
roll_d = lambda P: cKDTree(pt.resample(roll, 200)).query(P)[0]
lapel_h = lambda P: .12 + .7 * (1 - np.exp(-roll_d(P) / .35)) * np.exp(-roll_d(P) / 9.)       # soft roll at the fold, settling on the chest
k0 = int(np.argmin(abs(roll[:, 1] + 5.0)))
for side, L in ((1, "L"), (-1, "R")):
    lap = np.r_[pt.resample(roll[:k0 + 1], 50), [(8.4, -6.1)], pt.resample(pt.bez((11.4, -7.9), (10.2, -14), (4.6, -24), roll[0], 60), 52)[:-1]]
    patch(f"Lapel_{L}", "front", side, lap, lapel_h, .28, ("Cloth", "Lining"), .45, lambda q: cKDTree(pt.resample(roll, 200)).query(q)[0] > .3)
    e = pt.bez((11.4, -7.9), (10.2, -14), (4.6, -24), roll[0], 60); stitch("front", side, inset(e, -.55)[2:-6], lambda q: lapel_h(q) + .28); stitch("front", side, [(8.6, -6.75), (11., -8.15)], lambda q: lapel_h(q) + .28)
    # pockets
    def pocket(cx, top, w, h, r=1.8): a = np.linspace(0, math.pi / 2, 9); return np.r_[[(cx - w / 2, top), ], [(cx - w / 2 + r - r * math.cos(t), top - h + r - r * math.sin(t)) for t in a], [(cx + w / 2 - r + r * math.sin(t), top - h + r - r * math.cos(t)) for t in a], [(cx + w / 2, top)]]
    todo = [("Pocket_Hip", 11.4, -40.5, 14.5, 17.)] + ([("Pocket_Chest", 11.2, -19.5, 9., 10.5)] if side > 0 else [])
    for nme, cx, top, w, h in todo:
        gape = lambda P, cx=cx, top=top, w=w: .05 + .55 * np.exp(-(top - P[:, 1]) / 2.2) * np.clip(1 - (2 * (P[:, 0] - cx) / w) ** 2, 0, 1)
        q = pocket(cx, top, w, h); patch(f"{nme}_{L}", "front", side, q, gape, .2, ("Cloth", "Lining"), .55, lambda v, top=top: v[1] > top - .1); c = np.array((cx, top - h / 2)); s_ = c + (q - c) * ((w - .9) / w, (h - .9) / h); s_[0, 1] = s_[-1, 1] = top; stitch("front", side, s_, lambda P, g=gape: g(P) + .2)
        stitch("front", side, [(cx - w / 2 + .3, top - 2.2), (cx + w / 2 - .3, top - 2.2)], lambda P, g=gape: g(P) + .2)
    # rows of stitching along edges and seams
    stitch("front", side, inset(EF["edge"], -.7)[:, :], 0.); hem = [(-pt.EXT + .3, pt.LENGTH + 2.4), (pt.QF + 5.3, pt.LENGTH + 2.4)]; stitch("front", side, hem); stitch("back", side, [(.3, pt.LENGTH + 2.4), (pt.QB + 5.3, pt.LENGTH + 2.4)])
    stitch("back", side, [(.7, pt.LENGTH + .5), (.7, pt.VENT - .5), (.05, pt.VENT + .4)]); stitch("sleeve", side, [(-pt.SL_HEM / 2 + .1, -pt.SL_LEN + 2.6), (pt.SL_HEM / 2 - .1, -pt.SL_LEN + 2.6)])
    stitch("back", side, inset(EB["shoulder"], -.5)); a = pt.resample(EB["arm"], 60); stitch("back", side, inset(a, -.55)[1:-5]); a = pt.resample(EF["arm"], 60); stitch("front", side, inset(a, -.55)[1:-5])
    stitch("back", side, [(.45, pt.VENT + 1), (.45, pt.NAPE - .6)])

# ---- half belt at the back waist, over both halves
belt = np.r_[[(-11, -34.3), (11, -34.3)], [(11 + 1.9 * math.sin(t), -32.4 - 1.9 * math.cos(t)) for t in np.linspace(.3, math.pi - .3, 9)], [(11, -30.5), (-11, -30.5)], [(-11 - 1.9 * math.sin(t), -32.4 + 1.9 * math.cos(t)) for t in np.linspace(.3, math.pi - .3, 9)]]
patch("Half_Belt", "back", 1, belt, .12, .24); stitch("back", 1, [(-11.2, -33.85), (11.2, -33.85)], .36); stitch("back", 1, [(-11.2, -30.95), (11.2, -30.95)], .36)

# ---- collar: stand rises from the neckline, rolls over and falls onto the shoulders
nb = pt.resample(EB["neck"], 26); nf = pt.resample(roll[k0:][::-1], 14)          # back neckline from the centre out, then down the front to the gorge
half = [("back", *q) for q in nb] + [("front", *q) for q in nf[1:]]; K = len(half); tt = np.linspace(0, 1, K); out_ = []
for i, (p, x, y) in enumerate(half):
    if p == "back": q = nb; j = i
    else: q = nf; j = i - len(nb) + 1
    t = q[min(j + 1, len(q) - 1)] - q[max(j - 1, 0)]; t /= np.linalg.norm(t); d = np.array((t[1], -t[0])) if p == "back" else np.array((-t[1], t[0])); out_.append(d)
out_ = np.array(out_); out_[-1] = np.array((4.9, .5)) / np.hypot(4.9, .5); jn = len(nb) - 1; ax = _d
for i in range(K):                          # near the shoulder seam lean towards the seam's direction
    w = math.exp(-((i - jn) / 4.) ** 2); out_[i] = out_[i] * (1 - w) + ax * w; w = math.exp(-((K - 1 - i) / 3.) ** 2); out_[i] = out_[i] * (1 - w) + out_[-1] * w; out_[i] /= np.linalg.norm(out_[i])
fall = np.interp(tt, (0, .55, .85, 1), (4.6, 4.7, 4.9, 5.2)); stand = np.interp(tt, (0, .5, .8, 1), (3.0, 2.7, 1.3, .15)); order = [(-1, i) for i in range(K - 1, 0, -1)] + [(1, i) for i in range(K)]; NS = 20
rows = {s: [] for s in SHAPES}; cuv = []
base = {(sd, i): surf(half[i][0], sd, [half[i][1:]]) for sd, i in order}; near_ = {(sd, i, k): surf(half[i][0], sd, [np.array(half[i][1:]) + out_[i] * fall[i] * k], .55 if k == 1 else .75) for sd, i in order for k in (.55, 1)}
for s in SHAPES:
    B0 = np.array([base[o][s][0] for o in order]); m1 = np.array([near_[(*o, .55)][s][0] for o in order]); e1 = np.array([near_[(*o, 1)][s][0] for o in order]); c = B0.mean(0)
    def soft(q, it=6):
        for _ in range(it): q[1:-1] = q[1:-1] * .5 + (q[2:] + q[:-2]) * .25
        return q
    m1, e1 = soft(m1, 4), soft(e1, 4); st = np.array([stand[i] for _, i in order]) / 100
    for a, m_, e_, h in zip(B0, m1, e1, st):
        inw = c - a; inw[2] = 0; inw /= np.linalg.norm(inw) + 1e-9; top = a + np.array((0, 0, 1)) * h + inw * h * .12; lean = -inw
        ctl = np.array([a, a + (top - a) * .75, top + np.array((0, 0, .003)) + lean * .001, top + lean * .010 + np.array((0, 0, -.001)), m_ * .75 + (top + lean * .012) * .25, m_ * .35 + e_ * .65, e_]); u = np.r_[np.linspace(0, .955, NS - 1), 1]; q = ctl[None].repeat(NS, 0)
        for r in range(len(ctl) - 1, 0, -1):          # Bezier through the section
            q = q[:, :r] * (1 - u[:, None, None]) + q[:, 1:r + 1] * u[:, None, None]
        rows[s].append(q[:, 0])
C = {s: np.array(rows[s]) for s in SHAPES}; kk = len(order); sh = {}
for s in SHAPES:
    a, b = np.gradient(C[s], axis=0), np.gradient(C[s], axis=1); nn = np.cross(a, b); nn /= np.linalg.norm(nn, axis=2)[..., None] + 1e-12
    if nn[kk // 2, -3] @ (C[s][kk // 2, -3] - C[s].mean((0, 1))) < 0: nn = -nn
    if s == "bind": cs = np.sign((np.cross(a, b) * nn).sum(2)[kk // 2, -3])
    sh[s] = np.r_[(C[s] + nn * .0014).reshape(-1, 3), (C[s] - nn * .0014).reshape(-1, 3)]; CN = nn if s == "bind" else CN; C[s + "n"] = nn
g = lambda i, j, l=0: l * kk * NS + i * NS + j; f = []
for l in (0, 1):
    for i in range(kk - 1):
        for j in range(NS - 1): q = (g(i, j, l), g(i + 1, j, l), g(i + 1, j + 1, l), g(i, j + 1, l)); f.append(q if (cs > 0) == (l == 0) else q[::-1])
nf_ = len(f) // 2
for i in range(kk - 1):
    for j in (0, NS - 1): q = (g(i, j), g(i + 1, j), g(i + 1, j, 1), g(i, j, 1)); f.append(q if (cs > 0) == (j != 0) else q[::-1])
for j in range(NS - 1):
    for i in (0, kk - 1): q = (g(i, j), g(i, j + 1), g(i, j + 1, 1), g(i, j, 1)); f.append(q if (cs > 0) == (i == 0) else q[::-1])
cu = np.array([(i * .7, j * .45) for i in range(kk) for j in range(NS)]); o = add("Collar", sh, f, ("Cloth", "Lining", "Emblem"), np.r_[cu, cu]); mi = np.zeros(len(f), int); mi[nf_:2 * nf_] = 1; mi[2 * nf_:] = 2; mi[:nf_] = [2 * (k % (NS - 1) == NS - 2) for k in range(nf_)]; o.data.polygons.foreach_set("material_index", mi)
b0 = sum(len(v) for v in stitch_V["bind"])  # stitching near the collar's outer edge
for s in SHAPES:
    q, nn = C[s][:, -2] * .55 + C[s][:, -3] * .45, C[s + "n"][:, -2]; L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C["bind"][:, -2], axis=0), axis=1))]; N_ = round(L_[-1] / .0042); at = lambda v, w: np.stack([np.interp(v * L_[-1], L_, w[:, k]) for k in range(3)], 1)
    a, b = at((np.arange(N_) + .18) / N_, q), at((np.arange(N_) + .82) / N_, q); m_ = at((np.arange(N_) + .5) / N_, nn); t = b - a; t /= np.linalg.norm(t, axis=1)[:, None]; w = np.cross(m_, t) * .00032; h = m_ * .0014
    stitch_V[s].append(np.stack([a + w + h, b + w + h, b - w + h, a - w + h, a + h + m_ * .0005, b + h + m_ * .0005], 1).reshape(-1, 3))
for i in range(N_): j = b0 + 6 * i; stitch_F.extend([(j, j + 1, j + 5, j + 4), (j + 2, j + 3, j + 4, j + 5), (j + 1, j + 2, j + 5), (j + 3, j, j + 4)])
add("Topstitching", {s: np.concatenate(stitch_V[s]) for s in SHAPES}, stitch_F, "Thread", smooth=False)


# ---- buttons, buttonholes, emblem
def button(name, p, side, x, y, lift, r=.95):
    prof = [(0, .12), (r * .62, .12), (r * .7, .2), (r * .88, .24), (r, .15), (r, .04), (r * .9, 0), (0, 0)]; T, B = locate(p, side, [(x, y)]); q2 = surf(p, side, [(x, y + 1)]); n = 40; sh, f = {}, []
    for s in SHAPES:
        c, k = phong(s, WF[T], B); c, k = c[0], k[0]; c = c + k * (TH / 2 + lift + .06) / 100; u = q2[s][0] - c; u -= (u @ k) * k; u /= np.linalg.norm(u); v = np.cross(k, u)
        ring = [c + (k * z + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * rr) / 100 for rr, z in prof[1:-1] for i in range(n)]; hole = [c + (k * z + u * (a + .1 * math.cos(2 * math.pi * i / 10)) + v * (b + .1 * math.sin(2 * math.pi * i / 10))) / 100 for a in (-.19, .19) for b in (-.19, .19) for z in (.135,) for i in range(10)]
        th = [c + (k * z + u * a + v * b) / 100 for a in (-.19, .19) for a, b, z in ((a - .05, -.2, .14), (a + .05, -.2, .14), (a + .05, .2, .14), (a - .05, .2, .14), (a - .05, -.2, .19), (a + .05, -.2, .19), (a + .05, .2, .19), (a - .05, .2, .19))]
        sh[s] = np.array(ring + [c + k * .0012, c]); tsh = np.array(th); stitch_b.setdefault(s, []).append(tsh)
    m_ = len(prof) - 2; f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m_ - 1) for i in range(n)]; f = [q[::-1] for q in f] + [(m_ * n, i, (i + 1) % n) for i in range(n)] + [(m_ * n + 1, (m_ - 1) * n + (i + 1) % n, (m_ - 1) * n + i) for i in range(n)]
    add(name, sh, f, "Button")


stitch_b = {}
for k, y in enumerate((-32.5, -44.5, -56.5, -68.5)):
    button(f"Button_{k+1}", "front", -1, 0, y, 0.); q = [(1.15 * math.cos(t) + .1, y + .16 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)[:-1]]
    patch(f"Buttonhole_{k+1}", "front", 1, q, -.05, .1, ("Thread", "Thread"), .14); patch(f"Buttonhole_Slot_{k+1}", "front", 1, [(-.85, y - .035), (1.05, y - .035), (1.05, y + .035), (-.85, y + .035)], .03, .04, ("Button", "Button"), .1)
for k, x in enumerate((-10.6, 10.6)): button(f"Belt_Button_{k+1}", "back", 1, x, -32.4, .34, .85)
n8 = sum(len(v) for v in stitch_b["bind"]) // 8; add("Button_Thread", {s: np.concatenate(stitch_b[s]) for s in SHAPES}, [tuple(8 * i + j for j in q) for i in range(n8) for q in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))], "Thread", smooth=False)
EMB = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "radio_pack", "logo_outline.json")))
bolt = np.array(EMB[0]) * 5.4 + (11.2, -26.); patch("Emblem", "front", 1, bolt, lambda P: gape(P, 11.2, -19.5, 9.) + .27, .07, ("Emblem", "Emblem"), .16)      # the bolt alone, embroidered on the chest pocket

# ---- bone weights
if len(sys.argv) > 3:
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    with bpy.data.libraries.load(os.path.abspath(sys.argv[3])) as (a, b): b.objects = ["CloneX_Male_SuitGeo"]
    w = b.objects[0]; tmp = [w] + ([w.parent] if w.parent else []); [sc.collection.objects.link(q) for q in tmp]; bpy.context.view_layer.update()       # places it at its true size
    names = {g.index: g.name for g in w.vertex_groups}; ok = lambda n: not any(q in n for q in ("Hand", "Carpal", "Thumb", "Index", "Mid", "Ring", "Pinky", "Foot", "Toe", "Shin")); co = np.array([(w.matrix_world @ v.co)[:] for v in w.data.vertices]); tree = cKDTree(co); assert 1.2 < np.ptp(co[:, 2]) < 1.5, "character not in metres"
    G = [{names[g.group]: g.weight for g in v.groups if ok(names[g.group]) and g.weight > .001} for v in w.data.vertices]
    bones = sorted({n_ for q in G for n_ in q}); W = np.array([[q.get(n_, 0) for n_ in bones] for q in G]); tot = W.sum(1); arm_ = W[:, [any(k in n_ for k in ("Shldr", "Forearm")) for n_ in bones]].sum(1) / np.maximum(tot, 1e-6)
    sleeve = np.zeros(len(U), bool); sleeve[weld[np.char.startswith(panel, "sleeve")]] = True; P = POS["bind"]; Q = np.zeros((len(U), len(bones)))
    for part, skin in ((~sleeve, arm_ < .3), (sleeve, arm_ > .3)):         # body panels follow the trunk, sleeves the arms; hands and feet move nothing
        ids = np.where(skin & (tot > .6))[0]; d, j = cKDTree(co[ids]).query(P[part], k=24); w_ = 1 / (d + .02); Q[part] = (W[ids[j]] * w_[..., None]).sum(1) / w_.sum(1)[:, None]
    for _ in range(40):                     # blend across the armhole
        q = np.zeros_like(Q); np.add.at(q, E[:, 0], Q[E[:, 1]]); np.add.at(q, E[:, 1], Q[E[:, 0]]); Q = .5 * Q + .5 * q / np.bincount(E.ravel(), minlength=len(U))[:, None]
    tree = cKDTree(P); half_ = (Q[WF[V_t]] * V_b[..., None]).sum(1)
    for o in objs:
        if o.name == "Coat_Shell": R = np.r_[half_, half_]
        else: d, j = tree.query(np.array([v.co[:] for v in o.data.vertices]), k=4); w_ = 1 / (d + .002); R = (Q[j] * w_[..., None]).sum(1) / w_.sum(1)[:, None]
        cut = np.sort(R, axis=1)[:, -4][:, None]; R = np.where(R >= cut, R, 0); R = np.round(R / R.sum(1)[:, None], 2)
        for b_ in np.where(R.max(0) > 0)[0]:
            g = o.vertex_groups.new(name=bones[b_])
            for v in np.unique(R[:, b_]):
                if v > 0: g.add(np.where(R[:, b_] == v)[0].tolist(), float(v), "REPLACE")
    for q in tmp: bpy.data.objects.remove(q)
bpy.data.orphans_purge(do_recursive=True)
sc.unit_settings.system = "METRIC"; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[2]))
print("PARTS", len(bpy.data.objects), "TRIS", sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" for p in o.data.polygons))
