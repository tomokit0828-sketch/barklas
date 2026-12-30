# the discharge between the rubbing hands, drawn at full size over the picture: white-hot core, violet to pink sheath, branches, corona, glow in the gap
import json,math,random,os,numpy as np,cv2
import sparks,shots,rub
from mathutils import Vector as V
W,H=1080,1920; VIO=np.array((.34,.07,1.)); PINK=np.array((1.,.09,.50)); J=None
F=V((0,-math.cos(rub.UP),math.sin(rub.UP))); N=F.cross(V((1,0,0)))
if N.z<0: N=-N
def vn(t,k): i=math.floor(t); u=t-i; u=u*u*(3-2*u); r=lambda i:random.Random(i*7919+k*104729).uniform(-1,1); return r(i)*(1-u)+r(i+1)*u
ENV=(1.,.55,.95,.4,.22)
def births():          # (born, life, seed, kind) : clusters that strike together, not an even drizzle
    R=random.Random(11); L=[]
    for f in range(204,288):
        h=sparks.heat(f)
        if h<.12: continue
        burst=R.random()<.34
        for _ in range(R.choice((2,3,4)) if burst else R.random()<.55*h): L.append((f,R.choice((2,3,4,5)),R.randrange(10**8),R.choice('ccsss'),(1.25 if burst else .7)*(.55+.45*h)))
    return L
B=births()
def level(f): return min(1.6,sum(ENV[f-b[0]]*b[4] for b in B if 0<=f-b[0]<b[1])*.33)
def path(a,b,bulge,seed,t,rough,n=7):          # midpoint displacement across the run of the channel; the big bends hold, the small ones crawl
    P=[np.array(a+(b-a)*u+bulge*math.sin(math.pi*u)) for u in(0,.5,1)]; k=0
    for lv in range(n-1):
        Q=[P[0]]
        for x,y in zip(P,P[1:]):
            k+=1; d=y-x; l=np.linalg.norm(d)+1e-9; d=d/l; r=random.Random(seed+k*31); o=np.array([r.gauss(0,1)+vn(t*(.35+.3*lv)+k,seed%9973+k*3+c)*(.35+.25*lv) for c in(0,1,2)]); o-=d*o.dot(d); Q+=[x+(y-x)*r.uniform(.36,.64)+o*l*rough,y]
        P=Q
    return np.array(P)
def strokes(f):          # -> list of (points, width along it, brightness, colour from, colour to)
    global J
    if J is None: J=json.load(open('joints.json'))
    q={k:V(v) for k,v in J[str(f)]['j'].items()}; out=[]
    for b,life,seed,kind,pw in B:
        if not 0<=f-b<life: continue
        R=random.Random(seed); t=f*1.0; e=pw*ENV[f-b]*(.8+.4*random.Random(seed+f).random()); s=R.choice('lr'); o='r' if s=='l' else 'l'; k=1 if s=='l' else -1; fg=lambda:R.choice(('Index','Mid','Ring','Pinky','Thumb')); c0=R.uniform(0,.45)
        if kind=='c':          # creeps from one hand over to the other
            a=q[s+fg()+R.choice('123')]+V((k*.009,0,0)); z=q[o+fg()+R.choice('23')]+V((-k*.006,0,0)); up=(N*R.choice((1,1,-1))+F*R.uniform(-.3,.8)+V((k*R.uniform(0,.8),0,0))).normalized()*R.uniform(.018,.05); P=path(a,z,up,seed,t,.15); wd=np.ones(len(P))*(.8+.2*np.cos(np.linspace(0,2*math.pi,len(P)))); end=1.
        else:                  # leaps out of the gap into the air
            a=rub.C+F*R.uniform(-.05,.075)+N*R.choice((1,1,-1))*.03; d=(N*R.choice((1.2,1.,-.9))+F*R.uniform(-.3,1.)+V((R.uniform(-1.5,1.5),0,0))).normalized(); P=path(a,a+d*R.uniform(.06,.15),V((R.uniform(-1,1),R.uniform(-1,1),R.uniform(-1,1)))*.016,seed,t,.13); wd=np.linspace(1,.12,len(P))**.8; end=.25
        out.append((P,wd,e*np.linspace(1,end,len(P)),c0,1.))
        for i in range(R.choice((3,4,5,7))):          # branches, and twigs on the branches
            j=R.randrange(8,len(P)-14); dr=P[min(j+14,len(P)-1)]-P[j]; l=np.linalg.norm(dr)+1e-6; dr=dr/l; sd=np.array([R.gauss(0,1) for _ in 'xyz']); sd-=dr*sd.dot(dr); sd/=np.linalg.norm(sd); L=R.uniform(.012,.05); a=V(P[j]); z=a+V(dr*.75+sd*.65).normalized()*L; Q=path(a,z,V((0,0,0)),seed+i*17+5,t,.15,6); out.append((Q,wd[j]*np.linspace(.62,.08,len(Q)),e*.6*np.linspace(1,.12,len(Q)),c0+.3,1.))
            if R.random()<.6: m=R.randrange(8,len(Q)-6); a=V(Q[m]); z=a+V(dr*.6-sd*.7).normalized()*L*.45; T=path(a,z,V((0,0,0)),seed+i*13+9,t,.16,5); out.append((T,wd[j]*np.linspace(.35,.05,len(T)),e*.4*np.linspace(1,.1,len(T)),.6,1.))
    h=sparks.heat(f); R=random.Random(f//2*31+7)          # corona: fine brushes on the fingertips and along the edge of the palms
    for i in range(int(46*h)):
        a=q[R.choice('lr')+R.choice(('Index','Mid','Ring','Pinky','Thumb'))+'T'] if R.random()<.4 else rub.C+F*R.uniform(-.06,.08)+N*R.choice((1,-1))*.03+V((R.uniform(-.012,.012),0,0)); d=V([R.gauss(0,1) for _ in 'xyz']); d=(d.normalized()+N*(.5 if (a-rub.C).dot(N)>0 else -.5)+F*.3).normalized(); T=path(a,a+d*R.uniform(.006,.024),V((0,0,0)),R.randrange(10**7),f,.14,5); out.append((T,np.linspace(.34,.05,len(T)),h*R.uniform(.25,.8)*np.linspace(1,.1,len(T)),R.uniform(0,.5),R.uniform(.5,1)))
    return out
def draw(f,depth,W=W,H=H,S=2):          # -> light to add to the picture
    global J
    if J is None: J=json.load(open('joints.json'))
    out=[]; M=np.array(J[str(f)]['cam']); Mi=np.linalg.inv(M); fy=J[str(f)]['lens']/36*H*S; foc=J[str(f)]['foc']; stop=J[str(f)]['stop']; lens=J[str(f)]['lens']/1000
    def proj(P): c=np.c_[P,np.ones(len(P))]@Mi.T; z=-c[:,2]; return np.c_[W*S/2+c[:,0]/z*fy,H*S/2-c[:,1]/z*fy],z
    def seen(p,z): x=np.clip((p[:,0]/S*depth.shape[1]/W).astype(int),0,depth.shape[1]-1); y=np.clip((p[:,1]/S*depth.shape[0]/H).astype(int),0,depth.shape[0]-1); return np.clip((depth[y,x]-z+.010)/.006,0,1)
    core=np.zeros((H*S,W*S,3),np.float32); sheath=np.zeros((H*S//4,W*S//4,3),np.float32); hot=np.array((1.,.80,1.))
    def seg(P,wd,e,c0,c1,px,white=.62):
        p,z=proj(P); v=seen(p,z); u=np.linspace(c0,c1,len(P))[:,None]; col=VIO*(1-np.clip(u,0,1))+PINK*np.clip(u,0,1)
        for i in range(len(P)-1):
            b=e[i]*min(v[i],v[i+1])
            if b<.01: continue
            w=wd[i]*px*fy/1000/z[i]; th=max(1,int(round(w))); b2=b*min(1.,w); a0,a1=[tuple(int(round(k*16)) for k in p[j]) for j in(i,i+1)]; cc=(col[i]*(1-white*min(1,b))+hot*white*min(1,b))*b2; cv2.line(core,a0,a1,[float(k) for k in cc*9],th,cv2.LINE_8,4); q0,q1=[tuple(int(round(k*4)) for k in p[j]) for j in(i,i+1)]; cv2.line(sheath,q0,q1,[float(k) for k in col[i]*b*min(1,wd[i]*1.3)],1,cv2.LINE_8,4)
    for P,wd,e,c0,c1 in sorted(out,key=lambda s:s[2][0]): seg(P,wd,e,c0,c1,.62)
    for p,v,a,b in SIM[f]:          # chips: streaks as long as the shutter was open, white-pink when young, violet when old
        q0=[-float((np.append(np.array(p-v*k),1)@Mi.T)[2]) for k in(0,.5/24)]
        if min(q0)<.30: continue          # would streak right across the lens
        t=(1-a)**1.2; P=np.array([p-v*(.5/24)*(1-k/11)+V((0,0,-4.9))*((.5/24)*(1-k/11))**2 for k in range(12)]); dz=float((np.append(np.array(p),1)@Mi.T)[2]); coc=.35*lens*lens/stop*abs(-dz-foc)/(foc*max(.05,-dz))*1000/36*H*S*(1/1)          # size of the blur disc, pixels
        w=.12+.40*b*b; m=w*fy/1000/max(.05,-dz); coc=min(coc,7.); k=m/(m+coc); seg(P,np.linspace(.05,1,12)**.7*(m+coc)/m,np.linspace(.04,1,12)**1.5*(.35+1.9*t)*b*k**.8*1.3,1-t if t<1 else 0,1-t*.2 if t>.5 else .1,w,.75*t*k)
    c=cv2.resize(core,(W,H),interpolation=cv2.INTER_AREA); s=sheath; g=0
    for sg,k in((1.3,1.5),(4,1.9),(13,2.3),(42,2.6)): g=g+cv2.GaussianBlur(s,(0,0),sg*S/2)*k
    # the gas glowing in the gap: soft knots that wander along the edge of the palms
    h=sparks.heat(f); lv=level(f); gap=np.zeros_like(s); gh,gw=gap.shape[:2]; Y,X=np.mgrid[0:gh,0:gw].astype(np.float32)
    for i in range(16):
        a=-.055+.13*i/15; e=(.25*h+.55*lv*h)*max(0,.55+.75*vn(f*.55+i*.6,900+i))
        for sd in(1,-1):
            P=np.array([rub.C+F*(a+.012*vn(f*.4,i+40))+N*sd*(.034+.010*vn(f*.5,i+70*sd))]); p,z=proj(P); v=float(seen(p,z-.012)[0]); r=.0075*(1+.4*vn(f*.6,i+300))*fy/4/z[0]; u=np.clip(.5+.6*vn(f*.3+i*.35,77),0,1); gap+=np.exp(-((X-p[0,0]/4)**2+(Y-p[0,1]/4)**2)/(2*r*r))[...,None]*((VIO*(1-u)+PINK*u)*e*(.35+.65*v)).astype(np.float32)
    x=np.random.default_rng(f//2).normal(0,1,(gh//10+2,gw//10+2)).astype(np.float32); x=cv2.resize(x,(gw,gh),interpolation=cv2.INTER_CUBIC); gap*=np.clip(.8+.45*x,.15,2)[...,None]
    return c+cv2.resize((g*.42).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC).clip(0)
SIM=sparks.simulate(287)
