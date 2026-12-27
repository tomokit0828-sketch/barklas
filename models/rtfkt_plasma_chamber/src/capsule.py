"""培養カプセル3基: 筋肉標本(body.py) + 差し込み口(hydra.py の部品を流用) + ケーブル(cables.py の物理演算)
用途: 成長させた炭素繊維を人工腱として筋へ移植し、電気刺激と灌流で生かしたまま張力を測る。環境変数 CLONE / CABLE が無ければ標本は省く"""
import os,math,numpy as np
from hydra import *
import cables as cb, flesh
AT=[(2.30,3.35,-.45),(3.75,3.35,1.95),(5.20,3.35,2.75)]      # x,y[m], 標本の正面の向き[rad]
RG=470; D=None; C=None; OBJ=[]
def mats2():
    if 'cp_glass' in MATS: return
    mats(); mat('cp_glass','#dfe3e6',0,.02,'quartz'); mat('cp_liq','#c9c6d6',0,.1,'none'); mat('cp_fleck','#cbbfae',0,.7,'none'); mat('cp_lamp','#f3f2ec',0,.4,'none',emit=1.5); mat('cp_bub','#ffffff',0,.03,'none'); mat('cp_scr','#b7a4ff',0,.4,'none',emit=.7); mat('cp_w','#d9d9d6',.0,.35,'alu',coat=.2)
    for n,c,lo,hi in(('cp_glass',(.95,.96,.955,1),.02,.55),('cp_bub',(1,1,1,1),.10,.9)):      # 屈折を解かない軽いガラス: 透過+縁の反射
        nt=MATS[n][0].node_tree; nt.nodes.clear(); N=nt.nodes.new; o=N('ShaderNodeOutputMaterial'); m=N('ShaderNodeMixShader'); t=N('ShaderNodeBsdfTransparent'); g=N('ShaderNodeBsdfGlossy'); f=N('ShaderNodeLayerWeight'); r=N('ShaderNodeMapRange'); t.inputs[0].default_value=c; g.inputs['Roughness'].default_value=.03; f.inputs[0].default_value=.35; r.inputs[3].default_value=lo; r.inputs[4].default_value=hi; L=nt.links.new; L(f.outputs['Facing'],r.inputs[0]); L(r.outputs[0],m.inputs[0]); L(t.outputs[0],m.inputs[1]); L(g.outputs[0],m.inputs[2]); L(m.outputs[0],o.inputs[0])
    # 培養液: 水の屈折率で曲がり、奥ほど濁って見える (吸収+一様なにじみ光。粒状ノイズの出る散乱計算は使わない)
    nt=MATS['cp_liq'][0].node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new; o=N('ShaderNodeOutputMaterial'); rf=N('ShaderNodeBsdfRefraction'); gl=N('ShaderNodeBsdfGlossy'); fr=N('ShaderNodeFresnel'); m=N('ShaderNodeMixShader'); lp=N('ShaderNodeLightPath'); tr=N('ShaderNodeBsdfTransparent'); m2=N('ShaderNodeMixShader')
    rf.inputs['IOR'].default_value=fr.inputs['IOR'].default_value=1.335; rf.inputs['Roughness'].default_value=0; gl.inputs['Roughness'].default_value=.0; tr.inputs[0].default_value=(.88,.90,.89,1); L(fr.outputs[0],m.inputs[0]); L(rf.outputs[0],m.inputs[1]); L(gl.outputs[0],m.inputs[2]); L(lp.outputs['Is Shadow Ray'],m2.inputs[0]); L(m.outputs[0],m2.inputs[1]); L(tr.outputs[0],m2.inputs[2]); L(m2.outputs[0],o.inputs['Surface'])
    ab=N('ShaderNodeVolumeAbsorption'); em=N('ShaderNodeEmission'); ad=N('ShaderNodeAddShader'); ab.inputs['Color'].default_value=(.60,.655,.625,1); ab.inputs['Density'].default_value=1.5; em.inputs[0].default_value=(.70,.74,.72,1); em.inputs[1].default_value=HAZE; em.name='haze'; L(ab.outputs[0],ad.inputs[0]); L(em.outputs[0],ad.inputs[1]); L(ad.outputs[0],o.inputs['Volume'])
HAZE=.038; NR,NA=22,72
def liquid(i,coll,B):
    """液体の閉じた立体。上面は波打つ (最外周は表面張力で 5mm せり上がる)"""
    a=np.linspace(0,2*math.pi,NA,endpoint=False); rr_=(np.linspace(0,1,NR+1)[1:]**.8)*(RG-1.2)/1e3; top=np.stack([np.outer(rr_,np.cos(a)),np.outer(rr_,np.sin(a)),np.full((NR,NA),cb.LV)],2).reshape(-1,3); bot=np.stack([rr_[-1]*np.cos(a),rr_[-1]*np.sin(a),np.full(NA,cb.ZB-.007)],1); v=np.vstack([[[0,0,cb.LV]],top,bot]); g=lambda k,j:1+k*NA+j%NA
    f=[(0,g(0,j),g(0,j+1)) for j in range(NA)]+[(g(k,j),g(k+1,j),g(k+1,j+1),g(k,j+1)) for k in range(NR) for j in range(NA)]+[tuple(g(NR,j) for j in reversed(range(NA)))]
    me=bpy.data.meshes.new('liq'); me.from_pydata(v.tolist(),[],f); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(50)); me.materials.append(MATS['cp_liq'][0]); o=bpy.data.objects.new(f'Capsule_{i+1}_liquid',me); coll.objects.link(o); o.matrix_world=Matrix.Translation(B.translation*S)
    r=np.random.default_rng(i); w=[(q,0.0011*(1-np.exp(-1)),r.uniform(9,38),r.uniform(0,6.28),r.uniform(0,6.28)) for q in range(9)]; dr=Part(f'Capsule_{i+1}_droplets',coll)      # 液面より上の壁の水滴
    for _ in range(150): t=r.uniform(0,6.283); z=r.uniform(cb.LV*1e3+12,cb.ZT*1e3-14); s_=r.lognormal(.75,.45); M=B@R(math.degrees(t))@T(RG-.6,0,z); dr.add(rev([(0,-s_*1.25),(s_*.75,-s_*.8),(s_,0),(s_*.7,s_*.8),(0,s_*1.35)],10,0),'cp_bub',M@Matrix.Diagonal((.45,1,1,1)))
    dr.done(); return me,v,rr_[-1],w
def neck(p,M,r,h,m=K):
    """ケーブルの口金: 締め付けナット+補強ゴム (シリンダの口金と同じ断面)"""
    p.add(rev([(0,0),(r*1.55,0),(r*1.55,h*.18),(r*1.35,h*.24),(r*1.35,h*.34),(0,h*.34)],28,.5),m,M); p.add(cyl(r*1.45,h*.34,h*.58,6,.6),S_,M); p.add(rev([(0,h*.58),(r*1.22,h*.58),(r*1.12,h*1.0),(0,h*1.0)],20,.5),'cable',M)
def socket(p,k,r,M,cr,tw):
    """体側の差し込み口: 種類ごとに機械の部品を使い分ける"""
    h=cb.gland(k,r)*1e3; two=(0,) if not tw else (-1,1)
    if k=='limb': cap_lock(p,M@T(0,0,-1),r); z=r*.20
    elif k=='head': cap_bolt(p,M@T(0,0,-3),r,6); z=r*.36
    elif k=='umb': cap_bolt(p,M@T(0,0,-3),r,8); clamp(p,M@T(0,0,r*.72),r*.52,r*.42); z=r*.36
    elif k=='small': cap_plain(p,M@T(0,0,-1),r); [p.add(bolt(3),'bolt',M@R(120*i)@T(r*.83,0,1)) for i in range(3)]; z=r*.13
    else: cap_plain(p,M@T(0,0,-1),r); block(p,M@T(0,0,1),r*1.35,r*1.15,13,1); z=13
    neck(p,M@T(0,0,z),max(cr,3.4)*(1. if not tw else .8),h-z)
def shell(i,coll,B,yaw=0):
    """容器: 台座・ガラス筒・蓋・蓋を上げるラム・ポート"""
    p=Part(f'Capsule_{i+1}',coll); zb,zt=cb.ZB*1e3,cb.ZT*1e3
    p.add(rev([(0,0),(620,0),(620,46),(590,70),(540,70),(540,96),(0,96)],96,3),K,B); p.add(rev([(0,96),(505,96),(505,zb-86),(0,zb-86)],96,3),'cp_w',B); p.add(rev([(0,zb-86),(560,zb-86),(560,zb-34),(530,zb-20),(530,zb),(RG+14,zb),(RG+14,zb-10),(0,zb-10)],96,3),K,B); bolts(p,20,545,zb-34,10,'bolt',B)
    p.add(rev([(RG,zb-12),(RG+13,zb-12),(RG+13,zt+12),(RG,zt+12)],96,0),'cp_glass',B); None
    p.add(rev([(RG+16,zt-6),(530,zt-6),(530,zt+16),(560,zt+30),(560,zt+88),(520,zt+104),(520,zt+190),(470,zt+232),(300,zt+250),(0,zt+250),(0,zt+4),(RG-4,zt+4),(RG-4,zt-6)],96,3),K,B); bolts(p,20,545,zt+30,10,'bolt',B@T(0,0,0),0,True); p.add(ring(520.5,523,zt+128,zt+150,96,.4),A_,B); p.add(ring(400,440,zt-2,zt+3,72,0),'cp_lamp',B); p.add(ring(405,435,zb-10,zb-6,72,0),'cp_lamp',B)
    p.add(ring(386,444,zt-34,zt-4,64,3),K,B); p.add(ring(394,436,zt-30,zt-8,64,0),'cp_lamp',B)        # 蓋の内側の環状灯
    for a in range(0,360,30): p.add(rev([(0,zt-34),(26,zt-34),(26,zt-52),(16,zt-58),(0,zt-58)],16,1),K,B@R(a)@T(0,-412,0)); p.add(cyl(13,zt-57,zt-52,12,0),'cp_lamp',B@R(a)@T(0,-412,0))
    cap_bolt(p,B@T(0,0,zt+250),190,12); yoke(p,B@T(0,0,zt+300),250,26,34,150); [block(p,B@R(a)@T(0,345,zt+246),120,84,56,2) for a in(40,140,220,320)]
    [(cap_lock(p,B@R(a)@T(0,-505,255)@R(90,'X'),92),) for a in(90,180,270)]; [cap_latch(p,B@R(a)@T(0,-505,255)@R(90,'X'),58) for a in(45,135,225,315)]
    for a in(0,112,248):                         # 蓋を上げるラム(細胴)と横の締め金
        M=B@R(a)@T(0,592,0); fork(p,M@T(0,0,zb-40),30,34,11,48,64,sgn=-1); fork(p,M@T(0,0,zt+44),30,34,11,44,64); strut_(p,M@T(0,0,zb-40),M@T(0,0,zt+44),31,17,690); p.add(body(-30,30,96,60,8,2),K,M@T(0,-34,zb-92)); p.add(body(-30,30,96,60,8,2),K,M@T(0,-34,zt+88)); clamp(p,M@T(0,0,zb+330),35,30)
    canister(p,B@R(118)@T(0,-690,62),300,78); foot_=B@R(118)@T(0,-690,0); p.add(body(0,62,210,190,20,4),K,foot_); feed(p,[B@R(118)@Vector((0,-690,366)),B@R(118)@Vector((0,-690,440)),B@R(112)@Vector((0,-640,470)),B@R(104)@Vector((0,-575,430))],13,'cable',1)
    # 操作面と銘板(正面 = -Y)
    F=B@T(0,-508,0); p.add(body(-120,120,330,30,8,3),K,F@T(0,0,255)); p.add(box(180,3,96,1),'cp_scr',F@T(-46,-16,300)); [p.add(cyl(9,14,20,16),S_ if q else 'accent',F@T(78+q*26,0,300)@R(90,'X')) for q in range(3)]; text(p,f'SPECIMEN {i+1:02d}',30,'logo_w',F@T(0,-16,212)@R(90,'X')); text(p,'CF TENDON GRAFT / TENSILE',12,'logo_w',F@T(0,-16,176)@R(90,'X')); logo(p,170,'logo_w',lambda u,v,h:B@Vector(((521+h)*math.sin(u/521),-(521+h)*math.cos(u/521),zt+60+v+40)),-.5,1) if 0 else logo(p,150,'logo_w',lambda u,v,h:B@Vector((u,-506-math.sqrt(1)*h+ (505-math.sqrt(505**2-u*u)),390+v-400+0)) if 0 else B@Vector(((561+h)*math.sin(u/561),-(561+h)*math.cos(u/561),zt+59+v*.30)),0,1) if 0 else None
    q=rnd(sbox(-150,-68,150,118),10); mp=lambda u,v,h:B@Vector(((524+h)*math.sin(u/524),-(524+h)*math.cos(u/524),zt+250+v)); p.add(plate(sbox(-110,-150,110,40).buffer(8),lambda u,v,h:B@Vector(((566+h)*math.sin(u/566),-(566+h)*math.cos(u/566),zt+96+v)),4,0,1,30),'cp_w'); logo(p,150,'logo_p',lambda u,v,h:B@Vector(((570+h)*math.sin(u/570),-(570+h)*math.cos(u/570),zt+40+v)),-.5,1)
    # 内側のポート(上下20口ずつ)
    if C is not None:
        for t,a in {(int(t),int(a)) for t,a,b in zip(C[f't{i}'],C[f'i{i}'],C[f'b{i}']) if b<0}:
            M=B@R(math.degrees(yaw)+90+360*a/20)@T(335,0,(zt+2) if t else (zb-8))@(R(180,'X') if t else Matrix()); cap_plain(p,M,26); neck(p,M@T(0,0,4),8,48 if t else 50)
    p.done()
def strut_(p,A,Bm,r,rd,Lb):
    L=(Bm.translation-A.translation).length; barrel(p,A,Lb,r,'slim'); rod(p,Bm@R(180,'X'),L-r*2.9,r,rd)
def install(coll,at=AT,floor=True):
    global D,C
    mats2(); D=dict(np.load(os.environ['CLONE'])) if os.path.exists(os.environ.get('CLONE','')) else None; C=dict(np.load(os.environ['CABLE'])) if D is not None and os.path.exists(os.environ.get('CABLE','')) else None
    for i,(x,y,a) in enumerate(at):
        B=T(x*1e3,y*1e3,0); shell(i,coll,B,a); LQ=liquid(i,coll,B)
        if D is None: continue
        W=Matrix.Translation((x,y,0))@Matrix.Rotation(a+math.pi/2,4,'Z'); em=bpy.data.objects.new(f'Spec_{i+1}',None); coll.objects.link(em); o=flesh.mesh(f'Specimen_{i+1}',D,f'p{i}',coll); o.parent=em
        X,N=D[f'p{i}'][D['sock_i']],D[f'n{i}']; ks=[str(k) for k in D['sock_k']]; p=Part(f'Specimen_{i+1}_sockets',coll); ia=C[f'a{i}'] if C else []; fr=[]
        for j,k in enumerate(ks): M=frame(Vector(N[j]),0,Vector(X[j])*1e3); fr.append(M); n=[q for q in range(len(ia)) if ia[q]==j]; socket(p,k,float(D['sock_r'][j]),M,max([float(C[f'r{i}'][q])*1e3 for q in n] or [4]),len(n)>1 and k!='spine')
        for j in range(7):      # 背骨に沿って配管ブロックどうしをリンクでつなぐ
            a_,b_=fr[j]@Vector((0,0,9)),fr[j+1]@Vector((0,0,9)); w=(fr[j].to_3x3()@Vector((0,0,1))+fr[j+1].to_3x3()@Vector((0,0,1))).normalized()
            for s in(-1,1): t=(b_-a_).cross(w).normalized()*s*15; M=frame(b_-a_,0,a_+t,w.cross(b_-a_).cross(b_-a_)); link(p,M,(b_-a_).length,5.5,5,win=False)
        so=p.done(); so.parent=em; cs=[]
        if C:
            for q in range(len(ia)):
                r=float(C[f'r{i}'][q]); um=ks[ia[q]]=='umb'
                for s in range(3 if um else 1):
                    cu=bpy.data.curves.new(f'cab{i}_{q}_{s}','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r*(.56 if um else 1); cu.bevel_resolution=2; cu.resolution_u=2; sp=cu.splines.new('NURBS'); n=cb.NP*(3 if um else 1); sp.points.add(n-1); sp.use_endpoint_u=True; sp.order_u=4; cu.materials.append(MATS[('hy_hose','cable','cable_v')[s] if um else ('hy_hose' if (q*7+i)%6==0 else 'cable' if (q*5)%3 else 'cable_v')][0]); co=bpy.data.objects.new(cu.name,cu); coll.objects.link(co); co.matrix_world=W; cs.append((co,sp,q,s if um else -1,n))
        rg=np.random.default_rng(90+i); nb=70; bb=np.stack([rg.uniform(0,2*math.pi,nb),np.sqrt(rg.uniform(.02,1,nb))*.42,rg.uniform(0,1,nb),rg.uniform(.10,.22,nb),rg.uniform(.0012,.0042,nb)],1); v0,f0=cyl(1,-1,1,8,0); s0=np.array([(math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)) for a in np.linspace(0,math.pi,6) for b in np.linspace(0,2*math.pi,8,endpoint=False)]); ff=[(k*48+a*8+b,k*48+a*8+(b+1)%8,k*48+(a+1)*8+(b+1)%8,k*48+(a+1)*8+b) for k in range(nb) for a in range(5) for b in range(8)]
        me=bpy.data.meshes.new('bub'); me.from_pydata(np.zeros((nb*48,3)).tolist(),[],ff); me.shade_smooth(); me.materials.append(MATS['cp_bub'][0]); bo=bpy.data.objects.new(f'Capsule_{i+1}_bubbles',me); coll.objects.link(bo); bo.matrix_world=W; fl=np.stack([rg.uniform(0,2*math.pi,160),np.sqrt(rg.uniform(0,1,160))*.43,rg.uniform(cb.ZB+.03,cb.LV-.02,160),rg.uniform(.0006,.0022,160),rg.uniform(0,6.28,160)],1); fm=bpy.data.meshes.new('fleck'); fm.from_pydata(np.zeros((160*4,3)).tolist(),[],[t_ for k in range(160) for t_ in((4*k,4*k+1,4*k+2),(4*k,4*k+2,4*k+3))]); fm.materials.append(MATS['cp_fleck'][0]); fo=bpy.data.objects.new(f'Capsule_{i+1}_flecks',fm); coll.objects.link(fo); fo.matrix_world=W; fq=rg.normal(0,1,(160,4,3)); fq[:,:,0]*=2.2
        OBJ.append((i,em,W,cs,me,bb,s0,LQ,fm,fl,fq))
    if floor:      # 床を通って壁へ戻る配管
        p=Part('Capsule_services',coll)
        for i,(x,y,a) in enumerate(at):
            for q in(-1,1): feed(p,[Vector((x*1e3+q*150,y*1e3+520,150)),Vector((x*1e3+q*150,y*1e3+700,60)),Vector((x*1e3+q*190,y*1e3+1000,22)),Vector((x*1e3+q*170,y*1e3+1400,60)),Vector((x*1e3+q*170,4960,420))],15 if q>0 else 11,'cable' if q>0 else 'cable_v',2)
        p.done()
    update(0)
def update(t):
    """時刻 t: 標本の揺れ・ケーブル・気泡"""
    for i,em,W,cs,me,bb,s0,(lm,lv,lr,lw),fm,fl,fq in OBJ:
        R_,c=cb.pose(t%cb.T,i); M=Matrix([list(R_[k])+[c[k]] for k in range(3)]+[[0,0,0,1]]); em.matrix_world=W@M
        if cs:
            P=C[f'P{i}']; x=(t%cb.T)*cb.FP; a=int(x)%len(P); f=x-int(x); Q=P[a]*(1-f)+P[(a+1)%len(P)]*f
            for co,sp,q,s,n in cs:
                X=Q[q]
                if s>=0:      # へその緒: 三本よりのケーブル
                    u=np.linspace(0,cb.NP-1,n); X=np.stack([np.interp(u,np.arange(cb.NP),X[:,k]) for k in range(3)],1); d=np.gradient(X,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); e=np.cross(d,[.2,.1,.97]); e/=np.linalg.norm(e,axis=1,keepdims=True); g=np.cross(d,e); w=np.linspace(0,2*math.pi*5,n)+s*2.094; X=X+(e*np.cos(w)[:,None]+g*np.sin(w)[:,None])*float(C[f'r{i}'][q])*.62
                sp.points.foreach_set('co',np.concatenate([X,np.ones((n,1))],1).astype('f4').ravel()); co.data.update_tag()
        h=(bb[:,2]+t*bb[:,3])%1; z=cb.ZB+.02+h*(cb.LV-cb.ZB-.024); r=bb[:,1]; cx=np.stack([r*np.cos(bb[:,0]+.4*np.sin(t+bb[:,2]*9)),r*np.sin(bb[:,0]+.4*np.sin(t+bb[:,2]*9)),z],1); me.vertices.foreach_set('co',(cx[:,None]+s0[None]*(bb[:,4]*(1+.4*h))[:,None,None]).astype('f4').ravel()); me.update()
        # 液面: 標本の揺れと気泡で立つ小さな波。浮遊片は液の流れに乗って回る
        V=lv.copy(); rd=np.hypot(V[:,0],V[:,1]); n=1+NR*NA; z=sum(a_*np.sin(k_*(V[:n,0]*math.cos(q_)+V[:n,1]*math.sin(q_))+math.sqrt(9.81*k_)*t*.8+p_) for _,a_,k_,q_,p_ in lw)*.45; V[:n,2]+=z+.005*np.exp(-(lr-rd[:n])/.0045); lm.vertices.foreach_set('co',V.astype('f4').ravel()); lm.update()
        an=fl[:,0]+.05*t*(1.3-fl[:,1]*2); c_=np.stack([fl[:,1]*np.cos(an),fl[:,1]*np.sin(an),fl[:,2]+.012*np.sin(.5*t+fl[:,4])],1); fm.vertices.foreach_set('co',(c_[:,None]+fq*fl[:,3][:,None,None]).astype('f4').ravel()); fm.update()
if __name__=='__main__':      # 単体の確認: python capsule.py out.png w h samples x,y,z,tx,ty,tz,lens [t]
    import sys; A=sys.argv; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; kit.FONT=kit.FONT_LOGO=kit.font()
    for n,c,m,r in(('dark','#23262c',.9,.38),('gun','#4b515b',1,.3),('steel_b','#8d939d',1,.25),('bolt','#a5a9b1',1,.28)): mat(n,c,m,r)
    mat('cable','#101113',0,.45,'rubber'); mat('cable_v','#34363b',0,.4,'rubber'); mat('accent',LOGO['color'],0,.3,'alu'); mat('logo_w','#e4e4e6',0,.5,'none'); mat('logo_p',LOGO['color'],0,.35,'none'); mat('flr','#3a3a3c',0,.45,'none')
    c=bpy.data.collections.new('c'); sc.collection.children.link(c); install(c,[(-1.45,0,-.45),(0,0,1.35),(1.45,0,2.75)],False); p=Part('f',c); p.add(box(40000,40000,10,0),'flr',T(0,0,-5)); p.done(); update(float(A[6]) if len(A)>6 else 0)
    w=bpy.data.worlds.new('w'); sc.world=w; w.node_tree.nodes['Background'].inputs[0].default_value=(.035,.035,.04,1)
    for loc,e,s in(((-3,-4,3.6),130,1.6),((3.5,-2.5,2.2),50,1.),((0,3,3.4),140,2.5)):
        l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=s; a=bpy.data.objects.new('a',l); a.location=loc; a.rotation_euler=(Vector((0,0,1))-a.location).to_track_quat('-Z','Y').to_euler(); c.objects.link(a)
    for i in range(3):
        for z,rt in((cb.LV-.03,0),(cb.ZB+.02,math.pi)): l=bpy.data.lights.new('i','AREA'); l.shape='DISK'; l.size=.7; l.energy=24 if rt==0 else 4; a=bpy.data.objects.new('i',l); a.location=(-1.45+1.45*i,0,z); a.rotation_euler=(rt,0,0); c.objects.link(a); a.visible_camera=False; a.visible_glossy=False
    V=[float(q) for q in A[5].split(',')]; cam=bpy.data.cameras.new('c'); cam.lens=V[6]; co=bpy.data.objects.new('c',cam); co.location=V[:3]; co.rotation_euler=(Vector(V[3:6])-co.location).to_track_quat('-Z','Y').to_euler(); c.objects.link(co); sc.camera=co
    r=sc.render; r.engine='CYCLES'; r.threads_mode='FIXED'; r.threads=int(os.environ.get('TH','2')); r.resolution_x,r.resolution_y=int(A[2]),int(A[3]); sc.cycles.samples=int(A[4]); sc.cycles.use_denoising=True; sc.cycles.transparent_max_bounces=16; sc.cycles.transmission_bounces=8; sc.cycles.max_bounces=10; sc.view_settings.view_transform='Khronos PBR Neutral'; r.filepath=A[1]; bpy.ops.render.render(write_still=True)
