import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
RAW_GLB = ROOT / "assets" / "rolly_mouse_trellis_raw.glb"
OUT_GLB = ROOT / "assets" / "rolly_mouse.glb"

def smoothstep(a, b, x):
    if a == b:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)

def create_smooth_tail():
    curve_data = bpy.data.curves.new("TailCurve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 16
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = 6
    curve_data.use_fill_caps = True
    pts = [
        ((0.0, -0.10, 0.11), 0.020),
        ((0.01, -0.18, 0.09), 0.016),
        ((0.04, -0.25, 0.12), 0.013),
        ((0.05, -0.27, 0.19), 0.008),
    ]
    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(pts) - 1)
    for i, (co, r) in enumerate(pts):
        spline.points[i].co = (co[0], co[1], co[2], 1.0)
        spline.points[i].radius = r
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new("TailMesh", curve_data)
    bpy.context.collection.objects.link(obj)
    mat = bpy.data.materials.new("TailPink")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.90, 0.33, 0.31, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.55
    obj.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    tail_obj = bpy.context.active_object
    for p in tail_obj.data.polygons:
        p.use_smooth = True
    return tail_obj

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(RAW_GLB))

    mesh_objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert len(mesh_objs) == 1, f"Expected 1 mesh, got {len(mesh_objs)}"
    mesh_obj = mesh_objs[0]

    mesh_obj.parent = None
    for o in list(bpy.context.scene.objects):
        if o != mesh_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Rotate 180 deg around Z so snout faces +Y (-Z in Three.js)
    for v in mesh_obj.data.vertices:
        v.co.x = -v.co.x
        v.co.y = -v.co.y

    zs = [v.co.z for v in mesh_obj.data.vertices]
    xs = [v.co.x for v in mesh_obj.data.vertices]
    ys = [v.co.y for v in mesh_obj.data.vertices]
    height = max(zs) - min(zs)
    scale = 0.78 / height if height > 0 else 1.0
    cx = (min(xs) + max(xs)) * 0.5
    cy = (min(ys) + max(ys)) * 0.5
    min_z = min(zs)
    for v in mesh_obj.data.vertices:
        v.co.x = (v.co.x - cx) * scale
        v.co.y = (v.co.y - cy) * scale
        v.co.z = (v.co.z - min_z) * scale
        # Smooth any stray snout-tip protrusion
        if v.co.y > 0.265 and v.co.z < 0.52:
            v.co.y = 0.265
    mesh_obj.data.update()

    # Delete webbed TRELLIS tail vertices (y < -0.14 and z < 0.24)
    bm = bmesh.new()
    bm.from_mesh(mesh_obj.data)
    del_verts = [v for v in bm.verts if v.co.y < -0.14 and v.co.z < 0.24]
    if del_verts:
        bmesh.ops.delete(bm, geom=del_verts, context="VERTS")
        bm.to_mesh(mesh_obj.data)
        mesh_obj.data.update()
    bm.free()

    body_vert_count = len(mesh_obj.data.vertices)

    # Add smooth pink NURBS tail and join
    tail_obj = create_smooth_tail()
    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    tail_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj
    bpy.ops.object.join()

    # Build 10-bone Armature
    arm_data = bpy.data.armatures.new("RollyRig")
    arm_obj = bpy.data.objects.new("RollyRig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    bone_specs = [
        ("Hips",  None,    (0.0, 0.0, 0.16),    (0.0, 0.0, 0.28)),
        ("Chest", "Hips",  (0.0, 0.0, 0.28),    (0.0, 0.0, 0.41)),
        ("Head",  "Chest", (0.0, 0.01, 0.41),   (0.0, 0.02, 0.62)),
        ("EarL",  "Head",  (-0.12, -0.01, 0.58), (-0.22, -0.02, 0.72)),
        ("EarR",  "Head",  (0.12, -0.01, 0.58),  (0.22, -0.02, 0.72)),
        ("ArmL",  "Chest", (-0.12, 0.02, 0.34),  (-0.26, 0.06, 0.30)),
        ("ArmR",  "Chest", (0.12, 0.02, 0.34),   (0.26, 0.06, 0.30)),
        ("LegL",  "Hips",  (-0.08, 0.0, 0.15),   (-0.09, 0.02, 0.01)),
        ("LegR",  "Hips",  (0.08, 0.0, 0.15),    (0.09, 0.02, 0.01)),
        ("Tail",  "Hips",  (0.0, -0.10, 0.11),   (0.04, -0.26, 0.14)),
    ]

    eb = arm_data.edit_bones
    created = {}
    for name, parent, head, tail in bone_specs:
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = created[parent]
        created[name] = b
    bpy.ops.object.mode_set(mode="OBJECT")

    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj
    vgroups = {name: mesh_obj.vertex_groups.new(name=name) for name, *_ in bone_specs}

    for v in mesh_obj.data.vertices:
        if v.index >= body_vert_count:
            vgroups["Tail"].add([v.index], 1.0, "REPLACE")
            continue
        p = v.co
        w_legs = smoothstep(0.18, 0.12, p.z) * smoothstep(-0.09, -0.04, p.y)
        w_legL = w_legs * smoothstep(0.015, -0.015, p.x)
        w_legR = w_legs * smoothstep(-0.015, 0.015, p.x)
        w_arm_z = smoothstep(0.20, 0.25, p.z) * smoothstep(0.45, 0.39, p.z)
        w_armL = smoothstep(0.11, 0.17, -p.x) * w_arm_z
        w_armR = smoothstep(0.11, 0.17, p.x) * w_arm_z
        w_earL = smoothstep(0.08, 0.14, -p.x) * smoothstep(0.54, 0.60, p.z)
        w_earR = smoothstep(0.08, 0.14, p.x) * smoothstep(0.54, 0.60, p.z)

        limb_sum = w_legL + w_legR + w_armL + w_armR + w_earL + w_earR
        if limb_sum > 1.0:
            s = 1.0 / limb_sum
            w_legL *= s; w_legR *= s
            w_armL *= s; w_armR *= s; w_earL *= s; w_earR *= s
            rem = 0.0
        else:
            rem = 1.0 - limb_sum

        w_hips_raw = 1.0 - smoothstep(0.23, 0.29, p.z)
        w_head_raw = smoothstep(0.38, 0.44, p.z)
        w_chest_raw = max(0.0, 1.0 - w_hips_raw - w_head_raw)
        core_sum = w_hips_raw + w_chest_raw + w_head_raw + 1e-8
        w_hips = rem * (w_hips_raw / core_sum)
        w_chest = rem * (w_chest_raw / core_sum)
        w_head = rem * (w_head_raw / core_sum)

        weights = {
            "Hips": w_hips, "Chest": w_chest, "Head": w_head,
            "EarL": w_earL, "EarR": w_earR,
            "ArmL": w_armL, "ArmR": w_armR,
            "LegL": w_legL, "LegR": w_legR,
        }
        top4 = sorted(weights.items(), key=lambda kv: kv[1], reverse=True)[:4]
        total = sum(w for _, w in top4)
        for name, w in top4:
            if total > 0 and w / total > 0.001:
                vgroups[name].add([v.index], w / total, "REPLACE")

    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        export_yup=True,
        export_skins=True,
        export_all_influences=False,
    )
    print(f"Exported clean-tail 10-bone SkinnedMesh to {OUT_GLB} ({OUT_GLB.stat().st_size} bytes), verts={len(mesh_obj.data.vertices)}")

if __name__ == "__main__":
    main()
