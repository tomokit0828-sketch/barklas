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
def dunk(name,coll,M,side=0,g=0.,glow=0.,fur=0,l0=.01,l1=.03,seed=1,rad=.0004):
    """M: 靴底の中心を原点、つま先 +X とした置き方 [m]"""
    if not _m:
        for i,o in enumerate(sorted(_load('DUNK',('shoe_retopo_laces','shoe_retopo_laces.001')),key=lambda o:o.name)):
            W=o.matrix_world if o.matrix_world!=Matrix() else o.matrix_basis; me=o.data; me.transform(o.matrix_basis); lo=[min(v.co[j] for v in me.vertices) for j in range(3)]; hi=[max(v.co[j] for v in me.vertices) for j in range(3)]; me.transform(Matrix.Scale(SC,4)@Matrix.Translation((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2]))); _m[i]=me
    me=_m[side].copy(); [me.materials.__setitem__(i,_level(m,g,glow)) for i,m in enumerate(list(me.materials))]; o=bpy.data.objects.new(name,me); coll.objects.link(o); o.matrix_world=M; f=None
    if fur: f=hair(name+'_fiber',coll,o,fur,l0,l1,seed,rad)
    return o,f
def hair(name,coll,o,n,l0,l1,seed,rad):
    """甲の表面から生えた炭素繊維。重力で垂れ、床で止まる"""
    r=random.Random(seed); me=o.data; P=[p for p in me.polygons if p.center.z>.022]; w=[p.area for p in P]; V=[]; F=[]; K=6; R3=o.matrix_world.to_3x3(); z0=o.matrix_world.translation.z
    for p in r.choices(P,w,k=n):
        a,b,c=[me.vertices[i].co for i in p.vertices[:3]]; u,v=sorted((r.random(),r.random())); q=o.matrix_world@(a*u+b*(v-u)+c*(1-v)); d=(R3@p.normal).normalized(); d=(d+Vector([r.gauss(0,.45) for _ in range(3)])).normalized(); L=r.uniform(l0,l1)*(1 if r.random()<.93 else 1.9); Q=[]
        for i in range(K): Q.append(q.copy()); d=(d+Vector((r.gauss(0,.16),r.gauss(0,.16),-.32-L*4))).normalized(); q=q+d*L/(K-1); q.z=max(q.z,z0+.001)
        for i,x in enumerate(Q):
            t=(Q[min(i+1,K-1)]-Q[max(i-1,0)]).normalized(); s=t.cross(Vector((.13,.21,.97))).normalized(); y=t.cross(s); k=rad*(1-.6*i/(K-1)); b0=len(V)
            for j in range(3): e=2*math.pi*j/3; V.append(x+s*k*math.cos(e)+y*k*math.sin(e))
            if i: F+=[(b0-3+j,b0-3+(j+1)%3,b0+(j+1)%3,b0+j) for j in range(3)]
    m=bpy.data.meshes.new(name); m.from_pydata(V,[],F); m.shade_smooth(); m.materials.append(bpy.data.materials['cf']); h=bpy.data.objects.new(name,m); coll.objects.link(h); return h
def install(coll,X0=-4.2):
    """装置の台・棚の靴型を Dunk に置き換える。戻り値: 台の上の靴(と繊維)"""
    for n in ('Growth_stage_last','Shelf_lasts'): bpy.data.objects[n].hide_render=True; bpy.data.objects[n].hide_viewport=True
    st=dunk('Dunk_on_stage',coll,Matrix.Translation((0,0,1.302))@Matrix.Rotation(math.radians(-62),4,'Z'),0,.8,2.2,2600,.012,.045,3); r=random.Random(9)
    for i,z in enumerate((.16,.58,1.0,1.42)):
        for j in range(8):
            if i==3 and j>4: continue
            g=(i*8+j)%5!=2 and i<3; k=(2-i)/2; dunk(f'Dunk_{i}{j}',coll,Matrix.Translation((X0+.33+r.uniform(-.015,.015),-6.15-.79+.226*j,z+.013))@Matrix.Rotation(math.radians(r.uniform(-6,6)),4,'Z'),j%2,(.45+.5*k+r.uniform(-.06,.04)) if g else 0,(.9 if g else 0),int(500+1300*k) if g else 0,.006,.018+.05*k,i*8+j)
    return st
def vial(coll,M):
    v=_load('VIAL',('skin_vial_LP_angel',))[0]; coll.objects.link(v); v.rotation_mode='QUATERNION'; me=v.data; me.transform(Matrix.Scale(SC,4)@Matrix.Translation((0,.077,-.338))@v.matrix_basis); v.matrix_world=M; return v
