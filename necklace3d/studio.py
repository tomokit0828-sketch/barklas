# build_necklace.py から読み込まれる: 白背景スタジオと、参考写真に合わせたカメラ
w = bpy.data.worlds.new('Studio'); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; K = nt.links.new
out = N_('ShaderNodeOutputWorld'); mix = N_('ShaderNodeMixShader'); lp_ = N_('ShaderNodeLightPath'); b1 = N_('ShaderNodeBackground'); b2 = N_('ShaderNodeBackground')
b2.inputs[0].default_value = (1, 1, 1, 1); b1.inputs[0].default_value = (.30, .31, .33, 1)
K(lp_.outputs['Is Camera Ray'], mix.inputs[0]); K(b1.outputs[0], mix.inputs[1]); K(b2.outputs[0], mix.inputs[2]); K(mix.outputs[0], out.inputs[0])
def area(name, loc, size, power, tgt=(0, 0, 0)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power
    o = bpy.data.objects.new(name, l); scene.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
area('Key', (-170, 40, 290), (170, 170), 760000, (0, 50, 0)); area('Right', (240, 60, 130), (70, 200), 260000, (0, 50, 0)); area('Low', (0, -230, 90), (220, 50), 160000)
crystal.visible_shadow = False; ex = bpy.data.collections.new('NoLightReflection'); ex.objects.link(crystal); ex.collection_objects[0].light_linking.link_state = 'EXCLUDE'      # ガラスに照明が四角く映り込むのを避ける
for n_ in ('Key', 'Right', 'Low'): bpy.data.objects[n_].light_linking.receiver_collection = ex
from mathutils import Matrix
def cam(name, loc, tgt, lens):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.clip_end = 5000; o = bpy.data.objects.new(name, cd); scene.collection.objects.link(o); o.location = loc
    b_ = (Vector(loc)-Vector(tgt)).normalized(); x_ = Vector((0, 1, 0)).cross(b_).normalized(); o.rotation_euler = Matrix((x_, b_.cross(x_), b_)).transposed().to_euler(); scene.camera = scene.camera or o
e_ = EL; c_ = Vector(((540-CX)*PXMM, (CY-714.5)*PXMM, 0)); cam('Photo', c_+900*Vector((0, -math.sin(e_), math.cos(e_))), c_, 24*900/(1429*PXMM))
cam('Close', (-55, -75, 170), (0, 4, -3), 62); cam('Angle', (260, -40, 420), (0, 74, -5), 50); cam('Back', (-190, 90, -450), (0, 74, -5), 50)
r = scene.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1080, 1429; scene.cycles.samples = 64; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'Standard'; scene.cycles.max_bounces = 10; scene.unit_settings.scale_length = .001; scene.unit_settings.length_unit = 'MILLIMETERS'
