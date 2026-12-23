"""python render.py 出力フォルダ [サンプル数] [カメラ:フレーム ...]   例: Illust:96 (分解) Front:0 (組み立て)。環境変数 RES で解像度(%)"""
import bpy, sys, os
a = sys.argv[1:]; bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cdwatch.blend'))
s = bpy.context.scene; s.cycles.samples = int(a[1]) if len(a) > 1 else 64; s.render.resolution_percentage = int(os.environ.get('RES', 100))
for j in a[2:] or ['Illust:96', 'Front:0', 'Back:0', 'Top:96', 'Front:48']:
    c, f = j.split(':'); s.frame_set(int(f)); s.camera = bpy.data.objects[c]; s.render.filepath = os.path.join(os.path.abspath(a[0]), f'{c}_{f}.png'); bpy.ops.render.render(write_still=True)
