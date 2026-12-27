"""found.py / phys.py / found_tape.py で共有する時刻表・経路・手持ちカメラ。時刻は出来事の秒 (映像の頭 = -PRE)"""
import math,numpy as np
import bpy
from mathutils import Vector,Quaternion
FPS=30; PRE=7.0; END=41.5; N=int((END+PRE)*FPS); tau=lambda f:f/FPS-PRE
THUD=(9.6,10.15); SLAM=(14.6,16.9); ROWS=(17.7,18.35,19.0,19.65,20.3); PLOFF=20.9; LIFT=21.9; POUR=22.9; LAMP=28.5; SEEN=36.6; DROP=37.35; CREEP=38.6; YANK=40.95
EDIT=((-9,'B'),(-4.9,'A'),(16.0,'C'),(18.2,'A'),(21.4,'B'),(27.6,'A'))
def shot(t): return [v for a,v in EDIT if t>=a-1e-6][-1]
ss=lambda x:max(0,min(1,x))**2*(3-2*max(0,min(1,x)))
# 繊維の塊が通る道 [m]: 分割面のすき間 → 正面を垂れ落ち → 三脚の足元 → 撮影者の背後(記録ボードの前)
PT=[(0,.05,1.42),(.02,-.30,1.47),(.03,-.60,1.48),(.05,-.84,1.28),(.10,-1.00,.62),(.30,-1.25,.02),(1.10,-1.72,0),(1.95,-2.12,0),(2.62,-2.72,0),(2.55,-4.2,0),(1.7,-5.7,0),(.4,-6.9,0),(-1.0,-7.45,0)]
def _cr(P,n):
    P=[np.array(p,float) for p in P]; o=[]
    for i in range(len(P)-1):
        a=P[i-1] if i else 2*P[0]-P[1]; b,c=P[i],P[i+1]; d=P[i+2] if i+2<len(P) else 2*c-b
        for k in range(n): t=k/n; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[P[-1]])
D_=_cr(PT,24); SL=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(D_,axis=0),axis=1))]); PL=SL[-1]
def onpath(s):
    s=np.clip(s,0,PL); P=np.stack([np.interp(s,SL,D_[:,i]) for i in range(3)],-1); q=lambda e:np.stack([np.interp(np.clip(s+e,0,PL),SL,D_[:,i]) for i in range(3)],-1); a=q(.05)-q(-.05); a/=np.linalg.norm(a,axis=-1,keepdims=True)+1e-9
    f=np.clip(1-P[...,2:3]/.5,0,1); o=np.stack([P[...,0],P[...,1],0*P[...,0]],-1); o/=np.linalg.norm(o,axis=-1,keepdims=True)+1e-6; n=o*(1-f)+np.array([0,0,1.])*f+np.array([0,0,.5])*(1-f); n/=np.linalg.norm(n,axis=-1,keepdims=True); b=np.cross(a,n); b/=np.linalg.norm(b,axis=-1,keepdims=True)+1e-9; return P,b,n
def head(t):
    if t<POUR: return 0.
    x=min(1,(t-POUR)/4.4); return 6.6*x**1.2+.09*math.sin(t*5.1)*(x<1)+(PL+3-6.6)*ss((t-27.3)/6.2)
# 除振ばね: 検算値 2.1Hz。塊 90kg が 3m/s でぶつかる → 装置 1.5t の応答
def shake(t):
    w=2*math.pi*2.1; z=.06; a=90*3/1500/w; return sum(k*a*math.exp(-z*w*(t-x))*math.sin(w*(t-x)) for x,k in ((THUD[0],.10),(THUD[1],.12),(SLAM[0],.7),(SLAM[1],1.),(POUR+.5,.45)) if t>x)
# ---------- 手持ちカメラ ----------
W_=(0,-.86,1.76); CT=(1.98,.66,1.40); BD=(-.75,-8.95,1.52)
VP=(1.21,-8.24,1.035)      # 検査机の上に浮くスキンバイアル
POS=[(-9,(.42,-6.62,1.40)),(-4.9,(.38,-6.58,1.41)),(-3.1,(.22,-6.45,1.45)),(-1.9,(-.62,-6.15,1.50)),(-.2,(-.8,-6.35,1.51)),(1.4,(-1.5,-5.75,1.50)),(2.6,(-1.45,-5.5,1.50)),(4.6,(-.35,-3.9,1.50)),(5.6,(-.05,-3.45,1.50)),(7.4,(.0,-3.4,1.50)),(8.6,(-.6,-4.0,1.50)),(10.6,(-1.0,-4.1,1.49)),(12.6,(-.75,-3.75,1.52)),(14.6,(-.74,-3.7,1.52)),(15.1,(-1.0,-4.35,1.47)),(18.2,(-1.1,-4.45,1.50)),(20.4,(-1.05,-4.6,1.48)),(28.5,(-1.0,-4.4,1.40)),(30.3,(-1.0,-4.3,1.48)),(31.6,(-.6,-3.45,1.48)),(33.0,(-.4,-3.3,1.46)),(34.6,(-.35,-3.7,1.46)),(35.6,(-.35,-3.95,1.47)),(36.6,(-.42,-4.05,1.46)),(37.35,(-.25,-3.7,1.45)),(50,(-.25,-3.7,1.45))]
AIM=[(-9,VP),(-2.95,VP),(-2.2,(-.8,-8.95,1.7)),(-1.2,(-.95,-8.95,1.42)),(.0,(-.65,-8.95,1.18)),(.45,(-1.6,-8.6,1.0)),(1.0,(-3.7,-6.5,1.05)),(2.3,(-3.8,-5.8,.85)),(2.9,(-2.5,-1.5,1.2)),(3.5,(.0,0,1.25)),(4.9,(.3,0,1.3)),(5.5,CT),(7.35,CT),(8.0,(.1,0,1.25)),(10.0,(.1,0,1.0)),(10.55,(-.05,-.5,1.45)),(11.3,(0,-.86,1.70)),(13.2,W_),(14.72,(.25,-.6,1.30)),(15.35,(-.05,-.8,1.70)),(17.95,(.1,.2,1.5)),(18.5,(.6,3.6,3.2)),(19.35,(1.2,.6,3.4)),(20.1,(.9,-1.2,2.8)),(20.8,(0,0,1.3)),(24,(0,-.5,.9)),(28.3,(-.75,-3.3,.0)),(29.35,(-.3,-2.2,.1)),(29.75,(.05,-.5,.7)),(30.3,(.05,0,1.50)),(31.7,(.05,-.4,1.46)),(32.2,(.10,-.95,.75)),(32.8,(.5,-1.4,.0)),(33.6,(1.9,-2.1,.0)),(34.4,(2.5,-3.4,.0)),(35.2,(1.75,-5.4,.05)),(35.55,(1.7,-5.5,.1)),(36.05,(-1.0,-7.45,.12)),(36.5,(-1.0,-7.45,.18)),(37.15,(-1.0,-7.35,1.9)),(50,(-1.0,-7.3,1.9))]
LEN=[(-9,60),(-3.0,60),(-2.3,33),(5.7,33),(6.5,58),(7.3,58),(7.95,33),(11.35,33),(12.75,98),(13.05,104),(14.9,104),(15.9,60),(17.2,33),(50,33)]
HZ=120
def sim():
    """人の手: 目標(折れ線)を慣性で追う2次系 + 震え + 歩行の衝撃"""
    dt=1/HZ; n=int((END+PRE)/dt)+240; tt=np.arange(n)*dt-PRE
    from scipy.signal import butter,sosfiltfilt
    def ns(lo,hi,s): x=np.random.default_rng(s).normal(0,1,n+960); x=sosfiltfilt(butter(2,(lo,hi),'bp',fs=HZ,output='sos'),x)[480:480+n]; return x/x.std()
    lin=lambda K_,j:np.interp(tt,[q[0] for q in K_],[q[1][j] for q in K_]); P=np.stack([lin(POS,j) for j in range(3)],1); A=np.stack([lin(AIM,j) for j in range(3)],1)
    def spring(X,w,z):
        o=X.copy(); v=np.zeros(X.shape[1])
        for i in range(1,n): v+=(w*w*(X[i]-o[i-1])-2*z*w*v)*dt; o[i]=o[i-1]+v*dt
        return o
    P=spring(P,4.2,.9); d=A-P; yaw=np.unwrap(np.arctan2(d[:,1],d[:,0])); pit=np.arctan2(d[:,2],np.hypot(d[:,0],d[:,1])); q=spring(np.stack([yaw,pit],1),8.5,.62); yaw,pit=q[:,0],q[:,1]
    v=np.linalg.norm(np.gradient(P,dt,axis=0)[:,:2],axis=1); st=np.clip(v/.7,0,1); ph=np.cumsum(1.75+.5*st)*dt; foot=np.mod(ph,1); imp=np.exp(-foot*7)*np.sin(foot*26)
    sc=1+.9*np.array([ss((x-28.2)/1.5) for x in tt])+.5*np.array([ss((x-14.6)/.2)*(1-ss((x-16)/3)) for x in tt]); z=np.interp(tt,*zip(*LEN)); br=np.sin(6.283*np.cumsum(.27+.16*(sc-1))*dt); h=1/(1+.35*(z/33-1))
    yaw=yaw+np.radians(.62*ns(.12,1.1,1)*h+.13*ns(1.2,3.5,2)*sc*h+.035*ns(5,10,3)*sc+.35*st*np.sin(np.pi*ph)); pit=pit+np.radians(.45*ns(.12,1.1,4)*h+.12*ns(1.2,3.5,5)*sc*h+.035*ns(5,10,6)*sc+.55*st*imp+.16*br*sc*h); rol=np.radians(1.6+1.0*ns(.06,.5,7)+.12*ns(1.2,4,8)*sc+.55*st*np.sin(np.pi*ph))
    P[:,2]+=.013*st*np.cos(6.283*ph)+.012*st*imp+.004*br; P[:,0]+=.014*st*np.sin(np.pi*ph)+.006*ns(.2,1.5,9); P[:,1]+=.006*ns(.2,1.5,10)
    for t0,a in [(x,.35) for x in THUD]+[(SLAM[0],2.6),(SLAM[1],1.6),(ROWS[0],.3)]:        # びくっとする: 音から約0.13秒遅れ
        q=tt-t0-.13; m=q>0; yaw[m]+=np.radians(a*np.exp(-q[m]*6)*np.sin(q[m]*21)); pit[m]+=np.radians(1.3*a*np.exp(-q[m]*5.5)*np.sin(q[m]*17+.4))
    return tt,P,yaw,pit,rol,z,st,foot
_c={}
def hand(t):
    if not _c: _c['s']=sim()
    tt,P,Y,I,R,Z=_c['s'][:6]; i=max(0,min(len(tt)-1,int(round((t+PRE)*HZ)))); f=Vector((math.cos(I[i])*math.cos(Y[i]),math.cos(I[i])*math.sin(Y[i]),math.sin(I[i]))); return Vector(P[i]),f.to_track_quat('-Z','Y')@Quaternion((0,0,1),R[i]),float(Z[i])
CPOS=Vector((2.55,-2.25,1.42)); CA=Vector((0,-.42,1.62)); BPOS=Vector((7.45,-6.6,3.72)); BA=Vector((.95,.55,.75))
BOB=[(1.30,-1.80,0),(1.56,-1.98,0),(1.40,-1.52,0),(1.42,-1.78,.24),(3.05,-3.3,0)]
FX=np.array([-1.0,-7.45])      # 背後のものの位置
