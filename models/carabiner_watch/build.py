"""Builds the carabiner watch in Blender (bpy). Usage: python build.py OUT_DIR FONT_DIR [internals]
With "internals" the case is hollow, imagined electronics are added and only carabiner_watch_internals.blend is written.
2D outlines are traced in the pixel space of the front photo (500x372); 1 px = 0.2 mm (estimated).
FONT_DIR holds M.ttf (Michroma Regular) and A.ttf (Arimo Bold), both converted from the @fontsource npm packages.
Needs: bpy 5.x, numpy, shapely, fonttools."""
import sys, os, math, numpy as np, bpy, bmesh, shapely
from mathutils import Vector, geometry
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
OUT, FONTS = sys.argv[1], sys.argv[2]; INT = 'internals' in sys.argv[3:]
S = 0.2; OX, OY = 250, 185

# ---------- 2D helpers ----------
def spline(pts, closed=False, n=14):
    P = np.array(pts, float)
    if len(P) == 2: return [tuple(p) for p in P]
    Q = np.vstack([P[-1], P, P[0], P[1]]) if closed else np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]])
    out = []
    for i in range(len(Q)-3):
        p0, p1, p2, p3 = Q[i:i+4]
        t = [0]
        for a, b in ((p0, p1), (p1, p2), (p2, p3)): t.append(t[-1]+max(np.linalg.norm(b-a), 1e-6)**.5)
        for u in np.linspace(t[1], t[2], n, endpoint=False):
            L = lambda a, b, ta, tb: a*(tb-u)/(tb-ta)+b*(u-ta)/(tb-ta)
            a1, a2, a3 = L(p0, p1, t[0], t[1]), L(p1, p2, t[1], t[2]), L(p2, p3, t[2], t[3])
            out.append(tuple(L(L(a1, a2, t[0], t[2]), L(a2, a3, t[1], t[3]), t[1], t[2])))
    if not closed: out.append(tuple(P[-1]))
    return out
def blob(pts): return Polygon(spline(pts, True)).buffer(0)
def ell(cx, cy, a, b, n=160): return Polygon([(cx+a*math.cos(t), cy+b*math.sin(t)) for t in np.linspace(0, 2*math.pi, n, endpoint=False)])
def polys(g):
    if g.is_empty: return []
    return [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > .02]
def stroke(pts, w, cap=2): return LineString(pts).buffer(w/2, cap_style=cap, join_style=2)
def sstep(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)

class Font:
    def __init__(s, path):
        s.f = TTFont(path); s.gs = s.f.getGlyphSet(); s.cm = s.f.getBestCmap(); s.em = s.f['head'].unitsPerEm
        s.cap = getattr(s.f['OS/2'], 'sCapHeight', 0) or s.em*.72
    def glyph(s, ch):
        g = s.gs[s.cm[ord(ch)]]; pen = DecomposingRecordingPen(s.gs); g.draw(pen)
        cs, c = [], []
        for op, a in pen.value:
            if op == 'moveTo': c = [a[0]]
            elif op == 'lineTo': c.append(a[0])
            elif op == 'qCurveTo':
                a = list(a); p = c[-1]
                for i in range(len(a)-1):
                    q = a[i]; e = a[-1] if i == len(a)-2 else ((a[i][0]+a[i+1][0])/2, (a[i][1]+a[i+1][1])/2)
                    for t in (.25, .5, .75, 1): c.append(tuple((1-t)**2*p[k]+2*t*(1-t)*q[k]+t*t*e[k] for k in (0, 1)))
                    p = e
            elif op == 'curveTo':
                p = c[-1]; q, r, e = a
                for t in (.25, .5, .75, 1): c.append(tuple((1-t)**3*p[k]+3*t*(1-t)**2*q[k]+3*t*t*(1-t)*r[k]+t**3*e[k] for k in (0, 1)))
            elif op == 'closePath' and len(c) > 2: cs.append(c)
        g2 = Polygon()
        for c in cs: g2 = g2.symmetric_difference(Polygon(c).buffer(0))
        return g2, g.width
    def line(s, txt, h, bold=0, sx=1, track=0, sub=False):
        """list of (glyph centred on x=0, x centre); y down, baseline at 0"""
        k = h/s.cap; x = 0; out = []
        for ch in txt:
            g, w = s.glyph(ch); w = w*k*sx
            g = affinity.scale(g, k*sx, -k, origin=(0, 0))
            if bold: g = g.buffer(bold)
            if ch == '2' and sub: g = affinity.translate(affinity.scale(g, .72, .72, origin=(0, 0)), 0, h*.42); w *= .76
            out.append((affinity.translate(g, -w/2, 0), x+w/2)); x += w+track
        return [(g, c-(x-track)/2) for g, c in out]
    def flat(s, txt, cx, cy, h, rot=0, **k):
        g = unary_union([affinity.translate(g, c, h/2) for g, c in s.line(txt, h, **k)])
        return affinity.translate(affinity.rotate(g, rot, origin=(0, 0)), cx, cy)
    def arc(s, txt, cx, cy, a, b, h, top=True, mid=0, **k):
        """text on an ellipse; `top` reads clockwise over the top, otherwise along the bottom"""
        T = np.linspace(-1.5, 1.5, 1201)+mid; sg = -1 if top else 1
        X, Y = a*np.sin(T), sg*b*np.cos(T); L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]); L -= L[600]
        out = []
        for g, c in s.line(txt, h, **k):
            t = np.interp(c, L, T); r = math.degrees(math.atan2(-sg*b*math.sin(t), a*math.cos(t)))
            out.append(affinity.translate(affinity.rotate(g, r, origin=(0, 0)), cx+a*math.sin(t), cy+sg*b*math.cos(t)))
        return unary_union(out)
FM, FA = Font(FONTS+'/M.ttf'), Font(FONTS+'/A.ttf')

# ---------- traced outlines ----------
up_l, up_r, fin_r, fin_l = (51, 190.5), (131, 119.5), (456, 203), (184, 345)
sil = (spline([up_l, (90, 154), up_r])[:-1] +
  spline([up_r, (155, 102), (181, 84.5), (224, 59.5), (266, 39), (304, 22), (324, 16.3), (347, 15), (366, 19.5), (396, 37), (426, 61),
          (452, 91), (470, 116), (479, 135), (481.5, 153), (478, 172), (470, 187), fin_r])[:-1] +
  spline([fin_r, (420, 226.5), (372, 254), (338, 274), (321, 284), (279, 305), (255, 316), fin_l], n=8)[:-1] +
  spline([fin_l, (180, 343), (160, 348.5), (140, 350.8), (117, 350), (95, 345.5), (72, 336.5), (53, 323), (36, 305), (25, 283),
          (20.5, 262), (21, 241), (27, 221), (37, 205), up_l])[:-1])
SIL = Polygon(sil).buffer(0)
HOLE = blob([(437, 150), (433, 164), (421, 174), (383, 184), (339, 189.5), (283, 190.5), (240, 185.5), (205, 177), (186, 167), (178.5, 155),
             (181.5, 144), (191, 134), (210, 121), (240, 105), (263, 92), (290, 78.5), (313, 67.5), (330, 61), (344, 59), (360, 65),
             (378, 77.5), (400, 97), (417, 115), (430, 133)])
def fair(poly, sig):
    """even out the curvature of a closed outline (needed for clean mirror reflections)"""
    L = poly.exterior.length; n = int(L/.25); c = np.array([poly.exterior.interpolate(i/n, True).coords[0] for i in range(n)])
    k = np.fft.fftfreq(n, L/n); g = np.exp(-2*(np.pi*k*sig)**2)
    return Polygon(np.stack([np.fft.ifft(np.fft.fft(c[:, i])*g).real for i in (0, 1)], 1)).buffer(0)
HOLE = fair(HOLE, 7); SIL = fair(SIL, 4)
FIN = Polygon(spline([(462, 199), (430, 208), (400, 215), (350, 227), (300, 236), (262, 238.5), (248, 239.5), (241, 245), (238, 262), (227, 296),
                      (206, 324), (176, 345)])+[(184, 356), (300, 340), (480, 215)]).buffer(0).intersection(SIL)
WEDGE = Polygon(spline([(131.5, 112), (131.5, 128), (129, 142), (120, 153), (104, 160), (80, 170), (60, 182), (44, 197)])+[(30, 180), (110, 100)]).buffer(0).intersection(SIL)
GATE = Polygon(spline([(160, 92), (154, 107), (154, 118), (161, 128.5), (170, 134), (188, 142)])+[(230, 118), (300, 82), (340, 72)] +
               spline([(334, 70), (326, 60), (319, 52.5), (312, 46.5), (304, 43.3), (285, 45), (274, 43), (258, 33)])+[(200, 50)]).buffer(0).intersection(SIL.difference(HOLE))
SLOT = Polygon([(207, 126), (207, 119.5), (246, 98.5), (248, 104)])
GATE = max(polys(GATE.difference(SLOT)), key=lambda p: p.area)
BTN = {
 'SetReset': [(60, 210), (67, 214), (65, 224), (60, 235), (52, 242), (44, 242), (40, 236), (42, 226), (50, 215)],
 'Mode': [(45, 257), (55, 264), (62, 277), (64, 287), (59, 292), (50, 291), (42, 283), (37.8, 273), (38.5, 263)],
 'Light': [(200, 214.5), (206, 213), (214, 217), (221, 228), (223, 238), (219.5, 246), (214, 247), (206, 240), (200, 229), (197.5, 219)],
 'StartStop': [(214, 260), (220.5, 264), (221, 275), (215, 288), (206, 294.5), (199, 293), (195.8, 286), (199, 274), (206, 264)],
 'Wave': [(91.5, 291), (98, 285), (110, 282), (117, 282), (120, 286), (120, 297), (117, 302), (108, 301), (97, 297)],
 'Help': [(135, 287), (138, 282), (146, 282), (158, 285), (165, 292), (159, 298), (147, 302), (138.5, 302), (135, 297)]}
BTN = {k: blob(v) for k, v in BTN.items()}
BTNS = unary_union(list(BTN.values()))
PLATE = ell(131, 252.5, 86, 65)
RECESS = PLATE.union(BTNS.buffer(1.8)).buffer(.6).buffer(-.6)
LENS = blob([(130, 209), (152, 211), (172, 218), (187, 231), (193, 246), (189, 262), (179, 274), (165, 278), (150, 274.5), (130, 272),
             (112, 273.5), (97, 278), (82, 274), (71, 262), (67, 247), (72, 232), (87, 218), (107, 211)])
LCD = blob([(130, 224), (150, 226), (166, 233.5), (175, 245), (174, 257), (166, 266), (157, 269), (143, 267), (129, 266), (115, 267),
            (102, 269), (91, 265), (83.5, 256), (83, 245), (93, 233), (109, 226)])
STEEL = unary_union([ell(128, 252, 84, 64)]+[Point(p).buffer(10) for p in ((135, 184), (43, 251), (130, 320), (217, 256))]).buffer(9).buffer(-9)
SCREWS = [(135, 184), (43, 251), (130, 320), (217, 256)]
core = SIL.difference(HOLE)
BODY = core.difference(unary_union([FIN, WEDGE, GATE, SLOT]).buffer(.75))
BODY = max(polys(BODY), key=lambda p: p.area)

if INT:      # relieve the hinge end so the gate clears the case all the way to 30 degrees open
    a0 = GATE.area; GATE = GATE.difference(unary_union([affinity.rotate(BODY, -k, origin=(178, 107.5)) for k in np.arange(1, 31, 1.)]).buffer(.15)); GATE = max(polys(GATE), key=lambda p: p.area)
    print('gate relief: %.1f%% of outline area' % (100*(1-GATE.area/a0)))

# ---------- height field ----------
def pts(x, y): return shapely.points(np.asarray(x, float), np.asarray(y, float))
def dist(line, x, y): return shapely.distance(line, pts(x, y))
def smin(a, b, k): h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
def G(x, y, cx, cy, r): return np.exp(-((x-cx)**2+(y-cy)**2)/r**2)
def H(x, y, side=1):
    x, y = np.asarray(x, float), np.asarray(y, float)
    do, di = dist(SIL.exterior, x, y), dist(HOLE.exterior, x, y)
    m = 1-sstep((np.hypot(x-128, y-250)-100)/125)
    fin = np.clip(G(x, y, 300, 290, 75)+G(x, y, 370, 250, 60), 0, 1)
    if side > 0: A, Ro = 21+9.5*m, 18+10*m+7*fin
    else:        A, Ro = 21+4*m, 17-3*m+9*fin
    Ri = 15+7*G(x, y, 345, 45, 75)+13*G(x, y, 165, 155, 38)
    s = np.clip(do/Ro, 0, 1); fo = A*np.sqrt(np.clip(1-(1-s)**2, 0, 1))
    t = di/Ri; fi = A*(.5*np.sqrt(np.clip(t, 0, 4))+.52*t)
    h = smin(fo, fi, 6)
    return np.where(np.minimum(do, di) < 1e-3, 0, np.maximum(h, 0))
def bev(d, r): e = np.clip(r-d, 0, r); return r-np.sqrt(np.maximum(r*r-e*e, 0))

# ---------- meshing ----------
def rings_of(poly, sp):
    out = []
    for r in [poly.exterior, *poly.interiors]:
        r = r.simplify(.01); c = np.array(r.coords)[:-1]
        # keep sharp corners, resample the rest evenly
        a, b = c-np.roll(c, 1, 0), np.roll(c, -1, 0)-c
        ang = np.abs((np.arctan2(b[:, 1], b[:, 0])-np.arctan2(a[:, 1], a[:, 0])+np.pi) % (2*np.pi)-np.pi)
        L = np.concatenate([[0], np.cumsum(np.hypot(b[:, 0], b[:, 1]))]); C = np.vstack([c, c[0]])
        keys = sorted(set([0.0]+[L[i] for i in np.where(ang > .45)[0]]))+[L[-1]]
        s = np.concatenate([np.linspace(p, q, max(1, round((q-p)/sp))+1)[:-1] for p, q in zip(keys, keys[1:]) if q-p > 1e-6])
        if len(s) < 6: s = np.unique(np.concatenate([s, np.linspace(0, L[-1], 7)[:-1]]))
        out.append(np.stack([np.interp(s, L, C[:, 0]), np.interp(s, L, C[:, 1])], 1))
    return out
def tri2d(poly, sp=1.6, offs=(), grid=None, bands=None):
    """returns points, boundary loops (index lists), triangles"""
    loops = rings_of(poly, sp); P = []; E = []; idx = []
    for c in loops:
        n = len(P); P += [tuple(p) for p in c]; k = len(c); idx.append(list(range(n, n+k))); E += [(n+i, n+(i+1) % k) for i in range(k)]
    nb = len(P); rp = Polygon(loops[0], loops[1:]); bd = rp.boundary; shapely.prepare(rp)
    extra = []
    for c in loops:
        t = np.roll(c, -1, 0)-np.roll(c, 1, 0); N = np.stack([-t[:, 1], t[:, 0]], 1)/np.maximum(np.hypot(t[:, 0], t[:, 1]), 1e-9)[:, None]
        q = shapely.contains(rp, shapely.points(c+N*.02)); N[~q] *= -1
        for j, o in enumerate(offs):
            p = c+N*o; ok = shapely.contains(rp, shapely.points(p)) & (shapely.distance(bd, shapely.points(p)) > o*.96)
            p = p[ok]; extra += [tuple(v) for v in p]
    if grid:
        x0, y0, x1, y1 = poly.bounds; g = []
        for j, y in enumerate(np.arange(y0, y1, grid*.866)):
            g += [(x+(j % 2)*grid/2, y) for x in np.arange(x0, x1, grid)]
        if g:
            g = np.array(g); sp_ = shapely.points(g); ok = shapely.contains(rp, sp_) & (shapely.distance(bd, sp_) > grid*.55)
            g = g[ok]
            if extra and len(g):      # fill only where the offset rows left a gap
                near = shapely.STRtree(shapely.points(np.array(extra))).query_nearest(shapely.points(g), return_distance=True, all_matches=False)
                g = g[near[0][0]][near[1] > grid*.8]
            extra += [tuple(v) for v in g]
    if bands is not None:      # rows of points that follow a moulded step; loose grid points there are dropped
        inside, rows = bands; e = np.array(extra); extra = [tuple(v) for v in e[~inside(e[:, 0], e[:, 1])]]
        rows = rows[shapely.contains(rp, shapely.points(rows)) & (shapely.distance(bd, shapely.points(rows)) > (offs[-1] if offs else 0)+.4)]; extra += [tuple(v) for v in rows]
    P += extra
    v, ed, f, ov, oe, _ = geometry.delaunay_2d_cdt([Vector(p) for p in P], E, [], 0, 1e-5, True)
    V = np.array([tuple(p) for p in v]); m = {}
    for i, o in enumerate(ov):
        for q in o: m[q] = i
    F = np.array([t for t in f if len(t) == 3])
    # keep the regions (bounded by outline edges) that lie inside the polygon, slivers included
    walls = {tuple(sorted(e)) for e, o in zip(ed, oe) if o}; own = {}; par = list(range(len(F)))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i, t in enumerate(F.tolist()):
        for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            e = tuple(sorted(e))
            if e in walls: continue
            if e in own: par[root(i)] = root(own[e])
            else: own[e] = i
    a = V[F]; ar = np.abs((a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 1, 1]-a[:, 0, 1])*(a[:, 2, 0]-a[:, 0, 0]))
    comp = np.array([root(i) for i in range(len(F))]); keep = np.zeros(len(F), bool)
    for c in np.unique(comp):
        k = np.where(comp == c)[0]; b = k[np.argmax(ar[k])]; keep[k] = ar[b] > 1e-3 and shapely.contains(rp, Point(V[F[b]].mean(0)))
    F = F[keep]
    a = V[F]; cr = (a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 1, 1]-a[:, 0, 1])*(a[:, 2, 0]-a[:, 0, 0])
    F[cr > 0] = F[cr > 0][:, ::-1]          # image y is down, so this gives +z up
    return V, [[m[i] for i in l] for l in idx], F
class Mesh:
    def __init__(s): s.v = []; s.f = []; s.k = {}
    def vert(s, x, y, z):
        k = (round(x, 3), round(y, 3), round(z, 3))
        if k not in s.k: s.k[k] = len(s.v); s.v.append((x, y, z))
        return s.k[k]
    def face(s, *i):
        o = []
        for a in i:
            if a not in o: o.append(a)
        if len(o) > 2: s.f.append(o)
    def patch(s, V, F, z, flip=False):
        ids = [s.vert(*V[i], z[i]) for i in range(len(V))]
        for t in F: s.face(*[ids[i] for i in (t[::-1] if flip else t)])
        return ids
    def wall(s, V, loop, za, zb):
        n = len(loop)
        for i in range(n):
            a, b = loop[i], loop[(i+1) % n]
            s.face(s.vert(*V[a], za[a]), s.vert(*V[b], za[b]), s.vert(*V[b], zb[b]), s.vert(*V[a], zb[a]))
ROOT = None
COL = bpy.data.collections
def finish(name, M, mat, sharp=38, color=None, origin=None, quads=True):
    V = np.array(M.v); W = np.stack([(V[:, 0]-OX)*S, (OY-V[:, 1])*S, V[:, 2]*S], 1)
    o = np.zeros(3) if origin is None else np.array([(origin[0]-OX)*S, (OY-origin[1])*S, 0])
    me = bpy.data.meshes.new(name); me.from_pydata((W-o).tolist(), [], M.f); me.validate()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if quads: bmesh.ops.join_triangles(bm, faces=[f for f in bm.faces if len(f.verts) == 3], angle_face_threshold=.12, angle_shape_threshold=.6)
    op = sum(1 for e in bm.edges if not e.is_manifold)
    for f in bm.faces: f.smooth = True
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp))
    bm.to_mesh(me); bm.free()
    if color is not None:
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        co = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)+o
        ca.data.foreach_set('color', np.concatenate([color(co), np.ones((len(co), 1))], 1).ravel())
    ob = bpy.data.objects.new(name, me); ob.location = o; me.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob); ob.parent = ROOT
    print(f'{name:16s} verts {len(me.vertices):6d} faces {len(me.polygons):6d} non-manifold edges {op}')
    return ob
def solid(name, geom, top, bot, mat, sp=1.6, offs=(), grid=None, r=0, bands=None, **k):
    """prism whose top and bottom follow height functions, with rounded top edge radius r"""
    M = Mesh()
    for p in polys(geom):
        V, L, F = tri2d(p, sp, offs, grid, bands); d = dist(p.boundary, V[:, 0], V[:, 1])
        zt = top(V[:, 0], V[:, 1])-(bev(d, r) if r else 0); zb = np.broadcast_to(bot(V[:, 0], V[:, 1]), zt.shape)
        N = Mesh(); N.patch(V, F, zt); N.patch(V, F, zb, True)
        for l in L: N.wall(V, l, zt, zb)
        n = len(M.v); M.v += N.v; M.f += [[i+n for i in f] for f in N.f]
    return finish(name, M, mat, **k)
OFFS = (.12, .5, 1.1, 2, 3.2, 4.6, 6, 7.5, 9, 10.5, 12, 13.6, 15.4, 17.4, 19.6, 22)
def shell(name, poly, mat, zf, zb, front=None, back=None, r=1.6, grid=1.9, **k):
    """two-sided part following the height field; front/back = (recess polygon, floor height)"""
    M = Mesh(); edge = unary_union([SIL.exterior, HOLE.exterior]).buffer(.12)
    for sg, f, rec in ((1, zf, front), (-1, zb, back)):
        p = poly.difference(rec[0]) if rec else poly
        V, L, F = tri2d(p, 1.1, OFFS, grid)
        seam = p.boundary.difference(edge); d = dist(seam, V[:, 0], V[:, 1]) if not seam.is_empty else np.full(len(V), 99.)
        z = np.maximum(f(V[:, 0], V[:, 1])-bev(d, r), 0)
        M.patch(V, F, sg*z, sg < 0)
        for l in L:
            c = V[l].mean(0); isrec = rec and dist(rec[0].exterior, V[l][:, 0], V[l][:, 1]).max() < .2
            if isrec:
                fl = np.full(len(V), float(rec[1])); M.wall(V, l, sg*z, sg*fl)
                fp = Polygon(V[l]); T = [Vector(q) for q in V[l]]; n = len(T)
                v, _, ff, _, _, _ = geometry.delaunay_2d_cdt(T, [(i, (i+1) % n) for i in range(n)], [], 1, 1e-5, True)
                v = np.array([tuple(q) for q in v]); M.patch(v, [t for t in ff], np.full(len(v), sg*float(rec[1])), sg < 0)
            else: M.wall(V, l, sg*z, 0*z)
    ob = finish(name, M, mat, **k); jobs = []
    for sg, f, rec in ((1, zf, front), (-1, zb, back)):
        seam = (poly.difference(rec[0]) if rec else poly).boundary.difference(edge)
        ds = (lambda x, y, seam=seam: dist(seam, x, y)) if not seam.is_empty else (lambda x, y: np.full(np.shape(x), 99.))
        jobs.append((sg, lambda x, y, f=f, ds=ds: f(x, y)-bev(ds(x, y), r), lambda x, y, ds=ds: np.minimum(ds(x, y), np.minimum(dist(SIL.exterior, x, y), dist(HOLE.exterior, x, y)))))
    EXACT[name] = (jobs, lambda x, y: dist(poly.boundary.difference(edge), x, y))
    exact_normals(ob, jobs, rim=lambda x, y: dist(poly.boundary.difference(edge), x, y) if not poly.boundary.difference(edge).is_empty else np.full(np.shape(x), 99.))
    return ob
EXACT = {}
def exact_normals(ob, jobs, rim=None, e=.02, tol=-2):
    """replace interpolated mesh normals with the true gradient of the height functions; jobs = (side, height, clearance)"""
    me = ob.data; o = np.array(ob.location); n = len(me.vertices)
    co = np.zeros(n*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)+o; x, y, z = co[:, 0]/S+OX, OY-co[:, 1]/S, co[:, 2]/S
    N = np.zeros((n, 3)); done = np.zeros(n, bool)
    for sg, f, clear in jobs:
        q = np.where(z*sg > .3)[0]; q = q[clear(x[q], y[q]) > .05]; q = q[np.abs(f(x[q], y[q])-z[q]*sg) < .02]
        gx = (f(x[q]+e, y[q])-f(x[q]-e, y[q]))/(2*e); gy = (f(x[q], y[q]+e)-f(x[q], y[q]-e))/(2*e)
        N[q] = np.stack([-gx, gy, np.full(len(q), float(sg))], 1); done[q] = True
    if rim:                    # the parting line, where the surface turns vertical
        q = np.where(np.abs(z) < 1e-3)[0]; q = q[rim(x[q], y[q]) > .3]
        for g, w in ((SIL, 1), (HOLE, -1)):
            p = q[dist(g.exterior, x[q], y[q]) < .05]; L = g.exterior; t = shapely.line_locate_point(L, pts(x[p], y[p]))
            a, b = [shapely.get_coordinates(shapely.line_interpolate_point(L, (t+h) % L.length)) for h in (-.6, .6)]; d = b-a
            m = np.stack([d[:, 1], -d[:, 0]], 1); m /= np.linalg.norm(m, axis=1)[:, None]
            out = shapely.contains(g, shapely.points(np.stack([x[p], y[p]], 1)+m*.3)); m[out] *= -1; m *= w
            N[p] = np.stack([m[:, 0], -m[:, 1], 0*m[:, 0]], 1); done[p] = True
    N[done] /= np.linalg.norm(N[done], axis=1)[:, None]
    lv = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', lv); ln = np.array([tuple(c.vector) for c in me.corner_normals])
    use = done[lv] & (np.einsum('ij,ij->i', ln, N[lv]) > tol); ln[use] = N[lv][use]; me.normals_split_custom_set(ln.tolist()); print(f'{ob.name:16s} exact normals {done.mean():.0%}')

# ---------- materials ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
ROOT = bpy.data.objects.new('CarabinerWatch', None); sc.collection.objects.link(ROOT)
def lin(h): c = np.array([int(h[i:i+2], 16)/255 for i in (0, 2, 4)]); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)
def mat(name, hexc, rough=.4, metal=0, coat=0, emit=0, alpha=1, vcol=False, spec=.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    c = (*lin(hexc), 1); b.inputs['Base Color'].default_value = c; m.diffuse_color = c
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .2
    b.inputs['Specular IOR Level'].default_value = spec
    if emit: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    if vcol:
        a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; m.node_tree.links.new(a.outputs['Color'], b.inputs['Base Color'])
    return m
PEARL = mat('Metal_Lavender', '9C90C6', .045, 1, 0, vcol=True)
RUB = mat('Rubber_DarkPurple', '22134A', .55, spec=.25); PLT = mat('Faceplate_Purple', '24124F', .45, spec=.3); BLK = mat('Gap_Black', '08060E', .7)
BTNM = mat('Button_PearlWhite', 'D6CEE4', .1, .9); INK = mat('Ink_Black', '050506', .6, spec=.15); WHT = mat('Print_White', 'E4DDF5', .5)
TEAL = mat('Bezel_Teal', '2C4A5A', .5, spec=.25); NAVY = mat('Bezel_Navy', '17224A', .4, .5, spec=.25); LIME = mat('LCD_Lime', '98D010', .5, emit=.15, spec=.2); LIMD = mat('LCD_LimeShade', '6FA00E', .5)
RINGM = mat('Bezel_Silver', 'C3D2E2', .12, .9); GLASS = mat('Crystal', '000000', .04, alpha=.04, spec=.3)
STL = mat('Stainless', 'C9C7C2', .08, 1); STLD = mat('Stainless_Etch', '6E6A64', .55, .8); SCR = mat('Screw_Steel', 'D0CEC8', .08, 1); TMXM = mat('Logo_Recess', '1E1638', .6, spec=.2)
from mathutils import noise
def marble(co):
    A, B, C = lin('7A6FAC'), lin('A399CF'), lin('CBC3EA'); o = []
    for p in co:
        q = Vector((p[0]*.3, p[1]*.3, p[2]*.3)); w = noise.noise_vector(q*.8)*1.3
        t = .55+.13*noise.fractal(q+w, 1, 2, 4); t = min(max(t, 0), 1); o.append(A+(B-A)*t*2 if t < .5 else B+(C-B)*(t-.5)*2)
    return np.array(o)

# ---------- parts ----------
def scoop(x, y):       # thumb relief moulded into the case around the four side buttons
    d = dist(unary_union([BTN[k] for k in ('SetReset', 'Mode', 'Light', 'StartStop')]), x, y); return 4.2*(1-sstep((d-2.5)/4.5))
STZ = 24
shell('Case', BODY, PEARL, lambda x, y: H(x, y)-scoop(x, y), lambda x, y: H(x, y, -1), front=(RECESS, 13.8 if INT else 14), back=(STEEL.buffer(.7), 18 if INT else 12), color=marble)
shell('Gate', GATE, PEARL, lambda x, y: H(x, y), lambda x, y: H(x, y, -1), color=marble, origin=(178, 107.5))
ins = lambda s: (lambda x, y: np.maximum(H(x, y, s)-1.0*sstep(H(x, y, s)/6), 0))
shell('Rubber_Fin', FIN, RUB, ins(1), ins(-1)); shell('Rubber_Wedge', WEDGE, RUB, ins(1), ins(-1))
solid('Gate_Slot', SLOT.intersection(core).buffer(-.3).difference(HOLE.buffer(2.2)), lambda x, y: 0*x+8, lambda x, y: 0*x-8, BLK)
def drip(name, tip, end, hw, n=36, m=40):
    M = Mesh(); a, b = np.array(tip, float), np.array(end, float); L = np.linalg.norm(b-a); u = (b-a)/L; v = np.array([-u[1], u[0]])
    h0 = float(H(*[np.array([c]) for c in tip])[0]); hm = float(H(*[np.array([c]) for c in a+(b-a)*.55])[0]); R = []
    k = 1-hw/L
    ss = np.linspace(0, 1, 81); q = a+np.outer(ss, b-a)
    base = np.maximum(H(q[:, 0], q[:, 1]), .8*hm*np.minimum(1, ss*3))
    base = np.convolve(np.pad(base, 14, 'edge'), np.hanning(31)[1:-1]/np.hanning(31).sum(), 'valid')
    for s in (1-np.cos(np.linspace(0, math.pi, n)))/2:
        w = hw*math.sin(s/k*math.pi/2)**.8 if s < k else hw*math.sqrt(max(1-((s-k)/(1-k))**2, 0))
        cap = 1 if s < k else math.sqrt(max(1-((s-k)/(1-k))**2, 0))
        c = a+u*L*s; r = []
        h = (np.interp(s, ss, base)-1.5+.5*w)*cap
        for t in np.linspace(0, 2*math.pi, m, endpoint=False):
            p = c+v*w*math.cos(t); r.append(M.vert(*p, h*math.sin(t)))
        R.append(r)
    for p, q in zip(R, R[1:]):
        for i in range(m): M.face(p[i], p[(i+1) % m], q[(i+1) % m], q[i])
    finish(name, M, PEARL, color=marble, quads=False, sharp=80)
drip('Spike_1', (267.5, 256), (266, 317), 11.3); drip('Spike_2', (322, 246), (331, 287), 9.2); drip('Spike_3', (378.5, 231), (385.5, 256), 6.8)

plz = lambda x, y: 28.2-1.6*(1-sstep((np.hypot((x-131)/86, (y-252.5)/65)-.55)/.4))
solid('Faceplate', PLATE.buffer(-.4).difference(BTNS.buffer(1.3)).difference(LENS.buffer(1.6)), plz, lambda x, y: 0*x+14, PLT, 1.5, (.12, .5, 1.1, 2), 4, r=1.1)
for n, p in BTN.items():
    side = n not in ('Wave', 'Help'); z0 = 28.6 if side else 28.0
    dome = lambda x, y, p=p, z0=z0: z0+2.6*np.sqrt(np.clip(dist(p.exterior, x, y)/9, 0, 1))
    solid('Button_'+n, p, dome, lambda x, y: 0*x+(12.1 if INT else 14), BTNM, 1.1, (.12, .45, 1, 1.8, 2.8, 4), 1.8, r=1.2)
bz = lambda n: dict(zip(BTN, BTN.values()))[n]
def ontop(name, g, n, m=INK):
    p = BTN[n]; z0 = 28.6 if n not in ('Wave', 'Help') else 28.0
    f = lambda e: (lambda x, y: z0+e+2.6*np.sqrt(np.clip(dist(p.exterior, x, y)/9, 0, 1)))
    solid(name, g, f(.22), f(-.5), m, .7, (), 1.2, quads=False)
bar = lambda cx, cy, rot, L, w=.7: affinity.translate(affinity.rotate(stroke([(-L/2, 0), (L/2, 0)], w), rot, origin=(0, 0)), cx, cy)
# labels follow the photo: SET/RESET runs down-left, MODE down-right, START/STOP up-right
ontop('Label_SetReset', unary_union([FM.flat('SET', 56.3, 228.6, 4, 117, bold=.22, sx=.78), FM.flat('RESET', 49.4, 224.6, 4, 117, bold=.22, sx=.78), bar(52.8, 226.8, 117, 19)]), 'SetReset')
ontop('Label_Mode', FM.flat('MODE', 49.2, 275, 4.6, 62, bold=.25, sx=.85), 'Mode')
ontop('Label_StartStop', unary_union([FM.flat('START', 205, 275.8, 4, -61, bold=.22, sx=.78), FM.flat('STOP', 212.2, 279.6, 4, -61, bold=.22, sx=.78), bar(208.7, 277.8, -61, 21)]), 'StartStop')
sun = unary_union([Point(210.5, 227).buffer(3.8)]+[stroke([(210.5+math.cos(t)*5.4, 227+math.sin(t)*5.4), (210.5+math.cos(t)*7.7, 227+math.sin(t)*7.7)], .95) for t in np.arange(8)*math.pi/4+.2])
ontop('Label_Light', sun, 'Light')
ontop('Label_Wave', Polygon([(96.5, 291.5), (100, 288.8), (106, 288.8), (105.5, 291), (111, 290.2), (110.4, 292.6), (114.5, 292.2), (114, 294), (117.6, 294.6), (112.6, 295), (113, 293.8), (108.4, 294.3), (109, 292), (103.4, 292.7), (104, 290.2), (100.6, 290.2)]), 'Wave')
ontop('Label_Help', FA.flat('?', 146, 291.8, 9, 0, bold=.35, sx=1.1), 'Help')
prn = lambda e: (lambda x, y: plz(x, y)+e)
solid('Print_ShockResist', FM.arc('SHOCK RESIST', 130, 253, 74, 49.2, 4.4, True, bold=.2, sx=.92), prn(.12), prn(-.4), WHT, .8, quads=False)
low = FM.arc('H2O RESIST • 50M', 131, 252, 72, 59.8, 4.3, False, mid=-.01, bold=.2, sx=.9, sub=True)
solid('Print_H2O', low, prn(.12), prn(-.4), WHT, .8, quads=False)

cst = lambda z: (lambda x, y: 0*x+z)
solid('Bezel_Rim', LENS.buffer(1.4).difference(LENS.buffer(-.4)), cst(29.9), cst(23.5 if INT else 14), NAVY, 1.2, (.12, .4), None, r=.7)
IN = ell(130, 247.5, 57, 33).intersection(LENS.buffer(-1.5))
solid('Bezel_Outer', LENS.buffer(-.5).difference(IN), cst(27.8), cst(24), TEAL, 1.5)
solid('Bezel_Inner', IN.buffer(-.02).difference(LCD.buffer(.2)), cst(27.6), cst(24), NAVY, 1.5)
R = ell(130, 247.5, 55.5, 31.2).intersection(LENS.buffer(-2)).difference(ell(130, 247.5, 50.8, 30.4).intersection(LENS.buffer(-2.9)))
solid('Bezel_Ring', R.difference(box(115.5, 205, 144.5, 225)), cst(27.78), cst(27.3), RINGM, 1)
solid('Bezel_Logo', FM.flat('TIMEX', 130, 217, 3.6, 0, bold=.02, sx=.9), cst(27.98), cst(27.5), RINGM, .8, quads=False)
solid('LCD_Panel', LCD, cst(27.1), cst(24), LIME, 1.5)
solid('LCD_Shade', LCD.buffer(-.05).difference(affinity.translate(LCD, 0, 2.6).union(box(60, 250, 200, 300))), cst(27.2), cst(27), LIMD, 1)
# LCD digits: fanned, dashed segments like the real display
def digit(d, q, w, n=4):
    """q maps (u,v) in the unit cell to photo coords"""
    s = {'1': 'bc', '0': 'abcdef', '9': 'abcdfg', '3': 'abcdg', '6': 'acdefg'}[d]; o = []
    seg = {'a': ((0, 0), (1, 0)), 'b': ((1, 0), (1, .5)), 'c': ((1, .5), (1, 1)), 'd': ((0, 1), (1, 1)), 'e': ((0, .5), (0, 1)), 'f': ((0, 0), (0, .5)), 'g': ((0, .5), (1, .5))}
    for c in s:
        a, b = [np.array(p, float) for p in seg[c]]; k = n if c in 'adg' else 3
        for i in range(k):
            p, r = a+(b-a)*(i+.04)/k, a+(b-a)*(i+.96)/k
            o.append(LineString([q(*p), q(*r)]).buffer(w/2, cap_style=2).buffer(-.12))
    return o
def cell(tl, tr, bl, br): return lambda u, v: tuple((np.array(tl)*(1-u)+np.array(tr)*u)*(1-v)+(np.array(bl)*(1-u)+np.array(br)*u)*v)
dg = digit('1', cell((94, 241), (103.4, 241), (90, 261.5), (99.6, 261.5)), 2.75)
dg += digit('0', cell((110, 239.3), (118.5, 238.4), (108, 259.6), (117.5, 258.4)), 2.75)
dg += digit('0', cell((125, 238.4), (133.6, 239.8), (125.6, 258.2), (134.8, 259.6)), 2.75)
dg += digit('9', cell((137.2, 241.6), (145.2, 243.2), (139, 261.4), (147.8, 263.6)), 2.75)
dg += digit('3', cell((149.5, 249.3), (156, 249.3), (150.5, 261), (157, 261)), 1.7, 2)+digit('6', cell((159.5, 249.3), (165.5, 249.3), (160.5, 261), (167, 261)), 1.7, 2)
dg += [box(120.6, 243, 122.4, 245.4), box(120.7, 250.6, 122.5, 253), FA.flat('AM', 122.3, 230.8, 4.8, bold=.15)]
solid('LCD_Digits', unary_union(dg), cst(27.3), cst(27), INK, 1, quads=False)
cz = lambda x, y: 29.6+1.2*sstep(dist(LENS.exterior, x, y)/26)
solid('Crystal', LENS.buffer(-.45), cz, cst(28.05 if INT else 28.8), GLASS, 1.5, (.12, .5, 1.1, 2, 3.2), 3, r=.8)

# gate logo, follows the moulded surface
def tm(p, x0=0):
    q = [(x+x0+.32*(5-y), y-5) for x, y in p]; return stroke(q, 2.3)
logo = unary_union([tm([(-1, 1), (11, 1)]), tm([(5.4, 1), (5.4, 10)]), tm([(0, 10), (0, 1), (6, 6), (12, 1), (12, 10)], 14.5), tm([(-.5, 1), (11, 10)], 30.5), tm([(11, 1), (-.5, 10)], 30.5)])
logo = affinity.translate(affinity.rotate(affinity.scale(affinity.translate(logo, -20.6, 0), 1.06, 1.06, origin=(0, 0)), -26.8, origin=(0, 0)), 241, 71.5)
solid('Gate_Logo', logo, lambda x, y: H(x, y)+.5, lambda x, y: H(x, y)-1.5, TMXM, .8, (.25,), 1, r=.2, quads=False)
def disc(name, x, y, r, z0, z1, m, dome=0, cross=False):
    g = Point(x, y).buffer(r, 24); sg = 1 if z1 > z0 else -1
    lo, hi = (z0, z1) if sg > 0 else (z1, z0)
    f = lambda a, b: 0*a+z1+sg*dome*(1-np.clip(np.hypot(a-x, b-y)/r, 0, 1)**2)
    if cross:
        c = unary_union([stroke([(x-r*.55, y), (x+r*.55, y)], r*.26), stroke([(x, y-r*.55), (x, y+r*.55)], r*.26)]); c = affinity.rotate(c, 20, origin=(x, y))
        solid(name+'_Cross', c, lambda a, b: f(a, b)-(.12 if sg < 0 else -.12)*0+(.6 if sg < 0 else .08), lambda a, b: f(a, b)-(.08 if sg < 0 else .6), BLK, .8)
    if sg > 0: solid(name, g, f, cst(lo), m, .9, (.12, .4, .9, 1.6), 1.5, r=.6)
    else: solid(name, g, cst(hi), f, m, .9, (.12, .4, .9, 1.6), 1.5)
rz = [float(H(np.array([178.]), np.array([107.5]), s)[0]) for s in (1, -1)]
if not INT: disc('Rivet_Front', 178, 107.5, 5, 0, rz[0]+.3, SCR, .9); disc('Rivet_Back', 178, 107.5, 5, 0, -rz[1]-.3, SCR, 1.2)

# stainless back
def bk(x, y):
    e = np.hypot((x-128)/77, (y-252)/57.5); return STZ+5.5*sstep((1-e)/.13)-1.0*sstep((.86-e)/.05)
def under(name, g, e0, e1, m, **k): solid(name, g, lambda x, y: -bk(x, y)+e0, lambda x, y: -bk(x, y)-e1, m, **k)
edge = STEEL.boundary
solid('Back_Plate', STEEL.difference(unary_union([Point(p).buffer(2.9) for p in SCREWS])) if INT else STEEL, (lambda x, y: -bk(x, y)+2.6) if INT else cst(-12), lambda x, y: -bk(x, y)+bev(dist(edge, x, y), 1), STL, 1.2, (.05, .2, .5, 1, 1.7), 1.8,
      bands=(lambda x, y: np.abs(np.hypot((x-128)/77, (y-252)/57.5)-.895) < .125,
             np.array([(128+77*e*math.cos(t+i*.5*2*math.pi/300), 252+57.5*e*math.sin(t+i*.5*2*math.pi/300)) for i, e in enumerate(np.linspace(.775, 1.015, 25)) for t in np.linspace(0, 2*math.pi, 300, endpoint=False)])))
exact_normals(bpy.data.objects['Back_Plate'], [(-1, lambda x, y: bk(x, y)-bev(dist(edge, x, y), 1), lambda x, y: dist(edge, x, y))])
for i, (x, y) in enumerate(SCREWS): disc(f'Screw_{i+1}', x, y, 6, -23.95 if INT else -14, -STZ-.9, SCR, 1.0, True)
mir = lambda g: affinity.scale(g, -1, 1, origin=(128, 252))
tx = [FM.flat('TIMEX', 128, 231, 8, bold=.1, sx=1.02), FA.flat('CR 2025 CELL', 128, 241.5, 5), FA.flat('www.timex.com', 128, 252.5, 6.2, sx=1.1), FA.flat('J2', 128, 261.3, 4),
      FA.flat('STAINLESS STEEL BACK', 128, 270.5, 4.4), FA.flat('CHINA', 128, 278, 3.4),
      FA.arc('SHOCK RESISTANT', 128, 252, 55.5, 34, 4.8, True, track=.3), FA.arc('WATER RESISTANT • 50 METERS', 128, 252, 60, 43.5, 4.8, False, track=.1)]
under('Back_Text', mir(unary_union(tx)), .5, .1, STLD, sp=.9, grid=2.5, quads=False)
under('Back_Line', ell(128, 252, 64, 46.8).difference(ell(128, 252, 63.4, 46.2)), .35, .3, STLD, sp=.9, quads=False)

if INT: exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'internals.py')).read())

# ---------- scene ----------
gate = bpy.data.objects['Gate']       # rotate Gate about Z (negative = open); its parts follow
for n in ('Gate_Logo', 'Gate_Slot') if INT else ('Gate_Logo', 'Gate_Slot', 'Rivet_Front', 'Rivet_Back'):
    o = bpy.data.objects[n]; o.parent = gate; o.location = -gate.location
sc.unit_settings.system = 'METRIC'; sc.unit_settings.length_unit = 'MILLIMETERS'; sc.unit_settings.scale_length = .001
for o in sc.objects: o.select_set(True)
ROOT.scale = (.001,)*3
if not INT: bpy.ops.export_scene.gltf(filepath=OUT+'/carabiner_watch.glb', export_format='GLB', use_selection=True, export_yup=True)
ROOT.scale = (1, 1, 1)
w = bpy.data.worlds.new('Studio'); sc.world = w; w.use_nodes = True
# studio of soft light bands for the metal to reflect; the camera itself sees a plain backdrop
t = w.node_tree; bg = next(n for n in t.nodes if n.type == 'BACKGROUND'); N = t.nodes.new
co, vr, sp, mr, rp, lp, b2, ms = [N('ShaderNode'+k) for k in ('TexCoord', 'VectorRotate', 'SeparateXYZ', 'MapRange', 'ValToRGB', 'LightPath', 'Background', 'MixShader')]
vr.rotation_type = 'Z_AXIS'; vr.inputs['Angle'].default_value = math.radians(55); mr.inputs['From Min'].default_value = -1
el = rp.color_ramp.elements
while len(el) > 1: el.remove(el[-1])
for i, (p, v) in enumerate(((0, .25), (.12, 1), (.2, 1), (.27, .08), (.38, .15), (.45, .5), (.55, .55), (.62, .1), (.72, .07), (.79, 1), (.88, 1), (.95, .13))):
    e = el[0] if i == 0 else el.new(p); e.position = p; e.color = (v*.96, v*.97, v, 1)
bg.inputs[1].default_value = 1.6; b2.inputs[0].default_value = (.72, .74, .8, 1); out = next(n for n in t.nodes if n.type == 'OUTPUT_WORLD')
for a, c in ((co.outputs['Generated'], vr.inputs['Vector']), (vr.outputs[0], sp.inputs[0]), (sp.outputs['X'], mr.inputs['Value']), (mr.outputs[0], rp.inputs[0]), (rp.outputs[0], bg.inputs[0]),
             (lp.outputs['Is Camera Ray'], ms.inputs[0]), (bg.outputs[0], ms.inputs[1]), (b2.outputs[0], ms.inputs[2]), (ms.outputs[0], out.inputs[0])): t.links.new(a, c)
def look(ob, tgt=(0, 0, 0), up='Y'): ob.rotation_euler = (Vector(tgt)-ob.location).to_track_quat('-Z', up).to_euler()
def area(n, loc, size, e):
    l = bpy.data.lights.new(n, 'AREA'); l.size = size; l.energy = e; o = bpy.data.objects.new(n, l); o.location = loc; look(o); sc.collection.objects.link(o)
for sg, t in ((1, 'Front'), (-1, 'Back')):
    area('Key_'+t, (-90, 110, 150*sg), 70, 80000); area('Fill_'+t, (140, -60, 120*sg), 110, 60000); area('Rim_'+t, (20, 170, 40*sg), 60, 22000)
def cam(n, loc, tgt, lens, roll=0):
    c = bpy.data.cameras.new(n); c.lens = lens; c.clip_end = 5000; c.clip_start = 1; o = bpy.data.objects.new(n, c); o.location = loc; look(o, tgt); o.rotation_euler.rotate_axis('Z', roll); sc.collection.objects.link(o); return o
C = cam('Cam_Front', (0, 0, 330), (0, 0, 0), 105); sc.camera = C
cam('Cam_Persp', (-75, -165, 150), (0, -1, 0), 72); cam('Cam_Back', (0, 0, -330), (0, 0, 0), 105); cam('Cam_BackPersp', (-60, -150, -170), (0, -1, 0), 72); cam('Cam_Watch', (-55, -95, 110), (-24, -13, 3), 85)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 1600, 1200
sc.render.film_transparent = False
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=OUT+('/carabiner_watch_internals.blend' if INT else '/carabiner_watch.blend'), compress=True)
