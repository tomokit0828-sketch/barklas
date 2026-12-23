"""腕時計の3Dモデルを Blender (bpy) で組み立てる。

  blender -b -P build_watch.py            # または bpy を入れた python build_watch.py
出力: watch.blend / watch.glb     単位: 1 Blender unit = 1 mm (glb は実寸 m)
座標: 文字盤中心(針の軸) = 原点付近, +Z = 風防側, +Y = 12時側, +X = リューズ側
"""
import bpy, os, math
import numpy as np
from mathutils import Matrix, Vector
from scipy.optimize import fsolve
from scipy.interpolate import PchipInterpolator

HERE = os.path.dirname(os.path.abspath(__file__))
pi = math.pi
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = bpy.data.collections.new('Watch'); scene.collection.children.link(col)
root = bpy.data.objects.new('Watch', None); col.objects.link(root)

# ───────── マテリアル
def mat(name, color, metal=0., rough=.5, bump=0., **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    c = [((v/255+.055)/1.055)**2.4 if v/255 > .04 else v/255/12.92 for v in color]
    b.inputs['Base Color'].default_value = (*c, 1); m.diffuse_color = (*c, 1)
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    if bump:   # ブラスト仕上げの微細な粒状感 (Cycles/Eevee 用)
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 26; n.inputs['Detail'].default_value = 3
        g = nt.nodes.new('ShaderNodeTexCoord'); u = nt.nodes.new('ShaderNodeBump')
        u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .008
        nt.links.new(g.outputs['Object'], n.inputs['Vector']); nt.links.new(n.outputs['Fac'], u.inputs['Height'])
        nt.links.new(u.outputs['Normal'], b.inputs['Normal'])
    return m
STEEL = mat('Steel_Satin', (156, 167, 177), 1, .28, .3)
POLI = mat('Steel_Polished', (168, 179, 188), 1, .13)
DARK = mat('Steel_Dark', (74, 80, 87), 1, .27)
BLACK = mat('Black_Resin', (19, 25, 33), 0, .32)
GASK = mat('Gasket', (7, 8, 8), 0, .35)
HOLE = mat('Hole', (6, 6, 7), 0, .8)
LOGO = mat('Logo_Engraved', (98, 106, 116), 1, .40, .3)   # 彫り込みの底
ETCH = mat('Etching', (214, 221, 229), .15, .55)
HAND = mat('Hand_Orange', (232, 58, 14), 0, .35)
FROST = mat('Frosted_Silver', (205, 214, 205), .75, .45, .9)
GLASS = mat('Crystal', (255, 255, 255), 0, .0, IOR=1.45, Transmission_Weight=1.0)
DIAL = mat('Dial', (174, 234, 16), 0, .6, Specular_IOR_Level=.15)
_nt = DIAL.node_tree; _t = _nt.nodes.new('ShaderNodeTexImage')
_t.image = bpy.data.images.load(os.path.join(HERE, 'textures/dial.png')); _t.image.pack()
_nt.links.new(_t.outputs['Color'], _nt.nodes['Principled BSDF'].inputs['Base Color'])

def add(name, V, F, m, smooth=True, angle=None, parent=root):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in V], [], F); me.validate(); me.update()
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.parent = parent
    for x in (m if isinstance(m, (list, tuple)) else [m]): me.materials.append(x)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=1e-4); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    if smooth:
        if angle: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
        else: me.shade_smooth()
    o.select_set(False)
    return o
def grid(nr, nc, closed=False, off=0):
    return [(off+i*nc+j, off+i*nc+(j+1) % nc, off+(i+1)*nc+(j+1) % nc, off+(i+1)*nc+j)
            for i in range(nr-1) for j in range(nc if closed else nc-1)]

# ───────── 手首ループ曲線 (内周)  s = 弧長, 0 = 文字盤直下, + = 12時側
A, B, ZT, Y0, EX = 31.8, 27.3, -10.8, 1.9, 2.25
_t = np.linspace(0, 2*pi, 40001)
_y = Y0 + A*np.sign(np.sin(_t))*np.abs(np.sin(_t))**(2/EX); _z = ZT-B + B*np.sign(np.cos(_t))*np.abs(np.cos(_t))**(2/EX)
_s = np.r_[0, np.cumsum(np.hypot(np.diff(_y), np.diff(_z)))]; PER = _s[-1]
_grid = np.linspace(0, PER, 1601)[:-1]
from scipy.ndimage import gaussian_filter1d
_gy = gaussian_filter1d(np.interp(_grid, _s, _y), 12, mode='wrap'); _gz = gaussian_filter1d(np.interp(_grid, _s, _z), 12, mode='wrap')
_k0 = np.argmin(np.where(_gz > ZT-B, np.abs(_gy), 1e9)); _gy = np.roll(_gy, -_k0); _gz = np.roll(_gz, -_k0)
_ty = np.gradient(np.r_[_gy[-1], _gy, _gy[0]])[1:-1]; _tz = np.gradient(np.r_[_gz[-1], _gz, _gz[0]])[1:-1]
_l = np.hypot(_ty, _tz); _ny, _nz = -_tz/_l, _ty/_l
_per = lambda a: (lambda s: np.interp(np.mod(s, PER), np.r_[_grid, PER], np.r_[a, a[0]]))
Cy, Cz, Ny, Nz = map(_per, (_gy, _gz, _ny, _nz))
sm = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))
def bend(u, s, h):
    u, s, h = np.broadcast_arrays(np.asarray(u, float), s, h)
    return np.stack([u, Cy(s)+h*Ny(s), Cz(s)+h*Nz(s)], -1)

# ───────── ケース: 写真から採った輪郭 (px, 軸=(579.4,632), 13px/mm)
_o = np.array([(205,480,668),(250,447,656),(290,432,651),(330,413,662),(380,391,695),(430,368,752),(480,350,797),(530,340,822),(580,334,835),
  (630,331,838),(680,333,838),(730,347,834),(780,378,825),(830,420,812),(870,466,792),(910,498,768),(940,508,746),(970,503,718),(1000,492,694),(1030,490,690)], float)
_oy = (632-_o[:, 0])/13; _or = np.argsort(_oy)
XL = PchipInterpolator(_oy[_or], ((_o[:, 1]-579.4)/13)[_or]); XR = PchipInterpolator(_oy[_or], ((_o[:, 2]-579.4)/13)[_or])
S_TOP, S_BOT = 27.5, -27.5
def thick(s): return 4.7 + 6.6*np.exp(-np.abs(s/18.5)**2.8)
_w = PchipInterpolator([-1, -.72, -.36, -.02, .25, .5, .8, 1], [-1.35, -.15, 1.1, .2, .4, .55, -.1, -1.2])
_wx = np.linspace(-1, 1, 401); _wy = gaussian_filter1d(_w(_wx), 9, mode='nearest')
def seam(uh, sg):
    """継ぎ目の波形: 片側に山、中央に谷。12時側と6時側は点対称 (sg=+1/-1)"""
    return sg*np.interp(sg*np.asarray(uh, float), _wx, _wy)
def case(phi, s):
    """phi: 断面角 (0=頂点, ±90°=側面, 180°=裏), s: 弧長"""
    phi, s = np.broadcast_arrays(np.asarray(phi, float), np.asarray(s, float))
    T = thick(s); hm = .42*T; c, sn = np.cos(phi), np.sin(phi); f = c*(1+.5*sn**2)
    h = np.where(c > 0, hm+(T-hm)*f, hm+hm*np.clip(f*1.12, -1, 0))
    y = np.clip(Cy(s)+.6*T*Ny(s), -30.4, 32.7); l, r = XL(y), XR(y)
    u = (l+r)/2 + (r-l)/2*sn
    g = lambda p0, s0, sp, ss: np.exp(-((phi-p0)/sp)**2-((s-s0)/ss)**2)
    u = u - .9*g(-1.5, 14.6, .55, 4.0) - .8*g(-1.6, -8.5, .6, 5.5)
    return bend(u, s, h)

RC = np.array([.6, -.15]); RX, RY = 16.75, 14.6; ZR = -.55
def rim(th, k=0., dz=0.):
    x = RC[0]+(RX-k)*np.cos(th); y = RC[1]+(RY-k)*np.sin(th)
    return np.stack([x, y, ZR-.0042*(y-RC[1])**2+dz+0*x], -1)

NS, NE, NK = 88, 32, 30; th0 = math.radians(72)
def lin(a, b, n): return np.linspace(a, b, n, endpoint=False)
ths = np.r_[lin(-th0, th0, NS), lin(th0, pi-th0, NE), lin(pi-th0, pi+th0, NS), lin(pi+th0, 2*pi-th0, NE)]; N = len(ths)
q = np.r_[lin(0, 1, NS), lin(0, 1, NE), lin(0, 1, NS), lin(0, 1, NE)]; side = np.repeat([0, 1, 2, 3], [NS, NE, NS, NE])
es = lambda uh, S: S+seam(uh, np.sign(S))
bphi = np.select([side == 0, side == 1, side == 2], [pi/2, pi/2-pi*q, -pi/2], -pi/2+pi*q)
lo = lambda x: es(x, S_BOT); hi = lambda x: es(x, S_TOP)
bs = np.select([side == 0, side == 1, side == 2], [lo(1)+(hi(1)-lo(1))*q, hi(np.sin(bphi)), hi(-1)+(lo(-1)-hi(-1))*q], lo(np.sin(bphi)))
RW = rim(ths); rp = np.zeros((N, 2)); guess = (.9, 0.)
for i in range(N):
    sol = fsolve(lambda p: case(p[0], p[1])[:2]-RW[i, :2], guess); rp[i] = sol; guess = sol
assert np.abs(case(rp[:, 0], rp[:, 1])[:, :2]-RW[:, :2]).max() < 1e-3
dlt = RW-case(rp[:, 0], rp[:, 1])
rows = [rim(ths, .75, -3.4), rim(ths, .75, -2.2), rim(ths, .32, -.9), rim(ths, .3, -.3), rim(ths, .24, -.1), rim(ths, .12, -.02)]
for k in np.linspace(0, 1, NK):
    e = k**1.15; p = case(rp[:, 0]*(1-e)+bphi*e, rp[:, 1]*(1-e)+bs*e)
    rows.append(p + dlt*((1-k)**2*(1+2*k))[..., None])
top_n = len(rows); V = np.concatenate(rows); F = grid(top_n, N, True)
# 裏側: 側面 (±90°) から裏へ
sR = bs[side == 0]; sL = bs[side == 2][::-1]
sR = np.r_[sR, hi(1)]; sL = np.r_[lo(-1), sL]; tt = np.linspace(0, 1, 25)
uu = np.linspace(0, 1, NS+1); under = []
for t in tt:
    ph = pi/2+pi*t; x = math.sin(ph); s0, s1 = lo(x), hi(x); base = sR if t < .5 else sL
    b0 = (base-base[0])/(base[-1]-base[0]); w = abs(2*t-1); under.append(case(np.where(ph > pi, ph-2*pi, ph), s0+(s1-s0)*(b0*w+uu*(1-w))))
off = len(V); V = np.concatenate([V, *under]); F += grid(25, NS+1, off=off)
# 端面 (少し絞って丸みを付ける)
for S, sgn in ((S_TOP, 1), (S_BOT, -1)):
    ph = np.linspace(-pi/2, pi/2, NE+1); ph = np.r_[ph, np.linspace(pi/2, 3*pi/2, 25)[1:-1]]
    wrap = np.where(ph > pi, ph-2*pi, ph); x = np.sin(ph); ring = case(wrap, S+seam(x, sgn)); cen = ring.mean(0)
    n = len(ph); off = len(V); R = [ring]
    for d, a in ((.0, .988), (.03, .93), (.05, .5)):
        r2 = case(wrap, S+seam(x, sgn)+sgn*d); R.append(cen+(r2-cen)*a+0*r2)
    V = np.concatenate([V, *R, cen[None]]); F += grid(len(R), n, True, off)
    F += [(off+(len(R)-1)*n+j, off+(len(R)-1)*n+(j+1) % n, off+len(R)*n) for j in range(n)]
V = np.concatenate([V, rim(ths, .75, -3.4).mean(0)[None]]); F += [(j, (j+1) % N, len(V)-1) for j in range(N)]   # 文字盤の下を塞いで閉じた立体にする
body = add('Case', V, F, STEEL, angle=50)

# ───────── 開口部: パッキン / フランジ+文字盤 / 風防
TH = np.linspace(0, 2*pi, 192, endpoint=False)
def rings(name, spec, m, cap=False, **k):
    V = np.concatenate([rim(TH, a, z) for a, z in spec]); F = grid(len(spec), 192, True)
    if cap: V = np.r_[V, rim(TH, *spec[-1]).mean(0)[None]]; b = (len(spec)-1)*192; F += [(b+j, b+(j+1) % 192, b+192) for j in range(192)]
    return add(name, V, F, m, **k)
rings('Bezel_Ring', [(.2, -.6), (.2, .0), (.28, .09), (.52, .09), (.6, .0), (.6, -.7)], GASK)
ZD = -3.0
dl = []; V = []
spec = [(.42, -.55), (.8, -1.0), (1.3, -1.5), (1.9, -1.95), (2.3, -2.15)]
for a, z in spec: V.append(rim(TH, a, z))
for k in (2.6, 5, 9, 13):
    p = rim(TH, k); p[:, 2] = ZD; V.append(p)
nr = len(V); V = np.r_[np.concatenate(V), [[RC[0], RC[1], ZD]]]; F = grid(nr, 192, True)+[((nr-1)*192+j, (nr-1)*192+(j+1) % 192, nr*192) for j in range(192)]
dial = add('Dial', V, F, DIAL)
if dial.data.polygons[len(dial.data.polygons)//2].normal.z < 0: dial.data.flip_normals()
uv = dial.data.uv_layers.new(name='UVMap'); H = 860/45.5
for l in dial.data.loops:
    v = dial.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (.5+v.x/2/H, .5+v.y/2/H)
def dome(r, top, base): return base+top*(1-r**2)
V = []; rr = np.linspace(.0, 1, 14)[1:][::-1]
def cr(r, z0, bulge):
    p = rim(TH, .6); c = np.array([RC[0], RC[1]]); xy = c+(p[:, :2]-c)*r; e = ZR-.0042*(xy[:, 1]-RC[1])**2
    return np.c_[xy, e+z0+bulge*(1-r*r)]
for r in rr[::-1]: V.append(cr(r, -.75, .75))
V.append(cr(1, -.1, 0)); V.append(cr(.992, .03, 0)); V.append(cr(.975, .08, .75))
for r in rr[1:]: V.append(cr(r, .1, .75))
nr = len(V); V = np.r_[np.concatenate(V), cr(1e-9, -.75, .75)[:1], cr(1e-9, .1, .75)[:1]]
F = grid(nr, 192, True)+[(j, (j+1) % 192, nr*192) for j in range(192)]+[((nr-1)*192+j, (nr-1)*192+(j+1) % 192, nr*192+1) for j in range(192)]
crystal = add('Crystal', V, F, GLASS, angle=40)

# ───────── 2D 輪郭 → 薄板
def curve(name, polys, z, thick_, m, bevel=0.):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = thick_/2; cu.bevel_depth = bevel; cu.bevel_resolution = 2
    for P in polys:
        sp = cu.splines.new('POLY'); sp.points.add(len(P)-1); sp.use_cyclic_u = True
        for pt, (x, y) in zip(sp.points, P): pt.co = (x, y, 0, 1)
    o = bpy.data.objects.new(name+'_c', cu); col.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    V = np.array([v.co for v in me.vertices]); V[:, 2] += z; F = [tuple(p.vertices) for p in me.polygons]
    return add(name, V, F, m, angle=35)
circ = lambda r, n=64, c=(0, 0): [(c[0]+r*math.cos(a), c[1]+r*math.sin(a)) for a in np.linspace(0, 2*pi, n, endpoint=False)]
def hand(name, L, r, z):  # 12時方向(+Y)を向けて作り、向きはオブジェクトの回転で決める
    t = np.linspace(0, 1, 40); x0 = r*.62; X = x0+(L-x0)*t; W = .07+(r*.78-.07)*(np.exp(-t*L/1.35)*.62+.38*(1-t)**1.2)
    P = [(x, w) for x, w in zip(X, W)]+[(x, -w) for x, w in zip(X[::-1], W[::-1])]
    a0 = math.asin(min(.99, W[0]/r)); P += [(r*math.cos(a), r*math.sin(a)) for a in np.linspace(-a0, a0-2*pi, 48)][1:-1]
    return curve(name, [[(-y, x) for x, y in P]], z, .14, HAND, .05)
HX, HY = 28.8/45.5, 4.6/45.5          # 針の軸 (make_dial.js の CX, CY と同じ)
H_HAND = hand('Hand_Hour', 7.3, 1.0, ZD+.85); M_HAND = hand('Hand_Minute', 11.5, 1.12, ZD+1.2)
def lathe(name, prof, M, m, n=64, angle=30, wob=None):
    a = np.linspace(0, 2*pi, n, endpoint=False); V = []
    for r, z in prof: V.append(np.c_[r*np.cos(a), r*np.sin(a), np.full(n, z)])
    if wob: V = wob(V, a)
    V = np.concatenate(V); F = grid(len(prof), n, True)+[tuple(range(n)), tuple(range((len(prof)-1)*n, len(prof)*n))]
    M = np.array(M); return add(name, V@M[:3, :3].T+M[:3, 3], F, m, angle=angle)
T3 = lambda x, y, z: Matrix.Translation((x, y, z))
lathe('Hand_Cap', [(.74, 0), (.74, .38), (.66, .44)], T3(HX, HY, ZD+1), GASK)
lathe('Hand_Pin', [(.26, 0), (.26, .47), (.2, .52)], T3(HX, HY, ZD+1), DARK)
lathe('Hand_Post', [(.45, 0), (.45, 1.1)], T3(HX, HY, ZD), DARK)
sx, sy = -19.6/45.5, -336/45.5
ar = lambda r, a, b, n=60: [(sx+r*math.cos(a+(b-a)*i/n), sy+r*math.sin(a+(b-a)*i/n)) for i in range(n+1)]
d = math.radians; g0, g1 = d(-14), d(-66)
curve('Mode_Hand', [ar(2.42, g0, g1+2*pi)+ar(1.95, g1+2*pi-.02, d(166))+ar(1.3, d(166), d(166))[:1]+ar(1.3, d(157), d(157))[:1]+ar(1.95, d(157), g0),],
      ZD+.45, .12, FROST, .03)
curve('Mode_Hub', [circ(1.42, 64, (sx, sy)), circ(.55, 40, (sx, sy))], ZD+.45, .12, FROST, .03)
def bar(a, r0, r1, w):
    c, s = math.cos(a), math.sin(a); return [(sx+x*c-y*s, sy+x*s+y*c) for x, y in ((r0, -w), (r1, -w*.5), (r1, w*.5), (r0, w))]
curve('Mode_Tip_A', [bar(g0-.02, 1.1, 2.85, .24)], ZD+.46, .12, FROST, .03); curve('Mode_Tip_B', [bar(g1+.02, 1.1, 2.85, .24)], ZD+.46, .12, FROST, .03)
lathe('Mode_Pin', [(.4, 0), (.4, .5), (.33, .56)], T3(sx, sy, ZD), POLI)
mode_pivot = bpy.data.objects.new('Mode_Pivot', None); col.objects.link(mode_pivot); mode_pivot.parent = root; mode_pivot.location = (sx, sy, 0); mode_pivot.empty_display_size = 2
for o in [o for o in col.objects if o.name in ('Mode_Hand', 'Mode_Hub', 'Mode_Tip_A', 'Mode_Tip_B')]:
    o.data.transform(Matrix.Translation((-sx, -sy, 0))); o.parent = mode_pivot

# ───────── ロゴ (ケース曲面に沿わせる)
def swoosh(n=46):
    """上縁/下縁の対 (0..1 正規化)"""
    def bz(p, t):
        p = np.array(p, float); t = t[:, None]; return (1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]
    t = np.linspace(0, 1, n)
    a = np.r_[bz([(.135, .375), (.02, .24), (-.045, .06), (.03, .0)], t)[::-1]][:0]
    up = np.r_[bz([(.150, .275), (.105, .21), (.085, .125), (.200, .125)], t), bz([(.200, .125), (.26, .125), (.34, .155), (1., .36)], t)[1:]]
    dn = np.r_[bz([(.150, .275), (.01, .13), (-.07, -.0), (.105, .0)], t), bz([(.105, .0), (.17, .0), (.27, .045), (1., .36)], t)[1:]]
    return up, dn
def swoosh_grid(size, ang, m=7):
    up, dn = swoosh(); w = np.linspace(0, 1, m)[:, None, None]; P = (up*(1-w)+dn*w-np.array([.45, .19]))*size
    c, s = math.cos(ang), math.sin(ang); return P@np.array([[c, s], [-s, c]])
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
def proj(P, h):
    V = []
    for x, y in P.reshape(-1, 2):
        hit, nn, *_ = bvh.ray_cast(Vector((x-8.3, y+17.0, 30)), Vector((0, 0, -1))); V.append(hit+nn*h)
    return np.array(V).reshape(*P.shape[:2], 3)
def widen(P, d_):   # 幅方向に ±d_ 広げる。底は狭く上は広くして、壁を斜めにする (縁に光が乗る)
    a, b = P[0], P[-1]; mid = (a+b)/2; v = a-b; l = np.linalg.norm(v, axis=1, keepdims=True); tg = np.gradient(mid, axis=0)
    nn = np.c_[-tg[:, 1], tg[:, 0]]; nn /= np.linalg.norm(nn, axis=1, keepdims=True); u = np.where(l > .05, v/np.maximum(l, 1e-9), nn*np.sign((nn*v).sum(1, keepdims=True)+1e-12))
    hw = np.maximum(l/2+d_, .02+d_*.4); w = np.linspace(1, -1, P.shape[0])[:, None, None]; return mid+u*hw*w
P = swoosh_grid(7.6, math.radians(9))
DEPTH = .15
import bmesh
def engrave(o, floor, wall_top, LOGO=LOGO):
    """floor/wall_top (m×n×3 の格子) で挟んだ形を o から彫り込む。元の曲面の法線を引き継いで陰影の乱れを防ぐ"""
    m, n = floor.shape[:2]; k = m*n; G = grid(m, n)
    F = G+[tuple(k+i for i in f[::-1]) for f in G]
    B_ = [i for i in range(n)]+[i*n+n-1 for i in range(1, m)]+[(m-1)*n+j for j in range(n-2, -1, -1)]+[i*n for i in range(m-2, 0, -1)]
    F += [(B_[i], B_[i-1], k+B_[i-1], k+B_[i]) for i in range(len(B_))]
    src = o.data.copy(); smooth_n = [Vector(c.vector) for c in src.corner_normals]
    tree = BVHTree.FromPolygons([v.co for v in src.vertices], [tuple(p.vertices) for p in src.polygons])
    cut = add('cutter', np.r_[floor.reshape(-1, 3), wall_top.reshape(-1, 3)], F, LOGO, smooth=False)
    o.data.materials.append(LOGO)
    md = o.modifiers.new('Engrave', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = cut; md.material_mode = 'TRANSFER'
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='Engrave'); o.select_set(False)
    ba, bb = bmesh.new(), bmesh.new(); ba.from_mesh(src); bb.from_mesh(cut.data)
    print('ENGRAVE', o.name, 'faces', len(src.polygons), '->', len(o.data.polygons), 'open edges', sum(not e.is_manifold for e in ba.edges), sum(not e.is_manifold for e in bb.edges),
          'volume', round(ba.calc_volume(signed=True), 2), round(bb.calc_volume(signed=True), 3), [m.name for m in o.data.materials]); ba.free(); bb.free()
    bpy.data.objects.remove(cut); me = o.data; nrm = [None]*len(me.loops)
    from mathutils.geometry import barycentric_transform, tessellate_polygon
    li = [i for i, x in enumerate(me.materials) if x and x.name == LOGO.name]; cnt = 0
    for p in me.polygons:
        q, qn, fi, _ = tree.find_nearest(p.center)
        wall = p.material_index in li and abs(p.normal.dot(qn)) < .8; cnt += p.material_index in li
        for l in p.loop_indices:
            if wall: nrm[l] = p.normal.copy(); continue
            c = me.vertices[me.loops[l].vertex_index].co; c = c+(p.center-c)*.002; q, qn, fi, _ = tree.find_nearest(c); sp = src.polygons[fi]
            ps = [src.vertices[v].co for v in sp.vertices]; ws = [1/max((a-q).length, 1e-5)**2 for a in ps]
            if len(ps) == 4:   # 四角形は双線形重み
                from mathutils.interpolate import poly_3d_calc
                ws = poly_3d_calc(ps, q)
            nrm[l] = sum((smooth_n[a]*b for a, b in zip(sp.loop_indices, ws)), Vector()).normalized()
    me.shade_smooth(); me.normals_split_custom_set(nrm); assert cnt > 0, 'engraving failed'
engrave(body, proj(widen(P, -.03), -DEPTH), proj(widen(P, .03), DEPTH))

# ───────── ボタンとリューズ
def frame(phi, s):
    p = case(phi, s); e = 1e-3; a = case(phi+e, s)-case(phi-e, s); b = case(phi, s+e)-case(phi, s-e); a /= np.linalg.norm(a); n = np.cross(a, b); n /= np.linalg.norm(n)
    b = np.cross(n, a); return p, a, b, n
def button(name, phi, s, ra, rb, hgt, tilt=0.):
    e = 1e-3; ma, mb = [np.linalg.norm(v)/(2*e) for v in (case(phi+e, s)-case(phi-e, s), case(phi, s+e)-case(phi, s-e))]
    c, k = math.cos(tilt), math.sin(tilt)
    for nm, f, h0, mm in (('_Groove', 1.10, .07, GASK), ('', 1., hgt, BLACK)):   # ケース曲面に密着させる
        el = np.linspace(-.5, pi/2, 16)[:, None]; az = np.linspace(0, 2*pi, 64, endpoint=False)[None]
        rr_ = np.cos(np.maximum(el, 0))**.6; x = ra*f*rr_*np.cos(az); y = rb*f*rr_*np.sin(az); h = np.where(el > 0, np.abs(np.sin(el))**.9*h0, el*.8)*np.ones_like(az)
        P_, S_ = phi+(x*c-y*k)/ma, s+(x*k+y*c)/mb; q_ = case(P_, S_)
        n = np.cross(case(P_+e, S_)-case(P_-e, S_), case(P_, S_+e)-case(P_, S_-e)); n /= np.linalg.norm(n, axis=-1, keepdims=True); n *= np.sign((n[..., :1]*np.sign(math.sin(phi))))
        add(name+nm, (q_+n*h[..., None]).reshape(-1, 3), grid(16, 64, True), mm)
button('Button_StartStop', -1.5, 14.6, 1.4, 2.9, .75)
button('Button_LapReset', -1.6, -8.7, 1.5, 4.2, .75, .12)
# リューズガード: ケース側面に折れ目を作って交わる、独立した円錐台 (断面はケース側が楕円、先端は円)
p, *_ = frame(1.5, -2.6); ax_ = np.array([math.cos(.1), 0, -math.sin(.1)]); ey = np.array([0., 1, 0]); ez = np.cross(ax_, ey)
base = np.array([19.45, -2.6, p[2]-.3]); TIP = 3.55
prof = [(8.2, -.8), (7.7, -.45), (7.1, -.02), (6.45, .5), (5.65, 1.25), (4.9, 2.0), (4.25, 2.65), (3.7, 3.12), (3.3, 3.4), (3.0, 3.52), (2.74, TIP), (2.68, TIP-.05), (2.66, 1.8)]
fr = PchipInterpolator(range(len(prof)), prof); sm_ = fr(np.linspace(0, len(prof)-1, 60)); a = np.linspace(0, 2*pi, 128, endpoint=False); V = []
for r_, x_ in sm_:
    k = np.clip((r_-2.9)/4.6, 0, 1.2); up = np.where(np.sin(a) > 0, 1-.33*k, 1-.42*k)
    cy = -.35*k; V.append(base+ax_*x_+(r_*np.cos(a)+cy)[:, None]*ey+(r_*np.sin(a)*up)[:, None]*ez)
for i, (r_, _) in enumerate(sm_):      # 裾をケース表面に吸い付かせ、縁は面の下に沈める
    k = float(sm((r_-5.3)/2.3)) if i < 40 else 0.
    if k > 0:
        for j in range(128):
            q, nn, *_ = bvh.find_nearest(Vector(V[i][j])); d_ = (V[i][j]-np.array(q))@np.array(nn)
            V[i][j] = V[i][j]*(1-k)+(np.array(q)+np.array(nn)*(max(d_, 0)*(1-k)+.10-.22*max(0, k-.75)*4))*k
n_ = len(V); add('Crown_Guard', np.concatenate(V), grid(n_, 128, True)+[tuple(range((n_-1)*128, n_*128))], STEEL, angle=40)
Mn = np.eye(4); Mn[:3, 0] = ey; Mn[:3, 1] = ez; Mn[:3, 2] = ax_; Mn[:3, 3] = base+ax_*(TIP-1.75)
def knurl(V, a):
    k = 1-.045*(.5+.5*np.sign(np.sin(a*36)))
    for i in (0, 1): V[i][:, :2] *= k[:, None]
    return V
FACE = 2.2
crown = lathe('Crown', [(2.58, 0), (2.58, FACE-.32), (2.55, FACE-.22), (2.42, FACE-.03), (2.34, FACE)], Mn, POLI, n=288, wob=knurl)
P = swoosh_grid(4.1, math.radians(6)); lay = lambda Q, z: (np.c_[Q.reshape(-1, 2), np.full(Q.shape[0]*Q.shape[1], z)]@Mn[:3, :3].T+Mn[:3, 3]).reshape(*Q.shape[:2], 3)
engrave(crown, lay(widen(P, -.02), FACE-.1), lay(widen(P, .02), FACE+.1), ETCH)

# ───────── ブレスレット: 角丸ボックス (u,s,h) を曲線に沿って曲げる
def rbox(dim, r, n=(20, 10, 4)):
    """角丸ボックス。返値: 頂点(ローカル)と面"""
    d2 = np.array(dim)/2; V = []; F = []
    ax = [np.r_[-d2[i], -d2[i]+r*np.array([.15, .4, .7]), np.linspace(-d2[i]+r, d2[i]-r, n[i]), d2[i]-r*np.array([.7, .4, .15]), d2[i]] for i in range(3)]
    for i in range(3):
        j, k = (i+1) % 3, (i+2) % 3
        for sg in (-1, 1):
            a, b = np.meshgrid(ax[j], ax[k], indexing='ij'); q_ = np.zeros((*a.shape, 3)); q_[..., i] = sg*d2[i]; q_[..., j] = a; q_[..., k] = b
            F += grid(a.shape[0], a.shape[1], off=sum(map(len, V))); V.append(q_.reshape(-1, 3))
    V = np.concatenate(V); c = np.clip(V, -d2+r, d2-r); e = V-c; return c+r*e/np.maximum(np.linalg.norm(e, axis=1, keepdims=True), 1e-9), F
E_T, E_B = S_TOP, S_BOT; ELEN = 8.8; GAP = .16
yT, yB = [float(Cy(s)+.6*thick(s)*Ny(s)) for s in (S_TOP, S_BOT)]
eT = (float(XL(yT)+XR(yT))/2, float(XR(yT)-XL(yT))); eB = (float(XL(yB)+XR(yB))/2, float(XR(yB)-XL(yB)))
def band(s):
    """中心x, 幅, 厚み (sはケース端からの距離で補間)"""
    up = s > 0; c, w0 = eT if up else eB; d_ = (np.abs(s)-abs(E_T if up else E_B))
    k = sm(d_/ELEN); t0 = thick(E_T if up else E_B)
    return c*(1-k), w0*(1-k)+15.2*k, t0*(1-k)+3.7*k
def link(name, s0, s1, m=STEEL, end=False):
    """s0→s1 の1コマ。表面の山と谷は継ぎ目の波形と揃い、先端の縁が次のコマに少しかぶさる"""
    L_ = abs(s1-s0)-GAP; P, F = rbox((15.2, L_, 3.7), .32, (56, 18, 8)); mid = (s0+s1)/2; sg = np.sign(mid)
    c, w, t = np.array([band(mid+v) for v in P[:, 1]]).T
    uh = P[:, 0]/7.6; v = P[:, 1]; hh = P[:, 2]/3.7+.5; along = v*sg/L_+.5; a = uh*sg    # along: 0 = ケース側, 1 = 先端側
    g = lambda c0, d_: np.exp(-((a-c0)/d_)**2)
    relief = .11*g(-.36, .17)-.12*g(0, .21)+.05*g(.5, .24)
    crown = 1-.34*np.abs(uh)**2.6+relief; lip = .80+.27*along**1.2-.16*np.exp(-(along/.11)**2)
    if end:
        k = sm(along*1.25); cs = .42+.58*np.sqrt(np.clip(1-uh**2, 0, 1))*(1+.5*uh**2); crown = cs*(1-k)+crown*k; lip = 1+.07*k
    h = np.where(hh > .5, .5+(hh-.5)*2*(crown*lip-.5), hh)*t
    ext = .24*sm((hh-.55)/.4)*sm((along-.55)/.45)*(not name.endswith(LAST))
    return add(name, bend(c+uh*w/2, mid+v+sg*ext+seam(uh, sg), h), F, m, angle=40)
def pin(name, s, w, c, h=.45, r=(.62, .42), t=3.7):  # 側面のピン穴
    for sg in (-1, 1):
        a = np.linspace(0, 2*pi, 24, endpoint=False); V = bend(c+sg*(w/2+.012), s+seam(sg, np.sign(s))+r[0]*np.cos(a), h*t+r[1]*np.sin(a))
        add(name+('_R' if sg > 0 else '_L'), V, [tuple(range(24))], HOLE, smooth=False)
def slots(name, s):  # 裏面の小さな溝
    for u0 in (-1.5, 1.5):
        a = np.linspace(0, 2*pi, 20, endpoint=False); add(f'{name}_{u0:+.0f}', bend(u0+.22*np.cos(a), s+seam(u0/7.6, np.sign(s))+.55*np.sin(a), -.012), [tuple(range(20))], HOLE, smooth=False)
CL = 35.; a_, b_ = E_T+ELEN, PER+E_B-ELEN; free = b_-a_-CL; nT, nB = 5, 7; LAST = (f'T{nT}', f'B{nB}'); pit = free/(nT+nB)
link('EndLink_12', E_T, E_T+ELEN, end=True); link('EndLink_6', E_B, E_B-ELEN, end=True)
for i in range(nT):
    s = a_+i*pit; link(f'Link_T{i+1}', s, s+pit); pin(f'Pin_T{i+1}', s+pit*.62, 15.2, 0); slots(f'Slot_T{i+1}', s+pit*.5)
for i in range(nB):
    s = E_B-ELEN-i*pit; link(f'Link_B{i+1}', s, s-pit); pin(f'Pin_B{i+1}', s-pit*.62, 15.2, 0); slots(f'Slot_B{i+1}', s-pit*.5)
# バックル (両プッシュ式三つ折れ)
c0 = a_+nT*pit; c1 = c0+CL
def bbox(name, u, s, h, m, r=.3, n=(12, 24, 4)):
    P, F = rbox((u[1]-u[0], s[1]-s[0], h[1]-h[0]), r, n); P += [(u[0]+u[1])/2, (s[0]+s[1])/2, (h[0]+h[1])/2]; return add(name, bend(P[:, 0], P[:, 1], P[:, 2]), F, m, angle=40)
bbox('Clasp_Cover', (-7.8, 7.8), (c0+1.9, c1-1.9), (2.5, 3.9), STEEL, .45)
for sg in (-1, 1): bbox(f'Clasp_Rail_{"R" if sg>0 else "L"}', *[sorted((sg*6.9, sg*7.8))], (c0+2.2, c1-11), (.5, 3), STEEL, .25)
bbox('Clasp_MidPlate', (-6.3, 6.3), (c0+3, c1-2.5), (1.1, 1.9), DARK, .2)
bbox('Clasp_InnerPlate', (-6.3, 6.3), (c0+1.2, c1-2.2), (-.55, .3), POLI, .2, (12, 40, 3))
bbox('Clasp_Button', (-8.8, 8.8), (c1-10.5, c1-3.5), (.45, 3.3), BLACK, .9)
def cyl(name, u, s, h, r, m):
    a = np.linspace(0, 2*pi, 28, endpoint=False); c = bend(0, s, h)
    V = np.concatenate([np.c_[np.full(28, x), c[1]+q_*np.cos(a), c[2]+q_*np.sin(a)] for x, q_ in ((u[0], r*.8), (u[0]+.15, r), (u[1]-.15, r), (u[1], r*.8))])
    add(name, V, grid(4, 28, True)+[tuple(range(28)), tuple(range(84, 112))], m, angle=35)
for nm, s, h in (('A', c0+.9, 1.0), ('B', c1-1.1, 1.0)):
    cyl(f'Clasp_Hinge_{nm}', (-3.6, 3.6), s, h, .95, STEEL); cyl(f'Clasp_HingePin_{nm}', (-7.7, 7.7), s, h, .6, POLI)
for sg, nm in ((1, 'R'), (-1, 'L')):
    for t, s in (('A', c0+.9), ('B', c1-1.1)): bbox(f'Clasp_Lug_{nm}{t}', sorted((sg*4., sg*7.4)), (s-1.3, s+1.6), (.2, 3.), STEEL, .4, (6, 6, 4))
c = bend(0, c1-10, -.55); lathe('Clasp_Stud', [(.8, -.2), (.8, .25), (.6, .5), (.25, .62)], Matrix.LocRotScale(Vector(c), Vector((0, -float(Ny(c1-10)), -float(Nz(c1-10)))).to_track_quat('Z', 'X'), None), POLI, 32)
cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'STAINLESS STEEL'; cu.size = 1.7; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.space_character = 1.15
o = bpy.data.objects.new('t', cu); col.objects.link(o); bpy.context.view_layer.update()
me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
V = np.array([v.co for v in me.vertices]); add('Clasp_Text', bend(V[:, 1], c0+14+V[:, 0], -.57), [tuple(p.vertices) for p in me.polygons], DARK, smooth=False)

# ───────── ライティング / カメラ
exec(open(os.path.join(HERE, 'studio.py')).read())
bpy.data.orphans_purge(do_recursive=True)

# ───────── 針の動き
H_HAND.location.xy = M_HAND.location.xy = (HX, HY)
DIAL_ROT = math.radians(7.77)         # 文字盤の12時は +Y から時計回りに 7.77°
T0 = 10+14/60                         # 初期時刻 10:14 (参考写真の分針に合わせる)
F0, F1 = 0, 720; scene.frame_start, scene.frame_end = F0, F1-1; scene.render.fps = 24     # 30秒で12時間
def linear(o):      # 等速で動かす
    for l in o.animation_data.action.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
turn = lambda h, per: -(DIAL_ROT+2*pi*h/per)
# glb: 針そのものにキーを打って書き出す
for o, per in ((H_HAND, 12), (M_HAND, 1)):
    for f_, h in ((F0, T0), (F1, T0+12)): o.rotation_euler.z = turn(h, per); o.keyframe_insert('rotation_euler', index=2, frame=f_)
    linear(o)
scene.frame_set(F0)
bpy.ops.object.select_all(action='DESELECT')
for o in col.objects: o.select_set(True)
root.scale = (.001,)*3; scene.frame_end = F1
bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, 'watch.glb'), use_selection=True, export_apply=True, export_animations=True, export_animation_mode='SCENE', export_force_sampling=True, export_frame_range=True)
root.scale = (1,)*3; scene.frame_end = F1-1
def merge_anims(path):      # 時針と分針のアニメーションを1本にまとめる (ビューアで同時に再生されるように)
    import json, struct
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20+n]); rest = b[20+n:]
    A_ = {'name': 'Hands_12h', 'channels': [], 'samplers': []}
    for a in j['animations']:
        k = len(A_['samplers']); A_['samplers'] += a['samplers']; A_['channels'] += [{**c, 'sampler': c['sampler']+k} for c in a['channels']]
    j['animations'] = [A_]; js = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); js += b' '*(-len(js) % 4)
    open(path, 'wb').write(struct.pack('<4sII', b'glTF', 2, 20+len(js)+len(rest))+struct.pack('<I4s', len(js), b'JSON')+js+rest)
merge_anims(os.path.join(HERE, 'watch.glb'))
# blend 用の風防: 屈折させず、映り込みだけを足す (縁の文字が二重に見えるのを防ぐ)。glb は屈折ガラスのまま
_n = GLASS.node_tree; _o = next(n for n in _n.nodes if n.type == 'OUTPUT_MATERIAL'); _m = _n.nodes.new('ShaderNodeMixShader'); _g = _n.nodes.new('ShaderNodeBsdfGlossy'); _g.inputs['Roughness'].default_value = 0; _f = _n.nodes.new('ShaderNodeFresnel')
for a_, b_ in ((_f.outputs[0], _m.inputs[0]), (_n.nodes.new('ShaderNodeBsdfTransparent').outputs[0], _m.inputs[1]), (_g.outputs[0], _m.inputs[2]), (_m.outputs[0], _o.inputs['Surface'])): _n.links.new(a_, b_)
# blend: Watch のカスタムプロパティ time (時刻, 10.5 = 10:30) で両針が連動。再生すると anim_hours が進む
for o in (H_HAND, M_HAND): o.animation_data_clear()
root['time'] = T0; root['anim_hours'] = 0.; root['mode_angle'] = 0.
root.id_properties_ui('time').update(min=0., max=24., soft_max=12., description='時刻 (10.5 = 10:30)')
root.id_properties_ui('anim_hours').update(description='再生アニメーションで time に足される時間')
root.id_properties_ui('mode_angle').update(min=-360., max=360., description='サブダイヤルの針の回転 (度, 時計回り)')
def drive(o, expr, props):
    d_ = o.driver_add('rotation_euler', 2).driver; d_.type = 'SCRIPTED'
    for v_, p_ in props:
        v = d_.variables.new(); v.name = v_; v.type = 'SINGLE_PROP'; v.targets[0].id = root; v.targets[0].data_path = f'["{p_}"]'
    d_.expression = expr
for o, per in ((H_HAND, 12), (M_HAND, 1)): drive(o, f'-({DIAL_ROT:.6f} + (t + a) * {2*pi/per:.6f})', (('t', 'time'), ('a', 'anim_hours')))
drive(mode_pivot, '-m * 0.0174533', (('m', 'mode_angle'),))
for f_, h in ((F0, 0.), (F1, 12.)): root['anim_hours'] = h; root.keyframe_insert('["anim_hours"]', frame=f_)
linear(root)
scene.frame_set(F0)
bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = root; root.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'watch.blend'), compress=True)
print('objects', len(col.objects), 'tris', sum(len(p.vertices)-2 for o in col.objects if o.type == 'MESH' for p in o.data.polygons), 'pitch', pit, 'per', PER)
