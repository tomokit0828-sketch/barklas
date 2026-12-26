"""Turntable film of Deploy, Idle and Controls, then the Walk clip.   python render_motion.py radio_pack.blend out.mp4   (needs ffmpeg)"""
import math, os, subprocess, sys, tempfile
import bpy
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); bpy.ops.preferences.addon_enable(module="cycles")
sc = bpy.context.scene; r = sc.render; tmp = tempfile.mkdtemp()
cam = bpy.data.objects["Cam_Hero"]; sc.camera = cam; cam.data.lens = 26
r.resolution_x, r.resolution_y, r.resolution_percentage = 608, 760, 100; sc.cycles.samples = 10; r.use_persistent_data = True
for n, f in enumerate(range(int(os.environ.get("F0", 1)), 241, 2)):
    sc.frame_set(f); a = math.radians(-62) + 2 * math.pi * (f - 1) / 240
    cam.location = (18.5 * math.cos(a), 18.5 * math.sin(a), 7.2); cam.rotation_euler = (V((0, .3, 5.9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    r.filepath = os.path.join(tmp, f"{n:04d}.png"); bpy.ops.render.render(write_still=True)
# close-up of the sprung load while walking: two steps, repeated
for o in sc.objects:
    if o.animation_data:
        for t in o.animation_data.nla_tracks: t.mute = t.name != "Walk"
for o in sc.objects:
    if o.name.startswith("JNT_"): o.location = o.rotation_euler = (0, 0, 0)
cam.location = (9.5, 13.5, 6.6); cam.rotation_euler = (V((0, 1, 5.2)) - cam.location).to_track_quat("-Z", "Y").to_euler()
import shutil
for i, f in enumerate(range(1, 17, 2)):
    sc.frame_set(f); p = os.path.join(tmp, f"w{i}.png"); r.filepath = p; bpy.ops.render.render(write_still=True)
    for k in range(6): shutil.copy(p, os.path.join(tmp, f"{120 + k * 8 + i:04d}.png"))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15", "-i", tmp + "/%04d.png", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.abspath(sys.argv[2])], check=True)
