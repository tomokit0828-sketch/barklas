"""筋肉標本。利用者提供の人体モデル(CloneX)の体表を、起始・停止に沿って走らせた筋へ割り当て、膨らみ・線維の向き・腱・溝を付け、胎児の姿勢に曲げる。
python body.py clone.npz out.npz   (clone.npz = 頂点・面・骨・重み。素材も結果もリポジトリには含めない)"""
import sys,math,numpy as np
from scipy.spatial import cKDTree
d=np.load(sys.argv[1]); N=[str(x) for x in d['bones']]; HD,TL,PA=d['head'],d['tail'],d['parent']; J=lambda n:HD[N.index(n)]
nz=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
# ---------- 1. 服の段差を消した閉じた体表 ----------
def surface(vox=.0052):
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; V=[];F=[];W=[];b=0
    for k in ('suit','head'):
        f=d[k+'_f'][:,:3]; f=f[d[k+'_m']==0]; V.append(d[k+'_v']); F.append(f+b); W.append(d[k+'_w']); b+=len(V[-1])
    V,F,W=np.vstack(V),np.vstack(F),np.vstack(W); ev=d['eyes_v']; X,Y=[V],[F]; b=len(V)
    for s in(-1,1):      # 眼は作らない: 眼窩を球で塞ぎ、その上に眼輪筋を張る
        c=ev[ev[:,0]*s>0].mean(0)+np.array([0,.012,0]); bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=.047,location=c); o=bpy.context.object; me=o.data; q=np.array([o.matrix_basis@v.co for v in me.vertices]); g=[]; [g.extend([(p[0],p[i],p[i+1]) for i in range(1,len(p)-1)]) for p in (list(x.vertices) for x in me.polygons)]; X.append(q); Y.append(np.array(g)+b); b+=len(q); bpy.data.objects.remove(o)
    X,Y=np.vstack(X),np.vstack(Y); me=bpy.data.meshes.new('b'); me.from_pydata(X.tolist(),[],Y.tolist()); o=bpy.data.objects.new('b',me); sc.collection.objects.link(o); m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox; m.adaptivity=0; s=o.modifiers.new('s','SMOOTH'); s.iterations=9; s.factor=.5
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P=np.array([v.co for v in e.vertices]); Q=np.array([p.vertices[:] for p in e.polygons]); return P,Q,V,W
P,Q,V0,W0=surface(); print('surface',P.shape,Q.shape)
E_=np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,3]],Q[:,[3,0]]]); import scipy.sparse as sp
A=sp.coo_matrix((np.ones(len(E_)*2),(np.r_[E_[:,0],E_[:,1]],np.r_[E_[:,1],E_[:,0]])),shape=(len(P),)*2).tocsr(); A.data[:]=1; nc,lab=sp.csgraph.connected_components(A); big=np.argmax(np.bincount(lab)); keep=lab==big; print('components',nc,'kept',keep.mean().round(3))
ix=np.cumsum(keep)-1; Q=ix[Q[keep[Q].all(1)]]; P=P[keep]; A=A[keep][:,keep]; L=sp.diags(1/np.asarray(A.sum(1)).ravel())@A
def normals(P): a=np.cross(P[Q[:,2]]-P[Q[:,0]],P[Q[:,3]]-P[Q[:,1]]); n=np.zeros_like(P); [np.add.at(n,Q[:,i],a) for i in range(4)]; return nz(n)
dd,ii=cKDTree(V0).query(P,k=5); w=1/(dd+1e-4)**2; w/=w.sum(1,keepdims=True); W=(W0[ii]*w[...,None]).sum(1)
for _ in range(6): W=L@W
W/=W.sum(1,keepdims=True)
# ---------- 2. 筋の走行 (左側で定義し、右は鏡映) ----------
KT=cKDTree(P); NM=normals(P); MU=[]
SH,EL,WR=J('lShldrBend'),J('lForearmBend'),J('lHand'); HP,KN,AN=J('lThighBend'),J('lShin'),J('lFoot'); SH=SH*.75+EL*.25-(EL-SH)*.25
def limb(a,b,t,ang):      # ang: 0=前 90=外 180=後 270=内
    x=nz(b-a); f=np.array([0,-1.,0]); f=nz(f-x*(f@x)); l=np.array([1.,0,0]); l=nz(l-x*(l@x)-f*(l@f)); r=math.radians(ang); return a+(b-a)*t+(f*math.cos(r)+l*math.sin(r))*.11
def trunk(z,ang): r=math.radians(ang); return np.array([.22*math.sin(r),-.045-.22*math.cos(r),z])
def fx(x,z): return np.array([x,-.30,z])
def bx(x,z): return np.array([x,.25,z])
def snap(p):
    """軸の外側の点 → 体表。体の内側(軸)へ向けて最初に当たる面を近似"""
    return P[KT.query(p)[1]]
def cast(p,c): x=np.linspace(0,1,60)[:,None]; q=p+(c-p)*x; dist,i=KT.query(q); k=np.argmax(dist<.007) if (dist<.007).any() else np.argmin(dist); return P[i[k]]
AR=lambda t,a:cast(limb(SH,EL,t,a),SH+(EL-SH)*t); FA=lambda t,a:cast(limb(EL,WR,t,a),EL+(WR-EL)*t); TH=lambda t,a:cast(limb(HP,KN,t,a),HP+(KN-HP)*t); LE=lambda t,a:cast(limb(KN,AN,t,a),KN+(AN-KN)*t)
TR=lambda z,a:cast(trunk(z,a),np.array([0,-.045,z])); FR=lambda x,z:cast(fx(x,z),np.array([x,0,z])); BK=lambda x,z:cast(bx(x,z),np.array([x,-.05,z])); HE=np.array([0,-.02,1.50])
def HD_(x,z,y=None): return cast(np.array([x*1.0,-.30,z]),np.array([x*.8,-.02,z])) if y is None else cast(np.array([x+.12,y,z]),np.array([0,y,z]))
def line(pts,n=26):
    pts=np.array(pts); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; q=np.linspace(0,s[-1],n); X=np.stack([np.interp(q,s,pts[:,i]) for i in range(3)],-1)
    for _ in range(3): X=P[KT.query(X)[1]]; X[1:-1]=(X[:-2]+2*X[1:-1]+X[2:])/4      # 体表に沿わせる
    return X
def mus(name,lines,w,t0=.08,t1=.12,amp=.30,kind=0,dens=0):
    """lines: 線維の走行(複数なら扇状)。w=幅[m] t0,t1=起始・停止側の腱の割合 kind 0=筋 1=腱膜 2=骨・軟骨"""
    X=[line(l) for l in lines]
    if len(X)>1:
        Y=[]
        for a,b in zip(X,X[1:]): Y+=[line(a+(b-a)*k) for k in np.linspace(0,1,dens or 5)[:-1]]
        X=Y+[X[-1]]
    for s in(1,-1): MU.append((name+('.L' if s>0 else '.R'),[x*np.array([s,1,1]) for x in X],w,t0,t1,amp,kind))
Z=lambda k:J(k)[2]; sh,cl,pe=Z('chestUpper'),Z('neckLower'),Z('pelvis')
# 頸・胸・腹
mus('胸鎖乳突筋',[[HD_(0,1.415,.005),cast(np.array([.10,-.12,1.36]),np.array([0,-.02,1.36])),FR(.016,1.298)]],.013,.06,.12,.45)
mus('胸骨舌骨筋',[[cast(np.array([.006,-.2,1.385]),np.array([.004,0,1.385])),FR(.008,1.305)]],.008)
mus('斜角筋',[[cast(np.array([.10,-.03,1.385]),np.array([0,-.02,1.385])),FR(.05,1.295)]],.011)
mus('大胸筋 鎖骨部',[[FR(.022,1.283),AR(.42,320)],[FR(.05,1.284),AR(.40,335)],[FR(.082,1.280),AR(.36,350)]],.011,.03,.16,.5)
mus('大胸筋 胸肋部',[[FR(.010,1.262),AR(.36,315)],[FR(.009,1.225),AR(.33,308)],[FR(.011,1.185),AR(.30,300)],[FR(.030,1.158),AR(.27,295)]],.014,.05,.18,.5)
for i,z in enumerate((1.165,1.138,1.112,1.086,1.062)): mus(f'前鋸筋 {i+1}',[[TR(z,52+2*i),TR(z+.030,84)]],.0095,.05,.05,.6)
for i,(a,b) in enumerate(((1.140,1.098),(1.092,1.052),(1.046,1.006),(1.0,.880))): mus(f'腹直筋 {i+1}',[[FR(.017,a),FR(.017,b)],[FR(.036,a),FR(.034 if i<3 else .018,b)]],.012,.10,.10 if i<3 else .22,.45,dens=3)
mus('外腹斜筋',[[TR(1.118,66),TR(1.02,36)],[TR(1.09,76),TR(.985,38)],[TR(1.06,86),TR(.955,44)],[TR(1.03,98),TR(.945,66)],[TR(1.01,110),TR(.945,92)]],.013,.08,.10,.35)
mus('腹直筋鞘(下部)',[[TR(.985,34),FR(.02,.905)],[TR(.95,48),FR(.03,.890)]],.012,0,0,.05,1)
# 背
mus('僧帽筋 上部',[[BK(.012,1.425),cast(np.array([.06,.2,1.34]),np.array([.03,0,1.33])),cast(SH+np.array([.0,.12,.12]),SH)],[BK(.008,1.36),cast(SH+np.array([.0,.16,.09]),SH)]],.014,.04,.10,.4)
mus('僧帽筋 中部',[[BK(.006,1.318),BK(.108,1.283)],[BK(.006,1.27),BK(.100,1.268)]],.014,.12,.10,.35)
mus('僧帽筋 下部',[[BK(.006,1.24),BK(.085,1.258)],[BK(.005,1.18),BK(.072,1.250)],[BK(.005,1.12),BK(.060,1.240)]],.012,.08,.16,.35)
mus('棘下筋',[[BK(.055,1.222),cast(SH+np.array([.02,.15,.01]),SH)],[BK(.062,1.188),cast(SH+np.array([.02,.15,-.01]),SH)]],.013,.05,.15,.5)
mus('大円筋',[[BK(.074,1.158),AR(.22,215)]],.016,.05,.12,.55)
mus('広背筋',[[BK(.07,1.140),AR(.16,235)],[BK(.045,1.10),TR(1.17,118),AR(.16,245)],[BK(.045,1.04),TR(1.13,112),AR(.16,252)],[BK(.05,.985),TR(1.09,108),AR(.17,258)]],.015,.22,.10,.4)
mus('胸腰筋膜',[[BK(.004,1.09),BK(.042,1.05)],[BK(.004,1.02),BK(.045,.985)],[BK(.004,.965),BK(.045,.945)]],.014,0,0,.05,1)
mus('脊柱起立筋',[[BK(.022,.945),BK(.024,1.10)]],.016,.25,.10,.5)
# 上肢
mus('三角筋 前部',[[FR(.088,1.284),AR(.50,60)],[cast(SH+np.array([.01,-.10,.10]),SH),AR(.52,72)]],.015,.06,.15,.55)
mus('三角筋 中部',[[cast(SH+np.array([.03,-.03,.14]),SH),AR(.53,82)],[cast(SH+np.array([.03,.03,.14]),SH),AR(.53,95)]],.015,.06,.15,.6)
mus('三角筋 後部',[[cast(SH+np.array([.01,.10,.10]),SH),AR(.52,108)],[BK(.092,1.262),AR(.50,122)]],.014,.12,.15,.55)
mus('上腕二頭筋 長頭',[[AR(.24,18),AR(.62,14),FA(.03,350)]],.015,.12,.20,.65); mus('上腕二頭筋 短頭',[[AR(.24,338),AR(.62,340),FA(.03,338)]],.014,.12,.20,.65)
mus('上腕筋',[[AR(.52,52),AR(.99,34)]],.012,.05,.12,.5); mus('上腕三頭筋 外側頭',[[AR(.30,132),AR(.62,138),AR(.98,172)]],.016,.05,.32,.6); mus('上腕三頭筋 長頭',[[AR(.12,205),AR(.55,205),AR(.98,182)]],.017,.06,.34,.6); mus('上腕三頭筋 内側頭',[[AR(.60,250),AR(.98,205)]],.012,.05,.2,.45)
for n,a0,a1,w,te,s0 in (('腕橈骨筋',48,28,.013,.42,-.14),('長橈側手根伸筋',78,62,.011,.46,-.05),('短橈側手根伸筋',98,84,.010,.44,.04),('総指伸筋',122,108,.012,.42,.03),('小指伸筋',142,128,.007,.42,.05),('尺側手根伸筋',160,150,.011,.36,.03),('尺側手根屈筋',212,232,.012,.34,.02),('長掌筋',318,322,.009,.52,.02),('橈側手根屈筋',342,346,.012,.46,.02),('浅指屈筋',268,290,.013,.36,.04),('円回内筋',5,20,.012,.1,.0)):
    mus(n,[[AR(1+s0,a0) if s0<0 else FA(s0,a0),FA(.45,(a0+a1)/2),FA(.98 if n!='円回内筋' else .42,a1)]],w,.05,te,.55)
kn=[('lIndex1','lIndex3'),('lMid1','lMid3'),('lRing1','lRing3'),('lPinky1','lPinky3')]; dr=nz(np.array([.7,0,.7]))
def dors(p,s=1): return cast(p+dr*.06*s,p)
for i,(a,b) in enumerate(kn): mus(f'指伸筋腱 {i+1}',[[FA(.97,108),dors(J(a)),dors(J(b))]],.0030,0,0,.5,1); mus(f'背側骨間筋 {i+1}',[[dors(J('lHand')*.75+J(a)*.25+np.array([0,-.008,0])),dors(J(a)*.92+J('lHand')*.08+np.array([0,-.010,0]))]],.005,.1,.2,.4); mus(f'指屈筋腱 {i+1}',[[dors(J('lHand'),-1),dors(J(a),-1),dors(J(b),-1)]],.0045,0,0,.4,1)
mus('母指球筋',[[dors(J('lHand'),-1),dors(J('lThumb2'),-1)]],.013,.08,.18,.6); mus('長母指伸筋腱',[[FA(.93,85),dors(J('lThumb2')),dors(J('lThumb3'))]],.0032,0,0,.5,1); mus('小指球筋',[[dors(J('lHand')+np.array([0,.012,0]),-1),dors(J('lPinky1'),-1)]],.010,.08,.15,.5)
# 殿部・大腿
mus('中殿筋',[[TR(.955,82),TH(.06,92)],[TR(.958,105),TH(.05,102)],[TR(.95,128),TH(.05,112)]],.015,.06,.15,.45)
mus('大殿筋',[[BK(.028,.945),TH(.10,118)],[BK(.016,.915),TH(.17,122)],[BK(.012,.88),TH(.24,128)],[BK(.022,.848),TH(.28,138)]],.016,.10,.12,.5)
mus('大腿筋膜張筋',[[TR(.945,62),TH(.24,72)]],.015,.05,.15,.5); mus('腸脛靱帯',[[TH(.26,84),TH(.98,88)]],.013,0,0,.05,1)
mus('縫工筋',[[TR(.935,52),TH(.15,20),TH(.42,325),TH(.75,288),LE(.05,300)]],.0105,.04,.12,.5); mus('腸腰筋',[[TR(.90,35),TH(.13,335)]],.012,.05,.1,.3); mus('恥骨筋',[[FR(.02,.868),TH(.17,318)]],.012,.05,.1,.35)
mus('長内転筋',[[FR(.014,.856),TH(.42,300)]],.014,.08,.12,.45); mus('薄筋',[[TH(.05,268),TH(.55,266),LE(.05,282)]],.011,.05,.24,.4); mus('大内転筋',[[TH(.06,245),TH(.55,255)]],.015,.05,.2,.4)
mus('大腿直筋',[[TR(.92,46),TH(.35,8),TH(.70,6),TH(.90,3)]],.018,.10,.26,.55); mus('外側広筋',[[TH(.10,72),TH(.50,58),TH(.93,38)],[TH(.22,88),TH(.60,78),TH(.94,56)]],.017,.05,.16,.55); mus('内側広筋',[[TH(.42,322),TH(.72,322),TH(.97,330)],[TH(.60,302),TH(.80,304),TH(.98,315)]],.016,.05,.12,.65)
mus('大腿二頭筋',[[TH(.18,165),TH(.55,150),TH(.92,128),LE(.04,115)]],.018,.08,.20,.55); mus('半腱様筋',[[TH(.18,192),TH(.55,200),TH(.95,232),LE(.06,275)]],.013,.08,.32,.55); mus('半膜様筋',[[TH(.30,222),TH(.65,222),TH(.97,240)]],.014,.12,.15,.5)
mus('膝蓋骨と膝蓋腱',[[TH(.95,2),LE(.0,0),LE(.13,356)]],.013,0,0,.55,2)
# 下腿・足
mus('前脛骨筋',[[LE(.07,28),LE(.40,24),LE(.70,8),LE(.97,335)]],.014,.05,.36,.55); mus('脛骨(内側面)',[[LE(.12,338),LE(.50,335),LE(.90,318)]],.011,0,0,.1,2); mus('長趾伸筋',[[LE(.07,52),LE(.55,46),LE(.97,20)]],.009,.05,.42,.5); mus('長腓骨筋',[[LE(.06,80),LE(.50,82),LE(.92,108)]],.011,.05,.42,.55)
mus('腓腹筋 外側頭',[[TH(.95,152),LE(.22,150),LE(.46,162)]],.022,.08,.16,.65); mus('腓腹筋 内側頭',[[TH(.95,212),LE(.24,212),LE(.52,200)]],.024,.08,.16,.70); mus('ヒラメ筋 外側',[[LE(.20,112),LE(.50,126),LE(.74,165)]],.012,.05,.2,.4); mus('ヒラメ筋 内側',[[LE(.25,252),LE(.55,238),LE(.76,196)]],.013,.05,.2,.4); mus('踵骨腱',[[LE(.52,181),LE(.98,180)]],.010,0,0,.5,1)
FT=lambda x,y,z=.14:cast(np.array([AN[0]+x,y,z]),np.array([AN[0]+x,y,.0]))
for i,x in enumerate((-.012,.004,.017,.030,.041)): mus(f'趾伸筋腱 {i+1}',[[FT(.0,.0),FT(x*.7+.010,-.05),FT(x+.018,-.115)]],.0034,0,0,.5,1)
mus('短趾伸筋',[[FT(.022,.0),FT(.028,-.055)]],.011,.05,.25,.45); mus('母趾外転筋',[[cast(np.array([.08,.03,.03]),AN),cast(np.array([.10,-.08,.025]),np.array([AN[0]+.02,-.08,.02]))]],.012,.05,.25,.5)
# 頭部 (眼は無い。眼輪筋が閉じている)
ey=d['eyes_v']; ec=ey[ey[:,0]>0].mean(0)
def ring(cx,cz,a,b): return [cast(np.array([cx+a*math.cos(t),-.35,cz+b*math.sin(t)]),np.array([cx+a*math.cos(t),0,cz+b*math.sin(t)])) for t in np.linspace(0,2*math.pi,17)]
for k,(a,b) in enumerate(((.034,.030),(.024,.021),(.014,.012),(.005,.004))): mus(f'眼輪筋 {k+1}',[ring(ec[0],ec[2],a,b)],.0062,0,0,.35)
ez=ec[2]; mz=J('LipBelow')[2]+.010 if 'LipBelow' in N else 1.375
mus('前頭筋',[[FR(.012,ez+.036),HD_(.014,ez+.085)],[FR(.032,ez+.038),HD_(.036,ez+.083)],[FR(.056,ez+.032),HD_(.058,ez+.072)]],.010,.05,.25,.25); mus('帽状腱膜',[[HD_(.02,ez+.10),cast(np.array([.02,-.02,1.80]),HE),cast(np.array([.02,.20,1.58]),HE)],[HD_(.06,ez+.09),cast(np.array([.08,-.01,1.76]),HE),cast(np.array([.07,.18,1.56]),HE)]],.022,0,0,.02,1); mus('後頭筋',[[cast(np.array([.03,.25,1.47]),HE),cast(np.array([.03,.22,1.53]),HE)]],.018,.1,.2,.3)
mus('側頭筋',[[HD_(0,ez+.075,-.05),HD_(0,ez-.005,-.045)],[HD_(0,ez+.082,-.02),HD_(0,ez-.005,-.04)],[HD_(0,ez+.060,.015),HD_(0,ez-.004,-.035)]],.011,.10,.20,.35); mus('咬筋',[[HD_(0,ez-.018,-.045),HD_(0,mz-.004,-.030)],[HD_(0,ez-.018,-.030),HD_(0,mz-.002,-.018)]],.010,.12,.08,.55)
mus('大頬骨筋',[[cast(np.array([.10,-.10,ez-.030]),np.array([0,-.03,ez-.03])),FR(.022,mz+.002)]],.0045,.1,.12,.5); mus('小頬骨筋',[[FR(.052,ez-.036),FR(.015,mz+.010)]],.0036,.1,.1,.5); mus('上唇挙筋',[[FR(.026,ez-.034),FR(.010,mz+.012)]],.0045,.1,.1,.45); mus('鼻筋',[[FR(.010,ez-.020),FR(.004,ez-.030)]],.006,.1,.3,.25)
for k,(a,b) in enumerate(((.018,.010),(.009,.004))): MU.append((f'口輪筋 {k+1}',[line(ring(0,mz,a,b))],.0045,0,0,.4,0))
mus('口角下制筋',[[FR(.020,mz-.004),FR(.018,mz-.026)]],.0055,.05,.15,.4); mus('頬筋',[[FR(.046,mz+.010),FR(.022,mz+.0)]],.007,.05,.05,.25); mus('オトガイ筋',[[FR(.005,mz-.012),FR(.006,mz-.028)]],.006,.05,.1,.35)
print('muscles',len(MU),'names',len({m[0].split('.')[0].rstrip(' 0123456789') for m in MU}))
# ---------- 3. 体表の点 → どの筋か、筋の中の位置 ----------
n=len(P); b1=np.full(n,9.); b2=np.full(n,9.); ID=np.zeros(n,int); U=np.zeros(n); C=np.zeros(n); LEN=np.ones(n)
for m,(nm,X,w,*_) in enumerate(MU):
    S=[];T_=[];u=[];k=[]
    for a,x in enumerate(X):
        q=np.linspace(0,len(x)-1,90); y=np.stack([np.interp(q,np.arange(len(x)),x[:,i]) for i in range(3)],-1); S.append(y); T_.append(nz(np.gradient(y,axis=0))); u.append(q/(len(x)-1)); k.append(np.full(90,a))
    S,T_,u,k=map(np.concatenate,(S,T_,u,k)); r,i=cKDTree(S).query(P,distance_upper_bound=w*3.2); ok=np.isfinite(r); j=i[ok]; q=np.where(ok)[0]; wl=w*(.55+.45*np.sin(np.pi*np.clip(u[j]*.86+.07,0,1))) if len(X)==1 and MU[m][6]!=1 else w; x=r[ok]/wl; side=np.einsum('ij,ij->i',P[q]-S[j],np.cross(NM[q],T_[j])); c=k[j]*w*1.4+side; L_=np.linalg.norm(np.diff(X[len(X)//2],axis=0),axis=1).sum()
    nw=x<b1[q]; g=q[nw]; b2[g]=b1[g]; b1[g]=x[nw]; ID[g]=m; U[g]=u[j][nw]; C[g]=c[nw]; LEN[g]=L_; o=q[~nw]; b2[o]=np.minimum(b2[o],x[~nw])
near=b1<2.2; print('covered',near.mean().round(3)); near=b1<2.6
mg=np.clip((b2-b1)/.42,0,1); prof=np.sqrt(1-(1-mg)**2)*np.clip((2.1-b1)/.9,0,1)                    # 筋どうしの境目で0 = 溝
WD=np.array([m[2] for m in MU]); AM=np.array([m[5] for m in MU]); KD=np.array([m[6] for m in MU]); T0=np.array([m[3] for m in MU]); T1=np.array([m[4] for m in MU])
belly=np.where(KD[ID]>0,1,np.sin(np.pi*np.clip(U*.9+.05,0,1))**.6); rs=np.random.default_rng(3); jag=(.0045*np.sin(C*1300+ID)+.003*np.sin(C*3100+ID*2))/LEN
ten=np.maximum(np.where(T0[ID]>0,1-np.clip((U-jag-T0[ID]*.12)/(.55*T0[ID]+.03),0,1),0),np.where(T1[ID]>0,np.clip((U+jag-(1-T1[ID]*.62))/(.55*T1[ID]+.03),0,1),0)); ten=np.where(KD[ID]>0,.9,ten)
for _ in range(2): ten=.5*ten+.5*(L@ten)
fas=np.clip(1-prof*1.5,0,1)
hgt=1.35*AM[ID]*WD[ID]*prof*belly*(1-.35*ten)*near; hgt=.7*hgt+.3*(L@hgt); lo=hgt.copy()
for _ in range(90): lo=L@lo
hgt=hgt-lo      # 起伏は平均ゼロ: 元データの体型(輪郭・頭身)は変えない
# ---------- 4. 胎児の姿勢 (双対四元数で曲げる: 関節が痩せない) ----------
def Rv(ax,deg): ax=nz(np.array(ax,float)); a=math.radians(deg); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def quat(R):
    from scipy.spatial.transform import Rotation as Ro; q=Ro.from_matrix(R).as_quat(); return q[[3,0,1,2]]
def qm(a,b): w,x,y,z=a.T if a.ndim>1 else a; W_,X,Y,Z_=b.T if b.ndim>1 else b; return np.stack([w*W_-x*X-y*Y-z*Z_,w*X+x*W_+y*Z_-z*Y,w*Y-x*Z_+y*W_+z*X,w*Z_+x*Y-y*X+z*W_],-1)
def pose(rot):
    G={}; order=[]
    def go(i):
        if i in G: return G[i]
        p=PA[i]; Rp,tp=(np.eye(3),np.zeros(3)) if p<0 or N[i]=='hip' else go(p); R=rot.get(N[i],np.eye(3)); h=HD[i]; G[i]=(Rp@R,Rp@(h-R@h)+tp); return G[i]
    [go(i) for i in range(len(N))]; q0=np.array([quat(G[i][0]) for i in range(len(N))]); t=np.array([G[i][1] for i in range(len(N))])
    q0*=np.where((q0@q0[N.index('hip')])[:,None]<0,-1,1); dq=.5*qm(np.concatenate([np.zeros((len(N),1)),t],1),q0); a=W@q0; b=W@dq; l=np.linalg.norm(a,axis=1,keepdims=True); a/=l; b/=l; R3=lambda q,v:v+2*np.cross(q[:,1:],np.cross(q[:,1:],v)+q[:,:1]*v); tr=2*(a[:,:1]*b[:,1:]-b[:,:1]*a[:,1:]+np.cross(a[:,1:],b[:,1:])); return R3(a,P)+tr
def fetal(v):
    j=np.random.default_rng(40+v); e=lambda s:j.normal(0,s); X=(1,0,0); r={}
    for b,a in (('abdomenLower',20),('abdomenUpper',21),('chestLower',16),('chestUpper',13),('neckLower',13),('neckUpper',10),('head',13)): r[b]=Rv((1,.0,e(.05)),a+e(1.5))
    r['hip']=Rv(X,-30)
    for s,c in((1,'l'),(-1,'r')):
        k=1 if (s>0)==(v%2==0) else 0
        r[c+'ThighBend']=Rv((1,0,0),-(131+5*k+e(2)))@Rv((0,1,0),s*(9+2*k)); r[c+'Shin']=Rv((1,.05*s,0),156+e(2)); r[c+'Foot']=Rv((1,0,.2*s*(1 if k else -.4)),26+e(4))
        ad=nz(EL*np.array([s,1,1])-SH*np.array([s,1,1])); r[c+'Collar']=Rv((0,0,1),-s*(16))
        dn=Rv((0,1,0),s*(38)); r[c+'ShldrBend']=Rv((1,0,0),-(58+9*k+e(3)))@Rv((0,0,1),-s*(16+4*k))@dn
        fd=nz(WR*np.array([s,1,1])-EL*np.array([s,1,1])); ax=np.cross(fd,np.array([0,-1.,0])); r[c+'ForearmBend']=Rv(ax,122+8*k+e(4)); r[c+'Hand']=Rv(ax,22+e(6))
        for fi in('Index','Mid','Ring','Pinky'):
            for q,a in((1,42),(2,48),(3,34)): r[f'{c}{fi}{q}']=Rv(-np.cross(fd,np.array([s*.7,0,.7])),a+e(6))
    return r
def sockets():
    """ケーブルの差し込み口: (種類, 半径mm, 立位での位置)。左右は鏡映"""
    o=[('spine',19,BK(0,z)) for z in np.linspace(.955,1.335,8)]+[('umb',30,FR(0,1.035)),('head',25,cast(np.array([0,-.02,1.9]),HE)),('head',21,cast(np.array([0,.3,1.53]),HE))]
    for k,r_,p in (('head',17,HD_(0,1.545,-.03)),('limb',19,AR(.30,85)),('small',13,AR(.66,110)),('limb',16,FA(.28,95)),('small',11,FA(.78,110)),('limb',22,TH(.34,85)),('limb',18,TH(.74,70)),('limb',19,LE(.30,120)),('small',12,LE(.80,100)),('small',14,TR(1.09,98)),('small',14,TR(1.215,96)),('limb',20,TR(.93,108))):
        o+=[(k,r_,p),(k,r_,p*np.array([-1,1,1]))]
    return o
def finish(X):
    n_=normals(X); n_=nz(L@(L@n_)); X=X+n_*hgt[:,None]; return X
if __name__=='__main__':
    out=dict(f=Q.astype('i4'),id=ID.astype('i4'),kind=KD[ID].astype('i4'),fib=np.stack([U*LEN,C,ID*.37],-1).astype('f4'),ten=ten.astype('f4'),fas=np.clip(fas+(1-near),0,1).astype('f4'),names=np.array([m[0] for m in MU])); rest=finish(P)
    SK=sockets(); si=np.array([KT.query(p)[1] for _,_,p in SK]); out.update(rest=rest.astype('f4'),sock_i=si,sock_r=np.array([q[1] for q in SK]),sock_k=np.array([q[0] for q in SK]))
    dq=np.min([np.linalg.norm(P-P[i],axis=1)/(r_/1e3) for i,(_,r_,_) in zip(si,SK)],0); out['fas']=np.maximum(out['fas'],np.clip(1.75-dq,0,1)).astype('f4'); out['scar']=np.clip(2.3-dq,0,1).astype('f4'); hgt=np.where(dq<1.15,-.0015,hgt+.0016*np.exp(-((dq-1.5)/.28)**2))
    from scipy.spatial import cKDTree as KD_
    for v in range(3):
        X=pose(fetal(v)); 
        for _ in range(2): X=X+.4*(L@X-X)
        X=finish(X); c=(X.min(0)+X.max(0))/2; X-=c; out[f'p{v}']=X.astype('f4'); out[f'n{v}']=normals(X)[si].astype('f4'); print('pose',v,'size',(X.max(0)-X.min(0)).round(3))
    np.savez(sys.argv[2],**out)
