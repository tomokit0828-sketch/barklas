"""ラボの造形確認。映像の演出(劣化・ホラー・破壊)は一切入れない、明るい作業灯の状態。
labview.py out_dir w h samples "名前:x,y,z,tx,ty,tz,lens" ...   /   labview.py save out.blend (第三者素材は環境変数を渡さなければ入らない)"""
import os,sys,math
A=sys.argv[1:]; SAVE=A[0]=='save'; sys.argv=['footage.py','x','0','1','480','360','8']
import footage as F, bpy
from mathutils import Vector,Matrix
from footage import sc,cP,bs
import kit,props,product,capsule
bs('h_led')['Emission Strength'].default_value=float(os.environ.get('LED','13')); bs('h_led')['Emission Color'].default_value=(.97,1,.96,1)
if os.environ.get('VIAL'): v=props.levitator(cP)
if product.has(): product.install(cP)
if os.environ.get('CLONE'): capsule.install(cP); capsule.update(4.0)
def area(loc,sx,sy,e):      # 天井灯の広がりを補う面光源 (発光面だけだと少ない標本数で荒れる)
    l=bpy.data.lights.new('fill','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=sx,sy; l.energy=e; l.color=(.98,1,.97); o=bpy.data.objects.new('fill',l); o.location=loc; o.visible_camera=o.visible_glossy=False; cP.objects.link(o)
import gear as _GB; _GB.bevel_all()      # 全部品に 0.6 mm の面取り (角が光を拾う)
FILL=float(os.environ.get('FILL','85'))      # 補助光を抑え、天井灯そのものに陰影をつけさせる
for y in(-7,-4.3,-1.3,1.2,3.7): area((2,y,4.2),9,.5,FILL)
for x in(3.2,5.1): area((x,-5.5,2.42),1.4,.3,45*FILL/120)
def win(y,e=520):                      # 高窓からの昼光。すりガラスの面を光源にして東から差し込ませる
    l=bpy.data.lights.new('win','AREA'); l.shape='RECTANGLE'; l.size,l.size_y=1.1,2.1; l.energy=e
    l.color=(.86,.92,1.0); l.spread=math.radians(float(os.environ.get('SPREAD','74')))
    o=bpy.data.objects.new('win',l); o.location=(8.15,y,3.35); o.rotation_euler=(0,math.radians(-96),0)
    o.visible_camera=False; cP.objects.link(o)
if os.environ.get('DAY','1')!='0':
    for y in(-7.0,-4.4,-1.8,.8,3.4): win(y)
if os.environ.get('HAZE','1')!='0':   # ごく薄い靄。光の筋が見えると奥行きが出る
    w=bpy.data.worlds[0] if bpy.data.worlds else None
    if w:
        w.use_nodes=True; nt=w.node_tree; out=next(n for n in nt.nodes if n.type=='OUTPUT_WORLD')
        v=nt.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value=float(os.environ.get('HAZED','.0022'))
        v.inputs['Anisotropy'].default_value=.35; v.inputs['Color'].default_value=(.93,.94,.97,1)
        nt.links.new(v.outputs[0],out.inputs['Volume'])
for x_,y_,_ in capsule.AT if os.environ.get('CLONE') else ():
    l=bpy.data.lights.new('cap','AREA'); l.shape='DISK'; l.size=.7; l.energy=7; o=bpy.data.objects.new('cap',l); o.location=(x_,y_,capsule.cb.LV-.03); o.visible_camera=o.visible_glossy=False; cP.objects.link(o)
if __name__=='__main__':
    if SAVE: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A[1]),compress=True); sys.exit()
    os.makedirs(A[0],exist_ok=True); r=sc.render; r.engine='CYCLES'; r.use_motion_blur=False; r.threads_mode='FIXED'; r.threads=int(os.environ.get('THREADS','2')); r.resolution_x,r.resolution_y=int(A[1]),int(A[2]); r.resolution_percentage=100; c=sc.cycles; c.samples=int(A[3]); c.use_denoising=True; c.max_bounces=8; c.transmission_bounces=int(os.environ.get('TBOUNCE','14')); c.transparent_max_bounces=16; r.image_settings.file_format='PNG'; sc.view_settings.view_transform='AgX'; sc.view_settings.look=os.environ.get('LOOK','AgX - Medium High Contrast'); sc.view_settings.exposure=float(os.environ.get('EXPO','.45')); sc.use_nodes=False
    cam=bpy.data.cameras.new('LV'); o=bpy.data.objects.new('LV',cam); sc.collection.objects.link(o); sc.camera=o; cam.clip_start=.02; cam.dof.use_dof=os.environ.get('DOF','1')!='0'; cam.dof.aperture_fstop=float(os.environ.get('FSTOP','5.0'))
    if os.environ.get('PANO'):      # 360度 (HTML で見回す用)
        cam.type='PANO'
        try: cam.panorama_type='EQUIRECTANGULAR'
        except Exception: cam.cycles.panorama_type='EQUIRECTANGULAR'
    sc.frame_set(int(os.environ.get('FRAME','1')))        # 作業員・犬の動きを見るコマ
    for s in A[4:]:
        n,q=s.split(':'); q=[float(x) for x in q.split(',')]; o.location=q[:3]; o.rotation_euler=(Vector(q[3:6])-o.location).to_track_quat('-Z','Y').to_euler(); cam.lens=q[6]; cam.dof.focus_distance=(Vector(q[3:6])-Vector(q[:3])).length; r.filepath=os.path.abspath(f'{A[0]}/{n}.png'); bpy.ops.render.render(write_still=True)
