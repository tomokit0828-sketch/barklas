# the wearer takes the seat: wearer keeps their own frame, the pod comes to them
import bpy,math; from mathutils import Vector as V,Matrix,Quaternion
SX,SY,SZ=-2.36,-1.0,-.07        # pod point under the wearer's origin; -y of the wearer is +x of the pod
P=Matrix.Translation((SX,SY,SZ))@Matrix.Rotation(math.pi/2,4,'Z')
ROLL=1
def load(path='../lm/scene.blend',clip='Stow',f=20,pod='pod.blend'):
    bpy.ops.wm.open_mainfile(filepath=path,use_scripts=False); sc=bpy.context.scene; bpy.ops.preferences.addon_enable(module='cycles')
    arm=bpy.data.objects['ラボマスター']
    for t in arm.animation_data.nla_tracks: t.mute=t.name!=clip
    sc.frame_set(f); B={b.name:b.matrix_basis.copy() for b in arm.pose.bones}
    for t in arm.animation_data.nla_tracks: t.mute=True
    arm.animation_data.action=None
    for b in arm.pose.bones: b.matrix_basis=B[b.name]
    with bpy.data.libraries.load(pod) as (a,b): b.objects=a.objects
    I=P.inverted(); pods=[]
    for o in b.objects: sc.collection.objects.link(o)
    bpy.context.view_layer.update(); W={o:o.matrix_world.copy() for o in b.objects}
    for o in b.objects: o.matrix_world=I@W[o]; pods.append(o)
    bpy.context.view_layer.update(); return sc,arm,pods
def up(): bpy.context.view_layer.update()
def aim(arm,n,d):
    b=arm.pose.bones[n]; up(); M=b.matrix.copy(); q=(M.col[1].to_3d()).rotation_difference(V(d)); h=M.translation.copy(); b.matrix=Matrix.Translation(h)@q.to_matrix().to_4x4()@Matrix.Translation(-h)@M; up()
def turn(arm,n,ax,deg):
    b=arm.pose.bones[n]; up(); M=b.matrix.copy(); h=M.translation.copy(); b.matrix=Matrix.Translation(h)@Matrix.Rotation(math.radians(deg),4,ax)@Matrix.Translation(-h)@M; up()
def reach(arm,s,wrist,pole):
    p=arm.pose.bones; up(); S=p[s+'ShldrBend'].head.copy(); a=(p[s+'ShldrTwist'].head-S).length+(p[s+'ForearmBend'].head-p[s+'ShldrTwist'].head).length; c=(p[s+'ForearmTwist'].head-p[s+'ForearmBend'].head).length+(p[s+'Hand'].head-p[s+'ForearmTwist'].head).length
    W=V(wrist); d=W-S; L=min(d.length,(a+c)*.995); u=d.normalized(); x=(a*a-c*c+L*L)/(2*L); h=math.sqrt(max(0,a*a-x*x)); q=(V(pole)-u*V(pole).dot(u)).normalized(); E=S+u*x+q*h; W=S+u*L
    for n in('ShldrBend','ShldrTwist'): aim(arm,s+n,(E-p[s+n].head))
    for n in('ForearmBend','ForearmTwist'): aim(arm,s+n,(W-p[s+n].head))

def sit(arm,hands=True):
    turn(arm,'abdomenLower','X',-7)      # back against the seat
    for s,k in(('l',1),('r',-1)):
        for n in('ThighBend','ThighTwist'): aim(arm,s+n,(k*.12,-1,.03))
        aim(arm,s+'Shin',(k*.02,-.66,-.75))
        reach(arm,s,(k*.12,-.27,1.088),(k*.7,.25,-1))
        for n,g in(('ForearmTwist',45),('Hand',40)): b=arm.pose.bones[s+n]; up(); turn(arm,s+n,b.matrix.col[1].to_3d(),k*g*ROLL)
        aim(arm,s+'Hand',(-k*.15,-1,-.10))
        for n,g in(('1',16),('2',24),('3',16)):          # fingers over the keys
            for q in('Index','Mid','Ring','Pinky'):
                if s+q+n in arm.pose.bones: turn(arm,s+q+n,'X',g)
    turn(arm,'neckLower','X',9); turn(arm,'head','X',4)

def legrest(pods,d=.12):          # the leg rest slides out on its own tubes to the wearer's length
    for o in pods:
        if o.name.startswith(('Foot_Inner_Tube','Foot_Plate')): o.matrix_world=Matrix.Translation(V((0,-.66,-.75))*d)@o.matrix_world
CAM={'front':((-1.22,-1.18,1.25),(-2.25,-1.0,1.285),44,2.8,''),'side':((-2.62,-2.75,1.38),(-2.14,-1.,1.27),48,2.8,'')}
def cam(name):
    p,t,l,st,_=CAM[name]; q=(V(t)-V(p)).to_track_quat('-Z','Y').to_matrix().to_4x4(); return Matrix.Translation(V(p))@q,l,st          # in the room
KEYTOP=.986+.07
import random
def _strokes():
    r=random.Random(5); o=[]; t=152.; last=None
    while t<268:
        h=r.choice('lr') if last is None else ('r' if last=='l' else 'l') if r.random()<.7 else last; q=r.choices(('Index','Mid','Ring','Pinky','Thumb'),(5,4,2.5,1.2,1.6))[0]
        if not any(n==h+q and t-a<6 for a,n in o): o.append((t,h+q)); last=h
        t+=r.choice((1.9,2.3,2.8,3.4)) if r.random()>.07 else 7
    return o
STROKES=[q for q in _strokes() if not 184<q[0]<213]          # nobody types once the screens are dead
def stroke(f,name):          # height of a fingertip over its key: up before the blow, down fast, held a moment, away
    z=0.
    for t,n in STROKES:
        if n==name and -3.5<f-t<4: d=f-t; z+=.014*math.sin(math.pi*(d+3.5)/3.) if d<-.5 else -.0045*(1 if d<1.2 else max(0,1-(d-1.2)/1.6))
    return z
def pressed(f,name): return max(0.,min(1.,-stroke(f,name)/.0045))
def seat(arm,f,p,nod,wv):          # the moving version: back and legs follow the seat, the hands leave the arm rests for the keys once the desk is there
    from rig import ss
    turn(arm,'abdomenLower','X',-7-p['back']); k_=ss((f-128)/26); br=.4*math.sin(f/24*1.9); turn(arm,'chestLower','X',-br)
    for s,k in(('l',1),('r',-1)):
        for n in('ThighBend','ThighTwist'): aim(arm,s+n,(k*.12,-1,.03))
        a=math.radians(p['leg']); d=V((k*.02,-.66*math.cos(a)-.75*math.sin(a),-.75*math.cos(a)+.66*math.sin(a))); aim(arm,s+'Shin',d)
        rest=V((k*.285,-.09-.10*0+math.sin(math.radians(p['back']))*.10,1.075)); keys=V((k*.112+.008+.006*wv(f/24*1.3,k+4),-.203+.004*wv(f/24*1.1,k+7),1.118+.004*wv(f/24*2.2,k))); u=ss((f-126-(3 if k<0 else 0))/24); W=rest.lerp(keys,u)+V((0,0,.05*math.sin(math.pi*u)))
        reach(arm,s,W,(k*.7,.25,-1))
        for n,g in(('ForearmTwist',45),('Hand',40)): b=arm.pose.bones[s+n]; up(); turn(arm,s+n,b.matrix.col[1].to_3d(),k*g*ROLL)
        aim(arm,s+'Hand',(-k*.15*u+k*.05*(1-u),-1,-.10-.12*(1-u)))
        for j,(n,g) in enumerate((('1',16),('2',24),('3',16))):
            for i,q in enumerate(('Index','Mid','Ring','Pinky')):
                if s+q+n in arm.pose.bones: turn(arm,s+q+n,'X',g*(.9+.1*u))
        if u>.9:          # every fingertip finds its key: resting on it, lifting, striking
            w=ss((u-.9)/.1)
            for q in('Index','Mid','Ring','Pinky','Thumb'):
                zt=KEYTOP+.008+stroke(f,s+q)
                for _ in range(4):
                    up(); a=arm.pose.bones[s+q+'1']; e=arm.pose.bones[s+q+'3'].tail; r=math.hypot(e.x-a.head.x,e.y-a.head.y); turn(arm,s+q+'1','X',max(-25,min(25,math.degrees((e.z-zt)/max(r,.02))))*w)
    turn(arm,'neckLower','X',9+p['back']*.8+nod*.55); turn(arm,'head','X',4+nod*.45)
