"""実写寄りの表現: 経年した塗装・金属の材質、実験棟、写真風の後処理"""
import bpy,math,random,os
from mathutils import Vector,Matrix
import kit
from kit import *

class G:
    """ノード記述の短縮"""
    def __init__(s,m):
        s.nt=m.node_tree; s.b=next(n for n in s.nt.nodes if n.type=='BSDF_PRINCIPLED')
        for n in list(s.nt.nodes):
            if n.type not in('BSDF_PRINCIPLED','OUTPUT_MATERIAL'): s.nt.nodes.remove(n)
        s.tc=s.nt.nodes.new('ShaderNodeTexCoord').outputs['Object']
    def n(s,t,**k):
        q=s.nt.nodes.new('ShaderNode'+t)
        for a,v in k.items(): setattr(q,a,v)
        return q
    def put(s,v,i):
        if isinstance(v,bpy.types.NodeSocket): s.nt.links.new(v,i)
        else: i.default_value=v
    def m(s,op,*x,clamp=False):
        q=s.n('Math',operation=op,use_clamp=clamp)
        for i,v in enumerate(x): s.put(v,q.inputs[i])
        return q.outputs[0]
    def noise(s,scale,detail=5,rough=.6,st=(1,1,1),dist=0):
        mp=s.n('Mapping'); mp.inputs['Scale'].default_value=st; s.put(s.tc,mp.inputs[0]); q=s.n('TexNoise'); s.put(mp.outputs[0],q.inputs['Vector'])
        for k,v in (('Scale',scale),('Detail',detail),('Roughness',rough),('Distortion',dist)): q.inputs[k].default_value=v
        return q.outputs[0]
    def rng(s,x,a,b,c=0,d=1):
        q=s.n('MapRange'); 
        for i,v in enumerate((x,a,b,c,d)): s.put(v,q.inputs[i])
        return q.outputs[0]
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA'); s.put(f,q.inputs[0]); s.put(a,q.inputs[6]); s.put(b,q.inputs[7]); return q.outputs[2]
    def up(s):
        g=s.n('NewGeometry'); x=s.n('SeparateXYZ'); s.put(g.outputs['Normal'],x.inputs[0]); return g,x.outputs[2]
    def ao(s,d): q=s.n('AmbientOcclusion',samples=4); q.inputs['Distance'].default_value=d; return q.outputs['AO']
    def bevel(s,r=.0012): q=s.n('Bevel',samples=4); q.inputs[0].default_value=r; return q.outputs[0]
    def bump(s,h,st,dist,nrm=None):
        q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=dist; s.put(h,q.inputs['Height'])
        if nrm: s.put(nrm,q.inputs['Normal'])
        return q.outputs[0]
    def o(s,**k):
        for a,v in k.items(): s.put(v,s.b.inputs[a.replace('_',' ')])

DUST=(.30,.29,.275,1); GRIME=(.035,.032,.03,1)
def paint(name,rough,wear=.5,peel=.05,dust=.35,coat=None):
    m=bpy.data.materials[name]; g=G(m); c=tuple(g.b.inputs['Base Color'].default_value); L=g.noise(2.6,7,.62); F=g.noise(38,6,.7)
    bv=g.bevel(); ge,uz=g.up(); dt=g.n('VectorMath',operation='DOT_PRODUCT'); g.put(bv,dt.inputs[0]); g.put(ge.outputs['Normal'],dt.inputs[1])
    edge=g.m('MULTIPLY',g.rng(dt.outputs['Value'],.985,.90),g.rng(F,.56,.66)); edge=g.m('MULTIPLY',edge,wear)
    d=g.m('MULTIPLY',g.m('MULTIPLY',g.rng(uz,.25,1),g.rng(L,.35,.75)),dust); gr=g.m('MULTIPLY',g.rng(g.ao(.035),.75,.25),g.rng(F,.25,.7,.25,.75))
    tone=g.mix(g.rng(L,.3,.7,0,.16),c,tuple(x*.72 for x in c[:3])+(1,)); col=g.mix(gr,tone,GRIME); col=g.mix(d,col,DUST); col=g.mix(edge,col,(.33,.33,.34,1))
    r=g.m('ADD',g.rng(L,.3,.7,rough-.07,rough+.10),g.m('MULTIPLY',g.rng(F,.45,.75),.10)); r=g.m('ADD',r,g.m('MULTIPLY',d,.5),clamp=True)
    g.o(Base_Color=col,Roughness=r,Metallic=g.m('MULTIPLY',edge,.9),Normal=g.bump(g.noise(520,2,.5),peel,.0004,bv))
    if coat is not None: g.b.inputs['Coat Weight'].default_value=coat; g.b.inputs['Coat Roughness'].default_value=.12
def metal(name,col,rough,streak=.5,dust=.18,grime=.6,aniso=0,metallic=1):
    m=bpy.data.materials[name]; g=G(m); c=srgb(col); g.b.inputs['Base Color'].default_value=c; L=g.noise(3.2,6,.6); F=g.noise(55,7,.72)
    a=g.noise(24,4,.6,(1,1,42)); b=g.noise(24,4,.6,(38,1,1)); s=g.m('MULTIPLY',g.m('ADD',a,b),.5)     # 研磨目(2方向)
    bv=g.bevel(.0008); _,uz=g.up(); d=g.m('MULTIPLY',g.m('MULTIPLY',g.rng(uz,.4,1),g.rng(L,.4,.75)),dust); gr=g.m('MULTIPLY',g.rng(g.ao(.022),.7,.2),grime)
    tone=g.mix(g.rng(L,.3,.7,0,.22),c,tuple(x*y for x,y in zip(c[:3],(.80,.775,.74)))+(1,)); co=g.mix(gr,tone,GRIME); co=g.mix(d,co,DUST)
    r=g.m('ADD',g.rng(s,.35,.65,rough-.05*streak*2,rough+.09*streak*2),g.rng(L,.35,.68,-.02,.05)); r=g.m('ADD',r,g.m('MULTIPLY',g.rng(F,.56,.70),.10)); r=g.m('ADD',r,g.m('MULTIPLY',g.m('ADD',d,gr),.45),clamp=True)
    g.o(Base_Color=co,Roughness=r,Metallic=g.m('MULTIPLY',g.m('SUBTRACT',1,g.m('MULTIPLY',g.m('ADD',d,gr,clamp=True),.8)),metallic),Normal=g.bump(s,.10*streak,.0004,bv),Coat_Weight=0.,Anisotropic=aniso)
def rubber(name,rough,dust=.5):
    m=bpy.data.materials[name]; g=G(m); c=tuple(g.b.inputs['Base Color'].default_value); L=g.noise(7,6,.65); _,uz=g.up()
    d=g.m('MULTIPLY',g.m('MULTIPLY',g.rng(uz,-.2,1),g.rng(L,.35,.7)),dust*.4); g.o(Base_Color=g.mix(d,c,DUST),Roughness=g.rng(L,.3,.7,rough-.06,rough+.14),Normal=g.bump(g.noise(300,3),.08,.0004))
def tint(name,col):
    old=bpy.data.materials[name].node_tree; c=srgb(col)
    base=tuple(next(n for n in old.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value)
    for n in old.nodes:
        if n.type!='MIX': continue
        for i in n.inputs:
            if i.type=='RGBA' and not i.is_linked:
                v=tuple(i.default_value)
                for k in (1,.72,.6):
                    if all(abs(a-b*k)<1e-3 for a,b in zip(v[:3],base[:3])): i.default_value=tuple(x*k for x in c[:3])+(1,); break
def lamp(name,col,e):
    b=G(bpy.data.materials[name]).b.inputs; b['Base Color'].default_value=srgb(col); b['Emission Color'].default_value=srgb(col); b['Emission Strength'].default_value=e; b['Roughness'].default_value=.45
def machine():
    paint('white',.36,.45,.05,.30,.12); paint('purple',.42,.6,.06,.40,.05); paint('frame',.46,.7,.08,.45,0); bpy.data.materials['frame'].node_tree.nodes  # 粉体塗装
    paint('red',.42,.6,.06,.4,.05); paint('accent',.38,.35,.05,.25,.10); paint('black',.45,.3,.04,.4,0); paint('estop',.35,.1,.02,.2,.2)
    metal('sus','#b4b3b0',.27,.55); metal('steel_b','#96969a',.30,.5); metal('gun','#565a61',.40,.35,.25); metal('dark','#303236',.46,.25,.3); metal('jacket','#24262a',.5,.2,.3)
    metal('bolt','#a3a3a4',.33,.2,.2,.8); metal('gold','#a6a6a7',.38,.7); metal('brass','#a2a1a0',.32,.3); metal('copper','#94796a',.34,.4,.1,.7)
    if 'hy_blk' in bpy.data.materials: paint('hy_blk',.42,.16,.04,.13,.05); paint('hy_blk2',.44,.2,.05,.13,.05); metal('hy_rod','#cfcfce',.10,.12,.05,.25); rubber('hy_hose',.42,.25)
    for n,r in (('hose',.5),('cable',.55),('cable_v',.52)): rubber(n,r)
    bpy.data.materials['hose'].node_tree.nodes['Principled BSDF' if 'Principled BSDF' in bpy.data.materials['hose'].node_tree.nodes else 0].inputs['Metallic'].default_value=.6
    if 'cf' in bpy.data.materials: rubber('cf',.42,.12)
    lamp('cyan','#77757f',0); lamp('redglow','#cfc4f5',.35); lamp('screen','#8d86a6',.35)
    for n in('logo_w','logo_p'):
        g=G(bpy.data.materials[n]); c=tuple(g.b.inputs['Base Color'].default_value); c=tuple(x*.86 for x in c[:3])+(1,) if n=='logo_w' else c; F=g.noise(30,7,.75); g.o(Base_Color=g.mix(g.rng(F,.35,.75,0,.18),c,tuple(x*.6 for x in c[:3])+(1,)),Roughness=g.rng(F,.3,.7,.38,.58))
    g=G(bpy.data.materials['quartz']); L=g.noise(9,5,.6); g.o(Roughness=g.rng(L,.45,.75,.015,.09),Base_Color=(.97,.98,.985,1))

# ================= 実験棟 =================
X0,X1,Y0,Y1,H0=-4200,8200,-9000,5000,4700
def surf(name,c1,c2,r0,r1,scale=1.2,bump=.15,bscale=60,dirt=0,cracks=False):
    mat(name,c1,0,r0,'none'); g=G(bpy.data.materials[name]); L=g.noise(scale,9,.62,dist=.4); M=g.noise(scale*7,8,.7); F=g.noise(bscale,6,.7)
    col=g.mix(g.rng(g.m('ADD',g.m('MULTIPLY',L,.65),g.m('MULTIPLY',M,.35)),.36,.64),srgb(c1),srgb(c2)); col=g.mix(g.rng(F,.60,.74,0,.35),col,tuple(x*.55 for x in srgb(c2)[:3])+(1,)); hgt=F
    if cracks:
        v=g.n('TexVoronoi',feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value=.42; vm=g.n('VectorMath',operation='ADD'); g.put(g.tc,vm.inputs[0]); nz=g.n('TexNoise'); nz.inputs['Scale'].default_value=2.2; nz.inputs['Detail'].default_value=8; g.put(g.tc,nz.inputs['Vector']); g.put(nz.outputs[1],vm.inputs[1]); g.put(vm.outputs[0],v.inputs['Vector'])
        k=g.m('MULTIPLY',g.rng(v.outputs[0],.0035,.0008),g.rng(L,.48,.60)); col=g.mix(g.m('MULTIPLY',k,.7),col,(.03,.03,.03,1))
        sc_=g.m('MULTIPLY',g.rng(g.noise(3,3,.5,(1,26,1)),.66,.72),g.rng(M,.45,.6)); col=g.mix(g.m('MULTIPLY',sc_,.35),col,(.05,.05,.05,1))   # タイヤ痕
    if dirt:
        x=g.n('SeparateXYZ'); g.put(g.tc,x.inputs[0]); z=g.m('ADD',x.outputs[2],g.m('MULTIPLY',M,.5)); col=g.mix(g.rng(z,.75,.15,0,dirt),col,(.09,.085,.08,1))
    g.o(Base_Color=col,Roughness=g.m('ADD',g.rng(L,.35,.65,r0,r1),g.m('MULTIPLY',g.rng(M,.5,.7),.08)),Normal=g.bump(hgt,bump,.002))
def pipe(p,P,r,m,step=60): p.add(sweep(resample(smooth(P,10),step),r,16),m)
def hall(cP):
    for q in bpy.data.materials: MATS.setdefault(q.name,(q,0))
    random.seed(7)
    surf('h_floor','#7f7e7b','#5f5e5c',.20,.46,.55,.05,45,cracks=True); surf('h_wall','#b9b8b4','#a8a7a3',.62,.78,.8,.10,120,.45); surf('h_conc','#8d8b87','#75736f',.75,.9,.9,.35,28,.5); surf('h_ceil','#6f7073','#5f6063',.7,.85,.6,.1)
    mat('h_steel','#8b8e92',0,.5); mat('h_dark','#2b2d30',0,.45); mat('h_mid','#5b5e62',0,.45); mat('h_galv','#a9adb0',1,.42); mat('h_cyl','#74777a',0,.4); mat('h_joint','#2c2b2a',0,.9); mat('h_wood','#8f8a82',0,.6)
    paint('h_steel',.5,.6,.08,.5,0); paint('h_dark',.45,.6,.06,.4,0); paint('h_mid',.46,.6,.06,.4,0); paint('h_cyl',.4,.9,.05,.4,.1); metal('h_galv','#a4a7aa',.42,.3,.3); paint('h_wood',.55,.3,.05,.2,0)
    mat('h_tape','#c9c8c4',0,.6); g=G(MATS['h_tape'][0]); F=g.noise(9,9,.8); g.b.inputs['Alpha'].default_value=1; g.o(Alpha=g.rng(F,.36,.44,.0,.92),Base_Color=g.mix(g.rng(F,.4,.7),srgb('#bdbcb8'),srgb('#8f8e8a')))
    mat('h_led','#ffffff',0,.5,emit=6.5); MATS['h_led'][0].node_tree.nodes; mat('h_win','#dfe8f2',0,.5,emit=3.2); mat('h_ind','#efeaff',0,.4,emit=3)
    W,D=X1-X0,Y1-Y0; cx,cy=(X0+X1)/2,(Y0+Y1)/2
    p=Part('Hall_shell',cP); p.add(box(W+400,D+400,200,0),'h_floor',T(cx,cy,-100)); p.add(box(W+400,D+400,100,0),'h_ceil',T(cx,cy,H0+50))
    p.add(box(150,D,H0,0),'h_wall',T(X0-75,cy,H0/2)); p.add(box(150,D,H0,0),'h_conc',T(X1+75,cy,H0/2)); p.add(box(W,150,H0,0),'h_wall',T(cx,Y1+75,H0/2)); p.add(box(W,150,H0,0),'h_conc',T(cx,Y0-75,H0/2))
    for y in range(-7600,Y1,1200): p.add(box(4,8,H0,0),'h_joint',T(X0+1,y,H0/2))
    for x in range(-3000,X1,1200): p.add(box(8,4,H0,0),'h_joint',T(x,Y1-1,H0/2))
    p.add(box(14,D,110,2),'h_mid',T(X0+7,cy,55)); p.add(box(W,14,110,2),'h_mid',T(cx,Y1-7,55))
    for x in range(-2300,X1,3400): p.add(box(5,D,1.0,0),'h_joint',T(x,cy,0))
    for y in range(-7400,Y1,3400): p.add(box(W,5,1.0,0),'h_joint',T(cx,y,0))
    p.done()
    p=Part('Hall_steelwork',cP)
    def Hb(a,b,up=Vector((0,0,1)),h=200,w=200):
        a,b=Vector(a),Vector(b); z=(b-a).normalized(); x=up.cross(z).normalized(); y=z.cross(x)
        for s in(-1,1): p.add(beam(a+y*s*(h/2-6),b+y*s*(h/2-6),w,12,1,up),'h_steel')
        p.add(beam(a,b,8,h-24,0,up),'h_steel')
    for y in (-6200,-2100,2000): Hb((X0+112,y,20),(X0+112,y,H0-260),Vector((1,0,0))); p.add(box(320,320,20,2),'h_steel',T(X0+162,y,10)); Hb((X0,y,H0-160),(X1,y,H0-160),h=300)
    for x in (-600,3400,7200): Hb((x,Y1-112,20),(x,Y1-112,H0-20),Vector((0,1,0))); p.add(box(320,320,20,2),'h_steel',T(x,Y1-162,10))
    p.done()
    # 天井灯
    p=Part('Hall_lights',cP)
    for x in (-2300,600,3500,6200):
        for y in (-7000,-4300,-1300,1200,3700):
            p.add(box(150,1500,60,6),'h_steel',T(x,y,H0-480)); p.add(box(110,1440,6,0),'h_led',T(x,y,H0-512)); [p.add(cyl(4,H0-450,H0,8,0),'h_galv',T(x,y+q,0)) for q in(-600,600)]
    # 高窓 (すりガラス)
    for y in (-7000,-4400,-1800,800,3400):
        p.add(box(8,2100,1100,0),'h_win',T(X1-6,y,3350)); [p.add(box(50,40,1140,3),'h_mid',T(X1-20,y+q,3350)) for q in(-1050,-350,350,1050)]; [p.add(box(50,2140,40,3),'h_mid',T(X1-20,y,3350+q)) for q in(-560,0,560)]
    p.done()
    # 配管・ダクト・ケーブルラック
    p=Part('Hall_services',cP); r=170; P=[]
    for i in range(int((Y1-Y0-400)/70)): P+=[(r,i*70),(r,i*70+58),(r+7,i*70+62),(r,i*70+66)]
    p.add(rev([(0,0)]+P+[(0,P[-1][1])],40,0),'h_galv',T(X0+520,Y0+200,4020)@R(-90,'X'))
    zt=3150
    for a,b,ax in ((T(X0+330,0,zt),(Y0+300,Y1-300),'y'),(T(0,Y1-330,zt+10),(X0+300,X1-300),'x')):
        Mx=a if ax=='y' else a@R(-90)
        for s in(-150,150): p.add(box(4,b[1]-b[0],70,0),'h_galv',Mx@T(s,(b[0]+b[1])/2 if ax=='y' else (b[0]+b[1])/2,0))
        for t in range(b[0],b[1],280): p.add(box(300,28,12,1),'h_galv',Mx@T(0,t,-26))
        for t in range(b[0]+400,b[1],1400): p.add(box(420,40,40,1),'h_galv',Mx@T(-20,t,-58)); [p.add(cyl(5,0,H0-zt,8,0),'h_galv',Mx@T(q,t,-50)) for q in(-185,185)]
        for k in range(9):
            u=-120+k*30; q=[Vector((u+random.uniform(-14,14),t,-8+random.uniform(0,14))) for t in range(b[0]+30,b[1],650)]; q=[Mx@v for v in q]; pipe(p,q,random.choice((8,10,13)),random.choice(('cable','cable','cable_v')),160)
    for i,(rr,z) in enumerate(((27,2830),(17,2740),(17,2670))):
        pipe(p,[(X0+300,Y1-90,z),(X1-200,Y1-90,z)],rr,'h_galv' if i else 'h_steel',400); [p.add(box(26,90,rr*2+16,1),'h_mid',T(x,Y1-48,z)) for x in range(X0+700,X1,1500)]
    for y in(-2600,1300): p.add(cyl(13,300,3060,14,0),'h_galv',T(X0+18,y,0)); p.add(box(70,150,220,6),'h_mid',T(X0+36,y,1150)); p.add(box(6,40,60,1),'h_wall',T(X0+73,y,1170))
    p.done()
    # 計器ラック
    p=Part('Hall_racks',cP); led=[]
    def rack(M,seed):
        random.seed(seed); p.add(box(600,760,60,2),'h_dark',M@T(0,0,30)); 
        for x in(-292,292): p.add(box(16,760,1940,2),'h_dark',M@T(x,0,1030))
        p.add(box(600,760,24,2),'h_dark',M@T(0,0,2010)); p.add(box(584,8,1940,0),'h_dark',M@T(0,372,1030)); z=80
        for x in(-262,262): p.add(box(30,6,1920,0),'h_mid',M@T(x,-352,1030))
        while z<1950:
            u=random.choice((1,2,2,3,4)); h=44.45*u; h=min(h,1985-z)
            if h<40: break
            k=random.choice(('h_mid','h_steel','h_dark','h_dark')); p.add(box(482,520,h-3,2),k,M@T(0,-106,z+h/2)); f=-367
            for x in(-232,232): [p.add(cyl(4,0,3,8,0),'bolt',M@T(x,f,z+q)@R(90,'X')) for q in(h*.25,h*.75)]
            t=random.random()
            if u>=2 and t<.45:
                for j in range(int((h-26)/12)): p.add(box(260,3,5,0),'h_joint',M@T(-60,f,z+18+12*j))
            elif u>=2 and t<.8:
                p.add(box(130,4,h*.55,1),'black',M@T(-120,f,z+h/2)); [p.add(cyl(11 if q%2 else 15,0,16,20),'gun',M@T(10+q*44,f,z+h/2)@R(90,'X')) for q in range(4)]
            else: [p.add(box(17,4,14,0),'black',M@T(-190+q*24,f,z+h/2)) for q in range(12)]
            for q in range(random.randint(1,3)): p.add(cyl(2.4,0,3,8,0),'h_ind',M@T(196+q*9,f,z+h*.7)@R(90,'X'))
            if u>1:
                for x in(-215,215): p.add(sweep(smooth([(x,f,z+h*.2),(x,f-26,z+h*.24),(x,f-26,z+h*.76),(x,f,z+h*.8)],4),4.5,8),'steel_b',M)
            if random.random()<.6:
                x=random.uniform(-180,100); q=[(x,f-4,z+h/2),(x+20,f-55,z+h/2-60),(x+random.uniform(90,170),f-45,max(90,z-random.uniform(80,260))),(x+130,f-3,max(90,z-random.uniform(60,250)))]; p.add(sweep(smooth(q,8),3.4,8),random.choice(('cable','cable_v')),M)
            z+=h+1
        for q in range(4): pts=[M@Vector((-150+90*q,250,2020)),M@Vector((-150+90*q,270,2500)),M@Vector((-130+70*q,330,3000)),M@Vector((-130+70*q,300,3150))]; pipe(p,pts,11,'cable',60)
    for i,y in enumerate((2560,3190,3820)): rack(T(X0+560,y,0)@R(90),i+3)
    for i,x in enumerate((4500,5130)): rack(T(x,Y1-560,0),i+11)
    p.done()
    # ガスボンベ
    p=Part('Hall_gas_cylinders',cP)
    for i,x in enumerate((900,1190,1480,1770)):
        M=T(x,Y1-300,0)@R(17*i); p.add(rev([(0,12),(100,0),(116,14),(116,1290),(108,1350),(76,1410),(42,1440),(38,1475),(0,1475)],48,0),'h_cyl',M); p.add(rev([(0,1440),(41,1440),(41,1500),(37,1560),(20,1590),(0,1592)],32,0),'h_mid',M) if i>1 else None
        if i<2:
            p.add(cyl(14,1475,1530,16),'brass',M); p.add(cyl(30,1535,1552,24),'gun',M); N=M@T(0,-20,1505)@R(90,'X'); p.add(cyl(20,0,70,20),'brass',N)
            for s in(-1,1): Q=M@T(46*s,-70,1560)@R(90,'X'); p.add(cyl(30,-14,12,32),'steel_b',Q); p.add(cyl(26,12,13.5,32,0),'logo_w',Q); p.add(box(2,18,1,0),'black',Q@T(0,5,14.2)@R(40*s))
            pipe(p,[M@Vector((0,-90,1505)),M@Vector((10,-120,1700)),Vector((x,Y1-60,2100)),Vector((x,Y1-60,2670))],5,'steel_b',30)
        p.add(sweep([Vector((x+118*math.cos(a/12*math.pi),Y1-300-118*math.sin(a/12*math.pi),950)) for a in range(13)],6,8),'steel_b')
    p.add(box(1250,40,60,3),'h_mid',T(1335,Y1-170,950)); p.done()
    # 工具キャビネット、作業台、踏み台、ドア
    p=Part('Hall_furniture',cP); M=T(X0+420,-300,0)@R(90)
    p.add(box(760,480,800,6),'h_mid',M@T(0,0,560)); p.add(box(790,500,34,6),'h_dark',M@T(0,0,978))
    for i,(z,h) in enumerate(((220,180),(400,150),(545,115),(660,115),(775,90),(870,80))): p.add(box(720,10,h-10,3),'h_mid',M@T(0,-244,z+h/2-20)); p.add(box(620,18,12,3),'steel_b',M@T(0,-255,z+h-38))
    for x in(-310,310):
        for y in(-180,180): p.add(cyl(55,-16,16,28,3),'cable',M@T(x,y,56)@R(90,'Y')); p.add(box(60,80,50,3),'steel_b',M@T(x,y,130))
    for i in range(5): p.add(cyl(7+i,0,150+18*i,12),'steel_b',M@T(-260+46*i,-60,1004)@R(88,'X')@R(6*i-12,'Y'))
    p.add(box(230,170,70,8),'h_dark',M@T(210,60,1030))
    M=T(2850,Y1-520,0)                                    # 作業台
    p.add(box(1800,750,36,3),'h_wood',M@T(0,0,882)); [p.add(box(50,50,862,2),'h_steel',M@T(x,y,431)) for x in(-850,850) for y in(-330,330)]; p.add(box(1650,650,18,2),'h_steel',M@T(0,0,240)); p.add(box(1700,40,60,2),'h_steel',M@T(0,-330,830))
    p.add(box(420,300,170,8),'h_mid',M@T(-560,120,985)); p.add(box(200,4,110,1),'black',M@T(-640,-31,990)); [p.add(cyl(13,0,16,16),'gun',M@T(-490+q*42,-30,1010-(q%2)*50)@R(90,'X')) for q in range(4)]
    p.add(cyl(76,0,70,48),'sus',M@T(60,40,900)); p.add(cyl(101,70,87,48),'sus',M@T(60,40,900)); p.add(ring(60,101,0,17,48),'sus',M@T(330,-90,900)); p.add(ring(35,57,0,13,48),'sus',M@T(520,90,900)); p.add(box(320,240,260,6),'h_wood',M@T(-300,0,380)); p.add(box(420,300,220,6),'h_mid',M@T(350,0,360))
    M=T(-2350,1950,0)@R(-25)                               # 2段踏み台
    for s in(-1,1):
        for a,b in (((s*250,-330,0),(s*230,60,500)),((s*250,330,0),(s*230,60,500)),((s*245,-240,0),(s*245,-240,250))): p.add(beam(a,b,44,22,2),'h_galv',M)
        p.add(beam((s*245,-240,250),(s*240,-140,250),40,20,2),'h_galv',M)
    p.add(box(520,220,28,3),'h_galv',M@T(0,-210,262)); p.add(box(520,260,28,3),'h_galv',M@T(0,60,512)); [p.add(box(500,8,4,0),'cable',M@T(0,y,z)) for y,z in [(-290+q*40,278) for q in range(5)]+[(-40+q*40,528) for q in range(6)]]
    M=T(X0,-8450,0)@R(90); p.add(box(1000,60,2150,3),'h_mid',M@T(0,-30,1075)); p.add(box(900,20,2050,3),'h_steel',M@T(0,-64,1040)); p.add(box(240,6,700,2),'black',M@T(190,-76,1500)); p.add(cyl(11,0,130,14),'steel_b',M@T(-400,-120,1020)@R(90,'Y')); p.add(cyl(26,0,50,20),'steel_b',M@T(-390,-74,1020)@R(90,'X'))
    p.done()
    # 粗引きポンプ + フォアライン
    p=Part('Roughing_pump',cP); M=T(-1560,1000,0)@R(24)
    p.add(box(420,820,400,14),'h_mid',M@T(0,0,270)); p.add(box(380,780,60,2),'h_dark',M@T(0,0,60)); [p.add(cyl(34,-14,14,24,2),'cable',M@T(x,y,34)@R(90,'Y')) for x in(-160,160) for y in(-320,320)]
    [p.add(box(4,30,230,0),'h_joint',M@T(211,-330+q*50,270)) for q in range(9)]; [p.add(box(230,4,10,0),'h_joint',M@T(0,-411,150+q*22)) for q in range(11)]
    # メカニカルブースタ (ルーツ): 1.5 mbar で 270 m3/h 要るので乾式ポンプの上に重ねる
    B_=M@T(0,-180,470); p.add(box(360,560,300,12),'h_mid',B_@T(0,0,150)); p.add(box(300,500,40,4),'h_dark',B_@T(0,0,-14))
    for y in(-200,200): p.add(cyl(78,-120,120,32,4),'h_mid',B_@T(0,y,150)@R(90,'X'))
    [p.add(bolt(7),'bolt',B_@T(x,y,300)) for x in(-150,150) for y in(-240,240)]
    p.add(box(300,16,96,3),'h_dark',B_@T(0,-282,230)); kit.text(p,'270 m3/h',11,'h_joint',B_@T(0,-291,230)@kit.R(90,'X'))
    p.add(cyl(34,770,840,32),'sus',M@T(0,-180,0)); p.add(cyl(46,840,856,32),'sus',M@T(0,-180,0)); a=M@Vector((0,-180,856))
    P=[Vector((0,275,340)),Vector((-60,380,300)),Vector((-330,455,205)),Vector((-640,600,130)),Vector((-1000,680,240)),a+Vector((190,-90,150)),a+Vector((40,-20,190)),a]
    P=smooth(P,16); p.add(sweep(resample(P,5),27,18,3.5),'sus'); p.add(cyl(38,-10,14,28),'steel_b',frame(P[1]-P[0],0,P[0])); pipe(p,[M@Vector((90,400,300)),M@Vector((110,560,40)),Vector((-1900,2300,14)),Vector((X0+760,2900,14)),Vector((X0+600,3100,60))],9,'cable',30); p.done()
    # 床の区画線と壁ロゴ
    p=Part('Hall_floor_marking',cP); p.add(ring(1880,1940,0,1.2,160,0),'h_tape',T(0,300,0)); p.done()
    mat('h_logo','#4b4c50',0,.7); g=G(MATS['h_logo'][0]); F=g.noise(14,9,.75); g.o(Alpha=g.rng(F,.30,.36,.35,.97)); kit.FONT=kit.FONT_LOGO=kit.font()
    p=Part('Hall_wall_logo',cP); logo(p,1050,'h_logo',lambda u,v,h:Vector((X0+1+h,u-1050,2180+v)),-.3,.6); p.done()
    from process import WEST as _W                                   # 施設名。ロゴの下、西壁に
    p=Part('Hall_wall_name',cP)
    kit.text(p,'PERPETUUS',150,'h_logo',T(X0+2,-1050,1560)@_W)
    kit.text(p,'FACILITY 07   CONTINUOUS OPERATION',46,'h_logo',T(X0+2,-1050,1430)@_W)
    kit.text(p,'KEEPER   MELLOW',46,'h_logo',T(X0+2,-1050,1352)@_W)
    p.add(box(1180,6,3,0),'h_logo',T(X0+3,-1050,1400))               # 二行を分ける細い罫
    p.done()
    import process; process.lab(cP,X0,X1,Y0,Y1,H0)

def post(path,seed=1,bloom=.10,grain=.0055):
    """写真らしさ: 弱いハレーション、周辺減光、粒状感"""
    import numpy as np
    from PIL import Image,ImageFilter
    im=Image.open(path).convert('RGB'); a=np.asarray(im,float)/255; w,h=im.size
    hi=Image.fromarray((np.clip((a-.80)/.20,0,1)*255).astype('uint8'))
    b=sum(np.asarray(hi.filter(ImageFilter.GaussianBlur(w*r)),float)/255*k for r,k in((.004,.5),(.014,.3),(.045,.2)))
    a=1-(1-a)*(1-b*bloom*2.2); y,x=np.mgrid[0:h,0:w]; r2=((x-w/2)**2+(y-h/2)**2)/((w/2)**2+(h/2)**2); a*=(1-0.13*r2**1.3)[...,None]
    g=np.random.default_rng(seed).normal(0,1,(h+1,w+1)); g=(g[:-1,:-1]+g[1:,:-1]+g[:-1,1:]+g[1:,1:])/2     # 2x2平均で少し柔らかい粒子
    lum=a.mean(2); a+=(g*grain*(1.1-.7*lum))[...,None]; Image.fromarray((np.clip(a,0,1)*255+.5).astype('uint8')).save(path)
