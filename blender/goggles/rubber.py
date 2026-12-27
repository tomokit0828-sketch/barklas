"""The goggles' strap as a rubber band: it pulls itself as short as it can over the head, sticks where friction holds it, and gets narrower as it stretches.

A chain of nodes along the strap.  Worn, it is already stretched by PRE.  Each end hangs on the end of an arm; lift.place says where that is.  For every
position the chain relaxes: Hooke's tension, contact with head, hair and headgear, Coulomb friction; from one position to the next it keeps its place.
Width and thickness follow from constant volume (rubber): 1 / sqrt(stretch).      cm inside this file, body metres outside."""
import math
import numpy as np
from mathutils import Vector as V
import lift

PRE, MU, N, A0 = 1.15, .3, 65, 97.          # stretch when worn; rubber on hair and fabric; nodes; the strap covers -97..97 deg round the back of the head
STEPS = [i / 10 for i in range(11)]
FREE = 3                                     # nodes at each end that run straight on from the arm


def polar(p): return math.degrees(math.atan2(p.x * 100, p.y * 100 + 1.6)), math.hypot(p.x * 100, p.y * 100 + 1.6)


def centre(verts):
    """Middle line of the worn strap from its vertices."""
    q = np.array([(*polar(p), p.z * 100) for p in verts]); a = np.linspace(-A0, A0, N); out = []
    for x in a:
        k = q[np.abs(q[:, 0] - x) < 2.2]; r, z = [(k[:, i].min() + k[:, i].max()) / 2 for i in (1, 2)]; out.append((r * math.sin(math.radians(x)), -1.6 + r * math.cos(math.radians(x)), z))
    P = np.array(out)
    for _ in range(2): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4
    return P


def frames(P):
    """Tangent, outward and width direction of every node."""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; a = np.radians(np.linspace(-A0, A0, N)); R = np.c_[np.sin(a), np.cos(a), a * 0]; n = R - T * (R * T).sum(1)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]; return T, n, np.cross(T, n)


def surface(tree, x):
    h, n, _, d = tree.find_nearest(V(x / 100)); s = (V(x / 100) - h).dot(n); return np.array(n), (d if s >= 0 else -d) * 100


def solve(verts, tree):
    """[(u, node positions, stretch relative to worn)], node positions of the worn strap first."""
    P = centre(verts); rest = P.copy(); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); gap = np.array([min(.32, surface(tree, p)[1]) for p in P]); L0 = seg / PRE; out = []
    for u in np.linspace(0, 1, 41):
        X = lift.place(u); end = []
        for i, k, j in ((0, 2, 1), (N - 1, 1, -1)):
            for m in range(FREE): end.append((i + j * m, np.array(X[k] @ V(rest[i + j * m] / 100)) * 100))
        for it in range(260 if u else 1):
            for i, q in end: P[i] = q
            D = np.diff(P, axis=0); l = np.linalg.norm(D, axis=1); f = (D / l[:, None]) * np.maximum(0, l / L0 - 1)[:, None]; F = np.zeros_like(P); F[:-1] += f; F[1:] -= f
            if u == 0: break
            for i in range(FREE, N - FREE):
                n, d = surface(tree, P[i]); g = F[i]; w = min(gap[i], .32)
                if d < w + .03:
                    fn = min(0., g @ n); ft = g - n * (g @ n); s = np.linalg.norm(ft); t_ = .5 * (np.linalg.norm(f[i - 1]) + np.linalg.norm(f[i])); hold = MU * max(-fn, .02 * t_)
                    g = ft * max(0, 1 - hold / max(s, 1e-9)) + n * max(0., g @ n)
                P[i] = P[i] + .28 * g / max(1e-6, np.mean(1 / L0)) * 1.0
                n, d = surface(tree, P[i])
                if d < w: P[i] = P[i] + n * min(.4, w - d)
        for i, q in end: P[i] = q
        if round(u * 40) % 4 == 0: l = np.linalg.norm(np.diff(P, axis=0), axis=1); s = l / seg; out.append((round(float(u), 3), P.copy(), np.r_[s[0], (s[:-1] + s[1:]) / 2, s[-1]]))
    return out


def bend(verts, state, worn):
    """The strap's vertices (body metres) for one state."""
    (_, A, _), (_, B, s) = worn, state; fa, fb = frames(A), frames(B); out = []; grid = np.linspace(-A0, A0, N)
    for p in verts:
        t = min(N - 1.001, max(0., (polar(p)[0] + A0) / (2 * A0) * (N - 1))); i = int(t); t -= i; mix = lambda q: q[i] * (1 - t) + q[i + 1] * t
        d = np.array(p) * 100 - mix(A); k = mix(s) ** -.5; out.append(V((mix(B) + mix(fb[0]) * (d @ mix(fa[0])) + (mix(fb[1]) * (d @ mix(fa[1])) + mix(fb[2]) * (d @ mix(fa[2]))) * k) / 100))
    return out
