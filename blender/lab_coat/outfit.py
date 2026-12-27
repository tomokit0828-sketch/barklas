"""Everything worn together: character, lab coat (shape "Pack"), headgear, backpack.
WEARER=posed.blend GEAR=headgear.blend GOGGLES=goggles.blend FRAME=130 python outfit.py radio_pack.blend lab_coat.blend out_dir [samples] [view,view]      add SAVE=scene.blend to keep the scene"""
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
rig = bpy.data.objects.new("Rig", None); sc.collection.objects.link(rig); mid = W @ V((0, 0, .95)); rig.location = (mid.x, mid.y, 0)          # soft light that follows the camera, so that white cloth and black pack both read
for loc, size, e in (((-16, -26, 20), 14, 2600), ((22, -18, 8), 18, 900)):
    l = bpy.data.lights.new("Key", "AREA"); l.size = size; l.energy = e * float(env("LIGHT", .4)); l.color = (1, .96, 1); o = bpy.data.objects.new("Key", l); col.objects.link(o); o.parent = rig; o.location = loc; o.rotation_euler = (V((0, 0, mid.z)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
if env("SAVE"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(env("SAVE")))
cam = bpy.data.objects["Cam_Hero"]; cam.data.dof.use_dof = False; sc.camera = cam; r = sc.render; sc.cycles.samples = int(sys.argv[4]) if len(sys.argv) > 4 else 24; r.use_persistent_data = True; sc.frame_set(int(env("FRAME", 130))); out = os.path.abspath(sys.argv[3]); os.makedirs(out, exist_ok=True)
# angle round the wearer (0 = in front of the face), distance, camera height, target (x, y, z) in metres, lens, size
VIEWS = {"worn_front": (28, 4.1, 1.15, (0, .04, .86), 52, (900, 1200)), "worn_side": (88, 4.1, 1.1, (0, .12, .86), 52, (900, 1200)), "worn_back": (152, 4.1, 1.25, (0, .1, .86), 52, (900, 1200)),
         "chest": (14, 1.35, 1.3, (0, -.08, 1.14), 70, (1000, 1000)), "face": (20, 1.15, 1.52, (0, -.05, 1.47), 85, (1000, 1000)), "nape": (128, 1.5, 1.62, (0, .06, 1.42), 70, (1000, 1000)), "ear": (62, 1.4, 1.5, (0, .02, 1.42), 70, (1000, 1000)), "waist": (24, 1.4, 1.1, (0, -.05, .95), 70, (1000, 1000)), "shoulder": (-38, 1.35, 1.5, (-.04, -.02, 1.22), 70, (1000, 1000))}
for n in (sys.argv[5].split(",") if len(sys.argv) > 5 else VIEWS):
    a, d, z, t, lens, res = VIEWS[n]; a = math.radians(a); p = V((d * math.sin(a), -d * math.cos(a), z)); cam.location = W @ p; look = (W @ V(t)) - cam.location; cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; rig.rotation_euler.z = math.pi + a
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = int(env("PCT", 100)); r.filepath = os.path.join(out, n + ".png"); bpy.ops.render.render(write_still=True)
