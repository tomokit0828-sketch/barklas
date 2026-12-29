"""The two cords of the gas mask: threads of fixed length that hang from their sockets and swing.
Real units, real time.  Forces: gravity, drag of the air, a light draught, and the bend the cord was moulded with (what keeps the modelled curve
still when nothing moves; it turns with the head).  The pull along the cord is solved exactly at every step, so it never gets longer.
Each cord is a chain of bones that starts at the head; clip() in rig.py asks for the shape on every key."""
import math
import numpy as np

SEG, STEP, G = 16, 20, np.array((0., 0., -9.81))          # bones per cord, steps between two frames at 30 a second
DAMP = 1.1                                                # drag of the air, 1/s: a swing is down to a third after about two seconds
DRAUGHT = .45                                             # m/s2, sideways and back: a room with the ventilation on
APART = .0030                                             # between the two centre lines (thickness 2.6 mm)


def resample(line, n=SEG):
    line = np.asarray(line, float).reshape(-1, 3)
    for _ in range(12):          # equal chords, not equal arcs
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; t = np.linspace(0, s[-1], n + 1); x = np.stack([np.interp(t, s, line[:, a]) for a in range(3)], 1)
    return x


def moulded(x):
    """Force per mass that the bend of the cord must supply at rest: whatever gravity and the best possible pull leave over."""
    from scipy.optimize import nnls
    u = np.diff(x, axis=0); u /= np.linalg.norm(u, axis=1)[:, None]; k = len(x) - 4; B = np.zeros((k * 3, len(u)))
    for i in range(k): B[3 * i:3 * i + 3, i + 1] = -u[i + 1]; B[3 * i:3 * i + 3, i + 2] = u[i + 2]
    pull, rest = nnls(B, -np.tile(G, k)); return -(np.tile(G, k) + B @ pull).reshape(k, 3)


def draught(t, phase):
    """Whole periods in 8 s, so that the clip closes."""
    w = 2 * math.pi / 8; a = .55 * math.sin(3 * w * t + phase) + .30 * math.sin(7 * w * t + 1.7 + phase) + .30 * math.sin(11 * w * t + .4 + phase); b = .6 * math.sin(2 * w * t + .9 + phase) + .3 * math.sin(9 * w * t + phase); return DRAUGHT * np.array((a, .6 * b, 0))


def swing(lines, heads, rest, loops=4):
    """lines: resampled cords in the rest pose; heads: 4x4 of the head bone for frame 1..241; rest: the same at rest.   -> shape per frame, in the room"""
    M = np.array([h @ np.linalg.inv(rest) for h in heads]); N = len(M) - 1; put = lambda m, x: x @ m[:3, :3].T + m[:3, 3]; dt = 1 / 30 / STEP
    F0 = [moulded(x) for x in lines]; L = [np.linalg.norm(np.diff(x, axis=0), axis=1) for x in lines]; X = [put(M[0], x) for x in lines]; Vl = [np.zeros_like(x) for x in lines]; out = []; q = np.linspace(0, 1, 4, endpoint=False)[None, :, None]
    for step in range(N * STEP * loops + 1):
        f = (step / STEP) % N; i = int(f); m = M[i] * (1 - f + i) + M[i + 1] * (f - i); t = f / 30; old = [x.copy() for x in X]
        for c, x in enumerate(X):
            x[2:-2] += dt * (Vl[c][2:-2] * (1 - DAMP * 2 * dt) + dt * (G + F0[c] @ m[:3, :3].T + draught(t, .5 * c))); e = put(m, lines[c]); x[:2], x[-2:] = e[:2], e[-2:]
        d = X[0][:, None] - X[1][None]
        if step % 2 == 0 and np.linalg.norm(d, axis=2).min() < 1.6 * L[0][0]:          # the cords rest against each other
            P = [(x[:-1, None] * (1 - q) + x[1:, None] * q).reshape(-1, 3) for x in X]; d = P[0][:, None] - P[1][None]; l = np.linalg.norm(d, axis=2)
            for a, b in np.argwhere(l < APART):
                h = .25 * (APART - l[a, b]) * d[a, b] / max(l[a, b], 1e-9)
                for x, k, s in ((X[0], a, 1), (X[1], b, -1)): j, w = k // 4, k % 4 / 4; x[j] += s * h * (1 - w); x[j + 1] += s * h * w
            for c, x in enumerate(X): e = put(m, lines[c]); x[:2], x[-2:] = e[:2], e[-2:]
        for c, x in enumerate(X):
            free = np.ones(len(x)); free[[0, 1, -2, -1]] = 0
            for _ in range(2):          # pull along the cord
                u = np.diff(x, axis=0); l = np.linalg.norm(u, axis=1); u /= l[:, None]; k = slice(1, -1); u_, C = u[k], (l - L[c])[k]; A = np.diag(free[1:-2] + free[2:-1] + 1e-6); s = -(u_[1:] * u_[:-1]).sum(1) * free[2:-2]; A += np.diag(s, 1) + np.diag(s, -1); p = np.linalg.solve(A, C)[:, None] * u_; x[1:-2] += p * free[1:-2, None]; x[2:-1] -= p * free[2:-1, None]
            Vl[c] = (x - old[c]) / dt
        if step >= N * STEP * (loops - 1) and step % STEP == 0: out.append([x.copy() for x in X])
    return out, M


def frames(x, side):
    """One frame per bone: y along the cord, x carried along without twist."""
    out = []; r = np.asarray(side, float)
    for a, b in zip(x[:-1], x[1:]): y = (b - a) / np.linalg.norm(b - a); r = r - (r @ y) * y; r /= np.linalg.norm(r); m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, y, np.cross(r, y), a; out.append(m)
    return out


def weights(v, x):
    """Rows of weights for the bones of one cord: each vertex between the middles of the two nearest links."""
    s = []
    for p in v:
        d = x[1:] - x[:-1]; t = np.clip(((p - x[:-1]) * d).sum(1) / (d * d).sum(1), 0, 1); k = np.linalg.norm(p - x[:-1] - t[:, None] * d, axis=1).argmin(); s.append(k + t[k])
    n = len(x) - 1; return np.stack([np.interp(s, np.arange(n) + .5, np.eye(n)[i]) for i in range(n)], 1)
