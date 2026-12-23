"""紫のデジタル腕時計の3Dモデルを Blender (bpy) で組み立てる。

  python build_digital.py       # bpy, scipy, pillow が必要
出力: watch_digital.blend / watch_digital.glb     1 unit = 1 mm (glb は実寸 m)
座標: 液晶のほぼ中央が原点、+Z = 風防側、+Y = 12時側。寸法は写真からの推定 (本体幅 約 42 mm)。
"""
import bpy, bmesh, os, math
import numpy as np
from mathutils import Matrix, Vector
from scipy.interpolate import CubicSpline, LinearNDInterpolator, PchipInterpolator
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); P_ = lambda *a: os.path.join(HERE, *a); pi = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
col = bpy.data.collections.new('Watch'); scene.collection.children.link(col)
root = bpy.data.objects.new('Watch', None); col.objects.link(root)

# ───────── テクスチャ (液晶の地と印刷 / ナイロンの織り目)
LX0, LX1, LY0, LY1 = -15.5, 15.5, -7.6, 9.6; PX = 64                # 液晶板の範囲 (mm) と解像度 (px/mm)
FX, FY, FPB, FPS = 1.086, 43.869, .01086, .0107      # 数字の扇の中心と、1マスの角度 (大 / 秒)
fr = lambda j, big: 40.815+.7917*j-.00498*j*j if big else 36.5+.58*j      # 行の境目の半径
def lcd_texture():
    w, h = int((LX1-LX0)*PX), int((LY1-LY0)*PX); y, x = np.mgrid[0:h, 0:w]; X = LX0+(x+.5)/PX; Y = LY1-(y+.5)/PX
    k = np.clip((X+Y*.4+16)/32, 0, 1)[..., None]
    c = np.array([72, 172, 28.])*(1-k)+np.array([106, 166, 48.])*k
    yb = np.interp(X, [-15.5, -14, -12, -10, -6, 0, 4, 9, 13], [-6, -2.6, 1.6, 3.9, 5.2, 6.9, 6.4, 5.4, 3.6]); q = np.clip((Y-yb+1.5)/2.6, 0, 1); q = q*q*(3-2*q)       # 上側と左肩は視野角で黒く沈む
    d = (1-np.interp(X, [-15, -2, 3, 13], [.93, .9, .7, .5])*q)[..., None]
    ga = np.arctan2(X-FX, FY-Y)/FPB; gr = (np.hypot(X-FX, FY-Y)-40.815)/.745; g = 1-.03*((np.mod(ga, 1) < .1) | (np.mod(gr, 1) < .07))[..., None]
    im = Image.fromarray(np.clip(c*d*g, 0, 255).astype('uint8')); D = ImageDraw.Draw(im)
    T = lambda x, y: ((x-LX0)*PX, (LY1-y)*PX); K = (5, 14, 9)
    f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 200)        # TIMEX (横に広い太字)
    t = Image.new('L', (1000, 260)); ImageDraw.Draw(t).text((40, 20), 'TIMEX', 255, font=f, stroke_width=3); t = t.crop(t.getbbox()).resize((int(4.65*PX), int(1.02*PX)), 3)
    p = T(-.2-4.65/2, -5.06+.5); im.paste(K, (int(p[0]), int(p[1])), t)
    def ln(pts, w): q = [T(*a) for a in pts]; D.line(q, K, int(w*PX), joint='curve'); [D.ellipse((a-w*PX/2, b-w*PX/2, a+w*PX/2, b+w*PX/2), K) for a, b in (q[0], q[-1])]
    def el(cx, cy, r, w=0, ry=None): a, b = T(cx-r, cy+(ry or r)), T(cx+r, cy-(ry or r)); D.ellipse((*a, *b), **({'outline': K, 'width': int(w*PX)} if w else {'fill': K}))
    el(-11, 1.4, .62, .16); ln([(-11, 1.75), (-11, 1.4), (-10.75, 1.25)], .12)                          # アラームのアイコン
    for s in (-1, 1): ln([(-11+s*.72, 1.95), (-11+s*.35, 2.3)], .22); ln([(-11+s*.45, .85), (-11+s*.68, .55)], .16)
    el(11.4, -2.0, .46, 0, .35); ln([(11.76, -1.9), (12.0, -.45)], .16); D.polygon([T(*a) for a in ((11.9, -.35), (12.8, -.42), (12.62, -.95), (12.0, -.8))], K)    # 音符
    im.save(P_('textures/lcd.png'))
def weave_texture():
    W_, H_ = 640, 256; y, x = np.mgrid[0:H_, 0:W_]; u = x/W_*10; v = y/H_*4; rg = np.random.default_rng(3); ri = v.astype(int) % 4
    jit = rg.uniform(-.16, .16, (4, 10)); amp = rg.uniform(.65, 1.15, (4, 10)); ph = np.array([0, .45, .1, .6])[ri]; fv = v % 1; rib = np.abs(np.sin(pi*fv))**.6
    uu = u+ph+.35*(fv-.5); k = np.floor(uu).astype(int) % 10; f = np.clip(uu % 1-.5-jit[ri, k]*.5, -.5, .5); bead = np.sqrt(np.clip(1-(f/.52)**2, 0, 1))*amp[ri, k]
    fib = .5+.5*np.sin(2*pi*(u*6+v*2.0)); H = rib*(.55+.5*bead+.05*fib); H = np.pad(H, 8, mode='wrap'); H = np.asarray(gaussian_filter(H, 1.3))[8:-8, 8:-8]
    gx, gy = np.roll(H, -1, 1)-np.roll(H, 1, 1), np.roll(H, -1, 0)-np.roll(H, 1, 0); N = np.dstack([-gx*7, gy*5, np.ones_like(H)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    Image.fromarray((N*127.5+127.5).astype('uint8')).save(P_('textures/weave_n.png'))
    v_ = 5+56*np.clip(H, 0, 1.1)**1.7; Image.fromarray(np.dstack([v_, v_*1.05, v_*1.2]).astype('uint8')).save(P_('textures/weave.png'))
lcd_texture(); weave_texture()

# ───────── マテリアル
lin = lambda c: [((v/255+.055)/1.055)**2.4 if v/255 > .04 else v/255/12.92 for v in c]
def mat(name, color, metal=0., rough=.5, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = lin(color)
    b.inputs['Base Color'].default_value = (*c, 1); m.diffuse_color = (*c, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return m
def tex(m, f, normal=None):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    def I(p): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P_('textures', p)); t.image.pack(); return t
    nt.links.new(I(f).outputs[0], b.inputs['Base Color'])
    if normal: t = I(normal); t.image.colorspace_settings.name = 'Non-Color'; n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], n.inputs['Color']); nt.links.new(n.outputs[0], b.inputs['Normal'])
PAINT = mat('Paint_Purple_Metallic', (88, 56, 150), .72, .37, Coat_Weight=1., Coat_Roughness=.27)
def flakes(m):      # メタリック塗装の粒 (Blender 用。glb には出ない): 細かい粒 + まばらな大粒
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new; g = nt.nodes.new('ShaderNodeTexCoord'); acc = nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal']
    for sc, k_ in ((15, .24), (7, .13)):
        v = nt.nodes.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = sc; s = nt.nodes.new('ShaderNodeVectorMath'); s.operation = 'SUBTRACT'; s.inputs[1].default_value = (.5,)*3
        k = nt.nodes.new('ShaderNodeVectorMath'); k.operation = 'SCALE'; k.inputs['Scale'].default_value = k_; a = nt.nodes.new('ShaderNodeVectorMath'); a.operation = 'ADD'
        L(g.outputs['Object'], v.inputs['Vector']); L(v.outputs['Color'], s.inputs[0]); L(s.outputs[0], k.inputs[0]); L(k.outputs[0], a.inputs[0]); L(acc, a.inputs[1]); acc = a.outputs[0]
    q = nt.nodes.new('ShaderNodeVectorMath'); q.operation = 'NORMALIZE'; L(acc, q.inputs[0]); L(q.outputs[0], b.inputs['Normal'])
flakes(PAINT)
PAINT_IN = mat('Paint_Purple_Inner', (72, 34, 88), .55, .46, Coat_Weight=.25, Coat_Roughness=.3); flakes(PAINT_IN)      # 窓へ落ちる内壁 (実物は光が届かず沈んで見える)
def edge_tint(m, face, edge, blend, add=None):      # 見る角度で色が変わる (Blender 用。glb 書き出しの後に付ける)
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; w_ = nt.nodes.new('ShaderNodeLayerWeight'); w_.inputs['Blend'].default_value = blend; x = nt.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'
    x.inputs[6].default_value = (*lin(face), 1); x.inputs[7].default_value = (*lin(edge), 1); nt.links.new(w_.outputs['Facing'], x.inputs[0]); nt.links.new(x.outputs[2], b.inputs['Base Color'])
    if add: nt.links.new(x.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = add
CASE = mat('Case_Translucent_Purple', (118, 74, 168), 0, .38, Transmission_Weight=.35, IOR=1.4, Coat_Weight=.25, Coat_Roughness=.25)
LAV = mat('Button_Lavender', (216, 186, 236), 0, .3, Subsurface_Weight=.15, Subsurface_Radius=(1, .7, 1))
PRINT = mat('Print_Lavender', (204, 158, 232), 0, .5); INK = mat('Print_Dark', (44, 26, 62), 0, .5)
GAP = mat('Gasket_Black', (10, 8, 16), 0, .6); RIM = mat('Lens_Edge_Green', (176, 174, 188), .8, .2)
SEG = mat('LCD_Segment', (3, 12, 8), 0, .8, Specular_IOR_Level=.05); STEEL = mat('Steel', (214, 210, 206), 1, .16); BACK = mat('Steel_Brushed', (150, 152, 158), 1, .36)
GLASS = mat('Crystal', (255, 255, 255), 0, 0, IOR=1.45, Transmission_Weight=1.)
LCD = mat('LCD', (110, 190, 45), 0, .55, Specular_IOR_Level=.2); tex(LCD, 'lcd.png'); NYL = mat('Nylon_Black', (30, 31, 34), 0, .85, Specular_IOR_Level=.25); tex(NYL, 'weave.png', 'weave_n.png')
b = LCD.node_tree.nodes['Principled BSDF']; LCD.node_tree.links.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .10

# ───────── メッシュ補助
def add(name, V, F, m, angle=None, uv=None, parent=root, weld=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
    if uv is not None:
        l = me.uv_layers.new(name='UV'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', np.asarray(uv, float)[vi].ravel())
    me.materials.append(m); bm = bmesh.new(); bm.from_mesh(me)
    if weld: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.update()
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = parent; smooth(o, angle); return o
def smooth(o, angle):
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True)
    if angle == 0: bpy.ops.object.shade_flat()
    elif angle: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    else: bpy.ops.object.shade_smooth()
    o.select_set(False)
def rings(name, R, m, caps=True, close=False, **k):       # 同じ点数の輪を順に張る
    n = len(R[0]); V = np.concatenate(R); q = len(R)
    F = [(i*n+j, i*n+(j+1) % n, ((i+1) % q)*n+(j+1) % n, ((i+1) % q)*n+j) for i in range(q if close else q-1) for j in range(n)]
    if caps and not close:
        V = list(V)
        for i, r in ((0, R[0]), (q-1, R[-1])): V.append(np.mean(r, 0)); c = len(V)-1; F += [(i*n+j, i*n+(j+1) % n, c) for j in range(n)]
    return add(name, V, F, m, **k)
xyz = lambda P, z: np.column_stack([P, np.broadcast_to(z, len(P))])
def flat(name, polys, zf, m, thick=0, holes=False):       # 多角形群を zf(x,y) の面に載せる
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'FRONT'
    for p in polys: s = c.splines.new('POLY'); s.points.add(len(p)-1); s.use_cyclic_u = True; [setattr(s.points[i], 'co', (*q, 0, 1)) for i, q in enumerate(p)]
    return drape(name, c, zf, m)
def drape(name, curve, zf, m, warp=None):
    t = bpy.data.objects.new('t', curve); scene.collection.objects.link(t); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); V = np.array([v.co[:2] for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(t); V = warp(V) if warp else V; return add(name, xyz(V, zf(V[:, 0], V[:, 1])), F, m)

# ───────── 輪郭: 角度 θ の関数 (0 = 3時側, 左右対称)
N = 720; TH = np.linspace(0, 2*pi, N, endpoint=False); C0 = np.array([0., 1.2])
def outline(half, soft):          # half: 12時→6時の右半分の点。中心からの角度→半径にしてなめらかに補間
    H = np.array(half, float)-C0; a = np.unwrap(np.arctan2(H[:, 1], H[:, 0])); r = np.hypot(*H.T); a, r = np.r_[a, pi-a[-2:0:-1]-2*pi*0], np.r_[r, r[-2:0:-1]]
    a = np.mod(a, 2*pi); i = np.argsort(a); a, r = a[i], r[i]; f = CubicSpline(np.r_[a, a[0]+2*pi], np.r_[r, r[0]], bc_type='periodic')
    return gaussian_filter1d(f(np.mod(TH-a[0], 2*pi)+a[0]), soft, mode='wrap')
U = lambda *p: [(x/50.25, (495-v)/50.25) for x, v in p]
RW = outline(U((0, 20), (80, 36), (150, 76), (200, 119), (230, 124), (300, 129), (450, 155), (610, 222), (710, 335), (752, 480), (725, 610), (635, 712), (470, 790), (240, 840), (0, 852)), 1.6)
RO = outline([(0, 18.5), (5, 18.1), (10, 16.6), (15.5, 12.9), (18.8, 8.8), (20.9, 3.6), (21.3, -1), (20.2, -6), (16.6, -12), (12.2, -15.9), (7.5, -17.9), (0, -18.7)], 6)
DIR = np.column_stack([np.cos(TH), np.sin(TH)])
pol = lambda r: C0+DIR*np.asarray(r)[:, None] if np.ndim(r) else C0+DIR*r
def inset(d):                    # 窓の輪郭を法線方向に d 内側へ
    P = pol(RW); T = np.roll(P, -1, 0)-np.roll(P, 1, 0); n_ = np.column_stack([-T[:, 1], T[:, 0]]); n_ /= np.linalg.norm(n_, axis=1)[:, None]
    n_ = gaussian_filter1d(n_, 1+2*abs(d), axis=0, mode='wrap'); return P+n_*d

# ───────── 前面ボタン (しずく形)
Tl = [(74, 808), (90, 801), (150, 812), (300, 852), (450, 880), (570, 890), (630, 908), (664, 955), (673, 1030), (655, 1090), (610, 1125), (550, 1131), (470, 1096), (350, 1030), (230, 950), (130, 872)]
Tr = [(1482, 838), (1466, 826), (1420, 832), (1300, 867), (1150, 888), (1000, 898), (930, 925), (895, 972), (889, 1040), (905, 1095), (950, 1130), (1010, 1138), (1100, 1110), (1230, 1040), (1350, 955), (1440, 885)]
mm = lambda p: ((420+p[0]/2-812)/33.5, (930-1180-(p[1]-700)/2)/33.5)
def loop(pts, n=160):
    p = np.array([mm(q) for q in pts]); d = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.roll(p, -1, 0)-p, axis=1)))]
    q = CubicSpline(d, np.vstack([p, p[:1]]), bc_type='periodic')(np.linspace(0, d[-1], 2000)); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    q = np.column_stack([np.interp(np.linspace(0, s[-1], n, endpoint=False), s, q[:, i]) for i in (0, 1)]); a = q[:, 0]@np.roll(q[:, 1], -1)-q[:, 1]@np.roll(q[:, 0], -1); return q if a > 0 else q[::-1]
BT = {'Button_Bolt': loop(Tl), 'Button_Question': loop(Tr)}
def off(P, d):                   # 外側へ d
    T = np.roll(P, -1, 0)-np.roll(P, 1, 0); n_ = np.column_stack([T[:, 1], -T[:, 0]]); n_ /= np.linalg.norm(n_, axis=1)[:, None]; return P+gaussian_filter1d(n_, 1.2, axis=0, mode='wrap')*d
def sd(P, X):                    # 点群 X から輪郭 P への距離 (内側は 0)
    d = np.min(np.linalg.norm(X[:, None]-P[None, ::2], axis=2), 1); A, B = P, np.roll(P, -1, 0); y = X[:, 1:2]; c = (A[:, 1] > y) != (B[:, 1] > y)
    xi = A[:, 0]+(y-A[:, 1])*(B[:, 0]-A[:, 0])/np.where(B[:, 1] == A[:, 1], 1e-9, B[:, 1]-A[:, 1]); d[(c & (X[:, :1] < xi)).sum(1) % 2 == 1] = 0; return d

# ───────── ベゼル: 窓へ落ち込む漏斗 + 稜線 + ドーム + 12時側のフード
Z0, ZC, HOOD = 3.1, 5.4, 2.3
c4 = np.abs(np.cos(TH))**3; TC = .17+.24*c4; up = np.exp(-((TH-pi/2)/.42)**4)
TC = TC*(1-up)+.27*up; dn = np.exp(-((TH-1.5*pi)/.85)**4); TC = TC*(1-dn)+.035*dn      # 6時側は稜線が窓の縁まで寄る
def hood(X, Y):                  # フードの盛り上がり。x=±w(y) で折れ目になる
    q = np.clip((16.4-Y)/6.9, 0, 1.2); w = 4.95*np.clip(q, 1e-6, None)**.31; u = np.clip(np.abs(X)/w, 0, 1); return HOOD*np.clip(q, 0, 1)**.42*(1-u**2.3)**.62*(q > 0)*(Y > 0)
ts_in = np.r_[np.linspace(0, .84, 9), .88, .91, .94, .965, .985, 1]; ts_out = np.r_[np.linspace(0, .9, 62)[1:], 1-np.geomspace(.1, .0015, 22)[1:], 1]
rows = []
Pc = pol(RW+(RO-RW)*TC); Hc = hood(*Pc.T); zc = ZC-.35*np.clip(-DIR[:, 1], 0, 1)+Hc; hk = Hc/HOOD
for s in ts_in:
    P = pol(RW+(RO-RW)*TC*s); a_ = .86; f0 = s/(1-(1-a_)/2) if s < a_ else 1-(1-s)**2/(1-a_)/2/(1-(1-a_)/2); f0 = f0 if s < a_ else 1-(1-s)**2/((1-a_)*2-(1-a_)**2)   # 平らな斜面 + 小さな角丸
    f = (1-hk)*f0+hk*(.10*s+.90*(np.clip((s-.70)/.3, 0, 1)**.8))
    rows.append(xyz(P, Z0+(zc-Z0)*f))
for q in ts_out:
    P = pol(RW+(RO-RW)*(TC+(1-TC)*q)); base = ZC-.35*np.clip(-DIR[:, 1], 0, 1); z = base*(1-q**2.35)**(1/1.75)
    fade = np.clip((1-q)/.1, 0, 1); rows.append(xyz(P, z+hood(*P.T)*fade))
_q = np.linspace(0, 1, 160)**2.2; _w = 4.95*_q**.31; _y = 16.4-6.9*_q; HL = np.vstack([np.column_stack([-_w, _y])[::-1], np.column_stack([_w, _y])])
for r in rows[15:-14]:           # フードの輪郭に沿う細い溝
    i = np.where((r[:, 1] > 8.8) & (np.abs(r[:, 0]) < 5.8))[0]; A_, B_ = HL[:-1], HL[1:]; ab = B_-A_; P_x = r[i, None, :2]
    k_ = np.clip(((P_x-A_)*ab).sum(2)/np.maximum((ab**2).sum(1), 1e-12), 0, 1); g_ = np.linalg.norm(P_x-A_-ab*k_[..., None], axis=2).min(1); r[i, 2] -= .17*np.exp(-(g_/.17)**2)
for r in rows[1:-8]:             # ボタンのまわりの緩いくぼみ
    if r[:, 1].min() < -8:
        i = r[:, 1] < -7
        for P in BT.values(): r[i, 2] -= .42*np.exp(-(sd(P, r[i, :2])/.95)**2)
top = np.concatenate(rows[::1]); surf = LinearNDInterpolator(top[::2, :2]+1e-7*np.random.default_rng(0).random((len(top[::2]), 2)), top[::2, 2]); zs = lambda x, y: surf(np.asarray(x), np.asarray(y))
ob = pol(RO); lower = [xyz(C0+(ob-C0)*k, z) for k, z in ((.999, -.35), (.99, -.8), (.96, -1.05), (.90, -1.1))]
wall = [xyz(inset(-.0), z) for z in (-1.1, 1., 2.6)]
bezel = rings('Bezel', wall+rows+lower, PAINT, close=True, angle=38); bezel.data.materials.append(PAINT_IN)
_i = [p.index for p in bezel.data.polygons if p.index < N*(3+len(ts_in)-1)]
for k in _i: bezel.data.polygons[k].material_index = 1

def boolean(o, cut):
    m = o.modifiers.new('b', 'BOOLEAN'); m.operation = 'DIFFERENCE'; m.object = cut; m.solver = 'EXACT'; bpy.context.view_layer.objects.active = o
    n0 = len(o.data.polygons); bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cut); assert len(o.data.polygons) != n0, 'boolean failed'
for name, P in BT.items():
    G = off(P, .2); z_ = float(np.nanmean(zs(*G.T))); boolean(bezel, rings('cut', [xyz(G, z_-1.7), xyz(G, z_+4)], GAP))
    rings(name+'_Gap', [xyz(G, z_-1.68), xyz(G*.5+G.mean(0)*.5, z_-1.68)], GAP, caps=True)
    e = zs(*P.T); cx = P.mean(0); a = np.column_stack([P, np.ones(len(P))]); co = np.linalg.lstsq(a, e, rcond=None)[0]; pl = lambda Q, c=co: Q@c[:2]+c[2]     # 面に沿う平面
    R = [xyz(off(P, -.02), pl(P)-1.6)]
    for d, h in ((0, .1), (-.03, .25), (-.10, .38), (-.22, .47), (-.40, .52)): Q = off(P, d); R.append(xyz(Q, pl(Q)+h))
    Q0 = off(P, -.40)
    for k in (.85, .6, .3): Q = cx+(Q0-cx)*k; R.append(xyz(Q, pl(Q)+.52+.10*(1-k**2)))
    rings(name, R, LAV, angle=50); BT[name] = (lambda x, y, c=co: c[0]*x+c[1]*y+c[2]+.655)
smooth(bezel, 38)
bolt = [(185, 876), (205, 873), (330, 912), (430, 938), (413, 975), (520, 996), (510, 1030), (566, 1056), (556, 1068), (448, 1046), (466, 1010), (348, 990), (366, 957), (240, 924)]
flat('Print_Bolt', [np.array([mm(p) for p in bolt])], BT['Button_Bolt'], INK)
def ribbon(pts, w, n=60):
    p = np.array([mm(q) for q in pts]); t = np.arange(len(p)); q = CubicSpline(t, p)(np.linspace(0, len(p)-1, n)); T = np.gradient(q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; k = np.column_stack([-T[:, 1], T[:, 0]])*w/2; return np.vstack([q+k, (q-k)[::-1]])
flat('Print_Question', [ribbon([(1036, 990), (1046, 962), (1090, 954), (1124, 972), (1112, 1004), (1078, 1016), (1074, 1036)], .58), np.array([mm(p) for p in ((1062, 1052), (1100, 1052), (1100, 1090), (1062, 1090))])], BT['Button_Question'], INK)

# ───────── ベゼルの印刷 (弧に沿う文字)
FONT = bpy.data.fonts.load(P_('fonts/Michroma.ttf'))
def text(name, s, size, arc, sx=1., bold=.03):
    c = bpy.data.curves.new(name, 'FONT'); c.body = s; c.font = FONT; c.size = size; c.offset = bold; c.align_x = 'LEFT'; c.resolution_u = 3
    drape(name, c, lambda x, y: zs(x, y)+.035, PRINT, warp=lambda V: arc(V*[sx, 1]))
def on_arc(x0, x1, yf, top_up):   # x0→x1 の曲線 yf(x) を基線にする
    X = np.linspace(x0, x1, 400); Y = yf(X); S_ = np.r_[0, np.cumsum(np.hypot(np.diff(X), np.diff(Y)))]
    def f(V):
        s = V[:, 0]-V[:, 0].min(); s = s*(S_[-1]/s.max()); x = np.interp(s, S_, X); y = yf(x); d = (yf(x+.01)-yf(x-.01))/.02; n_ = np.hypot(d, 1); return np.column_stack([x-d/n_*V[:, 1], y+V[:, 1]/n_])
    return f
q3 = lambda a: (lambda x: np.polyval(a, x))
up_ = np.polyfit([-9.1, -6, -2.75], [14.15, 15.05, 15.75], 2); text('Text_Shock', 'SHOCK', 1.35, on_arc(-9.2, -2.75, q3(up_), 1))
up_ = np.polyfit([3.3, 6.2, 9.7], [15.3, 14.75, 13.3], 2); text('Text_Resist', 'RESIST', 1.35, on_arc(3.3, 9.7, q3(up_), 1))
lo = np.polyfit([-8.2, 0, 8.6], [-16.2, -17.45, -16.2], 2); text('Text_H2O', 'H   O RESIST • 100M', 1.12, on_arc(-8.3, 8.6, q3(lo), 1))
text('Text_H2O_Sub', '2', .85, on_arc(-7.05, -6.25, lambda x: np.polyval(lo, x)-.18, 1))

# ───────── 液晶・縁・風防
ZL = 1.55
W1 = inset(.95); frame = rings('LCD_Frame', [xyz(inset(.06), 2.9), xyz(inset(.35), 2.9), xyz(inset(.55), 2.6), xyz(W1, 1.9), xyz(W1, ZL-.05), xyz(inset(.06), ZL-.05)], RIM, close=True, angle=40)
for i in range(1, 9):               # 端は少しずつ緑にする
    c = np.array([110, 118, 122])*(1-i/8)+np.array([70, 196, 118])*(i/8); e = mat(f'Lens_Edge_Lit_{i}', c, .85*(1-i/8), .25); b = e.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*lin(c), 1); b.inputs['Emission Strength'].default_value = .12*i/8; frame.data.materials.append(e)
for p in frame.data.polygons:         # 液晶の光が回り込む縁 (6時側〜右) は緑に光る
    if p.center.z > 2.7 and p.normal.z > .5:
        a_ = math.degrees(math.atan2(p.center.y-C0[1], p.center.x)); p.material_index = int(np.clip(min((a_+172)/32, (34-a_)/40), 0, 1)*8+.5)
G = inset(.8); n = len(G); uvf = lambda V: np.column_stack([(V[:, 0]-LX0)/(LX1-LX0), (V[:, 1]-LY0)/(LY1-LY0)])
V = np.vstack([xyz(G, ZL), [[*G.mean(0), ZL]]]); add('LCD_Panel', V, [(j, (j+1) % n, n) for j in range(n)], LCD, uv=uvf(V))
dome = lambda P: .55*(1-np.clip(np.linalg.norm((P-C0)/[15.2, 8.6], axis=1), 0, 1)**2)
R = [xyz(inset(.10), 2.95)]
for d, h in ((.08, 3.75), (.11, 3.93), (.18, 4.03), (.28, 4.05), (.38, 4.0), (.46, 3.86), (.52, 3.78), (.60, 3.80), (.68, 3.90), (.78, 3.92), (.90, 3.84), (1.02, 3.72), (1.2, 3.68)): R.append(xyz(inset(d), h))
E = inset(1.2)
for k in (.9, .78, .65, .52, .39, .27, .16, .08, .03, .008): Q = C0+(E-C0)*k; R.append(xyz(Q, 3.68+dome(Q)-dome(E)*k*k))       # 中心は水平になめらかに (数字がゆがまないように)
crystal = rings('Crystal', R, GLASS, angle=60)
ob2 = C0+(ob-C0)*np.column_stack([1+.012*np.ones(N), 1.012+.034*np.abs(DIR[:, 1])**2])       # 12時・6時側は肩が見える
body = [xyz(C0+(ob2-C0)*k, z) for k, z in ((.93, -.75), (.965, -.72), (.985, -.8), (.997, -1.0), (1.003, -1.4), (1.004, -2.4), (.995, -4.2), (.97, -5.6), (.92, -6.6), (.84, -7.3), (.74, -7.5))]
rings('Case', body, CASE, angle=60)
# ラグ (角のように下がる半透明の樹脂)
def lug(name, sx, sy):
    ys = np.array([8, 12, 15, 18, 21, 23.2, 24.2, 24.7, 24.9]) if sy > 0 else np.array([8, 12, 14.5, 17, 19.6, 21.6, 22.5, 22.9, 23.05])
    xo = np.array([16., 16.1, 16., 15.5, 14.8, 13.9, 13.1, 12.2, 11.4]); xi = np.array([9.45]*6+[9.5, 9.6, 9.9]); zt = np.array([-.6, -.6, -.7, -1.5, -2.7, -4.2, -5.3, -6., -6.4]); zb = np.array([-7.3, -7.5, -7.8, -8.3, -8.6, -8.7, -8.5, -8.1, -7.5])
    t = np.linspace(0, 8, 41); f = [PchipInterpolator(range(9), a)(t) for a in (ys, xo, xi, zt, zb)]; a = np.linspace(0, 2*pi, 72, endpoint=False); R = []
    for y, o, i, tp, bt in zip(*f): c, s = np.cos(a), np.sin(a); e = np.where(c < 0, 2/7, 2/2.7); x_ = np.sign(c)*abs(c)**e; tilt = -.16*(np.clip(x_, 0, 1)**2)*(s > 0); R.append(np.column_stack([sx*((o+i)/2+(o-i)/2*x_), np.full(len(a), sy*y), (tp+bt)/2+(tp-bt)/2*(np.sign(s)*abs(s)**e+tilt)]))
    rings(name, R, CASE, angle=60)
for sx in (-1, 1):
    for sy in (-1, 1): lug('Lug_'+('12' if sy > 0 else '6')+('R' if sx > 0 else 'L'), sx, sy)
# 側面ボタン: 本体の縁から膨らむ樹脂ドーム
def side(name, px, py, L, H_=2.45):
    d = np.array([(px-812)/33.5, (930-py)/33.5])-C0; i = int(round((math.atan2(d[1], d[0]) % (2*pi))/(2*pi)*N)) % N
    T = ob[(i+8) % N]-ob[(i-8) % N]; T /= np.linalg.norm(T); nr = np.array([T[1], -T[0]]); a = np.linspace(-.12, pi+.12, 72); c, s = np.cos(a), np.sin(a)
    X = np.r_[np.sign(c)*abs(c)**.92*L, np.linspace(-L*.97, L*.97, 26)[1:-1]]; Y = np.r_[H_*np.sign(s)*abs(s)**.86, np.full(24, -1.6)]; cX, cY = 0, .3; R = []
    def sec(ins, z): f = lambda v, m: v*(1-ins/m); return np.column_stack([ob[i]+T*f(X, L)[:, None]+nr*(np.where(Y > 0, f(Y, H_), Y))[:, None], np.full(len(X), z)+(-.10*np.clip(Y, 0, 9)**1.0 if z > -2 else .05*np.clip(Y, 0, 9))])
    zt, zb = .55, -4.3
    for ins, z in ((.95, zb), (.45, zb+.12), (.14, zb+.42), (0, zb+.9), (0, zt-1.0), (.10, zt-.62), (.30, zt-.34), (.58, zt-.15), (.80, zt-.06), (1.0, zt-.02)): R.append(sec(ins, z))
    for k in (.6, .3): Q = R[-1].copy() if k == .6 else R[-1]; m = np.append(ob[i]+nr*.3, 0); q_ = sec(1.0, zt); q_[:, :2] = m[:2]+(q_[:, :2]-m[:2])*k; q_[:, 2] = zt+.04*(1-k)-.10*np.clip((q_[:, :2]-ob[i])@nr, 0, 9); R.append(q_)
    rings(name, R, LAV, angle=40)
side('Side_10', 160, 670, 4.3); side('Side_8', 150, 1205, 4.4); side('Side_2', 1464, 690, 4.3); side('Side_4', 1450, 1225, 4.4)
# 裏ぶた (写真に無いので推定)
a = np.linspace(0, 2*pi, 128, endpoint=False); cc = np.column_stack([np.cos(a), np.sin(a)])
rings('Case_Back', [xyz(cc*r_, z) for r_, z in ((14.5, -7.2), (14.5, -7.75), (14.2, -7.95), (12.6, -7.95), (12.4, -8.1), (.5, -8.1))], BACK, angle=30)
for i in range(4):
    t = pi/4+i*pi/2; q = np.linspace(0, 2*pi, 32, endpoint=False); p = 13.4*np.array([math.cos(t), math.sin(t)]); rings(f'Back_Screw_{i+1}', [xyz(p+.75*np.column_stack([np.cos(q), np.sin(q)])*k, z) for k, z in ((1, -7.8), (1, -8.1), (.85, -8.2))], STEEL, angle=30)
def cyl(name, p, q, r, m):
    p, q = Vector(p), Vector(q); M = (q-p).to_track_quat('Z', 'Y').to_matrix(); t = np.linspace(0, 2*pi, 24, endpoint=False)
    rings(name, [np.array([p.lerp(q, k)+M@Vector((r*math.cos(x), r*math.sin(x), 0)) for x in t]) for k in (0, 1)], m, angle=40)
for s_ in (19.4, -18.2): cyl('Spring_Bar_'+('12' if s_ > 0 else '6'), (-10, s_, -6.4), (10, s_, -6.4), .75, STEEL)

# ───────── NATO ストラップ (12時側→手首→6時側の輪)
SP = np.array([(0, -9.0), (12, -9.0), (16.6, -7.9), (19.6, -5.0), (22.8, -5.0), (26.2, -8.2), (29.2, -14.8), (31, -24), (29.4, -34), (23.5, -43.5), (13, -49.5), (0, -51.5)], float)
lp = np.vstack([SP, (SP[1:-1]*[-1, 1])[::-1], SP[:1]]); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(lp, axis=0), axis=1))]
q = CubicSpline(t, lp, bc_type='periodic')(np.linspace(0, t[-1], 8000)); sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; PER = sl[-1]
def at(s, h):     # 輪に沿った位置 s (0 = 裏ぶた中央, + = 12時側) と外向き高さ h → (y, z)
    s = np.mod(s, PER); g = lambda s: np.column_stack([np.interp(np.mod(s, PER), sl, q[:, i]) for i in (0, 1)]); p = g(s); T = g(s+.4)-g(s-.4); T /= np.linalg.norm(T, axis=1)[:, None]; return p+np.column_stack([-T[:, 1], T[:, 0]])*np.asarray(h)[:, None]
RIB = 1.3; WS = 9.2; TS = .62
def strap(name, s0, s1, h0=0., closed=False, tip=False):
    n_ = round((s1-s0)/RIB); S_ = np.linspace(s0, s1, n_*8+1); f = np.arange(n_*8+1)/8; rb = .24*np.abs(np.sin(pi*f))**.6
    prof = [(-1, -.5), (-1, .5), (-.985, .85), (-.95, 1.), (-.5, 1), (0, 1), (.5, 1), (.95, 1.), (.985, .85), (1, .5), (1, -.5), (.985, -.85), (.95, -1.), (0, -1), (-.95, -1.), (-.985, -.85)]
    k_ = len(prof); V, uv = [], []
    for (x, h) in prof:
        w = WS*np.ones_like(S_)
        if tip: d = np.clip((s0+WS*.9-S_)/(WS*.9), 0, 1); w = WS*np.sqrt(np.clip(1-d**2.4, .02, 1))
        p = at(S_, h0+h*(TS+rb)); V.append(np.column_stack([x*w, p])); uv.append(np.column_stack([(x*w+(1.2 if abs(h) < .7 else 0)*h)/3.6, f/4]))
    m_ = len(S_); V = np.concatenate(V); uv = np.concatenate(uv); F = [(i*m_+j, i*m_+j+1, ((i+1) % k_)*m_+j+1, ((i+1) % k_)*m_+j) for i in range(k_) for j in range(m_-1)]
    if not closed: F += [tuple(i*m_+e for i in range(k_)) for e in (0, m_-1)]
    return add(name, V, F, NYL, uv=uv, angle=70)
strap('Strap', 0, PER, closed=True)
# 6時側の表に出ている金具の位置
yy = at(np.linspace(PER*.55, PER, 4000), np.zeros(4000)); i6 = np.where((yy[:, 0] < -24.6) & (yy[:, 1] > -12))[0]; SK = np.linspace(PER*.55, PER, 4000)[i6[-1]]
strap('Strap_Tail', SK-30, SK+1.2, h0=1.72, tip=True)
def keeper(name, s, hi, w=1.45, r=.32):      # 角を丸めた金属の四角い環
    a = np.linspace(0, 2*pi, 96, endpoint=False); X = np.sign(np.cos(a))*abs(np.cos(a))**(2/9)*(WS+.55); H = (hi-1.05)/2+np.sign(np.sin(a))*abs(np.sin(a))**(2/5)*((hi+1.05)/2+.45); R = []
    for g in np.linspace(0, 2*pi, 20, endpoint=False):
        c, s_ = np.cos(g), np.sin(g); k = np.sign(s_)*abs(s_)**.7*w; o_ = r*np.sign(c)*abs(c)**.7; p = at(s+k*np.ones(96), H+o_*np.sin(a)); R.append(np.column_stack([X+o_*np.cos(a), p]))
    rings(name, R, STEEL, close=True, angle=50)
keeper('Keeper_1', SK, 2.6); keeper('Keeper_2', SK-17, 2.6)
SB = PER*.5+4; keeper('Buckle_Frame', SB, 1.6, w=.9, r=.6); keeper('Buckle_Front', SB-7, 1.6, w=.9, r=.6)
for sg in (-1, 1): p = at(np.array([SB, SB-7.]), np.array([1.4, 1.4])); cyl('Buckle_Side_'+('R' if sg > 0 else 'L'), (sg*(WS+.75), *p[0]), (sg*(WS+.75), *p[1]), .75, STEEL)
p = at(np.array([SB, SB-7.4]), np.array([1.5, 2.6])); cyl('Buckle_Tongue', (0, *p[0]), (0, *p[1]), .55, STEEL)

# ───────── 液晶の数字: 7セグメント配置のドット。桁ごとに 0〜9 の物を作り、時刻で出し分ける
SEGS = {0: 'abcdef', 1: 'I', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgecd', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg'}
def cells(d, big):               # (列, 行) の集合。大: 7x10 (線幅2)、小: 5x5 (線幅1)
    W_, H_, w, mid = (7, 10, 2, 4) if big else (5, 5, 1, 2); r = set()
    for g in SEGS[d]:
        xs, ys = {'a': (range(W_), range(w)), 'd': (range(W_), range(H_-w, H_)), 'g': (range(W_), range(mid, mid+1)), 'f': (range(w), range(mid+1)), 'e': (range(w), range(mid, H_)), 'b': (range(W_-w, W_), range(mid+1)), 'c': (range(W_-w, W_), range(mid, H_)),
                  'I': (range(3, 5) if big else range(2, 3), range(H_))}[g]; r |= {(x, y) for x in xs for y in ys}
        if g == 'I' and not big: r.add((1, 0))      # 秒の「1」には旗が付く
    return sorted(r)
# 数字は扇形に並ぶ (写真から実測、誤差 0.1 mm)。中心 (FX, FY) から下向きの角度 a と半径 r。マスは扇の半径方向に少し台形
SLOT = {'H1': (-.2010, 1), 'H2': (-.1036, 1), 'M1': (.0218, 1), 'M2': (.1256, 1), 'S1': (-.0577, 0), 'S2': (.0190, 0)}; COLON = -.0408     # 桁の中心の角度
def cell(a0, n_, i, j, big):     # マス (列 i, 行 j) の四隅: 左上, 左下, 右下, 右上
    a = [a0+(i+e-n_/2)*(FPB if big else FPS) for e in (.07, .93)]; r = [fr(j+e, big) for e in (.05, .95)]
    return [(FX+r_*np.sin(a_), FY-r_*np.cos(a_)) for a_, r_ in ((a[0], r[0]), (a[0], r[1]), (a[1], r[1]), (a[1], r[0]))]
def dots(name, lst, a0, n_, big):
    V, F = [], []
    for (i, j) in lst: k = len(V); V += [(x, y, ZL+.09) for x, y in cell(a0, n_, i, j, big)]; F.append((k, k+1, k+2, k+3))
    return add(name, V, F, SEG, angle=0, weld=False)
dots('LCD_Colon', [(i, j) for i in (0, 1) for j in (1, 2, 5, 6)], COLON, 2, 1)
T0 = 16*3600+27*60+51; DIG = []
for s_, (a0, big) in SLOT.items():
    for d in range({'H1': 3, 'M1': 6, 'S1': 6}.get(s_, 10)): DIG.append((s_, d, dots(f'Digit_{s_}_{d}', cells(d, big), a0, 7 if big else 5, big)))
def value(s_, T): T = int(T) % 86400; h, m, s = T//3600, T//60 % 60, T % 60; return {'H1': h//10, 'H2': h % 10, 'M1': m//10, 'M2': m % 10, 'S1': s//10, 'S2': s % 10}[s_]

# ───────── glb 書き出し: 16:27:00 から実時間60秒 (秒と分の桁が STEP で切り替わる)
scene.render.fps = 24; scene.frame_start, scene.frame_end = 0, 1440
BASE = 16*3600+27*60
for s_, d, o in DIG:
    seq = [value(s_, BASE+k) == d for k in range(61)]
    if len(set(seq)) == 1: o.scale = (1,)*3 if seq[0] else (0,)*3; continue
    for k, v in enumerate(seq):
        if k == 0 or v != seq[k-1]: o.scale = (float(v),)*3; o.keyframe_insert('scale', frame=k*24)
    for l in o.animation_data.action.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
bpy.ops.object.select_all(action='DESELECT')
for o in col.objects: o.select_set(True)
root.scale = (.001,)*3; scene.frame_set(0)
bpy.ops.export_scene.gltf(filepath=P_('watch_digital.glb'), use_selection=True, export_apply=True, export_animations=True, export_animation_mode='SCENE', export_force_sampling=False, export_frame_range=True)
root.scale = (1,)*3
def merge_anims(path):           # 桁ごとのアニメーションを1本にまとめる
    import json, struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); rest = b[20+n:]; A = {'name': 'Clock_60s', 'channels': [], 'samplers': []}
    for a in j['animations']: k = len(A['samplers']); A['samplers'] += [{**s_, 'interpolation': 'STEP'} for s_ in a['samplers']]; A['channels'] += [{**c, 'sampler': c['sampler']+k} for c in a['channels']]
    j['animations'] = [A]; js = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); js += b' '*(-len(js) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20+len(js)+len(rest))+struct.pack('<I4s', len(js), b'JSON')+js+rest)
merge_anims(P_('watch_digital.glb'))

# ───────── blend: Watch のカスタムプロパティ time (時, 16.5 = 16:30) + 再生 (実時間 × speed)
root['time'] = T0/3600; root['speed'] = 1.
root.id_properties_ui('time').update(min=0., max=24., description='時刻 (16.5 = 16:30)'); root.id_properties_ui('speed').update(min=0., max=3600., description='再生の速さ (1 = 実時間)')
T_ = '(t*3600 + frame/24*s + 0.01)'
EX = {'S2': (T_, 10), 'S1': (f'fmod({T_}, 60)/10', 6), 'M2': (f'{T_}/60', 10), 'M1': (f'fmod({T_}, 3600)/600', 6), 'H2': (f'fmod({T_}, 86400)/3600', 10), 'H1': (f'fmod({T_}, 86400)/36000', 10)}
for s_, d, o in DIG:
    o.animation_data_clear(); e_, md = EX[s_]
    for ax in range(3):
        dr = o.driver_add('scale', ax).driver; dr.type = 'SCRIPTED'
        for v_, p_ in (('t', 'time'), ('s', 'speed')): v = dr.variables.new(); v.name = v_; v.type = 'SINGLE_PROP'; v.targets[0].id = root; v.targets[0].data_path = f'["{p_}"]'
        dr.expression = f'1 if floor(fmod({e_}, {md})) == {d} else 0'
        assert dr.is_simple_expression, dr.expression
scene.frame_end = 1439; scene.frame_set(0)
edge_tint(PAINT, (106, 68, 164), (112, 48, 82), .70); edge_tint(CASE, (122, 88, 142), (88, 24, 164), .42, .05)      # 塗装: 青紫⇔赤紫 / 樹脂: 乳白がかった面⇔鮮やかな縁
exec(open(P_('studio.py')).read())
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = root; root.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=P_('watch_digital.blend'), compress=True)
print('objects', len(col.objects), 'tris', sum(len(p.vertices)-2 for o in col.objects if o.type == 'MESH' for p in o.data.polygons), 'loop', round(PER, 1), 'nan', sum(not all(map(math.isfinite, v.co)) for o in col.objects if o.type == 'MESH' for v in o.data.vertices))
