"""The suit's own lights take the colour of the backpack: the lamps in its emission pictures, and the lamp caps under them, go from blue to the pack's violet.  Blue-grey trim (lines on gloves and boots) keeps its lightness and saturation and only turns to violet; the navy cloth stays."""
import bpy, numpy as np

VIOLET = np.array([0xa5, 0x3c, 0xff], np.float32) / 255                 # "Glow" in radio_pack/build.py


def read(i): a = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(-1, 4)


def write(i, a): i.pixels.foreach_set(a.ravel()); i.update(); i.pack()


def image(socket):
    todo = [socket]
    while todo:
        for l in todo.pop().links:
            if l.from_node.type == "TEX_IMAGE": return l.from_node.image
            todo += [q for q in l.from_node.inputs if q.is_linked]


def recolour(names=("M_Spine", "M_Suit", "M_Suit_Parts")):
    for m in [bpy.data.materials[n] for n in names if n in bpy.data.materials]:
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); e, c = image(b.inputs["Emission Color"]), image(b.inputs["Base Color"]); lit = None
        if e: a = read(e); v = a[:, :3].max(1); lit = v > .04; a[:, :3] = v[:, None] * VIOLET; write(e, a)
        if c:
            a = read(c); r, g_, u = a[:, 0], a[:, 1], a[:, 2]; hit = (u > .4) & (u - r > .22)
            if lit is not None and len(lit) == len(a): hit |= lit
            v = a[hit, :3].max(1); a[hit, :3] = v[:, None] * VIOLET; print(m.name, "lamp pixels", int(hit.sum()), "of", len(a))
            q = ~hit & (u > .22) & (u - r > .1); lo, hi = a[q, :3].min(1), a[q, :3].max(1); a[q, :3] = np.stack([lo + .5 * (hi - lo), lo, hi], 1)
            if hit.any() or q.any(): write(c, a)
