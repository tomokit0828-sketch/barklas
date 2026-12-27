"""The pack's story, and the parts that tell it: surplus black hardware, an old violet radio, and what a researcher has added by hand to link it to their body.

    black    bought equipment, left alone
    violet   the radio's own paint, and whatever is linked or liquid (leads, dock, vial, tank)
    bare     aluminium cut by hand; every cut follows the 30 degree edge of the logo's bolt

One repair (radio case), one wrapped grip, two notes on tape.  Nothing else is decorated."""
import math, os, random
import bpy
from mathutils import Matrix, Vector as V
from mathutils.geometry import tessellate_polygon

THEME = {"Canvas_Strap": ("1f1e22", "17161a", "0c0b0e"), "Leather_Strap": ("1d1c20", "161519", "0b0a0d"), "Piping": ("1a191d",), "Thread": ("3b3a40",), "White_Plastic": ("bdb9ae",), "Red_Plastic": ("5d5a62",),
         "Metal_Dark": ("2b2a2e", "202023", "8f8e92"), "Metal_Fin": ("242327", "1a1a1d", "8a898d")}
# violet leaves everything that is only bought hardware
RECOLOUR = {r"(Dock_Housing|Helm_Port_.*|Tank_Cap_.*|Vial_VOID_(Base|Head).*|Power_Cell_.|Suspension_Lock_Lever|Sync_Reel_Disc_.|Hip_Buckle|Tail_.*_Tab|.*_Collar_\d)": "Metal_Dark", r"Cover_Plate": "Bare_Alu", r"Lens_Glass": "Lens_Dark",
            r"Adjust_Motor_Ring_.*": "Metal_Dark", r"(Drive_Plate|VialRack_Rail_.*)": "Metal_Dark"}
DROP = (r"Cyl_Fin_[23]", r"Hub_(Star|Ring|Button|Bolt)", r"Sync_Reel_Disc_._Mark[23]")

# single-stroke hand, authored letter by letter (0..1 wide, 0..1 high)
PEN = {"A": [[(0, 0), (.42, 1), (.8, .02)], [(.14, .36), (.7, .4)]], "E": [[(.7, .98), (.05, 1), (0, .02), (.72, 0)], [(.02, .52), (.55, .55)]], "I": [[(.3, 1), (.26, 0)]], "L": [[(.08, 1), (0, .03), (.66, 0)]],
       "M": [[(0, 0), (.1, 1), (.44, .35), (.8, 1), (.92, 0)]], "P": [[(.06, 0), (.08, 1), (.5, .98), (.68, .76), (.5, .5), (.08, .45)]], "R": [[(.05, 0), (.08, 1), (.5, .98), (.66, .76), (.48, .52), (.08, .47)], [(.3, .48), (.74, 0)]],
       "S": [[(.66, .88), (.4, 1), (.1, .84), (.16, .6), (.52, .44), (.62, .18), (.32, 0), (0, .14)]], "V": [[(0, 1), (.36, 0), (.76, 1)]], "X": [[(0, 1), (.7, 0)], [(.68, 1), (.02, 0)]], "0": [[(.36, 1), (.08, .74), (.06, .26), (.34, 0), (.6, .26), (.58, .76), (.32, 1)]],
       "1": [[(.12, .78), (.34, 1), (.3, 0)]], "3": [[(.06, .9), (.36, 1), (.58, .78), (.28, .54), (.6, .3), (.34, 0), (0, .12)]], "5": [[(.6, 1), (.14, .98), (.08, .56), (.42, .6), (.6, .3), (.36, 0), (.02, .1)]],
       "9": [[(.56, .8), (.3, 1), (.06, .76), (.28, .52), (.56, .74), (.5, 0)]], ":": [[(.2, .7), (.21, .66)], [(.2, .24), (.21, .2)]], ".": [[(.12, .03), (.14, 0)]], "<": [[(.6, .8), (.04, .46), (.62, .14)]], "°": [[(.18, 1), (.06, .88), (.18, .76), (.3, .88), (.18, 1)]]}
NOTES = ("< 0.35°", "MIX 90:10")       # measured tilt of the vial; glycerol to water in the tank


def note(text, path, seed):
    """Masking tape with felt-pen writing: torn ends, letters that wander, ink that pools where the pen stops."""
    from PIL import Image, ImageDraw, ImageFilter
    import numpy as np
    r = random.Random(seed); w, h = 1024, 256; im = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(im); k = h * 1.02; adv = {".": .38, ":": .5, "I": .62, " ": .5, "1": .7, "M": 1.2, "°": .5}
    tot = sum(adv.get(c, 1.) for c in text) - .25; sx = min(k * .8, w * 2 * .84 / tot); x = w - tot * sx / 2; base = h * 1.5
    for c in text:
        q, tilt, drop = r.uniform(.9, 1.1), r.uniform(-.07, .1), r.uniform(-.05, .05) * k
        for s in PEN.get(c, []):
            p = [V((x + (a * q + b * tilt) * sx * .82, base - b * k * q + drop, 0)) + V((r.gauss(0, 5), r.gauss(0, 5), 0)) for a, b in s]; c_ = [p[0]]
            for i in range(len(p) - 1):
                a, b, e, f = p[max(0, i - 1)], p[i], p[i + 1], p[min(len(p) - 1, i + 2)]; soft = .35
                for t in range(1, 25): t /= 24; m0, m1 = (e - a) * soft, (f - b) * soft; c_.append(b * (2 * t ** 3 - 3 * t * t + 1) + m0 * (t ** 3 - 2 * t * t + t) + e * (3 * t * t - 2 * t ** 3) + m1 * (t ** 3 - t * t))
            for i, v in enumerate(c_): z = 19 + 4 * math.sin(i * .13 + seed) + (5 if i in (0, len(c_) - 1) else 0); d.ellipse((v.x - z, v.y - z, v.x + z, v.y + z), fill=255)
        x += adv.get(c, 1.) * sx * r.uniform(.95, 1.04)
    ink = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)).resize((w, h), Image.LANCZOS)) / 255.; g = np.random.default_rng(seed); crepe = np.repeat(g.normal(0, 1, (1, w)), h, 0); crepe = (crepe + np.roll(crepe, 1, 1) + np.roll(crepe, 2, 1)) / 3
    y = np.linspace(0, 1, h)[:, None]; dirt = .06 * np.exp(-np.minimum(y, 1 - y) / .05); base_ = np.array((206, 196, 168)) / 255.; col = base_ * (1 + .035 * crepe[..., None] - dirt[..., None]); pen = np.array((26, 24, 38)) / 255.
    a = (ink * (.9 + .02 * crepe))[..., None]; Image.fromarray((np.clip(col * (1 - a) + pen * a, 0, 1) * 255).astype("uint8")).save(path)


def materials(g):
    g["worn"]("Bare_Alu", "8d8d90", "7b7b7f", "c4c4c6", .95, .44, .5, 0, .02, (1, 1, 14)); g["plain"]("Buckle_Black", "151517", .2, .6); g["plain"]("Lens_Dark", "07070b", 0, .07, 1.); g["cloth"]("Cotton_Tape", "8d867a", "7b7468", "5e584e", 90, .92, .4)
    for i, t in enumerate(NOTES): p = os.path.join(g["TEX"], f"note_{i + 1}.png"); note(t, p, 7 + 5 * i); g["picture"](f"Note_{i + 1}", p, 0., .85, 0.)
    m = bpy.data.materials["Paint_Body"]; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    if "Label" in g["MAT"]: q = next(n for n in g["MAT"]["Label"].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs; q["Base Color"].default_value = g["lin"]("c9c6c0"); q["Emission Strength"].default_value = 0
    for n, c, r in (("PE_Sheet", "161618", .5), ("Bone", "4a4850", .4), ("Membrane", "e4e2e6", .3), ("Thread_Dim", "35343a", .8), ("Chrome", "a9a8ac", .27)): q = next(k for k in g["MAT"][n].node_tree.nodes if k.type == "BSDF_PRINCIPLED").inputs; q["Base Color"].default_value = g["lin"](c); q["Roughness"].default_value = r; q["Emission Strength"].default_value = 0


def slab(g, name, rings, a, b, T, mat, bevel=.006):
    """Plate with holes: outline and holes as 2-D rings, thickness a..b, placed by the matrix T."""
    pts = [V((*p, 0)) for r in rings for p in r]; n = len(pts); tri = tessellate_polygon([[V((*p, 0)) for p in r] for r in rings]); vs = [T @ V((p.x, p.y, z)) for z in (a, b) for p in pts]; fs = [tuple(t) for t in tri] + [tuple(n + i for i in t) for t in tri]; o = 0
    for r in rings:
        for i in range(len(r)): j = (i + 1) % len(r); fs.append((o + i, o + j, n + o + j, n + o + i))
        o += len(r)
    return g["add"](name, vs, fs, mat, bevel, 2)


def round_(g, pts, r, n=5): return [(p.x, p.y) for p in g["fillet"]([V((*p, 0)) for p in pts], r, n, True)]


def cobra(g, name, T, scale):
    """Two-clip side-release buckle after the reference photo (no maker's marks).  T: x along the strap, y across, z off the body; scale: units per photo pixel."""
    k = scale; q = lambda pts, r=6: round_(g, [((310 - y) * k, (x - 205) * k) for x, y in pts], r * k); cm = 1 / 7.5; box = lambda x0, x1, y0, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    slab(g, f"{name}_Female", [q([(80, 112), (330, 112), (354, 134), (347, 205), (354, 262), (338, 292), (298, 322), (270, 338), (140, 338), (112, 322), (72, 292), (56, 262), (63, 205), (56, 134)], 12), q(box(66, 344, 146, 192), 20)], 0, .62 * cm, T, "Buckle_Black", .012)
    slab(g, f"{name}_Male", [q([(22, 380), (40, 361), (104, 350), (142, 326), (176, 312), (205, 308), (234, 312), (268, 326), (306, 350), (370, 361), (388, 380), (386, 446), (370, 490), (40, 490), (24, 446)], 9), q(box(50, 360, 376, 440), 9)], .0 * cm, .92 * cm, T, "Buckle_Black", .012)
    slab(g, f"{name}_Panel_F", [q([(92, 204), (318, 204), (322, 262), (306, 284), (284, 300), (126, 300), (104, 284), (88, 262)], 9)], .5 * cm, .74 * cm, T, "Buckle_Black", .012)      # relief: pressed panel on the female half, rim round the male slot
    slab(g, f"{name}_Rim_M", [q([(38, 368), (372, 368), (372, 450), (38, 450)], 12), q(box(50, 360, 376, 440), 9)], .8 * cm, 1.02 * cm, T, "Buckle_Black", .008)
    for s, L in ((1, "L"), (-1, "R")):
        m = lambda p: [(205 + s * (x - 205), y) for x, y in p]; slab(g, f"{name}_Clip_{L}", [q(m([(30, 320), (44, 300), (84, 284), (150, 300), (150, 366), (104, 364), (52, 336)]), 5)], .1 * cm, .68 * cm, T, "Clip_Brass", .014)
        c = V(((310 - 290) * k, s * (115 - 205) * k, 0)); g["lathe"](f"{name}_Rivet_{L}", [(.6 * cm, 0), (.6 * cm, 11 * k), (.8 * cm, 10 * k), (.83 * cm, 7 * k), (.83 * cm, 0)][::-1], T @ c, T.to_3x3() @ V((0, 0, 1)), "Metal_Bright", 24)
    slab(g, f"{name}_Groove_M", [q(box(70, 340, 462, 465), .5)], .9 * cm, .928 * cm, T, "Black", 0)


def build(g):
    """Hand-made parts of the pack."""
    COL, CUR, XF = g["COL"], g["CUR"], g["XF"]; add, prism, lathe = g["add"], g["prism"], g["lathe"]; a30 = math.tan(math.radians(30))
    # the repair: a cut plate over the radio's torn lower corner, its top edge the bolt's zigzag
    CUR[0] = COL["Radio"]; fr = lambda z: -1. + .48 * (z - 5.78) / 3.3
    e = [(.9, 8.0), (.1, 8.0 - .8 * a30), (.29, 8.0 - .8 * a30 - .33)]; z = e[2][1]; y = fr(z)
    for _ in range(9): y = fr(z - (e[2][0] - y) * a30)
    e.append((y + .03, z - (.29 - y) * a30)); P = [(fr(5.84) + .03, 5.84), (.9, 5.84)] + e; prism("Repair_Plate", P, -2.545, -2.49, "Bare_Alu", .006, "x")
    for i, (y, z, r, m) in enumerate(((-.8, 5.99, .05, "Metal_Bright"), (.77, 5.98, .05, "Metal_Bright"), (.76, 7.72, .065, "Metal_Dark"), (-.69, 6.6, .05, "Metal_Bright"))):       # one screw was replaced with what was in the drawer
        lathe(f"Repair_Screw_{i + 1}", [(.03, 0), (.03, r * .55), (.045, r * .8), (.03, r), (0, r)], (-2.54, y, z), (-1, 0, 0), m, 6 if m == "Metal_Dark" else 24, .004)
    # wrapped grip: cotton tape wound by hand, each turn lapping the last, never quite evenly
    CUR[0] = COL["Frame"]; r = random.Random(4); n, k, vs = 200, 40, []; pitch = [.0]
    while pitch[-1] < 1.7: pitch.append(pitch[-1] + r.uniform(.125, .175))
    for i in range(n + 1):
        for j in range(k):
            x = 1.6 * i / n; a = 2 * math.pi * j / k; s = x + .075 * a / math.pi; q = max(p for p in pitch if p <= s); t = (s - q) / .15; R = .15 + .022 * min(1, t * 9) * (1 - .55 * min(1, t)) - (.02 if i in (0, n) else 0); vs.append((x - .56, .85 + R * math.cos(a), 10.02 + R * math.sin(a)))
    bpy.data.objects.remove(bpy.data.objects["Handle_Grip"]); add("Handle_Grip", vs, [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n) for j in range(k)], "Cotton_Tape", sharp=60)
    # quick release: a plain round knob with one bar to turn it by, the bar lying at the bolt's angle
    CUR[0] = COL["Bag"]; hx, hz, Y = -.03, 3.8, -1.47; lathe("Hub_Knob", [(.08, 0), (.08, .36), (.2, .36), (.225, .335), (.225, 0)], (hx, Y, hz), (0, -1, 0), "Metal_Dark", 64, .01)
    c, s = math.cos(math.radians(-30)), math.sin(math.radians(-30)); prism("Hub_Bar", [(hx + u * c - v * s, hz + u * s + v * c) for u, v in ((-.31, -.05), (.31, -.05), (.31, .05), (-.31, .05))], Y - .33, Y - .21, "Bare_Alu", .015, "y")
    # notes on tape
    def tape(i, at, w, h, tilt=0.):
        c, s = math.cos(tilt), math.sin(tilt); vs, uv, fs = [], [], []; nx, ny = 24, 6; r = random.Random(i); tear = [[r.uniform(-.025, .02) for _ in range(ny + 1)] for _ in "ab"]
        for j in range(ny + 1):
            for k_ in range(nx + 1):
                u = k_ / nx; x = (u - .5) * w + (tear[0][j] * h * 3 if k_ == 0 else tear[1][j] * h * 3 if k_ == nx else 0); y = (j / ny - .5) * h; vs.append(at(x * c - y * s, x * s + y * c)); uv.append((u, j / ny))
        fs = [(j * (nx + 1) + k_, j * (nx + 1) + k_ + 1, (j + 1) * (nx + 1) + k_ + 1, (j + 1) * (nx + 1) + k_) for j in range(ny) for k_ in range(nx)]; add(f"Note_{i}", vs, fs, f"Note_{i}", uv=uv, sharp=180)
    CUR[0] = COL["Radio"]; XF[0] = g["PANEL"]; tape(1, lambda x, y: (2.08 + x, 3.09 + y, .009), .66, .23, .035); XF[0] = Matrix.Identity(4)
    CUR[0] = COL["Cylinder"]; cy, cz = g["C0"][1], g["C0"][2]; tape(2, lambda x, y: (2.26 + x, cy - 1.129 * math.cos(y / 1.129 + .25), cz + 1.129 * math.sin(y / 1.129 + .25)), .84, .24, -.03)


def finish():
    """After simplify: drop and recolour."""
    import re
    n = 0
    for o in list(bpy.data.objects):
        if o.type != "MESH": continue
        if any(re.fullmatch(p, o.name) for p in DROP): bpy.data.objects.remove(o); n += 1; continue
        for p, m in RECOLOUR.items():
            if re.fullmatch(p, o.name) and o.data.materials[0].name in ("Paint_Body", "Canvas_Strap", "Carbon", "Lens_Glass", "Glow", "Chrome"): o.data.materials[0] = bpy.data.materials[m]
    print("maker: removed", n, "parts")
