"""Joints and animation. Every joint is an empty named JNT_*; parts are parented to it, so it can also be posed by hand.

Three clips share one 8 s loop (frames 1-241, 30 fps) and never drive the same joint:
  Deploy    wings, antenna, display, vial drawer, lens, hammer, fins, handset
  Idle      tank rings, canister carousel and pumps, spine ripple, drill tip, lens iris   (seamless loop)
  Controls  keys, rockers, toggles, square buttons, carry handle
Frame 1 is the compact pose used for wearing; frame DEPLOYED is fully open.
"""
import math, re
import bpy
from mathutils import Euler, Matrix, Vector as V

FPS, END, DEPLOYED = 30, 241, 120
R = math.radians
JOINTS = {}


def joint(name, pattern, pivot, clip, keys, rot=None, parent=None, size=.25, linear=False):
    """keys: [(frame, (x, y, z) slide, (rx, ry, rz) degrees)] in the joint's own axes (`rot` = 3x3 orientation)."""
    objs = [o for o in bpy.data.objects if o.type == "MESH" and re.fullmatch(pattern, o.name)]
    if not objs: return None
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


def bake_keys():
    for e, clip, keys in POSES:
        lin = all(k[2][i] in (0, 360, 720, -360, -720) for k in keys for i in range(3)) and any(abs(k[2][i]) >= 360 for k in keys for i in range(3))
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR" if lin else "BEZIER"
        use_l = any(any(k[1]) for k in keys); use_r = any(any(k[2]) for k in keys)
        for f, l, r in keys:
            e.location = l; e.rotation_euler = [R(a) for a in r]
            if use_l: e.keyframe_insert("location", frame=f)
            if use_r: e.keyframe_insert("rotation_euler", frame=f)
        ad = e.animation_data; act = ad.action; act.name = f"{clip}_{e.name[4:]}"; slot = ad.action_slot
        ad.action = None
        tr = ad.nla_tracks.new(); tr.name = clip; st = tr.strips.new(clip, 1, act)
        if st.action_slot is None: st.action_slot = slot
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "BEZIER"


O = (0, 0, 0)


def out_back(a, b, c, d, loc=O, rot=O):
    """closed until a, open b..c, closed again at d"""
    return [(1, O, O), (a, O, O), (b, loc, rot), (c, loc, rot), (d, O, O), (END, O, O)]


def build(PANEL, parts, scene, hard):
    """`parts` = module constants (blade roots etc.), `hard` = build.py helpers for the extra hinge hardware."""
    global COL, POSES
    POSES = []
    COL = bpy.data.collections.new("Joints"); scene.collection.children.link(COL)
    P3 = PANEL.to_3x3(); pp = lambda x, y, z=0.: PANEL @ V((x, y, z))
    CY, CZ = hard["CY"], hard["CZ"]

    # ---------------------------------------------------------------- Deploy
    for i, (L, s, piv, yaw) in enumerate(parts):
        n = i // 2; a = 10 + n * 8
        # swing off the frame, then fan out: axes are world-vertical yaw and the blade's own hinge
        joint(f"Blade_{L}", rf"Blade_(Joint_)?{L}", piv, "Deploy",
              out_back(a, a + 38, 168 - n * 6, 206 - n * 4, rot=(0, s * (24 - 9 * n), s * yaw)), Matrix.Rotation(-s * R(yaw), 3, "Z"))
    # antenna: retracted at frame 1, three nested tubes
    for k, (nme, d) in enumerate((("Lower", 1.9), ("Middle", 3.8), ("Upper", 5.5))):
        dn = (0, 0, -d)
        joint(f"Antenna_{nme}", rf"Antenna_{nme}" + (r"|Antenna_Tip" if k == 2 else ""), (hard["AX"], hard["AY"], 9.8 + k * 2), "Deploy",
              [(1, dn, O), (20, dn, O), (78, O, O), (160, O, O), (218, dn, O), (END, dn, O)])
    joint("Display_Tilt", r"Display_(Housing|Bezel|Screen|Hood|Hinge|Strut_\d)", pp(.34, 3.2, .0), "Deploy", out_back(30, 62, 172, 204, rot=(-13, 0, 0)), P3)
    for i in range(5):
        joint(f"Fin_{i+1}", rf"Heatsink_Fin_{i+1}", pp(-2.4 + i * .275, 1.6), "Deploy", out_back(24 + i * 6, 44 + i * 6, 150 + i * 6, 172 + i * 6, loc=(0, 0, .17)), P3)
    joint("Vial_Drawer", r"Vial_Strap_\d|Vial_Slide_\d", (2.88, -.72, 2.6), "Deploy", out_back(48, 82, 166, 200, loc=(0, -.8, .035)))
    joint("Vial_Spin", r"Vial_VOID.*", (2.88, -.72, 4.0), "Deploy", [(1, O, O), (82, O, O), (124, O, (0, 0, 360)), (END, O, (0, 0, 360))], parent="Vial_Drawer")
    joint("Lens_Zoom", r"Lens_(Barrel|Inner)", (-3.1, CY, CZ), "Deploy", out_back(36, 70, 160, 192, loc=(-.26, 0, 0)))
    joint("Hammer", r"Hammer_(Handle|Grip|Head|Neck|Face|Heel_\d|Emblem_.*|Bolt_.*)", (3.02, .45, 9.6), "Deploy",
          [(1, O, O), (52, O, O), (84, (0, 0, .95), O), (128, (0, 0, .95), (0, 0, 360)), (160, (0, 0, .95), (0, 0, 360)), (196, O, (0, 0, 360)), (END, O, (0, 0, 360))])
    joint("Handset", r"Handset_(Body|Earpiece|Mouthpiece)", (2.8, -.98, 5.92), "Deploy", [(1, O, O), (50, O, O), (66, (.04, -.3, .12), O), (90, (.14, -.3, .12), (0, 10, 0)), (150, (.14, -.3, .12), (0, 10, 0)), (172, (.04, -.3, .12), O), (188, O, O), (END, O, O)])

    # ---------------------------------------------------------------- Idle (start == end)
    spin = lambda ax, n: [(1, O, O), (END, O, tuple(360 * n if i == ax else 0 for i in range(3)))]
    joint("Tank_Ring_Left", r"Tank_(Cap|Tooth)_Left.*", (-2.08, CY, CZ), "Idle", spin(0, 1))
    joint("Tank_Ring_Right", r"Tank_(Cap|Tooth)_Right.*", (1.44, CY, CZ), "Idle", spin(0, -1))
    joint("Lens_Iris", r"Lens_Glass", (-3.16, CY, CZ), "Idle", spin(0, 1), parent="Lens_Zoom")
    joint("Canister_Carousel", r"Canister_Hub", (3.0, CY, CZ), "Idle", spin(0, 1))
    for i, (p, ax) in enumerate(hard["CANS"]):
        ph = i * 12; up = (0, 0, .13)
        joint(f"Canister_{i+1}", rf"Canister_(Glow_)?{i+1}", p, "Idle",
              [(1, O, O), (1 + ph, O, O)][: 1 if ph == 0 else 2] + [q for c in range(3) for q in ((21 + ph + c * 60, up, O), (41 + ph + c * 60, O, O))] + [(END, O, O)],
              ax.to_track_quat("Z", "Y").to_matrix(), parent="Canister_Carousel")
    for i in range(9):
        ks = [(f, O, (0, 0, 5 * (math.sin(2 * math.pi * (f - 1) / 80 - i * .7)))) for f in range(1, END + 1, 10)]
        joint(f"Vertebra_{i+1}", rf"Vertebra_(Wing_|Bolt_)?{i+1}[LRAB]?", (-.1, 1.36, 8.05 - i * .72), "Idle", ks)
    joint("Spine_Drill", r"Spine_Tip", (-.1, 1.36, 1.2), "Idle", spin(2, 2))

    # ---------------------------------------------------------------- Controls
    def press(name, pat, x, y, frames, d=.055):
        ks = [(1, O, O)]
        for f in frames: ks += [(f, O, O), (f + 4, (0, 0, -d), O), (f + 10, O, O)]
        joint(name, pat, pp(x, y, .1), "Controls", ks + [(END, O, O)], P3, size=.12)
    for i in range(4): press(f"Key_{i+1}", rf"Key_{i+1}", .30 + (i - 1.5) * .31, 1.18, (14 + i * 9, 70 + (i * 23) % 40, 180 + i * 7))
    for i, (n, y) in enumerate((("Blue", 2.62), ("Red", 2.31))): press(f"Button_{n}", rf"Square_Button_{n}", 2.27, y, (30 + i * 60, 140 + i * 50), .045)
    for i in range(4):
        a = -13 if i % 2 else 13; f = 24 + i * 14
        joint(f"Rocker_{i+1}", rf"Rocker_{i+1}", pp(1.97 + (i - 1.5) * .215, 1.72, .08), "Controls",
              [(1, O, O), (f, O, O), (f + 6, O, (a, 0, 0)), (f + 130, O, (a, 0, 0)), (f + 136, O, O), (END, O, O)], P3, size=.12)
    for i, (x, y) in enumerate(((1.88, .85), (2.25, .85), (1.88, .36), (2.25, .36))):
        a = -34 if i % 2 else 34; f = 40 + i * 12
        a = -a
        joint(f"Toggle_{i+1}", rf"Toggle_Lever_{i+1}", pp(x, y, .12), "Controls",
              [(1, O, O), (f, O, O), (f + 4, O, (a, 0, 0)), (f + 120, O, (a, 0, 0)), (f + 124, O, O), (END, O, O)], P3, size=.12)
    joint("Handle_Fold", r"Handle_(Tube|Grip|Pivot_\d)", (0, hard["FY"], 9.36), "Controls", out_back(90, 116, 150, 180, rot=(50, 0, 0)))

    bake_keys()
    scene.render.fps = FPS; scene.frame_start, scene.frame_end = 1, END - 1; scene.frame_set(1)
    return len(JOINTS)
