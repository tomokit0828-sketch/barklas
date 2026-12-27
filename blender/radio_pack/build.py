"""Field radio backpack, modelled entirely from code.

  pip install bpy pillow
  python build.py --out DIR [--samples 128] [--no-render]

1 Blender unit = 7.5 cm (scene unit scale), so the pack is 71 cm tall.  X = right, -Y = front, Z = up.
Every part is its own named object; hard-surface parts keep live Bevel modifiers.
"""
import argparse, json, math, os, random, sys
import bpy, bmesh
from mathutils import Matrix, Vector, noise
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import textures, textures_rtfkt, rtfkt_parts, harness, light, membrane, mechanisms, materials, maker, motion, simplify, switches, sync

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=HERE)
ap.add_argument("--theme", choices=("purple", "olive"), default="purple")
ap.add_argument("--samples", type=int, default=128)
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--views", default="photo,hero,front,detail,panel,logo,mech,susp,back")
ap.add_argument("--no-render", action="store_true")
args = ap.parse_args()
OUT = os.path.abspath(args.out)
RT = args.theme == "purple"             # RTFKT edition; "olive" builds the plain radio pack
pi, V = math.pi, Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_enable(module="cycles")
scene = bpy.context.scene
scene.unit_settings.scale_length = harness.CM / 100
COAT = float(os.environ.get("COAT", 1.3))     # cm let out at the adjusters: 1.3 over the lab coat, 0 on the bare suit
if RT: harness.use("clonex", COAT)
scene["coat"] = harness.LET; scene["wearer"] = harness.FIT                # the check scripts read this

# ------------------------------------------------------------------ materials
MAT = {}
# colour overrides per material; "olive" is the reference photo's own colouring
THEME = {} if args.theme == "olive" else {
    "Paint_Body": ("4b0a9c", "380676", "b9a6e0"), "Paint_White": ("e6e2f0", "d2cce2", "6a4f9c"),
    "Metal_Fin": ("26242b", "19181d", "b8b2c6"), "Metal_Tube": ("35333b", "201f25", "b4b0be"),
    "Metal_Dark": ("29272f", "1b1a20", "bdb6cc"), "Metal_Box": ("2e2c35", "1e1d23", "b4aec2"),
    "Metal_Bright": ("8f8b9b", "5f5c69", "dcd8e6"),
    "Canvas": ("232127", "1a181e", "0e0d11"), "Canvas_Strap": ("4a0c90", "390872", "1c0546"),
    "Leather_Grip": ("430c84", "340868", "180539"), "Leather_Strap": ("4a0c90", "390872", "1a0540"),
    "Print_White": ("ece9f2", "dcd7e6", "b3aac4"),
    "Piping": ("5a14b0",), "Thread": ("9a7ad6",), "Brass": ("6b3fd0",), "Recess": ("0b0810",),
    "Rubber": ("1c1b1f",), "White_Plastic": ("cfcad9",), "Red_Plastic": ("8a22f0",), "Blue_Plastic": ("d9d4e6",),
    "Red_LED": ("9a2cff",), "Blue_LED": ("e4dcff",),
}

if RT: THEME.update(maker.THEME)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (*[x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c], 1)


def new_mat(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); o.location = (400, 0)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (100, 0)
    nt.links.new(b.outputs[0], o.inputs[0])
    MAT[name] = m
    return m, nt, b


def plain(name, col, metal=0., rough=.5, coat=0., emit=0.):
    col, = THEME.get(name, (col,))
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = lin(col)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = lin(col)
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = lin(col)


class G:
    """Tiny node-graph helper."""
    def __init__(s, nt):
        s.nt, s.x = nt, -1800
        a = s.n("ShaderNodeAttribute"); a.attribute_name = "rest"
        s.pos = a.outputs["Vector"]

    def n(s, t):
        k = s.nt.nodes.new(t); s.x += 60; k.location = (s.x, 300 - (s.x * 7) % 900)
        return k

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        else: sock.default_value = v

    def noise(s, scale, detail=6, stretch=None, rough=.6):
        t = s.n("ShaderNodeTexNoise"); vec = s.pos
        if stretch:
            mp = s.n("ShaderNodeMapping"); s.put(mp.inputs[0], vec)
            mp.inputs["Scale"].default_value = stretch; vec = mp.outputs[0]
        s.put(t.inputs["Vector"], vec)
        for k, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough)):
            t.inputs[k].default_value = v
        return t.outputs[0]

    def math(s, op, a, b=0., clamp=False):
        k = s.n("ShaderNodeMath"); k.operation = op; k.use_clamp = clamp
        s.put(k.inputs[0], a); s.put(k.inputs[1], b)
        return k.outputs[0]

    def ramp(s, v, lo, hi, a=0., b=1.):
        k = s.n("ShaderNodeMapRange"); k.interpolation_type = "SMOOTHSTEP"
        for i, q in enumerate((v, lo, hi, a, b)): s.put(k.inputs[i], q)
        return k.outputs[0]

    def mix(s, f, a, b):
        k = s.n("ShaderNodeMix"); k.data_type = "RGBA"
        s.put(k.inputs[0], f); s.put(k.inputs[6], a); s.put(k.inputs[7], b)
        return k.outputs[2]

    def bump(s, h, strength, dist):
        k = s.n("ShaderNodeBump")
        s.put(k.inputs["Height"], h)
        k.inputs["Strength"].default_value = strength
        k.inputs["Distance"].default_value = dist
        return k.outputs[0]

    def edge(s, radius):
        """0 on flats, 1 near edges (Cycles bevel node vs. true normal)."""
        bv = s.n("ShaderNodeBevel"); bv.samples = 8
        bv.inputs["Radius"].default_value = radius
        ge = s.n("ShaderNodeNewGeometry")
        d = s.n("ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
        s.nt.links.new(bv.outputs[0], d.inputs[0])
        s.nt.links.new(ge.outputs["True Normal"], d.inputs[1])
        return s.math("SUBTRACT", 1., d.outputs["Value"])


def worn(name, col, col2, edge_col, metal, rough, wear=.5, scratch=.0, edge_r=.03,
         grain=(1, 1, 1)):
    """Painted / oxidised metal with bright chipped edges and scratches."""
    col, col2, edge_col = THEME.get(name, (col, col2, edge_col))
    if RT: wear, scratch = .5 if name == 'Paint_Body' else .22, 0                   # light edge wear, no scratches
    m, nt, b = new_mat(name); g = G(nt)
    blot = g.ramp(g.noise(1.6, 3 if RT else 8), .38, .66, 0., .4 if RT else 1.)
    c = g.mix(blot, lin(col), lin(col2))
    fine = g.noise(70 if RT else 14, 4, grain)       # bead-blasted grain
    e = g.ramp(g.edge(edge_r), .004, .05)
    e = g.math("MULTIPLY", e, g.ramp(g.noise(5, 6), .66 - wear * .55, .74 - wear * .5))
    if scratch:
        s1 = g.ramp(g.noise(3.2, 3, (9, 9, .7)), .70, .72)
        s2 = g.ramp(g.noise(3.0, 3, (.8, 5, 11)), .70, .72)
        zone = g.ramp(g.noise(.9, 3), .5, .62)
        s = g.math("MULTIPLY", g.math("MAXIMUM", s1, s2), zone)
        chip = g.math("MULTIPLY", g.ramp(g.noise(9, 8, None, .75), .66, .69), zone)
        e = g.math("MAXIMUM", e, g.math("MULTIPLY", g.math("MAXIMUM", s, chip), scratch))
    g.put(b.inputs["Base Color"], g.mix(e, c, lin(edge_col)))
    g.put(b.inputs["Metallic"], g.ramp(e, 0, 1, metal, 1.))
    r = g.ramp(fine, .3, .7, rough - .1, rough + .13)
    g.put(b.inputs["Roughness"], g.ramp(e, 0, 1, r, .34))
    g.put(b.inputs["Normal"], g.bump(g.math("SUBTRACT", fine, e), .12, .02))
    m.diffuse_color = lin(col)


def cloth(name, col, col2, stain, weave=60., rough=.88, depth=.35, ripstop=None):
    """Waxed canvas: diagonal twill, faded patches, dark stains."""
    col, col2, stain = THEME.get(name, (col, col2, stain))
    if RT: stain = col2; depth *= 1.5               # weave and folds show, no stains
    m, nt, b = new_mat(name); g = G(nt)
    sep = g.n("ShaderNodeSeparateXYZ"); g.put(sep.inputs[0], g.pos)
    x, y, z = sep.outputs
    tw = g.math("ADD", g.math("ADD", x, g.math("MULTIPLY", y, .8)), z)
    tw = g.math("SINE", g.math("MULTIPLY", tw, weave * 2 * pi / 2.2))
    tw = g.ramp(tw, -1, 1) if weave else g.noise(16, 4)
    c = g.mix(g.ramp(g.noise(1.1, 7), .35, .68), lin(col), lin(col2))
    st = g.math("MULTIPLY", g.ramp(g.noise(2.6, 9, None, .72), .53, .62), .75)
    c = g.mix(st, c, lin(stain))
    c = g.mix(g.math("MULTIPLY", g.math("SUBTRACT", 1., tw), .22), c, lin(stain))
    if ripstop:                             # diamond grid threads, as on the Dunk side panels
        p = g.math("ADD", x, g.math("MULTIPLY", y, .8)); zz = g.math("MULTIPLY", z, .62)
        l = [g.ramp(g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", g.math(op, p, zz), 5.2))), .02, .075, 1., 0.) for op in ("ADD", "SUBTRACT")]
        rip = g.math("MAXIMUM", *l); c = g.mix(g.math("MULTIPLY", rip, .8), c, lin(ripstop))
    g.put(b.inputs["Base Color"], c)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = .12
    h = g.math("ADD", g.math("MULTIPLY", tw, .5), g.math("MULTIPLY", g.noise(3, 6), 1.2))
    if ripstop: h = g.math("ADD", h, g.math("MULTIPLY", rip, .9))
    g.put(b.inputs["Normal"], g.bump(h, depth, .03))
    m.diffuse_color = lin(col)


def picture(name, path, strength, rough=.12, coat=1.):
    m, nt, b = new_mat(name)
    t = nt.nodes.new("ShaderNodeTexImage"); t.location = (-300, 0)
    t.image = bpy.data.images.load(path); t.image.pack()
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    nt.links.new(t.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Roughness"].default_value = rough
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = .06


TEX = os.path.join(OUT, "textures")
if RT:
    tex = textures_rtfkt.make(TEX); scr_png, lens_png = tex["screen"], tex["lens"]
    plain("Chrome", "dcd9e6", 1., .09); plain("Glow", "a53cff", 0, .3, .3, 2.2); plain("Hose_Violet", "5614b4", .1, .4, .3)
    light.materials(globals()); plain("Bone", "7a2be0", 0, .42, .2, .22); plain("Hub", "a77bff", 0, .35, .4); 
    plain("Label", "cbb8f2", 0, .5, 0, .35); plain("Ink_Dark", "140a26", 0, .5); plain("Lamp_Off", "24123f", 0, .15, 1); plain("Glow_White", "f1eaff", 0, .3, .3, 2.)
    for k_ in switches.SCREENS[1:]: picture(f"Page_{k_}", tex[k_], 1., .4, .1)
    plain("Thread_Dim", "5d3a96", 0, .8)            # tone-on-tone stitching
    plain("PE_Sheet", "1b1226", 0, .42)
    plain("Glow_Soft", "b266ff", 0, .4, 0, .9); plain("PTFE", "eceaf0"); plain("Ink", "f4f2f8", 0, .4, 0, .25)
    plain("Steel", "8d8c94", 1., .2); plain("Glow_Dim", "8a4be0", 0, .5, 0, .35); plain("Glow_Vial", "9a55f0", 0, .5, 0, .5)
    for n_, c_ in (("Glass", "ffffff"), ("Water", "ffffff"), ("Liquid", "ffffff"), ("Liquid_Dark", "ffffff"), ("Bubble", "ffffff")):
        plain(n_, c_, 0, 0); q_ = MAT[n_].node_tree; b_ = next(n for n in q_.nodes if n.type == "BSDF_PRINCIPLED"); b_.inputs["Transmission Weight"].default_value = 1
        if n_ in ("Liquid", "Liquid_Dark", "Water"):                # dye absorbs along the light path (Beer-Lambert), so deep liquid is darker than its edge
            v_ = q_.nodes.new("ShaderNodeVolumeAbsorption"); v_.inputs["Color"].default_value = lin("d26cff"); v_.inputs["Density"].default_value = {"Liquid": 1.7, "Liquid_Dark": 9.}.get(n_, 14.)      # the 7 mm bore needs stronger dye
            q_.links.new(v_.outputs[0], next(n for n in q_.nodes if n.type == "OUTPUT_MATERIAL").inputs["Volume"])
    # 2x2 twill: each tow passes over two and under two, stepping one tow per row
    m_, q_, b_ = new_mat("Carbon"); g_ = G(q_); sp = g_.n("ShaderNodeSeparateXYZ"); g_.put(sp.inputs[0], g_.pos)
    u_ = g_.math("MULTIPLY", g_.math("ADD", sp.outputs[0], sp.outputs[1]), 22.); w_ = g_.math("MULTIPLY", sp.outputs[2], 22.)
    k_ = g_.math("MODULO", g_.math("ADD", g_.math("ADD", g_.math("FLOOR", u_), g_.math("FLOOR", w_)), 400.), 4.)
    over = g_.math("LESS_THAN", k_, 1.5); r_ = lambda t: g_.math("ABSOLUTE", g_.math("SINE", g_.math("MULTIPLY", t, pi)))
    tow = g_.math("ADD", g_.math("MULTIPLY", over, r_(w_)), g_.math("MULTIPLY", g_.math("SUBTRACT", 1., over), r_(u_)))
    g_.put(b_.inputs["Base Color"], g_.mix(g_.math("MULTIPLY", tow, g_.ramp(over, 0, 1, .45, 1.)), lin("08070b"), lin("35313e")))
    b_.inputs["Roughness"].default_value = .42; b_.inputs["Metallic"].default_value = .35; b_.inputs["Coat Weight"].default_value = .5; b_.inputs["Coat Roughness"].default_value = .04
    g_.put(b_.inputs["Normal"], g_.bump(tow, .25, .01))
    plain("Membrane", "d9cbff", 0, .22, .8); b_ = next(n for n in bpy.data.materials["Membrane"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b_.inputs["Transmission Weight"].default_value = .92; b_.inputs["IOR"].default_value = 1.25
    picture("Tank_Fluid", tex["tank"], .7, .3, .15); picture("Vial_Panel", tex["vial"], 1., .35, .1)
else:
    scr_png, lens_png = textures.make(TEX)
worn("Paint_Body", "3b3f2f", "2e3226", "b4b5a8", 0., .5, .7, .75, .03)
worn("Metal_Fin", "6c6b70", "545358", "e0e0e0", .92 if RT else .65, .42, .8, .8, .025)
worn("Metal_Tube", "a2a3a5", "6c6c6f", "d8d8d8", .95, .28, .3, .5, .02)
worn("Metal_Dark", "4a4a4f", "343438", "dcdcdc", .6, .55 if RT else .4, .85, .4, .035)
worn("Metal_Box", "66686a", "454749", "cfcfcf", .92 if RT else .6, .45, .7, .7, .035)
worn("Metal_Bright", "b9babb", "8d8e90", "f0f0f0", .95, .28, .5, .3, .02)
cloth("Canvas", "4f3e39", "40322d", "251d1a")
cloth("Canvas_Strap", "45362f", "3a2d28", "1d1613", 70)
cloth("Leather_Grip", "3a2c26", "2e231f", "1a1412", 0, .6, .8)
cloth("Leather_Strap", "4e3329", "402a22", "261813", 0, .62, .15)
cloth("Print_White", "dedad2", "cbc6bd", "a89f95", 60, .8, .2)
worn("Paint_White", "d9d8d0", "bdbcb2", "77786c", 0., .5, .3, .5, .01)
plain("Piping", "2a2523", 0, .8)
plain("Thread", "6f6656", 0, .9)
plain("Brass", "b08a45", .9, .38)
plain("Rubber", "29292a", 0, .62)
plain("Rubber_Soft", "1b1b1c", 0, .75)
plain("Recess", "1c100d", .1, .7)
plain("Black", "121213", .2, .45)
plain("White_Plastic", "c4c5c7", .35, .3, .3)
plain("Red_Plastic", "d8161c", 0, .32, .4, .12)
plain("Blue_Plastic", "1c63d6", 0, .32, .4, .12)
plain("Red_LED", "c81a1a", 0, .15, 1, .25)
plain("Blue_LED", "2a62c8", 0, .15, 1, .25)
picture("Screen_Map", scr_png, *((1., .4, .1) if RT else (.22,)))
picture("Lens_Glass", lens_png, .5)
plain("Clip_Brass", "8a6528", .95, .33)
if RT: maker.materials(globals()); materials.apply()

# ------------------------------------------------------------------ geometry
COL = {}
CUR = [None]
XF = [Matrix.Identity(4)]           # current build transform


def group(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c); COL[name] = c; CUR[0] = c


def add(name, verts, faces, mat, bevel=0., seg=2, sharp=35., uv=None, cyl=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([XF[0] @ V(v) for v in verts], [], faces)
    bm = bmesh.new(); bm.from_mesh(me)
    if uv:
        lay = bm.loops.layers.uv.new("UVMap")
        bm.verts.ensure_lookup_table()
        for f in bm.faces:
            for l in f.loops: l[lay].uv = uv[l.vert.index]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    at = me.attributes.new("rest", "FLOAT_VECTOR", "POINT")
    at.data.foreach_set("vector", [c for v in me.vertices for c in v.co])
    me.materials.append(MAT[mat])
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(sharp))
    ob = bpy.data.objects.new(name, me); CUR[0].objects.link(ob)
    # origin to the part's centre so it can be moved and rotated sensibly
    c = sum((v.co for v in me.vertices), V()) / len(me.vertices)
    me.transform(Matrix.Translation(-c)); ob.location = c
    if bevel:
        me.set_sharp_from_angle(angle=pi)
        md = ob.modifiers.new("Bevel", "BEVEL")
        md.width, md.segments = bevel, seg
        md.limit_method = "ANGLE"; md.angle_limit = math.radians(30)
        md.harden_normals = True
    return ob


def box(name, size, loc, mat, bevel=.02, seg=2, rot=None):
    x, y, z = (s / 2 for s in size)
    R = rot or Matrix.Identity(3)
    vs = [R @ V((a * x, b * y, c * z)) + V(loc) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return add(name, vs, fs, mat, bevel, seg)


def rrect(w, h, r, cx=0., cy=0., n=6):
    """Rounded rectangle outline; r may be one radius or (tr, tl, bl, br)."""
    rs = r if isinstance(r, tuple) else (r,) * 4
    out = []
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        q = rs[i]; px, py = cx + sx * (w / 2 - q), cy + sy * (h / 2 - q)
        if q <= 0: out.append((px, py)); continue
        for k in range(n + 1):
            a = pi / 2 * (i + k / n)
            out.append((px + q * math.cos(a), py + q * math.sin(a)))
    return out


def prism(name, poly, a, b, mat, bevel=.015, axis="z", seg=2):
    """Extrude 2-D outline between a and b along `axis`."""
    f = {"z": lambda p, t: (p[0], p[1], t), "x": lambda p, t: (t, p[0], p[1]),
         "y": lambda p, t: (p[0], t, p[1])}[axis]
    n = len(poly)
    vs = [f(p, a) for p in poly] + [f(p, b) for p in poly]
    fs = [tuple(range(n)), tuple(range(n, 2 * n))]
    fs += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return add(name, vs, fs, mat, bevel, seg)


def frame(name, outer, inner, a, b, mat, bevel=.015):
    """Extruded ring between two outlines with equal point counts."""
    n = len(outer)
    vs = [(*p, t) for t in (a, b) for o in (outer, inner) for p in o]
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs += [(i, j, n + j, n + i), (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i),
               (i, j, 2 * n + j, 2 * n + i), (n + i, n + j, 3 * n + j, 3 * n + i)]
    return add(name, vs, fs, mat, bevel)


def fillet(pts, r, n=7, closed=False):
    pts = [V(p) for p in pts]; out = []; m = len(pts)
    for i, p in enumerate(pts):
        if not closed and i in (0, m - 1): out.append(p); continue
        a, b = pts[i - 1] - p, pts[(i + 1) % m] - p
        q = min(r, a.length * .49, b.length * .49)
        s, e = p + a.normalized() * q, p + b.normalized() * q
        out += [(1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e for t in (k / n for k in range(n + 1))]
    return out


def smooth(pts, n=10):
    """Catmull-Rom through points."""
    P = [V(p) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                             + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-2]]


def tangents(P, closed):
    n = len(P)
    return [((P[(i + 1) % n] if closed or i < n - 1 else P[i])
             - (P[i - 1] if closed or i else P[i])).normalized() for i in range(n)]


def tube(name, pts, r, mat, sides=14, closed=False, cap_round=False):
    P = [V(p) for p in pts]
    R = list(r) if isinstance(r, (list, tuple)) else [r] * len(P)
    if cap_round:
        t0, t1 = (P[0] - P[1]).normalized(), (P[-1] - P[-2]).normalized()
        q = [(math.sin(k * pi / 12), math.cos(k * pi / 12)) for k in range(1, 6)]
        P = [P[0] + t0 * R[0] * s for s, _ in q[::-1]] + P + [P[-1] + t1 * R[-1] * s for s, _ in q]
        R = [R[0] * c for _, c in q[::-1]] + R + [R[-1] * c for _, c in q]
    T = tangents(P, closed); n = len(P)
    u = T[0].orthogonal().normalized(); vs, fs = [], []
    for i in range(n):
        if i: u = (u - T[i] * u.dot(T[i])).normalized()
        w = T[i].cross(u)
        vs += [P[i] + R[i] * (math.cos(2 * pi * k / sides) * u + math.sin(2 * pi * k / sides) * w)
               for k in range(sides)]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        off = 0
        if closed and j == 0:       # best rotational match at the seam
            off = min(range(sides), key=lambda o: (vs[i * sides] - vs[o]).length)
        fs += [(i * sides + k, i * sides + (k + 1) % sides,
                j * sides + (k + 1 + off) % sides, j * sides + (k + off) % sides) for k in range(sides)]
    if not closed: fs += [tuple(range(sides)), tuple(range((n - 1) * sides, n * sides))]
    return add(name, vs, fs, mat, sharp=50)


def lathe(name, prof, origin, axis, mat, n=64, bevel=0., closed=False):
    """Revolve [(along, radius)...] about `axis` through `origin`."""
    ax = V(axis).normalized(); u = ax.orthogonal().normalized(); w = ax.cross(u); o = V((*origin, 0)[:3])
    vs, fs, rows = [], [], []
    for a, r in prof:
        if r < 1e-6: rows.append([len(vs)]); vs.append(o + ax * a); continue
        rows.append(list(range(len(vs), len(vs) + n)))
        vs += [o + ax * a + r * (math.cos(2 * pi * k / n) * u + math.sin(2 * pi * k / n) * w) for k in range(n)]
    pairs = list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else [])
    for A, B in pairs:
        for k in range(n):
            l = (k + 1) % n
            f = [A[k % len(A)], A[l % len(A)], B[l % len(B)], B[k % len(B)]]
            f = list(dict.fromkeys(f))
            if len(f) > 2: fs.append(tuple(f))
    return add(name, vs, fs, mat, bevel, sharp=32)


def ribbon(name, pts, side, width, thick, mat, up=None, closed=False, bevel=.01):
    """Strap: rectangular section swept along pts. `side` = width direction(s)."""
    P = [V(p) for p in pts]; n = len(P); T = tangents(P, closed)
    W = width if isinstance(width, list) else [width] * n
    vs, fs = [], []
    for i in range(n):
        s = V(side[i] if isinstance(side, list) else side)
        s = (s - T[i] * s.dot(T[i])).normalized(); nn = s.cross(T[i])
        a, b = W[i] if isinstance(W[i], tuple) else (-W[i] / 2, W[i] / 2)
        vs += [P[i] + s * a - nn * thick / 2, P[i] + s * b - nn * thick / 2,
               P[i] + s * b + nn * thick / 2, P[i] + s * a + nn * thick / 2]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        fs += [(i * 4 + k, i * 4 + (k + 1) % 4, j * 4 + (k + 1) % 4, j * 4 + k) for k in range(4)]
    if not closed: fs += [(0, 1, 2, 3), tuple(range(4 * n - 4, 4 * n))]
    return add(name, vs, fs, mat, bevel, 2)


def stitches(name, path, step=.085, r=.011):
    """Row of thread dashes along a polyline, merged into one object."""
    P = [V(p) for p in path]; vs, fs = [], []; carry = 0.
    for a, b in zip(P, P[1:]):
        L = (b - a).length
        if L < 1e-6: continue
        t = (b - a) / L; s = carry
        while s < L:
            c = a + t * s; u = t.orthogonal().normalized(); w = t.cross(u); k0 = len(vs)
            for q, h in ((-.5, .5), (0, 1.25), (.5, .5)):
                vs += [c + t * step * .62 * q + r * h * (math.cos(m * pi / 2) * u + math.sin(m * pi / 2) * w) for m in range(4)]
            fs += [(k0 + 4 * i + m, k0 + 4 * i + (m + 1) % 4, k0 + 4 * i + 4 + (m + 1) % 4, k0 + 4 * i + 4 + m)
                   for i in (0, 1) for m in range(4)]
            fs += [(k0, k0 + 1, k0 + 2, k0 + 3), (k0 + 8, k0 + 9, k0 + 10, k0 + 11)]
            s += step
        carry = s - L
    return add(name, vs, fs, "Thread")


def inside(p, poly):
    r = False
    for a, b in zip(poly, poly[-1:] + poly[:-1]):
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: r = not r
    return r


LOGO = json.load(open(os.path.join(HERE, "logo_outline.json")))     # unit-width outlines


def logo(name, place, mat, cell=.04, parts=None):
    """Print the logo on any surface; place(u, v, top) maps logo space to 3-D."""
    solid = [c for c in LOGO if not any(o is not c and inside(c[0], o) for o in LOGO)]
    bm = bmesh.new()
    for c in solid[:parts]:
        loops = [c] + [h for h in LOGO if h is not c and inside(h[0], c)]
        flat = [p for l in loops for p in l]
        vs = [bm.verts.new((*p, 0)) for p in flat]
        for t in tessellate_polygon([[V((*p, 0)) for p in l] for l in loops]):
            bm.faces.new([vs[i] for i in t])
    for ax in (0, 1):                       # cut into a grid so it can follow curvature
        k = -.5
        while k < .5:
            co = V(); co[ax] = k + .0007; no = V(); no[ax] = 1
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
            k += cell
    bm.verts.index_update(); n = len(bm.verts)
    vs = [place(v.co.x, v.co.y, t) for t in (0, 1) for v in bm.verts]
    fs = [[v.index + n * t for v in f.verts] for t in (0, 1) for f in bm.faces]
    fs += [(e.verts[0].index, e.verts[1].index, e.verts[1].index + n, e.verts[0].index + n) for e in bm.edges if e.is_boundary]
    bm.free()
    return add(name, vs, fs, mat, sharp=50)


def crumple(p, amp, f=1.3):
    return amp * noise.fractal(V(p) * f, .9, 2., 4)


def softbox(name, size, loc, r, mat, bulge=(0, 0, 0), wrinkle=.03, n=30, clear=None):
    """Stuffed, slightly crumpled fabric block."""
    h = V(size) / 2; bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=n, use_grid_fill=True)
    vs = []
    for v in bm.verts:
        c = v.co
        # spend extra rows close to the corners, where the rounding happens
        q = V([math.copysign(1 - (1 - abs(t)) ** 1.5, t) * h[i] for i, t in enumerate(c)])
        inner = V([max(-(h[i] - r), min(h[i] - r, q[i])) for i in range(3)])
        d = q - inner
        nn = d.normalized() if d.length > 1e-6 else V((0, 0, 1))
        p = inner + nn * r
        k = V([p[i] / h[i] for i in range(3)])
        for i in range(3):
            j, l = (i + 1) % 3, (i + 2) % 3
            p[i] += bulge[i] * k[i] * max(0, 1 - k[j] ** 2) * max(0, 1 - k[l] ** 2)
        p += nn * crumple(p + V(loc), wrinkle)
        p += V(loc)
        if clear:                           # mould the fabric around a rotating drum: (y, z, radius)
            r_ = V((0, p.y - clear[0], p.z - clear[1]))
            if r_.length < clear[2]: p += r_.normalized() * (clear[2] - r_.length)
        vs.append(p)
    fs = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
    return add(name, vs, fs, mat, sharp=180)


def snap(name, p, n, r=.1):
    lathe(name, [(-.03, r * 1.12), (.02, r * 1.12), (.035, r), (.05, r * .92), (.045, r * .7), (.06, r * .5), (.065, 0)],
          p, n, "Brass", 28)


def screw(name, p, n, r=.05, mat="Metal_Bright"):
    lathe(name, [(-.02, r), (.02, r), (.045, r * .7), (.05, 0)], p, n, mat, 14)


# ================================================================== RADIO
group("Radio")
Z0, Z1, YB, YT, YK = 5.78, 9.08, -1.2, -.72, .95      # bottom/top z, front y bottom/top, back y
slope = math.atan2(YT - YB, Z1 - Z0)
prism("Radio_Body", [(YB, Z0), (YT, Z1), (YK, Z1), (YK, Z0)], -1.12, 2.5, "Paint_Body", .045, "x", 3)
prism("Radio_Body_Left", [(YB + .2, Z0 + .02), (YT + .2, Z1 - .02), (YK, Z1 - .02), (YK, Z0 + .02)],
      -2.5, -1.12, "Paint_Body", .03, "x")
prism("Heatsink_Recess", [(YB + .16, Z0 + .06), (YT + .16, Z1 - .06), (YT + .3, Z1 - .06), (YB + .3, Z0 + .06)],
      -2.44, -1.14, "Recess", 0, "x")
for i in range(5):
    x = -2.46 + i * .275
    w = .19 if i == 0 else .15
    prism(f"Heatsink_Fin_{i+1}", [(YB - .05, Z0 - .02), (YT - .05, Z1 + .03), (YT + .4, Z1 + .03), (YB + .4, Z0 - .02)],
          x, x + w, "Metal_Fin", .02, "x")

# Panel space: X = right, Y = up the sloped face, Z = out of the panel
c, s = math.cos(slope), math.sin(slope)
PANEL = Matrix(((1, 0, 0, 0), (0, s, -c, YB), (0, c, s, Z0), (0, 0, 0, 1)))
XF[0] = PANEL

# --- CRT display
SX, SY = .34, 2.32
prism("Display_Mount", rrect(2.36, 1.02, .1, SX - .02, SY - .08), -.01, .05, "Black", .012)
for i, (x, y) in enumerate(((-.74, .42), (-.74, -.5), (1.08, .42), (1.08, -.5))):
    screw(f"Display_Screw_{i+1}", (SX + x, SY - .06 + y * .85, .04), (0, 0, 1), .055, "Metal_Dark")
lathe("Display_Hinge", [(-.78, 0), (-.78, .06), (.78, .06), (.78, 0)], (SX, 3.2, .03), (1, 0, 0), "Metal_Bright", 20)
for i, x in enumerate((-.6, .6)): tube(f"Display_Strut_{i+1}", [(SX + x, 1.72, -.5), (SX + x, 1.72, .1)], .035, "Metal_Bright", 12)
prism("Display_Housing", rrect(1.5, 1.5, .16, SX, SY), 0, .2, "Metal_Dark", .02)
frame("Display_Bezel", rrect(1.62, 1.62, .2, SX, SY), rrect(1.32, 1.32, .13, SX, SY), .14, .34, "Metal_Dark", .025)
N = 28; vs, fs, uv = [], [], []
for j in range(N + 1):
    for i in range(N + 1):
        a, b = 2 * i / N - 1, 2 * j / N - 1
        vs.append((SX + a * .67, SY + b * .67, .2 + .13 * (1 - a * a) * (1 - b * b) ** .8))
        uv.append((i / N, j / N))
fs = [(j * (N + 1) + i, j * (N + 1) + i + 1, (j + 1) * (N + 1) + i + 1, (j + 1) * (N + 1) + i) for j in range(N) for i in range(N)]
add("Display_Screen", vs, fs, "Screen_Map", uv=uv, sharp=180)
if RT:                                   # one layer per key; motion.py brings the chosen page to the front
    for k in switches.SCREENS[1:]: add(f"Display_Page_{k}", [(x, y, z + .004) for x, y, z in vs], fs, f"Page_{k}", uv=uv, sharp=180)


def label(name, text, x, y, z, size=.062, mat="Label"):
    """Flat lettering on the control panel."""
    cu = bpy.data.curves.new("t", "FONT"); cu.body = text; cu.size = size / .7; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.offset = .001; cu.space_character = 1.08
    ob = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(ob); me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    vs = [(x + v.co.x, y + v.co.y, z) for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(ob); add(f"Label_{name}", vs, fs, mat, sharp=180)


# hood: U-shaped sheet, deep at the brow, stepped back on the cheeks
hw = .93
path = fillet([(SX - hw, 1.42, 0), (SX - hw, 3.24, 0), (SX + hw, 3.24, 0), (SX + hw, 1.42, 0)], .22, 8)
dense = []
for a, b in zip(path, path[1:]):
    k = max(1, int((b - a).length / .06)); dense += [a.lerp(b, q / k) for q in range(k)]
dense.append(path[-1])


def hood_depth(y):
    ks = ((1.42, .3), (1.75, .3), (2.55, .3 + .8 * math.tan(math.radians(30))), (3.3, .78))
    for (a, p), (b, q) in zip(ks, ks[1:]):
        if y <= b: return p + (q - p) * max(0, (y - a) / (b - a))
    return ks[-1][1]


ribbon("Display_Hood", dense, (0, 0, 1), [(0., hood_depth(p.y)) for p in dense], .055, "Metal_Dark", bevel=.012)

# --- four red keys
prism("Keys_Plate", rrect(1.36, .56, (.0, .0, .09, .09), SX - .04, 1.24), 0, .06, "Metal_Dark", .015)
for i in range(4):
    x = SX - .04 + (i - 1.5) * .31
    prism(f"Key_Frame_{i+1}", rrect(.27, .27, .03, x, 1.18), .05, .08, "Black", .008)
    prism(f"Key_{i+1}", rrect(.22, .22, .025, x, 1.18), .07, .16, "Red_Plastic", .02)

# --- right-hand control cluster
prism("Control_Plate", rrect(1.02, 1.5, .05, 1.97, 2.08), 0, .06, "Paint_Body", .015)
frame("Control_Rim", rrect(1.06, 1.54, .06, 1.97, 2.08), rrect(1.0, 1.48, .045, 1.97, 2.08), .0, .085, "Metal_Dark", .01)
for i in range(3):
    y = 2.66 - i * .24
    frame(f"Slot_{i+1}", rrect(.36, .17, .02, 1.76, y), rrect(.25, .055, .012, 1.76, y), .05, .13, "White_Plastic", .012)
    prism(f"Slot_Hole_{i+1}", rrect(.3, .1, .01, 1.76, y), .05, .075, "Black", 0)
    box(f"Slot_Tab_{i+1}", (.1, .03, .03), (1.78, y - .02, .085), "Metal_Bright", .005)
for nme, y, m in (("Blue", 2.62, "Blue_Plastic"), ("Red", 2.31, "Red_Plastic")):
    prism(f"Square_Frame_{nme}", rrect(.29, .25, .02, 2.27, y), .05, .085, "Black", .008)
    prism(f"Square_Button_{nme}", rrect(.25, .21, .025, 2.27, y), .07, .15, m, .02)
prism("Rocker_Bed", rrect(.9, .56, .02, 1.97, 1.72), .05, .075, "Black", .005)
for i in range(4):
    # concave rocker caps, alternately tipped
    x = 1.97 + (i - 1.5) * .215; up = 1 if RT else i % 2; prof = []             # RT: all rest in the OFF position
    for k in range(9):
        t = k / 8; h = .11 + .1 * (2 * t - 1) ** 2 + (.05 if up else -.05) * (2 * t - 1)
        prof.append((1.46 + .52 * t, h))
    prof += [(1.98, .06), (1.46, .06)]
    prism(f"Rocker_{i+1}", prof, x - .08, x + .08, "Red_Plastic" if i == 3 else "White_Plastic", .01, "x")

# --- toggle switches in a recessed corner
prism("Toggle_Plate", rrect(.9, 1.12, (0, .26, 0, .04), 2.05, .6), 0, .035, "Paint_Body", .01)
rim = fillet([(1.6, .04, .05), (1.6, 1.16, .05), (2.5, 1.16, .05)], .28, 10)
ribbon("Toggle_Rim", rim, (0, 0, 1), .16, .05, "Metal_Dark", bevel=.012)
for i, (x, y, t) in enumerate(((1.88, .85, .5), (2.25, .85, -.3), (1.88, .36, .6), (2.25, .36, .4))):
    prism(f"Toggle_Tag_{i+1}", rrect(.11, .34, .02, x, y), .03, .05, "Metal_Bright", .006)
    lathe(f"Toggle_Nut_{i+1}", [(.04, .1), (.09, .1), (.1, .08), (.1, .055), (.15, .055), (.15, 0)], (x, y, 0), (0, 0, 1), "Metal_Bright", 6 if i % 2 else 8, .006)
    d = V((0 if RT else t * .5, .28 * (1 if i % 2 and not RT else -1), 1)).normalized()
    tube(f"Toggle_Lever_{i+1}", [V((x, y, .12)) + d * q for q in (0, .08, .17)], [.022, .026, .04], "Metal_Bright", 10, cap_round=True)

if RT: prism("Face_Shelf", rrect(2.3, .9, .14, .2, .5, 10), 0, .04, "Paint_Body", .015)       # shallow raised panel that groups dials and lamps

# --- microphones / jacks
for i, x in enumerate((-.54, .0, 1.14)):
    lathe(f"Mic_Ring_{i+1}", [(0, .19), (.06, .19), (.08, .17), (.15, .17), (.17, .155), (.17, .125), (.12, .12), (.0, .12)],
          (x, .7, 0), (0, 0, 1), "Metal_Bright", 32, .006)
    lathe(f"Mic_Core_{i+1}", [(.0, .13), (.11, .13), (.125, .09), (.13, 0)], (x, .7, 0), (0, 0, 1), "Black", 24)
    vs, fs = [], []
    for k in range(-4, 5):                    # wire mesh grille
        q = k * .027; L = math.sqrt(max(0, .122 ** 2 - q * q))
        for ang in (.6, .6 + pi / 2):
            R = Matrix.Rotation(ang, 3, "Z"); b0 = len(vs)
            for sx in (-L, L):
                for dy, dz in ((-.005, 0), (.005, 0), (.005, .012), (-.005, .012)):
                    vs.append(R @ V((sx, q + dy, 0)) + V((x, .7, .13 + dz)))
            fs += [(b0 + m, b0 + (m + 1) % 4, b0 + 4 + (m + 1) % 4, b0 + 4 + m) for m in range(4)]
    add(f"Mic_Grille_{i+1}", vs, fs, "Metal_Bright")

# --- indicator lamps
for i in range(5):
    x = -.86 + i * .34
    lathe(f"LED_Nut_{i+1}", [(0, .1), (.045, .1), (.055, .085), (.055, .06)], (x, .19, 0), (0, 0, 1), "Metal_Dark", 6, .005)
    lathe(f"LED_{i+1}", [(.03, .066), (.09, .066), (.125, .055), (.148, .032), (.155, 0)], (x, .19, 0), (0, 0, 1),
          "Lamp_Off" if RT else "Blue_LED" if i == 4 else "Red_LED", 20)
    if RT: lathe(f"LED_On_{i+1}", [(.03, .069), (.092, .069), (.128, .058), (.152, .034), (.159, 0)], (x, .19, 0), (0, 0, 1), "Glow_White" if i == 4 else "Glow", 20)
if RT:                                   # every control carries the name of what it does (switches.py)
    for i, n in enumerate(switches.PAGES): label(f"Key_{i+1}", n, SX - .04 + (i - 1.5) * .31, 1.385, .0625)
    for i, q in enumerate(switches.ROCKERS): label(f"Rocker_{i+1}", q[0], 1.97 + (i - 1.5) * .215, 1.392, .0625, .054); label(f"Lamp_{i+1}", q[0], -.86 + i * .34, .335, .0425, .05)
    label("Lamp_5", "WEAR OK", .54, .335, .0425, .05)
    for i, (q, (x, y)) in enumerate(zip(switches.TOGGLES, ((1.88, .85), (2.25, .85), (1.88, .36), (2.25, .36)))): label(f"Toggle_{i+1}", q[0], x, y + .232, .0375, .056)
    for q, n, y in zip(switches.BUTTONS, ("Blue", "Red"), (2.62, 2.31)): label(f"Button_{n}", q[0], 2.27, y, .1515, .06, "Ink_Dark")
logo("Logo_Radio", lambda u, v, t: (.57 + u * .56, .60 + v * .56, .002 + .006 * t), "Paint_White", 1)
XF[0] = Matrix.Identity(4)

# ================================================================== HANDSET
group("Handset")
h = smooth([(2.8, -.68, 8.86), (2.98, -.78, 8.6), (3.09, -.86, 8.1), (3.13, -.92, 7.4), (3.1, -.98, 6.6), (2.98, -1.0, 6.18), (2.8, -.98, 5.92)], 8)
k = len(h) - 1
tube("Handset_Body", h, [.34 + .025 * abs(2 * i / k - 1) ** 2 for i in range(k + 1)], "Rubber", 28, cap_round=True)
for nme, z, y in (("Ear", 8.72, -.62), ("Mouth", 6.05, -.82)):
    lathe(f"Handset_{nme}piece", [(0, .3), (.3, .3), (.36, .27), (.37, 0)], (2.95, y, z), (-1, .15, 0), "Rubber", 32, .02)
prism("Handset_Cradle", [(2.5, 6.0), (3.3, 6.0), (3.42, 6.12), (3.42, 6.62), (3.62, 6.76), (3.62, 7.95), (3.36, 8.02), (3.3, 8.2),
                         (3.3, 8.85), (3.2, 8.95), (2.5, 8.95)], -.3, -.2, "Metal_Dark", .025, "y")
prism("Handset_Cradle_Pad", [(2.7, 6.2), (3.28, 6.2), (3.28, 6.72), (3.52, 6.84), (3.52, 7.86), (3.2, 7.92), (3.2, 8.7), (2.7, 8.7)],
      -.36, -.28, "Leather_Strap", .02, "y")
for i, z in enumerate((6.55, 8.25)):
    tube(f"Cradle_Hook_{i+1}", smooth([(2.5, -.45, z), (2.95, -.42, z), (3.38, -.5, z + .02), (3.5, -.62, z + .12)], 6), .035, "Metal_Bright", 10, cap_round=True)

# coiled cord
hx = []
turns, xa, xb = 24, -.55, 1.6
for i in range(turns * 14 + 1):
    t = i / (turns * 14); a = 2 * pi * turns * t
    sag = .05 * math.sin(pi * t)
    hx.append((xa + (xb - xa) * t, -1.42 + .125 * math.cos(a), 5.66 - sag + .125 * math.sin(a)))
tube("Cord_Coil", hx, .046, "Rubber_Soft", 8, cap_round=True)
tube("Cord_To_Radio", smooth([(-.55, -1.3, 5.66), (-.72, -1.32, 5.6), (-.84, -1.25, 5.72), (-.86, -1.1, 5.9)], 8), .046, "Rubber_Soft", 10)
tube("Cord_To_Handset", smooth([(1.6, -1.3, 5.66), (1.85, -1.42, 5.66), (2.25, -1.42, 5.7), (2.65, -1.25, 5.74), (2.85, -1.05, 5.74)], 8), .046, "Rubber_Soft", 10)

# ================================================================== FRAME
group("Frame")
FY = 1.45
TL, TR, TB = -2.98, 2.78, .02
tube("Frame_Tube", fillet([(TL, FY, TB), (TL, FY, 9.36), (-1.2, FY, 9.36), (-.6, FY, 9.14), (.95, FY, 9.14), (1.35, FY, 9.36), (TR, FY, 9.36), (TR, FY, TB)],
                          .55, 10, True), .15, "Metal_Tube", 24, True)
hnd = fillet([(-1.25, FY, 9.36), (-.88, .85, 10.02), (1.36, .85, 10.02), (1.62, FY, 9.36)], .3, 10)
tube("Handle_Tube", hnd, .105, "Metal_Tube", 20)
for i, x in enumerate((-1.25, 1.62)): lathe(f"Handle_Pivot_{i+1}", [(-.17, 0), (-.17, .2), (.17, .2), (.17, 0)], (x, FY, 9.36), (1, 0, 0), "Metal_Bright", 28, .015)
lathe("Handle_Grip", [(0, .11), (0, .155), (.03, .17), (1.57, .17), (1.6, .155), (1.6, .11)], (-.56, .85, 10.02), (1, 0, 0), "Leather_Grip", 32, .01)
for i, (x, z) in enumerate(((TL, 7.95), (TL, 6.0), (TL, 1.15), (TR, 7.95), (TR, 6.0), (TR, 1.15))):
    big = i in (0, 3)
    lathe(f"Frame_Collar_{i+1}", [(-.3 if big else -.1, .15), (-.3 if big else -.1, .185), (.3 if big else .1, .185), (.3 if big else .1, .15)],
          (x, FY, z), (0, 0, 1), "Metal_Bright" if big else "Canvas_Strap", 28, .01)
    sx = 1 if x < 0 else -1
    if z > 5: box(f"Frame_Bracket_{i+1}", (.5, .06, .24), (x + sx * .32, .98, z), "Metal_Dark", .015)
for i, z in enumerate((2.6, 5.6, 8.6)):
    tube(f"Frame_Crossbar_{i+1}", [(TL, FY, z), (TR, FY, z)], .09, "Metal_Tube", 16)

# ================================================================== ANTENNA
group("Antenna")
AX, AY = -2.76, .1
lathe("Antenna_Base", [(6.35, 0), (6.35, .1), (6.42, .13), (6.42, .17), (6.6, .19), (6.95, .19), (6.97, .175), (9.35, .175), (9.4, .19), (9.44, .19), (9.85, .1), (9.86, .07)],
      (AX, AY, 0), (0, 0, 1), "Rubber", 32)
# telescopic rod: each tube slides into the one below it
for nme, a, b, r_ in (("Lower", 9.7, 11.85, .084), ("Middle", 11.65, 13.8, .066), ("Upper", 13.6, 15.6, .05)):
    lathe(f"Antenna_{nme}", [(a, 0), (a, r_ - .006), (b - .06, r_ - .006), (b - .05, r_), (b, r_), (b, 0)], (AX, AY, 0), (0, 0, 1), "Rubber", 20)
lathe("Antenna_Tip", [(15.5, 0), (15.5, .08), (15.54, .1), (16.4, .1), (16.45, .085), (16.45, 0)], (AX, AY, 0), (0, 0, 1), "Rubber", 24)
for i, z in enumerate((7.0, 8.45)):
    pts = [(AX + .19 * math.cos(a), AY + .19 * math.sin(a), z) for a in [(.35 + (2 * pi - .7) * k / 28) for k in range(29)]]
    pts = [(-2.48, AY + .1, z)] + pts + [(-2.48, AY - .1, z)]
    ribbon(f"Antenna_Clamp_{i+1}", pts, (0, 0, 1), .22, .035, "Metal_Bright", bevel=.008)
    box(f"Antenna_Clamp_Foot_{i+1}", (.04, .5, .22), (-2.5, AY - .22, z), "Metal_Bright", .008)
    screw(f"Antenna_Clamp_Screw_{i+1}", (-2.52, AY - .36, z), (-1, 0, 0), .045, "Metal_Dark")
tube("Antenna_Cable", smooth([(AX, AY, 6.4), (AX, AY, 6.05), (AX + .06, AY - .2, 5.72), (-2.5, -.5, 5.62), (-2.25, -.75, 5.66), (-2.1, -.8, 5.82)], 8), .035, "Rubber_Soft", 10)
tube("Radio_Cable", smooth([(-1.75, -1.0, 5.82), (-1.7, -1.08, 5.66), (-1.5, -1.1, 5.6), (-1.32, -1.08, 5.68), (-1.3, -1.0, 5.82)], 8), .028, "Rubber_Soft", 8)

# ================================================================== MAIN BAG
group("Bag")
BW = 2.35                                    # half width
softbox("Bag_Body", (2 * BW, 2.0, 3.3), (0, -.18, 3.72), .42, "Canvas", (.05, .14, .06), .035, clear=(-.04, 1.28, 1.33))
prof = fillet([(0, .85, 5.46), (0, -1.27, 5.46), (0, -1.27, 3.05)], .5, 12)
PL = [0.]
for a, b in zip(prof, prof[1:]): PL.append(PL[-1] + (b - a).length)
FL = PL[-1]


def flap(x, t, off=0.):
    """Point on the flap surface: x across, t = arc length from the back edge."""
    t = max(0., min(FL, t)); i = max(0, min(len(prof) - 2, next((k for k, q in enumerate(PL) if q >= t), 1) - 1))
    a, b = prof[i], prof[i + 1]
    p = a.lerp(b, (t - PL[i]) / max(1e-9, PL[i + 1] - PL[i])); d = (b - a).normalized()
    n = V((0, d.z, -d.y))                  # outward
    q = 1 - min(1, abs(x) / 2.4) ** 2.5
    bul = .15 * q * math.sin(min(1, t / FL) * pi * .8) + crumple((x, t, 3.), .03) - .05 * (1 - q)
    return V((x, p.y, p.z)) + n * (off + bul)


FWD, FR = 2.33, .62


def half(t):
    d = t - (FL - FR)
    return FWD - (FR - math.sqrt(max(0, FR * FR - d * d)) if d > 0 else 0)


rows = [FL * k / 46 for k in range(40)]
rows += [FL - FR + FR * math.sin(k / 12 * pi / 2) for k in range(13) if FL - FR + FR * math.sin(k / 12 * pi / 2) > rows[-1] + .01]
vs, fs, nx = [], [], 48
for off in (0., .05):
    for t in rows: vs += [flap((2 * i / nx - 1) * half(t), t, off) for i in range(nx + 1)]
nr, m = len(rows), nx + 1; S = nr * m
for j in range(nr - 1):
    for i in range(nx):
        a = j * m + i
        fs += [(a, a + 1, a + m + 1, a + m), (S + a, S + a + 1, S + a + m + 1, S + a + m)]
for j in range(nr - 1): fs += [(j * m, (j + 1) * m, S + (j + 1) * m, S + j * m), (j * m + nx, (j + 1) * m + nx, S + (j + 1) * m + nx, S + j * m + nx)]
for i in range(nx): fs += [(i, i + 1, S + i + 1, S + i), (S - m + i, S - m + i + 1, 2 * S - m + i + 1, 2 * S - m + i)]
add("Bag_Flap", vs, fs, "Canvas", sharp=60)


def flap_edge(inset, off):
    L = [flap(-(half(t + inset * .0) - inset), min(t, FL - inset), off) for t in rows]
    R = [flap((half(t) - inset), min(t, FL - inset), off) for t in rows]
    xl = -(half(FL) - inset); mid = [flap(xl + (-2 * xl) * k / 40, FL - inset, off) for k in range(1, 40)]
    return L + mid + R[::-1]


tube("Bag_Flap_Piping", flap_edge(0, .03), .05, "Piping", 10)
stitches("Bag_Flap_Stitch", flap_edge(.13, .055))

SXS = (-1.17, .82)
for i, x0 in enumerate(SXS):
    ts = [FL * .02 + (FL * .98 + .05) * k / 60 for k in range(61)]
    pts = [flap(x0, t, .085) for t in ts if t < FL]
    e = pts[-1]
    tail = [e + V((0, .0, -.12)), e + V((0, .02, -.3)), e + V((0, .04, -.46)), e + V((0, .05, -.55)), e + V((0, .05, -.6))]
    W = [.36] * len(pts) + [.36, .36, .33, .22, .08]
    ribbon(f"Flap_Strap_{i+1}", pts + tail, (1, 0, 0), W, .045, "Canvas_Strap", bevel=.012)
    for sd in (-1, 1):
        stitches(f"Flap_Strap_Stitch_{i+1}{'LR'[sd > 0]}", [p + V((sd * .135, 0, 0)) + (V((0, -.03, .0)) if p.z < 5 else V((0, -.012, .024))) for p in pts + tail[:2]], .08, .009)
    snap(f"Flap_Snap_{i+1}", e + V((0, .0, -.32)), (0, -1, .05), .1)

# printed between the two straps, following the flap's bulge and creases
logo("Logo_Bag", lambda u, v, t: flap(-.175 + u * 1.42, FL - 1.33 - v * 1.42, .046 + .016 * t), "Print_White")

if RT:                                       # the RTFKT edition swaps the canvas flap for the membrane cover
    for o in [o for o in COL["Bag"].objects if o.name.startswith(("Bag_Flap", "Flap_", "Logo_Bag"))]: bpy.data.objects.remove(o)
    membrane.build(globals())

# wide belts that carry the cylinder
CZ, CY, CR = 1.28, -.04, 1.28
for i, x0 in enumerate((-1.2, .8)):
    R = 1.31
    pts = [V((x0, -1.33, 3.75)), V((x0, -1.36, 3.3)), V((x0, -1.37, 2.9)), V((x0, -1.37, 2.4)), V((x0, -1.365, 1.9)), V((x0, -1.355, 1.55))]
    pts += [V((x0, CY - R * math.cos(a), CZ - R * math.sin(a))) for a in [pi * k / 40 for k in range(0, 41)]]
    pts += [V((x0, 1.2, 2.2)), V((x0, 1.1, 3.2))]
    pts = smooth(pts, 3)
    ribbon(f"Belt_{i+1}", pts, (1, 0, 0), .8, .05, "Canvas", bevel=.012)
    T = tangents(pts, False); out = [V((1, 0, 0)).cross(t) for t in T]
    out = [n if n.dot(p - V((x0, 0, 2.4))) > 0 else -n for n, p in zip(out, pts)]
    for sd in (-1, 1):
        L = "LR"[sd > 0]
        ribbon(f"Belt_Edge_{i+1}{L}", [p + n * .012 + V((sd * .36, 0, 0)) for p, n in zip(pts, out)], (1, 0, 0), .13, .06, "Canvas_Strap", bevel=.012)
        stitches(f"Belt_Stitch_{i+1}{L}", [p + n * .03 + V((sd * .265, 0, 0)) for p, n in zip(pts, out)], .085, .01)

# ================================================================== SIDE POUCH
group("Side_Pouch")
PX, PW, PD = -2.98, 1.18, 1.9
softbox("Pouch_Body", (PW, PD, 2.75), (PX, -.2, 3.98), .3, "Canvas", (.08, .1, .05), .03, 24)
lp = fillet([(-2.42, 0, 5.42), (-3.67, 0, 5.42), (-3.67, 0, 3.5)], .32, 10)


def pflap(t_i, y, off):
    p = lp[t_i]; d = (lp[min(t_i + 1, len(lp) - 1)] - lp[max(0, t_i - 1)]).normalized()
    return V((p.x, y, p.z)) + V((d.z, 0, -d.x)) * off


# densify the profile so corner rounding is smooth
q = []
for a, b in zip(lp, lp[1:]):
    k = max(1, int((b - a).length / .08)); q += [a.lerp(b, i / k) for i in range(k)]
lp = q + [lp[-1]]


def phalf(p):
    r, d = .45, 3.5 + .45 - p.z
    return (.97 - (r - math.sqrt(max(0, r * r - d * d)) if (d > 0 and p.x < -3.6) else 0))


vs, fs, nx = [], [], 20; m = nx + 1; nr = len(lp); S = nr * m
for off in (0, .05):
    for j, p in enumerate(lp): vs += [pflap(j, -.2 + (2 * i / nx - 1) * phalf(p), off) for i in range(m)]
for j in range(nr - 1):
    for i in range(nx):
        a = j * m + i; fs += [(a, a + 1, a + m + 1, a + m), (S + a, S + a + 1, S + a + m + 1, S + a + m)]
    for e in (0, nx): fs.append((j * m + e, (j + 1) * m + e, S + (j + 1) * m + e, S + j * m + e))
for i in range(nx): fs += [(i, i + 1, S + i + 1, S + i), (S - m + i, S - m + i + 1, 2 * S - m + i + 1, 2 * S - m + i)]
add("Pouch_Flap", vs, fs, "Canvas", sharp=60)


def pedge(ins, off):
    A = [pflap(j, -.2 - phalf(p) + ins, off) for j, p in enumerate(lp)]
    B = [pflap(j, -.2 + phalf(p) - ins, off) for j, p in enumerate(lp)]
    for L in (A, B):
        for p in L: p.z = max(p.z, 3.5 + ins)
    return A + B[::-1]


tube("Pouch_Flap_Piping", pedge(0, .03), .05, "Piping", 10)
stitches("Pouch_Flap_Stitch", pedge(.13, .055))
ps = [pflap(j, -.2, .08) for j in range(len(lp))]
e = ps[-1]; ps += [e + V((.0, 0, -.2)), e + V((.03, 0, -.42)), e + V((.05, 0, -.52)), e + V((.05, 0, -.57))]
ribbon("Pouch_Strap", ps, (0, 1, 0), [.34] * len(lp) + [.34, .32, .2, .08], .045, "Canvas_Strap", bevel=.012)
snap("Pouch_Snap", e + V((-.02, 0, -.3)), (-1, 0, .05), .1)
for nme, z in (("Upper", 4.0), ("Lower", 2.98)):
    # band hugging three sides of the pouch
    hx_, hy = PW / 2 + .075, PD / 2 + (.10 if nme == "Upper" else .07)
    loop = fillet([(PX + .5, -.2 - hy, z), (PX - hx_, -.2 - hy, z), (PX - hx_, -.2 + hy, z), (PX + .5, -.2 + hy, z)], .32, 10)
    ribbon(f"Pouch_Band_{nme}", loop, (0, 0, 1), .17, .05, "Canvas_Strap", bevel=.012)
    out = [V((0, 0, 1)).cross(t) for t in tangents(loop, False)]
    out = [o if o.dot(p - V((PX, -.2, z))) > 0 else -o for o, p in zip(out, loop)]
    for d in (-.05, .05):
        stitches(f"Pouch_Band_Stitch_{nme}{'AB'[d > 0]}", [p + o * .03 + V((0, 0, d)) for p, o in zip(loop, out)], .08, .009)
for i in range(5):
    box(f"Pouch_Lace_{i+1}", (.16, .1, .24), (-2.38, -1.12 + .02 * (i % 2), 2.85 + i * .5), "Piping", .03)

# ================================================================== SIDE EQUIPMENT BOX
group("Side_Box")
if RT:
    box("VialRack_Back", (.98, .95, 3.0), (2.87, .3, 4.02), "Metal_Box", .04, 3)
    box("VialRack_Foot", (1.02, 1.5, .1), (2.87, -.45, 2.55), "Metal_Dark", .02)
    for i, x in enumerate((2.45, 3.29)): tube(f"VialRack_Rail_{i+1}", fillet([(x, -.1, 2.62), (x, -.2, 5.5), (x, .4, 5.5)], .1, 5), .045, "Chrome", 12)
    XF[0] = Matrix.Identity(4)
else:
    box("SideBox_Body", (.92, 1.75, 2.75), (2.86, -.12, 3.95), "Metal_Box", .04, 3)
    box("SideBox_Head", (1.0, 1.85, .62), (2.87, -.12, 5.24), "Metal_Box", .03, 3)
    XF[0] = Matrix(((1, 0, 0, 0), (0, 0, -1, -1.045), (0, 1, 0, 0), (0, 0, 0, 1)))
    frame("SideBox_Slot", rrect(.78, .2, .02, 2.88, 5.38), rrect(.64, .075, .01, 2.88, 5.38), -.02, .07, "Metal_Dark", .012)
    prism("SideBox_Slot_Hole", rrect(.66, .1, .01, 2.88, 5.38), -.02, .01, "Black", 0)
    for i, x in enumerate((2.62, 2.92)):
        lathe(f"SideBox_Knob_{i+1}", [(0, .115), (.07, .11), (.09, .09), (.09, 0)], (x, 5.1, 0), (0, 0, 1), "Black", 28)
        lathe(f"SideBox_Knob_Cap_{i+1}", [(.08, .05), (.11, .045), (.12, 0)], (x - .02, 5.08, 0), (0, 0, 1), "White_Plastic", 16)
    XF[0] = Matrix.Identity(4)
    for i, z in enumerate((4.55, 3.72, 2.9)):
        tube(f"Cartridge_{i+1}", [(2.5, -.98, z - .42), (3.25, -.98, z - .42)], .13, "Metal_Box", 20, cap_round=True)
        lp2 = fillet([(2.36, -1.12, z), (3.42, -1.12, z), (3.42, .85, z), (2.36, .85, z)], .09, 5)
        ribbon(f"Box_Strap_{i+1}", lp2, (0, 0, 1), .46, .045, "Leather_Strap", bevel=.012)
        tongue = [(2.4 + .5 * k / 4, -1.165, z) for k in range(5)] + [(2.9 + .23 * math.sin(a), -1.165, z) for a in (pi / 2 * k / 8 for k in range(1, 9))]
        ribbon(f"Box_Strap_Tongue_{i+1}", tongue, (0, 0, 1), [.44] * 5 + [max(.03, .44 * math.cos(pi / 2 * k / 8)) for k in range(1, 9)], .04, "Leather_Strap", bevel=.008)
        box(f"Box_Clip_{i+1}", (.09, .07, .56), (3.24, -1.17, z), "Metal_Bright", .015)
        tube(f"Box_Buckle_{i+1}", fillet([(3.24, -1.15, z + .29), (3.6, -1.0, z + .29), (3.6, -1.0, z - .29), (3.24, -1.15, z - .29)], .07, 4, True), .028, "Metal_Dark", 10, True)
        ribbon(f"Box_Strap_End_{i+1}", smooth([(3.2, -1.14, z), (3.42, -1.12, z), (3.66, -1.03, z), (3.74, -.86, z), (3.62, -.72, z), (3.42, -.7, z)], 5), (0, 0, 1), .44, .04, "Leather_Strap", bevel=.01)
    box("SideBox_Rail", (.05, .12, 2.4), (3.5, -.3, 3.75), "Metal_Dark", .01)

# ribbon cable to the cylinder
box("RibbonCable_Plug_Top", (.95, .2, .14), (2.72, -1.02, 2.52), "Black", .02)
box("RibbonCable_Plug_Low", (.95, .16, .12), (2.55, -1.12, 1.98), "Metal_Dark", .015, rot=Matrix.Rotation(-.5, 3, "X"))
for k in range(16):
    d = (k - 7.5) * .055
    tube(f"RibbonCable_{k+1:02d}", smooth([(2.72 + d, -1.05, 2.5), (2.8 + d, -1.38, 2.49), (2.88 + d, -1.68, 2.46), (2.82 + d, -1.72, 2.18), (2.66 + d, -1.42, 1.98), (2.55 + d, -1.14, 1.98)], 7),
         .031, "Rubber_Soft", 8)

# ================================================================== CYLINDER
group("Cylinder")
C0, XD = (0, CY, CZ), (1, 0, 0)
lathe("Cyl_Core", [(-2.75, 0), (-2.75, .95), (-2.0, 1.02), (2.2, 1.02), (2.2, 0)], C0, XD, "Metal_Dark", 72)
lathe("Cyl_Front_Flange", [(-3.12, .74), (-3.12, 1.22), (-3.08, 1.28), (-2.94, 1.28), (-2.9, 1.24), (-2.9, .74)], C0, XD, "Metal_Dark", 96, .015, True)
for i in range(4):
    a = -2.78 + i * .17
    lathe(f"Cyl_Fin_{i+1}", [(a, .9), (a, 1.27 - i * .012), (a + .055, 1.27 - i * .012), (a + .055, .9)], C0, XD, "Metal_Dark", 96, .014, True)
if not RT: lathe("Cyl_Sleeve_Left", [(-2.12, .95), (-2.12, 1.14), (-2.06, 1.19), (-1.0, 1.19), (-1.0, .95)], C0, XD, "Metal_Dark", 96, .015, True)
lathe("Lens_Barrel", [(-3.3, .56), (-3.3, .72), (-3.27, .76), (-2.8, .76), (-2.8, .56)], C0, XD, "Metal_Dark", 72, .015, True)
lathe("Lens_Inner", [(-3.27, .57), (-3.08, .52), (-3.08, .48), (-2.8, .48), (-2.8, .57)], C0, XD, "Black", 64, 0, True)
vs, fs, uv = [(-3.16, CY, CZ)], [], [(.5, .5)]
for j in range(1, 7):
    r = .53 * j / 6
    for k in range(48):
        a = 2 * pi * k / 48
        vs.append((-3.16 + .08 * (j / 6) ** 2, CY + r * math.cos(a), CZ + r * math.sin(a)))
        uv.append((.5 - .5 * j / 6 * math.cos(a), .5 + .5 * j / 6 * math.sin(a)))
fs = [(0, 1 + k, 1 + (k + 1) % 48) for k in range(48)]
fs += [(1 + (j - 1) * 48 + k, 1 + (j - 1) * 48 + (k + 1) % 48, 1 + j * 48 + (k + 1) % 48, 1 + j * 48 + k) for j in range(1, 6) for k in range(48)]
add("Lens_Glass", vs, fs, "Lens_Glass", uv=uv, sharp=180)

if not RT:
    lathe("Drum", [(-.86, .95), (-.86, 1.16), (-.8, 1.2), (.32, 1.2), (.34, 1.27), (.41, 1.27), (.43, 1.2), (.43, .95)], C0, XD, "Metal_Dark", 96, .012, True)
    NB = 22
    for i in range(NB):
        a = 2 * pi * i / NB
        XF[0] = Matrix.Translation(V(C0)) @ Matrix.Rotation(a, 4, "X") @ Matrix.Translation((-.24, 0, 1.19))
        frame(f"Drum_Slot_{i+1:02d}", rrect(1.0, .16, .02), rrect(.88, .06, .012), 0, .1, "Metal_Fin", .012)
        prism(f"Drum_Slot_Hole_{i+1:02d}", rrect(.9, .08, .01), 0, .035, "Black", 0)
    XF[0] = Matrix.Identity(4)
lathe("Cyl_Collar", [(1.1, .95), (1.1, 1.2), (1.42, 1.2), (1.46, 1.25), (1.7, 1.25), (1.74, 1.2), (1.74, .95)], C0, XD, "Metal_Dark", 96, .015, True)
lathe("Cyl_Right", [(1.7, .9), (1.7, 1.12), (2.86, 1.12), (2.9, 1.18), (3.02, 1.18), (3.06, 1.14), (3.06, .98), (2.96, .95), (2.96, 0), (1.7, 0)], C0, XD, "Metal_Box", 96, .015)
for i, a in enumerate((-1.95, -2.45, 2.0)):       # square studs
    n = V((0, math.sin(a), -math.cos(a))) if i == 2 else V((0, math.cos(a), math.sin(a)))
    n = V((0, -math.cos((.12, .62, -.9)[i]), -math.sin((.12, .62, -.9)[i])))
    R = Matrix((V((1, 0, 0)), n.cross(V((1, 0, 0))), n)).transposed()
    box(f"Cyl_Stud_{i+1}", (.2, .2, .3), V(C0) + V((2.35 - .1 * i, 0, 0)) + n * 1.22, "Metal_Dark", .015, rot=R)

# ================================================================== BACK, fitted to a 170 cm wearer
group("Back_Harness")
# padded back panel, split down the middle so nothing hard can touch the wearer's spine
for i, z in enumerate((2.2, 3.5, 4.8, 6.1, 7.4)):
    for L, x in (("L", -1.8), ("R", 1.6)):       # 11 cm air channel over the spine, 2.6 cm vents between rows
        if harness.FIT == "clonex":              # narrower back: pads follow its curve, 6 cm channel over the spine
            x = harness.CX + (-1 if L == "L" else 1) * 7. / harness.CM; z = 7.6 + (-6 - 8.3 * (4 - i)) / harness.CM
            o = softbox(f"Back_Pad_{i+1}{L}", (8. / harness.CM, .52, .94), (x, 1.66, z), .2, "Canvas_Strap", (0, 0, 0), .02, 14)
            for v in o.data.vertices:
                w_ = o.location + v.co; p = harness.local(w_); t = min(1, max(0, (w_.y - 1.45) / .4)); v.co.y += t * (min(6.3 if i < 3 else 2.6, max(-1., harness.back_y(p.x, p.z) - .1)) - harness.local((0, 1.92, 0)).y) / harness.CM
            continue
        softbox(f"Back_Pad_{i+1}{L}", (1.9, .52, .96), (x, 1.66, z), .2, "Canvas_Strap", (0, .09, 0), .03, 14)
harness.build(globals())
if RT: sync.build(globals())

if RT:
    rtfkt_parts.setup(globals()); mechanisms.setup(globals())
    CUR[0] = COL["Side_Box"]
    rtfkt_parts.vial("Vial_VOID", V((2.88, -.72, 2.6)), 2.9); mechanisms.vial(); mechanisms.instruments()
    for i, z in enumerate((3.12, 4.62)):
        ribbon(f"Vial_Strap_{i+1}", fillet([(2.43, -1.06, z), (2.55, -1.19, z), (3.21, -1.19, z), (3.4, -1.06, z), (3.4, -.24, z), (2.43, -.24, z)], .08, 5, True), (0, 0, 1), .16, .045, "Leather_Strap", closed=True)
    for i, z in enumerate((3.12, 4.62)):     # drawer runners, hidden in the rack until the vial slides out
        for j, x in enumerate((2.55, 3.17)): tube(f"Vial_Slide_{i * 2 + j + 1}", [(x, -.26, z), (x, .7, z)], .035, "Chrome", 12)
    CUR[0] = COL["Cylinder"]; CANS = rtfkt_parts.tank()
    rtfkt_parts.spine()
    # sprung load carriage: the whole payload rides on two guide rods and hangs from long elastic cords
    group("Suspension")
    for L, s in (("L", -1), ("R", 1)):
        x = -.1 + s * 2.2
        tube(f"Guide_Rod_{L}", [(x, 1.2, 2.55), (x, 1.2, 8.65)], .05, "Chrome", 16)
        for j, z in enumerate((2.6, 8.6)): box(f"Guide_Block_{L}{j+1}", (.3, .34, .22), (x, 1.32, z), "Metal_Dark", .03)
        for j, z in enumerate((3.58, 7.62)):
            lathe(f"Slider_Bearing_{L}{j+1}", [(-.15, .055), (-.15, .12), (.15, .12), (.15, .055)], (x, 1.2, z), (0, 0, 1), "Metal_Bright", 24, .01)
            box(f"Slider_Plate_{L}{j+1}", (.5, .06, .3), (x, 1.03, z), "Metal_Dark", .015)
        mechanisms.adjuster(L, s, x)
        c = -.1 + s * 1.2                      # hot-swap battery: the densest item sits high and against the back
        box(f"Power_Cell_{L}", (1.15, .2, 2.5), (c, 1.07, 7.35), "Paint_Body", .05, 3)
        box(f"Power_Cell_Latch_{L}", (.4, .05, .12), (c, 1.19, 8.42), "Metal_Bright", .012)
    lathe("Suspension_Lock_Hub", [(-.1, 0), (-.1, .13), (.1, .13), (.1, 0)], (2.3, 1.36, 4.7), (0, 1, 0), "Metal_Bright", 24, .012)
    box("Suspension_Lock_Lever", (.1, .1, .62), (2.3, 1.5, 4.96), "Paint_Body", .03)

# ------------------------------------------------------------------ studio
if RT: maker.build(globals()); simplify.apply(); maker.finish()
model = [o for c_ in COL.values() for o in c_.objects]
if RT: print("JOINTS", motion.build(PANEL, rtfkt_parts.PIVOTS, scene, globals()))
group("Studio")


def flat_mat(name, col, rough=.6):
    plain(name, col, 0, rough); return name


flat_mat("Studio_White", "e6e6e8", .55)
arc = [(-26, 0.)] + [(9 + 6 * math.sin(a), 6 - 6 * math.cos(a)) for a in (pi / 2 * k / 16 for k in range(17))] + [(15, 40)]
vs = [(x, y, z - .005) for y, z in arc for x in (-60, 60)]
cyc = add("Studio_Cyclorama", vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(arc) - 1)], "Studio_White", sharp=180)


def light(name, loc, target, size, power, col=(1, 1, 1)):
    if RT: power *= {"Key": 1.45, "Fill_Right": .55, "Top": .8, "Rim_Left": 1.5}.get(name, 1.25)      # more contrast between lit and shaded sides
    l = bpy.data.lights.new(name, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = col
    o = bpy.data.objects.new(name, l); CUR[0].objects.link(o); o.location = loc
    o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()


light("Key", (-9, -13, 15), (0, 0, 5), (7, 7), 2600)
light("Fill_Right", (13, -9, 8), (0, 0, 5), (4, 10), 900, (.92, .96, 1))
light("Rim_Left", (-13, 5, 11), (0, 0, 6), (3, 10), 1300)
light("Top", (0, 1, 21), (0, 0, 4), (9, 6), 1200)
if RT:                                   # black glossy floor, circuit-space sky, violet rims
    bpy.data.objects.remove(cyc); plain("Studio_Floor", "08050e", .1, .33)
    lathe("Studio_Floor", [(-.02, 0), (-.02, 70)], (0, 0, 0), (0, 0, 1), "Studio_Floor", 96)
    light("Back_Key", (5, 15, 15), (0, 0, 5), (7, 7), 2400)
    light("Rim_Violet_L", (-9, 9, 9), (0, 0, 5), (3, 12), 1500, (.55, .2, 1)); light("Rim_Violet_R", (10, 8, 8), (0, 0, 5), (3, 12), 1500, (.6, .25, 1))
w = bpy.data.worlds.new("World"); scene.world = w
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
wo = next((n for n in w.node_tree.nodes if n.type == "OUTPUT_WORLD"), None) or w.node_tree.nodes.new("ShaderNodeOutputWorld")
w.node_tree.links.new(bg.outputs[0], wo.inputs[0])
bg.inputs[0].default_value = (.75, .8, .9, 1); bg.inputs[1].default_value = .18
if RT:
    env = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(tex["sky"]); env.image.pack()
    # the camera sees the circuit sky; reflections see a neutral banded studio so chrome stays silver
    nt = w.node_tree; N, L = nt.nodes, nt.links
    co, sep_, rp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
    L.new(co.outputs["Generated"], sep_.inputs[0]); mr = N.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1
    L.new(sep_.outputs[2], mr.inputs[0]); L.new(mr.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].position, e[0].color = 0, (.02, .015, .04, 1); e[1].position, e[1].color = 1, (.5, .45, .7, 1)
    for p_, c_ in ((.47, (.03, .02, .06, 1)), (.53, (.75, .72, .95, 1)), (.66, (.10, .07, .2, 1)), (.78, (.9, .88, 1., 1))): e.new(p_).color = c_
    lp_, bg2, mx = N.new("ShaderNodeLightPath"), N.new("ShaderNodeBackground"), N.new("ShaderNodeMixShader")
    L.new(rp.outputs[0], bg2.inputs[0]); bg2.inputs[1].default_value = .55
    L.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .8
    L.new(lp_.outputs["Is Camera Ray"], mx.inputs[0]); L.new(bg2.outputs[0], mx.inputs[1]); L.new(bg.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], wo.inputs[0])


def camera(name, loc, target, lens, roll=0., sy=0.):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.lens = lens; cd.shift_y = sy
    o = bpy.data.objects.new(name, cd); CUR[0].objects.link(o); o.location = loc
    o.rotation_euler = ((V(target) - V(loc)).to_track_quat("-Z", "Y").to_matrix() @ Matrix.Rotation(roll, 3, "Z")).to_euler()
    return o


cams = {
    "photo": (camera("Cam_Photo", (-7.9, -11.9, 9.0), (-.75, 0, 7.9), 17.6 if RT else 19.2, math.radians(1.2)), (1000, 1778)),
    "front": (camera("Cam_Front", (0, -30, 6), (0, 0, 5.2), 62), (1000, 1000)),
    "detail": (camera("Cam_Detail", (-3.2, -9.5, 9.2), (.5, -.9, 7.3), 38), (1500, 1000)),
    "logo": (camera("Cam_Logo", (-2.6, -10.5, 6.4), (-.1, -1, 5.2), 40), (1200, 1200)),
    "hero": (camera("Cam_Hero", (8.2, -16.0, 6.6), (.15, 0, 5.75), 31), (1200, 1500)),
    "susp": (camera("Cam_Susp", (5.5, 15.5, 7.4), (-.1, 1.1, 5.9), 40), (1200, 1500)),
    "panel": (camera("Cam_Panel", (-.5, -10.5, 8.6), (.75, -.9, 7.0), 38), (1200, 1500)),
    "mech": (camera("Cam_Mech", (11.6, -9.6, 4.9), (3.0, -.3, 3.55), 60), (1200, 1500)),
    "back": (camera("Cam_Back", (7.5, 14.5, 8.5) if RT else (11, 7.5, 8.5), (0, 0, 5.6), 27 if RT else 24), (1000, 1250)),
}
scene.camera = cams["photo"][0]
OPEN = ("photo", "hero", "detail")            # stills shown deployed; the rest use the compact wearing pose
r = scene.render
r.engine = "CYCLES"; scene.cycles.samples = args.samples; scene.cycles.use_denoising = True
scene.view_settings.view_transform = "AgX"; scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = .35
if args.theme == "purple":              # AgX drags saturated violet towards blue
    scene.view_settings.look = "None"
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.exposure = -.1
r.resolution_x, r.resolution_y = cams["photo"][1]
r.image_settings.file_format = "PNG"

dg = bpy.context.evaluated_depsgraph_get(); tris = 0
for o in model:
    me = o.evaluated_get(dg).to_mesh(); me.calc_loop_triangles(); tris += len(me.loop_triangles); o.evaluated_get(dg).to_mesh_clear()
print(f"PARTS {len(model)}  TRIS {tris}")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "radio_pack.blend"), compress=True)

if not args.no_render:
    r.resolution_percentage = args.scale
    os.makedirs(os.path.join(OUT, "renders"), exist_ok=True)
    for n in args.views.split(","):
        cam, res = cams[n]
        if RT: scene.frame_set(63 if n == "mech" else 90 if n == "panel" else motion.DEPLOYED if n in OPEN else 1)
        COL["Back_Harness"].hide_render = n == "susp"      # cutaway: pads and straps off, to show the suspension
        scene.camera = cam; r.resolution_x, r.resolution_y = res
        r.filepath = os.path.join(OUT, "renders", n + ".png")
        bpy.ops.render.render(write_still=True)
