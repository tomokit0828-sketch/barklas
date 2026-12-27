"""Working mechanisms: stirred liquid vial, self-levelling capsules, U-tube manometer, spring bob.  Motion: physics.py"""
import math, random
import bpy
from mathutils import Matrix, Vector as V
import motion
import physics as P
pi = math.pi
AXIS, Z0, FLOOR = (2.88, -.72), 2.6, .475   # vial axis, vial foot, inside bottom of the glass
RI, RO, DEPTH = .262, .292, P.H_VIAL / P.BU
FACE = Matrix(((0, 0, 1, 3.36), (1, 0, 0, .3), (0, 1, 0, 0), (0, 0, 0, 1)))       # outer side of the vial rack: x = back, y = up, z = out


def setup(ns): globals().update({k: ns[k] for k in ("add", "box", "prism", "tube", "lathe", "XF", "CUR", "COL", "MAT", "bmesh")})


def surface(r):
    """Resting surface height above the inside bottom, in Blender units (vortex + meniscus, volume kept)."""
    lost = 2 * P.RISE * P.CAP / P.R_VIAL     # volume lifted into the meniscus comes out of the bulk
    return DEPTH + (P.vortex(r * P.BU) + P.meniscus(r * P.BU) - lost) / P.BU


def vial(tag="Vial_VOID"):
    x, y = AXIS; o = (x, y, Z0); up = (0, 0, 1)
    lathe(f"{tag}_Glass", [(.44, RI), (.44, RO), (2.15, RO), (2.15, RI)], o, up, "Glass", 96, .006, True)
    for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4):
        c, s = .335 * math.cos(a), .335 * math.sin(a)
        tube(f"{tag}_Post_{round(math.degrees(a))}", [(x + c, y + s, Z0 + .42), (x + c, y + s, Z0 + 2.17)], .026, "Steel", 14)
    lathe(f"{tag}_Seal", [(2.08, 0), (2.08, RI - .004), (2.16, RI - .004), (2.16, 0)], o, up, "Rubber", 48, .008)
    # printed scale: true volumes for this bore, plus the name
    ml = 1e-5 / (pi * P.R_VIAL ** 2) / P.BU; on = lambda a, z, r=RO + .002: (x + r * math.sin(a), y - r * math.cos(a), Z0 + FLOOR + z)
    vs, fs = [], []
    for k in range(1, 13):
        w = .42 if k % 5 == 0 else .22; n = 8; b = len(vs)
        for i in range(n + 1):
            a = .62 + w * i / n; vs += [on(a, k * ml - .004), on(a, k * ml + .004)]
        fs += [(b + 2 * i, b + 2 * i + 2, b + 2 * i + 3, b + 2 * i + 1) for i in range(n)]
    add(f"{tag}_Scale", vs, fs, "Ink", sharp=180)
    cu = bpy.data.curves.new("t", "FONT"); cu.body = "VOID"; cu.size = .34; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.offset = .008
    ob = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(ob); bm = bmesh.new()
    bm.from_mesh(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()); bpy.data.objects.remove(ob)
    for k in range(-12, 13): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, k * .02 + .0007, 0), plane_no=(0, 1, 0))
    bm.verts.index_update()
    add(f"{tag}_Print", [on(-.12 - v.co.y / RO, .66 + v.co.x) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], "Ink", sharp=180); bm.free()
    # light: disc under the glass and a strip behind it
    lathe("Vial_LED_Base", [(.45, 0), (.45, RI - .02), (.465, RI - .02), (.465, 0)], o, up, "Glow_Soft", 40)
    arc = [(x + .388 * math.cos(t), y + .388 * math.sin(t)) for t in [math.radians(28 + 160 * k / 40) for k in range(41)]]      # curved diffuser behind the glass
    add("Vial_LED_Diffuser", [(u, v, Z0 + z) for z in (.5, 2.1) for u, v in arc], [(k, k + 1, 42 + k, 41 + k) for k in range(40)], "Glow_Vial", sharp=60)
    box("Vial_LED_Strip", (.1, .012, 1.5), (x + .06, y + .376, Z0 + 1.3), "Glow_Soft", .006)
    # liquid; the radius overlaps the glass slightly so light sees one clean liquid-glass boundary
    nr, na = 16, 72; vs, key = [], []; R = RI + .003
    for j in range(nr + 1):
        r = RI * (1 - (1 - j / nr) ** 1.8)
        for k in range(na):
            a = 2 * pi * k / na; q = r if j < nr else R; vs.append((x + q * math.cos(a), y + q * math.sin(a), Z0 + FLOOR + surface(r)))
            key.append(P.j1(P.XI * r / RI) / P.j1(P.XI) * math.sin(a))
    fs = [(j * na + k, j * na + (k + 1) % na, (j + 1) * na + (k + 1) % na, (j + 1) * na + k) for j in range(1, nr) for k in range(na)]
    # ring 0 collapses to the axis: use its first vertex as the pole
    fs += [(0, na + k, na + (k + 1) % na) for k in range(na)]
    low = len(vs); vs += [(x + R * math.cos(2 * pi * k / na), y + R * math.sin(2 * pi * k / na), Z0 + FLOOR) for k in range(na)]
    fs += [(nr * na + k, nr * na + (k + 1) % na, low + (k + 1) % na, low + k) for k in range(na)] + [tuple(range(low, low + na))]
    keep = [0] + list(range(na, len(vs))); new = {v: i for i, v in enumerate(keep)}; key += [0.] * na
    liq = add("VialLiquid_Fluid", [vs[i] for i in keep], [tuple(new[i] for i in f) for f in fs], "Liquid", sharp=60)
    liq.shape_key_add(name="Basis"); sk = liq.shape_key_add(name="Slosh"); sk.slider_min, sk.slider_max = -1, 1
    for i, v in enumerate(keep): sk.data[i].co.z += .1 * key[v]          # value 1 = 0.1 unit at the wall
    tube("VialLiquid_StirBar", [(x - .13, y, Z0 + FLOOR + .05), (x + .13, y, Z0 + FLOOR + .05)], .036, "PTFE", 18, cap_round=True)
    rnd = random.Random(4)
    loops, count = 3, 9; d = P.bubble_for(P.H_VIAL, P.LOOP / loops) / P.BU      # one size, evenly spaced in time, so none catches another up
    for n in range(count):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=d / 2); bm.verts.index_update()
        r0, a0 = rnd.uniform(.12, .22), rnd.choice((0, pi)) + rnd.uniform(.9, 2.2); BUBBLES.append((f"VialLiquid_Bubble_{n+1:02d}", d, loops, r0, a0, n / count))
        add(BUBBLES[-1][0], [v.co + V((x, y, Z0 + FLOOR + .1)) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], "Bubble", sharp=180); bm.free()


BUBBLES = []
TILT = .36                                  # largest nose-up slope covered by the shape keys


CANS = []


def capsule(i, p, ax, L, r, mat):
    """Glass sample capsule, 55 % full. Local z = axis; the liquid is modelled with 'down' = -y."""
    CANS.append((p, ax))
    lathe(f"Canister_{i}", [(0, 0), (0, r * .8), (.1, r * .8), (.12, r * 1.12), (.24, r * 1.12), (.26, r), (.29, r), (.29, 0)], p, ax, mat, 40, .01)
    lathe(f"Canister_Rim_{i}", [(L - .13, r * .8), (L - .13, r * 1.08), (L - .02, r * 1.08), (L, r * .97), (L, r * .8)], p, ax, mat, 40, .01, True)
    lathe(f"Canister_Glass_{i}", [(.28, r * .82), (.28, r * .95), (L - .03, r * .95), (L - .03, 0), (L - .06, 0), (L - .06, r * .82)], p, ax, "Glass", 48)
    lathe(f"Canister_Glow_{i}", [(.292, r * .8), (.3, 0)], p, ax, "Glow_Soft", 28)
    q = ax.to_track_quat("Z", "Y").to_matrix(); R = r * .825; h = .08 * R; a0 = math.asin(h / R)
    zs = [.305 + (L - .367) * k / 6 for k in range(7)]; mid = (zs[0] + zs[-1]) / 2; n = 37

    def body(slope):
        """Cut by a plane that also slopes along the axis, for when the capsule itself is nose-up or nose-down."""
        vs = []
        for z in zs:
            a0 = math.asin(max(-.98, min(.98, (h + slope * (z - mid)) / R)))
            vs += [p + q @ V((R * math.cos(a), R * math.sin(a), z)) for a in [pi - a0 + (pi + 2 * a0) * k / (n - 1) for k in range(n)]]
        return vs

    e = 6 * n; ob = add(f"Canister_Liquid_{i}", body(0), [tuple(range(n)), tuple(range(e, e + n))] + [(j * n + k, j * n + (k + 1) % n, j * n + n + (k + 1) % n, j * n + n + k) for j in range(6) for k in range(n)], "Liquid_Dark", sharp=40)
    ob.shape_key_add(name="Basis")
    for nme, s in (("Pitch_Up", TILT), ("Pitch_Down", -TILT)):
        sk = ob.shape_key_add(name=nme)
        for v, w in zip(sk.data, body(s)): v.co = w - ob.location


def pitch(ax):
    """Slope of the level surface along each capsule's axis, per frame."""
    q = ax.to_track_quat("Z", "Y").to_matrix(); out = []
    for f in range(241):
        d = (Matrix.Rotation(2 * pi * f / 240, 3, "X") @ q).transposed() @ V((0, 0, -1)); out.append(d.z / math.hypot(d.x, d.y) / TILT)
    return {"Pitch_Up": [max(0, v) for v in out], "Pitch_Down": [max(0, -v) for v in out]}


def level_keys(ax, turns=1):
    """Angle that keeps a capsule's liquid horizontal while the carousel turns about x."""
    q = ax.to_track_quat("Z", "Y").to_matrix(); out = []; last = None
    for f in range(1, 242, 2):
        d = (Matrix.Rotation(2 * pi * turns * (f - 1) / 240, 3, "X") @ q).transposed() @ V((0, 0, -1)); a = math.degrees(math.atan2(d.y, d.x)) + 90
        if last is not None:
            while a - last > 180: a -= 360
            while a - last < -180: a += 360
        last = a; out.append((f, (0, 0, 0), (0, 0, a)))
    return out


def pipe(name, path, ro, ri, mat):
    """Open-ended tube with a real bore."""
    n, m = len(path), 24; vs = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized(); u = V((0, 0, 1)); w = t.cross(u).normalized()
        vs += [p + r * (math.cos(2 * pi * k / m) * u + math.sin(2 * pi * k / m) * w) for r in (ro, ri) for k in range(m)]
    a = lambda i, l, k: (i * 2 + l) * m + k % m; fs = [(a(i, l, k), a(i, l, k + 1), a(i + 1, l, k + 1), a(i + 1, l, k)) for i in range(n - 1) for l in (0, 1) for k in range(m)]
    fs += [(a(i, 0, k), a(i, 0, k + 1), a(i, 1, k + 1), a(i, 1, k)) for i in (0, n - 1) for k in range(m)]
    return add(name, vs, fs, mat, sharp=50)


def u_path(top):
    r, v0 = .2, 3.36; arc = [V((-r * math.cos(pi * k / 24), v0 - r * math.sin(pi * k / 24), .085)) for k in range(25)]
    return [V((-r, top - (top - v0) * k / 6, .085)) for k in range(6)] + arc + [V((r, v0 + (top - v0) * k / 6, .085)) for k in range(1, 7)]


LEVEL, SPRING_TOP = 3.78, 5.12


def instruments():
    """U-tube manometer and spring bob on the side of the rack."""
    base = XF[0]; XF[0] = FACE; out = (0, 0, 1)
    prism("Drive_Plate", [(-.44, 3.05), (.44, 3.05), (.44, 5.27), (-.44, 5.27)], -.01, .015, "Carbon", .008)
    for k, (u, v) in enumerate(((-.39, 3.1), (.39, 3.1), (-.39, 5.22), (.39, 5.22))): lathe(f"Drive_Screw_{k+1}", [(.015, 0), (.015, .032), (.03, .028), (.03, 0)], (u, v, 0), out, "Steel", 6, .004)
    ri = P.R_TUBE / P.BU; pipe("Manometer_Glass", u_path(4.16), .064, ri, "Glass")
    box("Manometer_Light", (.5, .7, .008), (0, 3.68, .021), "Glow_Dim", .003)
    for j, v in enumerate((3.46, 4.08)): box(f"Manometer_Clamp_{j+1}", (.62, .07, .1), (0, v, .06), "Black", .012)
    for s in (-1, 1): lathe(f"Manometer_Cap_{'LR'[s > 0]}", [(-.03, 0), (-.03, .078), (.05, .078), (.06, .06), (.06, 0)], (.2 * s, 4.17, .085), (0, 1, 0), "Metal_Bright", 24, .006)
    vs, fs = [], []                         # millimetre scale between the legs
    for k in range(-10, 11):
        v = LEVEL + k * .002 / P.BU; w = .07 if k % 5 == 0 else .035; b = len(vs); vs += [(-w, v - .003, .029), (w, v - .003, .029), (w, v + .003, .029), (-w, v + .003, .029)]; fs.append((b, b + 1, b + 2, b + 3))
    add("Manometer_Scale", vs, fs, "Ink")
    path = u_path(LEVEL); n, m, r = len(path), 24, ri + .002; vs = []
    for i, p in enumerate(path):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized(); u = V((0, 0, 1)); w = t.cross(u).normalized()
        vs += [p + r * (math.cos(2 * pi * k / m) * u + math.sin(2 * pi * k / m) * w) for k in range(m)]
    e = len(vs); vs += [path[0] - V((0, .016, 0)), path[-1] - V((0, .016, 0))]                   # concave surface
    fs = [(i * m + k, i * m + (k + 1) % m, i * m + m + (k + 1) % m, i * m + m + k) for i in range(n - 1) for k in range(m)] + [(e, k, (k + 1) % m) for k in range(m)] + [(e + 1, (n - 1) * m + k, (n - 1) * m + (k + 1) % m) for k in range(m)]
    lq = add("Manometer_Liquid", vs, fs, "Water", sharp=60); lq.shape_key_add(name="Basis"); sk = lq.shape_key_add(name="Level"); sk.slider_min, sk.slider_max = -3, 3
    for q in list(range(m)) + [e]: sk.data[q].co.z += .1
    for q in list(range((n - 1) * m, n * m)) + [e + 1]: sk.data[q].co.z -= .1
    # spring bob in a glass cylinder
    c = V((0, 0, .15)); y = (0, 1, 0); top, low = SPRING_TOP - .05, SPRING_TOP - .05 - .18 - P.SAG / P.BU         # unloaded coil + static stretch
    lathe("Bob_Glass", [(4.28, .118), (4.28, .13), (5.14, .13), (5.14, .118)], c, y, "Glass", 48, .003, True)
    for nme, v in (("Low", 4.27), ("Top", 5.13)): lathe(f"Bob_Cap_{nme}", [(-.045, 0), (-.045, .145), (.045, .145), (.045, 0)], c + V((0, v, 0)), y, "Metal_Bright", 36, .01)
    lathe("Bob_Drive_Coil", [(4.315, 0), (4.315, .085), (4.345, .085), (4.345, 0)], c, y, "Glow_Soft", 30)
    turns, k, wire = 11, 11 * 20, .009
    def helix(d):
        vs = []
        for i in range(k + 1):
            s = i / k; a = 2 * pi * turns * s; v = top + (low + d - top) * s
            vs += [(c.x + (.062 + wire * math.cos(b)) * math.cos(a), v + wire * math.sin(b), c.z + (.062 + wire * math.cos(b)) * math.sin(a)) for b in (0, pi / 3, 2 * pi / 3, pi, 4 * pi / 3, 5 * pi / 3)]
        return vs
    sp = add("Bob_Spring", helix(0), [(6 * i + q, 6 * i + (q + 1) % 6, 6 * i + 6 + (q + 1) % 6, 6 * i + 6 + q) for i in range(k) for q in range(6)], "Steel", sharp=180)
    sp.shape_key_add(name="Basis"); sk = sp.shape_key_add(name="Stretch"); sk.slider_min = -1
    for q, v in zip(sk.data, helix(P.A_BOB / P.BU)): q.co = FACE @ V(v) - sp.location
    lathe("Bob_Weight", [(-.13, 0), (-.13, .05), (-.11, .082), (-.02, .082), (0, .05), (0, 0)], c + V((0, low, 0)), y, "Chrome", 40, .006)
    XF[0] = base


# ---------------------------------------------------------------------------------- animation
def adjuster(L, s, x):
    """Speed-adaptive suspension, one side: cord from the load over a smooth pulley to a tail anchor; a screw-driven clamp sets the active length."""
    y, a, b, up, back = 1.2, x - s * P.PULLEY_R, x + s * P.PULLEY_R, (0, 0, 1), (0, 1, 0); r = b + s * .12; top = P.PULLEY_Z
    tube(f"Elastic_Cord_{L}", [(a, y, P.LOAD_Z), (a, y, top)], .036, "Hose_Violet", 12)
    tube(f"Cord_Return_{L}", [(x - s * P.PULLEY_R * math.cos(pi * k / 20), y, top + P.PULLEY_R * math.sin(pi * k / 20)) for k in range(21)] + [(b, y, P.TAIL_Z)], .036, "Hose_Violet", 12)
    box(f"Slider_Cord_End_{L}", (.15, .24, .14), (a, 1.14, P.LOAD_Z), "Metal_Bright", .02)
    lathe(f"Cord_Anchor_{L}", [(-.06, 0), (-.06, .06), (.06, .06), (.06, 0)], (b, y, P.TAIL_Z), up, "Metal_Bright", 20, .01)
    # grooved pulley: a plain disc with three round holes
    q = P.PULLEY_R - .036; lathe(f"Pulley_{L}", [(-.062, .05), (-.062, q + .06), (-.03, q + .05), (0, q), (.03, q + .05), (.062, q + .06), (.062, .05)], (x, y, top), back, "Paint_Body", 64, .004, True)
    for k in range(3): lathe(f"Pulley_{L}_Hole_{k+1}", [(-.0635, 0), (-.0635, .042), (.0635, .042), (.0635, 0)], (x + .125 * math.cos(2.1 * k), y, top + .125 * math.sin(2.1 * k)), back, "Black", 20)
    lathe(f"Pulley_Axle_{L}", [(-.09, 0), (-.09, .045), (.2, .045), (.2, 0)], (x, y, top), back, "Chrome", 20, .005)
    box(f"Pulley_Bracket_{L}", (.16, .06, .5), (x, 1.33, 8.87), "Metal_Dark", .015)
    # lead screw in place of a gearbox: the motor turns it directly
    z0, z1 = 2.98, 8.42; tube(f"Adjust_Screw_{L}", [(r, y, z0 - .1), (r, y, z1)], .024, "Steel", 12)
    turns = 41; tube(f"Adjust_Thread_{L}", [(r + .026 * math.cos(2 * pi * k / 10), y + .026 * math.sin(2 * pi * k / 10), z0 + (z1 - .06 - z0) * k / (turns * 10)) for k in range(turns * 10 + 1)], .008, "Chrome", 5)
    lathe(f"Adjust_Motor_{L}", [(2.62, 0), (2.62, .052), (2.96, .052), (2.96, 0)], (r, y, 0), up, "Metal_Dark", 28, .012)
    lathe(f"Adjust_Motor_Ring_{L}", [(2.86, .045), (2.86, .055), (2.89, .055), (2.89, .045)], (r, y, 0), up, "Glow", 28, 0, True)
    box(f"Adjust_Motor_Bracket_{L}", (.12, .13, .06), (r, 1.32, 2.66), "Metal_Dark", .01)
    box(f"Adjust_Top_{L}", (abs(r - x) - .1, .08, .07), ((r + x + s * .14) / 2, 1.29, 8.44), "Metal_Dark", .012)      # passes behind the cord
    box(f"Adjust_Top_Lug_{L}", (.075, .15, .07), (r, 1.25, 8.44), "Metal_Dark", .01)
    # clamp, modelled at the setting for the reference speed: two jaws on the return leg
    z = P.clamp_z(P.SPEED); m = (b + r) / 2
    box(f"Speed_Clamp_{L}", (.3, .1, .2), (m + s * .01, 1.215, z), "Paint_Body", .02, 3)
    box(f"Speed_Clamp_Mark_{L}", (.2, .012, .035), (m, 1.27, z), "Glow", .003)
    for k, e in (("Upper", 1), ("Lower", -1)): box(f"Speed_Jaw_{k}_{L}", (.12, .12, .05), (b, y, z + e * .13), "Metal_Bright", .012)


def animate_adjuster(M, L, s, x):
    O = M.O; w = [*P.WALK, P.WALK[0]]; y, b = 1.2, x + s * P.PULLEY_R; r = b + s * .12; z0 = P.clamp_z(P.SPEED); full = P.PULLEY_Z - P.LOAD_Z
    fr = [f for f in range(0, M.END, 2)]; act = P.FREE - z0
    M.joint(f"Cord_{L}", f"Elastic_Cord_{L}", (x - s * P.PULLEY_R, y, P.PULLEY_Z), "Walk", [(f + 1, O, O, (full - w[f][2] / P.BU) / full) for f in fr])
    # the cord stretches evenly, so at the pulley it moves by the share that lies beyond it
    M.joint(f"Pulley_{L}", rf"Pulley_{L}(_Hole_\d)?", (x, y, P.PULLEY_Z), "Walk", [(f + 1, O, (0, -s * math.degrees(w[f][2] / P.BU * (P.FREE - w[f][3] - full) / (P.FREE - w[f][3]) / P.PULLEY_R), 0)) for f in fr])
    M.joint(f"Speed_Clamp_{L}", rf"Speed_(Clamp|Clamp_Mark|Jaw_\w+)_{L}", (b, y, z0), "Walk", [(f + 1, (0, 0, w[f][3] - z0), O) for f in fr])
    pitch = .1333                            # 1 cm of travel per turn
    M.joint(f"Adjust_Screw_{L}", rf"Adjust_(Screw|Thread)_{L}", (r, y, 5), "Walk", [(f + 1, O, (0, 0, -360 * (w[f][3] - w[0][3]) / pitch)) for f in range(M.END)])


def shape_track(ob, clip, values, mute=False):
    """values: {key name: [value per frame]}"""
    K = ob.data.shape_keys
    for nme, vals in values.items():
        for f, v in enumerate(vals): K.key_blocks[nme].value = v; K.key_blocks[nme].keyframe_insert("value", frame=f + 1)
    ad = K.animation_data; act = ad.action; act.name = f"{clip}_{ob.name}"; slot = ad.action_slot; motion.linear(act, slot); ad.action = None
    tr = ad.nla_tracks.new(); tr.name = clip; st = tr.strips.new(clip, 1, act); tr.mute = mute
    if st.action_slot is None: st.action_slot = slot
    for nme in values: K.key_blocks[nme].value = 0


def animate(M):
    """M = motion module: adds the joints whose motion is computed in physics.py"""
    O = M.O; N = M.END; J = bpy.data.objects; x, y = AXIS; turn = lambda n, sg=1: [(1, O, O), (N, O, (0, 0, 360 * n * sg))]
    M.joint("Vortex", r"VialLiquid_StirBar", (x, y, Z0 + FLOOR), "Idle", turn(P.STIR / 2 / pi * P.LOOP), parent="Vial_Drawer")
    for nme, d, loops, r0, a0, ph in BUBBLES:
        T = 240 / loops; k = P.drift(d * P.BU); ks = []; v = P.rise_speed(d * P.BU) / P.BU
        for f in range(1, N + 1, 2):
            u = ((f - 1) / T + ph) % 1; t = u * T / 30; r = r0 * math.exp(-k * t); z = d / 2 + v * t
            top = surface(r) - d / 2; on = .01 if u * T < 2 or z > top else 1.
            ks.append((f, (r * math.cos(a0), r * math.sin(a0), min(z, top)), O, (on,) * 3))
        M.joint(nme[4:], nme, (x, y, Z0 + FLOOR), "Idle", ks, parent="Vortex", size=.05)
        o = J[nme]; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = Matrix.Identity(4)
    # slosh: the drawer's own acceleration, and walking
    pos = lambda f: -.8 * P.BU * (0 if f < DRAW[0] or f > DRAW[3] else 1 if DRAW[1] <= f <= DRAW[2] else (lambda u: u * u * (3 - 2 * u))((f - DRAW[0]) / (DRAW[1] - DRAW[0]) if f < DRAW[1] else (DRAW[3] - f) / (DRAW[3] - DRAW[2])))
    h = .02; acc = lambda t: (pos(1 + 30 * (t + h)) - 2 * pos(1 + 30 * t) + pos(1 + 30 * (t - h))) / h ** 2
    q = [e / P.BU / .1 for e in P.slosh_response(acc, N)]; print("slosh at the wall, mm:", round(max(map(abs, q)) * .1 * P.BU * 1000, 1))
    shape_track(J["VialLiquid_Fluid"], "Deploy", {"Slosh": q})
    ph = [w[1] for w in P.WALK]; n = len(ph); inc = [(ph[(i + 1) % n] - ph[i]) % (2 * pi) for i in range(n)]
    shake = lambda t: P.ACC_WALK * math.sin(ph[int(t * 30) % n] + inc[int(t * 30) % n] * (t * 30 % 1))
    walk_slosh = [e / P.BU / .1 for e in P.slosh_response(shake, n + N)[n:]]      # second pass: settled
    shape_track(J["VialLiquid_Fluid"], "Walk", {"Slosh": walk_slosh}, True)
    for i, (_, ax) in enumerate(CANS): shape_track(J[f"Canister_Liquid_{i+1}"], "Idle", pitch(ax))
    N1 = range(N)
    shape_track(J["Manometer_Liquid"], "Idle", {"Level": [P.manometer(f / 30) / P.BU / .1 for f in N1]})
    shape_track(J["Bob_Spring"], "Idle", {"Stretch": [P.bob(f / 30) / P.A_BOB for f in N1]})
    M.joint("Bob", r"Bob_Weight", FACE @ V((0, 4.5, .15)), "Idle", [(f + 1, (0, P.bob(f / 30) / P.BU, 0), O) for f in N1], FACE.to_3x3(), size=.1)


DRAW = (48, 62, 166, 180)                   # vial drawer snaps out / in between these frames
