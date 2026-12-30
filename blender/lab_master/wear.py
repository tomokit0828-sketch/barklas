"""Surfaces as a painter would finish them: paint worn off the edges, dirt in the grooves, uneven gloss.  Built as Blender shaders, then baked into one set of textures.
python wear.py in.blend out.blend name [size] [samples]      glass, displays and tiny lamps keep their own materials"""
import os, sys, time
import bpy, bmesh, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
import heapq
src, dst, NAME = sys.argv[1:4]; PX = int(sys.argv[4]) if len(sys.argv) > 4 else 4096; SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 6; t0 = time.time(); K = float(os.environ.get("WEAR_SCALE", 1))          # size of the model against the size it is worn at; PREVIEW=1 saves the live shaders without baking
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene; bpy.ops.preferences.addon_enable(module="cycles"); sc.render.engine = "CYCLES"; sc.cycles.samples = SPP; sc.cycles.use_denoising = False
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import lamptexels, materials; print("substances set", sum(materials.apply(m) for m in bpy.data.materials)); KEEP = ("Clear", "Fluid", "H_Screen", "Elastic")
#            worn edge colour, how much, dirt
WEAR = {"H_Cone": ((.72, .76, .72), .45, .6), "H_Bronze": ((.48, .32, .27), .6, .7), "H_Ring": ((.68, .68, .66), .45, .8), "H_Braid": ((.11, .11, .11), .3, .5), "H_Cover": ((.70, .66, .62), .6, .8), "H_BlueJaw": ((.20, .24, .33), .5, .7), "H_SkullR": ((.45, .45, .42), .55, .9), "H_Crown": ((.55, .55, .50), .7, .7), "H_CrownR": ((.45, .45, .40), .7, .7), "H_MaskShell": ((.060, .058, .058), .35, .7), "H_Skull": ((.70, .69, .65), .55, .9), "H_Blue": ((.34, .40, .52), .55, .85), "H_LampFace": ((.40, .37, .35), .15, .4), "H_BlueEye": ((.20, .22, .33), .35, .4), "H_BlueRim": ((.34, .41, .56), .5, .3), "H_Purple": ((.40, .30, .48), .28, .5), "H_PurpleHex": ((.40, .38, .42), .35, .5), "H_Can": ((.15, .15, .16), .55, .7), "H_Magenta": ((.55, .25, .48), .45, .5), "H_Gun": ((.56, .54, .52), .75, .95), "H_Dark": ((.27, .27, .28), .6, .85), "H_Rubber": ((.075, .073, .072), .5, .8), "H_Cushion": ((.04, .04, .045), .4, .4), "H_Foam": ((.035, .03, .04), .3, .4), "H_BlueTab": ((.20, .35, .75), .4, .4), "H_HoseM": ((.40, .05, .22), .10, .8), "H_HoseR": ((.75, .10, .08), .15, .9), "H_Chrome": ((.8, .8, .8), .3, .6), "H_Eye": ((.30, .33, .42), .35, .4), "H_Pleat": ((.42, .20, .38), .5, .5), "H_Pipe": ((.07, .055, .05), .3, .5), "H_Navy": ((.22, .24, .30), .5, .5), "H_Rod": ((.45, .43, .44), .6, .6), "H_Pale": ((.70, .66, .64), .6, .7), "H_Black2": ((.10, .10, .11), .5, .5), "H_Key": ((.45, .44, .43), .4, .6), "H_Grey": ((.10, .10, .10), .4, .2), "H_Label": ((.16, .16, .16), .45, .4), "H_White": ((.45, .45, .45), .20, .0), "H_Steel": ((.62, .64, .65), .5, .85), "H_Rose": ((.65, .30, .48), .45, .5), "H_Piping": ((.09, .075, .11), .3, .5), "H_Cord": ((.8, .1, .3), 0., .4), "H_Cloth": ((.4, .02, .03), 0., .7),
        "Shell_Black": ((.26, .25, .28), .75, .45), "Gunmetal": ((.62, .60, .66), .7, .7), "Violet_Anodised": ((.45, .32, .75), .5, .4), "Titanium": ((.72, .70, .74), .5, .6), "Carbon": ((.08, .08, .09), .3, .4), "Black_Matt": ((.06, .06, .07), .5, .4), "Elastomer": ((.05, .05, .055), .4, .4), "Hose": ((.05, .05, .055), .3, .4)}
SCAR = {"H_Blue": .06, "H_BlueEye": 0., "H_Purple": .10, "H_PurpleHex": 0., "H_Magenta": .10, "H_Pleat": .10, "H_Eye": 0., "H_Rubber": .05, "H_MaskShell": .05, "H_Chin": .10, "H_Foam": 0., "H_Label": .35, "H_White": .08, "H_Star": .05}          # chips and scratches: sprayed parts in the pictures are smooth, the label is not
GRAIN = {"H_Can": 3.8, "H_Dark": 2.2, "H_Rubber": 1.3, "H_MaskShell": 1.3, "H_Blue": .5, "H_BlueEye": .3, "H_Eye": .1, "H_Purple": .5, "H_Foam": 2.}          # sand of the casting, tooth of the rubber
#  light guides and lamp glass: brightest where the source sits behind them, deeper colour towards the rim.  the figures are what the middle gains (linear colour)
LAMPS = {"H_BoltLamp": (0, .06, .05), "H_Cloth": (.03, .01, .01), "H_RedMid": (.10, .02, .01), "H_GreenEye": (.06, .16, .02), "H_GreenDot": (.10, .06, .01), "H_Green": (.16, .10, .01), "H_GreenDim": (0, 0, 0), "H_Red": (.0, .070, .035), "H_RedEye": (0, 0, 0), "H_RedDim": (.12, .012, .006), "H_Pink": (.0, .045, .050), "H_Teal": (.03, .12, .12), "H_Lamp": (0, .03, .03), "H_LampMid": (0, .06, .05), "H_LampHot": (0, .16, .12)}; SPILL = float(os.environ.get("SPILL", 26)); SPILL_OF = {"H_BoltLamp": .6, "H_Lamp": .15, "H_LampMid": .15, "H_LampHot": .15, "H_RedEye": .13, "H_Green": .14, "H_GreenEye": .13, "H_GreenDot": .015, "H_Pink": .45, "H_Red": 1.6}; LIPGLOW = .11; GREENGLOW = .24
FRONT_ = ((0., "ee2458"), (.24, "ff3f6c"), (.60, "ff6c64"), (1., "ff9468")); RAMP = {**{k: FRONT_ for k in ("H_Lamp", "H_LampMid", "H_LampHot", "H_BoltLamp")}, "H_Cloth": ((0., "2a0305"), (.45, "a81018"), (1., "e01c24")), "H_Green": ((0., "2f9e00"), (.30, "4be003"), (.62, "57f708"), (1., "7dff36")), "H_RedEye": ((0., "7a0a10"), (.22, "dc1219"), (.46, "fd3a3d"), (.68, "fc6664"), (1., "ff9090")),
        "H_GreenEye": ((0., "0a6a12"), (.18, "12d01c"), (.42, "38f83e"), (.68, "66fc66"), (1., "92ff90"))}          # both eyes burn alike: same steps from a deep rim to a pale core          # read off the pictures of the helmet
HALO = []; DG = bpy.context.evaluated_depsgraph_get()
def cores(o):
    """Vertex value Core: 0 at the rim of a lamp, 1 in its middle.  The faces are cut fine enough to carry it."""
    slot = {i for i, m in enumerate(o.data.materials) if m and m.name in LAMPS}
    if not slot: return
    bm = bmesh.new(); bm.from_mesh(o.data); lay = bm.verts.layers.float.new("Core"); mine = lambda: [f for f in bm.faces if f.material_index in slot]; area = sum(f.calc_area() for f in mine()); h = max(.0010 * K, min(.0024 * K, area ** .5 / 14))
    bmesh.ops.triangulate(bm, faces=[f for f in mine() if len(f.verts) > 3]); n_ = 0; heap = [(-e.calc_length(), i, e) for i, e in enumerate(bm.edges) if e.calc_length() > h and any(f.material_index in slot for f in e.link_faces)]; heapq.heapify(heap)
    while heap:                                  # halve the longest edge, join its middle to the corner across: always clean triangles
        l_, _, e = heapq.heappop(heap)
        if not e.is_valid or abs(e.calc_length() + l_) > 1e-9: continue
        fs = [f for f in e.link_faces if f.material_index in slot]; new = [*bmesh.utils.edge_split(e, e.verts[0], .5)]; mid = next(x for x in new if isinstance(x, bmesh.types.BMVert))
        for f in fs: far_ = next(v for v in f.verts if v is not mid and not any(mid in q.verts for q in v.link_edges if q in f.edges)); bmesh.utils.face_split(f, mid, far_)
        for q in mid.link_edges:
            if q.calc_length() > h: n_ += 1; heapq.heappush(heap, (-q.calc_length(), 10 ** 7 + n_, q))
    todo = set(mine()); one = None
    if o.name.startswith(("Lamp_Front", "Lamp_R")):          # rim, middle and centre of the front lamp are three materials but one glass: one fall of light runs through all of them
        vs = {v for f in todo for v in f.verts}; n = sum((f.normal * f.calc_area() for f in todo), Vector()).normalized(); one = (sum((f.calc_center_median() * f.calc_area() for f in todo), Vector()) / sum(f.calc_area() for f in todo), n)
        far_ = {v: ((v.co - one[0]) - n * (v.co - one[0]).dot(n)).length for v in vs}; R_ = max(far_.values()); [v.__setitem__(lay, max(0., 1 - (far_[v] / R_) ** 2)) for v in vs]
    lamp_edge = lambda e: len(e.link_faces) != 2 or e.link_faces[0].material_index != e.link_faces[1].material_index
    while todo:
        f0 = todo.pop(); patch = [f0]; stack = [f0]; edge = set()
        while stack:
            for e in stack.pop().edges:
                if lamp_edge(e): edge.update(e.verts); continue
                for g in e.link_faces:
                    if g in todo: todo.discard(g); patch.append(g); stack.append(g)
        if any(len(e.link_faces) == 2 and lamp_edge(e) for f in patch for e in f.edges): edge = {v for f in patch for e in f.edges if len(e.link_faces) == 2 and lamp_edge(e) for v in e.verts}          # a stray crack inside a lens is no rim
        vs = {v for f in patch for v in f.verts}
        if not edge:                             # a lamp that is a body of its own: its broad face glows, the bevels and sides are the rim
            n = sum((f.normal * f.calc_area() for f in patch if abs(f.normal.dot(max(patch, key=lambda q: q.calc_area()).normal)) > .97 and f.normal.dot(max(patch, key=lambda q: q.calc_area()).normal) > 0), Vector()).normalized() if len(patch) < 400 else None
            if n is None: ns = {}; [ns.__setitem__(k, ns.get(k, 0) + f.calc_area()) for f in patch for k in [tuple(round(c, 1) for c in f.normal)]]; n = Vector(max(ns, key=ns.get)).normalized()
            edge = {v for f in patch if abs(f.normal.dot(n)) < .96 for v in f.verts}
        area_ = sum(f.calc_area() for f in patch) or 1e-12; mid_ = sum((f.calc_center_median() * f.calc_area() for f in patch), Vector()) / area_; mt = o.data.materials[f0.material_index]
        if area_ > 2.5e-5 * K * K and not o.name.startswith("Ear_Lamp") and mt.name in ("H_Red", "H_RedEye", "H_Green", "H_GreenEye", "H_Pink", "H_LampHot"):          # its light on the parts beside it, which a sunk lamp cannot reach by itself
            far = max((f.calc_center_median() - mid_ for f in patch), key=lambda q: q.length); picks = [Vector()] + ([far * .6, far * -.6] if far.length > .012 * K else [])
            for q in picks:
                f = min(patch, key=lambda f: (f.calc_center_median() - mid_ - q).length)
                c_ = o.matrix_world @ f.calc_center_median(); up_ = min(.0130 * K, area_ ** .5 * .75); ways = [d_ for d_ in (f.normal, -f.normal) if not sc.ray_cast(DG, c_ + d_ * .0004 * K, d_, distance=.03 * K)[0]] if (f.calc_center_median() - mid_ - q).length < .010 * K else []
                if ways: HALO.append((c_ + ways[0] * up_, mt.name, {"H_Red": 1.6, "H_RedEye": .25, "H_Pink": .3, "H_Green": .25, "H_GreenEye": .25}.get(mt.name, 1.) * min(1.4, (area_ ** .5 / (.020 * K)) ** 2) / len(picks) ** .5 * (up_ / (.0130 * K)) ** 2))
        if o.name.startswith("EyeG_Light"):          # green light on the ball round the slit, as the red one has on its shutter
            c0 = sum((v.co for v in vs), Vector()) / len(vs); ax = max((v.co - c0 for v in vs), key=lambda q: q.length).normalized(); hl = max(abs((v.co - c0).dot(ax)) for v in vs); out_ = sum((f.normal * f.calc_area() for f in patch), Vector()).normalized(); out_ *= -1 if out_.y > 0 else 1; up_ = out_.cross(ax).normalized(); up_ *= -1 if up_.z < 0 else 1
            for k_ in (-.9, -.7, -.5, -.3, -.1, .1, .3, .5, .7, .9): HALO.append((o.matrix_world @ (c0 + ax * hl * k_ + (up_ * .0060 * (1 - .35 * k_ * k_) + out_ * (.0056 - .0024 * k_ * k_)) * K), "H_GreenEye", GREENGLOW))
        if o.name.startswith("EyeR_Light"):          # a round bar: hot along its middle, deep red towards both ends and its underside
            c0 = sum((v.co for v in vs), Vector()) / len(vs); ax = max((v.co - c0 for v in vs), key=lambda q: q.length).normalized(); hl = max(abs((v.co - c0).dot(ax)) for v in vs)
            up_ = Vector((0, 0, 1)); up_ = (up_ - ax * up_.dot(ax)).normalized(); st = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., (x - a) / (b - a))))
            for v in vs: u_ = v.normal.dot(up_); v[lay] = st(.80, -.62, u_) * (1 - .62 * (abs((v.co - c0).dot(ax)) / hl) ** 3) * (1 - .8 * st(-.72, -.95, u_))          # deep red along the top, palest low in the middle, plain red at the ends
            out_ = ax.cross(up_); out_ *= -1 if out_.y > 0 else 1
            for k_ in (-1.0, -.78, -.56, -.33, -.11, .11, .33, .56, .78, 1.0): HALO.append((o.matrix_world @ (c0 + ax * hl * k_ + (up_ * .0060 + out_ * .0052) * K), "H_RedEye", LIPGLOW))          # red light on the shutter above the slit
            continue
        if o.name.startswith("Aerial_"):          # strip and cap of the aerial are one light guide: even from end to end, only its outer rim sinks a little, nothing at the joint
            if "_Tip_" in o.name: [v.__setitem__(lay, .80) for v in vs]; continue
            cap = bpy.data.objects[o.name.replace("_Light_", "_Tip_")]; kc = KDTree(len(cap.data.vertices)); [kc.insert(o.matrix_world.inverted() @ (cap.matrix_world @ v.co), i) for i, v in enumerate(cap.data.vertices)]; kc.balance(); far_ = {v: kc.find(v.co)[2] for v in vs}; rim = [v for v in edge if far_[v] > .0016 * K]; kd = KDTree(len(rim)); [kd.insert(v.co, i) for i, v in enumerate(rim)]; kd.balance()
            for v in vs: q = max(min(1., kd.find(v.co)[2] / (.0022 * K)), 1 - min(1., far_[v] / (.0040 * K))); v[lay] = .80 * q * q * (3 - 2 * q)
            continue
        if one: continue
        if not o.name.startswith("Eye"):         # a round glass: the light falls off evenly from its centre, whatever rings and fans its mesh is made of
            n = sum((f.normal * f.calc_area() for f in patch), Vector()); n = n.normalized() if n.length > .3 * area_ else None; far_ = {v: ((v.co - mid_) - n * (v.co - mid_).dot(n)).length for v in vs} if n else {}; R_ = max(far_.values(), default=0); rims = [far_[v] for v in edge if v in far_ and far_[v] > .7 * R_]
            if n and min(far_.values()) < .2 * R_ and len(rims) > 12 and min(rims) > .88 * R_ and area_ > 2.3 * R_ * R_: [v.__setitem__(lay, max(0., 1 - (far_[v] / R_) ** 2) ** .8) for v in vs]; print("round glass", o.name, mt.name); continue
        if not edge: continue
        kd = KDTree(len(edge)); [kd.insert(v.co, i) for i, v in enumerate(edge)]; kd.balance(); d = {v: kd.find(v.co)[2] for v in vs}; top = max(d.values())
        for v in vs - edge: v[lay] = d[v] / top if top > 1e-6 else 0
        for _ in range(0 if o.name.startswith("Eye") else 5):          # no creases where the nearest rim changes
            q = {v: (v[lay] + sum(w[lay] for w in ns) / len(ns)) / 2 for v in vs for ns in [[e.other_vert(v) for e in v.link_edges if e.other_vert(v) in vs]] if ns}; [v.__setitem__(lay, c) for v, c in q.items()]
    bm.to_mesh(o.data); bm.free()
objs = [o for o in bpy.data.objects if o.type == "MESH"]; [cores(o) for o in objs]; halos = []
for p_, n_, e_ in HALO:
    l_ = bpy.data.lights.new("Halo", "POINT"); l_.color = next(n for n in bpy.data.materials[n_].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Color"].default_value[:3]; l_.energy = float(os.environ.get("HALO", .038)) * K * K * e_; l_.shadow_soft_size = .004 * K; q_ = bpy.data.objects.new("Halo", l_); sc.collection.objects.link(q_); q_.location = p_; q_.visible_camera = q_.visible_glossy = False; halos.append(q_)
chin = [o for o in objs if o.name.startswith(("Chin_Plate", "Cheek_L"))]
if chin:          # the lamps of valve and canisters point away from the chin plates and the rose plate of the cheek
    lk = bpy.data.collections.new("No_Halo"); [lk.objects.link(o) for o in chin]; [setattr(c.light_linking, "link_state", "EXCLUDE") for c in lk.collection_objects]
    for q_ in halos: q_.light_linking.receiver_collection = lk
print("halos", len(halos)); mats = sorted({m for o in objs for m in o.data.materials if m and not m.name.startswith(KEEP)}, key=lambda m: m.name)
for o in objs:
    if "UVMap" not in o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
    a = o.data.uv_layers.new(name="Atlas"); o.data.uv_layers.active = a; o.data.uv_layers["UVMap"].active_render = True
group = {}; [group.setdefault(o["bone"], []).append(o) for o in objs]; objs = []
for b_, q in group.items():                  # one mesh per bone: baking rebuilds the scene for every object
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in q]; bpy.context.view_layer.objects.active = q[0]
    if len(q) > 1: bpy.ops.object.join()
    if not b_.startswith("skin:"): q[0].name = q[0].data.name = f"{NAME}_{b_}"
    q[0].data.uv_layers["UVMap"].active_render = True; q[0].data.uv_layers.active = q[0].data.uv_layers["Atlas"]; objs.append(q[0])
def buried(obs):
    """Faces nothing outside can see: backs of plates, ends of pins inside a socket.  Rays towards 60 directions; seen once is seen."""
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector; V_, F_, own = [], [], []; n = 0
    for k, o in enumerate(obs): me = o.data; me.calc_loop_triangles(); c = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", c); t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", t); q = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get("polygon_index", q); M_ = np.array(o.matrix_world); V_.append(c.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3]); F_.append(t.reshape(-1, 3) + n); own.append(np.c_[np.full(len(q), k), q]); n += len(me.vertices)
    V_, F_, own = np.concatenate(V_), np.concatenate(F_), np.concatenate(own); T_ = V_[F_]; mid = T_.mean(1); nn = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-20)[:, None]; ray = RayMeshIntersector(trimesh.Trimesh(V_, F_, process=False)); dark = np.ones(len(F_), bool)
    i = np.arange(60) + .5; z = 1 - 2 * i / 60; a = i * 2.399963; D_ = np.c_[np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z]; D_ = D_[np.random.default_rng(1).permutation(60)]
    for d in D_:
        w = np.flatnonzero(dark & (nn @ d > .03))
        if len(w): dark[w[~ray.intersects_any(mid[w] + nn[w] * 2e-5 + d * 2e-5, np.repeat(d[None], len(w), 0))]] = False
    out = [np.ones(len(o.data.polygons), bool) for o in obs]; [out[k].__setitem__(own[own[:, 0] == k][~dark[own[:, 0] == k], 1], False) for k in range(len(obs))]; ar = np.linalg.norm(np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]), axis=1); print("buried", round(100 * ar[dark].sum() / ar.sum()), "% of the area", flush=True); return out
def unwrap():
    """The picture goes to what can be seen; buried faces share a corner of it."""
    bpy.ops.object.mode_set(mode="OBJECT"); hid = buried(baked)
    for want in (False, True):
        for o, h in zip(baked, hid): o.data.polygons.foreach_set("select", h == want)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0., area_weight=.3); bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode="OBJECT")
    for o, h in zip(baked, hid):
        l = o.data.uv_layers["Atlas"].data; u = np.empty(len(l) * 2, np.float32); l.foreach_get("uv", u); u = u.reshape(-1, 2); w = np.repeat(h, [len(p.vertices) for p in o.data.polygons]); u[w] = u[w] * .10 + (3., 0.); l.foreach_set("uv", u.ravel())
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
baked = [o for o in objs if any(m in mats for m in o.data.materials)]
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in baked]; bpy.context.view_layer.objects.active = baked[0]
if not os.environ.get("PREVIEW"): bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); unwrap(); bpy.ops.uv.pack_islands(rotate=True, margin=2.5 / PX, margin_method="ADD", shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT"); print("unwrapped", len(baked), "parts", round(time.time() - t0), "s", flush=True)
img = {}
for k, px, col in (("Base", PX, True), ("ORM", PX, False), ("Normal", PX, False)): i = bpy.data.images.new(f"Bake_{NAME}_{k}", px, px, float_buffer=False); i.colorspace_settings.name = "sRGB" if col else "Non-Color"; img[k] = i
rig = {}
for m in mats:                               # shader: edge mask from the bevel node, dirt from occlusion, both broken up by noise
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); I = b.inputs; out = next(n for n in N if n.type == "OUTPUT_MATERIAL"); new = lambda t, **k: (lambda n: ([setattr(n, a, v) for a, v in k.items()], n)[1])(N.new(t))
    def math_(op, a, c=None, d=None):
        n = new("ShaderNodeMath", operation=op, use_clamp=op in ("MULTIPLY_ADD",)); [L.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", v) for i, v in enumerate((a, c, d)) if v is not None]; return n.outputs[0]
    def ramp(v, lo, hi): n = new("ShaderNodeMapRange", clamp=True, interpolation_type="SMOOTHSTEP"); L.new(v, n.inputs[0]); n.inputs[1].default_value, n.inputs[2].default_value = lo, hi; return n.outputs[0]
    def noise(s, det=6, rough=.6): c = new("ShaderNodeTexCoord"); n = new("ShaderNodeTexNoise"); L.new(c.outputs["Object"], n.inputs["Vector"]); n.inputs["Scale"].default_value = s / K; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rough; return n.outputs[0]
    def mix(f, a, c): n = new("ShaderNodeMix", data_type="RGBA"); L.new(f, n.inputs[0]) if hasattr(f, "links") else setattr(n.inputs[0], "default_value", f); [L.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", (*v[:3], 1)) for i, v in ((6, a), (7, c))]; return n.outputs[2]
    base = I["Base Color"].links[0].from_socket if I["Base Color"].links else tuple(I["Base Color"].default_value); rough, metal = I["Roughness"].default_value, I["Metallic"].default_value; w = WEAR.get(m.name)
    if w:
        fam = materials.finish(m.name); bare = fam in (materials.FINISH["bare"], materials.FINISH["cast"])
        def scratch(turn, s):            # long hairlines: contour of a noise stretched forty times
            c = new("ShaderNodeTexCoord"); p = new("ShaderNodeMapping"); L.new(c.outputs["Object"], p.inputs["Vector"]); p.inputs["Rotation"].default_value = turn; p.inputs["Scale"].default_value = (s / K, s / K * .025, s / K); n = new("ShaderNodeTexNoise"); L.new(p.outputs[0], n.inputs["Vector"]); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = 1
            return math_("SUBTRACT", 1., ramp(math_("ABSOLUTE", math_("SUBTRACT", n.outputs[0], .5)), .002, .010))
        black = m.name in ("H_Rubber", "H_MaskShell", "H_Can", "H_Cushion", "H_Foam", "H_Pipe", "H_Black2", "Black_Matt", "Elastomer", "Hose"); painted = m.name in ("H_Blue", "H_BlueEye", "H_Purple", "Shell_Black", "H_Skull", "H_SkullR", "H_CrownR", "H_Crown", "H_Eye"); soft = m.name.startswith(("H_Hose", "H_Foam", "H_Cushion", "H_Cord"))
        geo = new("ShaderNodeNewGeometry"); bev = new("ShaderNodeBevel", samples=6); bev.inputs[0].default_value = fam["round"] * K; wide = new("ShaderNodeBevel", samples=8); wide.inputs[0].default_value = .0024 * K
        dot = new("ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(geo.outputs["Normal"], dot.inputs[0]); L.new(wide.outputs[0], dot.inputs[1]); ao = new("ShaderNodeAmbientOcclusion", samples=8); ao.inputs["Distance"].default_value = .007 * K; deep = new("ShaderNodeAmbientOcclusion", samples=8); deep.inputs["Distance"].default_value = .030 * K
        open_ = ramp(ao.outputs["AO"], .55, .9); edge = math_("MULTIPLY", ramp(math_("SUBTRACT", 1., dot.outputs["Value"]), .004, fam["rim"]), open_)          # only edges a hand can reach
        patchy = ramp(noise(48), .38, .62); fine = ramp(noise(420, 3), .40, .60); lines = math_("MULTIPLY", math_("MAXIMUM", scratch((.3, .9, .2), 300), scratch((1.2, .1, 1.1), 240)), ramp(noise(34, 5), .52, .66)); chips = math_("MULTIPLY", math_("MULTIPLY", ramp(noise(150, 9, .74), .68, .71), ramp(noise(26, 3), .50, .62)), 0. if soft else SCAR.get(m.name, .8) * w[1])
        mask = math_("MINIMUM", 1., math_("MAXIMUM", math_("MULTIPLY", math_("MULTIPLY", edge, math_("ADD", *((.62, math_("MULTIPLY", patchy, .38)) if bare else (.30, math_("MULTIPLY", patchy, .70))))), math_("MULTIPLY", math_("ADD", .5, math_("MULTIPLY", fine, .5)), w[1])), math_("MAXIMUM", chips, math_("MULTIPLY", lines, 0. if soft else min(.45, SCAR.get(m.name, .45)) * w[1]))))
        dirt = math_("MULTIPLY", math_("MULTIPLY", ramp(math_("SUBTRACT", 1., ao.outputs["AO"]), .18, .75), math_("ADD", .55, math_("MULTIPLY", patchy, .45))), w[2]); dust = math_("MULTIPLY", math_("MULTIPLY", ramp(noise(30, 12, .78), .47, .74), math_("ADD", .4, math_("MULTIPLY", fine, .6))), .045 if black else .05)
        tone = math_("ADD", .74, math_("MULTIPLY", noise(16, 9, .68), .48)); shade = math_("MULTIPLY", tone, math_("ADD", .14, math_("MULTIPLY", ramp(deep.outputs["AO"], .14, .95), .86))); hsv = new("ShaderNodeHueSaturation"); L.new(shade, hsv.inputs["Value"]); (L.new(base, hsv.inputs["Color"]) if hasattr(base, "links") else setattr(hsv.inputs["Color"], "default_value", base)); L.new(math_("ADD", 1.30, math_("MULTIPLY", ramp(deep.outputs["AO"], .14, .95), -.30)), hsv.inputs["Saturation"])
        up = new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], up.inputs[0]); tint = mix(ramp(up.outputs[2], -.75, .90), *(((.88, .86, .88), (1.04, 1.05, 1.08)) if m.name in ("H_Skull", "H_SkullR", "H_Pale", "H_Crown", "H_CrownR", "H_Can", "H_Grey", "H_Cover") else ((.88, .82, .90), (.98, .86, 1.0)) if m.name in ("H_Purple", "H_PurpleHex") else ((.92, .86, 1.02), (1.10, 1.04, 1.12)) if m.name in ("H_Magenta", "H_Chin", "H_Pleat") else ((.36, .26, .24), (1.22, 1.26, 1.45)) if m.name == "H_BlueEye" else ((.30, .24, .30), (1.35, 1.35, 1.30)) if m.name == "H_Eye" else ((.40, .80, 1.10), (.55, .95, 1.10)) if m.name == "H_BlueTab" else ((.86, .86, .84), (1.06, 1.06, 1.05)) if m.name in ("H_Gun", "H_Dark", "H_Steel", "H_Ring", "H_Chrome", "H_Cone", "H_Rubber", "H_MaskShell", "H_Black2", "H_Pipe", "H_Rod", "H_Foam", "H_Piping", "H_Cushion", "H_Braid", "H_HoseM", "H_HoseR", "H_White", "H_Print", "H_Label") else ((.82, .82, .92), (1.08, 1.11, 1.22)))); lit = new("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); lit.inputs[0].default_value = 1.; L.new(hsv.outputs[0], lit.inputs[6]); L.new(tint, lit.inputs[7])
        col = mix(dirt, mix(dust, mix(mask, lit.outputs[2], w[0]), (.17, .16, .15)), fam["soil"])
        smear = noise(26, 10, .70)
        def brushed(turn): c = new("ShaderNodeTexCoord"); p = new("ShaderNodeMapping"); L.new(c.outputs["Object"], p.inputs["Vector"]); p.inputs["Rotation"].default_value = turn; p.inputs["Scale"].default_value = (700 / K, 700 / K, 14 / K) if m.name == "H_Steel" else (30 / K, 30 / K, 1500 / K); n = new("ShaderNodeTexNoise"); L.new(p.outputs[0], n.inputs["Vector"]); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = 3; return n.outputs[0]
        lay_ = brushed((.12, .05, 0.)) if fam["brush"] else None; ro = math_("ADD", rough - fam["smear"] / 2, math_("MULTIPLY", ramp(smear, .28, .72), fam["smear"]))
        if lay_: ro = math_("ADD", ro, math_("MULTIPLY", math_("SUBTRACT", lay_, .5), fam["brush"] * 2))
        ro = math_("MAXIMUM", .07, math_("ADD", ro, math_("ADD", math_("MULTIPLY", mask, fam["edge"]), math_("ADD", math_("MULTIPLY", dirt, .35), math_("MULTIPLY", dust, .8))))); me = math_("MULTIPLY", math_("ADD", metal, math_("MULTIPLY", mask, (.9 - metal) if painted else 0.)), math_("SUBTRACT", 1., math_("MAXIMUM", math_("MULTIPLY", dirt, .8), dust)))
        nl = I["Normal"].links; own = nl and not any(n.type == "TEX_IMAGE" and n.image and n.image.name.startswith(("Cast", "Hammered")) for n in N); under = nl[0].from_socket if own else bev.outputs[0]          # sand of a casting is made here, on top of the rounded edge
        if m.name in ("H_Skull", "H_SkullR"):          # blows of the hammer: a shallow bowl each, a crisp ridge where two meet
            c = new("ShaderNodeTexCoord"); vo = new("ShaderNodeTexVoronoi", feature="SMOOTH_F1"); L.new(c.outputs["Object"], vo.inputs["Vector"]); vo.inputs["Scale"].default_value = 70 / K; vo.inputs["Smoothness"].default_value = .16; bl = new("ShaderNodeBump"); bl.inputs["Strength"].default_value = 1.; bl.inputs["Distance"].default_value = .0021 * K
            L.new(math_("MULTIPLY", math_("POWER", vo.outputs["Distance"], 2.), math_("ADD", .45, math_("MULTIPLY", ramp(noise(14, 2), .35, .65), .75))), bl.inputs["Height"]); L.new(under, bl.inputs["Normal"]); under = bl.outputs[0]
        high = math_("SUBTRACT", math_("ADD", math_("MULTIPLY", noise(1100, 2), fam["grain"] * GRAIN.get(m.name, 1.)), math_("MULTIPLY", noise(190, 3), fam["wave"])), math_("MULTIPLY", mask, .6 if fam is materials.FINISH["paint"] else .15))
        if lay_: high = math_("ADD", high, math_("MULTIPLY", lay_, .22))
        hexa = next((n for n in N if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("Hex")), None)
        if hexa: high = math_("ADD", high, math_("MULTIPLY", hexa.outputs[0], 1.6))
        bump = new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .6; bump.inputs["Distance"].default_value = .0004 * K; L.new(high, bump.inputs["Height"]); L.new(under, bump.inputs["Normal"]); L.new(bump.outputs[0], I["Normal"])
        L.new(col, I["Base Color"]); L.new(ro, I["Roughness"]); L.new(me, I["Metallic"]); aov = ao.outputs["AO"]
    else: col, ro, me, aov = base, rough, metal, 1.
    ray = None
    if m.name in LAMPS:
        c = I["Emission Color"].default_value[:3]; hot = LAMPS[m.name]; at_ = new("ShaderNodeAttribute", attribute_name="Core"); cr = new("ShaderNodeValToRGB"); el = cr.color_ramp.elements; cr.color_ramp.interpolation = "EASE"; el[0].position = 0.; el[0].color = (*(v * (.80 if m.name == "H_Green" else .38) for v in c), 1); el[1].position = 1.; el[1].color = (*(min(1., v + h_) for v, h_ in zip(c, hot)), 1); e_ = el.new(.34); e_.color = (*(v * .88 for v in c), 1)
        if m.name in RAMP:
            cr.color_ramp.interpolation = "LINEAR"; el.remove(e_)
            for i_, (p_, h_) in enumerate(RAMP[m.name]): q_ = el[0] if not i_ else el[len(el) - 1] if p_ == 1 else el.new(p_); q_.position = p_; q_.color = (*(((v / 255 + .055) / 1.055) ** 2.4 for v in bytes.fromhex(h_)), 1)
        L.new(at_.outputs["Fac"], cr.inputs[0]); ray = cr.outputs[0]; L.new(ray, I["Emission Color"]); col = tuple(v * (.06 if m.name in RAMP else .45) for v in c); I["Base Color"].default_value = (*col, 1)
    if os.environ.get("PREVIEW") and I["Emission Strength"].default_value: lp = new("ShaderNodeLightPath"); s_ = I["Emission Strength"].default_value; L.new(math_("ADD", s_, math_("MULTIPLY", lp.outputs["Is Diffuse Ray"], s_ * (SPILL * SPILL_OF.get(m.name, 1.) - 1))), I["Emission Strength"])
    em = new("ShaderNodeEmission"); cb = new("ShaderNodeCombineColor"); [L.new(v, cb.inputs[i]) if hasattr(v, "links") else setattr(cb.inputs[i], "default_value", v) for i, v in enumerate((aov, ro, me))]; tgt = new("ShaderNodeTexImage"); uv = new("ShaderNodeUVMap", uv_map="Atlas"); L.new(uv.outputs[0], tgt.inputs[0])
    s = I["Emission Strength"].default_value; g = tuple(c * min(1, s / 8) for c in I["Emission Color"].default_value[:3]) if s else (0, 0, 0); rig[m] = (nt, b, out, em, tgt, col, cb.outputs[0], ray)
if os.environ.get("PREVIEW"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst)); print("PREVIEW", round(time.time() - t0), "s"); sys.exit()
if os.environ.get("UVONLY"):
    k_ = [0., 0.]
    for o in baked:
        me = o.data; me.calc_loop_triangles(); t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("loops", t); u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["Atlas"].data.foreach_get("uv", u); q = u.reshape(-1, 2)[t].reshape(-1, 3, 2); a_, b_ = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; ua = abs(a_[:, 0] * b_[:, 1] - a_[:, 1] * b_[:, 0]) / 2; k_[0] += ua.sum(); ar = np.array([t_.area for t_ in me.loop_triangles]); print("filled", round(k_[0], 3), "pixels per mm", round(float(np.median(np.sqrt(ua / np.maximum(ar, 1e-14)))) * PX / 1000, 2))
    print("UV", round(time.time() - t0), "s"); sys.exit()
sc.render.bake.margin = 4; sc.render.bake.use_selected_to_active = False
holders = {}
for o in baked:                              # kept materials need a target too, or Blender refuses
    for m in o.data.materials:
        if m not in rig and m not in holders: n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.new("tmp", 8, 8); m.node_tree.nodes.active = n; holders[m] = n
for k in ("Base", "ORM", "Normal"):
    for nt, b, out, em, tgt, col, orm, g in rig.values():
        tgt.image = img[k]; nt.nodes.active = tgt
        if k == "Normal": nt.links.new(b.outputs[0], out.inputs[0]); continue
        v = {"Base": col, "ORM": orm}[k]; [nt.links.remove(l) for l in list(em.inputs[0].links)]; nt.links.new(v, em.inputs[0]) if hasattr(v, "links") else setattr(em.inputs[0], "default_value", (*v[:3], 1)); nt.links.new(em.outputs[0], out.inputs[0])
    sc.cycles.samples = max(2, SPP // 2) if k == "Normal" else SPP; bpy.ops.object.bake(type="NORMAL" if k == "Normal" else "EMIT", margin=4); img[k].pack(); print("baked", k, round(time.time() - t0), "s", flush=True)
glow = bpy.data.images.new(f"Bake_{NAME}_Glow", PX // 2, PX // 2, float_buffer=False); glow.colorspace_settings.name = "sRGB"          # light of the lamps on the parts around them
lamp = bpy.data.images.new("tmp_lamp", PX // 2, PX // 2, float_buffer=False); lamp.colorspace_settings.name = "sRGB"
for nt, b, out, em, tgt, col, orm, g in rig.values(): tgt.image = lamp; nt.nodes.active = tgt; [nt.links.remove(l) for l in list(em.inputs[0].links)]; nt.links.new(g, em.inputs[0]) if g else setattr(em.inputs[0], "default_value", (0, 0, 0, 1)); nt.links.new(em.outputs[0], out.inputs[0])
sc.cycles.samples = 2; bpy.ops.object.bake(type="EMIT", margin=4)
for nt, b, out, em, tgt, col, orm, g in rig.values(): tgt.image = glow; nt.nodes.active = tgt; nt.links.new(b.outputs[0], out.inputs[0]); M_ = b.inputs["Metallic"]; [nt.links.remove(l) for l in list(M_.links)]; M_.default_value = 0          # light on bare metal is kept as well
if sc.world: sc.world = None
for nt, b, out, em, tgt, col, orm, g in rig.values():          # the light only needs the finished pictures: following every bounce through the live shaders took ten times as long
    I = b.inputs; uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "Atlas"; pic = {}
    for k in ("Base", "Normal"): pic[k] = nt.nodes.new("ShaderNodeTexImage"); pic[k].image = img[k]; nt.links.new(uv.outputs[0], pic[k].inputs[0])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.uv_map = "Atlas"; nt.links.new(pic["Normal"].outputs[0], nm.inputs["Color"]); nt.links.new(pic["Base"].outputs[0], I["Base Color"]); nt.links.new(nm.outputs[0], I["Normal"]); [nt.links.remove(l) for l in list(I["Roughness"].links)]; I["Roughness"].default_value = .6; nt.nodes.active = tgt
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 0
lamps = [(I_, SPILL * SPILL_OF.get(m.name, 1.)) for m in rig for I_ in [next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]] if I_.default_value]
for I_, k_ in lamps: I_.default_value *= k_
sc.cycles.samples = 32; sc.cycles.use_denoising = True; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT", "COLOR"}, margin=4); [setattr(I_, "default_value", I_.default_value / k_) for I_, k_ in lamps]; a, u = np.empty(len(glow.pixels), np.float32), np.empty(len(glow.pixels), np.float32); glow.pixels.foreach_get(a); lamp.pixels.foreach_get(u); a, u = a.reshape(-1, 4), u.reshape(-1, 4); q = u[:, :3].max(1) > .004; a[q] = u[q]; glow.pixels.foreach_set(a.ravel()); print("lamp pixels", lamptexels.clean(objs, "Atlas", glow, LAMPS)); glow.pack(); bpy.data.images.remove(lamp); [bpy.data.objects.remove(q_) for q_ in halos]; print("baked Glow", round(time.time() - t0), "s", flush=True)
for m, n in holders.items(): m.node_tree.nodes.remove(n)
def finished(m):                             # every substance stays a material of its own; they only share the pictures
    F = bpy.data.materials.new(f"{NAME}_{materials.TABLE[m.name][0]}" if m.name in materials.TABLE else f"{NAME}_{m.name}"); F.use_nodes = True; nt = F.node_tree; b = materials.bsdf(F); tx = {}
    for i, (k, p) in enumerate(img.items()): tx[k] = nt.nodes.new("ShaderNodeTexImage"); tx[k].image = p; tx[k].label = {"Base": "Colour", "ORM": "Roughness (G)  Metal (B)", "Normal": "Relief"}[k]; tx[k].location = (-700, 300 - 300 * i)
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nm = nt.nodes.new("ShaderNodeNormalMap"); sp.location, nm.location = (-350, 0), (-350, -300); L = nt.links.new; L(tx["ORM"].outputs[0], sp.inputs[0]); L(tx["Base"].outputs[0], b.inputs["Base Color"]); L(sp.outputs[1], b.inputs["Roughness"]); L(sp.outputs[2], b.inputs["Metallic"]); L(tx["Normal"].outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"])
    I = materials.bsdf(m).inputs; b.inputs["Emission Color"].default_value = I["Emission Color"].default_value; b.inputs["Emission Strength"].default_value = I["Emission Strength"].default_value; materials.apply(F, m.name, True)
    if m.name in LAMPS or not I["Emission Strength"].default_value: s_ = I["Emission Strength"].default_value; q = nt.nodes.new("ShaderNodeTexImage"); q.image = glow; q.label = "Light of the lamps"; q.location = (-700, -900); L(q.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = s_ or .6
    return F
F = {m: finished(m) for m in rig}
for o in objs:
    me = o.data; old = list(me.materials); idx = np.empty(len(me.polygons), int); me.polygons.foreach_get("material_index", idx); slots = []; to = []
    for m in old:
        q = F.get(m, m)
        if q not in slots: slots.append(q)
        to.append(slots.index(q))
    if any(m in rig for m in old):                           # kept materials go on using their first map, everything else the atlas
        at, u0 = me.uv_layers["Atlas"].data, me.uv_layers["UVMap"].data; a, u = np.empty(len(me.loops) * 2, np.float32), np.empty(len(me.loops) * 2, np.float32); at.foreach_get("uv", a); u0.foreach_get("uv", u); lp = np.repeat(np.array([old[i] in rig for i in idx]), [len(p.vertices) for p in me.polygons]); a, u = a.reshape(-1, 2), u.reshape(-1, 2); u[lp] = a[lp]; me.uv_layers["UVMap"].data.foreach_set("uv", u.ravel())
    me.uv_layers.remove(me.uv_layers["Atlas"]); me.materials.clear(); [me.materials.append(m) for m in slots]; me.polygons.foreach_set("material_index", np.array([to[i] for i in idx])); me.update()
print("materials", len(F), *sorted(m.name for m in F.values()))
for m in list(rig): bpy.data.materials.remove(m)
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst)); print("DONE", round(time.time() - t0), "s")
