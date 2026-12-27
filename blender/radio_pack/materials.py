"""Real-world material for every shader: name, finish, density (kg/m3), optical constants.  Stored on the .blend materials and in the GLB extras."""
import bpy

#   shader            real material                                     finish                          density  IOR    roughness (None = keep the procedural map)
TABLE = {
    "Paint_Body":    ("Aluminium 6061-T6",                              "old violet paint, worn at the edges", 2700, None, None),
    "Metal_Dark":    ("Aluminium 6061-T6",                              "black hard-anodised",           2700, None, None),
    "Metal_Box":     ("Aluminium 5052-H32 sheet",                       "black anodised",                2680, None, None),
    "Metal_Fin":     ("Aluminium 6063-T5 extrusion",                    "black anodised",                2700, None, None),
    "Metal_Tube":    ("Aluminium 7075-T6 tube",                         "black anodised",                2810, None, None),
    "Metal_Bright":  ("Stainless steel 304",                            "brushed",                       8000, None, None),
    "Chrome":        ("Stainless steel 316L",                           "satin",                         8000, None, .27),
    "Steel":         ("Spring steel",                                  "ground",                        7850, None, .2),
    "Brass":         ("Brass CuZn37",                                   "violet lacquer",                8440, None, .3),
    "Bare_Alu":      ("Aluminium 5052-H32 sheet, 2 mm",                 "cut by hand, bare",             2680, None, None),
    "Clip_Brass":    ("Aluminium 7075-T6",                              "gold anodised clips",           2810, None, .33),
    "Cotton_Tape":   ("Cotton webbing tape",                            "wound by hand",                 1540, 1.53, None),
    "Carbon":        ("Carbon fibre / epoxy, 3K 2x2 twill",             "clear gloss",                   1550, 1.55, None),
    "Glass":         ("Borosilicate glass 3.3",                         "fire polished",                 2230, 1.473, .0),
    "Liquid":        ("Glycerol 90 % / water 10 %, violet dye",         "20 C",                          1235, 1.458, .0),
    "Liquid_Dark":   ("Glycerol 90 % / water 10 %, concentrated dye",   "20 C",                          1235, 1.458, .0),
    "Water":         ("Water, violet dye",                              "20 C",                          998,  1.333, .0),
    "Bubble":        ("Air",                                            "bubble in glycerol",            1.2,  1 / 1.458, .0),
    "PTFE":          ("PTFE",                                           "moulded, white",                2200, 1.35, .35),
    "Membrane":      ("TPU film, 0.8 mm",                               "frosted, RF-welded",            1200, 1.50, .3),
    "Bone":          ("Polycarbonate",                                  "violet, edge-lit",              1200, 1.585, .3),
    "Hub":           ("POM (acetal)",                                   "moulded, violet",               1410, 1.48, .34),
    "Black":         ("PA66-GF30",                                      "moulded, black",                1370, 1.53, .45),
    "White_Plastic": ("ASA",                                            "moulded",                       1070, 1.52, .35),
    "Red_Plastic":   ("ABS",                                            "moulded, violet",               1050, 1.54, .3),
    "Blue_Plastic":  ("ABS",                                            "moulded, white",                1050, 1.54, .3),
    "Thread_Dim":    ("Bonded nylon thread, Tex 70",                    "dull violet",                  1140, 1.53, .8),
    "PE_Sheet":      ("Polyethylene sheet, 1.5 mm",                     "moulded, black-violet",         950,  1.51, .42),
    "Rubber":        ("EPDM rubber",                                    "moulded",                       1150, 1.52, .62),
    "Rubber_Soft":   ("Silicone rubber, 50 Shore A",                    "matt",                          1130, 1.41, .72),
    "Jacket":        ("Clear polyurethane, 6.4 mm sync cable",         "extruded",                      1150, 1.50, .10),
    "Fibre":         ("PMMA side-emitting fibre, violet cladding",     "three, twisted, 80 mm lay",     1180, 1.49, .28),
    "Hose_Violet":   ("Polyurethane hose",                              "extruded, violet",              1200, 1.50, .28),
    "Canvas":        ("Cordura 500D nylon 6,6 ripstop",                 "PU backed",                     1140, 1.53, None),
    "Canvas_Strap":  ("Nylon 6,6 webbing",                              "woven, black",                 1140, 1.53, None),
    "Leather_Grip":  ("Microfibre synthetic leather",                   "embossed",                      1100, 1.50, None),
    "Leather_Strap": ("Microfibre synthetic leather",                   "embossed",                      1100, 1.50, None),
    "Piping":        ("TPU-coated cord",                                "satin",                         1200, 1.50, .5),
    "Thread":        ("Bonded nylon thread, Tex 70",                    "",                              1140, 1.53, .7),
    "Ink":           ("Ceramic glass ink",                              "fired, white",                  None, 1.52, .4),
    "Label":         ("Pad-printed epoxy ink",                          "pale violet",                   None, 1.55, .5),
    "Ink_Dark":      ("Pad-printed epoxy ink",                          "black",                         None, 1.55, .5),
    "Lamp_Off":      ("Polycarbonate LED lens",                         "violet, unlit",                 1200, 1.585, .15),
    "Screen_Map":    ("Aluminosilicate cover glass on OLED",            "polished",                      2450, 1.51, None),
    "Lens_Glass":    ("Optical glass N-BK7",                            "coated",                        2510, 1.517, None),
}


def apply():
    for n, (real, finish, rho, ior, rough) in TABLE.items():
        m = bpy.data.materials.get(n)
        if not m: continue
        m["real_material"], m["finish"] = real, finish
        if rho: m["density_kg_m3"] = float(rho)
        b = next(k for k in m.node_tree.nodes if k.type == "BSDF_PRINCIPLED")
        if ior: b.inputs["IOR"].default_value = ior
        if rough is not None and not b.inputs["Roughness"].is_linked: b.inputs["Roughness"].default_value = rough
