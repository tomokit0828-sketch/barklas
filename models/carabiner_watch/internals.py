# Imagined internals; executed by build.py in "internals" mode. Heights are px (0.2 mm), + = towards the display.
import random
rnd = random.Random(7)
FCAV = ell(129, 252, 80, 60); BCAV = ell(128, 252, 73.5, 53.5)     # board side / battery side cavities
PCBM = mat('PCB_Green', '0B5A34', .38, spec=.5); TRC = mat('PCB_Trace', '1E8A50', .35, .3); GOLD = mat('Gold', 'E8B84A', .2, 1); CHIP = mat('Chip_Black', '15151A', .4)
TIN = mat('Tin', 'D9DCE0', .22, 1); CAPM = mat('Ceramic_Tan', 'B98A5C', .5); FLEX = mat('Polyimide', 'D9780F', .3, .15); COP = mat('Copper', 'E08048', .22, 1)
BATM = mat('Battery_Steel', 'DADCE0', .13, 1); HOLD = mat('Holder_White', 'DDD9EA', .45); GASK = mat('Gasket_Silicone', 'E0402A', .4); CERA = mat('Piezo_Ceramic', 'F0EBDD', .5)
EL = mat('EL_Backlight', '2FE6D0', .5, emit=1.1); ZEB = mat('Zebra_Strip', 'E884A8', .5); GLS = mat('LCD_Glass', '6F8F7A', .08, spec=.6); SILK = mat('Silkscreen', 'EDEFEA', .6)

def tube(name, P, rad, m, closed=False, n=10):
    P = np.array(P, float); M = Mesh(); R = []; k = len(P)
    for i in range(k):
        t = P[(i+1) % k]-P[i-1] if closed else P[min(i+1, k-1)]-P[max(i-1, 0)]; t /= np.linalg.norm(t)
        a = np.cross(t, (0, 0, 1)); a = a if np.linalg.norm(a) > 1e-3 else np.array([1., 0, 0]); a /= np.linalg.norm(a); b = np.cross(t, a)
        R.append([M.vert(*(P[i]+rad*(a*math.cos(u)+b*math.sin(u)))) for u in np.linspace(0, 2*math.pi, n, endpoint=False)])
    for i in range(k if closed else k-1):
        p, q = R[i], R[(i+1) % k]
        for j in range(n): M.face(p[j], p[(j+1) % n], q[(j+1) % n], q[j])
    if not closed: M.f += [R[0][::-1], R[-1]]
    return finish(name, M, m, quads=False, sharp=70)
def lathe(name, cx, cy, prof, m, n=72, sharp=30):
    M = Mesh(); R = [[M.vert(cx+rr*math.cos(u), cy+rr*math.sin(u), z) for u in np.linspace(0, 2*math.pi, n, endpoint=False)] if rr > 1e-6 else [M.vert(cx, cy, z)]*n for rr, z in prof]
    for p, q in zip(R, R[1:]):
        for j in range(n): M.face(p[j], p[(j+1) % n], q[(j+1) % n], q[j])
    return finish(name, M, m, quads=False, sharp=sharp)
def slab(name, g, z0, z1, m, r=0, **k): return solid(name, g, cst(z1), cst(z0), m, 1.4, (.15, .5) if r else (), None, r=r, quads=False, **k)
def rect(cx, cy, w, h, rot=0): return affinity.rotate(box(cx-w/2, cy-h/2, cx+w/2, cy+h/2), rot)
U = unary_union

def carve(ob, add=(), cut=()):
    """boolean features (geom, z0, z1) or objects into a part, then restore its exact mirror normals"""
    me = ob.data
    if 'custom_normal' in me.attributes: me.attributes.remove(me.attributes['custom_normal'])
    m = me.materials[0]; T = []
    for op, L in (('UNION', add), ('DIFFERENCE', cut)):
        for g in L:
            if isinstance(g, tuple):
                for p in polys(g[0]): T.append((op, solid('tmp', p, cst(g[2]), cst(g[1]), m, 1.2, (), None, quads=False, color=marble if m == PEARL else None)))
            else: c = g.copy(); c.data = g.data.copy(); c.data.materials.clear(); c.data.materials.append(m); bpy.context.scene.collection.objects.link(c); T.append((op, c))
    for op, t in T:
        k = ob.modifiers.new('b', 'BOOLEAN'); k.operation = op; k.object = t; k.solver = 'EXACT'
    bpy.context.view_layer.update(); nm = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob.modifiers.clear(); ob.data = nm
    for _, t in T: bpy.data.objects.remove(t)
    if 'custom_normal' in nm.attributes: nm.attributes.remove(nm.attributes['custom_normal'])
    bm = bmesh.new(); bm.from_mesh(nm); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    for f in bm.faces: f.smooth = True; f.material_index = 0
    for e in bm.edges: e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(38))
    print('carved', ob.name, 'open edges', sum(not e.is_manifold for e in bm.edges)); bm.to_mesh(nm); bm.free()
    if ob.name in EXACT: exact_normals(ob, EXACT[ob.name][0], rim=EXACT[ob.name][1], tol=.5)
obj = bpy.data.objects
Z = 4.5                     # board top; board bottom 1.5 rests on the case ledge
bc = {n: p.centroid for n, p in BTN.items()}

# --- display stack: crystal > printed bezel > LCD > backlight, contacts along the top edge ---
inlens = LENS.buffer(-1)
slab('LCDCell_Glass', LCD.buffer(3.5).union(rect(129, 218, 62, 8)).intersection(inlens), 21, 23.95, GLS, .3)
slab('LCDCell_Pins', U([rect(102+i*2.4, 217.5, 1.2, 4) for i in range(23)]).intersection(inlens), 20.9, 21.1, GOLD)
slab('EL_Sheet', LCD.buffer(1), 19.6, 20.95, EL, .2); slab('EL_Tab', U([rect(94, 270, 6, 8), rect(163, 270, 6, 8)]), 19.5, 20, COP)
for q, x in (('A', 94), ('B', 163)): tube('EL_Leg'+q, [(x, 271.5, 19.7), (x, 271.5, 15), (x, 271.5, 9), (x, 271.5, Z+.15)], .7, COP)
slab('Zebra_Strips', rect(129.6, 217.5, 58, 3.2), Z+.2, 20.9, ZEB, .3)
slab('Zebra_Lines', U([rect(102+i*2.4, 217.5, 1, 3.5) for i in range(23)]), Z+.16, 20.92, CHIP)

# --- buttons: flange under the faceplate keeps them captive, silicone ring seals each hole ---
flange = {n: p.buffer(3).intersection(PLATE.buffer(-1)).union(p) for n, p in BTN.items()}
for n, p in BTN.items():
    slab('Button_'+n+'_Flange', flange[n], 12.1, 13.75, BTNM, .3)
    e = p.buffer(.65).exterior; tube('Seal_'+n, [(*e.interpolate(i/90, True).coords[0], 18) for i in range(90)], .6, GASK, closed=True, n=8)

# --- keypad flex with metal domes, plugged into the board connector ---
loop_ = ell(129, 252, 74, 50).exterior
fx = U([LineString(loop_.coords).buffer(4.2)]+[c.buffer(8) for c in bc.values()]+[LineString([(c.x, c.y), shapely.ops.nearest_points(loop_, c)[0].coords[0]]).buffer(4.5) for c in bc.values()]+[rect(129, 205, 24, 14)]).buffer(2).buffer(-2)
slab('Flex_Sheet', fx, 8.5, 9.3, FLEX, .2)
slab('Flex_Traces', U([LineString(ell(129, 252, 74+d, 50+d).exterior.coords).buffer(.35) for d in (-2.4, -.8, .8, 2.4)]).union(U([c.buffer(7.4).difference(c.buffer(6.9)) for c in bc.values()])), 9.2, 9.45, COP)
slab('Flex_Fingers', U([rect(120+i*2.6, 204, 1.3, 6) for i in range(8)]), 8.35, 8.6, GOLD)
for n, c in bc.items(): lathe('Flex_Dome_'+n, c.x, c.y, [(0, 12.08), (2, 11.95), (4, 11.4), (5.6, 10.5), (6.4, 9.6), (6.4, 9.2), (0, 9.2)], TIN, 40)

# --- spacer frame: carries the flex, locates the board with three pegs, supports the two lower buttons ---
PEG = ((57, 252), (201, 252), (129, 306.5))
frame = ell(129, 252, 79.3, 59.3).difference(ell(129, 252, 67, 47)).union(U([bc[n].buffer(8) for n in ('Wave', 'Help')])).difference(rect(129, 204, 28, 20))
slab('Frame_Ring', frame, Z+.2, 8.48, HOLD, .3); slab('Frame_Pegs', U([Point(p).buffer(2.2) for p in PEG]), 1.6, Z+.4, HOLD)

# --- main board ---
pcb = ell(129, 252, 78.5, 58.5).difference(U([Point(p).buffer(2.45) for p in PEG]))
slab('PCB_Board', pcb, 1.5, Z, PCBM)
slab('PCB_LCDPads', U([rect(102+i*2.4, 217.5, 1.3, 4) for i in range(23)]), Z-.2, Z+.18, GOLD)
slab('PCB_ELPads', U([Point(x, 271.5).buffer(1.9) for x in (94, 163)]), Z-.2, Z+.18, GOLD)
slab('PCB_ZIF', rect(129, 204, 24, 7), Z-.1, 8.3, HOLD, .3); slab('PCB_ZIFPins', U([rect(120+i*2.6, 204, 1.1, 8.6) for i in range(8)]), Z-.1, 8.36, TIN)
qx, qy = 146, 246
pins = [rect(qx-9+i*2, qy+s*12.6, 1, 3.6) for i in range(10) for s in (-1, 1)]+[rect(qx+s*12.6, qy-9+i*2, 3.6, 1) for i in range(10) for s in (-1, 1)]
slab('PCB_QFP', rect(qx, qy, 22, 22), Z+.5, Z+5, CHIP, .5); slab('PCB_QFPPins', U(pins), Z-.1, Z+1.2, TIN); slab('PCB_QFPMark', U([Point(qx-8, qy+8).buffer(1), FM.flat('TMX', qx, qy-3, 4, bold=.12), FA.flat('M851 9912', qx, qy+3, 2.6)]), Z+4.9, Z+5.12, SILK)
lathe('PCB_COB', 103, 246, [(0, Z+5), (3, Z+4.9), (6.5, Z+4.2), (9.5, Z+2.6), (11.4, Z+.8), (11.8, Z-.1), (0, Z-.1)], CHIP, 60)
slab('PCB_COBRing', Point(103, 246).buffer(14.2).difference(Point(103, 246).buffer(13.4)), Z-.1, Z+.12, SILK)
slab('PCB_SOP', rect(88, 228, 12, 9), Z+.4, Z+3.6, CHIP, .4); slab('PCB_SOPPins', U([rect(83.5+i*3, 228+s*5.8, 1.2, 3) for i in range(4) for s in (-1, 1)]), Z-.1, Z+1, TIN)
tube('PCB_Crystal', [(166, 224, Z+2.6), (166.2, 224, Z+2.6), (180, 230, Z+2.6), (180.2, 230.1, Z+2.6)], 2.6, TIN, n=20); tube('PCB_CrystalLegA', [(166, 223, Z+2.4), (161.5, 221.5, Z+1), (160.8, 221.4, Z)], .45, TIN); tube('PCB_CrystalLegB', [(166, 225, Z+2.4), (161, 224.5, Z+1), (160.4, 224.4, Z)], .45, TIN)
lathe('PCB_InductorCore', 173, 262, [(0, Z+5.4), (6.8, Z+5.4), (7, Z+5.1), (7, Z+4.3), (4.5, Z+4.3), (4.5, Z+1.2), (7, Z+1.2), (7, Z), (0, Z)], CHIP, 48)
tube('PCB_InductorCoil', [(173+5.6*math.cos(t), 262+5.6*math.sin(t), Z+1.6+2.4*t/(2*math.pi*7)) for t in np.linspace(0, 2*math.pi*7, 240)], .34, COP, n=6)
passive = [(120, 232, 0), (120, 238, 0), (120, 260, 90), (125, 260, 90), (84, 258, 0), (84, 264, 0), (92, 264, 0), (132, 228, 90), (127, 228, 90), (152, 268, 0), (152, 226.5, 0), (76, 242, 90), (76, 251, 90), (164, 246, 90), (170, 246, 90), (84, 276, 0), (176, 276, 0), (122, 283, 0), (134, 283, 0), (103, 212, 0), (186, 241, 0)]
for nm, m, sel in (('Caps', CAPM, 0), ('Resistors', CHIP, 1)):
    L = [p for i, p in enumerate(passive) if i % 2 == sel]
    slab('PCB_'+nm, U([rect(x, y, 3.2, 2.8, a) for x, y, a in L]), Z+.1, Z+2.4-.8*sel, m, .2)
    slab('PCB_'+nm+'Ends', U([affinity.rotate(rect(x+s*2.2, y, 1.4, 3), a, origin=(x, y)) for x, y, a in L for s in (-1, 1)]), Z-.1, Z+2.5-.8*sel, TIN, .2)
def route(a, b):      # 45-degree autorouter look
    (x0, y0), (x1, y1) = a, b; dx, dy = x1-x0, y1-y0; d = min(abs(dx), abs(dy)); mx, my = x0+math.copysign(d, dx), y0+math.copysign(d, dy); return [a, (mx, my), b]
tr, via = [], []
for i in range(10):
    tr += [route((qx-9+i*2, qy-14), (106+i*4.8, 220)), route((qx-9+i*2, qy+14), (103+i*5, 278)), route((qx+14, qy-9+i*2), (184-abs(i-5)*2, 232+i*4.6))]
    tr.append(route((103+13*math.cos(i*.63), 246+13*math.sin(i*.63)), (74+i*7, 224+(i % 3)*22+(i*13 % 11))))
for i in range(8): tr.append(route((120+i*2.6, 208.5), (118+i*3.2, 224)))
tr += [route((94, 271.5), (166, 262)), route((163, 271.5), (170, 270))]
for x, y, a in passive: tr.append(route((x, y), (x+rnd.uniform(-16, 16), y+rnd.uniform(-12, 12)))); via.append(tr[-1][-1])
via += [t[-1] for t in tr[2::4]]
inner = pcb.intersection(ell(129, 252, 66.5, 46.5)); lines = lambda T, w, g: U([LineString(t).buffer(w) for t in T if t[0] != t[-1]]).intersection(g)
slab('PCB_TracesFront', lines(tr, .42, inner), Z-.2, Z+.1, TRC)
slab('PCB_Vias', U([Point(v).buffer(1.05).difference(Point(v).buffer(.45)) for v in via]).intersection(inner), 1.55, Z+.13, GOLD)
slab('PCB_Silk', U([FA.flat('U1', 131, 256, 2.6), FA.flat('U2', 97, 223, 2.6), FA.flat('X1', 176, 222, 2.6), FA.flat('L1', 173, 252.5, 2.6), FM.flat('TMX-50M', 129, 294, 2.6, bold=.08)]).intersection(inner), Z-.1, Z+.14, SILK)
# battery side
bx, by = 128, 252; BZ = ((183, 238), (183, 266)); LEG = (66, 252); bin_ = BCAV.buffer(-1.5)
back = [[(60+i*6, 215+(i % 4)*4), (66+i*6, 221+(i % 4)*4), (66+i*6, 262+(i*7 % 19)), (74+i*5.5, 270+(i*7 % 19)), (74+i*5.5, 290)] for i in range(20)]
slab('PCB_TracesBack', lines(back, .5, bin_), 1.4, 1.7, TRC)
slab('PCB_BackPads', U([Point(bx, by).buffer(9).difference(Point(bx, by).buffer(6)), Point(bx, by).buffer(4)]+[Point(p).buffer(2.6) for p in (*BZ, LEG)]+[Point(84+i*7.4, 288-(abs(i-6)**2)*.42).buffer(1.5) for i in range(13)]).intersection(bin_), 1.3, 1.7, GOLD)
tube('PCB_BatterySpring', [(bx+(8-4.5*t)*math.cos(t*20), by+(8-4.5*t)*math.sin(t*20), 1.4-3.35*t) for t in np.linspace(0, 1, 90)], .55, GOLD, n=8)      # compressed, presses on the - cap

# --- power: CR2025 = 20 x 2.5 mm, can (+) faces the back cover, strap brings + up to the board ---
b0 = -3.5
hold = BCAV.buffer(-.3).difference(Point(bx, by).buffer(50.4, 48)).difference(U([Point(p).buffer(3) for p in BZ]+[Point(LEG).buffer(2.2)]))
slab('Holder_Ring', hold, -14.4, 1.2, HOLD, .5)
lathe('Battery_Can', bx, by, [(0, b0-11.5), (47.5, b0-11.5), (49.2, b0-11), (50, b0-9.8), (50, b0-1.4), (49.4, b0-.7), (47.6, b0-.5), (46.2, b0-.9), (46.2, b0-3), (0, b0-3)], BATM, 128, 40)
lathe('Battery_Seal', bx, by, [(46.4, b0-1.2), (46.2, b0-.4), (45, b0-.3), (44.6, b0-1), (44.6, b0-3), (46.4, b0-3), (46.4, b0-1.2)], CHIP, 128); lathe('Battery_Cap', bx, by, [(0, b0-3), (44.8, b0-3), (44.8, b0-.8), (44, b0+.5), (42.5, b0+1), (0, b0+1)], BATM, 128, 40)
slab('Battery_Mark', mir(U([FM.flat('CR2025', bx, by-12, 9.5, bold=.35), FA.flat('LITHIUM CELL', bx, by+10, 5), FA.flat('3V', bx, by+21, 7.5), stroke([(bx-5, by-30), (bx+5, by-30)], 2), stroke([(bx, by-35), (bx, by-25)], 2)])), b0-11.55, b0-11.3, STLD)
clip = U([rect(127, by, 122, 7), rect(67, by, 8, 14), rect(187, by, 7, 11), Point(bx, by).buffer(7)]).buffer(1.2).buffer(-1.2).difference(U([rect(bx-31, by, 26, 2), rect(bx+31, by, 26, 2)]))
slab('Clip_Strap', clip, -15.95, -15.02, GOLD, .2); tube('Clip_Leg', [(*LEG, -15.4), (*LEG, -10), (*LEG, -4), (*LEG, 1.32)], 1.2, GOLD, n=12)

# --- back cover: gasket squeezed between ledge and cover, piezo glued to the cover, two contact springs ---
g = ell(128, 252, 78, 58).exterior; tube('Gasket_Ring', [(*g.interpolate(i/260, True).coords[0], -19.7) for i in range(260)], 1.82, GASK, closed=True, n=16)
lathe('Buzzer_Disc', bx, by, [(0, -25.86), (33, -25.86), (33, -24.9), (0, -24.9)], GOLD, 96); lathe('Buzzer_Ceramic', bx, by, [(0, -24.9), (23.4, -24.9), (23.4, -24.2), (23, -24), (0, -24)], CERA, 96); lathe('Buzzer_Electrode', bx, by, [(0, -24.1), (19, -24.1), (19, -23.75), (0, -23.75)], TIN, 96)
slab('Buzzer_LeadA', stroke([(156, 246), BZ[0]], 2.4).union(Point(BZ[0]).buffer(2.7)), -25.86, -25.4, GOLD); slab('Buzzer_LeadB', Point(BZ[1]).buffer(2.7), -25.86, -25.4, GOLD)
tube('Buzzer_Wire', [(141, 260, -23.7), (146, 261, -22.6), (155, 262.5, -22.3), (166, 264, -22.8), (176, 265.2, -24.4), (181.5, 266, -25.3)], .5, GASK)
for q, (x, y) in zip('AB', BZ): tube('Buzzer_Spring'+q, [(x+1.8*math.cos(t), y+1.8*math.sin(t), -25.1+26.0*t/(2*math.pi*11)) for t in np.linspace(0, 2*math.pi*11, 240)], .4, GOLD, n=6)
for i, (x, y) in enumerate(SCREWS):
    P = [(0, -2.2), (1.2, -2.4)]
    for j in range(14): P += [(2.7, -3-j*1.3), (1.9, -3.6-j*1.3)]
    lathe(f'Screw_{i+1}_Thread', x, y, P+[(2.2, -21.6), (2.2, -24.5), (0, -24.5)], SCR, 32)

# --- gate hinge: case lug sits in a slot of the gate, pin runs through both, torsion spring closes the gate ---
PV = (178, 107.5); lug = stroke([PV, (148, 124)], 14, 1).union(Point(PV).buffer(8.5))
swept = U([affinity.rotate(lug, -k, origin=PV) for k in range(0, 31, 2)]+[affinity.translate(affinity.rotate(lug, -22, origin=PV), -40*t, 13*t) for t in np.linspace(0, 1, 31)]).buffer(.5)      # room to swing, and open at the hinge end: opened 22 degrees, the gate slides off the lug into the loop
hr = [float(H(np.array([PV[0]*1.]), np.array([PV[1]]), s)[0]) for s in (1, -1)]
lathe('Hinge_Pin', *PV, [(0, -15), (2, -15), (2, 10.9), (0, 10.9)], SCR, 32)
lathe('Rivet_Front', *PV, [(0, 10.95), (5.8, 10.95), (5.8, hr[0]-1), (5.2, hr[0]-.2), (3, hr[0]+.5), (0, hr[0]+.8)], SCR, 48); lathe('Rivet_Back', *PV, [(0, -hr[1]-.8), (3, -hr[1]-.5), (4.6, -hr[1]+.2), (5, -hr[1]+1), (5, -15.05), (0, -15.05)], SCR, 48)
tube('Hinge_Spring', [(PV[0]+3.8, PV[1], z) for z in (.5, 2, 4)]+[(PV[0]+3.8*math.cos(t), PV[1]+3.8*math.sin(t), 4.6+4.9*t/(2*math.pi*6)) for t in np.linspace(0, 2*math.pi*6, 200)]+[(PV[0]+5.7, PV[1], 9.5)], .45, TIN, n=8)

# --- cut the housings ---
SHOULDER = U([fx.buffer(.8), BTNS.buffer(1.7)]+[f.buffer(.6) for f in flange.values()])
boss = U([Point(p).buffer(8.5) for p in SCREWS]).difference(ell(128, 252, 80.3, 60.3))
carve(obj['Case'], add=[(boss, -21.35, -17), (lug, -3, 3)],
      cut=[(BCAV, -23, 2), (FCAV, 1.5, 15), (SHOULDER, 8.5, 15), (U([Point(p).buffer(1.95) for p in SCREWS]), -23, -1.5), (Point(PV).buffer(2.15), -5, 5), (Point(PV[0]+3.8, PV[1]).buffer(.6), 0, 5)])
carve(obj['Gate'], cut=[(swept, -3.6, 3.6), (Point(PV).buffer(2.15), -16, 4), (Point(PV).buffer(5), 3.5, 11.5), (Point(PV[0]+5.4, PV[1]).buffer(1), 3.5, 11), (Point(PV).buffer(6), 10.9, 40), (Point(PV).buffer(5.2), -40, -15)])
carve(obj['Rubber_Fin'], cut=[obj['Spike_1'], obj['Spike_2'], obj['Spike_3']])
slab('Seal_Face', PLATE.buffer(-.8).difference(U([SHOULDER, FCAV]).buffer(.3)), 13.8, 14, GASK)

# --- exploded-view offsets (px): longest prefix wins ---
EXP = {'Crystal': (0, 0, 272), 'Bezel': (0, 0, 238), 'Faceplate': (0, 0, 205), 'Print': (0, 0, 205), 'Seal': (0, 0, 191), 'Button': (0, 0, 172), 'Label': (0, 0, 172), 'LCD_': (0, 0, 150),
       'LCDCell': (0, 0, 134), 'EL_': (0, 0, 118), 'Zebra': (0, 0, 102), 'Flex': (0, 0, 82), 'Frame': (0, 0, 66), 'PCB': (0, 0, 46), 'Holder': (0, 0, -34), 'Battery': (0, 0, -62), 'Clip': (0, 0, -88),
       'Gasket': (0, 0, -108), 'Buzzer': (0, 0, -132), 'Back_': (0, 0, -162), 'Screw': (0, 0, -205), 'Rubber_Fin': (24, 44, 0), 'Rubber_Wedge': (-30, -36, 0),
       'Spike_1': (23.5, 74, 0), 'Spike_2': (30.6, 74, 0), 'Spike_3': (32.4, 74, 0), 'Gate': (42, 3, 70), 'Hinge_Spring': (42, 3, 112), 'Hinge_Pin': (42, 3, 136),
       'Rivet_Front': (42, 3, 166), 'Rivet_Back': (42, 3, -60), 'Gate_': (0, 0, 0)}      # Gate_* are children of Gate
for o in bpy.context.scene.objects:
    k = max((k for k in EXP if o.name.startswith(k)), key=len, default=None)
    if k: x, y, z = EXP[k]; o['explode'] = (x*S, -y*S, z*S); o['hinge'] = k.startswith(('Hinge', 'Rivet', 'Gate'))
