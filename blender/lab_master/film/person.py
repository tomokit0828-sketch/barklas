# the wearer in front of a board with the finished picture of the laboratory, lit by the light measured there.  take.py CUT out scale samples [frames...]   (nothing is composited afterwards)
import bpy,sys,time,math,os,random,numpy as np
H=os.path.dirname(os.path.abspath('take.py')); sys.path[:0]=[H,H+'/../film']; os.chdir(H+'/../film')
import shots,nod; from mathutils import Vector as V,Matrix,Quaternion as Q
os.chdir(H); CUTS={'A':(0,66),'H':(372,412),'B':(72,102),'C':(114,146),'G':(288,372)}; TL=lambda f:100+(f-372 if 288<=f<372 else f)          # lab time: the end runs straight on into the beginning
cut,out,scale,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); a,b=CUTS[cut]; want=[int(i) for i in sys.argv[5:]] or list(range(a,b)); PL=V((0,0,0)); SOFT=float(os.environ.get('SOFT',2.2)); lo,hi=(max(a,min(want)-1),min(b-1,max(want)+1))
bpy.ops.wm.open_mainfile(filepath=H+'/../lm/scene.blend',use_scripts=False); sc=bpy.context.scene; bpy.ops.preferences.addon_enable(module='cycles'); mine=set(bpy.data.objects); arm=next(o for o in mine if o.type=='ARMATURE')
# ---- the wearer: work every pose out first, then key it
CLIP='Work' if cut in 'BC' else 'Stow'; arm.location=(0,0,0)
for t in arm.animation_data.nla_tracks: t.mute=t.name!=CLIP
if CLIP=='Stow': nod.free()
hid=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_viewport]
for o in hid: o.hide_viewport=True
KEY=[]
for f in range(lo,hi+1):
    sc.frame_set(1+int((f-(372 if f>=288 else 204 if f>=204 else 0))*30/24)%240)
    if CLIP=='Stow': nod.pose(arm,f)
    KEY.append([p.matrix_basis.copy() for p in arm.pose.bones])
for o in hid: o.hide_viewport=False
for t in arm.animation_data.nla_tracks: t.mute=True
arm.animation_data.action=bpy.data.actions.new('Take'); last={}
for f,K in zip(range(lo,hi+1),KEY):
    for p,m in zip(arm.pose.bones,K):
        l,q,s=m.decompose()
        if p.name in last and last[p.name].dot(q)<0: q.negate()
        last[p.name]=q; p.rotation_mode='QUATERNION'; p.location,p.rotation_quaternion,p.scale=l,q,s
        for d in('location','rotation_quaternion','scale'): p.keyframe_insert(d,frame=TL(f))
arm.location=PL
# ---- lamps
rnd=lambda i,k:(lambda v:v-math.floor(v))(math.sin(i*127.1+k*311.7)*43758.5453)
def wave(t,k): i=math.floor(t); f=t-i; q=f*f*(3-2*f); return (rnd(i,k)*(1-q)+rnd(i+1,k)*q)*2-1
def hum(t,k,a): return 1+a*(.07*wave(t*.8,k)+(.035+.13*max(0,wave(t*.55,k+40)))*wave(t*11,k+20))
GROUP=[('アイ',0,.7),('グリーン',2,1.),('前灯',1,.8),('フロント',1,.8),('ボルト',13,.8),('ピンク',6,1.)]
for m in {s.material for o in mine if o.type=='MESH' for s in o.material_slots if s.material}:
    for n in m.node_tree.nodes if m.node_tree else ():
        if n.type!='BSDF_PRINCIPLED': continue
        s=n.inputs['Emission Strength']; v=s.default_value
        if v<=0 or s.links: continue
        N=m.name; lamp='pack' if not N.startswith('Helmet') else 'pink' if any(k in N for k in('ピンク','マゼンタ')) else 'front' if any(k in N for k in('前灯','フロント','液晶','ボルト')) else 'eye' if any(k in N for k in('アイ','眼窩','レッド','深赤','スリット','ドーム','すり鉢')) else 'green' if 'グリーン' in N else 'rest'; g=next(((k,q) for w,k,q in GROUP if N.startswith('Helmet') and w in N),None)
        for f in range(lo,hi+1): s.default_value=v*(hum(f/24+50,*g) if g else 1)*shots.lit(lamp,f); s.keyframe_insert('default_value',frame=TL(f))
import wearmarks; print('@marks',wearmarks.apply(mine))
# ---- the light of the place, measured all round at the spot where the wearer stands
w=bpy.data.worlds.new('Lab'); sc.world=w; w.use_nodes=True; nt=w.node_tree; P_=lambda n:bpy.data.images.load(f'{H}/plate_{n}.exr'); e,e2=(nt.nodes.new('ShaderNodeTexEnvironment') for _ in '12'); e.image=P_('pano'); e2.image=P_('pano_on'); mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.clamp_factor=False; nt.links.new(e.outputs[0],mx.inputs[6]); nt.links.new(e2.outputs[0],mx.inputs[7]); nt.links.new(mx.outputs[2],nt.nodes['Background'].inputs[0])
def tubes(f): return {390:.45,391:.10,392:0.,393:.70,394:.25,395:.95,403:.90,404:.35,405:.60,406:.08}.get(f,1. if 396<=f<=402 else 0.)          # the fluorescent tubes strike once, for an instant
w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=1024
DIM={'C':1.8,'B':.7}.get(cut,.4); LITE=1.1
for f in range(lo,hi+1): p=tubes(f); mx.inputs[0].default_value=p; mx.inputs[0].keyframe_insert('default_value',frame=TL(f)); b_=nt.nodes['Background'].inputs[1]; b_.default_value=DIM+(LITE-DIM)*p; b_.keyframe_insert('default_value',frame=TL(f))
# ---- the camera, carried by hand: small quick tremor of the wrists over a slow lean, steps taken with the whole body
c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(c); sc.camera=c; c.rotation_mode='QUATERNION'; pq=None
for f in range(lo,hi+1):
    M,l,st,foc=shots.cam(f); t=(f-372 if f>=288 and f<372 else f)/24; near=min(1,foc/1.0); T=Matrix.Translation(PL)@M; r=lambda k,A:math.radians(A*(.62*wave(t*.7+9,k)+.28*wave(t*1.9+9,k+5)+.10*wave(t*5.3+9,k+9)))
    e=min(1,(372-f)/10) if cut=='G' else min(1,f/10) if cut=='A' else 1; T=T@Matrix.Translation(V((wave(t*.6,31)*.010,wave(t*.8,32)*.008,0))*near*e)@Matrix.Rotation(r(33,.75)*e,4,'X')@Matrix.Rotation(r(34,.75)*e,4,'Y')@Matrix.Rotation(r(35,.5)*e,4,'Z'); q=T.to_quaternion()
    if pq and pq.dot(q)<0: q.negate()
    pq=q; c.location=T.translation; c.rotation_quaternion=q; D=c.data; D.sensor_fit='VERTICAL'; D.sensor_height=36; D.lens=l; D.clip_start=.02; D.dof.use_dof=True; D.dof.focus_distance=foc; D.dof.aperture_fstop=st; c.keyframe_insert('location',frame=TL(f)); c.keyframe_insert('rotation_quaternion',frame=TL(f)); D.dof.keyframe_insert('focus_distance',frame=TL(f))
# ---- the board: one still picture, softened once by a round aperture, seen by the lens only
import cv2,OpenImageIO as oi
name='A' if cut=='G' else cut; MID={'A':330,'E':240,'H':392,'B':87,'C':130}[name]; pics=[oi.ImageBuf(f'{H}/plate_{name}{x}.exr').get_pixels(oi.FLOAT)[:,:,:3] for x in(('','_on') if name=='H' else ('',))]; ih,iw=pics[0].shape[:2]; M,l,st,foc=shots.cam(MID); far=2.1+foc
coc=(l/1000)**2/st*abs(far-foc)/(foc*far)/(.036*1.7)*ih*SOFT; k=max(1,coc/2); n=int(k)+2; y,x=np.mgrid[-n:n+1,-n:n+1]; ker=np.clip(k+.5-np.hypot(x,y),0,1).astype(np.float32); pics=[cv2.GaussianBlur(cv2.filter2D(np.minimum(q,30).astype(np.float32),-1,ker/ker.sum(),borderType=cv2.BORDER_REPLICATE),(0,0),1.0) for q in pics]; IM=[]
for q in pics: I=bpy.data.images.new('Board',iw,ih,float_buffer=True); I.colorspace_settings.name='Linear Rec.709'; I.pixels.foreach_set(np.dstack([q,np.ones((ih,iw),'f')])[::-1].astype('f').ravel()); I.pack(); IM.append(I)
hh=far*18*1.7/l; hw=hh*iw/ih; me=bpy.data.meshes.new('Board'); me.from_pydata([(-hw,-hh,-far),(hw,-hh,-far),(hw,hh,-far),(-hw,hh,-far)],[],[(0,1,2,3)]); uv=me.uv_layers.new(); [setattr(uv.data[i],'uv',p) for i,p in enumerate(((0,0),(1,0),(1,1),(0,1)))]
bm=bpy.data.materials.new('Board'); bm.use_nodes=True; t=bm.node_tree; t.nodes.clear(); tx,em,ou=(t.nodes.new(k) for k in('ShaderNodeTexImage','ShaderNodeEmission','ShaderNodeOutputMaterial')); tx.image=IM[0]; tx.interpolation='Cubic'; t.links.new(tx.outputs[0],em.inputs[0]); t.links.new(em.outputs[0],ou.inputs[0]); bm.cycles.emission_sampling='NONE'
if len(IM)>1:
    t2=t.nodes.new('ShaderNodeTexImage'); t2.image=IM[1]; t2.interpolation='Cubic'; m2=t.nodes.new('ShaderNodeMix'); m2.data_type='RGBA'; t.links.new(tx.outputs[0],m2.inputs[6]); t.links.new(t2.outputs[0],m2.inputs[7]); t.links.new(m2.outputs[2],em.inputs[0])
    for f in range(lo,hi+1): m2.inputs[0].default_value=tubes(f); m2.inputs[0].keyframe_insert('default_value',frame=TL(f)); em.inputs[1].default_value=1+(LITE-1)*tubes(f); em.inputs[1].keyframe_insert('default_value',frame=TL(f))
me.materials.append(bm)
bo=bpy.data.objects.new('Board',me); sc.collection.objects.link(bo); bo.matrix_world=Matrix.Translation(PL)@M; bo.visible_diffuse=bo.visible_glossy=bo.visible_shadow=bo.visible_volume_scatter=False; print('@board blur',round(coc,1),'px of',ih)
r=sc.render; r.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=spp; cy.use_adaptive_sampling=True; cy.adaptive_threshold=float(os.environ.get('THR',.01)); cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_input_passes='RGB_ALBEDO_NORMAL'; cy.denoising_prefilter='FAST'; cy.max_bounces=5; cy.diffuse_bounces=2; cy.glossy_bounces=3; cy.transmission_bounces=5; cy.transparent_max_bounces=8; cy.caustics_reflective=cy.caustics_refractive=False; cy.sample_clamp_indirect=4
r.use_motion_blur=os.environ.get('BLUR','1')=='1'; r.motion_blur_shutter=.5; r.use_persistent_data=True; r.use_compositing=True; r.compositor_device='CPU'; r.use_sequencer=False; r.resolution_x,r.resolution_y=1080,1920; r.resolution_percentage=scale; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=float(os.environ.get('EV',.9)); r.image_settings.file_format='PNG'; r.image_settings.color_depth='16'
t=bpy.data.node_groups.new('Lens','CompositorNodeTree'); t.interface.new_socket('Image',in_out='OUTPUT',socket_type='NodeSocketColor'); rl,gl,go=(t.nodes.new(k) for k in('CompositorNodeRLayers','CompositorNodeGlare','NodeGroupOutput')); rl.scene=sc
for k,v in(('Type','Bloom'),('Threshold',1.2),('Strength',.16),('Size',.35)): gl.inputs[k].default_value=v
t.links.new(rl.outputs['Image'],gl.inputs['Image']); t.links.new(gl.outputs['Image'],go.inputs[0]); sc.compositing_node_group=t
if os.environ.get('SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'],compress=True); sys.exit()
for f in want:
    if os.path.exists(f'{H}/{out}{f:04d}.png'): continue
    t=time.time(); sc.frame_set(TL(f)); r.filepath=f'{H}/{out}{f:04d}.png'; bpy.ops.render.render(write_still=True); print('TIME',f,round(time.time()-t,1),flush=True)
