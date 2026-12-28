"""Lab-coat pattern drafted from the wearer's measurements.  Flat panels in cm: x from the centre line, y up from the shoulder-neck point.

Body: chest 76, waist 61, hip 83, shoulder width 28, arm 48 cm, height 163 cm.  Each panel is drafted for the wearer's left and mirrored."""
import math
import numpy as np
from scipy.spatial import Delaunay
from matplotlib.path import Path

STEP = .85                                                     # mesh size, cm
LENGTH, ARM_Y, VENT = -82., -18.5, -54.                         # hem, underarm level, top of the back vent
FLARE = 5.5                                                     # how much wider each side seam ends at the hem
NECK, SHOULDER, DROP, NAPE = 7., 15., 2., -1.8                  # half neck width, half shoulder width, shoulder slope, back neck drop
QB, QF, EXT = 23.5, 22.5, 2.                                    # back / front quarter chest, button extension
BREAK = -31.                                                    # where the lapel starts to roll
SL_W, SL_LEN, SL_HEM = 34., 50.5, 25.                            # sleeve: width at the underarm, length from the shoulder, hem width


def bez(a, b, c, d, n=40):
    t = np.linspace(0, 1, n)[:, None]; a, b, c, d = map(np.array, (a, b, c, d))
    return (1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c + t ** 3 * d


def length(p): return np.linalg.norm(np.diff(p, axis=0), axis=1).sum()


def resample(p, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.linspace(0, s[-1], n + 1)
    return np.c_[np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])]


def line(*p): return np.array(p, float)


def side(q): return np.r_[bez((q, ARM_Y), (q - 1.2, -26), (q - 1.2, -34), (q + .4, -46)), line((q + FLARE, LENGTH))]       # slightly waisted, flared skirt


SP = (SHOULDER, -DROP)
EDGE = {"back": {"neck": bez((0, NAPE), (3.5, NAPE), (6, -1.4), (NECK, 0)), "shoulder": line((NECK, 0), SP),
                 "arm": bez(SP, (SHOULDER - .9, -9), (SHOULDER - .4, ARM_Y + .5), (QB, ARM_Y)), "side": side(QB),
                 "hem": line((QB + FLARE, LENGTH), (0, LENGTH)), "vent": line((0, LENGTH), (0, VENT)), "centre": line((0, VENT), (0, NAPE))},
        "front": {"shoulder": line((NECK, 0), SP), "arm": bez(SP, (SHOULDER - 2.6, -9), (SHOULDER - 2.2, ARM_Y + .2), (QF, ARM_Y)), "side": side(QF),
                  "hem": line((QF + FLARE, LENGTH), (-EXT, LENGTH)), "edge": line((-EXT, LENGTH), (-EXT, BREAK)), "roll": bez((-EXT, BREAK), (1.2, -20), (5.2, -9), (NECK, 0))}}


def cap(h, n=121):
    u = np.linspace(-1, 1, n); return np.c_[u * SL_W / 2, -h * (1 - np.cos(math.pi * u)) / 2]


HOLE = length(EDGE["back"]["arm"]), length(EDGE["front"]["arm"])
_lo, _hi = 2., 20.
for _ in range(50):                                             # cap height that gives 3 % ease over the armhole
    _m = (_lo + _hi) / 2; _lo, _hi = (_m, _hi) if length(cap(_m)) < 1.03 * sum(HOLE) else (_lo, _m)
CAP = _lo
_c = cap(CAP); _s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_c, axis=0), axis=1))]; _k = int(np.argmin(abs(_s - _s[-1] * HOLE[0] / sum(HOLE))))
EDGE["sleeve"] = {"cap_back": _c[:_k + 1], "cap_front": _c[_k:], "under_f": line((SL_W / 2, -CAP), (SL_HEM / 2, -SL_LEN)),
                  "hem": line((SL_HEM / 2, -SL_LEN), (-SL_HEM / 2, -SL_LEN)), "under_b": line((-SL_HEM / 2, -SL_LEN), (-SL_W / 2, -CAP))}
# (panel, edge), (panel, edge), run in opposite directions?
SEAMS = [(("back", "shoulder"), ("front", "shoulder"), 0), (("back", "side"), ("front", "side"), 0), (("sleeve", "cap_back"), ("back", "arm"), 1),
         (("sleeve", "cap_front"), ("front", "arm"), 0), (("sleeve", "under_f"), ("sleeve", "under_b"), 1)]


ORDER = {"back": ("neck", "shoulder", "arm", "side", "hem", "vent", "centre"), "front": ("shoulder", "arm", "side", "hem", "edge", "roll"), "sleeve": ("cap_back", "cap_front", "under_f", "hem", "under_b")}
CENTRE = [("back", "centre")]                                   # edges sewn to their mirror image


def mesh(EDGE=EDGE, SEAMS=SEAMS, ORDER=ORDER):
    """{panel: (points, triangles, {edge: vertex indices})} for the left half."""
    count = {}
    for p, es in EDGE.items():
        for e, c in es.items(): count[p, e] = max(2, round(length(c) / STEP))
    for a, b, _ in SEAMS: count[a] = count[b] = max(count[a], count[b])
    out = {}
    for p, es in EDGE.items():
        rim, ids = [], {}
        for e in ORDER[p]:
            q = resample(es[e], count[p, e]); ids[e] = list(range(len(rim), len(rim) + len(q))); rim += list(q[:-1])
        n = len(rim); ids = {e: [i % n for i in v] for e, v in ids.items()}; rim = np.array(rim); path = Path(rim)
        lo, hi = rim.min(0), rim.max(0); pts = []
        for j, y in enumerate(np.arange(lo[1], hi[1], STEP * .866)):
            for x in np.arange(lo[0] + (j % 2) * STEP / 2, hi[0], STEP): pts.append((x, y))
        pts = np.array(pts); d = np.min(np.linalg.norm(pts[:, None] - rim[None], axis=2), axis=1); pts = pts[path.contains_points(pts) & (d > STEP * .62)]
        P = np.r_[rim, pts]; T = Delaunay(P).simplices; c = P[T].mean(1); T = T[path.contains_points(c)]
        a = P[T]; e, f = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; ar = e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]; T = T[abs(ar) > 1e-3]; ar = ar[abs(ar) > 1e-3]; T[ar < 0] = T[ar < 0][:, ::-1]
        out[p] = (P, T, ids)
    return out


if __name__ == "__main__":
    print(f"armhole {sum(HOLE):.1f} cm, sleeve cap {length(_c):.1f} cm, cap height {CAP:.1f} cm; finished chest {2 * (QB + QF):.0f}, hem {2 * (QB + QF + 11):.0f} cm")
    for a, b, _ in SEAMS: print(f"{'/'.join(a):18} {length(EDGE[a[0]][a[1]]):6.1f}  {'/'.join(b):16} {length(EDGE[b[0]][b[1]]):6.1f}")
    for k, (P, T, i) in mesh().items(): print(k, len(P), "points", len(T), "triangles")
