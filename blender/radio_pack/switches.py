"""What every control does.  One table drives the labels, the switch motion, the lamps and the moment each mechanism starts.

All times are frames of the 8 s loop. `on` / `off` = the frame the control begins to move; it needs THROW frames, the mechanism follows.
"""
THROW = 6
# label, on, off, joint it operates, frame the mechanism leaves / regains its stowed position
ROCKERS = (("ANT", 13, 143, "Antenna_Lower", 20, 218),          # raise / lower the antenna
           ("FIN", 16, 143, "Fin_1", 24, 196),                  # lift the cooling fins off the radio
           ("TILT", 22, 158, "Display_Tilt", 30, 204),          # tip the display toward the reader
           ("VIAL", 40, 150, "Vial_Drawer", 48, 187))           # liquid drawer out / in
TOGGLES = (("SUSP", 1, 241, "Suspension_Lock", 1, 241),         # suspension locked / adaptive: up only while walking (Walk clip)
           ("AIR", 44, 150, "Breath", 50, 176),                 # the cover breathes all the time: lever down = shallow, up = deep; the U-tube shows it
           ("LENS", 28, 152, "Lens_Zoom", 36, 192),             # lens forward / back
           ("FEED", 53, 179, "Canister_1", 61, 185))            # capsule pumps
BUTTONS = (("TEL", 43, None, "Handset", 50, 188),               # unlatches the handset
           ("GRIP", 83, None, "Handle_Fold", 90, 180))          # unlatches the carry handle
PAGES = ("HOME", "LOAD", "PACE", "FLUID")                       # keys: page shown on the display
SCREENS = PAGES + ("SYNC",)                                      # SYNC has no key: it comes up by itself when the cables lock
SYNC = dict(press=44, leave=50, dock=70, lock=76, free=186, park=208)   # button on the right shoulder strap: cables run out, plug into the chest dock, and back
KEYS = ((20, 1), (60, 2), (104, 0), (150, 3), (200, 0))         # (frame pressed, page)
AIR, SHALLOW = (50, 70, 156, 176), .55                          # change to deep breathing and back; share of a full breath when shallow


def page(f):
    """Page on the display at frame f (it changes when the key is fully down)."""
    p = 0
    for a, k in KEYS:
        if f >= a + 4: p = k
    if SYNC["lock"] <= f < 108: p = 4
    return p


def linked(f): return SYNC["lock"] <= f < SYNC["free"]


def lamp(i, f):
    """Lamps 1-4: that rocker's part is not stowed.  Lamp 5: nothing is out and the chest cables are parked, safe to put on or take off."""
    out = lambda q: q[4] <= f < q[5]
    return out(ROCKERS[i]) if i < 4 else not any(out(q) for q in (*ROCKERS, TOGGLES[2], *BUTTONS)) and not SYNC["leave"] <= f < SYNC["park"]


def air(f):
    """Depth of breath, SHALLOW..1."""
    s = lambda u: (lambda q: q * q * (3 - 2 * q))(min(1, max(0, u)))
    return SHALLOW + (1 - SHALLOW) * s((f - AIR[0]) / (AIR[1] - AIR[0])) * (1 - s((f - AIR[2]) / (AIR[3] - AIR[2])))
