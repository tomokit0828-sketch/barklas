"""干渉検査: python3 check.py seq|hub|rest|rand 分割番号 分割数 [途中の刻み数]
実際のメッシュどうしのめり込みの深さを測る（1mm を超えたら報告）。軸と軸受、歯車の軸、ピストンの筒と棒など、嵌まり合う設計の組は除く。
刃と牙どうしは層で分けてあるので、motion.py の箱による検査で見る。"""
import sys, itertools, random
from motion import *
from mathutils.bvhtree import BVHTree
BL = {'shell', 'tip', 'fang'}
def fits(i, j):                                 # 嵌まり合う設計の組
    a, b = PARTS[i], PARTS[j]; g = {a[1], b[1]}; joint = a[2] == j or b[2] == i
    if g <= BL: return True
    if joint and not g & (BL | {'carrier'}): return True          # 蝶番の軸と受け
    if g == {'half1', 'half2'}: return False
    if a[2] == b[2]:
        if g in ({'claw', 'rod'}, {'cylinder', 'rod'}): return True
        if g == {'claw', 'idler'}: return True                     # 鉤は同軸の歯車と一体
        if g == {'carrier', 'shell'}: return a[0].endswith('1') or b[0].endswith('1')   # 0番の軸
    return g <= {'tube1', 'tube2', 'tube3', 'tube4'} and joint
def load():
    G = {}
    for n, g, _ in PARTS:
        if g in G: continue
        m = bpy.data.objects[n].data; V = [v.co.copy() for v in m.vertices]; P = [tuple(f.vertices) for f in m.polygons]
        Q = V+[(V[e.vertices[0]]+V[e.vertices[1]])/2 for e in m.edges if (V[e.vertices[0]]-V[e.vertices[1]]).length > .06]+[f.center.copy() for f in m.polygons]
        G[g] = (BVHTree.FromPolygons(V, P), Q, Vector([min(v[i] for v in V) for i in range(3)]), Vector([max(v[i] for v in V) for i in range(3)]))
    return G
PAIRS = [(i, j) for i, j in itertools.combinations(range(len(PARTS)), 2) if not fits(i, j)]
def scan(G, a, b, u, eps=.01):
    W = world(state(a, b, u)); B = []; R = []
    for (n, g, _), M in zip(PARTS, W):
        lo, hi = G[g][2:]; c = M @ ((lo+hi)/2); h = (hi-lo)/2; r = M.to_3x3(); e = Vector([sum(abs(r[i][j])*h[j] for j in range(3)) for i in range(3)]); B.append((c-e, c+e))
    for i, j in PAIRS:
        if not all(B[i][0][x] < B[j][1][x] and B[j][0][x] < B[i][1][x] for x in range(3)): continue
        best = (0, None)
        for p, q in ((i, j), (j, i)):
            A, K = G[PARTS[p][1]], G[PARTS[q][1]]; M = W[q].inverted() @ W[p]; lo, hi = K[2:]
            for v in A[1]:
                v = M @ v
                if lo.x < v.x < hi.x and lo.y < v.y < hi.y and lo.z < v.z < hi.z:
                    l, n, _, d = K[0].find_nearest(v)
                    if d > max(best[0], eps) and (v-l).dot(n) < -.7*d: best = (d, W[H1].inverted() @ W[q] @ v)
        if best[1]: R.append((round(best[0]*100, 1), PARTS[i][0], PARTS[j][0], tuple(round(x, 2) for x in best[1])))
    return R
if __name__ == '__main__':
    mode, k, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); NU = int(sys.argv[4]) if len(sys.argv) > 4 else 16; rnd = random.Random(7); RND = [(rnd.randrange(N), rnd.randrange(N)) for _ in range(120)]
    bpy.ops.wm.open_mainfile(filepath=__file__.replace('check.py', 'katana_50.blend')); G = load()
    L = dict(rest=[(i, i) for i in range(N)], seq=[(i, (i+1) % N) for i in range(N)], hub=[p for i in range(1, N) for p in ((0, i), (i, 0))], rand=RND)[mode][k::n]; tot = bad = 0
    for a, b in L:
        H = {}
        for u in ([1] if a == b else [i/NU for i in range(1, NU)]):
            r = scan(G, a, b, u); tot += 1; bad += bool(r)
            for d, p, q, x in r:
                if d > H.get((p, q), (0,))[0]: H[p, q] = (d, round(u, 2), x)
        if H: print(f'{a+1}→{b+1} {FORMS[a].name}→{FORMS[b].name}', sorted(((*v, *k) for k, v in H.items()), reverse=True)[:5], flush=True)
    print(f'計 {mode} {k}/{n}: {tot}姿勢中 {bad}姿勢でめり込み')
