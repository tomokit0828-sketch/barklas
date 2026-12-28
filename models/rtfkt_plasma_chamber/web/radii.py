"""回転撮影の画枠から、画面上の 1 m が何画素かを出す。part1.py と同じ式を使う。"""
import bpy,math,json,sys
import numpy as np
from mathutils import Vector
S='/tmp/claude-0/s/080231893408/scratchpad/'
sys.path.insert(0,S)
SUBJ={
 'spc1000':('coll',('01_','02_','03_','04_','05_','06_','07_')),
 'scan':('name',('Scan_station',)),
 'cleanroom':('name',('Lab_cleanroom',)),
 'incubator':('pre',('Egg_incubator','Egg_')),
 'capsule':('pre',('Capsule_','Specimen_','Perfusion')),
 'dragon':('name',('Body','ForeLeg_L','ForeLeg_R','HindLeg_L','HindLeg_R','ManePlate_L','ManePlate_R','NeckFin_L','NeckFin_R','TailFin_L','TailFin_R','HipFin_L','HipFin_R','Horn_L','Horn_R','Jaw','Skull','Tail','Tongue','Teeth','Claw_L','Claw_R','Spine','Wing_L','Wing_R')),
 'automaton':('pre',('Worker1_',)),
 'dock':('name',('Dock_automaton',)),
 'keeper':('name',('Keeper_corner','Lab_control_desk')),
 'dog':('pre',('Dog_','Head_Shell','Hip_','Thigh_','Calf_','Paw_','Spine_','Body_Shell')),
}
bpy.ops.wm.open_mainfile(filepath=S+'pano_src.blend')
bpy.context.scene.frame_set(1)
MESH=[o for o in bpy.data.objects if o.type=='MESH' and o.data and o.data.polygons]
out={}
for sid,(kind,val) in SUBJ.items():
    if kind=='coll': objs=[o for o in MESH if any(any(c.name.startswith(p) for p in val) for c in o.users_collection)]
    elif kind=='pre': objs=[o for o in MESH if any(o.name.startswith(p) for p in val)]
    else: objs=[o for o in MESH if o.name in val]
    if not objs: print('見つからない',sid); continue
    mn=np.array([1e9]*3); mx=-mn
    for o in objs:
        q=[o.matrix_world@Vector(cc) for cc in o.bound_box]
        mn=np.minimum(mn,[min(p[i] for p in q) for i in range(3)]); mx=np.maximum(mx,[max(p[i] for p in q) for i in range(3)])
    rad=float(np.linalg.norm(mx-mn)/2)
    dist=rad/math.tan(math.radians(19))
    # part1.py のカメラ位置: 水平 0.95*dist、高さ 0.40*rad
    z=math.hypot(dist*.95,rad*.40)
    px=900*(56/36)/z                      # 中心の奥行きでの 1 m あたりの画素数 (900 画素・レンズ 56 mm・センサ 36 mm)
    size=[round(float(v),3) for v in (mx-mn)]
    out[sid]={'rad':round(rad,3),'dist':round(z,3),'px_per_m':round(px,2),'size_m':size}
    print(sid,out[sid],flush=True)
json.dump(out,open(S+'radii.json','w'),ensure_ascii=False,indent=1)
print('かいた')
