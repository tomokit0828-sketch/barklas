# the head hangs, jerks up when the lamps strike, sinks again; the two mask cords keep hanging down and swing behind it
import bpy,math,shots
from mathutils import Vector as V, Matrix, Quaternion as Q
PART=(('chestUpper',.08),('neckLower',.27),('neckUpper',.30),('head',.35))
def free():
    for a in bpy.data.actions:
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in list(cb.fcurves):
                        if '"cord' in fc.data_path: cb.fcurves.remove(fc)
def side():          # the same pendulum, thrown sideways when the head turns
    L=.065; w2=9.81/L; z=.14; out={}
    for a,b in((0,66),(372,420)):
        y=lambda t:.13*math.sin(math.radians((lambda i:shots.turn(max(a,min(b-1,i)))*(1-(t-i))+shots.turn(max(a,min(b-1,i+1)))*(t-i))(math.floor(t))))
        p=v=0.; h=1/24/16
        for f in range(a,b):
            out[f]=p
            for i in range(16): t=f+i/16; ac=(y(t+.6)-2*y(t)+y(t-.6))/(.6/24)**2; v+=(-w2*math.sin(p)-2*z*math.sqrt(w2)*v+max(-60,min(60,ac))/L*math.cos(p)*.45)*h; p+=v*h
    return out
def swing():          # damped pendulum hung from a point that the head carries round
    L=.065; w2=9.81/L; z=.14; out={}
    for a,b in((0,66),(288,372),(372,420)):
        y=lambda t:(lambda i:(lambda g:-.13*math.cos(g)-.02*0)(math.radians(shots.nod(max(a,min(b-1,i)))*(1-(t-i))+shots.nod(max(a,min(b-1,i+1)))*(t-i))))(math.floor(t))
        p=v=0.; h=1/24/16
        for f in range(a,b):
            out[f]=p
            for i in range(16): t=f+i/16; ac=(y(t+.6)-2*y(t)+y(t-.6))/(.6/24)**2; v+=(-w2*math.sin(p)-2*z*math.sqrt(w2)*v-max(-60,min(60,ac))/L*math.cos(p)*.45)*h; p+=v*h
    return out
SW=swing(); SD=side(); REST={}; NECK={}
def pose(arm,f):
    P=arm.pose.bones; W=arm.matrix_world; up=bpy.context.view_layer.update
    for b in('neckLower','neckUpper'):          # the clip has no keys here, so the last frame's turn has to be taken off first
        if b in NECK: P[b].matrix_basis=NECK[b]
        else: NECK[b]=P[b].matrix_basis.copy()
    up(); C=[[f'cord{c}_{i}' for i in range(16)] for c in(0,1)]
    if not REST:
        for c in C:
            for b in c: REST[b]=(W@P['head'].matrix).inverted()@W@P[b].matrix
    H0=W@P['head'].matrix.copy(); th=math.radians(shots.nod(f)); yw=math.radians(shots.turn(f)); rl=math.radians(shots.tilt(f))
    for b,k in PART: m=W@P[b].matrix; h=m.translation.copy(); P[b].matrix=W.inverted()@(Matrix.Translation(h)@Matrix.Rotation(yw*k,4,'Z')@Matrix.Rotation(th*k,4,'X')@Matrix.Rotation(rl*k,4,'Y')@Matrix.Translation(-h)@m); up()
    H1=W@P['head'].matrix
    for c in C:
        r=[H0@REST[b].translation for b in c]; r.append(H0@REST[c[-1]]@V((0,arm.data.bones[c[-1]].length,0))); n=H1@H0.inverted(); q=n.to_quaternion(); A,B=r[0],r[-1]; new=[]
        for i,p in enumerate(r):
            s=i/16; a=A.lerp(B,s); d=p-a; k=min(1,4.5*s*(1-s)); new.append(n@a+q.slerp(Q((0,0,1),yw)@Q((1,0,0),SW[f])@Q((0,1,0),SD.get(f,0.)),k)@d)
        for i,b in enumerate(c):
            m=n@H0@REST[b]; y0=(m.to_3x3()@V((0,1,0))).normalized(); y1=new[i+1]-new[i]; R=(y0.rotation_difference(y1).to_matrix()@m.to_3x3().normalized()).to_4x4(); st=y1.length/max(1e-6,arm.data.bones[b].length); R=R@Matrix.Diagonal((1,st,1,1)); R.translation=new[i]; P[b].matrix=W.inverted()@R
    up()
