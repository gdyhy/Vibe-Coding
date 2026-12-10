"""
《清明上河图》1:1 沉浸式 3D 场景 Blender 5.3.1 无头批量建模脚本
运行: blender --background --python tools/build_3d_assets.py

坐标系契约:
- Blender 内部: +Z 向上, +Y 朝前, 底面贴齐 Z = 0
- 导出 GLB (export_yup=True): Three.js 自动映射为 +Y 向上, -Z 朝前, 底面贴齐 Y = 0
- 严禁使用 Blender 4.1+/5.x 已废弃 API (禁用 use_auto_smooth, Specular, Emission 旧插槽)
"""

import json
import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "assets", "models")
os.makedirs(OUT_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.75, metallic=0.0, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def palette():
    """北宋《清明上河图》暖绢青绿矿物色调调色板"""
    return {
        "tile": make_mat("SongTile", (0.23, 0.26, 0.29), roughness=0.72),
        "tile_dark": make_mat("SongTileDark", (0.16, 0.18, 0.21), roughness=0.78),
        "timber": make_mat("SongTimber", (0.31, 0.20, 0.12), roughness=0.76),
        "timber_dark": make_mat("SongTimberDark", (0.20, 0.13, 0.08), roughness=0.80),
        "timber_light": make_mat("SongTimberLight", (0.48, 0.34, 0.21), roughness=0.72),
        "plaster": make_mat("SongPlaster", (0.82, 0.77, 0.67), roughness=0.88),
        "earth": make_mat("SongEarth", (0.62, 0.51, 0.37), roughness=0.92),
        "brick": make_mat("SongBrick", (0.40, 0.39, 0.37), roughness=0.86),
        "stone": make_mat("SongStone", (0.50, 0.48, 0.44), roughness=0.82),
        "red_lacquer": make_mat("SongRedLacquer", (0.62, 0.15, 0.12), roughness=0.45),
        "gold_trim": make_mat("SongGoldTrim", (0.76, 0.58, 0.22), roughness=0.38, metallic=0.35),
        "lantern": make_mat(
            "SongLantern",
            (0.95, 0.58, 0.22),
            roughness=0.55,
            emission=(1.0, 0.58, 0.18),
            emission_strength=1.4,
        ),
        "thatch": make_mat("SongThatch", (0.60, 0.49, 0.28), roughness=0.95),
        "bamboo": make_mat("SongBamboo", (0.56, 0.45, 0.26), roughness=0.80),
        "cloth_blue": make_mat("SongClothBlue", (0.21, 0.33, 0.42), roughness=0.85),
        "cloth_white": make_mat("SongClothWhite", (0.85, 0.81, 0.72), roughness=0.88),
        "cloth_red": make_mat("SongClothRed", (0.68, 0.20, 0.16), roughness=0.82),
        "cloth_ochre": make_mat("SongClothOchre", (0.68, 0.52, 0.26), roughness=0.86),
        "willow": make_mat("SongWillow", (0.29, 0.42, 0.23), roughness=0.86),
        "willow_light": make_mat("SongWillowLight", (0.37, 0.50, 0.26), roughness=0.86),
        "pine": make_mat("SongPine", (0.18, 0.31, 0.19), roughness=0.85),
        "bark": make_mat("SongBark", (0.26, 0.19, 0.13), roughness=0.92),
        "iron": make_mat("SongIron", (0.18, 0.18, 0.20), roughness=0.52, metallic=0.75),
        "skin": make_mat("SongSkin", (0.78, 0.61, 0.48), roughness=0.72),
        "robe_scholar": make_mat("RobeScholar", (0.28, 0.40, 0.46), roughness=0.84),
        "robe_merchant": make_mat("RobeMerchant", (0.55, 0.43, 0.29), roughness=0.86),
        "robe_boatman": make_mat("RobeBoatman", (0.40, 0.34, 0.26), roughness=0.88),
        "ox_coat": make_mat("OxCoat", (0.30, 0.21, 0.14), roughness=0.86),
        "camel_coat": make_mat("CamelCoat", (0.64, 0.49, 0.32), roughness=0.88),
        "ceramic": make_mat("SongCeramic", (0.36, 0.27, 0.20), roughness=0.42),
    }


def add_box(name, size, center, mat, rot_euler=(0.0, 0.0, 0.0)):
    sx, sy, sz = size
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot_euler)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (sx, sy, sz)
    obj.data.materials.append(mat)
    return obj


def add_cyl(name, radius, depth, center, mat, vertices=12, rot_euler=(0.0, 0.0, 0.0), radius_top=None):
    if radius_top is None:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=vertices, radius=radius, depth=depth, location=center, rotation=rot_euler
        )
    else:
        bpy.ops.mesh.primitive_cone_add(
            vertices=vertices, radius1=radius, radius2=radius_top, depth=depth, location=center, rotation=rot_euler
        )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_sphere(name, radii, center, mat, segments=12, rings=8):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=1.0, location=center
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = radii
    obj.data.materials.append(mat)
    return obj


def add_gable_roof(name, width_x, length_y, height_z, base_z, center_xy, mat, overhang=0.45, ridge_along="X"):
    """创建带出檐的宋代歇山/悬山坡屋顶（底面在 base_z）"""
    cx, cy = center_xy
    bm = bmesh.new()
    if ridge_along == "X":
        hx = width_x * 0.5 + overhang
        hy = length_y * 0.5 + overhang
        rx = width_x * 0.5 + overhang * 0.65
        v0 = bm.verts.new((-hx, -hy, base_z))
        v1 = bm.verts.new((hx, -hy, base_z))
        v2 = bm.verts.new((hx, hy, base_z))
        v3 = bm.verts.new((-hx, hy, base_z))
        r0 = bm.verts.new((-rx, 0.0, base_z + height_z))
        r1 = bm.verts.new((rx, 0.0, base_z + height_z))
        # 加上微微向上的宋代屋脊起翘 (加厚体)
        t = 0.16
        v0b = bm.verts.new((-hx, -hy, base_z - t))
        v1b = bm.verts.new((hx, -hy, base_z - t))
        v2b = bm.verts.new((hx, hy, base_z - t))
        v3b = bm.verts.new((-hx, hy, base_z - t))
        r0b = bm.verts.new((-rx, 0.0, base_z + height_z - t))
        r1b = bm.verts.new((rx, 0.0, base_z + height_z - t))

        bm.faces.new((v0, v1, r1, r0))
        bm.faces.new((v2, v3, r0, r1))
        bm.faces.new((v0, r0, v3))
        bm.faces.new((v1, v2, r1))
        bm.faces.new((v1b, v0b, r0b, r1b))
        bm.faces.new((v3b, v2b, r1b, r0b))
        bm.faces.new((v0, v0b, v1b, v1))
        bm.faces.new((v1, v1b, v2b, v2))
        bm.faces.new((v2, v2b, v3b, v3))
        bm.faces.new((v3, v3b, v0b, v0))
    else:
        hx = width_x * 0.5 + overhang
        hy = length_y * 0.5 + overhang
        ry = length_y * 0.5 + overhang * 0.65
        v0 = bm.verts.new((-hx, -hy, base_z))
        v1 = bm.verts.new((hx, -hy, base_z))
        v2 = bm.verts.new((hx, hy, base_z))
        v3 = bm.verts.new((-hx, hy, base_z))
        r0 = bm.verts.new((0.0, -ry, base_z + height_z))
        r1 = bm.verts.new((0.0, ry, base_z + height_z))
        t = 0.16
        v0b = bm.verts.new((-hx, -hy, base_z - t))
        v1b = bm.verts.new((hx, -hy, base_z - t))
        v2b = bm.verts.new((hx, hy, base_z - t))
        v3b = bm.verts.new((-hx, hy, base_z - t))
        r0b = bm.verts.new((0.0, -ry, base_z + height_z - t))
        r1b = bm.verts.new((0.0, ry, base_z + height_z - t))

        bm.faces.new((v0, r0, r1, v3))
        bm.faces.new((v1, v2, r1, r0))
        bm.faces.new((v0, v1, r0))
        bm.faces.new((v2, v3, r1))
        bm.faces.new((v3b, r1b, r0b, v0b))
        bm.faces.new((v1b, r0b, r1b, v2b))
        bm.faces.new((v0, v0b, v1b, v1))
        bm.faces.new((v1, v1b, v2b, v2))
        bm.faces.new((v2, v2b, v3b, v3))
        bm.faces.new((v3, v3b, v0b, v0))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx, cy, 0.0)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def add_beam_between(name, p1, p2, thickness_y, thickness_z, mat):
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-4:
        return None
    mid = (v1 + v2) * 0.5
    direction = diff.normalized()
    quat = direction.to_track_quat("X", "Z")
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=mid)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = quat
    obj.scale = (length, thickness_y, thickness_z)
    obj.data.materials.append(mat)
    return obj


def finalize_and_export(filename):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # 计算世界包围盒并转换成 Three.js Y-up 尺寸与边界
    min_b = [float("inf"), float("inf"), float("inf")]
    max_b = [float("-inf"), float("-inf"), float("-inf")]
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
            # Blender (x, y, z) -> Three.js Y-up (x, z, -y)
            tx, ty, tz = wc.x, wc.z, -wc.y
            min_b[0] = min(min_b[0], tx)
            min_b[1] = min(min_b[1], ty)
            min_b[2] = min(min_b[2], tz)
            max_b[0] = max(max_b[0], tx)
            max_b[1] = max(max_b[1], ty)
            max_b[2] = max(max_b[2], tz)

    out_path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )
    size_kb = round(os.path.getsize(out_path) / 1024.0, 1)
    bounds = {
        "min": [round(v, 3) for v in min_b],
        "max": [round(v, 3) for v in max_b],
        "size": [round(max_b[i] - min_b[i], 3) for i in range(3)],
        "size_kb": size_kb,
    }
    print(f"[GLB] {filename}: size={bounds['size']} ({size_kb} KB)")
    return bounds


# =====================================================================
# 1. 北宋虹桥 (hongqiao_bridge.glb)
# =====================================================================
def build_hongqiao():
    reset_scene()
    P = palette()

    def h_arch(x):
        return 3.2 * 0.5 * (1.0 + math.cos(math.pi * x / 16.0))

    # 连续平滑余弦桥面板 (64 段，顶面精确吻合 h_arch(x))
    bm = bmesh.new()
    segs = 64
    half_w = 3.20
    deck_thick = 0.24
    top_l, top_r, bot_l, bot_r = [], [], [], []
    for i in range(segs + 1):
        x = -16.0 + 32.0 * (i / segs)
        z_top = h_arch(x)
        z_bot = z_top - deck_thick
        top_l.append(bm.verts.new((x, half_w, z_top)))
        top_r.append(bm.verts.new((x, -half_w, z_top)))
        bot_l.append(bm.verts.new((x, half_w, z_bot)))
        bot_r.append(bm.verts.new((x, -half_w, z_bot)))

    for i in range(segs):
        bm.faces.new((top_r[i], top_r[i + 1], top_l[i + 1], top_l[i]))
        bm.faces.new((bot_l[i], bot_l[i + 1], bot_r[i + 1], bot_r[i]))
        bm.faces.new((top_l[i], top_l[i + 1], bot_l[i + 1], bot_l[i]))
        bm.faces.new((bot_r[i], bot_r[i + 1], top_r[i + 1], top_r[i]))
    bm.faces.new((top_l[0], bot_l[0], bot_r[0], top_r[0]))
    bm.faces.new((top_r[-1], bot_r[-1], bot_l[-1], top_l[-1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("HongqiaoDeck")
    bm.to_mesh(mesh)
    bm.free()
    deck_obj = bpy.data.objects.new("HongqiaoDeck", mesh)
    bpy.context.collection.objects.link(deck_obj)
    deck_obj.data.materials.append(P["timber_light"])

    # 桥面防滑横木条 (32 根贴合弧面)
    for i in range(1, 32):
        x = -16.0 + 32.0 * (i / 32.0)
        z = h_arch(x) + 0.012
        dx = 0.05
        slope = math.atan2(h_arch(x + dx) - h_arch(x - dx), 2 * dx)
        add_box(f"Cleat_{i}", (0.16, 5.7, 0.03), (x, 0.0, z), P["timber"], (0.0, -slope, 0.0))

    # 标志性北宋无柱贯木拱骨梁（两组交错多边形主拱肋 + 横穿木）
    rib_ys = [-2.6, -1.3, 0.0, 1.3, 2.6]
    pts_a = [(-16.0, 0.0), (-9.6, 1.85), (0.0, 2.80), (9.6, 1.85), (16.0, 0.0)]
    pts_b = [(-15.5, 0.0), (-11.2, 1.25), (-4.6, 2.52), (4.6, 2.52), (11.2, 1.25), (15.5, 0.0)]

    for ri, ry in enumerate(rib_ys):
        for si in range(len(pts_a) - 1):
            p1 = (pts_a[si][0], ry, pts_a[si][1] - 0.15)
            p2 = (pts_a[si + 1][0], ry, pts_a[si + 1][1] - 0.15)
            add_beam_between(f"ArchA_{ri}_{si}", p1, p2, 0.24, 0.26, P["timber_dark"])
        for si in range(len(pts_b) - 1):
            p1 = (pts_b[si][0], ry + (0.28 if ri < 2 else -0.28), pts_b[si][1] - 0.22)
            p2 = (pts_b[si + 1][0], ry + (0.28 if ri < 2 else -0.28), pts_b[si + 1][1] - 0.22)
            add_beam_between(f"ArchB_{ri}_{si}", p1, p2, 0.20, 0.22, P["timber"])

    # 贯木拱横贯枋木
    for px, pz in [(-11.2, 1.25), (-9.6, 1.85), (-4.6, 2.52), (0.0, 2.80), (4.6, 2.52), (9.6, 1.85), (11.2, 1.25)]:
        add_box(f"CrossBeam_{px}", (0.24, 6.3, 0.24), (px, 0.0, pz - 0.18), P["timber_dark"])

    # 两端桥台条石底座 (桥端 Z=0 向下延至 -1.8)
    for sx in [-15.8, 15.8]:
        add_box(f"Abutment_{sx}", (1.4, 6.8, 1.9), (sx, 0.0, -0.95), P["stone"])

    # 两侧寻杖望柱木栏杆 (位于 Y = ±3.07，严格控制在 ±2.94..±3.20)
    num_posts = 17
    for side in (-1, 1):
        ry = side * 3.07
        for i in range(num_posts):
            x = -15.6 + 31.2 * (i / (num_posts - 1))
            bz = h_arch(x)
            is_lamp_post = (i in (0, 4, 8, 12, 16))
            post_h = 1.25 if is_lamp_post else 1.05
            add_box(f"Post_{side}_{i}", (0.18, 0.18, post_h), (x, ry, bz + post_h * 0.5), P["red_lacquer" if is_lamp_post else "timber"])
            if is_lamp_post:
                add_sphere(f"Finial_{side}_{i}", (0.12, 0.12, 0.14), (x, ry, bz + post_h + 0.08), P["gold_trim"])
                # 挂红灯笼（桥柱外侧稍偏）
                if i in (0, 8, 16):
                    add_cyl(f"Lantern_{side}_{i}", 0.17, 0.34, (x, ry + side * 0.24, bz + post_h - 0.18), P["lantern"], vertices=10)
            if i < num_posts - 1:
                nx = -15.6 + 31.2 * ((i + 1) / (num_posts - 1))
                nbz = h_arch(nx)
                add_beam_between(
                    f"RailTop_{side}_{i}",
                    (x, ry, bz + 0.92),
                    (nx, ry, nbz + 0.92),
                    0.12,
                    0.10,
                    P["red_lacquer"],
                )
                add_beam_between(
                    f"RailMid_{side}_{i}",
                    (x, ry, bz + 0.48),
                    (nx, ry, nbz + 0.48),
                    0.09,
                    0.08,
                    P["timber"],
                )

    return finalize_and_export("hongqiao_bridge.glb")


# =====================================================================
# 2. 孙羊正店 (sunyang_tavern.glb)
# =====================================================================
def build_sunyang_tavern():
    reset_scene()
    P = palette()

    # 青砖台基 (Z = 0..0.6)
    add_box("Podium", (16.4, 11.4, 0.6), (0.0, 0.0, 0.3), P["stone"])
    add_box("StepsFront", (4.6, 1.4, 0.3), (0.0, 6.2, 0.15), P["stone"])
    add_box("StepsTop", (4.2, 0.8, 0.3), (0.0, 5.9, 0.45), P["stone"])

    # 一层主体墙体与木柱 (Z = 0.6..4.4)
    add_box("WallG", (14.4, 9.2, 3.8), (0.0, -0.4, 2.5), P["plaster"])
    for x in [-7.2, -3.6, 0.0, 3.6, 7.2]:
        for y in [-5.0, 4.2, 5.2]:
            if y == 5.2 and abs(x) < 1.0:
                continue
            add_cyl(f"ColG_{x}_{y}", 0.18, 3.8, (x, y, 2.5), P["red_lacquer"], vertices=10)

    # 一层敞开正门与酒柜门窗
    add_box("DoorRecess", (3.4, 0.4, 3.1), (0.0, 4.2, 2.15), P["timber_dark"])
    for sx in [-5.4, -2.2, 2.2, 5.4]:
        add_box(f"WindowG_{sx}", (1.8, 0.2, 1.8), (sx, 4.22, 2.6), P["timber"])

    # 一层飞檐挑廊
    add_gable_roof("EaveG", 16.0, 11.2, 1.2, 4.35, (0.0, 0.1), P["tile"], overhang=0.6, ridge_along="X")

    # 二层楼阁主体 (Z = 4.9..8.4)
    add_box("WallF2", (13.4, 8.4, 3.5), (0.0, -0.3, 6.65), P["plaster"])
    for x in [-6.7, -3.3, 0.0, 3.3, 6.7]:
        add_cyl(f"ColF2_{x}", 0.16, 3.5, (x, 4.1, 6.65), P["red_lacquer"], vertices=10)
    # 二层临街木栏杆回廊
    add_box("BalconyRailF", (14.6, 0.14, 0.9), (0.0, 4.85, 5.35), P["red_lacquer"])
    add_box("BalconyRailL", (0.14, 9.6, 0.9), (-7.3, 0.0, 5.35), P["red_lacquer"])
    add_box("BalconyRailR", (0.14, 9.6, 0.9), (7.3, 0.0, 5.35), P["red_lacquer"])
    for sx in [-4.8, -1.6, 1.6, 4.8]:
        add_box(f"WinF2_{sx}", (1.8, 0.16, 1.9), (sx, 3.92, 6.7), P["timber_dark"])

    # 二层重檐歇山青瓦大屋顶 (Z = 8.4..11.6)
    add_gable_roof("RoofF2", 14.4, 9.6, 2.9, 8.4, (0.0, -0.2), P["tile"], overhang=0.95, ridge_along="X")
    add_box("RidgeBeam", (15.0, 0.34, 0.36), (0.0, -0.2, 11.35), P["tile_dark"])
    for sx in [-7.5, 7.5]:
        add_box(f"Chiwen_{sx}", (0.45, 0.45, 0.72), (sx, -0.2, 11.65), P["gold_trim"])

    # 标志性北宋「彩楼欢门」（立于正门前 Y = 5.7..6.5，留出中央 3.6m 畅通入口）
    for side in (-1, 1):
        px = side * 2.5
        add_cyl(f"HuanmenPillar_{side}", 0.16, 6.8, (px, 5.9, 3.4), P["red_lacquer"], vertices=10)
        add_cyl(f"HuanmenBrace_{side}", 0.12, 5.8, (px + side * 0.85, 5.9, 2.9), P["red_lacquer"], vertices=8)
    # 欢门彩楼门额横枋与小挑檐
    add_box("HuanmenHeader", (7.4, 0.6, 0.95), (0.0, 5.9, 5.65), P["red_lacquer"])
    add_box("HuanmenPlaque", (3.6, 0.25, 1.05), (0.0, 6.22, 5.85), P["timber_dark"])
    add_box("HuanmenPlaqueTrim", (3.8, 0.20, 1.20), (0.0, 6.18, 5.85), P["gold_trim"])
    add_gable_roof("HuanmenRoof", 7.4, 1.4, 1.1, 6.3, (0.0, 5.9), P["tile"], overhang=0.35, ridge_along="X")

    # 暖光红灯笼与挑出酒旗杆
    for lx in [-5.8, -2.6, 2.6, 5.8]:
        add_cyl(f"LanternG_{lx}", 0.22, 0.46, (lx, 5.25, 3.7), P["lantern"], vertices=12)
        add_cyl(f"LanternF2_{lx}", 0.20, 0.42, (lx, 4.95, 7.7), P["lantern"], vertices=12)
    add_cyl("FlagPole", 0.07, 5.6, (5.2, 6.0, 6.2), P["bamboo"], vertices=8, rot_euler=(0.38, 0.0, 0.0))
    add_box("WineFlag", (0.06, 0.95, 2.1), (5.2, 7.1, 7.2), P["cloth_red"])

    return finalize_and_export("sunyang_tavern.glb")


# =====================================================================
# 3. 汴京城门 (city_gate.glb)
# =====================================================================
def build_city_gate():
    reset_scene()
    P = palette()

    # 门洞沿 X 轴贯通 (X in [-5, +5]), 中央留出宽 7.2m (Y in [-3.6, +3.6]), 高 5.2m 的完整拱洞
    # 南侧与北侧实心墙体 (Y in [-14, -3.6] 与 [+3.6, +14], 高 8.4m)
    add_box("WallSouth", (10.0, 10.4, 8.4), (0.0, -8.8, 4.2), P["brick"])
    add_box("WallNorth", (10.0, 10.4, 8.4), (0.0, 8.8, 4.2), P["brick"])

    # 中央门洞上方过梁与顶部城台 (Z = 5.2..8.4, 严格 >= 5.2m 不封堵门洞!)
    add_box("GateTopDeck", (10.0, 7.2, 3.2), (0.0, 0.0, 6.8), P["brick"])

    # 门洞两侧斜拱肩（仅占用高处角落 Z=3.8..5.2, Y=±2.8..±3.6，保持中间净宽 >= 6.4m）
    for side in (-1, 1):
        add_box(f"ArchShoulder_{side}", (10.0, 0.7, 1.3), (0.0, side * 3.25, 4.65), P["stone"])
        # 敞开贴壁的朱红包铁木门扇
        add_box(f"OpenDoor_{side}", (3.2, 0.22, 4.4), (0.0, side * 3.45, 2.2), P["red_lacquer"])
        add_box(f"DoorBand_{side}", (3.25, 0.26, 0.14), (0.0, side * 3.45, 1.2), P["iron"])
        add_box(f"DoorBand2_{side}", (3.25, 0.26, 0.14), (0.0, side * 3.45, 3.2), P["iron"])

    # 城墙垛口女墙 (Z = 8.4..9.4)
    for y in range(-13, 14, 2):
        add_box(f"CrenelE_{y}", (0.55, 1.1, 1.0), (4.72, float(y), 8.9), P["brick"])
        add_box(f"CrenelW_{y}", (0.55, 1.1, 1.0), (-4.72, float(y), 8.9), P["brick"])

    # 城楼重檐敌楼 (Z = 8.4..16.2)
    add_box("TowerCore1", (6.2, 13.0, 3.2), (0.0, 0.0, 10.0), P["plaster"])
    for y in [-6.2, -3.1, 0.0, 3.1, 6.2]:
        for x in [-3.1, 3.1]:
            add_cyl(f"TowerCol_{x}_{y}", 0.17, 3.2, (x, y, 10.0), P["red_lacquer"], vertices=10)
    add_gable_roof("TowerRoof1", 7.8, 14.8, 1.4, 11.5, (0.0, 0.0), P["tile"], overhang=0.8, ridge_along="Y")

    add_box("TowerCore2", (4.6, 10.2, 2.4), (0.0, 0.0, 13.4), P["red_lacquer"])
    add_gable_roof("TowerRoof2", 6.2, 12.0, 2.1, 14.5, (0.0, 0.0), P["tile"], overhang=0.85, ridge_along="Y")
    add_box("TowerRidge", (0.32, 12.6, 0.34), (0.0, 0.0, 16.65), P["tile_dark"])

    # 城门灯笼
    for sy in [-3.8, 3.8]:
        add_cyl(f"GateLanternE_{sy}", 0.22, 0.45, (5.2, sy, 4.8), P["lantern"], vertices=10)
        add_cyl(f"GateLanternW_{sy}", 0.22, 0.45, (-5.2, sy, 4.8), P["lantern"], vertices=10)

    return finalize_and_export("city_gate.glb")


# =====================================================================
# 4. 城墙延伸段 (city_wall_segment.glb)
# =====================================================================
def build_city_wall_segment():
    reset_scene()
    P = palette()
    add_box("WallBody", (10.0, 16.0, 8.4), (0.0, 0.0, 4.2), P["brick"])
    add_box("BasePlinth", (10.5, 16.0, 0.8), (0.0, 0.0, 0.4), P["stone"])
    for y in range(-7, 8, 2):
        add_box(f"CrenelE_{y}", (0.55, 1.1, 1.0), (4.72, float(y), 8.9), P["brick"])
        add_box(f"CrenelW_{y}", (0.55, 1.1, 1.0), (-4.72, float(y), 8.9), P["brick"])
    return finalize_and_export("city_wall_segment.glb")


# =====================================================================
# 5. 宋代二层临街商铺 (song_shop_house.glb)
# =====================================================================
def build_song_shop_house():
    reset_scene()
    P = palette()
    add_box("Plinth", (10.4, 8.2, 0.4), (0.0, 0.0, 0.2), P["stone"])
    add_box("BodyG", (9.8, 7.2, 3.2), (0.0, -0.2, 2.0), P["plaster"])
    for x in [-4.8, -1.6, 1.6, 4.8]:
        add_cyl(f"Col_{x}", 0.14, 3.2, (x, 3.6, 2.0), P["timber"], vertices=8)
    add_box("Counter", (6.2, 0.75, 0.9), (0.0, 3.35, 0.85), P["timber_light"])
    add_box("DoorOpen", (2.6, 0.25, 2.5), (0.0, 3.35, 1.65), P["timber_dark"])
    add_gable_roof("EaveG", 10.6, 8.4, 0.85, 3.55, (0.0, 0.0), P["tile"], overhang=0.5, ridge_along="X")

    add_box("BodyF2", (9.2, 6.6, 2.6), (0.0, -0.3, 5.2), P["plaster"])
    for sx in [-2.6, 0.0, 2.6]:
        add_box(f"Win2_{sx}", (1.6, 0.16, 1.4), (sx, 3.05, 5.25), P["timber_dark"])
    add_gable_roof("RoofF2", 10.2, 7.4, 2.0, 6.45, (0.0, -0.3), P["tile"], overhang=0.7, ridge_along="X")
    for lx in [-3.4, 3.4]:
        add_cyl(f"ShopLantern_{lx}", 0.18, 0.36, (lx, 4.1, 3.1), P["lantern"], vertices=10)
    return finalize_and_export("song_shop_house.glb")


# =====================================================================
# 6. 宋代单层茶肆/药铺/民居 (song_cottage_shop.glb)
# =====================================================================
def build_song_cottage_shop():
    reset_scene()
    P = palette()
    add_box("Plinth", (8.2, 6.4, 0.35), (0.0, 0.0, 0.175), P["stone"])
    add_box("Body", (7.6, 5.6, 3.0), (0.0, -0.1, 1.85), P["plaster"])
    for x in [-3.7, -1.2, 1.2, 3.7]:
        add_cyl(f"Col_{x}", 0.12, 3.0, (x, 2.8, 1.85), P["timber"], vertices=8)
    add_box("Door", (2.2, 0.2, 2.3), (0.0, 2.7, 1.5), P["timber_dark"])
    for sx in [-2.4, 2.4]:
        add_box(f"Win_{sx}", (1.3, 0.16, 1.2), (sx, 2.72, 1.95), P["timber"])
    add_gable_roof("Roof", 8.4, 6.4, 1.9, 3.35, (0.0, -0.1), P["tile"], overhang=0.6, ridge_along="X")
    add_cyl("Lantern", 0.16, 0.34, (2.2, 3.3, 2.8), P["lantern"], vertices=10)
    return finalize_and_export("song_cottage_shop.glb")


# =====================================================================
# 7. 东郊茅草农舍 (thatched_cottage.glb)
# =====================================================================
def build_thatched_cottage():
    reset_scene()
    P = palette()
    add_box("BaseEarth", (7.4, 5.6, 0.25), (0.0, 0.0, 0.125), P["earth"])
    add_box("Walls", (6.8, 5.0, 2.6), (0.0, 0.0, 1.55), P["earth"])
    for x in [-3.3, -1.1, 1.1, 3.3]:
        add_cyl(f"Post_{x}", 0.11, 2.6, (x, 2.65, 1.55), P["timber"], vertices=8)
    add_box("Door", (1.4, 0.18, 2.0), (0.0, 2.52, 1.25), P["timber_dark"])
    add_gable_roof("ThatchRoof", 7.8, 6.0, 2.2, 2.8, (0.0, 0.0), P["thatch"], overhang=0.75, ridge_along="X")
    add_box("PorchFenceL", (2.2, 0.12, 0.85), (-2.1, 3.2, 0.55), P["bamboo"])
    add_box("PorchFenceR", (2.2, 0.12, 0.85), (2.1, 3.2, 0.55), P["bamboo"])
    return finalize_and_export("thatched_cottage.glb")


# =====================================================================
# 8. 汴河大漕船 (canal_cargo_boat.glb)
# =====================================================================
def build_canal_cargo_boat():
    reset_scene()
    P = palette()
    # 船长 16m 沿 Y 轴, 宽 3.6m, 底 Z=0
    bm = bmesh.new()
    prof = [(-8.0, 0.6, 0.9), (-5.5, 1.55, 0.45), (0.0, 1.80, 0.3), (5.5, 1.50, 0.45), (8.0, 0.50, 1.05)]
    rings = []
    for y, hw, bz in prof:
        v0 = bm.verts.new((-hw * 0.72, y, bz))
        v1 = bm.verts.new((hw * 0.72, y, bz))
        v2 = bm.verts.new((hw, y, bz + 1.15))
        v3 = bm.verts.new((-hw, y, bz + 1.15))
        rings.append((v0, v1, v2, v3))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((a[1], a[2], b[2], b[1]))
        bm.faces.new((a[2], a[3], b[3], b[2]))
        bm.faces.new((a[3], a[0], b[0], b[3]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("Hull")
    bm.to_mesh(mesh)
    bm.free()
    hull = bpy.data.objects.new("Hull", mesh)
    bpy.context.collection.objects.link(hull)
    hull.data.materials.append(P["timber"])

    # 拱形竹篷舱室
    add_cyl("CabinAwning", 1.35, 6.2, (0.0, -1.2, 1.65), P["bamboo"], vertices=10, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    add_box("CabinFront", (2.3, 0.16, 1.3), (0.0, 1.9, 1.8), P["timber_dark"])
    # 桅杆与帆桁
    add_cyl("Mast", 0.13, 6.6, (0.0, 2.8, 4.1), P["timber_light"], vertices=10)
    add_cyl("Yard", 0.07, 4.2, (0.0, 2.8, 6.2), P["bamboo"], vertices=8, rot_euler=(0.0, math.pi * 0.5, 0.0))
    add_box("SailFolded", (3.6, 0.25, 0.55), (0.0, 2.85, 5.95), P["cloth_white"])
    # 船舵
    add_box("Rudder", (0.14, 1.6, 1.2), (0.0, -8.3, 1.1), P["timber_dark"])
    return finalize_and_export("canal_cargo_boat.glb")


# =====================================================================
# 9. 虹桥过桥放倒桅杆惊险漕船 (canal_bridge_boat.glb)
# =====================================================================
def build_canal_bridge_boat():
    reset_scene()
    P = palette()
    # 严格控制总高 < 3.65m 以确保从虹桥下畅通无穿模!
    bm = bmesh.new()
    prof = [(-7.2, 0.55, 0.85), (-4.8, 1.45, 0.35), (0.0, 1.72, 0.2), (4.8, 1.40, 0.35), (7.4, 0.45, 0.95)]
    rings = []
    for y, hw, bz in prof:
        v0 = bm.verts.new((-hw * 0.7, y, bz))
        v1 = bm.verts.new((hw * 0.7, y, bz))
        v2 = bm.verts.new((hw, y, bz + 1.05))
        v3 = bm.verts.new((-hw, y, bz + 1.05))
        rings.append((v0, v1, v2, v3))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((a[1], a[2], b[2], b[1]))
        bm.faces.new((a[2], a[3], b[3], b[2]))
        bm.faces.new((a[3], a[0], b[0], b[3]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("BridgeBoatHull")
    bm.to_mesh(mesh)
    bm.free()
    hull = bpy.data.objects.new("BridgeBoatHull", mesh)
    bpy.context.collection.objects.link(hull)
    hull.data.materials.append(P["timber"])

    # 矮竹篷舱
    add_cyl("Cabin", 1.25, 4.6, (0.0, -1.6, 1.45), P["bamboo"], vertices=10, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    # 放倒呈 25 度斜仰态的桅杆 (最高点约 3.3m < 3.8m)
    add_beam_between("LoweredMast", (0.0, 2.0, 1.35), (0.0, -3.6, 3.25), 0.22, 0.22, P["timber_light"])
    add_box("FoldedSail", (0.35, 3.6, 0.35), (0.0, -0.8, 2.45), P["cloth_white"], (-0.34, 0.0, 0.0))
    # 撑篙长杆
    add_beam_between("BoatPole1", (-1.1, 4.8, 1.4), (-1.4, 7.6, 2.7), 0.08, 0.08, P["bamboo"])
    add_beam_between("BoatPole2", (1.1, 4.2, 1.4), (1.3, 7.2, 2.5), 0.08, 0.08, P["bamboo"])
    return finalize_and_export("canal_bridge_boat.glb")


# =====================================================================
# 10. 汴河小乌篷渡船 (canal_small_boat.glb)
# =====================================================================
def build_canal_small_boat():
    reset_scene()
    P = palette()
    add_box("HullBase", (1.5, 5.6, 0.55), (0.0, 0.0, 0.35), P["timber"])
    add_box("Bow", (1.0, 1.4, 0.6), (0.0, 3.3, 0.52), P["timber"], (0.18, 0.0, 0.0))
    add_box("Stern", (1.0, 1.4, 0.6), (0.0, -3.3, 0.52), P["timber"], (-0.18, 0.0, 0.0))
    add_cyl("Awning", 0.78, 2.6, (0.0, -0.3, 0.95), P["timber_dark"], vertices=10, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    return finalize_and_export("canal_small_boat.glb")


# =====================================================================
# 11. 宋代大轮牛车 (ox_cart.glb)
# =====================================================================
def build_ox_cart():
    reset_scene()
    P = palette()
    # 车厢
    add_box("CartBed", (1.6, 2.5, 0.22), (0.0, -0.9, 0.92), P["timber"])
    add_cyl("CartCanopy", 0.82, 2.4, (0.0, -0.9, 1.6), P["bamboo"], vertices=10, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    for side in (-1, 1):
        add_cyl(f"Wheel_{side}", 0.72, 0.14, (side * 0.95, -0.9, 0.72), P["timber_dark"], vertices=16, rot_euler=(0.0, math.pi * 0.5, 0.0))
        add_beam_between(f"Shaft_{side}", (side * 0.55, 0.3, 0.85), (side * 0.45, 2.1, 1.05), 0.08, 0.08, P["timber"])
    # 拉车耕牛 (+Y 朝前)
    add_box("OxBody", (0.85, 1.75, 0.85), (0.0, 1.85, 1.05), P["ox_coat"])
    add_box("OxHead", (0.45, 0.55, 0.45), (0.0, 2.85, 1.25), P["ox_coat"])
    for lx in [-0.28, 0.28]:
        for ly in [1.15, 2.5]:
            add_cyl(f"OxLeg_{lx}_{ly}", 0.09, 0.75, (lx, ly, 0.375), P["ox_coat"], vertices=8)
    for hx in [-0.26, 0.26]:
        add_cyl(f"OxHorn_{hx}", 0.04, 0.42, (hx, 2.95, 1.52), P["cloth_white"], vertices=6, rot_euler=(0.2, -hx * 2.0, 0.0))
    return finalize_and_export("ox_cart.glb")


# =====================================================================
# 12. 清明踏青四人花轿 (sedan_chair.glb)
# =====================================================================
def build_sedan_chair():
    reset_scene()
    P = palette()
    add_box("Cabin", (1.1, 1.2, 1.45), (0.0, 0.0, 1.15), P["cloth_blue"])
    add_box("Frame", (1.16, 1.26, 0.14), (0.0, 0.0, 0.42), P["red_lacquer"])
    add_gable_roof("SedanRoof", 1.25, 1.35, 0.38, 1.88, (0.0, 0.0), P["red_lacquer"], overhang=0.12, ridge_along="X")
    # 轿顶清明插柳装饰
    add_sphere("WillowDecor", (0.35, 0.35, 0.32), (0.0, 0.0, 2.38), P["willow"])
    for side in (-1, 1):
        add_cyl(f"Pole_{side}", 0.05, 4.4, (side * 0.65, 0.0, 0.92), P["timber"], vertices=8, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    # 四角底座撑脚使静止着地 Z=0
    for sx in [-0.52, 0.52]:
        for sy in [-0.55, 0.55]:
            add_cyl(f"Leg_{sx}_{sy}", 0.04, 0.4, (sx, sy, 0.2), P["timber_dark"], vertices=6)
    return finalize_and_export("sedan_chair.glb")


# =====================================================================
# 13. 西域双峰驼 (camel_figure.glb)
# =====================================================================
def build_camel_figure():
    reset_scene()
    P = palette()
    add_box("Body", (0.72, 1.65, 0.78), (0.0, 0.0, 1.35), P["camel_coat"])
    add_sphere("Hump1", (0.28, 0.32, 0.36), (0.0, 0.36, 1.88), P["camel_coat"])
    add_sphere("Hump2", (0.28, 0.32, 0.36), (0.0, -0.38, 1.88), P["camel_coat"])
    add_beam_between("Neck", (0.0, 0.72, 1.42), (0.0, 1.35, 2.15), 0.24, 0.26, P["camel_coat"])
    add_box("Head", (0.26, 0.52, 0.28), (0.0, 1.52, 2.18), P["camel_coat"])
    for lx in [-0.25, 0.25]:
        for ly in [-0.62, 0.62]:
            add_cyl(f"Leg_{lx}_{ly}", 0.08, 1.05, (lx, ly, 0.525), P["camel_coat"], vertices=8)
    # 驼背丝绸货囊
    for side in (-1, 1):
        add_box(f"Pack_{side}", (0.34, 0.95, 0.58), (side * 0.52, 0.0, 1.52), P["cloth_red"])
    return finalize_and_export("camel_figure.glb")


# =====================================================================
# 14. 宋代伞棚市井摊位 (market_stall.glb)
# =====================================================================
def build_market_stall():
    reset_scene()
    P = palette()
    add_box("TableTop", (2.8, 1.2, 0.10), (0.0, 0.0, 0.88), P["timber_light"])
    for lx in [-1.2, 1.2]:
        for ly in [-0.48, 0.48]:
            add_cyl(f"Leg_{lx}_{ly}", 0.06, 0.86, (lx, ly, 0.43), P["timber"], vertices=6)
    # 宋代大伞架
    add_cyl("UmbrellaPole", 0.06, 2.85, (0.0, -0.1, 1.425), P["bamboo"], vertices=8)
    add_cyl("UmbrellaCanopy", 1.95, 0.55, (0.0, -0.1, 2.75), P["cloth_ochre"], vertices=12, radius_top=0.15)
    # 案桌陶瓷罐茶碗
    for i, px in enumerate([-0.9, -0.35, 0.25, 0.85]):
        add_cyl(f"Jar_{i}", 0.14, 0.34, (px, 0.1, 1.1), P["ceramic"], vertices=10, radius_top=0.09)
    return finalize_and_export("market_stall.glb")


# =====================================================================
# 15. 北宋坊门牌楼 (archway_paifang.glb)
# =====================================================================
def build_archway_paifang():
    reset_scene()
    P = palette()
    # 沿 X 轴展开, 中央通道宽 5.6m (X in [-2.8, +2.8]) 供人车通行
    for px in [-5.2, -2.9, 2.9, 5.2]:
        add_box(f"Base_{px}", (0.65, 0.65, 0.55), (px, 0.0, 0.275), P["stone"])
        h = 5.6 if abs(px) < 3.5 else 4.5
        add_cyl(f"Pillar_{px}", 0.18, h, (px, 0.0, h * 0.5 + 0.3), P["red_lacquer"], vertices=10)
    add_box("MainBeam", (6.2, 0.36, 0.48), (0.0, 0.0, 5.25), P["red_lacquer"])
    add_box("Plaque", (2.8, 0.22, 0.92), (0.0, 0.0, 5.85), P["timber_dark"])
    add_gable_roof("MainRoof", 6.6, 1.6, 1.15, 6.3, (0.0, 0.0), P["tile"], overhang=0.45, ridge_along="X")
    for side in (-1, 1):
        add_box(f"SideBeam_{side}", (2.5, 0.28, 0.38), (side * 4.05, 0.0, 4.35), P["red_lacquer"])
        add_gable_roof(f"SideRoof_{side}", 2.7, 1.3, 0.8, 4.8, (side * 4.05, 0.0), P["tile"], overhang=0.35, ridge_along="X")
        add_cyl(f"PaifangLantern_{side}", 0.20, 0.42, (side * 2.5, 0.4, 4.85), P["lantern"], vertices=10)
    return finalize_and_export("archway_paifang.glb")


# =====================================================================
# 16. 汴河古垂柳 (song_willow_tree.glb)
# =====================================================================
def build_song_willow_tree():
    reset_scene()
    P = palette()
    add_cyl("TrunkLower", 0.28, 2.6, (0.0, 0.0, 1.3), P["bark"], vertices=10, radius_top=0.20)
    add_beam_between("TrunkUpper", (0.0, 0.0, 2.4), (0.5, 0.2, 4.2), 0.34, 0.34, P["bark"])
    add_beam_between("BranchL", (0.3, 0.1, 3.6), (-1.4, -0.5, 4.8), 0.20, 0.20, P["bark"])
    add_beam_between("BranchR", (0.4, 0.2, 3.9), (1.7, 0.7, 5.0), 0.20, 0.20, P["bark"])

    # 垂柳枝叶簇 (高于 2.2m 不遮挡行人头部)
    clusters = [
        (0.4, 0.2, 5.2, 2.1, 2.1, 1.4),
        (-1.4, -0.5, 4.6, 1.6, 1.6, 1.5),
        (1.7, 0.7, 4.8, 1.6, 1.6, 1.5),
        (0.0, 1.2, 4.3, 1.4, 1.4, 1.6),
    ]
    for idx, (cx, cy, cz, rx, ry, rz) in enumerate(clusters):
        add_sphere(f"Foliage_{idx}", (rx, ry, rz), (cx, cy, cz), P["willow" if idx % 2 == 0 else "willow_light"])
    # 垂落柳条
    for k in range(8):
        ang = k * (math.pi * 2.0 / 8.0)
        dx = math.cos(ang) * 1.9
        dy = math.sin(ang) * 1.9
        add_cyl(f"Tendril_{k}", 0.22, 1.9, (dx + 0.2, dy + 0.1, 3.3), P["willow_light"], vertices=7, radius_top=0.08)
    return finalize_and_export("song_willow_tree.glb")


# =====================================================================
# 17. 郊野古树 (song_pine_tree.glb)
# =====================================================================
def build_song_pine_tree():
    reset_scene()
    P = palette()
    add_cyl("Trunk", 0.30, 3.8, (0.0, 0.0, 1.9), P["bark"], vertices=10, radius_top=0.18)
    add_sphere("Crown1", (2.1, 2.0, 1.25), (0.0, 0.0, 4.5), P["pine"])
    add_sphere("Crown2", (1.6, 1.6, 1.05), (0.8, 0.5, 5.6), P["willow"])
    add_sphere("Crown3", (1.4, 1.4, 0.95), (-0.7, -0.4, 5.2), P["pine"])
    return finalize_and_export("song_pine_tree.glb")


# =====================================================================
# 18. 三类宋代人物模型 (身高 ~1.70m, +Y 朝前, 底面 Z=0)
# =====================================================================
def build_npc(filename, role):
    reset_scene()
    P = palette()
    robe_mat = {
        "scholar": P["robe_scholar"],
        "merchant": P["robe_merchant"],
        "boatman": P["robe_boatman"],
    }[role]

    if role == "boatman":
        # 短褐裤装
        for lx in (-0.11, 0.11):
            add_cyl(f"Leg_{lx}", 0.075, 0.78, (lx, 0.0, 0.39), P["timber_dark"], vertices=8)
        add_cyl("Torso", 0.20, 0.62, (0.0, 0.0, 1.06), robe_mat, vertices=10, radius_top=0.18)
    else:
        # 宋代长袍
        add_cyl("Robe", 0.24, 1.32, (0.0, 0.0, 0.68), robe_mat, vertices=12, radius_top=0.17)
        add_box("Sash", (0.37, 0.30, 0.10), (0.0, 0.0, 1.02), P["cloth_ochre" if role == "scholar" else "timber_dark"])

    # 双臂
    for side in (-1, 1):
        add_cyl(f"Arm_{side}", 0.065, 0.52, (side * 0.24, 0.04, 1.08), robe_mat, vertices=8, rot_euler=(0.15, 0.0, 0.0))
        add_sphere(f"Hand_{side}", (0.055, 0.055, 0.065), (side * 0.24, 0.09, 0.80), P["skin"])

    # 头部与脸部特征 (+Y 朝向)
    add_sphere("Head", (0.125, 0.13, 0.145), (0.0, 0.0, 1.52), P["skin"])
    add_box("Nose", (0.03, 0.04, 0.05), (0.0, 0.13, 1.51), P["skin"])

    # 宋代冠帽
    if role == "scholar":
        # 宋代东坡巾/幞头
        add_cyl("Cap", 0.135, 0.16, (0.0, -0.01, 1.66), P["timber_dark"], vertices=10)
        add_box("CapWing", (0.48, 0.04, 0.03), (0.0, -0.04, 1.63), P["timber_dark"])
    elif role == "merchant":
        add_cyl("MerchantCap", 0.13, 0.11, (0.0, 0.0, 1.64), P["timber_dark"], vertices=10)
    else:
        # 船夫斗笠
        add_cyl("StrawHat", 0.30, 0.12, (0.0, 0.0, 1.67), P["bamboo"], vertices=12, radius_top=0.04)

    return finalize_and_export(filename)


# =====================================================================
# 19. 汴京青石水井 (props_well.glb) & 20. 竹木栅栏 (props_fence.glb)
# =====================================================================
def build_props_well():
    reset_scene()
    P = palette()
    add_cyl("WellRim", 0.65, 0.78, (0.0, 0.0, 0.39), P["stone"], vertices=14)
    add_cyl("WellWater", 0.48, 0.06, (0.0, 0.0, 0.72), P["cloth_blue"], vertices=12)
    for sx in (-0.68, 0.68):
        add_cyl(f"Post_{sx}", 0.07, 1.8, (sx, 0.0, 0.9), P["timber"], vertices=8)
    add_cyl("Crossbar", 0.06, 1.55, (0.0, 0.0, 1.65), P["timber_dark"], vertices=8, rot_euler=(0.0, math.pi * 0.5, 0.0))
    add_cyl("Bucket", 0.16, 0.28, (0.18, 0.0, 0.92), P["timber_light"], vertices=10)
    return finalize_and_export("props_well.glb")


def build_props_fence():
    reset_scene()
    P = palette()
    for px in (-1.8, -0.6, 0.6, 1.8):
        add_cyl(f"Stake_{px}", 0.06, 1.15, (px, 0.0, 0.575), P["timber"], vertices=6)
    add_box("RailTop", (4.0, 0.06, 0.08), (0.0, 0.0, 0.92), P["bamboo"])
    add_box("RailMid", (4.0, 0.06, 0.08), (0.0, 0.0, 0.52), P["bamboo"])
    return finalize_and_export("props_fence.glb")


def main():
    manifest = {}
    manifest["hongqiao_bridge.glb"] = build_hongqiao()
    manifest["sunyang_tavern.glb"] = build_sunyang_tavern()
    manifest["city_gate.glb"] = build_city_gate()
    manifest["city_wall_segment.glb"] = build_city_wall_segment()
    manifest["song_shop_house.glb"] = build_song_shop_house()
    manifest["song_cottage_shop.glb"] = build_song_cottage_shop()
    manifest["thatched_cottage.glb"] = build_thatched_cottage()
    manifest["canal_cargo_boat.glb"] = build_canal_cargo_boat()
    manifest["canal_bridge_boat.glb"] = build_canal_bridge_boat()
    manifest["canal_small_boat.glb"] = build_canal_small_boat()
    manifest["ox_cart.glb"] = build_ox_cart()
    manifest["sedan_chair.glb"] = build_sedan_chair()
    manifest["camel_figure.glb"] = build_camel_figure()
    manifest["market_stall.glb"] = build_market_stall()
    manifest["archway_paifang.glb"] = build_archway_paifang()
    manifest["song_willow_tree.glb"] = build_song_willow_tree()
    manifest["song_pine_tree.glb"] = build_song_pine_tree()
    manifest["npc_scholar.glb"] = build_npc("npc_scholar.glb", "scholar")
    manifest["npc_merchant.glb"] = build_npc("npc_merchant.glb", "merchant")
    manifest["npc_boatman.glb"] = build_npc("npc_boatman.glb", "boatman")
    manifest["props_well.glb"] = build_props_well()
    manifest["props_fence.glb"] = build_props_fence()

    manifest_path = os.path.join(OUT_DIR, "manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"Exported {len(manifest)} GLB models and wrote {manifest_path}")


if __name__ == "__main__":
    main()
