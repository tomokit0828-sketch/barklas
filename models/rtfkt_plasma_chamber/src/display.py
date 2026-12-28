"""利用者から渡された二つの素材を据える。どちらもリポジトリには含めない
   (環境変数 DRAGON / SYRINGE に .blend)。撮影用の Studio コレクションは読み込まない。

  ドラゴン — 2.46 x 1.49 x 1.70 m、81 万ポリゴンの立体。展示物ではなく研究対象として扱い、
    非接触三次元計測ステーション SC-1 (scan.py) の回転台に載せる。
  注射器 — 素材は 1 単位 = 1 cm で作られている (筒の外径 12.6 mm、針 53.7 mm、全長 206 mm)。
    0.01 倍して実寸にし、各台の天板に置く。置き場所は真上から光線を落として天板を探す。"""
import os,math,bpy
from mathutils import Matrix,Vector
from hydra import *
from stations import U,lbl,smats
from lamp import top_at
def _load(env,coll_name):
    path=os.environ.get(env)
    if not path or not os.path.exists(path): return None
    with bpy.data.libraries.load(path,link=False) as (a,b):
        b.collections=[c for c in a.collections if c==coll_name]
    return b.collections[0] if b.collections else None
def _zrange(c):
    """場面に繋いでいないコレクションは依存グラフが評価しないので、
       一時的に繋いで座標を確定させてから高さを測る"""
    sc=bpy.context.scene.collection; sc.children.link(c); bpy.context.view_layer.update()
    ob=[o for o in c.all_objects if o.type=='MESH']
    z=[(o.matrix_world@Vector(q)).z for o in ob for q in o.bound_box]
    sc.children.unlink(c)
    return min(z),max(z)
def plinth(coll,M,w=2800,d=1800,h=250,name='Display_plinth'):
    """展示台。縞鋼板の天板に角を落とした箱、四隅にアジャスタ"""
    p=Part(name,coll); smats()
    p.add(box(w,d,h-30,8),'st_d',M@T(0,0,(h-30)/2+30))
    p.add(box(w+60,d+60,26,6),'st_ss',M@T(0,0,h-13))
    p.add(box(w-120,d-120,30,4),'st_g',M@T(0,0,14))
    for x in(-w/2+120,w/2-120):
        for y in(-d/2+120,d/2-120): p.add(cyl(34,0,30,16,2),'st_al',M@T(x,y,0))
    for i in range(5): p.add(box(10,d-200,10,1),'st_al',M@T(-w/2+90+i*(w-180)/4,0,h-26))
    p.add(box(520,8,150,2),'st_blk',M@T(w/2-360,-d/2-4,h-120))
    lbl(p,'FLAME DRAGON',24,M@T(w/2-360,-d/2-9,h-95)); lbl(p,'SPECIMEN REF. FD-01',12,M@T(w/2-360,-d/2-9,h-125))
    logo(p,120,'logo_p',lambda u,v,hh:M@Vector((-w/2+320+u,-d/2-4-hh,h-110+v)),0,1)
    p.done(); return p
def dragon(coll,at=(-2.31,-4.05),deg=10.,name='Flame_dragon'):
    """計測ステーションの回転台に据える。底面が回転台の天端 (300 mm) に合うよう高さを合わせる"""
    import scan as _SC; _SC.station(coll,T(at[0]*1000,at[1]*1000,0)@R(deg))
    c=_load('DRAGON','FlameDragon')
    if c is None: return None
    g=bpy.data.collections.new('Dragon'); coll.children.link(g); g.children.link(c)
    objs=[o for o in c.all_objects]; S=set(objs)
    M=Matrix.Translation((at[0],at[1],0))@Matrix.Rotation(math.radians(deg),4,'Z')
    for o in objs:
        if o.parent not in S: o.matrix_basis=M@o.matrix_basis
    bpy.context.view_layer.update()
    z=min((o.matrix_world@Vector(q)).z for o in objs if o.type=='MESH' for q in o.bound_box)
    for o in objs:
        if o.parent not in S: o.matrix_basis=Matrix.Translation((0,0,.30-z))@o.matrix_basis
    bpy.context.view_layer.update()
    return g
def syringes(coll,spots,name='Syringe'):
    """各台の天板に置く。形状データは一つを共有し、空オブジェクトのインスタンスで散らす"""
    H=[top_at(x,y) for x,y,_ in spots]                       # 先に天板を測る (素材を読み込む前)
    c=_load('SYRINGE','Syringe')
    if c is None: return None
    objs=[o for o in c.all_objects]; S=set(objs)             # 1 単位 = 1 cm なので実寸に直す
    for o in objs:                                           # 親が一緒に来ないものだけ動かす
        if o.parent not in S: o.matrix_basis=Matrix.Scale(.01,4)@o.matrix_basis
    zmin,_=_zrange(c)
    g=bpy.data.collections.new('Syringes'); coll.children.link(g)   # 元データは場面に繋がない (lamp.py 参照)
    out=[]
    for i,(x,y,rot) in enumerate(spots):
        z,on=H[i]
        if z<.05: continue
        e=bpy.data.objects.new(f'{name}_{i+1}',None)
        e.instance_type='COLLECTION'; e.instance_collection=c
        e.matrix_world=Matrix.Translation((x,y,z-zmin))@Matrix.Rotation(math.radians(rot),4,'Z')
        g.objects.link(e); out.append((e.name,round(x,2),round(y,2),round(z,3),on))
    return out
