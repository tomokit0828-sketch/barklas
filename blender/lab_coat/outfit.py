"""Everything worn together: character, lab coat (shape "Pack"), headgear, backpack.
WEARER=posed.blend GEAR=headgear.blend GOGGLES=goggles.blend FRAME=130 python outfit.py radio_pack.blend lab_coat.blend out_dir [samples] [view,view]    LIFT=1: goggles up on the forehead, LIFT=clip: going up in frames 100-132      add SAVE=scene.blend to keep the scene"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector as V
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "radio_pack")); import harness as H
env = os.environ.get; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; bpy.ops.preferences.addon_enable(module="cycles"); H.use(sc["wearer"]); ZS, Y0 = 1.3371046, .063; k = 100 / H.CM
W = Matrix.Translation(H.world((0, Y0 * 100, -ZS * 100))) @ Matrix.Diagonal((-k, -k, k, 1)); col = bpy.data.collections.new("Wearer"); sc.collection.children.link(col)
for path, pre in ((env("WEARER"), "Wearer_"), (env("GEAR"), "ACC_"), (env("GOGGLES"), "GOG_"), (sys.argv[2], "")):
    if not path: continue
    with bpy.data.libraries.load(os.path.abspath(path)) as (a, b): b.objects = [n for n in a.objects if n.startswith(pre)]
    for o in b.objects:
        col.objects.link(o); o.matrix_world = W @ o.matrix_basis
        if not pre: q = o.data.shape_keys.key_blocks; q["Relaxed"].value = 0; q["Pack"].value = 1
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import suitlight; suitlight.recolour()
if env("LIFT"):                              # goggles pushed up on the forehead
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "goggles")); import lift; q = [o for o in col.objects if o.name.startswith(("GOG_", "ACC_", "Wearer_Head_Visible", "Wearer_M_BLU_Shape_Up_Geo"))]
    for o in q: o.matrix_world = W.inverted() @ o.matrix_world
    bpy.context.view_layer.update(); a, b = [o for o in q if o.name.startswith("GOG_")], [o for o in q if not o.name.startswith("GOG_")]; lift.clip(a, b, [min(1, max(0, (f - 100) / 32)) for f in range(1, 242)]) if env("LIFT") == "clip" else lift.apply(a, b, float(env("LIFT")))
    for o in q: o.matrix_world = W @ o.matrix_world
    bpy.context.view_layer.update()
sys.path.insert(0, H.__file__.rsplit(os.sep, 1)[0]); import physics, switches as T              # synchronised: once the cables are locked the suit's own lights beat with the pack
def pulse(f):
    b = physics.BEAT * 30; lo = T.SYNC["lock"]; return 1. if not T.linked(f) else .55 + 1.9 * sum(z * math.exp(-(f - 1 - b * k - d - 20) / 5) for k in range(9) for d, z in ((0, 1.), (10.2, .7)) if lo <= 1 + b * k + d and f >= 1 + b * k + d + 20)
for m in bpy.data.materials:
    if m.name in ("M_Spine", "M_Suit", "M_Suit_Parts", "ACC_glow_purple", "Gog_Glow"):
        q = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]; base = q.default_value
        for f in range(1, 242): q.default_value = base * pulse(f); q.keyframe_insert("default_value", frame=f)
fl = 7.6 - ZS * 100 / H.CM - .02
for n in ("Studio_Floor", "Studio_Cyclorama"):
    if n in bpy.data.objects: bpy.data.objects[n].location.z += fl
for o in bpy.data.collections["Studio"].objects:                                  # photographed like a product: grey paper, one softbox, a card, a strip behind
    if o.type == "LIGHT" or o.name.startswith("Studio_"): o.hide_render = True
for m in bpy.data.materials:                 # indicator lamps, not neon
    if m.name.startswith("Glow"): q = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]; q.default_value *= .4
    if m.name in ("M_Spine", "M_Suit_Parts", "ACC_glow_purple"):           # the goggles' X is the one bright thing
        q = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]; q.default_value *= .35
        for c_ in m.node_tree.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if m.node_tree.animation_data else ():
            for k_ in c_.keyframe_points: k_.co.y *= .35
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pocket; pocket.build([o for o in col.objects if o.name.startswith("Pocket")], col, W)
rig = bpy.data.objects.new("Rig", None); sc.collection.objects.link(rig); mid = W @ V((0, 0, .95)); rig.location = (mid.x, mid.y, 0); LI = float(env("LIGHT", 1))
wd = bpy.data.worlds.new("Room"); wd.use_nodes = True; b = next(n for n in wd.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.62, .64, .67, 1); b.inputs[1].default_value = .55; sc.world = wd
for loc, sx, sy, e, c in (((-13, -24, 17), 11, 13, 9200, (1, .955, .9)), ((20, -14, 9), 16, 20, 2600, (.93, .96, 1)), ((13, 17, 21), 4, 16, 5200, (1, .98, .95))):
    l = bpy.data.lights.new("Softbox", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = sx, sy; l.energy = e * LI; l.color = c; o = bpy.data.objects.new("Softbox", l); col.objects.link(o); o.parent = rig; o.location = loc; o.rotation_euler = (V((0, 0, mid.z + 2)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
g = (W @ V((0, 0, -.008))).z; pr = [(-70, g)] + [(22 + 10 * math.sin(t), g + 10 - 10 * math.cos(t)) for t in [math.pi / 2 * i / 24 for i in range(25)]] + [(32, g + 80)]; me = bpy.data.meshes.new("Paper"); me.from_pydata([(x, y, z) for y, z in pr for x in (-90, 90)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pr) - 1)]); me.shade_smooth(); o = bpy.data.objects.new("Paper", me); col.objects.link(o); o.parent = rig
m = bpy.data.materials.new("Paper"); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (.5, .5, .49, 1); b.inputs["Roughness"].default_value = .95; me.materials.append(m)
if env("SAVE"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(env("SAVE")))
cam = bpy.data.objects["Cam_Hero"]; cam.data.dof.use_dof = True; cam.data.dof.focus_object = None; cam.data.dof.aperture_fstop = 5.6 * H.CM / 100; sc.camera = cam; r = sc.render; sc.cycles.samples = int(sys.argv[4]) if len(sys.argv) > 4 else 24; r.use_persistent_data = True; sc.frame_set(int(env("FRAME", 130))); out = os.path.abspath(sys.argv[3]); os.makedirs(out, exist_ok=True)
# angle round the wearer (0 = in front of the face), distance, camera height, target (x, y, z) in metres, lens, size
VIEWS = {"buckle": (-20, .62, 1.33, (0, -.17, 1.208), 105, (1000, 1000)), "pack": (158, 2.1, 1.5, (0, .3, 1.13), 62, (1000, 1000)), "repair": (118, 1.7, 1.45, (.05, .3, 1.25), 70, (1000, 1000)), "worn_front": (28, 4.1, 1.15, (0, .04, .86), 52, (900, 1200)), "worn_side": (88, 4.1, 1.1, (0, .12, .86), 52, (900, 1200)), "worn_back": (152, 4.1, 1.25, (0, .1, .86), 52, (900, 1200)),
         "chest": (14, 1.35, 1.3, (0, -.08, 1.14), 70, (1000, 1000)), "face": (24, 1.15, 1.52, (0, -.05, 1.47), 85, (1000, 1000)), "nape": (128, 1.5, 1.62, (0, .06, 1.42), 70, (1000, 1000)), "ear": (62, 1.4, 1.5, (0, .02, 1.42), 70, (1000, 1000)), "waist": (24, 1.4, 1.1, (0, -.05, .95), 70, (1000, 1000)), "shoulder": (-38, 1.35, 1.5, (-.04, -.02, 1.22), 70, (1000, 1000))}
for n in (sys.argv[5].split(",") if len(sys.argv) > 5 else VIEWS):
    a, d, z, t, lens, res = VIEWS[n]; a = math.radians(a); p = V((d * math.sin(a), -d * math.cos(a), z)); cam.location = W @ p; look = (W @ V(t)) - cam.location; cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; cam.data.dof.focus_distance = look.length - (.1 if n == "buckle" else 1.3 if d < 2 else 0); rig.rotation_euler.z = math.pi + a
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = int(env("PCT", 100)); r.filepath = os.path.join(out, n + ".png"); bpy.ops.render.render(write_still=True)
