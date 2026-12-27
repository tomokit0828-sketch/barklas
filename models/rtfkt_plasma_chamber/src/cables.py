"""標本のケーブルの物理演算 (PBD): 液中の浮力・曲げ剛性・粘性、体表とガラスへの接触。標本は液の流れで周期的に揺れる。
python cables.py body.npz out.npz"""
import sys,math,numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Ro
RI=.455; ZB,ZT=.49,1.63; ZC=1.06; T=8.; FP=15; NP=30; LV=1.545      # LV=液面 / ガラス内半径 / 下・上のポート面 / 標本中心 / 揺れの周期
def pose(t,v):
    w=2*math.pi*t/T; a=v*2.1; R=Ro.from_euler('zyx',[(.09*math.sin(w+a)),.022*math.sin(w+a+1),.030*math.sin(w+a+2.2)]).as_matrix(); return R,np.array([.006*math.sin(w+a),.006*math.cos(w+a),ZC+.010*math.sin(w+a+.7)])
def gland(k,r): return dict(spine=.030,umb=.052,head=.040,limb=.040,small=.030)[k]
def plan(d,v):
    """どの口からどのポートへ: 上半分は蓋へ、下半分は台座へ。隣り合う口どうしの渡りも少し"""
    j=np.random.default_rng(60+v); X=d[f'p{v}'][d['sock_i']]; N=d[f'n{v}']; K=[str(k) for k in d['sock_k']]; o=[]; used={0:[],1:[]}
    def port(x,top):
        az=math.atan2(x[1],x[0]); c=[i for i in range(20) if i not in used[top]] or list(range(20)); i=min(c,key=lambda i:abs((2*math.pi*i/20-az+math.pi)%(2*math.pi)-math.pi)+j.uniform(0,.5)); used[top].append(i); return i
    for i,k in enumerate(K):
        top=1 if (X[i][2]>-.02) else 0
        if k=='spine': top=1 if i>=3 else 0
        if k=='umb': top=0
        o.append((i,-1,top,port(X[i],top),dict(umb=.0135,limb=.0075,head=.0065,spine=.0055,small=.0042)[k]))
        if k in('limb','head') and j.random()<.55: q=1-top; o.append((i,-1,q,port(X[i],q),.0036))      # 細い信号線
    for a,b in((7,12),(6,13),(4,24+2),(3,24+3),(1,32),(0,33)):       # 背骨の口から肩・脇・腰への渡り
        if b<len(K): o.append((a,b,0,0,.0040))
    return o,X,N,K
def sim(d,v):
    pl,X,N,K=plan(d,v); n=len(pl); S=d[f'p{v}'].astype(float); tree=cKDTree(S); f=d['f']; q=np.cross(S[f[:,2]]-S[f[:,0]],S[f[:,3]]-S[f[:,1]]); nn=np.zeros_like(S); [np.add.at(nn,f[:,i],q) for i in range(4)]; nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-12
    ia=np.array([p[0] for p in pl]); ib=np.array([p[1] for p in pl]); top=np.array([p[2] for p in pl]); pt=np.array([p[3] for p in pl]); r=np.array([p[4] for p in pl]); g=np.array([gland(K[i],0) for i in ia]); gb=np.array([gland(K[i],0) if i>=0 else 0 for i in ib]); az=2*np.pi*pt/20
    PO=np.stack([.335*np.cos(az),.335*np.sin(az),np.where(top>0,ZT-.045,ZB+.045)],1); PD=np.stack([0*az,0*az,np.where(top>0,-1.,1.)],1); jr=np.random.default_rng(v)
    # 同じ口から2本出るものは少しずらす
    off=np.zeros((n,3)); seen={}
    for i,a in enumerate(ia):
        if a in seen: m=N[a]; e=np.cross(m,[.3,.5,.8]); off[i]=e/np.linalg.norm(e)*.011
        seen[a]=1
    def ends(t):
        R,c=pose(t,v); a=(X[ia]+off+N[ia]*g[:,None])@R.T+c; na=N[ia]@R.T; j_=ib>=0; b=np.where(j_[:,None],(X[ib]+N[ib]*gb[:,None])@R.T+c,PO); nb=np.where(j_[:,None],N[ib]@R.T,PD); return a,na,b,nb,R,c
    a,na,b,nb,R,c=ends(0); s=np.linspace(0,1,NP)[None,:,None]; D=np.linalg.norm(b-a,axis=1); h1=a+na*(.10+.35*D)[:,None]; h2=b+nb*(.10+.3*D)[:,None]; P=(1-s)**3*a[:,None]+3*s*(1-s)**2*h1[:,None]+3*s*s*(1-s)*h2[:,None]+s**3*b[:,None]
    arc=np.linalg.norm(np.diff(P,axis=1),axis=2).sum(1); L=np.minimum(arc*jr.uniform(1.0,1.12,n),D*1.55+.09); l=(L/(NP-1))[:,None]; V=np.zeros_like(P); dt=1/FP/6; buoy=np.where(r>.006,-.35,.22)*jr.uniform(.5,1.3,n); out=[]; M=[]; hit=0
    def cons(P,a,na,b,nb,R,c):
        P[:,0]=a; P[:,1]=a+na*l; P[:,-1]=b; P[:,-2]=b+nb*l
        for _ in range(14):
            for k in(0,1):
                e=P[:,k+1::2]-P[:,k:-1:2]; m=min(e.shape[1],P[:,k:-1:2].shape[1]); e=e[:,:m]; ln=np.linalg.norm(e,axis=2,keepdims=True)+1e-9; w=e*(1-l[:,None]/ln)*.5; P[:,k:-1:2][:,:m]+=w; P[:,k+1::2][:,:m]-=w
            m=(P[:,:-2]+P[:,2:])/2-P[:,1:-1]; kb=.30; P[:,1:-1]+=m*kb*.5; P[:,:-2]-=m*kb*.25; P[:,2:]-=m*kb*.25
            P[:,0]=a; P[:,1]=a+na*l; P[:,-1]=b; P[:,-2]=b+nb*l
        Q=((P-c)@R).reshape(-1,3); dd,i=tree.query(Q,distance_upper_bound=.09); ok=np.isfinite(dd); rr=np.repeat(r,NP)+.003; mk=np.ones((n,NP),bool); mk[:,:2]=0; mk[ib>=0,-2:]=0; ok&=mk.ravel(); h=np.einsum('ij,ij->i',Q[ok]-S[i[ok]],nn[i[ok]]); z=np.maximum(0,rr[ok]-h); Q[ok]+=nn[i[ok]]*z[:,None]; P=(Q@R.T+c).reshape(P.shape)
        rad=np.hypot(P[...,0],P[...,1]); mx=(RI-r-.004)[:,None]; k=np.minimum(1,mx/np.maximum(rad,1e-6)); P[...,0]*=k; P[...,1]*=k; return P,(z>1e-4).sum()
    # 液中=浮力と粘性 / 液面より上=重力
    nw=int(6*FP); tot=nw+int(T*FP)
    for fr in range(tot):
        for q in range(6):
            t=(fr-nw+q/6)/FP; wet=P[...,2]<LV; V[...,2]+=np.where(wet,buoy[:,None],-6.)*dt; V*=np.where(wet,.93,.985)[...,None]; O=P.copy(); P=P+V*dt; P,h=cons(P,*ends(t)); V=(P-O)/dt; sp=np.linalg.norm(V,axis=2,keepdims=True); V*=np.minimum(1,.8/np.maximum(sp,1e-6))
        if fr>=nw: out.append(P.astype('f4').copy()); hit=max(hit,h)
    out=np.array(out); m=12; w=np.linspace(0,1,m)[:,None,None,None]; out[-m:]=out[-m:]*(1-w*.5)+out[:m]*(w*.5) if 0 else out[-m:]
    rad=np.hypot(out[...,0],out[...,1]).max(); R,c=pose((tot-nw-1)/FP,v); Q=((out[-1]-c)@R)[:,3:-3].reshape(-1,3); dd,i=tree.query(Q); pen=np.einsum('ij,ij->i',Q-S[i],nn[i]); print(v,'cables',n,'maxR',rad.round(3),'penetrating pts',int((pen[dd<.03]<0).sum()),'/',len(Q),'loop gap mm',(np.abs(out[-1]-out[0]).max()*1e3).round(1),'stretch',(np.linalg.norm(np.diff(out[-1],axis=1),axis=2).sum(1)/L).max().round(3),'nan',np.isnan(out).any()); return out,r,ia,ib,top,pt
if __name__=='__main__':
    d=dict(np.load(sys.argv[1])); o={}; vs=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else (0,1,2)
    for v in vs:
        P,r,ia,ib,top,pt=sim(d,v); o.update({f'P{v}':P,f'r{v}':r,f'a{v}':ia,f'b{v}':ib,f't{v}':top,f'i{v}':pt})
    np.savez(sys.argv[2],**o)
