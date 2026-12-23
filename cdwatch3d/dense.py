# build_cdwatch.py から読み込まれる: 内部の隙間を小部品で埋める。空いている所を真上から調べ、重ならない場所だけに置く (絵にある部品は動かさない)
from mathutils.bvhtree import BVHTree
MS, MB = mat('Small_Steel', (206, 212, 222), 1, .2), mat('Small_Brass', (232, 184, 96), 1, .24); CU = mat('Small_Copper', (206, 112, 66), 1, .28); RUBY = mat('Small_Ruby', (190, 14, 44), 0, .08, Coat_Weight=1., Coat_Roughness=.02); KAP = mat('Kapton', (214, 122, 26), .1, .3, Coat_Weight=.6, Coat_Roughness=.1); BLU = mat('Small_Blue', (38, 78, 150), 0, .35); OFFW = mat('Small_White', (214, 212, 200), 0, .45); BLK = mat('Small_Black', (22, 22, 26), 0, .38)
BIN = {}
def put(o): BIN.setdefault(o.data.materials[0].name, []).append(o); return o
B_ = lambda c, s, m, b=.08, rz=0.: put(box('q', c, s, m, b, rz)); Y_ = lambda c, r, z0, z1, m, n=20, b=.08: put(cyl('q', c, r, z0, z1, m, n, b))
def T_(P, r, m, n=6): return put(tube('q', P, r, m, n))
g2 = np.random.default_rng(77); ca, sa = math.cos, math.sin
def rot(c, dx, dy, a): return c[0]+dx*ca(a)-dy*sa(a), c[1]+dx*sa(a)+dy*ca(a)
def screw(c, r, z, h=.35, m=None):
    a = g2.uniform(0, pi); Y_(c, r, z-.05, z+h, m or MS, 22, .1); B_((*c, z+h+.005), (r*1.45, r*.26, .03), INK, 0, a); B_((*c, z+h+.005), (r*1.45, r*.26, .03), INK, 0, a+pi/2)
def jewel(c, r, z): Y_(c, r, z, z+.35, MB, 26, .1); Y_(c, r*.66, z+.3, z+.42, RUBY, 22, .08); Y_(c, r*.2, z+.4, z+.55, MS, 10, .03)
def p_ic(c, w, l, h, z, a):
    B_((*c, z+h/2+.15), (l, w-.9, h), BLK, .1, a); k = max(2, int(l/.8)); Y_(rot(c, -l/2+.5, -w/2+.9, a), .18, z+h+.13, z+h+.17, OFFW, 10, 0)
    for i in range(k):
        for s in (-1, 1): B_((*rot(c, -l/2+(i+.5)*l/k, s*(w/2-.3), a), z+.2), (.34, .6, .3), MS, .04, a)
def p_cap(c, w, l, h, z, a): r = w/2; Y_(c, r, z, z+.35, BLK, 26, .06); Y_(c, r*.94, z+.3, z+h, [MS, BLU, BLK][int(g2.integers(3))], 28, .18); Y_(c, r*.8, z+h-.02, z+h+.05, MS, 26, .02); B_((*c, z+h+.055), (r*1.3, .1, .03), INK, 0, a); B_((*c, z+h+.055), (r*1.3, .1, .03), INK, 0, a+pi/2)
def p_xtal(c, w, l, h, z, a): put(prism('q', rrect(l, w, w/2-.05, 6), z, z+h, MS, .16, T3(c[0], c[1], 0)@Matrix.Rotation(a, 4, 'Z')))
def p_coil(c, w, l, h, z, a):
    R = w/2*.66; r = w/2*.32; t = np.linspace(0, 2*pi, 240); q = 19*t; T_(np.column_stack([c[0]+(R+r*np.cos(q))*np.cos(t), c[1]+(R+r*np.cos(q))*np.sin(t), z+r+.1+r*np.sin(q)]), .11, CU, 5); Y_(c, R*.42, z, z+r*1.6, BLK, 18, .1)
def p_res(c, w, l, h, z, a):
    ax = lambda t: (*rot(c, t, 0, a), z+w*.5+.05); M = T3(c[0], c[1], z+w*.5+.05)@Matrix.Rotation(a, 4, 'Z')@Matrix.Rotation(pi/2, 4, 'Y'); col_ = [KAP, BLU, OFFW, BROWN][int(g2.integers(4))]; put(prism('q', circ(w*.42, 18), -l*.33, l*.33, col_, .15, M)); T_([ax(-l/2), ax(-l*.25), ax(l*.25), ax(l/2)], .09, MS, 6)
    for t, m in zip((-.2, -.07, .06, .2), (RED, BLK, MB, YEL)): put(prism('q', circ(w*.44, 18), l*t-.09, l*t+.09, m, 0, M))
def p_conn(c, w, l, h, z, a):
    B_((*c, z+h/2), (l, w, h), OFFW, .12, a); k = max(3, int(l/.75))
    for i in range(k): B_((*rot(c, -l/2+(i+.5)*l/k, 0, a), z+h+.01), (.36, w*.5, .05), INK, 0, a); B_((*rot(c, -l/2+(i+.5)*l/k, -w/2-.12, a), z+.15), (.24, .4, .2), MS, 0, a)
def p_jewel(c, w, l, h, z, a): jewel(c, w/2, z)
def p_screw(c, w, l, h, z, a): Y_(c, w/2, z, z+.18, MB if g2.random() < .3 else MS, 22, .05); screw(c, w/2*.8, z+.18, .3)
def p_smd(c, w, l, h, z, a):
    B_((*c, z+h/2), (l*.62, w*.96, h), [BROWN, BLK, YEL, OFFW, BLK][int(g2.integers(5))], .05, a)
    for s in (-1, 1): B_((*rot(c, s*l*.39, 0, a), z+h/2), (l*.22, w, h*1.04), MS, .04, a)
def p_post(c, w, l, h, z, a): Y_(c, w/2, z, z+h, MB, 14, .08); Y_(c, w/4, z+h, z+h+.25, MS, 10, .04)
def p_leaf(c, w, l, h, z, a):       # 板ばね
    put(prism('q', rrect(l, w, w/2-.05, 6), z+.1, z+.35, MS, .06, T3(c[0], c[1], 0)@Matrix.Rotation(a, 4, 'Z'))); screw(rot(c, -l/2+w/2, 0, a), w*.32, z+.35, .25); Y_(rot(c, l/2-w/2, 0, a), w*.2, z+.3, z+.42, INK, 12, 0)
XG = []
def p_gear(c, w, l, h, z, a): r = w/2; G_ = gear(f'Gear_X{len(XG)}', c, r, max(10, int(r*6.5)), z+.25, .5, GOLD if len(XG) % 2 else SILVER, .42); XG.append(G_); Y_(c, r*.3, z, z+.3, MS, 16, 0)

# 占有の地図 (0.2 mm 目)
GS = .2; GX, GY = 220, 270
def hmap():
    V_, F_ = [], []
    for o in CASE.children:
        if o.type == 'MESH' and not o.name.startswith(('Band', 'Lug', 'Hinge')): M = o.matrix_basis; n = len(V_); V_ += [M@v.co for v in o.data.vertices]; F_ += [[n+i for i in f.vertices] for f in o.data.polygons]
    bv = BVHTree.FromPolygons(V_, F_); H = np.full((GX, GY), 9.)
    for i in range(GX):
        for j in range(GY): h = bv.ray_cast(Vector((-22+(i+.5)*GS, -27+(j+.5)*GS, 5)), Vector((0, 0, -1)))[0]; H[i, j] = h.z if h else 9.
    return H
def pack(free, base, spec, tries=6000):
    n_ = 0
    for fn, w, l, h, cnt in spec:
        for _ in range(cnt):
            cand = np.argwhere(free)
            if len(cand) == 0: return n_
            for i, j in cand[g2.integers(0, len(cand), tries)]:
                a = 0. if g2.random() < .5 else pi/2; wx, wy = (l, w) if a == 0 else (w, l); mx, my = wx/2+.10, wy/2+.10; i0, i1, j0, j1 = int(i-mx/GS), int(i+mx/GS)+1, int(j-my/GS), int(j+my/GS)+1
                if i0 < 0 or j0 < 0 or i1 >= GX or j1 >= GY or not free[i0:i1+1, j0:j1+1].all(): continue
                c = (-22+(i+.5)*GS, -27+(j+.5)*GS); fn(c, w, l, h, base, a); free[i0:i1+1, j0:j1+1] = False; n_ += 1; break
    return n_
# 円盤の上: 案内棒と送りねじ、縁の穴、目盛り、ねじ、ゴム足、注意札、平らなケーブル
for s in (-1, 1):
    p, q = d0-dv*2.2+nv*s*2.55, d0+dv*(LT+.5)+nv*s*2.55; T_([(*(p+(q-p)*t), zp+.55) for t in (0, .33, .66, 1)], .24, MS, 10)
    for e in (p, q-dv*1.2): B_((*e, zp+.35), (1., 1.1, .75), BLK, .1, an)
p = d0+nv*3.7; q = d0+dv*(LT+1)+nv*3.7; k = np.linspace(0, 1, 260); hx = p[None]+(q-p)[None]*k[:, None]; w_ = 2*pi*17*k; T_(np.column_stack([hx+np.outer(np.cos(w_)*.26, nv), zp+.6+.26*np.sin(w_)]), .1, MB, 5); T_([(*(p+(q-p)*t), zp+.6) for t in (0, .5, 1)], .2, MB, 8); Y_(tuple(p-dv*1.1), 1.05, zp, zp+1.5, MS, 24, .15); Y_(tuple(p-dv*1.1), .3, zp+1.5, zp+1.75, MB, 12, .05)
for i in range(72):
    a = 2*pi*i/72; c = pc+(PRr-.75)*np.array([ca(a), sa(a)])
    if i % 3 == 0: Y_(tuple(c), .27, zp-.02, zp+.02, INK, 10, 0)
    else: B_((*c, zp+.005), (.55, .09, .03), INK, 0, a)
for a in np.radians([18, 75, 168, 205, 262, 318]): c = pc+11.9*np.array([ca(a), sa(a)]); screw(tuple(c), .72, zp, .3)
for a in np.radians([48, 235, 292, 345]): c = pc+11.2*np.array([ca(a), sa(a)]); Y_(tuple(c), 1.15, zp, zp+.5, BLK, 26, .15); Y_(tuple(c), .62, zp+.45, zp+.75, MB, 20, .08); Y_(tuple(c), .26, zp+.7, zp+.78, INK, 12, 0)
for a0, a1, r_ in ((-60, 8, 9.3), (190, 252, 10.), (62, 96, 9.2)): t = np.radians(np.linspace(a0, a1, 20)); put(prism('q', [(pc[0]+r*ca(x), pc[1]+r*sa(x)) for r, x in [(r_, x) for x in t]+[(r_-1.3, x) for x in t[::-1]]], zp-.05, zp+.28, DECK if a0 != 190 else MS, .08))
lb = pc+np.array([7.4, 5.6]); B_((*lb, zp+.03), (5.4, 2.5, .05), YEL, 0, -.65); cur = CASE
text('Caution_Mark', 'CAUTION', .82, INK, T3(*(lb+np.array([.25, .3])), zp+.065)@Matrix.Rotation(-.65, 4, 'Z')); text('Caution_Mark_2', 'LASER', .82, INK, T3(*(lb+np.array([-.38, -.52])), zp+.065)@Matrix.Rotation(-.65, 4, 'Z'))
# 壁ぎわを回る配線の束
def loom(P, m, r=.24, n=60): T_(smoothpath(P, n), r, m, 7)
for i, m in enumerate((RED, BLK, BLU, YEL, OFFW)):
    d = i*.42; z = zg+.7+(i % 2)*.45; loom([(-17.5+d, -4-i*.5, zt+.3), (-19.6+d*.6, -6.5, z+.6), (-20.6+d, -12, z), (-20.4+d, -19, z), (-18.6+d*.8, -23.6+d*.5, z), (-14, -25.5+d, z), (-7, -26+d*.9, z)], m)
for i, m in enumerate((RED, BLU, OFFW, BLK)):
    d = i*.42; loom([(-20.9+d, -1+i*.4, zt+.3), (-21+d, 3, zg+1.2), (-21+d, 9, zg+.8), (-20.9+d, 17, zg+.6), (-20.6+d, 22, zg+.7), (-19+d, 24.6-d*.5, zg+.75), (-17.2, 24.9-d, zg+.3), (-15, 23.6-d, zg-.05)], m, .22)
for x, y, r_ in ((-20, -15.5, 0), (-16.4, -24.6, .75), (-20.3, 12.5, 0), (-20.2, 5, 0)): B_((x, y, zg+.75), (2.4, .7, 1.7), BLK, .15, r_)
# 内壁の柱とねじ受け
for x, y in ((-20.2, 25.1), (20.3, 25.2), (-20.4, -25.2), (20.4, -25.2)): Y_((x, y), 1.35, Zf, zg+3.6, WALL, 24, .15); screw((x, y), .95, zg+3.6, .3)
for y in np.arange(-22, 24, 3.4):
    for s in (-1, 1): B_((s*21.75, y, zg+4.4), (.5, .7, 7), WALL, .1)
# 橙色の平らなケーブル (レーザー → 基板)
def flex(P, w, m):
    P = smoothpath(P, 40); d = np.gradient(P, axis=0)[:, :2]; d /= np.linalg.norm(d, axis=1)[:, None]; n_ = np.column_stack([-d[:, 1], d[:, 0], np.zeros(len(d))]); up_ = np.array([0, 0, .07]); put(rings('q', [np.array([a+n_[i]*w/2, a-n_[i]*w/2, a-n_[i]*w/2+up_, a+n_[i]*w/2+up_]) for i, a in enumerate(P)], m, angle=30))
    for o_ in np.linspace(-.36, .36, 5): T_(P+n_*w*o_+up_, .045, CU, 4)
e = d0-dv*1.2; s_ = np.array(at(905, 850, zt)); flex([(*(e+dv*1.4), zp+.45), (*e, zp+1.3), (*((e+s_)/2), zt+1.5), (*s_, zt+.9), (*(s_+np.array([-1.6, .4])), zt+.12)], 2.0, KAP)
# 隙間を埋める
bpy.context.view_layer.update(); H = hmap(); lowf = H < Zf+.95; lowf &= H > Zf-.6
nf = pack(lowf.copy(), Zf+.55, [(p_ic, 3.8, 4.8, 1.2, 1), (p_cap, 3.2, 3.2, 3.0, 3), (p_gear, 4.0, 4.0, 1, 2), (p_coil, 3., 3., 1.4, 2), (p_conn, 1.9, 4.4, 1.5, 2), (p_gear, 2.9, 2.9, 1, 3), (p_leaf, 1.3, 4.8, .5, 3), (p_cap, 2.2, 2.2, 2.4, 5), (p_xtal, 1.5, 3.6, 1.2, 3), (p_jewel, 1.9, 1.9, 1, 6), (p_res, 1.1, 3.2, 1, 9), (p_screw, 1.6, 1.6, 1, 10), (p_ic, 2.4, 2.4, .8, 4), (p_cap, 1.4, 1.4, 1.7, 9), (p_smd, .85, 1.6, .6, 40), (p_post, .8, .8, 1.3, 24), (p_res, .7, 2.2, .7, 10), (p_smd, .55, 1., .4, 70), (p_post, .45, .45, .6, 60)])
bpy.context.view_layer.update(); H = hmap(); onb = abs(H-zt) < .13; ii, jj = np.mgrid[0:GX, 0:GY]; onb &= np.hypot(-22+(ii+.5)*GS-hub[0], -27+(jj+.5)*GS-hub[1]) > 6.6
nb = pack(onb.copy(), zt, [(p_ic, 3.0, 3.4, .9, 2), (p_cap, 1.9, 1.9, 2.0, 3), (p_xtal, 1.3, 2.9, 1., 2), (p_conn, 1.4, 3., 1.1, 2), (p_ic, 2.1, 1.7, .7, 5), (p_cap, 1.3, 1.3, 1.4, 5), (p_smd, .85, 1.6, .55, 34), (p_smd, .5, .95, .36, 110), (p_post, .36, .36, .3, 60)])
# 歯車まわり: 地板の宝石と、歯車の列を押さえるねじ
print('dense: floor', nf, 'board', nb, 'free left %.0f mm2' % ((lowf & (hmap() < Zf+.95)).sum()*GS*GS))
for k_, v_ in BIN.items(): join('Dense_'+k_, v_)
BIN.clear()
def P_put(M_):       # 外れる部品用: 作った小部品を M_ で向きを変えて、材質ごとにまとめる
    for o_ in [o_ for v_ in BIN.values() for o_ in v_]: o_.data.transform(M_@Matrix.LocRotScale(o_.location, None, None)); o_.location = (0, 0, 0)
    for k_, v_ in BIN.items(): join('Dense_P_'+k_, v_)
    BIN.clear()
