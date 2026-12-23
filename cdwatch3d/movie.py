"""python movie.py 出力フォルダ 開始 終了 [飛ばし]   分解状態から自動で組み上がる動画のコマを書き出す (24 fps, 全 264 コマ)。書き出し済みのコマは飛ばす。環境変数 RES, SPP
動画にする: ffmpeg -framerate 24 -i 出力フォルダ/%04d.png -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart cdwatch_assembly.mp4"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont
import numpy as np
pi = math.pi
H = os.path.dirname(os.path.abspath(__file__)); out = os.path.abspath(sys.argv[1]); a, b = int(sys.argv[2]), int(sys.argv[3]); st = int(sys.argv[4]) if len(sys.argv) > 4 else 1; os.makedirs(out, exist_ok=True)
N = 264; HOLD, DONE, LIT = 20, 186, 192          # 静止 → 組み立て → 液晶が点く
bpy.ops.wm.open_mainfile(filepath=H+'/cdwatch.blend'); s = bpy.context.scene; r = s.render; r.resolution_x, r.resolution_y = 1280, 720; r.resolution_percentage = int(os.environ.get('RES', 100)); s.cycles.samples = int(os.environ.get('SPP', 14)); r.use_persistent_data = True
sm = lambda x: (lambda t: t*t*t*(t*(6*t-15)+10))(min(1, max(0, x)))
# カメラ: イラストと同じ視点から、正面へ回り込みながら寄る
c0 = s.camera = bpy.data.objects['Illust']; M0 = c0.matrix_world.copy(); e0 = M0.translation.copy(); fw = -(M0.to_3x3()@Vector((0, 0, 1))); up0 = M0.to_3x3()@Vector((0, 1, 0)); t0 = e0+fw*342; L0 = c0.data.lens*.985
cam = bpy.data.objects.new('Movie', c0.data.copy()); s.collection.objects.link(cam); s.camera = cam
t1 = Vector((0, -1, -22)); sph = lambda v: (v.length, math.atan2(v.y, v.x), math.asin(v.z/v.length)); d0 = sph(e0-t0); d1 = (300, math.radians(-112), math.radians(41)); d2 = (292, math.radians(-94), math.radians(37))
def place(f):
    k = sm((f-10)/(DONE-4)); q = max(0, f-150)/(N-150); q = q*q*(3-2*q)*.9+.1*q; mix = lambda u, v, w: u+(v-u)*w; p = [mix(mix(x, y, k), z, q) for x, y, z in zip(d0, d1, d2)]
    R, az, el = p; t = t0.lerp(t1, k); e = t+R*Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el))); z = (e-t).normalized(); up = up0.lerp(Vector((0, 0, 1)), k); x = up.cross(z).normalized()
    cam.matrix_world = Matrix.Translation(e)@Matrix((x, z.cross(x), z)).transposed().to_4x4(); cam.data.lens = mix(mix(L0, 64, k), 70, q)*(1-.23*math.sin(pi*min(1, max(0, (f-36)/156)))**2)
# 液晶の表示 (曲番号と経過時間)
im = Image.new('L', (1456, 816*3), 0)
for i in range(3):
    D = ImageDraw.Draw(im); F = lambda z: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', z); y = i*816; D.text((96, y+80), 'CD  TRACK 01', 255, F(84)); D.text((1360, y+80), 'PLAY', 255, F(84), anchor='ra'); D.text((728, y+410), f'00:0{i}', 255, F(400), anchor='mm'); D.rectangle([96, y+680, 1360, y+690], 255); D.rectangle([96+i*14, y+654, 126+i*14, y+716], 255)
ar = np.asarray(im)[::-1]/255.; I = bpy.data.images.new('LCD_Text', im.width, im.height, alpha=False); I.colorspace_settings.name = 'Non-Color'; I.pixels.foreach_set(np.dstack([ar, ar, ar, np.ones_like(ar)]).astype('float32').ravel()); I.pack()
g = bpy.data.materials['LCD_Green'].copy(); g.name = 'LCD_Lit'; panel = bpy.data.objects['LCD_Panel']; panel.data.materials[0] = g; nt = g.node_tree; P = nt.nodes['Principled BSDF']; n = nt.nodes.new; K = nt.links.new
src = P.inputs['Base Color'].links[0].from_socket; tc = n('ShaderNodeTexCoord'); mp = n('ShaderNodeMapping'); ti = n('ShaderNodeTexImage'); ti.image = I; ti.extension = 'CLIP'; mx = n('ShaderNodeMix'); mx.data_type = 'RGBA'; mu = n('ShaderNodeMath'); mu.operation = 'MULTIPLY'
bb = np.array([v.co for v in panel.data.vertices]); cx, cy = (bb.min(0)+bb.max(0))[:2]/2; mp.inputs['Scale'].default_value = (1/36.4, 1/20.4/3, 1)
K(tc.outputs['Object'], mp.inputs[0]); K(mp.outputs[0], ti.inputs[0]); K(ti.outputs[0], mu.inputs[0]); K(mu.outputs[0], mx.inputs[0]); K(src, mx.inputs[6]); mx.inputs[7].default_value = (.004, .012, .007, 1); K(mx.outputs[2], P.inputs['Base Color']); K(mx.outputs[2], P.inputs['Emission Color'])
env = next(x for x in s.world.node_tree.nodes if x.type == 'MAPPING')
G = [x for x in bpy.data.objects if x.name in ('Gear_Gold_L', 'Gear_Steel', 'Gear_Gold_S', 'Gear_Gold_M')]
for f in range(a, b, st):
    p = f'{out}/{f:04d}.png'
    if os.path.exists(p) and os.path.getsize(p) > 1000: continue
    u = 96*(1-min(1, max(0, (f-HOLD)/(DONE-HOLD)))); s.frame_set(int(u), subframe=u-int(u)); place(f)
    env.inputs['Rotation'].default_value = (0, 0, math.radians(-26*sm(f/N)-34*sm((f-DONE)/(N-DONE-6))+0))      # 照明をゆっくり回して光を走らせる
    lit = sm((f-LIT)/8)*(1 if (f-LIT) not in (3, 4) else .3); mu.inputs[1].default_value = lit; P.inputs['Emission Strength'].default_value = .75*lit; sec = min(2, max(0, (f-LIT)//24)); mp.inputs['Location'].default_value = (.5-cx/36.4, (2-sec+.5)/3-cy/20.4/3, 0)
    r.filepath = p; bpy.ops.render.render(write_still=True)
