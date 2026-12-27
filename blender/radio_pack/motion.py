"""Joints and animation. Every joint is an empty named JNT_*; parts are parented to it, so it can also be posed by hand.

Four clips share one 8 s loop (frames 1-241, 30 fps) and never drive the same joint:
  Deploy    wings, antenna, display, vial drawer, lens, fins, handset
  Idle      tank rings, boiling liquids, breathing cover with its ribs and valves, canister carousel and pumps, spine ripple, drill tip, lens iris, membrane cells   (seamless loop)
  Walk      sprung load carriage, 5 to 6 km/h and back, 15 steps in 8 s; the cord clamps follow the pace (muted in the .blend: unmute the Walk tracks to see it)
  Controls  keys, rockers, toggles, square buttons, lamps, display pages, carry handle, quick-release hub (what each does: switches.py)
Frame 1 is the compact pose used for wearing; frame DEPLOYED is fully open.
"""
import math, re, sys
import mechanisms, membrane, physics, switches, sync
import bpy
from mathutils import Euler, Matrix, Vector as V

FPS, END, DEPLOYED = 30, 241, 120
R = math.radians
SWAY = max(abs(w[2]) for w in physics.WALK) / physics.BU       # largest payload travel relative to the frame
JOINTS = {}


FIXED = ("Frame", "Back_Harness", "Mech_Spine")            # worn by the user; everything else is sprung payload


def payload(o):
    c = o.users_collection[0].name
    return o.name.startswith(("Slider", "Power_Cell", "Frame_Bracket")) or c not in FIXED + ("Suspension",)


def joint(name, pattern, pivot, clip, keys, rot=None, parent=None, size=.25, linear=False):
    """keys: [(frame, (x, y, z) slide, (rx, ry, rz) degrees)] in the joint's own axes (`rot` = 3x3 orientation)."""
    objs = [o for o in bpy.data.objects if o.type == "MESH" and re.fullmatch(pattern, o.name)]
    if not objs: return None
    if not parent and "Suspension" in JOINTS and payload(objs[0]): parent = "Suspension"
    bpy.context.view_layer.update()
    B = Matrix.Translation(pivot) @ (rot.to_4x4() if rot else Matrix.Identity(4))
    # an outer, fixed mount keeps the animated channels clean (all zero = as modelled)
    mount = bpy.data.objects.new("MNT_" + name, None); e = bpy.data.objects.new("JNT_" + name, None)
    for o in (mount, e): COL.objects.link(o); o.empty_display_size = size
    mount.empty_display_type = "PLAIN_AXES"; mount.hide_viewport = False; e.empty_display_type = "ARROWS"
    if parent:
        mount.parent = JOINTS[parent]; mount.matrix_parent_inverse = JOINTS[parent].matrix_world.inverted()
    mount.matrix_basis = B; e.parent = mount; e.rotation_mode = "XYZ"
    bpy.context.view_layer.update()
    for o in objs:
        o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR" if linear else "BEZIER"
    JOINTS[name] = e
    POSES.append((e, clip, keys))
    return e


def linear(act, slot):
    for fc in act.layers[0].strips[0].channelbag(slot).fcurves:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"


def bake_keys():
    for e, clip, keys in POSES:
        lin = len(keys) == 2 or all(k[2][i] % 360 == 0 for k in keys for i in range(3)) and any(abs(k[2][i]) >= 360 for k in keys for i in range(3))
        use_l = any(any(k[1]) for k in keys); use_r = any(any(k[2]) for k in keys)
        for f, l, r, *sc in keys:
            if sc: e.scale = sc[0] if isinstance(sc[0], tuple) else (1, 1, sc[0]); e.keyframe_insert("scale", frame=f)
            e.location = l; e.rotation_euler = [R(a) for a in r]
            if use_l: e.keyframe_insert("location", frame=f)
            if use_r: e.keyframe_insert("rotation_euler", frame=f)
        ad = e.animation_data; act = ad.action; act.name = f"{clip}_{e.name[4:]}"; slot = ad.action_slot
        if lin or len(keys) > 60: linear(act, slot)          # constant speed, or already sampled from physics.py
        ad.action = None
        tr = ad.nla_tracks.new(); tr.name = clip; st = tr.strips.new(clip, 1, act)
        if st.action_slot is None: st.action_slot = slot
        if clip == "Walk": tr.mute = True; e.location = e.rotation_euler = (0, 0, 0); e.scale = (1, 1, 1)
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"


O = (0, 0, 0)


def out_back(a, b, c, d, loc=O, rot=O):
    """closed until a, open b..c, closed again at d"""
    return [(1, O, O), (a, O, O), (b, loc, rot), (c, loc, rot), (d, O, O), (END, O, O)]


def sprung(a, b, c, loc=O, rot=O, zeta=.4, bounce=.3):
    """Released at a (stroke b - a frames), called back at c: spring, damper and end stops, sampled from physics.latch."""
    X = physics.latch(a, c, b - a, END, zeta, bounce)[0]; X[-1] = X[0]
    return [(f + 1, tuple(q * x for q in loc), tuple(q * x for q in rot)) for f, x in enumerate(X)]


def shut(keys, rot):
    """closed pose differs from the modelled one: the part folds flat for wearing"""
    return [(f, l, rot if r == O and l == O else r) for f, l, r in keys]


def build(PANEL, parts, scene, hard):
    """`parts` = module constants (blade roots etc.), `hard` = build.py helpers for the extra hinge hardware."""
    global COL, POSES
    POSES = []
    COL = bpy.data.collections.new("Joints"); scene.collection.children.link(COL)
    P3 = PANEL.to_3x3(); pp = lambda x, y, z=0.: PANEL @ V((x, y, z))
    CY, CZ = hard["CY"], hard["CZ"]

    # ---------------------------------------------------------------- Walk (relative travel from ergonomics.py)
    wave = [(f, physics.WALK[(f - 1) % 240][2] / physics.BU) for f in range(1, END + 1, 2)]
    joint("Suspension", r"Slider_.*", (-.1, 1.2, 5.6), "Walk", [(f, (0, 0, h), O) for f, h in wave])
    for L, s in (("L", -1), ("R", 1)): mechanisms.animate_adjuster(sys.modules[__name__], L, s, -.1 + s * 2.2)
    joint("Suspension_Lock", r"Suspension_Lock_Lever", (2.3, 1.5, 4.7), "Walk", [(1, O, (0, 90, 0)), (END, O, (0, 90, 0))])
    # ---------------------------------------------------------------- Deploy
    for i, (L, s, piv, yaw) in enumerate(parts):
        n = i // 2; op = (0, s * (24 - 9 * n), s * yaw)
        if n == 0:                              # top pair waits for the handset to clear, drops, then swings out
            up, dn = (0, -s * 55, -s * 70), (0, -s * 8, -s * 70)
            ks = [(1, O, up), (68, O, up), (82, O, dn), (100, O, op), (136, O, op), (152, O, dn), (165, O, up), (END, O, up)]
        else: ks = shut(out_back(26 - n * 8, 62 - n * 8, 168 + n * 6, 200 + n * 6, rot=op), (0, -s * 20, -s * 62))
        # swing off the frame, then fan out: axes are world-vertical yaw and the blade's own hinge
        joint(f"Blade_{L}", rf"Blade_(Joint_)?{L}", piv, "Deploy",
              ks, Matrix.Rotation(-s * R(yaw), 3, "Z"))
    # antenna: three nested tubes run out one after another; every stop sets the whip swinging (first mode as a hinge at the base, 1.2 Hz, 6 % damping)
    stop = (40, 60, 80); ext = [physics.latch(20 + 20 * k, 150 + 14 * (2 - k), 24, END, .8, .1)[0] for k in range(3)]; q = v = 0.; whip = []
    for f in range(END):
        whip.append(q * ((ext[0][f] + ext[1][f] + ext[2][f]) / 3) ** 2)
        for i in range(20): v += (-(7.54 ** 2) * q - .9 * v + (260 if any(0 <= f + 1 - s_ < 2 for s_ in stop) else 0)) / 600; q += v / 600
    ext = [[sum(e[f] * d for e, d in zip(ext[:k + 1], (1.9, 1.9, 1.7))) - sum((1.9, 1.9, 1.7)[:k + 1]) for f in range(END)] for k in range(3)]; whip[-1] = whip[0]
    print("antenna whip, degrees:", round(max(map(abs, whip)), 1))
    for k, nme in enumerate(("Lower", "Middle", "Upper")):
        ext[k][-1] = ext[k][0]
        joint(f"Antenna_{nme}", rf"Antenna_{nme}" + (r"|Antenna_Tip" if k == 2 else ""), (hard["AX"], hard["AY"], 9.8), "Deploy", [(f + 1, (0, 0, ext[k][f]), (whip[f] * .4, whip[f], 0)) for f in range(END)])
    joint("Display_Tilt", r"Display_(Housing|Bezel|Screen|Hood|Hinge|Strut_\d)", pp(.34, 3.2, .0), "Deploy", sprung(30, 54, 166, rot=(-13, 0, 0)), P3)
    for i in range(5):
        joint(f"Fin_{i+1}", rf"Heatsink_Fin_{i+1}", pp(-2.4 + i * .275, 1.6), "Deploy", sprung(24 + i * 6, 40 + i * 6, 150 + i * 6, loc=(0, 0, .17)), P3)
    joint("Vial_Drawer", r"Vial_Strap_\d|Vial_Slide_\d|Vial_LED_.*|VialLiquid_Fluid", (2.88, -.72, 2.6), "Deploy", sprung(*mechanisms.DRAW, loc=(.03, -.8, .035), zeta=.6, bounce=.15))
    joint("Vial_Spin", r"Vial_VOID.*", (2.88, -.72, 4.0), "Deploy", [(1, O, O), (82, O, O), (124, O, (0, 0, 360)), (END, O, (0, 0, 360))], parent="Vial_Drawer")
    joint("Lens_Zoom", r"Lens_(Barrel|Inner)", (-3.1, CY, CZ), "Deploy", sprung(36, 60, 160, loc=(-.26, 0, 0), zeta=1.))
    joint("Handset", r"Handset_(Body|Earpiece|Mouthpiece)", (2.8, -.98, 5.92), "Deploy", [(1, O, O), (50, O, O), (57, (.1, 0, 0), O), (68, (.14, -.3, .12), O), (90, (.14, -.3, .12), (0, 10, 0)), (150, (.14, -.3, .12), (0, 10, 0)), (170, (.14, -.3, .12), O), (181, (.1, 0, 0), O), (188, O, O), (END, O, O)])

    # ---------------------------------------------------------------- Idle (start == end)
    spin = lambda ax, n: [(1, O, O), (END, O, tuple(360 * n if i == ax else 0 for i in range(3)))]
    joint("Tank_Ring_Left", r"Tank_(Cap|Rib)_Left.*", (-2.08, CY, CZ), "Idle", spin(0, 1))
    joint("Tank_Ring_Right", r"Tank_(Cap|Rib)_Right.*", (1.44, CY, CZ), "Idle", spin(0, -1))
    joint("Lens_Iris", r"Lens_Glass", (-3.16, CY, CZ), "Idle", spin(0, 1), parent="Lens_Zoom")
    joint("Canister_Carousel", r"Canister_Hub", (3.0, CY, CZ), "Idle", spin(0, 1))
    for i, (p, ax) in enumerate(hard["CANS"]):
        ph = i * 12; up = (0, 0, .13)
        joint(f"Canister_{i+1}", rf"Canister_(Glow_|Glass_|Rim_)?{i+1}", p, "Idle",
              [(1, O, O), (61 + ph, O, O)] + [q for c in (1, 2) for q in ((21 + ph + c * 60, up, O), (41 + ph + c * 60, O, O))] + [(END, O, O)],
              ax.to_track_quat("Z", "Y").to_matrix(), parent="Canister_Carousel")
        joint(f"Canister_Level_{i+1}", rf"Canister_Liquid_{i+1}", p, "Idle", mechanisms.level_keys(ax), ax.to_track_quat("Z", "Y").to_matrix(), parent=f"Canister_{i+1}", size=.1)
    mechanisms.animate(sys.modules[__name__])
    for i in range(9):
        ks = [(f, O, (0, 0, 4 * (math.sin(2 * math.pi * (f - 1) / 80 - i * .7)))) for f in range(1, END + 1, 10)]
        joint(f"Vertebra_{i+1}", rf"Vertebra_(Wing_|Bolt_)?{i+1}[LRAB]?", (-.1, 1.36, 8.05 - i * .72), "Idle", ks)
    joint("Spine_Drill", r"Spine_Tip", (-.1, 1.36, 1.2), "Idle", spin(2, 2))

    F3 = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))                   # z axis pointing out of the front cover
    lift = lambda f, tag: mechanisms.lungs(f, tag) + .2 * switches.air(f); fr = range(1, END + 1, 2)
    for tag in ("Upper_L", "Upper_R", "Lower_L", "Lower_R"):       # skeleton under the membrane: arms hinge at the seam and lift like ribs; the node is the valve, open while air flows
        c = next(n for a, _, n in membrane.ARMS if a.startswith(tag)); lag = .12 if tag.startswith("Lower") else 0; top = max(abs(physics.flow(t / 100)) for t in range(260))
        joint(f"Valve_{tag}", rf"Bone_Node_{tag}", (c.x, membrane.PLATE, c.y), "Idle", [(f, (0, 0, .2 * lift(f, tag) + .06 * switches.air(f) * abs(physics.flow((f - 1) / 30 - lag)) / top), O) for f in fr], F3, size=.1)
        for a, tip, n in membrane.ARMS:
            if not a.startswith(tag): continue
            x = V((n.x - tip.x, 0, n.y - tip.y)); L = x.length; x /= L; z = V((0, -1, 0)); y = z.cross(x)
            joint(f"Rib_{a}", rf"Bone_{a}", (tip.x, membrane.PLATE - .06, tip.y), "Idle", [(f, (0, 0, .13 * (.2 * lift(f, tag) / L)), (0, -math.degrees(math.asin(.2 * lift(f, tag) / L)), 0)) for f in fr], Matrix((x, y, z)).transposed(), size=.1)

    # ---------------------------------------------------------------- Controls
    joint("Quick_Release", r"Hub_.*", (-.03, -1.47, 3.8), "Controls", [(1, O, O), (60, O, O), (72, (0, 0, .06), (0, 0, 60)), (150, (0, 0, .06), (0, 0, 60)), (164, O, O), (END, O, O)], F3)
    def press(name, pat, x, y, frames, d=.055):
        ks = [(1, O, O)]
        for f in frames: ks += [(f, O, O), (f + 4, (0, 0, -d), O), (f + 10, O, O)]
        joint(name, pat, pp(x, y, .1), "Controls", ks + [(END, O, O)], P3, size=.12)
    for i in range(4): press(f"Key_{i+1}", rf"Key_{i+1}", .30 + (i - 1.5) * .31, 1.18, [f for f, k in switches.KEYS if k == i])
    for i, (n, y) in enumerate((("Blue", 2.62), ("Red", 2.31))): press(f"Button_{n}", rf"Square_Button_{n}|Label_Button_{n}", 2.27, y, (switches.BUTTONS[i][1],), .035)
    for i in range(4):
        a = -13; _, f, g, *_ = switches.ROCKERS[i]
        joint(f"Rocker_{i+1}", rf"Rocker_{i+1}", pp(1.97 + (i - 1.5) * .215, 1.72, .08), "Controls",
              [(1, O, O), (f, O, O), (f + 6, O, (a, 0, 0)), (g, O, (a, 0, 0)), (g + 6, O, O), (END, O, O)], P3, size=.12)
    for i, (x, y) in enumerate(((1.88, .85), (2.25, .85), (1.88, .36), (2.25, .36))):
        a = -34; _, f, g, *_ = switches.TOGGLES[i]
        if i == 0:                              # rest = locked; in the Walk clip it is up, together with the lock lever
            joint("Toggle_1", r"Toggle_Lever_1", pp(x, y, .12), "Walk", [(1, O, (a, 0, 0)), (END, O, (a, 0, 0))], P3, size=.12); continue
        joint(f"Toggle_{i+1}", rf"Toggle_Lever_{i+1}", pp(x, y, .12), "Controls",
              [(1, O, O), (f, O, O), (f + 4, O, (a, 0, 0)), (g, O, (a, 0, 0)), (g + 4, O, O), (END, O, O)], P3, size=.12)
    def steps(fn, a, b):                        # two-state part: switches within one frame
        ks = [(1, *(a if fn(1) else b))]
        for f in range(2, END + 1):
            if fn(f) != fn(f - 1): ks += [(f - 1, *(a if fn(f - 1) else b)), (f, *(a if fn(f) else b))]
        ks.append((END, *(a if fn(END) else b))); return [k for i, k in enumerate(ks) if i == 0 or k[0] != ks[i - 1][0]]
    for i in range(5): joint(f"Lamp_{i+1}", rf"LED_On_{i+1}", pp(-.86 + i * .34, .19), "Controls", steps(lambda f: switches.lamp(i, f), (O, O, (1, 1, 1)), (O, O, (.01,) * 3)), P3, size=.06)
    for i, n in enumerate(switches.SCREENS):    # pages not in use wait behind the display housing
        if i: joint(f"Page_{n}", rf"Display_Page_{n}", pp(.34, 2.32, .2), "Controls", steps(lambda f: switches.page(f) == i, (O, O), ((0, 0, -.18), O)), P3, parent="Display_Tilt", size=.1)
    joint("Handle_Fold", r"Handle_(Tube|Grip|Pivot_\d)", (0, hard["FY"], 9.36), "Controls", sprung(90, 106, 150, rot=(50, 0, 0), zeta=.25, bounce=.4))

    sync.animate(sys.modules[__name__], steps)

    J = JOINTS["Suspension"]                    # the rest of the payload
    for o in [o for c in bpy.data.collections if c.name not in ("Studio", "Joints") for o in c.objects]:
        if o.parent is None and payload(o): o.parent = J; o.matrix_parent_inverse = J.matrix_world.inverted()
    bake_keys()
    scene.render.fps = FPS; scene.frame_start, scene.frame_end = 1, END - 1; scene.frame_set(1)
    return len(JOINTS)
