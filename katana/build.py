"""Blender (bpy 5.x) で刀を組み、50形態をシェイプキーとキーフレームにする。
  python3 build.py            → katana_50.blend と data.js（glb を付けると katana_50.glb も）
  python3 build.py render 1 5 → 指定した形態だけ renders/ に描画"""
import bpy, bmesh, sys, os, json, base64, struct
from math import *
from mathutils import Matrix, Vector
from forms import *
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
HOLD, STEP = 12, 36                      # 1形態あたりのコマ数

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
        me.set_sharp_from_angle(angle=radians(38)); return me

def oval(w, y0, y1, c): return [(-w, y0+c), (-w+c, y0), (w-c, y0), (w, y0+c), (w, y1-c), (w-c, y1), (-w+c, y1), (-w, y1-c)]
def make_grip():
    p = Part()
    p.plate(oval(.235, -2.5, .02, .07), .30, 'panel', bev=.09)                       # 芯
    for q in (1, -1):                                                                # 前後の骨
        p.plate([(q*.17, -.12), (q*.29, -.12), (q*.29, -1.05), (q*.25, -1.16), (q*.29, -1.27), (q*.29, -2.42), (q*.17, -2.42)], .24, 'frame', bev=.04)
        p.plate([(q*.26, -.2), (q*.305, -.2), (q*.305, -1.02), (q*.26, -1.02)], .1, 'trim', bev=.012)
        p.plate([(q*.26, -1.32), (q*.305, -1.32), (q*.305, -2.36), (q*.26, -2.36)], .1, 'trim', bev=.012)
    # 菱巻き
    N = 7; h = 2.1/N
    for i in range(N):
        y = -.28-h*(i+.5)
        for q in (1, -1):
            for d in (1, -1):
                L = hypot(.52, h)
                p.box(L, .085, .05, 'ito', T(0, y, q*(.178+.018*(d*(-1)**i > 0))) @ Matrix.Rotation(d*atan2(h, .52), 4, 'Z'), .018)
            p.plate([(-.075, y-h/2), (0, y-h/2-.055), (.075, y-h/2), (0, y-h/2+.055)], .05, 'trim', q*.16, .012) if i < N-1 else 0
        for q in (1, -1): p.box(.05, .11, .3, 'ito', T(q*.275, y-h/2 if i < N-1 else y, 0), .02) if i % 2 else 0
    p.box(.62, .12, .4, 'frame', T(0, -.13), .035); p.box(.6, .1, .38, 'frame', T(0, -2.42), .035)
    p.screw(0, -.13, .195, .045); p.screw(0, -2.42, .185, .04)
    return p.bend(lambda v: Vector((v.x+.035*sin(-v.y*1.25)*1.2-.018*v.y*v.y, v.y, v.z))).mesh('grip')
def make_pommel():
    p = Part()
    p.plate([(-.26, 0), (.27, 0), (.3, -.18), (.2, -.36), (.1, -.72), (-.05, -.8), (-.06, -.5), (-.2, -.42), (-.42, -.5), (-.36, -.3), (-.27, -.2)], .26, 'frame', bev=.045)
    p.both([(-.16, -.06), (.18, -.06), (.2, -.17), (.1, -.33), (.04, -.55), (-.01, -.36), (-.14, -.28)], .06, 'panel', .135)
    p.screw(.05, -.17, .165, .06)
    return p.bend(lambda v: v+Vector((-.13, -2.48, 0))).mesh('pommel')
def make_housing():
    p = Part()
    p.plate([(-.36, -.1), (.36, -.1), (.47, .06), (.4, .3), (.5, .5), (.36, .74), (.3, 1.1), (.12, 1.42), (.06, 1.0), (-.1, .92), (-.22, 1.2), (-.36, 1.02), (-.33, .72), (-.45, .52), (-.4, .22), (-.47, .06)], .26, 'frame', bev=.04)
    p.both([(-.3, .0), (.05, .0), (.12, .14), (.3, .16), (.36, .3), (.3, .42), (.38, .52), (.27, .72), (.2, 1.02), (.12, .84), (-.02, .74), (-.24, .78), (-.27, .6), (-.36, .5), (-.3, .25)], .08, 'panel', .15, .022)
    p.both([(-.2, .06), (.0, .06), (.05, .18), (-.04, .24), (-.22, .2)], .05, 'frame', .2, .015)
    p.both([(.16, .56), (.25, .56), (.18, .84), (.13, .74)], .04, 'trim', .19, .01)
    for i in range(3): p.both([(-.3+.0, .56+i*.06), (-.16, .56+i*.06), (-.14, .59+i*.06), (-.28, .59+i*.06)], .03, 'trim', .2, .006)
    for q in (1, -1):
        p.cyl(.18, .1, 'frame', T(.02, .42, q*.2)); p.ring(.135, .022, 'trim', T(.02, .42, q*.25)); p.ring(.062, .016, 'trim', T(.02, .42, q*.25), n=24, k=8); p.cyl(.05, .1, 'panel', T(.02, .42, q*.21), n=16)
    p.screw(.3, .06, .16, .04).screw(-.3, .95, .14, .035).screw(.22, 1.0, .14, .03)
    return p.mesh('housing')
def make_claw():                       # 鉤。軸が原点
    p = Part(); o = [(.0, .1), (.16, .09), (.4, .0), (.62, -.16), (.78, -.4), (.8, -.55), (.68, -.42), (.5, -.24), (.3, -.13), (.12, -.13), (.02, -.24), (-.07, -.1)]
    p.plate(o, .15, 'frame', bev=.035); p.both([(.05, .04), (.18, .03), (.4, -.06), (.55, -.18), (.36, -.1), (.12, -.07)], .03, 'panel', .08, .01)
    p.screw(0, 0, .085, .055); return p.mesh('claw')
def make_lever():
    p = Part(); p.plate([(-.05, 0), (.05, 0), (.09, .3), (.03, .42), (-.04, .36)], .11, 'red', bev=.025); p.screw(0, .05, .06, .03); return p.mesh('lever')
def make_petal():                      # 鍔の一弁。XZ面、厚みY
    p = Part(); a = lambda r, d: (r*cos(radians(d)), r*sin(radians(d)))
    o = [a(.3, 2), a(.72, 2), a(.8, 8), a(.86, 20), a(.78, 30), a(.84, 38), a(.98, 45), a(.84, 52), a(.78, 60), a(.86, 70), a(.8, 82), a(.72, 88), a(.3, 88), a(.27, 45)]
    p.plate(o, .1, 'frame', bev=.028)
    p.both([a(.4, 14), a(.68, 10), a(.73, 22), a(.62, 34), a(.42, 36)], .03, 'panel', .055, .01); p.both([a(.4, 76), a(.68, 80), a(.73, 68), a(.62, 56), a(.42, 54)], .03, 'panel', .055, .01)
    p.both([a(.5, 43), a(.86, 43.5), a(.92, 45), a(.86, 46.5), a(.5, 47)], .03, 'trim', .055, .006)
    return p.bend(lambda v: Vector((v.x, v.z, -v.y))).mesh('tsuba')
def make_pole():
    p = Part(); p.tube(.125, .085, 1.55, 'frame'); p.tube(.155, .1, .16, 'panel'); q = Part()
    q.tube(.16, .1, .1, 'trim')
    for a, y in ((0, .55), (90, .75), (180, .55), (270, .75)): p.box(.05, .6, .035, 'panel', RY(a) @ T(0, y+.1, .125), .01)
    me = q.mesh('x'); b = bmesh.new(); b.from_mesh(me); bmesh.ops.translate(b, verts=b.verts, vec=(0, 1.42, 0)); b.to_mesh(me); b.free(); p.bm.from_mesh(me)
    return p.mesh('pole')
def make_joint():
    p = Part(); p.cyl(.15, .34, 'frame'); p.cyl(.09, .38, 'panel', n=6)
    for q in (1, -1): p.ring(.115, .02, 'trim', T(0, 0, q*.175)); p.cyl(.03, .02, 'red', T(0, 0, q*.195), n=12, bev=0)
    return p.mesh('joint')

ob = {}
col = bpy.data.collections.new('五十相の刀'); sc.collection.children.link(col)
def obj(n, me): o = bpy.data.objects.new(n, me); col.objects.link(o); o.rotation_mode = 'QUATERNION'; ob[n] = o; return o
G = dict(grip=make_grip(), pommel=make_pommel(), housing=make_housing(), claw=make_claw(), lever=make_lever(), tsuba=make_petal(), pole=make_pole(), joint=make_joint())
RIGID = []                              # (名前, メッシュ, 形態→行列)
def rig(n, g, fn): obj(n, G[g]); RIGID.append((n, g, fn))
for i, h in ((1, 'h1'), (2, 'h2')):
    H = lambda f, h=h: getattr(f, h)[0]; c = lambda f, h=h: getattr(f, h)[1]
    rig(f'柄{i}', 'grip', H); rig(f'柄頭{i}', 'pommel', H); rig(f'鎺座{i}', 'housing', H)
    rig(f'鉤{i}a', 'claw', lambda f, H=H, c=c: H(f) @ T(.3, .1) @ R(4+38*c(f)))
    rig(f'鉤{i}b', 'claw', lambda f, H=H, c=c: H(f) @ T(-.3, .1) @ RY(180) @ R(-34+60*c(f)) @ S(.8))
    rig(f'引金{i}', 'lever', lambda f, H=H, c=c: H(f) @ T(-.34, .66) @ R(14+30*c(f)))
for i in range(4):
    def fn(f, i=i):
        M, z, sp, tl = f.tsuba; return M @ RY(90*i) @ RY(-45) @ T(sp, 0, 0) @ Matrix.Rotation(radians(tl), 4, 'Z') @ RY(45) @ S(z)
    rig(f'鍔{i+1}', 'tsuba', fn)
for i in range(4): rig(f'伸縮柄{i+1}', 'pole', lambda f, i=i: f.poles[i])
for i in range(8): rig(f'継手{i+1}', 'joint', lambda f, i=i: f.joints[i])

# ── 刃プレートと鋼線（形態ごとに頂点が動く → シェイプキー） ──
FM = ['jigane', 'shinogi', 'hamon', 'hamon', 'hamon', 'shinogi', 'jigane', 'jigane']  # 前半ループ7辺+溝壁
def plate_faces():
    F = []; C = 14
    def loop(ids, ms):
        n = len(ids)
        for j in range(K):
            for a in range(n):
                p, q = ids[a], ids[(a+1) % n]; F.append(((j*C+p, j*C+q, (j+1)*C+q, (j+1)*C+p), ms[a]))
        F.append((tuple(ids[::-1]), 'shinogi')); F.append((tuple(K*C+i for i in ids), 'shinogi'))
    loop(list(range(0, 7+1))[0:8], FM)
    loop(list(range(8, 14)), ['jigane', 'hamon', 'jigane', 'hamon', 'jigane', 'jigane'])
    return F
PF = plate_faces()
def wire_mesh(f, n=160, k=6):
    P = f.wire or [f.h1[0] @ Vector((0, -.6-.1*i, 0)) for i in range(6)]
    P = [Vector(p) for p in P]; r = .036 if f.wire else .01; out = []
    Q = [P[0]*2-P[1]]+P+[P[-1]*2-P[-2]]; C = []
    for i in range(n+1):
        u = i/n*(len(P)-1); j = min(int(u), len(P)-2); u -= j; a, b, c, d = Q[j:j+4]
        C.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    N = Vector((0, 0, 1))
    for i in range(n+1):
        t = (C[min(i+1, n)]-C[max(i-1, 0)]).normalized(); N = (N-t*N.dot(t)); N = N.normalized() if N.length > 1e-4 else t.orthogonal().normalized(); B = t.cross(N)
        out += [C[i]+r*(N*cos(a*2*pi/k)+B*sin(a*2*pi/k)) for a in range(k)]
    return out
WF = [((i*6+a, i*6+(a+1) % 6, (i+1)*6+(a+1) % 6, (i+1)*6+a), 'trim') for i in range(160) for a in range(6)]
def morph(n, faces, shapes):
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in shapes[0]], [], [f[0] for f in faces])
    for m in MN: me.materials.append(MATS[m])
    for p, f in zip(me.polygons, faces): p.material_index = MN.index(f[1])
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = obj(n, me); o.shape_key_add(name='基', from_mix=False)
    for i, s in enumerate(shapes):
        k = o.shape_key_add(name=f'{i+1:02d} {FORMS[i].name}', from_mix=False); k.data.foreach_set('co', [c for v in s for c in v]); k.slider_max = 1
    return o
print('morph…', flush=True)
PL = [morph(f'刃{i+1:02d}', PF, [f.plates[i][1] for f in FORMS]) for i in range(NP)]
WIRES = [wire_mesh(f) for f in FORMS]; WO = morph('鋼線', WF, WIRES)
def mats(k): return [(PL[i], FORMS[k].plates[i][0]) for i in range(NP)]+[(ob[n], fn(FORMS[k])) for n, g, fn in RIGID]

def pose(k):                             # 静止した一形態（描画用）
    for o, M in mats(k): o.matrix_basis = M
    for o in PL+[WO]:
        for i, kb_ in enumerate(o.data.shape_keys.key_blocks[1:]): kb_.value = 1. if i == k else 0.
    bpy.context.view_layer.update()
def bbox(k):
    pts = []
    for o, M in mats(k):
        src = FORMS[k].plates[PL.index(o)][1] if o in PL else [Vector(c) for c in o.bound_box]
        pts += [M @ v for v in src]
    if FORMS[k].wire: pts += WIRES[k]
    return pts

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
prev = {}
for k in range(50):
    fr = 1+k*STEP
    for o, M in mats(k):
        l, q, s = M.decompose()
        if o in prev and prev[o].dot(q) < 0: q.negate()
        prev[o] = q; o.location, o.rotation_quaternion, o.scale = l, q, s
        for fr_ in (fr, fr+HOLD):
            for d in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(d, frame=fr_)
    m = sc.timeline_markers.new(f'{k+1:02d} {FORMS[k].name}', frame=fr)
    for o in PL+[WO]:
        kb_ = o.data.shape_keys.key_blocks[k+1]
        for fr_, v in ((fr+HOLD-STEP, 0), (fr, 1), (fr+HOLD, 1), (fr+STEP, 0)):
            if fr_ >= 1: kb_.value = v; kb_.keyframe_insert('value', frame=fr_)
sc.frame_start, sc.frame_end = 1, 50*STEP; sc.frame_set(1); pose_k = 0; frame_cam(0, .75); sc.render.resolution_x, sc.render.resolution_y = 1080, 1440
bpy.ops.wm.save_as_mainfile(filepath=HERE+'/katana_50.blend', compress=True)

if 'glb' in sys.argv:                    # 形態1〜50を並べたアニメーション付きGLB
    bpy.ops.export_scene.gltf(filepath=HERE+'/katana_50.glb', export_format='GLB', export_morph_normal=False, export_animation_mode='SCENE', export_optimize_animation_size=True, export_cameras=False, export_lights=False)

# ── 閲覧ページ用データ ──
buf = bytearray(); toc = {}
def put(n, fmt, arr):
    while len(buf) % 4: buf.append(0)
    toc[n] = [len(buf), len(arr)]; buf.extend(struct.pack(f'<{len(arr)}{fmt}', *arr))
Q16, QP = 1500, 9000                   # 丸めの細かさ（刃は縞が出ないよう細かく）
def tri(faces, order=None): return [i for f in faces for t in range(1, len(f)-1) for i in (f[0], f[t], f[t+1])]
def groups(me):
    idx, gr = [], []
    for mi in range(len(MN)):
        a = tri([list(p.vertices) for p in me.polygons if p.material_index == mi])
        if a: gr.append([len(idx), len(a), mi]); idx += a
    return idx, gr
meta = dict(q=Q16, qp=QP, np=NP, mats=[[*MATS[m]['pbr']] for m in MN], forms=[], rigid=[[n, g] for n, g, _ in RIGID], geo={})
i_, g_ = groups(PL[0].data); put('pi', 'H', i_); meta['pg'] = g_
i_, g_ = groups(WO.data); put('wi', 'H', i_); meta['wg'] = g_
put('pv', 'h', [round(c*QP) for f in FORMS for M, V in f.plates for v in V for c in v]); put('wv', 'h', [round(c*Q16) for W_ in WIRES for v in W_ for c in v])
tr = []
for k in range(50):
    for o, M in mats(k): l, q, s = M.decompose(); tr += [*l, q.x, q.y, q.z, q.w, *s]
    P = bbox(k); lo = [min(p[i] for p in P) for i in range(3)]; hi = [max(p[i] for p in P) for i in range(3)]; f = FORMS[k]
    meta['forms'].append([f.name, f.yomi, f.fam, f.note, [round(x, 2) for x in lo+hi]])
put('tr', 'f', tr); meta['fams'] = FAMS
for g, me in G.items():                  # 面取り済みの法線ごと書き出す
    me.calc_loop_triangles(); vd, idx, by = {}, [], {}
    pos, nor = [], []; cn = me.corner_normals
    for t in me.loop_triangles:
        for li in t.loops:
            v = me.vertices[me.loops[li].vertex_index].co; n = cn[li].vector
            key = (*[round(c*Q16) for c in v], *[round(c*120) for c in n])
            if key not in vd: vd[key] = len(vd); pos += key[:3]; nor += [max(-127, min(127, c)) for c in key[3:]]
            by.setdefault(t.material_index, []).append(vd[key])
    gr = []
    for mi in sorted(by): gr.append([len(idx), len(by[mi]), mi]); idx += by[mi]
    put(g+'p', 'h', pos); put(g+'n', 'b', nor); put(g+'i', 'I', idx); meta['geo'][g] = gr; print(g, len(vd), len(idx)//3)
meta['toc'] = toc
open(HERE+'/data.js', 'w').write('window.KATANA='+json.dumps(meta, ensure_ascii=False, separators=(',', ':'))+';\nwindow.KATANA.bin="'+base64.b64encode(bytes(buf)).decode()+'";\n')
print('bin', len(buf))
