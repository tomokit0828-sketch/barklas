"""usage: anim.py outdir start step  (開閉アニメの連番)"""
import bpy,sys,os
H=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=H+'/../rtfkt_plasma_chamber.blend'); sc=bpy.context.scene; r=sc.render
sc.camera=bpy.data.objects['CAM_open']; r.resolution_x=r.resolution_y=640; sc.cycles.samples=12; r.use_persistent_data=True; r.threads_mode='FIXED'; r.threads=2
for f in range(int(sys.argv[2]),131,int(sys.argv[3])): sc.frame_set(f); r.filepath=f'{sys.argv[1]}/{f:04d}.png'; bpy.ops.render.render(write_still=True)
