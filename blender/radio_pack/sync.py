"""Sync cables: two leads run from reels on the frame along the shoulder straps, plug into a dock on the wearer's chest and carry the pack's beat to it.
A second lead from each reel goes up to the headgear: a clip on its band behind each ear.  It stays plugged in; the reel pays out what a turn of the head needs.

Press the button on the right shoulder strap (it is within reach; the control panel is on the wearer's back): both plugs leave their holsters, dock and twist-lock.
While locked, light runs down the fibres in the leads on every beat of the boiling vial (physics.BEAT) and round the ring of the dock (light.py).  Timing: switches.SYNC.
The free lead is a rope hanging under gravity between its last clip and the plug, kept off the body; the reel pays out what it needs."""
import math
import bpy
from mathutils import Matrix, Quaternion, Vector as V
from mathutils.bvhtree import BVHTree
import harness as H, light, physics, switches

R_CABLE, N, DOCK_Z = .32, 26, -19.5         # cm: lead radius; rope points; height of the dock
PLUG = 2.8                                  # cm, plug length
T = switches.SYNC
LEAD, HOLD, DOCKED, PATH, HELM = {}, {}, {}, {}, {}
BAND = ((10.9, 11.7), (0, 7.9, 17.65), 3.3)  # headgear band in body space, cm: half axes, centre, height


def raw(p): return H.sd(p) + H.LET           # distance to the suit itself, without the room left for a coat


SOLID = []                                   # straps and pads as they lie, in body space


def solids():
    SOLID.clear(); dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name.startswith(("Shoulder_", "Sternum_", "Load_Lifter", "Adjuster_", "Tail_")) and "Stitch" not in o.name:
            e = o.evaluated_get(dg); me = e.to_mesh(); v = [H.local(o.matrix_world @ q.co) for q in me.vertices]; b = [(min(p[i] for p in v) - 1, max(p[i] for p in v) + 1) for i in range(3)]; SOLID.append((BVHTree.FromPolygons(v, [tuple(p.vertices) for p in me.polygons]), b)); e.to_mesh_clear()


def clear(p, gap=.52):
    """Move a point of a lead out of straps and pads, away from the body when it is caught inside."""
    for t, b in SOLID:
        if any(not lo < p[i] < hi for i, (lo, hi) in enumerate(b)): continue
        q, n, _, d = t.find_nearest(p)
        if q is None: continue
        inside = (p - q).dot(n) < 0
        if inside or d < gap:
            g = H.grad(p); u = n if n.dot(g) > -.2 else (n - g * n.dot(g) * 2).normalized()
            if inside: h = t.ray_cast(p, g, 6); p = (h[0] if h[0] else q) + g * gap
            else: p = q + (p - q).normalized() * gap if d > 1e-4 else q + u * gap
    return p


def frame(z, up):
    z = z.normalized(); x = up.cross(z).normalized(); return Matrix((x, z.cross(x), z)).transposed()


def build(g):
    box, tube, lathe, smooth, tangents, add = (g[k] for k in ("box", "tube", "lathe", "smooth", "tangents", "add")); W = H.world; cm = 1 / H.CM
    bpy.context.view_layer.update(); solids()
    # chest dock on the suit, between the open fronts of the coat
    y = 30.
    while raw(V((0, y, DOCK_Z))) > 0: y -= .05
    n = V((0, 1, 0)); c = V((0, y, DOCK_Z))
    prof = lambda *q: [(a * cm, b * cm) for a, b in q]
    lathe("Dock_Base", prof((-.8, 0), (-.8, 2.9), (.5, 2.9), (.8, 2.6), (.8, 0)), W(c), n, "Metal_Dark", 6, .02); lathe("Dock_Housing", prof((.7, 0), (.7, 2.15), (1.7, 2.0), (2.0, 1.7), (2.0, 0)), W(c), n, "Paint_Body", 48, .012)
    lathe("Dock_Ring_Off", prof((1.96, 1.0), (1.96, 1.45), (2.06, 1.4), (2.06, 1.05)), W(c), n, "Lamp_Off", 48, 0, True); lathe("Dock_Ring", prof((1.98, .98), (1.98, 1.47), (2.1, 1.42), (2.1, 1.03)), W(c), n, "Ring_Lit", 48, 0, True)
    lathe("Dock_Lens", prof((1.96, 0), (1.96, .7), (2.12, .5), (2.18, 0)), W(c), n, "Lamp_Off", 32); lathe("Dock_Eye", prof((2.1, 0), (2.1, .2), (2.2, .2), (2.24, 0)), W(c), n, "Glow", 24)
    EYE.append(c + n * 2.1)
    for s, L in ((-1, "L"), (1, "R")):
        ax = V((s, 0, 0)); lathe(f"Dock_Socket_{L}", prof((1.7, .95), (2.7, .95), (2.7, .66), (1.7, .66)), W(c + n * 1.25), ax, "Metal_Bright", 32, .008, True)
        P = H.GUIDE[L]; Tn = tangents(P, False); Nn = [H.grad(p) for p in P]; side = [t.cross(q).normalized() for t, q in zip(Tn, Nn)]; side = [q if q.x * s < 0 else -q for q in side]
        on = lambda i, a, h: P[i] + side[i] * a + Nn[i] * h
        i0 = min(range(len(P)), key=lambda i: abs(P[i].y - 3.5)); i1 = min(range(i0, len(P)), key=lambda i: abs(P[i].z + 5.5)); reel = H.local((H.CX + s * 1.72, 1.36, 8.28))
        lathe(f"Sync_Reel_{L}", [(-.1, 0), (-.1, .27), (.08, .27), (.08, .2), (.05, .2), (.05, 0)], W(reel), (0, 1, 0), "Metal_Dark", 40, .012); lathe(f"Sync_Reel_Disc_{L}", [(.03, 0), (.03, .185), (.085, .185), (.085, 0)], W(reel), (0, 1, 0), "Paint_Body", 40, .008)
        for k in range(3): a = 2 * math.pi * k / 3; box(f"Sync_Reel_Disc_{L}_Mark{k+1}", (.03, .02, .09), W(reel) + V((.12 * math.sin(a), .088, .12 * math.cos(a))), "Glow_Soft", .004, 1, rot=Matrix.Rotation(a, 3, "Y"))
        helmet(g, L, s, reel)
        run = [on(i, 2.6, 1.4) for i in range(i0, i1 + 1)]; start = reel + V((s * .6, 2.5, .6)); lift = run[0] + (run[0] - run[2]).normalized() * 2 + V((0, 0, 1.0))
        S = smooth([tuple(start), tuple(start.lerp(lift, .5) + V((0, 0, .7))), tuple(lift)] + [tuple(q) for q in run[1::2]], 5); k_ = len(S)
        for _ in range(16): S = S[:2] + [clear(S[i] * .5 + (S[i - 1] + S[i + 1]) * .25) for i in range(2, k_ - 2)] + S[-2:]
        A = S[-1]; ta = (S[-1] - S[-3]).normalized()
        tube(f"Sync_Cable_{L}", [W(q) for q in S], R_CABLE * cm, "Jacket", 18); core(f"Sync_Cable_{L}_Core", S, light.start(S), 0., add)
        lathe(f"Sync_Clip_{L}3", prof((-.5, .36), (-.5, .62), (.5, .62), (.5, .36)), W(A), ta, "Metal_Dark", 24, .01, True)
        for k, f in enumerate((.42, .7)): j = round(f * (len(S) - 1)); lathe(f"Sync_Clip_{L}{k+1}", prof((-.35, .34), (-.35, .56), (.35, .56), (.35, .34)), W(S[j]), S[j + 1] - S[j - 1], "Metal_Dark", 24, .01, True)
        # plug, parked in its holster on the strap
        i2 = min(range(i1, len(P)), key=lambda i: (P[i] - P[i1]).length < 2.6); h0 = on(i2, 2.6, 1.45); d0 = Tn[i2 + 1].normalized(); Q0 = frame(d0, Nn[i2]); HOLD[L] = (h0, Q0)
        lathe(f"Sync_Plug_{L}", prof((-.2, 0), (-.2, .36), (.1, .5), (.5, .62), (1.7, .62), (1.8, .5), (1.8, 0)), W(h0), d0, "Paint_Body", 32, .008)
        lathe(f"Sync_Plug_{L}_Grip", prof((.75, .6), (.75, .72), (1.35, .72), (1.35, .6)), W(h0), d0, "Black", 12, .01, True); lathe(f"Sync_Plug_{L}_Tip", prof((1.75, 0), (1.75, .44), (PLUG, .44), (PLUG, 0)), W(h0), d0, "Metal_Bright", 28, .008)
        lathe(f"Sync_Plug_{L}_Light", prof((1.5, .6), (1.5, .66), (1.64, .66), (1.64, .6)), W(h0), d0, "Glow_Soft", 32, 0, True)
        lathe(f"Sync_Holster_{L}", prof((1.95, .5), (1.95, .8), (3.3, .8), (3.3, 0), (3.1, 0), (3.1, .5)), W(h0), d0, "Black", 28, .012); box(f"Sync_Holster_{L}_Foot", (1.1 * cm, 1.9 * cm, .5 * cm), W(h0 + d0 * 2.6 - Nn[i2] * .72), "Black", .015, 2, rot=Matrix((side[i2], d0, side[i2].cross(d0))).transposed())
        DOCKED[L] = (c + n * 1.25 + ax * (2.0 + PLUG - .3), frame(-ax, n)); LEAD[L] = (A, ta, S)
        if s > 0:                               # the button sits on the webbing beside the right holster
            j = i2; b = on(j, 0, 1.25); q = Nn[j]; lathe("Sync_Button_Base", prof((-.1, 0), (-.1, 1.15), (.35, 1.05), (.35, 0)), W(b), q, "Metal_Dark", 40, .01); lathe("Sync_Button", prof((.2, 0), (.2, .8), (.62, .72), (.68, .5), (.68, 0)), W(b), q, "Glow_Soft", 36, .006); BUTTON.append((W(b), frame(q, d0)))
        poses = [pose(L, f) for f in range(1, 242)]; ropes = hang(L, poses); PATH[L] = [q.copy() for q in S] + ropes[T["lock"] + 5][1:]
        # one mesh, one shape per sampled frame of the movement
        fr = SAMPLES; ring = lambda R_: skin(R_, tangents); vs = ring(ropes[0]); m = 12; k = len(vs) // m; fs = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(k - 1) for j in range(m)]
        ob = add(f"Sync_Lead_{L}", [W(q) for q in vs], fs, "Jacket", sharp=180); ob.shape_key_add(name="Basis")
        for f in fr:
            q = ob.shape_key_add(name=f"F{f:03d}")
            for a, b in zip(q.data, ring(ropes[f - 1])): a.co = W(b) - ob.location
        u0, s0 = light.carry(S, light.start(S))[-1][0], light.length(S)[-1]; ob = core(f"Sync_Lead_{L}_Core", ropes[0], u0, s0, add); ob.shape_key_add(name="Basis")
        for f in fr:
            q = ob.shape_key_add(name=f"F{f:03d}")
            for a, b in zip(q.data, light.fibres(fine(ropes[f - 1]), u0, s0)[0]): a.co = W(b) - ob.location
        e = V((s, 0, 0)); a0 = 0 if s > 0 else math.pi; P = PATH[L]; run_ = light.length(P)[-1]          # on through the plug, then half round the dock's ring: the left lead over the top, the right one below
        loop = [c + n * 1.25 + e * 2.4, c + n * 1.5 + e * 1.55] + [c + n * 2.07 + (V((1, 0, 0)) * math.cos(a0 - math.pi * k / 24) + V((0, 0, 1)) * math.sin(a0 - math.pi * k / 24)) * 1.2 for k in range(25)]
        for z in light.TAIL: RUN.append((light.front(g, f"Sync_Light_{L}_{'Strong' if z == 1 else 'Weak'}", P + loop, run_, z, W, FLIGHT), z))


def fine(P): return [q for a, b in zip(P, P[1:]) for q in (a, (a + b) / 2)] + [P[-1]]


def core(name, P, u, s0, add): vs, fs = light.fibres(fine(P), u, s0); return add(name, [H.world(q) for q in vs], fs, "Fibre", sharp=180)


def helmet(g, L, s, reel):
    box, tube, lathe, smooth = (g[k] for k in ("box", "tube", "lathe", "smooth")); W = H.world; cm = 1 / H.CM; prof = lambda *q: [(a * cm, b * cm) for a, b in q]
    (a, b), c, h = BAND; t = math.radians(50); p = V((s * a * math.sin(t), c[1] - b * math.cos(t), c[2])); n = V((s * math.sin(t) / a, -math.cos(t) / b, 0)).normalized(); up = V((0, 0, 1)); side = up.cross(n); R = Matrix((side, up, n)).transposed()
    box(f"Helm_Clip_{L}", (2.4 * cm, (h + .9) * cm, .45 * cm), W(p + n * .2), "Metal_Dark", .015, 3, rot=R)
    for k, z in enumerate((h / 2 + .3, -h / 2 - .3)): box(f"Helm_Clip_{L}_Jaw{k+1}", (1.6 * cm, .3 * cm, .8 * cm), W(p + up * z - n * .15), "Metal_Dark", .01, 2, rot=R)
    q = p + n * 1.15; lathe(f"Helm_Port_{L}", prof((-1.3, 0), (-1.3, .8), (.9, .8), (1.2, .55), (1.2, 0)), W(q), up, "Paint_Body", 36, .012); lathe(f"Helm_Ring_Off_{L}", prof((-.35, .78), (-.35, .84), (.15, .84), (.15, .78)), W(q), up, "Lamp_Off", 36, 0, True); lathe(f"Helm_Ring_{L}", prof((-.37, .78), (-.37, .87), (.17, .87), (.17, .78)), W(q), up, "Ring_Lit", 36, 0, True)
    e = q - up * 3.3; lathe(f"Helm_Plug_{L}", prof((-.3, 0), (-.3, .36), (.1, .52), (1.6, .6), (1.75, .5), (1.75, 0)), W(e), up, "Black", 28, .01); lathe(f"Helm_Plug_{L}_Tip", prof((1.7, 0), (1.7, .46), (2.1, .46), (2.1, 0)), W(e), up, "Metal_Bright", 28, .006)
    a = reel + V((-s * 1.3, 2.6, .9)); P = smooth([tuple(a), tuple(a + V((-s * .1, .1, 1.6))), tuple(a.lerp(e, .55) + n * 1.5 - up * .6), tuple(e - up * 1.7 + n * .15), tuple(e - up * .2)], 9)
    for _ in range(12):
        for i in range(2, len(P) - 3): P[i] = P[i] * .5 + (P[i - 1] + P[i + 1]) * .25; d = H.sd(P[i]) + H.LET - .9; P[i] = P[i] - H.grad(P[i]) * min(0, d)
    tube(f"Helm_Lead_{L}", [W(x) for x in P], R_CABLE * cm, "Jacket", 18); core(f"Helm_Lead_{L}_Core", P, light.start(P), 0., g["add"]); lathe(f"Helm_Outlet_{L}", prof((-.5, 0), (-.5, .55), (.5, .5), (.5, 0)), W(a), P[2] - P[0], "Metal_Dark", 24, .01); PATH["H" + L] = P; HELM[L] = q - up * .1
    x, w = side, up.cross(side); loop = [e + up * .6, q - up * 1.2, q - up * .5 + n * .6] + [q - up * .1 + (n * math.cos(2 * math.pi * k / 32) + side * math.sin(2 * math.pi * k / 32)) * .86 for k in range(32)]
    for z in light.TAIL: RUN.append((light.front(g, f"Helm_Light_{L}_{'Strong' if z == 1 else 'Weak'}", P + loop, light.length(P)[-1], z, W, FLIGHT), z))


BUTTON, RUN, EYE = [], [], []
SAMPLES = [*range(T["leave"], T["lock"] + 1, 2), T["lock"] + 6, T["free"], *range(T["free"] + 2, T["park"], 2)]


def ease(u): u = min(1, max(0, u)); return u ** 3 * (10 - 15 * u + 6 * u * u)            # least-jerk travel


def pose(L, f):
    """Plug's rear end and orientation at frame f: out of the holster, over, square on to the socket, in, quarter turn."""
    (h, Qh), (e, Qe) = HOLD[L], DOCKED[L]; ax = Qe.col[2]; pre = e - ax * 2.2; out = h + Qh.col[1] * 2.6 - Qh.col[2] * .8
    def at(u):                                  # 0 parked .. 1 docked
        if u < .15: k = ease(u / .15); return h.lerp(out, k), 0.
        if u < .85:
            k = ease((u - .15) / .7); b = out.lerp(pre, .5) + V((0, 4.5, 0)); return out * (1 - k) ** 2 + b * 2 * k * (1 - k) + pre * k * k, k
        return pre.lerp(e, ease((u - .85) / .15)), 1.
    fwd, back = (f - T["leave"]) / (T["dock"] - T["leave"]), 1 - (f - T["free"] - 4) / (T["park"] - T["free"] - 4); u = min(1, max(0, min(fwd, back))); p, k = at(u)
    q = Qh.to_quaternion().slerp(Qe.to_quaternion(), k); turn = 45 * (ease((f - T["dock"]) / (T["lock"] - T["dock"])) - ease((f - T["free"]) / 4)) ; return p, (q @ Quaternion((0, 0, 1), math.radians(turn))).to_matrix(), u


def hang(L, poses):
    """Free lead at every frame: inextensible rope, 9.8 m/s2, damped, ends clamped in the clip and in the plug."""
    A, ta, _ = LEAD[L]; far = (DOCKED[L][0] - A).length; near = (HOLD[L][0] - A).length; X = [A.lerp(poses[0][0], i / (N - 1)) for i in range(N)]; O_ = [x.copy() for x in X]; out = []; SUB = 6; h = 1 / 30 / SUB
    for f, (p, Q, u) in enumerate(poses):
        d = (p - A).length; seg = max(d * 1.015, near + (far * 1.24 - near) * min(1, u * 1.15)) / (N - 1); z = Q.col[2]; still = u == 0
        for _ in range(SUB if not still else 1):
            for i in range(1, N - 1): v = (X[i] - O_[i]) * .985; O_[i] = X[i].copy(); X[i] = X[i] + v + V((0, 0, -981 * h * h))
            for it in range(30):
                X[0] = A.copy(); X[1] = A + ta * seg; X[-1] = p.copy(); X[-2] = p - z * seg; X[-3] = p - z * seg * 2
                for i in range(N - 1):
                    e = X[i + 1] - X[i]; l = e.length or 1e-6; e *= .5 * (l - seg) / l; X[i] += e; X[i + 1] -= e
                if it % 3 == 0:
                    for i in range(2, N - 3): X[i] = X[i].lerp((X[i - 1] + X[i + 1]) / 2, .12)          # the lead's own stiffness
            for i in range(2, N - 3):
                g = H.sd(X[i]) - (1.25 if i > 3 else .6)
                if g < 0: X[i] -= H.grad(X[i]) * g
                X[i] = clear(X[i])
            X[0], X[-1] = A.copy(), p.copy()
        if still: X = [A.lerp(p, i / (N - 1)) for i in range(N)]; O_ = [x.copy() for x in X]
        S = [x.copy() for x in X]
        for _ in range(10): S = [S[0], S[1]] + [S[i] * .4 + (S[i - 1] + S[i + 1]) * .3 for i in range(2, N - 2)] + [S[-2], S[-1]]; S = [clear(x) if 1 < i < N - 3 else x for i, x in enumerate(S)]      # no kinks: the lead has a smallest bending radius
        out.append(S)
    return out


def skin(P, tangents, m=12):
    P = [V(p) for p in P]; T_ = tangents(P, False); u = T_[0].orthogonal().normalized(); vs = []
    for p, t in zip(P, T_): u = (u - t * u.dot(t)).normalized(); w = t.cross(u); vs += [p + (u * math.cos(2 * math.pi * k / m) + w * math.sin(2 * math.pi * k / m)) * R_CABLE for k in range(m)]
    return vs


def pulses():
    """(frame the light leaves the reel, strength) while the leads are locked: every burst of the vial, strong then weak."""
    b = physics.BEAT * 30; return [(round(1 + b * k + d), s) for k in range(8) for d, s in ((0, 1.), (10, .7)) if T["lock"] <= 1 + b * k + d and 1 + b * k + d + FLIGHT < T["free"]]


FLIGHT = 20                                 # frames from reel to dock


def animate(M, steps):
    O = M.O; W = H.world; END = M.END; J = bpy.data.objects
    for L in "LR":
        h, Qh = HOLD[L]; ks = []; prev = None; inv = Qh.transposed()
        for f in range(1, END + 1):
            p, Q, u = pose(L, f); e = (inv @ Q).to_euler("XYZ", prev) if prev else (inv @ Q).to_euler("XYZ"); e = type(e)((0, 0, 0)) if u == 0 else e; prev = e; ks.append((f, tuple(inv @ (p - h) / H.CM), tuple(math.degrees(a) for a in e)))
        M.joint(f"Sync_Plug_{L}", rf"Sync_Plug_{L}(_.*)?", W(h), "Controls", ks, Qh, size=.12)
        ob = J[f"Sync_Lead_{L}"]; val = {f"F{f:03d}": [0.] * END for f in SAMPLES}
        for f in range(1, END + 1):
            if f <= SAMPLES[0] - 2 or f >= T["park"]: continue
            a = max([s for s in SAMPLES if s <= f], default=None); b = min([s for s in SAMPLES if s >= f], default=None)
            if a is None: val[f"F{b:03d}"][f - 1] = 1 - (b - f) / 2
            elif b is None: val[f"F{a:03d}"][f - 1] = 1 - (f - a) / (T["park"] - a)
            elif a == b: val[f"F{a:03d}"][f - 1] = 1.
            else: k = (f - a) / (b - a); val[f"F{a:03d}"][f - 1], val[f"F{b:03d}"][f - 1] = 1 - k, k
        M.mechanisms.shape_track(ob, "Controls", val); M.mechanisms.shape_track(J[f"Sync_Lead_{L}_Core"], "Controls", val)
        far, near = (DOCKED[L][0] - LEAD[L][0]).length * 1.24, (HOLD[L][0] - LEAD[L][0]).length       # turns of the reel: length paid out / circumference
        c = H.local((H.CX + (1 if L == "R" else -1) * 1.72, 1.36, 8.28)); M.joint(f"Sync_Reel_{L}", rf"Sync_Reel_Disc_{L}(_Mark\d)?", W(c), "Controls", [(f, O, (0, 360 * (far - near) / (2 * math.pi * 1.6) * pose(L, f)[2], 0)) for f in range(1, END + 1)], size=.1)
    for obs, z in RUN:
        for ob in obs: light.track(M, ob, [a for a, q in pulses() if q == z])
    y = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    c = sum((v for v in (J["Dock_Ring"].matrix_world @ q.co for q in J["Dock_Ring"].data.vertices)), V()) / len(J["Dock_Ring"].data.vertices)
    beat = lambda f: sum(z * math.exp(-(f - a - FLIGHT) / 5) for a, z in pulses() if f >= a + FLIGHT)
    M.joint("Dock_Ring", r"Dock_Ring", c, "Controls", [(f, O, O, (1.,) * 3 if switches.linked(f) else (.01,) * 3) for f in range(1, END + 1)], size=.08)
    M.joint("Dock_Eye", r"Dock_Eye", H.world(EYE[0]), "Controls", [(f, O, O, (.55 + .75 * min(1.2, beat(f)),) * 3 if switches.linked(f) else (.01,) * 3) for f in range(1, END + 1)], size=.05)
    for L, p in HELM.items(): M.joint(f"Helm_Ring_{L}", rf"Helm_Ring_{L}", W(p), "Controls", [(f, O, O, (1.,) * 3 if switches.linked(f) else (.01,) * 3) for f in range(1, END + 1)], size=.06)
    b, Q = BUTTON[0]; ks = [(1, O, O)]
    for a in (T["press"], T["free"] - 6): ks += [(a, O, O), (a + 4, (0, 0, -.035), O), (a + 9, O, O)]
    M.joint("Sync_Button", r"Sync_Button", b, "Controls", ks + [(END, O, O)], Q, size=.08)
    # adjusters: the lock tips up, webbing slips through, the tail is pulled tight again, the lock bites
    for n, (c, R, d) in H.ADJUST.items():
        a = 212 + 2 * (list(H.ADJUST).index(n) % 3); mv = (.7 if n == "Sternum" else 1.6) / H.CM; dd = R.transposed() @ d
        M.joint(f"Adjuster_{n}", rf"Adjuster_{n}_\d", c, "Controls", [(1, O, O), (a, O, O), (a + 4, O, (0, -18, 0)), (a + 18, O, (0, -18, 0)), (a + 21, O, O), (END, O, O)], R, size=.1)
        M.joint(f"Tail_{n}", rf"Tail_{n}(_Tab)?", c, "Controls", [(1, O, O), (a + 4, O, O), (a + 10, tuple(-dd * mv), O), (a + 12, tuple(-dd * mv), O), (a + 18, O, O), (END, O, O)], R, size=.1)
    e = lambda f, a: ease((f - a - 4) / 6) - ease((f - a - 12) / 6)
    for i, L in enumerate("LR"):
        a = 212 + 2 * (list(H.ADJUST).index(f"Shoulder_{L}") % 3); M.mechanisms.shape_track(J[f"Shoulder_Lower_{L}"], "Controls", {"Slack": [e(f, a) for f in range(1, END + 1)]})
