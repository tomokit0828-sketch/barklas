# both hands in front of the mouthpiece, palms together, rubbing.  u = how far the hands are up (0..1), s = slide in metres
import bpy,math
from mathutils import Vector as V, Matrix, Quaternion as Q
C=V((0,-.315,1.375)); UP=math.radians(38); GAP=.017
BON=[p+n for p in 'lr' for n in('ShldrBend','ShldrTwist','ForearmBend','ForearmTwist','Hand')]
FING=[p+n+str(i) for p in 'lr' for n in('Index','Mid','Ring','Pinky') for i in(1,2,3)]
def free(arm):          # these bones no longer follow the clip
    for a in bpy.data.actions:
        for l in a.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in list(cb.fcurves):
                        if any(f'"{b}"' in fc.data_path for b in BON+FING): cb.fcurves.remove(fc)
REST={}
def pose(arm,u,s,mid=C):
    P=arm.pose.bones; W=arm.matrix_world; up=bpy.context.view_layer.update
    if not REST: REST.update({b:P[b].matrix_basis.copy() for b in BON+FING})
    for b in BON+FING: P[b].matrix_basis=REST[b]
    up()
    H=lambda b:W@P[b].head
    def turn(b,R): m=W@P[b].matrix; h=m.translation.copy(); P[b].matrix=W.inverted()@(Matrix.Translation(h)@R.to_matrix().to_4x4()@Matrix.Translation(-h)@m); up()
    e=u*u*(3-2*u)
    for p,k in(('l',1),('r',-1)):
        sh,el,wr=H(p+'ShldrBend'),H(p+'ForearmBend'),H(p+'Hand'); a,b=(el-sh).length,(wr-el).length
        F0=(H(p+'Mid1')-wr).normalized(); T0=(H(p+'Index1')-H(p+'Pinky1')); T0=(T0-F0*T0.dot(F0)).normalized(); L=(H(p+'Mid1')-wr).length
        F=V((0,-math.cos(UP),math.sin(UP))); F=Q((1,0,0),k*.07)@F; N=V((-k,0,0)); T=N.cross(F) if k>0 else F.cross(N)*1; T=T if T.z>0 else -T
        goal=mid+V((k*GAP,0,0))+F*(s*k)-F*(L*.95)+V((k*.16,.10,-.30))*(1-e)*.9; goal=wr.lerp(goal,min(1,e*1.6)) if e<1 else goal
        d=goal-sh; D=min(d.length,(a+b)*.995); d.normalize(); x=(a*a-b*b+D*D)/(2*D); h=math.sqrt(max(0,a*a-x*x)); pole=V((k*.75,.10,-1)); pole=(pole-d*pole.dot(d)).normalized(); elb=sh+d*x+pole*h
        turn(p+'ShldrBend',(el-sh).rotation_difference(elb-sh)); turn(p+'ForearmBend',(H(p+'Hand')-H(p+'ForearmBend')).rotation_difference(sh+d*D-H(p+'ForearmBend')))
        # the palm: first the part of the turn that is a twist of the forearm, then the wrist
        ax=(H(p+'Hand')-H(p+'ForearmBend')).normalized(); w=H(p+'Hand'); f=(H(p+'Mid1')-w).normalized(); t=(H(p+'Index1')-H(p+'Pinky1')); t=(t-f*t.dot(f)).normalized()
        fr=lambda f,t:Matrix((f,t,f.cross(t))).transposed(); R=(fr(F,T)@fr(f,t).transposed()).to_quaternion(); R=Q().slerp(R if R.w>0 else -R,e)
        tw=Q((R.w,*(ax*V((R.x,R.y,R.z)).dot(ax)))).normalized(); part=Q().slerp(tw,.45); turn(p+'ForearmBend',part); turn(p+'ForearmTwist',part)
        w=H(p+'Hand'); f=(H(p+'Mid1')-w).normalized(); t=(H(p+'Index1')-H(p+'Pinky1')); t=(t-f*t.dot(f)).normalized(); R=(fr(F,T)@fr(f,t).transposed()).to_quaternion(); turn(p+'Hand',Q().slerp(R if R.w>0 else -R,e))
        for n in('Index','Mid','Ring','Pinky'):          # fingers straight along the palm
            for i in(1,2,3):
                b=p+n+str(i); dr=(W@P[b].tail-W@P[b].head).normalized(); turn(b,Q().slerp(dr.rotation_difference(F),e*.85))
