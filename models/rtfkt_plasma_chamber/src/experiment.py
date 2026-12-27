"""稼働実験シーン。 experiment.py cut|full  CAMERA|save  out  [w h samples frame0 step last]"""
import bpy,bmesh,sys,os,math,random
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H)
from mathutils import Vector,Matrix
import kit; from kit import *; from scene import look
a=sys.argv[1:]+['']*9; CUT=a[0]=='cut'
bpy.ops.wm.open_mainfile(filepath=H+'/../rtfkt_plasma_chamber.blend'); sc=bpy.context.scene; sc.frame_set(1)
for o in list(sc.objects):
    if o.animation_data: o.animation_data_clear()
    if o.users_collection[0].name=='90_STUDIO' or o.name in('Core_plasma','ICP_glow'): bpy.data.objects.remove(o)
bpy.data.objects['LIFT_ctrl'].location.z=0
ZC=1350; C=Vector((0,0,ZC)); PL=math.degrees(math.atan(.5))
def coll(n): c=bpy.data.collections.new(n); sc.collection.children.link(c); return c
cE=coll('07_EXPERIMENT_plasma'); cP=coll('91_LAB_room'); cO=coll('92_OPERATORS')

# ---- カットモデル: 容器のみ x=0 で切断 ----
mat('cutface','#c9cace',0,.55)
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
VIO=(.48,.31,1,1)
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
    d=sph(az[k],PL); src=C+d*665; v=src-SAMPLE; n=vol(f'ECR_beam_{k}',.026,.050,v.length*S,26,ramp(32+6*i,38+6*i)); put(n,cone(.026,.050,0,v.length),frame(v,0,SAMPLE))
n=vol('ICP_plume',.034,.058,.75,24,ramp(12,20)); put(n,cone(.034,.058,0,745),frame((0,0,1),0,SAMPLE))
n=vol('ICP_discharge',.05,.05,.24,30,ramp(10,16)); put(n,cyl(89,0,236,48,0),T(0,0,ZC+702))
n=vol('Core_glow',.052,0,1,75,[(1,0),(20,.0),(34,.25),(58,.6),(72,1),(96,1)],True); put(n,rev([(max(0,190*math.cos(math.radians(t))),150*math.sin(math.radians(t))) for t in range(-90,91,10)],40,0),Matrix.Translation(SAMPLE+Vector((0,0,38))))
n=vol('Background_glow',.21,0,1,.45,[(1,0),(20,.2),(60,1),(96,1)],True,.03); put(n,rev([(max(0,480*math.cos(math.radians(t))),480*math.sin(math.radians(t))) for t in range(-90,91,10)],40,0),Matrix.Translation(C))
mat('hot','#d9ccff',0,.5,emit=1); hb=next(q for q in MATS['hot'][0].node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
for f,v in ((1,0),(30,0),(74,5),(96,5)): hb.default_value=v; hb.keyframe_insert('default_value',frame=f)
p=Part('Sample_wafer',cE); p.add(cyl(46,-49.5,-46.5,64,.5),'hot',T(0,0,ZC)); p.done()
st=bpy.data.objects['ICP_streamers']; pb=next(q for q in bpy.data.materials['plasma'].node_tree.nodes if q.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
for f,v in ((1,0),(10,0),(12,14),(14,3),(16,12),(20,7),(96,7)): pb.default_value=v; pb.keyframe_insert('default_value',frame=f)

# ---- 実験室 ----
mat('lab_floor','#7d7e82',0,.42,wear=.08); mat('lab_wall','#a3a4a8',0,.7); mat('lab_dark','#55565b',0,.6); mat('lab_lamp','#ffffff',0,.5,emit=2.2)
p=Part('Room',cP); p.add(box(12000,12000,40,0),'lab_floor',T(1500,-1200,-20))
for i in range(-4,5): 
    p.add(box(60,1180,3300,6),'lab_wall',T(-3000,i*1200-200,1690)); p.add(box(1180,60,3300,6),'lab_wall',T(i*1200+1600,4000,1690))
p.add(box(20,12000,3400,0),'lab_dark',T(-3040,-400,1700)); p.add(box(12000,20,3400,0),'lab_dark',T(1500,4040,1700))
p.add(box(30,12000,30,0),'lab_lamp',T(-2950,-400,3330)); p.add(box(12000,30,30,0),'lab_lamp',T(1500,3950,3330))
logo(p,860,'lab_dark',lambda u,v,h:Vector((-2969+h,u-560,2560+v)),-.5,2); p.done()
p=Part('Floor_zone_line',cP); p.add(ring(1880,1930,0,1.5,128,0),'lab_dark',T(0,300,0)); p.done()

# ---- 操作員 (白衣のマネキン, 身長約174cm) ----
mat('coat','#e2e3e6',0,.8); mat('cloth','#33353a',0,.8); mat('skin','#8f8c8a',0,.6); mat('goggle','#0c0c0f',0,.1)
def blob(name,segs,m,X,vox=11,it=5):
    bm=bmesh.new()
    for A,B,ra,rb,sq in segs:
        A,B=Vector(A),Vector(B); n=max(2,int((B-A).length/(min(ra,rb)*sq[2]*.22))+1)
        for i in range(n):
            t=i/(n-1); r=ra+(rb-ra)*t; bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r,matrix=Matrix.Translation(A.lerp(B,t))@Matrix.Diagonal((sq[0],sq[1],sq[2],1)))
    me=bpy.data.meshes.new(name); bm.transform(Matrix.Scale(S,4)); bm.to_mesh(me); bm.free(); o=bpy.data.objects.new(name,me); cO.objects.link(o)
    q=o.modifiers.new('r','REMESH'); q.mode='VOXEL'; q.voxel_size=vox*S; q.use_smooth_shade=True; q=o.modifiers.new('s','SMOOTH'); q.iterations=it; q.factor=.5
    bpy.context.view_layer.update(); n=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=n; n.materials.clear(); n.materials.append(MATS[m][0]); L=X.copy(); L.translation*=S; o.matrix_world=L; return o
def person(name,X,hands,elb,tilt=0,lean=0):
    I=(1,1,1); ly=lambda z:lean*max(0,(z-900)/500)
    P=lambda x,y,z:(x,y+ly(z),z)
    blob(name+'_legs',[((s*92,-10,95),(s*98,10,490),46,60,I) for s in(-1,1)]+[((s*98,10,490),(s*88,0,900),62,84,I) for s in(-1,1)]+[((s*95,-25,42),(s*105,120,34),44,38,(1,1,.8)) for s in(-1,1)],'cloth',X)
    sh=[P(s*178,-5,1405) for s in(-1,1)]; seg=[(P(0,0,1400),P(0,5,1150),118,112,(1.45,.92,1)),(P(0,5,1150),P(0,0,900),112,128,(1.36,.98,1)),(P(0,0,900),P(0,0,640),130,146,(1.4,1.05,.6)),(P(-150,-5,1412),P(150,-5,1412),62,62,I)]
    for i in(0,1):
        w=Vector(elb[i]).lerp(Vector(hands[i]),.80); seg+=[(sh[i],elb[i],64,52,I),(elb[i],w,52,41,I)]
    blob(name+'_coat',seg,'coat',X)
    blob(name+'_hands',[(Vector(elb[i]).lerp(Vector(hands[i]),.78),hands[i],30,34,I) for i in(0,1)],'cloth',X,7,3)
    h=Vector(P(0,18,1622)); R0=Matrix.Rotation(-math.radians(tilt),3,'X'); q=lambda x,y,z:tuple(h+R0@Vector((x,y,z)))
    blob(name+'_head',[(P(0,-4,1440),P(0,8,1560),50,50,I),(q(0,-8,22),q(0,-6,24),90,90,(.86,1.06,1.0)),(q(0,14,-20),q(0,26,-62),64,40,(.95,1,1)),(q(0,92,-14),q(0,98,-20),12,13,I)],'skin',X,6,4)
    blob(name+'_hair',[(q(0,-20,40),q(0,-18,42),92,92,(.90,1.04,.92))],'cloth',X,7,4)
    blob(name+'_goggles',[(q(-42,74,10),q(42,74,10),25,25,(1,.95,.9)),(q(-74,10,12),q(-44,72,10),12,14,I),(q(74,10,12),q(44,72,10),12,14,I)],'goggle',X,6,3)
A=math.radians(198-72); 
dirA=sph(-126,0); person('Operator_A',frame((0,0,1),0,dirA*1520)@R(-126+90),[(-68,428,850),(68,428,850)],[(-225,150,1090),(225,150,1090)],28,70)
person('Operator_B',T(-20,2230,0)@R(180),[(-150,330,1120),(75,505,1120)],[(-235,90,1110),(235,150,1150)],14,20)
p=Part('Tablet',cO); p.add(box(230,160,9,3),'goggle',T(-20,2230,0)@R(180)@T(-85,365,1165)@R(35,'X')); p.done()

# ---- 照明・カメラ ----
def area(n,loc,t,sx,sy,w):
    l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=w; o=bpy.data.objects.new(n,l); o.location=loc; look(o,t); cP.objects.link(o)
Z=(0,0,1.35); area('Ceil_1',(.8,-2.6,3.6),Z,3,.8,75); area('Ceil_2',(2.4,1.8,3.6),Z,.8,3,55); area('Back_rim',(-2.2,2.2,3.2),Z,.5,2.5,70); area('Fill',(5.5,-3.5,2.2),Z,3,2.5,75)
w=sc.world; b=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); b.inputs[0].default_value=(.5,.5,.51,1); b.inputs[1].default_value=.2
def cam(n,loc,t,lens):
    k=bpy.data.cameras.new(n); k.lens=lens; k.clip_start=.01; o=bpy.data.objects.new(n,k); o.location=loc; look(o,t); cP.objects.link(o); return o
cam('CAM_cut',(5.6,-2.3,1.95),(0,.42,1.36),43); cam('CAM_lab',(3.0,-5.4,2.0),(-.05,.35,1.38),45); cam('CAM_inside',(.02,-.455,1.50),(0,.1,1.335),15)
k=cam('CAM_video',(5.9,-2.5,2.0),(0,.42,1.38),43)
for f,l,t,z in ((1,(5.9,-2.5,2.0),(0,.42,1.38),43),(28,(5.7,-2.4,1.97),(0,.38,1.38),44),(80,(4.4,-1.6,1.72),(0,.02,1.42),62),(96,(4.3,-1.55,1.71),(0,.0,1.42),63)):
    k.location=l; look(k,t); k.data.lens=z; k.keyframe_insert('location',frame=f); k.keyframe_insert('rotation_euler',frame=f); k.data.keyframe_insert('lens',frame=f)
sc.frame_start=1; sc.frame_end=96; sc.render.fps=12; sc.frame_set(90); sc.view_settings.exposure=.55
sc.cycles.volume_bounces=0; sc.cycles.volume_biased=True; sc.cycles.volume_step_rate=1.5; sc.render.use_persistent_data=True; sc.camera=bpy.data.objects[a[1] if a[1]!='save' else 'CAM_cut']
r=sc.render
if a[1]=='CAM_inside': sc.view_settings.exposure=-1.25
if a[1]=='save':
    bpy.context.preferences.filepaths.save_version=0; r.resolution_x=1920; r.resolution_y=1200; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[2]),compress=True)
else:
    r.resolution_x=int(a[3]); r.resolution_y=int(a[4]); sc.cycles.samples=int(a[5]); r.image_settings.file_format='PNG'
    if a[7]:
        r.threads_mode='FIXED'; r.threads=2
        for f in range(int(a[6]),int(a[8])+1,int(a[7])): sc.frame_set(f); r.filepath=f'{os.path.abspath(a[2])}/{f:04d}.png'; bpy.ops.render.render(write_still=True)
    else: r.filepath=os.path.abspath(a[2]); bpy.ops.render.render(write_still=True)
