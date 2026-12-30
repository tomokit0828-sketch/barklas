# sparks: hot chips thrown out of the rubbing palms, falling and cooling; and short arcs jumping between the hands
import math,random,numpy as np
from mathutils import Vector as V
import rub
A0=204; T0=18; HZ=2.7; SUB=4
def lift(f): return min(1,.38+.62*max(0,(f-A0)/T0))
def amp(f): return max(0,min(1,(f-A0-T0+3)/5))
def slide(f): return .026*amp(f)*math.sin(2*math.pi*HZ*(f-A0-T0)/24)
def heat(f): v=abs(slide(f+.25)-slide(f-.25))*48; return min(1.,v/.40)*(.45+.55*min(1,max(0,(f-A0-T0)/34)))
def simulate(last):
    R=random.Random(5); L=[]; F=V((0,-math.cos(rub.UP),math.sin(rub.UP))); n=F.cross(V((1,0,0))); out={}
    for i in range(A0*SUB,last*SUB+1):
        f=i/SUB; h=heat(f); dt=1/24/SUB
        k=h**1.5*9; k=int(k)+(R.random()<k%1)
        sg=1 if slide(f+.2)>slide(f-.2) else -1
        for _ in range(k):
            p=rub.C+F*R.uniform(-.05,.07)+n*R.choice((-1,1))*R.uniform(.030,.042)+V((R.uniform(-.004,.004),0,0)); q=(p-rub.C); q=(q-F*q.dot(F)).normalized()
            d=(q*R.uniform(.5,1.2)+F*sg*R.uniform(.2,1.3)+V((R.gauss(0,.55),R.gauss(0,.25),R.gauss(.15,.3)))).normalized(); sp=R.lognormvariate(.35,.45); L.append([p,d*sp,0,R.uniform(.16,.62),R.uniform(.35,1.)])
        for s in L:
            s[1]=s[1]*math.exp(-1.9*dt)+V((0,0,-9.81))*dt; s[0]=s[0]+s[1]*dt; s[2]+=dt
        L=[s for s in L if s[2]<s[3]]
        if i%SUB==0: out[i//SUB]=[(s[0].copy(),s[1].copy(),s[2]/s[3],s[4]) for s in L]
    return out
def arcs(f):
    R=random.Random(f*77); h=heat(f); F=V((0,-math.cos(rub.UP),math.sin(rub.UP))); n=F.cross(V((1,0,0))); out=[]
    for _ in range(int(h*1.7+R.random()*1.3*(h>.15))):
        s=R.choice((-1,1)); a=rub.C+F*R.uniform(-.05,.07)+n*s*.036; b=a+V((R.choice((-1,1))*R.uniform(.02,.055),0,0))+F*R.uniform(-.06,.09)+n*s*R.uniform(.004,.045); pts=[a,b]; j=(b-a).length*.22
        for _ in range(4): pts=[q for x,y in zip(pts,pts[1:]) for q in(x,(x+y)/2+V((R.gauss(0,j),R.gauss(0,j),R.gauss(0,j))))]+[pts[-1]]; j*=.55
        out.append(pts)
        if R.random()<.6: k=R.randrange(4,12); e=pts[k]+(b-a)*R.uniform(.2,.5)+n*s*R.uniform(.01,.04); out.append([pts[k].lerp(e,t)+V((R.gauss(0,.0025),R.gauss(0,.0025),R.gauss(0,.0025)))*(0<t<1) for t in(0,.25,.5,.75,1)])
    return out
def tubes(lines):          # (points, radii, brightness) -> thin square tubes
    v=[];fa=[];c=[]
    for P,r,b in lines:
        o=len(v)
        for i,p in enumerate(P):
            d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); x=d.orthogonal().normalized(); y=d.cross(x)
            for q in(x,y,-x,-y): v.append(p+q*r[i]); c.append(b[i])
        for i in range(len(P)-1):
            for k in range(4): fa.append((o+4*i+k,o+4*i+(k+1)%4,o+4*i+4+(k+1)%4,o+4*i+4+k))
    return v,fa,c
