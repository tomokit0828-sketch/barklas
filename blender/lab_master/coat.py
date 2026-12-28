"""Tailor the lab master's coat.   PATTERN=<this folder> python coat.py draped.npz coat.blend [character.blend]
Stand collar, hidden closing under a flap that ends on the 30 degree line, welt pockets, turned cuffs, dark binding round the window in the back, violet lining."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.environ["PATTERN"] = HERE; sys.path.insert(0, os.path.join(HERE, "..", "lab_coat"))
from tailor import *


def tint(name, col, rough=None):
    b = M[name].node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*[(c / 255) ** 2.2 for c in bytes.fromhex(col)], 1)
    if rough: b.inputs["Roughness"].default_value = rough


tint("Lining", "3b1787", .42); tint("Thread", "d9d7d2"); tint("Emblem", "f2f1ee")
M["Binding"] = mat("Binding", "121016", .6, .25, .1, note="Bonded edge tape, black"); M["Snap"] = mat("Snap", "8d8a93", .28, metal=1., note="Titanium snap")
EB, EF, ES = pt.EDGE["back"], pt.EDGE["front"], pt.EDGE["sleeve"]
rect = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
t30 = math.tan(math.radians(30))

# ---- closing: one clean flap, buttons hidden under it
W_ = 5.2; flap = [(.12, pt.CLOSE + .2), (W_, pt.CLOSE + .2 + W_ * t30), (W_, -10.2), (W_ - 1.6, -7.9), (.12, pt.THROAT - .35)]
patch("Flap", "front", 1, flap, .10, .24, ("Cloth", "Lining"), .5); stitch("front", 1, [(W_ - .6, pt.CLOSE + .9 + W_ * t30), (W_ - .6, -10.6)], .34); stitch("front", 1, [(.6, pt.CLOSE + .95), (W_ - .7, pt.CLOSE + .75 + W_ * t30)], .34)

for side, L in ((1, "L"), (-1, "R")):
    for k, (cx, cy, w, h, lean) in enumerate([(14.6, -57., 2.6, 14.5, -.20)] + ([(12.4, -21.4, 9.2, 2.1, .0)] if side > 0 else [])):       # welts
        q = [(cx + x_ * w / 2 + (lean * y_ * h / 2 if lean else 0), cy + y_ * h / 2 + (x_ * w / 2 * .16 if not lean else 0)) for x_, y_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; patch(f"Welt_{L}{k}", "front", side, q, .04, .2, ("Cloth", "Lining"), .5)
        c = np.array((cx, cy)); s_ = [tuple(c + (np.array(p) - c) * ((w - .7) / w, (h - .7) / h)) for p in q]; stitch("front", side, s_ + s_[:1], .24)
    y0, y1 = -pt.SL_LEN + .1, -pt.SL_LEN + 5.6; w0 = lambda y: np.interp(-y, (pt.CAP, pt.SL_LEN), (pt.SL_W, pt.SL_HEM)) / 2 - .15
    patch(f"Cuff_{L}", "sleeve", side, [(-w0(y0), y0), (w0(y0), y0), (w0(y1), y1), (-w0(y1), y1)], .05, .22, ("Cloth", "Lining"), .5); stitch("sleeve", side, [(-w0(y1) + .2, y1 - .5), (w0(y1) - .2, y1 - .5)], .28)
    # seams that shape the waist
    fs = pt.bez((13.6, -12.5), (8.8, -20), (8.6, -34), (10.2, -50), 60); fs = np.r_[fs, pt.bez((10.2, -50), (11.6, -64), (15, -82), (17.5, pt.LENGTH + 2.6), 50)[1:]]
    stitch("front", side, inset(fs, .28), 0.); stitch("front", side, inset(fs, -.28), 0.)
    bs = pt.bez((14.2, -11), (11.4, -20), (10.4, -32), (11.6, -46), 60); bs = np.r_[bs, pt.bez((11.6, -46), (12.8, -62), (17, -82), (19.5, pt.LENGTH + 2.6), 50)[1:]]
    stitch("back", side, inset(bs, .28), 0.); stitch("back", side, inset(bs, -.28), 0.)
    stitch("back", side, inset(EB["shoulder"], -.5)); a = pt.resample(EB["arm"], 60); stitch("back", side, inset(a, -.55)[1:-5]); a = pt.resample(EF["arm"], 60); stitch("front", side, inset(a, -.55)[1:-5])
    stitch("back", side, inset(pt.resample(EB["vent"], 80), -.6)[2:-2]); stitch("front", side, inset(pt.resample(EF["skirt"], 80), -.6)[2:-3]); stitch("back", side, [(3.6, pt.LENGTH + 2.4), (pt.QB + pt.FLARE - .6, pt.LENGTH + 2.4)]); stitch("front", side, [(10.5, pt.LENGTH + 2.9), (17, pt.LENGTH + 2.4), (pt.QF + pt.FLARE - .6, pt.LENGTH + 2.4)])


def strip(name, order, half_w, half_h, m, uvs=.6):
    """Bound edge: oval section along edges of the pattern; order = [(panel, side, points)] in one line."""
    n, V_, k = 12, {}, 0; o = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
    hi, lo = [[surf(p, sd, q, z) for p, sd, q in order] for z in (.3, -.3)]
    for s in SHAPES:
        a, b = np.concatenate([q[s] for q in hi]), np.concatenate([q[s] for q in lo]); c = (a + b) / 2; N = a - b; N /= np.linalg.norm(N, axis=1)[:, None]; t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12; w = np.cross(t, N); V_[s] = np.concatenate([c + (w * x_ * half_w + N * y_ * half_h) / 100 for x_, y_ in o]).reshape(n, -1, 3).transpose(1, 0, 2).reshape(-1, 3); k = len(c)
    f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(k - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((k - 1) * n + i for i in range(n))]; ob = add(name, V_, f, m, [(i * .3, j * uvs) for j in range(k) for i in range(n)])
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free(); return ob


win = pt.resample(EB["window"], 90); strip("Window_Binding", [("back", 1, win), ("back", -1, win[::-1][1:])], .42, .24, "Binding")

# ---- stand collar
nb, nf = pt.resample(EB["neck"], 22), pt.resample(EF["roll"][::-1], 26)[1:]; nf = nf[nf[:, 0] > .55]; half = [("back", *q) for q in nb] + [("front", *q) for q in nf]; K = len(half); order = [(-1, i) for i in range(K - 1, 0, -1)] + [(1, i) for i in range(K)]; NS, kk = 12, 2 * K - 1
u_ = np.array([abs(i) / (K - 1) for _, i in order]); base = [surf(half[i][0], sd, [half[i][1:]]) for sd, i in order]; tall = np.interp(u_, (0, .45, .9, 1), (1.1, 1.0, 1.4, 1.6)) / 100; sh = {}
for s in SHAPES:
    B0 = np.array([b[s][0] for b in base])
    for _ in range(10): B0[1:-1] = B0[1:-1] * .5 + (B0[2:] + B0[:-2]) * .25
    c = B0.mean(0); out_ = B0 - c; out_[:, 2] = 0; out_ /= np.linalg.norm(out_, axis=1)[:, None]; g_ = []
    for j in range(NS):
        t = j / (NS - 1); lean = .0015 - .006 * t + .0125 * t * t; g_.append(B0 + np.array((0, 0, 1)) * (tall * t)[:, None] + out_ * lean + np.array((0, 0, -.004)) * (1 - t))
    C = np.stack(g_, 1); a, b = np.gradient(C, axis=0), np.gradient(C, axis=1); nn = np.cross(a, b); nn /= np.linalg.norm(nn, axis=2)[..., None] + 1e-12
    if (nn[:, 5] * out_).sum() < 0: nn = -nn
    e = np.ones((kk, NS, 1)); e[:, -1] = .55; e[0] = e[-1] = .55; sh[s] = np.r_[(C + nn * .0017 * e).reshape(-1, 3), (C - nn * .0017 * e).reshape(-1, 3)]
g = lambda i, j, l=0: l * kk * NS + i * NS + j; f = [(g(i, j, l), g(i + 1, j, l), g(i + 1, j + 1, l), g(i, j + 1, l)) for l in (0, 1) for i in range(kk - 1) for j in range(NS - 1)]; nf_ = len(f) // 2
f += [(g(i, j), g(i + 1, j), g(i + 1, j, 1), g(i, j, 1)) for i in range(kk - 1) for j in (0, NS - 1)] + [(g(i, j), g(i, j + 1), g(i, j + 1, 1), g(i, j, 1)) for j in range(NS - 1) for i in (0, kk - 1)]; cu = np.array([(i * .7, j * .4) for i in range(kk) for j in range(NS)])
o = add("Collar_Stand", sh, f, ("Cloth", "Lining"), np.r_[cu, cu]); mi = np.zeros(len(f), int); mi[nf_:2 * nf_] = 1; o.data.polygons.foreach_set("material_index", mi)
import bmesh
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()


def stud(name, p, side, x, y, lift, r):
    prof = [(r * .55, .16), (r * .8, .15), (r, .06), (r, 0.)]; T, B = locate(p, side, [(x, y)]); q2 = surf(p, side, [(x, y + 1)]); n = 32; sh = {}
    for s in SHAPES:
        c, k = phong(s, WF[T], B); c, k = c[0], k[0]; c = c + k * (TH / 2 + lift) / 100; u = q2[s][0] - c; u -= (u @ k) * k; u /= np.linalg.norm(u); v = np.cross(k, u); sh[s] = np.array([c + (k * z + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * rr) / 100 for rr, z in prof for i in range(n)] + [c + k * .0014])
    m_ = len(prof); f = [(j * n + (i + 1) % n, j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n)[::-1] for j in range(m_ - 1) for i in range(n)] + [(m_ * n, i, (i + 1) % n) for i in range(n)]; add(name, sh, f, "Snap")


stud("Snap_Throat", "front", 1, W_ - 2.0, -10.4, .36, .62)
for sd, L in ((1, "L"), (-1, "R")): stud(f"Snap_Cuff_{L}", "sleeve", sd, -6.2, -pt.SL_LEN + 2.8, .30, .52)
add("Topstitching", {s: np.concatenate(stitch_V[s]) for s in SHAPES}, stitch_F, "Thread", smooth=False)
if len(sys.argv) > 3: weigh(sys.argv[3])
finish(sys.argv[2])
