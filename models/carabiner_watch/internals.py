# Imagined internals; executed by build.py in "internals" mode. Heights are px (0.2 mm), + = towards the display.
import random
rnd = random.Random(7)
CAV = ell(129, 252, 79, 56)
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

solid('Case_Ledge', RECESS.union(STEEL).buffer(.6).difference(CAV), cst(2), cst(-2), PEARL, 1.4, (.15, .5, 1.1), None, r=.8, color=marble)

# --- display stack ---
slab('LCDCell_Glass', LCD.buffer(3.5), 20.5, 23, GLS, .4)
slab('LCDCell_Edge', U([rect(129, 274.2, 62, 5), rect(129, 219.2, 46, 5)]), 20.5, 22, GLS, .3)
slab('LCDCell_Pins', U([rect(100.5+i*3, 275, 1.4, 2.6) for i in range(20)]+[rect(108+i*3, 218.4, 1.4, 2.6) for i in range(15)]), 21.9, 22.3, GOLD)
slab('EL_Sheet', LCD.buffer(1.5), 17.5, 18.6, EL, .3); slab('EL_Tab', U([rect(94, 270, 6, 9), rect(163, 270, 6, 9)]), 17.6, 18.2, COP)
slab('Zebra_Strips', U([rect(129, 275, 62, 3.4), rect(129, 218.6, 46, 3.4)]), 9.5, 17, ZEB, .4)
slab('Zebra_Lines', U([rect(99.5+i*2, 275, .8, 3.7) for i in range(30)]+[rect(107+i*2, 218.6, .8, 3.7) for i in range(23)]), 9.3, 17.15, CHIP)

# --- keypad flex with metal domes ---
bc = {n: p.centroid for n, p in BTN.items()}
loop_ = ell(129, 252, 74, 50).exterior
fx = U([LineString(loop_.coords).buffer(4.2)]+[c.buffer(9.5) for c in bc.values()]+[LineString([(c.x, c.y), shapely.ops.nearest_points(loop_, c)[0].coords[0]]).buffer(4.5) for c in bc.values()]+[rect(129, 205, 24, 14)]).buffer(2).buffer(-2)
slab('Flex_Sheet', fx, 11, 11.8, FLEX, .2)
slab('Flex_Traces', U([LineString(ell(129, 252, 74+d, 50+d).exterior.coords).buffer(.35) for d in (-2.4, -.8, .8, 2.4)]).union(U([c.buffer(8.6).difference(c.buffer(7.9)) for c in bc.values()])), 11.7, 11.95, COP)
slab('Flex_Fingers', U([rect(120+i*2.6, 201, 1.3, 5) for i in range(8)]), 11.7, 12, GOLD)
for n, c in bc.items(): lathe('Flex_Dome_'+n, c.x, c.y, [(0, 14.6), (2, 14.5), (4, 13.9), (5.6, 13), (6.6, 12.1), (6.6, 11.7)], TIN, 40)

# --- main board ---
pcb = CAV.buffer(-3).difference(U([Point(p).buffer(3) for p in ((66, 252), (192, 252), (129, 303))]+[rect(129, 197, 26, 6)])).buffer(-.5).buffer(.5)
Z = 4.5; slab('PCB_Board', pcb, 1.5, Z, PCBM, .3)
slab('PCB_MountRings', U([Point(p).buffer(4.6).difference(Point(p).buffer(3.1)) for p in ((66, 252), (192, 252), (129, 303))]).intersection(pcb), 1.35, Z+.15, GOLD)
slab('PCB_LCDPads', U([rect(100.5+i*3, 275, 1.6, 4) for i in range(20)]+[rect(108+i*3, 218.6, 1.6, 4) for i in range(15)]), Z-.2, Z+.18, GOLD)
qx, qy = 146, 246
pins = [rect(qx-9+i*2, qy+s*12.6, 1, 3.6) for i in range(10) for s in (-1, 1)]+[rect(qx+s*12.6, qy-9+i*2, 3.6, 1) for i in range(10) for s in (-1, 1)]
slab('PCB_QFP', rect(qx, qy, 22, 22), Z+.5, Z+5, CHIP, .5); slab('PCB_QFPPins', U(pins), Z-.1, Z+1.2, TIN); slab('PCB_QFPMark', U([Point(qx-8, qy+8).buffer(1), FM.flat('TMX', qx, qy-3, 4, bold=.12), FA.flat('M851 9912', qx, qy+3, 2.6)]), Z+4.9, Z+5.12, SILK)
lathe('PCB_COB', 103, 246, [(0, Z+5), (3, Z+4.9), (6.5, Z+4.2), (9.5, Z+2.6), (11.4, Z+.8), (11.8, Z-.1)], CHIP, 60)
slab('PCB_COBRing', Point(103, 246).buffer(14.2).difference(Point(103, 246).buffer(13.4)), Z-.1, Z+.12, SILK)
slab('PCB_SOP', rect(88, 224, 12, 9), Z+.4, Z+3.6, CHIP, .4); slab('PCB_SOPPins', U([rect(83.5+i*3, 224+s*5.8, 1.2, 3) for i in range(4) for s in (-1, 1)]), Z-.1, Z+1, TIN)
tube('PCB_Crystal', [(166, 224, Z+2.6), (166.2, 224, Z+2.6), (180, 230, Z+2.6), (180.2, 230.1, Z+2.6)], 2.7, TIN, n=20); tube('PCB_CrystalLegA', [(166, 223, Z+2.4), (161, 221, Z+1), (160, 220.6, Z)], .45, TIN); tube('PCB_CrystalLegB', [(166, 225, Z+2.4), (161, 224, Z+1), (160, 223.6, Z)], .45, TIN)
lathe('PCB_InductorCore', 173, 262, [(0, Z+5.4), (6.8, Z+5.4), (7, Z+5.1), (7, Z+4.3), (4.5, Z+4.3), (4.5, Z+1.2), (7, Z+1.2), (7, Z)], CHIP, 48)
tube('PCB_InductorCoil', [(173+5.6*math.cos(t), 262+5.6*math.sin(t), Z+1.6+2.4*t/(2*math.pi*7)) for t in np.linspace(0, 2*math.pi*7, 240)], .34, COP, n=6)
passive = [(120, 232, 0), (120, 238, 0), (120, 260, 90), (125, 260, 90), (84, 262, 0), (84, 268, 0), (92, 262, 0), (132, 226, 90), (127, 226, 90), (152, 268, 0), (152, 226, 0), (76, 240, 90), (76, 249, 90), (164, 246, 90), (170, 246, 90), (110, 285, 0), (150, 286, 0), (122, 290, 0), (138, 290, 0), (103, 212, 0), (155, 211, 0)]
for nm, m, sel in (('Caps', CAPM, 0), ('Resistors', CHIP, 1)):
    L = [p for i, p in enumerate(passive) if i % 2 == sel]
    slab('PCB_'+nm, U([rect(x, y, 3.2, 2.8, a) for x, y, a in L]), Z+.1, Z+2.4-.8*sel, m, .2)
    slab('PCB_'+nm+'Ends', U([affinity.rotate(rect(x+s*2.2, y, 1.4, 3), a, origin=(x, y)) for x, y, a in L for s in (-1, 1)]), Z-.1, Z+2.5-.8*sel, TIN, .2)
def route(a, b):      # 45-degree autorouter look
    (x0, y0), (x1, y1) = a, b; dx, dy = x1-x0, y1-y0; d = min(abs(dx), abs(dy)); mx, my = x0+math.copysign(d, dx), y0+math.copysign(d, dy); return [a, (mx, my), b]
tr, via = [], []
for i in range(10):
    tr += [route((qx-9+i*2, qy+14), (103+i*5, 272)), route((qx-9+i*2, qy-14), (112+i*4, 221.5)), route((qx+14, qy-9+i*2), (184-abs(i-5)*2, 232+i*4.6))]
    tr.append(route((103+13*math.cos(i*.63), 246+13*math.sin(i*.63)), (74+i*7, 222+(i % 3)*25+(i*13 % 11))))
for x, y, a in passive: tr.append(route((x, y), (x+rnd.uniform(-16, 16), y+rnd.uniform(-12, 12)))); via.append(tr[-1][-1])
via += [t[-1] for t in tr[2::4]]
inner = pcb.buffer(-2); lines = lambda T, w: U([LineString(t).buffer(w) for t in T if t[0] != t[-1]]).intersection(inner)
slab('PCB_TracesFront', lines(tr, .42), Z-.2, Z+.1, TRC)
slab('PCB_Vias', U([Point(v).buffer(1.05).difference(Point(v).buffer(.45)) for v in via]).intersection(inner), 1.35, Z+.16, GOLD)
slab('PCB_Silk', U([FA.flat('REV.B', 188, 262, 0.01+3, 90), FA.flat('U1', 131, 256, 2.6), FA.flat('U2', 97, 219, 2.6), FA.flat('X1', 176, 222, 2.6), FA.flat('L1', 173, 252.5, 2.6), FM.flat('TMX-50M MAIN', 129, 296.5, 3, bold=.08)]).intersection(inner), Z-.1, Z+.14, SILK)
# battery side of the board
back = [[(60+i*6, 215+(i % 4)*4), (66+i*6, 221+(i % 4)*4), (66+i*6, 262+(i*7 % 19)), (74+i*5.5, 270+(i*7 % 19)), (74+i*5.5, 290)] for i in range(20)]
slab('PCB_TracesBack', lines(back, .5), 1.4, 1.7, TRC)
slab('PCB_BackPads', U([Point(128, 252).buffer(9).difference(Point(128, 252).buffer(6)), Point(128, 252).buffer(4)]+[Point(78+i*8, 288-abs(i-6)*-.1-(abs(i-6.2)**2)*.42).buffer(1.7) for i in range(13)]), 1.3, 1.7, GOLD)
tube('PCB_BatterySpring', [(128+(8-4.5*t)*math.cos(t*20), 252+(8-4.5*t)*math.sin(t*20), 1.4-6*t) for t in np.linspace(0, 1, 90)], .55, GOLD, n=8)

# --- power ---
bx, by = 128, 252
ring = CAV.buffer(-2).difference(Point(bx, by).buffer(51.2, 48))
slab('Holder_Ring', ring.union(Point(bx, by).buffer(52.6, 48).difference(Point(bx, by).buffer(51, 48))).intersection(CAV.buffer(-.5)), -10, 0, HOLD, .8)
slab('Holder_Pocket', U([rect(66, 252, 9, 24), rect(192, 252, 9, 24)]), -11.2, -9.8, HOLD, .5)
lathe('Battery_Can', bx, by, [(0, -11.5), (47.5, -11.5), (49.2, -11), (50, -9.8), (50, -1.4), (49.4, -.7), (47.6, -.5), (46.2, -.9)], BATM, 128, 40)
lathe('Battery_Seal', bx, by, [(46.4, -1.2), (46.2, -.4), (45, -.3), (44.6, -1)], CHIP, 128); lathe('Battery_Cap', bx, by, [(44.8, -.8), (44, .5), (42.5, 1), (0, 1)], BATM, 128, 40)
slab('Battery_Mark', mir(U([FM.flat('CR2025', bx, by-8, 9.5, bold=.35), FA.flat('LITHIUM CELL', bx, by+6, 5), FA.flat('3V', bx, by+17, 7.5), stroke([(bx-5, by-26), (bx+5, by-26)], 2), stroke([(bx, by-31), (bx, by-21)], 2)])), -11.7, -11.3, STLD)
clip = U([rect(bx, by, 122, 7), rect(bx-59, by, 8, 15), rect(bx+59, by, 8, 15), Point(bx, by).buffer(10)]).buffer(1.5).buffer(-1.5).difference(U([Point(bx, by).buffer(4.5), rect(bx-31, by, 26, 2), rect(bx+31, by, 26, 2)]))
slab('Clip_Strap', clip, -13, -12, GOLD, .25)
g = ell(128, 252, 78.5, 58.5).exterior; tube('Gasket_Ring', [(*g.interpolate(i/260, True).coords[0], -15.5) for i in range(260)], 1.7, GASK, closed=True, n=12)
lathe('Buzzer_Disc', bx, by, [(0, -16.8), (33, -16.8), (33, -15.8), (0, -15.8)], GOLD, 96); lathe('Buzzer_Ceramic', bx, by, [(0, -14.8), (23, -14.8), (23.4, -15.1), (23.4, -15.9)], CERA, 96); lathe('Buzzer_Electrode', bx, by, [(0, -14.55), (19, -14.55), (19, -14.9)], TIN, 96)
tube('Buzzer_Spring', [(bx+12+3*math.cos(t), by+3*math.sin(t), -14.5+t*.12) for t in np.linspace(0, 2*math.pi*5, 90)], .4, GOLD, n=6)
for i, (x, y) in enumerate(SCREWS):
    P = [(0, 6.5), (1.2, 6.2)]
    for j in range(14): P += [(2.7, 5.6-j*1.3), (1.9, 5-j*1.3)]
    lathe(f'Screw_{i+1}_Thread', x, y, P+[(2.2, -14), (2.2, -20)], SCR, 32)
# --- gate hinge ---
tube('Hinge_Spring', [(178+3.6*math.cos(t), 107.5+3.6*math.sin(t), -8+16*t/(2*math.pi*8)) for t in np.linspace(0, 2*math.pi*8, 260)]+[(188, 103.5, 8), (199, 98, 8)], .6, TIN, n=8)
tube('Hinge_Pin', [(178, 107.5, -14), (178, 107.5, 14)], 2, SCR, n=24)

# --- exploded-view offsets (px): longest prefix wins ---
EXP = {'Crystal': (0, 0, 272), 'Bezel': (0, 0, 238), 'Faceplate': (0, 0, 205), 'Print': (0, 0, 205), 'Button': (0, 0, 177), 'Label': (0, 0, 177), 'LCD_': (0, 0, 148),
       'LCDCell': (0, 0, 130), 'EL_': (0, 0, 113), 'Zebra': (0, 0, 99), 'Flex': (0, 0, 79), 'PCB': (0, 0, 48), 'Holder': (0, 0, -38), 'Battery': (0, 0, -66), 'Clip': (0, 0, -92),
       'Gasket': (0, 0, -112), 'Buzzer': (0, 0, -134), 'Back_': (0, 0, -162), 'Screw': (0, 0, -205), 'Rubber_Fin': (24, 44, 0), 'Rubber_Wedge': (-30, -36, 0),
       'Spike_1': (34, 74, 0), 'Spike_2': (38, 72, 0), 'Spike_3': (42, 70, 0), 'Gate': (-20, -48, 0), 'Hinge_Spring': (-20, -48, 45), 'Hinge_Pin': (-20, -48, -40),
       'Rivet_Front': (0, 0, 75), 'Rivet_Back': (0, 0, -70), 'Gate_': (0, 0, 0)}      # rivets and Gate_* are children of Gate
for o in bpy.context.scene.objects:
    k = max((k for k in EXP if o.name.startswith(k)), key=len, default=None)
    if k: x, y, z = EXP[k]; o['explode'] = (x*S, -y*S, z*S)
