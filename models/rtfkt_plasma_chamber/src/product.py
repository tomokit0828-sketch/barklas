"""製品 (RTFKT × Nike Dunk) とスキンバイアル。利用者提供の .blend を環境変数 DUNK / VIAL から読む。
第三者の素材なのでリポジトリには含めない。無いときは process.py の汎用の靴型のまま。"""
import os,math,random,bpy
from mathutils import Vector,Matrix
from kit import MATS,LOGO
SC=.5      # 元データは全長 0.62m → 実寸 0.31m
_m={}; _k={}; PURPLE=tuple((int(LOGO['color'].lstrip('#')[i:i+2],16)/255)**2.2 for i in(0,2,4))+(1,)
def _load(env,names):
    with bpy.data.libraries.load(os.environ[env],link=False) as (a,b): b.objects=[n for n in a.objects if n in names]
    return b.objects
def has(): return bool(os.environ.get('DUNK'))
def _level(m,g,glow):
    """成長の段階 g=0..1: 表面を黒い繊維層が斑に覆う。glow=スウッシュの発光"""
    key=(m.name,g,glow)
    if key in _k: return _k[key]
    c=m.copy(); nt=c.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); L=nt.links.new; emi=b.inputs['Emission Strength'] if b.inputs['Emission Color'].links else None
    if emi is not None:      # 発光テクスチャは白い革にも値があるので、彩度のある所(スウッシュ)だけ光らせる
        emi.default_value=glow; e=b.inputs['Emission Color']; s=e.links[0].from_socket; hs=nt.nodes.new('ShaderNodeSeparateColor'); hs.mode='HSV'; L(s,hs.inputs[0]); r_=nt.nodes.new('ShaderNodeMapRange'); r_.inputs[1].default_value=.35; r_.inputs[2].default_value=.60; L(hs.outputs[1],r_.inputs[0]); mu=nt.nodes.new('ShaderNodeMix'); mu.data_type='RGBA'; mu.inputs[6].default_value=(0,0,0,1); L(r_.outputs[0],mu.inputs[0]); mu.inputs[7].default_value=PURPLE; L(mu.outputs[2],e)
    if b.inputs['Base Color'].links:      # 配色: 白・灰・黒 + 紫だけ。彩度のある所(元は水色のスウッシュ)をロゴの紫に置き換える
        bc=b.inputs['Base Color']; s=bc.links[0].from_socket; h2=nt.nodes.new('ShaderNodeSeparateColor'); h2.mode='HSV'; L(s,h2.inputs[0]); r2=nt.nodes.new('ShaderNodeMapRange'); r2.inputs[1].default_value=.30; r2.inputs[2].default_value=.55; L(h2.outputs[1],r2.inputs[0]); hv=nt.nodes.new('ShaderNodeHueSaturation'); hv.inputs['Saturation'].default_value=0; L(s,hv.inputs['Color']); m2=nt.nodes.new('ShaderNodeMix'); m2.data_type='RGBA'; L(r2.outputs[0],m2.inputs[0]); L(hv.outputs[0],m2.inputs[6]); m2.inputs[7].default_value=PURPLE; L(m2.outputs[2],bc)
    if g>0:
        n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=9; n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.72; tc=nt.nodes.new('ShaderNodeTexCoord'); L(tc.outputs['Object'],n.inputs['Vector']); r=nt.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value=.80-.62*g; r.inputs[2].default_value=.86-.62*g; r.inputs[3].default_value=0; r.inputs[4].default_value=1; L(n.outputs[0],r.inputs[0])
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; s=b.inputs['Base Color'].links[0].from_socket; L(r.outputs[0],mx.inputs[0]); L(s,mx.inputs[6]); mx.inputs[7].default_value=(.004,.004,.005,1); L(mx.outputs[2],b.inputs['Base Color'])
    _k[key]=c; return c
# ラックの靴は「別々の材質を試した跡」。配色は白・灰・黒・紫と金属だけに留める。
#        名前            基礎色                      金属 粗さ 上塗り 上塗りの粗さ 混ぜ率
TRIAL=[('つや消しの黒', (.010,.010,.012,1),          0.00,.70, 0.00,.00,.92),
       ('炭素織りの艶', (.022,.022,.026,1),          0.30,.10, 1.00,.05,.90),
       ('鏡面のクローム',(.62,.63,.66,1),            1.00,.06, 0.00,.00,.95),
       ('陽極酸化の紫', (.12,.07,.55,1),             0.90,.18, 0.00,.00,.90),
       ('半つやの灰',   (.17,.17,.18,1),             0.00,.40, 0.00,.00,.80),
       ('梨地の金属',   (.34,.34,.36,1),             1.00,.50, 0.00,.00,.90),
       ('真珠の白',     (.82,.82,.84,1),             0.10,.22, 1.00,.08,.60),
       ('つや消しの白', (.76,.76,.77,1),             0.00,.85, 0.00,.00,.70)]
def _trial(m,ti,glow):
    """一足ぶんの材質。成長の斑は使わず、仕上げごと差し替える"""
    key=(m.name,'t',ti,glow)
    if key in _k: return _k[key]
    c=_level(m,0.,glow); c=c.copy(); nt=c.node_tree
    b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if b is None: _k[key]=c; return c
    nm,col,met,rough,coat,coat_r,f=TRIAL[ti%len(TRIAL)]
    bc=b.inputs['Base Color']
    if bc.links:
        up=bc.links[0].from_socket
        mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[0].default_value=f
        nt.links.new(up,mx.inputs[6]); mx.inputs[7].default_value=col
        nt.links.new(mx.outputs[2],bc)
    else: bc.default_value=col
    for k,v in (('Metallic',met),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',coat_r)):
        if k in b.inputs and not b.inputs[k].links: b.inputs[k].default_value=v
    _k[key]=c; return c
def dunk(name,coll,M,side=0,g=0.,glow=0.,fur=0,l0=.01,l1=.03,seed=1,rad=.0004,trial=None):
    """M: 靴底の中心を原点、つま先 +X とした置き方 [m]"""
    if not _m:
        for i,o in enumerate(sorted(_load('DUNK',('shoe_retopo_laces','shoe_retopo_laces.001')),key=lambda o:o.name)):
            W=o.matrix_world if o.matrix_world!=Matrix() else o.matrix_basis; me=o.data; me.transform(o.matrix_basis); lo=[min(v.co[j] for v in me.vertices) for j in range(3)]; hi=[max(v.co[j] for v in me.vertices) for j in range(3)]; me.transform(Matrix.Scale(SC,4)@Matrix.Translation((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2]))); _m[i]=me
    me=_m[side].copy(); [me.materials.__setitem__(i,(_trial(m,trial,glow) if trial is not None else _level(m,g,glow))) for i,m in enumerate(list(me.materials))]; o=bpy.data.objects.new(name,me); coll.objects.link(o); o.matrix_world=M; f=None
    if fur: f=hair(name+'_fiber',coll,o,fur,l0,l1,seed,rad)
    return o,f
def hair(name,coll,o,n,l0,l1,seed,rad):
    """甲の表面から生えた炭素繊維。細い毛が数本ずつ寄り集まり、縮れながら重力で垂れ、床で止まる"""
    import numpy as np
    r=random.Random(seed); me=o.data; F=[p for p in me.polygons if p.center.z>.022]; w=[p.area for p in F]; K=9; P=[]; R3=o.matrix_world.to_3x3(); z0=o.matrix_world.translation.z; tuft=7
    for p in r.choices(F,w,k=n*3//tuft):
        a,b,c=[me.vertices[i].co for i in p.vertices[:3]]; u,v=sorted((r.random(),r.random())); q0=o.matrix_world@(a*u+b*(v-u)+c*(1-v)); nr=(R3@p.normal).normalized(); d0=(nr*.8+Vector([r.gauss(0,.55) for _ in range(3)])).normalized(); L0=r.uniform(l0,l1)*(1 if r.random()<.92 else 1.8); ax=Vector([r.gauss(0,1) for _ in range(3)]).normalized(); cu=r.gauss(0,.35)
        for _ in range(tuft):
            q=q0+Vector([r.gauss(0,.0014) for _ in range(3)]); d=(d0+Vector([r.gauss(0,.16) for _ in range(3)])).normalized(); L=L0*r.uniform(.45,1.1); S_=[]
            for i in range(K): S_.append((q.x,q.y,max(q.z,z0+.0006))); d=(d+ax.cross(d)*cu+Vector((r.gauss(0,.13),r.gauss(0,.13),-.14-L*2.6))).normalized(); q=q+d*L/(K-1)
            P.append(S_)
    P=np.array(P,'f4'); c=bpy.data.hair_curves.new(name); c.add_curves([K]*len(P)); c.set_types(type='CATMULL_ROM'); c.position_data.foreach_set('vector',P.ravel()); q=np.random.default_rng(seed); c.points.foreach_set('radius',(rad*.45*q.lognormal(0,.3,(len(P),1))*np.clip((1-np.linspace(0,1,K)[None])*3,.15,1)).astype('f4').ravel()); c.materials.append(bpy.data.materials.get('fiber') or bpy.data.materials['cf']); h=bpy.data.objects.new(name,c); coll.objects.link(h); return h
def install(coll,X0=-4.2):
    """装置の台・棚の靴型を Dunk に置き換える。戻り値: 台の上の靴(と繊維)"""
    for n in ('Growth_stage_last','Shelf_lasts'): bpy.data.objects[n].hide_render=True; bpy.data.objects[n].hide_viewport=True
    # 毛として生やした繊維は見た目が気味悪いので出さない (fur=0)。成長の斑は材質側に残す
    st=dunk('Dunk_on_stage',coll,Matrix.Translation((0,0,1.302))@Matrix.Rotation(math.radians(-62),4,'Z'),0,.8,2.2,0,.012,.045,3); r=random.Random(9)
    for i,z in enumerate((.16,.58,1.0,1.42)):
        for j in range(8):
            if i==3 and j>4: continue
            n=i*8+j; k=(2-i)/2
            dunk(f'Dunk_{i}{j}',coll,Matrix.Translation((X0+.33+r.uniform(-.015,.015),-6.99-.79+.226*j,z+.013))@Matrix.Rotation(math.radians(r.uniform(-6,6)),4,'Z'),j%2,0,.9 if i<3 else 0,0,.006,.018+.05*k,n,trial=(n*3+i)%len(TRIAL))
    return st
def vial(coll,M):
    v=_load('VIAL',('skin_vial_LP_angel',))[0]; coll.objects.link(v); v.rotation_mode='QUATERNION'; me=v.data; me.transform(Matrix.Scale(SC,4)@Matrix.Translation((0,.077,-.338))@v.matrix_basis); v.matrix_world=M; return v
