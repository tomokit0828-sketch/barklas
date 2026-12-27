"""Decluttering for the RTFKT theme: parts left out so that the display, the membrane cover and the liquid vial carry the design.
Delete a line from DROP to bring those parts back."""
import re
import bpy

DROP = (
    r"Blade.*",                                                     # chrome spikes around the outline
    r"Vertebra_(Wing|Bolt)_.*|Spine_Hose_.*",                       # small shiny parts on the spine
    r"Control_(Plate|Rim)|Slot.*|Square_.*|Rocker.*|Toggle_.*|LED.*|Mic_.*",     # second and third rows of controls: the keys stay
    r"Display_Screw_\d|Drive_Screw_\d|Antenna_Cable|Radio_Cable|Antenna_Clamp_Screw_\d|RibbonCable.*|Cord_(Coil|To_.*)",
    r"Logo_Radio|Membrane_Logo|Vial_VOID_(Print|Slot|Chevron|Foot_Notch)",       # one logo: the display
    r"Grommet_.*|Membrane_(Weld|Slot)_.*|Bone_Peg_.*|Cross_Buckle_.*",           # the cover keeps cells, Y bones, straps, hub
    r"Pouch_.*Stitch.*|Belt_Edge_.*|Pouch_(Lace_\d|Flap_Piping|Snap|Strap)",
    r"Cyl_Stud_.*|Tank_(Hose|Rib)_.*",
)
RECOLOUR = {r".*Stitch.*": "Thread_Dim", r"Cross_Strap_.*|Pouch_Band_.*|Back_Pad_.*": "Canvas"}


def apply():
    n = 0
    for o in list(bpy.data.objects):
        if o.type == "MESH" and any(re.fullmatch(p, o.name) for p in DROP): bpy.data.objects.remove(o); n += 1; continue
        for p, m in RECOLOUR.items():
            if o.type == "MESH" and re.fullmatch(p, o.name): o.data.materials[0] = bpy.data.materials[m]
    print("simplified: removed", n, "parts")
