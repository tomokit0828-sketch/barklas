"""Everything the lab master wears besides suit and coat.   python gear.py wearer.blend gear.blend [lab_master_coat.blend]      with the finished coat the shoulder hooks are laid on it
Hip unit with two helper arms, frame beside the open spine, elastic back support; the helmet is helmet.py.  Why each thing is there: DESIGN.md.  The wearer is only measured, not stored."""
import math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arms as A
from kit import *
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; COATED = sys.argv[3] if len(sys.argv) > 3 else None
with bpy.data.libraries.load(os.path.abspath(sys.argv[1])) as (a, b): b.objects = [n for n in a.objects if n.startswith("Wearer_")]
wear = list(b.objects); [sc.collection.objects.link(o) for o in wear]; bpy.context.view_layer.update()
BODY = np.concatenate([[(o.matrix_world @ v.co)[:] for v in o.data.vertices] for o in wear if o.name in ("Wearer_Suit", "Wearer_Suit_Parts", "Wearer_Spine")]); COAT = .0065                 # cloth lies between suit and frame

y, x = np.mgrid[0:256, 0:256] / 256
weave = height_map("Carbon_Weave", np.where(((x * 8).astype(int) + (y * 8).astype(int)) % 2, abs(np.sin(x * 32 * math.pi)), abs(np.sin(y * 32 * math.pi))) ** .6, 3.); web = height_map("Webbing", abs(np.sin(x * 16 * math.pi)) * .6 + abs(np.sin((y + (x * 16).astype(int) % 2 / 32) * 32 * math.pi)) * .4, 3.); grain = height_map("Grain", np.random.default_rng(2).normal(size=(256, 256)), .22)
for q in (("Shell_Black", "17161b", .34, 0, .6, 0, 1, grain, 1, .25, 0, "Cast magnesium, satin black ceramic coating"), ("Black_Matt", "0c0b0f", .62, 0, 0, 0, 1, None, 1, 0, 0, "PEEK, black"), ("Titanium", "8d8a93", .3, 1, 0, 0, 1, grain, 1, .15, 0, "Titanium grade 5, bead blasted"), ("Gunmetal", "76737e", .33, 1, 0, 0, 1, grain, 1, .22, 0, "Aluminium, hard anodised dark grey"), ("Hose", "0d0c10", .46, 0, .15, 0, 1, None, 1, 0, 0, "Silicone rubber hose"), ("Steel", "c9c7cf", .16, 1, 0, 0, 1, None, 1, 0, 0, "Spring steel, polished"),
          ("Violet_Anodised", "5a21b8", .3, 1, 0, 0, 1, grain, 1, .15, 0, "Aluminium, violet anodised"), ("Carbon", "1b1a1f", .3, 0, .8, 0, 1, weave, 1, .5, 0, "Carbon fibre, plain weave, clear coat"), ("Elastic", "121016", .74, 0, 0, 0, 1, web, 1, .8, .08, "Woven elastic band, 800 N/m"), ("Elastomer", "0f0e12", .8, 0, 0, 0, 1, None, 1, 0, .06, "TPU pad"),
          ("Lens_Black", "050409", .05, 0, 1, 0, 1, None, 1, 0, 0, "Coated glass"), ("Glow", "a53cff", .3, 0, 0, 4., 1, None, 1, 0, 0, "Light guide, violet"), ("Glow_White", "e9dcff", .3, 0, 0, 7., 1, None, 1, 0, 0, "Inspection ring light"), ("Fluid", "6a12e6", .08, 0, 0, .55, 1, None, 1, 0, 0, "Sample, luminescent"),
          ("Clear", "d9ccff", .03, 0, .5, 0, .30, None, 1, 0, 0, "Borosilicate glass"), ("Tube", "6d2ae0", .22, 0, .5, .35, 1, None, 1, 0, 0, "Coolant line, violet"), ("Mark", "a9a6b0", .5, 0, 0, 0, 1, None, 1, 0, 0, "Pad print, grey")): material(q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], q[9], q[10], q[11])


# ---- measuring the wearer: smooth outline of the trunk at a height
def outline(z, off, n=96, dz=.012, reach=.150):
    from scipy.spatial import ConvexHull
    q = BODY[(abs(BODY[:, 2] - z) < dz) & (abs(BODY[:, 0]) < reach) & (BODY[:, 1] < .07)][:, :2]; h = q[ConvexHull(q).vertices]; h = np.r_[h, h[:1]]; c = np.array((0., -.055)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h, axis=0), axis=1))]; d = np.stack([np.interp(np.linspace(0, s[-1], 1500), s, h[:, k]) for k in (0, 1)], 1)
    t = np.arctan2(d[:, 0] - c[0], d[:, 1] - c[1]); r = np.linalg.norm(d - c, axis=1); o = np.argsort(t); a = np.linspace(-math.pi, math.pi, n, endpoint=False); R = np.interp(a, np.r_[t[o] - 2 * math.pi, t[o], t[o] + 2 * math.pi], np.tile(r[o], 3)); R = (R + R[::-1].take(np.arange(-1, n - 1))) / 2
    for _ in range(6): R = np.maximum(R, (np.roll(R, 1) + np.roll(R, -1)) / 2 * .5 + R * .5)
    for _ in range(4): R = (np.roll(R, 1) + 2 * R + np.roll(R, -1)) / 4
    return np.c_[c[0] + np.sin(a) * (R + off), c[1] + np.cos(a) * (R + off)], a        # angle 0 = back, +-pi = front


def back(x, z, off):
    """Point on the back at this x and height, `off` in front of the suit's highest points there."""
    q = BODY[(abs(BODY[:, 0] - x) < .014) & (abs(BODY[:, 2] - z) < .014) & (BODY[:, 1] > -.05) & (BODY[:, 1] < .075)]; return float(np.max(q[:, 1])) + off if len(q) else 0.


# ---- belt: carries everything on the pelvis
def ring(zc, hw, off, th, n=96):
    rows = []
    for k, (u, v) in enumerate(((-1, 0), (-1, .55), (-.93, 1), (0, 1.12), (.93, 1), (1, .55), (1, 0), (.93, -.05), (-.93, -.05))): rows.append((u, v))
    lo, a = outline(zc - .02, off, n); hi, _ = outline(zc + .02, off, n); w = np.array([hw * (1 + .22 * math.exp(-((abs(t) - 1.3) / .5) ** 2) - .22 * max(0, (abs(t) - 2.2) / .94)) for t in a]); drop = np.array([-.012 * max(0, (abs(t) - 1.2) / 1.94) ** 1.3 for t in a]); v = []
    for u, d in rows:
        for i in range(n): z = zc + drop[i] + u * w[i]; q = lo[i] + (hi[i] - lo[i]) * ((z - zc + .02) / .04); nrm = q - np.array((0., -.055)); nrm /= np.linalg.norm(nrm); q = q + nrm * d * th; v.append((*q, z))
    m = len(rows); return v, [(j * n + i, j * n + (i + 1) % n, ((j + 1) % m) * n + (i + 1) % n, ((j + 1) % m) * n + i) for j in range(m) for i in range(n)], a, lo, hi, drop


Z = .985; v, f, ang, lo, hi, drop = ring(Z, .026, COAT, .0075); part("Belt", v, f, "Elastomer", "hip", [(i * .6, j * 1.2) for j in range(9) for i in range(96)], 50)
v, f, *_ = ring(Z, .0105, COAT + .0072, .0030); part("Belt_Band", v, f, "Elastic", "hip", [(i * .6, j * .5) for j in range(9) for i in range(96)], 50)
def on_belt(t, dz=0., off=0.):
    i = np.interp(t, ang, np.arange(96)); q = np.array([np.interp(i, np.arange(96), (lo[:, k] + hi[:, k]) / 2) for k in (0, 1)]); n = q - np.array((0., -.055)); n /= np.linalg.norm(n); q = q + n * (.0105 + off); return V((*q, Z + np.interp(i, np.arange(96), drop) + dz)), V((*n, 0))
p, d = on_belt(math.pi - 1e-3); p.x = 0; F = frame(p, (0, -1, 0), (1, 0, 0))                                             # clasp: two halves that slide apart, 30 degree joint
for s, L in ((1, "L"), (-1, "R")):
    o = [(.0014, -.019), (.036, -.019), (.041, -.014), (.041, .014), (.036, .019), (.0014 + .038 * math.tan(math.radians(30)) - .011, .019)]; o = [(x - .0055 * 0, y) for x, y in o] if s > 0 else [(-.0014 - .011 + .0, -.019), (-.0014 + .038 * math.tan(math.radians(30)) - .0138 + .0, .019), (-.036, .019), (-.041, .014), (-.041, -.014), (-.036, -.019)]
    if s > 0: o[0], o[-1] = (-.0085, -.019), (.0135, .019)
    else: o[0], o[1] = (-.0113, -.019), (.0107, .019)
    slab(f"Clasp_{L}", F @ Matrix.Translation((0, 0, -.003)), o, .0085, "Titanium", "hip", .0016)
    slab(f"Clasp_Release_{L}", F @ Matrix.Translation((s * .0285, 0, .0050)), round_rect(.0105, .022, .003), .0022, "Shell_Black", "hip", .0008); [screw(f"Clasp_Screw_{L}{k}", F @ V((s * .0365, y_, .0056)), (0, -1, 0), "hip", .0021) for k, y_ in enumerate((-.0125, .0125))]
for s, L in ((1, "L"), (-1, "R")):                                                                             # low-profile service points at the hips
    p, d = on_belt(s * 1.95); slab(f"Belt_Plate_{L}", frame(p - d * .004, d, (0, 0, 1)), round_rect(.040, .058, .008), .0062, "Shell_Black", "hip", .0014); lathe(f"Belt_Lamp_{L}", frame(p + d * .0022, d), [(0, .0012, 1), (.0045, .0012, 0), (.0052, .0008, 0), (.0068, .0008, 0), (.0074, 0, 0)], ["Titanium", "Glow"], "hip", 28)

# ---- hip unit: battery and drives at the very back, so that they balance the arms in front
def saddle(name, hw, z0, z1, y0, depth, mat, e=3.2, n=40, m=40, inner=0., taper=.55):
    """Shell across the small of the back, following the waist: loft along x."""
    rows = []
    for u in np.linspace(-1, 1, m):
        x_ = u * hw; k = (1 - abs(u) ** 5.) ** (1 / 3.2) if abs(u) < 1 else 0; k = max(k, .02); yb = y0 - .085 * (x_ / .15) ** 2 * .55; dd = depth * (taper + (1 - taper) * (1 - abs(u) ** 2.2)) * (.35 + .65 * k); zc, hz = (z0 + z1) / 2 + .010 * abs(u) ** 1.5, (z1 - z0) / 2 * (.86 + .14 * k) * (k ** .35)
        rows.append([(x_, yb + dd / 2 + o[0] * dd / 2, zc + o[1] * hz + (-.35 * o[0] * hz * .18)) for o in oval(n, e)])
    v = [p for r in rows for p in r]; f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [tuple(range(n)), tuple((m - 1) * n + i for i in range(n))]; return part(name, v, f, mat, "hip", [(j * .7, i * .7) for j in range(m) for i in range(n)], 40)


YB = back(0, Z, 0) + COAT + .006; saddle("Unit_Body", .148, Z - .043, Z + .047, YB, .050, "Shell_Black"); saddle("Unit_Pad", .118, Z - .036, Z + .040, YB - .013, .020, "Elastomer")
B = ground([o for o in PARTS if o.name == "Unit_Body"])
def on_unit(x_, z_):
    h, n_, *_ = B.ray_cast(V((x_, .4, z_)), V((0, -1, 0))); return h, n_
def plate(name, pts, th, mat, lift=0., bevel=.001):
    """Inlay that follows the unit's back: outline in x, z."""
    from mathutils.geometry import delaunay_2d_cdt
    pts = [V(p) for p in pts]; n = len(pts); lo_, hi_ = np.min([p[:] for p in pts], 0), np.max([p[:] for p in pts], 0); g = [V((a, b)) for a in np.arange(lo_[0], hi_[0], .006) for b in np.arange(lo_[1], hi_[1], .006)]; import mathutils.geometry as G
    g = [q for q in g if G.intersect_point_line and _in(q, pts) and min((G.intersect_point_line(q, pts[i], pts[(i + 1) % n])[0] - q).length for i in range(n)) > .003]; P_, _, T_, *_ = delaunay_2d_cdt(pts + g, [(i, (i + 1) % n) for i in range(n)], [], 1, 1e-7); k = len(P_); top, bot = [], []
    for q in P_: h, m_ = on_unit(q.x, q.y); top.append(h + m_ * (lift + th)); bot.append(h + m_ * (lift - .002))
    ed = {}; [ed.__setitem__(tuple(sorted((t[i], t[(i + 1) % 3]))), ed.get(tuple(sorted((t[i], t[(i + 1) % 3]))), 0) + 1) for t in T_ for i in range(3)]; rim = [e for e, c in ed.items() if c == 1]; f = [tuple(t) for t in T_] + [tuple(k + i for i in t[::-1]) for t in T_] + [(a, b, b + k, a + k) for a, b in rim]; return part(name, top + bot, f, mat, "hip", [(q.x * 100, q.y * 100) for q in P_] * 2, 40, bevel, 2)
def _in(q, P_): return sum(((a.y > q.y) != (b.y > q.y)) and q.x < (b.x - a.x) * (q.y - a.y) / (b.y - a.y) + a.x for a, b in zip(P_, P_[1:] + P_[:1])) % 2 == 1
t30 = math.tan(math.radians(30))
def cell(x0, w, z0, h, r=.005): return [(x0 + x_, z0 + y_) for x_, y_ in round_rect(w, h, r, 5, t30)]
for s, L in ((1, "L"), (-1, "R")):                                                                            # two batteries, changed one at a time while the other carries on
    c = [(s * x_, z_) for x_, z_ in cell(.036, .046, Z + .004, .052)]; plate(f"Cell_{L}", c if s > 0 else c[::-1], .0042, "Carbon", 0, .0012)
    q, n_ = on_unit(s * .050, Z + .023); slab(f"Cell_Latch_{L}", frame(q + n_ * .0038, n_, (1, 0, 0)), round_rect(.017, .0052, .0024), .0028, "Titanium", "hip", .0009)
    for i in range(4): q, n_ = on_unit(s * (.019 + i * .0072), Z - .012); lathe(f"Cell_Level_{L}{i}", frame(q + n_ * .0040, n_), [(0, .0008, 0), (.0014, .0008, 0), (.0018, .0003, 1), (.0024, 0, 1)], ["Glow" if i < (4 if s > 0 else 3) else "Black_Matt", "Titanium"], "hip", 14)
for s, L in ((1, "L"), (-1, "R")):
    for i in range(6):                                                                                      # radiator of the cooling loop
        c = [(s * (.083 + i * .0074 + x_), Z + .002 + y_) for x_, y_ in round_rect(.0032, .044 - i * .003, .0015, 3, t30)]; plate(f"Radiator_{L}{i}", c if s > 0 else c[::-1], .0004, "Black_Matt", 0, .0002)

# ---- frame: two thin struts beside the open spine, a yoke over the shoulder blades, hooks over the shoulders
for s, L in ((1, "L"), (-1, "R")):
    p = spline([(s * x_, back(s * x_, z_, COAT + .010 + e_), z_) for x_, z_, e_ in ((.078, 1.028, .012), (.090, 1.075, .012), (.096, 1.14, .008), (.095, 1.20, .004), (.088, 1.255, .002), (.074, 1.292, .002))], 60); w = np.interp(np.linspace(0, 1, 60), (0, .15, .5, .85, 1), (.0095, .0065, .0052, .0065, .0100)); bar(f"Strut_{L}", p, w, w * .82, (0, 1, 0), "Shell_Black", "strut", 2.4, 20); 
    q = p[6:-6] + np.array((0, .0052, 0)); bar(f"Strut_Inlay_{L}", q, .0016, .0011, (0, 1, 0), "Violet_Anodised", "strut", 2.2, 10)
    b_ = spline([(s * x_, back(s * min(x_, .115), z_, COAT + .0045), z_) for x_, z_ in ((.098, 1.030), (.112, 1.09), (.116, 1.15), (.112, 1.21), (.104, 1.262), (.098, 1.288))], 50); nrm = np.array([(s * .35, 1, 0)] * 50); bar(f"Back_Band_{L}", b_, .0105, .0013, nrm, "Elastic", "strut", 5., 20, 0, .6)       # elastic back support, runs on under the coat to the thigh
    c = V(b_[2]) + V((0, .004, 0)); lathe(f"Clutch_{L}", frame(c, (s * .3, 1, 0)), [(.0165, -.007, 0), (.0165, .003, 0), (.0150, .0048, 0), (.0118, .0048, 2), (.0110, .0040, 1), (.0098, .0040, 1), (.0094, .0050, 0), (0, .0054, 0)], ["Shell_Black", "Glow", "Titanium"], "hip", 44)
    h = spline([(s * x_, y_, z_) for x_, y_, z_ in ((.070, back(s * .07, 1.292, .018), 1.292), (.090, .050, 1.332), (.100, .012, 1.364), (.101, -.036, 1.358), (.096, -.080, 1.318), (.090, -.108, 1.268), (.086, -.122, 1.230))], 70)
    T_ = ground([o for o in wear if o.name in ("Wearer_Suit", "Wearer_Suit_Parts")]); out, nn = [], []                                                              # hooks lie on the shoulder with the coat between
    TC = None
    if COATED:
        with bpy.data.libraries.load(os.path.abspath(COATED)) as (a, b): b.objects = ["Coat_Shell"]
        k_ = b.objects[0].data.shape_keys.key_blocks["Pack"].data; TC = BVHTree.FromPolygons([q.co[:] for q in k_], [p.vertices[:] for p in b.objects[0].data.polygons]); bpy.data.objects.remove(b.objects[0])
    c = V((s * .085, -.03, 1.22)); X_ = V((1, 0, 0))
    def height(p_, r_, dx):                  # how far the shoulder stands out in this direction, dx to the side
        o_ = c + X_ * (p_.x - c.x + dx) + r_ * .30; q_ = [((h_ - c) @ r_ + e_) for T__, e_ in ((T_, COAT + .0095), (TC, .0098)) if T__ for h_ in [T__.ray_cast(o_, -r_)[0]] if h_ is not None]; return max(q_) if q_ else None
    for p_ in h:
        p_ = V(p_); r_ = p_ - c; r_.x = 0; r_.normalize(); q_ = [height(p_, r_, d) for d in (-.013, 0, .013)]; q_ = [e if e is not None else q_[1] or .1 for e in q_]; k_ = max(-1.2, min(1.2, (q_[2] - q_[0]) / .026)); out.append(np.array(c + X_ * (p_.x - c.x) + r_ * max(q_[1], (q_[0] + q_[2]) / 2))); nn.append(np.array((r_ - X_ * k_).normalized()))
    raw, nn = np.array(out), np.array(nn); out = raw.copy()
    for _ in range(12):                      # an even curve that never dips under the cloth
        for _ in range(40): out[1:-1] = out[1:-1] * .5 + (out[2:] + out[:-2]) * .25; nn[1:-1] = nn[1:-1] * .5 + (nn[2:] + nn[:-2]) * .25
        d_ = ((raw - out) * nn).sum(1); lift_ = np.maximum(0, d_ - .001)
        for _ in range(12): lift_ = np.maximum(lift_, np.convolve(np.pad(lift_, 1, "edge"), (.25, .5, .25), "valid"))
        out = out + nn * lift_[:, None]
    nn /= np.linalg.norm(nn, axis=1)[:, None]
    k = np.linspace(0, 1, 70); w = np.interp(k, (0, .2, .5, .8, 1), (.010, .014, .017, .015, .011)); bar(f"Hook_{L}", out, w, .0042, np.array(nn), "Shell_Black", "chestUpper", 3.2, 24); bar(f"Hook_Pad_{L}", out[4:-3] - np.array(nn)[4:-3] * .0058, w[4:-3] * .94, .0034, np.array(nn)[4:-3], "Elastomer", "chestUpper", 3., 20)
    bar(f"Hook_Inlay_{L}", out[14:-10] + np.array(nn)[14:-10] * .0040, .0017, .0010, np.array(nn)[14:-10], "Violet_Anodised", "chestUpper", 2.2, 10); e_, m_ = V(out[-6]), V(nn[-6]); lathe(f"Hook_Lamp_{L}", frame(e_ + m_ * .0040, m_), [(0, .0014, 1), (.0032, .0014, 0), (.0038, .0009, 0), (.0056, .0009, 0), (.0062, 0, 0)], ["Titanium", "Glow"], "chestUpper", 28); screw(f"Hook_Screw_{L}", V(out[8]) + V(nn[8]) * .0042, nn[8], "chestUpper")
xs = np.linspace(-.098, .098, 41); p = np.array([(x_, back(x_, 1.292, COAT + .013) if abs(x_) > .02 else 0, 1.292 + .010 * (x_ / .1) ** 2) for x_ in xs]); p[:, 1] = np.maximum(np.interp(xs, xs[abs(xs) > .02], p[abs(xs) > .02, 1]), 0)
for _ in range(8): p[1:-1, 1] = np.maximum(p[1:-1, 1], (p[2:, 1] + p[:-2, 1]) / 2)
bar("Yoke", p, .0135 - .0035 * np.cos(xs / .098 * math.pi / 2), .0065, (0, 1, 0), "Shell_Black", "chestUpper", 3., 24); bar("Yoke_Pad", p - np.array((0, .0088, 0)), .0115, .0045, (0, 1, 0), "Elastomer", "chestUpper", 3., 20)
bar("Yoke_Inlay", p[8:-8] + np.array((0, .0062, 0)), .0017, .0010, (0, 1, 0), "Violet_Anodised", "chestUpper", 2.2, 10)
for s, L in ((1, "L"), (-1, "R")):
    screw(f"Yoke_Screw_{L}", V(p[20 + s * 15]) + V((0, .0064, 0)), (0, 1, 0), "chestUpper")
    q = spline([(s * .052, on_unit(s * .052, Z + .036)[0].y - .008, Z + .038), (s * .050, .062, Z + .066), (s * .040, .058, Z + .088), (s * .030, back(s * .03, Z + .10, .002), Z + .103)], 40); tube(f"Coolant_{L}", q, .0036, "Tube", "hip"); d = V(q[-1] - q[-3]).normalized(); lathe(f"Coolant_Plug_{L}", frame(V(q[-1]) - d * .010, d), [(.0036, -.004), (.0056, -.003), (.0056, .008), (.0048, .010), (0, .010)], "Titanium", "hip", 24); d = V(q[0] - q[2]).normalized(); lathe(f"Coolant_Port_{L}", frame(V(q[1]), -d), [(.0085, -.006), (.0085, .001), (.0070, .003), (.0040, .003)], "Titanium", "hip", 28)
    # under the coat: the band goes on over the hip to a cuff round the thigh
    c, r_ = np.array((s * .083, -.045)), []; Q = BODY[(abs(BODY[:, 2] - .69) < .015) & (BODY[:, 0] * s > .01) & (abs(BODY[:, 0]) < .172)]
    for i in range(48): t = 2 * math.pi * i / 48; e_ = np.array((math.cos(t), math.sin(t))); g_ = (Q[:, :2] - c) @ e_; side_ = abs((Q[:, :2] - c) @ np.array((-e_[1], e_[0]))); r_.append(g_[side_ < .012].max() + .0008 if (side_ < .012).any() else .07)
    r_ = np.array(r_); [r_.__setitem__(slice(None), np.maximum(r_, (np.roll(r_, 1) + np.roll(r_, -1)) / 2)) for _ in range(6)]; v = [(c[0] + math.cos(2 * math.pi * i / 48) * (r_[i] + d_), c[1] + math.sin(2 * math.pi * i / 48) * (r_[i] + d_), .69 + z_) for d_, z_ in ((0, -.028), (.0016, -.027), (.0018, 0), (.0016, .027), (0, .028)) for i in range(48)]; part(f"Thigh_Cuff_{L}", v, [(j * 48 + i, j * 48 + (i + 1) % 48, ((j + 1) % 5) * 48 + (i + 1) % 48, ((j + 1) % 5) * 48 + i) for j in range(5) for i in range(48)], "Elastic", "lThighTwist" if s > 0 else "rThighTwist", [(i * .8, j * 1.5) for j in range(5) for i in range(48)], 50)

# ---- arms
def side(M, s, x):
    """Drawing plane of a side plate: first axis along the link, second across it, thickness outwards."""
    return Matrix(M) @ Matrix(((0, 0, s, s * x), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))


def fillet(P_, r):
    """Corners of an outline rounded; r = one radius or one per corner."""
    P_ = [V(p) for p in P_]; n = len(P_); r = [r] * n if not hasattr(r, "__len__") else r; out = []
    for i in range(n):
        a, p, b = P_[i - 1], P_[i], P_[(i + 1) % n]; u, w = (a - p), (b - p); k = min(r[i], u.length * .48, w.length * .48); u.normalize(); w.normalize(); m_ = max(2, int(k / .0012)); out += [tuple((p + u * k) * (1 - t) ** 2 + p * 2 * t * (1 - t) + (p + w * k) * t * t) for t in np.linspace(0, 1, m_ + 1)]
    return out


def round_end(z, r, a0, a1, n=22): return [(z + r * math.cos(t), r * math.sin(t)) for t in np.radians(np.linspace(a0, a1, n))]


def disc(name, M, s, x, r, bone, light=True):
    """Joint cap: turned rim, thin ring of light in the groove, sunk centre with two pin holes for the service key."""
    F_ = Matrix(M) @ Matrix(((0, 0, s, s * x), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))); lathe(name, F_, [(r, -.004, 1), (r, .0022, 1), (r * .955, .0036, 1), (r * .86, .0036, 0), (r * .84, .0020, 2 if light else 0), (r * .76, .0020, 0), (r * .74, .0044, 0), (r * .70, .0050, 0), (r * .50, .0050, 0), (r * .46, .0026, 3), (0, .0026, 3)], ["Shell_Black", "Gunmetal", "Glow", "Gunmetal"], bone, 56, 25)
    for k, y_ in enumerate((-1, 1)): lathe(f"{name}_Pin{k}", F_ @ Matrix.Translation((0, y_ * r * .26, .0026)), [(r * .085, -.0002, 0), (r * .085, .0004, 0), (r * .055, .0004, 0), (r * .05, .0001, 1), (0, .0001, 1)], ["Titanium", "Black_Matt"], bone, 14)


def cylinder(name, A_, B_, rest, bones, r, rod, spring=False):
    """Telescoping strut between two pins: barrel on A_ (towards B_), rod on B_; violet collars mark the two ends that are undone for service."""
    A_, B_ = Matrix(A_), Matrix(B_)
    for q, bn, ra in ((A_, bones[0], r * .80), (B_, bones[1], r * .72)): lathe(f"{name}_Eye_{bn[-1]}", frame(q.translation, q.to_3x3() @ V((1, 0, 0))), [(ra * .45, -.0048), (ra * .95, -.0048), (ra, -.0040), (ra, .0040), (ra * .95, .0048), (ra * .45, .0048), (ra * .45, -.0048)], "Titanium", bn, 28)
    end = rest * .60; lathe(f"{name}_Barrel", A_, [(0, .0045, 0), (r * .62, .0050, 0), (r * .70, .0100, 0), (r * .96, .0120, 1), (r, .0128, 1), (r, .0182, 1), (r * .96, .0190, 0), (r * .90, .0194, 0), (r * .90, end - .0100, 2), (r, end - .0096, 2), (r, end - .0040, 0), (r * .92, end - .0030, 0), (r * .92, end, 0), (rod * 1.15, end + .0008, 0), (rod * 1.1, end - .001, 0)], ["Gunmetal", "Violet_Anodised", "Shell_Black"], bones[0], 36, 25)
    lathe(f"{name}_Rod", B_, [(0, .0040, 0), (rod * 1.5, .0045, 0), (rod * 1.5, .0095, 1), (rod * 1.9, .0100, 1), (rod * 1.9, .0140, 0), (rod, .0146, 2), (rod, rest * .72, 2), (0, rest * .72, 2)], ["Gunmetal", "Violet_Anodised", "Steel"], bones[1], 28, 25)
    if spring: pass


def hose(name, x, r, bones, collar):
    """Rubber hose through the points x, one bone per piece, bending smoothly between them."""
    n = len(x) - 1; P_ = spline(x, n * 6 + 1); L_ = 14; T_ = np.gradient(P_, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; U_ = _up(P_); S_ = np.cross(T_, U_); v = np.concatenate([p + r * (np.cos(a) * s_ + np.sin(a) * u_) for p, s_, u_ in zip(P_, S_, U_) for a in [np.linspace(0, 2 * math.pi, L_, endpoint=False)[:, None]]]); k = len(P_); o = part(name, v, [(j * L_ + i, j * L_ + (i + 1) % L_, (j + 1) * L_ + (i + 1) % L_, (j + 1) * L_ + i) for j in range(k - 1) for i in range(L_)], "Hose", "skin:" + name, [(i * .4, j * .5) for j in range(k) for i in range(L_)], 60)
    for b in bones: o.vertex_groups.new(name=b)
    for j in range(k):
        t = j / (k - 1) * n - .5; i = int(min(n - 1, max(0, math.floor(t)))); w = min(1, max(0, t - i)); ids = list(range(j * L_, (j + 1) * L_)); o.vertex_groups[bones[i]].add(ids, 1 - w, "REPLACE")
        if w > 0 and i + 1 < n: o.vertex_groups[bones[i + 1]].add(ids, w, "REPLACE")
    for e, (i, bn) in enumerate(((0, collar[0]), (-1, collar[1]))):
        d = V(x[1] - x[0] if e == 0 else x[-2] - x[-1]).normalized(); lathe(f"{name}_Collar{e}", frame(V(x[i]), d), [(0, -.004, 0), (r * 1.75, -.004, 0), (r * 1.75, .0035, 1), (r * 1.55, .0040, 1), (r * 1.55, .0100, 0), (r * 1.35, .0112, 0), (r * 1.02, .0112, 0)], ["Gunmetal", "Violet_Anodised"], bn, 24, 25)


def _up(P_):
    import kit; return kit._up(P_)


def arm(sd):
    """Built like an industrial arm: dark frame inside, separate covers outside, big flat joints, what moves the joint in plain sight."""
    L = "L" if sd > 0 else "R"; m = A.solve(A.REST, sd); B_ = {k: f"arm_{L}_{k}" for k in m}; sp, cur, rs, ra = A.spans(m, sd); lat, su, sf = A.sides(sd); Zf = lambda s: Matrix.Diagonal((1, s, 1, 1)); T, U, Fm, Rm, H_ = [Matrix(m[k]) for k in ("turret", "upper", "fore", "roll", "hand")]; UU, FF = U @ Zf(su), Fm @ Zf(sf); LU, LF = A.L1, A.L2         # second axis = outside of the bend
    # bracket and turret
    q = spline([(sd * .070, .052, A.BASE[2] - .012), (sd * .108, .060, A.BASE[2] - .026), (sd * .134, .078, A.BASE[2] - .052), (sd * .150, .098, A.BASE[2] - .064)], 40); k = np.linspace(0, 1, 40); bar(f"Arm_{L}_Bracket", q, np.interp(k, (0, .5, 1), (.026, .0215, .016)), np.interp(k, (0, .5, 1), (.017, .0135, .0115)), (sd * .5, 1, 0), "Shell_Black", "hip", 2.8, 28)
    Q = T @ Matrix.Translation((0, 0, -.056)); lathe(f"Arm_{L}_Socket", Q, [(0, -.024, 0), (.024, -.023, 0), (.027, -.020, 0), (.027, -.012, 1), (.031, -.010, 1), (.031, .004, 1), (.029, .006, 1), (.0285, .006, 2), (.0285, .0082, 2), (0, .0082, 2)], ["Gunmetal", "Shell_Black", "Glow"], "hip", 56, 25); lathe(f"Arm_{L}_Turret", Q, [(0, .0090, 0), (.0290, .0090, 0), (.0300, .0100, 0), (.0300, .0135, 0), (.0285, .0150, 1), (.0240, .0158, 1), (.0235, .0190, 1), (0, .0190, 1)], ["Shell_Black", "Gunmetal"], B_["turret"], 56, 25)
    HX = U.to_3x3() @ V((1, 0, 0)); TT = Matrix.Translation(T.translation) @ (lambda x_: Matrix((x_, V((0, 0, 1)).cross(x_), V((0, 0, 1)))).transposed().to_4x4())(V((HX.x, HX.y, 0)).normalized())            # lugs of the turret stand between the plates of the upper arm
    for s in (1, -1): slab(f"Arm_{L}_Lug{s}", TT @ Matrix(((0, 0, s, s * .0072), (0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1))), fillet([(-.040, -.017), (-.022, -.016), (-.004, -.012), (A.SPR_A + .007, -.0070), (A.SPR_A + .007, .0070), (-.004, .012), (-.022, .016), (-.040, .017)], .004), .0046, "Gunmetal", B_["turret"], .0008, 2)
    rod = lambda n_, M_, p, w_, r_, b_, mt="Titanium": lathe(n_, Matrix(M_) @ Matrix.Translation(p) @ Matrix.Rotation(math.pi / 2, 4, "Y"), [(0, -w_), (r_ * .85, -w_), (r_, -w_ + .0008), (r_, w_ - .0008), (r_ * .85, w_), (0, w_)], mt, b_, 28)
    rod(f"Arm_{L}_Pin_Spring", TT, (0, 0, A.SPR_A), .0128, .0034, B_["turret"]); rod(f"Arm_{L}_Axle", U, (0, 0, 0), .0140, .0090, B_["upper"])
    # upper arm: frame plates, covers in two pieces with a slanted joint, a bridge in the middle
    for s in (1, -1):
        slab(f"Arm_{L}_Upper_Frame{s}", side(UU, s, .0135), round_end(0, .0265, 90, 270) + [(.05, -.0195), (.125, -.0165), (.21, -.0165), (.29, -.0185)] + round_end(LU, .0225, -90, 90) + [(.29, .0200), (.215, .0215), (.10, .0240), (.05, .0262)], .0052, "Gunmetal", B_["upper"], .0008, 2)
        c = round_end(0, .0310, 98, 262) + [(.042, -.0245), (.078, -.0150), (.150, -.0140), (.186, -.0195), (.2075, -.0195), (.2310, .0212), (.165, .0285), (.070, .0322), (.030, .0318)]; slab(f"Arm_{L}_Upper_Cover{s}", side(UU, s, .0190), c, .0078, "Shell_Black", B_["upper"], .0022, 3)
        c = fillet([(.052, -.0085), (.165, -.0060), (.186, -.0125), (.2000, -.0125), (.2165, .0160), (.150, .0215), (.066, .0240), (.052, .0190)], .0045); slab(f"Arm_{L}_Upper_Panel{s}", side(UU, s, .0262), c, .0020, "Shell_Black", B_["upper"], .0007, 2)
        c = [(.2210, -.0192), (.2445, .0215), (.290, .0218)] + round_end(LU, .0262, 78, -78) + [(.300, -.0205), (.262, -.0165), (.245, -.0192)]; slab(f"Arm_{L}_Upper_Elbow{s}", side(UU, s, .0190), c, .0066, "Shell_Black", B_["upper"], .0020, 3)
        slab(f"Arm_{L}_Upper_Line{s}", side(UU, s, .0187), [(.2105, -.0185), (.2180, -.0185), (.2412, .0212), (.2338, .0212)], .0016, "Violet_Anodised", B_["upper"], .0003, 1)
        disc(f"Arm_{L}_Shoulder{s}", UU, s, .0262, .0235, B_["upper"]); disc(f"Arm_{L}_Elbow{s}", UU @ Matrix.Translation((0, 0, LU)), s, .0250, .0195, B_["upper"])
        for i, (z_, y_) in enumerate(((.060, .0165), (.190, -.0068), (.150, .0150))): screw(f"Arm_{L}_Upper_Screw{s}{i}", UU @ V((s * .0283, y_, z_)), UU.to_3x3() @ V((s, 0, 0)), B_["upper"], .0021)
    bx = lambda n_, M_, z0, z1, y0, y1, w_, mt, b_, bv=.0015: slab(n_, Matrix(M_) @ Matrix.Translation((0, 0, z0)), [(-w_, y0), (w_, y0), (w_, y1), (-w_, y1)], z1 - z0, mt, b_, bv, 2)
    bx(f"Arm_{L}_Bridge", UU, .124, .200, -.0130, .0190, .0140, "Gunmetal", B_["upper"], .0025)
    for i in range(7): bx(f"Arm_{L}_Bridge_Fin{i}", UU, .133 + i * .0085, .137 + i * .0085, .0180, .0232, .0100, "Black_Matt", B_["upper"], .0006)                     # cooling fins of the amplifier in the bridge
    cylinder(f"Arm_{L}_Balance", sp["sprA"], sp["sprB"], rs, (f"arm_{L}_sprA", f"arm_{L}_sprB"), .0064, .0030); rod(f"Arm_{L}_Pin_B", UU, (0, 0, A.SPR_B), .0135, .0032, B_["upper"])
    coil(f"Arm_{L}_Balance_Spring", sp["sprA"], .0094, .0011, .016, rs - .012, 8.5, "Steel", f"arm_{L}_coil", 8, 22)
    cylinder(f"Arm_{L}_Drive", sp["actA"], sp["actB"], ra, (f"arm_{L}_actA", f"arm_{L}_actB"), .0092, .0044); rod(f"Arm_{L}_Pin_C", UU, (0, .004, LU - A.ACT_B), .0135, .0034, B_["upper"])
    # forearm: cheeks round the elbow, the heel the cylinder pulls on, box frame, covers
    for s in (1, -1):
        slab(f"Arm_{L}_Fore_Cheek{s}", side(FF, s, .0060), fillet([(-A.HEEL - .008, -.0070), (-.020, -.0125), (0, -.0200), (.030, -.0170), (.066, -.0165), (.066, .0165), (.030, .0170), (0, .0200), (-.020, .0125), (-A.HEEL - .008, .0070)], .0065), .0066, "Gunmetal", B_["fore"], .0010, 2)
        c = [(.0560, -.0175), (.0740, -.0222), (.128, -.0215), (.158, -.0165), (.182, -.0165), (.182, .0195), (.120, .0262), (.0790, .0262), (.0560 , .0130)]; slab(f"Arm_{L}_Fore_Cover{s}", side(FF, s, .0165), fillet(c, .004), .0078, "Shell_Black", B_["fore"], .0022, 3)
        c = fillet([(.0740, -.0135), (.125, -.0135), (.1385, .0100), (.1150, .0180), (.0840, .0180), (.0740, .0080)], .0035); slab(f"Arm_{L}_Fore_Panel{s}", side(FF, s, .0237), c, .0018, "Shell_Black", B_["fore"], .0006, 2); slab(f"Arm_{L}_Fore_Line{s}", side(FF, s, .0238), [(.1420, -.0135), (.1450, -.0135), (.1585, .0100), (.1555, .0100)], .0009, "Violet_Anodised", B_["fore"], .0002, 1)
        for i, (z_, y_) in enumerate(((.170, .0125), (.170, -.0105), (.0815, .0125))): screw(f"Arm_{L}_Fore_Screw{s}{i}", FF @ V((s * (.0243 if i < 2 else .0257), y_, z_)), FF.to_3x3() @ V((s, 0, 0)), B_["fore"], .0019)
    rod(f"Arm_{L}_Pin_Heel", FF, (0, 0, -A.HEEL), .0128, .0032, B_["fore"]); bx(f"Arm_{L}_Fore_Box", FF, .050, .188, -.0170, .0190, .0168, "Gunmetal", B_["fore"], .0030); bx(f"Arm_{L}_Fore_Top", FF, .084, .164, .0180, .0245, .0115, "Black_Matt", B_["fore"], .0018)
    for i in range(3): bx(f"Arm_{L}_Fore_Slot{i}", FF, .096 + i * .019, .108 + i * .019, .0235, .0254, .0075, "Gunmetal", B_["fore"], .0008)
    lathe(f"Arm_{L}_Roll_Ring", Fm, [(.0150, LF * .530, 0), (.0215, LF * .533, 0), (.0238, LF * .540, 0), (.0238, LF * .552, 1), (.0244, LF * .554, 1), (.0244, LF * .566, 0), (.0238, LF * .568, 0), (.0238, LF * .580, 0), (.0150, LF * .584, 0)], ["Gunmetal", "Glow"], B_["fore"], 56, 25)
    lathe(f"Arm_{L}_Roll_Barrel", Rm, [(0, LF * .588), (.0205, LF * .588), (.0215, LF * .594), (.0215, LF * .66), (.0170, LF * .70), (.0158, LF * .80), (.0170, LF * .87), (.0150, LF * .885), (0, LF * .885)], "Gunmetal", B_["roll"], 48, 25)
    for s in (1, -1):                        # wrist fork, one cover each side
        c = fillet([(LF * .605, -.0125), (LF * .70, -.0145), (LF * .84, -.0105), (LF * .915, -.0130)], .003)[:-3] + round_end(LF, .0168, -118, 118) + fillet([(LF * .915, .0130), (LF * .84, .0105), (LF * .70, .0145), (LF * .605, .0125)], .003)[3:]; slab(f"Arm_{L}_Wrist_Fork{s}", side(Rm, s, .0150), c, .0068, "Shell_Black", B_["roll"], .0018, 3); disc(f"Arm_{L}_Wrist{s}", Rm @ Matrix.Translation((0, 0, LF)), s, .0215, .0132, B_["roll"], False); screw(f"Arm_{L}_Fork_Screw{s}", Rm @ V((s * .0217, 0, LF * .655)), Rm.to_3x3() @ V((s, 0, 0)), B_["roll"], .0021)
    # wrist, tool change
    b_ = B_["hand"]; rod(f"Arm_{L}_Wrist_Hub", Rm, (0, 0, LF), .0142, .0118, b_, "Gunmetal")
    lathe(f"Arm_{L}_Coupling", H_, [(0, .004, 0), (.0105, .004, 0), (.0115, .020, 0), (.0165, .024, 0), (.0190, .028, 0), (.0190, .034, 2), (.0200, .0345, 2), (.0200, .0385, 0), (.0190, .039, 0), (.0190, .045, 0), (.0175, .046, 0), (0, .046, 0)], ["Gunmetal", "Glow", "Violet_Anodised"], b_, 48, 25)
    slab(f"Arm_{L}_Coupling_Tab", H_ @ Matrix.Translation((0, .0185, .0415)) @ Matrix.Rotation(-math.pi / 2, 4, "X"), round_rect(.010, .0052, .002), .0022, "Titanium", b_, .0007)
    if sd > 0:                               # hand: two fingers against a thumb, three pieces each, holding the sample
        c = A.TOOL; lathe(f"Hand_{L}_Palm", H_, [(0, .046, 0), (.0175, .046, 0), (.0195, .050, 0), (.0195, .057, 1), (.0225, .060, 1), (.0225, .068, 0), (.0180, .073, 0), (0, .074, 0)], ["Gunmetal", "Shell_Black"], b_, 48, 25)
        for s in (1, -1):
            J = f"arm_{L}_jaw{'A' if s > 0 else 'B'}"
            for fi, y_ in enumerate((-.0150, .0150) if s > 0 else (0.,)):
                K_ = [(s * .0155, .0685), (s * .0400, .0900), (s * .0385, c - .006), (s * .0215, c + .019)]; wd = .0062 if s > 0 else .0078
                for i, (a_, e_) in enumerate(zip(K_[:-1], K_[1:])):
                    a_, e_ = V(a_), V(e_); d_ = (e_ - a_).normalized(); n_ = V((-d_.y, d_.x)) * (-s); w0, w1 = (.0068, .0058, .0050)[i], (.0056, .0048, .0022)[i]; o = [a_ + n_ * w0 - d_ * .002, a_ - n_ * w0 - d_ * .002, a_ * .35 + e_ * .65 - n_ * (w1 * 1.15), e_ - n_ * w1, e_ + n_ * w1, a_ * .6 + e_ * .4 + n_ * w0]; w_ = wd * (1 - .12 * i)
                    slab(f"Hand_{L}_Finger{J[-1]}{fi}{i}", H_ @ Matrix.Translation((0, y_ - w_, 0)) @ Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), fillet([tuple(p) for p in o], .0022), 2 * w_, "Shell_Black" if i != 1 else "Gunmetal", J, .0010, 2)
                for i, p in enumerate(K_[:3]): lathe(f"Hand_{L}_Knuckle{J[-1]}{fi}{i}", frame(H_ @ V((p[0], y_, p[1])), H_.to_3x3() @ V((0, 1, 0))), [(0, -wd * 1.28, 0), (.0040, -wd * 1.28, 0), (.0056, -wd * 1.2, 1), (.0056, wd * 1.2, 0), (.0040, wd * 1.28, 0), (0, wd * 1.28, 0)], ["Titanium", "Gunmetal"], J, 26, 25)
                p, e_ = V(K_[2]), V(K_[3]); d_ = (e_ - p).normalized(); n_ = V((-d_.y, d_.x)); n_ = n_ if n_.x * s < 0 else -n_; q = [(H_ @ V((v_.x, y_, v_.y)))[:] for v_ in (p + d_ * .009 + n_ * .0042, p + d_ * .016 + n_ * .0036, p + d_ * .025 + n_ * .0026)]; bar(f"Hand_{L}_Pad{J[-1]}{fi}", np.array(q), wd * .72, .0026, np.array(H_.to_3x3() @ V((n_.x, 0, n_.y))), "Elastomer", J, 3., 16)
        C_ = H_ @ Matrix.Translation((0, 0, c + .003)) @ Matrix.Rotation(-math.pi / 2, 4, "X"); G_ = .0160; lathe("Sample_Glass", C_, [(G_ - .0014, -.034), (G_, -.034), (G_, .034), (G_ - .0014, .034)], "Clear", b_, 48); lathe("Sample_Fluid", C_, [(0, -.0335), (G_ - .0018, -.0335), (G_ - .0018, .0165), (G_ - .0024, .0158), (0, .0156)], "Fluid", b_, 40)
        for s in (1, -1): tube(f"Sample_Rail_{s}", np.array([(C_ @ V((0, s * (G_ + .0012), z_)))[:] for z_ in (-.036, -.012, .012, .036)]), .0013, "Titanium", b_, 10, 0)
        for s in (1, -1): lathe(f"Sample_Cap_{s}", C_ @ (Matrix.Identity(4) if s > 0 else Matrix.Rotation(math.pi, 4, "X")), [(0, .0325, 0), (G_ + .0022, .0325, 0), (G_ + .0030, .0335, 0), (G_ + .0030, .0375, 1), (G_ + .0030, .0395, 0), (G_ + .0030, .0425, 0), (G_ + .0014, .0445, 0), (.0070, .0450, 0), (.0062, .0438, 0), (0, .0438, 0)], ["Titanium", "Violet_Anodised"], b_, 48)
    else:                                    # inspection head: objective in a ring light, under it a slender probe
        lathe("Scope_Body", H_, [(0, .046, 0), (.0205, .046, 0), (.0225, .049, 0), (.0225, .053, 4), (.0205, .054, 4), (.0205, .058, 0), (.0225, .059, 0), (.0225, .067, 0), (.0215, .0685, 1), (.0215, .0715, 1), (.0225, .073, 0), (.0225, .080, 0), (.0275, .088, 0), (.0275, .098, 0), (.0262, .1000, 0), (.0245, .1000, 0), (.0238, .0985, 2), (.0190, .0985, 0), (.0182, .1000, 0), (.0170, .1000, 0), (.0160, .0950, 3), (0, .0915, 3)], ["Shell_Black", "Violet_Anodised", "Glow_White", "Lens_Black", "Gunmetal"], b_, 64, 25)
        C_ = H_ @ Matrix.Translation((0, .0335, 0)); lathe("Scope_Probe", C_, [(0, .050, 0), (.0062, .050, 0), (.0078, .053, 0), (.0078, .074, 1), (.0070, .075, 1), (.0070, .079, 0), (.0058, .080, 0), (.0058, .092, 2), (.0042, .094, 2), (.0042, .104, 1), (.0046, .1045, 1), (.0046, .107, 2), (.0026, .109, 2), (.0026, .118, 2), (.0008, .126, 2), (0, .126, 2)], ["Shell_Black", "Violet_Anodised", "Titanium"], b_, 32, 25); bx("Scope_Bracket", H_, .057, .070, .0190, .0300, .0062, "Gunmetal", b_, .0012)
    hose(f"Arm_{L}_HoseE", cur["E"], .0040, [f"arm_{L}_hoseE{i}" for i in range(A.SEG)], (B_["upper"], B_["fore"])); hose(f"Arm_{L}_HoseW", cur["W"], .0034, [f"arm_{L}_hoseW{i}" for i in range(A.SEG)], (B_["fore"], b_))


arm(1); arm(-1)

for o in wear: bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True)
for m in list(bpy.data.materials): m.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[2])); print("PARTS", len(PARTS), "TRIS", sum(len(p.vertices) - 2 for o in PARTS for p in o.data.polygons))
