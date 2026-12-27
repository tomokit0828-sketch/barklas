"""ファウンドフッテージ版(人物なし)。1つの出来事を3台のカメラで写す。 EXR(リニア)で出力し、露出・テープは found_tape.py。
先に phys.py out.npz を実行し、環境変数 PHYS に渡す。
found.py outdir start step w h samples [VIEW] [wire|clay]   start="=f1,f2" で指定コマのみ
VIEW: 省略または - =編集どおり / A=手持ち / B=監視カメラ / C=三脚 / O=時間を止めて周回"""
import os,sys,math,random
os.environ['CLEAN']='1'; AV=sys.argv[1:]; VIEW=AV[6].strip('-') if len(AV)>6 else ''; MODE=AV[7] if len(AV)>7 else ''
sys.argv=['found']+AV[:6]
import horror as Hz, bpy, numpy as np
from horror import *
from kit import *; import real,process
from story import *
PH=np.load(os.environ['PHYS']); PH={k:PH[k] for k in PH.files}; rng=np.random.default_rng(21)
to.hide_render=True
# ---------- 天井灯を列ごとに分ける ----------
ob=bpy.data.objects['Hall_lights']; m0=bpy.data.materials['h_led']; i0=[q.name for q in ob.data.materials].index('h_led'); YS=(-7.0,-4.3,-1.3,1.2,3.7); LED=[]
for y in YS:
    m=m0.copy(); m.name=f'h_led_{y}'; ob.data.materials.append(m); LED.append(next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs); LED[-1]['Emission Color'].default_value=(.90,1.0,.93,1); LED[-1]['Base Color'].default_value=(.35,.35,.35,1)
for p in ob.data.polygons:
    if p.material_index==i0: p.material_index=len(ob.data.materials)-5+min(range(5),key=lambda i:abs(YS[i]-p.center.y))
bs('h_win')['Emission Strength'].default_value=.02; bs('screen')['Emission Strength'].default_value=.5; bs('h_ind')['Emission Strength'].default_value=1.2
# ---------- 監視カメラ・三脚のビデオカメラ・動く小道具 ----------
def movable(n,build,com):
    """原点=重心の可動物。剛体計算の結果をそのまま載せる"""
    q=Part(n,cP); build(q); o=q.done(); 
    for v in o.data.vertices: v.co-=Vector(com)
    o.rotation_mode='QUATERNION'; return o
az=math.degrees(math.atan2(CA.y-CPOS.y,CA.x-CPOS.x))
def _tri(Q):
    for a in(90,210,330): e=Vector((430*math.cos(math.radians(a)),430*math.sin(math.radians(a)),12)); Q.add(beam(e,(0,0,1080),24,24,4),'black'); Q.add(cyl(18,-12,12,12),'cable',T(*e))
    Q.add(cyl(16,900,1300,14),'steel_b'); M=T(0,0,1420)@R(az-90); Q.add(box(90,250,120,16),'h_dark',M@T(0,-20,0)); Q.add(cyl(38,0,70,24),'black',M@T(0,95,6)@R(-90,'X')); Q.add(box(60,120,46,10),'black',M@T(-20,-110,75)); Q.add(box(70,60,50,8),'h_mid',M@T(0,-160,-5)); Q.add(cyl(4,0,3,8,0),'p_red',M@T(32,108,48)@R(-90,'X'))
MV={'tripod':movable('Tripod_camcorder',_tri,(0,0,1.0))}
for i in range(5): MV[f'bob{i}']=movable(f'Bobbin_{i}',lambda q,i=i:process.spool(q,T(0,0,0),(.95,1,.0,.9,1)[i]),(0,0,.118))
def _car(q): q.add(box(420,340,300,5),'p_card'); q.add(box(421.5,52,301.5,1),'p_tapeb')
MV['carton']=movable('Carton_loose',_car,(0,0,0)); tri=MV['tripod']
bpy.context.view_layer.update()
Q=Part('CCTV',cP); M=frame(BA-BPOS,0,(BPOS-(BA-BPOS).normalized()*.16)*1000); Q.add(box(90,100,240,10),'p_crt',M); Q.add(beam(BPOS*1000,(8190,-6800,3800),40,40,4),'h_mid'); hide_b=Q.done()
# スキンバイアル: 原料カプセル。素材は利用者提供のためリポジトリには含めない (環境変数 VIAL に .blend を渡したときだけ載る)
def fiber_mat(name,rough=.24,col=(.0022,.0021,.0025)):
    """炭素繊維の毛: 繊維軸に沿った反射(毛用の散乱モデル)。1本ごとに明るさと粗さを変える"""
    m=bpy.data.materials.new(name); nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); h=nt.nodes.new('ShaderNodeBsdfHairPrincipled'); [setattr(x,'default_value',{'Color':(*col,1),'Roughness':rough,'Radial Roughness':.42,'Random Roughness':.5,'Random Color':.6}[x.name]) for x in h.inputs if x.name in('Color','Roughness','Radial Roughness','Random Roughness','Random Color')]; nt.links.new(h.outputs[0],o.inputs[0]); return m
FIB=fiber_mat('fiber')
import product; STG=[]; PAIR=[]; VO=None
if os.environ.get('VIAL'):      # 検査机の上で磁気浮上し、斜めのまま回り続ける
    VO=product.vial(cP,Matrix.Translation(VP)); Q=Part('Vial_levitator',cP); M=T(VP[0]*1000,VP[1]*1000,741)@R(14)
    Q.add(rev([(0,0),(104,0),(108,5),(108,20),(100,30),(74,33),(70,27),(0,27)],64),'h_dark',M); Q.add(cyl(66,27,31,48),'steel_b',M); Q.add(torus(88,2.2,0,64,8),'sus',M@T(0,0,32)); Q.add(sweep(smooth([M@Vector((40,-100,10)),M@Vector((60,-170,4)),M@Vector((150,-230,4)),M@Vector((210,-330,-20)),M@Vector((215,-350,-400))],8),4,8),'cable'); Q.done()
def vial_pose(t):
    a=math.radians(200.8)+2*math.pi*(t+3.7)/7; return Matrix.Translation(Vector(VP)+Vector((0,0,.006*math.sin(t*1.9))))@Matrix.Rotation(a,4,'Z')@Matrix.Rotation(math.radians(24),4,'Y')
if product.has():
    STG=[o for o in product.install(cP) if o]; e=(Vector((-.35,-4.0))-Vector(FX[:2])).normalized(); a_=math.atan2(e.y,e.x)      # 背後の一足: つま先はこちら向き
    for i,s_ in enumerate((1,-1)): PAIR+=[o for o in product.dunk(f'Dunk_it_{i}',cP,Matrix.Translation((FX[0]-e.y*.12*s_,FX[1]+e.x*.12*s_,0))@Matrix.Rotation(a_+.12*s_,4,'Z'),1-i,.30,3.5,500,.008,.035,70+i,.0004) if o]
import capsule; capsule.install(cP)
for x_,y_,_ in capsule.AT:       # 培養カプセルの照明: 無停電電源につながっていて、停電しても消えない
    l_=bpy.data.lights.new('cap','AREA'); l_.shape='DISK'; l_.size=.7; l_.energy=5; o_=bpy.data.objects.new('cap',l_); o_.location=(x_,y_,capsule.cb.ZT-.02); cP.objects.link(o_); o_.visible_camera=o_.visible_glossy=False
SPOOL=bpy.data.objects['Winder_spool']; SP0=SPOOL.matrix_world.copy()
# 除振ばねの上にある物はまとめて揺らす
SHK=[o for o in bpy.data.objects if o.type=='MESH' and o.parent is None and o.users_collection and o.users_collection[0].name[:2] in('02','04')]+[bpy.data.objects['LIFT_ctrl']]
# ---------- 繊維 ----------
class Strands:
    def __init__(s,name,n,ns,nr=6):
        s.n,s.ns,s.nr=n,ns,nr; f=[(q*(ns*nr)+a*nr+b,q*(ns*nr)+a*nr+(b+1)%nr,q*(ns*nr)+(a+1)*nr+(b+1)%nr,q*(ns*nr)+(a+1)*nr+b) for q in range(n) for a in range(ns-1) for b in range(nr)]
        s.me=bpy.data.meshes.new(name); s.me.from_pydata([(0,0,-5)]*(n*ns*nr),[],f); s.me.shade_smooth(); s.me.materials.append(MATS['ooze'][0]); s.o=bpy.data.objects.new(name,s.me); cP.objects.link(s.o); s.o.hide_render=True
    def set(s,P,r):
        P=P.astype(float); t=np.gradient(P,axis=1); t/=np.linalg.norm(t,axis=-1,keepdims=True)+1e-9; x=np.cross(t,np.array([.13,.21,.97])); x/=np.linalg.norm(x,axis=-1,keepdims=True)+1e-6; y=np.cross(t,x); c=np.arange(s.nr)*2*math.pi/s.nr
        V=P[:,:,None]+r[:,:,None,None]*(x[:,:,None]*np.cos(c)[None,None,:,None]+y[:,:,None]*np.sin(c)[None,None,:,None]); s.me.vertices.foreach_set('co',V.astype('f4').ravel()); s.me.update(); s.o.hide_render=False
class Hair:
    """計算した繊維(芯)のまわりに細い毛を束ねる。毛先のほつれ・縮れ・長さの不揃い・はぐれ毛"""
    def __init__(s,name,n,K,m,B,wid,friz,seed,loose,mat,KC=36,cut=.45,stag=0):
        s.n,s.K,s.m,s.KC=n,K,m,KC; q=np.random.default_rng(seed); N_=n*m; s.g=np.repeat(np.arange(n),m); s.c=bpy.data.hair_curves.new(name); s.c.add_curves([KC]*N_); s.c.set_types(type='CATMULL_ROM'); s.c.materials.append(mat); s.o=bpy.data.objects.new(name,s.c); cP.objects.link(s.o); s.o.hide_render=True
        u=np.linspace(0,1,KC)[None]; e=1-cut*q.random((N_,1))**1.6; e[::m]=1; q0=np.random.default_rng(seed+1); u0=stag*q0.random((N_,1))**1.5; s.u=u0+u*np.maximum(e-u0,.05); a=q.uniform(0,6.283,(N_,1)); rr=np.sqrt(q.random((N_,1))); fly=q.random((N_,1))<.14; rr=rr*np.where(fly,q.uniform(1.5,3.2,(N_,1)),1)
        gw=q.uniform(1.5,4.5,(n,1))[s.g]; gp=q.uniform(0,6.283,(n,1))[s.g]; prof=loose(s.u)*(1+.35*np.sin(s.u*6.283*gw+gp)); tw=a+(q.normal(0,2.2,(n,1))[s.g]+q.normal(0,.8,(N_,1)))*s.u*2
        R_=np.asarray(B)[s.g][:,None]*rr*prof; s.x=R_*np.cos(tw); s.y=R_*np.sin(tw); fz=friz*np.where(fly,2.6,q.uniform(.4,1.3,(N_,1)))*np.minimum(u*5,1)*(.5+u)
        for w,am in ((9,1.),(21,.55),(47,.25)): s.x+=fz*am*np.sin(s.u*w*q.uniform(.7,1.4,(N_,1))+q.uniform(0,6.283,(N_,1))); s.y+=fz*am*np.sin(s.u*w*q.uniform(.7,1.4,(N_,1))+q.uniform(0,6.283,(N_,1)))
        s.r=(wid*q.lognormal(0,.55,(N_,1))*np.clip((1-u)*5,.12,1)*(np.clip(u*14,.06,1) if stag else 1)).astype('f4'); s.i=np.minimum((s.u*(K-1)).astype(int),K-2); s.f=(s.u*(K-1)-s.i)[...,None]
    def set(s,P,mask=None):
        P=P.astype(float); t=np.gradient(P,axis=1); t/=np.linalg.norm(t,axis=-1,keepdims=True)+1e-9
        # ねじれの少ない枠: 前の節の横方向を引き継ぐ
        X=np.empty_like(P); x=np.cross(t[:,0],np.array([.13,.21,.97])); x/=np.linalg.norm(x,axis=-1,keepdims=True)+1e-9; X[:,0]=x
        for k in range(1,P.shape[1]): x=x-(x*t[:,k]).sum(-1,keepdims=True)*t[:,k]; x/=np.linalg.norm(x,axis=-1,keepdims=True)+1e-9; X[:,k]=x
        Y=np.cross(t,X); g=s.g[:,None]; j=lambda A:A[g,s.i]*(1-s.f)+A[g,s.i+1]*s.f; V=j(P)+j(X)*s.x[...,None]+j(Y)*s.y[...,None]; r=s.r
        if mask is not None:      # mask: 芯ごとの「ここまで出ている」割合
            lim=mask[s.g][:,None]; ok=s.u<=lim; k=np.maximum(ok.sum(1)-1,0); last=V[np.arange(len(V)),k][:,None]; V=np.where(ok[...,None],V,last); r=np.where(ok&(lim>.02),s.r,0).astype('f4')
        V[...,2]=np.maximum(V[...,2],s.r); s.c.position_data.foreach_set('vector',V.astype('f4').ravel()); s.c.points.foreach_set('radius',np.broadcast_to(r,V.shape[:2]).ravel()); s.c.update_tag(); s.o.hide_render=False
class Sim:
    def __init__(s,k,m,B,wid,friz,loose,wave=0,mt=None,cut=.45,KC=36,stag=0):
        s.P=PH[k]; s.r=PH[k+'_r']; n,K=s.P.shape[1:3]; s.wire=MODE=='wire'; s.o=Strands('It_'+k,n,K,5) if s.wire else Hair('It_'+k,n,K,m,B(s.r),wid,friz,len(k)*7+n,loose,mt or FIB,KC,cut,stag)      # 線画では計算した芯そのものを見せる
        s.f0=int(PH[k+'_f0']) if k+'_f0' in PH else 0; s.F=PH.get(k+'_f'); s.S=PH.get(k+'_s'); q=np.random.default_rng(5); x=np.linspace(0,1,K)[None]; s.cr=np.stack([sum(q.normal(0,1,(n,1))*np.sin(x*w+q.uniform(0,6.28,(n,1)))*a_ for w,a_ in ((8,1.),(17,.6),(31,.3))) for _ in range(3)],-1)*np.minimum(x*8,1)[...,None]*wave
    def show(s,f,off=None):
        i=(f-s.f0) if s.F is None else int(np.searchsorted(s.F,f,'right')-1)
        if i<0 or (s.F is None and i>=len(s.P)): s.o.o.hide_render=True; return
        P=s.P[min(i,len(s.P)-1)]+s.cr; K=P.shape[1]; mk=None
        if off is not None: P=P+np.array(off)
        if s.S is not None: mk=((s.S<=head(tau(f))-.6).sum(1)-1)/(K-1)      # まだ通っていない場所の繊維は出さない
        if not s.wire: s.o.set(P,mk); return
        if mk is not None:
            P=P.copy()
            for a in range(len(P)): c=int(round(mk[a]*(K-1)))+1; P[a,c:]=P[a,c-1] if c else (0,0,-5)
        s.o.set(P,np.repeat(s.r[:,None]*.45,K,1))
tip=lambda a,b,c:(lambda u:a+(1-a)*np.minimum(u/b,1)+c*np.clip((u-.72)/.28,0,1)**1.5)
BODY=Sim('body',44,lambda r:.016+1.1*r,.00085,.0065,lambda u:.35+.65*np.sin(np.pi*np.clip(u*.9+.05,0,1))+1.2*np.clip((u-.75)/.25,0,1)**1.4,.012,cut=.6); TRAIL=Sim('trail',46,lambda r:.010+1.8*r,.0007,.006,lambda u:.55+.45*np.sin(u*23)**2+1.5*np.clip((u-.85)/.15,0,1),.010,KC=90,cut=.7); STAND=Sim('stand',46,lambda r:.013+.9*r,.0008,.007,tip(.4,.25,1.1),.016,cut=.6); CREEP_=Sim('creep',90,lambda r:.010+1.1*r,.00017,.0055,lambda u:.45+.75*np.minimum(u/.35,1),.011,KC=60,cut=.5,stag=.16)
TOW_=Sim('tow',26,lambda r:0*r+.0042,.0005,.0006,lambda u:1+0*u,0,fiber_mat('fiber_tow',.22),cut=0)
# 濡れた跡 (床の部分だけ)
s0=float(SL[np.argmax(D_[:,2]<.03)]); NSM=420; sm=bpy.data.meshes.new('It_smear'); sm.from_pydata([(0,0,-5)]*(NSM*9),[],[(a*9+c,a*9+c+1,a*9+c+10,a*9+c+9) for a in range(NSM-1) for c in range(8)]); sm.shade_smooth(); uv=sm.uv_layers.new(name='uv')
for lp_ in sm.loops: a,c=divmod(lp_.vertex_index,9); uv.data[lp_.index].uv=(a/NSM*PL,c/4-1)
g_=ooze('ooze_smear'); q=g_.n('TexCoord'); x=g_.n('SeparateXYZ'); g_.put(q.outputs['UV'],x.inputs[0]); edge=g_.m('SUBTRACT',1,g_.m('ABSOLUTE',x.outputs[1])); f=g_.m('ADD',g_.m('MULTIPLY',g_.noise(5,8,.7),.9),g_.m('MULTIPLY',g_.noise(26,6,.7),.5)); g_.o(Alpha=g_.rng(g_.m('ADD',edge,f),1.02,1.22,0,.93),Roughness=g_.rng(g_.noise(14,5,.6),.3,.7,.04,.22)); sm.materials.append(MATS['ooze_smear'][0]); so=bpy.data.objects.new('It_smear',sm); cP.objects.link(so); so.hide_render=True
def smear(t):
    h=head(t)-.7; so.hide_render=bool(h<s0+.1)
    if so.hide_render: return
    s=np.minimum(np.linspace(s0,PL,NSM),h); P,b,n=onpath(s); w=(.20+.05*np.sin(s*3.1)+.05*np.sin(s*7.7+1))*np.clip((s-s0)/1.3,.02,1)**.7*np.clip((h-s)/.5,.05,1)**.5; x=np.linspace(-1,1,9)[None,:,None]; V=P[:,None]+b[:,None]*w[:,None,None]*x; V[...,2]=.0035; sm.vertices.foreach_set('co',V.astype('f4').ravel()); sm.update()
# ---------- カメラ ----------
fix=lambda a,b: (b-a).to_track_quat('-Z','Y'); QB,QC=fix(BPOS,BA),fix(CPOS,CA); QP=lambda r:(Vector([float(x) for x in r[:3]]),Quaternion([float(x) for x in r[3:]]))
FD=int(round((DROP+PRE)*FPS))+2; YD=(Vector((-1.0,-7.4,0))-Vector((-.13,-3.46,0))).normalized()
def yank(t):      # 引かれる力 + 床との摩擦による引っかかり(stick-slip)
    y=max(0,t-YANK); return YD*(.5*11*max(0,y-.03)**2+.03*math.sin(y*46)*min(1,y*6))
def poseA(t):
    f=(t+PRE)*FPS
    if f<FD: return hand(t)
    p,q=QP(PH['rb_cam'][min(N-1,int(round(f)))])
    if t>YANK: y=t-YANK; c=min(1,y/.12); p=p+yank(t)+Vector((0,0,.04*abs(math.sin(y*31))*c)); q=q@Quaternion((0,0,1),.5*c*math.sin(min(1.5,y*4.5)))@Quaternion((0,1,0),.22*math.sin(y*23)*c)@Quaternion((1,0,0),.12*math.sin(y*37)*c)
    return p,q,33
XS=[float(x) for x in os.environ.get('STILL','3,-3,1.6,0,0,1.2,40').split(',')]
def poseC(t): return CPOS,QC@Quaternion((1,0,0),sum(.0045*math.exp(-(t-x)*9)*math.sin((t-x)*70) for x in SLAM if t>x)),45
def poseO(u): a=math.radians(-150+205*u); r=3.05+.15*math.sin(u*6.28); p=Vector((r*math.cos(a),r*math.sin(a),2.15+.3*math.cos(u*6.28))); return p,fix(p,Vector((.1,-.35,1.12))),23
def pose(v,t): return (Vector(XS[:3]),fix(Vector(XS[:3]),Vector(XS[3:6])),XS[6]) if v=='X' else poseA(t) if v=='A' else (BPOS,QB,40) if v=='B' else poseC(t)
# ---------- 光 ----------
ir=bpy.data.lights.new('CCTV_IR','SPOT'); ir.spot_size=math.radians(74); ir.spot_blend=.9; ir.shadow_soft_size=.03; iro=bpy.data.objects.new('CCTV_IR',ir); iro.location=BPOS+Vector((.05,-.10,.10)); iro.rotation_mode='QUATERNION'; iro.rotation_quaternion=QB; cP.objects.link(iro)
LO_=bpy.data.objects['Camera_lamp']; l.spot_size=math.radians(58); l.spot_blend=1; l.color=(1,.84,.62)
next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value=.004
def flick(t,i):
    t0=ROWS[i]
    if t<t0: return (1-.55*sum(math.exp(-((t-x-.05)/.05)**2) for x in SLAM))*(1-.5*(i==2 and math.sin(t*23)*math.sin(t*3.1)>.86))     # 1本だけ古い管
    d=t-t0; return .45 if .07<d<.12 else (.02*math.exp(-d*2.2))
def lampk(t):
    if t<LAMP: return 0
    return (1 if t>LAMP+.22 else float(int(t*30)%3==0))*(1-.7*(t>38.0 and math.sin(t*19)*math.sin(t*5.3)>.72))
def state(f,v):
    t=tau(f)
    for i in range(5): LED[4-i]['Emission Strength'].default_value=9*flick(t,i)
    pl=(.62+.10*math.sin(t*9.1)*math.sin(t*2.3)+.7*sum(math.exp(-((t-x)/.09)**2) for x in SLAM+THUD))*(1-ss((t-PLOFF)/.12)); pl*=1 if t<ROWS[0] else .8+.3*math.sin(t*47)*math.sin(t*13)
    Lz=.36*ss((t-LIFT)/1.6)+(.004*math.sin(t*58) if LIFT<t<LIFT+1.5 else 0); Lz=max(0,Lz); sk=shake(t)
    for o in SHK: o.delta_location=(sk,sk*.3,0)
    capsule.update(t); bpy.data.objects['LIFT_ctrl'].location.z=Lz; bpy.data.objects['ICP_discharge'].location=(sk,sk*.3,DZ+Lz); val.default_value=2.2*pl; g.energy=6*pl; go.location.z=2.17+Lz; g2.energy=0; lens['Emission Strength'].default_value=0
    for q in (li,lt,lf_): q.energy=0
    win.matrix_world=mframe(D0,W0+Vector((sk,sk*.3,Lz))); a_,b_=SLAM; pr=.15*ss((t-11.8)/1.2)*(1+.5*math.sin(t*2.1)); film=0
    for t0,am in ((a_,.72),(b_,1.0)):
        if t>=t0: pr=max(pr*(t-t0>.5),am*ss((t-t0)/.04)*(1-.7*ss((t-t0-.30)/.5))); film=am*.95; WV_['seed'].default_value=t0
    dr=1-ss((t-a_)/.02)
    for n_,x in dict(time=t*.35,press=pr if t<LIFT else 0,film=film,cx=.95*math.sin((t-11.6)*.95)*dr,cy=.30*math.sin(t*.8)*dr-.1,crack=0 if t<b_ else 1.2,glow=1.15*pl).items(): WV_[n_].default_value=x
    sh=1-ss((t-POUR-.2)/1.6); mass.hide_render=sh<.03 or t<LIFT
    if not mass.hide_render: r=mass_r(U,t)*max(.05,sh)*.8; me.vertices.foreach_set('co',((U*r[:,None])*SQ+MC+np.array([0,-.2*(1-sh),.02])).astype('f4').ravel()); me.update()
    BODY.show(f); smear(t); TRAIL.show(f); STAND.show(f); CREEP_.show(f,yank(t) if t>YANK else None); TOW_.show(f)
    for k_,o in MV.items(): o.location,o.rotation_quaternion=QP(PH['rb_'+k_][min(N-1,f)])
    if VO: VO.matrix_world=vial_pose(t)
    for o in STG: o.hide_render=t>POUR+.2; o.delta_location=(sk,sk*.3,0)
    for o in PAIR: o.hide_render=t<33
    tri.hide_render=v=='C'; hide_b.hide_render=v=='B'
    run=min(t,PLOFF)+PRE; SPOOL.matrix_world=SP0@Matrix.Rotation(.55/.15*run,4,'Z'); SPOOL.matrix_world.translation=SP0.translation; process.counter(9870+.55*(t+PRE)+26*max(0,t-POUR)**1.5,3.0)      # 0.55m/s で引き出し
    LO_.hide_render=v=='O'; l.energy=60*lampk(t); iro.hide_render=not(v=='B' and t>19.8); ir.energy=900
def camkeys(fs,v):      # モーションブラーのために前後コマの位置も鍵打ち
    cam.rotation_mode='QUATERNION'; cam.animation_data_clear(); last=None
    for f in sorted({x+d for x in fs for d in(-1,0,1) if x+d>=0}):
        p,q,z=(poseO(f/239) if v=='O' else pose(v,tau(f))); q=q.copy()
        if last and q.dot(last)<0: q.negate()
        last=q; cam.location=p; cam.rotation_quaternion=q; cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f)
def focus(v,t):
    if v=='B': return 9,16
    if v=='X': return (Vector(XS[3:6])-Vector(XS[:3])).length,8
    if v=='C': return 2.7,8
    if t>DROP+.5: return 1.3+(.15-1.3)*ss((t-39.0)/.9),5+9*ss((t-39.0)/.9)
    p=hand(t)[0]; 
    if t<-2.6: return (Vector(VP)-p).length,7
    if t<.6: return (Vector(BD)-p).length,8
    if t<2.7: return 2.3,8
    if 5.2<t<7.7: return (Vector(CT)-p).length,8
    if 10.9<t<16.5: return (Vector(W_)-p).length,7
    return 3.6,8
if __name__=='__main__':
    out=os.path.abspath(AV[0]); os.makedirs(out,exist_ok=True); r=sc.render; r.use_motion_blur=not MODE; sc.cycles_curves.shape='RIBBONS'; r.motion_blur_shutter=.5; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; r.image_settings.exr_codec='DWAA'; sc.cycles.use_denoising=not os.environ.get('NODN'); k.dof.use_dof=True
    if MODE:
        m=bpy.data.materials.new('CHECK'); nt=m.node_tree; nt.nodes.clear(); o=nt.nodes.new('ShaderNodeOutputMaterial'); e=nt.nodes.new('ShaderNodeEmission'); L=nt.links.new
        if MODE=='wire': w_=nt.nodes.new('ShaderNodeWireframe'); w_.use_pixel_size=True; w_.inputs[0].default_value=.55; mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; L(w_.outputs[0],mx.inputs[0]); mx.inputs[6].default_value=(.012,.013,.016,1); mx.inputs[7].default_value=(.62,.66,.72,1); L(mx.outputs[2],e.inputs[0])
        else: ao=nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.samples=6; ao.inputs['Distance'].default_value=.5; ge=nt.nodes.new('ShaderNodeLayerWeight'); mp=nt.nodes.new('ShaderNodeMath'); mp.operation='MULTIPLY'; iv=nt.nodes.new('ShaderNodeMath'); iv.operation='SUBTRACT'; iv.inputs[0].default_value=1.05; L(ge.outputs[1],iv.inputs[1]); L(ao.outputs[1],mp.inputs[0]); L(iv.outputs[0],mp.inputs[1]); L(mp.outputs[0],e.inputs[1]); e.inputs[0].default_value=(.62,.62,.63,1)
        L(e.outputs[0],o.inputs[0]); sc.view_layers[0].material_override=m
    fs=[int(x) for x in AV[1][1:].split(',')] if AV[1][0]=='=' else list(range(int(AV[1]),240 if VIEW=='O' else N,int(AV[2])))
    if not VIEW and AV[1][0]!='=': fs=[f for f in range(N) if (shot(tau(f))!='B' or f%3==0)][int(AV[1])::int(AV[2])]       # 監視カメラは毎秒10コマ
    for v in ([VIEW] if VIEW else 'ABC'):
        q=[f for f in fs if VIEW or shot(tau(f))==v]
        if not q: continue
        camkeys(q,v)
        for f in q:
            r.filepath=f'{out}/{f:04d}.exr'
            if os.path.exists(r.filepath): continue
            t=float(os.environ.get('FREEZE','25.7')) if v=='O' else tau(f); state(int(round((t+PRE)*FPS)),'A' if v=='O' else v); k.lens=23 if v=='O' else pose(v,t)[2]; k.dof.use_dof=v!='O' and not MODE
            if v in 'OX' and not os.environ.get('LAMPON'): l.energy=0
            if v=='O': [q['Emission Strength'].__setattr__('default_value',9) for q in LED]      # 検証用に天井灯を点ける
            else: k.dof.focus_distance,k.dof.aperture_fstop=focus(v,t)
            sc.frame_set(f); bpy.ops.render.render(write_still=True)
