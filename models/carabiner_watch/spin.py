"""Seamless turntable on black. Usage: python spin.py FILE.blend OUT_DIR TOTAL SIZE SAMPLES THREADS frame [frame ...]"""
import bpy, sys, math, os, time
from mathutils import Matrix, Vector
blend, out, total, size, spp, th = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]); frames = [int(f) for f in sys.argv[7:]]
bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.context.scene; r = sc.render
root = bpy.data.objects['CarabinerWatch']
# black backdrop; narrow light strips that only the metal sees
t = sc.world.node_tree
for n in t.nodes:
    if n.type == 'BACKGROUND':
        if n.inputs[0].is_linked: n.inputs[1].default_value = 2.3
        else: n.inputs[0].default_value = (0, 0, 0, 1)
    if n.type == 'VECT_ROTATE' or n.type == 'VECTOR_ROTATE': n.inputs['Angle'].default_value = math.radians(18)
    if n.type == 'VALTORGB':
        el = n.color_ramp.elements
        while len(el) > 1: el.remove(el[-1])
        S = [(0, .02), (.07, .05), (.1, 1), (.17, 1), (.2, .05), (.32, .03), (.35, .7), (.38, .7), (.41, .1), (.5, .2), (.6, .07), (.64, 1), (.71, 1), (.74, .03), (.88, .04), (.91, .9), (.95, .9), (1, .02)]
        for i, (p, v) in enumerate(S):
            e = el[0] if i == 0 else el.new(p); e.position = p; e.color = (v*.94, v*.96, v, 1)
for o in sc.objects:
    if o.type == 'LIGHT':
        if o.name.endswith('Back'): o.hide_render = True
        else: o.data.energy *= .55
b = next(n for n in bpy.data.materials['LCD_Lime'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Strength'].default_value = .55
c = bpy.data.cameras.new('Spin'); c.lens = 105; c.clip_end = 5000; cam = bpy.data.objects.new('Spin', c); sc.collection.objects.link(cam)
cam.location = (0, 45, 330); cam.rotation_euler = (-math.atan2(45, 330), 0, 0); sc.camera = cam
r.resolution_x = r.resolution_y = size; r.resolution_percentage = 100; r.threads_mode = 'FIXED'; r.threads = th; r.use_persistent_data = True
sc.cycles.samples = spp; sc.cycles.use_adaptive_sampling = True; sc.cycles.max_bounces = 5; sc.cycles.caustics_reflective = False
for f in frames:
    p = f'{out}/{f:04d}.png'
    if os.path.exists(p): continue
    a = 2*math.pi*f/total; t0 = time.time()
    root.matrix_world = Matrix.Rotation(math.radians(7)*math.sin(a), 4, 'X') @ Matrix.Rotation(a, 4, 'Y')
    r.filepath = p; bpy.ops.render.render(write_still=True); print('frame', f, round(time.time()-t0, 1), flush=True)
