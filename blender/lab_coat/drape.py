"""Sew the pattern round the wearer and let it hang.   python drape.py character.blend out.npz [press.npz]
Seams are closed from the start; every edge gets its rest length from the flat pattern (extended position-based dynamics: stretch, bending, gravity,
contact with the body and of cloth with cloth).  Settles in the character's own pose, then the arms come down.  The character is only read, never stored."""
import math, os, sys, time
import bpy, numpy as np
from numba import njit
from scipy.spatial import cKDTree
from mathutils import Matrix
sys.path.insert(0, os.environ.get("PATTERN") or os.path.dirname(os.path.abspath(__file__)))
import pattern as pt
try: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]), use_scripts=False, load_ui=False)
except RuntimeError: pass                   # harmless shape-key warnings in the character file
sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); SETTLE, LOWER, END = 60, 105, 150
if arm.animation_data: arm.animation_data_clear()


def turn(bone, deg, axis):
    b = arm.pose.bones[bone]; M = arm.matrix_world @ b.matrix; h = M.translation.copy()
    b.matrix = arm.matrix_world.inverted() @ Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ M; bpy.context.view_layer.update()


def pose(t):                                # 0: as modelled, 1: arms relaxed
    for s, L in ((1, "l"), (-1, "r")):
        for b in ("ShldrBend", "ForearmBend"): arm.pose.bones[L + b].matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update(); turn(L + "ShldrBend", s * 27 * t, "Y"); turn(L + "ForearmBend", s * 8 * t, "Y"); turn(L + "ForearmBend", -14 * t, "X")


def body():
    """Points on the skin with outward normals: vertices and face centres."""
    P, N = [], []; dg = bpy.context.evaluated_depsgraph_get()
    for n in ("CloneX_Male_SuitGeo", "CloneX_HeadGeo"):
        e = bpy.data.objects[n].evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; R = M.to_3x3()
        P += [M @ v.co for v in me.vertices] + [M @ f.center for f in me.polygons]; N += [(R @ v.normal).normalized() for v in me.vertices] + [(R @ f.normal).normalized() for f in me.polygons]; e.to_mesh_clear()
    return np.array([p[:] for p in P]), np.array([n[:] for n in N])


def trunk():
    """Which of those points belong to the trunk and legs, not to an arm."""
    out = []
    for n in ("CloneX_Male_SuitGeo", "CloneX_HeadGeo"):
        o = bpy.data.objects[n]; g = {x.index for x in o.vertex_groups if any(k in x.name for k in ("Shldr", "Forearm", "Hand", "Carpal", "Thumb", "Index", "Mid", "Ring", "Pinky"))}; w = np.array([sum(q.weight for q in v.groups if q.group in g) for v in o.data.vertices]) if len(g) else np.zeros(len(o.data.vertices))
        out += [w, np.array([w[list(f.vertices)].mean() for f in o.data.polygons])]
    return np.concatenate(out) < .4


KEYS = []                                   # the skin at six stages of the arm movement
for t in range(6): pose(t / 5); KEYS.append(body())

# ---- lay the panels round the body
C = -.045                                   # y of the body's middle
half = pt.mesh(); verts, flat, faces, sew, panel = [], [], [], [], []
A, E, W = np.array([.128, -.018, 1.31]), np.array([.273, -.001, 1.136]), np.array([.424, -.016, .974])


def wrap(p, x, y):
    """Pattern point (cm) to a starting place in the room (m)."""
    if p == "sleeve":
        w = np.interp(-y, (pt.CAP, pt.SL_LEN), (pt.SL_W, pt.SL_HEM)); a = 2 * math.pi * x / w; r = w / 200 / math.pi; s = -y / 100
        L = np.linalg.norm(E - A); d1, d2 = (E - A) / L, (W - E) / np.linalg.norm(W - E); k = min(1, max(0, (s - L + .05) / .1)); d = d1 * (1 - k) + d2 * k; d /= np.linalg.norm(d)
        c = A + d1 * s if s < L else E + d2 * (s - L); up = np.cross(d, (0, -1, 0)); up /= np.linalg.norm(up); up = up if up[2] > 0 else -up
        return c + r * (math.cos(a) * up + math.sin(a) * np.array((0, -1, 0))) * (1 if a <= math.pi else 1)
    z = 1.352 + y / 100; full = 2 * (pt.QB + pt.QF) + 2 * np.interp(-y, (18, 46, -pt.LENGTH), (0, .8, 2 * pt.FLARE)); half_ = full / 2
    arc = x if p == "back" else half_ - x; th = math.pi * arc / half_           # 0 at the centre back, pi at the centre front
    b = full / 200 / math.pi * .86; a_ = full / 200 / math.pi * 1.13; top = max(0, (y + 16) / 16); cy = C * (1 - top) - .015 * top
    return np.array((a_ * math.sin(th), cy + b * (1 - .72 * top) * math.cos(th), z))


for s in (1, -1):
    base = {}
    for p, (P, T, ids) in half.items():
        base[p] = len(verts)
        for x, y in P: q = wrap(p, x, y); verts.append((s * q[0], q[1], q[2])); flat.append((s * x, y)); panel.append((p, s))
        T = T if (p != "front") == (s > 0) else T[:, ::-1]; faces += [tuple(int(i) + base[p] for i in t) for t in T]
    for (pa, ea), (pb, eb), rev in pt.SEAMS:
        a, b = half[pa][2][ea], half[pb][2][eb]; sew += [(base[pa] + i, base[pb] + j) for i, j in zip(a, b[::-1] if rev else b)]
    if s > 0: first = base
    else: sew += [(first[p] + i, base[p] + i) for p, e in pt.CENTRE for i in half[p][2][e]]
verts, flat, panel = np.array(verts), np.array(flat), np.array([f"{p}{'L' if s > 0 else 'R'}" for p, s in panel]); F = np.array(faces)
print(len(verts), "points", len(F), "triangles, seams start", round(max(np.linalg.norm(verts[a] - verts[b]) for a, b in sew) * 100, 1), "cm apart", flush=True)
root = np.arange(len(verts))                # weld the seams
def find(i):
    while root[i] != i: i = root[i]
    return i
for a, b in sew: root[find(b)] = find(a)
root = np.array([find(i) for i in range(len(root))]); u, weld = np.unique(root, return_inverse=True); n = len(u)
X = np.zeros((n, 3)); np.add.at(X, weld, verts); X /= np.bincount(weld)[:, None]; W3 = weld[F]
# rest lengths from the pattern; bending by the distance between the two corners opposite an edge, laid flat
L0, wing = {}, {}
for t, g in zip(F, W3):
    p = flat[t] / 100
    for k in range(3):
        a, b, c = k, (k + 1) % 3, (k + 2) % 3; e = (min(g[a], g[b]), max(g[a], g[b])); L0.setdefault(e, []).append(np.linalg.norm(p[a] - p[b]))
        d = (p[b] - p[a]) / np.linalg.norm(p[b] - p[a]); v = p[c] - p[a]; s = v @ d; h = math.sqrt(max(0, v @ v - s * s)); s = s if g[a] == e[0] else np.linalg.norm(p[b] - p[a]) - s; wing.setdefault(e, []).append((g[c], s, h))
E1 = np.array(list(L0)); R1 = np.array([np.mean(v) for v in L0.values()])
B = [(w[0][0], w[1][0], math.hypot(w[0][1] - w[1][1], w[0][2] + w[1][2])) for w in wing.values() if len(w) == 2]; E2 = np.array([b[:2] for b in B]); R2 = np.array([b[2] for b in B])
q = flat[F] / 100; ar = abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0])) / 2; m = np.zeros(n)
for k in range(3): np.add.at(m, W3[:, k], ar * .24 / 3)                 # cotton-polyester twill, 240 g/m2
rng = np.random.default_rng(3); o1, o2 = rng.permutation(len(E1)), rng.permutation(len(E2)); E1, R1, E2, R2 = E1[o1], R1[o1], E2[o2], R2[o2]
near = {i: {i} for i in range(n)}
for a, b in E1: near[a].add(b); near[b].add(a)
two = {i: set().union(*(near[j] for j in v)) for i, v in near.items()}


@njit(cache=True)
def springs(x, w, e, r, soft):
    for k in range(len(e)):
        a, b = e[k]; d = x[a] - x[b]; l = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) + 1e-12; g = -(l - r[k]) / (w[a] + w[b] + soft) / l
        for c in range(3): x[a, c] += w[a] * g * d[c]; x[b, c] -= w[b] * g * d[c]


@njit(cache=True)
def touch(x, p, bp, bn, gap, mu):
    for i in range(len(x)):
        d = 0.
        for c in range(3): d += (x[i, c] - bp[i, c]) * bn[i, c]
        if d < gap and d > -.06:
            push = gap - d; s = 0.
            for c in range(3): x[i, c] += push * bn[i, c]; 
            t0 = x[i, 0] - p[i, 0]; t1 = x[i, 1] - p[i, 1]; t2 = x[i, 2] - p[i, 2]; k = t0 * bn[i, 0] + t1 * bn[i, 1] + t2 * bn[i, 2]
            t0 -= k * bn[i, 0]; t1 -= k * bn[i, 1]; t2 -= k * bn[i, 2]; s = math.sqrt(t0 * t0 + t1 * t1 + t2 * t2) + 1e-12; f = min(1., mu * push / s)
            x[i, 0] -= t0 * f; x[i, 1] -= t1 * f; x[i, 2] -= t2 * f


@njit(cache=True)
def apart(x, q, gap):
    for k in range(len(q)):
        a, b = q[k]; d = x[a] - x[b]; l = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2) + 1e-12
        if l < gap:
            for c in range(3): x[a, c] += .5 * (gap - l) / l * d[c]; x[b, c] -= .5 * (gap - l) / l * d[c]


SUB = 30; h = 1 / 30 / SUB; w = 1 / m; vel = np.zeros_like(X); snap = {}; t0 = time.time(); BEND = float(os.environ.get("BEND", 6))
FIT = len(sys.argv) > 3; LAST = END + (75 if FIT else 0)                 # with the backpack: pads and straps close on the coat, then it settles
if FIT:
    Z = np.load(sys.argv[3]); tr = trunk(); tp, tn = KEYS[5][0][tr], KEYS[5][1][tr]; ttree = cKDTree(tp); bp, bn, tree = tp, tn, ttree; hp = Z["harness"]; j = tree.query(hp)[1]; hd = ((hp - bp[j]) * bn[j]).sum(1); foot = hp - bn[j] * hd[:, None]; ok = (hd > .002) & (hd < .08) & (np.linalg.norm(foot - bp[j], axis=1) < .03); foot, hd = foot[ok], hd[ok]; ftree = cKDTree(foot)
    slv = np.ones(n, bool); slv[weld[~np.char.startswith(panel, "sleeve")]] = False; c_ = .015; ij = lambda q: (np.clip(((q[:, 0] + .4) / c_).astype(int), 0, 53), np.clip((q[:, 2] / c_).astype(int), 0, 119)); wall = np.full((54, 120), 9.); np.minimum.at(wall, ij(Z["pack"]), Z["pack"][:, 1])


def limits(X, bp, bn, j):
    """How far from the skin each point may be under the nearest strap or pad (large where there is none)."""
    d = ((X - bp[j]) * bn[j]).sum(1); r, k = ftree.query(X - bn[j] * d[:, None], k=12, distance_upper_bound=.009); q = np.r_[hd, 9.][k]; return d, q.min(1)


for f in range(1, LAST + 1):
    s = min(1, max(0, (f - SETTLE) / (LOWER - SETTLE))) * 5; k = min(4, int(s)); a = s - k; bp = KEYS[k][0] * (1 - a) + KEYS[k + 1][0] * a; bn = KEYS[k][1] * (1 - a) + KEYS[k + 1][1] * a; tree = cKDTree(bp)
    for i in range(SUB):
        if i % 6 == 0:
            j = tree.query(X, workers=2)[1]; q = cKDTree(X).query_pairs(.0085, output_type="ndarray"); q = np.array([e for e in q if e[1] not in two[e[0]]] or np.zeros((0, 2)), int).reshape(-1, 2)
        P = X.copy(); g = min(1, f / 15); X += vel * h; X[:, 2] -= 9.81 * g * h * h
        springs(X, w, E2, R2, BEND * .1 / h / h); [springs(X, w, E1, R1, 0.) for _ in range(3)]; apart(X, q, .007); touch(X, P, bp[j], bn[j], .005, .35)
        if f > END:                         # held between skin and harness, and in front of the pack
            if i % 6 == 0: jt = ttree.query(X, workers=2)[1]; lim = np.where(slv, 9., np.maximum(.0035, limits(X, tp, tn, jt)[1] - .0045) + .13 * max(0, 1 - (f - END) / 45) ** 2)
            d = ((X - tp[jt]) * tn[jt]).sum(1); hit = (d > lim) & (d < .17); X = np.where(hit[:, None], P + (X - P) * .3, X); d = ((X - tp[jt]) * tn[jt]).sum(1); X -= tn[jt] * np.where(hit, np.maximum(0, d - lim), 0)[:, None]; near_ = X[:, 1] < wall[ij(X)] + .12; X[:, 1] = np.where(near_, np.minimum(X[:, 1], wall[ij(X)] - .004 + .1 * max(0, 1 - (f - END) / 40) ** 2), X[:, 1])
        vel = (X - P) / h * (1 - (3. if f < 25 or END - 15 < f <= END or f > LAST - 15 else 1.2) * h); sp = np.linalg.norm(vel, axis=1); vel *= np.minimum(1, 2.5 / (sp + 1e-9))[:, None]
    if f in (10, 30, SETTLE, LOWER, END, LAST):
        snap[f] = X.copy(); l = np.linalg.norm(X[E1[:, 0]] - X[E1[:, 1]], axis=1) / R1; print(f"frame {f}: {time.time() - t0:.0f} s, stretch 1/50/99 % {np.percentile(l, (1, 50, 99)).round(3)}, speed {sp.mean() * 100:.1f} cm/s, z {X[:, 2].min():.2f}..{X[:, 2].max():.2f}", flush=True)
extra = dict(pack=snap[LAST][weld], skin=tp, skin_n=tn, foot=foot, height=hd) if FIT else {}
np.savez_compressed(sys.argv[2], **extra, bind=snap[SETTLE][weld], relaxed=snap[END][weld], flat=flat, faces=F, sew=np.array(sew), panel=panel)
