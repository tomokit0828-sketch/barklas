"""SOTAGI portable CD player - procedural Blender model.
  pip install bpy ; python build_cdplayer.py [preview|final|export]
Organic shells are signed-distance fields meshed to quads; everything else is native mesh/curve.
Front face = +Z, disc radius = 10 units."""
import bpy, bmesh, numpy as np, math, sys, os, random
from mathutils import Vector, Matrix
MODE = sys.argv[1] if len(sys.argv) > 1 else 'preview'
OUT = os.path.dirname(os.path.abspath(__file__))
Q = 1.0 if MODE != 'preview' else 1.5          # mesh cell multiplier
FONT = '/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'
random.seed(4); rng = np.random.default_rng(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------ collections
cols = {}
def coll(n):
    if n not in cols:
        cols[n] = bpy.data.collections.new(n); scene.collection.children.link(cols[n])
    return cols[n]
def add(name, data, c, mat=None, smooth=False):
    o = bpy.data.objects.new(name, data); coll(c).objects.link(o)
    if mat: data.materials.append(mat)
    if smooth and hasattr(data, 'polygons'):
        data.polygons.foreach_set('use_smooth', [True]*len(data.polygons))
    return o

# ------------------------------------------------------------ materials
def mat(name, col, rough=.4, metal=0, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    m.diffuse_color = (*col, 1)
    return m
M = dict(
 white=mat('Plastic_White', (.60,.67,.77), .27, Coat_Weight=.5, Coat_Roughness=.08),
 vinyl=mat('Vinyl_Cushion', (.56,.65,.71), .36, Sheen_Weight=.15),
 orange=mat('Plastic_Orange', (.90,.32,.052), .40, Coat_Weight=.15, Coat_Roughness=.25),
 cable=mat('Rubber_Orange', (.90,.32,.06), .38),
 ink=mat('Ink_Dark', (.02,.022,.035), .5),
 inko=mat('Ink_Orange_Shade', (.42,.11,.015), .5),
 black=mat('Rubber_Black', (.012,.012,.014), .45),
 dark=mat('Display_Interior', (.09,.09,.14), .4),
 cd=mat('CD_Smoked', (.20,.20,.30), .55, 1.0),
 glass=mat('Glass_Display', (.80,.80,.90), .02, Transmission_Weight=1.0, IOR=1.45),
 amber=mat('Glass_Amber', (1.0,.50,.14), .03, Transmission_Weight=1.0, IOR=1.25),
 lcd=mat('LCD_Green', (.02,.5,.2), .5, Emission_Color=(.03,.80,.27,1), Emission_Strength=.75),
 lcdw=mat('LCD_White', (.6,.6,.7), .5, Emission_Color=(.7,.7,.85,1), Emission_Strength=.45),
 led=mat('LED_Green', (.02,.6,.15), .2, Emission_Color=(.01,.8,.16,1), Emission_Strength=.35),
 ledoff=mat('LED_Off', (.004,.03,.012), .15),
 mesh=mat('Grille_Silver', (.55,.60,.70), .3, .4),
 meshbg=mat('Grille_Shadow', (.10,.11,.15), .6),
 copper=mat('Grille_Copper', (.80,.30,.10), .35, .35),
 copbg=mat('Grille_Backing', (.60,.42,.36), .5),
 pcb=mat('PCB', (.05,.10,.03), .4), gold=mat('PCB_Gold', (.85,.55,.18), .3, .8),
 chip=mat('PCB_Chip', (.02,.02,.02), .4), comp=mat('PCB_Component', (.75,.30,.12), .4),
 wred=mat('Wire_Red', (.85,.04,.02), .35), wgrn=mat('Wire_Green', (.25,.65,.05), .35),
 logor=mat('Logo_Red', (.55,.07,.03), .5), logog=mat('Logo_Green', (.03,.45,.10), .5))

# ------------------------------------------------------------ SDF kit
hyp = np.hypot
def smin(a, b, k): h = np.clip(k-np.abs(a-b), 0, None)/k; return np.minimum(a, b)-h*h*k*.25
def smax(a, b, k): return -smin(-a, -b, k)
def rmax(r, *ds):   # intersection with round edge
    m = ds[0]; s = 0
    for d in ds: m = np.maximum(m, d); s = s+np.clip(d+r, 0, None)**2
    return np.minimum(m+r, 0)+np.sqrt(s)-r
def ext(d, z, z0, z1, r): return rmax(r, d, np.abs(z-(z0+z1)/2)-(z1-z0)/2)
def sph(x, y, z, c, r): return np.sqrt((x-c[0])**2+(y-c[1])**2+(z-c[2])**2)-r
def seg(x, y, a, b, r):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = np.clip(((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy), 0, 1)
    return hyp(x-a[0]-t*dx, y-a[1]-t*dy)-r
def grad(f, p, e=.004):
    g = np.stack([f(*(p+d).T)-f(*(p-d).T) for d in np.eye(3)*e], 1)
    return g/(2*e)
def sdfmesh(name, f, lo, hi, h, c, m, mw=None):
    """surface nets -> quads, snapped on the field, exact normals"""
    h *= Q; ax = [np.arange(a, b+h, h) for a, b in zip(lo, hi)]
    F = np.empty([len(a) for a in ax], np.float32)
    for i in range(0, len(ax[0]), 24):
        X, Y, Z = np.meshgrid(ax[0][i:i+24], ax[1], ax[2], indexing='ij'); F[i:i+24] = f(X, Y, Z)
    S = F < 0; n = np.array(S.shape)-1
    cnt = sum(S[i:n[0]+i, j:n[1]+j, k:n[2]+k].astype(np.int8) for i in (0,1) for j in (0,1) for k in (0,1))
    act = (cnt > 0) & (cnt < 8); idx = np.full(act.shape, -1, np.int64); cells = np.argwhere(act)
    idx[act] = np.arange(len(cells))
    P = np.zeros((len(cells), 3)); W = np.zeros(len(cells)); I, J, K = cells.T
    for a in range(3):
        for u in (0,1):
            for v in (0,1):
                o = [u, v]; o.insert(a, 0); q = list(o); q[a] = 1
                f0 = F[I+o[0], J+o[1], K+o[2]]; f1 = F[I+q[0], J+q[1], K+q[2]]; x = (f0 < 0) != (f1 < 0)
                t = np.where(x, f0/np.where(x, f0-f1, 1), 0)
                p = np.tile(np.array(o, float), (len(cells), 1)); p[:, a] = t; P += p*x[:, None]; W += x
    P = np.array(lo)+(cells+P/W[:, None])*h; P0 = P.copy()
    for _ in range(4):
        d = f(*P.T); g = grad(f, P); P -= np.clip(d/np.maximum((g*g).sum(1), .2), -h*.5, h*.5)[:, None]*g
        P = P0+np.clip(P-P0, -h*.6, h*.6)
    quads = []
    for a in range(3):
        b, c2 = (a+1) % 3, (a+2) % 3
        sl = [slice(1, -1)]*3; sl[a] = slice(0, -1); s2 = list(sl); s2[a] = slice(1, None)
        A, B = S[tuple(sl)], S[tuple(s2)]
        for flip in (0, 1):
            e = np.argwhere((A & ~B) if not flip else (~A & B)); e[:, b] += 1; e[:, c2] += 1
            ub = np.eye(3, dtype=int)[b]; uc = np.eye(3, dtype=int)[c2]
            r = [idx[tuple(v.T)] for v in (e-ub-uc, e-uc, e, e-ub)]
            quads.append(np.stack(r if not flip else r[::-1], 1))
    quads = np.concatenate(quads); me = bpy.data.meshes.new(name)
    me.from_pydata(P, [], quads.tolist()); 
    N = grad(f, P); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); me.update()
    me.normals_split_custom_set_from_vertices(N.tolist())
    o = add(name, me, c, m)
    if mw: o.matrix_world = mw
    print(name, len(P), flush=True); return o

# ------------------------------------------------------------ 2D layout
DC = (-2.03, .48); DA = math.radians(28)
def ell(x, y, a=4.9, b=3.4):
    c, s = math.cos(DA), math.sin(DA); u, v = x-DC[0], y-DC[1]; u, v = u*c+v*s, -u*s+v*c
    k0 = hyp(u/a, v/b); k1 = hyp(u/a**2, v/b**2)
    return k0*(k0-1)/np.maximum(k1, 1e-6)
BC = (-2., -.5)
def cush2(x, y):
    a = 8.3-hyp(x-BC[0], y-BC[1])
    return rmax(.7, a, (x+1)*-.923+(y-7.8)*.385, (x-3.7)*-.447+(y+8.1)*-.894)
def win2(x, y): return hyp(x+4.9, y+9.6)-4.75
def grip2(x, y):
    r = hyp(x, y); th = np.degrees(np.arctan2(y, x)) % 360
    return rmax(.3, 8.55-r, (np.abs(th-184.6)-25.2)*math.pi/180*9)
def btn2(x, y):
    d = seg(x, y, (-1.6,-4.2), (-.65,-4.42), .72)
    d = smin(d, hyp(x-.8, y+4.95)-.78, .75)
    d = smin(d, seg(x, y, (.9,-4.7), (1.9,-3.3), .42), .6)
    return smin(d, seg(x, y, (2.15,-2.75), (2.75,-1.95), .78), .6)
KN = [(-5.7,-3.95,.42), (-4.34,-4.2,.42), (3.78,.04,.28)]
LED = [(-3.13,5.44), (-4.1,5.05), (-5.07,4.54), (-5.94,3.93), (-6.7,3.2), (-7.4,2.4)]
BULB = np.array((-6.5, 6.0, 1.55)); BN = Vector((-.42,-.12,.9)).normalized()

# ------------------------------------------------------------ shells
def disc(x, y, z): r = hyp(x, y); return ext(r-9.8, z+.008*r*r, -1.8, 2.1, 1.3)
def base(x, y, z):
    d = disc(x, y, z); c = cush2(x, y)
    rd = rmax(1.0, c-2.2, hyp(x, y)-9.75, np.abs(z-.75)-2.35)
    rd = smin(rd, sph(x, y, z, (-1.75,7.75,.95), 2.05), .8)
    rd = smin(rd, sph(x, y, z, (3.0,-8.35,.6), 1.85), .8)
    return smin(d, rd, .9)
def shell(x, y, z):
    d = base(x, y, z)
    d = smin(d, sph(x, y, z, BULB, 1.78), .7)
    e = ell(x, y); d = d-.13*np.exp(-((e-.42)/.2)**2)*(z > 0)       # raised bezel
    d = smax(d, -ext(e-.02, z, .3, 9, .1), .16)
    d = smax(d, -ext(win2(x, y), z, -1.15, 9, .1), .14)
    d = smax(d, -np.maximum(grip2(x, y)-.03, -z-1.35), .12)
    d = smax(d, -sph(x, y, z/1.3, (-8.35,-.95,1.75), 1.25), .3)     # finger scoop
    d = smax(d, -ext(btn2(x, y)-.11, z, 1.25, 9, .05), .14)
    for a, b, r in KN: d = smax(d, -ext(hyp(x-a, y-b)-r-.07, z, 1.2, 9, .05), .1)
    for a, b in LED: d = smax(d, -sph(x, y, z, (a, b, 1.95), .24), .06)
    # parting line round the side
    d = smax(d, -np.maximum(np.abs(z+.75)-.035, 9.7-hyp(x, y)), .04)
    return d
band = lambda x, y, z: rmax(.13, base(x, y, z)-.15, cush2(x, y)-1.38, -cush2(x, y)-.25, -z-1.45, -base(x,y,z)-.7)

pl = []; a = math.radians(84)
while a > math.radians(-54):
    pl.append((a, rng.uniform(.012,.030), rng.uniform(.05,.135), rng.uniform(0,1), rng.uniform(-.05,.05)))
    a -= math.radians(rng.uniform(2.6, 7.5))
SEAM = [math.radians(v) for v in (40, 13, -4, -27)]
def cushion(x, y, z):
    r = hyp(x-BC[0], y-BC[1]); th = np.arctan2(y-BC[1], x-BC[0]); q = np.clip((r-8.3)/3.4, 0, 1)
    th = th+.010*np.sin(r*3.1+th*9)+.006*np.sin(r*6.3-th*17)
    w = 0.
    for a0, wd, am, bias, sl in pl:
        prof = (1.2-bias)*np.exp(-(q/.38)**2)+.6*bias*np.exp(-((1-q)/.40)**2)+.10
        t = (th-a0-sl*q)/(wd*(1+1.2*q)); w = w-am*prof*np.exp(-t*t)+am*.45*prof*np.exp(-((np.abs(t)-1.9)/1.1)**2)
    for s in SEAM: w = w-.17*(.15+.85*q)*np.exp(-np.abs(th-s-.02*q)/.030)
    w = w+.03*np.sin(th*11+r*1.3)*np.sin(r*2.1-th*5)
    w = w*np.clip((z+1.2)/1.5, 0, 1)
    return rmax(1.35, cush2(x, y)+.03, hyp(x, y)+.13*(z-.9)**2-10.7, np.abs(z-1.25)-2.75-.35*np.sin(np.pi*q))-w

def buttons(x, y, z):
    d2 = btn2(x, y); d = ext(d2, z-.32*np.clip(-d2/.8, 0, 1)**.6, .9, 2.12, .22)
    return d*.7
def grip(x, y, z):
    r = hyp(x, y); return rmax(.32, grip2(x, y), r-10.12, np.abs(z-.3)-1.62-.0*r, disc(x, y, z)-.22)
def amber(x, y, z):
    o = disc(x, y, z)-.05; d = rmax(.12, o, win2(x, y)+.06, -z-1.1)
    return np.maximum(d, -np.maximum(o+.2, win2(x, y)+.0))
def dome(x, y, z):
    e = ell(x, y); c, s = math.cos(DA), math.sin(DA); u, v = x-DC[0], y-DC[1]; u, v = u*c+v*s, -u*s+v*c
    k = np.sqrt((u/4.93)**2+(v/3.43)**2+((z-1.35)/1.45)**2); o = (k-1)*1.4
    return np.maximum(np.maximum(o, -(o+.10)), 1.4-z)

B = 10.6
sdfmesh('Body_Shell', shell, (-B,-B,-2.3), (B,B,3.9), .075, 'Body', M['white'])
sdfmesh('Band_Orange', band, (-3.6,-B,-1.8), (B,B,3.6), .075, 'Body', M['orange'])
sdfmesh('Cushion', cushion, (-2.2,-B,-1.8), (11.2,11.2,5.2), .06, 'Body', M['vinyl'])
sdfmesh('Grip_Orange', grip, (-10.6,-6,-1.7), (-6.5,4,2.6), .06, 'Body', M['orange'])
sdfmesh('Button_Transport', buttons, (-2.7,-6.1,.7), (4,-.8,2.9), .045, 'Controls', M['orange'])
sdfmesh('Window_Amber', amber, (-9.8,-10.3,-1.4), (.4,-4.6,2.4), .06, 'Circuit', M['amber'])
sdfmesh('Display_Glass', dome, (-7.2,-3.6,1.2), (3.1,4.6,3.0), .06, 'Display', M['glass'])

# ------------------------------------------------------------ helpers on surface
def allsurf(x, y, z): return np.minimum(np.minimum(shell(x, y, z), band(x, y, z)), np.minimum(buttons(x, y, z), grip(x, y, z)))
def H(x, y, f=allsurf):
    x = np.asarray(x, float); y = np.asarray(y, float); z = np.full(x.shape, 5.)
    for _ in range(90): z = z-np.clip(f(x, y, z), -.2, .4)*.7
    return z
def tube(name, pts, r, c, m, cyclic=False, kind='POLY', res=4):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True
    lst = pts if isinstance(pts[0][0], (list, tuple, np.ndarray, Vector)) else [pts]
    for ps in lst:
        s = cu.splines.new('POLY' if kind == 'POLY' else 'NURBS'); s.points.add(len(ps)-1)
        for q, p in zip(s.points, ps): q.co = (*p, 1)
        s.use_cyclic_u = cyclic
        if kind != 'POLY': s.order_u = 4; s.use_endpoint_u = True; s.resolution_u = 10
    return add(name, cu, c, m)
def textmesh(s, size, wide=1.2, maxe=.12, align='CENTER'):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'
    cu.resolution_u = 5
    if os.path.exists(FONT): cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new('t', cu); scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o); bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    bmesh.ops.scale(bm, vec=(wide, 1, 1), verts=bm.verts); bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(6):
        e = [e for e in bm.edges if e.calc_length() > maxe]
        if not e: break
        bmesh.ops.subdivide_edges(bm, edges=e, cuts=1); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    return bm
def bmobj(name, bm, fn, c, m):
    P = np.array([v.co for v in bm.verts]); P = fn(P)
    for v, p in zip(bm.verts, P): v.co = p
    bm.normal_update()
    if sum(f.normal.z*f.calc_area() for f in bm.faces) < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return add(name, me, c, m)
def label(name, s, at, size, rot=0, m='ink', f=allsurf, wide=1.25):
    c, sn = math.cos(rot), math.sin(rot)
    def fn(P):
        x = at[0]+P[:,0]*c-P[:,1]*sn; y = at[1]+P[:,0]*sn+P[:,1]*c
        return np.stack([x, y, H(x, y, f)+.012], 1)
    return bmobj(name, textmesh(s, size, wide), fn, 'Labels', M[m])
def arctext(name, s, cen, R, a0, a1, size, m='ink', wide=1.3):
    bm = textmesh(s, size, wide); xs = [v.co.x for v in bm.verts]; w = max(xs)-min(xs); x0 = min(xs)
    def fn(P):
        a = a0+(P[:,0]-x0)/w*(a1-a0)
        if callable(R): x, y = R(a, P[:,1])
        else: x = cen[0]+(R+P[:,1])*np.cos(a); y = cen[1]+(R+P[:,1])*np.sin(a)
        return np.stack([x, y, H(x, y)+.012], 1)
    return bmobj(name, bm, fn, 'Labels', M[m])
rad = math.radians
arctext('Text_Band', '• SOTAGI PORTABLE CD PLAYER •', BC, 7.62, rad(80), rad(-8), .74, wide=1.25)
def ellarc(a, h):    # offset path outside display bezel, a = ellipse parameter
    k = .98; ca, sa = np.cos(a), np.sin(a); nx, ny = ca/4.9, sa/3.4; n = hyp(nx, ny)
    u = 4.9*ca+(k+h)*nx/n; v = 3.4*sa+(k+h)*ny/n; c, s = math.cos(DA), math.sin(DA)
    return DC[0]+u*c-v*s, DC[1]+u*s+v*c
arctext('Text_Model', '• SPORT G SERIES MODEL EE-2 FM-AM •', None, ellarc, rad(150), rad(64), .40, wide=1.2)
label('Text_Play', 'PLAY\nMODE', (-6.72,-4.45), .25); label('Text_Repeat', 'REPEAT', (-3.35,-4.72), .25)
label('Text_Select', 'SELECT', (3.72,-.55), .25)

# transport glyphs
def poly(name, polys, c, m, f=allsurf, off=.012):
    bm = bmesh.new()
    for p in polys: bm.faces.new([bm.verts.new((*q, 0)) for q in p])
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(3): bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=1, use_grid_fill=True)
    return bmobj(name, bm, lambda P: np.stack([P[:,0], P[:,1], H(P[:,0], P[:,1], f)+off], 1), c, M[m])
def tri(c, a, s): return [(c[0]+s*math.cos(a+k), c[1]+s*math.sin(a+k)) for k in (0, 2.25, -2.25)]
def sk(c, a): d = (math.cos(a), math.sin(a)); return [tri((c[0]+d[0]*t, c[1]+d[1]*t), a, .24) for t in (-.17, .2)]
poly('Glyph_Prev', sk((-1.2,-4.3), math.pi), 'Controls', 'inko')
poly('Glyph_Next', sk((2.5,-2.3), rad(52)), 'Controls', 'inko')
poly('Glyph_Play', [tri((.8,-5.0), 0, .27)], 'Controls', 'inko')

def lathe(name, prof, c, m, mw=Matrix(), n=64):
    v = [(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n), z) for r, z in prof for i in range(n)]
    f = [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(len(prof)-1) for i in range(n)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = add(name, me, c, m, True); o.matrix_world = mw; return o
def capprof(r, z0, z1, dome): return [(r, z0), (r, z1)]+[(r*math.cos(t), z1+dome*math.sin(t)) for t in np.linspace(0, math.pi/2, 10)[1:]]
for i, (x, y, r) in enumerate(KN):
    lathe('Knob_'+('PlayMode','Repeat','Select')[i], capprof(r, 0, .18, r*.72), 'Controls', M['orange'], Matrix.Translation((x, y, 1.8)))
for i, (x, y) in enumerate(LED):
    z = float(H([x], [y], base)[0]); lathe(f'LED_{i+1}', capprof(.17, -.25, -.06, .13), 'Controls', M['ledoff' if i == 3 else 'led'], Matrix.Translation((x, y, z)), 24)
# grip studs
v = []; 
for i, t in enumerate(np.arange(163, 208, 2.35)):
    for r in ((9.0, 9.6) if i % 2 else (8.78, 9.3, 9.83)): v.append((r*math.cos(rad(t)), r*math.sin(rad(t))))
v = np.array(v); vz = H(v[:,0], v[:,1], grip); gn = grad(grip, np.c_[v, vz]); studs = bmesh.new()
for p, z, n in zip(v, vz, gn):
    n = Vector(n).normalized()
    if n.z < .15: continue
    bmesh.ops.create_cone(studs, segments=10, radius1=.085, radius2=.02, depth=.13, cap_ends=True,
        matrix=Matrix.Translation(Vector((*p, z))+n*.04) @ n.to_track_quat('Z','Y').to_matrix().to_4x4())
me = bpy.data.meshes.new('Grip_Studs'); studs.to_mesh(me); studs.free(); add('Grip_Studs', me, 'Body', M['orange'])

# ------------------------------------------------------------ grilles
def grille(name, R, zf, rings, spokes, wire, c, m, mw, swirl=0, rmin=.1):
    ls = [[(r*math.cos(t), r*math.sin(t), zf(r)) for t in np.linspace(0, 2*math.pi, 73)] for r in np.linspace(rmin, R, rings)]
    ls += [[(r*math.cos(a+swirl*r/R), r*math.sin(a+swirl*r/R), zf(r)) for r in np.linspace(rmin if i % 2 == 0 else R*.35, R, 9)]
           for i, a in enumerate(np.linspace(0, 2*math.pi, spokes, endpoint=False))]
    o = tube(name, ls, wire, c, m, res=1); o.matrix_world = mw; return o
mb = Matrix.Translation(BULB) @ BN.to_track_quat('Z','Y').to_matrix().to_4x4()
zf = lambda r: math.sqrt(max(1.86**2-r*r, 0))-.02
lathe('Speaker_Backing', [(r, zf(r)-.045) for r in np.linspace(.98, 0, 14)], 'Speaker', M['meshbg'], mb)
grille('Speaker_Grille', .96, zf, 9, 40, .017, 'Speaker', M['mesh'], mb)
tube('Speaker_Rim', [(1.02*math.cos(t), 1.02*math.sin(t), zf(1.02)-.03) for t in np.linspace(0, 2*math.pi, 64, endpoint=False)], .055, 'Speaker', M['white'], True).matrix_world = mb

# ------------------------------------------------------------ display
def rot(u, v): c, s = math.cos(LA), math.sin(LA); return LC[0]+u*c-v*s, LC[1]+u*s+v*c
LA = rad(25); LC = (-1.95, .46); LZ = 1.72
me = lathe('Display_Tray', [(1.0, 1.05), (.98,.55), (0,.55)], 'Display', M['dark']); 
me.matrix_world = Matrix.Translation((*DC, 0)) @ Matrix.Rotation(DA, 4, 'Z') @ Matrix.Diagonal((4.95, 3.45, 1, 1))
cd = [(.75,.8), (.75,.86), (3.25,.86), (3.3,.83), (3.25,.8), (.75,.8)]
lathe('CD_Disc', cd, 'Display', M['cd'], Matrix.Translation((*DC, .1)), 128)
lathe('CD_Hub', capprof(.55, .5, .95, .12), 'Display', M['dark'], Matrix.Translation((*DC, 0)))
for r in (1.15, 1.9, 2.6): tube(f'CD_Ring_{r}', [(DC[0]+r*math.cos(t), DC[1]+r*math.sin(t), .965) for t in np.linspace(0, 2*math.pi, 96, endpoint=False)], .012, 'Display', M['meshbg'], True)
def lt(s, u, v, size, m='lcd', wide=1.1, al='LEFT'):
    def fn(P): x, y = rot(u+P[:,0], v+P[:,1]); return np.stack([x, y, np.full(len(x), LZ)], 1)
    bmobj('LCD_'+s[:10], textmesh(s, size, wide, 9, al), fn, 'Display', M[m])
def lr(name, rects, m='lcd'):
    bm = bmesh.new()
    for a, b, c, d in rects: bm.faces.new([bm.verts.new((*q, 0)) for q in ((a,b),(c,b),(c,d),(a,d))])
    bmobj(name, bm, lambda P: np.stack([*rot(P[:,0], P[:,1]), np.full(len(P), LZ)], 1), 'Display', M[m])
W, HH, RR = 4.1, 1.24, 1.0
def pill(w, h, r): return [(sx*(w-r)+r*math.cos(t), sy*(h-r)+r*math.sin(t)) for sx, sy, q in ((1,1,0),(-1,1,1),(-1,-1,2),(1,-1,3)) for t in np.linspace(q*math.pi/2, (q+1)*math.pi/2, 14)]
tube('LCD_Frame', [(*rot(*p), LZ) for p in pill(W, HH, RR)], .035, 'Display', M['lcd'], True)
lr('LCD_Lines', [(.12,-1.22,.18,1.22), (.18,.62,3.9,.65), (-3.95,.55,.12,.575)])
lr('LCD_Bars', [(-3.0+i*.165,-1.02,-2.92+i*.165,-.66) for i in range(19)])
wave = [.03+.20*math.exp(-((i-30)/7)**2)*abs(math.sin(i*1.3)+.5)+.025*abs(math.sin(i*2.1)) for i in range(46)]
lr('LCD_Wave', [(.32+i*.078,.18-w,.37+i*.078,.18+w) for i, w in enumerate(wave)])
lt('CURRENT TRACK', -1.75, .82, .20); lt('TRAVIS SCOTT - LOST FO', -3.93, -.07, .40, wide=.86)
lt('EE-2 FM-AM', .32, .9, .24); lt('▪▪▪▪', 2.0, .9, .2); lt('▪▪▪▪', 2.7, .9, .2)
for i, s in enumerate(('FRT', 'FGH', 'YUU')):
    lt(s, .55+i*1.12, -.55, .42, wide=1.0); lr('LCD_ul', [(.55+i*1.12,-.27,1.4+i*1.12,-.25), (.68+i*1.12,-.95,.95+i*1.12,-.84)])
lt('/'*46, -.6, 1.42, .16, 'lcdw'); lt('ALPHA BETA GP', 1.0, -1.42, .19, 'lcdw')
lt('AUTO REVERSE', -2.4, -1.42, .16, 'lcdw'); lt('NO. 502 / 21 / 07', -.75, -1.42, .13, 'lcdw')

# ------------------------------------------------------------ circuit
def boxes(name, L, m):
    bm = bmesh.new()
    for x, y, z, sx, sy, sz in L: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((x, y, z+sz/2)) @ Matrix.Diagonal((sx, sy, sz, 1)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return add(name, me, 'Circuit', M[m])
BZ = -.25
inside = lambda x, y, m=.35: hyp(x, y) < 9.45-m and win2(x, y) < -m
bm = bmesh.new(); bv = []
for t in np.linspace(0, 2*math.pi, 160, endpoint=False):
    r = 4.68; d = (math.cos(t), math.sin(t))
    while r > 0 and hyp(-4.9+r*d[0], -9.6+r*d[1]) > 9.4: r -= .02
    bv.append((-4.9+max(r,0)*d[0], -9.6+max(r,0)*d[1]))
bv = [p for i, p in enumerate(bv) if hyp(p[0]+4.9, p[1]+9.6) > .05]
bm.faces.new([bm.verts.new((*p, BZ)) for p in bv]); me = bpy.data.meshes.new('PCB'); bm.to_mesh(me); bm.free()
bo = add('PCB_Board', me, 'Circuit', M['pcb']); s = bo.modifiers.new('Solidify', 'SOLIDIFY'); s.thickness = .12; s.offset = 0
Z = BZ+.06; chips = []; pins = []; comps = []; tr = []
for x, y, w, h, n in ((-5.0,-6.3,.8,.9,8), (-3.4,-6.4,1.4,.75,11), (-2.6,-8.0,1.5,.9,9), (-5.9,-7.3,.55,.5,5), (-4.4,-7.6,.6,.6,6)):
    chips.append((x, y, Z, w, h, .28))
    for i in range(n):
        for sg in (1, -1): pins.append((x-w/2+(i+.5)*w/n, y+sg*(h/2+.09), Z, .045, .2, .1))
for _ in range(900):
    x, y = rng.uniform(-8.5, -.3), rng.uniform(-9.4, -5)
    if not inside(x, y, .3): continue
    if any(abs(x-c[0]) < c[3]/2+.25 and abs(y-c[1]) < c[4]/2+.32 for c in chips): continue
    if any(hyp(x-c[0], y-c[1]) < .3 for c in comps): continue
    comps.append((x, y, Z, *((.24,.11) if rng.random() < .5 else (.11,.24)), .1))
for _ in range(130):
    x, y = rng.uniform(-8.6, -.2), rng.uniform(-9.4, -5); L = rng.uniform(.4, 1.7)
    if rng.random() < .5:
        if inside(x, y) and inside(x+L, y): tr.append((x+L/2, y, Z-.005, L, .035, .015))
    elif inside(x, y) and inside(x, y-L): tr.append((x, y-L/2, Z-.005, .035, L, .015))
boxes('PCB_Chips', chips, 'chip'); boxes('PCB_Pins', pins, 'gold'); boxes('PCB_Traces', tr, 'gold'); boxes('PCB_SMD', comps[::2], 'comp'); boxes('PCB_SMD_Gold', comps[1::2], 'gold')
for i in range(3): lathe(f'PCB_Cap_{i}', capprof(.17, 0, .4, .03), 'Circuit', M['gold'], Matrix.Translation((-4.35+i*.4,-5.42,Z)), 24)
WR = [[(-2.9,-5.5,.2), (-2.6,-6.3,.7), (-1.6,-6.9,.8), (-1.2,-7.8,.6), (-1.9,-8.3,.7), (-2.6,-7.4,.8), (-2.1,-6.9,.9), (-1.0,-8.2,.6), (-.9,-8.9,.2)],
      [(-3.1,-5.4,.2), (-2.9,-6.6,.8), (-2.1,-7.9,.8), (-1.3,-8.3,.7), (-1.5,-7.2,.7), (-2.3,-7.2,.7), (-2.2,-8.5,.3)]]
tube('Wires_Red', WR, .04, 'Circuit', M['wred'], kind='N')
tube('Wires_Green', [[(-6.9,-6.0,.0), (-6.5,-6.3,.5), (-5.9,-6.2,.7), (-5.0,-5.5,.6), (-4.6,-5.3,.1)], [(-6.6,-6.5,-.1), (-5.9,-7.2,.3), (-4.9,-8.0,.3), (-3.6,-8.6,-.1)]], .04, 'Circuit', M['wgrn'], kind='N')

# logo
def sline(ps, off=.012):
    p = np.array(ps, float); q = np.concatenate([np.linspace(a, b, 8) for a, b in zip(p[:-1], p[1:])]); return [(*a, z+off) for a, z in zip(q, H(q[:,0], q[:,1]))]
hx = [(-.8+.55*math.cos(rad(30+60*i)), -5.95+.55*math.sin(rad(30+60*i))) for i in range(7)]
tube('Logo_Hex', [sline(hx)]+[sline([(-.8,-5.95), h]) for h in hx[:6]], .014, 'Labels', M['logor'], res=1)
poly('Logo_Dot', [[(-.66+.12*math.cos(t), -6.2+.15*math.sin(t)) for t in np.linspace(0, 6.283, 16, endpoint=False)], [(-.8+.05*math.cos(t), -5.75+.07*math.sin(t)) for t in np.linspace(0, 6.283, 12, endpoint=False)]], 'Labels', 'logog')

# ------------------------------------------------------------ earbuds (local: face +Z, stem -Y)
def bud(x, y, z):
    r = hyp(x, y); bowl = (np.sqrt((r/1.68)**2+(np.minimum(z, 0)/1.75)**2)-1)*1.55
    d = rmax(.16, bowl, z-.12)
    d = smax(d, -ext(r-1.46, z, .04, 1, .02), .05)
    n = sph(x, y, z, (0,-1.45,-1.0), .62)
    n = smin(n, sph(x, y, z, (0,-2.25,-1.0), .74), .35); n = smin(n, sph(x, y, z, (0,-3.05,-1.0), .56), .16)
    n = smin(n, sph(x, y, z, (0,-3.6,-1.0), .45), .12); n = smin(n, sph(x, y, z, (0,-4.05,-1.0), .34), .1)
    return smin(d, n, .4)
def frame(o, n, stem):
    n = Vector(n).normalized(); yv = -Vector(stem); yv = (yv-n*yv.dot(n)).normalized(); xv = yv.cross(n)
    return Matrix.Translation(o) @ Matrix((xv, yv, n)).transposed().to_4x4()
F1 = frame((3.0,-4.15,5.0), (-.60,.42,.68), (-.66,-.70,-.22)); F2 = frame((6.75,-5.35,5.35), (-.12,.02,.99), (-.76,-.64,-.1))
def on(ps, f): p = np.array(ps); z = H(p[:,0], p[:,1], f); return [(*a, b+.01) for a, b in zip(p, z)]
ends = []
for i, F in enumerate((F1, F2), 1):
    c = f'Earbud_{i}'
    if i == 1: b1 = sdfmesh('Earbud_1_Body', bud, (-1.9,-4.6,-2), (1.9,1.9,.4), .045, c, M['white'], F)
    else: o = bpy.data.objects.new('Earbud_2_Body', b1.data); coll(c).objects.link(o); o.matrix_world = F
    dz = lambda r: .09+.13*(1-(r/1.46)**2)
    lathe(f'{c}_Backing', [(r, dz(r)-.03) for r in np.linspace(1.46, 0, 16)], c, M['copbg'], F)
    grille(f'{c}_Grille', 1.42, dz, 15, 88, .0105, c, M['copper'], F, swirl=.35, rmin=.12)
    lathe(f'{c}_Center', [(r, dz(r)+.012) for r in np.linspace(.24, 0, 5)], c, M['copper'], F, 24)
    if i == 2:
        for k in range(4):
            a = np.linspace(k*math.pi/2+.35, k*math.pi/2+1.1, 14); tube(f'{c}_Slot_{k}', [(1.08*math.cos(t), 1.08*math.sin(t), dz(1.08)-.005) for t in a], .06, c, M['inko']).matrix_world = F
    at = [on([(.44*math.cos(t)*math.cos(q)-.17*math.sin(t)*math.sin(q), -2.25+.44*math.cos(t)*math.sin(q)+.17*math.sin(t)*math.cos(q)) for t in np.linspace(0, 6.283, 40)], bud) for q in (rad(90), rad(30), rad(-30))]
    at.append(on([(.09*math.cos(t), -2.25+.09*math.sin(t)) for t in np.linspace(0, 6.283, 20)], bud)); at.append(on([(.04*math.cos(t), -2.25+.04*math.sin(t)) for t in np.linspace(0, 6.283, 12)], bud))
    tube(f'{c}_Atom', at, .02, c, M['ink'], res=1).matrix_world = F
    lathe(f'{c}_Collar', [(0,0), (.25,0), (.27,.04), (.27,.34), (.25,.38), (0,.38)], c, M['black'], F @ Matrix.Translation((0,-4.3,-1)) @ Matrix.Rotation(math.pi/2, 4, 'X'), 32)
    ends.append((F @ Vector((0,-4.5,-1)), F @ Vector((0,-6.0,-1))))
tube('Cable_1', [ends[0][0], ends[0][1], (-2.6,-10.6,2.6), (-6.2,-11.6,1.2), (-9.6,-10.4,.2), (-10.3,-7.2,-.9), (-9.6,-5.0,-2.2), (-8,-2,-2.6), (-7.6,3,-2.6), (-8.2,6.6,-1.8), (-6.6,9.6,-.2), (-4.2,10.3,.3), (-2.4,9.0,.4), (-1.8,8,.4)], .2, 'Cables', M['cable'], kind='N', res=6)
tube('Cable_2', [ends[1][0], ends[1][1], (-1.0,-12.0,2.4), (-5.2,-12.5,.9), (-8.6,-10.6,-.2), (-9.7,-7.4,-1.2), (-9.0,-5.2,-2.3), (-7,-2,-2.6), (-3,0,-2.5), (0,0,-1.6)], .2, 'Cables', M['cable'], kind='N', res=6)

# ------------------------------------------------------------ parent, light, camera, render
root = bpy.data.objects.new('CD_Player', None); scene.collection.objects.link(root); root.empty_display_size = 3
bpy.context.view_layer.update()
model = [o for c in cols.values() for o in c.objects]
for o in model: o.parent = root
tgt = Vector((-.3,-.55,.8))
def upright(z):      # aim along -z keeping the player's +Y up
    z = z.normalized(); x = Vector((0,1,0)).cross(z).normalized(); return Matrix((x, z.cross(x), z)).transposed().to_euler()
def look(o, p, t=tgt): o.location = p; o.rotation_euler = upright(Vector(p)-Vector(t))
def area(n, p, sx, sy, e, c):
    l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = c
    look(add(n, l, 'Studio'), p)
area('Key', (-16,14,22), 12, 12, 5600, (.95,.97,1)); area('Rim_Right', (24,8,4), 5, 18, 4200, (.80,.95,1))
area('Fill', (-8,-20,18), 14, 6, 2200, (.85,.88,1)); area('Rim_Left', (-22,-4,2), 3, 14, 700, (.8,.88,1))
l = bpy.data.lights.new('Circuit_Glow', 'AREA'); l.size = 3.5; l.energy = 90; l.color = (1,.72,.42)
o = add('Circuit_Glow', l, 'Studio'); o.location = (-4.4,-7.2,1.15); o.visible_camera = o.visible_glossy = o.visible_transmission = False
w = bpy.data.worlds.new('Black'); scene.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0,0,0,1)
def cam(n, p, t=tgt, lens=85):
    cd = bpy.data.cameras.new(n); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; o = add(n, cd, 'Studio'); look(o, p, t); return o
D = 67
cams = dict(hero=cam('Cam_Hero', tuple(tgt+Vector((-.30,-.16,.94)).normalized()*D)),
            side=cam('Cam_Side', tuple(tgt+Vector((.75,-.45,.5)).normalized()*D)),
            detail=cam('Cam_Detail', tuple(Vector((0,-3,1))+Vector((-.35,-.5,.8)).normalized()*36), (0,-4,1.5)))
back = cam('Cam_Back', tuple(tgt+Vector((.4,.2,-.9)).normalized()*D))
scene.camera = cams['hero']; scene.render.engine = 'CYCLES'; cy = scene.cycles
cy.use_denoising = True; cy.max_bounces = 10; cy.transmission_bounces = 10; cy.caustics_refractive = True; cy.sample_clamp_indirect = 5
scene.view_settings.view_transform = 'AgX'; scene.view_settings.look = 'AgX - Medium High Contrast'
rx, ry, sp = {'preview': (800,1000,40)}.get(MODE, (1536,1920,160))
scene.render.resolution_x = rx; scene.render.resolution_y = ry; cy.samples = sp
if MODE != 'preview':
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT+'/cdplayer.blend', compress=True)
for n in (sys.argv[2].split(',') if len(sys.argv) > 2 else ['hero']):
    if n == 'none': break
    if n != "hero" and MODE != "preview": scene.render.resolution_percentage = 60
    scene.camera = back if n == 'back' else cams[n]
    scene.render.filepath = os.environ.get('RDIR', OUT)+f'/render_{n}.png'; bpy.ops.render.render(write_still=True)
if MODE == 'final':      # web version: decimated, joined per material
    dg = bpy.context.evaluated_depsgraph_get()
    for o in model:
        if o.type == 'MESH' and len(o.data.polygons) > 20000 and o.data.users == 1:
            m = o.modifiers.new('Web', 'DECIMATE'); m.ratio = .22
        if o.type == 'CURVE': o.data.bevel_resolution = min(o.data.bevel_resolution, 2)
        o.select_set(True)
    root.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT+'/cdplayer.glb', use_selection=True, export_apply=True, export_yup=True,
        export_draco_mesh_compression_enable=False)
