"""The four hoses and the ribbed one over the crown, traced in the four pictures (centre lines in pixels, from the front socket to the back one) and put into space:
the smooth curve that comes closest to all the traces at once and leaves and enters the sockets along their axes.
Each trace covers only what is seen; hidden stretches follow from the other pictures and from the smoothness.   s = 1 wearer's left, -1 right; K ribbed."""
import numpy as np
import photo as P
TRACE = {
 ("M", -1): {"F": [(507, 150), (485, 110), (450, 75), (410, 54), (360, 45), (310, 42), (260, 50), (230, 67), (207, 97), (205, 130), (217, 165), (237, 195)],
             "R": [(740, 180), (732, 165), (705, 112), (660, 75), (610, 54), (560, 41), (510, 36), (460, 39), (400, 50), (350, 72), (320, 110), (310, 150), (312, 185)],
             "B": [(515, 145), (530, 117), (565, 90), (610, 70), (665, 61), (710, 66), (740, 85), (755, 115), (745, 155), (722, 195)],
             "L": [(279, 185), (280, 150), (274, 100), (277, 64), (295, 75), (320, 110)]},
 ("M", 1): {"F": [(512, 145), (520, 125), (540, 95), (580, 65), (625, 49), (665, 46), (710, 52), (742, 72), (755, 100), (755, 145), (745, 180), (730, 200)],
            "L": [(303, 152), (320, 117), (350, 87), (400, 57), (450, 44), (510, 39), (575, 45), (635, 62), (680, 90), (705, 125), (705, 165), (697, 190)],
            "B": [(440, 145), (425, 115), (390, 90), (350, 72), (300, 63), (260, 65), (225, 85), (210, 115), (215, 155), (235, 195)],
            "R": [(712, 140), (712, 100), (695, 70), (665, 55), (635, 57), (595, 80), (565, 115)]},
 ("R", 1): {"L": [(540, 192), (550, 160), (580, 120), (625, 82), (670, 62), (715, 57), (745, 65), (765, 90), (767, 115), (755, 155), (735, 195), (717, 227)],
            "F": [(712, 197), (730, 160), (755, 120), (772, 92), (770, 82), (758, 85), (735, 92), (685, 110), (635, 135), (590, 162)],
            "B": [(220, 200), (195, 160), (180, 122), (178, 98), (200, 89), (240, 95), (290, 110), (340, 132), (380, 160), (415, 195), (435, 230), (440, 250)],
            "R": [(682, 170), (675, 132), (650, 107), (610, 95), (560, 92), (510, 97), (460, 107), (410, 125), (380, 145)]},
 ("R", -1): {"R": [(537, 192), (530, 155), (505, 115), (460, 85), (410, 67), (360, 61), (310, 60), (265, 72), (242, 100), (240, 130), (252, 170), (267, 200)],
             "F": [(312, 195), (295, 165), (260, 122), (225, 87), (192, 71), (220, 85), (260, 110), (300, 137), (350, 165)],
             "B": [(670, 195), (700, 160), (740, 125), (770, 92), (770, 75), (750, 72), (700, 90), (640, 120), (590, 155), (550, 192), (527, 225), (522, 250)],
             "L": [(255, 180), (250, 135), (257, 105), (285, 90), (325, 86), (375, 90), (415, 102), (485, 125), (525, 150)]},
 ("K", 0): {"L": [(450, 95), (455, 65), (475, 35), (510, 16), (550, 20), (580, 45), (600, 85), (612, 125), (617, 160)],
            "R": [(528, 92), (518, 60), (490, 25), (450, 15), (410, 30), (385, 60), (367, 100), (357, 150)],
            "F": [(470, 90), (468, 50), (466, 20)], "B": [(476, 15), (477, 60), (477, 110), (477, 165)]}}

WIDE = {("M", 1): dict(F=(745, 75), B=(222, 88)), ("M", -1): dict(F=(215, 85), B=(742, 88)), ("R", 1): dict(F=(772, 90), B=(178, 98)), ("R", -1): dict(F=(192, 71), B=(770, 80)), ("K", 0): dict(L=(530, 15), R=(440, 17))}          # widest place of each hose


def dense(q, step=6.):
    q = np.asarray(q, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = np.linspace(0, s[-1], int(s[-1] / step) + 2); return np.stack([np.interp(t, s, q[:, i]) for i in (0, 1)], 1)


def pixels(v, X):
    o, r, u, fw, cx, cy, f = P.AX[v]; d = np.asarray(X) - o; w = d @ fw; return np.stack([478 + cx + f * (d @ r) / w, 544 + cy - f * (d @ u) / w], 1)


def ordered(D):
    """Partner on the curve for every place of the trace, never running backwards, so the near and the far side of a loop are not mixed up."""
    C = D.copy(); back = np.zeros(D.shape, int)
    for i in range(1, len(D)): best = np.minimum.accumulate(C[i - 1]); back[i] = np.maximum.accumulate(np.where(C[i - 1] == best, np.arange(D.shape[1]), 0)); C[i] += best
    k = [int(C[-1].argmin())]
    for i in range(len(D) - 1, 0, -1): k.append(int(back[i][k[-1]]))
    return np.array(k[::-1])


def basis(n, m):
    """Even cubic curve over m guide points: weights at n places."""
    k = np.r_[[0.] * 3, np.linspace(0, 1, m - 2), [1.] * 3]; u = np.linspace(0, 1, n); u[-1] -= 1e-9; N = [((u >= k[i]) & (u < k[i + 1])).astype(float) for i in range(len(k) - 1)]
    for p in (1, 2, 3): N = [(0 if k[i + p] == k[i] else (u - k[i]) / (k[i + p] - k[i]) * N[i]) + (0 if k[i + p + 1] == k[i + 1] else (k[i + p + 1] - u) / (k[i + p + 1] - k[i + 1]) * N[i + 1]) for i in range(len(N) - 1)]
    return np.stack(N, 1)


def fit(key, start, sdir, end, edir, m=9, n=140, stiff=150., rounds=25):
    """start, end: mouths of the sockets; sdir, edir: out of them (None: free).  A hose has few guide points and resists changes of its bend, so it cannot kink."""
    from scipy.optimize import least_squares
    T = {v: dense(q) for v, q in TRACE[key].items()}; start, end, c = np.array(start, float), np.array(end, float), np.array(P.tri(**WIDE[key])); N = basis(n, m); g = np.linspace(0, 1, m)[1:-1, None]; G = (1 - g) ** 2 * start + 2 * g * (1 - g) * (2 * c - (start + end) / 2) + g ** 2 * end
    nv = 2 * len(T); full = lambda q: np.r_[start[None], q[nv:].reshape(-1, 3), end[None]]; off = lambda q: dict(zip(T, q[:nv].reshape(-1, 2) * 1000))          # the pictures do not agree with each other: each may sit a little off, the shape counts
    def pair(q):
        X = N @ full(q); K = {}; O = off(q)
        for v, t in T.items(): p = pixels(v, X) + O[v]; k = ordered(((t[:, None] - p[None]) ** 2).sum(2)); a = p[np.minimum(k + 1, n - 1)] - p[np.maximum(k - 1, 0)]; a /= np.linalg.norm(a, axis=1)[:, None] + 1e-9; K[v] = k, a
        return K
    def cost(q, K):
        C = full(q); O = off(q); r = [q[:nv] * 1000 * .5]
        for v, t in T.items(): k, a = K[v]; d = pixels(v, N[k] @ C) + O[v] - t; along = (d * a).sum(1); r += [(d - a * along[:, None] * .7).ravel() / np.sqrt(len(t)) * (.12 if key[0] + v == "RF" else 1)]          # the front picture has the red ones higher than the other three do
        r.append(np.diff(C, 3, axis=0).ravel() * stiff); r.append((np.linalg.norm(np.diff(C, axis=0), axis=1) - np.linalg.norm(np.diff(C, axis=0), axis=1).mean()) * 100)
        for d, e in ((sdir, C[1] - C[0]), (edir, C[-2] - C[-1])):
            if d is not None: r.append((e / np.linalg.norm(e) - np.array(d)) * 80)
        return np.concatenate([np.ravel(q) for q in r])
    q = np.r_[np.zeros(nv), G.ravel()]
    for _ in range(rounds): q = least_squares(cost, q, x_scale=.01, max_nfev=5, args=(pair(q),)).x
    X = N @ full(q); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; u = np.linspace(0, s[-1], n); X = np.stack([np.interp(u, s, X[:, a]) for a in range(3)], 1)
    K = pair(q); e = {v: np.linalg.norm(pixels(v, (N @ full(q))[K[v][0]]) - t, axis=1) for v, t in T.items()}; return X, {v: (round(float(q.mean()), 1), round(float(q.max()), 1)) for v, q in e.items()}


def apart(X, Y, gap):
    """Hose X moved off hose Y wherever they come closer than gap; the push fades out softly along the hose, both ends stay."""
    X, n = X.copy(), len(X); g = np.arange(n); w = np.sin(np.linspace(0, np.pi, n)) ** .25
    for _ in range(400):
        d = X[:, None] - Y[None]; l = np.linalg.norm(d, axis=2); i, j = np.unravel_index(l[1:-1].argmin(), l[1:-1].shape); i += 1
        if l[i, j] >= gap: break
        X += (d[i, j] / l[i, j] * (gap - l[i, j] + 1e-4))[None] * (np.exp(-((g - i) / 14.) ** 2) * w)[:, None]
    return X


# the two red hoses: the same place, point by point, in the side picture and in the back picture (seen from the front socket on)
PAIRS = {-1: ("R", [((530, 155), (700, 160)), ((505, 115), (745, 122)), ((460, 85), (768, 95)), ((410, 67), (770, 78)), ((330, 60), (752, 72)), ((265, 72), (705, 88)), ((242, 100), (660, 110)), ((240, 130), (620, 135)), ((252, 170), (577, 165)), ((267, 200), (548, 195))]),
         1: ("L", [((550, 160), (195, 160)), ((580, 120), (180, 122)), ((625, 82), (177, 100)), ((670, 62), (182, 92)), ((715, 57), (205, 89)), ((745, 65), (245, 96)), ((765, 90), (295, 111)), ((767, 115), (335, 130)), ((755, 155), (380, 160)), ((735, 195), (415, 195))])}


def red(s, start, sdir, end, edir, bend=.00045, n=140):
    """Red hose close to the places read off both pictures, bent as little as possible (bend: weight of the stiffness), out of one socket and into the other
    along their directions; behind the strap, where neither side picture shows it, it follows the head into its socket."""
    v, L = PAIRS[s]; start, end, sdir, edir = (np.array(q, float) for q in (start, end, sdir, edir)); sdir, edir = sdir / np.linalg.norm(sdir), edir / np.linalg.norm(edir); Q = np.array([P.tri(**{v: a, "B": b}) for a, b in L]); X = np.r_[start[None], Q, end[None]]
    for _ in range(12):
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; u = np.linspace(0, l[-1], n); X = np.stack([np.interp(u, l, X[:, a]) for a in range(3)], 1); h = u[1]; A, b = np.zeros((n, n)), np.zeros((n, 3))
        for q, w in zip(Q, [1.] * (len(Q) - 3) + [2., 5., 5.]): i = np.linalg.norm(X - q, axis=1).argmin(); A[i, i] += w; b[i] += q * w
        D = np.diff(np.eye(n), 2, axis=0) / h ** 2; A += bend ** 2 * D.T @ D * h * 10
        for i, q in ((0, start), (1, start + sdir * h), (n - 1, end), (n - 2, end + edir * h)): A[i, i] += 1e9; b[i] += 1e9 * q
        X = np.linalg.solve(A, b)
    return X, Q
