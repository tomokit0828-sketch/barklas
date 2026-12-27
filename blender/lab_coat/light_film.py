"""Short film of the running light and of the goggles going up (scene saved by outfit.py with LIFT=clip SAVE=scene.blend).
python light_film.py scene.blend out.mp4 [part/parts]     frames are kept; run several parts at once, the last run joins them"""
import glob, math, os, subprocess, sys
import bpy
from mathutils import Matrix, Vector as V
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "radio_pack")); import harness as H
out = os.path.abspath(sys.argv[2]); tmp = out[:-4] + "_frames"; os.makedirs(tmp, exist_ok=True); part, parts = map(int, (sys.argv[3] if len(sys.argv) > 3 else "0/1").split("/"))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); bpy.ops.preferences.addon_enable(module="cycles"); sc = bpy.context.scene; r = sc.render; H.use(sc["wearer"]); k = 100 / H.CM; W = Matrix.Translation(H.world((0, 6.3, -133.71046))) @ Matrix.Diagonal((-k, -k, k, 1))
r.resolution_x, r.resolution_y, r.resolution_percentage = 640, 800, 100; r.use_persistent_data = True; cam = bpy.data.objects["Cam_Hero"]; cam.data.dof.use_dof = False; sc.camera = cam; rig = bpy.data.objects["Rig"]
chest = [("a", f, 10, 1.15, 1.3, (0, -.08, 1.2), 70, 12) for f in range(91, 151)]                                       # from the second beat on it repeats every 30 frames
face = [("b", f, 30, 1.45, 1.53, (0, -.04, 1.46), 80, 12) for f in range(94, 151, 2)]
for i, (n, f, a, d, z, t, lens, spp) in enumerate(chest + face):
    p = os.path.join(tmp, f"{n}{f:03d}.png")
    if i % parts != part or os.path.exists(p): continue
    a = math.radians(a); cam.location = W @ V((d * math.sin(a), -d * math.cos(a), z)); cam.rotation_euler = ((W @ V(t)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; rig.rotation_euler.z = math.pi + a; sc.cycles.samples = spp; sc.frame_set(f); r.filepath = p; bpy.ops.render.render(write_still=True)
seq = [(q, 1) for q in chest[:30] + chest[30:] * 3] + [(q, 2) for q in face]; names = [(os.path.join(tmp, f"{q[0]}{q[1]:03d}.png"), n) for q, n in seq]
if all(os.path.exists(p) for p, _ in names):
    lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\nduration {n / 30:.5f}\n" for p, n in names)); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "fps=30,tpad=stop_mode=clone:stop_duration=1.2", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True); print("FILM", len(names))
