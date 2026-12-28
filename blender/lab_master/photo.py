"""The four pictures the helmet follows, as cameras.  Solved from 38 places seen in two or more of them (least squares, mostly within a few pixels), so that
a point or an outline read off a picture (956 x 1088 pixels) can be put where it is in space.
F front, L three-quarter from the wearer's left, R from the wearer's right, B back."""
import numpy as np
from mathutils import Matrix, Vector as V
#     turn, height angle, roll (degrees), distance (m), centre offset (pixels), focal length (1000 pixels)
CAM = {"F": (-2.487, -2.586, .585, 1.6982, 1.45, -.17, 3.3904), "L": (51.335, -.447, .079, 1.6366, 11.94, -6.55, 3.2054), "R": (-66.323, -.051, -.813, 1.6324, 12.70, -6.39, 3.2147), "B": (178.833, -1.073, -.272, 1.6947, -6.48, -1.83, 3.4156)}
Z0, K = 1.48, 2150.           # height of the picture centre, pixels per metre used for the flat outlines
def axes(v):
    az, el, ro, d, cx, cy, f = CAM[v]; az, el, ro = np.radians([az, el, ro]); fw = np.array([-np.sin(az) * np.cos(el), np.cos(az) * np.cos(el), -np.sin(el)]); r = np.array([np.cos(az), np.sin(az), 0]); u = np.cross(r, fw); r2 = r * np.cos(ro) + u * np.sin(ro); return -fw * d + (0, 0, Z0), r2, np.cross(r2, fw), fw, cx, cy, f * 1000
AX = {v: axes(v) for v in CAM}
def line(v, x, y): o, r, u, fw, cx, cy, f = AX[v]; w = fw + r * (x - 478 - cx) / f - u * (y - 544 - cy) / f; return V(o), V(w).normalized()
def tri(**q):
    """The place seen at these pixels."""
    A, b = np.zeros((3, 3)), np.zeros(3)
    for v, (x, y) in q.items(): o, w = line(v, x, y); M = np.eye(3) - np.outer(w, w); A += M; b += M @ np.array(o)
    return V(np.linalg.solve(A, b))
def at(v, x, y, i, val): o, w = line(v, x, y); return o + w * ((val - o[i]) / w[i])          # the pixel at a known x (i = 0), y (1) or z (2)
def pp(P_): return [((x - 478) / K, (544 - y) / K) for x, y in P_]
def px(u, w): return 478 + u * K, 544 - w * K
flipx = lambda p: V((-p.x, p.y, p.z))
def tris(L=None, R=None, F=None, B=None):
    """A part both sides have, seen on the wearer's left in L, F, B and on the wearer's right in R; the place on the wearer's left."""
    A, b = np.zeros((3, 3)), np.zeros(3)
    for v, q in (("L", L), ("R", R), ("F", F), ("B", B)):
        if q:
            o, w = line(v, *q); o, w = np.array(flipx(o) if v == "R" else o), np.array(flipx(w) if v == "R" else w); M = np.eye(3) - np.outer(w, w); A += M; b += M @ o
    return V(np.linalg.solve(A, b))
