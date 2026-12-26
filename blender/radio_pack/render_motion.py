"""Turntable film of all clips.   python render_motion.py radio_pack.blend out.mp4   (needs ffmpeg)"""
import math, os, subprocess, sys, tempfile
import bpy
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); bpy.ops.preferences.addon_enable(module="cycles")
sc = bpy.context.scene; r = sc.render; tmp = tempfile.mkdtemp()
cam = bpy.data.objects["Cam_Hero"]; sc.camera = cam; cam.data.lens = 26
r.resolution_x, r.resolution_y, r.resolution_percentage = 608, 760, 100; sc.cycles.samples = 10; r.use_persistent_data = True
for n, f in enumerate(range(1, 241, 2)):
    sc.frame_set(f); a = math.radians(-62) + 2 * math.pi * (f - 1) / 240
    cam.location = (18.5 * math.cos(a), 18.5 * math.sin(a), 7.2); cam.rotation_euler = (V((0, .3, 5.9)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    r.filepath = os.path.join(tmp, f"{n:04d}.png"); bpy.ops.render.render(write_still=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15", "-i", tmp + "/%04d.png", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", os.path.abspath(sys.argv[2])], check=True)
