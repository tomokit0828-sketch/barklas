"""Checks the pack against published load-carriage findings (sources in ERGONOMICS.md).   python ergo_check.py radio_pack.blend

Masses are ASSUMED build weights for a real version; geometry is measured from the model.
"""
import math, os, sys
import bpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
import physics as P

BODY, CARGO = 65., 4.0                      # wearer kg, contents of the bag kg
KG = dict(Radio=1.5, Antenna=.15, Handset=.3, Frame=.9, Back_Harness=1.0, Mech_Spine=.6, Bag=.6, Side_Pouch=.2, Side_Box=.5, Cylinder=1.2, Suspension=.9)          # assumed; Suspension includes two .2 kg screw drives
CELLS = 1.3                                 # both batteries
STEP, HIP = 1.875, 3.0                      # steps/s at 5.6 km/h, hip half-amplitude cm
RATIO = 1.89                                # step rate / natural frequency of the sprung load

bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; H.use(sc.get("wearer")); sc.frame_set(1); dg = bpy.context.evaluated_depsgraph_get()
pts, cen = {}, {}
for c in bpy.data.collections:
    if c.name not in KG: continue
    tot, acc = 0, np.zeros(3)
    for o in c.objects:
        e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles()
        v = np.array([H.local(o.matrix_world @ q.co)[:] for q in me.vertices]); t = np.array([q.vertices[:] for q in me.loop_triangles]); e.to_mesh_clear()
        pts[o.name] = v; a, b, d = v[t[:, 0]] - v[0], v[t[:, 1]] - v[0], v[t[:, 2]] - v[0]
        w = np.einsum("ij,ij->i", a, np.cross(b, d)) / 6; vol = w.sum()
        if abs(vol) > 1e-6 and not o.name.startswith("Power_Cell"): tot += abs(vol); acc += abs(vol) * (((a + b + d) / 4 * w[:, None]).sum(0) / vol + v[0])
    cen[c.name] = acc / tot
get = lambda p: np.concatenate([v for n, v in pts.items() if n.startswith(p)])
cells = get("Power_Cell_").mean(0) if any(n.startswith("Power_Cell") for n in pts) else cen["Radio"]
items = [(KG[k], cen[k], k) for k in cen] + [(CELLS, cells, "cells"), (CARGO, pts["Bag_Body"].mean(0), "cargo")]
M = sum(m for m, _, _ in items); com = sum(m * c for m, c, _ in items) / M
print(f"mass {M - CARGO:.1f} kg empty, {M:.1f} kg with {CARGO:.0f} kg cargo = {100 * M / BODY:.0f} % of {BODY:.0f} kg body mass")
print(f"load centre: {-com[1]:.1f} cm behind the back pad, {com[2]:.1f} cm from shoulder top, {com[0]:+.1f} cm sideways;  body centre line {H.MID} cm in front of the pad")
low = pts["Shoulder_Lower_L"]; o = low[np.argsort(low[:, 2])]; n = max(6, len(o) // 15); lo, hi = o[:n].mean(0), o[-n:].mean(0)
print(f"lower strap angle from vertical: {math.degrees(math.atan2(abs(hi[1] - lo[1]), hi[2] - lo[2])):.1f} deg (side view);  lower anchor {H.MID - lo[1]:.1f} cm behind body midline, z {lo[2]:.0f}")


def width(name, z0, z1, ax):
    v = pts[name]; s = v[(v[:, 2] > z0) & (v[:, 2] < z1)]; return np.ptp(s[:, ax])


print(f"shoulder pad width {width('Shoulder_Pad_R', -12, -8, 0):.1f} cm;  hip pad height {np.ptp(pts['Hip_Pad_R'][pts['Hip_Pad_R'][:, 1] < 6][:, 2]):.1f} cm")
L, R = get(tuple(f"Back_Pad_{i}L" for i in range(1, 6))), get(tuple(f"Back_Pad_{i}R" for i in range(1, 6)))
area = sum(np.ptp(v[:, 0]) * np.ptp(v[:, 2]) for k, v in pts.items() if k.startswith("Back_Pad"))
a = np.concatenate([L, R]); print(f"air channel {R[:, 0].min() - L[:, 0].max():.1f} cm wide;  pads cover {100 * area / (np.ptp(a[:, 0]) * np.ptp(a[:, 2])):.0f} % of the back panel")
A = np.concatenate([v for v in pts.values()]); print(f"width when worn {np.ptp(A[:, 0]):.1f} cm")
if "Suspension" in cen:
    m = sum(q for q, _, k in items if k not in ("Frame", "Back_Harness", "Mech_Spine", "Suspension")); r2 = RATIO ** 2; T = 1 / (r2 - 1)
    k = m * (2 * math.pi * STEP / RATIO) ** 2
    print(f"sprung payload {m:.1f} kg: total cord stiffness {k:.0f} N/m, natural {STEP / RATIO:.2f} Hz vs step {STEP} Hz")
    print(f"  undamped 1-DOF model: load bounce and accelerative force -{100 * (1 - T):.0f} %, travel +/-{HIP * r2 / (r2 - 1):.1f} cm")
    print(f"  adjusted: {P.stiffness(4):.0f} N/m at 4 km/h to {P.stiffness(6.4):.0f} N/m at 6.4 km/h (physics.py uses {P.M_LOAD} kg)"); assert abs(m - P.M_LOAD) < .1
cost = lambda kg: 1 + 1.96 * (kg / BODY) ** 1.36          # walking cost relative to no load, resting cost excluded (LCDA backpacking equation, Looney et al. 2022)
print(f"walking cost: +{100 * (cost(M - CARGO) - 1):.0f} % empty, +{100 * (cost(M) - 1):.0f} % with cargo;  1 kg less saves {100 * (1 - cost(M - 1) / cost(M)):.1f} %;  the {KG['Suspension']} kg suspension itself costs {100 * (cost(M) / cost(M - KG['Suspension']) - 1):.1f} %")
print(f"vertical load on the shoulders {M * 9.81 * .7:.0f} N if the hips take 30 % (LaFiandra & Harman 2004); proposed limit 145 N")
print(f"to centre the load, pack the cargo {M * com[0] / CARGO:.1f} cm to the left")
