"""Pictures of the finished character.   python render.py scene.blend out_dir view[:clip:frame],... [samples] [percent]     scene from glb.py SAVE=..."""
import math, os, sys
import bpy
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; bpy.ops.preferences.addon_enable(module="cycles"); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); arm.hide_render = True; out = sys.argv[2]; os.makedirs(out, exist_ok=True)
w = bpy.data.worlds.new("Room"); w.use_nodes = True; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (.30, .36, .50, 1); b.inputs[1].default_value = .32; sc.world = w; rig = bpy.data.objects.new("Rig", None); sc.collection.objects.link(rig)
for p, e, x, y, c in (((-1.3, -2.4, 1.9), 84, 1.1, 1.3, (1, .94, .87)), ((2., -1.4, 1.), 26, 1.6, 2., (.70, .80, 1)), ((1.3, 1.7, 2.1), 60, .4, 1.6, (1, .74, .84)), ((-1.7, 1.0, 1.9), 42, .16, 1.8, (.66, .78, 1)), ((.5, -2.2, 2.7), 22, 1.4, .14, (1, 1, 1))):
    l = bpy.data.lights.new("Softbox", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y, l.energy, l.color = x, y, e, c; o = bpy.data.objects.new("Softbox", l); sc.collection.objects.link(o); o.parent = rig; o.location = p; o.rotation_euler = (V((0, 0, 1.0)) - V(p)).to_track_quat("-Z", "Y").to_euler()
g = min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.name.startswith("Wearer_") and o.type == "MESH" for v in o.data.vertices); pr = [(-7, g)] + [(2.2 + math.sin(t), g + 1 - math.cos(t)) for t in [math.pi / 2 * i / 24 for i in range(25)]] + [(3.2, g + 8)]
me = bpy.data.meshes.new("Paper"); me.from_pydata([(x, y, z) for y, z in pr for x in (-9, 9)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pr) - 1)]); me.shade_smooth(); o = bpy.data.objects.new("Paper", me); sc.collection.objects.link(o); o.parent = rig; m = bpy.data.materials.new("Paper"); m.use_nodes = True; q = m.node_tree.nodes["Principled BSDF"].inputs; q["Base Color"].default_value = (.17, .17, .18, 1); q["Roughness"].default_value = .95; me.materials.append(m)
if os.environ.get("DARK"):          # lights out: only what glows by itself, with a breath of the room left
    b.inputs[1].default_value = .012
    for o in bpy.data.objects:
        if o.type == "LIGHT": o.data.energy *= .004
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam; r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = int(sys.argv[4]) if len(sys.argv) > 4 else 32; sc.cycles.use_denoising = True; r.use_persistent_data = True; r.resolution_percentage = int(sys.argv[5]) if len(sys.argv) > 5 else 100; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = .35
for m in bpy.data.materials:
    q = next((n.inputs["Emission Strength"] for n in (m.node_tree.nodes if m.node_tree else ()) if n.type == "BSDF_PRINCIPLED"), None)
    if q and m.name.startswith("Helmet_"): q.default_value *= 1.5
t = bpy.data.node_groups.new("Lens", "CompositorNodeTree"); t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor"); rl, gl, go = (t.nodes.new(k) for k in ("CompositorNodeRLayers", "CompositorNodeGlare", "NodeGroupOutput")); rl.scene = sc
for k, v in (("Type", "Bloom"), ("Threshold", 1.1), ("Strength", .35), ("Size", .35)): gl.inputs[k].default_value = v
t.links.new(rl.outputs["Image"], gl.inputs["Image"]); t.links.new(gl.outputs["Image"], go.inputs[0]); sc.compositing_node_group = t; r.use_compositing = True; r.compositor_device = "CPU"
# angle round the wearer (0 = in front), distance, camera height, target, lens, size
VIEWS = {"front": (24, 4.2, 1.1, (.02, .02, .86), 76, (1000, 1250)), "side": (86, 4.2, 1.1, (0, .08, .86), 76, (1000, 1250)), "back": (152, 4.2, 1.2, (0, .08, .86), 76, (1000, 1250)), "spine": (166, 1.9, 1.35, (0, .05, 1.15), 70, (1000, 1000)), "face": (22, 1.5, 1.53, (.01, -.03, 1.50), 88, (1000, 1000)), "nape": (152, 1.6, 1.58, (0, 0, 1.51), 86, (1000, 1000)), "bust": (30, 2.3, 1.38, (.06, -.05, 1.33), 74, (1000, 1000)), "chest": (12, 1.5, 1.25, (0, -.1, 1.16), 75, (1000, 1000)), "arm": (112, 2., 1.35, (.2, .12, 1.10), 80, (1000, 1000)), "hand": (30, 1.3, 1.3, (.16, -.28, 1.17), 90, (1000, 1000)), "scope": (-32, 1.3, 1.35, (-.16, -.2, 1.2), 90, (1000, 1000)), "waist": (10, 1.3, 1.05, (0, -.1, .97), 80, (1000, 1000)), "unit": (170, 1.3, 1.15, (0, .1, 1.01), 80, (1000, 1000))}
for n in sys.argv[3].split(","):
    v, clip, f = (n.split(":") + ["Work", "1"])[:3] if n.count(":") < 2 else n.split(":")
    for t in arm.animation_data.nla_tracks: t.mute = t.name != clip
    sc.frame_set(int(f)); a, d, z, t, l, res = VIEWS[v]; a = math.radians(a); cam.location = (d * math.sin(a), -d * math.cos(a), z); cam.rotation_euler = (V(t) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = l; rig.rotation_euler.z = a; r.resolution_x, r.resolution_y = res; r.filepath = os.path.join(os.path.abspath(out), n.replace(":", "_") + ".png"); bpy.ops.render.render(write_still=True)
