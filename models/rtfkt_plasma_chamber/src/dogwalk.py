"""ロボット犬 (Unitree Go1 + Dunk 積載)。素材は利用者提供なのでリポジトリには含めない (環境変数 DOG に .blend)。
歩き方は素材に入っている Trot_Loop をそのまま使う。足が滑らないように速度を逆算する:
  素材では接地は1周期の半分、その間に足が胴に対して後ろへ 0.110 m 送られる (測った値)
  速歩では接地の半周期で胴も進むから 1周期の歩幅 = 0.110 x 2 = 0.220 m
  1周期を 8 フレーム (24 fps → 3 Hz。小型四足の速歩としてふつうの歩調) で回す
  → 床に対して足を止めるには 胴の速度 = 0.220 m x 3 Hz = 0.66 m/s でなければならない (Go1 の歩行速度の範囲内)
研究所では、搬送路 (床の黄色い帯) に沿って南北に歩かせる。"""
import os,math,bpy
from mathutils import Vector,Matrix,Euler
STRIDE=.220; CYCLE=8; SRC=25.      # 歩幅 [m] / 1周期のフレーム数 / 素材側の1周期
def speed(fps=24): return STRIDE*fps/CYCLE
def route(pts,r=.9,n=24):
    """折れ線の角を半径 r で丸めた道にする (歩きながら曲がれるように)"""
    P=[Vector(q) for q in pts]; out=[P[0]]
    for i in range(1,len(P)-1):
        a,b,c=P[i-1],P[i],P[i+1]; u=(a-b); v=(c-b)
        if u.length<1e-6 or v.length<1e-6: continue
        u.normalize(); v.normalize(); d=min(r,(a-b).length*.45,(c-b).length*.45)
        s_,e_=b+u*d,b+v*d; m=b
        out+= [s_]+[ (1-t)**2*s_+2*(1-t)*t*m+t*t*e_ for t in [k/n for k in range(1,n)] ]+[e_]
    out.append(P[-1]); return out
def install(coll,pts,fps=24,phase=0.,name='Robot_dog',loop=True):
    """pts (m) を順に歩き回る。角は丸めて歩きながら曲がる。loop=True で最後から最初へ戻る"""

    path=os.environ.get('DOG')
    if not path or not os.path.exists(path): return None
    with bpy.data.libraries.load(path,link=False) as (a,b):
        b.collections=[c for c in ('Rig','Robot','Shoe') if c in a.collections]; b.actions=[x for x in a.actions if x.startswith('Trot_Loop')]
    for c in b.collections: coll.children.link(c)
    rig=next(o for c in b.collections for o in c.objects if o.type=='ARMATURE')
    rig.name=name+'_rig'
    ac=next((x for x in bpy.data.actions if x.name.startswith('Trot_Loop')),None)
    Q=route(list(pts)+([pts[0]] if loop else []))
    seg=[(Q[i+1]-Q[i]).length for i in range(len(Q)-1)]; L=sum(seg); v=speed(fps); n=max(4,int(round(L/v*fps)))
    rig.rotation_mode='XYZ'
    ad=rig.animation_data or rig.animation_data_create()
    # 素材の歩容を一度読み取り、3倍速で繰り返す形に焼き直す (NLA を使わないので素材側の作りに左右されない)
    key=('location','rotation_quaternion','rotation_euler','scale'); nm=[]
    if ac is not None:
        ad.action=ac
        try: ad.action_slot=ac.slots[0]
        except Exception: pass
        nm=sorted({f.data_path.split('"')[1] for f in _fcurves(ac) if '"' in f.data_path})
        sc=bpy.context.scene; dg=bpy.context.evaluated_depsgraph_get(); src=[]
        for t in range(int(SRC)-1):
            sc.frame_set(1+t); dg.update()
            src.append({k:[tuple(getattr(rig.pose.bones[k],q)) for q in key] for k in nm})
        ad.action=None
    out=bpy.data.actions.new(name+'_walk'); ad.action=out
    try: ad.action_slot=out.slots.new(id_type='OBJECT',name=rig.name) if not out.slots else out.slots[0]
    except Exception: pass
    for f in range(1,n+1):
        if nm:
            t=int(round((f-1)*(SRC-1)/CYCLE+phase*(SRC-1)))%(int(SRC)-1)
            for k in nm:
                pb=rig.pose.bones[k]
                for q,val in zip(key,src[t][k]):
                    setattr(pb,q,val); pb.keyframe_insert(q,frame=f)
        s_=L*(f-1)/(n-1); k=0                                        # 道のりで位置と向きを決める (等速)
        while k<len(seg)-1 and s_>seg[k]: s_-=seg[k]; k+=1
        t=s_/seg[k] if seg[k]>1e-9 else 0.; d=Q[k+1]-Q[k]
        rig.location=Q[k]+d*t; rig.keyframe_insert('location',frame=f)
        rig.rotation_euler=Euler((0,0,math.atan2(d.y,d.x)),'XYZ'); rig.keyframe_insert('rotation_euler',frame=f)
    _linear(rig)
    return {'素材の歩容':ac.name if ac else None,'動かす骨':nm,'歩幅_m':STRIDE,'歩調_Hz':fps/CYCLE,
            '速度_m_s':round(v,3),'一周の距離_m':round(L,2),'一周のフレーム数':n,'立ち寄り先':len(pts),'rig':rig.name}
def _fcurves(A):
    if hasattr(A,'fcurves'): return list(A.fcurves)
    F=[]
    for L in A.layers:
        for st in L.strips:
            for cb in st.channelbags: F+=list(cb.fcurves)
    return F
def _linear(o):
    ad=o.animation_data
    if not ad or not ad.action: return
    A=ad.action; fcs=[]
    if hasattr(A,'fcurves'): fcs=list(A.fcurves)
    else:
        for L in A.layers:
            for st in L.strips:
                for cb in st.channelbags: fcs+=list(cb.fcurves)
    for fc in fcs:
        for k in fc.keyframe_points: k.interpolation='LINEAR' if fc.data_path=='location' else 'BEZIER'
def check(rig_name='Robot_dog_rig',fps=24,frames=range(1,25)):
    """足の滑りを測る: 接地している足が床に対して動いた量 [mm]"""
    sc=bpy.context.scene; rig=bpy.data.objects[rig_name]; dg=bpy.context.evaluated_depsgraph_get()
    T={}; out=[]
    for f in frames:
        sc.frame_set(f); dg.update()
        for n in ('foot_target.FL','foot_target.FR','foot_target.RL','foot_target.RR'):
            w=rig.matrix_world@rig.pose.bones[n].matrix.translation
            if w.z<.03:                                   # 接地中
                if n in T: out.append((w-T[n]).length*1000)
                T[n]=w
            else: T.pop(n,None)
    h=.30; v=speed(fps); fr=v*v/(9.81*h)      # フルード数 (Alexander 1984): 脚の付け根 0.30 m
    return {'接地中の滑り_mm_最大':round(max(out),1) if out else None,'件数':len(out),
            '速度_m_s':round(v,3),'フルード数':round(fr,3),
            'フルード数の見方':'Fr<0.5 は歩行域 (Alexander 1984, Hoyt & Taylor 1981)。0.15 なら余裕のある巡回速度',
            '接地率':0.5,'接地率の根拠':'トロットの接地率は約 0.5 (Hildebrand 1965) → 歩幅は 1 周期 0.220 m'}
