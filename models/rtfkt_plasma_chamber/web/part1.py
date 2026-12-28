"""一台だけを黒地で撮る。引数: <id> [explode]
   記憶領域を使い切らないよう、一台につき一つの処理で走らせる。"""
import bpy,sys,os,math,json
import numpy as np
from mathutils import Vector
S='/tmp/claude-0/s/080231893408/scratchpad/'; O=S+'part/'
sid=sys.argv[-2] if sys.argv[-1]=='explode' else sys.argv[-1]
EX=(sys.argv[-1]=='explode')
SUBJ={
 'spc1000':('本体 SPC-1000','coll',('01_','02_','03_','04_','05_','06_','07_')),
 'scan':('計測ステーション SC-1','name',('Scan_station',)),
 'cleanroom':('無菌室 CR-1','name',('Lab_cleanroom',)),
 'incubator':('孵卵器','pre',('Egg_incubator','Egg_')),
 'capsule':('標本カプセル','pre',('Capsule_','Specimen_','Perfusion')),
 'dragon':('ドラゴン像 FD-01','name',('Body','ForeLeg_L','ForeLeg_R','HindLeg_L','HindLeg_R','ManePlate_L','ManePlate_R','NeckFin_L','NeckFin_R','TailFin_L','TailFin_R','HipFin_L','HipFin_R','Horn_L','Horn_R','Jaw','Skull','Tail','Tongue','Teeth','Claw_L','Claw_R','Spine','Wing_L','Wing_R')),
 'automaton':('無人機 AUTOMATON 01','pre',('Worker1_',)),
 'dock':('充電架 AD-3','name',('Dock_automaton',)),
 'keeper':('主の一角','name',('Keeper_corner','Lab_control_desk')),
 'dog':('点検ロボット','pre',('Dog_','Head_Shell','Hip_','Thigh_','Calf_','Paw_','Spine_','Body_Shell')),
}
name,kind,val=SUBJ[sid]
bpy.ops.wm.open_mainfile(filepath=S+'pano_src.blend')
sc=bpy.context.scene; r=sc.render; sc.frame_set(1)
MESH=[o for o in bpy.data.objects if o.type=='MESH' and o.data and o.data.polygons]
if kind=='coll': objs=[o for o in MESH if any(any(c.name.startswith(p) for p in val) for c in o.users_collection)]
elif kind=='pre': objs=[o for o in MESH if any(o.name.startswith(p) for p in val)]
else: objs=[o for o in MESH if o.name in val]
if not objs: print('見つからない',sid); sys.exit(1)
for o in MESH: o.hide_render=(o not in objs)
w=bpy.data.worlds[0] if bpy.data.worlds else None
if w and w.node_tree:
    for n in list(w.node_tree.nodes):
        if n.type=='VOLUME_SCATTER': w.node_tree.nodes.remove(n)      # 黒地で撮るので靄は切る
r.engine='CYCLES'; r.threads_mode='FIXED'; r.threads=4; r.use_motion_blur=False
r.resolution_x=r.resolution_y=900; r.resolution_percentage=100; r.image_settings.file_format='PNG'
c=sc.cycles; c.samples=20; c.use_denoising=True; c.max_bounces=8; c.transmission_bounces=12; c.transparent_max_bounces=14
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.5
cam=bpy.data.cameras.new('PT'); co=bpy.data.objects.new('PT',cam); sc.collection.objects.link(co); sc.camera=co
cam.lens=56; cam.clip_start=.02; cam.dof.use_dof=False
dg=bpy.context.evaluated_depsgraph_get()
mn=np.array([1e9]*3); mx=-mn
for o in objs:
    q=[o.matrix_world@Vector(cc) for cc in o.bound_box]
    mn=np.minimum(mn,[min(p[i] for p in q) for i in range(3)]); mx=np.maximum(mx,[max(p[i] for p in q) for i in range(3)])
ctr=Vector(((mn+mx)/2).tolist()); rad=float(np.linalg.norm(mx-mn)/2)
d=O+sid+('_x' if EX else ''); os.makedirs(d,exist_ok=True)
N=12 if EX else 24
dist=rad/math.tan(math.radians(19))
print(f'{sid}: {len(objs)} 個 半径 {rad:.2f} m 距離 {dist:.2f} m',flush=True)
home={o:o.matrix_world.copy() for o in objs}
for i in range(N):
    f=f'{d}/{i:02d}.png'
    if os.path.exists(f): continue
    if EX:                                                            # 部品を外へ押し広げる
        t=i/(N-1)
        for o in objs:
            M=home[o]; p=M.translation; v=Vector((p.x-ctr.x,p.y-ctr.y,(p.z-ctr.z)*1.6))
            if v.length<1e-4: v=Vector((0,0,.001))
            o.matrix_world=home[o].copy(); o.matrix_world.translation=p+v.normalized()*(t*rad*0.9)
        a=math.radians(34)
    else: a=2*math.pi*i/N
    co.location=ctr+Vector((math.sin(a)*dist*.95,-math.cos(a)*dist*.95,rad*.40))
    co.rotation_euler=(ctr-co.location).to_track_quat('-Z','Y').to_euler()
    r.filepath=f; bpy.ops.render.render(write_still=True)
print('撮れた',sid,EX,flush=True)
