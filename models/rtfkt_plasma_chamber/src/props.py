"""机の上の小物 (独自設計)。寸法 mm、机の天板 = z 0
放射温度計: のぞき窓越しに成長中の靴の温度を測る。光学ノード: 炉の観測窓に差し込む交換用の撮像球。真空パックのフィルムは膜の釣り合いを解いて物に張り付かせる"""
import math,numpy as np,bpy
from hydra import *
from mathutils.bvhtree import BVHTree
def pmats():
    if 'pr_al' in MATS: return
    mats(); mat('pr_al','#a9a9a6',1,.34,'alu',wear=.08); mat('pr_al2','#77787a',1,.38,'alu',wear=.08); mat('pr_dk','#17181a',.3,.45,'plastic'); mat('pr_shell','#d6d5d1',0,.30,'plastic',coat=.4); mat('pr_ink','#141416',0,.5,'none'); mat('pr_lab','#0d0d0f',0,.45,'none'); mat('pr_glow','#b7a4ff',0,.4,'none',emit=1.4); mat('pr_lens','#05050a',0,.03,'quartz',coat=1); mat('pr_foam','#3a3a3e',0,.95,'none'); mat('pr_coat','#7b5cff',0,.02,'quartz'); mat('pr_film','#ffffff',0,.05,'plastic')
    for n in('pr_coat','pr_film'):       # 蒸着ガラス / 透明フィルム
        nt=MATS[n][0].node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new; o=N('ShaderNodeOutputMaterial'); m=N('ShaderNodeMixShader'); t=N('ShaderNodeBsdfTransparent'); g=N('ShaderNodeBsdfGlossy'); f=N('ShaderNodeLayerWeight'); r=N('ShaderNodeMapRange'); L(f.outputs['Facing'],r.inputs[0]); L(r.outputs[0],m.inputs[0]); L(t.outputs[0],m.inputs[1]); L(g.outputs[0],m.inputs[2]); L(m.outputs[0],o.inputs[0]); f.inputs[0].default_value=.4
        if n=='pr_coat': t.inputs[0].default_value=(.62,.55,.86,1); g.inputs[0].default_value=(.50,.36,1,1); g.inputs['Roughness'].default_value=.02; r.inputs[3].default_value=.30; r.inputs[4].default_value=.85
        else:
            t.inputs[0].default_value=(.93,.93,.935,1); g.inputs['Roughness'].default_value=.15; r.inputs[3].default_value=.03; r.inputs[4].default_value=.26; b=N('ShaderNodeBump'); q=N('ShaderNodeTexNoise'); c=N('ShaderNodeTexCoord'); q.inputs['Scale'].default_value=95; q.inputs['Detail'].default_value=3; b.inputs['Strength'].default_value=.28; b.inputs['Distance'].default_value=.0012; L(c.outputs['Object'],q.inputs['Vector']); L(q.outputs[0],b.inputs['Height']); L(b.outputs[0],g.inputs['Normal'])
def side(M,x,y,z,s=1): return M@T(s*x,y,z)@Matrix(((0,0,s,0),(0,-s,0,0),(1,0,0,0),(0,0,0,1)))      # 側面に縦書き(下から上へ)
def ltext(p,s,h,m,M):
    """左揃え"""
    v,f=textpoly(s,h); x=[q.x for q in v]; k=min(1,.80*h*len(s)/(max(x)-min(x)+1e-6)); p.add(([Vector(((q.x-min(x))*k,q.y*k,.12)) for q in v],f),m,M); return (max(x)-min(x))*k
def pyrometer(p,M):
    W=30; sec=[]      # 握り: 前(-Y)は一直線、後ろ(+Y)に指掛けの切り欠き
    for z,d in((9,63),(9.6,65),(104,65),(110,64),(118,58),(125,50),(131,46.5),(138,45.5),(158,45.5),(163,46.5),(167,50),(170,56),(171.5,60)): sec.append((z,rr(W if z<170 else W+3,d,11 if d>50 else 10),0,-32.5+d/2))
    p.add(loft(sec),'pr_al',M); p.add(loft([(0,rr(29,64,10.5),0,0),(1,rr(30.6,65.6,11.3)),(7.6,rr(30.6,65.6,11.3)),(8.2,rr(29,64,10.5))]),'pr_al2',M); p.add(loft([(8,rr(28.6,63.4,10.4)),(9.2,rr(28.6,63.4,10.4))]),'pr_dk',M)
    p.add(plate(rnd(sbox(-.25,12,.25,168),.1),lambda u,v,h:M@Vector((u,-32.5-h,v)),.15,-.5,0,0),'pr_dk')      # 合わせ目
    D=M@T(0,7,0); p.add(loft([(171,rr(34,84,7)),(172,rr(36,86,8)),(178,rr(36,86,8)),(180,rr(33.5,83.5,6.5))]),'pr_al',D)
    p.add(loft([(180,rr(33,42,4),0,-12),(205,rr(33,42,4),0,-12),(209,rr(30.5,39,3.5),0,-12),(209.6,rr(29.5,38,3),0,-12)]),'pr_al2',M)       # 測定部
    p.add(body(182,206,24,3.4,3,.8),'pr_al',M@T(0,-34,0)); [p.add(body(-8.6,8.6,1.9,1.2,.8,.2),'pr_dk',M@T(0,-35.7,185.4+i*2.6)@X) for i in range(8)]
    p.add(cyl(8,209,211,32,.5),'pr_al',M@T(0,-16,0)); p.add(cyl(5.4,210.6,211.4,28,.2),'pr_dk',M@T(0,-16,0)); p.add(body(-5,5,3,2,1,.4),'pr_al2',M@T(0,-16,211.8)@X)
    # 照準フード: 前へ倒れた台形の筒と蒸着ガラス
    o=rnd(Polygon([(-18,180),(18,180),(18,212),(12.5,262),(-12.5,262),(-18,212)]),3.2); i_=rnd(Polygon([(-14.6,190),(14.6,190),(14.6,213),(10,258),(-10,258),(-14.6,213)]),2.6); mp=lambda u,v,h:M@Vector((u,8+(v-180)*.17 if h>.5 else 48-(v-180)*.05,v)); p.add(plate(o.difference(i_),mp,1,0,0,0),'pr_al2')
    for y0,s in((13,.17),(40,-.05)): p.add(plate(i_.buffer(.4),lambda u,v,h:M@Vector((u,y0+(v-180)*s+h,v)),1.2,0,0,0),'pr_coat')
    p.add(body(181,197,38.5,30,3,1),'pr_dk',M@T(0,31,0)) if 0 else [p.add(body(-13,13,14,2.6,2,.6),'pr_al',M@T(s*18.6,31,189)@R(90,'X')@R(90,'Z')@R(0)) if 0 else p.add(slab_(sbox(17,183,45,196),18,20.4,s,M),'pr_al') for s in(-1,1)]
    for s in(-1,1):
        for y,z in((22,189.5),(40,189.5)): p.add(bolt(3.6),'pr_dk',M@T(s*20.2,y,z)@R(90*s,'Y'))
        for y,z in((-17,193),(23,99)): p.add(cyl(2.6,0,.5,20,.1),'pr_dk',M@T(s*(16.3 if z>150 else 14.9),y,z)@R(90*s,'Y'))
    p.add(box(17,1,9,.4),'pr_dk',M@T(0,46.6,190)); text(p,'712 C',5.2,'pr_glow',M@T(0,47.1,190)@R(180)@R(90,'X'))
    p.add(cyl(3.2,12,27,20,.4),'pr_al2',M@T(0,0,150)@R(-90,'X')); p.add(cyl(5,13,14.6,24,.3),'pr_al',M@T(0,0,150)@R(-90,'X')); p.add(slab_(rnd(sbox(26,134,31,166),1.6),-7,7,1,M),'pr_al2')      # 丁字の引き金
    for s in(-1,1):
        q=lambda y,z:side(M,15,y,z,s); a=-s; b0=-15 if s>0 else 9
        ltext(p,'SPC-1000 NARROW FIELD PYROMETER',4.6,'pr_ink',q(b0,14)); ltext(p,'600 - 1400 C  /  THROUGH VIEWPORT ONLY',2.9,'pr_ink',q(b0+a*-6,14)); ltext(p,'UNIT PY-03   RTFKT INDUSTRY',2.9,'pr_ink',q(b0+a*-10.5,14))
        g=q(b0+a*-19,14); [p.add(box(.9,.9,.2,0),'pr_ink',g@T(2+i*1.35,-2.7+j*1.35,.1)) for i in range(5) for j in range(5)]; [p.add(ring(2.6,3.0,0,.2,28,0),'pr_ink',g@T(15+k*3,0,0)) for k in(0,1)]; p.add(plate(Polygon([(25,-3),(32,-3),(28.5,3)]).difference(Polygon([(26,-2.4),(31,-2.4),(28.5,1.9)])),lambda u,v,h:g@Vector((u,v,h)),.2,0),'pr_ink')
    logo(p,20,'logo_p',lambda u,v,h:M@Vector((15+h*.2,8+u,64+v)),0,1); logo(p,20,'logo_p',lambda u,v,h:M@Vector((-15-h*.2,8-u,64+v)),0,1)
def slab_(poly,x0,x1,s,M): v,f=plate(poly,lambda u,v,h:M@Vector((s*h,u,v)),x1,x0,.6,0); return v,f
def dock(p,M):
    """温度計の置き台 (機構部品の角ブロックと同じ形)"""
    q=[rr(52,88,9),rr(33,68,12)]; p.add(loft([(0,rr(54,90,10)),(1,rr(56,92,11)),(9,rr(56,92,11)),(14,rr(50,86,9)),(14,rr(33.4,68.4,12)),(4,rr(33.4,68.4,12))]),K,M); [p.add(bolt(3.4),'bolt',M@T(x,y,12.5)) for x in(-22,22) for y in(-38,38)]; p.add(box(10,1,2,.3),'pr_glow',M@T(0,-46,5)); p.add(sweep(resample(smooth([M@Vector(q) for q in((0,46,5),(0,74,4),(2,94,0),(5,105,-18),(8,108,-120),(-20,112,-400),(20,108,-640),(60,150,-716),(160,260,-720))],10),4),2.4,10),'cable')
def strip(p,M,P,w,t,m):
    """曲がる帯: P=[(r,z)]、w(u)=幅。球を抱く保持爪"""
    P=[Vector((r,0,z)) for r,z in P]; P=smooth(P,8); n=len(P); v=[];f=[]
    for i,q in enumerate(P):
        d=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized(); o=Vector((d.z,0,-d.x)); ww=w(i/(n-1)); v+=[q+o*a+Vector((0,b*ww/2,0)) for a,b in((-t/2,-1),(t/2,-.8),(t/2,.8),(-t/2,1))]
    for i in range(n-1): f+=[(4*i+k,4*i+(k+1)%4,4*i+4+(k+1)%4,4*i+4+k) for k in range(4)]
    p.add((v,f+[(3,2,1,0),tuple(4*(n-1)+k for k in range(4))]),m,M)
def node(p,M,seed=0,cable=True):
    """光学ノード。+Z=光軸、球の中心が原点"""
    r=13.; arc=lambda a0,a1,rr_=r,n=14:[(rr_*math.sin(math.radians(a)),rr_*math.cos(math.radians(a))) for a in np.linspace(a0,a1,n)]
    p.add(rev([(0,11)]+arc(33,88)+[(r-.35,.3),(r-.35,-.3)]+arc(92,140)+[(0,-9.5)],64,0),'pr_shell',M); [p.add(box(.25,.5,11,0),'pr_dk',M@R(90*i+45)@T(0,r-.12,3)@R(-14,'X')) if 0 else None for i in range(4)]
    p.add(rev([(0,10.6),(7.0,10.6),(7.0,11.5),(6.2,11.9),(5.6,11.5),(0,11.5)],56,0),'pr_dk',M); p.add(ring(4.6,5.1,11.4,11.75,56,0),'pr_glow' if seed==9 else 'accent',M); [p.add(box(1.5,.8,.5,.1),'pr_al2',M@R(60*i)@T(5.9,0,11.75)) for i in range(6)]; p.add(rev([(0,11.2),(4.2,11.2),(4.2,11.5),(3.0,11.5),(2.7,11.3),(0,11.3)],40,0),'pr_al2',M); p.add(rev([(0,11.3)]+[(2.7*math.sin(a),11.3+1.1*math.cos(a)) for a in np.linspace(math.pi/2,0,8)],32,0),'pr_lens',M)
    for i in range(4):
        N=M@R(90*i); strip(p,N,[(r*math.sin(math.radians(58))+.9,r*math.cos(math.radians(58))),(r+.9,0),(12.2,-8),(9.4,-16),(9.8,-24),(13,-32)],lambda u:7.2-2.4*u,1.5,K); p.add(bolt(1.3),'bolt',N@T(r+1.5,0,.8)@R(90,'Y')); p.add(cyl(.9,0,.25,3,0),'pr_shell',N@T(r+1.7,0,4)@R(84,'Y'))
    p.add(rev([(0,-9),(7.4,-9),(8.0,-11),(8.0,-17),(6.2,-19),(0,-19)],40,.4),'pr_dk',M); p.add(rev([(0,-18.6),(5.0,-18.6),(5.0,-21.5),(3.9,-22),(3.9,-25),(2.2,-26.5),(0,-26.5)],32,.3),'pr_al',M); p.add(cyl(5.6,-21,-19.6,6,.2),'pr_al2',M)
    q=np.random.default_rng(seed); c=[(0,0,-26),(0,0,-32),(q.uniform(-4,4),0,-41),(q.uniform(-7,7),0,-51),(q.uniform(-5,5),0,-60),(q.uniform(-9,9),0,-68)]; P=resample(smooth([Vector(k) for k in c],8),1.2); p.add(sweep(P,1.25,10,.18),'cable',M); d=P[-1]-P[-2]; p.add(cyl(1.7,-1,5,16,.3),'pr_al',M@frame(d,0,P[-1])); return P
LIE=R(-90,'X')      # 光軸を +Y へ寝かせる
def pack(coll,M,SX=196,SY=146,name='Prop_pack'):
    """真空パック4個入り。フィルム=障害物つき膜の釣り合い(射影ヤコビ法)+余った長さが寄せるしわ"""
    p=Part(name+'_nodes',coll); a=T(0,33,15.4)@LIE@R(45); xs=(-66,-22,22,66)
    for i,x in enumerate(xs): node(p,T(x,(0,3,-2,1)[i],0)@a@R((0,20,-12,35)[i]),i)
    tr=BVHTree.FromPolygons(p.v,p.f); nx,ny=198,130; gx=np.linspace(-SX/2,SX/2,nx); gy=np.linspace(-SY/2,SY/2,ny); ob=np.zeros((ny,nx))
    for j,y in enumerate(gy):
        for i,x in enumerate(gx): h=tr.ray_cast(Vector((x,y,60)),Vector((0,0,-1)))[0]; ob[j,i]=max(0,h.z+.35) if h else 0
    XX,YY=np.meshgrid(gx,gy); e=np.minimum(SX/2-abs(XX),SY/2-abs(YY)); h=ob.copy(); seal=e<9; dx=gx[1]-gx[0]; press=.020*dx*dx
    for k in range(2600): n=np.zeros_like(h); n[1:-1,1:-1]=(h[:-2,1:-1]+h[2:,1:-1]+h[1:-1,:-2]+h[1:-1,2:])/4-press; h=np.maximum(np.where(seal,.35,n),ob+.35)
    from scipy.ndimage import gaussian_filter as gf; rg=np.random.default_rng(4); free=np.clip((h-ob-.8)/3,0,1); near=gf((ob>3).astype(float),5); n1=gf(rg.normal(0,1,h.shape),(1.2,5)); n2=gf(rg.normal(0,1,h.shape),(5,1.3)); n1/=n1.std(); n2/=n2.std(); wr=(abs(n1)*.32+abs(n2)*.32)*np.clip(near*3,0,1)*(.15+free)*(~seal); h=gf(h,.9); h=np.maximum(h,ob+.2)+gf(wr,1.0)+np.where(seal,.12*np.sin(e*4.2),0); print('film max',h.max().round(1),'contact',(free<.05)[ob>1].mean().round(2),'below obstacle',int((h<ob).sum()))
    wv=lambda x,y:.8*math.sin(x*.045+1)*math.sin(y*.05); cut=lambda x,y:abs(abs(x)-SX/2)+abs(abs(y)-SY/2)<9
    id_=-np.ones((ny,nx),int); v=[]
    for j in range(ny):
        for i in range(nx):
            if not cut(gx[i],gy[j]): id_[j,i]=len(v); v.append(M@Vector((gx[i],gy[j],h[j,i]+.8)))
    f=[(id_[j,i],id_[j,i+1],id_[j+1,i+1],id_[j+1,i]) for j in range(ny-1) for i in range(nx-1) if min(id_[j,i],id_[j,i+1],id_[j+1,i+1],id_[j+1,i])>=0]
    me=bpy.data.meshes.new('film'); me.from_pydata([q*S for q in v],[],f); me.shade_smooth(); me.materials.append(MATS['pr_film'][0]); o=bpy.data.objects.new(name+'_film',me); coll.objects.link(o)
    q=Part(name+'_card',coll); E_=[(-SX/2+9,-SY/2),(SX/2-9,-SY/2),(SX/2,-SY/2+9),(SX/2,SY/2-9),(SX/2-9,SY/2),(-SX/2+9,SY/2),(-SX/2,SY/2-9),(-SX/2,-SY/2+9)]; q.add(plate(Polygon(E_),lambda u,v,h:M@Vector((u,v,h)),.45,.1),'pr_foam')
    # 印刷: フィルムの上に載る帯・注意書き・バーコード
    hz=lambda x,y:h[min(ny-1,max(0,int(round((y+SY/2)/SY*(ny-1))))),min(nx-1,max(0,int(round((x+SX/2)/SX*(nx-1)))))]+1.05
    def pr(poly,m,dz=0,st=3): q.add(plate(poly,lambda u,v,k:M@Vector((u,v,hz(u,v)+dz+k)),.06,0,0,st),m)
    def tx(s,x,y,s_,m='logo_w'): v_,f_=textpoly(s,s_); xs_=[k.x for k in v_]; k_=min(1,.80*s_*len(s)/(max(xs_)-min(xs_))); q.add(([M@Vector(((c.x-min(xs_))*k_+x,c.y*k_+y,hz(x+20,y)+.35)) for c in v_],f_),m)
    pr(sbox(-SX/2+3,-SY/2+2,SX/2-60,-SY/2+17),'pr_lab',0,5); tx('OPTIC NODE x4',-SX/2+9,-SY/2+9.5,8.5); q.add(plate(sbox(-SX/2+3,-SY/2+17.4,SX/2-60,-SY/2+18.6),lambda u,v,k:M@Vector((u,v,hz(u,v)+k)),.1,0,0,5),'accent')
    pr(sbox(SX/2-56,-SY/2+2,SX/2-6,-SY/2+17),'pr_shell',0,5); x=SX/2-52; rb=np.random.default_rng(8)
    while x<SX/2-12: w=rb.choice((.5,.9,1.5)); q.add(box(w,8,.1,0),'pr_ink',M@T(x,-SY/2+11,hz(x,-SY/2+11)+.25)); x+=w+rb.choice((.6,1.0))
    tx('1000 0417 1998',SX/2-51,-SY/2+4.4,2.6,'pr_ink'); tx('STERILE / DO NOT BEND',-SX/2+10,SY/2-6,3.4); tx('FOR SPC-1000 VIEWPORT',SX/2-70,SY/2-6,3.4); q.done(); o=p.done(); W=M.copy(); W.translation*=S; o.matrix_world=W; return o
def levitator(coll):
    """スキンバイアルを斜めに浮かせて回す磁気浮上台"""
    import product; from story import VP
    mat('h_dark','#1b1d20',0,.5) if 'h_dark' not in MATS else 0; o=product.vial(coll,Matrix.Translation(VP)@Matrix.Rotation(math.radians(200.8),4,'Z')@Matrix.Rotation(math.radians(24),4,'Y')); Q=Part('Vial_levitator',coll); M=T(VP[0]*1000,VP[1]*1000,741)@R(14)
    Q.add(rev([(0,0),(104,0),(108,5),(108,20),(100,30),(74,33),(70,27),(0,27)],64),'h_dark',M); Q.add(cyl(66,27,31,48),'steel_b',M); Q.add(torus(88,2.2,0,64,8),'sus',M@T(0,0,32)); Q.add(sweep(smooth([M@Vector(q) for q in((40,-100,10),(60,-170,4),(150,-230,4),(210,-330,-20),(215,-350,-400))],8),4,8),'cable'); Q.done(); return o
def desk(coll,M):
    """検査机の上に並べる。M=机の天板(mm)"""
    pmats(); p=Part('Prop_pyrometer',coll); N=M@T(808,-120,0)@R(-86); dock(p,N); pyrometer(p,N@T(0,0,4)); p.done(); pack(coll,M@T(432,-255,0)@R(8))
    p=Part('Prop_node_open',coll); Q=M@T(668,-262,0)@R(38); p.add(loft([(0,rr(44,112,5),0,-14),(1,rr(46,114,6),0,-14),(7,rr(46,114,6),0,-14),(7,rr(42,110,5),0,-14),(2,rr(42,110,5),0,-14)]),K,Q); node(p,Q@T(0,18,15.6)@LIE@R(45),9); p.done()
if __name__=='__main__':
    import sys; A=sys.argv; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; kit.FONT=kit.FONT_LOGO=kit.font()
    for n,c,m,r in(('dark','#23262c',.9,.38),('gun','#4b515b',1,.3),('steel_b','#8d939d',1,.25),('bolt','#a5a9b1',1,.28)): mat(n,c,m,r)
    mat('cable','#101113',0,.45,'rubber'); mat('accent',LOGO['color'],0,.3,'alu'); mat('logo_w','#e4e4e6',0,.5,'none'); mat('logo_p',LOGO['color'],0,.35,'none'); mat('tbl','#8f8d88',0,.55,'none')
    c=bpy.data.collections.new('c'); sc.collection.children.link(c); desk(c,T(-600,150,0)); p=Part('t',c); p.add(box(6000,6000,10,0),'tbl',T(0,0,-5)); p.done()
    w=bpy.data.worlds.new('w'); sc.world=w; w.node_tree.nodes['Background'].inputs[0].default_value=(.20,.20,.21,1)
    for loc,e,s in(((-.7,-.5,.9),14,.5),((.9,-.3,.6),6,.35),((.1,.9,.7),12,.7)):
        l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=s; a=bpy.data.objects.new('a',l); a.location=loc; a.rotation_euler=(-a.location).to_track_quat('-Z','Y').to_euler(); c.objects.link(a)
    V=[float(q) for q in A[5].split(',')]; cam=bpy.data.cameras.new('c'); cam.lens=V[6]; cam.clip_start=.01; co=bpy.data.objects.new('c',cam); co.location=V[:3]; co.rotation_euler=(Vector(V[3:6])-co.location).to_track_quat('-Z','Y').to_euler(); c.objects.link(co); sc.camera=co
    r=sc.render; r.engine='CYCLES'; r.threads_mode='FIXED'; r.threads=2; r.resolution_x,r.resolution_y=int(A[2]),int(A[3]); sc.cycles.samples=int(A[4]); sc.cycles.use_denoising=True; sc.cycles.transparent_max_bounces=16; sc.view_settings.view_transform='Khronos PBR Neutral'; r.filepath=A[1]; bpy.ops.render.render(write_still=True)
