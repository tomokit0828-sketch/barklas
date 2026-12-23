"""Mechanical sanity check: python check.py INTERNALS.blend
1 interference between assembled parts  2 contacts that must touch  3 gate swing  4 collisions while exploding"""
import bpy, sys, math, itertools, numpy as np, manifold3d as m3
from mathutils import Matrix, Vector
sys.path.insert(0, __file__.rsplit('/', 1)[0])
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); bpy.context.view_layer.update()
GROUPS = ['Crystal', 'Bezel', 'Faceplate', 'Print', 'Button', 'Label', 'LCDCell', 'LCD_', 'EL_', 'Zebra', 'Flex', 'Frame', 'PCB', 'Holder', 'Battery', 'Clip', 'Gasket', 'Seal', 'Buzzer', 'Back_', 'Screw', 'Case',
          'Rubber_Fin', 'Rubber_Wedge', 'Spike', 'Gate_Slot', 'Gate', 'Rivet', 'Hinge_Pin', 'Hinge_Spring']
SAME = [{'Faceplate', 'Print'}, {'Button', 'Label'}, {'Hinge_Pin', 'Rivet'}, {'Gate', 'Gate_Slot'}]      # printed on / one piece
INTENDED = [{'Gasket', 'Case'}, {'Gasket', 'Back_'}, {'Screw', 'Case'}]      # squeezed seal, cut threads
ELASTIC = {'Rubber_Fin', 'Spike'}      # rubber socket stretches a little as a spike is pulled
def grp(n): return max((g for g in GROUPS if n.startswith(g)), key=len, default=n)
def tris(o):
    me = o.data; me.calc_loop_triangles(); v = np.array([tuple(o.matrix_world@x.co) for x in me.vertices]); return v, np.array([t.vertices for t in me.loop_triangles])
def solid(o):
    v, f = tris(o); m = m3.Mesh(vert_properties=v.astype(np.float32), tri_verts=f.astype(np.uint32)); m.merge()
    try: s = m3.Manifold(m)
    except Exception: return None
    return s if s.status() == m3.Error.NoError else None
P = {}; bad = []
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        s = solid(o)
        if s is None or s.is_empty(): bad.append(o.name)
        else: P[o.name] = (s if s.volume() > 0 else s, Vector((o.parent if o.name.startswith('Gate_') else o).get('explode', (0, 0, 0))), bool(o.get('hinge')) or o.name.startswith('Gate'))
print('parts', len(P), 'not closed:', bad)
def hit(a, b): 
    A, B = a.bounding_box(), b.bounding_box()
    if any(A[i] > B[i+3] or B[i] > A[i+3] for i in range(3)): return 0
    return abs((a ^ b).volume())
def clash(items, limit):
    r = {}
    for (n, a), (k, b) in itertools.combinations(items, 2):
        g, h = grp(n), grp(k)
        if g == h or any({g, h} <= s for s in SAME): continue
        v = hit(a, b)
        if v > limit: r.setdefault(tuple(sorted((g, h))), []).append((round(v, 2), n, k))
    return r
r = {k: v for k, v in clash([(n, s) for n, (s, _, _) in P.items()], .05).items() if set(k) not in INTENDED}
print('\n[1] interference, mm3'); [print('  NG', k, sum(x[0] for x in v), v[:2]) for k, v in sorted(r.items(), key=lambda t: -sum(x[0] for x in t[1]))] or print('  none')
print('\n[2] contacts (gap mm)')
def gap(a, b):
    A = [s for n, (s, _, _) in P.items() if n.startswith(a)]; B = [s for n, (s, _, _) in P.items() if n.startswith(b)]
    return min((0 if hit(x, y) > 0 else x.min_gap(y, 3.) for x in A for y in B), default=None)
for a, b, why in [('Zebra', 'PCB_LCDPads', 'LCD drive, board end'), ('Zebra', 'LCDCell', 'LCD drive, glass end'), ('EL_', 'PCB_', 'backlight supply'), ('Flex', 'PCB_', 'keys to board'), ('Flex_Dome', 'Button', 'button presses dome'),
                  ('PCB_BatterySpring', 'Battery_Cap', 'battery -'), ('Clip', 'Battery_Can', 'battery +'), ('Clip', 'PCB_', 'battery + to board'), ('Buzzer_Spring', 'PCB_', 'buzzer drive'), ('Buzzer_Disc', 'Back_Plate', 'buzzer bonded to back'),
                  ('Gasket', 'Case', 'back seal, case side'), ('Gasket', 'Back_Plate', 'back seal, cover side'), ('PCB_Board', 'Case', 'board seat'), ('Faceplate', 'Case', 'faceplate seat'), ('Crystal', 'Bezel', 'crystal seat'), ('LCDCell', 'Bezel', 'LCD seat'), ('Screw', 'Back_Plate', 'screw clamps cover'), ('Screw', 'Case', 'screw into case'), ('Frame', 'PCB_Board', 'board clamped'), ('Frame', 'Flex', 'flex supported'), ('EL_Sheet', 'LCDCell', 'backlight on LCD'), ('Rivet_Back', 'Gate', 'pin retained'), ('Case', 'Hinge_Pin', 'gate hinged to case')]:
    g = gap(a, b); print('  ', 'NG' if g is None or g > .06 else 'ok', f'{a} - {b}: {g if g is None else round(g, 3)}  {why}')
print('  short circuit:', 'NG' if (gap('Clip', 'Battery_Cap') or 0) < .1 else 'ok', '+strap to -cap', gap('Clip', 'Battery_Cap'), '|', gap('Clip', 'Buzzer'), '+strap to buzzer')
print('\n[3] gate swing')
G_ = [(n, s) for n, (s, _, _) in P.items() if n.startswith('Gate')]; o = bpy.data.objects['Gate'].matrix_world.translation
C_ = [(n, s) for n, (s, _, _) in P.items() if grp(n) in ('Case', 'Rubber_Wedge')]
for deg in (3, 0, -5, -12, -22, -30):
    a = math.radians(deg); M = Matrix.Translation(o)@Matrix.Rotation(a, 4, 'Z')@Matrix.Translation(-o); T = np.array(M)[:3]
    v = sum(hit(s.transform(T), c) for _, s in G_ for _, c in C_); print(f'   {deg:4d} deg: overlap {v:.3f} mm3', '(outward: must be blocked)' if deg > 0 else 'NG' if v > .05 else 'ok')
print('\n[4] collisions along the explode path')
from explode_timing import offset, gate_angle
far = max(abs(v.z) for _, v, _ in P.values()); seen = {}
for f in [*range(10, 86, 3), *range(131, 212, 3)]:
    R = np.array(Matrix.Translation(o)@Matrix.Rotation(math.radians(gate_angle(f)), 4, 'Z')@Matrix.Translation(-o))[:3]
    it = [(n, (s.transform(R) if n.startswith('Gate') else s).translate(offset(f, v, far, h, n.startswith('Gate')))) for n, (s, v, h) in P.items()]
    for k, v in clash(it, .3).items():
        if k not in r and set(k) not in INTENDED: seen.setdefault(k, []).append((f, round(sum(x[0] for x in v), 1)))
[print('  elastic' if set(k) == ELASTIC and max(x[1] for x in v) < 3 else '  NG', k, v[::2]) for k, v in seen.items()] or print('  none')
