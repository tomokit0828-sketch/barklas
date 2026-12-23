"""画面付きネックレス (白い本体 + 黒いコード) の3Dモデルを Blender (bpy) で組み立てる。

  python build_necklace.py      # bpy, scipy, pillow が必要
出力: necklace.blend / necklace.glb     1 unit = 1 mm (glb は実寸 m)
座標: 画面まわりの額縁の中央が原点、+Z = 表、+Y = 首側。輪郭は正面写真の画素から取り、1 px = 0.14 mm と仮定。
"""
import bpy, bmesh, os, math, json
import numpy as np
from mathutils import Vector
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); P_ = lambda *a: os.path.join(HERE, *a); pi = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
col = bpy.data.collections.new('Necklace'); scene.collection.children.link(col); root = bpy.data.objects.new('Necklace', None); col.objects.link(root)
PXMM = .14; CX, CY = 543.8, 1283.
mm = lambda p: (np.asarray(p, float)-[CX, CY])*[PXMM, -PXMM]
EL, DIST = math.radians(9), 900.           # 写真のカメラ: 9度 下から、900 mm 離れて (studio.py と共通)
def mmz(p, z):                              # 写真の画素 → 高さ z の平面上の位置 (見下ろし角と遠近を戻す)
    p = np.atleast_2d(np.asarray(p, float)); z = np.broadcast_to(z, len(p)); T = np.array([(540-CX)*PXMM, (CY-714.5)*PXMM, 0]); C = T+DIST*np.array([0, -math.sin(EL), math.cos(EL)]); up = np.array([0, math.cos(EL), math.sin(EL)])
    Q = T+np.outer((p[:, 0]-540)*PXMM, [1, 0, 0])+np.outer((714.5-p[:, 1])*PXMM, up)-C; k = (z-C[2])/Q[:, 2]; return (C+Q*k[:, None])[:, :2]
ss = lambda x: (lambda t: t*t*(3-2*t))(np.clip(x, 0, 1))
def bend(x): u = np.maximum(np.abs(x)-14, 0); return -np.where(u < 16, .006*u*u, .006*256+.192*(u-16))      # 本体の両肩から後ろへ反る

# ───────── 画面の柄
def screen_texture(w=512, h=486):
    u = (np.arange(w)+.5)/w; v = ((np.arange(h)+.5)/h)[:, None]; im = np.ones((h, w, 3))*np.array([200, 213, 224.])
    im += np.array([6, -3, 4.])*np.cos(u*2*pi*3-.6)[None, :, None]
    for c, wd, cs in ((.075, .088, ((168, 124, 226), (126, 88, 236), (90, 90, 228))), (.415, .092, ((168, 224, 184), (134, 228, 182), (82, 220, 172))), (.752, .084, ((180, 142, 236), (150, 118, 232), (114, 96, 234)))):
        a = np.exp(-(np.abs(u-c)/wd)**3.2)[None, :, None]; g = np.stack([np.interp(v[:, 0], (0, .52, 1), [q[i] for q in cs]) for i in range(3)], 1)[:, None]; im = im*(1-a)+g*a
    Image.fromarray(np.clip(im, 0, 255).astype('uint8')).save(P_('textures/screen.png'))
screen_texture()

# ───────── マテリアル / メッシュ補助
lin = lambda c: [((v/255+.055)/1.055)**2.4 if v/255 > .04 else v/255/12.92 for v in c]
def mat(name, color, metal=0., rough=.5, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; c = lin(color)
    b.inputs['Base Color'].default_value = (*c, 1); m.diffuse_color = (*c, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    return m
SHELL = mat('Shell_White', (228, 229, 232), .15, .3, Coat_Weight=.5, Coat_Roughness=.12); BODY = mat('Body_Graphite', (30, 30, 38), 0, .36, Coat_Weight=.2, Coat_Roughness=.25)
ARM = mat('Arm_Black', (17, 15, 17), 0, .48, Specular_IOR_Level=.35); CORD = mat('Cord_Rubber', (22, 17, 18), 0, .6, Specular_IOR_Level=.3); STEEL = mat('Steel_Brushed', (190, 197, 202), 1, .3)
FRAME = mat('Bezel_Gloss', (40, 48, 56), .55, .24, Coat_Weight=1., Coat_Roughness=.06); GAP = mat('Gap_Black', (8, 8, 11), 0, .6); GLASS = mat('Crystal', (255, 255, 255), 0, 0, IOR=1.45, Transmission_Weight=1.)
SCR = mat('Screen', (10, 11, 13), 0, .5, Specular_IOR_Level=.1); nt = SCR.node_tree; b = nt.nodes['Principled BSDF']; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(P_('textures/screen.png')); t.image.pack()
nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .92      # スクリーンは自分で光る。画像を差し替えると別の絵が映る
MARG = mat('Screen_Margin', (52, 72, 82), .2, .3)
def add(name, V, F, m, angle=None, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
    if uv is not None: l = me.uv_layers.new(name='UV'); vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); l.data.foreach_set('uv', np.asarray(uv, float)[vi].ravel())
    me.materials.append(m); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = root; smooth(o, angle); return o
def smooth(o, angle):
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True)
    if angle: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    else: bpy.ops.object.shade_smooth()
    o.select_set(False)
def rings(name, R, m, caps=True, close=False, **k):
    n = len(R[0]); q = len(R); V = np.concatenate(R); F = [(i*n+j, i*n+(j+1) % n, ((i+1) % q)*n+(j+1) % n, ((i+1) % q)*n+j) for i in range(q if close else q-1) for j in range(n)]
    if caps and not close:
        V = list(V)
        for i, r in ((0, R[0]), (q-1, R[-1])): V.append(np.mean(r, 0)); c = len(V)-1; F += [(i*n+j, i*n+(j+1) % n, c) for j in range(n)]
    return add(name, V, F, m, **k)
def cat(P, n=None, closed=False):       # 点列をなめらかにつなぎ、弧長で等分
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)**.6)]; f = PchipInterpolator(s, P) if n is None else CubicSpline(s, P); Q = f(np.linspace(0, s[-1], 4000)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    return lambda t: np.column_stack([np.interp(np.asarray(t)*l[-1], l, Q[:, i]) for i in range(Q.shape[1])]), l[-1]

# ───────── 白い本体: 首側の輪郭 T と下側の輪郭 B を同じ数の点に分け、断面でつなぐ (左の継ぎ目 → 下 → 右の継ぎ目)
M_ = lambda L: np.vstack([L, [[2*CX-x, y] for x, y in L[-2::-1]]])       # 左半分を左右対称に
Tf, Tl = cat(mm(M_([(392.6, 1107.8), (416.5, 1118), (443.9, 1129.6), (478, 1139.7), (512, 1144.9), (CX, 1146.5)])), 1)
Bf, Bl = cat(mm(M_([(350.5, 1172.2), (366, 1181.5), (381, 1191.6), (394, 1202), (405, 1213.5), (414, 1225.5), (421, 1238), (427, 1252), (430.8, 1267), (432.6, 1283), (433.4, 1305), (433.6, 1330), (433.6, 1352), (435.2, 1364), (440, 1374.5), (448, 1382), (459, 1386.5), (471, 1388), (500, 1388.7), (CX, 1389)])))
NS = 700; sv = np.linspace(0, 1, NS+1); T, B = Tf(sv), Bf(sv); w = ss(np.minimum(sv, 1-sv)/.03)[:, None]; B = B*(1-w)+gaussian_filter1d(B, 9, axis=0, mode='nearest')*w      # 輪郭の細かい波を取る
def normal(P, sg): d = np.gradient(gaussian_filter1d(P, 7, axis=0, mode='nearest'), axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; return sg*np.column_stack([-d[:, 1], d[:, 0]])
nT, nB = normal(T, 1), normal(B, -1); eJ = (B[0]-T[0])/np.linalg.norm(B[0]-T[0]); k = np.minimum(sv, 1-sv)
for A_, e in ((nT, -eJ), (nB, eJ)):       # 継ぎ目では断面の向きをアームに合わせる
    w = np.clip(1-k/.02, 0, 1)[:, None]; E_ = np.where((sv < .5)[:, None], e, e*[-1, 1]); A_[:] = A_*(1-w)+E_*w; A_ /= np.linalg.norm(A_, axis=1)[:, None]
sB = k*Bl                                   # 継ぎ目から B に沿った距離 (mm)
lip = 1.4*np.sin(pi*sv)**.8
skirt = .55+2.35*(1-ss((sB-4.6)/1.5)); skz = -1.5-1.9*(1-ss((sB-4.6)/1.5))             # 継ぎ目の近くだけ、白い面が下へ回り込む
body = np.interp(sB, [0, 5, 9, 14, 18, 22, 30, 36, 41, 50], [3.0, 3.6, 3.7, 2.8, 1.5, .95, .9, .9, .9, .9]); body = gaussian_filter1d(body+2.*ss(-nB[:, 1])*(B[:, 1] < -9), 8)
left = sv < .5; xB, yB = B[:, 0], B[:, 1]
for x_ in (462, 624): body = body-.16*np.exp(-((xB-(x_-CX)*PXMM)/.09)**2)*(yB < -13)     # 下ぶたの継ぎ目
def sect(L):                                # L: (側, 外への距離, z) の並び → 断面ごとの輪
    R = []
    for side, d, z in L: P, n = (T, nT) if side == 'T' else (B, nB); Q = P+n*np.broadcast_to(d, NS+1)[:, None]; R.append(np.column_stack([Q, np.broadcast_to(z, NS+1)+bend(Q[:, 0])]))
    return np.array(R).transpose(1, 0, 2)
def face(R, i, n):                          # i番目と次の点の間を n 分割 (広い面の反りをなめらかに)
    t = np.linspace(0, 1, n+1)[1:-1, None]; A_, C = R[:, i], R[:, i+1]; X = np.array([A_*(1-q)+C*q for q in t]).transpose(1, 0, 2); X[..., 2] += bend(X[..., 0])-(np.array([bend(A_[:, 0])*(1-q)+bend(C[:, 0])*q for q in t]).reshape(n-1, NS+1).T)
    return np.concatenate([R[:, :i+1], X, R[:, i+1:]], 1)
S_ = sect([('T', 0, -2.5), ('T', 0, -2.1), ('T', -lip*.45, -.95), ('T', -lip, -.12), ('T', -lip-.25, 0), ('B', -.35, 0), ('B', -.1, -.07), ('B', .06, -.28), ('B', skirt*.55+.05, np.minimum(skz*.5, -.6)), ('B', skirt, skz), ('B', skirt, skz-.35), ('B', -.8, skz-.4)])
shell = rings('Shell', list(face(S_, 4, 14)), SHELL, angle=32)
top = -2.75
rings('Body', list(face(face(sect([('T', -.25, top), ('T', .05, top-.2), ('T', .12, -5), ('T', -.1, -8), ('T', -.8, -8.8), ('B', -1.6, -9), ('B', body*.6-.5, -8.7), ('B', body*.95, -7.6), ('B', body, -6), ('B', body*.93, np.minimum(-3.2, skz-.75)), ('B', body*.85-.1, np.minimum(-2.9, skz-.55)), ('B', -.4, np.minimum(top, skz-.5))]), 10, 10), 4, 10)), BODY, angle=35)
def strip(name, sel, z0, z1, d, m):         # 側面に貼り付く部品 (ボタン・窓)
    i = np.where(sel)[0]; e = np.minimum(1, np.minimum(np.arange(len(i)), np.arange(len(i))[::-1])/4.)**.5; z = (z0+z1)/2; h = (z0-z1)/2; R = []
    for a in np.linspace(0, 2*pi, 28, endpoint=False):
        q = B[i]+nB[i]*(body[i]*.93+d*max(np.cos(a), -1)*e)[:, None]; R.append(np.column_stack([q, z+h*np.sign(np.sin(a))*abs(np.sin(a))**.4*e+bend(q[:, 0])]))
    return rings(name, list(np.array(R).transpose(1, 0, 2)), m, angle=50)
Y = lambda y: (CY-y)*PXMM
strip('Side_Button', left & (yB < Y(1284)) & (yB > Y(1342)), -3.9, -6.6, .5, ARM)
strip('Side_Window', ~left & (yB < Y(1206)) & (yB > Y(1262)) & (k*Bl < 22), -3.6, -5.6, .28, FRAME)

# ───────── アーム: 継ぎ目の五角形の断面からコードの丸い断面へ
U0 = [(122, 897), (139, 935), (166, 968), (201, 999), (241, 1027), (285, 1054), (330, 1078.5), (366, 1097), (392, 1107.5)]; L0 = [(95, 909), (107, 948), (134, 986), (163, 1019), (196, 1053), (229, 1089), (263, 1126), (301, 1163), (341, 1191)]
q = np.linspace(0, 1, 9); mU, mL = mmz(U0, bend(mm(U0)[:, 0])-.5), mmz(L0, bend(mm(L0)[:, 0])-np.linspace(1.5, 4, 9)); mU[-1] = T[0]; mL[-1] = B[0]+nB[0]*2.9; fU, fL = CubicSpline(q, mU), CubicSpline(q, mL); a48 = np.linspace(0, 2*pi, 96, endpoint=False)
def penta():                                # 単位断面 (u: -1 = 首側, +1 = 下側 / z: 表 0 〜 裏 -1) を角度で標本化
    V = np.array([(-.97, -.02), (.40, -.0), (.93, -.36), (1, -.62), (.8, -.93), (-.8, -.97), (-1, -.8), (-1, -.06)]); c = np.array([0, -.5]); D = np.column_stack([np.cos(a48), np.sin(a48)]); r = np.full(96, 9.)
    for p, e in zip(V, np.roll(V, -1, 0)):
        d = e-p; den = D[:, 0]*d[1]-D[:, 1]*d[0]; w = p-c; t = (w[0]*d[1]-w[1]*d[0])/den; s_ = (w[0]*D[:, 1]-w[1]*D[:, 0])/den; ok = (t > 0) & (s_ >= -1e-6) & (s_ <= 1+1e-6); r = np.where(ok & (t < r), t, r)
    return c+D*r[:, None]
PEN = penta(); CIR = np.column_stack([np.cos(a48), -.5+.5*np.sin(a48)]); ARMZ = bend(np.array([62.]))[0]
def arm(sx):
    R = []
    for t in np.r_[np.linspace(0, .97, 70), .985, .993, .9975, .9975]:
        u, l = fU(t), fL(t); c, h = (u+l)/2, (l-u)/2; w = ss((t-.12)/.62); D = np.interp(t, [0, .2, .6, 1], [4.1, 4.3, 6.2, 8.9]); P = CIR*(1-w)+PEN*w; g = 1-.035*max(0, (t-.985)/.0125) if t > .985 else 1.
        if t >= .9975 and len(R) and len(R) == 73: g = .9
        XY = c+h*(P[:, :1]*g); z = P[:, 1]*D*g+(1-w)*(D/2-2.05)*0; R.append(np.column_stack([XY, z-.08*w+bend(XY[:, 0])]))
    if sx > 0: R = [r*[-1, 1, 1] for r in R]
    return rings('Arm_'+('R' if sx > 0 else 'L'), R, ARM, angle=26)
arm(-1); arm(1)
for sx in (-1, 1):                          # 継ぎ目の黒いすき間
    c0 = fU(1.), fL(1.); R = []
    for off, g in ((-.9, .975), (.12, .975)):
        ax = np.array([.84, -.54]); XY = (c0[0]+c0[1])/2+(c0[1]-c0[0])/2*PEN[:, :1]*g+ax*off; R.append(np.column_stack([XY*[-sx, 1], PEN[:, 1]*8.6-.3+bend(XY[:, 0])]))
    rings('Joint_'+('R' if sx > 0 else 'L'), R, GAP, angle=30)

# ───────── コードとスリーブ
def tube(name, P, r, m, n=32, **k):
    P = np.asarray(P, float); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; r = np.broadcast_to(r, len(P)); R = []
    a = np.linspace(0, 2*pi, n, endpoint=False)
    for p, t, q in zip(P, d, r): e = np.cross([0, 0, 1], t); e /= np.linalg.norm(e); f = np.cross(t, e); R.append(p+q*(np.outer(np.cos(a), e)+np.outer(np.sin(a), f)))
    return rings(name, R, m, **k)
sl = {-1: ((79, 807), (108.5, 905)), 1: ((1009, 807), (976.5, 907))}; zs = {}
tr = json.load(open(P_('cord_trace.json'))); tr = [p for p in tr if p[1] < 785]; tr = [sl[1][0]]+tr+[sl[-1][0]] if tr[0][0] > tr[-1][0] else [sl[-1][0]]+tr+[sl[1][0]]
zc = bend(np.array([62.]))[0]-2.05; C = mmz(tr, zc); C[1:-1] = gaussian_filter1d(C, 1.1, axis=0, mode='nearest')[1:-1]; f, L = cat(C, 1); P = f(np.linspace(0, 1, 420)); e = np.minimum(np.linspace(0, 1, 420), np.linspace(1, 0, 420))*L
tube('Cord', np.column_stack([P, np.full(420, zc)]), 1.47+.55*np.exp(-(e/3.6)**2), CORD)
for sx, (p0, p1) in sl.items():
    p0, p1 = mmz([p0, p1], zc); t = np.r_[-.02, 0, .012, .04, np.linspace(.1, .9, 13), .96, .988, 1, 1.02]; r = 1.14*np.r_[2.0, 2.28, 2.42, 2.5, 2.5+.1*np.sin(pi*np.linspace(.1, .9, 13)), 2.5, 2.42, 2.28, 2.0]; q = p0+(p1-p0)*t[:, None]
    q[0], q[-1] = p0+(p1-p0)*.02, p0+(p1-p0)*.98; z0, z1 = zc, bend(np.array([p1[0]]))[0]-2.05; tube('Sleeve_'+('R' if sx > 0 else 'L'), np.column_stack([q, z0+(z1-z0)*np.clip(t, 0, 1)]), r, STEEL, n=64, caps=False, angle=40)

# ───────── 額縁・画面・ガラス
def rrect(w, h, r, cx=0., cy=0., n=480):    # 角丸四角。上辺中央から時計回り、弧長で等分
    a, b_ = w/2-r, h/2-r; P = [(0, h/2)]
    for (x, y, s) in ((a, b_, 90), (a, -b_, 0), (-a, -b_, -90), (-a, b_, -180)): P += [(x+r*math.cos(math.radians(s-i*7.5)), y+r*math.sin(math.radians(s-i*7.5))) for i in range(13)]
    P = np.array(P+[(0, h/2)]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, l[-1], n, endpoint=False); return np.column_stack([np.interp(t, l, P[:, i]) for i in (0, 1)])+[cx, cy]
W0, H0, R0 = 180*PXMM, 171*PXMM, 3.1
bm = [np.column_stack([rrect(W0, H0, R0), np.full(480, z)]) for z in (1., -3.6)]; cut = rings('Cut', bm, GAP); md = shell.modifiers.new('b', 'BOOLEAN'); md.object = cut; md.solver = 'EXACT'
bpy.context.view_layer.objects.active = shell; shell.select_set(True); n0 = len(shell.data.polygons); bpy.ops.object.modifier_apply(modifier='b'); assert len(shell.data.polygons) != n0; bpy.data.objects.remove(cut); smooth(shell, 32)
R = []
# (内側への距離, z): 段々に下がる三重の縁
prof = [(-.0, -2.7), (0, -.25), (.08, -.12), (.22, -.1), (.34, -.2)]
for i in range(3): d0, z0 = .42+.66*i, -.42-.42*i; prof += [(d0, z0-.26), (d0+.14, z0-.34), (d0+.24, z0-.04), (d0+.33, z0+.06), (d0+.46, z0+.02), (d0+.58, z0-.16)]
prof += [(2.5, -1.75), (2.62, -2.2), (2.7, -2.6)]
for d, z in prof:
    p = rrect(W0-2*d, H0-2*d, max(R0-d*.85, .5)); s_ = np.exp(-(np.abs(p[:, 0])/.62)**4)*(p[:, 1] > 0)*(d > .2)*(d < 2.55); cu = np.exp(-((np.abs(p[:, 0])-.85)/.5)**2)*(p[:, 1] > 0)*(d > .3)*(d < 2.4)       # 上辺中央の切れ込み
    p[:, 1] -= cu*.28; R.append(np.column_stack([p, z*(1-s_)+min(z, -1.7)*s_]))
rings('Bezel', R, FRAME, caps=False, angle=50)
disc = lambda name, q, z, m: add(name, np.vstack([np.column_stack([q, np.full(len(q), z)]), [[0, 0, z]]]), [(j, (j+1) % len(q), len(q)) for j in range(len(q))], m)
SW, SH, SX, SY = 125*PXMM, 119*PXMM, .08, -.55
q = rrect(W0-5., H0-5., .7); disc('Screen_Margin', q, -2.5, MARG)
add('Screen', [(SX+x*SW/2, SY+y*SH/2, -2.42) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], SCR, uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
q = rrect(W0-4.7, H0-4.7, 1.); crystal = disc('Crystal', q, -1.78, GLASS)

# ───────── 書き出し
nan = sum(int(np.isnan(np.array([v.co for v in o.data.vertices])).any()) for o in col.objects if o.type == 'MESH')
bpy.ops.object.select_all(action='DESELECT')
for o in col.objects: o.select_set(True)
root.scale = (.001,)*3; bpy.context.view_layer.update(); bpy.ops.export_scene.gltf(filepath=P_('necklace.glb'), use_selection=True, export_apply=True, export_animations=False); root.scale = (1,)*3
nt = GLASS.node_tree; nt.nodes.clear(); g = nt.nodes.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = 0; tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader'); fr = nt.nodes.new('ShaderNodeFresnel'); o_ = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(g.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o_.inputs[0])
exec(open(P_('studio.py')).read())
bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath=P_('necklace.blend'), compress=True)
dg = bpy.context.evaluated_depsgraph_get(); print('objects', len(col.objects), 'tris', sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in col.objects if o.type == 'MESH'), 'nan', nan)
