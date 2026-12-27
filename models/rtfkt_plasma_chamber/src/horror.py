"""サイエンスホラー版ワンカット(人物・流血なし)。 horror.py outdir start step [w h samples] / start を "=f1,f2" で指定コマのみ
容器の中で育った「何か」: 黒い菌糸状の浸食 → 覗き窓の眼 → 上半球がひとりでに開く → 触手"""
import footage as F, bpy, os, sys, math, random
import numpy as np
from mathutils import Vector, Matrix
from footage import E,sc,cP,bs,ss,wob,cam,k,l,g,g2,go,lens,val,led
import kit; from kit import *; from real import G
A=F.A; FPS=30; END=30.0; N=int(END*FPS)+1; ZC=E.ZC
bump=lambda t,c,w: math.exp(-((t-c)/w)**2)
# ---------- 時刻表 ----------
KNOCK=(7.0,7.45,7.9,10.6,10.85); EYE=12.9; SNAP=13.9; DARK=15.0; LIFT=15.9; BLACK=19.3; BURST=20.9; FALL=24.3; DRAG=27.5; JUMP=29.45
def bpm(t): return 50+18*ss((t-7)/6)+60*ss((t-15)/8)
_ph=np.cumsum([bpm(i/FPS)/60/FPS for i in range(N+200)])
def beat(t):
    p=_ph[max(0,min(len(_ph)-1,int(t*FPS)))]%1; return math.exp(-p*9)+.6*math.exp(-abs(p-.28)*16)
K=[(0,(-2.6,-5.9,1.50),(.1,0,1.25),33),(2.2,(-2.3,-5.3,1.48),(0,0,1.30),33),(3.6,(-1.9,-4.6,1.52),(-.35,-1.5,.15),35),(5.4,(-1.45,-4.0,1.50),(-.1,-1.0,.15),36),(6.8,(-1.2,-3.6,1.52),(0,-.4,.95),36),(7.3,(-1.2,-3.65,1.50),(0,-.2,1.35),38),(8.6,(-1.0,-3.3,1.52),(0,-.4,1.40),42),
 (10.2,(-.45,-2.75,1.53),(0,-.8,1.72),50),(11.8,(-.12,-2.35,1.56),(0,-.86,1.76),88),(13.2,(-.08,-2.28,1.57),(0,-.86,1.76),112),(14.5,(-.07,-2.26,1.57),(0,-.86,1.76),128),(14.95,(-.25,-2.7,1.45),(.25,-.4,1.55),60),(15.7,(-.75,-3.7,1.50),(0,0,1.55),36),(17.2,(-.85,-3.9,1.50),(0,0,1.60),36),
 (18.8,(-.65,-3.5,1.52),(0,-.2,1.52),52),(20.6,(-.6,-3.4,1.54),(0,-.3,1.52),66),(21.1,(-.7,-3.7,1.45),(0,-.3,1.5),48),(22.0,(-1.0,-4.5,1.48),(.1,-.8,1.35),34),(23.4,(-1.45,-5.5,1.40),(0,-1.2,1.25),33),(24.2,(-1.6,-5.8,.95),(-.6,-3.0,2.0),33),(24.7,(-1.65,-5.9,.20),(-.5,-2.0,.75),33),(25.2,(-1.65,-5.9,.16),(-.35,-1.6,.62),33),
 (27.45,(-1.65,-5.9,.16),(-.35,-1.6,.62),33),(27.75,(-1.5,-5.45,.15),(-.25,-1.4,.7),33),(28.15,(-1.42,-5.2,.16),(-.25,-1.4,.7),33),(28.5,(-1.15,-4.4,.16),(-.1,-1.0,.9),33),(29.1,(-.65,-3.0,.18),(0,-.4,1.3),33),(29.5,(-.45,-2.3,.22),(0,-.3,1.5),33),(30.2,(-.4,-2.1,.25),(0,-.3,1.5),33)]
F.flat=[(q[0],*q[1],*q[2],q[3]) for q in K]
def pose(t):
    q=F.path(t); v=sum((a-b)**2 for a,b in zip(F.path(t+.05)[:3],F.path(t-.05)[:3]))**.5/.1; walk=1-ss((t-24.0)/.6); st=min(1,v/.8)*walk; ph=t*(1.75+1.1*ss((t-21)/.6))*6.283; w=.06+.94*walk+ .5*ss((t-20.9)/.5)*walk
    p=Vector(q[:3])+Vector((.012*wob(t,1)+.016*st*math.sin(ph/2),.010*wob(t,2),.010*wob(t,3)+.024*st*abs(math.sin(ph/2))))*w; a=Vector(q[3:6]); D=(a-p).length
    a+=Vector((wob(t,4),0,wob(t,5)))*D*.0135*w*(1 if q[6]<50 else .55)
    for c,s in [(x,.010) for x in KNOCK]+[(EYE+.05,.03),(SNAP+.05,.05),(24.65,.12)]:
        if t>c: a+=Vector((math.sin(t*51),0,math.cos(t*43)))*D*s*math.exp(-(t-c)*7)
    dr=ss((t-DRAG)/.2)*(1-ss((t-29.6)/.2)); a+=Vector((math.sin(t*39),0,math.sin(t*57)))*.10*dr*min(1,v)
    cam.location=p; E.look(cam,a); cam.rotation_euler.rotate_axis('Z',math.radians((1.5+1.3*wob(t,6))*w+1.2*st*math.sin(ph/2)+74*ss((t-24.15)/.6)+6*dr*math.sin(t*23))); k.lens=q[6]; k.dof.focus_distance=max(.4,D-(.5 if q[6]<50 else .02))
# ---------- 材質 ----------
def ooze(name,alpha=None):
    mat(name,'#0c090f',0,.12,'none'); g_=G(MATS[name][0]); L_=g_.noise(9,8,.65,dist=.6); f=g_.noise(70,5,.7); g_.o(Roughness=g_.rng(L_,.35,.65,.05,.30),Base_Color=g_.mix(g_.rng(f,.5,.8),(.006,.004,.009,1),(.035,.022,.045,1)),Normal=g_.bump(g_.m('ADD',L_,g_.m('MULTIPLY',f,.25)),.7,.012)); g_.b.inputs['Coat Weight'].default_value=1; g_.b.inputs['Coat Roughness'].default_value=.04; return g_
ooze('ooze')
def veins(g_,scale,warp,src=None):
    """歪めたボロノイの境界=菌糸の網目"""
    q=g_.n('TexNoise'); q.inputs['Scale'].default_value=scale*.9; q.inputs['Detail'].default_value=7; g_.put(g_.tc,q.inputs['Vector']); s=g_.n('VectorMath',operation='SCALE'); g_.put(q.outputs[1],s.inputs[0]); s.inputs['Scale'].default_value=warp; ad=g_.n('VectorMath',operation='ADD'); g_.put(g_.tc,ad.inputs[0]); g_.put(s.outputs[0],ad.inputs[1])
    o=[]
    for m in (1,2.7): v=g_.n('TexVoronoi',feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value=scale*m; g_.put(ad.outputs[0],v.inputs['Vector']); o.append(v.outputs[0])
    return o
SPREAD=[]
def spreadval(g_): v=g_.n('Value'); SPREAD.append(v.outputs[0]); return v.outputs[0]
# 床の浸食: 中心から広がる
g_=ooze('ooze_floor'); a_,b_=veins(g_,2.1,.55); x=g_.n('SeparateXYZ'); g_.put(g_.tc,x.inputs[0]); rr=g_.m('SQRT',g_.m('ADD',g_.m('MULTIPLY',x.outputs[0],x.outputs[0]),g_.m('MULTIPLY',x.outputs[1],x.outputs[1]))); rr=g_.m('ADD',rr,g_.rng(g_.noise(1.7,6,.6),.3,.7,-.7,.7)); room=g_.m('SUBTRACT',spreadval(g_),rr)
w1=g_.rng(room,0,1.8,0,.085); w2=g_.rng(room,.25,2.2,0,.10); g_.o(Alpha=g_.m('MAXIMUM',g_.m('MAXIMUM',g_.m('LESS_THAN',a_,w1),g_.m('LESS_THAN',g_.m('MULTIPLY',b_,1),w2)),g_.m('GREATER_THAN',room,2.1)))
p=Part('Horror_floor_growth',cP); n=28; p.add(([(-4100+8200*i/n,-6900+8200*j/n+1500,2.6) for j in range(n+1) for i in range(n+1)],[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)]),'ooze_floor'); p.done()
# 装置の浸食: 分割面から上下へ
for n in ('white','purple','accent','sus','frame','gold'):
    m=bpy.data.materials[n]; h=G.__new__(G); h.nt=m.node_tree; h.b=next(q for q in h.nt.nodes if q.type=='BSDF_PRINCIPLED'); h.tc=next(q for q in h.nt.nodes if q.type=='TEX_COORD').outputs['Object']
    a_,b_=veins(h,6.5,.16); x=h.n('SeparateXYZ'); h.put(h.tc,x.inputs[0]); dz=h.m('ABSOLUTE',h.m('SUBTRACT',x.outputs[2],1.36)); room=h.m('SUBTRACT',h.m('MULTIPLY',spreadval(h),.22),h.m('ADD',dz,h.rng(h.noise(5,5,.6),.3,.7,-.14,.14)))
    f=h.m('MAXIMUM',h.m('LESS_THAN',a_,h.rng(room,0,.45,0,.032)),h.m('LESS_THAN',b_,h.rng(room,.08,.6,0,.036)))
    for sock,v in (('Base Color',(.008,.005,.011,1)),('Roughness',.08),('Metallic',0.)):
        i=h.b.inputs[sock]; src=i.links[0].from_socket if i.is_linked else i.default_value
        if sock=='Base Color': h.put(h.mix(f,src if i.is_linked else tuple(src),v),i)
        else: h.put(h.m('ADD',h.m('MULTIPLY',src,h.m('SUBTRACT',1,f)),h.m('MULTIPLY',f,v)),i)
# 眼
class Eye:
    all=[]
    def __init__(s,name,R,coll=cP):
        s.R=R; m=bpy.data.materials.new(name); q=G(m); s.v={}
        def V(n_,d): v=q.n('Value'); v.outputs[0].default_value=d; s.v[n_]=v.outputs[0]; return v.outputs[0]
        x=q.n('SeparateXYZ'); q.put(q.tc,x.inputs[0]); u=q.m('DIVIDE',x.outputs[0],R); w=q.m('DIVIDE',x.outputs[1],R); du=q.m('SUBTRACT',u,V('gx',0)); dv=q.m('SUBTRACT',w,V('gy',0)); d=q.m('SQRT',q.m('ADD',q.m('MULTIPLY',du,du),q.m('MULTIPLY',dv,dv)))
        th=q.n('CombineXYZ'); q.put(q.m('DIVIDE',du,q.m('ADD',d,.001)),th.inputs[0]); q.put(q.m('DIVIDE',dv,q.m('ADD',d,.001)),th.inputs[1]); q.put(q.m('MULTIPLY',d,.35),th.inputs[2])
        def nz(vec,sc_,det): t_=q.n('TexNoise'); t_.inputs['Scale'].default_value=sc_; t_.inputs['Detail'].default_value=det; q.put(vec,t_.inputs['Vector']); return t_.outputs[0]
        fib=nz(th.outputs[0],7.5,8); un=q.n('CombineXYZ'); q.put(u,un.inputs[0]); q.put(w,un.inputs[1]); ns=nz(un.outputs[0],3.2,8)
        iris=q.mix(q.rng(fib,.36,.66),(.035,.008,.11,1),(.60,.38,1,1)); iris=q.mix(q.rng(d,.30,.20),iris,(.85,.74,1,1)); iris=q.mix(q.rng(d,.46,.58),iris,(.004,.002,.008,1))
        e=q.n('TexVoronoi',feature='DISTANCE_TO_EDGE'); e.inputs['Scale'].default_value=3.4; wv=q.n('VectorMath',operation='ADD'); q.put(un.outputs[0],wv.inputs[0]); cc=q.n('CombineXYZ'); q.put(ns,cc.inputs[0]); q.put(ns,cc.inputs[1]); q.put(cc.outputs[0],wv.inputs[1]); q.put(wv.outputs[0],e.inputs['Vector'])
        scl=q.mix(q.rng(e.outputs[0],.05,.0),(.085,.066,.088,1),(.030,.004,.055,1)); scl=q.mix(q.rng(d,.55,1.15),scl,(.012,.007,.018,1)); col=q.mix(q.rng(d,.57,.60),iris,scl)
        pw=V('pupil',.2); pu=q.m('ADD',q.m('POWER',q.m('ABSOLUTE',q.m('DIVIDE',du,pw)),1.5),q.m('POWER',q.m('ABSOLUTE',q.m('DIVIDE',dv,.47)),1.5)); pu=q.m('ADD',pu,q.rng(fib,.3,.7,-.12,.12)); col=q.mix(q.rng(pu,1.12,.95),col,(0,0,0,1))
        lid=q.m('SUBTRACT',q.m('ABSOLUTE',q.m('ADD',w,q.m('MULTIPLY',u,.12))),q.m('MULTIPLY',V('open',0),q.m('SUBTRACT',1.02,q.m('MULTIPLY',q.m('MULTIPLY',u,u),.62)))); lid=q.m('ADD',lid,q.rng(ns,.3,.7,-.05,.05)); lf=q.rng(lid,-.02,.03); col=q.mix(lf,col,(.010,.006,.014,1))
        q.o(Base_Color=col,Emission_Color=col,Emission_Strength=V('glow',.5),Roughness=.10); q.b.inputs['Coat Weight'].default_value=1; q.b.inputs['Coat Roughness'].default_value=.015
        q.put(q.bump(q.m('ADD',q.m('MULTIPLY',lf,.8),q.m('MULTIPLY',ns,q.m('MULTIPLY',lf,.6))),.6,R*.25),q.b.inputs['Normal'])
        kit.MATS[name]=(m,0); pt=Part(name,coll); pt.add(rev([(0,-R*300)]+[(R*1000*math.sin(math.radians(a)),R*520*math.cos(math.radians(a))) for a in range(90,-1,-6)],72,0),name); s.o=pt.done(); s.o.hide_render=True; Eye.all.append(s)
    def set(s,M=None,**kw):
        if M is not None: s.o.matrix_world=M
        for a_,v in kw.items(): s.v[a_].default_value=v
        s.o.hide_render=False
def mframe(d,o): M=frame(d,0,Vector(o)*1000); M.translation*=.001; return M
D0=E.sph(-90,E.PL); W0=E.C*.001+D0*.966; win=Eye('Horror_window_eye',.062); jump=Eye('Horror_jump_eye',.30)
# 容器内の塊
random.seed(11); bm=E.bmesh.new(); E.bmesh.ops.create_icosphere(bm,subdivisions=6,radius=1); me=bpy.data.meshes.new('Horror_mass'); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(MATS['ooze'][0]); mass=bpy.data.objects.new('Horror_mass',me); cP.objects.link(mass)
U=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',U); U=U.reshape(-1,3); WV=[(np.array([random.gauss(0,1) for _ in range(3)])*fq,random.uniform(0,6.28),am,random.uniform(.6,2.2)) for fq,am in ((2,.05),(2.6,.05),(4,.035),(5,.03),(8,.018),(9,.016),(15,.008),(17,.007))]
def mass_r(u,t): return .40+.02*beat(t)+sum(am*np.abs(np.sin(u@w+p0+t*sp))*1.3-am*.6 for w,p0,am,sp in WV)
MC=np.array([0,0,1.42]); SQ=np.array([1,1,.80])
eyes=[]
for i,(az,el,R) in enumerate(((-96,8,.060),(-72,20,.036),(-118,17,.042),(-58,3,.047),(-133,2,.033),(-84,27,.026),(-106,-9,.024),(-45,18,.028),(-147,19,.024),(-78,-7,.019),(-111,31,.018))): eyes.append((Eye(f'Horror_eye_{i}',R),np.array(E.sph(az,el)),BLACK+.45+(0,.75,.55,.95,.7,1.1,1.0,1.2,1.15,1.28,1.3)[i]))
# 触手
NT,NS,NR=30,110,10; T=[]; random.seed(5)
for i in range(NT):
    air=i%4==0; az=random.uniform(-150,-55) if i<22 else random.uniform(30,190)
    T.append(dict(az=az,air=air,r0=random.uniform(.020,.040),L=random.uniform(3.0,5.6) if not air else random.uniform(1.5,2.5),ph=random.uniform(0,6.28),dly=random.uniform(0,.9),h=random.uniform(.0,.12),w=random.uniform(.8,1.6),sw=random.uniform(-.35,.35)))
T[0].update(az=-107,air=False,L=5.4,dly=.1,r0=.045,sw=0); T[1].update(az=-103,air=False,L=5.2,dly=.3,sw=.1)
faces=[(q*(NS*NR)+a*NR+b,q*(NS*NR)+a*NR+(b+1)%NR,q*(NS*NR)+(a+1)*NR+(b+1)%NR,q*(NS*NR)+(a+1)*NR+b) for q in range(NT) for a in range(NS-1) for b in range(NR)]
tm=bpy.data.meshes.new('Horror_tendrils'); tm.from_pydata([(0,0,0)]*(NT*NS*NR),[],faces); tm.shade_smooth(); tm.materials.append(MATS['ooze'][0]); to=bpy.data.objects.new('Horror_tendrils',tm); cP.objects.link(to)
def tendrils(t):
    out=np.zeros((NT,NS,NR,3),'f4')
    for i,q in enumerate(T):
        gr=float(ss((t-BURST-q['dly'])/2.6))**.8+.12*ss((t-24.5)/4); 
        if gr<=0: out[i]=[0,0,1.42]; continue
        s=np.linspace(0,1,NS)*q['L']*gr; r0=.36
        if q['air']: rad=np.interp(s,[0,.35,1,1.8,3],[r0,.72,1.25,1.95,3.0]); z=np.interp(s,[0,.35,1,1.8,3],[1.45,1.53,1.75+q['h'],1.70,1.3])
        else:
            rad=np.interp(s,[0,.32,.70,1.30,1.95,6],[r0,.68,.95,1.10,1.45,5.3]); z=np.interp(s,[0,.32,.70,1.30,1.95,6],[1.45,1.52+q['h'],1.35,.72,.035,.035])
        kr=np.ones(13)/13; rad=np.convolve(np.pad(rad,6,'edge'),kr,'valid'); z=np.convolve(np.pad(z,6,'edge'),kr,'valid')
        am=np.clip(s-.25,0,2.2)*.13; la=am*np.sin(s*3.6*q['w']-t*2.6*q['w']+q['ph'])+.4*am*np.sin(s*8.1-t*4.3+q['ph']*2)+q['sw']*np.clip(s-.6,0,9)*.35
        z=z+(am*.55*np.cos(s*4.4-t*3.1+q['ph']) if q['air'] else np.maximum(0,.35*am*np.sin(s*6-t*3.4+q['ph']))*(s>.4)); a=math.radians(q['az']); er=np.array([math.cos(a),math.sin(a)]); et=np.array([-er[1],er[0]])
        P=np.concatenate([er*rad[:,None]+et*la[:,None],z[:,None]],1); TT=np.gradient(P,axis=0); TT/=np.linalg.norm(TT,axis=1)[:,None]+1e-9; X=np.cross(TT,[0,0,1.]); X/=np.linalg.norm(X,axis=1)[:,None]+1e-6; Y=np.cross(TT,X)
        f=np.linspace(0,1,NS); rr_=q['r0']*(1-f)**.75*(1+.22*np.sin(s*46)+.18*np.sin(s*17-t*5))*min(1,gr*3)+.0012; P[:,2]=np.maximum(P[:,2],rr_*.7+.002)
        c=np.arange(NR)*2*math.pi/NR; out[i]=P[:,None]+rr_[:,None,None]*(X[:,None]*np.cos(c)[None,:,None]+Y[:,None]*np.sin(c)[None,:,None])
    return out
def light(n_,loc,r_): q=bpy.data.lights.new(n_,'POINT'); q.color=(.40,.22,1); q.shadow_soft_size=r_; o=bpy.data.objects.new(n_,q); o.location=loc; cP.objects.link(o); o.visible_camera=False; return q,o
li,lio=light('Gap_light_back',(0,.42,1.50),.05); lt,lto=light('Gap_light_top',(0,-.05,1.80),.06); lf_,lfo=light('Gap_light_front',(.30,-.36,1.41),.04)
led.default_value=0; bs('h_win')['Emission Strength'].default_value=.012; bs('h_led')['Base Color'].default_value=(.10,.10,.10,1); bs('h_ind')['Emission Strength'].default_value=.15; bs('screen')['Emission Strength'].default_value=.1
def lamp(t):
    if t<DARK: v=1-.8*(math.sin(t*41)>.985)-.5*sum(bump(t,x+.05,.05) for x in KNOCK); return max(.08,v)
    if t<16.6: return 0
    if t<BLACK: return .9*(1 if t>16.85 or int(t*30)%3 else .1)
    if t<BURST: return 0
    if t<24.4: return 1.0 if ((t-BURST)%.62)<.36 else .03          # 約1.6Hzの明滅(3Hz未満に抑える)
    if t<JUMP: return 1.15+.12*math.sin(t*9)-.45*(math.sin(t*5.3)>.93)
    return .16
def state(t):
    pose(t); b=beat(t); L_=.35*ss((t-LIFT)/2.6)+(.006*math.sin(t*61)*ss((t-LIFT)/.3)*(1-ss((t-18.2)/.5))); Lz=max(0,L_)
    bpy.data.objects['LIFT_ctrl'].location.z=Lz; bpy.data.objects['ICP_discharge'].location.z=1.35*0+DZ+Lz
    pl=.10+.42*b*(1+.5*ss((t-7)/6))+1.0*bump(t,SNAP,.12)+.9*ss((t-LIFT)/1.5)*(1-ss((t-BLACK)/.25))
    if BLACK+.2<t<BURST: pl=.0
    if t>BURST: pl=.35+.8*b
    val.default_value=1.7*pl; g.energy=9*pl*(1+3.5*ss((t-BURST)/.4)); go.location.z=2.17+Lz; g2.energy=0; lens['Emission Strength'].default_value=0
    gp=ss((Lz-.004)/.05)*(1-ss((t-BLACK)/.2))+(.55+1.0*b)*ss((t-BURST)/.3); fl=1+.25*math.sin(t*31)*math.sin(t*13)
    li.energy=55*gp*fl; lt.energy=40*gp*fl; lf_.energy=7*gp*fl; lto.location.z=1.62+Lz*.8
    sp=1.75+.9*ss(t/12)+.9*ss((t-14)/5)+1.7*ss((t-BURST)/5)
    for v in SPREAD: v.default_value=sp
    l.energy=48*lamp(t); sc.view_settings.exposure=2.75-1.25*ss((t-10)/1.8)*(1-ss((t-14.7)/.5))+.5*ss((t-DARK)/.6)*(1-ss((t-LIFT-.4)/.8))-.9*ss((t-LIFT-.4)/1.2)*(1-ss((t-BLACK)/.3))+.3*ss((t-BLACK)/.4)*(1-ss((t-BURST)/.1))+1.0*ss((t-BURST)/.2)-.9*ss((t-28.6)/.6)-1.7*ss((t-JUMP+.03)/.05)
    # 窓の眼
    for e in Eye.all: e.o.hide_render=True
    M=mframe(D0,W0+Vector((0,0,Lz))); op=0 if t<EYE else .80*ss((t-EYE)/.16)*(1-.96*bump(t,13.45,.06)); op=op if t<SNAP else .80+.14*ss((t-SNAP)/.08)
    gx,gy=(.34*math.sin(1.1*t)+.12,.16) if t<SNAP-.0 else (-.02,-.27); 
    if SNAP<t<SNAP+.08: gx=.2*(1-(t-SNAP)/.08)
    win.set(M,open=max(op,.05*(1+math.sin(t*2.1))),gx=gx+.012*wob(t*3,8),gy=gy,pupil=.24 if t<SNAP else .24-.17*ss((t-SNAP-.12)/.25)+.05*b,glow=(.35+.25*b)*(1-ss((t-DARK)/.3)*(t<BURST)))
    # 塊と眼
    Z=MC+np.array([0,0,.05*ss((t-LIFT-1)/2)]); r=mass_r(U,t)*(.93+.10*ss((t-LIFT)/3)); me.vertices.foreach_set('co',((U*r[:,None])*SQ+Z).astype('f4').ravel()); me.update()
    for e,u,t0 in eyes:
        rr_=float(mass_r(u,t))*(.93+.10*ss((t-LIFT)/3)); P=u*rr_*SQ+Z; o_=ss((t-t0)/.14)*(1-.95*bump((t+u[0]*3)%2.9,1.4,.07)); lk=ss((t-20.72)/.07); C_=Vector(P); n_=Vector(u*np.array([1,1,.6])).normalized(); M=mframe(n_,C_-n_*e.R*.12); M=M@Matrix.Scale(1,4)
        loc=(M.inverted()@cam.location).normalized(); sx,sy=.36*math.sin(t*1.7+u[0]*9),.2*math.cos(t*1.3+u[1]*7)
        if t>LIFT: e.set(M,open=.85*o_,gx=sx*(1-lk)+loc.x*.42*lk,gy=sy*(1-lk)+loc.y*.42*lk,pupil=.26-.17*lk,glow=.75 if t<BURST else .45)
    tm.vertices.foreach_set('co',tendrils(t).ravel()); tm.update(); to.hide_render=t<BURST
    # 最後の一瞬
    if t>=JUMP: 
        d=.74-.24*ss((t-JUMP)/.45); M=cam.matrix_world if False else Matrix.LocRotScale(cam.location,cam.rotation_euler,None); jump.set(M@Matrix.Translation((.01,-.01,-d)),open=.74*ss((t-JUMP-.02)/.10),gx=0,gy=0,pupil=.30-.23*ss((t-JUMP-.14)/.14),glow=.28); k.dof.focus_distance=d-.15
DZ=bpy.data.objects['ICP_discharge'].location.z
if __name__=='__main__':
    out=os.path.abspath(A[0]); os.makedirs(out,exist_ok=True); r=sc.render
    for f in ([int(x) for x in A[1][1:].split(',')] if A[1][0]=='=' else range(int(A[1]),N,int(A[2]))):
        r.filepath=f'{out}/{f:04d}.png'
        if os.path.exists(r.filepath): continue
        sc.frame_set(f); state(f/FPS); bpy.ops.render.render(write_still=True)
