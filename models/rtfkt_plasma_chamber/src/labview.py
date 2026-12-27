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
FILL=float(os.environ.get('FILL','120'))      # 補助光を抑え、天井灯そのものに陰影をつけさせる
for y in(-7,-4.3,-1.3,1.2,3.7): area((2,y,4.2),9,.5,FILL)
for x in(3.2,5.1): area((x,-5.5,2.42),1.4,.3,45*FILL/120)
for x_,y_,_ in capsule.AT if os.environ.get('CLONE') else ():
    l=bpy.data.lights.new('cap','AREA'); l.shape='DISK'; l.size=.7; l.energy=7; o=bpy.data.objects.new('cap',l); o.location=(x_,y_,capsule.cb.LV-.03); o.visible_camera=o.visible_glossy=False; cP.objects.link(o)
if __name__=='__main__':
    if SAVE: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(A[1]),compress=True); sys.exit()
    os.makedirs(A[0],exist_ok=True); r=sc.render; r.engine='CYCLES'; r.use_motion_blur=False; r.threads_mode='FIXED'; r.threads=int(os.environ.get('THREADS','2')); r.resolution_x,r.resolution_y=int(A[1]),int(A[2]); r.resolution_percentage=100; c=sc.cycles; c.samples=int(A[3]); c.use_denoising=True; c.max_bounces=8; c.transmission_bounces=8; c.transparent_max_bounces=16; r.image_settings.file_format='PNG'; sc.view_settings.view_transform='AgX'; sc.view_settings.look=os.environ.get('LOOK','AgX - Medium High Contrast'); sc.view_settings.exposure=float(os.environ.get('EXPO','.45')); sc.use_nodes=False
    cam=bpy.data.cameras.new('LV'); o=bpy.data.objects.new('LV',cam); sc.collection.objects.link(o); sc.camera=o; cam.clip_start=.02; cam.dof.use_dof=False
    if os.environ.get('PANO'):      # 360度 (HTML で見回す用)
        cam.type='PANO'
        try: cam.panorama_type='EQUIRECTANGULAR'
        except Exception: cam.cycles.panorama_type='EQUIRECTANGULAR'
    for s in A[4:]:
        n,q=s.split(':'); q=[float(x) for x in q.split(',')]; o.location=q[:3]; o.rotation_euler=(Vector(q[3:6])-o.location).to_track_quat('-Z','Y').to_euler(); cam.lens=q[6]; r.filepath=os.path.abspath(f'{A[0]}/{n}.png'); bpy.ops.render.render(write_still=True)
