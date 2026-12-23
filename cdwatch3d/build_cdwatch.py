"""CD が入る腕時計 (分解図のイラスト) の3Dモデルを Blender (bpy) で組み立てる。

  python build_cdwatch.py       # bpy, scipy, pillow が必要
出力: cdwatch.blend / cdwatch.glb (アニメーション Explode: 0 秒 = 組み立てた状態、4 秒 = イラストの分解状態、10 秒 = 元に戻る)
1 unit = 1 mm (glb は実寸 m)。+Z = 文字盤側、+Y = 奥、-Y = CD の差し込み口。
layout.json: イラストから逆算したカメラと、外した部品の姿勢。開口部を 44 x 54 mm と仮定。
"""
import bpy, bmesh, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from scipy.spatial.transform import Rotation as Ro
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); P_ = lambda *a: os.path.join(HERE, *a); pi = math.pi; random.seed(4); rng = np.random.default_rng(4)
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene; scene.render.fps = 24
col = bpy.data.collections.new('CDWatch'); scene.collection.children.link(col)
def empty(name, parent=None): o = bpy.data.objects.new(name, None); o.empty_display_size = 4; col.objects.link(o); o.parent = parent; return o
root = empty('CDWatch'); CASE = empty('Case', root); cur = CASE
LAY = json.load(open(P_('layout.json'))); CR, CT, CF = np.array(LAY['cam']['R']), np.array(LAY['cam']['t']), LAY['cam']['f']; CC = -CR.T@CT
def un(x, y, z):                            # イラスト (本体の拡大図 cd1 の座標) → 高さ z の位置
    u, v = 300+x/3.1667, 136+y/3.1667; d = CR.T@np.array([(u-654)/CF, -(v-368)/CF, -1]); return (CC+d*(z-CC[2])/d[2])[:2]

# ───────── テクスチャ: CD の虹色
def cd_texture(n=1024):
    y, x = np.mgrid[0:n, 0:n]; a = np.degrees(np.arctan2(n/2-y-.5, x+.5-n/2)) % 360; r = np.hypot(x+.5-n/2, y+.5-n/2)/(n/2)
    st = [(0, (150, 205, 200)), (14, (120, 195, 160)), (34, (222, 228, 216)), (46, (130, 225, 212)), (66, (160, 112, 212)), (80, (66, 122, 160)), (92, (110, 186, 190)), (112, (200, 172, 92)), (124, (212, 62, 150)), (138, (66, 118, 158)), (152, (92, 176, 138)), (176, (168, 200, 206)), (200, (232, 232, 228)), (222, (238, 184, 174)), (230, (236, 236, 226)), (242, (216, 226, 150)), (256, (140, 214, 160)), (268, (124, 214, 206)), (296, (84, 112, 196)), (314, (56, 112, 158)), (326, (212, 72, 172)), (338, (150, 178, 208)), (350, (150, 205, 200)), (360, (150, 205, 200))]
    im = np.zeros((n, n, 3))
    for (a0, c0), (a1, c1) in zip(st, st[1:]): k = ((a >= a0) & (a < a1))[..., None]; w = np.clip((a-(a1-3))/3, 0, 1)[..., None]; im += k*(np.array(c0)*(1-w)+np.array(c1)*w)
    im[r > .985] = (205, 214, 214); im[r < .345] = (150, 152, 176); im[(r < .345) & (r > .33)] = (60, 60, 80); im[(r < .215) & (r > .205)] = (60, 60, 80); im[(r < .29) & (r > .284)] = (100, 100, 126)
    Image.fromarray(im.astype('uint8')).resize((768, 768), 3).save(P_('textures/cd.png'))
cd_texture()
_pk = json.load(open(P_('layout.json')))['pose']['Pickup']; _n = np.array(Matrix.Rotation(np.linalg.norm(_pk['rv']), 3, Vector(_pk['rv'])))@np.array([-1, 0, 0.]); _v = CC-np.array(_pk['pos']); _v /= np.linalg.norm(_v); PLATE = tuple(2*(_n@_v)*_n-_v)
exec(open(P_('textures.py')).read()); surface_textures(); pcb_texture(); lcd_texture(); ENV = studio_env()

# ───────── マテリアル
lin = lambda c: [((v/255+.055)/1.055)**2.4 if v/255 > .04 else v/255/12.92 for v in c]
def mat(name, color, metal=0., rough=.5, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = lin(color)
    b.inputs['Base Color'].default_value = (*c, 1); m.diffuse_color = (*c, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return m
CHROME = mat('Chrome', (240, 243, 248), 1, .03); PANEL = mat('Panel_BlueGrey', (138, 142, 164), .85, .34); DARK = mat('Dark_Plastic', (34, 34, 40), 0, .5); BLACK = mat('Black', (16, 16, 22), 0, .5)
WALL = mat('Inner_Wall', (92, 92, 124), .2, .5); DECK = mat('Deck_Grey', (150, 153, 164), .9, .4); PLATE = mat('Platter_Grey', (186, 190, 200), 1, .3); BRKT = mat('Bracket', (196, 194, 190), 1, .34)
GOLD = mat('Gear_Brass', (222, 172, 84), 1, .3); SILVER = mat('Gear_Steel', (196, 204, 216), 1, .28); BATT = mat('Battery', (186, 190, 200), 1, .28); PCB = mat('PCB_Green', (38, 112, 66), 0, .4, Coat_Weight=.7, Coat_Roughness=.16); PAD = mat('Solder', (214, 216, 214), 1, .24)
RED = mat('Red', (176, 30, 34), 0, .4); WIRE_R = mat('Wire_Red', (170, 34, 34), 0, .45); WIRE_W = mat('Wire_White', (226, 218, 208), 0, .5); ORANGE = mat('Orange', (232, 126, 44), 0, .5); YEL = mat('Component_Cream', (222, 206, 130), 0, .5); BROWN = mat('Component_Brown', (128, 62, 46), 0, .5)
KEYB = mat('Keypad_Base', (58, 60, 82), 0, .5); KEY = mat('Key', (184, 187, 194), 0, .45); INK = mat('Ink', (30, 30, 42), 0, .6); FRAME = mat('LCD_Frame', (142, 146, 152), .8, .36); PINS = mat('Pins', (170, 128, 96), .7, .35)
LCDG = mat('LCD_Green', (132, 172, 142), 0, .35, Coat_Weight=1., Coat_Roughness=.05); COIL = mat('Coil_Wire', (120, 92, 82), .6, .4); GLASS = mat('Protector_Glass', (255, 255, 255), 0, .02, Transmission_Weight=1., IOR=1.45)
CDM = mat('CD_Rainbow', (200, 210, 210), 1, .06, Coat_Weight=1., Coat_Roughness=.03); nt = CDM.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P_('textures/cd.png')); t.image.pack(); nt.links.new(t.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])

# ───────── 形の道具
def add(name, V, F, m, angle=35, uv=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
    if uv is not None: l = me.uv_layers.new(name='UV'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', np.asarray(uv, float)[vi].ravel())
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return finish(name, me, m, angle, loc)
def finish(name, me, m, angle, loc=(0, 0, 0)):
    me.materials.append(m); o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = cur; o.location = loc; bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True)
    if angle == 0: bpy.ops.object.shade_flat()
    else: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    o.select_set(False); return o
def rings(name, R, m, caps=True, close=False, **k):
    n = len(R[0]); q = len(R); V = np.concatenate(R); F = [(i*n+j, i*n+(j+1) % n, ((i+1) % q)*n+(j+1) % n, ((i+1) % q)*n+j) for i in range(q if close else q-1) for j in range(n)]
    if caps and not close: F += [tuple(range(n)), tuple(range((q-1)*n, q*n))]
    return add(name, V, F, m, **k)
def prism(name, poly, z0, z1, m, bev=.15, M=None, angle=35, loc=(0, 0, 0), seg=2):       # 多角形の板 (角を面取り)
    n = len(poly); me = bpy.data.meshes.new(name); me.from_pydata([(*map(float, p), z) for z in (z0, z1) for p in poly], [], [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)])
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > .45], offset=bev, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
    if M is not None: bm.transform(M)
    bm.to_mesh(me); bm.free(); return finish(name, me, m, angle, loc)
def box(name, c, s, m, bev=.15, rz=0., M=None, **k): a, b = s[0]/2, s[1]/2; T = Matrix.Translation(c)@Matrix.Rotation(rz, 4, 'Z'); return prism(name, [(-a, -b), (a, -b), (a, b), (-a, b)], -s[2]/2, s[2]/2, m, bev, (M@T) if M is not None else T, **k)
circ = lambda r, n=48, c=(0, 0): [(c[0]+r*math.cos(2*pi*i/n), c[1]+r*math.sin(2*pi*i/n)) for i in range(n)]
def cyl(name, c, r, z0, z1, m, n=40, bev=.12, **k): return prism(name, circ(r, n), z0, z1, m, bev, loc=(c[0], c[1], 0), angle=40, **k)
def rrect(w, h, r, n=8, c=(0, 0)): return [(c[0]+sx*(w/2-r)+r*math.cos(a), c[1]+sy*(h/2-r)+r*math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi/2), (-1, -1, pi), (1, -1, 1.5*pi)) for a in np.linspace(a0, a0+pi/2, n+1)]
def ringprism(name, wo, ho, ro, wi, hi, ri, z0, z1, m, b=.3, **k):          # 四角い額縁
    A = lambda w, h, r, z: np.column_stack([np.array(rrect(w, h, r)), np.full(36, z)]); return rings(name, [A(wo-2*b, ho-2*b, max(ro-b, .1), z1), A(wo, ho, ro, z1-b), A(wo, ho, ro, z0), A(wi, hi, ri, z0), A(wi, hi, ri, z1-b), A(wi+2*b, hi+2*b, ri+b, z1)], m, close=True, **k)
def tube(name, P, r, m, n=8, loc=(0, 0, 0)):
    P = np.asarray(P, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; a = np.linspace(0, 2*pi, n, endpoint=False); R = []
    for p, t in zip(P, d): e = np.cross([.02, .03, 1], t); e /= np.linalg.norm(e); f = np.cross(t, e); R.append(p+r*(np.outer(np.cos(a), e)+np.outer(np.sin(a), f)))
    return rings(name, R, m, angle=60, loc=loc)
def smoothpath(P, n=40):
    from scipy.interpolate import CubicSpline
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return CubicSpline(s, P)(np.linspace(0, s[-1], n))
def text(name, s, size, m, M):
    c = bpy.data.curves.new(name, 'FONT'); c.body = s; c.size = size; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.extrude = .02; c.resolution_u = 2; o = bpy.data.objects.new(name, c); col.objects.link(o); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); me.transform(M); me.materials.clear(); return finish(name, me, m, 0)
def join(name, objs):                       # 細かい部品を1つにまとめる
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in objs]; bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; o.select_set(False); return o
T3 = lambda x, y, z: Matrix.Translation((x, y, z))

# ───────── 本体ケース (クロム)
RR = lambda w, h, r, z, y=0: np.column_stack([np.array(rrect(w, h, r, c=(0, y))), np.full(36, z)])
FL = -10.2                                  # 内部の床
shell = rings('Case_Chrome', [RR(43.6, 53.6, 3.4, FL), RR(44, 54, 3.6, -.9), RR(44.8, 54.8, 4, -.15), RR(45.6, 55.6, 4.3, 0), RR(48.2, 58.2, 5.2, 0), RR(49.2, 59, 5.4, -.5), RR(53.4, 62.6, 5, -5.2), RR(54.6, 64, 4.6, -6), RR(55, 64, 4.4, -7), RR(55, 64, 4.4, -18.5), RR(54, 63.2, 4.6, -20.2), RR(49, 58, 6, -23.6), RR(46, 55, 6, -24)], CHROME, angle=28)
cut = box('Cut', (0, -32, -11.6), (43, 14, 13.2), BLACK, 0); md = shell.modifiers.new('b', 'BOOLEAN'); md.object = cut; md.solver = 'EXACT'; bpy.context.view_layer.objects.active = shell; n0 = len(shell.data.polygons); bpy.ops.object.modifier_apply(modifier='b'); assert len(shell.data.polygons) != n0; bpy.data.objects.remove(cut)
bpy.context.view_layer.objects.active = shell; shell.select_set(True); bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); shell.select_set(False)
XZ = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))          # (x, y) の板を前面 (x, z) に立てる: 法線 -Y
ringprism('Slot_Frame', 46, 14.6, .8, 42.2, 9.6, .4, -1.2, .35, PANEL, .35).data.transform(Matrix.Translation((0, -32, -12.2))@XZ)
box('Slot_Back', (0, -26.2, -14.4), (43, .6, 7.6), BLACK, 0); box('Slot_Floor', (0, -29, -17.2), (42.6, 6, .5), DARK, 0)
floor = prism('Inner_Floor', rrect(43.7, 53.7, 3.4), FL-.4, FL+.15, WALL, 0)
wall = rings('Inner_Lining', [RR(43.9, 53.9, 3.5, -1.7), RR(43.2, 53.2, 3.3, -1.7), RR(43.2, 53.2, 3.3, FL+.1), RR(43.9, 53.9, 3.5, FL+.1)], WALL, close=True)
cut = box('Cut', (0, -27, -8), (42.4, 4, 4.5), BLACK, 0); md = wall.modifiers.new('b', 'BOOLEAN'); md.object = cut; md.solver = 'EXACT'; bpy.context.view_layer.objects.active = wall; bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cut)
join('Wall_Ribs', [box('r', (x, 26.4, -5.5), (.35, .5, 5), WALL, .05) for x in (-19, -18, -17, 15.5, 16.5, 17.5, 18.5)]+[box('r', (21.4, y, -5.5), (.5, .35, 5), WALL, .05) for y in (19, 20, 21, 22)])
# 左側面: 通風口・赤いランプ・ボタン
YZ = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))         # (x, y) の板を左側面に立てる: x → -Y, y → Z, 法線 -X
SIDE = Matrix.Translation((-27.4, 3, -12.3))@YZ
prism('Side_Panel', [(-21, 4.6), (17.5, 4.6), (21, 1.5), (21, -4.6), (-21, -4.6)], 0, 1., PANEL, .3, SIDE)
join('Side_Vents', [box('v', (-18.6+1.75*i, .4, 1.), (.75, 6.2, .3), BLACK, .1, M=SIDE) for i in range(7)]); box('Side_LED', (-2.8, .2, 1.1), (3.2, 3.2, .7), RED, .2, M=SIDE)
ringprism('Side_Button_Frame', 11.4, 7.2, .8, 9.6, 5.4, .6, .8, 1.3, DARK, .15).data.transform(SIDE@T3(9.4, 0, 0)); box('Side_Button', (9.4, 0, 1.5), (9, 4.9, 1.8), PANEL, .5, M=SIDE)
# 右側面の細い飾り、12時側の丁番と足
box('Side_R_Bar', (27.4, 2, -11), (1.2, 40, 3.5), PANEL, .4)
prof = lambda P, x0, x1, name, m=CHROME, b=.5: prism(name, P, x0, x1, m, b, Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), angle=30)      # (y, z) の断面を X 方向へ
for s, x in (('L', -17.5), ('R', 17.5)):
    prof([(28.5, -1.2), (33, -1.2), (38.5, -4), (41.5, -9.5), (41.5, -15), (37, -17.5), (31, -17.5), (31, -4)], x-5.2, x+5.2, 'Lug_Back_'+s); prof([(33.2, -.95), (38.1, -3.5), (37.9, -4.2), (33, -1.8)], x-3.9, x+3.9, 'Lug_Back_Inlay_'+s, PANEL, .15)
    prof([(-31, -19.6), (-33.5, -19.6), (-37.5, -22.5), (-39, -27), (-36.5, -29.5), (-30, -27), (-25, -23)], x-4.6, x+4.6, 'Lug_Front_'+s)
prof([(31.5, -2.2), (34, -2.6), (36, -5), (36, -8), (31.5, -8)], -12.2, 12.2, 'Hinge_Bar'); prof([(33.4, -1.7), (35.2, -2.5), (35.2, -3.6), (33.4, -3.2)], -11, 11, 'Hinge_Rod', PANEL, .3)
# バンド: 手首を回る輪
th = np.linspace(math.radians(26), math.radians(-206+4), 27); A_, B_, ZC = 41.5, 33., -29.
for i, (a, b) in enumerate(zip(th, th[1:])):
    p, q = np.array([A_*math.cos(a), ZC+B_*math.sin(a)]), np.array([A_*math.cos(b), ZC+B_*math.sin(b)]); c = (p+q)/2; L_ = np.linalg.norm(q-p); ang = math.atan2(q[1]-p[1], q[0]-p[0]); M = Matrix.Translation((0, c[0], c[1]))@Matrix.Rotation(ang, 4, 'X')
    if c[1] > -14: continue
    join(f'Band_Link_{i:02d}', [box('l', (0, 0, 0), (11.4, L_*.93, 3.2), CHROME, .55, M=M), box('l', (-9.2, 0, 0), (6.6, L_*.93, 2.9), PANEL, .5, M=M), box('l', (9.2, 0, 0), (6.6, L_*.93, 2.9), PANEL, .5, M=M)])
box('Band_Buckle', (0, 0, ZC-B_-.6), (27, 17, 3.4), CHROME, .8)
box('Pickup_Bay', (0, 0, -24.02), (34, 13, .2), BLACK, 0)

# ───────── 内部: 床板・ターンテーブル・歯車・電池・基板
Zf = FL+.15; at = lambda x, y, z: tuple(un(x, y, z))
join('Deck', [prism('d', [(-21.4, 26.4), (21.4, 26.4), (21.4, 4), (14, 2), (-4, 4), (-9, 7), (-21.4, 7)], Zf, Zf+.7, DECK, .12), prism('d', [(-21.4, -26.4), (21.4, -26.4), (21.4, 4), (14, 2), (-4, 4), (-9, 3), (-21.4, -8)], Zf, Zf+.45, DECK, .1)])
hub = np.array(at(1283, 885, -8)); hub[0] = max(-.5, min(hub[0], .8)); pc = np.array([.4, -11.8]); PRr = 14.6
cyl('Platter_Well', pc, PRr+.9, Zf+.4, Zf+.75, WALL, 72, .1); cyl('Platter', pc, PRr, Zf+.5, Zf+1.35, PLATE, 72, .2); zp = Zf+1.35
prism('Platter_Notch', [(1.5, 4.8), (10.5, 1.5), (9.2, -2.2), (3.2, -.2)], Zf+.6, Zf+1.7, WALL, .3); prism('Well_Lip', [(-1, 6.2), (9, 5.4), (9.6, 3.8), (-.6, 4.6)], Zf+.6, Zf+1.9, WALL, .25)
d0, d1 = np.array(at(1010, 825, zp)), np.array(at(1175, 885, zp)); dv = (d1-d0)/np.linalg.norm(d1-d0); an = math.atan2(dv[1], dv[0]); mid = lambda t: (*(d0+dv*t), 0); LT = np.linalg.norm(d1-d0)
box('Laser_Slot', (*(d0+dv*LT*.5), zp), (LT+1, 3.1, .16), BLACK, .05, an); box('Laser_Carriage', (*(d0+dv*(LT*.72)), zp+.15), (LT*.55, 2.2, .5), DARK, .12, an); box('Lens_Mount', (*(d0+dv*1.9), zp+.12), (2.5, 2.1, .3), YEL, .1, an); cyl('Lens', d0+dv*1.9, .62, zp+.2, zp+.5, SILVER, 20, .1)
nv = np.array([-dv[1], dv[0]]); join('Platter_Ribs', [tube('t', [(*(d0+dv*a+nv*s*3.6), zp) for a in np.linspace(-1, LT+1, 12)], .16, WALL, 6) for s in (-1, 1)])
cyl('Hub_Base', hub, 6.1, zp, zp+1.15, DARK, 56, .3); cyl('Hub_Ring', hub, 3.1, zp+1.1, zp+2., DARK, 40, .3); cyl('Hub_Spindle', hub, 2.2, zp+1.9, zp+2.35, KEYB, 32, .25); cyl('Hub_Pin', hub, .45, zp+2.2, zp+2.6, SILVER, 16, .08)
join('Hub_Holes', [cyl('h', hub+4.5*np.array([math.cos(a), math.sin(a)]), .22, zp+1.1, zp+1.2, BLACK, 10, 0) for a in np.arange(8)*pi/4])
join('Screws', [cyl('s', at(x, y, zp), .55, zp-.05, zp+.18, DARK, 16, .08) for x, y in ((1353, 770), (1438, 855), (1203, 1020))])
def gear(name, p, r, nt, z, h, m, tooth=.75, hole=.0):
    P = []
    for i in range(nt):
        a = 2*pi*i/nt; w = 2*pi/nt; P += [((r-tooth)*math.cos(a+w*f), (r-tooth)*math.sin(a+w*f)) if q == 0 else (r*math.cos(a+w*f), r*math.sin(a+w*f)) for f, q in ((-.27, 0), (-.15, 1), (.15, 1), (.27, 0))]
    o = [prism('g', P, z, z+h, m, .06, seg=1), cyl('g', (0, 0), r*.24, z+h-.02, z+h+.35, m, 24, .1), cyl('g', (0, 0), r*.80, z+h-.02, z+h+.07, m, 48, .05)]
    s = box('g', (0, 0, z+h+.36), (r*.40, r*.075, .06), INK, 0, .6); o.append(s); g = join(name, o); g.location = (p[0], p[1], 0); return g
zg = Zf+.75; G = {}
G['Gear_Gold_L'] = gear('Gear_Gold_L', at(853, 437, zg+1.9), 6.4, 32, zg+1.1, .8, GOLD); G['Gear_Steel'] = gear('Gear_Steel', at(700, 513, zg+.9), 4.3, 22, zg+.2, .7, SILVER); G['Gear_Gold_M'] = gear('Gear_Gold_M', at(1010, 540, zg+.9), 4.9, 24, zg+.2, .75, GOLD); G['Gear_Gold_S'] = gear('Gear_Gold_S', at(862, 570, zg+.9), 2.5, 9, zg+.2, .8, GOLD, .7)
sp = at(742, 652, zg+.5); a = np.linspace(0, 5*2*pi, 260); ra = .7+4.2*(a/a[-1])**1.15; tube('Hairspring', np.column_stack([ra*np.cos(a), ra*np.sin(a), np.full(260, zg+.45)]), .15, INK, 6, (*sp, 0)); cyl('Hairspring_Post', sp, .55, zg, zg+.9, SILVER, 20)
bt = np.array(at(1075, 318, zg+4)); BR = 6.6; cyl('Battery', bt, BR, zg, zg+3.2, BATT, 64, .5); cyl('Battery_Top', bt, BR-.9, zg+3.1, zg+3.5, BATT, 64, .25); text('Battery_Mark', 'V.H.', 2.1, INK, T3(bt[0]-1., bt[1]+1.6, zg+3.52)@Matrix.Rotation(-.35, 4, 'Z'))
ox = at(960, 375, zg+2); box('Battery_Clip', (*ox, zg+1.4), (2.6, 3.6, 2.6), ORANGE, .25, .5); box('Battery_Strap', (15.5, 24.6, zg+1.4), (8, 1.6, 1.4), BRKT, .2); box('Battery_Tab', (20.6, 16.5, zg+1), (1.2, 9, 2), BRKT, .2)
def brk(name, px, z, h, holes=(), m=BRKT): P = smoothpath([at(*p, z) for p in px+[px[0]]], 60)[:-1]; o = [prism('b', P, z, z+h, m, .1)]+[cyl('b', at(*q, z+h), .5, z+h-.02, z+h+.06, INK, 14, 0) for q in holes]; join(name, o)
brk('Bracket_L', [(590, 440), (632, 425), (645, 470), (612, 520), (598, 590), (622, 630), (612, 668), (570, 640), (545, 580), (560, 500)], zg, .7, ((625, 440), (572, 528), (578, 615)))
brk('Bracket_C', [(900, 610), (925, 640), (945, 700), (930, 760), (890, 740), (860, 690), (880, 650)], zg, .7, ((915, 706),)); brk('Bracket_FR', [(1500, 830), (1545, 815), (1585, 850), (1560, 890), (1505, 900)], Zf+.5, .8, ((1540, 843),)); brk('Bracket_FL', [(1040, 1110), (1085, 1085), (1135, 1110), (1110, 1135), (1060, 1140)], Zf+.5, .8, ((1087, 1118),))
box('Gear_Bridge', (-7, 23.8, zg+.4), (7, 2.4, .8), BRKT, .2)
def board(name, px, z): P = [at(*p, z+.8) for p in px]; P = [(max(-21.2, min(21.2, x)), max(-26, min(26, y))) for x, y in P]; prism(name, P, z, z+.8, PCB, .06, seg=1); return P
zb = zg+1.0; B1 = [(1085, 465), (1285, 365), (1335, 420), (1395, 490), (1500, 560), (1575, 600), (1665, 705), (1665, 765), (1600, 825), (1400, 610), (1200, 592)]; board('PCB_Main', B1, zb); board('PCB_Sub', [(708, 768), (850, 705), (935, 800), (915, 1000), (885, 985)], zb); zt = zb+.8
box('PCB_Stand', (17, 4, zg+.4), (4, 10, 1.1), WALL, 0)
u = lambda p, q: (lambda d: math.atan2(d[1], d[0]))(np.array(at(*q, zt))-at(*p, zt))
def chip(name, p, w, l, h, rot, m=DARK, pins=5):
    c = at(*p, zt+h); M = T3(c[0], c[1], zt)@Matrix.Rotation(rot, 4, 'Z'); o = [box('c', (0, 0, h/2+.12), (l, w, h), m, .12, M=M)]
    for i in range(pins): o += [box('c', (-l/2+(i+.5)*l/pins, s*(w/2+.25), .25), (.35, .7, .3), PAD, .04, M=M) for s in (-1, 1)]
    join(name, o)
r1 = u((1165, 440), (1240, 540)); chip('Chip_Main', (1230, 485), 4.4, 7.2, 1.5, r1); chip('Chip_2', (1325, 415), 3.4, 3.6, 1.3, r1, pins=3); chip('Chip_Red', (830, 795), 3.4, 5.6, 1.4, u((775, 755), (850, 850)), RED); chip('Chip_3', (1570, 672), 2.4, 2.9, 1.2, u((1545, 650), (1590, 700)), DARK, 2)
x_, y_ = at(830, 780, zt+1.6); prism('Chip_Red_Window', [(-1.6, -.7), (1.6, -.7), (1.6, .7), (-1.6, .7)], zt+1.55, zt+1.68, DARK, .03, T3(x_, y_, 0)@Matrix.Rotation(u((775, 755), (850, 850)), 4, 'Z'))
comp = [((1480, 655), 1.5, 2.6, .9, BROWN), ((1520, 612), 1.7, 1.7, .8, YEL), ((1560, 737), .8, 1.2, .5, BLACK), ((1620, 722), .8, 1.8, .6, BRKT), ((1597, 768), .9, 2., .6, YEL), ((890, 905), .8, 1.7, .6, BLACK), ((740, 790), 1.2, .8, .4, PAD), ((880, 950), .8, 1.2, .5, YEL)]
for i, (p, w, l, h, m) in enumerate(comp): c = at(*p, zt+h); box(f'Part_{i}', (*c, zt+h/2), (l, w, h), m, .12, r1+(i % 3-1)*.3)
def inside(p, Q):
    c = False
    for (x0, y0), (x1, y1) in zip(Q, np.roll(Q, -1, 0)):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1-x0)*(p[1]-y0)/(y1-y0)+x0: c = not c
    return c
o = []
for Q in ([at(*p, zt) for p in B1], [at(*p, zt) for p in ((708, 768), (850, 705), (935, 800), (915, 1000), (885, 985))]):      # はんだの点と短い配線
    Q = np.array(Q); Q[:, 0] = np.clip(Q[:, 0], -21, 21); c0 = Q.mean(0); lo, hi = Q.min(0), Q.max(0)
    for _ in range(170):
        p = rng.uniform(lo, hi)
        if inside(c0+(p-c0)*1.1, Q): s = rng.uniform(.12, .3); o.append(box('s', (*p, zt+.04), (s*(3.5 if rng.random() < .25 else 1), s, .1), PAD, 0, r1))
join('Solder', o)
for i, (m, dy) in enumerate(((WIRE_R, 0), (WIRE_R, 14), (WIRE_W, 27), (WIRE_R, 42), (WIRE_R, 56))):       # 配線の束
    P = [(1372-dy*.8, 488+dy*.9), (1410-dy*.6, 482+dy*.95), (1450-dy*.7, 510+dy*1.0), (1478-dy*.9, 545+dy*.9), (1492-dy*1.0, 575+dy*.7)]; z = [zt+.1, zt+1.1, zt+1.4, zt+1.1, zt+.1]; tube(f'Wire_{i}', smoothpath([(*at(*q, w), w) for q, w in zip(P, z)], 30), .27, m, 8)

exec(open(P_('dense.py')).read())

# ───────── 外れる部品 (それぞれの原点のまわりに作る)
PARTS = {}
def part(name): global cur; cur = PARTS[name] = empty(name, root)
part('Protector'); ringprism('Protector_Frame', 46, 30, 2.2, 38.4, 21.6, .8, -1.1, 1.1, CHROME, .5); ringprism('Protector_Inner', 43, 27, 1.4, 37.6, 20.8, .6, -1.35, -.5, PANEL, .25); prism('Protector_Glass', rrect(38.6, 21.8, .8), -.15, .15, GLASS, 0); join('Protector_Hinges', [box('h', (x, -15.2, -.4), (7, 1.4, 1.4), CHROME, .3) for x in (-12, 12)])
part('LCD'); ringprism('LCD_Bezel', 42, 26, 1.6, 36.4, 20.4, 1., -.9, 1., FRAME, .45); prism('LCD_Panel', rrect(37.4, 21.4, 1.), .1, .28, LCDG, 0); prism('LCD_Board', [(-20.6, -13.6), (19, -13.6), (21.6, -11), (21.6, 9), (22.6, 9.6), (22.6, 12), (20.6, 13.4), (-20.6, 13.4)], -2.1, -.9, PCB, .15); box('LCD_Driver', (4, -13.4, -1.7), (25, 1.8, 1.5), DARK, .2); box('LCD_Side', (21.9, 1, -.2), (2.2, 15, 1.2), FRAME, .25)
join('LCD_Pins', [box('p', (-7.6+i*1.01, -14.4, -2.5), (.42, .5, 2.4), PINS, .06) for i in range(24)])
part('Keypad'); prism('Keypad_Base', [(-21, 11), (18.6, 11), (21, 8.6), (21, -8), (17.8, -11), (-17.6, -11), (-21, -7.6)][::-1], -1.1, .3, KEYB, .3)
def key(c, w, h, s): 
    M = T3(c[0], c[1], .3); o = [prism('k', rrect(w, h, .55, 4), -.1, .95, KEY, .28, M)]
    if s: text('Key_Label', s, 1.75, INK, T3(c[0], c[1], 1.27)); 
    return o[0]
K = []
for r_, (y, x0, dx, labels) in enumerate(((7.9, -17.6, 5.75, 'TAZCYSD'), (3.2, -17.0, 5.75, 'KHWPU'), (-1.5, -16.4, 5.75, 'XCVNM'))): K += [key((x0+i*dx, y), 4.5, 3.4, s) for i, s in enumerate(labels)]
K += [key((13.6, 3.2), 7.0, 3.4, 'VL'), key((14.6, -1.5), 7.4, 3.4, '. ,'), key((-1.5, -6.6), 19.5, 3.2, ''), prism('k', [(12.2, -4.9), (17.6, -4.9), (17.6, -6.4), (15.4, -8.4), (12.2, -8.4)][::-1], .2, 1.25, KEY, .28)]
join('Keys', K); L_ = [o for o in col.objects if o.name.startswith('Key_Label')]; join('Key_Labels', L_)
for c in ((-19.2, 9.4), (17.6, 9.6), (-19.2, -7.2)): screw(c, .7, .3, .2)
P_put(Matrix()); cur = PARTS['LCD']
for c in ((-19.6, 11.7), (19.6, 11.7), (-19.6, -11.7), (19.6, -11.7)): screw(c, .62, .98, .15)
for i in range(16): p_smd((-18.6+i*.95 if i < 5 else 7.5+i*.0+(i-5)*1.05, 13.0 if i > 40 else -13.0 if i < 5 else 13.05), .5, .8, .4, -.9, pi/2)
P_put(Matrix()); part('CD'); n = 160; a = np.linspace(0, 2*pi, n, endpoint=False); C_ = lambda r, z: np.column_stack([r*np.cos(a), r*np.sin(a), np.full(n, z)]); CDR = 19.6
R = [C_(3, .5), C_(CDR-.25, .5), C_(CDR, .3), C_(CDR, -.3), C_(CDR-.25, -.5), C_(3, -.5)]; disc = rings('CD_Disc', R, CDM, close=True, uv=np.concatenate([(r_[:, :2]@np.array([[math.cos(5.43), -math.sin(5.43)], [math.sin(5.43), math.cos(5.43)]]))/CDR/2+.5 for r_ in R]), angle=30)
part('Pickup'); prism('Pickup_Plate', rrect(32, 11, 1.8), -1.1, 1.1, CHROME, .5)          # 板の外側 = +Z、機構は -Z 側
box('Pickup_Back', (0, .4, -1.7), (27, 8, 1.2), PANEL, .3); M = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))      # 機構の上面を +Y に向ける: (x, y, z) → (x, z, -y)
Mq = Matrix(((1, 0, 0, 0), (0, 0, 1, 2.2), (0, 1, 0, 0), (0, 0, 0, 1)))                    # (x, 奥行き, 高さ) → (x, 高さ, -奥行き)
Mq = Matrix(((1, 0, 0, 0), (0, 0, 1, 2.2), (0, -1, 0, 0), (0, 0, 0, 1)))
bx = lambda name, c, s, m, b=.2, rz=0.: box(name, c, s, m, b, rz, M=Mq)
for x in (-7.5, 7.5): prism('Pickup_Ear', circ(2.4, 20, (x, 4.6))[0:11]+[(x-2.4, 1.6), (x+2.4, 1.6)], .1, .9, PANEL, .12, Mq); prism('Pickup_Ear_Hole', circ(.85, 18, (x, 4.6)), .85, 1., DARK, 0, Mq)
bx('Pickup_Body', (-3.2, 13.4, -.6), (9.4, 13, 4), DARK, .45); bx('Pickup_Body_Low', (2, 13.5, -1.6), (2.4, 9, 2.4), BLACK, .25); bx('Pickup_Label', (-3.2, 12.4, 1.45), (2.6, 3.4, .1), WIRE_W, .02); text('Pickup_CD', 'CD', 1.9, INK, Mq@T3(-3.2, 12.4, 1.52)@Matrix.Rotation(pi/2, 4, 'Z'))
bx('Pickup_Gold_1', (.2, 6.7, .4), (3.4, 2.4, 2.4), GOLD); bx('Pickup_Gold_2', (4.6, 9, -.6), (3.2, 5.4, 3), GOLD); bx('Pickup_Gold_Hole', (6.25, 9.6, -.6), (.12, 1.6, 1.4), BLACK, 0); bx('Pickup_Post', (-7.4, 7, -.3), (2.6, 3, 2.6), PANEL, .5)
bx('Pickup_Metal', (-3.2, 21, .1), (9, 3.4, 3), SILVER, .3); bx('Pickup_End', (-2.8, 24.6, -.6), (10.4, 4.4, 4.4), PANEL, .4); bx('Pickup_End_Cap', (3, 25.2, -1), (1.8, 2.6, 3.4), SILVER, .3); prism('Pickup_Tab', circ(2.2, 18, (-9.8, 24.6))+[], -.2, .5, PANEL, .12, Mq); prism('Pickup_Tab_Hole', circ(.7, 14, (-9.8, 24.6)), .48, .6, INK, 0, Mq)
prism('Pickup_Knob_Base', circ(2.3, 28), 1.4, 5.4, PANEL, .3, T3(11.6, -.4, 0)@Matrix.Rotation(pi, 4, 'X')); prism('Pickup_Knob_Neck', circ(1.6, 24), 5.3, 6.6, DECK, .15, T3(11.6, -.4, 0)@Matrix.Rotation(pi, 4, 'X')); g = gear('Pickup_Knob', (0, 0), 1.9, 16, 6.5, 2.4, PANEL, .35); g.data.transform(T3(11.6, -.4, 0)@Matrix.Rotation(pi, 4, 'X')); g.location = (0, 0, 0)
box('Pickup_Foot', (13.6, -4.4, -2.4), (2.2, 1.2, 3), PANEL, .3); bx('Pickup_Rail', (12.5, 4.4, -4.8), (4.4, 5.4, .8), PANEL, .2)
c0 = np.array([12.8, 19.]); a = np.linspace(0, 3.6*2*pi, 150); ra = 3.7-2.1*a/a[-1]; sw = np.column_stack([c0[0]+ra*np.cos(a+.5), c0[1]+ra*np.sin(a+.5), -2.4+.0*a]); le = smoothpath([(3.9, 26.2, -1), (9, 27, -1.2), (14.6, 24.6, -2.), tuple(sw[0])], 30); lo = smoothpath([tuple(sw[-1]), (11, 18.4, -2.9), (8.6, 14, -2.6), (6.2, 10.6, -1.2)], 24)
# 外れる部品にも、ねじ・配線・小部品を足す
for c in ((-7.1, 8.2), (.7, 18.8), (-7.1, 18.8)): screw(c, .62, 1.38, .22)
for c in ((-7., 23.4), (1.4, 23.4), (-7., 25.8), (1.4, 25.8)): screw(c, .6, 1.58, .2)
for i in range(6): B_((-6.6+i*1.35, 21, 1.62), (.55, 2.9, .3), MS, .05)
p_ic((-2.8, 24.6), 2.6, 3.2, .8, 1.55, 0); p_cap((-6.4, 10.6), 1.5, 1.5, 1.5, 1.38, 0); p_cap((-6.4, 12.6), 1.5, 1.5, 1.2, 1.38, 0); p_xtal((-.4, 16.6), 1.1, 2.4, .8, 1.38, 0); p_coil((.2, 6.7), 2.1, 2.1, 1, 1.6, 0); p_smd((-.1, 9.9), .8, 1.5, .5, 1.38, pi/2)
for i in range(5): p_smd((-6.6+i*1.1, 15.6), .5, .9, .4, 1.38, pi/2)
for i in range(7): p_smd((-7+i*1.15, 17.2), .5, .9, .35, 1.38, pi/2)
for i, m_ in enumerate((RED, BLK, OFFW, BLU)): T_(smoothpath([(-7.9+i*.45, 14.2, 1.5), (-8.4-i*.1, 16.5, 1.9+i*.15), (-8.3+i*.1, 20, 1.9+i*.2), (-7.4+i*.6, 22.6, 1.7)], 30), .2, m_, 6)
for i, m_ in enumerate((RED, YEL)): T_(smoothpath([(4.4, 7.2+i*.6, 1.0), (3.6, 9.5+i*.4, 1.9), (1.7, 11.5+i, 1.8), (.6, 12.6+i, 1.5)], 24), .2, m_, 6)
T_([(-9.6, 4, -.8), (-9.6, 12, -.8), (-9.6, 23, -.8)], .5, MS, 12)
P_put(Mq)
for i, q in enumerate((le, sw, lo)): tube(f'Pickup_Coil_{i}', q, .24, COIL, 8).data.transform(Mq)
cur = root

# チップの刻印 (架空の型番)
cur = CASE
for nme, s, sz in (('Chip_Main', 'CDW-801', 1.15), ('Chip_2', '27C', .9), ('Chip_3', 'R2', .8)):
    q = bpy.data.objects[nme]; v = np.array([w_.co for w_ in q.data.vertices]); c = (v.min(0)+v.max(0))/2; text(nme+'_Mark', s, sz, mat('Chip_Print', (150, 152, 156), 0, .6) if nme == 'Chip_Main' else bpy.data.materials['Chip_Print'], T3(c[0], c[1], v[:, 2].max()+.005)@Matrix.Rotation(r1, 4, 'Z'))
cur = root

# ───────── 質感: UV (箱投影 / 円筒 / 基板は真上から) と画像
SURF = {'Chrome': ('polish', 34, .16), 'Panel_BlueGrey': ('brushed', 15, .5), 'Deck_Grey': ('brushed', 22, .5), 'Bracket': ('brushed', 9, .5), 'LCD_Frame': ('brushed', 18, .45), 'Platter_Grey': ('turned', 7, .6), 'Gear_Brass': ('turned', 4, .7), 'Gear_Steel': ('turned', 4, .7), 'Battery': ('turned', 5, .5), 'Dark_Plastic': ('grain', 6, .55), 'Black': ('grain', 6, .5), 'Keypad_Base': ('grain', 6, .7), 'Key': ('grain', 6, .4), 'Inner_Wall': ('grain', 7, .6)}
PCB_BOX = (-22, -27, 44, 54); POLAR = {'turned'}
for o in [o for o in col.objects if o.type == 'MESH']:
    me = o.data; mn = me.materials[0].name
    if mn in ('CD_Rainbow',): continue
    kind, tile, _ = SURF.get(mn, (None, 10, 0)); co = np.array([v.co for v in me.vertices]); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); uv = np.zeros((len(vi), 2)); ctr = (co.min(0)+co.max(0))/2; Rm_ = np.hypot(*(co-ctr)[:, :2].T).max()*1.02
    for f in me.polygons:
        i = np.arange(f.loop_start, f.loop_start+f.loop_total); q = co[vi[i]]; n = f.normal; ax = int(np.argmax([abs(n.x), abs(n.y), abs(n.z)]))
        if mn == 'PCB_Green' and o.name.startswith('PCB'): uv[i] = (q[:, :2]-PCB_BOX[:2])/PCB_BOX[2:]
        elif mn == 'PCB_Green': uv[i] = (q[:, :2]*.9-PCB_BOX[:2])/PCB_BOX[2:]
        elif mn == 'LCD_Green': uv[i] = q[:, :2]/[37.4, 21.4]+.5
        elif kind in POLAR and ax == 2:
            uv[i] = (q[:, :2]-ctr[:2])/(2*Rm_)+.5
        elif kind in POLAR: uv[i] = np.column_stack([.72+q[:, 2]/(2*Rm_), np.full(len(i), .5)])
        else: uv[i] = (q[:, [1, 2]] if ax == 0 else q[:, [0, 2]] if ax == 1 else q[:, [0, 1]])/tile
    l = me.uv_layers.get('UV') or me.uv_layers.new(name='UV'); l.data.foreach_set('uv', uv.ravel())
def image(nt, f, data=True):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P_('textures', f), check_existing=True); t.image.pack()
    if data: t.image.colorspace_settings.name = 'Non-Color'
    return t
for mn, (kind, _, k_) in SURF.items():
    nt = bpy.data.materials[mn].node_tree; b = nt.nodes['Principled BSDF']; t = image(nt, kind+'_r.png'); s_ = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs[0], s_.inputs[0]); nt.links.new(s_.outputs[1], b.inputs['Roughness']); t = image(nt, kind+'_n.png'); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = k_; nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
for mn, f in (('PCB_Green', 'pcb.png'), ('LCD_Green', 'lcd.png')): nt = bpy.data.materials[mn].node_tree; nt.links.new(image(nt, f, False).outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])

# 内部の高さの地図 (ビューアで、低い所ほど影を濃くするために使う)
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get(); V_, F_ = [], []; HX, HY = 110, 135
for o in CASE.children:
    if o.type == 'MESH' and not o.name.startswith(('Band', 'Lug')): M = o.matrix_basis; n = len(V_); V_ += [M@v.co for v in o.data.vertices]; F_ += [[n+i for i in f.vertices] for f in o.data.polygons]
bv = BVHTree.FromPolygons(V_, F_); H = np.full((HY, HX), -10.)
for j in range(HY):
    for i in range(HX): h = bv.ray_cast(Vector((-22+(i+.5)*.4, 27-(j+.5)*.4, 5)), Vector((0, 0, -1)))[0]; H[j, i] = h.z if h else -10
Image.fromarray(np.dstack([np.clip((gf(H, s, mode='nearest')+12)/12*255, 0, 255) for s in (1.6, 4.5, 9)]).astype('uint8')).save(P_('textures/height.png'))

# ───────── 組み立て姿勢と分解姿勢 (分解はイラストから逆算)
Q = lambda rv: (lambda q: Quaternion((q[3], q[0], q[1], q[2])))(Ro.from_rotvec(rv).as_quat()); E = LAY['pose']; I_ = Quaternion((1, 0, 0, 0))
cdx = un(1585, 1315, -10.5); plateR = Quaternion(Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0))).to_quaternion())
KF = {  # 部品: [(フレーム, 位置, 向き)]
 'CD': [(0, (0, -7, -8.1), I_), (24, (0, -44, -8.3), I_), (40, (cdx[0], cdx[1], -10.5), I_)],
 'Protector': [(12, (0, 12.4, 1.15), I_), (30, (0, 14, 14), Q((.7, 0, 0))), (52, E['Protector']['pos'], Q(E['Protector']['rv']))],
 'LCD': [(26, (0, 12.4, -1.25), I_), (46, (8, 14, 16), I_), (72, E['LCD']['pos'], Q(E['LCD']['rv']))],
 'Keypad': [(36, (0, -14.4, -1.45), I_), (54, (10, -15, 14), I_), (80, E['Keypad']['pos'], Q(E['Keypad']['rv']))],
 'Pickup': [(44, (-28.6, 1, -12.3), plateR), (70, (-60, 1, -9), plateR), (96, E['Pickup']['pos'], Q(E['Pickup']['rv']))]}
for nme, ks in KF.items():
    o = PARTS[nme]; o.rotation_mode = 'QUATERNION'; seq = ks+[(240-f+0, p, q) for f, p, q in ks[::-1]]
    for f, p, q in seq: o.location = p; o.rotation_quaternion = q; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)
scene.frame_start, scene.frame_end = 0, 240; scene.frame_set(96)
bpy.ops.object.select_all(action='DESELECT')
for o in col.objects: o.select_set(True)
root.scale = (.001,)*3; bpy.context.view_layer.update(); bpy.ops.export_scene.gltf(filepath=P_('cdwatch.glb'), use_selection=True, export_apply=True, export_animation_mode='SCENE', export_force_sampling=True, export_frame_range=True, export_optimize_animation_size=False); root.scale = (1,)*3
def merge_anims(path):           # 部品ごとのアニメーションを1本 (Explode) にまとめる
    import struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); rest = b[20+n:]; A = {'name': 'Explode', 'channels': [], 'samplers': []}
    for a in j['animations']: k = len(A['samplers']); A['samplers'] += a['samplers']; A['channels'] += [{**c, 'sampler': c['sampler']+k} for c in a['channels']]
    j['animations'] = [A]; js = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); js += b' '*(-len(js) % 4); open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20+len(js)+len(rest))+struct.pack('<I4s', len(js), b'JSON')+js+rest)
    tm = [j['accessors'][s['input']] for s in A['samplers']]; assert all(abs(a['max'][0]-10) < .01 and abs(a['min'][0]) < .01 for a in tm), [(a['min'], a['max']) for a in tm]; names = {j['nodes'][c['target']['node']]['name'] for c in A['channels']}; assert names >= set(KF), names
merge_anims(P_('cdwatch.glb'))
# Blender では歯車と CD も回る (glb には入れない)
for o, k in [(G['Gear_Gold_L'], 1.), (G['Gear_Steel'], -32/22), (G['Gear_Gold_S'], -32/9), (G['Gear_Gold_M'], 32/24), (disc, 6.545)]+[(o_, (-1)**i*1.7) for i, o_ in enumerate(XG)]: d = o.driver_add('rotation_euler', 2).driver; d.type = 'SCRIPTED'; d.expression = f'frame*{.03*k:.5f}'; assert d.is_simple_expression
nt = GLASS.node_tree; nt.nodes.clear(); g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); fr = nt.nodes.new('ShaderNodeValue'); fr.outputs[0].default_value = .07; o_ = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0])
for mn, a_ in (('Gear_Brass', .75), ('Gear_Steel', .75), ('Platter_Grey', .8), ('Battery', .6), ('CD_Rainbow', .85)):
    nt = bpy.data.materials[mn].node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Anisotropic'].default_value = a_; tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'RADIAL'; tg.axis = 'Z'; nt.links.new(tg.outputs[0], b.inputs['Tangent'])
b = CDM.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = .62; b.inputs['Coat Weight'].default_value = .5; b.inputs['Roughness'].default_value = .24
nt = CDM.node_tree; tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); N = nt.nodes.new; u_ = N('ShaderNodeUVMap'); ge = N('ShaderNodeNewGeometry'); sx = N('ShaderNodeSeparateXYZ'); ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = 2.6; ma.inputs[2].default_value = 2.6*.414; vr = N('ShaderNodeVectorRotate'); vr.rotation_type = 'Z_AXIS'; vr.inputs['Center'].default_value = (.5, .5, 0)
for a_, b_ in ((ge.outputs['Incoming'], sx.inputs[0]), (sx.outputs[0], ma.inputs[0]), (ma.outputs[0], vr.inputs['Angle']), (u_.outputs[0], vr.inputs['Vector']), (vr.outputs[0], tx.inputs[0])): nt.links.new(a_, b_)      # 見る向きで虹が回る
# 鏡面: 磨いた銀の鏡 (虹が薄く乗る) に、溝の方向へ伸びる虹色の反射を重ねる
b.inputs['Metallic'].default_value = 1; b.inputs['Coat Weight'].default_value = 0; b.inputs['Roughness'].default_value = .26
mr = N('ShaderNodeBsdfPrincipled'); mr.inputs['Metallic'].default_value = 1; mr.inputs['Roughness'].default_value = .018; mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[0].default_value = .38; mx.inputs[6].default_value = (.93, .95, .98, 1)
nt.links.new(tx.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], mr.inputs['Base Color']); ms = N('ShaderNodeMixShader'); ms.inputs[0].default_value = .36; nt.links.new(mr.outputs[0], ms.inputs[1]); nt.links.new(b.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
exec(open(P_('studio.py')).read())
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=P_('cdwatch.blend'), compress=True)
nan = sum(int(np.isnan(np.array([v.co for v in o.data.vertices])).any()) for o in col.objects if o.type == 'MESH')
print('objects', len(col.objects), 'tris', sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in col.objects if o.type == 'MESH'), 'nan', nan)
