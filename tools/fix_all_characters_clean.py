import math
from pathlib import Path
import bpy
from mathutils import Euler, Quaternion, Vector

MODELS = Path(r"e:\代码\Vibe Coding Test\models")


def get_bounds(meshes):
    xs, ys, zs = [], [], []
    for m in meshes:
        for v in m.bound_box:
            w = m.matrix_world @ Vector(v)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def ensure_upright_and_grounded(tag):
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    roots = [o for o in bpy.data.objects if o.parent is None]
    min_x, max_x, min_y, max_y, min_z, max_z = get_bounds(meshes)
    dx, dy, dz = max_x - min_x, max_y - min_y, max_z - min_z
    # If lying flat along Y or X, rotate upright to +Z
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
    min_x, max_x, min_y, max_y, min_z, max_z = get_bounds(meshes)
    for r in roots:
        r.location.z -= min_z
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)
    min_x, max_x, min_y, max_y, min_z, max_z = get_bounds(meshes)
    print(f"UPRIGHT {tag}: dx={max_x-min_x:.2f} dy={max_y-min_y:.2f} dz={max_z-min_z:.2f}")


def fix_elder():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=r"E:\develop\资产\OpenSource\Sketchfab\Sketchfab_VillageHead_Elder\NPC_VillageElder.glb")
    ensure_upright_and_grounded("NPC_VillageElder")
    bpy.ops.export_scene.gltf(filepath=str(MODELS / "NPC_VillageElder.glb"), export_format="GLB", export_yup=True)


def fix_hanfu_lady():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=r"E:\develop\资产\OpenSource\Sketchfab\Sketchfab_Tang_Hanfu_Lady\NPC_HanfuLady.glb")
    ensure_upright_and_grounded("NPC_HanfuLady")
    bpy.ops.export_scene.gltf(filepath=str(MODELS / "NPC_HanfuLady.glb"), export_format="GLB", export_yup=True)


def fix_jiuniang():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(MODELS / "NPC_HanfuLady.glb"))
    for mat in bpy.data.materials:
        if mat.use_nodes:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Roughness"].default_value = 0.88
                if "Base Color" in bsdf.inputs and not bsdf.inputs["Base Color"].is_linked:
                    bsdf.inputs["Base Color"].default_value = (0.28, 0.34, 0.38, 1.0)
    ensure_upright_and_grounded("NPC_RedDressLady")
    bpy.ops.export_scene.gltf(filepath=str(MODELS / "NPC_RedDressLady.glb"), export_format="GLB", export_yup=True)


def fix_teen_boy():
    p = MODELS / "Player_ModernMale.glb"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(p))
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if not arms:
        return
    arm = arms[0]
    bnames = [b.name for b in arm.pose.bones]
    print("TEEN_BONES:", bnames[:25])

    def find_b(kws):
        for pb in arm.pose.bones:
            nl = pb.name.lower()
            if all(k in nl for k in kws):
                return pb
        return None

    b_ua_l = find_b(["left", "arm"]) or find_b(["upperarm", "l"]) or find_b(["arm", "_l"])
    b_ua_r = find_b(["right", "arm"]) or find_b(["upperarm", "r"]) or find_b(["arm", "_r"])
    b_chest = find_b(["spine2"]) or find_b(["chest"]) or find_b(["spine1"])
    b_head = find_b(["head"])

    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
    bpy.context.view_layer.update()

    def aim_down(pb, target_dir):
        if not pb:
            return Quaternion((1, 0, 0, 0))
        mw = arm.matrix_world.to_3x3()
        pb_w = (mw @ pb.matrix.to_3x3()).normalized()
        cur = (pb_w @ Vector((0, 1, 0))).normalized()
        q_w = cur.rotation_difference(target_dir.normalized())
        inv = pb_w.to_quaternion().inverted()
        return inv @ q_w @ pb_w.to_quaternion()

    q_l = aim_down(b_ua_l, Vector((0.14, -0.05, -0.99)))
    q_r = aim_down(b_ua_r, Vector((-0.14, -0.05, -0.99)))

    if not arm.animation_data:
        arm.animation_data_create()
    for st in list(arm.animation_data.nla_tracks):
        arm.animation_data.nla_tracks.remove(st)

    def make_act(name, frames, fn):
        act = bpy.data.actions.new(name)
        arm.animation_data.action = act
        for f in range(1, frames + 1):
            t = (f - 1) / max(1, frames - 1)
            for pb in (b_ua_l, b_ua_r, b_chest, b_head):
                if pb:
                    pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
            if b_ua_l: b_ua_l.rotation_quaternion = q_l.copy()
            if b_ua_r: b_ua_r.rotation_quaternion = q_r.copy()
            fn(t)
            for pb in (b_ua_l, b_ua_r, b_chest, b_head):
                if pb:
                    pb.keyframe_insert(data_path="rotation_quaternion", frame=f)
        tr = arm.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 1, act)
        arm.animation_data.action = None

    make_act("Idle", 120, lambda t: (
        setattr(b_chest, "rotation_quaternion", Quaternion(Vector((1, 0, 0)), 0.02 * math.sin(t * math.pi * 2))) if b_chest else None,
        setattr(b_head, "rotation_quaternion", Quaternion(Vector((0, 0, 1)), 0.06 * math.sin(t * math.pi * 2))) if b_head else None,
    ))
    make_act("Talk", 75, lambda t: (
        setattr(b_head, "rotation_quaternion", Quaternion(Vector((1, 0, 0)), 0.06 * math.sin(t * math.pi * 4))) if b_head else None,
    ))
    make_act("Bow", 60, lambda t: (
        setattr(b_chest, "rotation_quaternion", Quaternion(Vector((1, 0, 0)), 0.20 * (math.sin(t * math.pi) ** 1.5))) if b_chest else None,
    ))
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.gltf(filepath=str(p), export_format="GLB", export_yup=True, export_animations=True, export_nla_strips=True)
    print("FIXED_TEEN_BOY_IDLE")


if __name__ == "__main__":
    fix_elder()
    fix_hanfu_lady()
    fix_jiuniang()
    fix_teen_boy()
