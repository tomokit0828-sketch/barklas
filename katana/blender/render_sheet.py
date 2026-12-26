"""python render_sheet.py OUTDIR [from] [to] [percent] [samples] — one still per form"""
import bpy, os, sys
a = sys.argv[1:]; out, lo, hi, pct, spp = a[0], *(int(x) for x in (a[1:] + ['1', '180', '25', '24'][len(a) - 1:]))
bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'katana.blend'))
s = bpy.context.scene; s.cycles.samples = spp; s.render.resolution_percentage = pct; s.render.use_persistent_data = True
for f in range(lo, hi + 1):
    s.frame_set(1 if f == 1 else 20 + (f - 2) * 118 + 60)     # demo frame that holds this form
    s.render.filepath = os.path.abspath(os.path.join(out, f'{f:03d}.png')); bpy.ops.render.render(write_still=True)
