"""Does every control do what its label says?  Follows the animation frame by frame.   python switch_check.py radio_pack.blend"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import switches as S
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); sc = bpy.context.scene; J = lambda n: bpy.data.objects["JNT_" + n]
names = [f"Rocker_{i}" for i in (1, 2, 3, 4)] + [f"Toggle_{i}" for i in (2, 3, 4)] + ["Button_Blue", "Button_Red"]
rows = (*S.ROCKERS, *S.TOGGLES[1:], *S.BUTTONS); pose = lambda o: [*o.location, *o.rotation_euler, *o.scale]
T = {n: [] for n in {*names, *(r[3] for r in rows), "Canister_2", "Canister_3", *(f"Lamp_{i}" for i in range(1, 6)), *(f"Page_{p}" for p in S.PAGES[1:])}}
for f in range(1, 241):
    sc.frame_set(f)
    for n in T: T[n].append(pose(J(n)))
moved = lambda n: [f + 1 for f, p in enumerate(T[n]) if max(abs(a - b) for a, b in zip(p, T[n][0])) > 1e-4]
bad = 0
for n, r in zip(names, rows):
    s, m = moved(n), sorted(f for j in ((r[3], "Canister_2", "Canister_3") if r[0] == "FEED" else (r[3],)) for f in moved(j)); down = r[1] + (4 if "Button" in n or "Toggle" in n else S.THROW)
    ok = bool(s and m) and down <= m[0] and (r[2] is None or r[2] <= max(m)); bad += not ok
    print(f"{r[0]:5} switch moves from {s[0]:3}, thrown {down:3} -> {r[3]:14} moves {m[0]:3}-{m[-1]:3}  {'ok' if ok else 'WRONG'}")
for f in range(1, 241):
    for i in range(5): bad += (T[f"Lamp_{i+1}"][f - 1][6] > .5) != S.lamp(i, f)
    for k, p in enumerate(S.PAGES[1:], 1): bad += (T[f"Page_{p}"][f - 1][2] > -.05) != (S.page(f) == k)
print("lamps and display pages compared on 240 frames;  mismatches in total:", bad)
