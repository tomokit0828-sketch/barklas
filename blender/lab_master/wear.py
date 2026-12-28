"""Surfaces as a painter would finish them: paint worn off the edges, dirt in the grooves, uneven gloss.  Built as Blender shaders, then baked into one set of textures.
python wear.py in.blend out.blend name [size] [samples]      glass, displays and tiny lamps keep their own materials"""
import os, sys, time
import bpy, numpy as np
src, dst, NAME = sys.argv[1:4]; PX = int(sys.argv[4]) if len(sys.argv) > 4 else 4096; SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 6; t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src)); sc = bpy.context.scene; bpy.ops.preferences.addon_enable(module="cycles"); sc.render.engine = "CYCLES"; sc.cycles.samples = SPP; sc.cycles.use_denoising = False
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import materials; print("substances set", sum(materials.apply(m) for m in bpy.data.materials)); KEEP = ("Clear", "Fluid", "H_Screen", "Elastic")
#            worn edge colour, how much, dirt
WEAR = {"H_Skull": ((.55, .54, .50), .55, .75), "H_Blue": ((.42, .43, .45), .85, .6), "H_Purple": ((.40, .38, .42), .60, .5), "H_PurpleHex": ((.40, .38, .42), .35, .5), "H_Can": ((.30, .30, .31), .55, .5), "H_Magenta": ((.55, .25, .48), .45, .5), "H_Gun": ((.62, .58, .58), .8, .7), "H_Dark": ((.30, .30, .31), .7, .6), "H_Rubber": ((.05, .05, .055), .6, .5), "H_Cushion": ((.04, .04, .045), .4, .4), "H_Foam": ((.05, .045, .055), .4, .4), "H_BlueTab": ((.20, .35, .75), .4, .4), "H_HoseM": ((.30, .05, .16), .15, .5), "H_HoseR": ((.75, .10, .08), .15, .5), "H_Chrome": ((.8, .8, .8), .3, .5),
        "Shell_Black": ((.26, .25, .28), .75, .45), "Gunmetal": ((.62, .60, .66), .7, .7), "Violet_Anodised": ((.45, .32, .75), .5, .4), "Titanium": ((.72, .70, .74), .5, .6), "Carbon": ((.08, .08, .09), .3, .4), "Black_Matt": ((.06, .06, .07), .5, .4), "Elastomer": ((.05, .05, .055), .4, .4), "Hose": ((.05, .05, .055), .3, .4)}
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
    def noise(s, det=6, rough=.6): c = new("ShaderNodeTexCoord"); n = new("ShaderNodeTexNoise"); L.new(c.outputs["Object"], n.inputs["Vector"]); n.inputs["Scale"].default_value = s; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rough; return n.outputs[0]
    def mix(f, a, c): n = new("ShaderNodeMix", data_type="RGBA"); L.new(f, n.inputs[0]) if hasattr(f, "links") else setattr(n.inputs[0], "default_value", f); [L.new(v, n.inputs[i]) if hasattr(v, "links") else setattr(n.inputs[i], "default_value", (*v[:3], 1)) for i, v in ((6, a), (7, c))]; return n.outputs[2]
    base = I["Base Color"].links[0].from_socket if I["Base Color"].links else tuple(I["Base Color"].default_value); rough, metal = I["Roughness"].default_value, I["Metallic"].default_value; w = WEAR.get(m.name)
    if w:
        geo = new("ShaderNodeNewGeometry"); bev = new("ShaderNodeBevel", samples=6); bev.inputs[0].default_value = .0013; dot = new("ShaderNodeVectorMath", operation="DOT_PRODUCT"); L.new(geo.outputs["Normal"], dot.inputs[0]); L.new(bev.outputs[0], dot.inputs[1]); edge = ramp(math_("SUBTRACT", 1., dot.outputs["Value"]), .006, .07)
        patchy = ramp(noise(55), .40, .62); fine = ramp(noise(420, 3), .42, .60); chips = math_("MULTIPLY", ramp(noise(130, 8, .72), .655, .69), .7 * w[1]); mask = math_("MINIMUM", 1., math_("MAXIMUM", math_("MULTIPLY", math_("MULTIPLY", edge, math_("ADD", .35, math_("MULTIPLY", patchy, .65))), math_("MULTIPLY", math_("ADD", .55, math_("MULTIPLY", fine, .45)), w[1])), chips))
        ao = new("ShaderNodeAmbientOcclusion", samples=6); ao.inputs["Distance"].default_value = .008; dirt = math_("MULTIPLY", math_("MULTIPLY", ramp(math_("SUBTRACT", 1., ao.outputs["AO"]), .25, .85), math_("ADD", .5, math_("MULTIPLY", patchy, .5))), w[2]); tone = math_("ADD", .84, math_("MULTIPLY", noise(18, 8, .65), .30)); hsv = new("ShaderNodeHueSaturation"); L.new(tone, hsv.inputs["Value"]); (L.new(base, hsv.inputs["Color"]) if hasattr(base, "links") else setattr(hsv.inputs["Color"], "default_value", base))
        col = mix(dirt, mix(mask, hsv.outputs[0], w[0]), (.014, .012, .012)); painted = m.name in ("H_Blue", "H_Purple", "Shell_Black", "H_Skull")
        ro = math_("ADD", math_("ADD", rough - .06, math_("MULTIPLY", noise(75, 9, .7), .16)), math_("ADD", math_("MULTIPLY", mask, -.05 if painted else 0.), math_("MULTIPLY", dirt, .35))); me = math_("MULTIPLY", math_("ADD", metal, math_("MULTIPLY", mask, (.9 - metal) if painted else 0.)), math_("SUBTRACT", 1., math_("MULTIPLY", dirt, .8)))
        nl = I["Normal"].links; bump = new("ShaderNodeBump"); bump.inputs["Strength"].default_value = .35; bump.inputs["Distance"].default_value = .0004; L.new(math_("SUBTRACT", math_("MULTIPLY", noise(900, 3), .15), mask), bump.inputs["Height"]); L.new(nl[0].from_socket, bump.inputs["Normal"]) if nl else L.new(bev.outputs[0], bump.inputs["Normal"]); L.new(bump.outputs[0], I["Normal"])
        L.new(col, I["Base Color"]); L.new(ro, I["Roughness"]); L.new(me, I["Metallic"]); aov = ao.outputs["AO"]
    else: col, ro, me, aov = base, rough, metal, 1.
    em = new("ShaderNodeEmission"); cb = new("ShaderNodeCombineColor"); [L.new(v, cb.inputs[i]) if hasattr(v, "links") else setattr(cb.inputs[i], "default_value", v) for i, v in enumerate((aov, ro, me))]; tgt = new("ShaderNodeTexImage"); uv = new("ShaderNodeUVMap", uv_map="Atlas"); L.new(uv.outputs[0], tgt.inputs[0])
    s = I["Emission Strength"].default_value; g = tuple(c * min(1, s / 8) for c in I["Emission Color"].default_value[:3]) if s else (0, 0, 0); rig[m] = (nt, b, out, em, tgt, col, cb.outputs[0], (*g, 1))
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
for m, n in holders.items(): m.node_tree.nodes.remove(n)
def finished(m):                             # every substance stays a material of its own; they only share the pictures
    F = bpy.data.materials.new(f"{NAME}_{materials.TABLE[m.name][0]}" if m.name in materials.TABLE else f"{NAME}_{m.name}"); F.use_nodes = True; nt = F.node_tree; b = materials.bsdf(F); tx = {}
    for i, (k, p) in enumerate(img.items()): tx[k] = nt.nodes.new("ShaderNodeTexImage"); tx[k].image = p; tx[k].label = {"Base": "Colour", "ORM": "Roughness (G)  Metal (B)", "Normal": "Relief"}[k]; tx[k].location = (-700, 300 - 300 * i)
    sp = nt.nodes.new("ShaderNodeSeparateColor"); nm = nt.nodes.new("ShaderNodeNormalMap"); sp.location, nm.location = (-350, 0), (-350, -300); L = nt.links.new; L(tx["ORM"].outputs[0], sp.inputs[0]); L(tx["Base"].outputs[0], b.inputs["Base Color"]); L(sp.outputs[1], b.inputs["Roughness"]); L(sp.outputs[2], b.inputs["Metallic"]); L(tx["Normal"].outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"])
    I = materials.bsdf(m).inputs; b.inputs["Emission Color"].default_value = I["Emission Color"].default_value; b.inputs["Emission Strength"].default_value = I["Emission Strength"].default_value; materials.apply(F, m.name, True); return F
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
