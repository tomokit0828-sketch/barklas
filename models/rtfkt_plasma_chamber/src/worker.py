"""作業員。装具を着けた人物を三人、別々の作業の姿で置く。

  素材は 173 本の骨を持つが、付属の動作 (Idle / Walk / Controls / Deploy) は
  装具の部品と形状キーしか動かさず、体は立ったままだった。そこで骨を直に回して
  一人ずつ別の作業の姿を作る。骨組みは空の親に吊り、置き場所は親の側で与える。
  置き場所はいずれも機械の操作側で、通路と点検ロボットの経路を塞がない位置を選んである。

  歩かせ方 (walk() 以下)
    骨を正弦で振って歩容を作り、接地している足が床に対して止まるように胴の速度を逆算する。
    犬 (dogwalk.py) と同じ考え方で、素材に歩容が無い分だけ歩容そのものも作っている。
    歩調は 1.75 歩/秒 (105 歩/分。成人のふつうの歩調) とし、一周期 = 2 歩。
    膝は遊脚のときだけ曲げる (立脚で曲げると脚が縮んで歩幅が出ない)。
    一周期の歩幅は「接地中に足が胴に対して後ろへ送られる量」の 2 倍を測って決めるので、
    足は床の上で滑らない。立ち寄り先では歩容を止め、作業の姿勢へ移る。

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
def _badge(coll,g,i):
    """背の番号板。三体は主の無人機なので、機材と同じ流儀で番号を背負う。
       素材は局所 -Y を向いて立っているので、背は +Y 側"""
    from kit import Part,box,text,T
    from process import SOUTH
    p=Part(f'Worker{i}_tag',coll)
    p.add(box(210,6,70,1),'sign',T(0,172,1378))
    text(p,f'AUTOMATON {i:02d}',32,'mk_k',T(0,176,1378)@SOUTH)
    o=p.done(); o.parent=g; o.matrix_parent_inverse=Matrix()
    return o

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
        _badge(coll,g,i+1)
        bpy.context.view_layer.update()
        print(f'worker {i+1}: {act} ({x},{y}) 足元補正 {-z:+.3f} 物体 {len(objs)}')

# ---- 自動で歩き回らせる ----------------------------------------------------
CADENCE=1.75                                   # 歩/秒 (105 歩/分)
SWING={'lThighBend':(-24,0),'rThighBend':(-24,math.pi),'lShin':(52,-.75*math.pi),'rShin':(52,.25*math.pi),
       'lFoot':(-9,.4),'rFoot':(-9,math.pi+.4),
       'lShldrBend':(17,math.pi),'rShldrBend':(17,0),'lForearmBend':(-12,math.pi),'rForearmBend':(-12,0)}
def _swing(arm,th):
    """位相 th の歩容を骨に入れる。腕は脚と逆位相で振る"""
    for n,(amp,ph) in SWING.items():
        b=arm.pose.bones.get(n)
        if not b: continue
        b.rotation_mode='XYZ'
        v=amp*math.cos(th+ph)
        if n.endswith('Shin'): v=max(0.,amp*math.sin(th+ph))        # 膝は曲がる側にだけ
        if n.endswith('ForearmBend'): v=-22+v
        b.rotation_euler=(math.radians(v),0,0)
    for n,a in (('abdomenLower',4),('chestUpper',0),('neckLower',2)):
        b=arm.pose.bones.get(n)
        if b: b.rotation_mode='XYZ'; b.rotation_euler=(math.radians(a),0,0)
def _table(arm,g,n):
    """一周期を n 等分し、胴から見た両足の位置を測って表にする"""
    T=[]
    for k in range(n):
        _swing(arm,2*math.pi*k/n); bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get(); e=arm.evaluated_get(dg)
        M=g.matrix_world.inverted()
        q={s:M@(e.matrix_world@e.pose.bones[s+'Foot'].tail) for s in('l','r')}
        T.append({s:(q[s].y,q[s].z) for s in q})                     # 正面 -Y なので y が後ろ向き
    return T
def _advance(T):
    """接地している足が床の上で止まるように、1 コマの胴の進みを表から出す"""
    n=len(T); out=[]
    for k in range(n):
        a,b=T[k-1],T[k]
        s='l' if b['l'][1]<b['r'][1] else 'r'                        # 低い方を接地と見なす
        sp='l' if a['l'][1]<a['r'][1] else 'r'
        d=(b[s][0]-a[s][0]) if s==sp else None                       # 足が後ろへ送られた分だけ胴が進む
        out.append(d)
    m=[d for d in out if d is not None and d>0]
    av=sum(m)/len(m) if m else .02
    return [av if (d is None or d<=0) else d for d in out]
def _settle(coll,i,g,fps):
    """何コマか測って、一番沈むところで靴の底が床に来るよう高さをそろえる"""
    sc=bpy.context.scene; ms=[o for o in bpy.data.objects if o.name.startswith(f'Worker{i}_') and o.type=='MESH'
                              and not any(k in o.name for k in SKIP)]
    ad=g.animation_data
    if not ad or not ad.action: return
    fs=[k.co[0] for fc in _fcs(ad.action) for k in fc.keyframe_points]
    if not fs: return
    f0,f1=int(min(fs)),int(max(fs)); z=1e9
    for t in range(12):
        sc.frame_set(int(f0+(f1-f0)*t/11)); bpy.context.view_layer.update()
        dg=bpy.context.evaluated_depsgraph_get()
        for o in ms:
            e=o.evaluated_get(dg)
            for q in e.bound_box: z=min(z,(e.matrix_world@Vector(q)).z)
    sc.frame_set(1)
    if z>1e8 or abs(z)<1e-4: return
    for fc in _fcs(g.animation_data.action):
        if fc.data_path=='location' and fc.array_index==2:
            for k in fc.keyframe_points: k.co[1]-=z; k.handle_left[1]-=z; k.handle_right[1]-=z
    print(f'worker {i}: 床合わせ {-z:+.3f} m')
def _fcs(A):
    if hasattr(A,'fcurves'): return list(A.fcurves)
    F=[]
    for L in A.layers:
        for st in L.strips:
            for cb in st.channelbags: F+=list(cb.fcurves)
    return F
def walk(coll,i,pts,stay=(),fps=None,loop=True):
    """i 番目の作業員を pts (m) に沿って歩かせる。stay=((点の番号, 止まるコマ数, 姿勢), ...)"""
    import dogwalk as DW
    fps=fps or bpy.context.scene.render.fps                          # 場面の毎秒コマ数に合わせる
    g=bpy.data.objects.get(f'Worker{i}')
    arm=next((o for o in bpy.data.objects if o.name.startswith(f'Worker{i}_') and o.type=='ARMATURE'),None)
    if not g or not arm: print('worker: 居ない',i); return None
    arm.animation_data_clear()
    nc=max(6,int(round(fps*2/CADENCE)))                              # 一周期のコマ数 (2 歩)
    T=_table(arm,g,nc); A=_advance(T)
    L1=sum(A)                                                        # 一周期で進む距離 = 一周期の歩幅
    Q=DW.route(list(pts)+([pts[0]] if loop else []),r=.6)
    seg=[(Q[k+1]-Q[k]).length for k in range(len(Q)-1)]; L=sum(seg)
    SD={}                                                            # 立ち寄りは元の点の番号で受け、丸めた道の近い点に割り付ける
    for a_,b_,c_ in stay:
        tgt=Vector((pts[int(a_)][0],pts[int(a_)][1],0))
        SD[min(range(len(Q)),key=lambda j:(Q[j]-tgt).length)]=(int(b_),c_)
    ad=arm.animation_data_create(); act=bpy.data.actions.new(f'Worker{i}_walk'); ad.action=act
    try: ad.action_slot=act.slots.new(id_type='OBJECT',name=arm.name) if not act.slots else act.slots[0]
    except Exception: pass
    g.rotation_mode='XYZ'
    bones=sorted(set(list(SWING)+['abdomenLower','chestUpper','neckLower']+[k for p in POSE.values() for k in p]))
    def key(f):
        for n in bones:
            b=arm.pose.bones.get(n)
            if b: b.keyframe_insert('rotation_euler',frame=f)
        g.keyframe_insert('location',frame=f); g.keyframe_insert('rotation_euler',frame=f)
    def at(s):
        s=min(max(s,0),L); k=0
        while k<len(seg)-1 and s>seg[k]: s-=seg[k]; k+=1
        d=Q[k+1]-Q[k]; t=s/seg[k] if seg[k]>1e-9 else 0.
        return Q[k]+d*t,math.atan2(d.y,d.x),k
    z0=g.location.z; s=0.; f=1; done=set()
    while s<L-1e-6:
        th=2*math.pi*((f-1)%nc)/nc
        _swing(arm,th)
        p,ang,k=at(s)
        g.location=(p.x,p.y,z0-.012*math.cos(2*th)); g.rotation_euler=(0,0,ang+math.pi/2)
        key(f); f+=1; s+=A[(f-1)%nc]
        for kk,(nf,pose) in SD.items():                              # 立ち寄り先で作業の姿勢になって止まる
            if kk in done or (Q[kk]-p).length>.25: continue
            done.add(kk)
            for n in bones:
                b=arm.pose.bones.get(n)
                if b: b.rotation_euler=(0,0,0)
            for n,(rx,ry,rz) in POSE[pose].items():
                b=arm.pose.bones.get(n)
                if b: b.rotation_mode='XYZ'; b.rotation_euler=(math.radians(rx),math.radians(ry),math.radians(rz))
            g.location=(p.x,p.y,z0)
            key(f+8); key(f+nf-8); f+=nf
    _settle(coll,i,g,fps)
    for A_ in (act,g.animation_data.action if g.animation_data else None):   # 一周を繰り返す
        if not A_: continue
        for fc in _fcs(A_):
            if not any(m.type=='CYCLES' for m in fc.modifiers): fc.modifiers.new('CYCLES')
    return {'一周期の歩幅_m':round(L1,3),'一周期のコマ数':nc,'歩調_歩_秒':round(fps*2/nc,2),
            '速度_m_s':round(L1*fps/nc,2),'一周の距離_m':round(L,2),'コマ数':f-1,'立ち寄り':len(SD),'繰り返し':'一周を巡回'}
