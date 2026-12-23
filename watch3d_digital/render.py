"""python render.py 出力フォルダ [サンプル数] [カメラ名...]   環境変数 RES で解像度(%)"""
import bpy, sys, os
a = sys.argv[1:]; bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'watch_digital.blend'))
s = bpy.context.scene; s.cycles.samples = int(a[1]) if len(a) > 1 else 160
s.render.resolution_percentage = int(os.environ.get('RES', 100))
for o in [o for o in s.objects if o.type == 'CAMERA' and (len(a) < 3 or o.name in a[2:])]:
    s.camera = o; s.render.filepath = os.path.join(os.path.abspath(a[0]), o.name+'.png'); bpy.ops.render.render(write_still=True)
