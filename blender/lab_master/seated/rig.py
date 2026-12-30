# the pod's own mechanism: every group turns about the pin that is modelled there, the cylinders follow their two ends
import math; from mathutils import Vector as V,Matrix
T,R=Matrix.Translation,Matrix.Rotation; rad=math.radians
def about(x,z,deg,y=-1.): return T((x,y,z))@R(rad(deg),4,'Y')@T((-x,-y,-z))
def ss(u): u=min(1.,max(0.,u)); return u*u*u*(u*(6*u-15)+10)
def go(f,a,b,over=.035): u=(f-a)/(b-a); k=ss(u); return k if u<.8 else k+over*math.sin(min(1,(u-.8)/.55)*math.pi)*math.exp(-max(0,u-1)*3)          # heavy: slow start, a small overshoot, settles
N=264; CUT=[('wide',0,40),('face',40,72),('rise',72,150),('front',150,216),('type',216,242),('keys',242,264)]          # shown in the order wide, face, rise, type, front
def shot(f): return next(c for c in CUT if c[1]<=f<c[2])
def P(f):          # 1 = lying back, 0 = at the controls
    q=lambda a,b:1-go(f,a,b)
    return dict(tilt=20*q(76,122),back=11*q(84,126),leg=20*q(90,130),ext=.12-.05*q(90,130),slide=.09*q(100,136),mon=-9*q(100,138),desk=92*q(108,146))
def group(n,c):
    if n.startswith('Worker'): return None
    if n.startswith(('Base_','Trunnion','Tilt_Clevis_Base','Outrigger')) or (n.startswith('Bolt') and c.z<.36): return 'base'
    if n.startswith('Act_'):
        k,w=n.split('_')[1:-1],n.split('_')[-1]; return ('B:' if ('Rod' in k or 'B' in k) else 'A:')+w
    if n.startswith(('Seat_Backrest','Seat_Slot','Headrest','Pillow','Logo_Headrest','Recline_Lever')) or (n.startswith('Seam') and c.z>.9): return 'back'
    if n.startswith(('Foot_Plate','Foot_Inner')): return 'ext'
    if n.startswith(('Leg_Rest','Leg_Clevis')): return 'leg'
    if n.startswith(('Desk_Top','Desk_Edge','Desk_Rib','Desk_Swivel','Keyboard','Mouse')): return 'desk'
    if n.startswith(('Monitor','Gantry_Beam','Gantry_Tilt')): return 'mon'
    if n.startswith(('Gantry_Column','Gantry_Carriage')): return 'slide'
    return 'cabin'
ACT={'tiltL':((-2.28,.355),'base',(-1.99,.535),'cabin'),'tiltR':((-2.28,.355),'base',(-1.99,.535),'cabin'),'reclineL':((-2.333,.618),'cabin',(-2.508,.612),'back'),'reclineR':((-2.333,.618),'cabin',(-2.508,.612),'back'),'legact':((-2.195,.618),'cabin',(-1.893,.574),'leg')}
def mats(f):
    p=P(f); C=about(-2.35,.53,-p['tilt']); M={'base':Matrix(),'cabin':C,'back':C@about(-2.485,.695,-p['back']),'leg':C@about(-2.0,.665,-p['leg'])}
    M['ext']=M['leg']@T(V((.66,0,-.75))*p['ext']); M['slide']=C@T((p['slide'],0,0)); M['mon']=M['slide']@about(-1.605,1.57,p['mon']); M['desk']=C@T((-2.,-.655,0))@R(rad(p['desk']),4,'Z')@T((2.,.655,0))
    for w,(a,ga,b,gb) in ACT.items():
        y=-1.; a0,b0=V((a[0],y,a[1])),V((b[0],y,b[1])); a1,b1=M[ga]@a0,M[gb]@b0; ang=lambda v:math.atan2(v.z,v.x); d=R(-(ang(b1-a1)-ang(b0-a0)),4,'Y'); M['A:'+w]=T(a1)@d@T(-a0); M['B:'+w]=T(b1)@d@T(-b0)
    return M,p
def cam(f):          # position, target, lens, f-stop, focus point (all in the room)
    n,a,b=shot(f); u=(f-a)/(b-a); L=lambda p,q,e=u:V(p).lerp(V(q),e)
    if n=='wide': return L((-2.95,-4.55,1.46),(-2.90,-4.40,1.44)),V((-2.30,-1.,1.26)),68,2.8,'head'
    if n=='face': return L((-1.38,-1.28,1.50),(-1.44,-1.24,1.49)),V((-2.55,-1.,1.41)),66,2.8,'head'
    if n=='rise': return L((-.55,-3.75,1.22),(-.85,-3.95,1.30),ss(u)),L((-2.42,-1.,1.10),(-2.20,-1.,1.08),ss(u*1.3)),58,3.5,'head'
    if n=='keys': return L((-1.62,-1.33,1.17),(-1.66,-1.26,1.18)),V((-2.09,-1.075,1.035)),42,2.8,'keys'
    if n=='type': return L((-2.50,-1.40,1.62),(-2.46,-1.37,1.58)),V((-1.95,-1.02,1.10)),29,2.8,'keys'
    return L((-1.16,-1.20,1.27),(-1.26,-1.16,1.26),ss(u)),V((-2.25,-1.,1.285)),44,2.8,'head'
