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
 'vial':('動力源 VC-1','near',('Vial_levitator',0.55)),
 'vacuum':('粗引きポンプ','name',('Roughing_pump',)),
 'gas':('ガス供給','name',('Gas_supply',)),
 'winder':('繊維巻取り','name',('Fiber_winder','Spool_rack')),
 'exhaust':('排気洗浄塔','name',('Exhaust_scrubber',)),
 'hoist':('開閉マスト','pre',('Hoist_','Mast_static')),
 'lasts':('木型棚','near',('Shelf_lasts',1.3)),
}
name,kind,val=SUBJ[sid]
bpy.ops.wm.open_mainfile(filepath=S+'pano_src.blend')
sc=bpy.context.scene; r=sc.render; sc.frame_set(1)
MESH=[o for o in bpy.data.objects if o.type=='MESH' and o.data and o.data.polygons]
if kind=='coll': objs=[o for o in MESH if any(any(c.name.startswith(p) for p in val) for c in o.users_collection)]
elif kind=='pre': objs=[o for o in MESH if any(o.name.startswith(p) for p in val)]
elif kind=='near':                                   # 基準の物から半径いくつ以内に重心がある物
    ref=[o for o in MESH if o.name==val[0]]
    if not ref: print('基準が無い',val[0]); sys.exit(1)
    import numpy as _np
    def _c(o):
        q=[o.matrix_world@Vector(cc) for cc in o.bound_box]
        return Vector(((_np.array([min(p[i] for p in q) for i in range(3)])+
                        _np.array([max(p[i] for p in q) for i in range(3)]))/2).tolist())
    rc=_c(ref[0]); R=float(val[1])
    objs=[o for o in MESH if (_c(o)-rc).length<=R]
else: objs=[o for o in MESH if o.name in val]
if not objs: print('見つからない',sid); sys.exit(1)
keep=set(objs)
for o in bpy.data.objects:                           # 灯り以外は、網でない物も含めて全部隠す。
    if o.type=='LIGHT' or o in keep: continue        # 隠し忘れた毛や曲線が黒い塊として写り込むため
    o.hide_render=True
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
# 画角は点の分布から決める。囲み箱の角は、垂れたケーブル一本で寸法を倍にしてしまう。
P=[]
for o in objs:
    me=o.evaluated_get(dg).to_mesh(); M=o.matrix_world
    v=np.array([(M@x.co)[:] for x in me.vertices],dtype=np.float32) if me.vertices else None
    if v is not None and len(v):
        if len(v)>4000: v=v[np.random.default_rng(0).choice(len(v),4000,replace=False)]
        P.append(v)
    o.evaluated_get(dg).to_mesh_clear()
P=np.concatenate(P) if P else np.zeros((1,3),dtype=np.float32)
ctr=Vector(np.median(P,axis=0).tolist())                    # 中心は中央値。外れ値に引かれない
dd=np.linalg.norm(P-np.array(ctr[:]),axis=1)
rad=float(np.quantile(dd,0.85))*1.30                         # 85 % が入る球に余白。垂れた線や埃は切れてよい
rad=max(rad,0.12)
d=O+sid+('_x' if EX else ''); os.makedirs(d,exist_ok=True)
N=12 if EX else 24
dist=rad/math.tan(math.radians(19))
print(f'{sid}: {len(objs)} 個 半径 {rad:.2f} m 距離 {dist:.2f} m',flush=True)
# 撮影用の灯り。館内の灯りだけだと、灯りから遠い機械は黒く潰れる。
# 強さは半径の二乗に比例させ、どの大きさの被写体でも同じ明るさに写るようにする。
def _lamp(nm,energy,size):
    L=bpy.data.lights.new(nm,'AREA'); L.energy=energy; L.size=size; L.shape='SQUARE'
    ob=bpy.data.objects.new(nm,L); sc.collection.objects.link(ob); return ob
k=rad*rad
key=_lamp('PT_key',430*k,rad*2.2); fil=_lamp('PT_fill',120*k,rad*3.0); rim=_lamp('PT_rim',300*k,rad*1.4)
key.data.color=(1.0,0.99,0.96); fil.data.color=(0.80,0.85,1.0); rim.data.color=(0.72,0.70,1.0)

def _aim(ob,at):
    ob.rotation_euler=(at-ob.location).to_track_quat('-Z','Y').to_euler()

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
    ca=math.cos(a); sa=math.sin(a)                                     # 灯りは画角に付いて回る
    key.location=ctr+Vector((math.sin(a-0.75)*dist*.9,-math.cos(a-0.75)*dist*.9,rad*1.5)); _aim(key,ctr)
    fil.location=ctr+Vector((math.sin(a+1.15)*dist*1.0,-math.cos(a+1.15)*dist*1.0,rad*0.3)); _aim(fil,ctr)
    rim.location=ctr+Vector((math.sin(a+2.9)*dist*.85,-math.cos(a+2.9)*dist*.85,rad*1.1)); _aim(rim,ctr)
    r.filepath=f; bpy.ops.render.render(write_still=True)
print('撮れた',sid,EX,flush=True)
