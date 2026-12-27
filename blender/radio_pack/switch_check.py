"""Does every control do what its label says?  Follows the animation frame by frame.   python switch_check.py radio_pack.blend"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import switches as S
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; J = lambda n: bpy.data.objects["JNT_" + n]
names = [f"Rocker_{i}" for i in (1, 2, 3, 4)] + [f"Toggle_{i}" for i in (2, 3, 4)] + ["Button_Blue", "Button_Red"]
rows = (*S.ROCKERS, *S.TOGGLES[1:], *S.BUTTONS); skin = bpy.data.shape_keys[bpy.data.objects["Membrane_Upper_L"].data.shape_keys.name].key_blocks["Breath"]; B = []; pose = lambda o: [*o.location, *o.rotation_euler, *o.scale]
T = {n: [] for n in {*names, "Sync_Button", "Sync_Plug_L", "Sync_Plug_R", "Dock_Ring", "Helm_Ring_L", "Helm_Ring_R", *(r[3] for r in rows if r[3] != "Breath"), "Canister_2", "Canister_3", "Antenna_Middle", "Antenna_Upper", *(f"Fin_{i}" for i in range(2, 6)), *(f"Lamp_{i}" for i in range(1, 6)), *(f"Page_{p}" for p in S.SCREENS[1:])}}
for f in range(1, 241):
    sc.frame_set(f); B.append(skin.value)
    for n in T: T[n].append(pose(J(n)))
moved = lambda n: [f + 1 for f, p in enumerate(T[n]) if max(abs(a - b) for a, b in zip(p, T[n][0])) > 1e-4]
bad = 0
for n, r in zip(names, rows):
    if r[3] == "Breath":                    # always breathing: the lever changes the depth
        a, d = max(B[:S.AIR[0] - 1]), max(B[S.AIR[0]:S.AIR[2]]); up = moved(n)[0]; ok = d > 1.5 * a > 0 and up < S.AIR[0]; bad += not ok
        print(f"{r[0]:5} switch moves from {up:3}: breath {a:.2f} shallow, {d:.2f} deep  {'ok' if ok else 'WRONG'}"); continue
    s, m = moved(n), sorted(f for j in ((r[3], "Canister_2", "Canister_3") if r[0] == "FEED" else (r[3],)) for f in moved(j)); down = r[1] + (4 if "Button" in n or "Toggle" in n else S.THROW)
    ok = bool(s and m) and down <= m[0] and (r[2] is None or r[2] <= max(m)); bad += not ok
    print(f"{r[0]:5} switch moves from {s[0]:3}, thrown {down:3} -> {r[3]:14} moves {m[0]:3}-{m[-1]:3}  {'ok' if ok else 'WRONG'}")
Y = S.SYNC; s, m = moved("Sync_Button"), sorted(moved("Sync_Plug_L") + moved("Sync_Plug_R")); lit = [[f for f in range(1, 241) if T[n][f - 1][6] > .5] for n in ("Dock_Ring", "Helm_Ring_L", "Helm_Ring_R")]; ok = s[0] <= Y["press"] + 1 <= m[0] and m[-1] <= Y["park"] and all(l == [f for f in range(1, 241) if S.linked(f)] for l in lit); bad += not ok
print(f"SYNC  button from {s[0]}, plugs out {m[0]}-{m[-1]}, chest and headgear rings lit {lit[0][0]}-{lit[0][-1]}  {'ok' if ok else 'WRONG'}")
for f in range(1, 241):
    for i in range(5): bad += (T[f"Lamp_{i+1}"][f - 1][6] > .5) != S.lamp(i, f)
    for k, p in enumerate(S.SCREENS[1:], 1): bad += (T[f"Page_{p}"][f - 1][2] > -.05) != (S.page(f) == k)
out = {}                                    # lamps against the parts themselves: off / WEAR OK only when within 0.7 mm and 0.5 degrees of stowed
parts = [["Antenna_Lower", "Antenna_Middle", "Antenna_Upper"], [f"Fin_{i}" for i in range(1, 6)], ["Display_Tilt"], ["Vial_Drawer"], ["Lens_Zoom", "Handset", "Handle_Fold", "Sync_Plug_L", "Sync_Plug_R"]]
away = lambda n, f: max(abs(a - b) for a, b in zip(T[n][f - 1], T[n][0])) > .009
for i, g in enumerate(parts):
    fr = [f for f in range(1, 241) if any(away(n, f) for n in g)]; lit = [f for f in range(1, 241) if (S.lamp(i, f) if i < 4 else not S.lamp(4, f))]
    late = [f for f in fr if f not in lit]; bad += len(late); print(f"{', '.join(g)[:44]:44} out {fr[0]}-{fr[-1]}, shown {lit[0]}-{lit[-1]}  {'ok' if not late else 'WRONG'}")
print("lamps and display pages compared on 240 frames;  mismatches in total:", bad)
