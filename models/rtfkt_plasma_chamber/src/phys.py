"""物理演算 → phys.npz
 剛体(Bullet): 三脚・ボビン・空箱・落ちるカメラ。繊維の塊は動く障害物として押す。
 繊維(位置ベース動力学 PBD): 重力・伸び・曲げ・床/装置との接触・クーロン摩擦。先頭側の一部だけが力を出し、残りは引かれて付いていく。"""
import os,sys,math,numpy as np,time
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from story import *
O={}; rng=np.random.default_rng(21); G=np.array([0,0,-9.81])
# ---------- 繊維 ----------
def collide(X,V0,r,mu,mach=True):
    """床と装置(下半球・台座・ベース円板)から押し出し、接線方向に摩擦をかける。X=今 V0=前"""
    def push(m,n,dep):
        if not m.any(): return
        X[m]+=n*dep[:,None]; d=X[m]-V0[m]; dn=(d*n).sum(-1,keepdims=True); dt=d-dn*n; L=np.linalg.norm(dt,axis=-1,keepdims=True)+1e-9; X[m]-=dt*np.minimum(1,mu*(dep[:,None]+3e-4)/L)
    if mach:
        q=X-np.array([0,0,1.35]); d=np.linalg.norm(q,axis=-1); m=(d<.60)&(X[...,2]<1.36)&(np.hypot(X[...,0],X[...,1])>.30); push(m,q[m]/d[m][:,None],.60-d[m])
        h=np.hypot(X[...,0],X[...,1]); m=(h<.60)&(X[...,2]<.86)&(X[...,2]>.12)&(h>.2); n=np.zeros((m.sum(),3)); n[:,:2]=X[m][:,:2]/h[m][:,None]; push(m,n,.60-h[m])
        m=(h<.765)&(X[...,2]<.10); n=np.zeros((m.sum(),3)); n[:,2]=1; push(m,n,.10-X[m][:,2])
    m=X[...,2]<r; n=np.zeros((m.sum(),3)); n[:,2]=1; push(m,n,(np.broadcast_to(r,X.shape[:2])-X[...,2])[m])
def solve(X,Xp,l,dt,r,fix=None,pos=None,it=10,bend=.25,drag=1.2,mu=.7,acc=None,mach=True):
    """1小ステップ。fix=固定する節点(mask), pos=その位置, acc=外力"""
    v=(X-Xp)*max(0,1-drag*dt); Xn=X+v+(G+(0 if acc is None else acc))*dt*dt; w=np.ones(X.shape[:2]); 
    if fix is not None: Xn[fix]=pos[fix]; w[fix]=0
    for _ in range(it):
        for a in (0,1):       # 伸び(交互に)
            i=np.arange(a,X.shape[1]-1,2); d=Xn[:,i+1]-Xn[:,i]; L=np.linalg.norm(d,axis=-1,keepdims=True)+1e-9; s=w[:,i]+w[:,i+1]+1e-9; c=d*(1-l[:,None,None]/L)/s[...,None]; Xn[:,i]+=c*w[:,i,None]; Xn[:,i+1]-=c*w[:,i+1,None]
        d=Xn[:,2:]-Xn[:,:-2]; L=np.linalg.norm(d,axis=-1,keepdims=True)+1e-9; c=np.where(L<1.9*l[:,None,None],d*(1-1.9*l[:,None,None]/L),0)*bend*.5; Xn[:,:-2]+=c*w[:,:-2,None]; Xn[:,2:]-=c*w[:,2:,None]      # 曲げ
        collide(Xn,X,r,mu,mach)
        if fix is not None: Xn[fix]=pos[fix]
    return Xn,X
def crowd(X,rad=.045,k=.35):
    """混み合いの反発: 格子密度の勾配で塊に厚みを保たせる"""
    P=X.reshape(-1,3); h=.09; q=(P/h); lo=np.floor(q.min(0)).astype(int)-2; sh=tuple(np.floor(q.max(0)).astype(int)-lo+4); 
    if np.prod(sh)>4e6: return np.zeros_like(X)
    from scipy.ndimage import gaussian_filter,map_coordinates
    D=np.zeros(sh); i=np.round(q).astype(int)-lo; np.add.at(D,tuple(i.T),1); D=gaussian_filter(np.minimum(D,40),1.0); g=np.stack(np.gradient(D),-1); c=(q-lo).T; a=-np.stack([map_coordinates(g[...,j],c,order=1) for j in range(3)],-1); n=np.linalg.norm(a,axis=-1,keepdims=True); return (a/(n+1e-6)*np.minimum(n*k*6,14)).reshape(X.shape)
def body():
    n,K=330,48; d0=rng.uniform(0,1.5,n)**1.15; L=rng.uniform(1.2,2.6,n); an=rng.uniform(.05,math.pi-.05,n); q0=.40*rng.uniform(.15,1,n)**.6; ph=rng.uniform(0,6.28,(n,4)); r=rng.choice([.005,.008,.013,.022,.042],n,p=[.28,.27,.22,.14,.09]); l=L/(K-1); u=np.linspace(0,1,K)[None]; drv=np.zeros((n,K),bool); drv[:,[0,1,9,20]]=True; drv[rng.random(n)<.35,20]=False
    def target(t):
        s=head(t)-d0[:,None]-u*L[:,None]; P,b,nn=onpath(s); w=np.sin(np.pi*np.clip(u*.93+.05,0,1))**.5*np.clip(s/.5,.10,1); breathe=1+.25*np.sin(t*2.7-s*3.1); la=q0[:,None]*np.cos(an)[:,None]*w+.09*np.sin(s*4.3+ph[:,:1]-t*2.1)*w; up=q0[:,None]*np.sin(an)[:,None]*w*breathe*1.15; return P+b*la[...,None]+nn*(up+.01)[...,None],s
    t=POUR; X,s=target(t); Xp=X.copy(); f0=int(round((POUR+PRE)*FPS)); f1=int(round((28.4+PRE)*FPS)); out=[]; SUB=6; dt=1/FPS/SUB
    for f in range(f0,f1):
        rep=crowd(X)
        for k in range(SUB):
            t=tau(f)+(k+1)*dt; T_,s=target(t); inside=s<.42; pull=(T_-X)*np.where(drv,150.,3.)[...,None]; ln=np.linalg.norm(pull,axis=-1,keepdims=True); pull*=np.minimum(1,75/(ln+1e-9)); X,Xp=solve(X,Xp,l,dt,r[:,None],inside,T_,8,.45,3.0,.55,pull+rep*np.where(s>.6,1,0)[...,None])
        out.append(X.astype('f4'))
    O.update(body=np.array(out),body_f0=f0,body_r=r)
def trail():
    """這った跡に残る繊維: 先頭から繰り出され、落ちて床に積もる"""
    n,K=46,130; a0=rng.uniform(.9,PL*.8,n); L=rng.uniform(1.2,4.5,n); of=rng.normal(0,.14,n); ph=rng.uniform(0,6.28,(n,3)); r=rng.choice([.0025,.004,.007,.011],n,p=[.35,.35,.2,.1]); l=L/(K-1)*1.02; s=np.minimum(a0[:,None]+np.linspace(0,1,K)[None]*L[:,None],PL-.05); P,b,nn=onpath(s); lat=of[:,None]+.10*np.sin(s*2.3+ph[:,:1])+.06*np.sin(s*6.7+ph[:,1:2]); H=P+b*lat[...,None]+nn*(.06+.16*np.abs(np.sin(s*5+ph[:,2:])))[...,None]
    X=H.copy(); Xp=X.copy(); f0=int(round((POUR+PRE)*FPS)); f1=int(round((36.6+PRE)*FPS)); out=[]; SUB=5; dt=1/FPS/SUB; F=[]
    for f in range(f0,f1):
        for k in range(SUB):
            t=tau(f)+(k+1)*dt; h=head(t)-.55; fix=s>h; X,Xp=solve(X,Xp,l,dt,r[:,None],fix,H,6,.12,1.5,.9)
        if (f-f0)%3==0: out.append(X.astype('f4')); F.append(f)
        if tau(f)>34.2: break
    O.update(trail=np.array(out),trail_f=np.array(F),trail_r=r,trail_s=s)
EX,EY=(np.array([-.35,-4.0])-FX)/np.linalg.norm(np.array([-.35,-4.0])-FX)      # 撮影者の向き
LEG=110      # 履き口(高さ約10cm)から立ち上がる太い束
def standing():
    """背後のもの: 床から持ち上がった太い芯に、繊維が重力で垂れ下がる"""
    n,K=260,44; z0=rng.uniform(.8,3.15,n); z0[:LEG]=rng.uniform(.30,1.35,LEG); a=rng.uniform(0,6.28,n); L=np.minimum(np.clip(z0*rng.uniform(.5,1.05,n),.45,2.2),np.where(rng.random(n)<.96,z0-.62,9)); L=np.maximum(L,.16); L[:LEG]=z0[:LEG]-rng.uniform(.09,.16,LEG); r=rng.choice([.003,.005,.008,.013,.024],n,p=[.25,.3,.25,.14,.06]); l=L/(K-1); ph=rng.uniform(0,6.28,(n,2))
    def root(t,z): 
        lean=.35+.65*ss((t-SEEN+.05)/.9); BN=1.55*lean*(z/3.15)**2.4; w=.036+.12*np.clip((z-.7)/.8,0,1)*np.clip((3.3-z)/1.9,0,1); c=np.stack([FX[0]+.13*np.sin(z*2.1+t*1.1)*np.clip(z-.4,0,1)+EX*BN,FX[1]+.10*np.sin(z*2.5-t*.9)*np.clip(z-.4,0,1)+EY*BN],-1); leg=.12*np.clip((1.0-z)/.55,0,1)*np.where(np.arange(n)%2,1,-1); return np.stack([c[...,0]+w*np.cos(a)-EY*leg,c[...,1]+w*np.sin(a)+EX*leg,z-.45*lean*(z/3.15)**4],-1)
    X=root(33.,z0)[:,None]+np.stack([np.cos(a),np.sin(a),0*a],-1)[:,None]*np.linspace(0,1,K)[None,:,None]*.20+np.array([0,0,-1.])*np.linspace(0,1,K)[None,:,None]*L[:,None,None]*.95; X[...,2]=np.maximum(X[...,2],r[:,None]); Xp=X.copy(); fix=np.zeros((n,K),bool); fix[:,0]=True; f0=int(round((SEEN-2.2+PRE)*FPS)); f1=int(round((DROP+.9+PRE)*FPS)); SUB=6; dt=1/FPS/SUB; out=[]
    for f in range(f0,f1):
        for k in range(SUB): t=tau(f)+(k+1)*dt; pos=X.copy(); pos[:,0]=root(t,z0); X,Xp=solve(X,Xp,l,dt,r[:,None],fix,pos,8,.18,.8,.6,None,False)
        out.append(X.astype('f4'))
    O.update(stand=np.array(out),stand_f0=f0,stand_r=r)
def creep(LIE,Q):
    """倒れたカメラへ: 先端だけが前へ引かれ、残りは床を引きずられる"""
    n,K=72,64; fw=np.array(Q@Vector((0,0,-1))); fw[2]=0; fw/=np.linalg.norm(fw); sd=np.array([fw[1],-fw[0],0]); L=rng.uniform(1.7,2.7,n); l=L/(K-1); r=rng.choice([.003,.005,.008,.013],n,p=[.3,.35,.25,.1]); dl=rng.uniform(0,1.0,n); ph=rng.uniform(0,6.28,(n,2)); side=np.where(rng.random(n)<.72,1,-1)
    st=np.array(LIE)+sd*(side*rng.uniform(.95,1.5,n))[:,None]+fw*rng.uniform(-.2,1.5,n)[:,None]; st[:,2]=.01; tp=np.array(LIE)+fw*(.11+.05*rng.random(n))[:,None]+sd*rng.normal(0,.05,n)[:,None]; tp[:,2]=rng.uniform(.03,.14,n); back=sd*side[:,None]
    X=st[:,None]+back[:,None]*np.linspace(0,1,K)[None,:,None]*L[:,None,None]; X[...,2]=r[:,None]; Xp=X.copy(); f0=int(round((CREEP-.1+PRE)*FPS)); SUB=6; dt=1/FPS/SUB; out=[]
    for f in range(f0,N):
        for k in range(SUB):
            t=tau(f)+(k+1)*dt; g=np.array([ss((t-CREEP-q)/1.25) for q in dl])[:,None]; w=st*(1-g)+tp*g+fw*(.28*np.sin(np.pi*g[:,0])*np.sin(ph[:,0]))[:,None]+np.array([0,0,1.])*(.05*np.sin(np.pi*g[:,0])*np.abs(np.sin(ph[:,1]+t*6)))[:,None]; pos=X.copy(); pos[:,0]=w; fix=np.zeros((n,K),bool); fix[:,0]=True; X,Xp=solve(X,Xp,l,dt,r[:,None],fix,pos,8,.2,2.,.5,None,False)
        out.append(X.astype('f4'))
    O.update(creep=np.array(out),creep_f0=f0,creep_r=r)
def tow(p0,p1):
    """引出し口と巻取機の間にたるんだ繊維束。装置の揺れ(2.1Hz)で振れる"""
    n,K=5,40; L=np.linalg.norm(p1-p0)*np.array([1.06,1.09,1.05,1.12,1.075]); l=L/(K-1); u=np.linspace(0,1,K)[None,:,None]; X=np.repeat(p0*(1-u)+p1*u,n,0); X=X+rng.normal(0,.002,X.shape); X[:,:,2]-=.15*np.sin(np.pi*u[...,0]); Xp=X.copy(); fix=np.zeros((n,K),bool); fix[:,[0,-1]]=True; out=[]; SUB=5; dt=1/FPS/SUB; r=np.full(n,.0035)
    for f in range(-90,N):
        for k in range(SUB): t=tau(f)+(k+1)*dt; pos=X.copy(); pos[:,0]=p0+np.array([shake(t),0,0]); pos[:,-1]=p1; X,Xp=solve(X,Xp,l,dt,r[:,None],fix,pos,10,.1,.5,.5,None,False)
        if f>=0 and f%1==0: out.append(X.astype('f4'))
    O.update(tow=np.array(out),tow_r=r)
# ---------- 剛体 ----------
def rigid():
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.render.fps=FPS; bpy.ops.rigidbody.world_add(); w=sc.rigidbody_world; w.substeps_per_frame=40; w.solver_iterations=40
    def add(o,ty,shape,m=1,fr=.6,re=.15,mar=.001):
        bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.rigidbody.object_add(type=ty); b=o.rigid_body; b.collision_shape=shape; b.mass=m; b.friction=fr; b.restitution=re; b.use_margin=True; b.collision_margin=mar; b.linear_damping=.04; b.angular_damping=.08; o.select_set(False); return o
    def mesh(n,v,f,loc=(0,0,0)): me=bpy.data.meshes.new(n); me.from_pydata(v,[],f); o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); o.location=loc; return o
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,-.5)); bpy.context.object.scale=(40,40,1); add(bpy.context.object,'PASSIVE','BOX',fr=.7,re=.3); f0=int(round((22+PRE)*FPS))
    ob={}
    # 三脚: 重心は高さ約1.0m(カメラ側が重い)
    cz=1.0; v=[(.44*math.cos(math.radians(a)),.44*math.sin(math.radians(a)),0-cz) for a in(90,210,330)]+[(.05*x,.14*y,z-cz) for x in(-1,1) for y in(-1,1) for z in(1.34,1.49)]
    ob['tripod']=add(mesh('tripod',v,[]),'ACTIVE','CONVEX_HULL',6.5,.55,.12); ob['tripod'].location=(CPOS.x,CPOS.y,cz+.001)
    for i,(x,y,z) in enumerate(BOB): bpy.ops.mesh.primitive_cylinder_add(radius=.112,depth=.236,location=(x,y,z+.119)); ob[f'bob{i}']=add(bpy.context.object,'ACTIVE','CYLINDER',2.2,.45,.25)
    bpy.ops.mesh.primitive_cube_add(size=1,location=(2.95,-3.75,.151)); o=bpy.context.object; o.scale=(.42,.34,.30); o.rotation_euler.z=.3; ob['carton']=add(o,'ACTIVE','BOX',.7,.5,.1)
    for i,(dd,rr) in enumerate(((.25,.27),(.75,.33),(1.35,.33),(2.0,.26))):     # 繊維の塊 = 押しのける動く球
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rr); o=add(bpy.context.object,'PASSIVE','SPHERE',50,.8,0); o.rigid_body.kinematic=True
        for f in range(f0-2,int((29+PRE)*FPS)): P,b,nn=onpath(np.array(head(tau(f))-dd)); o.location=Vector(P)+Vector(nn)*rr*.55 if head(tau(f))>dd else Vector((0,0,1.4)); o.keyframe_insert('location',frame=f)
    # 手から離れたカメラ
    bpy.ops.mesh.primitive_cube_add(size=1); o=bpy.context.object; o.scale=(.10,.13,.24); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True); ob['cam']=add(o,'ACTIVE','CONVEX_HULL',1.1,.55,.32); o.rotation_mode='QUATERNION'; fd=int(round((DROP+PRE)*FPS)); last=None
    spin=Quaternion((.25,1,.15),.16)
    for f in range(f0-2,fd+3):
        p,q,_=hand(tau(f)); k=max(0,f-fd+2)
        if k: q=q@Quaternion(spin.axis,spin.angle*k*.9); p=p+Vector((.01,.012,-.004))*k
        if last and q.dot(last)<0: q.negate()
        last=q; o.location=p; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    b=o.rigid_body; b.kinematic=True; b.keyframe_insert('kinematic',frame=fd+2); b.kinematic=False; b.keyframe_insert('kinematic',frame=fd+3)
    w.point_cache.frame_start=f0-2; w.point_cache.frame_end=N; R={k:np.zeros((N,7),'f4') for k in ob}
    for f in range(f0-2,N):
        sc.frame_set(f)
        for k,x in ob.items(): m=x.matrix_world; q=m.to_quaternion(); R[k][f]=(*m.translation,*q)
    for k in R: R[k][:f0-1]=R[k][f0-1]; O['rb_'+k]=R[k]
    p=R['cam'][int((CREEP+PRE)*FPS)]; return Vector(p[:3]),Quaternion(p[3:])
if __name__=='__main__':
    T=time.time(); lie,q=rigid(); print('rigid %.0fs'%(time.time()-T),'camera at',[round(x,2) for x in lie],'view',[round(x,2) for x in q@Vector((0,0,-1))],'tripod up',(Quaternion(O['rb_tripod'][-1][3:])@Vector((0,0,1)))[2])
    for k in ('bob0','bob3','bob4','carton'): print(k,O['rb_'+k][0][:3].round(2),'->',O['rb_'+k][-1][:3].round(2))
    for g in (body,trail,standing,lambda:creep(lie,q),lambda:tow(np.array([.88,.29,.862])+np.array([.05,.016,-.02]),np.array([1.80,.60,.88]))): T=time.time(); g(); print('%.0fs'%(time.time()-T),flush=True)
    for k in ('body','trail','stand','creep','tow'): a=O[k]; print(k,a.shape,'nan' if np.isnan(a).any() else 'ok','z',a[...,2].min().round(3),a[...,2].max().round(2),'stretch %.3f'%np.max(np.linalg.norm(np.diff(a[-1],axis=1),axis=-1).sum(1)/ (np.linalg.norm(np.diff(a[0],axis=1),axis=-1).sum(1)+1e-9)))
    np.savez(sys.argv[1],**O)
