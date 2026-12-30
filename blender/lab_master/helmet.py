"""The lab master's helmet, modelled after the four pictures given for it (front, back, both sides).   python helmet.py helmet.blend
Skull shell with hexagon foam, blue steel ribs, headphones with aerials, a green eye and a red slit eye, respirator with two canisters, hoses.  Metres.  It takes the place of the head: closed below, carried by a bellows neck that stands in the collar of the suit."""
import json, math, os, sys
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector as V
from mathutils.geometry import delaunay_2d_cdt, intersect_point_line
from PIL import Image, ImageDraw
import shapely
from scipy.spatial import Delaunay, cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import arms as A
from kit import *
from kit import _up
import materials
from shapely.geometry import LineString, box as shbox
import hoses
from photo import tri, tris, at, pp, px, line, flipx
bpy.ops.wm.read_factory_settings(use_empty=True); HD = "head"; rng = np.random.default_rng(4)

# ---- materials
N = 512; y, x = np.mgrid[0:N, 0:N] / N
def hexes(k=6):
    """Hexagon cells: distance to the nearest cell border."""
    u, v = x * k, y * k; best = np.full((2, N, N), 9.)
    for i in range(-1, k + 2):
        for j in range(-1, 2 * k + 2):
            d = np.hypot((u - i - (j % 2) * .5), (v - j * .5) * math.sqrt(3) / 1.0 * 1.0); best = np.sort(np.concatenate([best, d[None]]), 0)[:2]
    return np.clip((best[1] - best[0]) * 11, 0, 1)
def dents(k=11, seed=4):
    """Hammered sheet: a shallow bowl round every blow, soft ridges between; tiles."""
    g = np.random.default_rng(seed); q = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), -1).reshape(-1, 2) + g.uniform(.12, .88, (k * k, 2))) / k; d = np.full((N, N), 9.)
    for a, b in q: dx, dy = np.abs(x - a), np.abs(y - b); d = np.minimum(d, np.minimum(dx, 1 - dx) ** 2 + np.minimum(dy, 1 - dy) ** 2)
    f = np.fft.fft2(np.minimum(d * k * k, .55)); h = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))) * N; return np.real(np.fft.ifft2(f * np.exp(-(h / 42) ** 2)))
def noise(scales, seed=1):
    r = np.random.default_rng(seed); out = 0
    for s, a in scales: f = np.fft.fft2(r.normal(size=(N, N))); q = np.hypot(*np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N))) * N; h = np.real(np.fft.ifft2(f * np.exp(-(q / s) ** 2))); out = out + a * h / h.std()
    return out
def cells(P, uvs, k=6):
    """The same hexagons at any place of an outline: 0 on a border, about 1 in the middle of a cell."""
    U = np.asarray(P, float) * np.asarray(uvs) * k; j0 = np.floor(U[:, 1] * 2); best = np.full((2, len(U)), 9.)
    for dj in range(-2, 4):
        j = j0 + dj; o_ = np.where(j % 2, .5, 0); i0 = np.floor(U[:, 0] - o_)
        for di in (-1, 0, 1, 2): best = np.sort(np.concatenate([best, np.hypot(U[:, 0] - i0 - di - o_, (U[:, 1] - j * .5) * math.sqrt(3))[None]]), 0)[:2]
    return best[1] - best[0]
def cushion(d): a = np.clip(d / .09, 0, 1); return .90 * a * a * (3 - 2 * a) + .10 * np.clip(d, 0, 1)
hc = bpy.data.images.new("Hex_Cells", N, N); hc.colorspace_settings.name = "Non-Color"; q_ = .03 + .97 * np.clip((hexes() - .50) / .36, 0, 1); hc.pixels.foreach_set(np.dstack([q_, q_, q_, np.ones_like(q_)]).astype(np.float32).ravel()); hc.pack()          # grooves are darker than the cushions
ham, gr = height_map("Hammered", dents() * 2.4 + noise(((4, .30), (60, .02))), 2.2), height_map("Cast", noise(((60, .5), (200, .3)), 3), .24)
W = lambda *a, **k: material(*a, **k)
W("H_Skull", "cbd1c6", .36, .50, .10, normal=ham, strength=.28, note="Hammered steel, aged"); W("H_BlueJaw", "252b3b", .36, .35, .15, normal=gr, strength=.12, note="Steel, dark navy paint"); W("H_Blue", "40495e", .36, .45, .15, normal=gr, strength=.12, note="Steel, blue-grey paint"); W("H_Foam", "241c2c", .78, note="Hexagon foam"); W("H_Bronze", "542f2f", .40, .85, normal=gr, strength=.22, note="Bronze, dark"); W("H_RedMid", "8a1408", .65, emit=.24, note="Lamp glass, deep red"); W("H_SlitBack", "2c0809", .6, note="Back of the slit, dark red"); W("H_SlotRim", "636584", .40, .3, .1, note="Steel, edge of the slot"); W("H_SlotFold", "7e5666", .45, .0, .1, note="Resin, fold of the tray"); W("H_LampCone", "8d8987", .42, .3, note="Funnel of the front lamp, bare metal"); W("H_LampFace", "3a3432", .5, .4, normal=gr, strength=.2, note="Cast bezel, warm grey"); W("H_BlueEye", "353c52", .5, .3, .10, normal=gr, strength=.12, note="Steel, dark slate paint, matt"); W("H_BlueEdge", "8b94b2", .32, .55, .15, note="Steel, blue-grey paint, chamfer"); W("H_BlueRim", "535e78", .30, .45, .2, note="Steel, blue-grey paint, funnel"); W("H_Cone", "93a398", .26, .90, note="Polished steel, greenish"); W("H_Purple", "700ca2", .42, 0, .12, normal=gr, strength=.18, note="Purple paint")
W("H_SkullR", "5d5e52", .42, .75, .10, normal=ham, strength=.3, note="Hammered steel, dark"); W("H_Ring", "5c605e", .28, .95, note="Polished steel, dark"); W("H_CrownR", "5c5d4e", .42, .3, .15, normal=gr, strength=.2, note="Crown, olive paint, dark side"); W("H_Crown", "92937c", .42, .3, .15, normal=gr, strength=.2, note="Crown, olive paint"); W("H_Cloth", "c0141c", .8, emit=.42, note="Red cloth"); W("H_Console", "3e4442", .5, .9, note="Satin steel, grey green"); W("H_Bezel", "33452a", .6, note="Inner wall of the display, lit by it"); W("H_Key", "e2e2e0", .30, .2, note="White key"); W("H_Cover", "8f8178", .5, .4, normal=gr, strength=.3, note="Round cover, beige steel"); W("H_Pale", "796d67", .52, .35, normal=gr, strength=.3, note="Pale steel"); W("H_Pleat", "6a1656", .40, 0, .2, normal=gr, strength=.18, note="Dark magenta polymer"); W("H_Pipe", "21110d", .45, .2, note="Rubber hose, brown black"); W("H_BoltLamp", "ff4460", .3, emit=.95, note="Lamp glass in the screws at the back"); W("H_LampHot", "ff7060", .3, emit=.95, note="Lamp glass, centre"); W("H_Lamp", "ff2a52", .3, emit=.95, note="Lamp glass, front"); W("H_Teal", "0c7f84", .4, emit=.3, note="Indicator, teal"); W("H_Rod", "15171b", .42, .3, note="Strap, dark"); W("H_Navy", "0d111c", .32, .3, .2, note="Rubber-coated stop"); W("H_GreenDim", "0a5a05", .5, emit=.25, note="Glow in the eye socket"); W("H_Lip", "5a3d4d", .7, note="Tray of the slit eye, mauve"); W("H_PurpleHex", "6a12a6", .46, 0, .1, note="Purple grip surface"); W("H_Can", "0e0e10", .60, .15, note="Cast housing, matt black"); W("H_Magenta", "a23c8c", .42, 0, .25, normal=gr, strength=.18, note="Magenta polymer"); W("H_HoseM", "8e0a55", .38, 0, .2, note="Silicone hose, magenta"); W("H_HoseR", "cc0f0b", .36, 0, .2, note="Silicone hose, red"); W("H_Braid", "141414", .85, normal=gr, strength=.6, note="Woven black strap"); W("H_Rubber", "0b0b0d", .62, normal=gr, strength=.3, note="Rubber, black"); W("H_Cushion", "0e0d10", .55, note="Leather cushion")
W("H_Gun", "6b6764", .40, .9, normal=gr, strength=.22, note="Gunmetal"); W("H_Dark", "1a191b", .45, .6, note="Cast alloy, dark"); W("H_Steel", "71767a", .36, .95, normal=gr, strength=.15, note="Drawn steel arm"); W("H_Rose", "b2386f", .42, 0, .25, note="Rose polymer"); W("H_Piping", "17111f", .75, note="Sewn edge of the foam"); W("H_LampMid", "ff4460", .3, emit=.95, note="Lamp glass, between"); W("H_Chrome", "b9bcba", .24, .95, note="Polished steel"); W("H_BlueTab", "1a5cc0", .62, 0, .0, note="Blue polymer"); W("H_Black2", "0c0c0f", .22, 0, .5, note="Rubber sleeve, glossy"); W("H_Chin", "8c50b4", .42, 0, .25, normal=gr, strength=.18, note="Magenta polymer, chin plates"); W("H_MaskShell", "09090b", .74, normal=gr, strength=.3, note="Rubber, black, matt"); W("H_Grime", "9b9893", .8, note="Dirt on the label"); W("H_Label", "c4c2be", .6, note="Label, grubby"); W("H_Print", "8e8c8a", .55, note="Print, dull white"); W("H_White", "d6d4d2", .55, note="Print, white"); W("H_Grey", "cbc6ce", .5, note="Print, grey"); W("H_Black", "010101", .6, note="Opening")
W("H_GreenEye", "14e01c", .55, emit=1.0, note="Light guide of the round eye, green"); W("H_Green", "54f500", .6, emit=.95, note="Light guide, green"); W("H_GreenDot", "2cf000", .6, emit=.95, note="Small light on the ear cup"); W("H_Red", "ff0a04", .3, emit=.8, note="Light guide, red"); W("H_RedEye", "ff1018", .8, emit=1.0, note="Light guide of the slit eye, red"); W("H_RedDim", "8c100c", .25, emit=.4, coat=1., note="Lamp glass, red"); W("H_Pink", "ff0a55", .40, emit=.95, note="Light band, pink"); W("H_Cord", "ee004c", .45, emit=.65, note="Cord, pink"); W("H_Eye", "101a36", .40, .45, .2, note="Eye dome, dark glass")
for k_ in ("H_Foam", "H_PurpleHex"):
    m = bpy.data.materials[k_]; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); i_ = nt.nodes.new("ShaderNodeTexImage"); i_.image = hc; x_ = nt.nodes.new("ShaderNodeMix"); x_.data_type = "RGBA"; x_.blend_type = "MULTIPLY"; x_.inputs[0].default_value = 1.; x_.inputs[6].default_value = b.inputs["Base Color"].default_value; nt.links.new(i_.outputs[0], x_.inputs[7]); nt.links.new(x_.outputs[2], b.inputs["Base Color"])
[materials.apply(m) for m in bpy.data.materials]          # metal, gloss, index of refraction, coat, sheen: materials.py
LOGO = json.load(open(os.path.join(HERE, "..", "radio_pack", "logo_outline.json"))); BOLT = [c for c in LOGO if np.mean([p[1] for p in c]) > -.12]; LET = [c for c in LOGO if c not in BOLT]
def screen(name, draw, cell=6):
    """A liquid crystal display.  A backlight shines evenly through rows of cells; each cell is a red, a green and a blue window between black wires, opened as far as the picture asks.
    Closed cells still let a little light through, a bit more towards the edges where the lamps sit.  In front of it all: smooth glass over a nearly black panel."""
    n = 2040; im = Image.new("RGB", (512, 512), (0, 0, 0)); d = ImageDraw.Draw(im); draw(d); c = n // cell; a = np.asarray(im.resize((n, n), Image.LANCZOS).resize((c, c), Image.BOX), np.float32) / 255
    y_, x_ = np.mgrid[0:c, 0:c] / (c - 1.) * 2 - 1; leak = .016 + .020 * np.maximum(abs(x_), abs(y_)) ** 6; a = np.maximum(a, leak[..., None] * np.array((.62, 1., .52)))
    a[1::2] *= .70; px = np.repeat(np.repeat(a, cell, 0), cell, 1); j, i = np.mgrid[0:n, 0:n]; u, w = i % cell, j % cell; mask = np.stack([np.where(u // 2 == k, 1., .30) for k in range(3)], -1) * np.where((u == cell - 1) | (w >= cell - 1), .10, 1.)[..., None]
    lit = np.clip(px * mask * 1.55, 0, 1); off = np.array((.0105, .0125, .0115)) * np.where((u == cell - 1) | (w >= cell - 1), .55, 1.)[..., None] * np.where((j // cell) % 2, .62, 1.12)[..., None]
    m = W(name, "101410", .16, note="Liquid crystal display"); nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED")
    for what, e, sock in (("Panel", off, "Base Color"), ("Light", lit, "Emission Color")):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.new(name + "_" + what, n, n); nt.links.new(t.outputs[0], b.inputs[sock]); e = np.where(e < .0031308, e * 12.92, 1.055 * np.maximum(e, 1e-9) ** (1 / 2.4) - .055) if what == "Panel" else e; t.image.pixels.foreach_set(np.dstack([e[::-1], np.ones((n, n))]).astype(np.float32).ravel()); t.image.pack()
    b.inputs["Emission Strength"].default_value = 2.1
G_ = (90, 255, 30)
def low(d):          # what the lower display shows, read off the front picture
    at_ = lambda P_: [((x_ - 438) * 3.82, (y_ - 452) * 4.49) for x_, y_ in P_]; bolt_ = at_([(483, 489), (535, 503), (538, 500), (530, 492), (553, 499), (551, 509), (540, 515), (539, 523), (537, 523)]); d.polygon(bolt_, fill=(70, 215, 26)); lo_ = min(q[0] for q in bolt_)
    m_ = Image.new("L", (512, 512), 0); ImageDraw.Draw(m_).polygon(bolt_, fill=255); [d.line((q, 0, q, 511), fill=(48, 150, 22)) for q in range(0)]; s_ = Image.new("RGB", (512, 512), G_); e_ = ImageDraw.Draw(s_); [e_.line((q, 0, q, 511), fill=(52, 168, 22), width=2) for q in range(0, 512, 7)]; d._image.paste(s_, (0, 0), m_); d.line([(a - 6, b + 8) for a, b in (bolt_[0], bolt_[-1])], fill=G_, width=3)
    for y_, x0, x1 in ((79, 88, 197), (101, 90, 143)): [d.rectangle((k + 1.5 * i, y_ - 5 + 1.5 * j, k + 1.5 * i + 1, y_ - 5 + 1.5 * j + 1), fill=G_) for n_, k in enumerate(range(x0, x1, 7)) for j in range(6) for i in range(4) if ((0x9F99F9, 0xE8E88F, 0x699996, 0xF4444F, 0xF88E88, 0x9BD999, 0xE99E9E)[(n_ * 5 + y_) % 7] >> (23 - j * 4 - i)) & 1]
    d.line((92, 123, 199, 123, 216, 153), fill=(70, 190, 34), width=2); [d.rectangle((k, y_, k + 7, y_ + 3), fill=(60, 180, 30)) for y_ in (398, 478) for k in range(255, 400, 11)]
def high(d):
    d.rectangle((0, 0, 511, 407), fill=(58, 92, 24)); d.rectangle((26, 56, 108, 400), fill=(0, 0, 0)); [d.rectangle((118, k, 123, k + 7), fill=(120, 190, 50)) for k in range(58, 396, 14)]
    d.rectangle((134, 56, 505, 400), fill=(0, 0, 0)); d.rectangle((410, 60, 500, 340), fill=(52, 56, 46)); [d.line((410, 84 + 46 * q, 500, 84 + 46 * q), fill=(0, 0, 0), width=9) for q in range(6)]; [d.rectangle((452, 62 + 24 * q, 460, 79 + 24 * q), fill=(225, 245, 215)) for q in range(11)]; d.rectangle((440, 350, 476, 392), fill=(235, 238, 232))
screen("H_Screen_Low", low); screen("H_Screen_High", high)

# ---- the skull: everything else is placed on it
C, RX, RY, RT, RB, PW = V((0, .008, 1.530)), .141, .146, .128, .178, 2.6          # fuller than an ellipsoid: broad temples, high forehead
def grad(p): rz = RT if p.z > 0 else RB; return V([math.copysign((abs(c) / q) ** (PW - 1) / q, c) for c, q in zip(p, (RX, RY, rz))])
def sk(a, e, off=0.):
    """a = turn from the front to the wearer's left, e = height angle (radians)."""
    rz = RT if e > 0 else RB; u = (math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)); k = sum(abs(c) ** PW for c in u) ** (-1 / PW); p = V((RX * u[0] * k, RY * u[1] * k, rz * u[2] * k)); n = grad(p).normalized(); return C + p + n * off, n
def hit(o, d):
    """Where a line meets the skull from outside, with the normal there."""
    o, d = V(o) - C, V(d).normalized(); x = o + d * (-o.dot(d) - .6)
    for _ in range(60):
        rz = RT if x.z > 0 else RB; h = ((abs(x.x) / RX) ** PW + (abs(x.y) / RY) ** PW + (abs(x.z) / rz) ** PW) ** (1 / PW); m = grad(x) * h ** (1 - PW) @ d
        if m >= -.02:                         # just past the edge as seen from there: the nearest place on the rim
            f_ = lambda q: ((abs(q.x) / RX) ** PW + (abs(q.y) / RY) ** PW + (abs(q.z) / (RT if q.z > 0 else RB)) ** PW) ** (1 / PW); a_, b_ = -.3, .3; x0 = o + d * -o.dot(d)
            for _ in range(50):
                c_, e_ = a_ + (b_ - a_) * .382, a_ + (b_ - a_) * .618
                if f_(x0 + d * c_) < f_(x0 + d * e_): b_ = e_
                else: a_ = c_
            x = x0 + d * a_; h = f_(x)
            if h > 1.30: raise ValueError(f"misses the skull {h:.2f}")
            x = x / h; break
        x = x - d * ((h - 1) / m)
        if abs(h - 1) < 1e-7: break
    return C + x, grad(x).normalized()
FRONT = lambda x_, z_: hit((x_, -1, z_), (0, 1, 0)); BACK = lambda x_, z_: hit((x_, 1, z_), (0, -1, 0)); SIDE = lambda s: (lambda y_, z_: hit((s, y_, z_), (-s, 0, 0))); TOP = lambda x_, y_: hit((x_, y_, 3), (0, 0, -1))
def on(n, up=(0, 0, 1), p=(0, 0, 0)):
    n = V(n).normalized(); return frame(p, n, V(up).cross(n))
def _in(q, P_): return sum(((a.y > q.y) != (b.y > q.y)) and q.x < (b.x - a.x) * (q.y - a.y) / (b.y - a.y) + a.x for a, b in zip(P_, P_[1:] + P_[:1])) % 2 == 1
def wrap(name, ray, loops, off, th, mat, bevel=.0012, step=.007, uvs=12.):
    """Plate that follows the skull: outline(s) in the plane the rays start from, holes as further loops."""
    loops = [[V(p) for p in l] for l in (loops if hasattr(loops[0][0], "__len__") else [loops])]; P_, E_ = [], []
    for l in loops: k = len(P_); P_ += l; E_ += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
    lo, hi = np.min([p[:] for p in P_], 0), np.max([p[:] for p in P_], 0); ins = lambda q: sum(_in(q, l) for l in loops) % 2; g = [V((a, b)) for a in np.arange(lo[0], hi[0], step) for b in np.arange(lo[1], hi[1], step)]; g = [q for q in g if ins(q) and min((intersect_point_line(q, P_[a], P_[b])[0] - q).length for a, b in E_) > step * .4]
    q, _, T, *_ = delaunay_2d_cdt(P_ + g, E_, [], 0, 1e-7); T = [t for t in T if ins((q[t[0]] + q[t[1]] + q[t[2]]) / 3)]; n = len(q); h = [ray(p.x, p.y) for p in q]; ed = {}
    for t in T:
        for i in range(3): e = tuple(sorted((t[i], t[(i + 1) % 3]))); ed[e] = ed.get(e, 0) + 1
    return part(name, [p + m * (off + th) for p, m in h] + [p + m * off for p, m in h], [tuple(t) for t in T] + [tuple(n + i for i in t[::-1]) for t in T] + [(a, b, b + n, a + n) for (a, b), c in ed.items() if c == 1], mat, HD, [(p.x * uvs, p.y * uvs) for p in q] * 2, 40, bevel, 2)
def fil(P_, r=.004):
    P_ = [V(p) for p in P_]; n = len(P_); out = []
    for i in range(n):
        a, p, b = P_[i - 1], P_[i], P_[(i + 1) % n]; u, w = a - p, b - p; k = min(r, u.length * .48, w.length * .48); u.normalize(); w.normalize(); out += [tuple((p + u * k) * (1 - t) ** 2 + p * 2 * t * (1 - t) + (p + w * k) * t * t) for t in (0, .25, .5, .75, 1)]
    return out
def mir(P_, s): P_ = [(s * a, b) for a, b in P_]; return P_ if s > 0 else P_[::-1]
def strip(name, t0, t1, mid, hw, off, th, mat, n=60, cross=False, uvs=12., round_=.35):
    """Band over the skull: from the front over the crown to the back (angle t), or from ear to ear (cross); mid(u), hw(u) = sideways place and half width."""
    O = [(-1, 0), (-1, 1 - round_), (-1 + .06, 1), (-.5, 1.06), (0, 1.08), (.5, 1.06), (1 - .06, 1), (1, 1 - round_), (1, 0), (.5, -.02), (0, -.02), (-.5, -.02)]; v, uv = [], []
    for i in range(n + 1):
        u = i / n; t = math.radians(t0 + (t1 - t0) * u)
        for a, h in O:
            w = mid(u) + a * hw(u); R, r = (RY, RX) if not cross else (RX, RY); k = math.sqrt(max(.0, 1 - (w / r) ** 2)); rz = RT if math.sin(t) > 0 else RB; p = (V((w, -RY * k * math.cos(t), rz * k * math.sin(t))) if not cross else V((RX * k * math.cos(t), w, rz * k * math.sin(t)))); m = V((p.x / RX ** 2, p.y / RY ** 2, p.z / rz ** 2)).normalized(); v.append(C + p + m * (off + th * h)); uv.append((w * uvs, math.radians(t0 + (t1 - t0) * u) * .15 * uvs))
    k = len(O); return part(name, v, [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(n) for i in range(k)] + [tuple(range(k)), tuple(n * k + i for i in range(k))], mat, HD, uv, 40)
DG = math.radians(1) * .15          # one degree over the crown, in metres
def OVER(w, s_):
    """Rolled out from the front over the crown to the back: sideways place, way (metres)."""
    t = s_ / .15; k = max(0, 1 - (abs(w) / RX) ** PW) ** (1 / PW) * (abs(math.cos(t)) ** PW + abs(math.sin(t)) ** PW) ** (-1 / PW); rz = RT if math.sin(t) > 0 else RB; p = V((w, -RY * k * math.cos(t), rz * k * math.sin(t))); return C + p, grad(p).normalized()
def ACROSS(w, s_):
    """The same from ear to ear."""
    t = s_ / .15; k = max(0, 1 - (abs(w) / RY) ** PW) ** (1 / PW) * (abs(math.cos(t)) ** PW + abs(math.sin(t)) ** PW) ** (-1 / PW); rz = RT if math.sin(t) > 0 else RB; p = V((RX * k * math.cos(t), w, rz * k * math.sin(t))); return C + p, grad(p).normalized()
def aim(s, a, e, lean=0.):
    """Seen square on at one place of the skull: u = outwards, v = towards the crown (metres).  Hardly any distortion within a hand's breadth."""
    p, n = sk(s * math.radians(a), math.radians(e)); t = V((1, 0, 0)).cross(n).normalized(); t = t if t.z > 0 else -t; x_ = t.cross(n).normalized(); x_ = x_ if x_.x * s > 0 else -x_; t, x_ = t * math.cos(lean) + x_ * math.sin(lean), x_ * math.cos(lean) - t * math.sin(lean); return lambda u, v_: hit(p + x_ * u + t * v_ + n * .12, -n)
def trace(view, h=0., flip=False):
    """Outlines read off a picture, laid on the skull; h = height of the part, so that its top is what lines up with the picture.  flip: for the other side of the head."""
    def ray(u, w):
        o, d = line(view, *px(u, w)); n = V()
        for _ in range(3 if h else 1): p, n = hit(o - n * h, d)
        return (flipx(p), flipx(n)) if flip else (p, n)
    return ray
def onplane(view, p0_, n_, flip=False):
    """The same on a flat face through p0_."""
    p0_, n_ = V(p0_), V(n_).normalized()
    def ray(u, w): o, d = line(view, *px(u, w)); q = o + d * ((p0_ - o).dot(n_) / d.dot(n_)); return (flipx(q), flipx(n_)) if flip else (q, n_)
    return ray
def spot(view, x, y, flip=False, h=0.): return trace(view, h, flip)((x - 478) / 2150., (544 - y) / 2150.)
def plane(M): M = Matrix(M); n = (M.to_3x3() @ V((0, 0, 1))).normalized(); return lambda a, b: (M @ V((a, b, 0)), n)
def relief(name, ray, outline, th, mat, r=.003, feats=(), step=.002, off=0., skirt=.004, uvs=12., back=False, mats=None, hexa=0., lean=None):
    """Solid moulding on a surface: height th, edge rounded with radius r.  feats = (outline, height change, width of the slope[, material]) for grooves, steps and recesses.  Real shape, not a map.  lean(b): slope of the rows of hexagons at height b."""
    warp = (lambda Q: np.c_[Q[:, 0], Q[:, 1] + lean(Q[:, 1]) * Q[:, 0]]) if lean else (lambda Q: Q)
    def unwarp(Q):
        b = Q[:, 1].copy()
        for _ in range(8 if lean else 0): b = Q[:, 1] - lean(b) * Q[:, 0]
        return np.c_[Q[:, 0], b]
    F = shapely.Polygon(outline).buffer(0); r = min(r, th * .95); layers, tol = [], []
    def ringpts(g, h):
        out = []
        for q in getattr(g, "geoms", [g]):
            if q.is_empty: continue
            l = q.exterior; m = max(8, int(math.ceil(l.length / h))); out.append(np.array([l.interpolate(i / m, normalized=True).coords[0] for i in range(m)]))
        return out
    fine_ = max(.0006, min(step * .8, r * .38)); edge = max(ringpts(F, fine_), key=len); layers.append(edge); tol.append(0)
    for d in (.13, .42, 1.): q = ringpts(F.buffer(-r * d), fine_ * (1 + d)); layers += q; tol += [min(fine_ * .55, r * .11)] * len(q)
    G = [(shapely.Polygon(f[0]).buffer(0), f[1], f[2], f[3] if len(f) > 3 else 0) for f in feats]
    for g, dz, w, _ in G:
        nl = 4 + min(8, int(abs(dz) / .0012)); sp_ = max(.0004, min(step * .6, w * .6))
        for d in np.linspace(0, .98, nl): q = ringpts(g.buffer(-w * d), sp_); layers += q; tol += [w * .6 / (nl - 1)] * len(q)
    lo, hi = edge.min(0), edge.max(0)
    if hexa:
        k_ = np.asarray(uvs) * 6; I_, J_ = np.meshgrid(np.arange(math.floor(lo[0] * k_[0]) - 1, hi[0] * k_[0] + 2), np.arange(math.floor((lo[1] - .025) * k_[1] * 2) - 1, (hi[1] + .025) * k_[1] * 2 + 2)); cx, cy = (I_ + (J_ % 2) * .5).ravel(), J_.ravel() * .5; a_ = np.radians(np.arange(30, 391, 60)); H6 = np.c_[np.cos(a_), np.sin(a_) / math.sqrt(3)] / math.sqrt(3); H6 = np.concatenate([H6[i] + (H6[i + 1] - H6[i]) * np.arange(5)[:, None] / 5 for i in range(6)])
        for f_ in (1., .86): layers.append(unwarp(((np.c_[cx, cy][:, None] + H6[None] * f_) / k_).reshape(-1, 2))); tol.append(.00030)
    st = step * 1.7; gx = [(a + (j % 2) * st / 2, b) for j, b in enumerate(np.arange(lo[1], hi[1], st * .87)) for a in np.arange(lo[0], hi[0] + st, st)]; layers.append(np.array(gx).reshape(-1, 2)); tol.append(step * .75)
    P_, lim = edge, [0]                          # thin out: earlier layers win
    for i, l in enumerate(layers[1:]):
        l = l[shapely.contains_xy(F.buffer(-r * .05), l[:, 0], l[:, 1])]
        if len(l) and hexa and i >= len(layers) - 4: l = l[np.unique(np.round(l / .0002), axis=0, return_index=True)[1]]
        if len(l): d = cKDTree(P_).query(l)[0]; P_ = np.concatenate([P_, l[d > tol[i + 1]]])
    T = Delaunay(P_).simplices; c = P_[T].mean(1); T = T[shapely.contains_xy(F, c[:, 0], c[:, 1])]; q0, q1, q2 = P_[T[:, 0]], P_[T[:, 1]], P_[T[:, 2]]; T = T[abs((q1[:, 0] - q0[:, 0]) * (q2[:, 1] - q0[:, 1]) - (q1[:, 1] - q0[:, 1]) * (q2[:, 0] - q0[:, 0])) > 1e-11]
    def height(Q):
        pt = shapely.points(Q); d = np.where(shapely.contains(F, pt), shapely.distance(F.exterior, pt), 0); x_ = np.clip(d / r, 0, 1); H = th - r + r * np.sqrt(np.clip(1 - (1 - x_) ** 2, 0, 1))
        for g, dz, w, _ in G: e = np.where(shapely.contains(g, pt), shapely.distance(g.boundary, pt), 0); e = np.clip(e / w, 0, 1); H = H + dz * e * e * (3 - 2 * e)
        if hexa: H = H - hexa * (1 - cushion(cells(warp(Q), uvs))) * np.clip(x_ * 1.6, 0, 1)
        return H
    H = height(P_); h_ = 1.2e-4; H[:len(edge)] = th - r
    R_ = [ray(float(a), float(b)) for a, b in P_]; n = len(P_); m = len(edge); v = [p + q * float(off + h) for (p, q), h in zip(R_, H)] + [p + q * (off - skirt) for p, q in (R_ if back else R_[:m])]; f = [tuple(t) for t in T] + [(i, (i + 1) % m, n + (i + 1) % m, n + i) for i in range(m)] + ([tuple(n + i for i in t[::-1]) for t in T] if back else [])
    ms = mats or (list(mat) if isinstance(mat, (list, tuple)) else [mat]); out_ = np.roll(edge, -1, 0) - np.roll(edge, 1, 0); out_ = np.c_[out_[:, 1], -out_[:, 0]] / np.maximum(np.linalg.norm(out_, axis=1), 1e-9)[:, None]; out_ *= 1 if shapely.LinearRing(edge).is_ccw else -1; low_ = P_.copy() if back else edge.copy(); low_[:m] += out_ * (th + skirt); uv = warp(np.r_[P_, low_]) * np.asarray(uvs); o = part(name, v, f, ms, HD, uv, 38); c = P_[T].mean(1); mi = np.zeros(len(f), int)
    for g, dz, w, k in G:
        if k: mi[:len(T)][shapely.contains_xy(g.buffer(-w * .5), c[:, 0], c[:, 1])] = k
    p0_, n0_ = np.array([p[:] for p, _ in R_]), np.array([q[:] for _, q in R_]); far = 4e-4
    def slope(i):
        e = np.zeros(2); e[i] = far; out = []
        for (a, b), p in zip(P_, p0_):
            try: out.append(np.array(ray(float(a + e[0]), float(b + e[1]))[0]) - p)
            except ValueError: out.append(p - np.array(ray(float(a - e[0]), float(b - e[1]))[0]))
        e = np.zeros(2); e[i] = h_; return np.array(out) / far + n0_ * ((height(P_ + e) - height(P_ - e)) / (2 * h_))[:, None]
    N_ = np.cross(slope(0), slope(1)); N_ *= np.sign((N_ * n0_).sum(1))[:, None]; N_ /= np.linalg.norm(N_, axis=1)[:, None]; me = o.data; vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi); lp = np.repeat(np.arange(len(me.polygons)), [len(p.vertices) for p in me.polygons])
    q = o.data.polygons[int(np.argmax(shapely.distance(F.exterior, shapely.points(P_[T].mean(1)))))]
    if q.normal.dot(ray(*map(float, P_[list(T[q.index])].mean(0)))[1]) < 0: o.data.flip_normals()
    cn = np.empty(len(me.loops) * 3, np.float32); me.loops.foreach_get("normal", cn); cn = cn.reshape(-1, 3); me.loops.foreach_get("vertex_index", vi); top = lp < len(T); cn[top] = N_[vi[top]]; me.normals_split_custom_set(cn.tolist())
    if mi.any(): o.data.polygons.foreach_set("material_index", mi)
    return o
def flat(name, M, loops, h, mat):
    """Print: filled outlines, a hair above the surface."""
    P_, E_ = [], []
    for l in loops: k = len(P_); P_ += [V(p) for p in l]; E_ += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]
    L_ = [[V(p) for p in l] for l in loops]
    if callable(M): lo, hi = np.min([p[:] for p in P_], 0), np.max([p[:] for p in P_], 0); P_ = P_ + [V((a, b)) for a in np.linspace(lo[0], hi[0], 26)[1:-1] for b in np.linspace(lo[1], hi[1], 12)[1:-1] if sum(_in(V((a, b)), l) for l in L_) % 2]          # enough points to follow a curved surface
    q, _, T, *_ = delaunay_2d_cdt(P_, E_, [], 0, 1e-8); T = [t for t in T if sum(_in((q[t[0]] + q[t[1]] + q[t[2]]) / 3, l) for l in L_) % 2]; f = M if callable(M) else (lambda a, b: Matrix(M) @ V((a, b, h))); return part(name, [f(p.x, p.y) for p in q], [tuple(t) for t in T], mat, HD)
def letters(loops, w): P_ = np.concatenate([np.array(c) for c in loops]); lo, hi = P_.min(0), P_.max(0); k = w / (hi[0] - lo[0]); return [[tuple((np.array(p) - (lo + hi) / 2) * k) for p in c] for c in loops]
NAME = {"R": [[(0, 0), (0, 1), (1.30, 1), (1.42, .97), (1.50, .88), (1.50, .50), (1.46, .42), (1.36, .37), (1.48, .33), (1.54, .24), (1.54, 0), (1.12, 0), (1.12, .16), (1.08, .22), (1.0, .24), (.41, .24), (.41, 0)], [(.41, .49), (.41, .76), (1.02, .76), (1.09, .73), (1.09, .52), (1.02, .49)]],
        "T": [[(0, 1), (1.45, 1), (1.45, .75), (.94, .75), (.94, 0), (.52, 0), (.52, .75), (0, .75)]], "F": [[(0, 0), (0, 1), (1.47, 1), (1.47, .76), (.42, .76), (.42, .61), (1.20, .61), (1.20, .37), (.42, .37), (.42, 0)]],
        "K": [[(0, 0), (0, 1), (.42, 1), (.42, .64), (.50, .64), (.98, 1), (1.52, 1), (.88, .52), (1.55, 0), (1.0, 0), (.50, .40), (.42, .40), (.42, 0)]]}
def aerial_name(w, high, lean):
    """RTFKT as printed on the aerials; high and lean: how the picture foreshortens it."""
    return [[((x_ + p[0] - 4.04 - (p[1] - .5) * lean * high) * w / 8.08, (p[1] - .5) * high * w / 8.08) for p in c] for ch, x_ in zip("RTFKT", (0, 1.82, 3.38, 5.10, 6.63)) for c in NAME[ch]]
def word(txt, w, bold=0., font=None):
    c = bpy.data.curves.new("t", "FONT"); c.body = txt; font = font and next((p for p in font if os.path.exists(p)), None); c.font = bpy.data.fonts.load(font, check_existing=True) if font else c.font; o = bpy.data.objects.new("t", c); bpy.context.scene.collection.objects.link(o); c.fill_mode = "NONE"; c.offset = bold; c.resolution_u = 3; bpy.context.view_layer.update(); me = o.to_mesh(); adj = {}
    for e in me.edges: a, b = e.vertices; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen, L_ = set(), []
    for s in adj:
        if s in seen: continue
        l, p, prev = [], s, None
        while p not in seen: seen.add(p); l.append(tuple(me.vertices[p].co[:2])); nx = [q for q in adj[p] if q != prev and q not in seen]; prev = p; p = nx[0] if nx else s
        if len(l) > 2: L_.append(l)
    bpy.data.objects.remove(o); return letters(L_, w)
def hull(name, pts, mat, bevel=.0004):
    """One solid round a set of places, its edges broken."""
    bm = bmesh.new(); [bm.verts.new(q) for q in pts]; g = bmesh.ops.convex_hull(bm, input=bm.verts[:]); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bmesh.ops.dissolve_limit(bm, angle_limit=.03, verts=bm.verts[:], edges=bm.edges[:]); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=.5, affect="EDGES", clamp_overlap=True); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.verts.index_update()
    v, f = [tuple(q.co) for q in bm.verts], [tuple(q.index for q in h.verts) for h in bm.faces]; bm.free(); return part(name, v, f, mat, HD, None, 35)
def plug(name, p, d, r, h, mats=("H_Gun", "H_Dark")):
    """Turned socket a hose goes into."""
    return lathe(name, frame(p, d), [(r * 1.5, -.004, 0), (r * 1.45, .001, 0), (r * 1.2, .0025, 0), (r * 1.06, h * .30, 0), (r * 1.0, h * .34, 1), (r * 1.0, h * .42, 1), (r * 1.10, h * .46, 0), (r * 1.10, h * .64, 0), (r * 1.0, h * .68, 1), (r * 1.0, h * .74, 1), (r * 1.12, h * .78, 0), (r * 1.12, h * .97, 0), (r * 1.05, h, 0), (r * .80, h, 0), (r * .78, h * .8, 1), (0, h * .8, 1)], list(mats), HD, 40, 25)
def port(name, p, d, r, h, foot=.010, mats=("H_Gun", "H_Dark"), k=1.45):
    """Tall socket standing on a flared foot."""
    return lathe(name, frame(p, d), [(r * k, -foot, 0), (r * k, .0010, 0), (r * (k - .03), .0018, 0), (r * (1.10 + (k - 1.10) * .55), .0030, 0), (r * 1.13, .0054, 0), (r * 1.08, .0080, 0), (r * 1.06, .0110, 0), (r * 1.06, h * .57, 0), (r * 1.01, h * .575, 1), (r * 1.01, h * .61, 1), (r * 1.06, h * .615, 0), (r * 1.06, h * .74, 0), (r * 1.01, h * .745, 1), (r * 1.01, h * .775, 1), (r * 1.08, h * .78, 0), (r * 1.08, h * .97, 0), (r * 1.04, h, 0), (r * .82, h, 0), (r * .79, h * .97, 1), (r * .78, h * .8, 1), (0, h * .8, 1)], list(mats), HD, 56, 25)
def pipe(name, P_, r, mat):
    """Hose: an even curve, no corners; both ends keep their direction."""
    X = spline(P_, 90)
    for _ in range(60): X[4:-4] = X[4:-4] * .4 + (X[5:-3] + X[3:-5]) * .3
    return tube(name, X, r, mat, HD, 18, 0)
def ribbed(name, P_, r, mat, n=17):
    P_ = spline(P_, n * 16 + 1); T = np.gradient(P_, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; U = _up(P_); S_ = np.cross(T, U); L_ = 28; R = r * (1.06 + .15 * (np.abs(((np.arange(len(P_)) / 16) % 1) * 2 - 1) ** 1.25 * 2 - 1)); a = np.linspace(0, 2 * math.pi, L_, endpoint=False)[:, None]; v = np.concatenate([p + q * (np.cos(a) * s_ + np.sin(a) * u_) for p, s_, u_, q in zip(P_, S_, U, R)]); return part(name, v, [(j * L_ + i, j * L_ + (i + 1) % L_, (j + 1) * L_ + (i + 1) % L_, (j + 1) * L_ + i) for j in range(len(P_) - 1) for i in range(L_)], mat, HD, None, 50)
def bolt(name, p, n, r=.0038, mat="H_Gun", lamp=False):
    """Round socket screw; lamp: a small domed glass with a light behind it sits in the socket."""
    if lamp: return lathe(name, frame(p, n), [(0, .0030, 2), (r * .16, .00295, 2), (r * .32, .0026, 2), (r * .44, .0020, 2), (r * .47, .0014, 1), (r * .54, .0014, 1), (r * .60, .0030, 0), (r * .80, .0033, 0), (r * .95, .0026, 0), (r, .0014, 0), (r, -.002, 0)], [mat, "H_Dark", "H_BoltLamp"], HD, 32, 25)
    return lathe(name, frame(p, n), [(0, .0019, 0), (r * .44, .0019, 0), (r * .50, .0015, 1), (r * .54, .0015, 1), (r * .60, .0030, 0), (r * .80, .0033, 0), (r * .95, .0026, 0), (r, .0014, 0), (r, -.002, 0)], [mat, "H_Dark"], HD, 24, 25)
def pocket(name, M, outline, depth, wall="H_Black"):
    """Cut a pocket with black walls into a finished part."""
    o = next(q for q in PARTS if q.name == name); M = Matrix(M); n = len(outline); me = bpy.data.meshes.new("Cutter"); me.from_pydata([M @ V((x, y, z)) for z in (-depth, .006) for x, y in outline], [], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]); me.materials.append(bpy.data.materials[wall]); c = bpy.data.objects.new("Cutter", me); bpy.context.scene.collection.objects.link(c)
    m = o.modifiers.new("Cut", "BOOLEAN"); m.operation, m.solver, m.material_mode, m.object = "DIFFERENCE", "MANIFOLD", "TRANSFER", c; bpy.context.view_layer.update(); new = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); o.modifiers.clear(); o.data = new
    if len(new.vertices) < 100: raise ValueError(f"cutting {name} failed")
    bpy.data.objects.remove(c)
def ring(o, prof, mats, n=64, name="Ring", sharp=25): return lathe(name, o, prof, mats, HD, n, sharp)

DENTS = [(rng.uniform(0, 2 * math.pi), rng.uniform(-.7, 1.2), rng.uniform(.07, .17), rng.uniform(.0020, .0050)) for _ in range(95)]
def dent(a, e):
    """Hammer marks: shallow bowls, only inwards."""
    p = np.array((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))); return max(k * max(0, 1 - (np.linalg.norm(p - q) / w) ** 2) ** 1.5 for q, w, k in DQ)
DQ = [(np.array((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))), w, k) for a, e, w, k in DENTS]
HY = np.array(sorted([spot("R", x_, y_)[0][1:] for x_, y_ in ((308, 324), (345, 296), (395, 272), (450, 260), (505, 263), (558, 291), (598, 328), (612, 350))]))
r7 = np.random.default_rng(7); BW = [(a, e) for a, e in zip(r7.uniform(0, math.pi, 2600), np.arcsin(r7.uniform(-.7, .95, 2600)))]; BQ = []
for a, e in BW:
    q = np.array((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e)))
    if all(np.linalg.norm(q - o_) > .135 for o_ in BQ): BQ.append(q)
BQ = np.array(BQ); BK = r7.uniform(.0026, .0050, len(BQ))
def bowls(a, e): p = np.array((math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a), math.sin(e))); return float(np.max(BK * np.clip(1 - (np.linalg.norm(BQ - p, axis=1) / .112) ** 2, 0, 1)))
def crown_(p): return abs(p.x) < .060 or p.z > np.interp(p.y, HY[:, 0], HY[:, 1])          # above the red hose the shell is smooth and painted
# shell: open below for the neck, higher at the back; a window in the forehead
WIN = [(-.030, 1.482), (.030, 1.482), (.030, 1.585), (-.030, 1.585)]; v, f = [], []; na, ne = 360, 200
cut = lambda p: 1.372 + .058 * min(1, max(0, (p.y + .05) / .13))
for d in (0, -.0045):
    for j in range(ne + 1):
        for i in range(na): a, e = 2 * math.pi * i / na, math.radians(-66 + 156 * j / ne) if j < ne else math.pi / 2 - 1e-4; q_ = sk(a, e)[0]; v.append(sk(a, e, d - (0 if crown_(q_) else (dent(a, e) * .40 if q_.x < 0 else dent(a, e) * .6 + bowls(a, e))))[0])
k = na * (ne + 1); keep = {}
for j in range(ne):
    for i in range(na):
        q = [j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i]; c = sum((v[a] for a in q), V()) / 4
        if c.z > cut(c) and not (abs(c.x) < .0400 and c.y < -.05 and 1.462 < c.z < 1.6055): f.append(tuple(q)); f.append(tuple(a + k for a in q[::-1])); [keep.__setitem__(tuple(sorted(e)), keep.get(tuple(sorted(e)), 0) + 1) for e in zip(q, q[1:] + q[:1])]
f += [(a, b, b + k, a + k) for (a, b), n in keep.items() if n == 1]; used = sorted({a for q in f for a in q}); ix = {a: i for i, a in enumerate(used)}; part("Skull", [v[a] for a in used], [tuple(ix[a] for a in q) for q in f], ["H_Skull", "H_Crown", "H_SkullR", "H_Black", "H_Dark", "H_CrownR"], HD, [((a % na) / na * 5, (a % k) // na / ne * 3) for a in used], 50)

for q_ in PARTS[-1].data.polygons: q_.material_index = 3 if q_.normal.dot(q_.center - V((0, .0, 1.50))) < 0 else 4 if q_.center.z < 1.425 and q_.center.y < -.045 else (5 if q_.center.x < -.046 else 1) if crown_(q_.center) else 2 if q_.center.x < 0 else 0
# ---- forehead window: dark recess, upper and lower display, lamp on its arm
Yf = lambda z_: FRONT(0, z_)[0].y
zz = np.linspace(1.455, 1.624, 24); v = [(x_, Yf(z_) + d_, z_) for z_ in zz for x_, d_ in ((-.0415, .003), (-.0415, .034), (.0415, .034), (.0415, .003))]; part("Window_Box", v, [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(23) for i in range(3)] + [(0, 1, 2, 3), (92, 93, 94, 95)], "H_Black", HD)
def panel(name, x0, x1, z0, z1, d0, d1, mat): return part(name, [(a, Yf(b) + d_, b) for a, b, d_ in ((x0, z0, d0), (x1, z0, d0), (x1, z1, d1), (x0, z1, d1))], [(0, 1, 2, 3)], mat, HD, [(0, 0), (1, 0), (1, 1), (0, 1)])
Zf = lambda y_: at("F", 500, y_, 1, -.130).z
Xf = lambda x_: at("F", x_, 500, 1, -.130).x
FX = lambda x_, z_, y_: Matrix(((1, 0, 0, x_), (0, 0, -1, y_), (0, 1, 0, z_), (0, 0, 0, 1)))
panel("Screen_Low", Xf(438), Xf(572), Zf(566), Zf(452), .0116, .0116, "H_Screen_Low"); panel("Screen_High", Xf(412), Xf(582), Zf(426), Zf(340), .012, .016, "H_Screen_High")
z0_, z1_ = Zf(341), Zf(316); v = [(x_, Yf(z_) + .020 + .0035 * math.sin(x_ * 420), z_) for z_ in (z0_, z1_) for x_ in np.linspace(-.041, .041, 60)]; part("Window_Red", v, [(i, i + 1, 61 + i, 60 + i) for i in range(59)], "H_Cloth", HD)          # red cloth behind the lamp
relief("Window_Beam", FRONT, [(a, Zf(270)) for a in np.linspace(-.0412, .0412, 24)] + [(a, Zf(306) - .012 * (a / .0412) ** 2) for a in np.linspace(.0412, -.0412, 24)], .0070, "H_Dark", .0030, [], .0022, off=-.0120, skirt=.0060)
relief("Console", plane(FX(0, Zf(434), Yf(Zf(434)) + .012)), round_rect(.0820, .0150, .001), .0070, "H_Console", .0016, [], .0016)
relief("Console_Bar", plane(FX(0, Zf(414), Yf(Zf(414)) + .0135)), round_rect(.0820, abs(Zf(407) - Zf(421)), .001), .0070, "H_Console", .0014, [], .0016)
wl, wt_ = (Xf(442), Xf(450)), (Zf(452.5), Zf(461)); part("Screen_Wall", [(x_, Yf(z_) + d_, z_) for x_, z_, d_ in ((wl[0], wt_[0], .0072), (Xf(572), wt_[0], .0072), (Xf(572), wt_[1], .0112), (wl[1], wt_[1], .0112), (wl[1], Zf(566), .0112), (wl[0], Zf(566), .0072))], [(0, 3, 2, 1), (0, 5, 4, 3)], "H_Bezel", HD)
for i, x_ in enumerate((458, 549)): slab(f"Console_Key{i}", FX(Xf(x_), Zf(430), Yf(Zf(430)) + .0025), round_rect(.0064, .0040, .0012), .0022, "H_Key", HD, .0006)
slab("Screen_Rim", FX((Xf(440) + Xf(572)) / 2, Zf(451), Yf(Zf(451)) + .008), round_rect(Xf(572) - Xf(440), .0024, .0006), .0024, "H_Key", HD, .0004); slab("Screen_Post", FX(Xf(440), Zf(508), Yf(Zf(508)) + .008), round_rect(.0024, Zf(451) - Zf(566), .0006), .0024, "H_Key", HD, .0004)
n0 = V((0, -.60, .80)); p0 = V((0, -.1255, 1.6515)) - n0 * .030 + V((.002, .0056, .0042)); M = frame(p0, n0, (1, 0, 0)); T_ = lambda h_: plane(M @ Matrix.Translation((0, 0, h_)))
relief("Turret_Base", T_(-.0050), round_rect(.0710, .0700, .0300, 10), .0110, "H_Gun", .0018, [(round_rect(.0590, .0580, .0250, 10), -.0022, .0012)], .0022, skirt=.034); relief("Turret_Step", T_(.0010), round_rect(.0545, .0600, .0240, 10), .0090, "H_Gun", .0016, [], .0016)
relief("Turret_Tower", T_(.0010), round_rect(.0365, .0530, .0175, 10), .0360, "H_Gun", .0014, [(round_rect(.0285, .0450, .0135, 10), -.0120, .0010, 1)], .0014, mats=["H_Gun", "H_Black"]); relief("Turret_Lip", T_(.0265), round_rect(.0390, .0555, .0187, 10), .0050, "H_Gun", .0012, [(round_rect(.0345, .0510, .0167, 10), -.0040, .0005)], .0014)
a0, a1 = Zf(356), Zf(258); XA = .0030; bx = lambda x0, x1: [(XA + x0, a0 - .003), (XA + x1, a0 - .003), (XA + x1, a1 + .003), (XA + x0, a1 + .003)]
relief("Lamp_Arm", FRONT, [(XA - .0155, a0), (XA + .0155, a0), (XA + .0150, a1), (XA - .0150, a1)], .0100, "H_Steel", .0016, [(bx(-.0200, -.0088), -.0034, .0030), (bx(-.0088, -.0062), -.0014, .0007), (bx(.0016, .0062), -.0040, .0012), (bx(.0098, .0200), -.0024, .0024)], .0007, off=.0060, skirt=.0090)
lc = tri(F=(510, 378), L=(234, 392), R=(785, 388)); ring(frame((.0060, lc.y + .020, lc.z), (0, -1, 0)), [(.0185, -.012, 0), (.0205, -.0100, 0), (.0215, -.0060, 0), (.0215, .0020, 0), (.0206, .0034, 1), (.0206, .0046, 1), (.0217, .0056, 6), (.0217, .0100, 6), (.0208, .0112, 1), (.0208, .0122, 1), (.0218, .0132, 6), (.0218, .0190, 6), (.0211, .0211, 0), (.0205, .0214, 7), (.0174, .0214, 7), (.0169, .0208, 8), (.0133, .0182, 8), (.0130, .0177, 1), (.0127, .0172, 2), (.0124, .0181, 2), (.0117, .0188, 4), (.0101, .0196, 3), (.0056, .0204, 3), (0, .0206, 3)], ["H_Gun", "H_Black", "H_Lamp", "H_LampHot", "H_LampMid", "H_Steel", "H_Bronze", "H_LampFace", "H_LampCone"], name="Lamp_Front", n=80)
# ---- foam bands, blue ribs, headband
ov = lambda P_, s: [(s * a, b * DG) for a, b in P_][::s]
pick = lambda V_, P_: pp(P_)
for s, L in ((1, "L"), (-1, "R")):
    inn, out_ = ((.0385, -34), (.0400, 0), (.0415, 30), (.0430, 60), (.0425, 90), (.0410, 120), (.0385, 160), (.0360, 194)), ((.0760, 194), (.0840, 160), (.0800, 120), (.0760, 90), (.0740, 60), (.0760, 30), (.0800, 0), (.0760, -34))
    relief(f"Foam_{L}", OVER, fil(ov(inn + out_, s), .02), .0085, "H_Foam", .0045, [], .0030, uvs=(20.6, 10.4), hexa=.0011, lean=lambda b, s=s: .28 * np.clip(.5 - s * (b / DG * -1 + 90) / 40, 0, 1))          # in all four pictures the rows fall to the right
    X = spline([(lambda h: h[0] + h[1] * .0042)(OVER(s * (a - .0005), b * DG))[:] for a, b in inn], 140); tube(f"Foam_Piping_{L}", X, .0030, "H_Piping", HD, 14)
    fl, fr = s < 0, s > 0                     # L and B show the wearer's left, R the right
    Rf = lambda h_: trace("L", h_, fl); Rb = lambda h_: trace("B", h_, fl); Rr = lambda h_: trace("R", h_, fr)
    relief(f"Rib_{L}", Rf(.0140), fil(pp([(386, 281), (404, 287), (426, 262), (426, 246), (412, 243), (440, 220), (467, 206), *(((498, 200), (504, 216), (510, 238), (522, 251)) if s > 0 else ((500, 200), (560, 205), (556, 243), (520, 252))), (480, 275), (455, 305), (441, 333), (441, 341), (461, 361), (457, 375), (380, 327), (363, 325)]), .0016), .0140, "H_Blue", .0026, [(pp([(471.5, 237), (461.5, 253), (450.5, 275), (440, 301), (433, 324), (446.5, 301), (458.5, 282), (469, 266), (477.5, 251.5), (466.5, 259), (457.5, 271), (463.5, 258), (469, 247)]), -.0017, .0011), (pp([(472.5, 245), (482, 234), (499, 223), (518, 215), (501, 228), (487, 238)]), -.0015, .0011), (pp([(477.5, 264), (487, 250), (502, 239), (517, 231), (504, 243), (492, 254)]), -.0015, .0011)], .0010)
    relief(f"Rib_Step_{L}", Rf(.0108), fil(pp([(368, 322), (383, 324), (456, 371), (448, 394), (440, 388), (375, 349), (364, 347)]), .001), .0108, "H_Blue", .0016, [], .0018)
    relief(f"Rib_Shoe_{L}", Rf(.0160), fil(pp([(359, 342), (376, 343), (441, 383), (450, 393), (448, 404), (433, 434), (421, 442), (407, 438), (353, 416), (347, 404), (350, 390)]), .0022), .0160, ["H_Blue", "H_Black"], .0026, [(pp([(335, 391), (369, 395), (424, 411), (470, 388), (450, 456), (335, 430)]), -.0036, .0050), (pp([(330, 330), (378, 330), (371, 402), (330, 402)]), -.0022, .0064), (fil(pp([(363, 403), (372, 402), (424, 420), (421, 429), (414, 431), (365, 411)]), .0012), -.0085, .0009, 1)], .0013)
    relief(f"Rib_Clip_{L}", Rf(.0195), fil(pp([(365, 257), (369, 247), (381, 240), (404, 240), (428, 251), (431, 256), (411, 284), (405, 285), (386, 279), (371, 271)]), .0016), .0195, "H_Blue", .0044, [], .0014)
    relief(f"Rear_Rib_{L}", Rb(.0150), fil(pp([(262, 236), (286, 216), (318, 215), (326, 222), (324, 262), (296, 270), (292, 302), (305, 297), (319, 296), (320, 340), (300, 343), (246, 381), (243, 379), (244, 368), (251, 335), (253, 262)]), .0016), .0150, "H_Blue", .0026, [(pp([(276, 256), (266, 282), (258, 338), (264, 310), (272, 280)]), -.0016, .0011), (pp([(268, 244), (258, 266), (257, 290), (263, 272)]), -.0016, .0011), (pp([(300, 205), (330, 205), (330, 345), (300, 345)]), -.0016, .0050)], .0014)
    relief(f"Rear_Step_{L}", Rb(.0118), fil(pp([(320, 337), (300, 340), (243, 378), (241, 403), (297, 367), (321, 362)]), .001), .0118, "H_Blue", .0016, [], .0018)
    relief(f"Rear_Shoe_{L}", Rb(.0170), fil(pp([(320, 357), (296, 361), (243, 398), (240, 412), (241, 428), (245, 442), (256, 455), (264, 456), (315, 429), (320, 420)]), .0022), .0170, ["H_Blue", "H_Black"], .0026, [(pp([(235, 430), (252, 430), (293, 408), (330, 405), (330, 435), (258, 465), (235, 450)]), -.0050, .0062), (pp([(294, 345), (334, 345), (334, 414), (297, 414)]), -.0022, .0062), (fil(pp([(256, 441), (264, 436), (290, 423), (300, 424), (300, 429), (264, 448), (257, 447)]), .0012), -.0090, .0009, 1)], .0013)
    relief(f"Rear_Clip_{L}", Rb(.0205), fil(pp([(289, 271), (297, 262), (322, 256), (340, 252), (353, 253), (359, 261), (356, 272), (336, 283), (318, 290), (311, 297), (289, 304)]), .0016), .0205, "H_Blue", .0044, [], .0014)
    # side plate behind the temple with its round cover and screw; pale steel plate with a round cover below it
    if s < 0: relief(f"Rear_Side_{L}", Rr(.014), fil(pp([(301, 224), (270, 233), (263, 256), (258, 270), (252, 300), (244, 312), (224, 320), (200, 321), (183, 340), (174, 362), (176, 384), (188, 411), (194, 413), (243, 371), (252, 369), (264, 374), (312, 362), (317, 358), (315, 344), (305, 310), (300, 288), (301, 250)]), .0014), .0140, ["H_Blue", "H_Black"], .0030, [(pp([(180, 372), (192, 362), (240, 336), (243, 343), (200, 372), (186, 381)]), -.0060, .0012, 1), (pp([(205, 319), (213, 322), (240, 331), (238, 336), (212, 331)]), -.0024, .0012), (pp([(262, 250), (302, 236), (302, 239), (263, 254)]), -.0016, .0008), (pp([(238, 348), (246, 345), (240, 372), (231, 378)]), -.0022, .0012)], .0014, mats=["H_Blue", "H_Black"])
    if s < 0: p, n = spot("R", 236, 290, fr, .012); ring(frame(p + n * .010, n), [(.0165, -.008, 0), (.0165, .0020, 0), (.0150, .0036, 0), (.0130, .0036, 0), (.0122, .0024, 1), (.0114, .0024, 1), (.0106, .0036, 0), (0, .0040, 0)], ["H_Cover", "H_Black"], name=f"Rear_Cover_{L}"); 
    if s < 0: p, n = spot("R", 275, 300, fr, .012); bolt(f"Rear_Screw_{L}", p + n * .0115, n, .0062)
    if s < 0: relief(f"Low_Plate_{L}", Rr(.008), fil(pp([(200, 388), (250, 376), (292, 372), (318, 420), (344, 486), (300, 494), (236, 480), (190, 466), (180, 420)]), .004), .0080, "H_Pale", .0026, [], .0022)
    if s < 0: p, n = spot("R", 243, 426, fr, .008); ring(frame(p + n * .0070, n), [(0, .0036, 0), (.0118, .0036, 0), (.0124, .0024, 1), (.0132, .0024, 1), (.0140, .0040, 0), (.0152, .0036, 0), (.0160, 0, 0)], ["H_Pale", "H_Black"], name=f"Low_Cover_{L}")
    if s > 0:
        relief("Rear_Panel", trace("L", .012), fil(pp([(731, 266), (738, 268), (757, 285), (780, 311), (795, 345), (804, 362), (810, 395), (806, 440), (776, 455), (750, 456), (712, 386), (711, 374), (739, 342), (746, 318), (747, 290)]), .0014), .0120, ["H_Pale", "H_Black"], .0026, [(fil(pp([(760, 332), (765, 337), (770, 360), (766, 367), (758, 352)]), .0010), -.0050, .0010, 1), (fil(pp([(787, 346), (793, 354), (791, 382), (784, 384)]), .0010), -.0050, .0010, 1), (fil(pp([(757, 292), (762, 297), (782, 329), (778, 332), (760, 306)]), .0008), -.0040, .0010, 1), (pp([(738, 262), (752, 283), (753, 322), (744, 346), (750, 348), (760, 322), (758, 284)]), -.0016, .0012)], .0014)
        relief("Rear_Panel_Low", trace("L", .017), fil(pp([(748, 347), (722, 377), (729, 402), (752, 460), (758, 462), (794, 424), (788, 404), (772, 381)]), .0016), .0170, ["H_Pale", "H_Black", "H_Pale"], .0022, [(fil(pp([(746, 368), (752, 370), (759, 384), (763, 436), (758, 445), (752, 443), (736, 408), (741, 378)]), .0014), -.0026, .0009), (fil(pp([(748, 375), (752, 378), (756, 390), (759, 434), (756, 440), (753, 438), (741, 408), (745, 382)]), .0010), .0034, .0008, 2)], .0013)
        relief("Rear_Panel_Blue", trace("L", .013), fil(pp([(757, 467), (796, 427), (806, 362), (813, 372), (822, 425), (822, 480), (757, 500)]), .0014), .0130, "H_Blue", .0022, [(pp([(794, 420), (799, 420), (806, 470), (800, 470)]), -.0030, .0010)], .0018)
        bx_ = onplane("L", at("L", 730, 470, 0, .1480), (.95, -.25, .10)); relief("Ear_Block", bx_, fil(pp([(697, 443), (707, 440), (742, 456), (772, 480), (764, 498), (706, 520), (697, 500)]), .0014), .0100, "H_Dark", .0030, [(pp([(690, 430), (709, 430), (703, 530), (690, 530)]), -.0040, .0030)], .0018, skirt=.0240); relief("Ear_Block_Window", bx_, fil(pp([(743, 467), (752, 472), (762, 482), (742, 489), (738, 480)]), .0008), .0112, "H_Magenta", .0006, [], .0014)
    # red hose laid round the side of the skull
    P_ = [spot("R", x_, y_, fr, .004) for x_, y_ in ((282, 345), (308, 324), (345, 296), (395, 272), (450, 260), (505, 263), (558, 291), (598, 328), (612, 350))]; pipe(f"Hose_Side_{L}", [(p + n * .0035)[:] for p, n in P_], .0068, "H_HoseR")
    # bearing of the bracket, purple dial with its square key, socket of the magenta side hose
    p, n = spot("R", 462, 403, fr); n = V((s, .0, .0)); ring(frame(p - n * .006, n), [(.0262, 0, 0), (.0262, .0064, 0), (.0252, .0084, 0), (.0238, .0086, 0), (.0228, .0076, 0), (.0196, .0044, 0), (.0186, .0044, 1), (.0180, .0044, 1), (.0174, .0066, 0), (.0160, .0070, 0), (.0154, .0070, 1), (.0150, .0070, 1), (.0150, .0112, 0), (.0144, .0116, 1), (.0144, .0128, 1), (.0152, .0134, 0), (.0152, .0156, 0), (.0144, .0160, 1), (.0144, .0170, 1), (.0150, .0176, 0), (.0150, .0205, 0), (.0140, .0215, 0), (0, .0215, 0)], ["H_Gun", "H_Black"], name=f"Bearing_{L}")
    p, n = spot("R", 556, 389, fr); D_ = frame(p + n * .0070, n, (0, 0, 1)); ring(D_, [(.0190, -.014, 0), (.0232, .0000, 0), (.0232, 0.0060, 0), (.0218, 0.0090, 0), (.0206, 0.0096, 0), (.0182, 0.0096, 0), (.0172, .0112, 0), (.0150, .0122, 0), (.0138, .0124, 0), (.0128, .0140, 0), (0, .0140, 0)], ["H_Purple", "H_White"], name=f"Dial_{L}")
    for i, (a_, b_) in enumerate(((77, 254.5), (257.5, 420.5)) if s > 0 else ((-55, 95), (116, 286))): W_ = np.radians(np.linspace(a_, b_, 40)); flat(f"Dial_Arc_{L}{i}", D_, [[(.0203 * math.cos(q_), .0203 * math.sin(q_)) for q_ in W_] + [(.0189 * math.cos(q_), .0189 * math.sin(q_)) for q_ in W_[::-1]]], .0098, "H_White")
    slab(f"Dial_Key_{L}", D_ @ Matrix.Rotation(1.79 if s < 0 else -1.90, 4, "Z") @ Matrix.Translation((0, 0, .0130)), round_rect(.0168, .0168, .0014), .0098, "H_Key", HD, .0026); [slab(f"Dial_Slit_{L}{i}", D_ @ Matrix.Rotation(1.79 if s < 0 else -1.90, 4, "Z") @ Matrix.Translation((0, (i - 1) * .0034, .0229)), round_rect(.0088, .0018, .0004), .0002, "H_Black", HD, .0) for i in range(3)]
# purple headband: two rails with a slot over the crown, held off the skull, ending over the temples
def crown(z_):
    lo, hi = 0., math.pi / 2
    for _ in range(40):
        m_ = (lo + hi) / 2; lo, hi = (m_, hi) if ACROSS(-.030, m_ * .15)[0].z < z_ else (lo, m_)
    return math.degrees(lo)
eA, eS, eT = crown(1.600), crown(1.612), crown(1.650)
for s, L in ((1, "L"), (-1, "R")):
    o_ = lambda P_: [(a - .032 - (.011 if s > 0 else 0), (b if s > 0 else 180 - b) * DG) for a, b in P_][::s]
    relief(f"Band_{L}", ACROSS, fil(o_([(-.0110, 90.4), (.0110, 90.4), (.0120, eT + 6), (.0130, eS), (.0150, eA), (-.0150, eA), (-.0140, eS), (-.0125, eT + 6)]), .003), .0060, ["H_Purple", "H_Black" if s < 0 else "H_Purple"], .0022, [(fil(o_([(-.0050, eT + 8), (.0050, eT + 8), (.0068, eS + 1), (-.0072, eS + 1)]), .004), -.0050, .0012, 1)], .0016, off=.0070, skirt=.0050, back=True)
# ---- headphones
#  the lightning mark, outline taken from the mark itself; set into the side of each aerial, thin end towards the light
MARK = [(37.5, 84.5), (187, 177), (194.6, 181.3), (221, 198), (218.3, 192.1), (212.5, 182.6), (210.3, 178.1), (208.3, 172), (208.3, 168.2), (212.5, 164.3), (218, 164.3), (221.5, 165), (233.6, 169.3), (279.3, 193.3), (362.8, 239.2), (306, 144.5), (300, 137.3), (294.2, 132), (285.7, 126), (278, 122), (258.5, 115), (254.7, 114), (247.2, 111), (241.7, 109), (228.4, 104.7), (221.7, 102), (217.2, 100.7), (206.7, 96.8), (209.7, 102.4), (217, 112.6), (219, 116.7), (220, 120.8), (219.2, 123.7), (216.6, 125.7), (213.5, 126.2), (206.5, 126), (198.2, 124.7), (168.5, 118.7), (135.7, 110.7), (130.5, 109), (98, 100.7), (71.5, 93), (41.2, 84.7), (37.5, 83.8)]
def mark(tail, head, up, low):
    """The mark's outline in a picture, from where its four points are seen."""
    A = np.array([(37.5, 84., 1), (364., 239.5, 1), (205.5, 97., 1), (222., 198., 1)]); M, *_ = np.linalg.lstsq(A, np.array((tail, head, up, low), float), rcond=None); return [tuple(q) for q in np.c_[np.array(MARK), np.ones(len(MARK))] @ M]
for s, L in ((1, "L"), (-1, "R")):
    E = V((s * .1170, -.023, 1.462)) if s < 0 else V((.1110, -.0160, 1.4600)); n = V((s * .95, .0, -.30)).normalized(); F_ = on(n, (0, 0, 1), E); r_ = F_.to_3x3()
    ring(F_, [(.034, -.014, 0), (.050, -.015, 0), (.0565, -.012, 0), (.0625, -.007, 0), (.0630, -.001, 0), (.0612, .0030, 0), (.0600, .0045, 1), (.0650, .0055, 1), (.0680, .0085, 1), (.0688, .0130, 1), (.0684, .0180, 1), (.0664, .0225, 1), (.0632, .0252, 1), (.0610, .0261, 2), (.0586, .0266, 2), (.0576, .0258, 1), (.0548, .0262, 1), (.0532, .0250, 4), (.0520, .0250, 4), (.0517, .0290, 3), (.0508, .0318, 3), (.0492, .0328, 3), (.0480, .0325, 3), (.0430, .0300, 3), (.0378, .0282, 3), (.0366, .0270, 4), (.0358, .0236, 4), (.0310, .0236, 4)], ["H_Cushion", "H_Purple", "H_Grey" if s > 0 else "H_Purple", "H_Cone", "H_Black"], 96, f"Ear_{L}")
    circ = lambda r, cx=0., cy=0., k_=120: [(cx + r * math.cos(t), cy + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, k_, endpoint=False)]; g_ = s * .92; rot = lambda P_, a_, dx=0., dy=0.: [(math.cos(a_) * u - math.sin(a_) * v_ + dx, math.sin(a_) * u + math.cos(a_) * v_ + dy) for u, v_ in P_]
    FD = F_ @ Matrix.Translation((.0055 if s > 0 else 0, -.0045, -.0020)); relief(f"Ear_Disc_{L}", plane(FD @ Matrix.Translation((0, 0, .0270))), circ(.0325), .0225, "H_PurpleHex", .0018, [(rot(round_rect(.0570, .0160, .0078, 8), g_), -.0035, .0022)], .0020, uvs=(26., 15.), hexa=.0003); bar(f"Ear_Grip_{L}", np.array([(FD @ V((u * math.cos(g_), u * math.sin(g_), .0462)))[:] for u in np.linspace(-.022, .018, 12) * (-s)]), .0042, .0050, np.array(n), "H_Purple", HD, 2.6, 18)
    dk = [q for q in PARTS if q.name == f"Ear_Disc_{L}"][0]; dk.data.materials.append(bpy.data.materials["H_Purple"]); dn = max(dk.data.polygons, key=lambda q_: q_.area).normal.copy(); nz_ = sum((q_.normal * q_.area for q_ in dk.data.polygons), V()).normalized(); [setattr(q_, "material_index", len(dk.data.materials) - 1) for q_ in dk.data.polygons if abs(q_.normal.dot(nz_)) < .5]
    dash = lambda dx, dy, k_, m_: [slab(f"Ear_Dash_{L}{k_}{i}", FD @ Matrix.Translation((0, 0, .0491)) @ Matrix.Rotation(g_, 4, "Z") @ Matrix.Translation((dx + i * .0048, dy, 0)) @ Matrix.Rotation((.95 if k_ == 2 else .36) if s < 0 else 0, 4, "Z"), round_rect(.0024, .0088, .0006, 2, .25), .0011, "H_Green", HD, 0) for i in range(m_)]
    dash(-.0040 if s < 0 else -.0090, .0135, 0, 4); dash(-.0060 if s < 0 else -.0070, -.0112, 1, 4); (s < 0 and dash(-.0020, -.0222, 2, 3)); [ring(frame(FD @ V((-s * .0325 * math.cos(a_), .0325 * math.sin(a_), .0385)), FD.to_3x3() @ V((-s * math.cos(a_), math.sin(a_), 0))), [(0, .0012, 0), (.0040, .0008, 0), (.0050, -.0002, 0), (.0052, -.003, 0)], ["H_GreenDot"], 32, f"Ear_Lamp_{L}{i}") for i, a_ in enumerate((-.52, -1.45))]
    # aerial: thick blade on two rubber-sleeved pins; its face is laid out on the picture from the right
    if s > 0:          # wearer's left: corners from the left and the front picture, outlines from the left one
        vw, (A0, A1, A2, A3) = "L", [tri(L=a, F=b) for a, b in (((675, 545), (804, 554)), ((714.5, 551), (837, 566)), ((899, 436), (950, 478)), ((747, 609), (832, 624)))]; e0, e1 = (900, 436), (714.5, 551)
        o1, o2, o3, o4, o5 = [(890, 422), (686, 521), (675, 545), (714.5, 551), (900, 436)], [(908, 431.2), (900, 436), (714.5, 551), (747, 609), (757, 602), (832, 521.5), (908, 441), (911, 434)], mark((813, 525), (741, 588), (772, 535), (774, 561)), [(911, 429.3), (900, 436), (813, 504), (815, 512), (820, 518), (828, 519), (835, 515), (912, 438), (914, 433)], [(901, 418), (890.5, 422.5), (900, 436), (911, 429.3)]
        c_, d_, c2, wt, wb, pins = (758, 504), (.86, -.51), (777, 556), .0535, .0190, (((699, 572), (819, 580)), ((714, 603), (816, 612)))
    else:
        vw, (A0, A1, A2, A3) = "R", [tri(R=a, F=b) for a, b in (((406, 543), (133, 547)), ((369, 549), (91, 553)), ((135, 437), (10, 448)), ((352, 612), (90, 611)))]; e0, e1 = (135, 437), (369, 549)
        o1, o2, o3, o4, o5 = [(136, 423), (388, 520), (406, 543), (369, 549), (135, 437)], [(122, 430.8), (135, 437), (369, 549), (352, 613), (339, 606), (234, 527), (121, 443), (118.5, 436)], mark((254, 525), (336, 592), (297, 533), (300, 561)), [(119.4, 429.5), (135, 437), (243, 501), (245, 507), (241, 516), (234, 521), (227, 519), (115, 436)], [(124, 418), (135.5, 422.8), (135, 437), (119.4, 429.5)]
        c_, d_, c2, wt, wb, pins = (306, 505), (127, 53), (306, 551), .0635, .0200, (((383, 572), (115, 580)), ((362, 598), (113, 607)))
    wn = (A1 - A0).cross(A2 - A0).normalized(); wn = wn if wn.x * s > 0 else -wn; AP = onplane(vw, A0, wn); ra, rb, rc = AP(*pp([e0])[0])[0], AP(*pp([e1])[0])[0], A3
    n2 = (rb - ra).cross(rc - ra).normalized(); n2 = n2 if n2.dot(wn) > 0 else -n2; AQ = onplane(vw, ra, n2)
    relief(f"Aerial_{L}", AP, pp(o1), .0110, "H_Purple", .0010, [], .0016, off=-.0110, skirt=0, back=True)
    relief(f"Aerial_Side_{L}", AQ, pp(o2), .0110, "H_Purple", .0010, [(pp(o3), -.0036, .0006, 1), (pp(list(shapely.Polygon(o4).buffer(1.5).intersection(shapely.Polygon(o2)).exterior.coords)[:-1]), -.0016, .0004, 1)], .0006, off=-.0110, skirt=0, mats=["H_Purple", "H_Black2"], back=True)
    slab(f"Aerial_End_{L}", frame((rb + rc) / 2 - n2 * .0060 + (rb - ra).normalized() * -.0030, rb - ra, rc - rb), round_rect((rc - rb).length * .74, .0105, .0012), .0036, "H_Black", HD, .0004)
    relief(f"Aerial_Light_{L}", AQ, pp(o4), .0046, "H_Green", .0004, [], .0014, off=-.0040, skirt=0, back=True)
    lift = lambda ray_, P_, h: [(lambda q: (q[0] + q[1] * h)[:])(ray_(a, b)) for a, b in pp(P_)]; te = [o4[0], o4[1], tuple(np.array(o4[1]) * .94 + np.array(o4[2]) * .06), tuple(np.array(o4[-2]) * .94 + np.array(o4[-3]) * .06), o4[-2], o4[-1]]
    hull(f"Aerial_Tip_{L}", lift(AP, o5, .0006) + lift(AP, o5, -.0076) + lift(AQ, te, .0004) + lift(AQ, te, -.0040), "H_Green")          # the cap wraps the end of the blade and runs on into the strip: one piece
    d_ = np.array(d_, float); d_ /= np.linalg.norm(d_); e_ = np.array((d_[1], -d_[0])); pr = lambda ray_, c0, lift: (lambda a, b: (lambda h: h[0] + h[1] * lift)(ray_(*pp([tuple(np.array(c0, float) + d_ * a * 2150 + e_ * b * 2150)])[0])))
    if s > 0:          # silver inlay over the bolt, only on this side
        for k_, o_ in enumerate(([(758.5, 567.5), (760, 560), (763, 554.5), (766, 551.5), (770, 550), (771.5, 545), (774, 544.5), (776.5, 544), (775.7, 547.5), (777, 549.5), (779, 549.7), (787, 545), (787.5, 546), (783, 550), (776.5, 558.5), (776, 556), (774.5, 554.3), (772, 554.7), (768, 557.5), (763.5, 563.5), (759.5, 568.2)], [(768, 570), (767.8, 568.8), (776, 561.5), (786, 551), (793, 543.5), (795.8, 544.2), (789, 550), (779, 561)])): relief(f"Aerial_Inlay{k_}", AQ, pp(list(shapely.Polygon(o_).buffer(-.45, join_style=2).exterior.coords)[:-1]), .0043, "H_Grey", .0002, [], .0010, off=-.0040, skirt=0, back=True)
    flat(f"Aerial_Name_{L}", pr(AP, c_, .0004), aerial_name(wt, *((.92, .32) if s > 0 else (.62, -.40))), 0, "H_White")
    for i, (a, b) in enumerate(pins): q = tri(**{vw: a, "F": b}); hz = (rc - rb).normalized(); wz = hz.cross(rb - ra).normalized(); az_ = wz.cross(hz); qc = q - (rb - ra).normalized() * (.0040 if s > 0 and i else .0026) - hz * .0010 - V((s * .97, .22, .0)).normalized() * (.0074 if s < 0 and i else .0030 if s < 0 else .0012); M_ = Matrix(((az_.x, wz.x, hz.x, qc.x), (az_.y, wz.y, hz.y, qc.y), (az_.z, wz.z, hz.z, qc.z), (0, 0, 0, 1))) @ Matrix.Diagonal((.92, .80, .84, 1.)); lathe(f"Aerial_Link_{L}{i}", M_, [(.0090, -.0030, 0), (.0096, -.0046, 0), (.0108, -.0049, 0), (.0118, -.0042, 0), (.0122, -.0020, 0), (.0122, .0020, 0), (.0118, .0042, 0), (.0108, .0049, 0), (.0096, .0046, 0), (.0090, .0030, 0), (.0090, -.0030, 0)], "H_Black2", HD, 64, 40)
    fr = s > 0
    # bracket: two straps out of the band, engraved plate, pivot on the ear cup
    PX = .1640
    for e, x_ in ((0, 408), (1, 446)): P_ = [at("R", x_ + dx_ + (22 * (396 - y_) / 146 if fr else 0), y_, 0, -X_) for dx_, y_, X_ in ((0, 250, .1235), (0, 290, .1400), (0, 330, .1530), (1, 365, .1600), (2, 396, PX))]; X = spline([(flipx(p) if fr else p)[:] for p in P_], 60); bar(f"Bracket_Rod_{L}{e}", X, .0036, .0024, (s, 0, 0), "H_Rod", HD, 3.4, 20, 0)
    q = at("R", 432, 422, 0, -PX); q = flipx(q) if fr else q; Bp = on((s, 0, .0), (0, 0, 1), q); g = s if (Bp.to_3x3() @ V((1, 0, 0))).y > 0 else -s; g = 1
    gx = 1 if (Bp.to_3x3() @ V((1, 0, 0))).y * s > 0 else -1          # to the right in the picture of that side
    cl_ = ([[(610, 400), (614, 399), (621, 411), (620, 416), (617, 420), (620, 425), (633, 438), (632, 441), (627, 441), (615, 428), (608, 420), (613, 415), (615, 409), (610, 403)], [(620, 400), (626, 396), (640, 418), (641, 422), (634, 431), (631, 430), (623, 420), (625, 416), (631, 417), (630, 413)], [(634, 401), (649, 402), (649, 407), (645, 409), (646, 417)], [(609, 434), (611, 430), (619, 445), (616, 449), (604, 449), (604, 445), (610, 444)], [(648, 429), (646, 438), (641, 444), (641, 438), (645, 428)]] if s > 0 else
           [[(409, 401), (424, 398), (412, 412), (409, 413)], [(429, 398), (438, 397), (437, 402), (427, 414), (429, 421), (425, 425), (411, 428), (410, 424), (416, 419)], [(443, 397), (449, 397), (449, 404), (445, 411), (449, 417), (449, 422), (442, 425), (428, 441), (414, 443), (413, 438), (420, 433), (432, 428), (437, 421), (436, 412), (441, 404)], [(449, 430), (449, 447), (433, 449), (433, 445), (443, 431)]])
    lab = [[(gx * (x_ - 628) / 46 * .0265, (422 - y_ + (x_ - 628) * .15) / 58 * .0300) if s > 0 else (gx * (x_ - 427.5) / 47 * .0265, (424 - y_ - (x_ - 427.5) * .12) / 56 * .0300) for x_, y_ in w_] for w_ in cl_]          # openings, traced one by one from the pictures
    lab = [list(shapely.Polygon(l_).buffer(0).buffer(-.0004).buffer(.0005).intersection(shapely.box(-.0122, -.0140, .0122, .0140)).exterior.coords)[:-1] for l_ in lab]
    if s > 0: tube("Bracket_Hook", spline([at("L", x_, y_, 0, PX + .0040)[:] for x_, y_ in ((600, 441), (594, 444), (592, 449), (596, 453), (605, 455), (614, 454), (621, 449))], 40), .0019, "H_Steel", HD, 12, .6)
    relief(f"Bracket_Plate_{L}", plane(Bp @ Matrix.Translation((0, 0, -.004))), round_rect(.0270, .0305, .0010), .0090, "H_Gun", .0010, [(l_, -.0042, .0005, 1) for l_ in lab], .0008, mats=["H_Gun", "H_Black"], back=True)
    q = at("R", 456, 457, 0, -.1555); q = flipx(q) if fr else q; ring(frame(q - V((0, 0, .008)), (s * .30, 0, 1)) @ Matrix.Scale(.92, 4), [(.0075, -.0030, 0), (.0078, .0060, 0), (.0090, .0070, 0), (.0090, .0120, 0), (.0076, .0138, 0), (.0052, .0138, 0), (.0046, .0110, 1), (0, .0110, 1)], ["H_Can", "H_Black"], 28, f"Bracket_Pivot_{L}")

    # black can behind the ear: stepped lid with its grip slot
    Q = on((s, .14, -.02), (0, 0, 1), V((.1780, .061, 1.4320) if s > 0 else (-.1740, .060, 1.437)) - V((s, .14, -.02)).normalized() * .0320); o = fil([(-.048, -.028), (-.030, -.050), (.030, -.050), (.048, -.028), (.048, .026), (.034, .050), (-.034, .050), (-.048, .026)], .008); relief(f"Can_{L}", plane(Q), o, .0200, "H_Can", .0060, [], .0026, skirt=.030); CS = 1 if (Q.to_3x3() @ V((1, 0, 0))).y < 0 else -1
    ring(Q @ Matrix.Translation((0, 0, .0170)), [(.0440, -.002, 0), (.0440, .0046, 0), (.0434, .0056, 0), (.0424, .0060, 0), (.0370, .0060, 0), (.0366, .0052, 1), (.0358, .0052, 1), (.0356, .0072, 0), (.0350, .0078, 0), (.0300, .0078, 0), (0, .0078, 0)], ["H_Can", "H_Black"], 96, f"Can_Step_{L}")
    relief(f"Can_Lid_{L}", plane(Q @ Matrix.Translation((0, 0, .0240))), circ(.0318), .0110, ["H_Can", "H_Black"], .0014, [([(CS * R_ * math.cos(q_), R_ * math.sin(q_)) for R_, W_ in ((.0204, np.linspace(.32, 2 * math.pi - .32, 90)), (.0195, np.linspace(2 * math.pi - .335, .335, 90))) for q_ in W_], -.0016, .0006), ([(CS * a, b) for a, b in [(.0050 + .0055 * math.cos(q_), .0055 * math.sin(q_)) for q_ in np.linspace(math.pi / 2, 3 * math.pi / 2, 20)] + [(.0330, -.0055), (.0330, .0055)]], -.0036, .0007)], .0013)
    ca_ = at("F", 575, 870, 1, -.078); cn_ = V((s * .25, -1, 0)).normalized(); cp_ = [(518, 846), (545, 865), (572, 889), (581, 893), (598, 896), (602, 872), (588, 852), (582, 818), (560, 834), (540, 841)]; relief(f"Chin_Plate_{L}", onplane("F", ca_ if s > 0 else flipx(ca_), cn_), fil(pp([(a if s > 0 else 985 - a, b) for a, b in cp_]), .0014), .0050, "H_Chin", .0016, [(pp([(a if s > 0 else 985 - a, b) for a, b in ((581, 800), (584, 850), (584, 910), (610, 910), (610, 800))]), -.0022, .0014)], .0016, back=True, off=-.0050, skirt=0); cq_ = PARTS[-1]; cq_.data.materials.append(bpy.data.materials["H_Cushion"]); [setattr(q_, "material_index", len(cq_.data.materials) - 1) for q_ in cq_.data.polygons if (cq_.matrix_world.to_3x3() @ q_.normal).y > .3]
    # nape: flat panel in front, pleated shield behind it
    slope = lambda v, p1, x1, p2, x2: (lambda a, b: (a, V((b.z - a.z, 0, a.x - b.x)).normalized() * (1 if (b.z - a.z) * a.x > 0 else -1)))(at(v, *p1, 0, x1), at(v, *p2, 0, x2))          # flat piece seen edge-on from behind, where it follows the arch
    if s < 0:
        relief("Fin_R", onplane("R", *slope("R", (300, 730), -.112, (370, 886), -.066)), fil(pp([(262, 728), (350, 728), (377, 884), (359, 894), (285, 849), (257, 800)]), .003), .0080, "H_Magenta", .0030, [], .0020, back=True, off=-.0080, skirt=0)
        relief("Fin_R2", onplane("R", at("R", 362, 760, 0, -.090), (-.94, -.34, 0)), fil(pp([(352, 716), (428, 716), (425, 780), (421, 818), (404, 800), (384, 792), (366, 790)]), .002), .0060, "H_Magenta", .0020, [], .0020, back=True, off=-.0060, skirt=0)
    else:
        a, b, c = at("L", 473, 888, 0, .063), at("L", 585, 836, 0, .084), at("L", 653, 724, 0, .112); n_ = (b - a).cross(c - a).normalized(); n_ = n_ if n_.x > 0 else -n_
        relief("Fin_L", onplane("L", a, n_), fil(pp([(470, 888), (486, 800), (512, 742), (540, 722), (655, 718), (648, 746), (592, 828), (492, 897)]), .003), .0150, ["H_Magenta", "H_Pleat"], .0018, [(fil(pp([(494, 842), (502, 796), (536, 734), (606, 728), (566, 800)]), .003), -.0130, .0060, 1)], .0020, back=True, off=-.0150, skirt=0)
        pass
    X = [at("L", x_, y_, 0, .100) for x_, y_ in ((550, 728), (556, 758), (582, 784), (606, 784), (628, 754), (633, 716))] if s > 0 else [at("R", x_, y_, 0, -.100) for x_, y_ in ((424, 728), (438, 760), (462, 780), (490, 786), (526, 762), (541, 730))]; tube(f"Lead_{L}", spline([p[:] for p in X], 60), .0011, "H_Rubber", HD, 8)          # thin black lead looped under the ear cup
a = tri(F=(625, 900), L=(445, 880)) + V((.0082, -.0066, 0)); Q = onplane("L", a, (.80, -.60, 0)); relief("Tab_L", Q, fil(pp([(456, 815), (475, 816), (470, 880), (446, 950), (424, 948), (405, 925), (430, 868)]), .002), .0140, "H_BlueTab", .0034, [(pp([(440, 800), (449, 817), (446, 845), (424, 906), (424, 960), (395, 930), (425, 860)]), -.0075, .0060)], .0018, off=-.0120, skirt=0, back=True)
a = tri(F=(342, 900), R=(400, 880)) + V((-.0078, -.0035, 0)); Q = onplane("R", a, (-.80, -.60, 0)); relief("Tab_R", Q, fil(pp([(362, 794), (386, 795), (402, 822), (416, 846), (440, 920), (424, 944), (398, 948), (365, 896), (372, 850)]), .002), .0140, "H_BlueTab", .0034, [(pp([(398, 790), (412, 815), (450, 920), (424, 965), (419, 900), (402, 848), (384, 800)]), -.0075, .0060)], .0018, off=-.0120, skirt=0, back=True)
# ---- back: port plate, two cables down to the clips, hinge with louvres, round housings
bz = lambda P_: fil(pp(P_), .004); Tb = trace("B", .0125)
relief("Port_Plate", Tb, fil(pp([(402, 258), (408, 254), (549, 254), (556, 258), (565, 276), (562, 346), (541, 371), (541, 466), (531, 479), (426, 479), (415, 466), (415, 371), (394, 346), (392, 276)]), .0014), .0125, ["H_Gun", "H_Black"], .0062, [(pp([(340, 318), (340, 190), (617, 190), (617, 318)]), -.0062, .0130), (pp([(431, 391), (472, 391), (472, 441), (431, 441)]), -.0046, .0012), (pp([(485, 391), (526, 391), (526, 441), (485, 441)]), -.0046, .0012)], .0015)
for s in (1, -1):
    mx = lambda x_: x_ if s > 0 else 957 - x_; sb = lambda x_, y_, o: (lambda h: h[0] + h[1] * o)(spot("B", mx(x_), y_, False, o))
    p, n = spot("B", mx(437), 280, False, .0135); rv = V((0, .38, 1)).normalized(); lathe(f"Port_Red{s}", frame(p + n * .0085 + V((0, -.0105, .0005)), rv) @ Matrix.Diagonal((.90, .90, .80, 1)), [(.0190, -.012, 0), (.0190, -.0006, 0), (.0184, .0004, 0), (.0178, .0004, 0), (.0178, -.012, 0), (.0178, .0010, 0), (.0174, .0018, 0), (.0162, .0022, 0), (.0158, .0026, 1), (.0156, .0062, 1), (.0156, .0140, 1), (.0150, .0150, 1), (.0132, .0156, 1), (.0134, .0170, 1), (.0140, .0176, 1), (.0140, .0218, 1), (.0130, .0232, 1), (.0088, .0230, 1), (.0064, .0212, 1), (0, .0212, 1)], ["H_Gun", "H_Rubber"], HD, 48, 25); p, n = spot("B", mx(452), 340, False, .0135); ring(frame(p + n * .0100, n), [(.0100, -.002, 0), (.0100, .0030, 0), (.0088, .0050, 0), (.0066, .0045, 0)], ["H_Gun"], 30, f"Port_Cable{s}"); p3, n3 = spot("B", mx(414), 327, False, .0135); bolt(f"Port_Screw{s}", p3 + n3 * .0125, n3, .0056, lamp=True)
    P_ = [sb(x_, y_, o)[:] for x_, y_, o in ((452, 340, .012), (455, 352, .024), (455, 385, .025), (454, 445, .022), (449, 484, .019), (431, 532, .0205), (404, 588, .017), (397, 628, .017), (368, 660, .016), (322, 679, .016), (270, 684, .016), (234, 692, .014))]
    pipe(f"Cable{s}", P_[:4], .0050, "H_Rubber"); [pipe(f"Cable{s}{e}", [np.array(p) + np.array((e * .0030, 0, .0005 * abs(e))) for p in P_[3:9]], .0021, "H_Rubber") for e in (-1.35, 0, 1.35)]; pipe(f"Cable_End{s}", P_[8:], .0062, "H_Rubber"); q = V(P_[8]); q1 = V(P_[9]); ring(frame(q, q1 - q), [(.0062, -.0030, 0), (.0070, -.0020, 0), (.0070, .0020, 0), (.0062, .0030, 0)], ["H_HoseR"], 28, f"Cable_Tie{s}")
    a_, b_ = V(sb(455, 392, .025)), V(sb(454, 446, .022)); d = b_ - a_; k_ = d.length / .0253; ring(frame(a_, d) @ Matrix.Scale(k_, 4), [(.0048, -.0046, 0), (.0084, -.0040, 0), (.0088, -.0032, 0), (.0088, -.0006, 0), (.0078, -.0002, 1), (.0078, .0016, 1), (.0088, .0020, 0), (.0088, .0056, 0), (.0078, .0060, 1), (.0078, .0078, 1), (.0086, .0082, 0), (.0086, .0110, 0), (.0076, .0116, 0), (.0074, .0170, 0), (.0082, .0174, 0), (.0082, .0206, 0), (.0056, .0212, 0)], ["H_Gun", "H_Black"], 28, f"Cable_Joint{s}"); [slab(f"Cable_Joint_Web{s}{i_}", frame(a_, d) @ Matrix.Scale(k_, 4) @ Matrix.Rotation(i_ * math.pi / 3 + .3, 4, "Z") @ Matrix.Translation((.0082, 0, .0038)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), round_rect(.0100, .0034, .0004), .0006, "H_Gun", HD, .0002) for i_ in range(6)]
    p, n = spot("B", mx(367), 593, False, .014); ring(frame(p + n * .0125, n), [(.0090, -.002, 0), (.0090, .0022, 0), (.0084, .0030, 0), (.0062, .0030, 0), (0, .0030, 0)], ["H_Gun", "H_Black"], 32, f"Clip_Eye{s}0"); ring(frame(p + n * .0150, n), [(.0066, 0, 0), (.0066, .0028, 0), (.0056, .0036, 0), (.0042, .0032, 0), (.0038, .0018, 1), (.0035, .0016, 1), (.0033, .0022, 2), (.0022, .0030, 2), (.0010, .0034, 2), (0, .0035, 2)], ["H_Gun", "H_Black", "H_BoltLamp"], 32, f"Clip_Bolt{s}0")
    c5, c6 = V(P_[5]), V(P_[6]); ax = (c6 - c5).normalized(); cq = c5.lerp(c6, 1.05); ring(frame(cq, ax) @ Matrix.Diagonal((1, 1, 1, 1)), [(.0056, -.0068, 0), (.0070, -.0068, 0), (.0074, -.0062, 0), (.0074, .0062, 0), (.0070, .0068, 0), (.0056, .0068, 0)], ["H_Gun"], 40, f"Clip{s}0")
    e_ = p + n * .0135; bar(f"Clip_Strap{s}0", spline([(e_ + (cq - e_) * k_ + n * h_)[:] for k_, h_ in ((.10, 0), (.40, .0002), (.62, .0016), (.80, .0040))], 20), .0066, .0013, n, "H_Gun", HD, 6., 20, 0)
    c9, c10 = V(P_[9]), V(P_[10]); ax = (c10 - c9).normalized(); cq = c9.lerp(c10, .35); ring(frame(cq, ax), [(.0062, -.0098, 0), (.0076, -.0098, 0), (.0082, -.0091, 0), (.0082, .0091, 0), (.0076, .0098, 0), (.0062, .0098, 0)], ["H_Gun"], 40, f"Clip{s}1"); CLIP1 = globals().setdefault("CLIP1", {}); CLIP1[s] = (cq, n); CLIP_AX = globals().setdefault("CLIP_AX", {}); CLIP_AX[s] = V((ax.x, ax.y, ax.z)).normalized()
    # round blue housing: cone with the socket of the hoses
    T_ = trace("B", .014, s < 0); relief(f"Hub{s}", T_, bz([(268, 480), (325, 463), (365, 489), (385, 562), (371, 578), (373, 608), (386, 626), (370, 657), (352, 668), (262, 663), (240, 626), (223, 560), (240, 520)]), .0140, "H_Blue", .0040, [([(a, b) for a, b in zip((pp([(268, 580)])[0][0] + .0345 * np.cos(np.linspace(0, 2 * math.pi, 80, endpoint=False))), (pp([(268, 580)])[0][1] + .0365 * np.sin(np.linspace(0, 2 * math.pi, 80, endpoint=False))))], .0020, .0016), (pp([(337, 545), (341, 544), (346, 567), (342, 568)]), -.0030, .0008, 1)], .0022, mats=["H_Blue", "H_Black"], skirt=.016)
    p, n = spot("B", 268, 580, s < 0, .014); n = V((s * .42, .90, 0)).normalized(); Q = on(n, (0, 0, 1), p + n * .008)
    ring(Q, [(.0275, -.006, 0), (.0275, .0026, 0), (.0266, .0038, 0), (.0256, .0038, 1), (.0250, .0038, 1), (.0246, .0064, 0), (.0238, .0074, 0), (.0184, .0142, 0), (.0174, .0148, 0), (.0166, .0142, 0), (.0160, .0128, 1), (.0150, .0120, 1), (.0146, .0136, 0), (.0136, .0140, 0), (.0128, .0124, 1), (.0110, .0116, 1), (.0106, .0160, 0), (.0098, .0170, 0), (0, .0170, 0)], ["H_Gun", "H_Black"], name=f"Hub_Cone{s}", n=80)
    for i, a_ in enumerate((.62, 2.70, 4.70)):
        qa = Q @ Matrix.Rotation(a_, 4, "Z") @ Matrix.Translation((.0215, 0, .0102)) @ Matrix.Rotation(.90, 4, "Y"); slab(f"Hub_Notch{s}{i}", qa @ Matrix.Translation((0, 0, .0002)), [(-.0050, -.0046), (.0050, -.0034), (.0050, .0034), (-.0050, .0046)], .0004, "H_Dark", HD, .0002)
    for nm_, x_, y_, r_ in (("Screw", 335, 511, .0072), ("Rivet", 331, 645, .0026)): p, n1 = spot("B", x_, y_, s < 0, .014); bolt(f"Hub_{nm_}{s}", p + n1 * .0135, n1, r_, lamp=nm_ == "Screw")
    hub = Q @ V((0, 0, .018)); plug(f"Hub_Plug{s}", hub, n, .0098, .016)
    # hoses: every point is read off two pictures
    fr = s > 0; wr = lambda P_: [(flipx(p) if fr else p)[:] for p in P_]
    sp, sn = spot("R", 360 if s > 0 else 352, 398, fr); sd = V((s * .62, .78, .05) if s > 0 else (-.90, .42, .04)).normalized(); plug(f"Side_Plug{s}", sp - sd * .006, sd, .0092, .022 if s > 0 else .017); pipe(f"Hose_Low_M{s}", [(sp + sd * .010)[:]] + wr([tri(R=(x_, y_), B=(b_, y_)) for x_, b_, y_ in ((290, 832, 398), (230, 868, 408), (160, 912, 445), (100, 916, 510), (90, 872, 560), (106, 790, 590))]) + [(hub + n * .026)[:], (hub + n * .010)[:]], .0062, "H_HoseM")
    pipe(f"Hose_Low_R{s}", [(lambda h: h[0] + h[1] * .006)(spot("B", mx(x_), 322, False, .004))[:] for x_ in (274, 262)] + wr([tri(R=(x_, y_), B=(b_, y_)) for x_, b_, y_ in ((138, 722, 333), (112, 766, 350), (92, 800, 420), (90, 803, 480), (99, 788, 530), (112, 762, 562), (124, 726, 578))]) + [(hub + n * .006)[:]], .0055, "H_HoseR"); q = tri(R=(140, 338), B=(718, 331)); q = flipx(q) if fr else q; pass
    rt = tri(R=(318, 188), B=(712, 190)); rt = flipx(rt) if fr else rt; rd = V((s * .70, .10, .70)).normalized(); tb = hit(rt + rd * .1, -rd)[0]; port(f"Top_Plug{s}", tb + rd * .003, rd, .0150, (rt - tb).length - .001, k=1.32)
    st = tri(F=(507, 160), L=(279, 180), R=(740, 178)) if s < 0 else tri(F=(512, 150), L=(303, 155), R=(712, 145)); X, er_ = hoses.fit(("M", s), st, None, rt + rd * .002, rd[:]); X = X if s > 0 else hoses.apart(X, HX[1], .0144); HX = {**(globals().get("HX") or {}), s: X}; print("HOSE M", s, er_); d_ = V(X[2] - X[0]).normalized(); pipe(f"Hose_Top_M{s}", [(st - n0 * .010)[:]] + [tuple(q) for q in X[::9]] + [tuple(X[-1])] * (len(X) % 9 != 1) + [(rt - rd * .006)[:]], .0067, "H_HoseM")          # the two cross in the mouth of the turret
    if s > 0: ft = tri(F=(712, 190), L=(537, 183)); fd = V((.50, -.07, .86)).normalized(); ring(frame(ft - fd * .0400, fd), [(.0172, -.012, 0), (.0172, .0050, 0), (.0166, .0056, 1), (.0166, .0066, 1), (.0172, .0072, 0), (.0172, .0200, 0), (.0166, .0206, 1), (.0166, .0220, 1), (.0176, .0226, 1), (.0176, .0372, 1), (.0168, .0396, 1), (.0150, .0400, 1), (.0136, .0400, 1), (.0130, .0384, 1), (.0100, .0376, 1), (0, .0376, 1)], ["H_Gun", "H_Rubber"], 56, "Red_Collar")
    else: ft = tri(F=(308, 192), R=(545, 193)); fd = V((-.45, -.05, .9)).normalized(); ring(frame(ft - fd * .006, fd), [(.0150, -.012, 0), (.0150, .0030, 0), (.0140, .0052, 0), (.0110, .0060, 0), (.0080, .0056, 0), (0, .0050, 0)], ["H_Blue"], 48, "Red_Seat")
    rp_, rn_ = spot("B", mx(437), 280, False, .0135); rq = rp_ + rn_ * .0085 + V((0, -.0105, .0005)); rv = V((0, .38, 1)).normalized()
    ed_ = V((0, -.22, 1)).normalized(); X, _ = hoses.red(s, ft + fd * (.002 if s > 0 else .004), fd[:], rq + rv * .024, ed_[:], .0005); X = hoses.apart(X, HX[s], .0146); dd_ = np.linalg.norm(X[:, None] - HX[s][None], axis=2); print("HOSE R", s, "gap", dd_.min().round(4), "end", X[-1].round(4), (rq + rv * .024)[:]); pipe(f"Hose_Top_R{s}", [(ft - fd * .004)[:]] + [tuple(q) for q in X[::7]] + [tuple(X[-1])] * (len(X) % 7 != 1) + [tuple(X[-1] - np.array(ed_) * .012)], .0062, "H_HoseR")
p, n = BACK(0, 1.455); Q = on(n, (0, 0, 1), p); H_ = Q @ Matrix.Scale(1.30, 4)                                          # hinge: bracket right across, two ears, pin, block with louvres
relief("Hinge_Plate", trace("B", .0180), fil(pp([(378, 518), (580, 518), (577, 582), (381, 582)]), .002), .0180, "H_Dark", .0020, [], .0020)
relief("Hinge_Plate_Low", trace("B", .009), fil(pp([(381, 578), (577, 578), (573, 654), (384, 654)]), .002), .0090, "H_Dark", .0020, [], .0020)
hv = lambda Y: at("B", 478, 400 + Y / 1.607, 1, .16).z - p.z; HX = lambda w_: w_ / 3238.; box_ = lambda nm_, u, y0, y1, w_, h0, h1, mat, rr=.0012, feats=(), rd_=.0016: relief(nm_, plane(Q @ Matrix.Translation((u, (hv(y0) + hv(y1)) / 2, h0))), round_rect(HX(w_), abs(hv(y0) - hv(y1)), rr), h1 - h0, mat, rd_, feats, .0014, skirt=.004, mats=list(mat) if isinstance(mat, tuple) else None)
for a in (-1, 1): bolt(f"Hinge_Screw{a}", (lambda h: h[0] + h[1] * .0175)(spot("B", 478 - a * 82, 535, False, .009)), BACK(a * .036, 1.4800)[1], .0062, lamp=True)
box_("Hinge_Tongue", 0, 128, 236, 68, .006, .0150, ("H_Gun", "H_CrownR"), .0014, [(fil([(-HX(23), -.0030), (HX(23), -.0030), (HX(23), .0240), (-HX(23), .0240)], .0008), -.0060, .0007, 1)])
HP = Q @ Matrix.Translation((0, hv(262), .0165)) @ Matrix.Rotation(math.pi / 2, 4, "Y"); lathe("Hinge_Pin", HP, [(0, -.0282), (.0030, -.0282), (.0036, -.0276), (.0036, -.0258), (.0046, -.0254), (.0046, -.0236), (.0070, -.0234), (.0074, -.0228), (.0074, -.0174), (.0070, -.0168), (.0040, -.0168), (.0040, .0168), (.0070, .0168), (.0074, .0174), (.0074, .0228), (.0070, .0234), (.0046, .0236), (.0046, .0254), (.0036, .0258), (.0036, .0276), (.0030, .0282), (0, .0282)], "H_Gun", HD, 32); lathe("Hinge_Barrel", HP, [(0, -.0112), (.0070, -.0112), (.0076, -.0104), (.0076, .0104), (.0070, .0112), (0, .0112)], "H_Gun", HD, 36)
for a in (-1, 1): slab(f"Hinge_Ear{a}", Q @ Matrix.Translation((a * .0143, hv(262), .0165)) @ Matrix(((0, 0, 1, -.0022), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), fil([(.0200, -.0120), (.0200, -.0030), (.0080, .0072), (-.0040, .0092), (-.0100, .0050), (-.0100, -.0120)] if (Q.to_3x3() @ V((0, 1, 0))).z > 0 else [(-.0200, -.0120), (-.0200, -.0030), (-.0080, .0072), (.0040, .0092), (.0100, .0050), (.0100, -.0120)], .003), .0044, "H_Gun", HD, .0008)
box_("Hinge_Lip", 0, 292, 318, 154, .006, .0190, "H_Gun"); box_("Hinge_Block", 0, 314, 428, 128, .006, .0140, "H_Dark"); [box_(f"Hinge_Leg{a}", a * HX(62), 312, 442, 30, .006, .0185, "H_Gun") for a in (-1, 1)]
for i in range(8): slab(f"Hinge_Louvre{i}", Q @ Matrix.Translation((0, hv(328 + i * 12.5), .0138)) @ Matrix.Rotation(-.55, 4, "X"), round_rect(HX(88), .0029, .0006), .0014, "H_Dark", HD, .0004)
# magenta rim round the opening for the neck
P_ = [sk(math.radians(a), 0)[0] for a in ()]; rim = []
for a in np.linspace(math.radians(24), math.radians(336), 130):
    lo, hi = -1.2, .2
    for _ in range(40):
        m_ = (lo + hi) / 2; q = sk(a, m_)[0]; lo, hi = (m_, hi) if q.z < cut(q) else (lo, m_)
    rim.append(sk(a, hi, .001))
def edge(nape, leg, s): return [(at("B", 478 + (478 - x_) * -s if s < 0 else x_, y_, 1, Y_) if 1 else None)[:] for x_, y_, Y_ in nape] + [tri(**{"L" if s > 0 else "R": (a_, y_), "B": (b_ if s > 0 else 956 - b_, y_)})[:] for b_, y_, l_, r_ in leg for a_ in (l_ if s > 0 else r_,)]
sides = []
for s in (1, -1):
    ou = edge([(478, 668, .150), (430, 669, .149), (385, 675, .144), (320, 686, .131), (262, 698, .118)], [(222, 735, 780, 107), (221, 768, 770, 131), (232, 804, 752, 158), (256, 840, 730, 196), (283, 868, 709, 230), (308, 890, 690, 256)], s)
    inn = edge([(478, 712, .139), (430, 713, .138), (385, 717, .133), (330, 728, .118), (292, 744, .098)], [(274, 765, 650, 219), (276, 790, 640, 238), (284, 815, 627, 252), (298, 840, 611, 265), (314, 862, 594, 280), (326, 881, 580, 293)], s)
    sides.append([spline(np.array(q), 70) for q in (ou, inn)])
soft = lambda X: [X.__setitem__(slice(1, -1), X[1:-1] * .5 + (X[2:] + X[:-2]) * .25) for _ in range(90)] and X
OU, IN = [soft(np.concatenate([sides[1][k_][:0:-1], sides[0][k_]])) for k_ in (0, 1)]; m_ = len(OU); T_ = np.gradient((OU + IN) / 2, axis=0); T_ /= np.linalg.norm(T_, axis=1)[:, None]; WV = IN - OU; NN = np.cross(T_, WV); NN /= np.linalg.norm(NN, axis=1)[:, None]; NN *= np.sign(NN[m_ // 2, 1]); arch_n = NN
leg_ = np.clip((np.abs(np.arange(m_) - m_ // 2) - 24) / 22, 0, 1); leg_ = leg_ * leg_ * (3 - 2 * leg_); US = np.unique(np.r_[np.linspace(0, 1, 61), .015, .985])
sm = lambda a_: np.clip(a_, 0, 1) ** 2 * (3 - 2 * np.clip(a_, 0, 1)); gr_ = lambda c_, w_: 1 - sm(abs(US - c_) / w_); rnd = np.sqrt(np.clip(1 - (np.clip(abs(US - .5) - .45, 0, .05) / .05) ** 2, 0, 1)); rnd2 = np.sqrt(np.clip(1 - (np.clip(abs(US - .5) - .36, 0, .14) / .14) ** 2, 0, 1)); US_ = US
rows_ = []
for i in range(m_):
    k_ = leg_[i]; e_ = min(1, (min(i, m_ - 1 - i) + .15) / 5); e_ = math.sqrt(1 - (1 - e_) ** 2); rn_ = rnd * (1 - k_) + rnd2 * k_; top_ = (.0052 + .0030 * k_) * e_ * rn_ - k_ * .0014 * gr_(.80, .03) - (1 - k_) * .0012 * gr_(.86, .03); bot_ = -.0052 * rn_ * e_ + e_ * k_ * (.0050 * gr_(.20, .045) + .0034 * gr_(.40, .07) + .0030 * gr_(.66, .07))
    lo_ = [OU[i] + WV[i] * u_ + NN[i] * h_ for u_, h_ in zip(US, top_)] + [OU[i] + WV[i] * u_ + NN[i] * h_ for u_, h_ in zip(US[::-1], bot_[::-1])]; rows_.append(lo_)
n_ = len(rows_[0]); vv = [tuple(q) for l_ in rows_ for q in l_]; ff = [(j * n_ + i, j * n_ + (i + 1) % n_, (j + 1) * n_ + (i + 1) % n_, (j + 1) * n_ + i) for j in range(m_ - 1) for i in range(n_)]
nu_ = len(US)
for j, o_ in ((0, 1), (m_ - 1, -1)): ff += [(j * n_ + i, j * n_ + i + 1, j * n_ + n_ - 2 - i, j * n_ + n_ - 1 - i)[::o_] for i in range(nu_ - 1)]
AO = part("Nape_Arch", vv, ff, "H_Magenta", HD, [(i / n_ * 6, j / m_ * 14) for j in range(m_) for i in range(n_)], 50); bm_ = bmesh.new(); bm_.from_mesh(AO.data); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); bm_.to_mesh(AO.data); bm_.free(); AO.data.materials.append(bpy.data.materials["H_Pleat"])
for q_ in AO.data.polygons:
    if abs(leg_[min(m_ - 1, q_.index // n_)]) > .5 and nu_ - 2 < q_.index % n_ or q_.index >= (m_ - 1) * n_: q_.material_index = 1
ab_ = BVHTree.FromPolygons([v.co.copy() for v in AO.data.vertices], [tuple(p.vertices) for p in AO.data.polygons])
for s in (1, -1):          # strap of the hose clip, screwed flat on the rim
    cq, n = CLIP1[s]; seat_ = []
    for x_, y_ in ((284, 708), (285, 718), (287, 728)): o_, k_, *_ = ab_.ray_cast(at("B", x_ if s > 0 else 957 - x_, y_, 1, .40), V((0, -1, 0))); k_ = k_ if k_.y > 0 else -k_; seat_.append((o_ + k_ * .0016, k_))
    top_s = cq + V((0, .0078, .0010)); ax_ = (V(c10) - V(c9)).normalized() if 0 else CLIP_AX[s]; pth = spline([(cq + V((0, .0030, .0084)))[:], (cq + V((0, .0092, .0022)))[:], (cq + V((0, .0088, -.0040)))[:]] + [q[0][:] for q in seat_], 40); part(f"Clip_Strap{s}1", [tuple(V(p) + ax_ * a + V((0, h, 0))) for p in pth for a, h in ((-.0088, 0), (-.0088, .0010), (-.0082, .0016), (.0082, .0016), (.0088, .0010), (.0088, 0))], [(j * 6 + i, j * 6 + (i + 1) % 6, j * 6 + 6 + (i + 1) % 6, j * 6 + 6 + i) for j in range(39) for i in range(6)] + [tuple(range(6)), tuple(39 * 6 + i for i in range(6))], "H_Gun", HD, None, 25); (lambda b_: (b_.from_mesh(PARTS[-1].data), bmesh.ops.recalc_face_normals(b_, faces=b_.faces), b_.to_mesh(PARTS[-1].data), b_.free()))(bmesh.new()); 0 and bar("", pth, .0090, .0013, seat_[1][1], "H_Gun", HD, 6., 20, 0)
for s in (1, -1): i_ = m_ // 2 + s * 36; bolt(f"Rim_Screw{s}", V(OU[i_] + WV[i_] * .46 + NN[i_] * .0060), V(NN[i_]), .0055)
bar("Nape_Lip", (IN - NN * .003 - WV * .10)[m_ // 2 - 44:m_ // 2 + 45], .0050, .0050, NN[m_ // 2 - 44:m_ // 2 + 45], "H_Cushion", HD, 2.6, 20)
tp, tn = TOP(-.004, -.025); tn = V((0, 0, 1)); lathe("Crown_Seat", frame(tp - tn * .002, tn), [(.0300, 0, 0), (.0290, .0040, 0), (.0230, .0060, 0), (.0215, .0120, 0)], "H_Gun", HD, 48, 25); port("Crown_Plug", tp + tn * .004, tn, .0146, 1.7012 - tp.z - .004); bn = V((0, .52, .854)); bm = V((-.002, .1120, 1.6550)); bp = hit(bm, -bn)[0]; bk = (bm - bp).length / .0250; print("NAPE", bk); lathe("Nape_Seat", frame(bp - bn * .002, bn) @ Matrix.Diagonal((.84, .84, bk, 1)), [(.0290, -.010, 0), (.0290, .0000, 0), (.0280, .0040, 0), (.0236, .0056, 0), (.0226, .0076, 0), (.0222, .0180, 0), (.0212, .0190, 1), (.0212, .0200, 1), (.0224, .0208, 0), (.0224, .0236, 0), (.0206, .0258, 0), (.0170, .0270, 0), (.0150, .0262, 1), (.0110, .0262, 1)], ["H_Gun", "H_Black"], HD, 48, 25)
ribbed("Ribbed_Hose", [(tp.x, tp.y, 1.693)] + (lambda q: [tuple(p) for p in q[::9]] + [tuple(q[-1]), tuple(q[-1] - np.array((0, .20, .98)) * .006)])(hoses.fit(("K", 0), (tp.x, tp.y, 1.7012), (0, 0, 1), bm[:], V((0, .20, .98)).normalized()[:])[0]), .0112, "H_Rubber", 17)

for s in (1, -1):          # woven black strap beside the headband, from the crown down behind the socket
    P_ = [tri(L=(a, y_), B=(b, y_)) for a, b, y_ in ((530, 408, 153), (572, 378, 160), (612, 342, 171), (652, 308, 190), (690, 282, 212), (733, 262, 243), (756, 250, 260))]; P_ = [flipx(q) if s < 0 else q for q in P_]; X = spline([(q + (q - V((0, .02, 1.50))).normalized() * .0008)[:] for q in P_], 60); bar(f"Crown_Strap{s}", X, .0085, .0046, np.array([(V(q) - V((0, .02, 1.50))).normalized()[:] for q in X]), "H_Braid", HD, 3.2, 24, 0)
X = spline([spot("L", x_, y_, False, .012)[0][:] for x_, y_ in ((588, 176), (612, 196), (636, 224), (649, 262), (654, 316))], 60); tube("Lead_Crown", X, .0021, "H_HoseM", HD, 10)          # thin lead from the front socket over the red hose
for s in (1, -1):                         # soft pads inside the ear cups, seen from behind through the opening
    c_ = at("B", 478 - s * (158 if s > 0 else 134), 782 if s > 0 else 768, 1, .035 if s > 0 else .046); A_ = V((s * .30, .95, 0)).normalized(); u_, w2 = V((0, 0, 1)), V((0, 0, 1)).cross(A_).normalized(); u_ = (u_ * .97 + w2 * (s * .24 if w2.x > 0 else -s * .24)).normalized(); w2 = u_.cross(A_).normalized(); X = np.array([(c_ + u_ * (.0205 * math.sin(k_)) + w2 * (.0100 * math.cos(k_)))[:] for k_ in np.linspace(0, 2 * math.pi, 61)]); bar(f"Ear_Pad{s}", X, .0125, .0110, A_, "H_Cushion", HD, 2.2, 24, 0)
# ---- face: jaw, eyes, respirator
def dome(name, F_, r, h, mat, n=56, m=18, x2=1.): return part(name, [F_ @ V((r * math.sin(b) * math.cos(a) * x2, r * math.sin(b) * math.sin(a), h * math.cos(b))) for b in np.linspace(.0001, math.pi / 2, m) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))], mat, HD, None, 80)
def on_dome(F_, r, h, a, b, off): k = math.sqrt(max(0, 1 - (a * a + b * b) / r / r)); nn_ = V((a / r ** 2, b / r ** 2, k / h)).normalized(); return F_ @ (V((a, b, h * k)) + nn_ * off)
def slit(name, F_, r, h, loops, off, mat):
    loops = [tuple(np.array(a) + (np.array(b) - np.array(a)) * i / m) for a, b in zip(loops, loops[1:] + loops[:1]) for m in [max(1, int(np.hypot(*(np.array(b) - np.array(a))) / .0015))] for i in range(m)]
    q, _, T, *_ = delaunay_2d_cdt([V(p) for p in loops] + [V((a, b)) for a in np.arange(-.03, .03, .0017) for b in np.arange(-.03, .03, .0017) if _in(V((a, b)), [V(p) for p in loops])], [(i, (i + 1) % len(loops)) for i in range(len(loops))], [], 1, 1e-8); return part(name, [on_dome(F_, r, h, p.x, p.y, off) for p in q], [tuple(t) for t in T], mat, HD, None, 80)
eg = tri(F=(361, 555), R=(733, 558)) + V((0, .011, 0)); EG = on(V((-.35, -1, -.07)), (0, 0, 1), eg)                      # green eye, wearer's right: an eyeball deep in a wide funnel, under a hood
fx = 1 if (EG.to_3x3() @ V((1, 0, 0))).x < 0 else -1
#  angle from the nose side over the top to the temple and on under the eye: crest of the hood (radius, height), outer edge (radius, height)
HOOD = np.array([(-30, .0530, .0050, .0570, -.0020), (0, .0530, .0055, .0572, -.0015), (30, .0530, .0060, .0584, -.0010), (48, .0534, .0064, .0622, -.0014), (66, .0538, .0066, .0700, -.0024), (78, .0538, .0067, .0752, -.0030), (87, .0538, .0068, .0806, -.0035), (100, .0538, .0068, .0808, -.0038), (112, .0538, .0068, .0822, -.0040), (131, .0538, .0060, .0824, -.0044), (138, .0530, .0040, .0640, -.0050), (155, .0515, -.0010, .0560, -.0080), (180, .0506, -.0050, .0540, -.0110), (225, .0500, -.0050, .0532, -.0100), (270, .0500, -.0020, .0534, -.0070), (305, .0515, .0020, .0560, -.0040), (330, .0530, .0050, .0570, -.0020)])
HN = 192; rows_ = []
for a_ in np.linspace(0, 360, HN, endpoint=False):
    ri, zi, ro_, zo = (float(np.interp(a_, HOOD[1:, 0].tolist() + [360], HOOD[1:, i].tolist() + [HOOD[1, i]])) for i in (1, 2, 3, 4)); ch = min(.0042, (ro_ - ri) * .45); e_ = 1 + .05 * math.cos(math.radians(a_)) ** 2
    pr = [(ro_ - .008, -.050), (ro_ - .0015, -.022), (ro_, zo - .0050), (ro_, zo - .0036), (ro_ - .0004, zo - .0029), (ro_ - ch, zo + .0006), (ro_ - ch - .0005, zo + .0010)] + [(ro_ - ch - .0005 + (ri + .0008 - ro_ + ch + .0005) * k_, zo + .0010 + (zi - zo - .0010) * k_ + .0010 * math.sin(math.pi * k_)) for k_ in (.33, .67, 1.)] + [(ri + .0002, zi - .0001), (ri - .0002, zi - .0007), (ri - .0010, zi - .0050), (.0495 if ri > .052 else ri - .0010, -.0050)]          # outer wall, bright chamfer, face, crest, down into the groove
    pr += [(.0466 * e_, -.0050), (.0464 * e_, .0062), (.0461 * e_, .0092), (.0457 * e_, .0101), (.0452 * e_, .0102), (.0448 * e_, .0098), (.0434 * e_, .0078), (.0420 * e_, .0056), (.0410 * e_, .0036), (.0404 * e_, .0022), (.0400 * e_, -.0040), (.0396 * e_, -.0110)]          # ring: one broad slope from its crest down to the eyeball
    sh_ = lambda q_, i_: 0 if i_ < 19 else min(1, (.0448 * e_ - q_) / (.0044 * e_)) if q_ < .0448 * e_ else 0          # how far this row has moved with the opening
    rows_.append([(-fx * (q_ * math.cos(math.radians(a_)) - .0055 * sh_(q_, i_)), q_ * math.sin(math.radians(a_)) - .0032 * sh_(q_, i_), z_) for i_, (q_, z_) in enumerate(pr)])
k_ = len(rows_[0]); part("EyeG_Housing", [EG @ V(q_) for l_ in rows_ for q_ in l_], [(j * k_ + i, j * k_ + i + 1, (j + 1) % HN * k_ + i + 1, (j + 1) % HN * k_ + i) for j in range(HN) for i in range(k_ - 1)], ["H_Blue", "H_Black", "H_GreenDim", "H_BlueEdge", "H_BlueRim"], HD, [(i * .04, j / HN * 4) for j in range(HN) for i in range(k_)], 24)
hs_ = PARTS[-1]; bm_ = bmesh.new(); bm_.from_mesh(hs_.data); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); bm_.to_mesh(hs_.data); bm_.free(); f_ = hs_.data.polygons[4]; (f_.normal.dot(EG.to_3x3() @ V((0, 0, 1))) < 0) and hs_.data.flip_normals()
for q_ in hs_.data.polygons: i = q_.index % (k_ - 1); q_.material_index = 1 if i in (12, 13, 23) else 2 if i == 24 else 3 if i == 22 else 4 if i in (18, 19, 20, 21) else 0
iv = EG.inverted()
for v in PARTS[-1].data.vertices: v.co.x -= max(0, -.012 - (iv @ v.co).z) * .62          # its foot leans over to the temple, clear of the display
ED = EG @ Matrix.Translation((fx * .0055, -.0032, -.0035)) @ Matrix.Diagonal((1.06, .985, 1, 1)); dome("EyeG_Dome", ED, .0388, .0362, "H_Eye", 80, 28)
lens = lambda L_, w_, a_: [(math.cos(a_) * u - math.sin(a_) * v_, math.sin(a_) * u + math.cos(a_) * v_) for u, v_ in [(L_ * c_, w_ * (1 - c_ * c_) * (1 if t < math.pi else -1)) for t in np.linspace(0, 2 * math.pi, 40, endpoint=False) for c_ in [math.cos(t)]]]
G2 = ED; lid = lambda P_, a_: [(fx * .0012 + math.cos(a_) * u - math.sin(a_) * v_, .0010 + math.sin(a_) * u + math.cos(a_) * v_) for u, v_ in P_]
cut_ = lambda k: [(.0222 * k * math.cos(t), (.0038 if t < math.pi else .0048) * k * math.copysign(abs(math.sin(t)) ** 1.0, math.sin(t))) for t in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
pocket("EyeG_Dome", G2 @ Matrix.Translation((0, 0, .0362)), lid(cut_(1.10), fx * .27), .0120); slit("EyeG_Light", G2, .0388, .0362, lid(cut_(1.085), fx * .27), -.0022, "H_GreenEye")
pol = lambda P_: [(-fx * r_ * math.cos(math.radians(a_)), r_ * math.sin(math.radians(a_))) for r_, a_ in P_]          # angle from the nose side over the top to the temple
arc = lambda r0, a0, a1, k_=40: [(r0, a) for a in np.linspace(a0, a1, k_)]
BROW = [tuple(q) for q in spline([(.0590, -30), (.0598, -6), (.0590, 18), (.0612, 45), (.0672, 66), (.0745, 90), (.0762, 112), (.0768, 130)], 60)] + [(.0755, 134)]
q = tri(F=(196, 508), R=(591, 505)); Q = on(V((-1.0, -.48, .0)), (0, 0, 1), q - V((-1.0, -.48, 0)).normalized() * .0120) @ Matrix.Scale(.79, 4); ring(Q, [(.0280, -.020, 0), (.0280, .0050, 0), (.0272, .0076, 0), (.0246, .0106, 0), (.0190, .0140, 0), (.0178, .0144, 0), (.0172, .0134, 1), (.0166, .0134, 1), (.0160, .0142, 0), (.0150, .0140, 0), (.0116, .0122, 0), (.0104, .0122, 0), (.0100, .0126, 0), (.0096, .0156, 0), (.0086, .0166, 0), (0, .0168, 0)], ["H_Blue", "H_Black"], name="Knob_R"); slab("Knob_R_Slot", Q @ Matrix.Rotation(.87, 4, "Z") @ Matrix.Translation((0, 0, .0166)), round_rect(.0130, .0032, .001), .0005, "H_Black", HD, 0)
q = tri(F=(240, 500), R=(664, 502)); n = V((-.80, -.60, 0)).normalized(); Q = on(n, (0, 0, 1), q - n * .0040 + V((0, .001, .001))) @ Matrix.Scale(.94, 4); ring(Q, [(.0146, -.009, 2), (.0146, .0036, 2), (.0156, .0042, 0), (.0156, .0066, 0), (.0148, .0080, 0), (.0122, .0084, 0), (.0106, .0078, 0), (.0098, .0060, 0), (.0094, .0030, 0), (.0091, .0026, 1), (.0064, .0026, 1), (.0060, .0019, 3), (0, .0019, 3)], ["H_Bronze", "H_RedMid", "H_Dark", "H_RedMid"], 48, "Lamp_R"); [slab(f"Lamp_R_Tab{i}", Q @ Matrix.Rotation(a_, 4, "Z") @ Matrix.Translation((.0160, 0, -.002)), round_rect(.0100, .0085, .002), .0075, "H_Bronze", HD, .0014) for i, a_ in enumerate((.5, 3.6))]
for i in (0,): p, n = spot("R", 595, 583, False, .012); ring(frame(p + n * .0112, n), [(.0064, -.004, 1), (.0063, .0014, 1), (.0056, .0016, 0), (.0046, .0040, 0), (.0026, .0056, 0), (0, .0062, 0)], ["H_Red", "H_BlueJaw"], 26, f"Lamp_Small{i}")
ER = on(V((.40, -1, .0)), (0, 0, 1), tri(F=(638, 560), L=(339, 562)) + V((-.0050, .005, 0))); ER0 = ER; ER = Matrix.Translation(ER.to_3x3() @ V((0, 0, .0050))) @ ER @ Matrix.Diagonal((.90, 1, 1, 1)); lathe("EyeR_Skirt", ER, [(.0397, -.016, 0), (.0397, -.0012, 0), (.0390, .0002, 0), (.0370, .0010, 0)], "H_BlueEye", HD, 96, 25); lathe("EyeR_Seat", Matrix.Translation((-.0030, .0005, 0)) @ ER0 @ Matrix.Diagonal((1, .96, 1, 1)), [(.0390, -.030, 0), (.0436, -.010, 0), (.0436, -.0040, 0), (.0428, -.0020, 0), (.0412, -.0012, 0), (.0390, .0010, 0), (.0330, .0010, 0)], "H_BlueEye", HD, 96, 25); dome("EyeR_Dome", ER, .0394, .0195, "H_BlueEye", 80, 28); G2 = ER; fy = 1 if (ER.to_3x3() @ V((1, 0, 0))).x > 0 else -1; ro = lambda P_, a, y0=0.: [(math.cos(a) * u - math.sin(a) * (v_ + y0), math.sin(a) * u + math.cos(a) * (v_ + y0)) for u, v_ in P_]     # red slit eye: a steel shutter
pocket("EyeR_Dome", G2 @ Matrix.Translation((0, 0, .0195)), ro(fil([(-fy * .0332, -.0114), (fy * .0290, -.0106), (fy * .0294, .0050), (-fy * .0332, .0050)], .0050), fy * .16), .0150); tray = lambda u, v_: -.0004 - .0062 * min(1, max(0, (v_ + .0122) / .0112)) ** .8 * min(1, max(0, (u + .0336) / .0022)) * min(1, max(0, (.0298 - u) / .0016)) * min(1, max(0, (.0050 - v_) / .0010))          # depth below the shutter
ra_ = lambda u, v_: ro([(fy * u, v_)], fy * .16)[0]; TU, TV = np.linspace(-.0336, .0298, 61), np.linspace(.0050, -.0122, 27)
part("EyeR_Tray", [on_dome(ER, .0394, .0195, *ra_(u, v_), tray(u, v_)) for v_ in TV for u in TU], [(j * 61 + i, j * 61 + i + 1, (j + 1) * 61 + i + 1, (j + 1) * 61 + i) for j in range(26) for i in range(60)], ["H_Lip", "H_SlitBack"], HD, None, 50); tr_ = PARTS[-1]
if tr_.data.polygons[800].normal.dot(ER.to_3x3() @ V((0, 0, 1))) < 0: tr_.data.flip_normals()
for q_ in tr_.data.polygons: q_.material_index = int(TV[q_.index // 60] > -.0050)
lb_ = np.linspace(-.0322, .0252, 40); X = np.array([on_dome(ER, .0394, .0195, *ra_(u, .0008), -.0034)[:] for u in lb_]); bar("EyeR_Light", X, .0042, .0028, np.array((ER.to_3x3() @ V((0, 0, 1)))[:]), "H_RedEye", HD, 2.2, 32, .75)
run_ = lambda P_, s_=.0006: [tuple(np.array(a) + (np.array(b) - np.array(a)) * i / m) for a, b in zip(P_, P_[1:]) for m in [max(1, int(np.hypot(*(np.array(b) - np.array(a))) / s_))] for i in range(m)] + [P_[-1]]; bend_ = lambda P_, r_: [P_[0]] + [tuple(V(p) + (V(a) - V(p)).normalized() * r_ * (1 - t_) ** 2 + (V(b) - V(p)).normalized() * r_ * t_ ** 2) for a, p, b in zip(P_, P_[1:], P_[2:]) for t_ in np.linspace(0, 1, 7)] + [P_[-1]]
tube("EyeR_Rim", np.array([on_dome(ER, .0394, .0195, *ra_(u, v_), -.0001)[:] for u, v_ in run_(bend_([(-.0332, .0016), (-.0332, -.0114), (.0290, -.0106), (.0293, -.0010)], .0050))]), .00030, "H_SlotRim", HD, 10)          # the edge of the slot catches the light: down the left end, along the bottom, up the right
tube("EyeR_Fold", np.array([on_dome(ER, .0394, .0195, *ra_(u, v_), tray(u, v_) + .0001)[:] for u, v_ in run_(bend_([(-.0322, -.0104), (-.0313, -.0056), (.0281, -.0056), (.0286, -.0098)], .0012))]), .00022, "H_SlotFold", HD, 8)          # fold of the tray under the bar, breaking down to its two ends
for i in (0, 1): pocket("EyeR_Dome", G2 @ Matrix.Translation((0, 0, .0195)), [(a + fy * (.0056 + .0092 * i), b + .0128 + .0014 * i) for a, b in round_rect(.0056, .0146, .0009)], .0135, "H_BlueEye"); slit(f"EyeR_Window{i}", G2, .0394, .0195, [(a + fy * (.0056 + .0092 * i), b + .0128 + .0014 * i) for a, b in round_rect(.0078, .0168, .0009)], -.0018, "H_BlueEye")
for i, (y0, h_, w_) in enumerate(((.0462, .0330, .0262), (-.0390, .0150, .0116))): relief(f"EyeR_Tab{i}", plane(ER0 @ Matrix.Translation((fy * .0062 if i == 0 else -fy * .0125, y0, -.010))), (fil([(-.0135, -.0165), (.0135, -.0165), (.0126, .0080), (.0082, .0160), (-.0082, .0160), (-.0126, .0080)], .004) if i == 0 else round_rect(w_, h_, .0050)), .0250 if i == 0 else .0180, "H_BlueEye", .0066, [], .0016, skirt=.008)
relief("EyeR_Hook", plane(ER @ Matrix.Translation((fy * .0408, -.0035, -.0080)) @ Matrix.Scale(.85, 4)), fil([(fy * a, b) for a, b in ((-.0110, .0085), (-.0010, .0060), (.0085, .0002), (.0098, -.0045), (.0060, -.0078), (-.0110, -.0078))], .0030), .0085, "H_BlueEye", .0024, [([(fy * .0035 + .0036 * math.cos(q_), -.0022 + .0036 * math.sin(q_)) for q_ in np.linspace(0, 2 * math.pi, 30, endpoint=False)], -.0024, .0010)], .0012, skirt=.012)
TL = lambda h_: trace("L", h_); TR = lambda h_: trace("R", h_)
relief("Cheek_L", TL(.021), fil(pp([(300, 660), (376, 660), (378, 662), (415, 662), (389, 698), (318, 698)]), .0008), .0120, "H_Rose", .0016, [(pp([(376, 681), (420, 678), (420, 683), (376, 683)]), -.0010, .0006)], .0016, off=.0090, skirt=.0140)
q = tri(F=(662, 688), L=(350, 690)); n = V((.72, -.69, .04)).normalized(); ring(frame(q - n * .008, n), [(.0112, -.012, 0), (.0122, .0000, 0), (.0122, .0050, 0), (.0114, .0074, 0), (.0098, .0088, 0), (.0088, .0090, 2), (.0078, .0076, 2), (.0070, .0076, 2), (.0066, .0084, 2), (.0050, .0084, 2), (.0044, .0072, 2), (.0038, .0070, 1), (0, .0076, 1)], ["H_Steel", "H_RedDim", "H_Dark"], 72, "Cheek_Button"); [tube(f"Cheek_Arm{i}", np.array([(q - n * .006)[:], tri(F=(640, y1), L=(332, y1 + 2))[:], at("F", x0, y0, 1, -.150)[:]]), .0036, "H_Steel", HD, 14, .3) for i, (x0, y0, y1) in enumerate(((612, 704, 692), (616, 746, 712)))]
# wearer's left: blue jaw with two rubber stops, dark plate with a screw, open foam in a steel gasket, stud
relief("Jaw_L", TL(.0120), fil(pp([(474, 601), (487, 603), (492, 616), (498, 645), (506, 690), (480, 713), (430, 737), (380, 753), (345, 752), (349, 716), (385, 702), (402, 699), (404, 690), (411, 679), (437, 663), (455, 645), (468, 620)]), .0016), .0120, "H_BlueJaw", .0028, [([(a, b) for a, b in pp([(480 + 15 * math.cos(q_), 646 + 15 * math.sin(q_)) for q_ in np.linspace(0, 2 * math.pi, 30, endpoint=False)])], -.0055, .0022), ([(a, b) for a, b in pp([(421 + 16 * math.cos(q_), 691 + 16 * math.sin(q_)) for q_ in np.linspace(0, 2 * math.pi, 30, endpoint=False)])], -.0055, .0022), (pp([(448, 722), (448, 715), (480, 694), (493, 692), (493, 697), (482, 700), (456, 721)]), -.0026, .0009)], .0015)
relief("Cheek_Plate", TL(.010), fil(pp([(476, 583), (452, 583), (430, 615), (394, 627), (330, 632), (312, 646), (314, 659), (410, 660), (440, 652), (480, 612)]), .003), .0100, "H_Dark", .0020, [], .0018); p, n = spot("L", 447, 626, False, .010); bolt("Cheek_Screw", p + n * .0096, n, .0046)
relief("Foam_Cheek", TL(.008), fil(pp([(300, 395), (440, 400), (497, 480), (497, 560), (470, 590), (430, 625), (300, 640), (284, 560), (286, 470)]), .008), .0080, "H_Foam", .0040, [], .0030, uvs=(20.6, 10.4), hexa=.0011)
gs = lambda P_: ((lambda H_: (spline([(q + m_ * .006)[:] for q, m_ in H_], 40), np.array([V(np.interp(i / 39 * (len(H_) - 1), range(len(H_)), [m_[c_] for _, m_ in H_]) for c_ in range(3)).normalized()[:] for i in range(40)])))([spot("L", x_, y_, False, .010) for x_, y_ in P_])); X, XN = gs([(436, 412), (468, 440), (492, 474), (500, 486)]); bar("Gasket", X, .0088, .0085, XN, "H_Blue", HD, 4., 28); X, XN = gs([(500, 480), (512, 535), (510, 595), (504, 640)]); bar("Gasket_Low", X, .0074, .0074, XN, "H_Dark", HD, 4., 28); ring(frame(X[24], X[26] - X[22]), [(.0100, -.005, 0), (.0108, -.003, 0), (.0108, .003, 0), (.0100, .005, 0)], ["H_Gun"], 32, "Gasket_Joint")
p, n = spot("L", 470, 548, False, .014); Q = frame(p + n * .008, n) @ Matrix.Scale(.86, 4); ring(Q, [(.0145, -.006, 0), (.0145, .0030, 0), (.0132, .0052, 0), (.0116, .0054, 0), (.0108, .0048, 0), (.0102, .0046, 0), (.0096, .0070, 2), (.0080, .0078, 2), (.0070, .0066, 2), (0, .0066, 2)], ["H_Purple", "H_Black", "H_Gun"], 40, "Stud"); slab("Stud_Slot", frame(Q @ V((0, 0, .0062)), n, (.3, 1.08, -1)), round_rect(.0110, .0024, .0006), .0006, "H_Bronze", HD, 0)
# wearer's right: one blue housing from the brow down to the jaw, three rubber stops, chrome lever
relief("Cheek_R", TR(.012), fil(pp([(588, 444), (618, 422), (655, 405), (700, 420), (705, 640), (748, 688), (738, 752), (690, 772), (640, 756), (590, 728), (548, 700), (552, 640), (566, 590), (560, 520), (551, 472), (566, 452)]), .004), .0120, "H_BlueJaw", .0030, [(pp([(550, 692), (572, 692), (603, 716), (595, 729), (590, 727), (597, 716), (571, 697), (551, 698)]), -.0024, .0010), ([(a, b) for a, b in pp([(594 + 16 * math.cos(q_), 645 + 16 * math.sin(q_)) for q_ in np.linspace(0, 2 * math.pi, 30, endpoint=False)])], -.0055, .0022), ([(a, b) for a, b in pp([(645 + 16 * math.cos(q_), 689 + 16 * math.sin(q_)) for q_ in np.linspace(0, 2 * math.pi, 30, endpoint=False)])], -.0055, .0022)], .0022, mats=["H_BlueJaw", "H_Black"])
for nm_, T_, P_ in (("R0", "R", ((599, 637), (582, 655), (563, 673))), ("R1", "R", ((650, 683), (636, 704), (619, 725))), ("L0", "L", ((478, 638), (486, 658), (495, 679))), ("L1", "L", ((420, 683), (427, 705), (435, 728)))): H_ = [spot(T_, x_, y_, False, .014) for x_, y_ in P_]; bar(f"Stop_{nm_}", np.array([(q + m_ * .0120)[:] for q, m_ in H_]), .0050, .0054, np.array(H_[1][1]), "H_Navy", HD, 2.2, 20, .9)
a_, b_ = [(lambda h: h[0] + h[1] * .012)(spot("R", 546, y_, False, .013)) for y_ in (482, 531)]; tube("Lever", np.array([a_[:], ((a_ + b_) / 2)[:], b_[:]]), .0034, "H_Gun", HD, 14, .6); ring(frame(a_, (-1, 0, 0)), [(.0050 * math.sin(k_), .0050 * math.cos(k_)) for k_ in np.linspace(.01, math.pi - .01, 12)], ["H_Chrome"], 20, "Lever_Ball")
# dark pipes under the jaw
for s in (1, -1): X = [at("R", x_, y_, 0, -X_) for x_, y_, X_ in ((486, 690, .104), (508, 728, .101), (545, 768, .095), (590, 795, .086), (640, 806, .076), (700, 806, .062))]; pipe(f"Jaw_Pipe{s}", [(flipx(p) if s > 0 else p)[:] for p in X], .0084, "H_Pipe"); ring(frame((flipx(X[3]) if s > 0 else X[3]), (flipx(X[4]) - flipx(X[3])) if s > 0 else X[4] - X[3]), [(.0088, -.010, 0), (.0098, -.008, 0), (.0098, .006, 0), (.0088, .008, 0)], ["H_Dark"], 28, f"Jaw_Pipe_Joint{s}"); Y = [at("R", x_, y_, 0, -X_) for x_, y_, X_ in ((498, 676, .100), (540, 712, .096), (588, 742, .089), (634, 764, .080), (690, 782, .064))]; pipe(f"Jaw_Rim{s}", [(flipx(p) if s > 0 else p)[:] for p in Y], .0098, "H_Pipe")
# respirator: soft body lofted from the bridge of the nose to the chin, valve in front
# edge and ridge of the mask, height by height: height, half width, how far forward the ridge and the edge lie, how sharply it falls away to the side (all read off three pictures)
MR = ((1.4668, .0015, .1672, .1650, 1.5), (1.4650, .0068, .1695, .1650, 1.5), (1.4613, .0115, .1728, .1652, 1.5), (1.4570, .0165, .1768, .1655, 1.5), (1.4525, .0198, .1810, .1655, 1.5), (1.4480, .0227, .1850, .1653, 1.65), (1.4365, .0331, .1935, .1650, 1.60), (1.4250, .0453, .1992, .1580, 1.7), (1.4110, .0530, .1990, .1506, 2.), (1.4020, .0558, .1886, .1490, 2.5), (1.3880, .0570, .1849, .1460, 3.7), (1.3720, .0555, .1806, .1445, 3.7), (1.3570, .0495, .1753, .1455, 3.3), (1.3450, .0390, .1716, .1500, 2.6), (1.3370, .0210, .1660, .1570, 2.))
def skin(name, rows, mat, m=64):
    rows = spline(np.array(rows).reshape(len(rows), -1), m).reshape(m, -1, 3); k = rows.shape[1]; part(name, rows.reshape(-1, 3), [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(m - 1) for i in range(k)] + [tuple(range(k)), tuple((m - 1) * k + i for i in range(k))], mat, HD, [(i * .3, j * .3) for j in range(m) for i in range(k)], 60); return rows
us = np.sin(np.linspace(math.pi / 2, -math.pi / 2, 41))
rows = skin("Mask", [[(w_ * u, -yc + (yc - yl) * (math.sqrt(u * u + .012) / math.sqrt(1.012)) ** q_, z_) for u in us] + [(-w_ * .6, -yl + .006, z_), (0, -yl + .008, z_), (w_ * .6, -yl + .006, z_)] for z_, w_, yc, yl, q_ in MR], "H_MaskShell")
skin("Mask_Seal", [[(w_ * .90 * math.copysign(abs(math.cos(t)) ** .82, math.cos(t)), -yl + .004 + (yl - .104) * (1 - abs(math.sin(t)) ** .80), z_ - .002) for t in np.linspace(0, math.pi, 29)] + [(-w_ * .54, -.094, z_ - .002), (0, -.092, z_ - .002), (w_ * .54, -.094, z_ - .002)] for z_, w_, yc, yl, q_ in MR], "H_BlueJaw", 40)          # the cheek housing runs up to its edge
[setattr(q_, "material_index", 1) for o_ in [q for q in PARTS if q.name == "Mask_Seal"] for q_ in (o_.data.materials.append(bpy.data.materials["H_Black"]), o_.data.polygons)[1] if q_.center.y > -.108]
SEAL_ = ground([o for o in PARTS if o.name == "Mask_Seal"]); H_ = [SEAL_.ray_cast(*line("R", x_, y_))[:2] for x_, y_ in ((716, 690), (709, 709), (702, 728))]
if any(h is None for h, _ in H_): raise ValueError("third stop misses the housing")
bar("Stop_R2", np.array([(h + n * .0010)[:] for h, n in H_]), .0045, .0050, np.array(H_[1][1]), "H_Navy", HD, 2.2, 20, .9)
edge = np.array([rows[j][0] for j in range(63, 0, -1)] + [rows[j][40] for j in range(1, 64)]); edge = spline(edge, 160)
for _ in range(12): edge[1:-1] = edge[1:-1] * .5 + (edge[2:] + edge[:-2]) * .25
tube("Mask_Lip", edge + np.c_[np.sign(edge[:, 0]) * .0010, np.full(160, -.0014), np.zeros(160)], .0036, "H_Rubber", HD, 18)          # rolled edge
MASK = ground([o for o in PARTS if o.name == "Mask"])
def on_mask(x_, z_):
    o = MASK.ray_cast(V((x_, -.4, z_)), V((0, 1, 0))); return o[0], o[1]
# valve: a drum of stacked rings standing out of the mask, turned 15 degrees down
VF = Matrix(((1, 0, 0, 0), (0, -.2573, -.9663, -.1911), (0, .9663, -.2573, 1.3736), (0, 0, 0, 1))); vz = VF.to_3x3() @ V((0, 0, 1)); circ_ = lambda r_, n_=64: [(r_ * math.cos(a), r_ * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n_, endpoint=False)]
pm = lambda x0, z0: (lambda a, b: (lambda h: h[0] + h[1] * .0004)(on_mask(x0 + a, z0 + b))); star = [[(math.cos(t) * u - math.sin(t) * w_, math.sin(t) * u + math.cos(t) * w_) for u, w_ in ((-.0010, -.0016), (.0090, -.0022), (.0090, .0022), (-.0010, .0016))] for t in [math.pi / 2 + 2 * math.pi * i / 5 for i in range(5)]]
star_ = shapely.union_all([shapely.Polygon(l_) for l_ in star]).buffer(0); flat("Mask_Star", pm(0, 1.4442), [list(star_.exterior.coords)[:-1]], 0, "H_White")          # one piece

lab_ = lambda P_: [((x_ - 496.5) * .000447, (640 - y_) * .00046) for x_, y_ in P_]
flat("Mask_Label", pm(0, 1.4287), [lab_([(462, 634), (498.6, 632), (498.6, 648), (462, 649)][::-1]), lab_([(499.4, 632), (531, 633), (531, 649), (499.4, 648)][::-1])], 0, "H_Label")
for i, l in enumerate(([(482, 634), (487, 634), (490, 636), (491, 638), (488, 637)], [(475, 641), (479, 640), (484, 642), (482, 644), (477, 643)], [(504, 641), (509, 638), (513, 634), (514, 635), (510, 640), (505, 643)], [(507, 636), (509, 636), (512, 645), (510, 645)], [(514, 639), (520, 640), (522, 642), (516, 641)], [(501, 645), (506, 644), (507, 645), (502, 647)])): flat(f"Mask_Label_Dirt{i}", (lambda f_: lambda a, b: f_(a, b) + V((0, -.00012, 0)))(pm(0, 1.4287)), [lab_(l)], 0, "H_Grime")
for s in (1, -1):
    ray_ = lambda x_, y_: MASK.ray_cast(*(lambda l_: l_ if s > 0 else [flipx(q) for q in l_])(line("L", x_, y_)))[:2]
    h, n = ray_(234, 636); n = (n.normalized() * .6 + V((s * .72, -.58, .36)).normalized() * .4).normalized(); Q = frame(h, n, (0, 0, 1)); ring(Q, [(.0122, -.0090, 0), (.0122, .0030, 0), (.0118, .0042, 0), (.0110, .0046, 0), (.0098, .0044, 0), (.0091, .0036, 0), (.0089, .0004, 1), (0, .0004, 1)], ["H_Rubber", "H_Black"], 56, f"Mask_Vent{s}"); ring(Q, [(.0036, .0006, 0), (.0036, .0030, 0), (.0030, .0036, 0), (.0028, .0036, 1), (.0026, .0042, 1), (.0012, .0044, 1), (.0010, .0036, 1), (0, .0036, 1)], ["H_Rubber", "H_Chrome"], 24, f"Mask_VentHub{s}"); [bar(f"Mask_VentArm{s}{i}", np.array([(Q @ V((math.cos(a) * r_, math.sin(a) * r_, .0026)))[:] for r_ in (.0030, .0060, .0092)]), .0006, .0012, n, "H_Rubber", HD, 4., 10, 0) for i, a in enumerate((.05, 1.25, 3.15, 5.05))]
    for i, (x_, y_) in enumerate(((273, 695), (280, 728), (307, 717))):       # two slots cut right into the rubber with a thin steel edge, and the framed light at the edge
        h, n = ray_(x_, y_)
        if h is None: raise ValueError(f"mask opening {s} {i} misses the mask")
        Q = frame(h, n, (0, 0, 1)); fw_ = (Q.to_3x3() @ V((0, 1, 0))).y          # which way along the slot is forward
        if i < 2:
            Q = Q @ Matrix.Rotation(.22 if fw_ < 0 else -.22, 4, "Z"); o_ = round_rect(.0080, .0146, .0039); pocket("Mask", Q, o_, .0060); X = np.array([(lambda c_: (lambda q: (q[0] if q[0] is not None else c_) + n * .0002)(MASK.ray_cast(c_ + n * .010, -n)))(Q @ V((a, b, 0)))[:] for a, b in o_ + o_[:2]]); tube(f"Mask_Slot_Edge{s}{i}", spline(X, 70), .00065, "H_Gun", HD, 8, 0)
        else:
            slab(f"Mask_Hole_Rim{s}", Q @ Matrix.Translation((0, 0, .0002)), round_rect(.0174, .0080, .0020), .0022, "H_Gun", HD, .0008); slab(f"Mask_Hole{s}", Q @ Matrix.Translation((0, 0, .0014)), round_rect(.0140, .0048, .0010), .0011, "H_Black", HD, 0)
            if s > 0: slab(f"Mask_Light{s}", Q @ Matrix.Translation((0, .0004, .0017)), round_rect(.0128, .0030, .0006), .0010, "H_Teal", HD, .0002)
X = np.array([(VF @ V((.0468 * math.cos(a), .0462 * math.sin(a), -.0180 + .0162 * max(0, math.sin(a)) ** 2.2)))[:] for a in np.linspace(0, 2 * math.pi, 121)]); bar("Mask_Hood", X, .0040, .0040, np.array(vz), "H_Rubber", HD, 2., 20, 0)          # thick roll of rubber holding the drum
pocket("Mask", VF @ Matrix.Translation((0, 0, .004)), circ_(.0400), .0300)
lathe("Valve", VF, [(.0452, -.026, 0), (.0452, -.0128, 0), (.0449, -.0112, 1), (.0440, -.0100, 1), (.0434, -.0094, 0), (.0434, -.0082, 0), (.0441, -.0074, 1), (.0441, -.0054, 1), (.0432, -.0044, 0), (.0427, -.0036, 0), (.0427, -.0030, 0), (.0431, -.0022, 1), (.0430, -.0006, 0), (.0424, .0003, 0), (.0416, .0005, 1), (.0409, .0002, 1), (.0404, -.0006, 0), (.0396, -.0006, 0), (.0391, -.0001, 1), (.0385, -.0006, 0), (.0362, -.0020, 0), (.0346, -.0044, 0), (.0343, -.0110, 2), (0, -.0110, 2)], ["H_Rubber", "H_Gun", "H_Black"], HD, 96, 25)
PARTS[-1].data.materials[1] = bpy.data.materials["H_Ring"]
disc_ = Polygon(circ_(.0338)) if "Polygon" in globals() else shapely.Polygon(circ_(.0338))
for s in (1, -1):
    for i, (x0, x1, y0, y1) in enumerate(((.0150, .0330, .0232, .0315), (.0222, .0345, .0050, .0128), (.0212, .0345, -.0140, -.0066))): slab(f"Valve_Light{s}{i}", VF @ Matrix.Translation((0, 0, -.0066)), [(s * a, b) for a, b in list(shapely.box(x0, y0, x1, y1).intersection(disc_).exterior.coords)[:-1]], .0030, "H_Pink", HD, .0004)
    for i, (y0, z0, x1, y1, z1) in enumerate(((.0195, .0066, .0300, .0232, -.0052), (-.0008, .0098, .0340, .0016, -.0036), (-.0202, .0078, .0310, -.0176, -.0048))):          # ribs bend from the spine back to the ring
        x0 = (.0100, .0125, .0118)[i]; X = np.array([(VF @ V((s * a, b, c_)))[:] for a, b, c_ in ((x0, y0, z0), (x0 + .0045, y0 + .0002, z0 - .0004), (x1, y1, z1))]); X = np.concatenate([X[:1], X[1:2], X[1:2] + (X[2:] - X[1:2]) * .5, X[2:]]); bar(f"Valve_Bar{s}{i}", X, .0027, .0046, np.array(vz), "H_Can", HD, 7., 20, .1)
# spine: faceted, swells out in front of the ring; its sides fall back into the drum
SP = ((.0345, .0150, -.0050), (.0335, .0150, -.0030), (.0322, .0146, -.0014), (.0142, .0090, .0131), (.0120, .0096, .0134), (.0030, .0134, .0134), (-.0150, .0134, .0128), (-.0293, .0104, .0108), (-.0325, .0096, .0090), (-.0338, .0092, .0050))
v = [VF @ V((a, y_, c_)) for y_, w_, f_ in SP for a, c_ in ((-w_ - .0030, -.0110), (-w_, f_ - .0014), (-w_ + .0014, f_), (w_ - .0014, f_), (w_, f_ - .0014), (w_ + .0030, -.0110))]; k_ = len(SP); part("Valve_Spine", v, [(j * 6 + i, j * 6 + (i + 1) % 6, j * 6 + 6 + (i + 1) % 6, j * 6 + 6 + i) for j in range(k_ - 1) for i in range(6)] + [tuple(range(6)), tuple((k_ - 1) * 6 + i for i in range(6))], "H_Can", HD, None, 20); bm_ = bmesh.new(); bm_.from_mesh(PARTS[-1].data); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); bm_.to_mesh(PARTS[-1].data); bm_.free()
gn = V((0, .0145, .0180)).normalized(); gu = V((0, .0180, -.0145)).normalized(); GF = VF @ Matrix(((1, 0, 0, 0), (0, gu.y, gn.y, .0232), (0, gu.z, gn.z, .0058), (0, 0, 0, 1))); trap = [(-.0084, -.0112), (.0084, -.0112), (.0134, .0112), (-.0134, .0112)]; slab("Valve_Grille_Back", GF @ Matrix.Translation((0, 0, .0004)), [(a * .93, b * .93) for a, b in trap], .0008, "H_Black", HD, 0)
for i in range(4): a, b = trap[i], trap[(i + 1) % 4]; bar(f"Valve_Grille_Frame{i}", np.array([(GF @ V((*q, .0014)))[:] for q in (a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), b)]), .0009, .0018, np.array(GF.to_3x3() @ V((0, 0, 1))), "H_Gun", HD, 5., 14, 0)
for i in range(5): y_ = -.0084 + i * .0042; w_ = .0084 + (y_ + .0112) / .0224 * .0050; slab(f"Valve_Grille{i}", GF @ Matrix.Translation((0, y_, .0018)) @ Matrix.Rotation(.45, 4, "X"), round_rect(2 * w_ - .0014, .0020, .0005), .0011, "H_Steel", HD, .0004)
for i, (y_, c_) in enumerate(((.0036, .0132), (-.0212, .0118))): ring(VF @ Matrix.Translation((0, y_, c_)), [(.0076, -.0020, 0), (.0076, .0010, 0), (.0070, .0018, 0), (.0062, .0018, 0), (.0060, .0010, 1), (.0055, .0010, 1), (.0053, .0036, 0), (.0046, .0046, 0), (.0036, .0046, 0)] + ([(.0031, .0036, 1), (0, .0030, 1)] if i == 0 else [(.0033, .0040, 1), (.0029, .0040, 1), (.0026, .0050, 0), (.0014, .0056, 0), (0, .0056, 0)]), ["H_Rubber", "H_Black"], 36, f"Valve_Socket{i}")
# canisters: grip ring, drum between two light bands with polished lips, stepped end with its button
for s, L in ((1, "L"), (-1, "R")):
    d = V((s * .8703, .0475, -.4902)).normalized(); Q = on(d, (0, 0, 1), (s * .0510, -.1475, 1.3596))          # axis, radii and heights of the rings solved from their outlines in three pictures
    prof = [(0, -.0110, 1), (.0240, -.0110, 1), (.0290, -.0020, 1), (.0318, .0008, 0), (.0330, .0022, 0), (.0330, .0110, 0), (.0338, .0114, 0), (.0342, .0118, 1), (.0346, .0140, 1), (.0342, .0158, 1), (.0346, .0162, 0), (.0372, .0166, 0), (.0382, .0174, 0), (.0382, .0206, 0), (.0374, .0212, 0), (.0382, .0216, 2), (.0393, .0224, 3), (.0393, .0254, 2), (.0386, .0264, 2), (.0366, .0268, 0), (.0334, .0270, 0), (.0326, .0278, 0), (.0322, .0478, 0), (.0327, .0482, 1), (.0332, .0515, 1), (.0328, .0550, 1), (.0332, .0553, 0), (.0332, .0560, 0), (.0326, .0564, 0), (.0318, .0606, 0), (.0306, .0626, 0), (.0280, .0634, 0), (.0270, .0640, 0), (.0270, .0648, 2), (.0276, .0654, 2), (.0276, .0688, 2), (.0270, .0696, 3), (.0262, .0700, 3), (.0254, .0698, 0), (.0186, .0696, 0), (.0180, .0704, 2), (.0170, .0706, 2), (.0164, .0696, 0), (.0152, .0690, 0), (.0148, .0702, 1), (.0140, .0716, 1), (.0116, .0722, 1), (.0110, .0720, 1), (.0060, .0728, 1), (0, .0730, 1)]
    prof = [(a, b, 4 if k_ == 1 and b < 0 else k_) for a, b, k_ in prof]; lathe(f"Canister_{L}", Q, prof, ["H_Can", "H_Pink", "H_Gun", "H_Chrome", "H_Black"], HD, 112, 25)
    gm, gk, v = 288, 15, []          # rubber grip: one ring with shallow scoops all round
    for j in range(gk):
        h_ = .0016 + .0104 * j / (gk - 1); e_ = min(1, max(0, (min(h_ - .0016, .0120 - h_)) / .0014)); w_ = min(1, max(0, (min(h_ - .0024, .0114 - h_)) / .0030)); w_ = w_ * w_ * (3 - 2 * w_)
        for i in range(gm): a = 2 * math.pi * i / gm; c_ = min(1, max(0, (math.cos(16 * a) + .55) / 1.25)); c_ = c_ * c_ * (3 - 2 * c_); R_ = .0332 + .0018 * math.sqrt(1 - (1 - e_) ** 2) - .0030 * c_ * w_; v.append(Q @ V((R_ * math.cos(a), R_ * math.sin(a), h_)))
    part(f"Canister_Grip_{L}", v, [(j * gm + i, j * gm + (i + 1) % gm, (j + 1) * gm + (i + 1) % gm, (j + 1) * gm + i) for j in range(gk - 1) for i in range(gm)], "H_Rubber", HD, [(i * .02, j * .02) for j in range(gk) for i in range(gm)], 50)
    T_ = word("DANGER", .0425, 0., ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf")); front = max(range(72), key=lambda i: (Q.to_3x3() @ V((math.cos(i / 72 * 2 * math.pi), math.sin(i / 72 * 2 * math.pi), 0))).dot(V((0, -1, .22)))) / 72 * 2 * math.pi
    def rnd(a, b, Q=Q, fr=front, s=s): a, b = (-a, -b); t = fr + a / .0326; return Q @ V((.0327 * math.cos(t), .0327 * math.sin(t), .0400 + b))
    flat(f"Canister_Text_{L}", rnd, T_, 0, "H_Print")
# two cords: from the upper and the lower socket of the valve down and back up to one sleeve at the right canister; they hang freely
a_c = [VF @ V((0, .0036, .0160)), VF @ V((0, -.0212, .0146))]; b_ = at("R", 580, 846, 0, -.074); 
CORDS = []; GS = np.exp(-.5 * (np.arange(-45, 46) / 15.) ** 2); GS = GS / GS.sum(); G5 = np.exp(-.5 * (np.arange(-15, 16) / 4.5) ** 2); G5 = G5 / G5.sum()
for i, (L_, e_) in enumerate(((.339, .0024), (.296, -.0024))):          # both end side by side in one sleeve; the shorter one bows out on the way up, as in the pictures
    X = np.array(A.hang(np.array(a_c[i]), np.array(A.unit((0, -.75, -.65) if not i else (0, -.62, -.78))), np.array(b_) + np.array((.002 + e_, 0, 0)), np.array(A.unit((0, -.2, -1.))), L_, n=20)); k_ = np.linspace(0, 1, len(X)); X[:, 0] += .011 * np.sin(math.pi * k_); X = np.array(spline(X, 120)); k_ = np.linspace(0, 1, len(X))
    if i: g_ = np.sin(math.pi * np.clip((k_ - .50) / .50, 0, 1)) ** 2; X[:, 0] -= .0060 * g_; X[:, 1] += .0080 * g_
    X = np.stack([np.convolve(np.concatenate([2 * X[0, a] - X[15:0:-1, a], X[:, a], 2 * X[-1, a] - X[-2:-17:-1, a]]), G5, "valid") for a in range(3)], 1); CORDS.append(X)
for _ in range(400):          # they rest against each other, never inside each other
    d_ = CORDS[0][:, None] - CORDS[1][None]; l_ = np.linalg.norm(d_, axis=2); j_ = l_.argmin(1); m_ = l_[np.arange(len(l_)), j_]; push = np.clip(.0048 - m_, 0, None)[:, None] * d_[np.arange(len(l_)), j_] / np.maximum(m_, 1e-6)[:, None]
    if push.any() == 0: break
    push = np.stack([np.convolve(np.pad(push[:, a], 45), GS, "valid") * 1.6 for a in range(3)], 1); w_ = np.clip(np.minimum(np.arange(len(push)), len(push) - 1 - np.arange(len(push))) / 14, 0, 1)[:, None]; CORDS[0] = CORDS[0] + push * w_
print("CORDS apart", round(float(np.linalg.norm(CORDS[0][:, None] - CORDS[1][None], axis=2).min()) * 1000, 2), "mm, thickness 4.0")
for i, X in enumerate(CORDS): tube(f"Cord{i}", X, .0020, "H_Cord", f"cord{i}", 10)
ring(frame(b_ + V((.002, .0, .010)), (0, -.1, -1)), [(.0058, -.006, 0), (.0070, .000, 0), (.0070, .0080, 0), (.0058, .0105, 0), (0, .0105, 0)], ["H_Rubber"], 24, "Cord_Socket")
# ---- underside and neck
loop = []
for a in np.linspace(0, 2 * math.pi, 96, endpoint=False):
    lo, hi = -1.2, .2
    for _ in range(40):
        m_ = (lo + hi) / 2; q = sk(a, m_)[0]; lo, hi = (m_, hi) if q.z < cut(q) else (lo, m_)
    loop.append(np.array(sk(a, hi, -.004)[0]))
loop = np.array(loop); NC = np.array((0, -.020, 1.392)); t_ = np.linspace(0, 2 * math.pi, 96, endpoint=False); inner = NC + np.c_[np.sin(t_) * .050, -np.cos(t_) * .046, np.zeros(96)]; rows = []
for u, h_ in ((0, .010), (0, .002), (.12, .001), (.16, .006), (.40, .007), (.44, .003), (.52, .003), (.56, .007), (.80, .008), (.84, .003), (1, .003), (1, .012)): rows.append(loop * (1 - u) + inner * u + np.array((0, 0, h_)))
part("Base_Plate", np.concatenate(rows), [(j * 96 + i, j * 96 + (i + 1) % 96, (j + 1) * 96 + (i + 1) % 96, (j + 1) * 96 + i) for j in range(len(rows) - 1) for i in range(96)], "H_Dark", HD, None, 30)
bar("Base_Edge", np.r_[loop, loop[:2]], .0060, .0060, (0, 0, 1), "H_Cushion", HD, 2.2, 14, 0)
lathe("Neck_Ring", Matrix.Translation(V(NC)) @ Matrix.Diagonal((1, .92, 1, 1)), [(.0500, .008, 0), (.0530, .006, 0), (.0530, -.003, 0), (.0515, -.005, 1), (.0490, -.005, 1), (.0480, -.008, 0), (.0440, -.010, 0), (.0430, -.004, 2)], ["H_Dark", "H_Dark", "H_Black"], HD, 72, 25)
n_, L_ = 72, 72; rows = []                                                                                     # bellows; its lower end stands inside the collar of the suit
for j in range(n_ + 1):
    u = j / n_; z_ = 1.312 + (1.388 - 1.312) * u; c_ = V((0, -.017 - .003 * u, z_)); k_ = .0425 + .0030 * (abs(math.cos(u * math.pi * 7)) ** .7 * 2 - 1); rows += [c_ + V((math.cos(2 * math.pi * i / L_) * k_, math.sin(2 * math.pi * i / L_) * k_ * .86, 0)) for i in range(L_)]
part("Neck_Bellows", rows, [(j * L_ + i, j * L_ + (i + 1) % L_, (j + 1) * L_ + (i + 1) % L_, (j + 1) * L_ + i) for j in range(n_) for i in range(L_)], "H_Rubber", "neck", None, 80)
# ---- size: modelled at the size that would fit over a head; as the head itself it is smaller and stands a little higher, clear of the collar.  The bellows narrow and stretch to meet it
# prints face away from what they are printed on (a letter turned round would be baked black)
FLAT = [o for o in PARTS if any(m and m.name.startswith(("H_White", "H_Label")) for m in o.data.materials) and o.name.startswith(("Canister_Text", "Aerial_", "Mask_Star", "Mask_Label"))]; turned = 0
q_, f_ = [], []
for o in PARTS:
    if o not in FLAT: k_ = len(q_); q_ += [o.matrix_world @ v.co for v in o.data.vertices]; f_ += [[k_ + i for i in p.vertices] for p in o.data.polygons]
under = BVHTree.FromPolygons(q_, f_)
for o in FLAT:
    M_ = o.matrix_world; flip_ = []
    for p in o.data.polygons:
        c_, n_ = M_ @ p.center, (M_.to_3x3() @ p.normal).normalized(); u_ = under.find_nearest(c_)[0]
        if (c_ - u_).dot(n_) < 0: flip_.append(p.index)
    if flip_: b_ = bmesh.new(); b_.from_mesh(o.data); b_.faces.ensure_lookup_table(); bmesh.ops.reverse_faces(b_, faces=[b_.faces[i] for i in flip_]); b_.to_mesh(o.data); b_.free(); turned += len(flip_)
print("PRINTS", len(FLAT), "faces turned", turned)
SIZE, LIFT = float(os.environ.get("SIZE", .66)), float(os.environ.get("LIFT", .034))
for o in PARTS:
    P_ = np.array([o.matrix_world @ v.co for v in o.data.vertices]); I_ = o.matrix_world.inverted()
    if SIZE != 1:          # worn: the right tab stands clear of the suit's neck ring, the cords hang in front of the chest
        if o.name == "Tab_R": P_[:, 2] += .050
        if o.name == "Fin_L": P_[:, 2] += .012; P_[:, 0] += .006
        if o.name in ("Cord0", "Cord1"):          # hangs clear of the collar: swept forward below, the change spread evenly along the cord so that it never turns a corner
            k_ = np.minimum(np.arange(len(P_)) // 10, (len(P_) - 1) // 10); C_ = np.array([P_[k_ == a].mean(0) for a in range(k_[-1] + 1)]); w_ = np.clip((1.345 - C_[:, 2]) / .09, 0, 1); d_ = .080 * w_ * w_ * (3 - 2 * w_) * np.clip((C_[:, 1] + .22) / .09, 0, 1); G_ = np.exp(-.5 * (np.arange(-30, 31) / 9.) ** 2); d_ = np.convolve(np.pad(d_, 30), G_ / G_.sum(), "valid"); P_[:, 1] -= d_[k_]
    if o["bone"] in ("head", "cord0", "cord1"): P_ = NC + (P_ - NC) * SIZE + np.array((0, 0, LIFT))
    else: u = np.clip((P_[:, 2] - 1.325) / .060, 0, 1); u = u * u * (3 - 2 * u); P_[:, :2] = NC[:2] + (P_[:, :2] - NC[:2]) * (1 - (1 - SIZE) * u)[:, None]; P_[:, 2] += LIFT * u
    if SIZE != 1 and o.name == "Neck_Bellows": u = np.clip((P_[:, 2] - 1.360) / .030, 0, 1); u = 1 - u * u * (3 - 2 * u); P_[:, :2] = NC[:2] + (P_[:, :2] - NC[:2]) * (1 - .38 * u)[:, None]; P_[:, 1] += .006 * u          # slips into the neck ring of the suit
    if o["bone"].startswith("cord"): o["line"] = np.array([P_[a:a + 10].mean(0) for a in range(0, len(P_) - 9, 10)]).ravel().tolist()          # centre line, for the swing
    for v, q in zip(o.data.vertices, P_): v.co = I_ @ V(q)
    o.data.update()
bpy.ops.outliner.orphans_purge(do_recursive=True)
for m in list(bpy.data.materials): m.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1])); print("PARTS", len(PARTS), "TRIS", sum(len(p.vertices) - 2 for o in PARTS for p in o.data.polygons))
