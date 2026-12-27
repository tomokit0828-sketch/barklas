"""Film: turntable of all clips, close-ups of the liquid mechanisms and of the breathing cover in real time, then the suspension adapting to the walking pace.
python render_motion.py radio_pack.blend out.mp4   (needs ffmpeg; frames are kept in out_frames/, so a stopped run resumes)"""
import math, os, subprocess, sys
import bpy
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); bpy.ops.preferences.addon_enable(module="cycles")
sc = bpy.context.scene; r = sc.render; out = os.path.abspath(sys.argv[2]); tmp = out[:-4] + "_frames"; os.makedirs(tmp, exist_ok=True)
r.resolution_x, r.resolution_y, r.resolution_percentage = 608, 760, 100; r.use_persistent_data = True; seq = []


def shot(name, f, hold):
    p = os.path.join(tmp, name + ".png"); seq.extend([p] * hold)
    if not os.path.exists(p): sc.frame_set(f); r.filepath = p; bpy.ops.render.render(write_still=True)


def look(cam, loc, to): cam.location = loc; cam.rotation_euler = (V(to) - cam.location).to_track_quat("-Z", "Y").to_euler()


cam = bpy.data.objects["Cam_Hero"]; sc.camera = cam; cam.data.lens = 26; sc.cycles.samples = 10
for f in range(1, 241, 2):
    a = math.radians(-62) + 2 * math.pi * (f - 1) / 240; look(cam, (18.5 * math.cos(a), 18.5 * math.sin(a), 7.2), (0, .3, 5.9)); shot(f"a{f:03d}", f, 2)
sc.camera = bpy.data.objects["Cam_Panel"]; sc.camera.data.lens = 31; sc.cycles.samples = 12       # each switch, then what it does
for f in range(1, 241, 2): shot(f"d{f:03d}", f, 2)
sc.camera = bpy.data.objects["Cam_Mech"]; sc.cycles.samples = 16
for f in range(40, 136): shot(f"b{f:03d}", f, 1)
sc.camera = cam; cam.data.lens = 46; look(cam, (8.6, -8.4, 5.3), (-.05, -1.6, 3.75)); sc.cycles.samples = 12      # the cover: shallow breaths, then deep ones
for f in range(30, 150): shot(f"e{f:03d}", f, 1)
# walking: the Walk clip replaces the others where it has a track, the rest keeps idling
for o in [*sc.objects, *bpy.data.shape_keys]:
    tr = o.animation_data.nla_tracks if o.animation_data else []
    if any(t.name == "Walk" for t in tr):
        for t in tr: t.mute = t.name != "Walk"
sc.camera = bpy.data.objects["Cam_Susp"]; sc.cycles.samples = 10          # cutaway without pads and straps: the cord clamps follow the pace
for o in bpy.data.collections["Back_Harness"].objects: o.hide_render = True
for f in range(1, 241, 2): shot(f"c{f:03d}", f, 2)
lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\nduration {1 / 30:.6f}\n" for p in seq))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-r", "30", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
