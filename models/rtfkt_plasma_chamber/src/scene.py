import bpy,math
from mathutils import Vector
def look(o,t): o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def setup(sc,zc):
    c=bpy.data.collections.new('90_STUDIO'); sc.collection.children.link(c)
    def area(n,loc,t,sx,sy,w,col):
        l=bpy.data.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size=sx; l.size_y=sy; l.energy=w; l.color=col; o=bpy.data.objects.new(n,l); o.location=loc; look(o,t); c.objects.link(o)
    T=(0,0,zc)
    area('Key',(-3.4,-3.6,4.2),T,2.4,2.4,380,(1,.96,.92)); area('Rim_R',(3.8,1.6,2.8),T,.7,3.2,260,(.72,.70,1)); area('Rim_L',(-3.9,1.8,2.2),T,.6,3.2,200,(.62,.45,1))
    area('Fill',(3.2,-4.2,1.6),T,2.6,2.6,170,(.85,.9,1)); area('Top',(0,-.6,5.2),T,3.5,1.2,150,(1,1,1))
    m=bpy.data.materials.new('floor'); b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.030,.030,.036,1); b.inputs['Roughness'].default_value=.62
    n=48; prof=[(-12,0),(9,0)]+[(9+3*math.sin(math.radians(a)),3-3*math.cos(math.radians(a))) for a in range(6,91,6)]+[(12,14)]
    v=[(x,y,z) for y,z in prof for x in (-40,40)]; me=bpy.data.meshes.new('floor'); me.from_pydata(v,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(prof)-1)]); me.shade_smooth(); me.materials.append(m); o=bpy.data.objects.new('Floor',me); c.objects.link(o)
    w=bpy.data.worlds.new('W'); sc.world=w; bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.05,.052,.07,1); bg.inputs[1].default_value=1.1
    def cam(n,loc,t,lens,ortho=None):
        k=bpy.data.cameras.new(n); k.lens=lens; o=bpy.data.objects.new(n,k); o.location=loc; look(o,t); c.objects.link(o); k.clip_end=100
        if ortho: k.type='ORTHO'; k.ortho_scale=ortho
        return o
    sc.camera=cam('CAM_hero',(-2.5,-5.3,2.05),(-.05,.1,1.38),66)
    cam('CAM_front',(0,-6.6,1.55),(0,0,1.40),68); cam('CAM_detail',(-1.15,-2.75,1.95),(-.05,-.35,1.42),50); cam('CAM_open',(-1.6,-7.6,2.9),(-.62,.6,1.45),62); cam('CAM_rear',(3.8,5.8,2.3),(0,.45,1.38),62)
    cam('CAM_ortho_front',(0,-8,1.42),(0,0,1.42),50,3.3); cam('CAM_ortho_side',(8,.4,1.42),(0,.4,1.42),50,3.3); cam('CAM_ortho_top',(0,.4,9),(0,.4001,0),50,3.3)
    r=sc.render; r.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=128; sc.cycles.use_denoising=True; sc.cycles.use_adaptive_sampling=True; sc.cycles.max_bounces=8; sc.cycles.caustics_reflective=False; sc.cycles.caustics_refractive=False
    r.resolution_x=1600; r.resolution_y=1600; sc.view_settings.view_transform='Khronos PBR Neutral'; sc.view_settings.exposure=.35
