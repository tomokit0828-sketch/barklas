"""Blender (bpy 5.x) で刀を組む。形の変わらない剛体部品を親子の関節で繋ぎ、回転と滑りだけで50形態に変形させる。
  python3 build.py            → katana_50.blend と data.js（glb を付けると katana_50.glb も）
  python3 build.py render 1 5 → 指定した形態だけ renders/ に描画"""
import bpy, bmesh, sys, os, json, base64, struct
from math import *
from mathutils import Matrix, Vector
from motion import *
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
HOLD, MOVE = 12, 72                      # 1形態あたりの静止と変形のコマ数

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
MN = ['jigane', 'shinogi', 'hamon', 'frame', 'panel', 'trim', 'ito', 'red']
mat('jigane', (.085, .09, .1), .95, .36)     # 地鉄
mat('shinogi', (.012, .013, .016), .9, .24)  # 黒い面
mat('hamon', (.82, .84, .87), 1, .17)        # 刃文から先
mat('frame', (.06, .06, .065), .95, .42)
mat('panel', (.014, .014, .016), .5, .5)
mat('trim', (.62, .63, .65), 1, .28)
mat('ito', (.018, .018, .021), 0, .82)
mat('red', (.55, .012, .02), .3, .35)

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
def make_half(sg):                     # 柄の半割り。内側は筒と刃の通り道として空ける
    p = Part(); Z = .235
    p.plate(oval(.24, -2.5, .02, .07), .08, 'panel', Z-.045, .025)
    for q in (1, -1):
        rail = [(q*.17, -.12), (q*.30, -.12), (q*.30, -1.05), (q*.26, -1.16), (q*.30, -1.27), (q*.30, -2.42), (q*.17, -2.42)]
        p.plate(rail, .24, 'frame', .125, .03)
        for y0, y1 in ((-.2, -1.02), (-1.32, -2.36)): p.plate([(q*.27, y0), (q*.32, y0), (q*.32, y1), (q*.27, y1)], .08, 'trim', .12, .012)
    for q in (1, -1): p.plate([(q*.2, -.2), (q*.25, -.2), (q*.25, -2.36), (q*.2, -2.36)], .012, 'trim', .006, .003)   # 内側の合わせ目
    N = 7; h = 2.1/N
    for i in range(N):
        y = -.28-h*(i+.5)
        for d in (1, -1): p.box(hypot(.52, h), .085, .05, 'ito', T(0, y, Z+.01+.018*(d*(-1)**i > 0)) @ Matrix.Rotation(d*atan2(h, .52), 4, 'Z'), .018)
        if i < N-1: p.plate([(-.075, y-h/2), (0, y-h/2-.055), (.075, y-h/2), (0, y-h/2+.055)], .05, 'trim', Z-.005, .012)
    p.box(.64, .12, .14, 'frame', T(0, -.13, Z), .035); p.box(.62, .1, .13, 'frame', T(0, -2.42, Z), .035)
    p.cyl(.045, .05, 'trim', T(0, -.13, Z+.07), n=14); p.cyl(.02, .06, 'panel', T(0, -.13, Z+.07), n=6, bev=0)
    # 柄頭（ピン穴つき）
    p.plate([(-.26, -2.44), (.27, -2.44), (.3, -2.66), (.2, -2.84), (.12, -3.2), (-.05, -3.28), (-.12, -3.12), (-.3, -3.1), (-.42, -2.98), (-.36, -2.78), (-.27, -2.68)], .1, 'frame', Z-.045, .035)
    p.plate([(-.16, -2.52), (.18, -2.52), (.2, -2.65), (.1, -2.8), (-.05, -2.72), (-.2, -2.74)], .05, 'panel', Z+.015, .015)
    p.cyl(.1, .07, 'panel', T(POM.x, POM.y, Z)); p.ring(.085, .018, 'trim', T(POM.x, POM.y, Z+.035), n=24, k=8); p.cyl(.035, .08, 'red', T(POM.x, POM.y, Z), n=12, bev=0)
    # 鎺元の頬板
    p.plate([(-.36, -.1), (.36, -.1), (.47, .06), (.4, .3), (.5, .5), (.36, .74), (.3, 1.02), (.12, 1.3), (.06, .96), (-.1, .88), (-.22, 1.12), (-.36, .98), (-.33, .72), (-.45, .52), (-.4, .22), (-.47, .06)], .09, 'frame', .255, .03)
    p.plate([(-.3, .0), (.05, .0), (.12, .14), (.3, .16), (.36, .3), (.3, .42), (.38, .52), (.27, .72), (.2, .98), (.12, .82), (-.02, .74), (-.24, .78), (-.27, .6), (-.36, .5), (-.3, .25)], .06, 'panel', .315, .018)
    p.plate([(-.2, .06), (.0, .06), (.05, .18), (-.04, .22), (-.22, .2)], .04, 'frame', .35, .012); p.plate([(.16, .6), (.25, .6), (.18, .84), (.13, .76)], .03, 'trim', .345, .008)
    for i in range(3): p.plate([(-.3, .56+i*.06), (-.18, .56+i*.06), (-.16, .59+i*.06), (-.28, .59+i*.06)], .03, 'trim', .345, .006)
    p.cyl(.18, .08, 'frame', T(0, .42, .36)); p.ring(.135, .022, 'trim', T(0, .42, .40)); p.ring(.062, .016, 'trim', T(0, .42, .40), n=24, k=8); p.cyl(.045, .09, 'red', T(0, .42, .36), n=16)
    p.cyl(.075, .20, 'trim', T(0, .42, .115), n=20)
    for x, y in ((.3, .06), (-.3, .9), (.22, .94)): p.cyl(.035, .05, 'trim', T(x, y, .31), n=12)
    if sg < 0:
        bmesh.ops.scale(p.bm, vec=(1, 1, -1), verts=p.bm.verts); bmesh.ops.reverse_faces(p.bm, faces=p.bm.faces)
    return p.mesh('half1' if sg > 0 else 'half2')
def make_claw():                       # 鉤。軸が原点
    p = Part(); o = [(.0, .1), (.16, .09), (.4, .0), (.62, -.16), (.78, -.4), (.8, -.55), (.68, -.42), (.5, -.24), (.3, -.13), (.12, -.13), (.02, -.24), (-.07, -.1)]
    p.plate(o, .1, 'frame', bev=.028); p.both([(.05, .04), (.18, .03), (.4, -.06), (.55, -.18), (.36, -.1), (.12, -.07)], .03, 'panel', .05, .01)
    p.screw(0, 0, .06, .055); return p.mesh('claw')
def make_lever():
    p = Part(); p.plate([(-.05, 0), (.05, 0), (.09, .3), (.03, .42), (-.04, .36)], .11, 'red', bev=.025); p.screw(0, .05, .06, .03); return p.mesh('lever')
def make_petal():                      # 鍔の一弁。XZ面、厚みY
    p = Part(); a = lambda r, d: (r*cos(radians(d)), r*sin(radians(d)))
    o = [a(.3, 2), a(.72, 2), a(.8, 8), a(.86, 20), a(.78, 30), a(.84, 38), a(.98, 45), a(.84, 52), a(.78, 60), a(.86, 70), a(.8, 82), a(.72, 88), a(.3, 88), a(.27, 45)]
    p.plate(o, .1, 'frame', bev=.028)
    p.both([a(.4, 14), a(.68, 10), a(.73, 22), a(.62, 34), a(.42, 36)], .03, 'panel', .055, .01); p.both([a(.4, 76), a(.68, 80), a(.73, 68), a(.62, 56), a(.42, 54)], .03, 'panel', .055, .01)
    p.both([a(.5, 43), a(.86, 43.5), a(.92, 45), a(.86, 46.5), a(.5, 47)], .03, 'trim', .055, .006)
    c = Matrix.Rotation(radians(45), 4, 'Y')      # 内側の縁を蝶番の軸にする
    return p.bend(lambda v: (c @ Vector((v.x, v.z, -v.y)))*1.2-Vector((.38, 0, 0))).mesh('tsuba')
def make_tube(i):
    p = Part(); r = (.146, .124, .102, .08)[i]; p.tube(r, r-.014, 2.3, 'frame'); p.tube(r+.003, r-.014, .1, 'trim')
    return p.bend(lambda v: v+Vector((0, -2.62, 0))).mesh(f'tube{i+1}')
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
        w = abs(y-.47)/.17
        if w < 1: g = max(g, .075*(1-w**6)**.5)
        g = min(g, max(0, r)*.96 if r < .16 else .158) if W > .3 else 0
        hw = W*(.21+.035*sin(y/STEP*2*pi)+.018*sin(y/STEP*6*pi+1)); s = max(e-hw, r+.002); m = 0 if W > .3 else (r-bk)/2
        ez = HT*(1-(s-r)/max(e-r, 1e-4))*.9+.001; bz = HT*.72; zz = lambda x: bz+(HT-bz)*(x+bk)/max(r+bk, 1e-4)
        a, c = min(m+g, r-.001), max(m-g, -bk+.001)
        return [[(a, zz(a)), (r, HT), (s, ez), (e, .0015), (e, -.0015), (s, -ez), (r, -HT), (a, -zz(a))], [(c, zz(c)), (-bk, bz), (-bk, -bz), (c, -zz(c))]]
    bm = sweep(sec, 0, L, 60 if tip else 36, [['jigane', 'shinogi', 'hamon', 'hamon', 'hamon', 'shinogi', 'jigane', 'panel'], ['jigane', 'trim', 'jigane', 'panel']], '')
    p = Part(); me = bpy.data.meshes.new('t'); bm.to_mesh(me); p.bm.from_mesh(me)
    p.cyl(.142, .029, 'frame', bev=.005, n=32); p.ring(.112, .006, 'trim', T(0, 0, .0125), k=6); p.ring(.112, .006, 'trim', T(0, 0, -.0125), k=6)
    p.cyl(.045, .034, 'trim', n=6, bev=.003)
    return p.mesh('tip' if tip else 'shell')
def make_fang():
    y0, y1 = -.1, FL_-FP
    def sec(y):
        u = (y-y0)/(y1-y0); q = (.12+.075*sin(min(1, u*2.2)*pi/2)) if u < .5 else .195*max(.02, 1-((u-.5)/.5)**2.2); z = HT*(1 if u < .8 else 1-.8*(u-.8)/.2)
        return [[(0, z), (q*.62, z*.6), (q, .0015), (q, -.0015), (q*.62, -z*.6), (0, -z), (-q*.62, -z*.6), (-q, -.0015), (-q, .0015), (-q*.62, z*.6)]]
    bm = sweep(sec, y0, y1, 40, [['shinogi', 'hamon', 'hamon', 'hamon', 'shinogi', 'shinogi', 'hamon', 'hamon', 'hamon', 'shinogi']], '')
    p = Part(); me = bpy.data.meshes.new('t'); bm.to_mesh(me); p.bm.from_mesh(me)
    p.cyl(.095, .030, 'frame', bev=.005, n=24); p.cyl(.05, .034, 'red', bev=.003, n=16); return p.mesh('fang')

ob = {}
col = bpy.data.collections.new('五十相の刀'); sc.collection.children.link(col)
def obj(n, me): o = bpy.data.objects.new(n, me); col.objects.link(o); o.rotation_mode = 'QUATERNION'; ob[n] = o; return o
G = dict(half1=make_half(1), half2=make_half(-1), claw=make_claw(), lever=make_lever(), tsuba=make_petal(), shell=make_shell(0), tip=make_shell(1), fang=make_fang(), **{f'tube{i+1}': make_tube(i) for i in range(4)})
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
light('主光', (-9, 9, 13), 5, 2600, (1, .97, .93), 14); light('縁光', (13, 3, -5), 3, 3200, (.85, .92, 1), 16); light('縁光左', (-13, -2, -6), 3, 2200, (1, 1, 1), 16); light('補助', (8, -8, 12), 10, 900)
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
    ks = [int(a)-1 for a in sys.argv[2:]] or range(50); W, H_ = map(int, os.environ.get('RES', '480x640').split('x'))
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
for k in range(50):
    fr = 1+k*T_; sc.timeline_markers.new(f'{k+1:02d} {FORMS[k].name}', frame=fr); rec(fr, state(k, k, 1))
    for i in range(0, MOVE, 2): rec(fr+HOLD+i, state(k, (k+1) % 50, i/MOVE))
    if k in WOB:
        o = WOB[k]
        for fr_, h_ in ((0, True), (fr, False), (fr+HOLD, True)):
            o.hide_render = o.hide_viewport = h_; o.keyframe_insert('hide_render', frame=fr_); o.keyframe_insert('hide_viewport', frame=fr_)
rec(1+50*T_, state(0, 0, 1))
for o, K_ in keys.items():
    o.location = K_[0][1:4]; o.rotation_quaternion = K_[0][4:]; o.keyframe_insert('location', frame=1); o.keyframe_insert('rotation_quaternion', frame=1)
    fcs = o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    for fc in fcs:
        c = fc.array_index+(1 if fc.data_path == 'location' else 4); n = len(K_); fc.keyframe_points.add(n-1)
        fc.keyframe_points.foreach_set('co', [x for r_ in K_ for x in (r_[0], r_[c])])
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
        fc.update()
sc.frame_start, sc.frame_end = 1, 50*T_; sc.frame_set(1); frame_cam(0, .75); sc.render.resolution_x, sc.render.resolution_y = 1080, 1440
bpy.ops.wm.save_as_mainfile(filepath=HERE+'/katana_50.blend', compress=True)

if 'glb' in sys.argv:                    # 形態1〜50を並べたアニメーション付きGLB
    bpy.ops.export_scene.gltf(filepath=HERE+'/katana_50.glb', export_format='GLB', export_morph=False, export_force_sampling=False, export_animation_mode='SCENE', export_cameras=False, export_lights=False)

# ── 閲覧ページ用データ ──
buf = bytearray(); toc = {}
def put(n, fmt, arr):
    while len(buf) % 4: buf.append(0)
    toc[n] = [len(buf), len(arr)]; buf.extend(struct.pack(f'<{len(arr)}{fmt}', *arr))
Q16, QP = 1500, 9000                   # 丸めの細かさ（刃は細かく）
meta = dict(q={g: (QP if g in ('shell', 'tip', 'fang') else Q16) for g in G}, mats=[[*MATS[m]['pbr']] for m in MN], parts=PARTS, geo={}, forms=[], fams=FAMS)
r3 = lambda x: round(x, 4)
for k, f in enumerate(FORMS):
    P = bbox(k); bb = [round(g_(p[i] for p in P), 2) for g_ in (min, max) for i in range(3)]
    W_ = WIRES.get(k); w0 = [[r3(sum(W_[i*6+a][c] for a in range(6))/6) for c in range(3)] for i in range(0, 161, 2)] if W_ else 0
    meta['forms'].append(dict(n=f.name, y=f.yomi, f=f.fam, t=f.note, b=bb, h1=[*map(r3, f.r1[0]), r3(DEG(f.r1[1]))], h2=[*map(r3, f.h2.to_translation()), r3(DEG(f.h2.to_quaternion()))], id=int(f.h2 == I), piv=[*map(r3, f.piv)], tube=f.tube, ts=f.tsuba, cl=f.claw, s=[f.sa, f.sb], ch=[{a: ([r3(v) for v in x] if isinstance(x, list) else x) for a, x in c.items()} for c in f.ch], w=w0))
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
