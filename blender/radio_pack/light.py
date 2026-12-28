"""Light in the sync cables.  Each cable is a clear jacket round three twisted side-emitting fibres; light runs inside the fibres, not over the hose.

A pulse has a steep, almost white front and a violet afterglow that dies away behind it (exponential), with finer packets in the tail.  The three fibres
carry it slightly out of step.  At the end it follows the fibre round the ring of the dock or port and drains.  The front is a mesh that lies on the
fibres, one shape key per frame, coloured by one small picture: the same thing is seen in Cycles and in the GLB.

Light on the surroundings is computed in Cycles only.  For the GLB each pulse also has a halo: three thin shells that travel with it and fade outwards
(objects *_Halo, not rendered in Cycles)."""
import math, os
import bpy
import numpy as np
from mathutils import Vector as V

R_FIBRE, R_LAY, PITCH = .105, .13, 8.        # cm: fibre radius, radius of the lay, length of one twist
TAIL = {1.: 24., .7: 13.}                   # cm of afterglow behind a strong and a weak pulse
SPAN = 28                                   # frames one pulse may take, less than a beat
STRENGTH = 34.


def carry(P, u):
    """Directions across a path, carried along it without twist."""
    T = [(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized() for i in range(len(P))]; out = []
    for t in T: u = (u - t * u.dot(t)).normalized(); out.append((u, t.cross(u)))
    return out


def start(P): return (P[1] - P[0]).normalized().orthogonal().normalized()


def length(P):
    s = [0.]
    for a, b in zip(P, P[1:]): s.append(s[-1] + (b - a).length)
    return s


def even(P, step):
    """The same path with even steps, so that the fibres are round everywhere."""
    s = length(P); n = max(8, round(s[-1] / step)); out, i = [], 0
    for k in range(n + 1):
        x = s[-1] * k / n
        while i < len(s) - 2 and s[i + 1] < x: i += 1
        out.append(P[i].lerp(P[i + 1], min(1, max(0, (x - s[i]) / max(1e-9, s[i + 1] - s[i])))))
    return out


def fibres(P, u, s0, m=7):
    """Vertices and faces of the three fibres along P (cm); s0 = length of cable before P, so that the twist runs on."""
    s = length(P); U = carry(P, u); vs, fs = [], []
    for k in range(3):
        b = len(vs)
        for p, x, (a, w) in zip(P, s, U):
            h = 2 * math.pi * ((s0 + x) / PITCH + k / 3); c = p + (a * math.cos(h) + w * math.sin(h)) * R_LAY
            vs += [c + (a * math.cos(2 * math.pi * j / m) + w * math.sin(2 * math.pi * j / m)) * R_FIBRE for j in range(m)]
        fs += [(b + i * m + j, b + i * m + (j + 1) % m, b + (i + 1) * m + (j + 1) % m, b + (i + 1) * m + j) for i in range(len(P) - 1) for j in range(m)]
    return vs, fs


def picture(path):
    """Colour of a pulse from the end of its tail (left) to its front (right); one band per fibre."""
    rng = np.random.default_rng(4); w = 1024; x = np.linspace(0, 1, w); rows = []
    for k in range(3):
        d = 1 - x; e = np.exp(-d * (3.6 + .8 * k)) * np.clip(x / .45, 0, 1) ** 2
        n = np.interp(x * 34, range(36), rng.random(36)); fine = np.interp(x * 120, range(122), rng.random(122)); e = e * (1 - np.clip(d * 5, 0, 1) * (.55 * n + .3 * fine))
        for c in rng.uniform(.25, .8, 3): e += .32 * np.exp(-((x - c) / .008) ** 2) * x                        # packets that lag behind
        hot = np.exp(-d * 17)[:, None]; col = np.array([.42, .05, 1.]) * (1 - hot) + np.array([.86, .72, 1.]) * hot; rows.append(np.clip(col * e[:, None], 0, 1))
    a = np.stack([rows[k] for k in range(3) for _ in range(8)]); a = np.where(a <= .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
    from PIL import Image
    Image.fromarray((a * 255 + .5).astype("uint8")[::-1]).save(path)


def halo_picture(path):
    from PIL import Image
    x = np.linspace(0, 1, 256); a = np.exp(-(1 - x) * 5) * np.clip(x / .4, 0, 1) ** 2 * np.clip((1 - x) / .03, .35, 1); rows = [a * q for q in (.42, .2, .1) for _ in range(8)]; im = np.zeros((24, 256, 4)); im[..., :3] = (.60, .22, 1.); im[..., 3] = np.stack(rows)
    Image.fromarray((im * 255 + .5).astype("uint8")[::-1]).save(path)


def halo(g, name, P, cable, z, W, v, tail):
    s = length(P); U = carry(P, start(P)); end = s[-1]; n, m = 26, 12; q = [1 - (1 - i / (n - 1)) ** 1.8 for i in range(n)]; R = (.42, .72, 1.1)
    def shape(x):
        out = []
        for r_ in R:
            for u in q:
                t = min(end, max(0., x - (1 - u) * tail + .25)); i = min(len(P) - 2, int(t / end * (len(P) - 1))); f = min(1, max(0, (t - s[i]) / (s[i + 1] - s[i]))); a, w = U[i]; c = P[i].lerp(P[i + 1], f)
                r = 0 if t <= 0 or t >= end else r_ * min(1, (1 - u) * tail / 1.4 + .001) ** .5 * (1 if t < cable else .45); out += [c + (a * math.cos(2 * math.pi * j / m) + w * math.sin(2 * math.pi * j / m)) * r for j in range(m)]
        return out
    fs = [(b + i * m + j, b + i * m + (j + 1) % m, b + (i + 1) * m + (j + 1) % m, b + (i + 1) * m + j) for b in (0, n * m, 2 * n * m) for i in range(n - 1) for j in range(m)]
    ob = g["add"](name, [W(c) for c in shape(min(cable, tail + 2.))], fs, "Light_Halo", sharp=180, uv=[(.004 + .992 * u, (k + .5) / 3) for k in range(3) for u in q for _ in range(m)]); ob.hide_render = True; ob.shape_key_add(name="Basis")
    for d, c in zip(ob.data.shape_keys.key_blocks[0].data, shape(0)): d.co = W(c) - ob.location
    for j in range(1, SPAN + 1):
        K = ob.shape_key_add(name=f"T{j:02d}")
        for d, c in zip(K.data, shape(v * j)): d.co = W(c) - ob.location
    return ob


def materials(g):
    new, lin = g["new_mat"], g["lin"]; F = lin("4d1499")
    m, nt, b = new("Jacket"); N, L = nt.nodes, nt.links; out = next(n for n in N if n.type == "OUTPUT_MATERIAL")       # thin clear wall: no refraction needed, light passes freely
    b.inputs["Base Color"].default_value = lin("cfc6e6"); b.inputs["Roughness"].default_value = .1; b.inputs["Alpha"].default_value = .2
    fr, tr, gl, mx = (N.new("ShaderNode" + q) for q in ("Fresnel", "BsdfTransparent", "BsdfAnisotropic", "MixShader")); fr.inputs[0].default_value = 1.5; tr.inputs[0].default_value = (.86, .82, .95, 1); gl.inputs["Roughness"].default_value = .1
    for a, c in ((fr.outputs[0], mx.inputs[0]), (tr.outputs[0], mx.inputs[1]), (gl.outputs[0], mx.inputs[2]), (mx.outputs[0], out.inputs[0])): L.new(a, c)
    m, nt, b = new("Fibre"); b.inputs["Base Color"].default_value = F; b.inputs["Roughness"].default_value = .28; b.inputs["Emission Color"].default_value = lin("7a20e0"); b.inputs["Emission Strength"].default_value = .12
    m, nt, b = new("Light_Run"); p = os.path.join(g["TEX"], "light_run.png"); picture(p); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); t.image.pack(); t.extension = "EXTEND"
    b.inputs["Base Color"].default_value = F; b.inputs["Roughness"].default_value = .28; nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = STRENGTH
    m, nt, b = new("Light_Halo"); p = os.path.join(g["TEX"], "light_halo.png"); halo_picture(p); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(p); t.image.pack(); t.extension = "EXTEND"; m.use_backface_culling = True
    for a, c in ((0, "Base Color"), (0, "Emission Color"), (1, "Alpha")): nt.links.new(t.outputs[a], b.inputs[c])
    b.inputs["Emission Strength"].default_value = 1.6; b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0
    m, nt, b = new("Ring_Lit"); b.inputs["Base Color"].default_value = F; b.inputs["Roughness"].default_value = .2; b.inputs["Coat Weight"].default_value = 1; b.inputs["Emission Color"].default_value = lin("7c22e6"); b.inputs["Emission Strength"].default_value = .55


def front(g, name, P, cable, z, W, flight):
    """The running light on path P (cm); the first `cable` cm are cable, the rest is the loop in the dock.  Returns its shape keys in order."""
    P = even(P, .35); s = length(P); U = carry(P, start(P)); end = s[-1]; tail = min(TAIL[z], .42 * end); m, n = 6, 44; v = max(cable / flight, (end + tail) / (SPAN - 1))
    q = [1 - (1 - i / (n - 1)) ** 1.6 for i in range(n)]                                                      # points crowd towards the front
    def shape(x):
        out, i = [], 0
        for k in range(3):
            for u in q:
                t = min(end, max(0., x - (1 - u) * tail * (1 - .16 * k) - .9 * k)); i = min(len(P) - 2, int(t / end * (len(P) - 1))); f = min(1, max(0, (t - s[i]) / (s[i + 1] - s[i])))
                a, w = U[i]; h = 2 * math.pi * (t / PITCH + k / 3); r = 0 if t <= 0 or t >= end else R_FIBRE * 1.14 * min(1, ((1 - u) * tail / .5 + .02)) ** .5; lay = R_LAY if t < cable else R_LAY * .6
                c = P[i].lerp(P[i + 1], f) + (a * math.cos(h) + w * math.sin(h)) * lay; out += [c + (a * math.cos(2 * math.pi * j / m) + w * math.sin(2 * math.pi * j / m)) * r for j in range(m)]
        return out
    fs = [(b + i * m + j, b + i * m + (j + 1) % m, b + (i + 1) * m + (j + 1) % m, b + (i + 1) * m + j) for b in (0, n * m, 2 * n * m) for i in range(n - 1) for j in range(m)]
    uv = [(.002 + .996 * u, (k + .5) / 3) for k in range(3) for u in q for _ in range(m)]
    ob = g["add"](name, [W(c) for c in shape(end * .5)], fs, "Light_Run", sharp=180, uv=uv); ob.shape_key_add(name="Basis")
    for d, c in zip(ob.data.shape_keys.key_blocks[0].data, shape(0)): d.co = W(c) - ob.location
    for j in range(1, SPAN + 1):
        K = ob.shape_key_add(name=f"T{j:02d}")
        for d, c in zip(K.data, shape(v * j)): d.co = W(c) - ob.location
    return ob, halo(g, name + "_Halo", P, cable, z, W, v, tail)


def track(M, ob, starts):
    """Play the pulse from each start frame."""
    val = {f"T{j:02d}": [0.] * M.END for j in range(1, SPAN + 1)}
    for a in starts:
        for j in range(1, SPAN + 1):
            if a + j <= M.END: val[f"T{j:02d}"][a + j - 1] = 1.
    M.mechanisms.shape_track(ob, "Controls", val)
