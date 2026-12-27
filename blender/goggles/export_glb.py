"""python export_glb.py goggles.blend goggles.glb"""
import os, sys
import bpy


def plain():
    """glTF cannot hold procedural wear: go back to each material's plain colour and roughness."""
    for m in bpy.data.materials:
        if not m.name.startswith("Gog_"): continue
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for l in [l for k in ("Base Color", "Roughness", "Normal") for l in b.inputs[k].links]: m.node_tree.links.remove(l)


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); plain(); bpy.ops.export_scene.gltf(filepath=os.path.abspath(sys.argv[2]), export_format="GLB"); print("GLB", round(os.path.getsize(sys.argv[2]) / 1e6, 1), "MB")
