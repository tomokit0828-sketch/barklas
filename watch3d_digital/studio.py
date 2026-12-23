# build_digital.py から読み込まれる: 白背景スタジオと、参考写真に合わせたカメラ
import json
w = bpy.data.worlds.new('Studio'); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; K = nt.links.new
out = N_('ShaderNodeOutputWorld'); mix = N_('ShaderNodeMixShader'); lp_ = N_('ShaderNodeLightPath'); b1 = N_('ShaderNodeBackground'); b2 = N_('ShaderNodeBackground')
b2.inputs[0].default_value = (1, 1, 1, 1); b1.inputs[0].default_value = (.10, .08, .095, 1)
K(lp_.outputs['Is Camera Ray'], mix.inputs[0]); K(b1.outputs[0], mix.inputs[1]); K(b2.outputs[0], mix.inputs[2]); K(mix.outputs[0], out.inputs[0])
def area(name, loc, size, power, tgt=(0, 0, 0)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power
    o = bpy.data.objects.new(name, l); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
area('Key', (-120, 90, 120), (85, 120), 420000); area('Right', (150, 40, 90), (60, 130), 150000); area('Top', (10, 170, 110), (170, 55), 170000); area('Low', (20, -165, 30), (190, 40), 60000)
ex = bpy.data.collections.new('NoLightReflection'); ex.objects.link(crystal); ex.collection_objects[0].light_linking.link_state = 'EXCLUDE'      # 風防の四角い映り込みを避ける
for n_ in ('Key', 'Right', 'Low', 'Top'): bpy.data.objects[n_].light_linking.receiver_collection = ex
inc = bpy.data.collections.new('CrystalOnly'); inc.objects.link(crystal); area('Glint', (-150, 120, 150), (60, 10), 22000).data.energy = 22000; bpy.data.objects['Glint'].light_linking.receiver_collection = inc
crystal.visible_shadow = False
if os.path.exists(P_('cameras.json')):
    for name, c in json.load(open(P_('cameras.json'))).items():
        cd = bpy.data.cameras.new(name); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = c['f']*24; cd.clip_end = 5000
        o = bpy.data.objects.new(name, cd); scene.collection.objects.link(o); o.matrix_world = Matrix(c['m']); scene.camera = scene.camera or o
def cam(name, loc, tgt, lens=70):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.clip_end = 5000; o = bpy.data.objects.new(name, cd); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt)-o.location).to_track_quat('-Z', 'Y').to_euler(); scene.camera = scene.camera or o
cam('Side', (185, -110, 50), (0, 0, -23), 75); cam('Back', (110, 130, -125), (0, 0, -24), 62)
r = scene.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1200, 1500; scene.cycles.samples = 128; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'Standard'; scene.cycles.max_bounces = 12; scene.cycles.transmission_bounces = 12; scene.unit_settings.scale_length = .001; scene.unit_settings.length_unit = 'MILLIMETERS'
