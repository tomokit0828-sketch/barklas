"""Film of the outfit: once round the wearer, the cables docking and synchronising, the goggles, the lead to the headgear, then liquid and cover close up.
python outfit_film.py outfit_scene.blend out.mp4     frames are kept, so a stopped run resumes; needs ffmpeg"""
import math, os, subprocess, sys
import bpy
from mathutils import Matrix, Vector as V
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "radio_pack")); import harness as H
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); bpy.ops.preferences.addon_enable(module="cycles"); sc = bpy.context.scene; r = sc.render; H.use(sc["wearer"]); out = os.path.abspath(sys.argv[2]); tmp = out[:-4] + "_frames"; os.makedirs(tmp, exist_ok=True); k = 100 / H.CM; W = Matrix.Translation(H.world((0, 6.3, -133.71046))) @ Matrix.Diagonal((-k, -k, k, 1))
r.resolution_x, r.resolution_y, r.resolution_percentage = 608, 760, 100; r.use_persistent_data = True; cam = bpy.data.objects["Cam_Hero"]; cam.data.dof.use_dof = False; sc.camera = cam; rig = bpy.data.objects["Rig"]; seq = []


def shot(name, f, a, d, z, t, lens, spp):
    p = os.path.join(tmp, name + ".png"); seq.append(p)
    if os.path.exists(p): return
    a = math.radians(a); cam.location = W @ V((d * math.sin(a), -d * math.cos(a), z)); cam.rotation_euler = ((W @ V(t)) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lens; rig.rotation_euler.z = math.pi + a; sc.cycles.samples = spp; sc.frame_set(f); r.filepath = p; bpy.ops.render.render(write_still=True)


for f in range(1, 241, 3): shot(f"a{f:03d}", f, 20 + 1.5 * (f - 1), 3.6, 1.15, (0, .05, .84), 44, 8)
for f in range(43, 217, 3): shot(f"b{f:03d}", f, 12, 1.5, 1.28, (0, -.08, 1.17), 70, 10)
for f in range(76, 167, 3): shot(f"e{f:03d}", f, -35 + (f - 76) * .8, 1.2, 1.52, (0, -.05, 1.47), 80, 12)
for f in range(76, 187, 3): shot(f"c{f:03d}", f, 112 + (f - 76) * .12, 1.5, 1.6, (0, .06, 1.42), 70, 10)
for f in range(43, 157, 3): shot(f"d{f:03d}", f, 205, 1.75, 1.15, (0, .3, .93), 62, 12)
lst = os.path.join(tmp, "list.txt"); open(lst, "w").write("".join(f"file '{p}'\nduration 0.1\n" for p in seq)); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-r", "30", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True); print("FILM", len(seq))
