import math
import shutil
from pathlib import Path
import bpy
from mathutils import Quaternion, Vector

IN_DIR = Path(r"C:\Users\22534\.gemini\antigravity\brain\05c9b6ec-b64f-4f3c-9c25-e97b9c6874ac\scratch\rebuild_cast")
OUT_MODELS = Path(r"e:\代码\Vibe Coding Test\models")
LIB_ROOT = Path(r"E:\develop\资产\OpenSource\Sketchfab")

TARGET_HEIGHTS = {
    "Player_ModernMale": 1.72,
    "NPC_VillageElder": 1.70,
    "NPC_Scholar": 1.73,
    "NPC_HanfuLady": 1.65,
    "NPC_RedDressLady": 1.66,
    "Animal_Ox_01": 1.50,
    "Animal_Donkey_01": 1.48,
    "Animal_Dog_01": 0.65,
    "Animal_Cat_01": 0.40,
    "Animal_Goose_01": 0.72,
}


def get_bounds(meshes):
    xs, ys, zs = [], [], []
    for m in meshes:
        for v in m.bound_box:
            w = m.matrix_world @ Vector(v)
            xs.append(w.x); ys.append(w.y); zs.append(w.z)
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def clamp_roughness_and_zero_metallic():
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


def normalize_one(key, src_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src_path))
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    roots = [o for o in bpy.data.objects if o.parent is None]
    if not meshes:
        print(f"SKIP_NO_MESH {key}")
        return

    min_x, max_x, min_y, max_y, min_z, max_z = get_bounds(meshes)
    dz = max(0.1, max_z - min_z)
    tgt_h = TARGET_HEIGHTS.get(key, 1.68)
    sc = tgt_h / dz
    cx = (min_x + max_x) * 0.5
    cy = (min_y + max_y) * 0.5

    for r in roots:
        r.scale *= sc
        r.location.x -= cx * sc
        r.location.y -= cy * sc
        r.location.z -= min_z * sc

    clamp_roughness_and_zero_metallic()

    # If rigged but has 0 actions, bake a gentle Spine/Head Idle on existing bones
    if arms and len(bpy.data.actions) == 0:
        arm = arms[0]
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="POSE")
        pb_sp = next((pb for pb in arm.pose.bones if any(k in pb.name.lower() for k in ("spine2", "chest", "spine1", "spine"))), None)
        pb_hd = next((pb for pb in arm.pose.bones if "head" in pb.name.lower()), None)
        pbs = [b for b in (pb_sp, pb_hd) if b]
        for b in pbs:
            b.rotation_mode = "QUATERNION"
        if pbs:
            if not arm.animation_data:
                arm.animation_data_create()
            act = bpy.data.actions.new("Idle")
            arm.animation_data.action = act
            for f in range(1, 91):
                t = (f - 1) / 89.0
                if pb_sp:
                    pb_sp.rotation_quaternion = Quaternion(Vector((1, 0, 0)), 0.025 * math.sin(t * math.pi * 2))
                if pb_hd:
                    pb_hd.rotation_quaternion = Quaternion(Vector((0, 0, 1)), 0.07 * math.sin(t * math.pi * 2))
                for b in pbs:
                    b.keyframe_insert(data_path="rotation_quaternion", frame=f)
            tr = arm.animation_data.nla_tracks.new()
            tr.name = "Idle"
            tr.strips.new("Idle", 1, act)
            arm.animation_data.action = None
        bpy.ops.object.mode_set(mode="OBJECT")

    out_glb = OUT_MODELS / f"{key}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format="GLB",
        export_yup=True,
        export_animations=True,
        export_nla_strips=True,
        export_all_influences=False,
    )

    # Archive to OpenSource library
    lib_dir = LIB_ROOT / f"Rebuild_{key}"
    lib_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(out_glb, lib_dir / f"{key}.glb")

    # Verify re-import
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(out_glb))
    v_bones = sum(len(o.data.bones) for o in bpy.data.objects if o.type == "ARMATURE")
    v_anims = [(a.name, round(a.frame_range[1] - a.frame_range[0], 1)) for a in bpy.data.actions]
    print(f"NORM_OK {key}: bones={v_bones} anims={v_anims[:3]} size={out_glb.stat().st_size}")


def render_qa_lineup(keys, out_name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    for i, k in enumerate(keys):
        p = OUT_MODELS / f"{k}.glb"
        if not p.is_file():
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(p))
        for o in set(bpy.data.objects) - before:
            if o.parent is None:
                o.location.x += (i - 2) * 1.65

    bpy.ops.mesh.primitive_plane_add(size=20.0, location=(0, 0, 0))
    g = bpy.context.active_object
    gm = bpy.data.materials.new("G"); gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.22, 0.24, 0.19, 1.0)
    g.data.materials.append(gm)

    world = bpy.data.worlds.new("W"); scene.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.1
    bpy.ops.object.light_add(type="SUN", location=(2, -5, 6))
    bpy.context.active_object.data.energy = 2.6

    cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 35.0
    cam = bpy.data.objects.new("Cam", cam_d); scene.collection.objects.link(cam)
    cam.location = Vector((0, -7.2, 1.25))
    cam.rotation_euler = (Vector((0, 0, 0.85)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    scene.render.engine = "CYCLES"; scene.cycles.samples = 24; scene.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"; prefs.get_devices()
    for d in prefs.devices: d.use = True
    scene.cycles.device = "GPU"
    scene.view_settings.view_transform = "AgX"
    scene.render.resolution_x = 1280; scene.render.resolution_y = 540
    out_png = IN_DIR / out_name
    scene.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)
    print("QA_LINEUP_SAVED:", out_png)


def main():
    for key in TARGET_HEIGHTS:
        kdir = IN_DIR / key
        if not kdir.is_dir():
            continue
        gltf = next(kdir.rglob("scene.gltf"), None) or next(kdir.rglob("*.gltf"), None) or next(kdir.rglob("*.glb"), None)
        if gltf:
            normalize_one(key, gltf)

    render_qa_lineup(["Player_ModernMale", "NPC_VillageElder", "NPC_Scholar", "NPC_HanfuLady", "NPC_RedDressLady"], "qa_5_characters.png")
    render_qa_lineup(["Animal_Ox_01", "Animal_Donkey_01", "Animal_Dog_01", "Animal_Cat_01", "Animal_Goose_01"], "qa_5_animals.png")


if __name__ == "__main__":
    main()
