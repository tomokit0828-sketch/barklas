# the laboratory without the wearer.  lab.py bg|pano on|off out frames... ; scale and samples from the environment
import bpy,sys,math,time,os
sys.path.insert(0,'.'); import shots
bpy.ops.wm.open_mainfile(filepath='LAB.blend',use_scripts=False); sc=bpy.context.scene; bpy.ops.preferences.addon_enable(module='cycles')
what,light,out=sys.argv[1:4]; fr=[int(i) for i in sys.argv[4:]]; w=sc.world.node_tree
for n in w.nodes:
    if n.type=='OUTPUT_WORLD': [w.links.remove(l) for l in list(n.inputs['Volume'].links)]
if light=='off':
    for o in bpy.data.objects:
        if o.type=='LIGHT' and not o.name.startswith(('cap','Plasma','Window_l')): o.hide_render=True
    for n in w.nodes:
        if n.type=='BACKGROUND': n.inputs[1].default_value=.006
    for m in bpy.data.materials:
        if m.name.startswith('h_led') and m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='EMISSION': [m.node_tree.links.remove(l) for l in list(n.inputs[1].links)]; n.inputs[1].default_value=0
                if n.type=='BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value=0
r=sc.render; r.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=int(os.environ.get('SPP',16)); sc.cycles.use_denoising=True; sc.cycles.max_bounces=4; sc.cycles.transparent_max_bounces=8; sc.cycles.sample_clamp_indirect=4; r.use_motion_blur=False; r.use_persistent_data=True; r.film_transparent=False; r.use_compositing=False; r.use_sequencer=False; r.resolution_percentage=100
r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; sc.frame_set(100)
c=bpy.data.objects.new('cc',bpy.data.cameras.new('cc')); sc.collection.objects.link(c); sc.camera=c
if what=='pano':
    c.data.type='PANO'; c.data.panorama_type='EQUIRECTANGULAR'; r.resolution_x,r.resolution_y=1024,512; c.location=(*shots.PLACE,1.5); c.rotation_euler=(math.pi/2,0,0); fr=[0]
else: r.resolution_x,r.resolution_y=360,640
if os.environ.get('RES'): r.resolution_x,r.resolution_y=[int(i) for i in os.environ['RES'].split('x')]
for f in fr:
    t=time.time()
    if what=='bg': shots.put(c,f,shots.PLACE)
    r.filepath=os.path.abspath(f'{out}{f:04d}.exr'); bpy.ops.render.render(write_still=True); print('TIME',f,round(time.time()-t,1),flush=True)
