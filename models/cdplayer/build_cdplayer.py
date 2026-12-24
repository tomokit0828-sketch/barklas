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
 smoke=mat('LCD_Smoked_Panel', (.20,.20,.29), .05, Transmission_Weight=1.0, IOR=1.1),
 disc=mat('CD_Mirror', (.62,.62,.68), .22, 1.0, Thin_Film_Thickness=520.0, Thin_Film_IOR=1.7),
 steel=mat('Steel', (.55,.57,.60), .28, 1.0), zinc=mat('Chassis_Metal', (.36,.38,.42), .38, .9),
 nylon=mat('Nylon_Gear', (.80,.80,.76), .4), flex=mat('Flex_Ribbon', (.62,.28,.05), .35),
 cone=mat('Speaker_Cone', (.03,.03,.035), .7), lens=mat('Laser_Lens', (.10,.16,.55), .05, .3, Coat_Weight=1.0),
 batt=mat('Battery_Wrap', (.10,.42,.24), .3), silk=mat('Silkscreen', (.75,.78,.75), .6),
 pcb=mat('PCB', (.03,.13,.055), .4), gold=mat('PCB_Gold', (.85,.55,.18), .3, .8),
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
DC = (-2.03, .48); CDR = 5.0; DA = math.radians(28)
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
def disc(x, y, z): r = hyp(x, y); return ext(r-9.8, z+.008*r*r*np.clip((z+.75)/1.5, 0, 1), -1.8, 2.1, 1.3)
def base(x, y, z):
    d = disc(x, y, z); c = cush2(x, y)
    rd = rmax(1.0, c-2.2, hyp(x, y)-9.75, np.abs(z-.75)-2.35)
    rd = smin(rd, sph(x, y, z, (-1.75,7.75,.95), 2.05), .8)
    rd = smin(rd, sph(x, y, z, (3.0,-8.35,.6), 1.85), .8)
    return smin(d, rd, .9)
SPLIT = -.75; WALL = .2
BOSS = [(-.2,8.1), (7.5,3.2), (7.5,-3.2), (2.9,-7.9), (-4.6,6.9), (-7.2,-2.7)]
BAT = (1.4, .1)                                                     # battery bay centre
def rect(x, y, cx, cy, hx, hy, r=.25): return rmax(r, np.abs(x-cx)-hx, np.abs(y-cy)-hy)
def axial(x, y, z):          # distance along / off the speaker axis
    p = (x-BULB[0], y-BULB[1], z-BULB[2]); t = p[0]*BN[0]+p[1]*BN[1]+p[2]*BN[2]
    return t, np.sqrt(np.clip(p[0]**2+p[1]**2+p[2]**2-t*t, 0, None))
def core(x, y, z):           # closed outer skin with control pockets
    d = base(x, y, z); d = smin(d, sph(x, y, z, BULB, 1.78), .7)
    e = ell(x, y); d = d-.13*np.exp(-((e-.42)/.2)**2)*(z > 0)       # raised bezel
    d = smax(d, -np.maximum(grip2(x, y)-.03, -z-1.35), .12)
    d = smax(d, -sph(x, y, z/1.3, (-8.35,-.95,1.75), 1.25), .3)     # finger scoop
    d = smax(d, -ext(btn2(x, y)-.11, z, 1.25, 9, .05), .14)
    for a, b, r in KN: d = smax(d, -ext(hyp(x-a, y-b)-r-.07, z, 1.2, 9, .05), .1)
    for a, b in LED: d = smax(d, -sph(x, y, z, (a, b, 1.95), .24), .06)
    return d
def shell(x, y, z):          # outer surface seen from the front (labels are projected on this)
    d = core(x, y, z); e = ell(x, y)
    d = smax(d, -ext(e-.02, z, .3, 9, .1), .16)
    return smax(d, -ext(win2(x, y), z, SPLIT, 9, .1), .14)
def bosses(x, y, r): return np.min([hyp(x-a, y-b)-r for a, b in BOSS], 0)
def front(x, y, z):
    c = core(x, y, z); d = np.maximum(c, -(c+WALL))
    d = np.minimum(d, np.maximum(np.maximum(bosses(x, y, .3), c+.05), -z-.15))
    d = smax(d, -np.maximum(ell(x, y)-.02, .3-z), .10)
    d = smax(d, -np.maximum(win2(x, y), -z-2), .10)
    t, q = axial(x, y, z); d = np.maximum(d, -np.maximum(q-.97, .9-t))
    d = np.maximum(d, -np.sqrt(np.clip((x+2.1-(y-8.5)*-.6)**2, 0, None)*.75+(z-.4)**2)+.23-9*(y < 7.6))   # jack hole
    return smax(d, SPLIT+.02-z, .05)
def rear(x, y, z):
    c = core(x, y, z); d = np.maximum(c, -(c+WALL)); bay = rect(x, y, *BAT, 4.15, 2.3)
    d = np.minimum(d, np.maximum(np.maximum(bosses(x, y, .32), c+.05), z+.33))
    rib = np.minimum(np.abs(bay-.15)-.1, np.maximum(np.minimum(np.abs(np.abs(x-1.4)-6)-.1, np.abs(np.abs(y)-5.3)-.1), hyp(x, y)-9.6))
    d = np.minimum(d, np.maximum(np.maximum(rib, c+.05), z+.85))
    d = np.maximum(d, -np.maximum(bay, z+1.3))                       # battery door opening
    d = np.maximum(d, -np.maximum(bosses(x, y, .29), z+1.64)); d = np.maximum(d, -bosses(x, y, .11))
    vent = np.maximum(np.abs(((x+.3) % .6)-.3)-.09, rect(x, y, 1.4, -5.5, 2.6, .7)); d = np.maximum(d, -np.maximum(vent, z+1.2))
    return np.maximum(d, np.minimum(z-SPLIT+.02, np.maximum(bosses(x, y, .32), z+.33)))
def door(x, y, z):
    d = rect(x, y, *BAT, 4.1, 2.25); g = .05*(np.abs(((x*2.2) % 1)-.5) < .28)*(np.abs(y-.1) < .8)*(x < -.9)
    return rmax(.05, d, np.abs(z+1.71)-.10+g)*.8
def band(x, y, z):
    b = base(x, y, z); return np.maximum(rmax(.13, b-.15, cush2(x, y)-1.38, -cush2(x, y)-.25, -z-1.45), .01-b)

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
    for s in SEAM: w = w-.17*(.15+.85*q)*np.exp(-((th-s-.02*q)/.026)**2)
    w = w+.03*np.sin(th*11+r*1.3)*np.sin(r*2.1-th*5)
    w = w*np.clip((z+1.2)/1.5, 0, 1)
    return rmax(1.35, cush2(x, y)+.03, hyp(x, y)+.13*(z-.9)**2-10.7, np.abs(z-1.25)-2.75-.35*np.sin(np.pi*q))-w
def pad(x, y, z): return np.maximum(cushion(x, y, z), .015-base(x, y, z))

def buttons(x, y, z):
    d2 = btn2(x, y); d = ext(d2, z-.32*np.clip(-d2/.8, 0, 1)**.6, .9, 2.12, .22)
    return d*.7
def grip(x, y, z):
    r = hyp(x, y); return rmax(.32, grip2(x, y), r-10.12, np.abs(z-.3)-1.62-.0*r, disc(x, y, z)-.22)
def amber(x, y, z):
    o = disc(x, y, z)-.05; d = rmax(.12, o, win2(x, y)+.06, SPLIT+.03-z)
    return np.maximum(d, -np.maximum(o+.2, win2(x, y)+.0))
def dome(x, y, z):
    e = ell(x, y); c, s = math.cos(DA), math.sin(DA); u, v = x-DC[0], y-DC[1]; u, v = u*c+v*s, -u*s+v*c
    k = np.sqrt((u/4.93)**2+(v/3.43)**2+((z-1.35)/1.45)**2); o = (k-1)*1.4
    return np.maximum(np.maximum(o, -(o+.13)), 1.4-z)

B = 10.6
sdfmesh('Shell_Front', front, (-B,-B,-.95), (B,B,3.9), .07, 'Body', M['white'])
sdfmesh('Shell_Rear', rear, (-B,-B,-2.1), (B,B,-.2), .07, 'Body', M['white'])
sdfmesh('Battery_Door', door, (-2.9,-2.4,-1.95), (5.7,2.6,-1.45), .05, 'Body', M['white'])
sdfmesh('Band_Orange', band, (-3.6,-B,-1.8), (B,B,3.6), .075, 'Body', M['orange'])
sdfmesh('Cushion', pad, (-2.2,-B,-1.8), (11.2,11.2,5.2), .06, 'Body', M['vinyl'])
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
lathe('Driver_Basket', [(1.12,.86), (1.12,.72), (.98,.70), (.62,.15), (.62,-.02), (0,-.02)], 'Speaker', M['zinc'], mb)
lathe('Driver_Surround', [(1.12,.86), (1.02,.88), (.96,.96), (.88,.96), (.82,.86)], 'Speaker', M['black'], mb)
lathe('Driver_Cone', [(.84,.87), (.30,.40), (.30,.44)], 'Speaker', M['cone'], mb)
lathe('Driver_Cap', [(.32*math.cos(t), .42+.2*math.sin(t)) for t in np.linspace(0, math.pi/2, 8)], 'Speaker', M['steel'], mb)
lathe('Driver_Magnet', [(0,-.02), (.72,-.02), (.72,-.34), (0,-.34)], 'Speaker', M['chip'], mb)
lathe('Driver_Yoke', [(0,-.34), (.6,-.34), (.6,-.46), (.2,-.46), (.2,-.40), (0,-.40)], 'Speaker', M['steel'], mb)
grille('Speaker_Grille', .96, zf, 9, 40, .017, 'Speaker', M['mesh'], mb)
tube('Speaker_Rim', [(1.02*math.cos(t), 1.02*math.sin(t), zf(1.02)-.03) for t in np.linspace(0, 2*math.pi, 64, endpoint=False)], .055, 'Speaker', M['white'], True).matrix_world = mb

# ------------------------------------------------------------ display
def rot(u, v): c, s = math.cos(LA), math.sin(LA); return LC[0]+u*c-v*s, LC[1]+u*s+v*c
LA = rad(25); LC = (-1.95, .46); LZ = 1.72
lathe('Display_Gasket', [(1.0,1.46), (1.0,1.02), (.965,1.02), (.965,1.46), (1.0,1.46)], 'Display', M['black']).matrix_world = Matrix.Translation((*DC, 0)) @ Matrix.Rotation(DA, 4, 'Z') @ Matrix.Diagonal((4.93, 3.43, 1, 1))
lathe('LCD_Panel', [(0,1.6), (1,1.6), (1,1.67), (0,1.67)], 'Display', M['smoke'], Matrix.Translation((*DC, 0)) @ Matrix.Rotation(DA, 4, 'Z') @ Matrix.Diagonal((4.55, 3.05, 1, 1)), 96)
TD = Matrix.Translation((*DC, 0))
lathe('CD_Disc', [(1.15,.79), (1.15,.85), (CDR-.12,.85), (CDR-.12,.79), (1.15,.79)], 'Disc', M['disc'], TD, 160)
lathe('CD_Hub_Clear', [(.42,.79), (.42,.85), (1.15,.85), (1.15,.79), (.42,.79)], 'Disc', M['glass'], TD, 96)
lathe('CD_Edge', [(CDR-.12,.79), (CDR-.12,.85), (CDR,.85), (CDR,.79), (CDR-.12,.79)], 'Disc', M['glass'], TD, 160)
for rr in (1.3, 1.45, 2.3, 3.1, 4.0): tube(f'CD_Ring_{rr}', [(DC[0]+rr*math.cos(t), DC[1]+rr*math.sin(t), .85) for t in np.linspace(0, 2*math.pi, 128, endpoint=False)], .012, 'Disc', M['zinc'], True, res=1)
def discarc(n, st, rr, a0, a1, size):
    bmm = textmesh(st, size, 1.2); xs = [v.co.x for v in bmm.verts]; w = max(xs)-min(xs); x0 = min(xs)
    def fn(P):
        a = rad(a0)+(P[:,0]-x0)/w*rad(a1-a0); q = rr+P[:,1]; return np.stack([DC[0]+q*np.cos(a), DC[1]+q*np.sin(a), np.full(len(a), .862)], 1)
    bmobj(n, bmm, fn, 'Disc', M['ink'])
discarc('CD_Text_1', 'SOTAGI AUDIO SYSTEM', 3.55, 140, 40, .5); discarc('CD_Text_2', 'COMPACT 80 MIN / STEREO', 2.65, 320, 220, .28)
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
def plate(name, sd, z0, z1, m, c, cen=(0,0), n=360):
    pts = []
    for t in np.linspace(0, 2*math.pi, n, endpoint=False):
        rr = np.arange(0, 12, .02); xx, yy = cen[0]+rr*math.cos(t), cen[1]+rr*math.sin(t); k = np.argmax(sd(xx, yy) > 0); pts.append((xx[k], yy[k]))
    bmm = bmesh.new(); f = bmm.faces.new([bmm.verts.new((*p, z0)) for p in pts]); e = bmesh.ops.extrude_face_region(bmm, geom=[f])
    bmesh.ops.translate(bmm, vec=(0,0,z1-z0), verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bmm, faces=bmm.faces)
    me = bpy.data.meshes.new(name); bmm.to_mesh(me); bmm.free(); return add(name, me, c, M[m])
def pcb2(x, y): return rmax(.2, hyp(x, y)-9.05, .35-grip2(x, y))
plate('PCB_Board', pcb2, BZ-.06, BZ+.06, 'pcb', 'Circuit')
Z = BZ+.06; chips = []; pins = []; comps = []; tr = []; CAPS = []
inb = lambda x, y, m=.3: pcb2(x, y) < -m
for x, y, w, h, n in ((-5.0,-6.3,.8,.9,8), (-3.4,-6.4,1.4,.75,11), (-2.4,-7.75,1.4,.8,9), (-4.2,-7.45,.55,.5,5),
        (4.9,1.2,2.0,2.0,18), (5.2,-2.0,1.5,.8,12), (1.9,3.9,1.7,.9,12), (-1.8,3.6,1.2,1.2,11), (-4.6,1.5,1.5,.8,11), (.4,-3.2,1.3,.7,9), (-3.6,-2.2,1.0,.6,8), (2.3,6.6,1.1,.6,8), (1.0,.4,1.6,1.6,15)):
    chips.append((x, y, Z, w, h, .24))
    for i in range(n):
        for sg in (1, -1):
            pins.append((x-w/2+(i+.5)*w/n, y+sg*(h/2+.09), Z, .045, .2, .1))
            if w == h and w > 1: pins.append((x+sg*(w/2+.09), y-h/2+(i+.5)*h/n, Z, .2, .045, .1))
CAPS = [(6.6,.0,.36,1.0), (6.9,-1.3,.30,.85), (6.3,4.6,.36,1.0), (5.3,5.2,.28,.8), (4.4,-5.0,.42,.75), (5.5,-5.1,.36,.8), (4.5,6.2,.25,.7), (7.7,.9,.25,.7)]
block = [(c[0], c[1], c[3]/2+.2, c[4]/2+.3) for c in chips]+[(a, b, .45, .45) for a, b in BOSS]+[(c[0], c[1], c[2]+.1, c[2]+.1) for c in CAPS]+[(-1.75,7.4,.75,.9), (3.4,-3.7,.9,.35), (-3.4,5.6,.95,.35)]
free = lambda x, y: inb(x, y) and not any(abs(x-c[0]) < c[2]+.12 and abs(y-c[1]) < c[3]+.12 for c in block)
for i in range(3600):
    x, y = (rng.uniform(-8.5, -.3), rng.uniform(-9.1, -5)) if i < 800 else (rng.uniform(-9, 9), rng.uniform(-9, 9))
    if not free(x, y) or any(abs(x-c[0]) < .3 and abs(y-c[1]) < .3 for c in comps) or (i > 800 and (math.sin(x*1.3+1)*math.cos(y*1.1) < .05)): continue
    comps.append((x, y, Z, *((.24,.11) if rng.random() < .5 else (.11,.24)), .1))
for i in range(900):
    x, y = (rng.uniform(-8.6, -.2), rng.uniform(-9.1, -5)) if i < 130 else (round(rng.uniform(-9, 9)*7)/7, round(rng.uniform(-9, 9)*7)/7); L = rng.uniform(.4, 2.2)
    if rng.random() < .5:
        if inb(x, y) and inb(x+L, y): tr.append((x+L/2, y, Z-.005, L, .035, .015))
    elif inb(x, y) and inb(x, y-L): tr.append((x, y-L/2, Z-.005, .035, L, .015))
boxes('PCB_Chips', chips, 'chip'); boxes('PCB_Pins', pins, 'gold'); boxes('PCB_Traces', tr, 'gold'); boxes('PCB_SMD', comps[::2], 'comp'); boxes('PCB_SMD_Gold', comps[1::2], 'gold')
for i, (x, y, q, h) in enumerate(CAPS):
    lathe(f'PCB_Elco_{i}', [(q,0), (q,h*.12), (q*.93,h*.17), (q,h*.22), (q,h*.95), (q*.93,h)], 'Circuit', M['ink'], Matrix.Translation((x, y, Z)), 32); lathe(f'PCB_ElcoTop_{i}', [(q*.93,h), (0,h)], 'Circuit', M['steel'], Matrix.Translation((x, y, Z)), 32)
for i, (x, y) in enumerate(BOSS): lathe(f'PCB_Pad_{i}', [(.36,.0), (.36,.015), (.13,.015)], 'Circuit', M['gold'], Matrix.Translation((x, y, Z)), 32)
boxes('PCB_Crystal', [(3.5,-.9,Z,.7,.3,.2), (-5.8,3.4,Z,.6,.28,.2)], 'steel')
boxes('PCB_Connectors', [(3.4,-3.7,Z,1.7,.4,.28), (-3.4,5.6,Z,1.7,.4,.28)], 'nylon')
boxes('Jack_Housing', [(-1.7,7.35,Z,1.0,1.3,.95)], 'black')
def flat(name, st, x, y, z, size, c, m, back=False, wide=1.2):
    bmobj_ = bmobj(name, textmesh(st, size, wide, 9), lambda P: np.stack([x+P[:,0]*(-1 if back else 1), y+P[:,1], np.full(len(P), z)], 1), c, M[m]); return bmobj_
flat('PCB_Silk', 'SOTAGI EE-2 MAIN REV.C', 1.5, 5.35, Z+.02, .3, 'Circuit', 'silk')
flat('Chip_Mark', 'SOTAGI\nDSP-502', 4.9, 1.2, Z+.25, .34, 'Circuit', 'silk'); flat('Chip_Mark2', 'SERVO\n21-07', 1.0, .4, Z+.25, .28, 'Circuit', 'silk')

# ------------------------------------------------------------ CD mechanism (local frame at disc centre)
TM = Matrix.Translation((*DC, 0)) @ Matrix.Rotation(DA, 4, 'Z')
def lbox(name, L, m, c='Mechanism'): o = boxes(name, L, m); cols['Circuit'].objects.unlink(o); coll(c).objects.link(o); o.matrix_world = TM; return o
def chassis(x, y, z):
    d = rect(x, y, 0, 0, 4.5, 2.9, .9); d = np.maximum(d, -rect(x, y, 2.55, 0, 1.75, .98, .2)); d = np.maximum(d, .5-hyp(x, y))
    for q in ((-2.6,1.7), (-3.4,-1.5), (0,2.1), (0,-2.2)): d = np.maximum(d, .38-hyp(x-q[0], y-q[1]))
    lip = np.maximum(np.abs(rect(x, y, 0, 0, 4.5, 2.9, .9)+.06)-.06, np.abs(z-.46)-.12)
    return np.minimum(np.maximum(d, np.abs(z-.38)-.05), lip)
sdfmesh('Mech_Chassis', chassis, (-4.7,-3.1,.2), (4.7,3.1,.7), .04, 'Mechanism', M['zinc'], TM)
AX = lambda u, v, z: TM @ Matrix.Translation((u, v, z)) @ Matrix.Rotation(math.pi/2, 4, 'Y')
lathe('Spindle_Motor', [(0,.10), (.85,.10), (.9,.14), (.9,.34), (.3,.34), (.3,.5)], 'Mechanism', M['steel'], TM)
lathe('Spindle_Table', [(0,.5), (.95,.5), (1.0,.54), (1.0,.74), (.42,.76)], 'Mechanism', M['black'], TM)
lathe('Spindle_Boss', [(.40,.70), (.40,.92), (.30,1.02), (.12,1.02), (.12,.96), (0,.96)], 'Mechanism', M['nylon'], TM)
for k in range(3): lathe(f'Spindle_Ball_{k}', [(.08*math.cos(t), .08*math.sin(t)) for t in np.linspace(-math.pi/2, math.pi/2, 9)], 'Mechanism', M['steel'], TM @ Matrix.Translation((.37*math.cos(k*2.094), .37*math.sin(k*2.094), .9)), 16)
for v in (-.80, .80): lathe(f'Rail_{v}', [(0,0), (.075,0), (.075,3.5), (0,3.5)], 'Mechanism', M['steel'], AX(.85, v, .50), 20)
lathe('Lead_Screw', [(0,0), (.07,0), (.07,3.2), (0,3.2)], 'Mechanism', M['steel'], AX(1.0, -1.35, .55), 16)
tube('Lead_Thread', [(1.05+t*.0055, -1.35+.085*math.cos(t*.7), .55+.085*math.sin(t*.7)) for t in range(560)], .02, 'Mechanism', M['steel'], res=1).matrix_world = TM
lathe('Sled_Motor', [(0,0), (.10,0), (.10,.12), (.27,.14), (.29,.2), (.29,1.0), (.2,1.05), (0,1.05)], 'Mechanism', M['steel'], AX(-.35, -1.35, .55), 32)
lbox('Pickup_Sled', [(2.55,0,.40,1.15,1.84,.20), (2.55,-1.2,.44,.3,.7,.2), (2.55,.80,.40,.5,.35,.24)], 'chip')
lbox('Pickup_Carrier', [(2.55,0,.60,.75,.75,.07)], 'black'); lbox('Pickup_Coils', [(2.55,.5,.60,.6,.14,.1), (2.55,-.5,.60,.6,.14,.1)], 'copper')
lathe('Laser_Lens', [(.24,.66), (.24,.69)]+[(.2*math.cos(t), .69+.06*math.sin(t)) for t in np.linspace(0, math.pi/2, 7)], 'Mechanism', M['lens'], TM @ Matrix.Translation((2.55,0,0)), 32)
def gear(name, u, v, R, n, z, h, m='nylon'):
    pr = []
    for k in range(n):
        for da, rr in ((-.30,R-.09), (-.14,R+.03), (.14,R+.03), (.30,R-.09)): a = 2*math.pi*(k+da)/n; pr.append((rr*math.cos(a), rr*math.sin(a)))
    bmm = bmesh.new(); f = bmm.faces.new([bmm.verts.new((*p, 0)) for p in pr]); e = bmesh.ops.extrude_face_region(bmm, geom=[f]); bmesh.ops.translate(bmm, vec=(0,0,h), verts=[q for q in e['geom'] if isinstance(q, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bmm, faces=bmm.faces); me = bpy.data.meshes.new(name); bmm.to_mesh(me); bmm.free(); o = add(name, me, 'Mechanism', M[m]); o.matrix_world = TM @ Matrix.Translation((u, v, z))
    lathe(name+'_Pin', [(.14,0), (.14,h+.05), (0,h+.05)], 'Mechanism', M['steel'], TM @ Matrix.Translation((u, v, z)), 20); lathe(name+'_Rim', [(R*.72,h), (R*.72,h+.03), (R*.62,h+.03), (R*.62,h)], 'Mechanism', M[m], TM @ Matrix.Translation((u, v, z)), 40)
gear('Gear_A', -1.45, -1.35, .55, 22, .46, .12); gear('Gear_B', -2.35, -.75, .55, 22, .46, .12, 'orange'); gear('Gear_C', -2.55, .72, .92, 38, .46, .12)
for k, (u, v) in enumerate(((-4.0,-2.4), (-4.0,2.4), (4.0,-2.4), (4.0,2.4))):
    lathe(f'Damper_{k}', [(.34,.16), (.36,.30), (.26,.36), (.26,.42), (.36,.46), (.34,.6), (.14,.6)], 'Mechanism', M['orange'], TM @ Matrix.Translation((u, v, 0)), 32); lathe(f'Damper_Pin_{k}', [(.15,.1), (.15,.64), (0,.66)], 'Mechanism', M['steel'], TM @ Matrix.Translation((u, v, 0)), 20)
def ribbon(name, pts, w, c, mw=Matrix(), m='flex'):
    p = [Vector(q) for q in pts]; dns = []
    for i in range(len(p)-1):
        a, b, c0, d = p[max(i-1,0)], p[i], p[i+1], p[min(i+2,len(p)-1)]
        dns += [.5*((2*b)+(c0-a)*t+(2*a-5*b+4*c0-d)*t*t+(3*b-a-3*c0+d)*t**3) for t in np.linspace(0, 1, 10, endpoint=False)]
    dns.append(p[-1]); V = []
    for i, q in enumerate(dns):
        t = dns[min(i+1,len(dns)-1)]-dns[max(i-1,0)]; s_ = Vector((-t.y, t.x, 0)); s_ = s_.normalized() if s_.length > 1e-4 else Vector((0,1,0)); V += [tuple(q-s_*w/2), tuple(q+s_*w/2)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(dns)-1)]); o = add(name, me, c, M[m], True); o.matrix_world = mw
    so = o.modifiers.new('Solid', 'SOLIDIFY'); so.thickness = .02; return o
ribbon('Pickup_Flex', [(2.0,.0,.38), (1.4,.1,.24), (1.5,1.2,.24), (2.2,2.1,.22), (3.1,3.3,.26), (3.3,3.9,.12)], .6, 'Mechanism', TM)

# ------------------------------------------------------------ control board, LED strip
cb = lambda x, y: btn2(x, y)-.12
plate('Control_Board', cb, .92, .98, 'pcb', 'Controls_PCB', (.8,-4.75))
for k, (x, y) in enumerate(((-1.2,-4.3), (.8,-4.95), (2.5,-2.3))):
    lathe(f'Switch_{k}', [(.36,.98), (.36,1.02), (.26,1.04), (.14,1.08), (0,1.09)], 'Controls_PCB', M['steel'], Matrix.Translation((x, y, 0)), 32)
lp = [(LED[0][0]+.8, LED[0][1]+.25)]+LED+[(LED[-1][0]-.15, LED[-1][1]-.5)]; lz = H([p[0] for p in lp], [p[1] for p in lp], base)-.42
ribbon('LED_Flex', [(*p, float(q)) for p, q in zip(lp, lz)], .34, 'Controls_PCB'); ribbon('Button_Flex', [(2.8,-1.9,.95), (3.3,-2.2,.9), (3.5,-3.0,.5), (3.4,-3.6,.1)], .5, 'Controls_PCB')

# ------------------------------------------------------------ power
for k, y in enumerate((1.17, -.97)):
    o = lbox(f'Battery_{k}', [(BAT[0],y,-1.55,7.2,1.85,.72)], 'batt', 'Power'); o.matrix_world = Matrix(); bv = o.modifiers.new('B', 'BEVEL'); bv.width = .16; bv.segments = 4
    o = lbox(f'Battery_Cap_{k}', [(BAT[0]-3.62+7.24*k,y,-1.40,.12,.9,.42)], 'steel', 'Power'); o.matrix_world = Matrix()
    o = lbox(f'Battery_Band_{k}', [(BAT[0]+2.6*(1-2*k),y,-1.555,.9,1.86,.73)], 'steel', 'Power'); o.matrix_world = Matrix(); bv = o.modifiers.new('B', 'BEVEL'); bv.width = .16; bv.segments = 4
    flat(f'Battery_Text_{k}', 'SOTAGI  Ni-MH 1.2V 1400mAh', BAT[0]-.35*(1-2*k), y, -.82, .34, 'Power', 'silk'); flat(f'Battery_TextB_{k}', 'SOTAGI  Ni-MH 1.2V', BAT[0], y, -1.56, .4, 'Power', 'silk', True)
    for e in (-1, 1): tube(f'Contact_{k}_{e}', [(BAT[0]+e*(3.72+.0014*t), y+.26*(1-t/420)*math.cos(t*.16)+0, -1.19+.26*(1-t/420)*math.sin(t*.16)) for t in range(240)], .028, 'Rear_Parts', M['steel'], res=2)
for i, (x, y) in enumerate(BOSS):
    T = Matrix.Translation((x, y, -1.68)); lathe(f'Screw_{i}', [(0,-.10), (.16,-.10), (.25,-.03), (.25,.0), (.09,.03), (.09,1.45), (0,1.6)], 'Screws', M['steel'], T, 28)
    tube(f'Screw_Thread_{i}', [(.10*math.cos(t*.8), .10*math.sin(t*.8), .25+t*.0085) for t in range(140)], .022, 'Screws', M['steel'], res=1).matrix_world = T
    o = lbox(f'Screw_Cross_{i}', [(0,0,-.112,.26,.055,.03), (0,0,-.112,.055,.26,.03)], 'black', 'Screws'); o.matrix_world = T
for i, (x, y) in enumerate(((-5,4.6), (6,4.6), (6,-4.6), (-5,-4.6))): lathe(f'Foot_{i}', [(0,-1.93), (.5,-1.93), (.58,-1.88), (.6,-1.78)], 'Rear_Parts', M['orange'], Matrix.Translation((x, y, 0)), 40)
flat('Rear_Text', 'SOTAGI  SPORT G  EE-2', 1.0, 5.6, -1.812, .7, 'Rear_Parts', 'ink', True); flat('Rear_Text2', 'CLASS 1 LASER PRODUCT   DC 2.4V 300mA', 1.0, 4.75, -1.812, .34, 'Rear_Parts', 'ink', True)
flat('Door_Text', 'BATTERY  2 x Ni-MH', 2.6, .1, -1.822, .5, 'Door_Parts', 'ink', True)
for i in range(3): lathe(f'PCB_Cap_{i}', capprof(.17, 0, .4, .03), 'Circuit', M['gold'], Matrix.Translation((-4.35+i*.4,-5.42,Z)), 24)
WR = [[(-2.9,-5.5,.2), (-2.6,-6.3,.7), (-1.6,-6.9,.8), (-1.2,-7.8,.6), (-1.9,-8.3,.7), (-2.6,-7.4,.8), (-2.1,-6.9,.9), (-1.0,-8.2,.6), (-.9,-8.9,.2)],
      [(-3.1,-5.4,.2), (-2.9,-6.6,.8), (-2.1,-7.9,.8), (-1.3,-8.3,.7), (-1.5,-7.2,.7), (-2.3,-7.2,.7), (-2.2,-8.5,.3)]]
tube('Wires_Red', WR, .04, 'Circuit', M['wred'], kind='N')
tube('Wires_Green', [[(-6.4,-5.9,-.1), (-6.2,-6.3,.45), (-5.9,-6.2,.7), (-5.0,-5.5,.6), (-4.6,-5.3,.1)], [(-6.1,-6.5,-.1), (-5.9,-7.2,.3), (-4.8,-7.1,.35), (-3.5,-8.1,-.1)]], .04, 'Circuit', M['wgrn'], kind='N')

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
CB1 = tube('Cable_1', [ends[0][0], ends[0][1], (-2.6,-10.6,2.6), (-6.2,-11.6,1.2), (-9.6,-10.4,.2), (-10.3,-7.2,-.9), (-9.6,-5.0,-2.2), (-8,-2,-2.6), (-7.6,3,-2.6), (-8.2,6.6,-1.8), (-6.6,9.6,-.2), (-4.2,11.2,.2), (-2.9,10.8,.3), (-2.5,9.8,.37)], .2, 'Cables', M['cable'], kind='N', res=6)
CB2 = tube('Cable_2', [ends[1][0], ends[1][1], (-1.0,-12.0,2.4), (-5.2,-12.5,.9), (-8.6,-10.6,-.2), (-9.7,-7.4,-1.2), (-9.2,-5.2,-2.4), (-8.1,-2,-2.6), (-7.7,.6,-2.6)], .2, 'Cables', M['cable'], kind='N', res=6)
CB3 = tube('Cable_Splitter', [(-7.72,-.6,-2.6), (-7.65,.2,-2.6), (-7.6,1.0,-2.6), (-7.6,1.8,-2.6)], .36, 'Cables', M['black'], kind='N', res=6)
CB4 = tube('Plug_Body', [(-2.55,9.95,.36), (-2.4,9.55,.38), (-2.25,9.2,.4)], .29, 'Cables', M['black'], res=6)
CB5 = tube('Plug_Pin', [(-2.25,9.2,.4), (-1.95,8.6,.4), (-1.65,8.0,.4)], .12, 'Cables', M['gold'], res=6)

# ------------------------------------------------------------ parent, light, camera, render
root = bpy.data.objects.new('CD_Player', None); scene.collection.objects.link(root); root.empty_display_size = 3
bpy.context.view_layer.update()
model = [o for c in cols.values() for o in c.objects]
GROUPS = {   # group: (offset, start, end, label)
 'Earphones': ((0,0,30), 22, 76, 'イヤホン'), 'Glass': ((0,0,25), 40, 92, 'ドームガラス'), 'LCD': ((0,0,20.5), 46, 98, 'LCDパネル'),
 'Buttons': ((0,0,16.5), 44, 96, 'ボタン'), 'Band': ((0,0,16.5), 34, 88, 'オレンジバンド'), 'Cushion': ((1.5,.5,12), 28, 84, 'エアクッション'),
 'Grip': ((-2,0,11), 36, 88, 'グリップ'), 'Window': ((-1,-1.5,11.5), 48, 100, '基板ウィンドウ'), 'SpeakerGrille': ((-2.2,.6,11), 50, 102, 'スピーカーグリル'),
 'Front': ((0,0,5.8), 56, 112, 'フロントシェル'), 'Driver': ((-1.2,1.2,2.4), 68, 120, 'スピーカーユニット'), 'Controls': ((0,0,3.2), 66, 118, '操作基板・LED'),
 'Disc': ((0,0,-.4), 72, 122, 'CD'), 'Mech': ((0,0,-4.6), 70, 120, 'ピックアップ・駆動メカ'), 'Main': ((0,0,-9.2), 64, 116, 'メイン基板'),
 'Power': ((0,0,-13.8), 58, 110, 'Ni-MH電池'), 'Rear': ((0,0,-18), 50, 104, 'リアシェル'), 'Door': ((0,0,-22.5), 36, 86, '電池カバー'), 'Screws': ((0,0,-27), 26, 76, 'ネジ ×6')}
def groupof(o):
    n = o.name; c = o.users_collection[0].name
    if c.startswith('Earbud'): return 'Earphones'
    if c == 'Cables': return None
    if c == 'Display': return 'LCD' if n.startswith('LCD') else 'Glass'
    if c == 'Speaker': return 'Driver' if n.startswith('Driver') else 'SpeakerGrille'
    if c == 'Controls': return 'Controls' if n.startswith('LED') else 'Buttons'
    if c == 'Labels': return 'Band' if n == 'Text_Band' else 'Front'
    if n in ('Shell_Front','Shell_Rear','Battery_Door','Band_Orange','Cushion','Window_Amber'): return dict(Shell_Front='Front', Shell_Rear='Rear', Battery_Door='Door', Band_Orange='Band', Cushion='Cushion', Window_Amber='Window')[n]
    if n.startswith('Grip'): return 'Grip'
    return dict(Controls_PCB='Controls', Disc='Disc', Mechanism='Mech', Circuit='Main', Power='Power', Rear_Parts='Rear', Door_Parts='Door', Screws='Screws')[c]
def key(o, path, f, val, idx=-1):
    setattr(o, path, val); o.keyframe_insert(path, frame=f)
rig = {}
for n, (off, f0, f1, lb) in GROUPS.items():
    e = bpy.data.objects.new('GRP_'+n, None); coll('Rig').objects.link(e); e.parent = root; e.empty_display_size = .5; rig[n] = e; e['label'] = lb
    key(e, 'location', f0, (0,0,0)); key(e, 'location', f1, off)
key(rig['Disc'], 'location', 122, (0,0,-.4))
for o in model:
    g = groupof(o); o.parent = rig[g] if g else root
def peel(p):          # open the cable outwards so it clears the body, plug pulled straight out
    w = min(max((1.2-p[2])/1.4, 0), 1); q = max(math.hypot(p[0], p[1]), .1)
    return Vector((p[0]/q, p[1]/q, 0))*(max(13.2-q, 0))*w if p[1] < 7.9 else Vector((-.9,2.9,0))
REF = [Vector(p) for p in ((-9.6,-10.4,.2), (-10.3,-7.2,-.9), (-9.6,-5.0,-2.2), (-8,-2,-2.6), (-7.6,3,-2.6), (-8.2,6.6,-1.8), (-6.6,9.6,-.2), (-4.2,11.2,.2), (-2.9,10.8,.3), (-2.4,9.55,.38), (-1.65,8.0,.4))]
def laid(p):          # final layout: buds in front, cable trailing back under the stack
    best = (9e9, 0, None); t = 0
    for a, b in zip(REF[:-1], REF[1:]):
        L = (b-a).length; u = (p-a).dot(b-a)/L; c = min(max(u, 0), L); d = (p-a-(b-a)*(c/L)).length
        if d < best[0]: best = (d, t+c, p-a-(b-a)*(c/L))
        t += L
    t = best[1]; z = GROUPS['Earphones'][0][2]
    if t <= 0: return p+Vector((0,0,z))
    return Vector((-9.6-2*(1-math.exp(-t/2)), -10.4-2.6*(1-math.exp(-t/5)), .2+z-.95*t))+best[2]*.6
for o in (CB1, CB2, CB3, CB4, CB5):
    o.shape_key_add(name='Basis'); a = o.shape_key_add(name='Peel'); b = o.shape_key_add(name='Lift'); i = 0
    for sp in o.data.splines:
        for q in sp.points:
            p = Vector(q.co[:3]); a.data[i].co = p+peel(p); b.data[i].co = laid(p)-peel(p); i += 1
    key(a, 'value', 4, 0.); key(a, 'value', 30, 1.); key(b, 'value', 22, 0.); key(b, 'value', 76, 1.)
piv = bpy.data.objects.new('Disc_Pivot', None); coll('Rig').objects.link(piv); piv.location = (*DC, 0); piv.parent = rig['Disc']
for o in cols['Disc'].objects: o.parent = piv; o.matrix_parent_inverse = Matrix.Translation((-DC[0], -DC[1], 0))
key(piv, 'rotation_euler', 1, (0,0,0)); key(piv, 'rotation_euler', 240, (0,0,-9))
scene.frame_start = 1; scene.frame_end = 240; scene.render.fps = 24; scene.frame_set(1)
tgt = Vector((-.3,-.55,.8))
def upright(z):      # aim along -z keeping the player's +Y up
    z = z.normalized(); x = Vector((0,1,0)).cross(z).normalized(); return Matrix((x, z.cross(x), z)).transposed().to_euler()
def look(o, p, t=tgt): o.location = p; o.rotation_euler = upright(Vector(p)-Vector(t))
def area(n, p, sx, sy, e, c):
    l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = c
    look(add(n, l, 'Studio'), p)
area('Key', (-16,14,22), 12, 12, 5600, (.95,.97,1)); area('Rim_Right', (24,8,4), 5, 18, 4200, (.80,.95,1))
area('Back', (14,10,-26), 14, 14, 3000, (.85,.92,1)); area('Fill', (-8,-20,18), 14, 6, 2200, (.85,.88,1)); area('Rim_Left', (-22,-4,2), 3, 14, 700, (.8,.88,1))
for n, p, sx, sy, e, c in (('Film_Key', (-42,34,34), 60, 22, 30000, (.96,.98,1)), ('Film_Front', (-20,-14,70), 26, 26, 16000, (.9,.94,1))):   # only for the exploded state
    area(n, p, sx, sy, 0, c); l = bpy.data.lights[n]; key(l, 'energy', 14, 0); key(l, 'energy', 110, e)
l = bpy.data.lights.new('Circuit_Glow', 'AREA'); l.size = 3.5; l.energy = 90; l.color = (1,.72,.42)
o = add('Circuit_Glow', l, 'Studio'); o.location = (-4.4,-7.2,1.15); o.visible_camera = o.visible_glossy = o.visible_transmission = False
w = bpy.data.worlds.new('Black'); scene.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.030,.036,.048,1)
key(bg.inputs[1], 'default_value', 10, 0.); key(bg.inputs[1], 'default_value', 110, .45)
def cam(n, p, t=tgt, lens=85):
    cd = bpy.data.cameras.new(n); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; o = add(n, cd, 'Studio'); look(o, p, t); return o
D = 67
cams = dict(hero=cam('Cam_Hero', tuple(tgt+Vector((-.30,-.16,.94)).normalized()*D)),
            side=cam('Cam_Side', tuple(tgt+Vector((.75,-.45,.5)).normalized()*D)),
            detail=cam('Cam_Detail', tuple(Vector((0,-3,1))+Vector((-.35,-.5,.8)).normalized()*36), (0,-4,1.5)))
back = cam('Cam_Back', tuple(tgt+Vector((.4,.2,-.9)).normalized()*D))
film = cam('Cam_Film', (0,0,60)); film.rotation_mode = 'QUATERNION'
def ss(a, b, t): t = min(max((t-a)/(b-a), 0), 1); return t*t*t*(t*(6*t-15)+10)
for f in range(1, 241):
    k = ss(6, 128, f); h = ss(110, 236, f); az = -18+k*(-37)+h*(-11); el = -9+k*22+h*5
    d = Vector((math.sin(rad(az))*math.cos(rad(el)), math.sin(rad(el)), math.cos(rad(az))*math.cos(rad(el))))
    m = ss(168, 236, f); t = Vector((-.3,-.55,.8)).lerp(Vector((0,-3.0,3.6)), k).lerp(Vector((-1,.2,-4.6)), m); p = t+d*(67+k*34-m*58)
    film.location = p; film.rotation_quaternion = upright(p-t).to_quaternion(); film.keyframe_insert('location', frame=f); film.keyframe_insert('rotation_quaternion', frame=f)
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
    bpy.ops.export_scene.gltf(filepath=OUT+'/cdplayer.glb', use_selection=True, export_apply=True, export_yup=True, export_animations=False, export_morph=False,
        export_draco_mesh_compression_enable=False)
