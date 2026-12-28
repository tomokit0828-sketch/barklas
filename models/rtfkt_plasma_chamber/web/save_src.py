import sys,os
sys.argv=['labview.py','x','1','1','1']; sys.path.insert(0,'/home/user/barklas/models/rtfkt_plasma_chamber/src')
import labview,bpy
bpy.context.scene.frame_set(1)
try: bpy.ops.file.pack_all()
except Exception as e: print('pack',e)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/s/080231893408/scratchpad/pano_src.blend',compress=True)
print('SAVED')
