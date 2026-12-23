"""Spinning explode / reassemble loop on black.
python explode.py setup INTERNALS.blend OUT.blend          keyframes the loop and saves it
python explode.py render OUT.blend DIR SIZE SAMPLES THREADS frame [frame ...]"""
import bpy, sys, math, os, time
from mathutils import Matrix, Vector
N, FPS, TURNS = 216, 24, 2
def ss(x): x = min(max(x, 0), 1); return x*x*x*(x*(6*x-15)+10)
def amount(f, k):
    """k = 0..1, how far out the part travels: far parts leave first and return last"""
    t = f/N; d = .07*(1-k); return ss((t-.08-d)/.26)*(1-ss((t-.62-(.07-d))/.26))
if sys.argv[1] == 'setup':
    bpy.ops.wm.open_mainfile(filepath=sys.argv[2]); sc = bpy.context.scene; r = sc.render; root = bpy.data.objects['CarabinerWatch']
    t = sc.world.node_tree
    for n in t.nodes:
        if n.type == 'BACKGROUND':
            if n.inputs[0].is_linked: n.inputs[1].default_value = 2.1
            else: n.inputs[0].default_value = (0, 0, 0, 1)
        if n.type == 'VALTORGB':
            el = n.color_ramp.elements
            while len(el) > 1: el.remove(el[-1])
            for i, (p, v) in enumerate([(0, .02), (.07, .05), (.1, 1), (.17, 1), (.2, .05), (.32, .03), (.35, .7), (.38, .7), (.41, .1), (.5, .2), (.6, .07), (.64, 1), (.71, 1), (.74, .03), (.88, .04), (.91, .9), (.95, .9), (1, .02)]):
                e = el[0] if i == 0 else el.new(p); e.position = p; e.color = (v*.94, v*.96, v, 1)
    for o in list(sc.objects):
        if o.type == 'LIGHT':
            if o.name.endswith('Back'): bpy.data.objects.remove(o)
            else: o.data.energy *= .6
    next(n for n in bpy.data.materials['LCD_Lime'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = .55
    g = next(n for n in bpy.data.materials['Crystal'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); g.inputs['Alpha'].default_value = .09; g.inputs['Base Color'].default_value = (.45, .47, .6, 1); g.inputs['Specular IOR Level'].default_value = .8
    c = bpy.data.cameras.new('Spin'); c.lens = 105; c.clip_end = 5000; cam = bpy.data.objects.new('Spin', c); sc.collection.objects.link(cam); sc.camera = cam
    cam.rotation_euler = (-math.atan2(60, 330), 0, 0); sc.frame_start = 1; sc.frame_end = N; r.fps = FPS
    parts = [(o, o.location.copy(), Vector(o['explode'])) for o in sc.objects if 'explode' in o]; far = max(abs(v.z) for _, _, v in parts)
    for f in range(0, N+1):            # frame N+1 equals frame 1, so the loop has no seam
        a = 2*math.pi*f/N; e = amount(f, .5)
        root.rotation_mode = 'XYZ'; root.rotation_euler = (math.radians(8)*math.sin(a), 2*math.pi*TURNS*f/N, 0); root.keyframe_insert('rotation_euler', frame=f+1)
        d = 335*(1+.36*e); cam.location = Vector((0, 60, 330)).normalized()*d; cam.keyframe_insert('location', frame=f+1)
        if f % 2 == 0:
            for o, b, v in parts: o.location = b+v*amount(f, min(1, v.length/far)); o.keyframe_insert('location', frame=f+1)
    r.resolution_x = r.resolution_y = 960; r.resolution_percentage = 100; r.use_persistent_data = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 5; sc.cycles.caustics_reflective = False; sc.cycles.samples = 10
    bpy.context.preferences.filepaths.save_version = 0; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=sys.argv[3], compress=True)
else:
    bpy.ops.wm.open_mainfile(filepath=sys.argv[2]); sc = bpy.context.scene; out, size, spp, th = sys.argv[3], *map(int, sys.argv[4:7])
    sc.render.resolution_x = sc.render.resolution_y = size; sc.cycles.samples = spp; sc.render.threads_mode = 'FIXED'; sc.render.threads = th
    for f in map(int, sys.argv[7:]):
        p = f'{out}/{f:04d}.png'
        if os.path.exists(p): continue
        t0 = time.time(); sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); print('frame', f, round(time.time()-t0, 1), flush=True)
