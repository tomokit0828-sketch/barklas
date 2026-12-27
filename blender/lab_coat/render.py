"""Pictures of the coat.   WEARER=posed_character.blend python render.py lab_coat.blend out_dir [samples] [view,view]
The character is not part of this repository; without WEARER the coat is shown on its own."""
import math, os, sys
import bpy
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; bpy.ops.preferences.addon_enable(module="cycles"); out = os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True)
if os.environ.get("WEARER"):
    with bpy.data.libraries.load(os.environ["WEARER"]) as (a, b): b.objects = [n for n in a.objects if n.startswith("Wearer_")]
    for o in b.objects: sc.collection.objects.link(o)
if os.environ.get("GEAR"):                  # headgear made in the character's own coordinates (objects ACC_*)
    with bpy.data.libraries.load(os.environ["GEAR"]) as (a, b): b.objects = [n for n in a.objects if n.startswith("ACC_")]
    for o in b.objects: sc.collection.objects.link(o)
def mat(n, c, r): m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; return m
pts = [(2.6, 0)] + [(2.6 + 1.2 * math.sin(t), 1.2 - 1.2 * math.cos(t)) for t in [math.pi / 2 * k / 16 for k in range(17)]] + [(3.8, 6)]      # round studio wall
vs = [(0, 0, 0)] + [(r * math.cos(a), r * math.sin(a), z) for r, z in pts for a in [2 * math.pi * k / 96 for k in range(96)]]; fs = [(0, 1 + k, 1 + (k + 1) % 96) for k in range(96)] + [(1 + j * 96 + k, 1 + j * 96 + 96 + k, 1 + j * 96 + 96 + (k + 1) % 96, 1 + j * 96 + (k + 1) % 96) for j in range(len(pts) - 1) for k in range(96)]
me = bpy.data.meshes.new("Studio"); me.from_pydata(vs, [], fs); me.shade_smooth(); me.materials.append(mat("Studio", (.055, .03, .12), .7)); st = bpy.data.objects.new("Studio", me); sc.collection.objects.link(st); st.location.z = -.012
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.25, .2, .4, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .25
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam; rig = bpy.data.objects.new("Rig", None); sc.collection.objects.link(rig)
for loc, size, e, col in (((-1.7, -1.9, 2.6), .9, 62, (1, .96, .93)), ((2.0, -1.5, 1.4), 1.6, 12, (.75, .7, 1)), ((1.5, 1.9, 2.3), .7, 60, (.6, .4, 1)), ((-1.9, 1.5, 1.6), .7, 32, (.75, .6, 1))):
    l = bpy.data.lights.new("Area", "AREA"); l.size = size; l.energy = e; l.color = col; o = bpy.data.objects.new("Area", l); sc.collection.objects.link(o); o.parent = rig; o.location = loc; o.rotation_euler = (V((0, 0, .95)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = int(sys.argv[3]) if len(sys.argv) > 3 else 24; c.use_denoising = True; c.max_bounces = 5; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.render.use_persistent_data = True
VIEWS = {"front": (-90, 3.3, .95, .84, 55, 900, 1200), "quarter": (-52, 3.3, 1.1, .84, 55, 900, 1200), "side": (0, 3.3, .95, .84, 55, 900, 1200), "back": (118, 3.3, 1.05, .84, 55, 900, 1200),
         "head": (-62, 1.25, 1.55, 1.44, 85, 1000, 1000), "head_back": (75, 1.35, 1.6, 1.44, 85, 1000, 1000), "collar": (-68, 1.5, 1.35, 1.18, 85, 1000, 1000), "pocket": (-60, 1.5, 1.0, .86, 80, 1000, 1000), "belt": (100, 1.7, 1.15, 1.02, 75, 1000, 1000)}
for n in (sys.argv[4].split(",") if len(sys.argv) > 4 else VIEWS):
    a, d, z, tz, lens, rx, ry = VIEWS[n]; a = math.radians(a); rig.rotation_euler.z = a + math.pi / 2; cam.location = (d * math.cos(a), d * math.sin(a) - .04, z); cam.rotation_euler = (V((.07 if n == "pocket" else 0, -.04, tz)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, int(os.environ.get("PCT", 100)); sc.render.filepath = os.path.join(out, n + ".png"); bpy.ops.render.render(write_still=True)
