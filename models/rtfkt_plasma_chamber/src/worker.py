"""作業員。装具を着けた人物を三人、別々の作業の姿で置く。

  素材は 173 本の骨を持つが、付属の動作 (Idle / Walk / Controls / Deploy) は
  装具の部品と形状キーしか動かさず、体は立ったままだった。そこで骨を直に回して
  一人ずつ別の作業の姿を作る。骨組みは空の親に吊り、置き場所は親の側で与える。
  置き場所はいずれも機械の操作側で、通路と点検ロボットの経路を塞がない位置を選んである。

単位 m (読み込んだ素材のまま。背丈は兜の天で 1.64 m、空中線の先で 2.0 m)"""
import bpy,math,os
from mathutils import Vector,Matrix
SRC=os.path.join(os.environ.get('S','/tmp'),'assets','worker.blend')
SKIP=('Halo','Light','Glow','Bubble')                 # 発光板は背丈に数えない
POSE={
 'controls':{'abdomenUpper':(7,0,0),'chestLower':(4,0,0),'neckLower':(9,0,0),'neckUpper':(5,0,0),
             'lShldrBend':(-40,0,4),'lForearmBend':(-70,0,0),'lHand':(-12,0,0),
             'rShldrBend':(-42,0,-4),'rForearmBend':(-72,0,0),'rHand':(-14,0,0)},   # 盤を操作
 'walk':{'abdomenLower':(4,0,0),'chestUpper':(0,0,-3),'neckLower':(2,0,0),
         'lThighBend':(-22,0,0),'lShin':(10,0,0),'lFoot':(-8,0,0),
         'rThighBend':(16,0,0),'rShin':(34,0,0),'rFoot':(14,0,0),
         'lShldrBend':(18,0,4),'lForearmBend':(-18,0,0),
         'rShldrBend':(-22,0,-4),'rForearmBend':(-30,0,0)},                          # 歩く
 'deploy':{'abdomenUpper':(10,0,0),'chestLower':(5,0,0),'neckLower':(8,0,0),
           'lShldrBend':(-46,0,10),'lForearmBend':(-78,0,0),'lHand':(-10,0,0),
           'rShldrBend':(-44,0,-10),'rForearmBend':(-80,0,0),'rHand':(-10,0,0),
           'lThighBend':(-6,0,0),'rThighBend':(4,0,0)}}                              # 受け渡し
# 向き: 0 度で -Y (手前) を向く。+90 度で +X、-90 度で -X
SPOT=[(3.75,-1.60, 90,'controls'),                # 操作盤の前。盤を見ている
      (1.60,-2.05,-85,'walk'),                    # 通路を西へ歩く
      (-1.00,-2.15,-10,'deploy')]                 # 無菌室の前室の前。物を渡している
def _load():
    """Worker コレクションを複製して読み込む (個別に姿勢を変えるので実体化する)"""
    with bpy.data.libraries.load(SRC,link=False) as (src,dst): dst.collections=['Worker']
    c=dst.collections[0]; allo=list(c.all_objects)
    objs=[o for o in allo if 'Icosphere' not in o.name]               # 素材に紛れている球は捨てる
    for o in allo:
        for cc in list(o.users_collection): cc.objects.unlink(o)
    bpy.data.collections.remove(c)
    for o in allo:
        if 'Icosphere' in o.name: bpy.data.objects.remove(o)
    return objs
def _pose(arm,pose):
    """骨を直に回して姿勢を作る。

    素材の動作は骨をほとんど動かさない (歩行も待機も物体と形状キーだけ) ので、
    Daz 系の骨の名前に合わせて肩・肘・腰・首・脚を回し、作業の姿を自分で作る。
    回し方は実測で決めた。腹を +X で前に曲げ、肩と腿は -X で前に出る。"""
    arm.animation_data_clear()                                        # 素材に入っている動作は外す
    for n,(x,y,z) in POSE[pose].items():
        b=arm.pose.bones.get(n)
        if not b: continue
        b.rotation_mode='XYZ'; b.rotation_euler=(math.radians(x),math.radians(y),math.radians(z))
def _foot(objs,dg):
    z=1e9
    for o in objs:
        if o.type!='MESH' or any(k in o.name for k in SKIP): continue
        e=o.evaluated_get(dg)
        for q in e.bound_box: z=min(z,(e.matrix_world@Vector(q)).z)
    return z
def _clone(objs):
    """形と材質は共有したまま複製する。姿勢は物体ごとに持つので別々に付けられる"""
    m={o:o.copy() for o in objs}                                      # データは複製しない (記憶を三倍にしない)
    for o,n in m.items():
        if o.parent in m: n.parent=m[o.parent]; n.matrix_parent_inverse=o.matrix_parent_inverse.copy()
        for md in n.modifiers:
            if getattr(md,'object',None) in m: md.object=m[md.object]
        for c in n.constraints:
            if getattr(c,'target',None) in m: c.target=m[c.target]
        if n.type=='ARMATURE':
            for b in n.pose.bones:
                for c in b.constraints:
                    if getattr(c,'target',None) in m: c.target=m[c.target]
    return [m[o] for o in objs]
def install(coll,spots=None):
    """三人を置く。足元を床に合わせ、指定の向きに回す"""
    if not os.path.exists(SRC): print('worker: 素材なし'); return
    bpy.context.scene.frame_set(1)
    src=None
    for i,(x,y,deg,act) in enumerate(spots or SPOT):
        if src is None: objs=src=_load()
        else: objs=_clone(src)
        if not objs: continue
        S=set(objs)
        for o in objs: coll.objects.link(o)
        arm=next((o for o in objs if o.type=='ARMATURE'),None)
        if arm: _pose(arm,act)
        g=bpy.data.objects.new(f'Worker{i+1}',None); coll.objects.link(g)   # 吊り元の空
        for o in objs:
            if o.parent is None or o.parent not in S:
                o.parent=g; o.matrix_parent_inverse=Matrix()
        g.matrix_world=Matrix.Translation((x,y,0))@Matrix.Rotation(math.radians(deg),4,'Z')
        bpy.context.view_layer.update()
        z=_foot(objs,bpy.context.evaluated_depsgraph_get())
        if z<1e8: g.matrix_world=Matrix.Translation((0,0,-z))@g.matrix_world
        for o in objs: o.name=f'Worker{i+1}_{o.name}'
        bpy.context.view_layer.update()
        print(f'worker {i+1}: {act} ({x},{y}) 足元補正 {-z:+.3f} 物体 {len(objs)}')
