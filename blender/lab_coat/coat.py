"""Tailor the draped cloth into the finished lab coat.   python coat.py draped.npz lab_coat.blend [character.blend]
Everything is laid out on the flat pattern and carried onto the cloth, so each part has the same topology in both shapes:
Basis = the character's own pose (for the rig), shape keys "Relaxed" = arms down, "Pack" = arms down and held by the backpack's harness.  With the character given, its bone weights are copied as vertex groups."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tailor import *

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
out_ = np.array(out_); out_[-1] = np.array((4.9, .5)) / np.hypot(4.9, .5); jn = len(nb) - 1; ax = np.array(pt.SP) - (pt.NECK, 0); ax = ax / np.linalg.norm(ax)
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
if len(sys.argv) > 3: weigh(sys.argv[3])
finish(sys.argv[2])
