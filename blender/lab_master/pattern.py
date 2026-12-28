"""Pattern of the lab master's coat: the same drafting as ../lab_coat/pattern.py, cut as a tailored, closed coat.
Ease over the chest 8 cm (lab coat: 16), shaped waist, stand collar, hidden front closing down to the hip and cut away below it, hem at mid calf,
a window in the back from the shoulder blades to the waist that leaves the suit's spine free."""
import importlib.util, math, os
import numpy as np

_s = importlib.util.spec_from_file_location("coat_pattern", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lab_coat", "pattern.py")); _b = importlib.util.module_from_spec(_s); _s.loader.exec_module(_b)
bez, length, resample, line, STEP = _b.bez, _b.length, _b.resample, _b.line, _b.STEP
LENGTH, FLARE, ARM_Y, VENT = -100., 9.5, -18., -46.
NECK, SHOULDER, DROP, NAPE = 7.6, 14.4, 2., -1.6
QB, QF, EXT = 22., 21., 0.
CLOSE, THROAT = -50., -7.                                       # end of the front closing, depth of the front neck
WIN_TOP, WIN_END, WIN_W = -7.5, -39., 7.2                       # window: top, bottom, half width
SL_W, SL_LEN, SL_HEM = 31., 50., 21.
SP = (SHOULDER, -DROP)


def side(q): return np.r_[bez((q, ARM_Y), (q - 2.6, -25), (q - 3.2, -31), (q - 1.2, -42)), bez((q - 1.2, -42), (q + .8, -54), (q + FLARE * .55, -76), (q + FLARE, LENGTH))[1:]]


EDGE = {"back": {"neck": bez((0, NAPE), (3.6, NAPE), (6.4, -1.2), (NECK, 0)), "shoulder": line((NECK, 0), SP),
                 "arm": bez(SP, (SHOULDER - .9, -9), (SHOULDER - .6, ARM_Y + .5), (QB, ARM_Y)), "side": side(QB), "hem": line((QB + FLARE, LENGTH), (3., LENGTH)),
                 "vent": bez((3., LENGTH), (1.6, -78), (.2, -60), (0, VENT)), "centre": line((0, VENT), (0, WIN_END)),
                 "window": np.r_[bez((0, WIN_END), (2.6, -34), (WIN_W, -29), (WIN_W, -21)), bez((WIN_W, -21), (WIN_W, -13), (4.4, WIN_TOP), (0, WIN_TOP))[1:]], "yoke": line((0, WIN_TOP), (0, NAPE))},
        "front": {"shoulder": line((NECK, 0), SP), "arm": bez(SP, (SHOULDER - 2.4, -9), (SHOULDER - 2., ARM_Y + .2), (QF, ARM_Y)), "side": side(QF),
                  "hem": bez((QF + FLARE, LENGTH), (22, LENGTH), (15, LENGTH), (9., LENGTH + 1.)), "skirt": bez((9., LENGTH + 1.), (6.2, -84), (1.2, -66), (0, CLOSE)),
                  "placket": line((0, CLOSE), (0, THROAT)), "roll": bez((0, THROAT), (3.4, THROAT), (6.6, -4.4), (NECK, 0))}}
HOLE = length(EDGE["back"]["arm"]), length(EDGE["front"]["arm"])


def cap(h, n=121):
    u = np.linspace(-1, 1, n); return np.c_[u * SL_W / 2, -h * (1 - np.cos(math.pi * u)) / 2]


_lo, _hi = 2., 22.
for _ in range(50): _m = (_lo + _hi) / 2; _lo, _hi = (_m, _hi) if length(cap(_m)) < 1.03 * sum(HOLE) else (_lo, _m)
CAP = _lo; _c = cap(CAP); _l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_c, axis=0), axis=1))]; _k = int(np.argmin(abs(_l - _l[-1] * HOLE[0] / sum(HOLE))))
EDGE["sleeve"] = {"cap_back": _c[:_k + 1], "cap_front": _c[_k:], "under_f": line((SL_W / 2, -CAP), (SL_HEM / 2, -SL_LEN)), "hem": line((SL_HEM / 2, -SL_LEN), (-SL_HEM / 2, -SL_LEN)), "under_b": line((-SL_HEM / 2, -SL_LEN), (-SL_W / 2, -CAP))}
SEAMS = _b.SEAMS; ORDER = {k: tuple(v) for k, v in EDGE.items()}; CENTRE = [("back", "centre"), ("back", "yoke"), ("front", "placket")]


def mesh(): return _b.mesh(EDGE, SEAMS, ORDER)


if __name__ == "__main__":
    print(f"armhole {sum(HOLE):.1f} cm, sleeve cap {length(_c):.1f} cm, cap height {CAP:.1f} cm; finished chest {2 * (QB + QF):.0f}, waist {2 * (QB + QF - 4.6):.0f}, hem {2 * (QB + QF + 2 * FLARE):.0f} cm")
    for k, (P, T, i) in mesh().items(): print(k, len(P), "points", len(T), "triangles")
