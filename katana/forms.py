"""五十相の刀: 50形態の定義。1単位 = 10cm、刃は +X、切先は +Y、厚みは Z。
どの形態も同じ部品だけで組む: 刃プレート24、柄2、鍔4弁、伸縮柄4、継手8、鋼線1。"""
import bpy  # mathutils を使えるようにする
from math import pi, sin, cos, radians, sqrt, floor
from mathutils import Matrix, Vector

NP, K = 24, 16            # プレート枚数、1枚あたりの分割数
I = Matrix.Identity(4)
def T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def R(a): return Matrix.Rotation(radians(a), 4, 'Z')
def RX(a): return Matrix.Rotation(radians(a), 4, 'X')
def RY(a): return Matrix.Rotation(radians(a), 4, 'Y')
def S(s): return Matrix.Scale(s, 4)
FL = RY(180)              # 刃の向きを反転
STOW = T(0, -1.2, 0) @ S(.42)     # 使わない部品は柄1の中に収まる
STOWJ = T(0, .35, 0) @ S(.5)

def ss(a, b, x):
    x = max(0, min(1, (x-a)/(b-a))); return x*x*(3-2*x)

class Form:
    def __init__(s, name, yomi, fam, note):
        s.name, s.yomi, s.fam, s.note = name, yomi, fam, note
        s.plates, s.h1, s.h2 = [], (I, 0), (STOW, 0)
        s.tsuba = (I, 1, 0, 0)      # 行列, 大きさ, 開き, 倒し
        s.poles = [STOW]*4; s.joints = [STOWJ]*8; s.wire = None

    def b(s, n, L, w, M=I, sori=0, tip='kis', tl=None, taper=.78, slots=None, gap=0,
          ham=(.05, 1.1), spur=0, serr=None, dbl=0, th=.075, kf=None, wf=None, back=.4,
          notch=0, pf=None):
        """刃を1本。n枚のプレートを使う。"""
        tl = tl if tl is not None else w*1.7
        N = n*K; ds = 1/N
        # 中心線
        P, A = [Vector((0, 0, 0))], [0.]
        kfun = kf or (lambda t: t)
        for i in range(N):
            a = radians(sori*kfun((i+.5)*ds)); A.append(radians(sori*kfun((i+1)*ds)))
            P.append(P[-1] + Vector((-sin(a), cos(a), 0))*L*ds)
        def frame(j):
            if pf: return M @ pf(j*ds)
            return M @ Matrix.Translation(P[j]) @ Matrix.Rotation(A[j], 4, 'Z')
        def sect(t):
            W = w*(1+(taper-1)*t)*(wf(t) if wf else 1)
            e, bk = W*(1-back), W*back
            y = t*L; d = L-y; tf = 1
            db = dbl(t) if callable(dbl) else dbl
            if tip == 'kis' and d < tl:
                u = 1-d/tl; e = e + (-bk*.96-e)*u**2.1; tf = 1-.75*u
            elif tip == 'kama' and d < tl:
                u = 1-d/tl; e = e + (-bk*.96-e)*u; tf = 1-.75*u
            elif tip == 'ken' and d < tl:
                u = 1-d/tl; q = max(.015, 1-u**1.7); e *= q; bk *= q; tf = 1-.7*u
            elif tip == 'leaf':
                q = max(.02, sin(pi*(.12+.88*t)**.75)); e *= q; bk *= q; tf = .4+.6*q
            elif tip == 'moon':
                q = max(.02, sin(pi*(.02+.96*t))**.75); e *= q; bk *= q; tf = .4+.6*q
            if spur:                                   # 鍔元の張り出し
                e += spur*w*(ss(.0, .035, t)*(1-ss(.045, .15, t)))
                bk += spur*.45*w*(1-ss(.05, .06, t))
            if notch and .30 < t < .335: bk *= 1-.4*notch
            if serr:
                a, c = serr; q = (t*c) % 1
                if d > tl*.8: e += a*w*(q-.5)
            Wt = max(e+bk, .004)
            r = -bk + Wt*(.42 if not db else .42+.08*db)
            hw = Wt*(.2+ham[0]*(sin(y*ham[1]*2*pi)+.45*sin(y*ham[1]*5.3+1)))
            sl = e-hw
            bs = -bk + db*Wt*.2; bz = th*tf*(.72*(1-db)+.02)
            bsz = bz+(th*tf-bz)*(.4*db)
            g = 0; m = (bs+r)/2-.02*Wt
            if slots:
                a, bb, c = slots; q = (t-a)/(bb-a)*c
                if 0 <= q < c:
                    f = (q % 1-.5)/.36
                    if abs(f) < 1: g = .16*Wt*(1-f**6)**.5
            s0, s1 = m-g, m+g
            z = lambda x: bsz+(th*tf-bsz)*(x-bs)/max(r-bs, 1e-5)
            rz = th*tf; ez = rz*(1-(sl-r)/max(e-r, 1e-5))*.92
            return [(s1, z(s1)), (r, rz), (sl, ez), (e, .002), (e, -.002), (sl, -ez), (r, -rz), (s1, -z(s1)),
                    (s0, z(s0)), (bs, bsz), (-bk, bz), (-bk, -bz), (bs, -bsz), (s0, -z(s0))]
        for i in range(n):
            j0, j1 = i*K, (i+1)*K
            O = frame((j0+j1)//2); O = Matrix.Translation(O.to_translation()) @ O.to_quaternion().to_matrix().to_4x4()
            inv = O.inverted(); V = []
            for j in range(j0, j1+1):
                F = frame(j); t = j*ds
                te = min(max(t, j0*ds+1e-4), j1*ds-1e-4)
                for x, z in sect(te):
                    v = inv @ F @ Vector((x, 0, z))
                    v.y *= 1-gap; V.append(v)
            s.plates.append((O, V))
        return s

    def pole(s, y0=-2.45, step=1.55, M=I):
        s.poles = [M @ T(0, y0-step*(i+1), 0) for i in range(4)]; return s
    def ts(s, M=I, size=1, spread=0, tilt=0): s.tsuba = (M, size, spread, tilt); return s
    def j(s, *ms): s.joints = (list(ms)+s.joints)[:8]; return s

FAMS = ['刀剣', '双刃', '長柄', '絡繰', '異形']
FORMS = []
def F(name, yomi, fam, note):
    f = Form(name, yomi, fam, note); FORMS.append(f); return f
def ringpt(r, a): return Vector((r*cos(radians(a)), r*sin(radians(a)), 0))
koshi = lambda t: 1-(1-t)**2.2           # 腰反り
half = lambda t: ss(.42, .6, t)

# ── 一 刀剣 ─────────────────────────────────
f = F('打刀', 'うちがたな', 0, '全ての相の基となる姿。24枚の刃が隙間なく噛み合い、一枚の刀身に見える。')
f.b(24, 7.1, .64, sori=13, spur=.45, slots=(.05, .28, 2), notch=1)
f = F('太刀', 'たち', 0, '鍔元で強く反る腰反り。馬上から斬り下ろす長い弧。')
f.b(24, 8, .6, sori=30, kf=koshi, spur=.25, ham=(.03, .7)); f.ts(size=.9)
f = F('大太刀', 'おおだち', 0, '第二の柄を継ぎ足して両手の間合いを広げ、刀身を最大まで伸ばす。')
f.b(24, 11.6, .86, sori=17, spur=.4, slots=(.06, .46, 4), notch=1, th=.1); f.h2 = (T(0, -2.62), 0); f.ts(size=1.15)
f = F('脇差', 'わきざし', 0, '刀身を詰めた屋内の相。身幅はそのままに取り回しを取る。')
f.b(24, 4.6, .62, sori=9, spur=.35, ham=(.06, 1.6)); f.ts(size=.85)
f = F('短刀', 'たんとう', 0, '鍔を畳んだ合口の姿。刃を重ねて厚みを増し、鎧を貫く。')
f.b(24, 2.9, .56, sori=2, tl=1.3, ham=(.03, 1.3), th=.1); f.ts(size=.5)
f = F('直刀', 'ちょくとう', 0, '反りを消した上古の姿。切先は真っ直ぐに落とす。')
f.b(24, 7, .56, sori=0, tip='kama', tl=.75, taper=.95, slots=(.08, .9, 7), ham=(0, 1)); f.ts(size=.8)
f = F('小烏造', 'こがらすづくり', 0, '半ばから先が両刃に変わる鋒両刃造。斬ると突くを一振りで行う。')
f.b(24, 7.2, .66, sori=17, kf=koshi, tip='ken', tl=1.7, dbl=half, spur=.3)
f = F('両刃剣', 'もろはのつるぎ', 0, '背の刃を起こして左右対称とした、祭器の剣。')
f.b(24, 6.6, .92, tip='ken', tl=1.5, dbl=1, back=.5, slots=(.05, .5, 3), ham=(.04, .8)); f.ts(size=1.1)
f = F('七支刀', 'しちしとう', 0, '刀身から六つの枝刃が互い違いに芽吹く。')
f.b(12, 7, .6, tip='ken', tl=1.1, dbl=1, back=.5)
for i in range(6):
    s_ = 1 if i % 2 else -1
    M = T(s_*.1, 1.35+i*.72) @ (R(-62) if s_ > 0 else R(62) @ FL)
    f.b(2, 1.75, .36, M, sori=62, tip='kis', tl=.8, th=.055, ham=(0, 1))
f = F('斬馬刀', 'ざんばとう', 0, '刃を横へ押し広げた幅広の一枚。重さで断つ。')
f.b(24, 8.4, 1.75, sori=7, tip='kama', tl=1.9, taper=1.12, spur=.12, slots=(.08, .42, 3), th=.13, notch=1, ham=(.03, .5))
f.h2 = (T(0, -2.62), 0); f.ts(size=1.25)

# ── 二 双刃 ─────────────────────────────────
f = F('大小', 'だいしょう', 1, '一振りが長短二振りに分かれる。柄も二つに割れる。')
f.b(14, 7, .62, T(-1.1, 0) @ FL, sori=12, spur=.4); f.b(10, 4.7, .56, T(1.1, 0), sori=9, spur=.4)
f.h1 = (T(-1.1, 0) @ FL, 0); f.h2 = (T(1.1, 0), 0); f.ts(T(-1.1, 0), .9)
f = F('合わせ刃', 'あわせば', 1, '小刀を大刀の背に抱かせた二枚重ね。柄ごと引き抜けば二刀になる。')
f.b(12, 7, .74, FL, sori=9, spur=.5, th=.09); f.b(12, 7.2, .66, T(.72, 3.0), sori=9, slots=(.05, .5, 3), th=.08)
f.h1 = (FL, .7); f.h2 = (T(.72, 2.95) @ S(.95), 0); f.ts(size=.95); f.j(T(.36, 1.1), T(.2, 3.4))
f = F('交刃', 'こうじん', 1, '二刀を交差させた受けの構え。交点の継手で固定できる。')
for s_, n_ in ((1, 0), (-1, 1)):
    M = T(-s_*1.9, -2, s_*.13) @ R(-s_*33) @ (I if s_ > 0 else FL)
    f.b(12, 6.6, .6, M, sori=10, spur=.4)
    if n_: f.h2 = (M, .5)
    else: f.h1 = (M, .5); f.ts(M, .9)
f.j(T(0, .95, 0) @ S(1.6))
f = F('双頭刃', 'そうとうじん', 1, '柄頭どうしを噛み合わせ、上下に刃を伸ばす。回転で斬る相。')
f.b(12, 5.6, .66, T(0, 2.6), sori=16, spur=.4); f.b(12, 5.6, .66, R(180) @ T(0, 2.6), sori=16, spur=.4)
f.h1 = (T(0, 2.6), 0); f.h2 = (R(180) @ T(0, 2.6), 0); f.ts(T(0, 2.6), .9)
f = F('音叉刀', 'おんさとう', 1, '平行な二枚刃。間の溝で相手の刀身を捕らえ、打てば鳴る。')
f.b(12, 7, .4, T(.36, .3), sori=0, tip='kama', tl=.8, taper=1, th=.07); f.b(12, 7, .4, T(-.36, .3) @ FL, sori=0, tip='kama', tl=.8, taper=1, th=.07)
f.j(T(0, .55) @ S(1.3)); f.ts(size=1.05)
f = F('大鋏', 'おおばさみ', 1, '二刀を中央の継手で留めた鋏。柄を閉じると刃が噛む。')
for s_ in (1, -1):
    M = T(0, 1.2, s_*.1) @ R(s_*17) @ (I if s_ < 0 else FL) @ T(0, -1.2)
    f.b(12, 6.4, .68, M, sori=-5, tip='kis', tl=1.6, back=.55)
    if s_ > 0: f.h1 = (M, 0); f.ts(M, .6)
    else: f.h2 = (M, 0)
f.j(T(0, 1.2) @ S(2.1))
f = F('双月', 'そうげつ', 1, '三日月の刃が背中合わせに弧を描く。両端の切先が牙になる。')
for s_ in (1, -1):
    f.b(12, 7.4, .95, (I if s_ > 0 else FL) @ T(-1.35, -2.9) @ R(-70), sori=140, tip='moon', taper=1, back=.45, slots=(.3, .7, 3))
f.h1 = (T(0, .75) @ S(.8), 0); f.ts(T(0, .75), .5); f.j(T(0, 2.3) @ S(1.3), T(0, -2.3) @ S(1.3))
f = F('六道', 'ろくどう', 1, '一つの鍔から六枚の刃が開く。')
for i in range(6):
    a = (i-2.5)*21; m = (I if a < 0 else FL)
    f.b(4, 5.6-abs(i-2.5)*.5, .46, T(0, .3, (i % 2-.5)*.12) @ R(a) @ m, sori=10, th=.055)
f.ts(size=1.1); f.j(T(0, .5) @ S(1.8))
f = F('双節刃', 'そうせつじん', 1, '二刀の柄頭を鋼線で結ぶ。片方を振り、片方を引く。')
A_, B_ = T(-2, .4) @ R(24) @ FL, T(2, .4) @ R(-24)
f.b(12, 5.2, .58, A_, sori=12, spur=.4); f.b(12, 5.2, .58, B_, sori=12, spur=.4)
f.h1 = (A_, .4); f.h2 = (B_, .4); f.ts(A_, .8)
f.wire = [A_ @ Vector((0, -2.7, 0)), Vector((-.5, -3.6, 0)), Vector((.5, -3.6, 0)), B_ @ Vector((0, -2.7, 0))]
f = F('陰陽', 'いんよう', 1, '二枚の弧刃が互いの尾を追い、ひとつの円に閉じる。')
for s_ in (0, 180):
    f.b(12, 8.6, 1.0, R(s_) @ T(3, .1), sori=164, tip='leaf', taper=1, back=.5, slots=(.35, .75, 2))
f.h1 = (T(-.42, 1.3), 0); f.h2 = (R(180) @ T(-.42, 1.3), 0); f.ts(T(-.42, 1.3), .7)
f.poles = [R(a) @ T(0, 1.2) for a in (-62, 118)]+[STOW, STOW]

# ── 三 長柄 ─────────────────────────────────
f = F('薙刀', 'なぎなた', 2, '伸縮柄を四段繰り出し、先に反りの深い刃を据える。')
f.b(24, 4.6, .82, sori=34, spur=.25, taper=1, tl=1.5, kf=lambda t: t**1.6, ham=(.05, 1)); f.pole(); f.ts(size=.75)
f = F('素槍', 'すやり', 2, '真っ直ぐに突くための両刃の穂。')
f.b(24, 3.4, .56, tip='ken', tl=2.6, dbl=1, back=.5, taper=1, th=.12, ham=(.02, 1)); f.pole(); f.ts(size=.5)
f = F('十文字槍', 'じゅうもんじやり', 2, '左右に鎌を張り出した穂。突く、薙ぐ、引く。')
f.b(10, 3.8, .52, tip='ken', tl=2, dbl=1, back=.5, taper=1, th=.1)
for s_ in (1, -1): f.b(7, 2.1, .42, T(s_*.1, .75) @ (R(-86) if s_ > 0 else R(86) @ FL), sori=48, dbl=.8, tip='ken', tl=1.2, back=.5)
f.pole(); f.ts(size=.5); f.j(T(0, .75) @ S(1.2))
f = F('三叉戟', 'さんさげき', 2, '外の二本が湾曲して立ち上がる三つ又。')
f.b(8, 4.4, .5, tip='ken', tl=1.6, dbl=1, back=.5)
for s_ in (1, -1): f.b(8, 4.1, .4, T(s_*.05, .5) @ (R(-88) if s_ > 0 else R(88) @ FL), sori=88, kf=lambda t: min(1, t/.42), dbl=1, tip='ken', tl=1.2, back=.5)
f.pole(); f.ts(size=.6)
f = F('大鎌', 'おおがま', 2, '刀身を首から折り、内側へ刃を向ける。')
f.b(24, 7.6, .95, T(.35, .7) @ R(78) @ FL, sori=-72, tip='kis', tl=3.2, taper=.8, slots=(.06, .4, 3), th=.09, kf=lambda t: t**1.2)
f.h1 = (I, 1); f.pole(); f.ts(size=.7); f.j(T(.1, .75) @ S(1.8))
f = F('鉞', 'まさかり', 2, '16枚を扇に広げた重い半月刃。背に鉤、頭に穂。')
f.b(16, 4.4, 2.0, T(.95, -1.0) @ R(-26), sori=52, tip='none', taper=1, back=.62, wf=lambda t: .62+.38*(2*t-1)**2, slots=(.2, .8, 3), th=.13)
f.b(4, 2, .42, T(0, 1.0), tip='ken', dbl=1, back=.5, tl=1.2); f.b(4, 1.9, .5, T(-.1, .7) @ R(80) @ FL, sori=-50, tl=1.2)
f.h1 = (I, .3); f.pole(); f.ts(size=.6); f.j(T(.55, .15) @ S(1.3), T(.55, 1.35) @ S(1.3), T(0, .75) @ S(1.5))
f = F('方天戟', 'ほうてんげき', 2, '穂の脇に三日月の刃を添えた戟。')
f.b(10, 4.2, .56, tip='ken', tl=1.8, dbl=1, back=.5)
f.b(14, 4.2, .8, T(.95, -1.15) @ R(-54), sori=108, tip='moon', taper=1, back=.5)
f.pole(); f.ts(size=.6); f.j(T(0, .75) @ S(1.4)); f.poles[3] = T(0, .75) @ R(-90) @ S(.95)
f = F('刺股', 'さすまた', 2, '刃を外へ向けた二股。首や腕を挟んで押さえる。')
for s_ in (1, -1): f.b(12, 4.4, .46, T(s_*.05, .5) @ (R(-95) if s_ > 0 else R(95) @ FL), sori=118, kf=lambda t: ss(0, .8, t), tl=1)
f.pole(); f.ts(size=.6); f.j(T(0, .55) @ S(1.5))
f = F('長巻', 'ながまき', 2, '二つの柄を縦に継ぎ、刀身と柄をほぼ同じ長さに揃える。')
f.b(24, 6, .7, sori=20, spur=.3, notch=1); f.h2 = (T(0, -2.62), 0); f.poles = [T(0, -5.15-.8*(i+1)) for i in range(4)]; f.ts(size=.85)
f = F('両薙刀', 'りょうなぎなた', 2, '長柄の両端に刃を分け、中央を持って回す。')
f.b(12, 3.9, .72, T(0, 5.4), sori=30, spur=.2, taper=1); f.b(12, 3.9, .72, R(180) @ T(0, 5.4), sori=30, spur=.2, taper=1)
f.h1 = (T(0, 5.4), 0); f.h2 = (R(180) @ T(0, 5.4), 0); f.poles = [T(0, -3.1+1.55*i) for i in range(4)]; f.ts(T(0, 5.4), .6)

# ── 四 絡繰 ─────────────────────────────────
f = F('蛇腹剣', 'じゃばらけん', 3, '24枚を鋼線一本で繋いだまま解く。鞭のようにうねる。')
f.b(24, 14, .62, sori=78, kf=lambda t: sin(t*2.6*pi)*(.55+.6*t), gap=.32, taper=.7)
def path(L, sori, kf, n=40):
    p = Vector((0, 0, 0)); out = [p.copy()]
    for i in range(n):
        a = radians(sori*kf((i+.5)/n)); p = p+Vector((-sin(a), cos(a), 0))*L/n; out.append(p.copy())
    return out
f.wire = path(14, 78, lambda t: sin(t*2.6*pi)*(.55+.6*t))[:-1]
f = F('鋸刀', 'のこぎりがたな', 3, '各プレートを傾けて刃を歯に変える。引いて裂く。')
f.b(24, 7.4, .84, sori=7, serr=(.3, 24), tip='kama', tl=1, taper=.9, slots=(.06, .6, 5), ham=(0, 1), th=.09)
f = F('鎖鎌', 'くさりがま', 3, '片手に鎌、鋼線の先に棘の分銅。')
f.b(14, 4, .62, T(.2, .7) @ R(84) @ FL, sori=-66, tl=2, spur=0); C_ = Vector((3.6, .2, 0))
from mathutils import Quaternion
for i in range(10):
    z = 1-2*(i+.5)/10; a = i*2.39996; r_ = sqrt(1-z*z); d_ = Vector((r_*cos(a), r_*sin(a), z))
    f.b(1, 1.0, .46, Matrix.Translation(C_) @ Vector((0, 1, 0)).rotation_difference(d_).to_matrix().to_4x4() @ T(0, .1), tip='ken', tl=.9, dbl=1, back=.5, th=.1)
f.h1 = (I, .6); f.ts(size=.5); f.j(T(.05, .7) @ S(1.5), Matrix.Translation(C_) @ S(1.6), Matrix.Translation(C_) @ RY(90) @ S(1.6))
f.wire = [Vector((0, -2.7, 0)), Vector((.6, -4.0, .2)), Vector((1.9, -3.9, -.2)), Vector((2.1, -2.3, .2)), Vector((3.2, -2.2, 0)), Vector((3.4, -.9, 0)), C_]
f = F('大弓', 'おおゆみ', 3, '刃を上下の弓幹に分け、鋼線を弦に張る。伸縮柄が矢になる。')
kb = lambda t: ss(0, .75, t)-1.25*ss(.72, 1, t)
f.b(12, 5.6, .5, T(0, .5) @ R(-8), sori=62, kf=kb, tl=.9, taper=.6); f.b(12, 5.6, .5, T(0, -.5) @ R(188) @ FL, sori=62, kf=kb, tl=.9, taper=.6)
f.h1 = (T(0, 1.25) @ S(.95), 0); f.ts(T(0, 1.25), .5)
def endp(M, L, sori, kf): return M @ path(L, sori, kf)[-3]
u_, d_ = endp(T(0, .5) @ R(-8), 5.6, 62, kb), endp(T(0, -.5) @ R(188) @ FL, 5.6, 62, kb)
f.wire = [u_, (u_+Vector((-4.6, 0, 0)))/2+Vector((0, 0, 0)), Vector((-4.6, 0, 0)), (d_+Vector((-4.6, 0, 0)))/2, d_]
f.poles = [T(-4.6+1.55*i, 0, .3) @ R(-90) @ S(.99) for i in range(4)]; f.j(T(1.7, 0, .3) @ S(1.1))
f = F('弩', 'いしゆみ', 3, '横に張った刃の弓と、銃床に組み替えた柄。')
for s_ in (1, -1): f.b(8, 3.6, .46, T(s_*.15, 2.2) @ (R(-68) if s_ > 0 else R(68) @ FL), sori=-46, tl=.9, taper=.6)
f.b(8, 4.4, .34, T(0, .2, .32), tip='ken', dbl=1, back=.5, tl=.7)
f.poles = [T(.16*(1 if i % 2 else -1), .1+1.5*(i//2)) for i in range(4)]; f.h1 = (T(0, 0, -.1), .6); f.h2 = (T(0, .9, -.35) @ RX(68) @ S(.8), 0); f.ts(T(0, 2.2), .55)
u_ = T(.15, 2.2) @ R(-68) @ path(3.6, -46, lambda t: t)[-3]; f.wire = [u_, Vector((u_.x*.5, (u_.y+.3)/2, .16)), Vector((0, .3, .3)), Vector((-u_.x*.5, (u_.y+.3)/2, .16)), Vector((-u_.x, u_.y, 0))]
f.j(T(0, 2.2) @ S(1.6))
f = F('銃刀', 'じゅうとう', 3, '伸縮柄を銃身に、第二の柄を銃床に使う。刃は銃身の下に走る。')
f.b(24, 7.4, .72, T(.55, .7), sori=2, spur=.3, tl=1.6, slots=(.05, .4, 3))
f.poles = [T(-.02, .6+1.5*i) for i in range(4)]; f.h1 = (T(.05, .3) @ R(52), 1); f.h2 = (T(-.15, -.1), 0); f.ts(T(0, 6.3), .4); f.j(T(0, .7) @ S(1.5), T(.25, 2.4), T(.25, 4))
f = F('鉄扇', 'てっせん', 3, '十二枚の骨を要で束ねた扇。閉じれば刀、開けば盾。')
for i in range(12): f.b(2, 5, .98, T(0, 0, (i-5.5)*.045) @ R(70-i*12.7) @ T(0, .5), tip='kama', tl=.45, taper=2.2, wf=lambda t: .5, back=.5, th=.022, ham=(.03, 1.5), slots=(.45, .8, 1))
f.j(T(0, .1) @ S(2.2)); f.ts(size=.45)
f = F('旋棍', 'とんふぁー', 3, '腕に沿わせる二本一組。柄は刃と直角に立つ。')
for s_ in (1, -1):
    M = T(s_*2.9, -2.6) @ (I if s_ > 0 else FL); f.b(12, 6.6, .64, M, sori=5, tl=1.4, back=.45, slots=(.35, .7, 2))
    G_ = M @ T(-.35, 4.6) @ R(-90)
    if s_ > 0: f.h1 = (G_ @ S(.72), 0); f.ts(G_, .45)
    else: f.h2 = (G_ @ S(.72), 0)
f.j(T(2.9, 2) @ S(1.4), T(-2.9, 2) @ S(1.4))
f = F('鉤爪', 'かぎづめ', 3, '柄を横に握り、拳の先に四本の爪を並べる。')
for i in range(4): f.b(6, 4.3-abs(i-1.4)*.35, .44, T((i-1.5)*.68, .35) @ R(-(i-1.5)*5) @ RY(-68), sori=38, tl=1.6, th=.08, kf=lambda t: t**1.4)
f.h1 = (T(1.55, 0) @ R(-90), 0); f.ts(T(0, .35) , .8, .35); f.j(*[T((i-1.5)*.68, .35) @ S(1.2) for i in range(4)])
f = F('大盾', 'おおだて', 3, '24枚を面に敷き詰める。守りの相でも縁は刃のまま。')
for i in range(8):
    x = (i-3.5); h = 7.6-abs(x)**1.7*.34
    f.b(3, h, .66, T(x*.6, -3.9+abs(x)**1.6*.42, -abs(x)**1.8*.055) @ (RY(x*7) if x > 0 else RY(x*7) @ FL), tip='kama', tl=.55, taper=1, back=.45, th=.07, slots=(.3, .7, 1), ham=(.02, .8))
f.h1 = (T(0, .9, -.5) @ S(.9), 0); f.ts(T(0, 0, .16) @ RX(90), 1.5, .1); f.j(*[T(.95*cos(i*pi/4+.39)*1.25, .95*sin(i*pi/4+.39)*1.25, .12) for i in range(8)])
f = F('風車', 'ふうしゃ', 3, '弧を描く四枚刃の大手裏剣。中央の輪を掴んで投げる。')
for i in range(4): f.b(6, 4.6, 1.15, R(90*i+45) @ T(-.2, .75), sori=58, tip='kis', tl=2.6, taper=.9, back=.45, slots=(.08, .4, 1), th=.09)
f.h1 = (T(0, .55) @ S(.42), 0); f.h2 = (R(180) @ T(0, .55) @ S(.42), 0); f.ts(RX(90), 1.3, .12); f.j(*[R(90*i+45) @ T(0, 1.0) @ S(1.2) for i in range(4)])
f = F('円月輪', 'えんげつりん', 3, '切先が鍔元に噛みつき、刀身が輪に閉じる。')
f.b(24, 2*pi*2.9, .74, T(2.9, 0), sori=360, tip='none', taper=1, slots=(0, 1, 12), th=.09); f.h1 = (T(0, 1.25) @ S(1), 0); f.h2 = (T(0, -1.3) @ S(.5), 0)
f.poles = [T(0, 1.2), R(180) @ T(0, 1.2), STOW, STOW]; f.ts(T(0, 1.25), .5); f.j(*[R(45*i) @ T(2.6, 0) @ S(.9) for i in range(8)])

# ── 五 異形 ─────────────────────────────────
f = F('大槌', 'おおづち', 4, '刃を内へ畳んで背を外に出し、八角の槌頭を組む。')
for i in range(8):
    M = T(0, 1.5) @ RX(45*i) @ T(-1.9, 0, 1.02) @ R(-90) @ RY(0); f.b(3, 3.8, .86, M, tip='none', taper=1, back=.5, dbl=0, th=.13, slots=(.15, .85, 2), ham=(0, 1))
f.pole(y0=-2.45); f.ts(T(0, 1.5) @ R(90), 1.15, .05); f.h1 = (T(0, .2), 0); f.j(T(1.75, 1.5) @ RY(90) @ S(3.2), T(-1.75, 1.5) @ RY(90) @ S(3.2))
f = F('螺旋錐', 'らせんきり', 4, '四条の刃が円錐に巻き付く。回して穿つ。')
def helix(k):
    def pf(t):
        a = 2*pi*(1.35*t+k/4); r_ = 1.25*(1-t)**.85+.02; y = .5+5.4*t
        p = Vector((r_*cos(a), y, r_*sin(a))); o = Vector((cos(a), .25, sin(a))).normalized()
        tn = Vector((-sin(a)*r_*8.5, 5.4, cos(a)*r_*8.5)).normalized(); o = (o-tn*o.dot(tn)).normalized(); n = o.cross(tn)
        return Matrix.Translation(p) @ Matrix((o, tn, n)).transposed().to_4x4()
    return pf
for k in range(4): f.b(6, 7, .95, pf=helix(k), tip='none', taper=.12, back=.5, th=.08, ham=(.03, 1))
f.poles = [T(0, .3+.95*i) @ S(1.0) for i in range(4)]; f.ts(T(0, .4), 1.45, .1)
f = F('唐傘', 'からかさ', 4, '十二本の骨刃を放射に開く。回せば雨も矢も弾く。')
for i in range(12): f.b(2, 4.3, 1.5, T(0, 3.4) @ RY(30*i) @ RX(114) @ T(0, .15), pf=(lambda t: T(0, 4.3*t, .55*t*t) @ RX(14*t)), tip='ken', tl=.7, taper=1, wf=lambda t: .25+1.35*t, back=.5, th=.035, ham=(.02, 1), dbl=1)
f.h1 = (T(0, -2.2), 0); f.poles = [T(0, -2.3+1.45*i) for i in range(4)]; f.ts(T(0, 3.3), .7); f.j(T(0, 3.5) @ RX(90) @ S(1.5))
f = F('大筒', 'おおづつ', 4, '刃を砲身に束ね、砲口で花弁のように反らせる。')
for i in range(8): f.b(3, 5.6, .62, RY(45*i) @ T(0, .5), pf=(lambda t: T(0, 5.6*t, .62+.9*ss(.72, 1.05, t)) @ RX(26*ss(.72, 1, t))), tip='kis', tl=.9, taper=1.1, back=.5, th=.07, slots=(.1, .6, 2))
f.poles = [RY(90*i) @ T(.19, .4) @ Matrix.Diagonal((1, 3.2, 1, 1)) for i in range(4)]; f.h1 = (T(0, .1), .3); f.h2 = (T(0, 2.4, -.7) @ RX(62) @ S(.8), 0); f.ts(T(0, .5), 1.05); 
f = F('天翼', 'てんよく', 4, '左右十二枚ずつの羽。柄を背に、一対の翼となる。')
for s_ in (1, -1):
    for i in range(12):
        u = i/11; p = T(s_*(.35+2.7*u**.8), .5+2.3*sin(u*1.9), i*.05-.3)
        f.b(1, 2.0+3.2*sin(.35+u*2.0), .62, p @ (R(-(172-u*118)) if s_ > 0 else R(172-u*118) @ FL), sori=16, tl=1.5, th=.045, taper=.8)
f.h1 = (T(0, .7), 1); f.ts(T(0, .5) @ RX(90), .9, .15); f.j(*[T(s_*(.35+2.7*u**.8), .5+2.3*sin(u*1.9), .32) for s_ in (1, -1) for u in (.1, .4, .7, 1)])
f = F('千刃', 'せんじん', 4, '全ての刃を解き放つ。24の小太刀が柄の周りを巡る。')
for i in range(24):
    k = i % 3; a = i//3*45+k*15; rr = (2.3, 3.4, 4.5)[k]
    f.b(1, 1.9, .42, T(0, .6) @ RX((18, -14, 24)[k]) @ RY(a) @ T(rr, (k-1)*1.6-.9) @ R(-(8, 0, -8)[k]), sori=9, tl=.8, th=.055, spur=.3)
f.ts(size=1.2, spread=.35, tilt=20); f.h1 = (I, 1)
f = F('彼岸花', 'ひがんばな', 4, '刃が花弁となって反り返り、鋼線が蕊を描く。')
for i in range(12):
    q = i % 2
    f.b(2, 4.6-q*1.1, .8, T(0, 2.4) @ RY(30*i) @ RX(24+q*22), pf=(lambda t, l=4.6-q*1.1, c=150-q*20: Matrix.Translation(Vector((0, l*sin(radians(c)*t)/radians(c), l*(1-cos(radians(c)*t))/radians(c)))) @ RX(c*t)), tip='leaf', taper=1, back=.5, dbl=1, th=.05)
f.poles = [T(0, 2.5-1.25*(i+1)) for i in range(4)]; f.h1 = (T(0, -1.6), 0); f.ts(T(0, 2.3), .8, .05, 35)
f.wire = [v for i in range(9) for v in (Vector((0, 2.5, 0)), Vector((1.1*cos(i*.698), 4.2, 1.1*sin(i*.698))), Vector((2.0*cos(i*.698+.12), 5.3, 2.0*sin(i*.698+.12))), Vector((1.1*cos(i*.698+.2), 4.2, 1.1*sin(i*.698+.2))))]+[Vector((0, 2.5, 0))]
f = F('龍神', 'りゅうじん', 4, '最後の相。刃を鱗として連ね、柄を顎とした龍が立ち昇る。')
def dragon(t):
    def c(t):
        a = 2*pi*1.45*t+.4; return Vector(((2.9-1.2*t)*sin(a), 9.2*t-4.6, 1.3*cos(a)))
    p = c(t); tn = (c(t+.004)-c(t-.004)).normalized(); o = tn.cross(Vector((-.2, 0, 1))).normalized()
    return Matrix.Translation(p) @ Matrix((o, tn, o.cross(tn))).transposed().to_4x4()
f.b(18, 17, 1.35, pf=dragon, tip='none', serr=(.4, 24), taper=1, wf=lambda t: .1+.95*sin(pi*(.05+.78*t))**.8, back=.45, gap=.06, th=.2, ham=(0, 1))
HD = dragon(1.0) @ T(0, .1)
f.h1 = (HD @ T(-.3, 2.5) @ R(9) @ S(.95), 1); f.h2 = (HD @ T(.62, 2.3) @ R(-16) @ FL @ S(.8), 1)
for s_, l, a in ((1, 2.4, 150), (-1, 2.4, 150), (1, 1.5, 120), (-1, 1.5, 120), (1, 1.2, 60), (-1, 1.2, 60)):
    f.b(1, l, .34, HD @ T(-.3, 1.1, s_*.2) @ RX(s_*28) @ R(a), sori=-34, tl=l*.7, th=.06)
f.ts(HD @ T(0, .3), .95, .1, -30); f.j(HD @ T(.1, .75) @ S(2))
f.wire = [HD @ Vector(v) for v in ((2.6, .4, 1.6), (2.4, 2.4, 1.2), (1.2, 3.6, .4), (.3, 3.2, 0), (-.6, 4.2, -.4), (-2.0, 3.9, -1.2), (-2.4, 2.2, -1.6))]

for f in FORMS:                         # 収納位置を柄1に追従させる
    H = f.h1[0]
    f.poles = [H @ STOW if p is STOW else p for p in f.poles]; f.joints = [H @ STOWJ if p is STOWJ else p for p in f.joints]
    if f.h2[0] is STOW: f.h2 = (H @ STOW, 0)
assert len(FORMS) == 50, len(FORMS)
for f in FORMS: assert len(f.plates) == NP, (f.name, len(f.plates))
