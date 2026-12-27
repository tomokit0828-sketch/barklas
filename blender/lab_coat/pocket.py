"""What the wearer keeps in the right hip pocket: a notebook and two pens.  Body space in metres, for the coat as it lies under the pack."""
import math
import bpy
from mathutils import Matrix, Vector as V

MATS = {"Pk_Cover": ("23222a", .7), "Pk_Page": ("d8d2c2", .9), "Pk_Pen": ("111114", .35), "Pk_Clip": ("9a9a9e", .3), "Pk_Violet": ("4b0a9c", .4)}


def mats():
    for n, (c, r) in MATS.items():
        m = bpy.data.materials.new(n); m.use_nodes = True; b = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*[(q / 255) ** 2.2 for q in bytes.fromhex(c)], 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = float(n == "Pk_Clip")


def build(coat, col, W=Matrix.Identity(4)):
    """coat: objects of the coat, whose vertices or "Pack" shape are in body metres."""
    mats(); o = next(q for q in coat if q.name.startswith("Pocket_Hip_R")); k = o.data.shape_keys; co = [V(p.co) for p in (k.key_blocks["Pack"].data if k else o.data.vertices)]
    top = max(p.z for p in co); low = min(p.z for p in co); rim = [p for p in co if p.z > top - .012]; mid = [p for p in co if abs(p.z - (top - .08)) < .01]; a, b = min(rim, key=lambda p: p.x), max(rim, key=lambda p: p.x)
    c = sum(rim, V()) / len(rim); d = sum(mid, V()) / len(mid); x = (b - a); x.z = 0; x.normalize(); up = (c - d); up = (up - x * up.dot(x)).normalized(); n = x.cross(up).normalized()
    if n.y > 0: n = -n                       # away from the body (the wearer faces -y)
    c = c - n * .0035; R = Matrix((x, up, n)).transposed().to_4x4(); out = []

    def solid(name, size, at, mat, tilt, r=0.):
        import bmesh
        bm = bmesh.new()
        if r: bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=size[1], matrix=Matrix.Rotation(-math.pi / 2, 4, "X"))
        else: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((*size, 1))); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.0009, segments=2, affect="EDGES")
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.transform(Matrix.Translation(c) @ R @ Matrix.Rotation(tilt, 4, "Z") @ Matrix.Translation(at)); me.materials.append(bpy.data.materials[mat]); me.shade_smooth(); me.set_sharp_from_angle(angle=.6); q = bpy.data.objects.new(name, me); col.objects.link(q); q.matrix_world = W; out.append(q)

    t = -.07; solid("Pk_Book_Pages", (.071, .117, .006), (-.012, -.024, 0), "Pk_Page", t); solid("Pk_Book_Front", (.074, .12, .0009), (-.012, -.024, .0036), "Pk_Cover", t); solid("Pk_Book_Back", (.074, .12, .0009), (-.012, -.024, -.0036), "Pk_Cover", t); solid("Pk_Book_Band", (.005, .1205, .0088), (.014, -.024, 0), "Pk_Violet", t)
    for i, (px, h, tl, m) in enumerate(((.036, .03, .05, "Pk_Pen"), (.047, .021, -.04, "Pk_Clip"))): solid(f"Pk_Pen_{i + 1}", (0, .13, 0), (px, h - .065, .0005), m, tl, .0045); solid(f"Pk_Pen_{i + 1}_Clip", (.0028, .036, .0012), (px, h - .021, .0062), "Pk_Clip", tl)
    return out
