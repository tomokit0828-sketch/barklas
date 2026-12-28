"""一本の帯だけ描く。親の shell が帯ごとに呼ぶので、描くたびに記憶領域が解放される。
   使い方: strip.py <出力png> <x> <y> <z> <帯番号> <帯の総数> <横> <縦> <標本数>"""
import sys,math,bpy
out,x,y,z,k,n,W,H,S=sys.argv[-9],*map(float,sys.argv[-8:-5]),*map(int,sys.argv[-5:])
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/080231893408/scratchpad/pano_src.blend')
sc=bpy.context.scene; r=sc.render
r.engine='CYCLES'; r.threads_mode='FIXED'; r.threads=4; r.use_motion_blur=False
r.resolution_x,r.resolution_y=W,H; r.resolution_percentage=100
c=sc.cycles; c.samples=S; c.use_denoising=True; c.max_bounces=8; c.transmission_bounces=14; c.transparent_max_bounces=16
try: c.use_auto_tile=True; c.tile_size=512
except Exception: pass
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.45
cam=bpy.data.cameras.new('PANO'); o=bpy.data.objects.new('PANO',cam); sc.collection.objects.link(o); sc.camera=o
cam.type='PANO'; cam.clip_start=.02; cam.dof.use_dof=False
try: cam.panorama_type='EQUIRECTANGULAR'
except Exception: cam.cycles.panorama_type='EQUIRECTANGULAR'
o.location=(x,y,z); o.rotation_euler=(math.radians(90),0,0)
r.use_border=True; r.use_crop_to_border=True
r.border_min_x=k/n; r.border_max_x=(k+1)/n; r.border_min_y=0.; r.border_max_y=1.
r.image_settings.file_format='PNG'; r.filepath=out
bpy.ops.render.render(write_still=True)
print('STRIP OK',out)
