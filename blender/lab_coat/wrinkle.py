"""Fine folds.   python wrinkle.py draped.npz out.npz [reach_mm=14] [bend=.32] [slack=.12]
drape.py works with a 8.5 mm mesh, too coarse for the cloth to buckle where it is pressed together: the surplus just vanishes.  Here every triangle is cut in four and the
fine cloth gets back the lengths of the flat pattern while it stays tied to the draped one (Mueller & Chentanez 2010, "Wrinkle meshes").  Where nothing is compressed nothing changes."""
import math, os, sys
import numpy as np
from numba import njit
from scipy.spatial import cKDTree
D = dict(np.load(sys.argv[1])); F, flat, sew, panel = D["faces"], D["flat"], D["sew"], D["panel"]; REACH = float(sys.argv[3]) / 1000 if len(sys.argv) > 3 else .014; BEND = float(sys.argv[4]) if len(sys.argv) > 4 else .32; SLACK = float(sys.argv[5]) if len(sys.argv) > 5 else .12; n = len(flat)


def welded(n, sew):
    r = np.arange(n)
    def find(i):
        while r[i] != i: i = r[i]
        return i
    for a, b in sew: r[find(b)] = find(a)
    return np.array([find(i) for i in range(n)])


w0 = welded(n, sew); mid = {}; T = []; ends = []; rim = {}
for t in F:
    m = []
    for k in range(3):
        a, b = int(t[k]), int(t[(k + 1) % 3]); e = (min(a, b), max(a, b))
        if e not in mid: mid[e] = n + len(ends); ends.append(e); rim[e] = 0
        rim[e] += 1; m.append(mid[e])
    T += [(t[0], m[0], m[2]), (m[0], t[1], m[1]), (m[2], m[1], t[2]), tuple(m)]
ends = np.array(ends); T = np.array(T); up = lambda q: np.r_[q, (q[ends[:, 0]] + q[ends[:, 1]]) / 2]; pair = {}; more = []
for e, c in rim.items():                    # the new points in the seams are sewn as well
    if c == 1: k = tuple(sorted((w0[e[0]], w0[e[1]]))); more.append((pair[k], mid[e])) if k in pair else pair.__setitem__(k, mid[e])
flat2 = up(flat); sew2 = np.r_[sew, np.array(more).reshape(-1, 2)]; root = welded(len(flat2), sew2); U, weld = np.unique(root, return_inverse=True); W = weld[T]; B = np.zeros((len(U), 3)); np.add.at(B, weld, up(D["pack"])); B /= np.bincount(weld)[:, None]
E, wing = {}, {}; p2 = np.r_[panel, panel[ends[:, 0]]]; cut = flat2.copy()
for k_, (ys, ex) in {"sleeve": ((-60, -46, -42, -32, -22, -14, -8, 0), (0, 0, 1.2, .8, 1.3, .5, 0, 0)), "front": ((-60, -36, -30, -24, -14, 0), (0, 0, .5, .3, 0, 0)), "back": ((-60, -36, -30, -24, -14, 0), (0, 0, .5, .3, 0, 0))}.items():
    q = np.char.startswith(p2, k_); y = np.linspace(-130, 0, 1301); g = np.cumsum(1 + SLACK * np.interp(y, ys, ex)) * .1; cut[q, 1] = np.interp(flat2[q, 1], y, g)      # ease along the arm and over the waist: a worn coat rides up there
for t, g in zip(T, W):
    p = cut[t] / 100
    for k in range(3):
        a, b, c = k, (k + 1) % 3, (k + 2) % 3; e = (min(g[a], g[b]), max(g[a], g[b])); l = np.linalg.norm(p[a] - p[b]); E.setdefault(e, []).append(l); d = (p[b] - p[a]) / l; v = p[c] - p[a]; s = v @ d; h = math.sqrt(max(0, v @ v - s * s)); wing.setdefault(e, []).append((g[c], s if g[a] == e[0] else l - s, h))
E1 = np.array(list(E)); R1 = np.array([np.mean(v) for v in E.values()]); q = [(v[0][0], v[1][0], math.hypot(v[0][1] - v[1][1], v[0][2] + v[1][2])) for v in wing.values() if len(v) == 2]; E2 = np.array([v[:2] for v in q]); R2 = np.array([v[2] for v in q])
nor = np.zeros_like(B); f_ = np.cross(B[W[:, 1]] - B[W[:, 0]], B[W[:, 2]] - B[W[:, 0]]); [np.add.at(nor, W[:, k], f_) for k in range(3)]; nor /= np.linalg.norm(nor, axis=1)[:, None]; i = np.argmax(B[:, 1]); nor *= 1 if nor[i, 1] > 0 else -1
smooth = B.copy(); deg = np.bincount(E1.ravel(), minlength=len(U))[:, None]
for _ in range(4): a_ = np.zeros_like(B); np.add.at(a_, E1[:, 0], smooth[E1[:, 1]]); np.add.at(a_, E1[:, 1], smooth[E1[:, 0]]); smooth = .5 * smooth + .5 * a_ / deg
R1 = np.maximum(R1, 0); base = np.linalg.norm(B[E1[:, 0]] - B[E1[:, 1]], axis=1); R1 = np.where(base > R1, base, R1); R2 = np.maximum(R2, np.linalg.norm(B[E2[:, 0]] - B[E2[:, 1]], axis=1))
hi = np.full(len(U), REACH); lo = np.full(len(U), -.45 * REACH); edge = np.unique([weld[mid[e]] for e, c in rim.items() if c == 1 and tuple(sorted((w0[e[0]], w0[e[1]]))) in pair])
if "skin" in D:                             # not through the skin, not through straps and pads
    j = cKDTree(D["skin"]).query(B)[1]; sn = D["skin_n"][j]; d = ((B - D["skin"][j]) * sn).sum(1); L = np.r_[D["height"], 9.][cKDTree(D["foot"]).query(B - sn * d[:, None], k=16, distance_upper_bound=.016)[1]].min(1); slv = np.char.startswith(np.r_[panel, panel[ends[:, 0]]][np.unique(weld, return_index=True)[1]], "sleeve"); near = ~slv & (d < .10)
    hi = np.where(near & (L < 1), np.clip(L - .0050 - d, 0., REACH), hi); lo = np.where(near, np.maximum(lo, np.minimum(0, .0045 - d)), lo); lo = np.where(near & (L < 1), np.maximum(lo, -.001), lo)
    for _ in range(6): a_ = np.zeros(len(U)); np.add.at(a_, E1[:, 0], hi[E1[:, 1]]); np.add.at(a_, E1[:, 1], hi[E1[:, 0]]); hi = np.minimum(hi, .3 * hi + .7 * a_ / deg[:, 0])
if os.environ.get("WORN"):                  # not through what is worn under the sleeves either:  WORN=character.blend  (object Wearer_Suit)
    import bpy
    with bpy.data.libraries.load(os.path.abspath(os.environ["WORN"])) as (src, dst): dst.objects = [o for o in src.objects if o == "Wearer_Suit"]
    o = dst.objects[0]; bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); M = np.array(o.matrix_world); v = np.empty(3 * len(o.data.vertices)); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; o.data.calc_loop_triangles(); tr = np.array([q.vertices[:] for q in o.data.loop_triangles]); fn = np.cross(v[tr[:, 1]] - v[tr[:, 0]], v[tr[:, 2]] - v[tr[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-12
    pts = np.concatenate([(v[tr] * np.array(b)[None, :, None]).sum(1) for b in ((1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8))]); fn = np.tile(fn, (4, 1)); kt = cKDTree(pts); need = np.full(len(U), -9.); dist, js = kt.query(smooth, k=24)
    for k in range(js.shape[1]): c = (fn[js[:, k]] * nor).sum(1); w = (dist[:, k] < .03) & (c > .4); need = np.where(w, np.maximum(need, .0034 - ((smooth - pts[js[:, k]]) * fn[js[:, k]]).sum(1) / np.maximum(c, .4)), need)
    need = np.where(slv, np.clip(need, -9, .010), -9); print("points of the cloth nearer than 3.4 mm to the suit", int((need > 0).sum()), "worst mm", (need.max() * 1000).round(1)); lo = np.maximum(lo, need)
    for _ in range(3): a_ = np.full(len(U), -9.); np.maximum.at(a_, E1[:, 0], lo[E1[:, 1]]); np.maximum.at(a_, E1[:, 1], lo[E1[:, 0]]); lo = np.maximum(lo, lo * .5 + a_ * .5)
    hi = np.where(slv, np.maximum(hi, lo), hi); lo = np.minimum(lo, hi)
rng = np.random.default_rng(5); noise = rng.normal(0, 1, len(U))
for _ in range(10): a_ = np.zeros(len(U)); np.add.at(a_, E1[:, 0], noise[E1[:, 1]]); np.add.at(a_, E1[:, 1], noise[E1[:, 0]]); noise = .4 * noise + .6 * a_ / deg[:, 0]
X = B + nor * (noise / noise.std() * .0005)[:, None]; o1, o2 = rng.permutation(len(E1)), rng.permutation(len(E2)); E1, R1, E2, R2 = E1[o1], R1[o1], E2[o2], R2[o2]


@njit(cache=True)
def solve(x, b, nn, lo, hi, e, r, e2, r2, k2, it, reach):
    v = np.zeros_like(x)
    for q in range(it):
        p = x.copy(); x += v * .92
        for k in range(len(e2)):
            i, j = e2[k]; d = x[i] - x[j]; l = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) + 1e-12; g = -.5 * k2 * (l - r2[k]) / l
            for c in range(3): x[i, c] += g * d[c]; x[j, c] -= g * d[c]
        for k in range(len(e)):
            i, j = e[k]; d = x[i] - x[j]; l = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) + 1e-12; g = -.5 * .9 * (l - r[k]) / l
            for c in range(3): x[i, c] += g * d[c]; x[j, c] -= g * d[c]
        for i in range(len(x)):          # tied to the draped cloth: free along the normal within lo..hi, a little sideways
            h = 0.
            for c in range(3): h += (x[i, c] - b[i, c]) * nn[i, c]
            s0 = x[i, 0] - b[i, 0] - h * nn[i, 0]; s1 = x[i, 1] - b[i, 1] - h * nn[i, 1]; s2 = x[i, 2] - b[i, 2] - h * nn[i, 2]; l = math.sqrt(s0 * s0 + s1 * s1 + s2 * s2) + 1e-12; f = min(1., .5 * reach / l); h = min(hi[i], max(lo[i], h)) * .998
            x[i, 0] = b[i, 0] + h * nn[i, 0] + s0 * f; x[i, 1] = b[i, 1] + h * nn[i, 1] + s1 * f; x[i, 2] = b[i, 2] + h * nn[i, 2] + s2 * f
        v = x - p
        for i in range(len(x)):
            l = math.sqrt(v[i, 0] ** 2 + v[i, 1] ** 2 + v[i, 2] ** 2)
            if l > .001: v[i] *= .001 / l
    return x


sq = lambda X: np.percentile(np.linalg.norm(X[E1[:, 0]] - X[E1[:, 1]], axis=1) / R1, (1, 5, 50)).round(3); print("length against the pattern, 1/5/50 %: before", sq(B), end=" "); X = solve(X, smooth, nor, lo, hi, E1.astype(np.int64), R1, E2.astype(np.int64), R2, BEND, 500, REACH); h = ((X - smooth) * nor).sum(1) * 1000; print("after", sq(X), " folds, mm: spread", h.std().round(2), "from", np.percentile(h, 1).round(1), "to", np.percentile(h, 99).round(1))
D.update(faces=T, flat=flat2, sew=sew2, panel=np.r_[panel, panel[ends[:, 0]]], pack=X[weld], bind=up(D["bind"]), relaxed=up(D["relaxed"]), fine=np.array(1)); np.savez_compressed(sys.argv[2], **D)
