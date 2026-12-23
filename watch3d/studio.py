# build_watch.py から読み込まれる: 白背景スタジオと、参考写真3枚に合わせたカメラ
import json
w = bpy.data.worlds.new('Studio'); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; K = nt.links.new
out = N_('ShaderNodeOutputWorld'); mix = N_('ShaderNodeMixShader'); lp = N_('ShaderNodeLightPath'); b1 = N_('ShaderNodeBackground'); b2 = N_('ShaderNodeBackground')
b2.inputs[0].default_value = (1, 1, 1, 1)
tc = N_('ShaderNodeTexCoord'); sp = N_('ShaderNodeSeparateXYZ'); cr_ = N_('ShaderNodeValToRGB'); mp = N_('ShaderNodeMapRange')
mp.inputs[1].default_value = -1; K(tc.outputs['Generated'], sp.inputs[0]); K(sp.outputs['Z'], mp.inputs[0]); K(mp.outputs[0], cr_.inputs[0]); K(cr_.outputs[0], b1.inputs[0])
e = cr_.color_ramp.elements; e[0].color = (.55, .57, .62, 1); e[1].color = (.62, .65, .72, 1)
for p, v in ((.28, .10), (.42, .24), (.52, .05), (.64, .03), (.78, .10), (.90, .30)): x = e.new(p); x.color = (v, v, v*1.05, 1)
K(lp.outputs['Is Camera Ray'], mix.inputs[0]); K(b1.outputs[0], mix.inputs[1]); K(b2.outputs[0], mix.inputs[2]); K(mix.outputs[0], out.inputs[0])
def area(name, loc, size, power, tgt=(0, 0, -5)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power
    o = bpy.data.objects.new(name, l); scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; return o
# 写真の光に合わせる: 左上から主光 / 6時側は水平線近くが明るい / 文字盤直下と右側面は暗く落とす
area('Key', (-130, 95, 95), (90, 120), 330000); area('Upper', (-85, 178, 60), (130, 70), 190000)
area('Low', (0, -175, -68), (230, 85), 95000, (0, -20, -12)); area('Rim', (170, 90, 20), (20, 110), 14000)
area('DialLight', (-45, 70, 190), (45, 45), 240000)
# 風防への四角い映り込みを避ける (照明リンク) + ガラスの影を落とさない
ex = bpy.data.collections.new('NoLightReflection'); ex.objects.link(crystal); ex.collection_objects[0].light_linking.link_state = 'EXCLUDE'
for o in scene.collection.objects:
    if o.type == 'LIGHT': o.light_linking.receiver_collection = ex
exd = bpy.data.collections.new('NoKeyOnDial'); exd.objects.link(crystal)      # 文字盤まわりは主光源を外して白飛びを防ぐ
for o in col.objects:
    if o.name == 'Dial' or o.name.startswith(('Hand_', 'Mode_')): exd.objects.link(o)
for c in exd.collection_objects: c.light_linking.link_state = 'EXCLUDE'
for n in ('Key', 'Upper'): bpy.data.objects[n].light_linking.receiver_collection = exd
inc = bpy.data.collections.new('DialOnly')
for o in col.objects:
    if o.name == 'Dial' or o.name.startswith(('Hand_', 'Mode_')): inc.objects.link(o)
bpy.data.objects['DialLight'].light_linking.receiver_collection = inc
# 風防だけに映る細い光 (写真2枚目の右端 / 3枚目の左上の映り込み)
inc2 = bpy.data.collections.new('CrystalOnly'); inc2.objects.link(crystal)
area('Glint_L', (-150, 108, 168), (42, 11), 17000); area('Glint_R', (197, 6, 148), (85, 13), 30000)
for n in ('Glint_L', 'Glint_R'): bpy.data.objects[n].light_linking.receiver_collection = inc2
crystal.visible_shadow = False
cams = os.path.join(HERE, 'cameras.json')
if os.path.exists(cams):
    for name, c in json.load(open(cams)).items():
        cd = bpy.data.cameras.new(name); cd.sensor_width = 36; cd.lens = c['f']*36; cd.clip_end = 5000
        o = bpy.data.objects.new(name, cd); scene.collection.objects.link(o); o.matrix_world = Matrix(c['m']); scene.camera = scene.camera or o
cd = bpy.data.cameras.new('Back'); cd.lens = 70; cd.clip_end = 5000; o = bpy.data.objects.new('Back', cd); scene.collection.objects.link(o)
o.location = (120, 150, -110); o.rotation_euler = (Vector((0, 2, -27))-o.location).to_track_quat('-Z', 'Y').to_euler()
r = scene.render; r.engine = 'CYCLES'; r.resolution_x = r.resolution_y = 1200; scene.cycles.samples = 160; scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'Standard'; scene.cycles.max_bounces = 10; scene.unit_settings.scale_length = .001; scene.unit_settings.length_unit = 'MILLIMETERS'
