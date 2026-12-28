"""Tidy a finished GLB.   python slim.py in.glb out.glb
  - the clip Goggles_Up keeps only the goggles' own channels, so it can play on top of any pose or walk
  - the clip Showcase plays Deploy, Idle, Controls and Goggles_Up together
  - the running light needs no normals in its shapes (it glows); data nothing refers to is dropped"""
import json, struct, sys

b = open(sys.argv[1], "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); data = b[28 + n:]
name = [q.get("name", "") for q in j["nodes"]]
for a in j["animations"]:
    if a["name"] != "Goggles_Up": continue
    a["channels"] = [c for c in a["channels"] if name[c["target"]["node"]].lower().startswith("goggles")]; old = sorted({c["sampler"] for c in a["channels"]}); a["samplers"] = [a["samplers"][i] for i in old]
    for c in a["channels"]: c["sampler"] = old.index(c["sampler"])
for m in j["meshes"]:
    if "Light_" in m["name"]:
        for p in m["primitives"]:
            for t in p.get("targets", []): t.pop("NORMAL", None); t.pop("TANGENT", None)
show = {"name": "Showcase", "channels": [], "samplers": []}; taken = set()          # one clip that plays everything at once; it comes first, so simple viewers start with it
for a in j["animations"]:
    if a["name"] not in ("Deploy", "Idle", "Controls", "Goggles_Up"): continue
    k = len(show["samplers"]); show["samplers"] += [dict(s) for s in a["samplers"]]
    for c in a["channels"]:
        key = (c["target"]["node"], c["target"]["path"])
        if key in taken: print("driven twice:", name[key[0]], key[1]); continue
        taken.add(key); show["channels"].append({"sampler": c["sampler"] + k, "target": dict(c["target"])})
j["animations"].insert(0, show)
for m in j["materials"]:                     # the running light must stay the brightest thing without film response or bloom
    glow = {"Light_Run": 14.0, "Light_Halo": 3.2}.get(m["name"].split(".")[0])
    if glow: m["emissiveFactor"] = [.5, .8, 1]; m.setdefault("extensions", {})["KHR_materials_emissive_strength"] = {"emissiveStrength": glow}; j["extensionsUsed"] = sorted({*j.get("extensionsUsed", []), "KHR_materials_emissive_strength"})      # viewers' tone mapping turns violet to pink
use = set()
for m in j["meshes"]:
    for p in m["primitives"]:
        use |= set(p["attributes"].values()) | {p["indices"]} if "indices" in p else set(p["attributes"].values())
        for t in p.get("targets", []): use |= set(t.values())
for a in j["animations"]:
    for s in a["samplers"]: use |= {s["input"], s["output"]}
for s in j.get("skins", []):
    if "inverseBindMatrices" in s: use.add(s["inverseBindMatrices"])
new = {o: i for i, o in enumerate(sorted(use))}; j["accessors"] = [j["accessors"][o] for o in sorted(use)]
for m in j["meshes"]:
    for p in m["primitives"]:
        p["attributes"] = {k: new[v] for k, v in p["attributes"].items()}
        if "indices" in p: p["indices"] = new[p["indices"]]
        if "targets" in p: p["targets"] = [{k: new[v] for k, v in t.items()} for t in p["targets"]]
for a in j["animations"]:
    for s in a["samplers"]: s["input"], s["output"] = new[s["input"]], new[s["output"]]
for s in j.get("skins", []):
    if "inverseBindMatrices" in s: s["inverseBindMatrices"] = new[s["inverseBindMatrices"]]
refs = [a for a in j["accessors"] if "bufferView" in a] + [q for a in j["accessors"] if "sparse" in a for q in (a["sparse"]["indices"], a["sparse"]["values"])] + [i for i in j.get("images", []) if "bufferView" in i]
keep = sorted({r["bufferView"] for r in refs}); out, views = bytearray(), []
for k in keep:
    v = dict(j["bufferViews"][k]); o = v.get("byteOffset", 0); out += b"\0" * (-len(out) % 4); v["byteOffset"] = len(out); out += data[o:o + v["byteLength"]]; views.append(v)
at = {k: i for i, k in enumerate(keep)}
for r in refs: r["bufferView"] = at[r["bufferView"]]
out += b"\0" * (-len(out) % 4); j["bufferViews"] = views; j["buffers"] = [{"byteLength": len(out)}]; t = json.dumps(j, separators=(",", ":"), ensure_ascii=False).encode(); t += b" " * (-len(t) % 4)
open(sys.argv[2], "wb").write(b"glTF" + struct.pack("<II", 2, 28 + len(t) + len(out)) + struct.pack("<I", len(t)) + b"JSON" + t + struct.pack("<I", len(out)) + b"BIN\0" + out); print("slim", round(len(b) / 1e6, 1), "->", round((28 + len(t) + len(out)) / 1e6, 1), "MB; Goggles_Up channels", [len(a["channels"]) for a in j["animations"] if a["name"] == "Goggles_Up"])
