# the wearer's own helmet for the analysis picture: 24 poses, its parts opening and closing; picture + position + material per pixel
import bpy,numpy as np,math,os,time; from mathutils import Vector as V
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles'); sc=bpy.context.scene
with bpy.data.libraries.load('hud/helmet.blend') as (a,b): b.objects=['Helmet']
o=b.objects[0]; sc.collection.objects.link(o); o.parent=None; Z=np.load('hud/helmet.npz'); co,l,c,lo,hi=(Z[k] for k in('co','l','c','lo','hi')); o.matrix_world.identity()
D=np.zeros_like(c); ext=(hi-lo).max(1); shell=(ext>.17)&(np.abs(c[:,0])<.03)&(c[:,2]<1.55)
for i,p in enumerate(c):
    if shell[i]: continue
    if abs(p[0])>.098: D[i]=(np.sign(p[0])*.05,0,.004)
    elif p[2]<1.485 and p[1]<-.068 and abs(p[0])<.085: D[i]=(0,-.055,-.022)
    elif p[2]>1.545 and hi[i][2]>1.56: D[i]=(np.sign(p[0])*.008,.012,.045)
    elif p[1]>.05: D[i]=(0,.035,0)
for i,m in enumerate(o.data.materials):
    n=m.name; e=1 if 'グリーン' in n and '発光' in n or 'アイ' in n and 'レッド' not in n else 2 if any(k in n for k in('ピンク','レッド_','スリット','赤')) and '発光' in n else 0
    q=bpy.data.materials.new('c%d'%i); q.use_nodes=True; b_=q.node_tree.nodes['Principled BSDF']; src=next((x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'),None) if m.node_tree else None; col=src.inputs['Base Color'].default_value if src else (.5,)*4; L=(.3*col[0]+.6*col[1]+.1*col[2]); g=.34+.5*min(1,L*1.6)**.5; b_.inputs['Base Color'].default_value=(g,g,g,1); b_.inputs['Roughness'].default_value=.42; b_.inputs['Metallic'].default_value=.25; q.pass_index=e; o.data.materials[i]=q
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.35
for p,s,e in(((1.2,-1.6,2.9),.35,38),((1.8,.4,1.7),.4,12),((-1,-1.6,1.2),.8,4)):
    L=bpy.data.lights.new('l','AREA'); L.size=s; L.energy=e; q=bpy.data.objects.new('l',L); sc.collection.objects.link(q); q.location=p; q.rotation_euler=(V((0,0,1.5))-V(p)).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam; A=math.radians(27); t=V((0,-.01,1.508)); cam.location=t+V((math.sin(A)*2.2,-math.cos(A)*2.2,.16)); cam.rotation_euler=(t-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.lens=36*300/ (300) /.44*2.2*1.0; cam.data.sensor_width=36
r=sc.render; r.engine='CYCLES'; cy=sc.cycles; cy.samples=20; cy.use_denoising=True; cy.max_bounces=3; cy.pixel_filter_type='BOX'; cy.filter_width=.01; r.resolution_x=r.resolution_y=300; r.film_transparent=True; vl=sc.view_layers[0]; vl.use_pass_position=True; vl.use_pass_material_index=True; r.image_settings.media_type='MULTI_LAYER_IMAGE' if hasattr(r.image_settings,'media_type') else r.image_settings.media_type; r.image_settings.file_format='OPEN_EXR_MULTILAYER'; r.image_settings.color_depth='32'
def op(k): k%=24; s=lambda u:u*u*(3-2*u); return 0. if k<7 else s((k-6)/5) if k<11 else 1. if k<18 else s((23-k)/5)
done={}
for k in range(24):
    u=round(op(k),3)
    if u in done: os.system(f'cp hud/h{done[u]:02d}.exr hud/h{k:02d}.exr'); continue
    done[u]=k; o.data.vertices.foreach_set('co',(co+D[l]*u).astype('f').ravel()); o.data.update(); r.filepath=f'{os.getcwd()}/hud/h{k:02d}.exr'; bpy.ops.render.render(write_still=True); print('@T',k,u,flush=True)
