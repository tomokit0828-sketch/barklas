"""Search for the folded pose and the way to it.   python stow.py scene.blend      prints poses for arms.py
Links are thick lines; everything the wearer has on is a cloud of points."""
import os, sys
import bpy, numpy as np
from scipy.spatial import cKDTree
from scipy.optimize import differential_evolution as DE
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import arms as A
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); P = []
for o in bpy.data.objects:
    if o.type == "MESH" and o.parent_bone[:4] != "arm_" and "Hose" not in o.name: v = np.array([(o.matrix_world @ q.co)[:] for q in o.data.vertices]); P.append(v[(v[:, 2] > .5) & (v[:, 0] > -.05)])
P = np.concatenate(P); P = P[np.unique((P / .004).round().astype(int), axis=0, return_index=True)[1]]; near = P[np.linalg.norm(P - A.BASE, axis=1) > .10]; T, TN = cKDTree(P), cKDTree(near)


def gaps(p):
    m = A.solve(p); e, k = m["fore"][:3, 3], m["hand"][:3, 3]; a = k + m["hand"][:3, 2] * A.TOOL; seg = lambda a, b, t: a + (b - a) * np.array(t)[:, None]; g = []
    u = seg(A.BASE, e, np.linspace(.22, 1, 12)); g.append((TN.query(u)[0] - .036).min()); f = seg(e, k, np.linspace(0, 1, 12)); g.append((T.query(f)[0] - .032).min())
    h = np.concatenate([seg(k, a, np.linspace(0, 1.12, 6)), a + m["hand"][:3, 1] * np.array((-.045, .045))[:, None]]); g.append((T.query(h)[0] - .030).min()); g.append((T.query(e[None])[0] - .038).min())
    w = seg(A.BASE, e, np.linspace(0, .85, 30)); g.append((np.linalg.norm(k - A.BASE) - 2 * A.L1 * np.sin(np.radians(22))) * .5 + .018)          # the real links (check.py) clear each other down to 40 degrees at the elbow: keep 44
    w = w[:22]; g.append(np.linalg.norm(w[:, None] - h[None], axis=2).min() - .062); return np.array(g), e, a, m


def pose(x): return dict(wrist=tuple(x[:3]), aim=(np.cos(x[3]), np.sin(x[3]), 0), up=(0, 0, 1), elbow=tuple(x[4:7]))


def cost(x):
    p = pose(x); d = np.linalg.norm(x[:3] - A.BASE)
    if not .16 < d < .66: return 50
    g, e, a, m = gaps(p); pts = np.array([e, x[:3], a, a + (0, 0, 0)]); out = pts[:, 0].max() * 3 + pts[:, 1].max() * 2.5 + max(0, e[1] - .15) * 6 + max(0, pts[:, 2].max() - 1.34) * 6 + max(0, .080 - pts[:, 0].min()) * 60 + max(0, 1.18 - e[2]) * 4 + max(0, .16 - a[1]) * 30          # elbows up behind the shoulder blades, close to the back
    bend = abs(np.arctan2(*(np.cross(m["roll"][:3, 2], m["hand"][:3, 2]) @ np.array(m["hand"][:3, 0]), m["roll"][:3, 2] @ m["hand"][:3, 2]))); return 60 * np.maximum(0, .018 - g).sum() + out + max(0, bend - 1.9) * 2


r = DE(cost, [(.10, .34), (.20, .42), (.85, 1.3), (-1.8, 3.2), (-1, 1), (-1, 1), (-1, 1)], seed=1, maxiter=70, popsize=12, tol=1e-6); p = pose(r.x); g, e, a, _ = gaps(p); print("STOW", r.fun.round(3), r.x.round(3).tolist(), "gaps cm", (g * 100).round(1), "elbow", e.round(3), "tool", a.round(3))
g, *_ = gaps(A.REST); print("REST gaps", (g * 100).round(1))
end = r.x; start = np.r_[A.REST["wrist"], np.arctan2(A.REST["aim"][1], A.REST["aim"][0]), A.unit(A.REST["elbow"])]
end[3] = start[3] + (end[3] - start[3] + np.pi) % (2 * np.pi) - np.pi          # the hand turns the short way round
from scipy.interpolate import PchipInterpolator
def way(y, n=26): k = np.stack([start, *y.reshape(-1, 7), end]); return PchipInterpolator((0, .36, .70, 1.), k)(np.linspace(0, 1, n))
def pathcost(y):
    w = way(y, 22); c = 0; tips = []
    for x in w:
        if not .16 < np.linalg.norm(x[:3] - A.BASE) < .68: return 90
        g, e, a, _ = gaps(pose(x)); c += 60 * np.maximum(0, .015 - g).sum() + 60 * max(0, .07 - min(e[0], x[0], a[0])); tips.append((e, x[:3], a))
    t = np.array(tips); return c + np.linalg.norm(np.diff(t, axis=0), axis=2).sum(0) @ (1, .5, 1) + 40 * (np.linalg.norm(np.diff(t, 2, axis=0), axis=2) ** 2).sum()
b = [(.10, .5), (-.12, .45), (.9, 1.35), (min(start[3], end[3]) - .5, max(start[3], end[3]) + .5), (-1, 1.2), (-1, 1.2), (-1, 1.2)]
mid = [start * (1 - t) + end * t for t in (.36, .7)]; q = DE(pathcost, b * 2, seed=2, maxiter=45, popsize=6, tol=1e-6, x0=np.clip(np.concatenate(mid), [i[0] for i in b * 2], [i[1] for i in b * 2])); w = q.x.reshape(-1, 7); print("PATH", q.fun.round(3)); print("PASS", w[0].round(3).tolist()); print("TURN", w[1].round(3).tolist()); print("smallest gaps cm", (np.min([gaps(pose(x))[0] for x in way(q.x, 60)], 0) * 100).round(1))
