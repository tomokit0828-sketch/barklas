"""天井から吊る監視カメラ (CHILLBOT)。素材は利用者提供なのでリポジトリには含めない
   (環境変数 CAM に .blend。glTF を直に読むと先行する素材の設定ノードと衝突するので
    tools で一度 .blend に焼いてから使う)。

  素材は既に実寸 (筐体 200 x 180 x 230 mm、天井フランジ 120 mm 角) なので倍率はかけない。
  素材に紛れている Icosphere (2 m の球) は下絵なので読み飛ばす。
  吊り高さは床上 3.0 m (作業の邪魔にならず、床面を見下ろせる高さ) で揃え、
  真上の天井・梁・ケーブルラックまで吊り管で繋ぐ。
  形状データは一つを共有し、空オブジェクトのインスタンスで各所に散らす。"""
import os,math,bpy
from mathutils import Matrix,Vector
from hydra import *
from stations import smats
SCALE=1.
def _load():
    path=os.environ.get('CAM')
    if not path or not os.path.exists(path): return None
    with bpy.data.libraries.load(path,link=False) as (a,b):
        b.collections=[c for c in a.collections if c=='Cam']
    return b.collections[0] if b.collections else None
def _zrange(c):
    """場面に繋いでいないコレクションは依存グラフが評価しないので、
       一時的に繋いで座標を確定させてから高さを測る"""
    sc=bpy.context.scene.collection; sc.children.link(c); bpy.context.view_layer.update()
    ob=[o for o in c.all_objects if o.type=='MESH']
    z=[(o.matrix_world@Vector(q)).z for o in ob for q in o.bound_box]
    sc.children.unlink(c)
    return min(z),max(z)
def ceiling_at(x,y,zmax=4.6):
    """(x,y) の真上で最初にぶつかる面 (天井・梁・ケーブルラック・ダクト) の高さ。
       始点が何かの中に入っていると手前の面を拾うので、高さを変えて試す"""
    dg=bpy.context.evaluated_depsgraph_get()
    for z0 in (2.45,3.0,3.6):
        ok,loc,_,_,ob,_=bpy.context.scene.ray_cast(dg,Vector((x,y,z0)),Vector((0,0,1)))
        if ok and loc.z>max(z0,2.3): return loc.z,(ob.name if ob else '')
    return zmax,''

def drops(coll,P,name='Cam_drops'):
    """吊り管。筐体の上端から、真上の天井・梁までを繋ぐ"""
    p=Part(name,coll); smats()
    for x,y,z0,z1 in P:
        p.add(cyl(12,z0*1000,z1*1000,16,1),'st_gal',T(x*1000,y*1000,0))
        p.add(cyl(34,z1*1000-16,z1*1000,16,2),'st_gal',T(x*1000,y*1000,0))
        p.add(cyl(26,z0*1000,z0*1000+10,16,1),'st_gal',T(x*1000,y*1000,0))
    p.done(); return p
def install(coll,spots,name='Cam_bot',hang=3.0):
    H=[ceiling_at(x,y) for x,y,_ in spots]                  # 先に取付面を測る (素材を読み込む前)
    c=_load()
    if c is None: return None
    for o in list(c.all_objects):
        if o.name.startswith('Icosphere'): c.objects.unlink(o); bpy.data.objects.remove(o)
    if SCALE!=1.:
        for o in c.all_objects:
            if o.parent is None: o.matrix_basis=Matrix.Scale(SCALE,4)@o.matrix_basis
    _,zmax=_zrange(c)
    g=bpy.data.collections.new('Cam_bots'); coll.children.link(g)   # 元データは場面に繋がない (lamp.py 参照)
    out=[]; P=[]
    for i,(x,y,rot) in enumerate(spots):
        z,on=H[i]
        e=bpy.data.objects.new(f'{name}_{i+1}',None)
        e.instance_type='COLLECTION'; e.instance_collection=c
        e.matrix_world=Matrix.Translation((x,y,hang-zmax))@Matrix.Rotation(math.radians(rot),4,'Z')
        g.objects.link(e); P.append((x,y,hang-.01,min(z,4.65))); out.append((e.name,round(x,2),round(y,2),round(z,2),on))
    drops(coll,P)
    return out
