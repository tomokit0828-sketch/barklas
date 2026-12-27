"""Does the body stay inside the coat?   python fit_check.py lab_coat.blend character.blend [out_dir]
Measures both shapes against the character; with out_dir also lets the character's own rig move the arms and renders the result."""
import math, os, sys
import bpy, numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[2]), use_scripts=False, load_ui=False)
except RuntimeError: pass
sc = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
with bpy.data.libraries.load(os.path.abspath(sys.argv[1])) as (a, b): b.objects = [n for n in a.objects]
coat = [o for o in b.objects if o]; [sc.collection.objects.link(o) for o in coat]; shell = next(o for o in coat if o.name.startswith("Coat_Shell"))


def turn(bone, deg, axis):
    b = arm.pose.bones[bone]; M = arm.matrix_world @ b.matrix; h = M.translation.copy(); b.matrix = arm.matrix_world.inverted() @ Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-h) @ M; bpy.context.view_layer.update()


def report(what):
    """Skin points that lie above the cloth (within 4 cm of it, away from the openings)."""
    dg = bpy.context.evaluated_depsgraph_get(); e = shell.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices) // 2; vs = [e.matrix_world @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons if all(v < n for v in p.vertices)]; cnt = {}
    for f in fs:
        for i in range(3): k = tuple(sorted((f[i], f[(i + 1) % 3]))); cnt[k] = cnt.get(k, 0) + 1
    rim = {v for k, c in cnt.items() if c == 1 for v in k}; bad = []; near = 0; seen = [0, 0]; s = bpy.data.objects["CloneX_Male_SuitGeo"]; e2 = s.evaluated_get(dg)
    A1, A2 = arms(shell), arms(s); half = {}                               # arm skin against the sleeves, the rest against the body of the coat
    for k in (0, 1): half[k] = [f for f in fs if (sum(A1[v] for v in f) > 1.2) == bool(k)]
    tree = {k: BVHTree.FromPolygons(vs, v) for k, v in half.items()}
    for v in e2.to_mesh().vertices:
        w = A2[v.index]
        if .2 < w < .8: continue            # the shoulder belongs to both
        k = int(w > .5); p = e2.matrix_world @ v.co; q, nn, i, d = tree[k].find_nearest(p, .04)
        if q is None or any(j in rim for j in half[k][i]): continue
        near += 1; seen[k] += 1; h = (p - q).dot(nn)
        if h > .0005: bad.append((h * 1000, "arm" if k else "body"))
    assert min(seen) > 200, f"nothing compared: {seen}"
    bad.sort()
    print(f"{what}: {len(bad)} of {near} skin points ({seen[1]} on the arms) outside the cloth" + (f" ({sum(b[1] == 'arm' for b in bad)} of them on the arms), median {bad[len(bad) // 2][0]:.1f}, most {bad[-1][0]:.1f} mm" if bad else ""), flush=True)


def arms(o):
    g = {x.index for x in o.vertex_groups if any(k in x.name for k in ("Shldr", "Forearm", "Hand", "Carpal", "Thumb", "Index", "Mid", "Ring", "Pinky"))}; return [sum(q.weight for q in v.groups if q.group in g) for v in o.data.vertices]


for o in coat:
    for k in o.data.shape_keys.key_blocks[1:]: k.value = 0
bpy.context.view_layer.update(); report("own pose")
for o in coat: m = o.modifiers.new("Rig", "ARMATURE"); m.object = arm
for deg in (15, 27): 
    for s, L in ((1, "l"), (-1, "r")): turn(L + "ShldrBend", s * (15 if deg == 15 else 12), "Y")
    report(f"rig, arms {deg} deg down")
for s, L in ((1, "l"), (-1, "r")): turn(L + "ForearmBend", -70, "X")
report("rig, elbows 70 deg")
if len(sys.argv) > 3:                       # picture of the rigged pose
    bpy.ops.preferences.addon_enable(module="cycles"); r = sc.render; r.engine = "CYCLES"; sc.cycles.samples = 8; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y, r.resolution_percentage = 500, 750, 100
    for o in [o for o in sc.objects if o.type in ("LIGHT", "CAMERA")]: bpy.data.objects.remove(o)
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; l = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); l.data.energy = 3; sc.collection.objects.link(l); c = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(c); sc.camera = c; c.data.lens = 70
    for n, a in (("rig_front", -60), ("rig_side", -5)):
        a = math.radians(a); c.location = (3.4 * math.cos(a), 3.4 * math.sin(a), 1.2); c.rotation_euler = (V((0, -.05, .95)) - c.location).to_track_quat("-Z", "Y").to_euler(); l.rotation_euler = (math.radians(50), 0, a + math.radians(50)); r.filepath = os.path.join(os.path.abspath(sys.argv[3]), n + ".png"); bpy.ops.render.render(write_still=True)
