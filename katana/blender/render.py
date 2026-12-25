"""python render.py OUT.png [form 1-50] [amount 0-1] [camera 全体|機関部|切先] [samples] [percent] [gun 0-1] — still from katana.blend"""
import bpy, os, sys
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
out, form, amt, cam, spp, pct, gun = (a + [None] * 7)[:7]
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'katana.blend'))
s, c, form = bpy.context.scene, bpy.data.objects['CTRL_可変刀'], int(form or 1)
s.frame_set(1 if form == 1 else 20 + (form - 2) * 118 + 60)       # demo frame where this form is held and framed
c.animation_data.action = None; c['形態'], c['変形'] = form, float(amt or 1); c['砲'] = float(gun or 0); c.update_tag()
s.camera = bpy.data.objects['CAM_' + (cam or '全体')]; s.camera.animation_data_clear()
s.cycles.samples = int(spp or 128); s.render.resolution_percentage = int(pct or 100); s.render.filepath = os.path.abspath(out)
bpy.ops.render.render(write_still=True)
