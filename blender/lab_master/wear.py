"""Surfaces as a painter would finish them: paint worn off the edges, dirt in the grooves, uneven gloss.  Built as Blender shaders, then baked into one set of textures.
python wear.py in.blend out.blend name [size] [samples]      glass, displays and tiny lamps keep their own materials"""
import os, sys, time
import bpy, numpy as np
src, dst, NAME = sys.argv[1:4]; PX = int(sys.argv[4]) if len(sys.argv) > 4 else 4096; SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 6; t0 = time.time(); K = float(os.environ.get("WEAR_SCALE", 1))          # size of the model against the size it is worn at; PREVIEW=1 saves the live shaders without baking
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene; bpy.ops.preferences.addon_enable(module="cycles"); sc.render.engine = "CYCLES"; sc.cycles.samples = SPP; sc.cycles.use_denoising = False
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import materials; print("substances set", sum(materials.apply(m) for m in bpy.data.materials)); KEEP = ("Clear", "Fluid", "H_Screen", "Elastic")
#            worn edge colour, how much, dirt
WEAR = {"H_SkullR": ((.45, .45, .42), .55, .9), "H_Crown": ((.55, .55, .50), .7, .7), "H_Skull": ((.70, .69, .65), .55, .9), "H_Blue": ((.30, .37, .52), .55, .85), "H_Purple": ((.40, .38, .42), .60, .5), "H_PurpleHex": ((.40, .38, .42), .35, .5), "H_Can": ((.15, .15, .16), .55, .7), "H_Magenta": ((.55, .25, .48), .45, .5), "H_Gun": ((.60, .57, .57), .75, .95), "H_Dark": ((.27, .27, .28), .6, .85), "H_Rubber": ((.075, .073, .072), .5, .8), "H_Cushion": ((.04, .04, .045), .4, .4), "H_Foam": ((.05, .045, .055), .4, .4), "H_BlueTab": ((.20, .35, .75), .4, .4), "H_HoseM": ((.30, .05, .16), .15, .5), "H_HoseR": ((.75, .10, .08), .15, .5), "H_Chrome": ((.8, .8, .8), .3, .6), "H_Eye": ((.30, .33, .42), .35, .4), "H_Pleat": ((.42, .20, .38), .5, .5), "H_Pipe": ((.12, .10, .10), .4, .5), "H_Navy": ((.22, .24, .30), .5, .5), "H_Rod": ((.45, .43, .44), .6, .6), "H_Pale": ((.70, .66, .64), .6, .7), "H_Black2": ((.10, .10, .11), .5, .5), "H_Key": ((.45, .44, .43), .4, .6), "H_Grey": ((.10, .10, .10), .8, .5), "H_Label": ((.10, .10, .10), 1., .4), "H_White": ((.45, .45, .45), .20, .0), "H_Steel": ((.75, .76, .76), .5, .85), "H_Rose": ((.65, .30, .48), .45, .5), "H_Piping": ((.20, .16, .24), .4, .5), "H_Cord": ((.8, .1, .3), 0., .4), "H_Cloth": ((.4, .02, .03), 0., .7),
        "Shell_Black": ((.26, .25, .28), .75, .45), "Gunmetal": ((.62, .60, .66), .7, .7), "Violet_Anodised": ((.45, .32, .75), .5, .4), "Titanium": ((.72, .70, .74), .5, .6), "Carbon": ((.08, .08, .09), .3, .4), "Black_Matt": ((.06, .06, .07), .5, .4), "Elastomer": ((.05, .05, .055), .4, .4), "Hose": ((.05, .05, .055), .3, .4)}
SCAR = {"H_Blue": .06, "H_Purple": .10, "H_PurpleHex": 0., "H_Magenta": .10, "H_Pleat": .10, "H_Eye": 0., "H_Rubber": .05, "H_Foam": 0., "H_Label": .95, "H_White": .35}          # chips and scratches: sprayed parts in the pictures are smooth, the label is not
GRAIN = {"H_Can": 3.2, "H_Dark": 2.2, "H_Rubber": 1.3, "H_Blue": .5, "H_Eye": .1, "H_Purple": .5, "H_Foam": 2.}          # sand of the casting, tooth of the rubber
objs = [o for o in bpy.data.objects if o.type == "MESH"]; mats = sorted({m for o in objs for m in o.data.materials if m and not m.name.startswith(KEEP)}, key=lambda m: m.name)
for o in objs:
    if "UVMap" not in o.data.uv_layers: o.data.uv_layers.new(name="UVMap")
    a = o.data.uv_layers.new(name="Atlas"); o.data.uv_layers.active = a; o.data.uv_layers["UVMap"].active_render = True
group = {}; [group.setdefault(o["bone"], []).append(o) for o in objs]; objs = []
for b_, q in group.items():                  # one mesh per bone: baking rebuilds the scene for every object
    bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in q]; bpy.context.view_layer.objects.active = q[0]
    if len(q) > 1: bpy.ops.object.join()
    if not b_.startswith("skin:"): q[0].name = q[0].data.name = f"{NAME}_{b_}"
    q[0].data.uv_layers["UVMap"].active_render = True; q[0].data.uv_layers.active = q[0].data.uv_layers["Atlas"]; objs.append(q[0])
baked = [o for o in objs if any(m in mats for m in o.data.materials)]
bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in baked]; bpy.context.view_layer.objects.active = baked[0]
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0., area_weight=.3); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin=2.5 / PX, margin_method="ADD", shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT"); print("unwrapped", len(baked), "parts", round(time.time() - t0), "s", flush=True)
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
        def scratch(turn, s):            # long hairlines: contour of a noise stretched forty times
            c = new("ShaderNodeTexCoord"); p = new("ShaderNodeMapping"); L.new(c.outputs["Object"], p.inputs["Vector"]); p.inputs["Rotation"].default_value = turn; p.inputs["Scale"].default_value = (s / K, s / K * .025, s / K); n = new("ShaderNodeTexNoise"); L.new(p.outputs[0], n.inputs["Vector"]); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = 1
            return math_("SUBTRACT", 1., ramp(math_("ABSOLUTE", math_("SUBTRACT", n.outputs[0], .5)), .002, .010))
        black = m.name in ("H_Rubber", "H_Can", "H_Cushion", "H_Foam", "H_Pipe", "H_Black2", "Black_Matt", "Elastomer", "Hose"); painted = m.name in ("H_Blue", "H_Purple", "Shell_Black", "H_Skull", "H_SkullR", "H_Crown", "H_Eye"); soft = m.name.startswith(("H_Hose", "H_Foam", "H_Cushion", "H_Cord"))
        geo = new("ShaderNodeNewGeometry"); bev = new("ShaderNodeBevel", samples=6); bev.inputs[0].default_value = .0013 * K; wide = new("ShaderNodeBevel", samples=8); wide.inputs[0].default_value = .0024 * K
        dot = new("ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(geo.outputs["Normal"], dot.inputs[0]); L.new(wide.outputs[0], dot.inputs[1]); ao = new("ShaderNodeAmbientOcclusion", samples=8); ao.inputs["Distance"].default_value = .007 * K; deep = new("ShaderNodeAmbientOcclusion", samples=8); deep.inputs["Distance"].default_value = .030 * K
        open_ = ramp(ao.outputs["AO"], .55, .9); edge = math_("MULTIPLY", ramp(math_("SUBTRACT", 1., dot.outputs["Value"]), .004, .055), open_)          # only edges a hand can reach
        patchy = ramp(noise(48), .38, .62); fine = ramp(noise(420, 3), .40, .60); lines = math_("MULTIPLY", math_("MAXIMUM", scratch((.3, .9, .2), 300), scratch((1.2, .1, 1.1), 240)), ramp(noise(34, 5), .52, .66)); chips = math_("MULTIPLY", math_("MULTIPLY", ramp(noise(150, 9, .74), .68, .71), ramp(noise(26, 3), .50, .62)), 0. if soft else SCAR.get(m.name, .8) * w[1])
        mask = math_("MINIMUM", 1., math_("MAXIMUM", math_("MULTIPLY", math_("MULTIPLY", edge, math_("ADD", .30, math_("MULTIPLY", patchy, .70))), math_("MULTIPLY", math_("ADD", .5, math_("MULTIPLY", fine, .5)), w[1])), math_("MAXIMUM", chips, math_("MULTIPLY", lines, 0. if soft else min(.45, SCAR.get(m.name, .45)) * w[1]))))
        dirt = math_("MULTIPLY", math_("MULTIPLY", ramp(math_("SUBTRACT", 1., ao.outputs["AO"]), .18, .75), math_("ADD", .55, math_("MULTIPLY", patchy, .45))), w[2]); dust = math_("MULTIPLY", math_("MULTIPLY", ramp(noise(30, 12, .78), .47, .74), math_("ADD", .4, math_("MULTIPLY", fine, .6))), .045 if black else .05)
        tone = math_("ADD", .74, math_("MULTIPLY", noise(16, 9, .68), .48)); shade = math_("MULTIPLY", tone, math_("ADD", .14, math_("MULTIPLY", ramp(deep.outputs["AO"], .14, .95), .86))); hsv = new("ShaderNodeHueSaturation"); L.new(shade, hsv.inputs["Value"]); (L.new(base, hsv.inputs["Color"]) if hasattr(base, "links") else setattr(hsv.inputs["Color"], "default_value", base))
        col = mix(dirt, mix(dust, mix(mask, hsv.outputs[0], w[0]), (.17, .16, .15)), (.010, .009, .009))
        smear = noise(42, 10, .72); ro = math_("ADD", math_("ADD", rough - (.21 if black else .17), math_("MULTIPLY", smear, .46 if black else .36)), math_("ADD", math_("MULTIPLY", mask, -.08 if painted else .04), math_("ADD", math_("MULTIPLY", dirt, .35), math_("MULTIPLY", dust, .5)))); me = math_("MULTIPLY", math_("ADD", metal, math_("MULTIPLY", mask, (.9 - metal) if painted else 0.)), math_("SUBTRACT", 1., math_("MAXIMUM", math_("MULTIPLY", dirt, .8), dust)))
        nl = I["Normal"].links; bump = new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .45; bump.inputs["Distance"].default_value = .0004 * K; L.new(math_("SUBTRACT", math_("ADD", math_("MULTIPLY", noise(900, 3), .16 * GRAIN.get(m.name, 1.)), math_("MULTIPLY", noise(210, 4), .25)), mask), bump.inputs["Height"]); L.new(nl[0].from_socket, bump.inputs["Normal"]) if nl else L.new(bev.outputs[0], bump.inputs["Normal"]); L.new(bump.outputs[0], I["Normal"])
        L.new(col, I["Base Color"]); L.new(ro, I["Roughness"]); L.new(me, I["Metallic"]); aov = ao.outputs["AO"]
    else: col, ro, me, aov = base, rough, metal, 1.
    em = new("ShaderNodeEmission"); cb = new("ShaderNodeCombineColor"); [L.new(v, cb.inputs[i]) if hasattr(v, "links") else setattr(cb.inputs[i], "default_value", v) for i, v in enumerate((aov, ro, me))]; tgt = new("ShaderNodeTexImage"); uv = new("ShaderNodeUVMap", uv_map="Atlas"); L.new(uv.outputs[0], tgt.inputs[0])
    s = I["Emission Strength"].default_value; g = tuple(c * min(1, s / 8) for c in I["Emission Color"].default_value[:3]) if s else (0, 0, 0); rig[m] = (nt, b, out, em, tgt, col, cb.outputs[0], (*g, 1))
if os.environ.get("PREVIEW"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(dst)); print("PREVIEW", round(time.time() - t0), "s"); sys.exit()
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
    sc.cycles.samples = max(1, SPP // 2) if k == "Normal" else SPP; bpy.ops.object.bake(type="NORMAL" if k == "Normal" else "EMIT", margin=4); img[k].pack(); print("baked", k, round(time.time() - t0), "s", flush=True)
glow = bpy.data.images.new(f"Bake_{NAME}_Glow", PX // 2, PX // 2, float_buffer=False); glow.colorspace_settings.name = "sRGB"          # light of the lamps on the parts around them
for nt, b, out, em, tgt, col, orm, g in rig.values(): tgt.image = glow; nt.nodes.active = tgt
if sc.world: sc.world = None
lamps = [I_ for m in rig for I_ in [next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]] if I_.default_value]
for I_ in lamps: I_.default_value *= 5
sc.cycles.samples = 48; sc.cycles.use_denoising = True; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT", "COLOR"}, margin=4); glow.pack(); [setattr(I_, "default_value", I_.default_value / 5) for I_ in lamps]; print("baked Glow", round(time.time() - t0), "s", flush=True)
for m, n in holders.items(): m.node_tree.nodes.remove(n)
def finished(m):                             # every substance stays a material of its own; they only share the pictures
    F = bpy.data.materials.new(f"{NAME}_{materials.TABLE[m.name][0]}" if m.name in materials.TABLE else f"{NAME}_{m.name}"); F.use_nodes = True; nt = F.node_tree; b = materials.bsdf(F); tx = {}
    for i, (k, p) in enumerate(img.items()): tx[k] = nt.nodes.new("ShaderNodeTexImage"); tx[k].image = p; tx[k].label = {"Base": "Colour", "ORM": "Roughness (G)  Metal (B)", "Normal": "Relief"}[k]; tx[k].location = (-700, 300 - 300 * i)
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nm = nt.nodes.new("ShaderNodeNormalMap"); sp.location, nm.location = (-350, 0), (-350, -300); L = nt.links.new; L(tx["ORM"].outputs[0], sp.inputs[0]); L(tx["Base"].outputs[0], b.inputs["Base Color"]); L(sp.outputs[1], b.inputs["Roughness"]); L(sp.outputs[2], b.inputs["Metallic"]); L(tx["Normal"].outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"])
    I = materials.bsdf(m).inputs; b.inputs["Emission Color"].default_value = I["Emission Color"].default_value; b.inputs["Emission Strength"].default_value = I["Emission Strength"].default_value; materials.apply(F, m.name, True)
    if not I["Emission Strength"].default_value: q = nt.nodes.new("ShaderNodeTexImage"); q.image = glow; q.label = "Light of the lamps"; q.location = (-700, -900); L(q.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.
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
