"""Fit test: puts the pack on a 170 cm mannequin, measures it, renders it.   python wear_check.py radio_pack.blend out_dir"""
import math, os, sys
import bpy
from mathutils import Matrix, Vector as V
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); out = os.path.abspath(sys.argv[2])
bpy.ops.preferences.addon_enable(module="cycles")
sc = bpy.context.scene; sc.frame_set(int(os.environ.get("FRAME", 1))); dg = bpy.context.evaluated_depsgraph_get(); P = {}
for c in bpy.data.collections:
    if c.name in ("Studio", "Joints"): continue
    for o in c.objects:
        e = o.evaluated_get(dg); me = e.to_mesh(); P[o.name] = [H.local(o.matrix_world @ v.co) for v in me.vertices]; e.to_mesh_clear()
grp = lambda *k: [p for n, v in P.items() if n.startswith(k) for p in v]
rng = lambda v: [(round(min(p[i] for p in v), 1), round(max(p[i] for p in v), 1)) for i in range(3)]
print("ALL cm", rng(grp("")), "\nno antenna", rng([p for n, v in P.items() if not n.startswith("Antenna") for p in v]))
print("Blades", rng(grp("Blade")), "Hammer", rng(grp("Hammer")))
print("pads front y", max(p.y for p in grp("Back_Pad")), " spine front y", max(p.y for p in grp("Vertebra", "Spine")))
print("bottom vs shoulder", min(p.z for p in grp("")), " -> above floor", 139 + min(p.z for p in grp("")), "(crotch 77)")
hits = {}
for n, v in P.items():
    d = min(H.sd(p) for p in v)
    if d < .3: hits[n] = round(d, 2)
print("TORSO/HEAD contact < 0.3 cm:", hits)
hd = [H.TORSO[-1]]; print("head clearance", sorted((round(min(H.sd(p, hd) for p in v), 1), n) for n, v in P.items() if max(p.z for p in v) > 5)[:3])
for n, v in P.items():
    d = min(H.sd(p, H.LIMBS) for p in v)
    if d < .3: print("LIMB hit", n, round(d, 2))
skip = ("Shoulder", "Hip", "Sternum", "Load")
for abd in (0, 6):
    for ang in (0, 10, 20, 30):
        a, b = math.radians(ang), math.radians(abd); best = (99, "")
        for s in (-1, 1):
            sh = V((s * 19.5, H.MID, -5.5)); R = Matrix.Rotation(-a, 3, "X") @ Matrix.Rotation(-s * b, 3, "Y")
            q = [sh + R @ (V(e) - sh) for e in ((s * 23.5, H.MID, -34), (s * 24, H.MID + 7, -58))]
            arm = [("cap", sh, q[0], 4.0), ("cap", q[0], q[1], 3.2)]
            best = min([best] + [(round(min(H.sd(p, arm) for p in v[::3]), 1), n) for n, v in P.items() if not n.startswith(skip)])
        print(f"arm back {ang} deg, out {abd} deg: clearance", best)
if os.environ.get("FRAME"): sys.exit()
# ---- render
m = bpy.data.materials.new("Mannequin"); b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (.5, .48, .5, 1); b.inputs["Roughness"].default_value = .75
def ball(c, r):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=H.world(c)); o = bpy.context.object; o.scale = [q / H.CM for q in r]
    bpy.ops.object.shade_smooth(); o.data.materials.append(m)
for q in H.TORSO + H.LIMBS:
    if q[0] == "ell": ball(q[1], q[2]); continue
    A, B = H.world(q[1]), H.world(q[2])
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=q[3] / H.CM, depth=(B - A).length, location=(A + B) / 2, rotation=(B - A).to_track_quat("Z", "Y").to_euler())
    bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(m); ball(q[1], (q[3],) * 3); ball(q[2], (q[3],) * 3)
fl = 7.6 - 139 / H.CM - .1; bpy.data.objects["Studio_Floor"].location.z += fl if "Studio_Floor" in bpy.data.objects else 0
cam = bpy.data.objects["Cam_Hero"]; sc.camera = cam; cam.data.lens = 27; r = sc.render
sc.cycles.samples = int(sys.argv[3]) if len(sys.argv) > 3 else 14; r.resolution_x, r.resolution_y = 900, 1200; r.resolution_percentage = 100 if len(sys.argv) > 3 else 70
for n, loc in (("worn_side", (23, 2, 3.5)), ("worn_front", (11, 21, 5))):
    cam.location = loc; cam.rotation_euler = (V((.2, 1.8, 1.6)) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    r.filepath = os.path.join(out, n + ".png"); bpy.ops.render.render(write_still=True)
