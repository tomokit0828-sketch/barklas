"""稼働実験シーン。 experiment.py cut|full|open  CAMERA|save  out  [w h samples frame0 step last]"""
import bpy,bmesh,sys,os,math,random
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from mathutils import Vector,Matrix
import kit; from kit import *; from scene import look
a=sys.argv[1:]+['']*9; EV=float(os.environ.get('EV','1.0')); CUT=a[0]=='cut'; OPEN=a[0]=='open'
bpy.ops.wm.open_mainfile(filepath=H+'/../rtfkt_plasma_chamber.blend'); sc=bpy.context.scene; sc.frame_set(1)
for o in list(sc.objects):
    if o.animation_data and not OPEN: o.animation_data_clear()
    if o.users_collection[0].name=='90_STUDIO' or o.name in('Core_plasma','ICP_glow'): bpy.data.objects.remove(o)
if not OPEN: bpy.data.objects['LIFT_ctrl'].location.z=0
ZC=1350; C=Vector((0,0,ZC)); PL=math.degrees(math.atan(.5))
def coll(n): c=bpy.data.collections.new(n); sc.collection.children.link(c); return c
cE=coll('07_EXPERIMENT_plasma'); cP=coll('91_LAB_room')

# ---- カットモデル: 容器のみ x=0 で切断 ----
mat('cutface','#77787b',0,.55)
if CUT:
    keep=('ICP_','Guard_cage','Cage_name','Sample_stage')
    for o in list(sc.objects):
        if o.type!='MESH' or o.users_collection[0].name[:2] not in('01','02') or o.name.startswith(keep): continue
        me=o.data.copy(); me.transform(o.matrix_world); o.parent=None; o.matrix_world=Matrix(); o.data=me; me.materials.append(MATS['cutface'][0]); k=len(me.materials)-1
        bm=bmesh.new(); bm.from_mesh(me); g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(.0013,0,0),plane_no=(1,0,0),clear_outer=True)
        cut={e for e in g['geom_cut'] if isinstance(e,bmesh.types.BMEdge)}; seen=set(); G=[]
        for s in list(cut):
            if s in seen: continue
            st=[s.verts[0]]; vs={s.verts[0]}; grp=set()
            while st:
                for e in st.pop().link_edges:
                    if e in cut: grp.add(e)
                    for w in e.verts:
                        if w not in vs: vs.add(w); st.append(w)
            seen|=grp; G.append(list(grp))
        for ed in G:
            for f in bmesh.ops.triangle_fill(bm,use_beauty=True,use_dissolve=False,edges=ed,normal=(1,0,0))['geom']:
                if isinstance(f,bmesh.types.BMFace): f.material_index=k; f.smooth=False
        n=len(bm.faces); bm.to_mesh(me); bm.free()
        if not n: bpy.data.objects.remove(o)

# ---- プラズマ: ガウス分布の発光ボリューム ----
VIO=(.40,.20,1,1)
def vol(name,s0,s1,zlen,peak,keys,sphere=False,flick=.06):
    m=bpy.data.materials.new(name); nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
    def M(op,x,y=None):
        q=N('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((x,y)):
            if v is None: continue
            if isinstance(v,(int,float)): q.inputs[i].default_value=v
            else: L(v,q.inputs[i])
        return q.outputs[0]
    tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sp.inputs[0]); x,y,z=sp.outputs
    r2=M('ADD',M('MULTIPLY',x,x),M('MULTIPLY',y,y))
    if sphere: r2=M('ADD',r2,M('MULTIPLY',M('MULTIPLY',z,z),1.7)); sig=s0
    else: sig=M('ADD',M('MULTIPLY',z,(s1-s0)/zlen),s0)
    g=M('EXPONENT',M('MULTIPLY',M('DIVIDE',r2,M('MULTIPLY',sig,sig)),-.5))
    if not sphere: g=M('MULTIPLY',g,M('MULTIPLY',M('DIVIDE',s0,sig),1.0))
    no=N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=14; mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,1,.18 if not sphere else 1); L(tc.outputs['Object'],mp.inputs[0]); L(mp.outputs[0],no.inputs['Vector'])
    g=M('MULTIPLY',g,M('ADD',M('MULTIPLY',no.outputs[0],.9),.55))
    val=N('ShaderNodeValue'); em=N('ShaderNodeEmission'); em.inputs[0].default_value=VIO; L(M('MULTIPLY',g,val.outputs[0]),em.inputs[1]); out=N('ShaderNodeOutputMaterial'); L(em.outputs[0],out.inputs['Volume'])
    random.seed(name)
    for f in range(1,97):
        for (f0,v0),(f1,v1) in zip(keys,keys[1:]):
            if f0<=f<=f1: v=v0+(v1-v0)*(f-f0)/(f1-f0)
        val.outputs[0].default_value=peak*v*(1+random.uniform(-flick,flick)); val.outputs[0].keyframe_insert('default_value',frame=f)
    kit.MATS[name]=(m,0); return name
def put(name,vf,M):
    p=Part(name,cE); p.add(vf,name); o=p.done(); L=M.copy(); L.translation*=S; o.matrix_world=L; return o
SAMPLE=C+Vector((0,0,-45))
ramp=lambda t0,t1:[(1,0),(t0,0),(t1,1.25),(min(t1+4,95),1),(96,1)]
def cone(s0,s1,z0,z1): k=2900; return rev([(0,z0),(s0*k,z0),(s1*k,z1),(0,z1)],40,0)
az={1:-18,2:54,3:126,4:198}
for i,k in enumerate((4,3,2,1)):
    if CUT and k in(1,2): continue
    d=sph(az[k],PL); src=C+d*665; v=src-SAMPLE; n=vol(f'ECR_beam_{k}',.060,.018,v.length*S,4.6,ramp(32+6*i,38+6*i)); put(n,rev([(0,0),(172,0),(66,.70*v.length),(66,v.length),(0,v.length)],40,0),frame(v,0,SAMPLE))
n=vol('ICP_plume',.075,.032,.75,3.8,ramp(12,20)); put(n,cone(.075,.030,0,745),frame((0,0,1),0,SAMPLE))
n=vol('ICP_discharge',.055,.055,.24,6.5,ramp(10,16)); put(n,cyl(89,0,236,48,0),T(0,0,ZC+702))
n=vol('Core_glow',.075,0,1,11,[(1,0),(20,.0),(34,.25),(58,.6),(72,1),(96,1)],True); put(n,rev([(max(0,190*math.cos(math.radians(t))),150*math.sin(math.radians(t))) for t in range(-90,91,10)],40,0),Matrix.Translation(SAMPLE+Vector((0,0,38))))
n=vol('Background_glow',.24,0,1,.16,[(1,0),(20,.2),(60,1),(96,1)],True,.03); put(n,rev([(max(0,480*math.cos(math.radians(t))),480*math.sin(math.radians(t))) for t in range(-90,91,10)],40,0),Matrix.Translation(C))
mat('hot','#d9ccff',0,.5,emit=1); hb=next(q for q in MATS['hot'][0].node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
for f,v in ((1,0),(30,0),(74,1.2),(96,1.2)): hb.default_value=v; hb.keyframe_insert('default_value',frame=f)
p=Part('Sample_wafer',cE); p.add(cyl(46,-49.5,-46.5,64,.5),'hot',T(0,0,ZC)); p.done()
if OPEN:
    for o in list(cE.objects): bpy.data.objects.remove(o)

# ---- 実験棟 ----
import real; real.hall(cP)
for n in ('logo_p','accent'): real.tint(n,'#4d0a8c')      # AgXの青寄りを補正

# ---- 照明・カメラ ----
def area(n,loc,t,sx,sy,w):
    l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=w; o=bpy.data.objects.new(n,l); o.location=loc; look(o,t); cP.objects.link(o)
area('Skylight',(8.0,-1.8,3.35),(0,-.5,1.0),9,1.1,1000); area('Bay_door',(1.5,-8.8,2.2),(0,0,1.2),4,3,300)
if CUT:      # 点火実験中は減光
    for o in cP.objects:
        if o.type=='LIGHT': o.data.energy*=.30
    for n in ('h_led','h_win'): next(q for q in bpy.data.materials[n].node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Emission Strength'].default_value*=.30
w=sc.world; b=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); b.inputs[0].default_value=(.5,.5,.51,1); b.inputs[1].default_value=.05
def cam(n,loc,t,lens,fst=4,foc=None):
    k=bpy.data.cameras.new(n); k.lens=lens; k.clip_start=.01; k.dof.use_dof=True; k.dof.aperture_fstop=fst; k.dof.focus_distance=foc or (Vector(loc)-Vector(t)).length-.35; o=bpy.data.objects.new(n,k); o.location=loc; look(o,t); cP.objects.link(o); return o
cam('CAM_cut',(5.3,-2.2,1.62),(0,.42,1.36),40); cam('CAM_lab',(2.9,-4.9,1.62),(-.1,.45,1.38),41); cam('CAM_inside',(.02,-.455,1.50),(0,.1,1.335),15,8)
cam('CAM_hero',(-2.4,-4.7,1.62),(.05,.2,1.36),49); cam('CAM_detail',(-1.15,-2.65,1.72),(-.05,-.35,1.40),45,3.2); cam('CAM_open',(1.5,-6.4,1.75),(-.5,.6,1.42),50); cam('CAM_rear',(3.1,4.2,1.7),(.05,.5,1.36),36)
k=cam('CAM_video',(5.9,-2.5,2.0),(0,.42,1.38),43)
for f,l,t,z in ((1,(5.9,-2.5,2.0),(0,.42,1.38),43),(28,(5.7,-2.4,1.97),(0,.38,1.38),44),(80,(4.4,-1.6,1.72),(0,.02,1.42),62),(96,(4.3,-1.55,1.71),(0,.0,1.42),63)):
    k.data.dof.focus_distance=(Vector(l)-Vector(t)).length-.1; k.data.dof.keyframe_insert('focus_distance',frame=f); k.location=l; look(k,t); k.data.lens=z; k.keyframe_insert('location',frame=f); k.keyframe_insert('rotation_euler',frame=f); k.data.keyframe_insert('lens',frame=f)
sc.frame_start=1; sc.frame_end=130 if OPEN else 96; sc.render.fps=12; sc.frame_set(90); sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - High Contrast'; sc.view_settings.exposure=EV; sc.cycles.max_bounces=6; sc.cycles.diffuse_bounces=3; sc.cycles.use_light_tree=True
sc.cycles.volume_bounces=0; sc.cycles.volume_biased=True; sc.cycles.volume_step_rate=1.5; sc.render.use_persistent_data=True; sc.camera=bpy.data.objects[a[1] if a[1] not in('save','none') else 'CAM_cut']
r=sc.render
if a[1]=='CAM_inside': sc.view_settings.exposure=EV-1.0
if a[1]=='none': pass      # footage.py から読み込み
elif a[1]=='save':
    bpy.context.preferences.filepaths.save_version=0; r.resolution_x=1920; r.resolution_y=1200; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[2]),compress=True)
else:
    r.resolution_x=int(a[3]); r.resolution_y=int(a[4]); sc.cycles.samples=int(a[5]); r.image_settings.file_format='PNG'
    if a[7]:
        r.threads_mode='FIXED'; r.threads=2
        for f in range(int(a[6]),int(a[8])+1,int(a[7])): sc.frame_set(f); r.filepath=f'{os.path.abspath(a[2])}/{f:04d}.png'; bpy.ops.render.render(write_still=True); real.post(r.filepath,f,grain=.004)
    else: sc.frame_set(int(a[6] or 90)); r.filepath=os.path.abspath(a[2]); bpy.ops.render.render(write_still=True); real.post(r.filepath)
