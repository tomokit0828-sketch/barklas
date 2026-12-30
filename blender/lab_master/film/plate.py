# the laboratory alone, once, sharp and with many samples.  plate.py pano|A|E|H|B|C width samples
import bpy,sys,os,math,time
H=os.path.dirname(os.path.abspath('plate.py')); sys.path[:0]=[H]; import shots; from mathutils import Vector as V,Matrix
what,W,spp=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); FR={'A':330,'E':240,'H':392,'B':87,'C':130}
bpy.ops.wm.open_mainfile(filepath=os.environ['LAB'],use_scripts=False); sc=bpy.context.scene; bpy.ops.preferences.addon_enable(module='cycles')
ON=bool(os.environ.get('ON')); night,tank=.05,7.; w=sc.world.node_tree
for n in w.nodes:
    if n.type=='OUTPUT_WORLD': [w.links.remove(l) for l in list(n.inputs['Volume'].links)]
    if n.type=='BACKGROUND': n.inputs[1].default_value*=night*2
done=set()
for o in bpy.data.objects:
    if o.type=='LIGHT' and o.data not in done:
        done.add(o.data)
        if o.name.startswith('cap'): o.data.energy*=tank
        elif not o.name.startswith(('Plasma','Window_l')): o.data.energy*=night if o.name.startswith('win') else 1. if ON else 0
for m in bpy.data.materials:
    if not ON and m.name.startswith(('h_led','LED_White','st_led') if what=='C' else 'h_led') and m.node_tree:
        for n in m.node_tree.nodes:
            for k in('Strength','Emission Strength'):
                if n.type in('EMISSION','BSDF_PRINCIPLED') and k in n.inputs: [m.node_tree.links.remove(l) for l in list(n.inputs[k].links)]; n.inputs[k].default_value=0
r=sc.render; r.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=spp; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.05; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_input_passes='RGB_ALBEDO_NORMAL'; cy.denoising_prefilter='ACCURATE'; cy.sample_clamp_indirect=4; cy.max_bounces=4; cy.transmission_bounces=4; cy.caustics_reflective=cy.caustics_refractive=False; r.use_motion_blur=False; r.use_compositing=False; r.use_sequencer=False; r.film_transparent=False; r.resolution_percentage=100; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; sc.frame_set(100)
c=bpy.data.objects.new('cc',bpy.data.cameras.new('cc')); sc.collection.objects.link(c); sc.camera=c; PL=Matrix.Translation((4.55,1.30,0))
if what=='pano': c.data.type='PANO'; c.data.panorama_type='EQUIRECTANGULAR'; r.resolution_x,r.resolution_y=W,W//2; c.location=(4.55,1.30,1.5); c.rotation_euler=(math.pi/2,0,0)
else: c.matrix_world=PL@shots.cam(FR[what])[0]; c.data.sensor_fit='VERTICAL'; c.data.sensor_height=36*1.7; c.data.lens=60; c.data.clip_start=.02; r.resolution_x,r.resolution_y=W,W*16//9
# what the picture cannot show is not there at all; only what shines stays, because it lights what is seen
bpy.context.view_layer.update(); Mi=c.matrix_world.inverted(); ty=18*1.7/60*1.06; tx=ty*9/16; lit=lambda m:m and m.node_tree and any(n.type=='EMISSION' or (n.type=='BSDF_PRINCIPLED' and n.inputs['Emission Strength'].default_value>0 and max(n.inputs['Emission Color'].default_value[:3])>.01) for n in m.node_tree.nodes); gone=[]
for o in bpy.data.objects:
    if o.type in('LIGHT','CAMERA','EMPTY','ARMATURE') or any(lit(q.material) for q in o.material_slots): continue
    if what=='pano': out=max(o.dimensions)<1.2
    else: p=[Mi@(o.matrix_world@V(k)) for k in o.bound_box]; out=all(k.z>-.02 for k in p) or all(k.x>-k.z*tx for k in p) or all(k.x<k.z*tx for k in p) or all(k.y>-k.z*ty for k in p) or all(k.y<k.z*ty for k in p)
    if out and not o.children: gone.append(o)
print('@',what,'removed',len(gone),'of',len(bpy.data.objects),flush=True); bpy.data.batch_remove(gone)
t=time.time(); r.filepath=f'{H}/plate_{what}{"_on" if ON else ""}.exr'; bpy.ops.render.render(write_still=True); print('TIME',what,round(time.time()-t,1),flush=True)
