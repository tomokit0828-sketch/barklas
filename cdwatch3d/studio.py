# build_cdwatch.py から読み込まれる: 暗闇の背景。金属には textures.py の studio_env (面光源と暗い地平線) を映す
w = bpy.data.worlds.new('Studio'); scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N_ = nt.nodes.new; K = nt.links.new
out = N_('ShaderNodeOutputWorld'); m1 = N_('ShaderNodeMixShader'); m2 = N_('ShaderNodeMixShader'); lp = N_('ShaderNodeLightPath'); bg = [N_('ShaderNodeBackground') for _ in range(3)]
bg[1].inputs[0].default_value = (.0022, .0026, .0045, 1); bg[0].inputs[0].default_value = (.13, .145, .19, 1)
im = bpy.data.images.new('Studio_Env', ENV.shape[1], ENV.shape[0], float_buffer=True, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.dstack([ENV, np.ones(ENV.shape[:2])])[::-1, ::-1].astype('float32').ravel()); im.pack()
et = N_('ShaderNodeTexEnvironment'); et.image = im; tc = N_('ShaderNodeTexCoord'); mp = N_('ShaderNodeMapping'); K(tc.outputs['Generated'], mp.inputs[0]); K(mp.outputs[0], et.inputs[0]); K(et.outputs[0], bg[2].inputs[0])
K(lp.outputs['Is Glossy Ray'], m1.inputs[0]); K(bg[0].outputs[0], m1.inputs[1]); K(bg[2].outputs[0], m1.inputs[2]); K(lp.outputs['Is Camera Ray'], m2.inputs[0]); K(m1.outputs[0], m2.inputs[1]); K(bg[1].outputs[0], m2.inputs[2]); K(m2.outputs[0], out.inputs[0])
l = bpy.data.lights.new('Sun', 'SUN'); l.energy = 2.3; l.angle = .16; o = bpy.data.objects.new('Sun', l); scene.collection.objects.link(o); o.rotation_euler = (-Vector((-.55, .35, -1))).to_track_quat('Z', 'Y').to_euler(); o.rotation_euler = Vector((-.45, .5, 1)).to_track_quat('Z', 'Y').to_euler()
def camera(name, M, f_px=None, w_=1308, h_=736, lens=50):
    cd = bpy.data.cameras.new(name); cd.clip_end = 5000; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = f_px/w_*36 if f_px else lens; o = bpy.data.objects.new(name, cd); scene.collection.objects.link(o); o.matrix_world = M; scene.camera = scene.camera or o; return o
Rm = Matrix(CR.tolist()).transposed().to_4x4(); camera('Illust', Matrix.Translation(CC.tolist())@Rm, CF)
def look(name, loc, tgt, lens, up=(0, 0, 1)): b_ = (Vector(loc)-Vector(tgt)).normalized(); x_ = Vector(up).cross(b_).normalized(); camera(name, Matrix.Translation(loc)@Matrix((x_, b_.cross(x_), b_)).transposed().to_4x4(), lens=lens)
look('Front', (-95, -190, 150), (0, 0, -26), 50); look('Back', (150, 190, 90), (0, 0, -28), 48); look('Top', (0, -30, 260), (0, 0, 0), 70, (0, 1, 0))
r = scene.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1308, 736; scene.cycles.samples = 48; scene.cycles.use_denoising = True; scene.view_settings.view_transform = 'Standard'; scene.cycles.max_bounces = 8; scene.unit_settings.scale_length = .001; scene.unit_settings.length_unit = 'MILLIMETERS'

# 黒い輪郭線 (Freestyle): レンダープロパティの Freestyle を入れるとアニメ調になる
r.use_freestyle = False; r.line_thickness_mode = 'ABSOLUTE'; r.line_thickness = 1.1; fs = bpy.context.view_layer.freestyle_settings; fs.crease_angle = math.radians(128); ls = fs.linesets[0] if fs.linesets else fs.linesets.new('Line'); ls.select_silhouette = ls.select_border = ls.select_crease = True
ls.linestyle = ls.linestyle or bpy.data.linestyles.new('Line'); ls.linestyle.color = (.012, .01, .025); ls.linestyle.thickness = 1.5

# 強い光のにじみ (Bloom) と、十字の光条 (Streaks)
ng = bpy.data.node_groups.new('Glare', 'CompositorNodeTree'); ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); rl = ng.nodes.new('CompositorNodeRLayers'); go = ng.nodes.new('NodeGroupOutput'); prev = rl.outputs['Image']
for ty, kv in (('Bloom', dict(Threshold=1.6, Strength=.30, Size=.55, Maximum=9)), ('Streaks', dict(Threshold=5.2, Strength=.16, Streaks=4, Iterations=3, Fade=.87, Maximum=12) | {'Streaks Angle': .5, 'Color Modulation': .12})):
    g_ = ng.nodes.new('CompositorNodeGlare'); g_.inputs['Type'].default_value = ty; g_.inputs['Quality'].default_value = 'High'
    for k_, v_ in kv.items(): g_.inputs[k_].default_value = v_
    ng.links.new(prev, g_.inputs['Image']); prev = g_.outputs['Image']
ng.links.new(prev, go.inputs[0]); scene.compositing_node_group = ng; r.use_compositing = True
