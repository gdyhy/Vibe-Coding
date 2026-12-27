import math
from pathlib import Path
import bpy
from mathutils import Vector

RAW_GLB = Path(r"C:\Users\22534\.gemini\antigravity\brain\9fa3b227-df3d-4fe9-821c-ce5163ec9834\browser_sandbox\downloads\20261227142504_127532b3.glb")
OUT_GLB = Path(r"C:\Users\22534\.gemini\antigravity\brain\9fa3b227-df3d-4fe9-821c-ce5163ec9834\scratch\rolly_hunyuan_polished.glb")

def smoothstep(a, b, x):
    if a == b:
        return 1.0 if x >= b else 0.0
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(RAW_GLB))

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.data.polygons]
    assert len(meshes) == 1, f"Expected 1 mesh, got {len(meshes)}"
    mesh_obj = meshes[0]
    mesh_obj.parent = None
    for o in list(bpy.context.scene.objects):
        if o != mesh_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Decimate 2M -> ~100K tris (NO SMOOTH modifier, which cracks UV-split seams!)
    dec = mesh_obj.modifiers.new("Decimate", "DECIMATE")
    dec.ratio = 0.05
    bpy.ops.object.modifier_apply(modifier="Decimate")

    for p in mesh_obj.data.polygons:
        p.use_smooth = True

    # Material: Metallic=0, Roughness >= 0.78 (no plastic sheen)
    for mat in mesh_obj.data.materials:
        if mat and mat.use_nodes:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Metallic"].default_value = 0.0
                r_in = bsdf.inputs["Roughness"]
                if not r_in.is_linked:
                    r_in.default_value = max(0.78, r_in.default_value)

    # Rotate 180° around Z so face points to +Y (-Z in Three.js)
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
    mesh_obj.data.update()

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
        ("ArmL",  "Chest", (-0.12, 0.02, 0.34),  (-0.26, 0.06, 0.26)),
        ("ArmR",  "Chest", (0.12, 0.02, 0.34),   (0.26, 0.06, 0.26)),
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
        p = v.co
        w_tail = smoothstep(-0.09, -0.15, p.y) * smoothstep(0.30, 0.22, p.z)
        w_legs = smoothstep(0.18, 0.12, p.z) * smoothstep(-0.09, -0.04, p.y)
        w_legL = w_legs * smoothstep(0.015, -0.015, p.x)
        w_legR = w_legs * smoothstep(-0.015, 0.015, p.x)
        w_arm_z = smoothstep(0.18, 0.23, p.z) * smoothstep(0.45, 0.39, p.z)
        w_armL = smoothstep(0.11, 0.17, -p.x) * w_arm_z
        w_armR = smoothstep(0.11, 0.17, p.x) * w_arm_z
        w_earL = smoothstep(0.08, 0.14, -p.x) * smoothstep(0.54, 0.60, p.z)
        w_earR = smoothstep(0.08, 0.14, p.x) * smoothstep(0.54, 0.60, p.z)

        limb_sum = w_tail + w_legL + w_legR + w_armL + w_armR + w_earL + w_earR
        if limb_sum > 1.0:
            s = 1.0 / limb_sum
            w_tail *= s; w_legL *= s; w_legR *= s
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
            "Tail": w_tail,
        }
        top4 = sorted(weights.items(), key=lambda kv: kv[1], reverse=True)[:4]
        total = sum(w for _, w in top4)
        for name, w in top4:
            if total > 0 and w / total > 0.001:
                vgroups[name].add([v.index], w / total, "REPLACE")

    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUT_GLB),
        export_format="GLB",
        export_yup=True,
        export_skins=True,
        export_all_influences=False,
        export_image_format="WEBP",
        export_image_quality=85,
    )
    print(f"Exported polished Hunyuan GLB: {OUT_GLB} ({OUT_GLB.stat().st_size} bytes), verts={len(mesh_obj.data.vertices)}")

if __name__ == "__main__":
    main()
