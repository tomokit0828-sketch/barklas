"""関節の値から全部品の位置を求める（順運動学）。変形は 解錠して浮かす → 回す → 噛み合わせる の順。
拡大縮小は一切使わない。"""
from forms import *
from mathutils import Quaternion
from math import atan2
UP, DN = .16, .84
S5 = lambda x: 0 if x <= 0 else 1 if x >= 1 else x*x*x*(x*(6*x-15)+10)
def swing(x):                                   # 慣性で振れ、掛け金に当たって僅かに跳ねる
    if x <= 0: return 0
    if x >= 1: return 1
    if x < .75: return S5(x/.75)
    q = (x-.75)/.25; return 1+.02*sin(q*2*pi)*(1-q)
mix = lambda a, b, e: a+(b-a)*e
DEG = lambda q: degrees(2*atan2(q.z, q.w))

PARTS = []                                      # (名前, メッシュ, 親の番号)
def P_(n, g, par): PARTS.append((n, g, par)); return len(PARTS)-1
H1 = P_('柄・表', 'half1', -1); H2 = P_('柄・裏', 'half2', H1)
CL = [P_(f'鉤{"表裏"[h]}{"左右"[k]}', 'claw', (H1, H2)[h]) for h in (0, 1) for k in (0, 1)]
LE = [P_(f'引金{"表裏"[h]}', 'lever', (H1, H2)[h]) for h in (0, 1)]
PE = [P_(f'鍔{i+1}', 'tsuba', H1 if i in (1, 2) else H2) for i in range(4)]
TU = []
for i in range(4): TU.append(P_(f'伸縮筒{i+1}', f'tube{i+1}', TU[-1] if i else H1))
SH, FA = [], []
for h in (0, 1):
    c = []
    for i in range(8): c.append(P_(f'刃{"表裏"[h]}{i+1}', 'tip' if i == 7 else 'shell', c[-1] if c else (H1, H2)[h]))
    SH.append(c); FA.append([P_(f'牙{"表裏"[h]}{k+1}', 'fang', c[i]) for k, i in enumerate(FI)])

for f in FORMS: l, q, _ = f.h1.decompose(); f.r1 = (l, q)
turn = lambda a, b, e: a+((b-a+180) % 360-180)*e   # 近い側へ回す

def state(a, b, u):
    """形態 a から b への途中 u の、親から見た (位置, 回転) を全部品分返す"""
    a, b = FORMS[a], FORMS[b]; w = S5(u/UP) if u < .5 else 1-S5((u-DN)/(1-DN))
    lo, hi = UP, DN; e = lambda s, d=.42: swing(((u-lo)/(hi-lo)-s*(1-d))/d); g = e(.25, .6)
    out = [None]*len(PARTS); Qz = lambda d: Quaternion((0, 0, 1), radians(d))
    out[H1] = (a.r1[0].lerp(b.r1[0], g), a.r1[1].slerp(b.r1[1], min(1, g)))
    I_ = lambda M: M == I
    c = b.piv if I_(a.h2) or not I_(b.h2) else a.piv
    qa, qb = a.h2.to_quaternion(), b.h2.to_quaternion(); da = DEG(qa); q = Qz(da+((DEG(qb)-da+180) % 360-180)*g)
    p = (a.h2 @ c).lerp(b.h2 @ c, g); out[H2] = (p-q @ c, q)
    cl, ts = mix(a.claw, b.claw, e(.6)), mix(a.tsuba, b.tsuba, e(.1)); tb = mix(a.tube, b.tube, S5((u-lo)/(hi-lo)))
    for h in (0, 1):
        z = .27 if h == 0 else -.27
        out[CL[h*2]] = (Vector((.3, .1, z)), Qz(4+38*cl)); out[CL[h*2+1]] = (Vector((-.3, .1, z)), Quaternion((0, 1, 0), pi) @ Qz(-34+60*cl))
        out[LE[h]] = (Vector((-.34, .66, z)), Qz(14+30*cl))
    for i in range(4):
        q = Quaternion((0, 1, 0), radians(90*i+45)); out[PE[i]] = (q @ Vector((.38, 0, 0))+Vector((0, -.05, 0)), q @ Qz(ts))
    for i in range(4): out[TU[i]] = (Vector((0, -tb, 0)), Quaternion())
    for h in (0, 1):
        A, B = a.ch[h], b.ch[h]; sg = 1-2*h; near_ = A if u < .5 else B
        flip = A['ro'] != B['ro']; v = (u-lo)/(hi-lo)
        ro = mix(A['ro'], B['ro'], S5((v-.4)/.2)); half = (1-cos(radians(ro)))/2
        lift = lambda x, sp: sg*LV*mix(x, sp, w)                 # 変形中は全部品が別々の層に浮く
        o = [lift(near_['o'][i], 2 if i == 0 else 3+i) for i in range(8)]; fo = [lift(near_['fo'][k], 1 if k == 0 else k) for k in range(4)]
        c = lift(near_['c'], mix(6, 9, half)); push = sg*.9*S5((v-.28)/.12)*(1-S5((v-.6)/.12)) if flip else 0
        sa, sb = (a.sa, b.sa) if h == 0 else (a.sb, b.sb); sl = [mix(x, y, e(.15, .6)) for x, y in zip(sa, sb)]
        def joint(p, q, i):                      # 反転する列は、まっすぐ伸ばす → 反転 → 曲げる
            if not flip: return turn(p, q, e(i/7))
            return turn(p, 0, swing((v-.1*i/7)/.3)) if v < .5 else turn(0, q, swing((v-.6-.1*i/7)/.3))
        for i in range(8):
            q = Qz(joint(A['th'][i], B['th'][i], i) if i > 1 else turn(A['th'][i], B['th'][i], e(i/7)))
            if i == 1: q = q @ Quaternion((0, 1, 0), radians(ro))
            base = Vector((0, STEP, 0)) if i else PIN+Vector((*sl, 0))
            out[SH[h][i]] = (base+Vector((0, 0, o[0] if i == 0 else c-o[0]+push if i == 1 else o[i]-o[i-1])), q)
        for k, i in enumerate(FI): out[FA[h][k]] = (Vector((0, FP, fo[k]-o[i])), Qz(joint(A['fa'][k], B['fa'][k], i)))
    return out
def world(loc):
    W = []
    for (n, g, p), (l, q) in zip(PARTS, loc):
        M = Matrix.Translation(l) @ q.to_matrix().to_4x4(); W.append(W[p] @ M if p >= 0 else M)
    return W
def wire(k):                                    # 鋼線の通り道
    f = FORMS[k]
    if not f.wire: return None
    if isinstance(f.wire, str):
        W = world(state(k, k, 1)); t = [W[SH[h][7]] @ Vector((-.1, 1.25, 0)) for h in (0, 1)]
        m = W[H1] @ (Vector((-2.2, -2.95, 0)) if f.wire == 'bow' else Vector((0, -.9, .42)))
        return [t[0], (t[0]+m)/2, m, (t[1]+m)/2, t[1]]
    return [f.h1 @ p for p in [POM]+[Vector(p) for p in f.wire[1:-1]]+[f.h2 @ POM]]

def boxes():                                    # 干渉検査用の箱（部品番号, 中心, 半径）
    B = []
    for h in (0, 1):
        for i in range(8): B.append((SH[h][i], Vector((.06, STEP/2 if i < 7 else .5, 0)), (.29, STEP/2-.05 if i < 7 else .45, .013)))
        for k in range(4): B.append((FA[h][k], Vector((0, .6, 0)), (.13, .62, .013)))
    return B
def obb(A, B):
    (ca, Ra, ea), (cb, Rb, eb) = A, B; t = cb-ca
    if t.length_squared > (sum(x*x for x in ea)**.5+sum(x*x for x in eb)**.5)**2: return False
    X = [Ra.col[i] for i in range(3)]; Y = [Rb.col[i] for i in range(3)]
    for L in X+Y+[x.cross(y) for x in X for y in Y]:
        if L.length_squared < 1e-8: continue
        if abs(t.dot(L)) > sum(abs(X[i].dot(L))*ea[i]+abs(Y[i].dot(L))*eb[i] for i in range(3)): return False
    return True
def collide(a, b, u):
    W = world(state(a, b, u)); B = [(W[i] @ c, W[i].to_3x3(), e, i) for i, c, e in boxes()]
    return [(PARTS[B[i][3]][0], PARTS[B[j][3]][0]) for i in range(len(B)) for j in range(i) if obb(B[i][:3], B[j][:3])]
if __name__ == '__main__':                      # python3 motion.py 開始 終了 [rand]: 干渉検査
    import sys, random
    k0, k1 = map(int, sys.argv[1:3]); rnd = random.Random(k0); tot = bad = 0
    for k in range(k0, k1):
        for j in ([rnd.randrange(50) for _ in range(3)] if len(sys.argv) > 3 else [(k+1) % 50]):
            n = [len(collide(k, j, u/24)) for u in range(25)]; tot += 25; bad += sum(x > 0 for x in n)
            if any(n): print(k+1, FORMS[k].name, '→', FORMS[j].name, {u: x for u, x in enumerate(n) if x})
    print(f'{k0}-{k1}: {tot}姿勢中 {bad}姿勢で干渉')
