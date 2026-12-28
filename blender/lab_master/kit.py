"""Small modelling kit: lofts, lathes, tubes, shells and plain materials.  Metres; every part gets the bone it moves with."""
import math
import bpy, numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

PARTS = []


def srgb(h): return tuple((c / 255) ** 2.2 for c in bytes.fromhex(h))


def material(name, col, rough, metal=0., coat=0., emit=0., alpha=1., normal=None, scale=1., strength=.5, sheen=0., note=""):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); I = b.inputs
    I["Base Color"].default_value = (*srgb(col), 1); I["Roughness"].default_value = rough; I["Metallic"].default_value = metal; I["Coat Weight"].default_value = coat; I["Coat Roughness"].default_value = .12; I["Alpha"].default_value = alpha; I["Sheen Weight"].default_value = sheen; m["material"] = note
    if emit: I["Emission Color"].default_value = (*srgb(col), 1); I["Emission Strength"].default_value = emit
    if normal is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = normal; n = nt.nodes.new("ShaderNodeNormalMap"); n.inputs[0].default_value = strength; nt.links.new(t.outputs[0], n.inputs[1]); nt.links.new(n.outputs[0], b.inputs["Normal"])
    return m


def height_map(name, h, k):
    n = len(h); dx, dy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k; v = np.dstack([-dx, -dy, np.ones_like(h)]); v /= np.linalg.norm(v, axis=2)[..., None]
    i = bpy.data.images.new(name, n, n); i.colorspace_settings.name = "Non-Color"; i.pixels.foreach_set(np.dstack([v * .5 + .5, np.ones_like(h)]).astype(np.float32).ravel()); i.pack(); return i


def part(name, verts, faces, mat, bone, uv=None, sharp=35, bevel=0., seg=2):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for m in mat if isinstance(mat, (list, tuple)) else [mat]: me.materials.append(bpy.data.materials[m])
    if uv is not None:
        l = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx); l.data.foreach_set("uv", np.asarray(uv, np.float32)[idx].ravel())
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp)], offset=bevel, segments=seg, profile=.5, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp if not bevel else 50)); o["bone"] = bone; PARTS.append(o); return o


def frame(o, z, x=None):
    z = V(z).normalized(); x = V(x) if x is not None else z.orthogonal(); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); return Matrix(((x.x, y.x, z.x, o[0]), (x.y, y.y, z.y, o[1]), (x.z, y.z, z.z, o[2]), (0, 0, 0, 1)))


def lathe(name, M, prof, mat, bone, n=48, sharp=35, arc=None):
    """Turned part: prof = [(radius, height along z)], optional material index per ring given as a third value."""
    M = Matrix(M); a0, a1 = arc or (0, 2 * math.pi); full = arc is None; k = n if full else n + 1; v, f, mi, uv = [], [], [], []
    for r, h, *_ in prof:
        for i in range(k): t = a0 + (a1 - a0) * i / n; v.append(M @ V((max(r, 1e-5) * math.cos(t), max(r, 1e-5) * math.sin(t), h))); uv.append((t * r * 100, h * 100))
    for j in range(len(prof) - 1):
        for i in range(n if full else n): f.append((j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i)); mi.append(prof[j][2] if len(prof[j]) > 2 else 0)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], f); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    for m in mat if isinstance(mat, (list, tuple)) else [mat]: me.materials.append(bpy.data.materials[m])
    me.polygons.foreach_set("material_index", mi); l = me.uv_layers.new(name="UVMap"); idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx); l.data.foreach_set("uv", np.asarray(uv, np.float32)[idx].ravel())
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); o["bone"] = bone; PARTS.append(o); return o


def spline(p, n):
    """Catmull-Rom through the points, evenly spaced."""
    p = np.asarray(p, float); q = np.r_[[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]; out = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, 24, endpoint=False): out.append(.5 * (2 * q[i] + (q[i + 1] - q[i - 1]) * t + (2 * q[i - 1] - 5 * q[i] + 4 * q[i + 1] - q[i + 2]) * t * t + (3 * q[i] - q[i - 1] - 3 * q[i + 1] + q[i + 2]) * t ** 3))
    out = np.array(out + [p[-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, out[:, k]) for k in range(out.shape[1])], 1)


def carry(P, up):
    """Axes along a path: tangent, side, up (up kept as close as possible to the given direction or directions)."""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; U = np.broadcast_to(np.asarray(up, float), P.shape); U = U - (U * T).sum(1)[:, None] * T; U = U / np.linalg.norm(U, axis=1)[:, None]; return T, np.cross(T, U), U


def oval(n, e=2.6):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False); c, s = np.cos(t), np.sin(t); return np.c_[np.sign(c) * abs(c) ** (2 / e), np.sign(s) * abs(s) ** (2 / e)]


def bar(name, P, w, h, up, mat, bone, e=2.6, n=20, cap=.35, uvs=1., sharp=40):
    """Rod with a superellipse section (half width w, half height h, each a number or one per point); ends rounded off."""
    P = np.asarray(P, float); k = len(P); w, h = np.broadcast_to(w, k).astype(float).copy(), np.broadcast_to(h, k).astype(float).copy(); T, S, U = carry(P, up); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if cap:
        r = min(h[0], w[0]) * cap * 2; steps = np.array((0, .25, .6, 1.)); pre = [(P[0] + T[0] * r * (1 - math.cos(a * math.pi / 2)) * 1., .55 + .45 * math.sin(a * math.pi / 2), 0) for a in steps]; post = [(P[-1] - T[-1] * r * (1 - math.cos(a * math.pi / 2)), .55 + .45 * math.sin(a * math.pi / 2), -1) for a in steps[::-1]]
        ok = (L > r * 1.05) & (L < L[-1] - r * 1.05); rows = [(p, T[i], S[i], U[i], w[i] * z, h[i] * z) for p, z, i in pre] + [(P[i], T[i], S[i], U[i], w[i], h[i]) for i in np.nonzero(ok)[0]] + [(p, T[i], S[i], U[i], w[i] * z, h[i] * z) for p, z, i in post]
    else: rows = [(P[i], T[i], S[i], U[i], w[i], h[i]) for i in range(k)]
    o = oval(n, e); v = np.concatenate([p + s * (o[:, :1] * a) + u * (o[:, 1:] * b) for p, _, s, u, a, b in rows]); m = len(rows); f = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(m - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))]
    c = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.array([r[0] for r in rows]), axis=0), axis=1))]; uv = [(i / n * 4 * (w.mean() + h.mean()) * 100 * uvs, c[j] * 100 * uvs) for j in range(m) for i in range(n)]; return part(name, v, f, mat, bone, uv, sharp)


def tube(name, P, r, mat, bone, n=14, cap=.5): return bar(name, P, r, r, V(np.asarray(P[1], float) - np.asarray(P[0], float)).orthogonal() if len(P) < 3 else _up(P), mat, bone, 2., n, cap)


def _up(P):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; u = np.array(V(T[0]).orthogonal().normalized()); out = [u]
    for a, b in zip(T[:-1], T[1:]):
        ax = np.cross(a, b); s = np.linalg.norm(ax)
        if s > 1e-9: u = np.array(Matrix.Rotation(math.atan2(s, a @ b), 3, V(ax / s)) @ V(u))
        out.append(u)
    return np.array(out)


def coil(name, M, r, wire, z0, z1, turns, mat, bone, n=8, per=20):
    M = Matrix(M); k = int(turns * per); c = []
    for i in range(k + 1): t = i / k; a = 2 * math.pi * turns * t; e = min(1, t * turns / 1.) * .0 ; c.append(M @ V((r * math.cos(a), r * math.sin(a), z0 + (z1 - z0) * t)))
    return tube(name, np.array([p[:] for p in c]), wire, mat, bone, n, 0)


def shell(name, M, length, half, mats, bone, span=(30, 330), ends=(0., 1.), cut=(0., 0.), thick=.0032, e=2.5, n=56, m=36, rim=.0011):
    """Cover round a link (z along the link): half(t) -> (half width x, half height y); span = angles covered, cut = how far the ends lean (metres), rounded edges."""
    M = Matrix(M); a = np.radians(np.linspace(span[0], span[1], n)); c, s = np.cos(a), np.sin(a); O = np.c_[np.sign(c) * abs(c) ** (2 / e), np.sign(s) * abs(s) ** (2 / e)]; full = span[1] - span[0] >= 359.9
    tt = np.linspace(0, 1, m); lay = [(thick, rim, 0), (rim * .3, 0, 0), (0, rim, 1), (0, None, 1), (0, rim, 2), (rim * .3, 0, 2), (thick, rim, 2)]                       # not used directly: the section is built below
    def at(t, i, d, da=0.):
        z = ends[0] * length + cut[0] * O[i, 1] + (length * (ends[1] - ends[0]) + (cut[1] - cut[0]) * O[i, 1]) * t; w, h = half(min(1, max(0, z / length))); p = np.array((O[i, 0] * w, O[i, 1] * h)); q = p / max(1e-9, np.linalg.norm(p)); p = p - q * d; return (p[0], p[1], z)
    T = np.r_[rim * .0, rim, np.linspace(0, length * (ends[1] - ends[0]), m)[1:-1], length * (ends[1] - ends[0]) - rim, length * (ends[1] - ends[0])] / (length * (ends[1] - ends[0])); k = len(T); v, uv = [], []
    for d in (0, thick):
        for j, t in enumerate(T):
            for i in range(n):
                edge = d == 0 and (j in (0, k - 1) or (not full and i in (0, n - 1))); p = at(t, i, rim if edge else d); v.append(M @ V(p)); uv.append((i / n * 14, p[2] * 100))
    g = lambda l, j, i: l * k * n + j * n + i; f = [(g(0, j, i), g(0, j, i + 1), g(0, j + 1, i + 1), g(0, j + 1, i)) for j in range(k - 1) for i in range(n - 1)] + [(g(1, j, i), g(1, j + 1, i), g(1, j + 1, i + 1), g(1, j, i + 1)) for j in range(k - 1) for i in range(n - 1)]
    f += [(g(0, j, i), g(1, j, i), g(1, j, i + 1), g(0, j, i + 1)) for j in (0, k - 1) for i in range(n - 1)]
    if full: f += [(g(l, j, n - 1), g(l, j, 0), g(l, j + 1, 0), g(l, j + 1, n - 1)) for l in (0, 1) for j in range(k - 1)]
    else: f += [(g(0, j, i), g(0, j + 1, i), g(1, j + 1, i), g(1, j, i)) for i in (0, n - 1) for j in range(k - 1)]
    return part(name, v, f, mats, bone, uv, 40)


def slab(name, M, outline, thick, mat, bone, bevel=.0012, seg=3):
    """Flat outline (metres, in the frame's xy) pushed along z, edges rounded."""
    M = Matrix(M); n = len(outline); v = [M @ V((x, y, z)) for z in (0, thick) for x, y in outline]; f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]; uv = [(x * 100, y * 100) for _ in (0, 1) for x, y in outline]; return part(name, v, f, mat, bone, uv, 30, bevel, seg)


def round_rect(w, h, r, n=6, skew=0.):
    out = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1): t = math.radians(a + 90 * i / n); x, y = cx + r * math.cos(t), cy + r * math.sin(t); out.append((x + skew * y, y))
    return out


def screw(name, p, d, bone, r=.0026): return lathe(name, frame(p, d), [(0, .0009, 0), (r * .42, .0009, 0), (r * .5, -.0002, 1), (r * .52, .0011, 0), (r * .86, .0011, 0), (r, .0004, 0), (r, -.001, 0)], ["Titanium", "Black_Matt"], bone, 16)


def ground(objs):
    v, f = [], []
    for o in objs: b = len(v); v += [o.matrix_world @ q.co for q in o.data.vertices]; f += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(v, f)
