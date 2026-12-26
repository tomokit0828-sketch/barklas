"""katana.glb -> katana.blend  (pip install bpy==5.2.6, or: blender -b -P build_blend.py)

Real scale (打刀 = 1.14 m). One empty, CTRL_可変刀, carries three controls: 形態 (menu of 180), 変形 (0-1) and 砲 (0-1, twin barrels, any form).
Every moving part follows them through one Action constraint, and the small plates of the skin through shape keys, so no Python runs inside the .blend.
"""
import bpy, bmesh, json, math, os, struct, sys, tempfile
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC, OUT = os.path.join(HERE, '..', 'katana.glb'), os.path.join(HERE, 'katana.blend')
SCALE, FPS, N, BLOCK = .1, 30, 40, 44      # each form owns N sampled frames of a BLOCK-frame slice
FORMS = json.load(open(os.path.join(HERE, 'forms.json'), encoding='utf8'))   # [{id, role, name, note}], 打刀 first

# ---------- read the GLB ----------
raw = open(SRC, 'rb').read()
jl = struct.unpack_from('<I', raw, 12)[0]
G, BIN = json.loads(raw[20:20 + jl]), raw[28 + jl:]
TYPES = {5126: '<f4', 5125: '<u4', 5123: '<u2'}
def acc(i):
    a = G['accessors'][i]; v = G['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    return np.frombuffer(BIN, TYPES[a['componentType']], a['count'] * k, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, k)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # Y-up -> Z-up
def trs(t, r, sc=(1, 1, 1)):
    m = C @ Matrix.LocRotScale(Vector([float(x) for x in t]), Quaternion([float(x) for x in (r[3], r[0], r[1], r[2])]), Vector([float(x) for x in sc])) @ C.inverted()
    m.translation *= SCALE
    return m

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
scene.unit_settings.system = 'METRIC'; scene.unit_settings.length_unit = 'CENTIMETERS'
def coll(n): c = bpy.data.collections.new(n); scene.collection.children.link(c); return c
SWORD, STUDIO = coll('可変刀'), coll('スタジオ')

# ---------- materials ----------
tmp = tempfile.mkdtemp()
def image(tex, name, data):
    im = G['images'][G['textures'][tex['index']]['source']]; v = G['bufferViews'][im['bufferView']]
    p = os.path.join(tmp, name + '.png'); open(p, 'wb').write(BIN[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
    i = bpy.data.images.load(p); i.name = name; i.pack(); i.filepath = ''
    if data: i.colorspace_settings.name = 'Non-Color'
    return i
def make_mat(name, color, metal, rough, coat=0, wear=None, vary=.08, edge=.0004, emit=None, smudge=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.diffuse_color = (*color, 1); m.metallic = metal; m.roughness = rough
    t = m.node_tree; L = t.links.new; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); I = b.inputs
    def nd(kind, x, y, **kw):
        n = t.nodes.new('ShaderNode' + kind); n.location = (x, y)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    I['Base Color'].default_value = (*color, 1); I['Metallic'].default_value = metal; I['Roughness'].default_value = rough
    if coat: I['Coat Weight'].default_value = coat; I['Coat Roughness'].default_value = .12
    if emit: I['Emission Color'].default_value = (*emit, 1); I['Emission Strength'].default_value = 1
    if emit:                                      # light sits inside the lens: the middle runs hotter than the rim
        lw = nd('LayerWeight', -700, 700); lw.inputs['Blend'].default_value = .5; cr = nd('ValToRGB', -480, 700); e = cr.color_ramp.elements
        e[0].color = (emit[0], emit[1] * 1.5, emit[2], 1); e[1].color = (emit[0] * .4, emit[1] * .4, emit[2] * .5, 1); L(lw.outputs['Facing'], cr.inputs[0]); L(cr.outputs[0], I['Emission Color'])
    co = nd('TexCoord', -1100, 0)
    if vary:                                      # fine brushed streaks along the sword
        mp = nd('Mapping', -900, -200); mp.inputs['Scale'].default_value = (18, 260, 260); L(co.outputs['Object'], mp.inputs[0])
        nz = nd('TexNoise', -700, -200); nz.inputs['Scale'].default_value = 1; nz.inputs['Detail'].default_value = 5; L(mp.outputs[0], nz.inputs['Vector'])
        mr = nd('MapRange', -480, -200); mr.inputs['To Min'].default_value = rough - vary; mr.inputs['To Max'].default_value = rough + vary; mr.inputs['From Min'].default_value = .3; mr.inputs['From Max'].default_value = .7
        L(nz.outputs[0], mr.inputs['Value']); L(mr.outputs[0], I['Roughness'])
        if smudge:                                # handling marks: broad soft patches, duller where touched
            n3 = nd('TexNoise', -700, -360); n3.inputs['Scale'].default_value = 38; n3.inputs['Detail'].default_value = 3; n3.inputs['Distortion'].default_value = .6; L(co.outputs['Object'], n3.inputs['Vector'])
            r3 = nd('MapRange', -480, -380); r3.inputs['From Min'].default_value = .48; r3.inputs['From Max'].default_value = .72; r3.inputs['To Max'].default_value = smudge; L(n3.outputs[0], r3.inputs['Value'])
            ad = nd('Math', -260, -260, operation='ADD'); L(mr.outputs[0], ad.inputs[0]); L(r3.outputs[0], ad.inputs[1]); L(ad.outputs[0], I['Roughness'])
    nrm = None
    if edge:                                      # Cycles rounds every hard edge at render time
        bv = nd('Bevel', -700, -520, samples=6); bv.inputs['Radius'].default_value = edge; nrm = bv.outputs[0]
    if nrm: L(nrm, I['Normal'])
    if wear:                                      # bright worn edges: bevelled normal vs true normal
        ge = nd('NewGeometry', -900, 300); wb = nd('Bevel', -900, 460, samples=6); wb.inputs['Radius'].default_value = .0009
        dp = nd('VectorMath', -700, 380, operation='DOT_PRODUCT'); L(ge.outputs['Normal'], dp.inputs[0]); L(wb.outputs[0], dp.inputs[1])
        n2 = nd('TexNoise', -700, 200); n2.inputs['Scale'].default_value = 90; L(co.outputs['Object'], n2.inputs['Vector'])
        r1 = nd('MapRange', -500, 380); r1.inputs['From Min'].default_value = .985; r1.inputs['From Max'].default_value = .86; L(dp.outputs['Value'], r1.inputs['Value'])
        r2 = nd('MapRange', -500, 200); r2.inputs['From Min'].default_value = .42; r2.inputs['From Max'].default_value = .6; L(n2.outputs[0], r2.inputs['Value'])
        mu = nd('Math', -330, 300, operation='MULTIPLY'); L(r1.outputs[0], mu.inputs[0]); L(r2.outputs[0], mu.inputs[1])
        mx = nd('MixRGB', -180, 260); mx.inputs[1].default_value = (*color, 1); mx.inputs[2].default_value = (*wear, 1); L(mu.outputs[0], mx.inputs[0]); L(mx.outputs[0], I['Base Color'])
    return m, t, b, nd, L
# real finishes, all black-iron in hue; parts separate by tone and polish
MATS = {
    'graphite': make_mat('黒染め鍛鋼', (.07, .076, .088), 1, .34, wear=(.5, .53, .57), vary=.08, smudge=.16)[0],
    'black': make_mat('黒錆_四三酸化鉄', (.014, .0155, .019), 1, .28, wear=(.3, .32, .35), vary=.06, smudge=.14)[0],
    'steel': make_mat('硬質クロム', (.54, .56, .59), 1, .08, vary=.03, smudge=.07)[0],
    'white': make_mat('黒クロム鍍金', (.105, .115, .135), 1, .1, vary=.03, smudge=.09)[0],
    'red': make_mat('焼戻し青鋼', (.024, .031, .048), 1, .17, wear=(.3, .33, .38), vary=.04, smudge=.1)[0],
    'copper': make_mat('梨地ニッケル', (.2, .22, .25), 1, .3, vary=.07, smudge=.08)[0],
    'lacquer': make_mat('黒漆_外殻', (.0022, .0026, .0034), 0, .16, coat=1, vary=.02, edge=0, smudge=.05)[0],
    'onyx': make_mat('黒球_硝子', (.0012, .0012, .0015), 0, .03, coat=1, vary=0, edge=0)[0],
    'hilt': make_mat('柄_黒樹脂', (.0085, .009, .0105), 0, .36, coat=.25, vary=.03, smudge=.14)[0],
    'glow': make_mat('炉心_青', (0, 0, .015), 0, .4, vary=0, edge=0, emit=(.0, .11, 1))[0],
    'laser': make_mat('光刃_青', (0, .001, .02), 0, .3, vary=0, edge=0, emit=(.012, .17, 1))[0],
    'plate': make_mat('微鱗_黒鉄', (.034, .038, .046), 1, .24, vary=.05, edge=0)[0],
    'spark': make_mat('鱗下_青', (0, .001, .02), 0, .4, vary=0, edge=0, emit=(.004, .14, 1))[0],
    'beam': make_mat('光刃_縁', (0, .001, .02), 0, .3, vary=0, edge=0, emit=(.012, .2, 1))[0],
    'veil': make_mat('光刃_面', (0, .001, .01), 0, .3, vary=0, edge=0, emit=(.004, .08, 1))[0],
    'hot': make_mat('芯刃_青', (0, .001, .02), 0, .4, vary=0, edge=0, emit=(.012, .2, 1))[0],
}
for k, power, alpha in (('beam', 9, 1), ('veil', 1.1, .45)): q = next(n for n in MATS[k].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs; q['Emission Strength'].default_value = power; q['Alpha'].default_value = alpha
m, t, b, nd, L = make_mat('刀身', (.2, .2, .22), 1, .3, vary=0, edge=.00012)
pbr = next(x for x in G['materials'] if x['name'] == 'blade')['pbrMetallicRoughness']
ic, ir = nd('TexImage', -700, 300), nd('TexImage', -700, 0); ic.image = image(pbr['baseColorTexture'], 'hamon_color', False); ir.image = image(pbr['metallicRoughnessTexture'], 'hamon_rough', True)
L(ic.outputs[0], b.inputs['Base Color']); sp = nd('SeparateColor', -400, 0); L(ir.outputs[0], sp.inputs[0]); mg = nd('Math', -220, 0, operation='MULTIPLY'); mg.inputs[1].default_value = .55; L(sp.outputs['Green'], mg.inputs[0]); L(mg.outputs[0], b.inputs['Roughness'])
MATS['blade'] = m

# ---------- meshes: one object per moving part ----------
nodes = G['nodes']; parent = {c: i for i, n in enumerate(nodes) for c in n.get('children', [])}
rootI = next(i for i, n in enumerate(nodes) if n.get('name') == 'Katana')
ctrl = bpy.data.objects.new('CTRL_可変刀', None); ctrl.empty_display_type = 'PLAIN_AXES'; ctrl.empty_display_size = .06; SWORD.objects.link(ctrl)
SHARP = {'blade': .17, 'white': .15}
def build(i):
    n = nodes[i]; name = n['name']; bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); used = []
    for c in n.get('children', []):
        if 'mesh' not in nodes[c] or nodes[c]['name'].startswith('Skin_'): continue
        for pr in G['meshes'][nodes[c]['mesh']]['primitives']:
            mn = G['materials'][pr['material']]['name']; used.append(mn); P, U = acc(pr['attributes']['POSITION']), acc(pr['attributes']['TEXCOORD_0'])
            idx = acc(pr['indices']).ravel() if 'indices' in pr else np.arange(len(P)); vs = {}
            for f in idx.reshape(-1, 3):
                tri = []
                for k in f:                       # weld inside one material only
                    key = tuple(np.round(P[k], 5).tolist())
                    if key not in vs: vs[key] = bm.verts.new((key[0] * SCALE, -key[2] * SCALE, key[1] * SCALE))
                    tri.append(vs[key])
                if len(set(tri)) < 3: continue
                try: fa = bm.faces.new(tri)
                except ValueError: continue
                fa.material_index = len(used) - 1; fa.smooth = True
                for lp, k in zip(fa.loops, f): lp[uvl].uv = (float(U[k][0]), 1 - float(U[k][1]))
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(.15), use_dissolve_boundaries=False, verts=bm.verts, edges=bm.edges, delimit={'MATERIAL', 'UV'})
    bmesh.ops.join_triangles(bm, faces=[f for f in bm.faces if len(f.verts) == 3], angle_face_threshold=.12, angle_shape_threshold=.8, cmp_uvs=True)
    for e in bm.edges:
        lim = min(SHARP.get(used[f.material_index], .5) for f in e.link_faces) if e.link_faces else 0
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(9) < lim
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for u in used: me.materials.append(MATS[u])
    ob = bpy.data.objects.new(name, me); SWORD.objects.link(ob); return ob
def skin(i):                                      # one patch of plates: three poses as shape keys
    n = nodes[i]; pr = G['meshes'][n['mesh']]['primitives'][0]; Z = lambda a: np.c_[a[:, 0], -a[:, 2], a[:, 1]] * SCALE
    P, U, I = Z(acc(pr['attributes']['POSITION'])), acc(pr['attributes']['TEXCOORD_0']), acc(pr['indices']).ravel(); me = bpy.data.meshes.new(n['name']); me.from_pydata(P.tolist(), [], I.reshape(-1, 3).tolist())
    me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.c_[U[I][:, 0], 1 - U[I][:, 1]].astype(np.float32).ravel()); me.materials.append(MATS[G['materials'][pr['material']]['name']])
    ob = bpy.data.objects.new(n['name'], me); SWORD.objects.link(ob); ob.shape_key_add(name='閉')
    for k, t in enumerate(pr['targets']): kb = ob.shape_key_add(name=('解錠', '滑走', '起立')[k], from_mix=False); kb.data.foreach_set('co', (P + Z(acc(t['POSITION']))).astype(np.float32).ravel())
    return ob
objs, rest, SKIN = {}, {}, {}
def walk(i, par):
    for c in nodes[i].get('children', []):
        n = nodes[c]
        if 'mesh' in n:
            if n['name'].startswith('Skin_'): SKIN[c] = skin(c); SKIN[c].parent = par
            continue
        if n['name'].startswith(('GlowProbe', 'Probe_')): ob = bpy.data.objects.new(n['name'], None); ob.empty_display_size = .001; ob.hide_render = True; SWORD.objects.link(ob)
        else: ob = build(c)
        rest[c] = trs(n.get('translation', (0, 0, 0)), n.get('rotation', (0, 0, 0, 1)), n.get('scale', (1, 1, 1)))
        # rest pose lives in the parent inverse, so location/rotation read zero in 打刀
        ob.parent = par; ob.matrix_parent_inverse = rest[c]; objs[c] = ob; walk(c, ob)
walk(rootI, ctrl)

# ---------- rig: 形態 + 変形 -> one Action constraint per part ----------
ctrl['形態'] = 1; ctrl['変形'] = 0.0; ctrl['砲'] = 0.0
ctrl.id_properties_ui('砲').update(min=0, max=1, soft_min=0, soft_max=1, default=0, description='重力砲の展開。どの形態でも使える')
ctrl.id_properties_ui('形態').update(min=1, max=len(FORMS), default=1, description='変形先の形態', items=[(f['id'], f"{i + 1:03d} {f['name']}", f['note'], '', i + 1) for i, f in enumerate(FORMS)])
ctrl.id_properties_ui('変形').update(min=0, max=1, soft_min=0, soft_max=1, default=0, description='0 = 打刀、1 = 選んだ形態')
END = BLOCK * (len(FORMS) - 2) + N
def drive(fc, expr, *vs):
    d = fc.driver; d.type = 'SCRIPTED'
    for name, prop in vs:
        v = d.variables.new(); v.name = name
        if isinstance(prop, tuple): v.type = 'TRANSFORMS'; t = v.targets[0]; t.id = bpy.data.objects[prop[0]]; t.transform_type = 'LOC_' + prop[1]; t.transform_space = 'LOCAL_SPACE'
        else: v.targets[0].id = ctrl; v.targets[0].data_path = f'["{prop}"]'
    d.expression = expr
# Probe_state carries what the form itself does: x its own barrels, y the front shells and the sphere, z the rear shells (0.1 = fully)
STATE = [('o', ('Probe_state', 'X')), ('u', ('Probe_state', 'Z')), ('w', ('Probe_state', 'Y'))]
def shell_driver(ob):       # the shells open for a change as well as for the barrels: take off what the change has already opened
    return 'min(g,.35)*(1-10*o)*(1' + ('+10*w)' if ob.name.startswith('CoverRear') else '-10*u)')
anims = {a['name']: a for a in G['animations']}
OWN = {f['id'] for f in FORMS[1:] if any(nodes[c['target']['node']]['name'] == 'Barrel_L' for c in anims[f['id']]['channels'])}      # these open the barrels themselves
chan = {i: [] for i in objs}; gunrows = {i: [] for i in objs}; CHECK = {}                    # node -> [(frame, loc, euler, scale)]
for k, form in enumerate(FORMS[1:] + [{'id': 'zgun'}]):
    gun = form['id'] == 'zgun'
    an, tracks = anims[form['id']], {}
    for ch in an['channels']:
        sm = an['samplers'][ch['sampler']]; tracks.setdefault(ch['target']['node'], {})[ch['target']['path']] = (acc(sm['input']).ravel(), acc(sm['output']))
    for i in objs:
        n, tr, inv = nodes[i], tracks.get(i, {}), rest[i].inverted()
        if not tr:                                # still in this form
            (gunrows if gun else chan)[i] += [(f if gun else k * BLOCK + f, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1) for f in (0, N)]
            for f in (23, N): CHECK.setdefault(('砲' if gun else k + 2, f), {})[i] = rest[i]
            continue
        def at(path, x, dv):
            if path not in tr: return np.array(dv, float)
            T, V = tr[path]; x *= T[-1]; j = min(max(int(np.searchsorted(T, x, 'right')) - 1, 0), len(T) - 2); a = float((x - T[j]) / (T[j + 1] - T[j])); p, q = V[j].astype(float), V[j + 1].astype(float)
            if path == 'rotation' and p @ q < 0: q = -q
            r = p + (q - p) * a; return r / np.linalg.norm(r) if path == 'rotation' else r
        for f in range(N + 1):
            pose = trs(at('translation', f / N, n.get('translation', (0, 0, 0))), at('rotation', f / N, n.get('rotation', (0, 0, 0, 1))), at('scale', f / N, n.get('scale', (1, 1, 1))))
            loc, rot, sc = (inv @ pose).decompose()
            (gunrows if gun else chan)[i].append((f if gun else k * BLOCK + f, *loc, *rot, *sc))
            if f in (23, N): CHECK.setdefault(('砲' if gun else k + 2, f), {})[i] = pose
for rows in chan.values():       # hold both ends of every slice for a frame, so that rounding cannot run into the next form
    for w in [x for x in rows if x[0] % BLOCK == N]: rows.append((w[0] + 1, *w[1:]))
    for w in [x for x in rows if x[0] % BLOCK == 0 and x[0]]: rows.append((w[0] - 1, *w[1:]))
    rows.sort(key=lambda x: x[0])
def turns(rows, order):            # quaternions -> the Euler angles of one order, without jumps; and the fastest turn in one frame
    out, prev, fast, last = [], Euler((0, 0, 0), order), 0., None
    for w in rows:
        if last is None or w[0] - last > 1.5 and w[0] // BLOCK != last // BLOCK: prev = Euler((0, 0, 0), order); last = None
        e = Quaternion(w[4:8]).to_euler(order, prev)
        if last is not None: fast = max(fast, max(abs(a - b) for a, b in zip(e, prev)) / (w[0] - last))
        out.append((*w[:4], *e, *w[8:])); prev = e; last = w[0]
    return fast, out
for i, ob in objs.items():         # the cable links turn in every direction: give each the order that stays clear of its poles
    best = min((turns(chan[i] + [(w[0] + 1e6, *w[1:]) for w in gunrows[i]], o)[0], n, o) for n, o in enumerate(('XYZ', 'YZX', 'ZXY', 'XZY', 'YXZ', 'ZYX') if ob.name.startswith('Cable') else ('XYZ',)))[2]
    ob.rotation_mode = best; chan[i] = turns(chan[i], best)[1]; gunrows[i] = turns(gunrows[i], best)[1]
PATHS = [('location', j) for j in range(3)] + [('rotation_euler', j) for j in range(3)] + [('scale', j) for j in range(3)]
def thin(x, y, eps):       # drop the keys that the straight line between their neighbours gives anyway
    keep = np.zeros(len(x), bool); keep[[0, -1]] = True; todo = [(0, len(x) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = np.abs(y[a + 1:b] - np.interp(x[a + 1:b], (x[a], x[b]), (y[a], y[b]))); m = int(d.argmax())
        if d[m] > eps: m += a + 1; keep[m] = True; todo += [(a, m), (m, b)]
    return keep
for i, rows, gun in [(i, w, False) for i, w in chan.items()] + [(i, w, True) for i, w in gunrows.items()]:
    A, ob = np.array(rows), objs[i]; used = [j for j in range(9) if np.ptp(A[:, j + 1]) > 1e-6]
    if not used: continue
    act = bpy.data.actions.new(('砲_' if gun else '変形_') + ob.name); act.use_fake_user = True; slot = act.slots.new('OBJECT', ob.name); bag = act.layers.new('Layer').strips.new(type='KEYFRAME').channelbag(slot, ensure=True)
    for j in used:
        fc = bag.fcurves.new(PATHS[j][0], index=PATHS[j][1]); Q = A[thin(A[:, 0], A[:, j + 1], 2e-6 if j < 3 else 1e-5)]; fc.keyframe_points.add(len(Q)); co = np.empty(len(Q) * 2); co[0::2] = Q[:, 0]; co[1::2] = Q[:, j + 1]
        fc.keyframe_points.foreach_set('co', co); fc.keyframe_points.foreach_set('interpolation', np.ones(len(Q), np.int32)); fc.update()
    c = ob.constraints.new('ACTION'); c.name = '砲' if gun else '変形'; c.action = act; c.action_slot = slot; c.use_eval_time = True; c.frame_start = 0; c.frame_end = N if gun else END; c.owner_space = c.target_space = 'LOCAL'; c.mix_mode = 'AFTER_FULL'
    if gun and ob.name.startswith(('Cover', 'Sphere')): drive(c.driver_add('eval_time'), shell_driver(ob), ('g', '砲'), *STATE); continue
    if gun: drive(c.driver_add('eval_time'), 'g*(1-10*o)', ('g', '砲'), STATE[0]); continue
    drive(c.driver_add('eval_time'), f'((f-2)*{BLOCK} + t*{N})/{END} if f > 1 else 0', ('f', '形態'), ('t', '変形'))
CHARGE = ('GlowProbe', 'Z')
for i, ob in SKIN.items():
    ch = 'Probe_' + ob.name.split('_')[1]
    for kb, (ax, sg) in zip(ob.data.shape_keys.key_blocks[1:], (('X', ''), ('Z', ''), ('Y', '-'))): drive(kb.driver_add('value'), sg + '10*g', ('g', (ch, ax)))
# charge: light stands on the edge as far as the front has come; uv.x is the distance along the sword
nt = MATS['laser'].node_tree; uvn, sep, ramp = nt.nodes.new('ShaderNodeUVMap'), nt.nodes.new('ShaderNodeSeparateXYZ'), nt.nodes.new('ShaderNodeMapRange'); uvn.uv_map = 'UVMap'; ramp.label = '充填'; ramp.interpolation_type = 'SMOOTHSTEP'
nt.links.new(uvn.outputs[0], sep.inputs[0]); nt.links.new(sep.outputs[0], ramp.inputs['Value']); ramp.inputs['To Min'].default_value, ramp.inputs['To Max'].default_value = 9, 2.2
drive(ramp.inputs['From Min'].driver_add('default_value'), '.85 + 78*g', ('g', CHARGE)); drive(ramp.inputs['From Max'].driver_add('default_value'), '1.3 + 78*g', ('g', CHARGE))
nt.links.new(ramp.outputs['Result'], next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'])
for k, expr in (('glow', '2.4 + 7*g'), ('hot', '22*g'), ('spark', '1 + 6*g')):          # probe moves 0-0.1 m
    sk = next(n for n in MATS[k].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']; drive(sk.driver_add('default_value'), expr, ('g', ('GlowProbe', 'X')))

# ---------- verify every form against the GLB, and measure it for the camera ----------
def pose_to(form, t):
    ctrl['形態'], ctrl['変形'], ctrl['砲'] = (1, 0.0, float(t)) if form == '砲' else (form, float(t), 0.0); ctrl.update_tag(); bpy.context.view_layer.update(); return bpy.context.evaluated_depsgraph_get()
worst, wskin, BOX, REACH = (0, ''), (0, ''), {}, {}
cloud = [(o, np.c_[(lambda v: v.reshape(-1, 3)[::1 if o.name.startswith('Light_') else 23])(np.array([x for q in o.data.vertices for x in q.co])), np.ones(len(range(0, len(o.data.vertices), 1 if o.name.startswith('Light_') else 23)))]) for o in objs.values() if o.type == 'MESH']
def box(dg): p = np.concatenate([(v @ np.array(o.evaluated_get(dg).matrix_world).T)[:, :3] for o, v in cloud]); return p
for (form, f), poses in CHECK.items():
    dg = pose_to(form, f / N)
    for i, pose in poses.items():
        got = objs[i].parent.evaluated_get(dg).matrix_world.inverted() @ objs[i].evaluated_get(dg).matrix_world
        if i not in REACH: REACH[i] = max((Vector(c).length for c in objs[i].bound_box), default=0)
        off = max(abs(got[r][3] - pose[r][3]) for r in range(3)) + REACH[i] * max(abs(got[r][c] - pose[r][c]) for r in range(3) for c in range(3))     # metres at the far corner of the part
        worst = max(worst, (off, f"{form if form == '砲' else FORMS[form - 1]['name']}/{objs[i].name}/{f}"))
    an = anims['zgun' if form == '砲' else FORMS[form - 1]['id']]; got = {c['target']['node']: an['samplers'][c['sampler']] for c in an['channels'] if c['target']['path'] == 'weights'}
    for i, ob in SKIN.items():                    # the plates stand as they do in the GLB
        T, V = (acc(got[i]['input']).ravel(), acc(got[i]['output']).reshape(-1, 3)) if i in got else (np.array([0., 1]), np.zeros((2, 3))); x = f / N * T[-1]
        ks = ob.evaluated_get(dg).data.shape_keys or ob.data.shape_keys; wskin = max(wskin, (max(abs(ks.evaluated_get(dg).key_blocks[j + 1].value - np.interp(x, T, V[:, j])) for j in range(3)), f'{form}/{ob.name}/{f}'))
    if f == N and form != '砲': BOX[form] = box(dg)
print('RIG', len(CHECK), 'poses, worst offset in m', worst, 'plates', wskin); assert worst[0] < 2e-4 and wskin[0] < .02
# barrels out in every form: the shells must stand exactly as open as they do with the barrels alone
SHELL = [o for o in objs.values() if o.name.startswith(('Cover', 'Sphere_')) and o.type != 'MESH' or o.name.startswith(('Cover', 'Sphere_')) and o.constraints]
def shells(f, t, g):
    ctrl['形態'], ctrl['変形'], ctrl['砲'] = f, float(t), float(g); ctrl.update_tag(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); return [np.array(o.parent.evaluated_get(dg).matrix_world.inverted() @ o.evaluated_get(dg).matrix_world) for o in SHELL]
ref = shells(1, 0, 1); bad = max((max(np.abs(a - b).max() for a, b in zip(ref, shells(f, t, 1))), f, t) for f in range(1, len(FORMS) + 1) for t in (0, .5, 1) if not (FORMS[f - 1]['id'] in OWN and t < 1))
print('SHELL', len(SHELL), 'parts, worst', bad); assert bad[0] < 2e-3
gl = next(n for n in MATS['glow'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
dg = pose_to(2, 1); print('CHARGE', [(t, round(next(n for n in MATS['laser'].evaluated_get(pose_to(2, t)).node_tree.nodes if n.type == 'MAP_RANGE').inputs['From Min'].default_value, 2)) for t in (0, .4, 1)], 'uv', max(d.uv[0] for o in objs.values() if o.type == 'MESH' and o.name.startswith('LaserEdge_5') for d in o.data.uv_layers[0].data))
dg = pose_to(2, 1); print('GLOW', round(next(n for n in MATS['glow'].evaluated_get(dg).node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value, 3))
BOX[1] = box(pose_to(1, 0))

# ---------- studio ----------
def light(name, loc, aim, size, size_y, power, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.shape = 'RECTANGLE'; d.size, d.size_y, d.energy, d.color = size, size_y, power, color
    o = bpy.data.objects.new(name, d); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); STUDIO.objects.link(o)
# chrome shows what surrounds it: long strips for the highlights, one broad dim card so the flats are not black
light('主光', (.0, -.7, 1.3), (.35, 0, .1), 1.8, .14, 20); light('正面', (.4, -2.4, .25), (.4, 0, .1), 3.4, 1.5, 11)
light('帯_上', (.4, -1.2, .75), (.4, 0, .1), 2.6, .07, 7); light('帯_下', (.45, -1.2, -.8), (.45, 0, .05), 2.6, .1, 6)
light('左', (-1.4, -.6, .3), (0, 0, 0), .25, 1.4, 9); light('縁光', (.6, .75, .9), (.4, 0, .1), 2.2, .12, 22, (.9, .95, 1)); light('背景光', (.35, .5, -.1), (.35, 1.4, .15), .6, .6, 13)
bg = bpy.data.materials.new('背景'); bg.use_nodes = True; bb = next(n for n in bg.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); bb.inputs['Base Color'].default_value = (.02, .022, .027, 1); bb.inputs['Roughness'].default_value = .9
me = bpy.data.meshes.new('背景'); me.from_pydata([(-6, 1.4, -4), (6, 1.4, -4), (6, 1.4, 4), (-6, 1.4, 4)], [], [(0, 1, 2, 3)]); me.materials.append(bg); STUDIO.objects.link(bpy.data.objects.new('背景', me))
w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.02, .021, .024, 1)
def cam(name, aim, off, lens, roll=0):
    d = bpy.data.cameras.new(name); d.lens = lens; d.clip_start = .01; o = bpy.data.objects.new(name, d); aim, off = Vector(aim), Vector(off)
    o.location = aim + off; o.rotation_euler = ((-off).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(math.radians(roll), 4, 'Z')).to_euler(); STUDIO.objects.link(o); return o
scene.camera = cam('CAM_全体', (.33, 0, .06), (-.32, -2.75, .28), 72, -9); cam('CAM_機関部', (.13, 0, .0), (-.22, -.72, .2), 70, -9); cam('CAM_切先', (.72, 0, .1), (.3, -.75, .15), 70, -9)

# ---------- demo timeline: all 179 changes in turn, camera framing each form ----------
CAM = bpy.data.objects['CAM_全体']; bpy.context.view_layer.update(); Rm = np.array(CAM.matrix_world.to_3x3()); half = CAM.data.sensor_width / 2 / CAM.data.lens
def frame_for(p):
    q = p @ Rm; lo, hi = q.min(0), q.max(0); d = max((hi[0] - lo[0]) / 2 * 1.14, (hi[1] - lo[1]) / 2 * 1.25 * 16 / 9) / half
    return Rm @ np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2] + d])
VIEW = {k: frame_for(p) for k, p in BOX.items()}
f = 1; ctrl['形態'] = 1; ctrl['変形'] = 0.0
def key(p, v, fr): ctrl[p] = v; ctrl.keyframe_insert(f'["{p}"]', frame=fr)
def aim(form, fr): CAM.location = VIEW[form]; CAM.keyframe_insert('location', frame=fr)
scene.timeline_markers.new('001 打刀', frame=1); key('形態', 1, 1); key('変形', 0.0, 1); aim(1, 1); f = 20
for form in range(2, len(FORMS) + 1):
    key('形態', form, f); key('変形', 0.0, f); aim(1, f); key('変形', 1.0, f + 55); aim(form, f + 45); key('変形', 1.0, f + 80); aim(form, f + 80); key('変形', 0.0, f + 112); aim(1, f + 115)
    scene.timeline_markers.new(f"{form:03d} {FORMS[form - 1]['name']}", frame=f + 55); f += 118
scene.frame_start, scene.frame_end = 1, f
ad = ctrl.animation_data; ad.action.name = 'デモ_全形態'
for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
    for k in fc.keyframe_points: k.interpolation = 'CONSTANT' if '形態' in fc.data_path or fc.data_path.encode().decode('unicode_escape', 'ignore').find('形態') >= 0 else 'LINEAR'
r = scene.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1920, 1080
scene.cycles.samples = 128; scene.cycles.use_denoising = True; scene.cycles.use_adaptive_sampling = True; scene.view_settings.view_transform = 'Khronos PBR Neutral'
# bloom from the emission pass only: chrome highlights stay crisp
vl = scene.view_layers[0]; vl.use_pass_emit = True
cg = bpy.data.node_groups.new('炉心ブルーム', 'CompositorNodeTree'); scene.compositing_node_group = cg; cg.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
rl, gr, ad2, go = (cg.nodes.new(k) for k in ('CompositorNodeRLayers', 'CompositorNodeGlare', 'ShaderNodeMix', 'NodeGroupOutput'))
for i, n in enumerate((rl, gr, ad2, go)): n.location = (i * 260, 0)
gr.inputs['Type'].default_value = 'Bloom'; gr.inputs['Threshold'].default_value = .1; gr.inputs['Size'].default_value = .45; gr.inputs['Strength'].default_value = 1.8
ad2.data_type = 'RGBA'; ad2.blend_type = 'ADD'; ad2.inputs[0].default_value = .8
cs = [x for x in ad2.inputs if x.type == 'RGBA']
cg.links.new(next(o for o in rl.outputs if o.name in ('Emission', 'Emit')), gr.inputs['Image']); cg.links.new(rl.outputs['Image'], cs[0]); cg.links.new(gr.outputs['Glare'], cs[1])
cg.links.new(next(o for o in ad2.outputs if o.type == 'RGBA'), go.inputs[0])
scene.frame_set(1)
bpy.context.view_layer.objects.active = ctrl; ctrl.select_set(True)
print('OBJECTS', len(objs), 'FACES', sum(len(o.data.polygons) for o in objs.values() if o.data))
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SAVED', os.path.getsize(OUT) // 1024, 'KB')
