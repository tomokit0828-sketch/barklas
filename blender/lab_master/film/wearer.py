# the wearer alone, lit by the laboratory.  fg.py out scale samples frames...
import bpy,sys,math,time,os,random
from mathutils import Vector as V
sys.path.insert(0,'.'); import shots,rub,nod,sparks,numpy as np
bpy.ops.wm.open_mainfile(filepath='../lm/scene.blend'); sc=bpy.context.scene; bpy.ops.preferences.addon_enable(module='cycles')
out,scale,spp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); fr=[]
for a in sys.argv[4:]: q=a.split('-'); fr+=range(int(q[0]),int(q[-1])+1)
CLIP='Stow' if fr[0]<66 or fr[0]>=204 else 'Work'; arm=next(o for o in bpy.data.objects if o.type=='ARMATURE')
for o in bpy.data.objects:
    if o.type=='ARMATURE': o.hide_render=True; [setattr(t,'mute',t.name!=CLIP) for t in o.animation_data.nla_tracks]
w=bpy.data.worlds.new('Lab'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; mix=nt.nodes.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.clamp_factor=False; T=[]
for n in('off','on'): t=nt.nodes.new('ShaderNodeTexEnvironment'); t.image=bpy.data.images.load(os.path.abspath(f'pano_{n}0000.exr')); T.append(t)
nt.links.new(T[0].outputs[0],mix.inputs[6]); nt.links.new(T[1].outputs[0],mix.inputs[7]); nt.links.new(mix.outputs[2],bg.inputs[0]); w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=512
E=[]
for m in bpy.data.materials:
    if not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value>0 and not n.inputs['Emission Strength'].links: E.append((m.name,n.inputs['Emission Strength'],n.inputs['Emission Strength'].default_value))
rnd=lambda i,k:(lambda v:v-math.floor(v))(math.sin(i*127.1+k*311.7)*43758.5453)
def wave(t,k): i=math.floor(t); f=t-i; q=f*f*(3-2*f); return (rnd(i,k)*(1-q)+rnd(i+1,k)*q)*2-1
def hum(t,k,a):          # the same hum as in the viewer
    n=math.floor(t/3.7+k*.37); at=(t/3.7+k*.37-n)*3.7-(.4+2.6*rnd(n,k+80)); sag=.42*math.exp(-(at/.055)**2)+.24*math.exp(-((at-.19)/.05)**2) if rnd(n,k+60)<.6 else 0
    return 1+a*(.07*wave(t*.8,k)+(.035+.13*max(0,wave(t*.55,k+40)))*wave(t*11,k+20)-sag)
GROUP=[('アイ',0,.7),('グリーン',2,1.),('前灯',1,.8),('フロント',1,.8),('ボルト',13,.8),('ピンク',6,1.)]
r=sc.render; r.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=spp; sc.cycles.use_denoising=True; sc.cycles.max_bounces=3; sc.cycles.sample_clamp_indirect=6; r.use_persistent_data=True; r.film_transparent=True; r.use_compositing=False; r.use_sequencer=False; r.resolution_x,r.resolution_y=1080,1920; r.resolution_percentage=scale
r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'
rims=[]          # two narrow lights behind the shoulders, as if the tanks shone round the head
for x,e,col in((-1.,9.,(.72,.84,1)),(1.,7.,(.80,.72,1))):
    l=bpy.data.lights.new('rim','AREA'); l.shape='RECTANGLE'; l.size,l.size_y,l.color=.22,1.3,col; o=bpy.data.objects.new('rim',l); sc.collection.objects.link(o); o.visible_camera=False; rims.append((o,x,e))
if CLIP=='Stow': nod.free()
if 204<=fr[-1]<288: rub.free(arm); SIM=sparks.simulate(fr[-1])
def glow(n,col,e):
    m=bpy.data.materials.new(n); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); a,b,o=(t.nodes.new(k) for k in('ShaderNodeVertexColor','ShaderNodeEmission','ShaderNodeOutputMaterial')); a.layer_name='c'; b.inputs[1].default_value=e; t.links.new(a.outputs[0],b.inputs[0]); t.links.new(b.outputs[0],o.inputs[0]); m.cycles.emission_sampling='NONE'
    ob=bpy.data.objects.new(n,bpy.data.meshes.new(n)); ob.data.materials.append(m); sc.collection.objects.link(ob); return ob
FX=[glow('Sparks',0,1.),glow('Arcs',0,1.)]; LT=[]
for n,col in(('hot_up',(1,.10,.42)),('hot_front',(1,.10,.42)),('arc',(.40,.12,1))): l=bpy.data.lights.new(n,'POINT'); l.color=col; l.shadow_soft_size=.012; o=bpy.data.objects.new(n,l); sc.collection.objects.link(o); o.visible_camera=False; o.hide_render=True; LT.append(o)
VIO,PINK=V((.30,.035,1.)),V((1.,.05,.42))
def fill(ob,data):
    v,fa,c=data; m=ob.data; m.clear_geometry(); m.from_pydata(v,[],fa); ob.hide_render=not v
    if v: a=m.color_attributes.new('c','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.array([(*x,1) for x in c],'f').ravel())
def effects(f):
    rub.pose(arm,sparks.lift(f),sparks.slide(f)); L=[]
    for p,v,a,b in SIM[f]:
        t=(1-a)**1.3; col=VIO.lerp(PINK,min(1,t*1.25))*(11*b*(.2+t)); tail=p-v*(1/24*.55); L.append(([tail,tail.lerp(p,.6),p],[.0001,.00036,.0005],[col*.15,col*.7,col]))
    fill(FX[0],sparks.tubes(L)); fill(FX[1],sparks.tubes([(P,[(.00034 if len(P)>6 else .0002)*(1-.5*i/len(P)) for i in range(len(P))],[VIO.lerp(PINK,i/(len(P)-1))*9 for i in range(len(P))]) for P in sparks.arcs(f)]))
    h=sparks.heat(f); r=random.Random(f); fl=r.uniform(.65,1.25)
    for o,off,e in zip(LT,((0,.075,.075),(-.02,-.09,-.06),(r.uniform(-.05,.05),.0,.09)),(.36*h*fl,.16*h*fl,.9*(len(sparks.arcs(f))>0)*h*r.uniform(.5,1.4))): o.location=rub.C+V(off); o.data.energy=e; o.hide_render=e<=0
c=bpy.data.objects.new('cc',bpy.data.cameras.new('cc')); sc.collection.objects.link(c); sc.camera=c
for f in fr:
    t0=time.time(); sc.frame_set(1+int((f-(372 if f>=288 else 204 if f>=204 else 0))*30/24)%240); on=shots.power(f); mix.inputs[0].default_value=on; dim=min(1,.3+.7*max(0,(f-20)/30)) if f<66 else min(1,.3+.7*max(0,(362-f)/34)) if 288<=f<372 else 1; bg.inputs[1].default_value=dim
    for n,s,v in E:
        lamp='pack' if not n.startswith('Helmet') else 'pink' if any(k in n for k in('ピンク','マゼンタ')) else 'eye' if any(k in n for k in('アイ','眼窩','レッド','深赤','スリット','ドーム','すり鉢')) else 'front' if any(k in n for k in('前灯','フロント','液晶','ボルト')) else 'green' if 'グリーン' in n else 'rest'
        g=next(((k,a) for q,k,a in GROUP if n.startswith('Helmet') and q in n),None); s.default_value=v*(1.5 if n.startswith('Helmet') else 1)*(hum(f/24+50,*g) if g else 1)*shots.lit(lamp,f)
    if 204<=f<288: effects(f)
    elif CLIP=='Stow': nod.pose(arm,f)
    shots.put(c,f); d=V((c.matrix_world.translation.x,c.matrix_world.translation.y+.02,0)).normalized(); sd=V((-d.y,d.x,0))
    for o,x,e in rims: o.location=V((0,-.02,1.62))-d*.95+sd*x*.85; o.rotation_euler=(V((0,-.02,1.5))-o.location).to_track_quat('-Z','Y').to_euler(); o.data.energy=e*{'B':.35,'C':1.3}.get(shots.shot(f)[0],.55)*(.5+.5*dim)
    r.filepath=os.path.abspath(f'{out}{f:04d}.exr'); bpy.ops.render.render(write_still=True); print('TIME',f,round(time.time()-t0,1),flush=True)
