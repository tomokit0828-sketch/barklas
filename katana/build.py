"""Blender (bpy 5.x) で刀を組む。形の変わらない剛体部品を親子の関節で繋ぎ、回転と滑りだけで50形態と卍解6形態に変形させる。
  python3 build.py            → katana_50.blend と data.js（glb を付けると katana_50.glb も）
  python3 build.py render 1 5 → 指定した形態だけ renders/ に描画"""
import bpy, bmesh, sys, os, json, base64, struct
from math import *
from mathutils import Matrix, Vector
from motion import *
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
HOLD, MOVE = 12, 84                      # 1形態あたりの静止と変形のコマ数

# ── 素材 ──
MATS = {}
def mat(n, col, metal, rough, emit=0):
    m = bpy.data.materials.new(n); m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if rough > .3 and metal > .5:       # 使い込んだ金属のむら
        nt = m.node_tree; nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5; nz.inputs['Detail'].default_value = 8
        tc = nt.nodes.new('ShaderNodeTexCoord'); r = nt.nodes.new('ShaderNodeMapRange')
        r.inputs['To Min'].default_value = rough-.12; r.inputs['To Max'].default_value = rough+.14
        nt.links.new(tc.outputs['Object'], nz.inputs['Vector']); nt.links.new(nz.outputs[0], r.inputs['Value']); nt.links.new(r.outputs['Result'], b.inputs['Roughness'])
    m['pbr'] = [*col, metal, rough]; MATS[n] = m; return m
MN = ['jigane', 'shinogi', 'hamon', 'frame', 'panel', 'trim', 'ito', 'same', 'glow']
mat('jigane', (.17, .15, .20), .97, .27)     # 地鉄
mat('shinogi', (.040, .006, .058), .6, .24)  # 紫がかった鎬地
mat('hamon', (.80, .77, .82), 1, .20)        # 刃
mat('frame', (.062, .004, .092), .1, .20)    # 紫漆
mat('panel', (.27, .004, .008), .05, .20)    # 朱漆
mat('trim', (.36, .31, .37), 1, .32)         # 銀
mat('ito', (.105, .010, .150), 0, .85)         # 紫の絹糸
mat('same', (.30, .26, .26), 0, .6)         # 鮫皮
mat('glow', (.40, .004, .010), .1, .28)      # 朱の象嵌。変形中だけ熱を帯びる

# ── 部品 ──
class Part:
    def __init__(s): s.bm = bmesh.new()
    def plate(s, pts, t, m, z=0, bev=.025, holes=()):
        """輪郭を押し出して面取りした板"""
        bm = bmesh.new()
        vs = [bm.verts.new((x, y, z-t/2)) for x, y in pts]; f = bm.faces.new(vs)
        g = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, t))
        return s.add(bm, m, bev)
    def add(s, bm, m, bev=0, seg=2):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bev: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .5], offset=bev, segments=seg, profile=.6, affect='EDGES', clamp_overlap=True)
        for f in bm.faces: f.material_index = MN.index(m); f.smooth = True
        me = bpy.data.meshes.new('t'); bm.to_mesh(me); s.bm.from_mesh(me); bpy.data.meshes.remove(me); bm.free(); return s
    def cyl(s, r, h, m, M=I, r2=None, n=28, bev=.015):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h, matrix=M); return s.add(bm, m, bev)
    def ring(s, R0, r, m, M=I, n=36, k=10):
        bm = bmesh.new(); G = [[bm.verts.new(M @ Vector(((R0+r*cos(b*2*pi/k))*cos(a*2*pi/n), (R0+r*cos(b*2*pi/k))*sin(a*2*pi/n), r*sin(b*2*pi/k)))) for b in range(k)] for a in range(n)]
        for a in range(n):
            for b in range(k): bm.faces.new((G[a][b], G[(a+1) % n][b], G[(a+1) % n][(b+1) % k], G[a][(b+1) % k]))
        return s.add(bm, m)
    def tube(s, r, ri, h, m, n=28):
        bm = bmesh.new(); L = []
        for rr, y in ((r, 0), (r, h), (ri, h), (ri, 0)): L.append([bm.verts.new((rr*cos(i*2*pi/n), y, rr*sin(i*2*pi/n))) for i in range(n)])
        for q in range(4):
            for i in range(n): bm.faces.new((L[q][i], L[q][(i+1) % n], L[(q+1) % 4][(i+1) % n], L[(q+1) % 4][i]))
        return s.add(bm, m, .015)
    def box(s, sx, sy, sz, m, M=I, bev=.012):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=M @ Matrix.Diagonal((sx, sy, sz, 1))); return s.add(bm, m, bev)
    def cable(s, P, r, m='ito', n=28, k=8):      # なめらかなケーブル
        P = [Vector(p) for p in P]; Q = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; C = []
        for i in range(n+1):
            u = i/n*(len(P)-1); j = min(int(u), len(P)-2); u -= j; a, b, c, d = Q[j:j+4]; C.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
        bm = bmesh.new(); G = []; N = Vector((.3, .2, 1))
        for i in range(n+1):
            t = (C[min(i+1, n)]-C[max(i-1, 0)]).normalized(); N = (N-t*N.dot(t)).normalized(); B = t.cross(N); G.append([bm.verts.new(C[i]+r*(N*cos(a*2*pi/k)+B*sin(a*2*pi/k))) for a in range(k)])
        for i in range(n):
            for a in range(k): bm.faces.new((G[i][a], G[i][(a+1) % k], G[i+1][(a+1) % k], G[i+1][a]))
        bm.faces.new(G[0][::-1]); bm.faces.new(G[-1]); return s.add(bm, m)
    def sakura(s, x, y, z, r, h, m='glow', a0=90):   # 桜紋: 切れ込みのある五弁
        for k in range(5):
            L = T(x, y, 0) @ R(a0+72*k); s.plate([tuple((L @ Vector((u*1., v*1., 0))).to_2d()) for u, v in [(.10*r, 0), (.34*r, .20*r), (.62*r, .33*r), (.86*r, .27*r), (1.0*r, .13*r), (.88*r, 0), (1.0*r, -.13*r), (.86*r, -.27*r), (.62*r, -.33*r), (.34*r, -.20*r)]], h, m, z, min(.004, h*.3))
    def led(s, x, y, z, w, h, M=I):              # 枠付きの発光窓
        s.box(w+.035, h+.035, .03, 'panel', M @ T(x, y, z), .006); return s.box(w, h, .036, 'glow', M @ T(x, y, z), .004)
    def screw(s, x, y, z, r=.05):
        for q in (1, -1): s.cyl(r, .05, 'trim', T(x, y, q*z), n=14, bev=.01); s.cyl(r*.5, .06, 'panel', T(x, y, q*z), n=6, bev=0)
        return s
    def both(s, pts, t, m, z, bev=.02): s.plate(pts, t, m, z, bev); return s.plate(pts, t, m, -z, bev)
    def bend(s, fn):
        for v in s.bm.verts: v.co = fn(v.co)
        return s
    def mesh(s, name):
        me = bpy.data.meshes.new(name); s.bm.to_mesh(me); s.bm.free()
        for n in MN: me.materials.append(MATS[n])
        me.set_sharp_from_angle(angle=radians(1.2 if name in ('shell', 'tip', 'fang') else 38)); return me

def oval(w, y0, y1, c): return [(-w, y0+c), (-w+c, y0), (w-c, y0), (w, y0+c), (w, y1-c), (w-c, y1), (-w+c, y1), (-w, y1-c)]
def cloud(d):                          # 雲形: 円を重ねた輪郭。d だけ内外にずらす
    C = [(0, .35, .42), (.32, .10, .17), (-.32, .10, .17), (.39, .76, .16), (-.39, .76, .16), (0, .88, .19), (.44, .42, .12), (-.44, .42, .12), (.19, .02, .14), (-.19, .02, .14), (0, .02, .17)]; P = []
    for k in range(120):
        a = 2*pi*k/120; u = (cos(a), sin(a)); t = 0
        for x, y, r in C:
            b = x*u[0]+(y-.42)*u[1]; q = b*b-(x*x+(y-.42)**2)+(r+d)**2
            if q > 0: t = max(t, b+sqrt(q))
        P.append((t*u[0], .42+t*u[1]))
    return P
def make_half(sg):                     # 柄の半割り。内側は筒と刃の通り道として空ける
    p = Part(); Z = .235
    p.plate(oval(.24, -2.5, .02, .07), .08, 'same', Z-.045, .025)
    for q in (1, -1):
        rail = [(q*.17, -.12), (q*.30, -.12), (q*.30, -1.05), (q*.26, -1.16), (q*.30, -1.27), (q*.30, -2.42), (q*.17, -2.42)]
        p.plate(rail, .24, 'frame', .125, .03)
        for y0, y1 in ((-.2, -1.02), (-1.32, -2.36)): p.plate([(q*.27, y0), (q*.32, y0), (q*.32, y1), (q*.27, y1)], .08, 'trim', .12, .012)
    for q in (1, -1): p.plate([(q*.2, -.2), (q*.25, -.2), (q*.25, -2.36), (q*.2, -2.36)], .012, 'trim', .006, .003)   # 内側の合わせ目
    N = 7; h = 2.1/N
    for i in range(N):
        y = -.28-h*(i+.5)
        for d in (1, -1): p.box(hypot(.52, h), .085, .05, 'ito', T(0, y, Z+.01+.018*(d*(-1)**i > 0)) @ Matrix.Rotation(d*atan2(h, .52), 4, 'Z'), .018)
        if i < N-1: p.plate([(-.06, y-h/2), (0, y-h/2-.045), (.06, y-h/2), (0, y-h/2+.045)], .04, 'same', Z-.008, .008)
    for y, q in ((-.88, 1), (-1.48, -1)): p.sakura(q*.02, y, Z+.045, .10, .035, 'glow', a0=90 if q > 0 else 54)   # 目貫
    p.box(.64, .12, .14, 'frame', T(0, -.13, Z), .035); p.box(.62, .1, .13, 'frame', T(0, -2.42, Z), .035)
    p.cyl(.045, .05, 'trim', T(0, -.13, Z+.07), n=14); p.cyl(.02, .06, 'panel', T(0, -.13, Z+.07), n=6, bev=0)
    # 柄頭（ピン穴つき）
    p.plate([(-.27, -2.44), (.27, -2.44), (.31, -2.62), (.30, -2.84), (.20, -3.05), (.04, -3.18), (-.16, -3.2), (-.32, -3.1), (-.38, -2.92), (-.33, -2.66)], .1, 'frame', Z-.045, .035)
    p.plate([(-.19, -2.53), (.19, -2.53), (.23, -2.65), (.21, -2.82), (.13, -2.98), (.0, -3.09), (-.15, -3.10), (-.26, -3.02), (-.30, -2.90), (-.25, -2.67)], .05, 'panel', Z+.015, .015)
    p.cyl(.1, .07, 'panel', T(POM.x, POM.y, Z)); p.ring(.085, .018, 'trim', T(POM.x, POM.y, Z+.035), n=24, k=8); p.cyl(.035, .08, 'glow', T(POM.x, POM.y, Z), n=12, bev=0)
    # 鎺元の頬板
    p.plate(cloud(0), .09, 'frame', .377, .03); p.plate(cloud(-.045), .03, 'panel', .42, .010); p.plate(cloud(-.075), .03, 'frame', .423, .008)
    # 桜の大紋: 歯車の軸を前から押さえる板。歯は紋の陰から覗く
    p.cyl(.03, .16, 'trim', T(0, .47, .48), n=16, bev=.004); p.cyl(.10, .035, 'panel', T(0, .31, .572), bev=.008); p.sakura(0, .31, .572, .33, .036, 'panel'); p.sakura(0, .31, .588, .275, .020, 'frame'); p.sakura(0, .31, .598, .13, .016, 'panel', a0=126); p.cyl(.028, .03, 'trim', T(0, .31, .60), n=14, bev=.004)
    for x, y in ((-.44, .42), (.44, .42), (0, .86)): p.plate([(x-.05, y), (x, y-.032), (x+.05, y), (x, y+.032)], .022, 'glow', .44, .004)
    for q in (1, -1):
        for f0 in (0, pi): p.cable([(q*.26, -.18, .27)]+[(q*(.335+.017*cos(f0+a*.9)), -.42-a*.098, .245+.017*sin(f0+a*.9)) for a in range(19)]+[(q*.24, -2.4, .28)], .017, 'ito' if f0 else 'glow', n=110, k=6)   # 二色の組紐
    # 頬板と柄を繋ぐ首、軸受の案内、各軸の受け
    p.box(.66, .10, .26, 'frame', T(0, -.13, .27), .03)
    for q in (1, -1): p.box(.05, .10, .13, 'frame', T(q*.31, -.13, .075), .012)
    for x, y in CLAW+GEARS+[LEVER, HEAD]: p.cyl(.03, .10, 'trim', T(x, y, .445), n=16, bev=.004)
    if sg < 0:
        bmesh.ops.scale(p.bm, vec=(1, 1, -1), verts=p.bm.verts); bmesh.ops.reverse_faces(p.bm, faces=p.bm.faces)
    return p.mesh('half1' if sg > 0 else 'half2')
def make_claw():                       # 鉤。軸が原点。歯車と一体
    p = Part(); o = [(.02, -.07), (.16, -.09), (.4, -.06), (.62, .05), (.78, .25), (.85, .48), (.72, .36), (.56, .2), (.38, .09), (.2, .05), (.05, .04)]
    p.plate(o, .09, 'trim', bev=.03); p.both([(.14, -.04), (.38, -.015), (.58, .1), (.70, .24), (.56, .13), (.38, .045), (.16, .01)], .02, 'glow', .044, .003)
    p.cyl(.03, .13, 'trim', T(*ROD, 0), n=14, bev=.004); p.screw(0, 0, .05, .045); return p.mesh('claw')
def make_lever():
    p = Part(); p.plate([(-.05, -.04), (.05, -.04), (.09, .26), (.03, .38), (-.04, .32)], .08, 'frame', bev=.022); p.both([(-.012, .07), (.022, .07), (.045, .25), (.018, .30), (-.008, .27)], .02, 'glow', .037, .003); p.screw(0, 0, .035, .04); return p.mesh('lever')
def make_carrier():                    # 軸受。z=0 の合わせ面に収まる薄板と、0番だけを貫く短い軸
    p = Part(); p.plate([(-.09, -.62), (.09, -.62), (.09, -.1), (.05, .02), (0, .05), (-.05, .02), (-.09, -.1)], .011, 'trim', .0068, .002); p.cyl(.02, .050, 'trim', T(0, 0, .032), n=16, bev=.002); return p.mesh('carrier')
def make_petal():                      # 鍔の一弁。XZ面、厚みY。原点が蝶番、+X が外
    p = Part()
    o = [(0, -.29), (.10, -.33), (.24, -.345), (.37, -.29), (.46, -.18), (.52, -.07), (.47, 0), (.52, .07), (.46, .18), (.37, .29), (.24, .345), (.10, .33), (0, .29)]
    p.plate(o, .12, 'frame', bev=.03); p.both([(.05+.80*x, .80*y) for x, y in o], .03, 'panel', .06, .010); p.both([(.075+.68*x, .68*y) for x, y in o], .03, 'frame', .064, .008)
    for q in (-1, 0, 1):                 # 蕊
        L = R(q*24); p.both([tuple((L @ Vector((x, y, 0))).to_2d()+Vector((.08, 0))) for x, y in ((.03, 0), (.17, -.020), (.27, 0), (.17, .020))], .02, 'glow', .076, .004)
    p.cyl(.035, .54, 'trim', R(90, 'X'), n=16, bev=.004)
    return p.bend(lambda v: Vector((v.x, v.z, -v.y))).mesh('tsuba')
def make_tube(i):
    p = Part(); r = (.146, .124, .102, .08)[i]; p.tube(r, r-.014, 2.3, 'frame'); p.tube(r+.0025, r-.014, .1, 'trim')
    if i == 3:                           # 先端の放射器
        p.cyl(.078, .05, 'frame', T(0, .0, 0) @ R(90, 'X'), bev=.012); p.ring(.055, .010, 'glow', T(0, -.025, 0) @ R(90, 'X')); p.cyl(.03, .07, 'glow', T(0, -.005, 0) @ R(90, 'X'), n=20)
    for y in (.35, .42, .49, 1.05, 1.12, 1.19, 1.75, 1.82, 1.89): p.ring(r-.004, .006, 'glow' if round(y*100) % 7 == 0 else 'trim', T(0, y, 0) @ R(90, 'X'), n=32, k=6)
    return p.bend(lambda v: v+Vector((0, -2.62, 0))).mesh(f'tube{i+1}')
def make_gear(n, r, name):               # 平歯車（モジュール共通）
    p = Part(); m = 2*r/n; P = []
    for i in range(n):
        for f, rr in ((-.27, r-m*1.1), (-.17, r+m*.85), (.17, r+m*.85), (.27, r-m*1.1)): t = 2*pi*(i+f)/n; P.append((rr*cos(t), rr*sin(t)))
    p.plate(P, .05, 'trim', bev=.004)
    for z in (.03, -.03):
        p.ring(r*.66, r*.07, 'glow', T(0, 0, z), k=8); p.cyl(r*.42, .03, 'frame', T(0, 0, z)); p.cyl(r*.16, .045, 'glow', T(0, 0, z), n=16, bev=.003)
        p.box(r*.75, r*.12, .02, 'panel', T(0, 0, z*1.35), .003)
    return p.mesh(name)
def make_piston(rod):                    # 原点が支点、+Y へ伸びる
    p = Part()
    if rod: p.cyl(.018, .56, 'hamon', T(0, .28, 0) @ R(90, 'X'), n=14, bev=.003); p.cyl(.04, .06, 'frame', n=18); p.cyl(.018, .07, 'glow', n=10, bev=0)
    else:
        p.cyl(.036, .34, 'frame', T(0, .20, 0) @ R(90, 'X'), n=18); p.cyl(.045, .07, 'frame', n=18); p.cyl(.02, .08, 'trim', n=6, bev=0)
        for y in (.12, .19, .26): p.ring(.036, .008, 'glow', T(0, y, 0) @ R(90, 'X'), n=20, k=6)
        p.cyl(.042, .04, 'trim', T(0, .36, 0) @ R(90, 'X'), n=18)
    return p.mesh('rod' if rod else 'cylinder')
def sweep(sec, y0, y1, n, cols, name):  # 断面を y 方向に並べた刃。角は折り目として残す
    bm = bmesh.new(); ys = [y0+(y1-y0)*i/n for i in range(n+1)]; loops = len(sec(y0+1e-4))
    for L in range(loops):
        G = [[bm.verts.new((x, y, z)) for x, z in sec(min(max(y, y0+1e-4), y1-1e-4))[L]] for y in ys]; m = len(G[0])
        for j in range(n):
            for a in range(m): f = bm.faces.new((G[j][a], G[j][(a+1) % m], G[j+1][(a+1) % m], G[j+1][a])); f.material_index = MN.index(cols[L][a]); f.smooth = True
        for g in (G[0][::-1], G[-1]): f = bm.faces.new(g); f.material_index = MN.index('shinogi')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces: f.smooth = True
    return bm
HT = .0140                              # 刃の厚みの半分（層 0.034 に収まる）
def make_shell(tip):
    L = TIP if tip else STEP
    def sec(y):
        e, bk, r = .38, .26, .16
        if tip and y > .3:
            u = (y-.3)/(L-.3); e = .38+(-.255-.38)*u**2.3; r = min(r, -bk+(e+bk)*.62)
        W = e+bk; d = min(y, 9 if tip else L-y); g = sqrt(max(0, .16**2-d*d))
        g = min(g, max(0, r)*.96 if r < .16 else .158) if W > .3 else 0
        hw = W*(.21+.035*sin(y/STEP*2*pi)+.018*sin(y/STEP*6*pi+1)); s = max(e-hw, r+.002); m = 0 if W > .3 else (r-bk)/2
        ez = HT*(1-(s-r)/max(e-r, 1e-4))*.9+.001; bz = HT*.72; zz = lambda x: bz+(HT-bz)*(x+bk)/max(r+bk, 1e-4)
        gw = min(.017, (e-s)*.3)
        a, c = min(m+g, r-.001), max(m-g, -bk+.001)
        return [[(a, zz(a)), (r, HT), (s, ez), (s+gw, ez-(ez-.0015)*gw/max(e-s, 1e-4)), (e, .0015), (e, -.0015), (s+gw, -ez+(ez-.0015)*gw/max(e-s, 1e-4)), (s, -ez), (r, -HT), (a, -zz(a))], [(c, zz(c)), (-bk, bz), (-bk, -bz), (c, -zz(c))]]
    bm = sweep(sec, 0, L, 60 if tip else 36, [['jigane', 'shinogi', 'glow', 'hamon', 'hamon', 'hamon', 'glow', 'shinogi', 'jigane', 'panel'], ['jigane', 'trim', 'jigane', 'panel']], '')
    p = Part(); me = bpy.data.meshes.new('t'); bm.to_mesh(me); p.bm.from_mesh(me)
    if not tip:
        for z in (1, -1): p.sakura(-.045, .46, z*.0128, .085, .004, a0=90+18*z)
    p.cyl(.142, .029, 'shinogi', bev=.005, n=32); p.ring(.105, .007, 'trim', T(0, 0, .0095), k=6); p.ring(.105, .007, 'trim', T(0, 0, -.0095), k=6)
    p.cyl(.045, .034, 'trim', n=6, bev=.003)
    return p.bend(lambda v: Vector((v.x, v.y, v.z*.76))).mesh('tip' if tip else 'shell')
def make_fang():
    y0, y1 = -.1, FL_-FP
    def sec(y):
        u = (y-y0)/(y1-y0); q = (.12+.075*sin(min(1, u*2.2)*pi/2)) if u < .5 else .195*max(.02, 1-((u-.5)/.5)**2.2); z = HT*(1 if u < .8 else 1-.8*(u-.8)/.2)
        g = min(.012, q*.2); return [[(-g, z), (g, z), (q*.62, z*.6), (q, .0015), (q, -.0015), (q*.62, -z*.6), (g, -z), (-g, -z), (-q*.62, -z*.6), (-q, -.0015), (-q, .0015), (-q*.62, z*.6)]]
    bm = sweep(sec, y0, y1, 40, [['glow', 'shinogi', 'hamon', 'hamon', 'hamon', 'shinogi', 'glow', 'shinogi', 'hamon', 'hamon', 'hamon', 'shinogi']], '')
    p = Part(); me = bpy.data.meshes.new('t'); bm.to_mesh(me); p.bm.from_mesh(me)
    p.cyl(.095, .030, 'frame', bev=.005, n=24); p.cyl(.05, .034, 'glow', bev=.003, n=16); return p.bend(lambda v: Vector((v.x, v.y, v.z*.76))).mesh('fang')

ob = {}
col = bpy.data.collections.new('五十相の刀'); sc.collection.children.link(col)
def obj(n, me): o = bpy.data.objects.new(n, me); col.objects.link(o); o.rotation_mode = 'QUATERNION'; ob[n] = o; return o
G = dict(gear=make_gear(18, .15, 'gear'), idler=make_gear(12, .1, 'idler'), carrier=make_carrier(), cylinder=make_piston(0), rod=make_piston(1), half1=make_half(1), half2=make_half(-1), claw=make_claw(), lever=make_lever(), tsuba=make_petal(), shell=make_shell(0), tip=make_shell(1), fang=make_fang(), **{f'tube{i+1}': make_tube(i) for i in range(4)})
OB = []
for n, g, par in PARTS:                  # 親子関係がそのまま関節の繋がり
    o = obj(n, G[g]); OB.append(o)
    if par >= 0: o.parent = OB[par]
def tube_path(P, r=.03, n=160, k=6):     # 鋼線
    P = [Vector(p) for p in P]; out = []; Q = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; C = []
    for i in range(n+1):
        u = i/n*(len(P)-1); j = min(int(u), len(P)-2); u -= j; a, b, c, d = Q[j:j+4]
        C.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3) if len(P) != 5 or not straight else b.lerp(c, u))
    N = Vector((0, 0, 1))
    for i in range(n+1):
        t = (C[min(i+1, n)]-C[max(i-1, 0)]).normalized(); N = (N-t*N.dot(t)).normalized(); B = t.cross(N)
        out += [C[i]+r*(N*cos(a*2*pi/k)+B*sin(a*2*pi/k)) for a in range(k)]
    return out
WIRES = {}
for k, f in enumerate(FORMS):
    if f.wire: straight = isinstance(f.wire, str); WIRES[k] = tube_path(wire(k))
WOB = {}
for k, V in WIRES.items():               # 糸巻きから繰り出す（ベベルではなく構築モディファイアで伸ばす）
    me = bpy.data.meshes.new('鋼線'); me.from_pydata([tuple(v) for v in V], [], [(i*6+a, i*6+(a+1) % 6, (i+1)*6+(a+1) % 6, (i+1)*6+a) for i in range(160) for a in range(6)])
    me.materials.append(MATS['trim']); o = bpy.data.objects.new(f'鋼線 {FORMS[k].name}', me); col.objects.link(o); WOB[k] = o; o.hide_render = o.hide_viewport = True

def setpose(loc):
    for o, (l, q) in zip(OB, loc): o.location, o.rotation_quaternion = l, q
def pose(k):
    setpose(state(k, k, 1))
    for j, o in WOB.items(): o.hide_render = j != k
    bpy.context.view_layer.update()
def bbox(k):
    W = world(state(k, k, 1)); return [W[i] @ Vector(c) for i, o in enumerate(OB) for c in o.bound_box]+WIRES.get(k, [])

cmd = sys.argv[1] if len(sys.argv) > 1 else 'build'
# ── 光とカメラ ──
def light(n, loc, size, power, c=(1, 1, 1), sy=None):
    l = bpy.data.lights.new(n, 'AREA'); l.energy = power; l.size = size; l.color = c
    if sy: l.shape = 'RECTANGLE'; l.size_y = sy
    o = bpy.data.objects.new(n, l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
light('主光', (-9, 9, 13), 5, 2800, (1, .97, .94), 14); light('縁光', (13, 3, -5), 3, 4200, (1, .90, .95), 16); light('縁光左', (-13, -2, -6), 3, 3400, (1, .90, .95), 16); light('補助', (8, -8, 12), 10, 900)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND'); bg.inputs[0].default_value = (.75, .76, .78, 1); bg.inputs[1].default_value = .55
cam = bpy.data.objects.new('カメラ', bpy.data.cameras.new('カメラ')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
VIEW = (Matrix.Rotation(radians(-22), 4, 'Y') @ Matrix.Rotation(radians(-9), 4, 'X'))
def frame_cam(k, asp):
    vi = VIEW.inverted(); P = [vi @ p for p in bbox(k)]
    lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]
    c = VIEW @ Vector([(a+b)/2 for a, b in zip(lo, hi)]); W, H_ = hi[0]-lo[0], hi[1]-lo[1]
    cam.data.ortho_scale = max(H_, W/asp)*1.1; cam.matrix_world = Matrix.Translation(c) @ VIEW @ T(0, 0, 30)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'; sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
if cmd == 'render':
    ks = [int(a)-1 for a in sys.argv[2:]] or range(N); W, H_ = map(int, os.environ.get('RES', '480x640').split('x'))
    sc.cycles.samples = int(os.environ.get('SPP', 32)); sc.render.resolution_x, sc.render.resolution_y = W, H_
    for k in ks:
        pose(k); frame_cam(k, W/H_); sc.render.filepath = os.path.join(os.environ.get('OUT', HERE+'/renders'), f'{k+1:02d}.png'); bpy.ops.render.render(write_still=True)
    sys.exit()

# ── キーフレーム ──
print('keys…', flush=True)
T_ = HOLD+MOVE; last = {}; keys = {o: [] for o in OB}
def rec(fr, loc):
    for o, (l, q) in zip(OB, loc):
        q = q.copy()
        if o in last and last[o].dot(q) < 0: q.negate()
        last[o] = q; keys[o].append((fr, *l, *q))
for k in range(N):
    fr = 1+k*T_; sc.timeline_markers.new(f'{k+1:02d} {FORMS[k].name}', frame=fr); rec(fr, state(k, k, 1))
    for i in range(0, MOVE, 2): rec(fr+HOLD+i, state(k, (k+1) % N, i/MOVE))
    if k in WOB:
        o = WOB[k]
        for fr_, h_ in ((0, True), (fr, False), (fr+HOLD, True)):
            o.hide_render = o.hide_viewport = h_; o.keyframe_insert('hide_render', frame=fr_); o.keyframe_insert('hide_viewport', frame=fr_)
rec(1+N*T_, state(0, 0, 1))
for o, K_ in keys.items():
    o.location = K_[0][1:4]; o.rotation_quaternion = K_[0][4:]; o.keyframe_insert('location', frame=1); o.keyframe_insert('rotation_quaternion', frame=1)
    fcs = o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    for fc in fcs:
        c = fc.array_index+(1 if fc.data_path == 'location' else 4); n = len(K_); fc.keyframe_points.add(n-1)
        fc.keyframe_points.foreach_set('co', [x for r_ in K_ for x in (r_[0], r_[c])])
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        fc.update()
sc.frame_start, sc.frame_end = 1, N*T_; sc.frame_set(1); frame_cam(0, .75); sc.render.resolution_x, sc.render.resolution_y = 1080, 1440
bpy.ops.wm.save_as_mainfile(filepath=HERE+'/katana_50.blend', compress=True)

if 'glb' in sys.argv:                    # 全形態を並べたアニメーション付きGLB
    bpy.ops.export_scene.gltf(filepath=HERE+'/katana_50.glb', export_format='GLB', export_morph=False, export_force_sampling=False, export_animation_mode='SCENE', export_cameras=False, export_lights=False)

# ── 閲覧ページ用データ ──
buf = bytearray(); toc = {}
def put(n, fmt, arr):
    while len(buf) % 4: buf.append(0)
    toc[n] = [len(buf), len(arr)]; buf.extend(struct.pack(f'<{len(arr)}{fmt}', *arr))
Q16, QP = 1500, 9000                   # 丸めの細かさ（刃は細かく）
meta = dict(q={g: (QP if g in ('shell', 'tip', 'fang') else Q16) for g in G}, phase=PHASE, mats=[[*MATS[m]['pbr']] for m in MN], parts=PARTS, geo={}, forms=[], fams=FAMS)
r3 = lambda x: round(x, 4)
for k, f in enumerate(FORMS):
    P = bbox(k); bb = [round(g_(p[i] for p in P), 2) for g_ in (min, max) for i in range(3)]
    W_ = WIRES.get(k); w0 = [[r3(sum(W_[i*6+a][c] for a in range(6))/6) for c in range(3)] for i in range(0, 161, 2)] if W_ else 0
    meta['forms'].append(dict(n=f.name, y=f.yomi, f=f.fam, t=f.note, k=f.kai, d=f.dan, b=bb, h1=[*map(r3, f.r1[0]), r3(DEG(f.r1[1]))], h2=[*map(r3, f.h2.to_translation()), r3(DEG(f.h2.to_quaternion()))], id=int(f.h2 == I), piv=[*map(r3, f.piv)], tube=f.tube, ts=f.tsuba, cl=f.claw, s=[f.sa, f.sb], ch=[{a: ([r3(v) for v in x] if isinstance(x, list) else x) for a, x in c.items()} for c in f.ch], w=w0))
for g, me in G.items():                  # 面取り済みの法線ごと書き出す
    me.calc_loop_triangles(); vd, idx, by = {}, [], {}
    pos, nor = [], []; cn = me.corner_normals
    for t in me.loop_triangles:
        for li in t.loops:
            v = me.vertices[me.loops[li].vertex_index].co; n = cn[li].vector
            key = (*[round(c*meta['q'][g]) for c in v], *[round(c*120) for c in n])
            if key not in vd: vd[key] = len(vd); pos += key[:3]; nor += [max(-127, min(127, c)) for c in key[3:]]
            by.setdefault(t.material_index, []).append(vd[key])
    gr = []
    for mi in sorted(by): gr.append([len(idx), len(by[mi]), mi]); idx += by[mi]
    put(g+'p', 'h', pos); put(g+'n', 'b', nor); put(g+'i', 'I', idx); meta['geo'][g] = gr; print(g, len(vd), len(idx)//3)
meta['toc'] = toc
open(HERE+'/data.js', 'w').write('window.KATANA='+json.dumps(meta, ensure_ascii=False, separators=(',', ':'))+';\nwindow.KATANA.bin="'+base64.b64encode(bytes(buf)).decode()+'";\n')
print('bin', len(buf))
