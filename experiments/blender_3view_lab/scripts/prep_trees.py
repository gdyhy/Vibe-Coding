import sys
from pathlib import Path
import bpy

OUT_DIR = Path(__file__).resolve().parents[1] / "out_tree"
OPENSOURCE_SRC = Path(r"E:\develop\资产\OpenSource\PolyHaven\PolyHaven_island_tree_01\Tree_Broadleaf_01.glb")


def parse_only():
    if "--" not in sys.argv:
        return "all"
    args = sys.argv[sys.argv.index("--") + 1 :]
    if "--only" in args:
        idx = args.index("--only")
        if idx + 1 < len(args):
            return args[idx + 1].strip().lower()
    return "all"


def normalize_and_ground(objs, target_height=5.5):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    max_z = max(v.co.z for o in objs for v in o.data.vertices)
    h = max(max_z - min_z, 1e-4)
    scale = target_height / h
    for o in objs:
        o.scale = (scale, scale, scale)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    min_x = min(v.co.x for o in objs for v in o.data.vertices)
    max_x = max(v.co.x for o in objs for v in o.data.vertices)
    min_y = min(v.co.y for o in objs for v in o.data.vertices)
    max_y = max(v.co.y for o in objs for v in o.data.vertices)
    min_z = min(v.co.z for o in objs for v in o.data.vertices)
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5
    for o in objs:
        o.location.x -= cx
        o.location.y -= cy
        o.location.z -= min_z
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)


def prep_opensource():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(OPENSOURCE_SRC))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    normalize_and_ground(meshes, 5.5)

    for o in meshes:
        # Separate leaf material faces so decimation never corrupts alpha leaf cards
        leaf_idx = next((i for i, m in enumerate(o.data.materials) if m and "leaf" in m.name.lower() or (m and "leaves" in m.name.lower())), None)
        if leaf_idx is not None:
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="DESELECT")
            bpy.ops.object.mode_set(mode="OBJECT")
            for p in o.data.polygons:
                p.select = (p.material_index == leaf_idx)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.separate(type="SELECTED")
            bpy.ops.object.mode_set(mode="OBJECT")

    all_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for o in all_meshes:
        is_leaf = any(m and ("leaf" in m.name.lower() or "leaves" in m.name.lower()) for m in o.data.materials)
        if not is_leaf and len(o.data.vertices) > 60000:
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            mod = o.modifiers.new("Decimate", "DECIMATE")
            mod.ratio = 55000.0 / len(o.data.vertices)
            bpy.ops.object.modifier_apply(modifier=mod.name)
        elif is_leaf and len(o.data.vertices) > 120000:
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            mod = o.modifiers.new("Decimate", "DECIMATE")
            mod.ratio = 90000.0 / len(o.data.vertices)
            bpy.ops.object.modifier_apply(modifier=mod.name)

    out_path = OUT_DIR / "tree_opensource.glb"
    bpy.ops.export_scene.gltf(filepath=str(out_path), export_format="GLB", export_yup=True, export_materials="EXPORT")
    total_v = sum(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == "MESH")
    print(f"OPENSOURCE_DONE verts={total_v} out={out_path}")


def prep_hunyuan():
    raw_path = OUT_DIR / "tree_hunyuan_raw.glb"
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing {raw_path}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(raw_path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    normalize_and_ground(meshes, 5.5)

    for o in meshes:
        if len(o.data.vertices) > 75000:
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = o
            o.select_set(True)
            mod = o.modifiers.new("Decimate", "DECIMATE")
            mod.ratio = 70000.0 / len(o.data.vertices)
            bpy.ops.object.modifier_apply(modifier=mod.name)
        for mat in o.data.materials:
            if not mat or not mat.use_nodes:
                continue
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf:
                bsdf.inputs["Metallic"].default_value = 0.0
                if "Roughness" in bsdf.inputs and not bsdf.inputs["Roughness"].is_linked:
                    bsdf.inputs["Roughness"].default_value = max(bsdf.inputs["Roughness"].default_value, 0.78)

    out_path = OUT_DIR / "tree_hunyuan.glb"
    bpy.ops.export_scene.gltf(filepath=str(out_path), export_format="GLB", export_yup=True, export_materials="EXPORT")
    total_v = sum(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == "MESH")
    print(f"HUNYUAN_DONE verts={total_v} out={out_path}")


if __name__ == "__main__":
    only = parse_only()
    if only in ("opensource", "all"):
        prep_opensource()
    if only in ("hunyuan", "all"):
        prep_hunyuan()
