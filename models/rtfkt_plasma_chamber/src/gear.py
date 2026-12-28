"""ラボの携行機器・壁付け機器 (独自設計。参考画像の構成要素を RTFKT Industry の備品として組み替えたもの)
検知器 GD-4 / 吊り上げ操作器 HP-1 / 遠隔操作器 MC-2 / 成長時計 GC-36 / 消火器 / 電源セル / 壁面点検機 WC-8。正面=-Y、単位 mm
python gear.py out.png w h samples x,y,z,tx,ty,tz,lens  → 並べて確認"""
import numpy as np
from hydra import *
from stations import U,lbl,handle,estop,hmi,fillet,smats,extr
D90=math.pi/2; F='ge_shell'
def gmats():
    if F in MATS: return
    smats(); import props; props.pmats(); mat(F,'#b9b9b8',.15,.36,'plastic',wear=.05); mat('ge_mid','#4d5057',.2,.42,'plastic'); mat('ge_dk','#17181b',.1,.5,'plastic'); mat('ge_rub','#121214',0,.82,'rubber'); mat('ge_pad','#d8b56a',1,.25,'none'); mat('ge_pur',LOGO['color'],0,.36,'plastic'); mat('ge_lil','#a89be0',.1,.36,'plastic',wear=.04); mat('ge_web',LOGO['color'],0,.85,'none'); mat('ge_foam','#98989a',0,.9,'none'); mat('ge_cloth','#1d1d21',0,.95,'none'); mat('ge_glow','#8a6cff',0,.5,'none',emit=1.5); mat('ge_dig','#f3f0ff',0,.4,'none',emit=5); mat('ge_lamp','#fff3dc',0,.4,'none',emit=6)
    mat('ge_frost','#eceaf4',0,.34,'none',trans=.80,ior=1.12); bs=lambda n:next(q for q in MATS[n][0].node_tree.nodes if q.type=='BSDF_PRINCIPLED')
    for n,sc,d in(('ge_cloth',900,.0008),('ge_foam',420,.0010),('ge_web',1500,.0005)):       # 布目・発泡材の細かい凹凸
        nt=MATS[n][0].node_tree; b=nt.nodes.new('ShaderNodeBump'); t=nt.nodes.new('ShaderNodeTexNoise'); c=nt.nodes.new('ShaderNodeTexCoord'); t.inputs['Scale'].default_value=sc; b.inputs['Strength'].default_value=.6; b.inputs['Distance'].default_value=d; nt.links.new(c.outputs['Object'],t.inputs['Vector']); nt.links.new(t.outputs[0],b.inputs['Height']); nt.links.new(b.outputs[0],bs(n).inputs['Normal'])
    finish()
CLASS={   # 材質の種別をはっきりさせる。半端な金属性 (0.2 や 0.45) をやめ、金属は 1、非金属は 0 にする
 'metal':  dict(metal=1.,rough=.38,aniso=0.),                 # 素地の金属
 'sus':    dict(metal=1.,rough=.20,aniso=.30,col='#c6cacb'),  # ステンレス (ヘアライン、冷たい色)
 'alu':    dict(metal=1.,rough=.34,aniso=.18,col='#b3b4b3'),  # アルミ押出・アルマイト
 'galv':   dict(metal=1.,rough=.50,col='#9ea4a8'),            # 亜鉛めっき (青みの灰)
 'mill':   dict(metal=1.,rough=.62,col='#7e8186'),            # 黒皮の鋼
 'paint':  dict(metal=0.,rough=.33,coat=.38,crough=.11),      # 焼付塗装 (薄い塗膜が光る)
 'plast':  dict(metal=0.,rough=.44,ior=1.52,spec=.5),         # ABS/PC
 'rubber': dict(metal=0.,rough=.88,sheen=.22),                # ゴム・ケーブル被覆
 'cloth':  dict(metal=0.,rough=.96,sheen=.45),                # 布・紙・不織布
 'rough':  dict(metal=0.,rough=.72),                          # コンクリート・壁
}
OF={ 'st_ss':'sus','st_al':'alu','st_gal':'galv','h_galv':'galv','dt_cond':'galv','h_steel':'mill',
 'bolt':'metal','ge_mid':'alu','ge_dk':'alu','h_mid':'paint','st_w':'paint','st_g':'paint','st_d':'paint',
 'ge_shell':'paint','cp_w':'paint','ge_pur':'paint','st_blk':'plast','p_plast':'plast','ge_lil':'plast',
 'h_cyl':'paint','dt_plate':'plast','p_crt':'plast','p_bin':'plast','ge_rub':'rubber','cable':'rubber',
 'cable_v':'rubber','hose':'rubber','h_joint':'rubber','p_chair':'rubber','dt_tie':'rubber','cl_mat':'rubber',
 'ge_cloth':'cloth','p_card':'cloth','p_paper':'cloth','cl_gown':'cloth','h_wood':'cloth','ge_foam':'cloth',
 'st_wall':'rough','h_tape':'rough','st_fib':'plast','h_dark':'paint','tbl':'paint','p_tapeb':'plast'}
def mclass():
    """材質を種別ごとに物理的にそろえる。これをやらないと、金属も塗装も樹脂も同じ灰色に見える"""
    import bpy
    for n,k in OF.items():
        if n not in MATS: continue
        c=CLASS[k]; m=MATS[n][0]
        b=next((q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None)
        if not b: continue
        b.inputs['Metallic'].default_value=c['metal']; b.inputs['Roughness'].default_value=c['rough']
        if 'aniso' in c and 'Anisotropic' in b.inputs: b.inputs['Anisotropic'].default_value=c['aniso']
        if 'coat' in c: b.inputs['Coat Weight'].default_value=c['coat']; b.inputs['Coat Roughness'].default_value=c['crough']
        if 'sheen' in c and 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value=c['sheen']
        if 'ior' in c: b.inputs['IOR'].default_value=c['ior']
        if 'spec' in c and 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value=c['spec']
        if 'col' in c and not b.inputs['Base Color'].links:
            h=c['col'].lstrip('#'); v=[ (int(h[i:i+2],16)/255) for i in(0,2,4)]
            v=[ (x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in v]
            b.inputs['Base Color'].default_value=(*v,1)
def bevel_all(w=.0006,seg=2):
    """全てのメッシュに極小の面取りを付ける。現実の部品に完全な角は無く、
    角が光を拾うかどうかで写真らしさが決まる (0.6 mm、2 分割)"""
    import bpy; n=0
    for o in bpy.data.objects:
        if o.type!='MESH' or any(m.type=='BEVEL' for m in o.modifiers): continue
        if len(o.data.polygons)>120000: continue                 # 重い素材 (犬・靴) は除く
        b=o.modifiers.new('bev','BEVEL'); b.width=w; b.segments=seg; b.limit_method='ANGLE'
        b.angle_limit=math.radians(35); b.harden_normals=True; b.miter_outer='MITER_ARC'; n+=1
    return n
def finish_all():
    """登録済みの材質すべてに仕上げを入れる。発光・透過・文字用は素のまま"""
    mclass()                                   # 先に種別をそろえ
    try:
        import mats as _MT; _MT.apply()         # 仕様書のある材質は一つずつ作り込む (mats.SPEC)
    except Exception as e:
        import traceback; traceback.print_exc()
    skip=('logo_','pr_ink','ge_glow','ge_dig','ge_lamp','ge_frost','screen','h_tape','vl_')
    it=[]
    for n in list(MATS):
        if n.startswith(skip) or not MATS[n][0].node_tree: continue
        b=next((q for q in MATS[n][0].node_tree.nodes if q.type=='BSDF_PRINCIPLED'),None)
        if b is None or b.inputs['Emission Strength'].default_value>0 or b.inputs['Transmission Weight'].default_value>.05: continue
        me=b.inputs['Metallic'].default_value; ro=b.inputs['Roughness'].default_value
        if ro>.75: it.append((n,620,.00055,.05,0))            # ゴム・布
        elif me>.6: it.append((n,360,.00018,.07,0))           # 金属
        else:       it.append((n,230,.00034,.08,.14))         # 塗装・樹脂
    finish(it)
def finish(items=None):
    """仕上げ: 塗装・梨地・金属の面に、細かい凹凸と粗さのムラを入れる。
    これを入れないと面が完全に平らで、模型というより立体図形に見える。(名前, 凹凸の細かさ, 高さm, 粗さの振れ, 塗膜)"""
    bs=lambda n:next(q for q in MATS[n][0].node_tree.nodes if q.type=='BSDF_PRINCIPLED')
    for n,sc,d,rw,ct in(items or (('ge_shell',260,.00028,.07,.35),('ge_mid',200,.00040,.09,.12),('ge_dk',240,.00034,.10,.18),
                                  ('ge_lil',260,.00026,.06,.40),('ge_pur',300,.00022,.07,.30),('ge_rub',620,.00060,.06,0),
                                  ('ge_pad',700,.00012,.05,0),('st_ss',380,.00016,.07,0),('st_al',300,.00030,.09,0),
                                  ('st_w',220,.00030,.06,.25),('st_g',240,.00034,.08,.10),('st_d',240,.00032,.08,.10),('st_blk',420,.00024,.06,.05))):
        if n not in MATS: continue
        m=MATS[n][0]; nt=m.node_tree; b=bs(n)
        if any(q.type=='BUMP' for q in nt.nodes): continue
        c=nt.nodes.new('ShaderNodeTexCoord'); t=nt.nodes.new('ShaderNodeTexNoise'); bu=nt.nodes.new('ShaderNodeBump')
        t.inputs['Scale'].default_value=sc; t.inputs['Detail'].default_value=8; t.inputs['Roughness'].default_value=.62
        bu.inputs['Strength'].default_value=.55; bu.inputs['Distance'].default_value=d
        nt.links.new(c.outputs['Object'],t.inputs['Vector']); nt.links.new(t.outputs[0],bu.inputs['Height']); nt.links.new(bu.outputs[0],b.inputs['Normal'])
        if rw:      # 粗さのムラ: 触られる面と触られない面の差
            t2=nt.nodes.new('ShaderNodeTexNoise'); r=nt.nodes.new('ShaderNodeMapRange'); r0=b.inputs['Roughness'].default_value
            t2.inputs['Scale'].default_value=sc/26; t2.inputs['Detail'].default_value=6; t2.inputs['Roughness'].default_value=.7
            r.inputs['From Min'].default_value=.32; r.inputs['From Max'].default_value=.68
            r.inputs['To Min'].default_value=max(.02,r0-rw); r.inputs['To Max'].default_value=min(1,r0+rw)
            nt.links.new(c.outputs['Object'],t2.inputs['Vector']); nt.links.new(t2.outputs[0],r.inputs['Value']); nt.links.new(r.outputs[0],b.inputs['Roughness'])
        if ct: b.inputs['Coat Weight'].default_value=ct; b.inputs['Coat Roughness'].default_value=.22
        wear_dust(nt,b,c,n)
def wear_dust(nt,b,co,name):
    """角の擦れと、上向きの面に積もる粉じん。平らな単色のままだと模型に見えるので、
    どこが触られ、どこに埃が乗るかを形から決める (角の尖りと面の向きで出し分ける)"""
    L=nt.links.new; N=nt.nodes.new; g=N('ShaderNodeNewGeometry')
    base=b.inputs['Base Color']; col=tuple(base.default_value); src=base.links[0].from_socket if base.links else None
    rough=b.inputs['Roughness']; rsrc=rough.links[0].from_socket if rough.links else None; r0=rough.default_value
    # 角: 尖った稜線ほど塗膜が薄く、地の色が出て粗くなる
    pw=N('ShaderNodeMapRange'); L(g.outputs['Pointiness'],pw.inputs['Value'])
    pw.inputs['From Min'].default_value=.516; pw.inputs['From Max'].default_value=.56
    pw.inputs['To Min'].default_value=0.; pw.inputs['To Max'].default_value=.38
    mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(pw.outputs[0],mx.inputs[0])
    if src: L(src,mx.inputs[6])
    else: mx.inputs[6].default_value=col
    lt=min(1,col[0]*.72+.11),min(1,col[1]*.72+.11),min(1,col[2]*.72+.105),1      # 角は地の金属が出て少し明るい
    mx.inputs[7].default_value=lt
    # 上向きの面: 粉じん。むらは雑音で切る
    sp=N('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],sp.inputs[0])
    up=N('ShaderNodeMapRange'); L(sp.outputs['Z'],up.inputs['Value'])
    up.inputs['From Min'].default_value=.45; up.inputs['From Max'].default_value=.95
    up.inputs['To Min'].default_value=0.; up.inputs['To Max'].default_value=.13
    nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=12; nz.inputs['Detail'].default_value=7; L(co.outputs['Object'],nz.inputs['Vector'])
    nr=N('ShaderNodeMapRange'); L(nz.outputs[0],nr.inputs['Value']); nr.inputs['From Min'].default_value=.35; nr.inputs['From Max'].default_value=.72
    ml=N('ShaderNodeMath'); ml.operation='MULTIPLY'; L(up.outputs[0],ml.inputs[0]); L(nr.outputs[0],ml.inputs[1])
    mx2=N('ShaderNodeMix'); mx2.data_type='RGBA'; L(ml.outputs[0],mx2.inputs[0]); L(mx.outputs[2],mx2.inputs[6])
    mx2.inputs[7].default_value=(.34,.33,.31,1)
    L(mx2.outputs[2],base)
    # 粗さも、角と埃のぶんだけ上げる
    ad=N('ShaderNodeMath'); ad.operation='ADD'; L(pw.outputs[0],ad.inputs[0]); L(ml.outputs[0],ad.inputs[1])
    sc2=N('ShaderNodeMath'); sc2.operation='MULTIPLY'; L(ad.outputs[0],sc2.inputs[0]); sc2.inputs[1].default_value=.35
    rr=N('ShaderNodeMath'); rr.operation='ADD'; L(sc2.outputs[0],rr.inputs[1])
    if rsrc: L(rsrc,rr.inputs[0])
    else: rr.inputs[0].default_value=r0
    cl=N('ShaderNodeClamp'); L(rr.outputs[0],cl.inputs[0]); cl.inputs[1].default_value=.03; cl.inputs[2].default_value=1.
    L(cl.outputs[0],rough)
fr=lambda M,y=0,s=1:(lambda u,v,h:M@Vector((u*s,y-h*s,v)))                    # 正面(-Y)へ盛る板。s=-1 は背面
def pl(p,M,P,y,h,m,c=1.5,r=0,s=1): p.add(plate(rnd(Polygon(P),r) if r else (P if hasattr(P,'exterior') else Polygon(P)),fr(M,y,s),h,0,c,0),m)
def oct_(w,h,c,x=0,z=0): return [(x-w/2+c,z-h/2),(x+w/2-c,z-h/2),(x+w/2,z-h/2+c),(x+w/2,z+h/2-c),(x+w/2-c,z+h/2),(x-w/2+c,z+h/2),(x-w/2,z+h/2-c),(x-w/2,z-h/2+c)]
def cs(p,M,x,z,y=0,r=3.4,m='st_ss',s=1): Q=M@T(x*s,y,z)@R(90*s,'X'); p.add(ring(r*.62,r,-.5,1.2,20,.2),m,Q); p.add(cyl(r*.6,-1,.1,6,0),'st_blk',Q)
def knurl(p,M,r,h,n=20,m='ge_dk',top=None):
    """滑り止めの付いたつまみ (+Z)"""
    P=[(r*(1 if k%4<2 else .90)*math.cos(2*math.pi*k/(4*n)),r*(1 if k%4<2 else .90)*math.sin(2*math.pi*k/(4*n))) for k in range(4*n)]; q=lambda s:[(x*s,y*s) for x,y in P]; p.add(loft([(0,q(.94)),(h*.08,P),(h*.82,P),(h*.92,q(.94))]),m,M); p.add(rev([(0,h*.9),(r*.84,h*.9),(r*.80,h),(r*.5,h*1.02),(0,h*1.0)],32,.4),top or m,M)
def slot(p,M,x,z,w,h,a=0,m='st_blk',y=0): J=M@T(x,y,z)@R(-a,'Y'); pl(p,J,sbox(-w/2,-h/2,w/2,h/2).buffer(-.3).buffer(min(w,h)*.0) if 0 else Point(-w/2+h/2,0).buffer(h/2,8).union(Point(w/2-h/2,0).buffer(h/2,8)).convex_hull,0,.7,m,0)
def detector(p,M):
    """携帯型ガス検知器: 4成分(H2,C2H2,NH3,O2)。背面の金接点を充電棚に当てる"""
    B=[(-38,0),(34,0),(46,14),(46,92),(40,104),(40,150),(48,166),(48,214),(34,232),(-18,232),(-36,214),(-36,140),(-46,126),(-46,10)]
    pl(p,M,B,24,48,'ge_dk',3,3); pl(p,M,[(-30,112),(30,112),(35,122),(35,150),(43,168),(43,211),(31,226),(-15,226),(-31,211),(-31,140),(-36,132),(-36,120)],-23,9,F,3,3)
    pl(p,M,oct_(62,92,14,2,54),-23,7,'ge_mid',2.5,2); p.add(box(46,3,34,3),'st_blk',M@T(2,-31,74)); [p.add(box(w,1,3,0),'st_scr',M@T(-18+w/2,-33,85-i*7)) for i,w in enumerate((34,22,30,16))]; lbl(p,'0 PPM',7,M@T(2,-32.6,62),'st_scr')
    for x,z,a in((20,190,62),(-16,190,118)): slot(p,M,x,z,44,9,a,y=-32); slot(p,M,x,z,34,3,a,'ge_mid',-32.6)
    p.add(beam((-14,-37,122),(24,-37,206),11,9,2),'ge_pur',M); [cs(p,M,x,z,-32.5) for x,z in((-28,122),(31,125),(36,206),(-24,212))]; [cs(p,M,x,z,-30.5,2.8) for x,z in((-22,18),(27,18),(-22,92),(27,92))]
    [p.add(rev([(2.5,0),(6.5,0),(6.5,2),(5,3),(2.5,3)],24,.3),'st_ss',M@T(-14+i*16,-30,34)@U) for i in range(3)]; [p.add(cyl(4.6,0,4,20,.8),'p_red' if i==0 else 'ge_dk',M@T(-14+i*16,-30,34)@U) for i in range(3)]
    for i in range(8): p.add(box(9,42,7,2.5),'ge_rub',M@T(-47,0,22+i*11)); p.add(box(8,42,7,2.5),'ge_rub',M@T(47,0,22+i*9.4))
    knurl(p,M@T(-2,0,230),13,17,14,'ge_mid'); knurl(p,M@T(-26,0,214),8,14,10,'ge_dk'); Q=M@T(26,0,226); p.add(rev([(0,0),(13,0),(13,8),(10,11),(10,16),(14,19),(14,76),(12,80),(0,80)],36,.8),'ge_dk',Q); [p.add(box(3,1,34,0),'st_blk',Q@R(a)@T(0,-13.8,46)) for a in range(0,360,45)]; p.add(ring(14,14.6,66,69,36,.1),'accent',Q)
    Q=M@T(50,0,196); knurl(p,Q,8,9,12,'st_ss'); p.add(rev([(0,9),(6,9),(6,14),(8,20),(8,32),(4.5,40),(4.2,210),(3.4,216),(0,216)],24,.4),'ge_rub',Q)
    pl(p,M,oct_(74,96,20,0,58),24,7,'ge_mid',2.5,2,-1); [p.add(cyl(2.2,0,1.3,14,.3),'ge_pad',M@T(cx+(i-1.5)*5.4,31,cz+(j-1)*5.4)@R(-90,'X')) for cx,cz in((-20,84),(18,84),(0,28)) for i in range(4) for j in range(3)]; p.add(ring(7,12,0,3,28,.6),'ge_dk',M@T(0,31,58)@R(-90,'X')); [cs(p,M,x,z,31,3,s=-1) for x,z in((-28,40),(28,40),(-28,74),(28,74))]
    p.add(sweep([M@Vector((x,30+0*z,z)) for x,z in((-12,8),(-15,-8),(-9,-22),(9,-22),(15,-8),(12,8))],2.2,10),'st_ss'); lbl(p,'GD-4',9,M@T(2,-30.4,104),'logo_w')
def det_dock(p,M,n=4):
    w=n*135+40; p.add(box(w,16,430,6),'st_w',M@T(0,-8,215)); p.add(box(w,96,36,6),K,M@T(0,-48,38)); p.add(box(w-20,3,26,2),'st_blk',M@T(0,-17,398)); lbl(p,'GAS DETECTOR / TAKE ONE BEFORE ENTRY',15,M@T(0,-19,398),'logo_w')
    for i in range(n): x=(i-(n-1)/2)*135; Q=M@T(x,-52,58); detector(p,Q@T(0,-4,0)); p.add(box(70,14,70,4),K,M@T(x,-22,116)); p.add(cyl(3,0,1.5,16,0),'st_scr' if i!=2 else 'p_red',M@T(x+48,-96,38)@U); [p.add(box(10,62,20,3),K,Q@T(s*54,-4,0)) for s in(-1,1)]
def grip(p,M,L,r=19,m='ge_rub'):
    """溝入りの握り (+Z)"""
    p.add(rev([(0,0),(r*.98,0),(r*1.12,4),(r*1.12,9),(r,12),(r,L-12),(r*1.12,L-9),(r*1.12,L-4),(r*.98,L),(0,L)],48,.6),'ge_mid',M)
    for i in range(6): Q=M@R(60*i+30); p.add(loft([(18,rr(5,13,2),r-1,0),(24,rr(7,15,3),r,0),(L-24,rr(7,15,3),r,0),(L-18,rr(5,13,2),r-1,0)]),m,Q); p.add(box(1.5,4,L*.34,.5),'st_blk',Q@T(r+3.2,0,L/2))
def pendant(p,M):
    """吊り上げ装置の有線操作器。両手で握らないと動かない"""
    B=[(-120,0),(120,0),(150,34),(150,150),(138,172),(138,250),(150,272),(150,368),(118,400),(-118,400),(-150,368),(-150,272),(-138,250),(-138,172),(-150,150),(-150,34)]; scr=Polygon([(-104,226),(104,226),(116,240),(116,356),(100,372),(-100,372),(-116,356),(-116,240)])
    pl(p,M,B,36,60,'ge_dk',4,6); pl(p,M,rnd(Polygon(B).buffer(-3),6).difference(rnd(scr,8)),-23,16,F,4); [pl(p,M,rnd(scr.buffer(-a),7).difference(rnd(scr.buffer(-a-4),6)),-23,14-i*3,'ge_rub' if i%2 else 'ge_mid',1) for i,a in enumerate((0,4,8))]; pl(p,M,rnd(scr.buffer(-11),5),-23,3,'st_blk',.5)
    for i in range(9): w=120+60*math.sin(i*1.7); p.add(box(w,.8,2.6,0),'st_scr',M@T(-92+w/2,-26.8,352-i*7))
    p.add(ring(24,27,0,.8,48,0),'st_scr',M@T(60,-26.4,276)@U); p.add(beam((60,-27,276),(76,-27,292),2,1,0),'st_scr',M); lbl(p,'LID 0.00 M',15,M@T(-42,-26.6,268),'st_scr')
    pl(p,M,[(-116,40),(116,40),(126,54),(126,150),(112,186),(70,186),(58,176),(-58,176),(-70,186),(-112,186),(-126,150),(-126,54)],-39,5,'ge_mid',2.5,4); lbl(p,'HP-1  HOIST',15,M@T(0,-40.3,200),'pr_ink')
    for x,n_ in((-70,'UP'),(0,'SLEW')):
        Q=M@T(x,-44,98); pl(p,Q@T(0,0,0),oct_(60,66,10),0,3,F,1.5); p.add(rev([(0,0),(23,0),(23,5),(20,8),(0,8)],40,.6),'st_al',Q@T(0,-3,0)@U); knurl(p,Q@T(0,-10,0)@U,17,9,16); J=Q@T(0,-24,0)@R(25 if x else 90,'Y'); p.add(box(38,13,9,3),'ge_dk',J); p.add(box(14,1,2,0),'logo_w',J@T(10,-6.8,0)); lbl(p,n_,8,M@T(x,-44.4,142),'logo_w')
    pl(p,M,oct_(58,78,10,78,104),-44,3,F,1.5); [(p.add(box(16,2,50,3),'st_blk',M@T(66+i*24,-48,104)),knurl(p,M@T(66+i*24-6,-40,104+(i*2-1)*3)@R(90,'Y'),21,12,26)) for i in(0,1)]
    for r_,(x,w) in enumerate(((-14,54),(14,54),(-14,54))): slot(p,M,x,152+r_*8 if 0 else 160-r_*8,w,3,y=-44.4)
    p.add(rev([(0,0),(9,0),(9,6),(0,6)],4,.8),'p_red',M@T(-100,-44,160)@U@R(45)); estop(p,M@T(112,-38,186)@Matrix.Scale(.55,4)); [cs(p,M,x,z,-39.5,4.4) for x,z in((-134,46),(134,46),(-134,146),(134,146),(-136,282),(136,282),(-128,380),(128,380),(-60,388),(60,388))]
    for s in(-1,1):
        p.add(sweep(fillet([M@Vector(q) for q in((s*128,4,352),(s*204,4,352),(s*204,4,48),(s*128,4,48))],46),15,20),F); grip(p,M@T(s*204,4,104),192,20); [p.add(box(34,42,34,6),'ge_mid',M@T(s*146,4,z)) for z in(352,48)]; [cs(p,M,s*150,z,-18,4) for z in(352,48)]; p.add(box(16,10,58,3),'ge_pur',M@T(s*204,-19,236)); p.add(sweep([M@Vector((s*138,20,50+i*8)) for i in range(3)],3,8),'ge_dk')
        p.add(box(16,8,26,2),'st_ss',M@T(s*52,-40,16)); p.add(torus(6,1.6,0,20,8),'st_ss',M@T(s*52,-45,26)@U)
    pl(p,M,[(-70,-26),(70,-26),(88,-6),(88,12),(-88,12),(-88,-6)],30,62,'ge_dk',4,3); [p.add(box(110,2,3,1),'ge_mid',M@T(0,-33,-16+i*8)) for i in range(3)]
    p.add(cyl(20,398,424,28,2),'ge_mid',M@T(0,6,0)); [p.add(torus(15-i*.8,3,428+i*7,28,8),'ge_rub',M@T(0,6,0)) for i in range(6)]; p.add(cyl(11,420,480,20,1),'ge_rub',M@T(0,6,0))
def pend_cable(p,M,H):
    P=[M@Vector((0,6,470)),M@Vector((0,6,560))]; a=Vector((0,6,560)); p.add(sweep([M@q for q in [Vector((0,6,470)),Vector((0,6,540))]+[Vector((26*math.cos(t)-26*(1 if t<.01 else 0),6+26*math.sin(t),560+t*2.6)) for t in np.arange(0,2*math.pi*34,.42)]],5.5,8),'cable'); z=560+2*math.pi*34*2.6; p.add(sweep([M@Vector((26,6,z)),M@Vector((0,6,z+60)),M@Vector((0,6,H))],6,8),'cable'); p.add(cyl(2.2,440,H,8,0),'st_ss',M@T(0,30,0)); p.add(box(120,120,60,6),'ge_mid',M@T(0,10,H))
def teleop(p,M):
    """移植用マニピュレーターの操作器: 左右の握り=左右の針。画面は荷重と深さ"""
    B=[(-92,18),(-66,0),(70,0),(96,24),(112,30),(112,58),(98,70),(98,150),(112,162),(112,192),(94,200),(70,222),(-60,222),(-92,196),(-104,150),(-104,60)]
    pl(p,M,B,20,38,'ge_dk',4,4); pl(p,M,oct_(112,176,18,-6,112),-18,9,'ge_mid',3,3); pl(p,M,oct_(92,150,14,-6,112),-27,4,'ge_dk',2,3); pl(p,M,oct_(82,140,11,-6,112),-31,1.2,'st_blk',.3,2)
    for i in range(6): x,z=-30+(i%3)*22,158-(i//3)*22; pl(p,M,rnd(sbox(x-9,z-9,x+9,z+9),1).difference(rnd(sbox(x-7.8,z-7.8,x+7.8,z+7.8),1)) if i!=2 else rnd(sbox(x-9,z-9,x+9,z+9),1),-32.2,.4,'st_scr',0); lbl(p,str(i+1),9,M@T(x,-32.7,z),'st_blk' if i==2 else 'st_scr')
    p.add(sweep([M@Vector((-42+i,-32.8,112+7*math.sin(i*.17)*math.exp(-((i-36)/26)**2))) for i in range(0,73,2)],.7,6),'st_scr'); [p.add(sweep([M@Vector((-42+i,-32.8,60+k*7+(9-k)*abs(math.sin(i*.09+k*.8))*.9)) for i in range(0,73,3)],.35,4),'st_scr') for k in range(5)]; lbl(p,'TENSION 42 N',6.5,M@T(-6,-32.6,180),'st_scr')
    for x,z,m in((66,186,'p_red'),(74,158,'ge_mid'),(74,136,'ge_mid')): p.add(rev([(0,0),(12,0),(12,4),(10.5,5),(9,3),(0,3)],32,.4),'ge_dk',M@T(x,-18,z)@U); p.add(cyl(8,2,8,28,1.2),m,M@T(x,-18,z)@U)
    pl(p,M,[(-70,6),(76,6),(88,18),(88,34),(-82,34),(-82,18)],-18,6,'ge_mid',1.5); [slot(p,M,-64+i*25,27-(i%2)*0-k*12,15,5,y=-24.6) for i in range(6) for k in(0,1)]
    for s,x in((-1,-150),(1,158)):
        for z in(52,172):
            p.add(clampring(26,34,22),'ge_dk',M@T(x,2,z)); p.add(beam((x-s*26,2,z),(s*96,2,z-(6 if z>100 else -6)),22,20,4),'ge_dk',M); p.add(bolt(5),'bolt',M@T(x-s*0,-32,z)@U); p.add(box(16,10,18,2),'ge_mid',M@T(x,-32,z))
        r=25; v=[(0,8),(r,8),(r+2,10),(r+2,18),(r,20),(r,206),(r+2,208),(r+2,216),(r,218),(17,218),(15,210),(0,210)]; p.add(rev(v,56,.6),'ge_rub',M@T(x,2,0)); [p.add(torus(r+.1,1.1,66+i*5.2,48,6),'ge_dk',M@T(x,2,0)) for i in range(18)]; p.add(rev([(0,0),(23,0),(26,4),(26,8),(0,8)],48,.5),'ge_pur',M@T(x,2,0)); p.add(rev([(0,0),(9,0),(9,4),(6,6),(5,10),(8,13),(8,17),(0,18)],28,.4),'ge_mid',M@T(x,-24,146)@U)
    for i,x in enumerate((-146,-106,-84)): knurl(p,M@T(x,2,218 if i==0 else 200),12-i,22,12,'ge_mid'); p.add(cyl(9,190,204,20,1),'ge_dk',M@T(x,2,0))
    p.add(box(12,14,8,2),'ge_pur',M@T(-118,-28,192)); Q=M@T(-54,2,222); p.add(box(30,30,30,4),'ge_dk',Q@T(0,0,12)); knurl(p,Q@T(0,0,27),8,9,12,'st_ss'); p.add(rev([(0,36),(6,36),(5,60),(3.2,66),(2.8,230),(0,232)],20,.3),'ge_rub',Q); p.add(sweep(smooth([Q@Vector(q) for q in((0,-4,38),(-26,-12,60),(-52,-14,44),(-58,-10,8),(-40,-6,-24))],8),2.6,8),'cable'); [cs(p,M,x,z,-18.5,3.6) for x,z in((-94,66),(-94,146),(88,76),(88,120),(-58,210),(56,212))]; p.add(sweep(smooth([M@Vector(q) for q in((40,16,4),(46,-6,-20),(90,-14,-40),(170,0,-40),(260,20,-8))],8),5,8),'cable'); lbl(p,'MC-2',9,M@T(76,-18.6,112),'logo_w')
def clampring(ri,ro,h): return ring(ri,ro,-h/2,h/2,40,1.5)
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg'}
def seg7(p,M,c,h,m='ge_dig'):
    w=h*.5; t=h*.085; P={'a':(0,h/2,0),'g':(0,0,0),'d':(0,-h/2,0),'b':(w/2,h/4,1),'c':(w/2,-h/4,1),'e':(-w/2,-h/4,1),'f':(-w/2,h/4,1)}
    for k in SEG[c]: x,z,v=P[k]; L=(h/2 if v else w)-t*.5; q=[(-L/2,0),(-L/2+t/2,t/2),(L/2-t/2,t/2),(L/2,0),(L/2-t/2,-t/2),(-L/2+t/2,-t/2)]; pl(p,M,[(x+(b if v else a),z+(a if v else b)) for a,b in q][::(-1 if v else 1)],0,1.2,m,0)
def growth_clock(coll,M,n='36',stand=0):
    """成長時計: 上=稼働ランプ、下=経過時間。軟らかい緩衝枠を締め帯で留める"""
    p=Part('Ge_growth_clock',coll); cells=[]
    for s in(1,-1): cells.append(Polygon([(-150,s*70),(-92,s*70),(-62,s*104),(62,s*104),(92,s*70),(150,s*70),(210,s*130),(210,s*300),(140,s*390),(-140,s*390),(-210,s*300),(-210,s*130)]))
    O=lambda P,a,k=14:rnd(P.buffer(a,join_style=1),k); al=unary_union([O(c,46,20) for c in cells]+[sbox(-120,-90,120,90)])
    for y,h,a,m in((0,26,0,'ge_mid'),(-26,8,-8,'ge_dk'),(-34,20,0,'ge_mid')): p.add(plate(rnd(al.buffer(a),12),fr(M,y),h,0,4,0),m)
    for q,c in enumerate(cells):
        for k in range(9):                                                 # ふくらんだ布の緩衝材
            t0,t1=k/9,(k+1)/9; f=lambda t:16*(1-math.sin(math.pi*t))**1.0; p.add(plate(O(c,46-f((t0+t1)/2),16).difference(O(c,3,8)),fr(M,-54-46*t0),46/9+.4,0,1.2,0),'ge_cloth')
        p.add(plate(O(c,8,8).difference(O(c,-14,6)),fr(M,-54),56,0,5,0),'ge_foam'); p.add(plate(O(c,-6,6),fr(M,-104),9,0,3,0),'ge_frost'); p.add(plate(O(c,-16,6),fr(M,-54),2,0,0,0),'ge_dk')
        s=1 if q==0 else -1; p.add(plate(O(c,-60,20),fr(M,-57),2,0,0,0),'ge_glow'); [p.add(box(a,b,d,4),'ge_dk',M@T(x,-76,s*z)) for a,b,d,x,z in((90,24,30,-120,150),(50,30,80,150,270),(120,20,24,40,340),(26,34,26,-150,300))]
        P=[k for k in O(c,-20,2).exterior.coords][::max(1,len(O(c,-20,2).exterior.coords)//14)]; [p.add(cyl(4,0,2.2,14,.4),'ge_dk',M@T(x,-113,z)@U) for x,z in P]
        for x,z,a in((-110,390,90),(110,390,90),(210,170,0),(210,290,0),(-210,170,180),(-210,290,180)):      # 締め帯の金具と帯
            J=M@T(x,0,s*z)@R(-(a*s),'Y'); pl(p,J,[(-34,-9),(-20,-13),(0,-8),(26,-17),(40,-17),(40,17),(26,17),(0,8),(-20,13),(-34,9)],-113,4,'ge_dk',1.2,2); [cs(p,J,u,0,-117,4) for u in(-24,)]
            if z!=290: p.add(sweep_flat([J@Vector(q_) for q_ in((34,-112,0),(48,-100,0),(56,-70,0),(56,-10,0),(50,4,0))],J.to_3x3()@Vector((0,0,1)),28,2.2),'ge_web'); p.add(box(12,20,36,3),'ge_dk',J@T(57,-44,0))
    for x in(-62,62): p.add(beam((x,-115,-108),(x,-115,108),9,5,2),'ge_dk',M); [p.add(torus(10,2.4,0,24,8),'st_ss',M@T(x,-117,z)@U) for z in(-18,0,18)]
    for s in(-1,1): p.add(sweep([M@Vector((s*226,-108,z)) for z in(-170,170)],2,8,.3),'st_ss'); [p.add(cyl(8,0,8,20,1),'ge_dk',M@T(s*226,-104,z)@U) for z in(-170,170)]; p.add(box(8,9,190,3),'ge_lamp',M@T(s*257,-44,-235))
    for i,c in enumerate(n): seg7(p,M@T(-52+i*104,-115,-250),c,150)
    lbl(p,'HOURS',17,M@T(96,-114.6,-345),'ge_dig'); logo(p,120,'ge_dig',lambda u,v,h:M@Vector((u,-114.2-h*.4,206+v)),0,1); lbl(p,'GROWTH CLOCK',15,M@T(0,-114.6,352),'ge_dig')
    if stand:
        for s in(-1,1): p.add(beam((s*120,22,-stand+20),(s*120,22,200),50,36,5),'st_al',M); p.add(beam((s*120,-240,-stand+22),(s*120,260,-stand+22),50,36,5),'st_al',M)
        p.add(beam((-120,22,-stand+300),(120,22,-stand+300),40,30,4),'st_al',M)
    p.done()
def sweep_flat(P,n,w,t):
    """帯: 経路 P に沿い、幅方向 n"""
    P=smooth(P,6); n=n.normalized(); v=[];k=len(P)
    for i,q in enumerate(P): d=(P[min(i+1,k-1)]-P[max(i-1,0)]).normalized(); o=d.cross(n); v+=[q+n*a*w/2+o*b*t/2 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    return v,[(4*i+a,4*i+(a+1)%4,4*i+4+(a+1)%4,4*i+4+a) for i in range(k-1) for a in range(4)]+[(3,2,1,0),tuple(4*(k-1)+a for a in range(4))]
def extinguisher(p,M,wall=1):
    """二酸化炭素消火器 (電気設備・可燃ガス用)。底=0"""
    r=72; p.add(rev([(0,0)]+[(r*math.sin(a),r*.75-r*.75*math.cos(a)) for a in np.linspace(.12,D90,14)]+[(r,370)]+[(r*math.cos(a)*.999+0,370+r*.55*math.sin(a)) for a in np.linspace(.1,1.25,10)]+[(20,440),(0,440)],72,0),F,M); p.add(rev([(r*math.sin(a)+.8,r*.75-r*.75*math.cos(a)-.3) for a in np.linspace(.12,1.25,12)]+[(r*.6,20),(r*.12,6)],64,0),'ge_dk',M)
    for a in(90,-90): Q=M@R(a); p.add(box(26,7,330,3),'ge_mid',Q@T(0,-r-1,215)); [p.add(bolt(6),'bolt',Q@T(0,-r-4,z)@U) for z in(70,215,360)]
    mp=lambda u,v,h:M@Vector(((r+.4+h)*math.sin(u/r),-(r+.4+h)*math.cos(u/r),v)); tx=lambda s,h,x,z,m='pr_ink':text(p,s,h,m,mp=lambda u,v,k:mp(x+u,z+v,k*.3))
    p.add(plate(sbox(-66,92,66,268).difference(sbox(-63,95,63,265)),mp,.5,0,0,8),'pr_ink'); p.add(plate(sbox(-66,176,66,178),mp,.5,0,0,8),'pr_ink'); tx('CO2',44,0,322); tx('FIRE EXTINGUISHER',11,0,290); tx('5 KG',11,0,278); [tx(s,9,14,z) for s,z in(('PULL RING',250),('AIM AT BASE',222),('SQUEEZE',194))]
    for i in range(3): z=250-i*28; p.add(plate(rnd(sbox(-60,z-11,-38,z+11),2),mp,.5,0,0,8),'pr_ink'); p.add(plate([Polygon([(-55,z-5),(-43,z-5),(-49,z+6)]),Polygon([(-56,z-2),(-46,z-2),(-46,z-6),(-40,z),(-46,z+6),(-46,z+2),(-56,z+2)]),Point(-49,z).buffer(6)][i],mp,.8,0,0,8),'logo_w')
    for i,c in enumerate('BC'): x=-34+i*68; p.add(plate(rnd(sbox(x-18,130,x+18,166),2),mp,.5,0,0,8),'pr_ink'); text(p,c,24,'logo_w',mp=lambda u,v,k:mp(x+u,148+v,.7+k*.3))
    tx('KEEP CLEAR OF ICP INLET',7,0,112)
    p.add(cyl(26,430,452,32,2),'st_ss',M); pl(p,M,[(-52,448),(50,448),(62,462),(62,486),(40,502),(-30,502),(-52,484)],22,44,'ge_mid',4,4); p.add(cyl(13,-30,30,24,1.5),'st_ss',M@T(48,0,474)@U); p.add(cyl(9,-34,34,20,1),'bolt',M@T(-6,0,488)@U)
    for z0,z1,m in((496,500,'ge_mid'),(516,546,F)): p.add(beam((20,0,z0),(150,0,z1-30),32,12,5),m,M); 
    p.add(rev([(0,0),(17,0),(20,4),(20,16),(0,16)],32,.5),K,M@T(-6,-22,470)@U); p.add(cyl(14,16,17,24,0),'st_w',M@T(-6,-22,470)@U); p.add(box(1.4,1,11,0),'p_red',M@T(-3,-39.5,474)@R(28,'Y'))
    a=M@Vector((36,-30,492)); p.add(sweep([M@Vector((36,30,492)),a]+[M@Vector((36+30*math.sin(t)*.9,-58+28*math.cos(t),492-6*t)) for t in np.linspace(0,6.1,30)],4.6,12),'ge_pur')        # 安全環
    p.add(sweep(smooth([M@Vector(q) for q in((-44,0,476),(-92,0,500),(-124,-6,440),(-122,-14,300),(-112,-20,190))],10),15,18,1.2),'ge_rub'); Q=M@T(-112,-20,196)@R(176,'X'); p.add(rev([(0,-6),(17,-6),(19,20),(24,60),(34,130),(31,130),(21,60),(0,40)],36,.6),'ge_dk',Q); p.add(box(44,30,16,4),'ge_mid',M@T(-94,-10,210))
    if wall: p.add(box(120,10,520,5),K,M@T(0,r+16,250)); [p.add(beam((s*78,-20,z),(s*78,r+14,z),20,8,2),K,M) for s in(-1,1) for z in(110,)]; p.add(ring(r+2,r+7,330,352,64,.8),'ge_pur',M); p.add(box(70,20,20,3),K,M@T(0,r+8,341)); p.add(rev([(0,-8),(80,-8),(84,0),(84,10),(0,10)],64,1),K,M@T(0,0,-6))
def cell(p,M,num=1):
    """非常電源の交換セル: 取っ手は背骨、口金は下"""
    r=54; p.add(rev([(0,0),(40,0),(44,6),(44,14),(66,18),(68,24),(68,32),(60,38),(0,38)],64,.8),'ge_dk',M); [p.add(box(9,2,6,0),'logo_w',M@R(i*15)@T(0,-68,28)@R(35,'Y')) for i in range(24) if i not in(5,6,7)]
    p.add(rev([(0,36),(r-6,36),(r-2,42),(r-2,60),(r,64),(r,184),(r-3,190),(0,190)],72,.8),'ge_lil',M); [p.add(box(20,3,7,2),'st_blk',M@R(a)@T(0,-r+1.4,52)) for a in range(0,360,45)]
    P=[((r+6 if k%8<5 else r-4)*math.cos(2*math.pi*k/64),(r+6 if k%8<5 else r-4)*math.sin(2*math.pi*k/64)) for k in range(64)]; q=lambda s:[(x*s,y*s) for x,y in P]; p.add(loft([(186,q(.94)),(192,P),(226,P),(238,q(.92))]),'ge_dk',M); cap_plain(p,M@T(0,0,236),42)
    [(p.add(cyl(13,232,242,28,1),'ge_mid',M@T(x,y,0)),p.add(ring(8,11,242,243,28,0),'st_scr' if x<0 else 'p_red',M@T(x,y,0)),p.add(cyl(6,240,244,20,.6),'st_ss',M@T(x,y,0))) for x,y in((-24,-32),(26,-30))]
    pl(p,M,[(r+14,40),(r+34,40),(r+34,250),(r-6,282),(-20,282),(-20,262),(r+10,214),(r+10,60)],15,30,'ge_mid',4,3); p.add(box(3,14,60,1),'ge_pur',M@T(r+34.5,0,84))
    p.add(sweep(fillet([M@Vector(q_) for q_ in((r+30,-12,236),(r+66,-12,236),(r+66,-12,120),(r+66,12,120),(r+66,12,236),(r+30,12,236))],14),4,12),'st_ss')
    mp=lambda u,v,h:M@Vector(((r+.3+h)*math.sin(u/r),-(r+.3+h)*math.cos(u/r),v)); tx=lambda s,h,x,z,m='pr_ink':text(p,s,h,m,mp=lambda u,v,k:mp(x+u,z+v,k*.3)); logo(p,78,'pr_ink',lambda u,v,h:mp(u,142+v,h*.4),0,1); tx('POWER CELL 48V',9,0,84); tx(f'NO {num:02d}  ESD SAFE',7,0,72); p.add(plate(sbox(-52,92,52,94),mp,.4,0,0,6),'pr_ink')
def cell_rack(p,M,nx=4,nz=2):
    w=nx*180+40; h=nz*380+130; p.add(box(w,20,h,4),K,M@T(0,-10,h/2+300)); [p.add(box(16,300,h,4),'st_w',M@T(s*w/2,-150,h/2+300)) for s in(-1,1)]; p.add(box(w,300,24,3),'st_w',M@T(0,-150,h+300)); k=1
    for j in range(nz):
        z=330+j*380; p.add(box(w-16,290,22,3),'st_w',M@T(0,-150,z)); p.add(box(w-20,6,40,2),K,M@T(0,-298,z)); 
        for i in range(nx):
            x=(i-(nx-1)/2)*180-12; p.add(ring(70,78,11,22,48,1),K,M@T(x,-150,z)); 
            if (i,j)!=(2,1):
                import vial; vial.cartridge(p,M@T(x,-150,z+30)@R(-90,'X')@R(180,'Z'),.9 if (i+j)%3 else 0,k+1)
            p.add(cyl(5,0,2,16,0),'st_scr' if (i,j)!=(2,1) else 'p_red',M@T(x,-301,z)@U); k+=1
    [p.add(box(40,250,300,3),K,M@T(s*(w/2-30),-140,150)) for s in(-1,1)]; lbl(p,'VC-1 CARTRIDGE STORE   16 x 600 kWh',26,M@T(0,-301,h+250)); p.add(box(w-20,4,54,2),'st_w',M@T(0,-298,h+250))
def crawler(coll,M,name='Ge_wall_crawler'):
    """壁面・ダクトの点検機: 4つの吸着足と走行ベルト。半透明の覆い8枚"""
    p=Part(name,coll); W=250; p.add(plate(rnd(Polygon([(-200,-120),(-150,-215),(150,-215),(200,-120),(200,120),(150,215),(-150,215),(-200,120)]),16),fr(M,-14),16,0,3,0),'st_al')
    for a in(45,135,225,315):
        Q=M@R(a,'Y'); pl(p,Q,[(20,-26),(120,-26),(150,-34),(236,-34),(236,34),(150,34),(120,26),(20,26)],-32,26,'ge_pur',4,5); [cs(p,Q,x,z,-58,7) for x,z in((60,0),(118,0))]; [(p.add(cyl(13,0,26,28,1.5),'ge_pur',Q@T(196,-50,z)@U),p.add(cyl(7,26,27,20,0),'st_w',Q@T(196,-50,z)@U)) for z in(-52,52)]
        # 足: 波形の滑り止めが付いた柔らかい半球
        n=26; v=[];f=[]; m=34
        for i in range(n+1):
            t=i/n; 
            for k in range(m+1): b=-math.pi*.40+math.pi*.80*k/m; ph=t*D90; rr_=1+.035*math.sin(b*42+2.2*math.sin(ph*3)); X=228+92*math.sin(ph)*math.cos(b)*rr_; Z=108*math.sin(b)*(.55+.45*math.sin(ph))*rr_; Y=-6-92*math.cos(ph)*(.75+.25*math.cos(b))*rr_; v.append(Q@Vector((X-26*math.cos(ph),Y,Z)))
        w=m+1; f=[(i*w+k,i*w+k+1,(i+1)*w+k+1,(i+1)*w+k) for i in range(n) for k in range(m)]; o=len(v); c=Q@Vector((205,-6,0)); v.append(c); f+=[(i*w,(i+1)*w,o) for i in range(n)]+[((i+1)*w+m,i*w+m,o) for i in range(n)]+[(n*w+k+1,n*w+k,o) for k in range(m)]+[(k,k+1,o) for k in range(m)]; p.add((v,f),'ge_rub'); p.add(cyl(70,2,12,36,2),'ge_dk',Q@T(262,-0,0)@U)
    p.add(rev([(0,0),(52,0),(52,40),(44,50),(0,50)],48,2),'ge_pur',M@T(0,-30,0)@U); cap_latch(p,M@T(0,-80,0)@U,36)
    r_=np.random.default_rng(3)
    for i,(x,z) in enumerate(((-150,40),(-150,-50),(150,50),(150,-40),(-50,160),(60,160),(-60,-160),(50,-160))): p.add(cyl(18,0,34,28,2),'st_al',M@T(x,-32,z)@U) if i%2 else p.add(box(46,30,38,3),'ge_mid',M@T(x,-46,z)); p.add(box(60,3,54,1),'st_g',M@T(x*1.02,-33,z)); p.add(sweep(smooth([M@Vector(q) for q in((x,-46,z),(x*.8+r_.uniform(-10,10),-56,z*.7),(x*.35,-50,z*.35))],6),2.4,6),'cable')
    for i in range(8):                                                       # 覆い: 中央から放射状に割る
        a0,a1=45*i+2.2,45*i+42.8; P=[]
        c0,c1=(math.radians(a0),math.radians(a1)); E=lambda a:min(212/max(abs(math.sin(a)),1e-6),212/max(abs(math.cos(a)),1e-6),246)
        P=[(64*math.cos(c0),64*math.sin(c0))]+[(E(a)*math.cos(a),E(a)*math.sin(a)) for a in np.linspace(c0,c1,7)]+[(64*math.cos(c1),64*math.sin(c1))]; C=rnd(Polygon(P).buffer(-1.5),7); p.add(plate(C,fr(M,-84),6,0,2.5,0),'ge_frost'); p.add(plate(C.difference(C.buffer(-4)),fr(M,-60),24,0,0,0),'ge_frost'); am=(c0+c1)/2; [cs(p,M,d*math.cos(am+q),d*math.sin(am+q),-90,5) for d,q in((86,0),(190,.18),(190,-.18))]
    for s in(-1,1): p.add(sweep(coilp_(M@Vector((-120,-20,s*224)),M@Vector((120,-20,s*224)),7,20),1.4,6),'st_ss'); p.add(box(6,14,250,2),'ge_glow',M@T(s*96,-66,0)) if 0 else p.add(box(5,8,170,1),'ge_glow',M@T(s*150,-70,0)); p.add(cyl(40,0,20,40,3),'ge_dk',M@T(0,-34,s*214)@R(0 if s>0 else 180,'X'))
    lbl(p,'WC-8',18,M@T(-120,-91.5,-26),'ge_dk'); p.done()
def coilp_(a,b,r,n): d=b-a; Q=frame(d,0,a); L=d.length; return [Q@Vector((r*math.cos(t),r*math.sin(t),L*t/(2*math.pi*n))) for t in np.linspace(0,2*math.pi*n,n*10)]
def install(cP,X0,X1,Y0,Y1,H0):
    gmats(); f=(kit.FONT,kit.FONT_LOGO); kit.FONT=kit.FONT_LOGO=kit.font(); W=R(90); E=R(-90); S_=R(180)          # 西の壁=+X向き, 東の壁=-X向き, 南の壁=+Y向き
    p=Part('Ge_detectors',cP); det_dock(p,T(X0+2,-1500,1020)@W); p.done()
    p=Part('Ge_hoist_pendant',cP); Q=T(1450,-1050,1080)@R(-12); pendant(p,Q); pend_cable(p,Q,3400); p.done()
    p=Part('Ge_teleop',cP); Q=T(4150+250+745,-5500+150-215,932)@R(-20)@R(-58,'X'); teleop(p,Q); p.add(box(200,16,150,4),'st_al',Q@T(0,34,110)); p.add(beam((0,46,150),(0,98,124),40,14,3),'st_al',Q); p.done()
    growth_clock(cP,T(1850,Y0+14,1930)@S_); growth_clock(cP,T(-2450,-2300,1180)@R(-14),'36',1180)
    p=Part('Ge_extinguishers',cP); [extinguisher(p,Q) for Q in(T(-2100,Y0+108,1000)@S_,T(X1-108,-2740,620)@E,T(3080,Y0+108,1000)@S_)]; p.done()
    p=Part('Ge_power_cells',cP); cell_rack(p,T(-2860,Y1-22,0)); p.done(); crawler(cP,T(-3000,Y0+2,2950)@S_@R(18,'Y')); crawler(cP,T(4900,Y0+2,3050)@S_@R(-31,'Y'),'Ge_wall_crawler_2'); kit.FONT,kit.FONT_LOGO=f
def studio(build,A):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; kit.FONT=kit.FONT_LOGO=kit.font()
    for n,c,m,r in(('dark','#23262c',.9,.38),('gun','#4b515b',1,.3),('steel_b','#8d939d',1,.25),('bolt','#a5a9b1',1,.28),('h_dark','#1b1d20',0,.5)): mat(n,c,m,r)
    mat('cable','#101113',0,.45,'rubber'); mat('accent',LOGO['color'],0,.3,'alu'); mat('logo_w','#e4e4e6',0,.5,'none'); mat('logo_p',LOGO['color'],0,.35,'none'); mat('p_red','#8f1d18',0,.35); mat('estop','#8f1d18',0,.35); mat('tbl','#6f7072',0,.6,'none'); c=bpy.data.collections.new('c'); sc.collection.children.link(c); build(c); p=Part('t',c); p.add(box(20000,20000,10,0),'tbl',T(0,0,-5)); p.done()
    w=bpy.data.worlds.new('w'); sc.world=w; w.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.23,1); V=[float(q) for q in A[5].split(',')]; tg=Vector(V[3:6]); k=(Vector(V[:3])-tg).length
    for d,e,s in(((-.7,-.6,.9),26,.6),((.95,-.35,.5),10,.4),((.2,.8,.9),26,.8)): l=bpy.data.lights.new('a','AREA'); l.energy=e*k*k; l.size=s*k; a=bpy.data.objects.new('a',l); a.location=tg+Vector(d)*k; a.rotation_euler=(tg-a.location).to_track_quat('-Z','Y').to_euler(); c.objects.link(a)
    cam=bpy.data.cameras.new('c'); cam.lens=V[6]; cam.clip_start=.01; co=bpy.data.objects.new('c',cam); co.location=V[:3]; co.rotation_euler=(tg-co.location).to_track_quat('-Z','Y').to_euler(); c.objects.link(co); sc.camera=co
    r=sc.render; r.engine='CYCLES'; r.threads_mode='FIXED'; r.threads=2; r.resolution_x,r.resolution_y=int(A[2]),int(A[3]); sc.cycles.samples=int(A[4]); sc.cycles.use_denoising=True; sc.cycles.transparent_max_bounces=16; sc.view_settings.view_transform='AgX'; r.filepath=A[1]; bpy.ops.render.render(write_still=True)
def show(c):
    gmats(); p=Part('a',c); detector(p,T(-900,0,26)); detector(p,T(-740,0,26)@R(180)); pendant(p,T(-420,0,30)); teleop(p,T(60,0,34)); extinguisher(p,T(420,0,14),0); cell(p,T(700,0,0)); p.done(); crawler(c,T(1100,0,330)); growth_clock(c,T(1750,0,450))
if __name__=='__main__': import sys; studio(show,sys.argv)
