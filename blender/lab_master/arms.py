"""The two helper arms: links, joints, where they stand at any moment, and what they do to the wearer's body.   python arms.py  prints the statics.
Metres, wearer faces -y, z up, left arm (+x); the right arm is its mirror image.  Chain: turret (turns about z) - upper arm (lifts, rolls) - elbow - forearm (its front half rolls) - wrist - tool."""
import math
import numpy as np

BASE = np.array((.150, .098, .990)); L1, L2, TOOL = .34, .35, .135            # shoulder joint at the hip, upper arm, forearm, wrist to tool centre
MASS = {"turret": .35, "upper": .62, "fore": .48, "tool": .22, "load": .10}  # kg per arm
UNIT, FRAME = 2.6, 1.1                                                       # kg: hip unit with the battery at the very back, frame with belt
BODY = 65.
# pose = (wrist, direction of the tool, up-vector of the tool, side the elbow swings to)
REST = dict(wrist=(.322, -.130, 1.135), aim=(-.42, -.90, .02), up=(0, 0, 1), elbow=(.75, .75, .75))
SHOW = dict(wrist=(.196, -.262, 1.165), aim=(-.80, -.60, .0), up=(0, 0, 1), elbow=(1., .45, .55))
LOOK = dict(wrist=(.226, -.236, 1.262), aim=(-.62, -.62, -.42), up=(0, 0, 1), elbow=(1., .45, .75))
# folding away goes round the wearer's own arm, the sample upright all the way (its liquid stays level); found by stow.py
PASS = dict(wrist=(0.426, 0.018, 1.256), aim=(-0.571, -0.821, 0), up=(0, 0, 1), elbow=(0.476, 0.728, 0.01))
TURN = dict(wrist=(0.366, 0.222, 1.214), aim=(-0.218, -0.976, 0), up=(0, 0, 1), elbow=(0.7, 1.144, -0.448))
STOW = dict(wrist=(0.3, 0.356, 1.177), aim=(-0.073, -0.997, 0), up=(0, 0, 1), elbow=(0.408, 0.702, -0.627))
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
ease = lambda t: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(min(1., max(0., t)))


def mix(a, b, t): return {k: np.array(a[k], float) * (1 - t) + np.array(b[k], float) * t for k in a}


def solve(p, side=1):
    """{link: 4x4}: z along the link, x along the elbow's hinge.  side -1 mirrors."""
    K = np.array(p["wrist"], float); d = K - BASE; D = np.linalg.norm(d); D_ = min(D, L1 + L2 - .004); d = d / D; K = BASE + d * D_
    a = (L1 ** 2 - L2 ** 2 + D_ ** 2) / 2 / D_; h = math.sqrt(max(0, L1 ** 2 - a * a)); s = np.array(p["elbow"], float); s = unit(s - (s @ d) * d); E = BASE + d * a + s * h; hinge = unit(np.cross(d, s))
    def frame(o, z, x):
        z = unit(z); x = unit(x - (x @ z) * z); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, o; return m
    aim = unit(p["aim"]); up = np.array(p["up"], float); flat = E - BASE; tx = np.cross((0, 0, 1.), flat)
    out = {"turret": frame(BASE, (0, 0, 1), tx), "upper": frame(BASE, E - BASE, hinge), "fore": frame(E, K - E, hinge), "roll": frame(E, K - E, np.cross(K - E, aim) if np.linalg.norm(np.cross(unit(K - E), aim)) > .05 else hinge), "hand": frame(K, aim, np.cross(up, aim))}
    if side < 0:
        F = np.diag((-1., 1, 1, 1)); out = {k: F @ m @ np.diag((-1., 1, 1, 1)) for k, m in out.items()}
    return out


# ---- parts that span a joint: balancing spring at the shoulder, cylinder at the elbow, two hoses
SPR_A, SPR_B, ACT_B, HEEL = .032, .100, .118, .034                          # spring: above the joint / along the upper arm; cylinder: on the upper arm before the elbow / heel of the forearm behind it
HOSE = {"E": .215, "W": .280}; SEG = 12
_sign = {}


def sides(side):
    """Signs that hold in every pose: which way (link's x) is away from the wearer, which way (link's y) is the outside of the bend."""
    if side not in _sign:
        m = solve(REST, side); u, f = m["upper"], m["fore"]; bend = f[:3, 2] - u[:3, 2]; _sign[side] = (1. if u[0, 0] * side > 0 else -1., -1. if u[:3, 1] @ bend > 0 else 1., -1. if f[:3, 1] @ (u[:3, 2] - f[:3, 2]) * -1 > 0 else 1.)
    return _sign[side]


def at(m, *p): return m[:3, :3] @ np.array(p, float) + m[:3, 3]


def hang(a, ta, b, tb, length, start=None, n=SEG, it=260):
    """Hose of fixed length between two sockets, at rest under gravity."""
    s = length / n; x = start.copy() if start is not None else np.array([a + (b - a) * i / n + np.array((0, 0, -.35 * length * math.sin(math.pi * i / n))) for i in range(n + 1)]); it = it if start is not None else 2500
    for _ in range(it):
        x[2:-2, 2] -= .00012; x[0], x[1], x[-1], x[-2] = a, a + ta * s, b, b + tb * s
        for k in (0, 1, 0, 1):               # length, two halves of the links at a time
            d = x[k + 1::2] - x[k:-1:2]; l = np.linalg.norm(d, axis=1)[:, None]; c = .5 * (l - s) / l * d; x[k:-1:2] += c; x[k + 1::2] -= c; x[0], x[1], x[-1], x[-2] = a, a + ta * s, b, b + tb * s
        d = x[2:] - x[:-2]; l = np.linalg.norm(d, axis=1)[:, None]; c = .30 * np.minimum(0, l - 1.965 * s) / l * d; x[:-2] += c; x[2:] -= c; x[1:-1] -= .5 * (np.where(l < 1.965 * s, 1, 0) * .45) * (x[1:-1] - (x[2:] + x[:-2]) / 2)
    x[0], x[1], x[-1], x[-2] = a, a + ta * s, b, b + tb * s; return x


def look_at(o, p, x):
    z = unit(p - o); x = unit(x - (x @ z) * z); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = x, np.cross(z, x), z, o; return m


def spans(m, side, hoses=None):
    """Frames of the spanning parts for the links m; hoses = last curves (warm start).  Returns frames, curves, stretch of the spring."""
    lat, su, sf = sides(side); u, f, t, h = m["upper"], m["fore"], m["turret"], m["hand"]; hx = u[:3, 0]; top = t[:3, 3] + np.array((0, 0, SPR_A)); p = at(u, 0, 0, SPR_B); q = at(u, 0, su * .004, L1 - ACT_B); e = at(f, 0, 0, -HEEL)
    out = {"sprA": look_at(p, top, hx), "sprB": look_at(top, p, hx), "actA": look_at(q, e, hx), "actB": look_at(e, q, hx)}; d = lambda M, *v: M[:3, :3] @ unit(v); c = {}
    ends = {"E": (at(u, lat * .0300, -su * .004, .232), d(u, lat, -su * .5, .35), at(f, lat * .0275, -sf * .004, .092), d(f, lat, -sf * .5, -.1)), "W": (at(f, 0, -sf * .0225, .170), d(f, 0, -sf, 0), at(h, 0, -.0215, .037), d(h, 0, -1, -.35))}
    for k, (a, ta, b, tb) in ends.items():
        x = c[k] = hang(a, ta, b, tb, HOSE[k], None if hoses is None else hoses[k]); r = hx
        for i in range(SEG): w = look_at(x[i], x[i + 1], r); r = w[:3, 0]; out[f"hose{k}{i}"] = w
    return out, c, np.linalg.norm(top - p), np.linalg.norm(e - q)


def moment(f, fps=30):
    """Poses of the left and right arm at frame f (1..241, repeats after 8 s): rest - the left shows the sample, the right looks at it - rest."""
    t = (f - 1) / fps; k = 2 * math.pi / 8; q = []
    for s in (1, -1):
        d = 0 if s > 0 else .25; u = ease((t - 1.2 - d) / 1.9) * (1 - ease((t - 5.4 - d) / 1.9)); p = mix(REST, SHOW if s > 0 else LOOK, u); br = .004 * math.sin(k * 2 * t); p["wrist"] = p["wrist"] + np.array((0, 0, br)); q.append(p)
        if s < 0: p["wrist"] = p["wrist"] + u * np.array((0, .010 * math.sin(k * 3 * (t - 3.2)), .016 * math.sin(k * 3 * (t - 3.2)))) * (1 if 3.2 < t < 5.87 else 0)      # scans along the sample
    return q


def path(u, keys=(REST, PASS, TURN, STOW), at=(0., .36, .70, 1.)):
    """Smooth way through several poses, u = 0..1."""
    from scipy.interpolate import PchipInterpolator as P
    return {k: P(at, np.array([q[k] for q in keys], float))(min(1, max(0, u))) for k in keys[0]}


def folded(f):
    t = (f - 1) / 30; u = ease((t - .3) / 3.2) * (1 - ease((t - 4.6) / 3.2)); return [path(u)] * 2


def centre(p):
    """Mass and centre of gravity of one arm in pose p."""
    m = solve(p); e, k = m["fore"][:3, 3], m["hand"][:3, 3]; z = m["hand"][:3, 2]; q = [(MASS["turret"], BASE), (MASS["upper"], BASE * .6 + e * .4), (MASS["fore"], e * .58 + k * .42), (MASS["tool"], k + z * .06), (MASS["load"], k + z * TOOL)]
    M = sum(a for a, _ in q); return M, sum(a * b for a, b in q) / M


def spring(p=REST):
    """Balancing springs (zero free length, attachment points a above the joint and b along the link): k a b = m g l."""
    m = solve(p); e = m["fore"][:3, 3]; g = 9.81; far = MASS["fore"] + MASS["tool"] + MASS["load"]
    up = g * (MASS["upper"] * L1 * .4 + far * L1); fo = g * (MASS["fore"] * L2 * .42 + (MASS["tool"] + MASS["load"]) * (L2 + .09)); return {"shoulder": (up, up / (.032 * .10)), "elbow": (fo, fo / (.028 * .09))}


if __name__ == "__main__":
    for n, p in (("rest", REST), ("show", SHOW), ("look", LOOK), ("stow", STOW)): _, c, a, b = spans(solve(p), 1); print(f"{n:5} spring {a * 100:.1f} cm, cylinder {b * 100:.1f} cm, hoses hang to", {k: round(float(v[:, 2].min()), 3) for k, v in c.items()}, "length error mm", {k: round(float(abs(np.linalg.norm(np.diff(v, axis=0), axis=1) - HOSE[k] / SEG).max() * 1000), 2) for k, v in c.items()})
    for n, p in (("rest", REST), ("show", SHOW), ("look", LOOK), ("stow", STOW)):
        M, c = centre(p); y0 = -.03          # ankles' vertical
        total = 2 * M + UNIT + FRAME; cy = (2 * M * c[1] + UNIT * .085 + FRAME * .03) / total; print(f"{n:5} arm {M:.2f} kg, centre {-(c[1] - .02) * 100:+5.1f} cm in front of the back; whole system {total:.1f} kg ({total / BODY:.0%} of 65 kg), centre {(cy + .03) * 100:+.1f} cm behind the ankles, shifts the body's balance by {total * (cy + .03) / (BODY + total) * 100:+.2f} cm")
    for j, (t, k) in spring().items(): print(f"{j}: largest gravity torque {t:.2f} N m, balancing spring {k:.0f} N/m; motor holds {t * .06:.2f} N m if the spring takes 94 %")
    for name, F in (("work", moment), ("stow", folded)):
        for s in (0, 1):
            q = [solve(F(f)[s])["hand"] for f in range(1, 242)]; tip = np.array([m[:3, 3] + m[:3, 2] * TOOL for m in q]); v = np.linalg.norm(np.diff(tip, axis=0), axis=1) * 30; print(name, "left" if s == 0 else "right", f"tool speed at most {v.max() * 100:.0f} cm/s, tool to the eyes at least {np.linalg.norm(tip - (-.035 if s else .035, -.107, 1.476), axis=1).min() * 100:.0f} cm")
