import math
from pathlib import Path
import bpy
from mathutils import Quaternion, Vector

OUT_DIR = Path(r"e:\代码\Vibe Coding Test\models")

SPECS = [
    ("NPC_VillageElder", Path(r"E:\develop\资产\OpenSource\Sketchfab\Sketchfab_VillageHead_Elder\NPC_VillageElder.glb"), 1.70, None),
    ("NPC_Scholar", Path(r"E:\develop\资产\OpenSource\Sketchfab\Sketchfab_AncientChinese_Scholar\NPC_Scholar.glb"), 1.73, None),
    ("NPC_HanfuLady", Path(r"E:\develop\资产\OpenSource\Sketchfab\Sketchfab_Tang_Hanfu_Lady\NPC_HanfuLady.glb"), 1.65, None),
    ("NPC_RedDressLady", Path(r"E:\develop\资产\OpenSource\Sketchfab\Sketchfab_Tang_Hanfu_Lady\NPC_HanfuLady.glb"), 1.66, (0.28, 0.34, 0.38, 1.0)),
]


def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def get_bounds(meshes):
    xs, ys, zs = [], [], []
    for m in meshes:
        for v in m.bound_box:
            w = m.matrix_world @ Vector(v)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def clamp_roughness_only():
    for mat in bpy.data.materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if not bsdf:
            continue
        if not bsdf.inputs["Metallic"].is_linked:
            bsdf.inputs["Metallic"].default_value = 0.0
        r_in = bsdf.inputs["Roughness"]
        if not r_in.is_linked:
            r_in.default_value = max(0.78, min(0.95, r_in.default_value))
        else:
            r_src = r_in.links[0].from_socket
            nt.links.remove(r_in.links[0])
            m_max = nt.nodes.new("ShaderNodeMath")
            m_max.operation = "MAXIMUM"
            m_max.inputs[1].default_value = 0.78
            nt.links.new(r_src, m_max.inputs[0])
            nt.links.new(m_max.outputs["Value"], r_in)


def rebuild_npc(key, src_path, target_h, tint):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src_path))
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)

    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    roots = [o for o in bpy.data.objects if o.parent is None]
    min_x, max_x, min_y, max_y, min_z, max_z = get_bounds(meshes)
    dx, dy, dz = max_x - min_x, max_y - min_y, max_z - min_z
    if dy > dz * 1.2:
        for r in roots:
            r.rotation_mode = "XYZ"
            r.rotation_euler.x += math.pi * 0.5
    elif dx > dz * 1.2:
        for r in roots:
            r.rotation_mode = "XYZ"
            r.rotation_euler.y -= math.pi * 0.5
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Join meshes cleanly
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    if len(meshes) > 1:
        bpy.ops.object.select_all(action="DESELECT")
        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
    mesh = bpy.context.active_object if bpy.context.active_object and bpy.context.active_object.type == "MESH" else meshes[0]

    min_x, max_x, min_y, max_y, min_z, max_z = get_bounds([mesh])
    sc = target_h / max(0.2, max_z - min_z)
    cx, cy = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5
    mesh.scale *= sc
    mesh.location.x -= cx * sc
    mesh.location.y -= cy * sc
    mesh.location.z -= min_z * sc
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)

    clamp_roughness_only()
    if tint:
        for mat in bpy.data.materials:
            if mat and mat.use_nodes:
                bsdf = mat.node_tree.nodes.get("Principled BSDF")
                if bsdf and not bsdf.inputs["Base Color"].is_linked:
                    bsdf.inputs["Base Color"].default_value = tint

    # Analytical C1-continuous 3-bone rig: Root -> Torso -> Head (0 UV-seam tearing!)
    min_x, max_x, min_y, max_y, min_z, max_z = get_bounds([mesh])
    h = max_z - min_z
    arm_data = bpy.data.armatures.new(f"{key}_Rig")
    arm = bpy.data.objects.new(f"{key}_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    b_root = eb.new("Root"); b_root.head = Vector((0, 0, min_z)); b_root.tail = Vector((0, 0, min_z + h * 0.48))
    b_torso = eb.new("Torso"); b_torso.head = b_root.tail; b_torso.tail = Vector((0, 0, min_z + h * 0.82)); b_torso.parent = b_root; b_torso.use_connect = True
    b_head = eb.new("Head"); b_head.head = b_torso.tail; b_head.tail = Vector((0, 0, max_z)); b_head.parent = b_torso; b_head.use_connect = True
    bpy.ops.object.mode_set(mode="OBJECT")

    mesh.parent = arm
    mod = mesh.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    vg_r = mesh.vertex_groups.new(name="Root")
    vg_t = mesh.vertex_groups.new(name="Torso")
    vg_h = mesh.vertex_groups.new(name="Head")

    for v in mesh.data.vertices:
        t = (v.co.z - min_z) / max(1e-5, h)
        w_head = smoothstep(0.78, 0.88, t)
        w_upper = smoothstep(0.42, 0.60, t)
        w_torso = max(0.0, w_upper - w_head)
        w_root = max(0.0, 1.0 - w_upper)
        if w_root > 1e-5: vg_r.add([v.index], w_root, "REPLACE")
        if w_torso > 1e-5: vg_t.add([v.index], w_torso, "REPLACE")
        if w_head > 1e-5: vg_h.add([v.index], w_head, "REPLACE")

    # Bake Idle (120f), Talk (75f), Bow (60f)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    pb_t = arm.pose.bones["Torso"]
    pb_h = arm.pose.bones["Head"]
    pb_t.rotation_mode = "QUATERNION"
    pb_h.rotation_mode = "QUATERNION"
    if not arm.animation_data:
        arm.animation_data_create()

    def make_act(name, frames, fn):
        act = bpy.data.actions.new(name)
        arm.animation_data.action = act
        for f in range(1, frames + 1):
            t = (f - 1) / max(1, frames - 1)
            pb_t.rotation_quaternion = Quaternion((1, 0, 0, 0))
            pb_h.rotation_quaternion = Quaternion((1, 0, 0, 0))
            fn(t)
            pb_t.keyframe_insert(data_path="rotation_quaternion", frame=f)
            pb_h.keyframe_insert(data_path="rotation_quaternion", frame=f)
        tr = arm.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 1, act)
        arm.animation_data.action = None

    make_act("Idle", 120, lambda t: (
        setattr(pb_t, "rotation_quaternion", Quaternion(Vector((1, 0, 0)), 0.022 * math.sin(t * math.pi * 2)) @ Quaternion(Vector((0, 1, 0)), 0.014 * math.sin(t * math.pi))),
        setattr(pb_h, "rotation_quaternion", Quaternion(Vector((0, 0, 1)), 0.16 * (math.sin(t * math.pi * 2) ** 3)) @ Quaternion(Vector((1, 0, 0)), 0.03 * math.sin(t * math.pi * 4))),
    ))
    make_act("Talk", 75, lambda t: (
        setattr(pb_t, "rotation_quaternion", Quaternion(Vector((1, 0, 0)), 0.045 + 0.018 * math.sin(t * math.pi * 4))),
        setattr(pb_h, "rotation_quaternion", Quaternion(Vector((1, 0, 0)), 0.07 * math.sin(t * math.pi * 4)) @ Quaternion(Vector((0, 0, 1)), 0.06 * math.sin(t * math.pi * 2))),
    ))
    make_act("Bow", 60, lambda t: (
        setattr(pb_t, "rotation_quaternion", Quaternion(Vector((1, 0, 0)), 0.21 * (math.sin(t * math.pi) ** 1.5))),
        setattr(pb_h, "rotation_quaternion", Quaternion(Vector((1, 0, 0)), 0.12 * (math.sin(t * math.pi) ** 1.5))),
    ))
    bpy.ops.object.mode_set(mode="OBJECT")

    out_glb = OUT_DIR / f"{key}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_nla_strips=True,
        export_all_influences=False,
    )
    print(f"REBUILT_NPC {key}: h={h:.2f}m size={out_glb.stat().st_size}")


if __name__ == "__main__":
    for key, src, h, tint in SPECS:
        rebuild_npc(key, src, h, tint)
