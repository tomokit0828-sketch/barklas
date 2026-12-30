# the film: 24 frames a second.  Camera in the wearer's own frame: angle round the head (0 = in front, + = wearer's left), distance, rise, target
import math
from mathutils import Vector as V, Matrix
FPS=24; PLACE=(4.55,1.30); CUT=[('A',0,66),('B',66,108),('C',108,150),('D',150,204),('E',204,288),('G',288,372),('H',372,420)]; N=420; ORDER=[*range(0,66),*range(204,288),*range(372,420),*range(66,150),*range(288,372)]; OFF=30          # lights go out at frame OFF
KEY={'H':((7,.98,.02,(.0,-.04,1.50)),(0,.72,.0,(.0,-.05,1.495)),60,5.0),
     'G':((-26,.46,-.02,(-.012,-.10,1.468)),(28,1.36,.0,(.0,-.02,1.515)),60,2.8),
     'E':((-21,1.14,.05,(.0,-.13,1.45)),(-9,.95,.03,(.0,-.15,1.442)),60,9.0),
     'A':((28,1.36,.0,(.0,-.02,1.515)),(10,1.02,-.02,(.0,-.03,1.505)),60,2.8),
     'B':((78,.42,.05,(.152,.022,1.512)),(52,.44,.02,(.108,-.02,1.468)),60,4.0),
     'C':((212,.74,.10,(0,.05,1.525)),(170,.60,.05,(0,.07,1.512)),60,4.0),
     'D':((-26,.46,-.02,(-.012,-.10,1.468)),(5,1.12,.0,(.0,-.03,1.505)),60,4.5)}
def shot(f): return next(c for c in CUT if c[1]<=f<c[2] or (c[2]==N and f>=N))
def cam(f):
    n,a,b=shot(f); f0=f; p,q,lens,stop=KEY[n]; u=(f-a)/(b-a-1); u=u*.55+.45*(u*u*(3-2*u)) if n not in 'DG' else 1-(1-u)**2.6; L=lambda x,y:x+(y-x)*u
    f=f-372 if n=='G' else f; az,d,up=math.radians(L(p[0],q[0])),L(p[1],q[1]),L(p[2],q[2]); t=V([L(x,y) for x,y in zip(p[3],q[3])]); sh=V((math.sin(f*.11)*.0016+math.sin(f*.043+1)*.003,0,math.sin(f*.09+2)*.0014+math.sin(f*.037)*.003))*d
    c=t+V((math.sin(az)*d,-math.cos(az)*d,up))+sh*.6; M=(t+sh-c).to_track_quat('-Z','Y').to_matrix().to_4x4(); M.translation=c
    foc=d-(.12 if n in 'ADGH' else .13 if n=='E' else .02 if n=='B' else .10); return M,lens,stop,foc
def put(c,f,place=None):
    M,l,s,foc=cam(f); c.matrix_world=(Matrix.Translation((*place,0)) if place else Matrix())@M; D=c.data; D.sensor_fit='VERTICAL'; D.sensor_height=36; D.lens=l; D.clip_start=.02; D.dof.use_dof=True; D.dof.focus_distance=foc; D.dof.aperture_fstop=s
def power(f): return 0.          # the room stays dark
def step(f,a):          # a lamp striking: two short flashes, then it stays
    d=f-a
    return 0. if d<0 else {0:.8,1:.15,2:.0,3:.95,4:.35,5:1.25,6:1.15,7:1.07}.get(int(d),1.)
def fade(f,a): return {0:.35,1:.9,2:.12,3:.5,4:.08}.get(int(f-a),0.) if f>=a else 1.
def lit(group,f):          # when each group of lamps comes on, in the first shot
    return step(f,{'pink':20,'eye':25,'front':27,'green':37,'rest':41,'pack':44}[group]) if f<66 else fade(f,{'green':328,'front':333,'rest':338,'eye':343,'pack':349,'pink':355}[group]) if 288<=f<372 else 1.

SLUMP=33.          # degrees the head hangs while everything is dark
def _nods():
    x,v,h={},0,1/24/20; a=SLUMP; w,z=2*math.pi*4.4,.40
    for f in range(66):
        x[f]=a
        for i in range(20): t=f+i/20; goal=SLUMP if t<20.5 else SLUMP*.80 if t<24.5 else 0.; v+=(-w*w*(a-goal)-2*z*w*v)*h; a+=v*h
    a=v=0; w,z=2*math.pi*1.25,.62
    for f in range(288,372):
        x[f]=a
        for i in range(20): t=f+i/20; goal=SLUMP if t>=344 else 0.; v+=(-w*w*(a-goal)-2*z*w*v)*h; a+=v*h
    for f in range(360,372): k=(f-359)/12; k=k*k*(3-2*k); x[f]=x[f]*(1-k)+SLUMP*k
    return x
NOD=_nods()
def nod(f): return NOD.get(f,0.) if f<372 else 9.*(1-min(1,max(0,(f-381)/12)))

def _turns():          # the head turning to look into the lens: after the jerk in the first shot, and in the shot of its own
    x={}; h=1/24/20
    for a0,b0,start,when,w,z in((0,66,0.,37,1.5,.80),(372,420,-40.,381,1.9,.72)):
        a,v=start,0.
        for f in range(a0,b0):
            x[f]=a; s=shot(f); p,q=KEY[s[0]][:2]; u=(f-a0)/(b0-a0-1); az=p[0]+(q[0]-p[0])*(u*.55+.45*u*u*(3-2*u))
            for i in range(20): t=f+i/20; w1=2*math.pi*w; v+=(-w1*w1*(a-(az if t>=when else start))-2*z*w1*v)*h; a+=v*h
    return x
TURN=_turns()
def turn(f): return TURN.get(f,0.)
def tilt(f): u=max(0.,min(1.,(f-384)/16)) if 372<=f<420 else 0.; return 5.*u*u*(3-2*u)
