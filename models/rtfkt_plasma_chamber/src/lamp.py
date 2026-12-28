"""溶岩ランプ。素材は利用者提供なのでリポジトリには含めない (環境変数 LAMP に .glb)。

  一台 170 x 160 x 450 mm、約 70 万ポリゴン (蝋の塊 76 個と気泡 239 個)。
  そのまま複製すると数百万ポリゴンになるので、一度だけ読み込んで
  コレクションインスタンスとして各所に置く (形状データは一つを共有する)。
  配色は 6 系統が入っているが、ラボの色数を増やさないため Venom (紫) に統一する。
  置き場所は真上から光線を飛ばして天板を探し、その高さに合わせる。"""
import os,bpy,math,random
from mathutils import Vector,Matrix
VARIANT='Venom'
def _load():
    """配色を Venom にそろえて .blend に焼いたものを読む (tools/mklamp.py で作る)。
       glTF を直に読むと、先に読み込んだ素材の設定ノードと衝突して落ちる"""
    path=os.environ.get('LAMP')
    if not path or not os.path.exists(path): return None
    with bpy.data.libraries.load(path,link=False) as (a,b):
        b.collections=[c for c in a.collections if c=='Lamp']
    return b.collections[0] if b.collections else None
def top_at(x,y,z0=2.6):
    """(x,y) の真上から光線を落として、最初に当たった面の高さを返す"""
    dg=bpy.context.evaluated_depsgraph_get()
    ok,loc,_,_,ob,_=bpy.context.scene.ray_cast(dg,Vector((x,y,z0)),Vector((0,0,-1)))
    return (loc.z,ob.name if ob else '') if ok else (0.,'')
def install(coll,spots,name='Lava_lamp'):
    src=_load()
    if src is None: return None
    g=bpy.data.collections.new('Lamps'); coll.children.link(g)
    # 元データのコレクションは場面に繋がない。繋いだ上で hide_render を立てると
    # インスタンスまで描画されなくなる。繋がないままでもインスタンスからは参照できる
    bpy.context.view_layer.update()
    out=[]
    for i,(x,y,rot) in enumerate(spots):
        z,on=top_at(x,y)
        if z<.05: continue                                      # 天板が見つからない所には置かない
        e=bpy.data.objects.new(f'{name}_{i+1}',None)
        e.instance_type='COLLECTION'; e.instance_collection=src
        e.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(math.radians(rot),4,'Z')
        g.objects.link(e); out.append((f'{name}_{i+1}',round(x,2),round(y,2),round(z,3),on))
    return out
