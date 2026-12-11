"""
《清明上河图》纯正北宋绢本工笔界画风 3D 建模脚本 (Blender 5.3.1 无头导出)
核心升级:
 1. 13 位命名历史人物一人一面一装 + 专属手持器物 + 独立前置白描人脸材质槽 (Mat_Face_<id>)
 2. 6 类差异化市井漫步市民 (妇人/僧人/货郎/书生/工匠/脚夫)
 3. 有机曲面雕刻动物 (Subsurf 平滑曲面耕牛/双峰驼/运炭毛驴/武官骏马)
 4. 《清明上河图》宋代界画建筑细节 (反宇举折曲檐、斜撑竹编遮阳棚、直棂格栅窗、弧形拱券) 与三类古树
"""

import argparse
import json
import math
import os
import sys
import tempfile
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "assets", "models")
os.makedirs(OUT_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.78, metallic=0.0, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = mat.node_tree.nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (emission[0], emission[1], emission[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def palette():
    """北宋《清明上河图》古绢本淡彩工笔矿物设色调色板"""
    return {
        "tile": make_mat("Mat_RoofTile", (0.36, 0.37, 0.35), roughness=0.78),
        "tile_dark": make_mat("Mat_RoofTileDark", (0.20, 0.19, 0.18), roughness=0.82),
        "timber": make_mat("Mat_Wood", (0.44, 0.31, 0.19), roughness=0.78),
        "timber_dark": make_mat("Mat_TimberDark", (0.23, 0.16, 0.10), roughness=0.82),
        "timber_light": make_mat("Mat_WoodLight", (0.56, 0.42, 0.27), roughness=0.74),
        "plaster": make_mat("Mat_Plaster", (0.85, 0.78, 0.65), roughness=0.90),
        "earth": make_mat("Mat_Earth", (0.68, 0.56, 0.39), roughness=0.94),
        "brick": make_mat("Mat_Brick", (0.58, 0.50, 0.40), roughness=0.88),
        "stone": make_mat("Mat_Stone", (0.58, 0.55, 0.49), roughness=0.84),
        "red_lacquer": make_mat("Mat_RedLacquer", (0.34, 0.09, 0.06), roughness=0.52),
        "gold_trim": make_mat("Mat_Gold", (0.76, 0.60, 0.28), roughness=0.42, metallic=0.30),
        "window_paper": make_mat("Mat_WindowPaper", (0.90, 0.82, 0.64), roughness=0.88),
        "lantern": make_mat(
            "Mat_Lantern",
            (0.95, 0.56, 0.24),
            roughness=0.55,
            emission=(1.0, 0.56, 0.20),
            emission_strength=1.4,
        ),
        "thatch": make_mat("Mat_Thatch", (0.66, 0.54, 0.34), roughness=0.95),
        "bamboo": make_mat("Mat_Bamboo", (0.62, 0.50, 0.31), roughness=0.82),
        "cloth_blue": make_mat("Mat_ClothBlue", (0.26, 0.37, 0.44), roughness=0.86),
        "cloth_white": make_mat("Mat_ClothWhite", (0.84, 0.79, 0.68), roughness=0.88),
        "cloth_red": make_mat("Mat_ClothRed", (0.66, 0.24, 0.19), roughness=0.84),
        "cloth_ochre": make_mat("Mat_ClothOchre", (0.68, 0.54, 0.30), roughness=0.86),
        "cloth_indigo": make_mat("Mat_ClothIndigo", (0.19, 0.25, 0.34), roughness=0.86),
        "cloth_purple": make_mat("Mat_ClothPurple", (0.42, 0.23, 0.28), roughness=0.84),
        "cloth_celadon": make_mat("Mat_ClothCeladon", (0.43, 0.52, 0.45), roughness=0.85),
        "cloth_monk": make_mat("Mat_ClothMonk", (0.54, 0.45, 0.35), roughness=0.90),
        "willow_leaf": make_mat("Mat_WillowLeaf", (0.44, 0.53, 0.35), roughness=0.82),
        "pine_leaf": make_mat("Mat_PineLeaf", (0.34, 0.45, 0.30), roughness=0.84),
        "bark": make_mat("Mat_Bark", (0.30, 0.23, 0.16), roughness=0.94),
        "iron": make_mat("Mat_Iron", (0.21, 0.20, 0.19), roughness=0.52, metallic=0.70),
        "skin_light": make_mat("Mat_SkinLight", (0.85, 0.71, 0.58), roughness=0.72),
        "skin_warm": make_mat("Mat_SkinWarm", (0.78, 0.62, 0.47), roughness=0.74),
        "skin_tan": make_mat("Mat_SkinTan", (0.68, 0.50, 0.36), roughness=0.76),
        "ox_coat": make_mat("Mat_OxCoat", (0.28, 0.18, 0.10), roughness=0.86),
        "donkey_coat": make_mat("Mat_DonkeyCoat", (0.34, 0.31, 0.28), roughness=0.88),
        "donkey_belly": make_mat("Mat_DonkeyBelly", (0.66, 0.60, 0.52), roughness=0.90),
        "horse_coat": make_mat("Mat_HorseCoat", (0.26, 0.11, 0.06), roughness=0.78),
        "camel_coat": make_mat("Mat_CamelCoat", (0.52, 0.38, 0.22), roughness=0.88),
        "charcoal": make_mat("Mat_Charcoal", (0.10, 0.09, 0.08), roughness=0.88),
        "ceramic": make_mat("Mat_Ceramic", (0.44, 0.32, 0.22), roughness=0.45),
    }


def apply_box_uv_bmesh(bm, scale=0.45):
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)


def apply_box_uv_object(obj, scale=0.45):
    if obj.type != "MESH" or obj.get("keep_custom_uv"):
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    apply_box_uv_bmesh(bm, scale=scale)
    bm.to_mesh(obj.data)
    bm.free()


def smooth_shade(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True


def add_subsurf(obj, levels=1):
    mod = obj.modifiers.new("Subsurf", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="Subsurf")
    smooth_shade(obj)


def add_box(name, size, center, mat, rot_euler=(0.0, 0.0, 0.0), parent=None):
    sx, sy, sz = size
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot_euler)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (sx, sy, sz)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cyl(name, radius, depth, center, mat, vertices=12, rot_euler=(0.0, 0.0, 0.0), radius_top=None, parent=None):
    if radius_top is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=center, rotation=rot_euler)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=radius, radius2=radius_top, depth=depth, location=center, rotation=rot_euler)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_sphere(name, radii, center, mat, segments=14, rings=10, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1.0, location=center)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = radii
    obj.data.materials.append(mat)
    smooth_shade(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def add_beam_between(name, p1, p2, thickness_y, thickness_z, mat, parent=None):
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-4:
        return None
    mid = (v1 + v2) * 0.5
    quat = diff.normalized().to_track_quat("X", "Z")
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=mid)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = quat
    obj.scale = (length, thickness_y, thickness_z)
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def create_organic_tube(name, sections, mat, n_ring=12, subsurf=1, parent=None):
    """
    沿脊柱截面列表 [(cx, cy, cz, rx, r_perp), ...] 放样有机曲面实体并可施加 Subsurf 平滑，
    彻底摆脱方块动物/刚体躯干感。
    """
    bm = bmesh.new()
    rings = []
    # 计算切线方向生成自然椭圆环
    pts = [Vector((s[0], s[1], s[2])) for s in sections]
    for idx, (cx, cy, cz, rx, ry) in enumerate(sections):
        if idx == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[idx + 1] - pts[idx - 1]).normalized()

        up = Vector((0, 0, 1)) if abs(tan.z) < 0.92 else Vector((0, 1, 0))
        side = tan.cross(up).normalized()
        ortho_up = side.cross(tan).normalized()

        ring = []
        for k in range(n_ring):
            ang = (k / n_ring) * math.pi * 2.0
            pos = pts[idx] + side * (math.cos(ang) * rx) + ortho_up * (math.sin(ang) * ry)
            ring.append(bm.verts.new(pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(n_ring):
            nk = (k + 1) % n_ring
            bm.faces.new((a[k], a[nk], b[nk], b[k]))

    # 两端收口
    c_start = bm.verts.new(pts[0])
    c_end = bm.verts.new(pts[-1])
    for k in range(n_ring):
        nk = (k + 1) % n_ring
        bm.faces.new((rings[0][nk], rings[0][k], c_start))
        bm.faces.new((rings[-1][k], rings[-1][nk], c_end))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv_bmesh(bm, scale=0.6)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj["keep_custom_uv"] = True
    if parent is not None:
        obj.parent = parent
    if subsurf > 0:
        add_subsurf(obj, levels=subsurf)
    else:
        smooth_shade(obj)
    return obj


def _roof_pz(u, v, base_z, height_z, ridge_along="X"):
    if ridge_along == "X":
        slope_t, ridge_pinch = 1.0 - abs(v), abs(u)
    else:
        slope_t, ridge_pinch = 1.0 - abs(u), abs(v)
    slope_t = max(0.0, slope_t)
    corner_lift = (u * u) * (v * v) * 0.34
    end_lift = (ridge_pinch ** 2.2) * slope_t * 0.14
    return base_z + height_z * (slope_t ** 1.42) + corner_lift + end_lift


def _add_curved_gable_wall(name, cx, cy, width_x, length_y, height_z, base_z, mat_wall, mat_timber, mat_dark, ridge_along="X", is_thatch=False):
    """构造带弧形上缘的实心密封山墙 + 宋代穿斗构架（平梁/脊瓜柱/博风板/悬鱼/出檐檩头），彻底杜绝屋顶三角漏天空洞"""
    thick = 0.24
    inset = 0.08
    z_bot = base_z - 0.28
    segs = 10

    if ridge_along == "X":
        hx = width_x * 0.5
        hy = length_y * 0.5
        for side in (-1, 1):
            wx = cx + side * (hx - inset)
            bm = bmesh.new()
            u_g = (hx - inset) / max(hx + 0.65, 1.0)
            front_top, back_top, front_bot, back_bot = [], [], [], []
            for i in range(segs + 1):
                vy = -1.0 + 2.0 * (i / segs)
                py = vy * (hy - 0.02)
                v_roof = vy * ((hy - 0.02) / (hy + 0.65))
                zt = _roof_pz(u_g, v_roof, base_z, height_z, "X") - 0.03
                front_top.append(bm.verts.new((wx + thick * 0.5, cy + py, zt)))
                back_top.append(bm.verts.new((wx - thick * 0.5, cy + py, zt)))
                front_bot.append(bm.verts.new((wx + thick * 0.5, cy + py, z_bot)))
                back_bot.append(bm.verts.new((wx - thick * 0.5, cy + py, z_bot)))
            for i in range(segs):
                bm.faces.new((front_bot[i], front_bot[i + 1], front_top[i + 1], front_top[i]))
                bm.faces.new((back_bot[i + 1], back_bot[i], back_top[i], back_top[i + 1]))
                bm.faces.new((front_top[i], front_top[i + 1], back_top[i + 1], back_top[i]))
                bm.faces.new((back_bot[i], back_bot[i + 1], front_bot[i + 1], front_bot[i]))
            bm.faces.new((front_bot[0], front_top[0], back_top[0], back_bot[0]))
            bm.faces.new((back_bot[-1], back_top[-1], front_top[-1], front_bot[-1]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            apply_box_uv_bmesh(bm, scale=0.45)
            mesh = bpy.data.meshes.new(f"{name}_Gable_{side}_Mesh")
            bm.to_mesh(mesh)
            bm.free()
            obj = bpy.data.objects.new(f"{name}_Gable_{side}", mesh)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(mat_wall)
            obj["keep_custom_uv"] = True

            # 山墙宋式穿斗木构架：平梁、脊瓜柱、两侧童柱、斜博风板、悬鱼、檩头
            bx_out = wx + side * (thick * 0.5 + 0.03)
            peak_z = _roof_pz(u_g, 0.0, base_z, height_z, "X") - 0.08
            eave_z = _roof_pz(u_g, (hy - 0.02) / (hy + 0.65), base_z, height_z, "X") - 0.04
            add_box(f"{name}_TieBeam_{side}", (0.14, hy * 1.94, 0.18), (bx_out, cy, base_z + 0.05), mat_timber)
            add_box(f"{name}_KingPost_{side}", (0.14, 0.16, max(0.3, peak_z - base_z)), (bx_out, cy, (peak_z + base_z) * 0.5), mat_timber)
            for s_sign in (-1, 1):
                sub_y = s_sign * hy * 0.48
                sub_top = _roof_pz(u_g, abs(sub_y) / (hy + 0.65), base_z, height_z, "X") - 0.06
                if sub_top > base_z + 0.25:
                    add_box(f"{name}_Strut_{side}_{s_sign}", (0.12, 0.13, sub_top - base_z), (bx_out, cy + sub_y, (sub_top + base_z) * 0.5), mat_timber)
                add_beam_between(
                    f"{name}_Barge_{side}_{s_sign}",
                    (wx + side * 0.42, cy, peak_z + 0.02),
                    (wx + side * 0.42, cy + s_sign * (hy + 0.45), eave_z - 0.02),
                    0.12, 0.16, mat_dark,
                )
            add_box(f"{name}_XuanYu_{side}", (0.08, 0.18, 0.42), (wx + side * 0.44, cy, peak_z - 0.26), mat_dark)
            if not is_thatch:
                add_cyl(f"{name}_PurlinCap_{side}", 0.10, 0.48, (wx + side * 0.35, cy, peak_z + 0.02), mat_dark, vertices=8, rot_euler=(0.0, math.pi * 0.5, 0.0))
    else:
        hx = width_x * 0.5
        hy = length_y * 0.5
        for side in (-1, 1):
            wy = cy + side * (hy - inset)
            bm = bmesh.new()
            v_g = (hy - inset) / max(hy + 0.65, 1.0)
            front_top, back_top, front_bot, back_bot = [], [], [], []
            for i in range(segs + 1):
                vx = -1.0 + 2.0 * (i / segs)
                px = vx * (hx - 0.02)
                u_roof = vx * ((hx - 0.02) / (hx + 0.65))
                zt = _roof_pz(u_roof, v_g, base_z, height_z, "Y") - 0.03
                front_top.append(bm.verts.new((cx + px, wy + thick * 0.5, zt)))
                back_top.append(bm.verts.new((cx + px, wy - thick * 0.5, zt)))
                front_bot.append(bm.verts.new((cx + px, wy + thick * 0.5, z_bot)))
                back_bot.append(bm.verts.new((cx + px, wy - thick * 0.5, z_bot)))
            for i in range(segs):
                bm.faces.new((front_bot[i], front_bot[i + 1], front_top[i + 1], front_top[i]))
                bm.faces.new((back_bot[i + 1], back_bot[i], back_top[i], back_top[i + 1]))
                bm.faces.new((front_top[i], front_top[i + 1], back_top[i + 1], back_top[i]))
                bm.faces.new((back_bot[i], back_bot[i + 1], front_bot[i + 1], front_bot[i]))
            bm.faces.new((front_bot[0], front_top[0], back_top[0], back_bot[0]))
            bm.faces.new((back_bot[-1], back_top[-1], front_top[-1], front_bot[-1]))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            apply_box_uv_bmesh(bm, scale=0.45)
            mesh = bpy.data.meshes.new(f"{name}_GableY_{side}_Mesh")
            bm.to_mesh(mesh)
            bm.free()
            obj = bpy.data.objects.new(f"{name}_GableY_{side}", mesh)
            bpy.context.collection.objects.link(obj)
            obj.data.materials.append(mat_wall)
            obj["keep_custom_uv"] = True

            by_out = wy + side * (thick * 0.5 + 0.03)
            peak_z = _roof_pz(0.0, v_g, base_z, height_z, "Y") - 0.08
            eave_z = _roof_pz((hx - 0.02) / (hx + 0.65), v_g, base_z, height_z, "Y") - 0.04
            add_box(f"{name}_TieBeamY_{side}", (hx * 1.94, 0.14, 0.18), (cx, by_out, base_z + 0.05), mat_timber)
            add_box(f"{name}_KingPostY_{side}", (0.16, 0.14, max(0.3, peak_z - base_z)), (cx, by_out, (peak_z + base_z) * 0.5), mat_timber)
            for s_sign in (-1, 1):
                add_beam_between(
                    f"{name}_BargeY_{side}_{s_sign}",
                    (cx, wy + side * 0.42, peak_z + 0.02),
                    (cx + s_sign * (hx + 0.45), wy + side * 0.42, eave_z - 0.02),
                    0.12, 0.16, mat_dark,
                )


def add_curved_song_roof(
    name, width_x, length_y, height_z, base_z, center_xy, mat_tile, mat_dark, mat_wood,
    overhang=0.65, ridge_along="X", add_rafters=True, add_gables=True, mat_gable=None, is_thatch=False
):
    cx, cy = center_xy
    bm = bmesh.new()
    nx, ny = 10, 10
    hx = width_x * 0.5 + overhang
    hy = length_y * 0.5 + overhang
    thick = 0.16

    top_grid = [[None] * (ny + 1) for _ in range(nx + 1)]
    bot_grid = [[None] * (ny + 1) for _ in range(nx + 1)]

    for ix in range(nx + 1):
        u = -1.0 + 2.0 * (ix / nx)
        for iy in range(ny + 1):
            v = -1.0 + 2.0 * (iy / ny)
            px, py = u * hx, v * hy
            pz = _roof_pz(u, v, base_z, height_z, ridge_along)
            top_grid[ix][iy] = bm.verts.new((px, py, pz))
            bot_grid[ix][iy] = bm.verts.new((px, py, pz - thick))

    for ix in range(nx):
        for iy in range(ny):
            bm.faces.new((top_grid[ix][iy], top_grid[ix + 1][iy], top_grid[ix + 1][iy + 1], top_grid[ix][iy + 1]))
            bm.faces.new((bot_grid[ix][iy + 1], bot_grid[ix + 1][iy + 1], bot_grid[ix + 1][iy], bot_grid[ix][iy]))

    for ix in range(nx):
        bm.faces.new((top_grid[ix][0], bot_grid[ix][0], bot_grid[ix + 1][0], top_grid[ix + 1][0]))
        bm.faces.new((top_grid[ix + 1][ny], bot_grid[ix + 1][ny], bot_grid[ix][ny], top_grid[ix][ny]))
    for iy in range(ny):
        bm.faces.new((top_grid[0][iy + 1], bot_grid[0][iy + 1], bot_grid[0][iy], top_grid[0][iy]))
        bm.faces.new((top_grid[nx][iy], bot_grid[nx][iy], bot_grid[nx][iy + 1], top_grid[nx][iy + 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv_bmesh(bm, scale=0.68)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx, cy, 0.0)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_tile)
    obj["keep_custom_uv"] = True

    if add_gables and mat_gable is not None:
        _add_curved_gable_wall(name, cx, cy, width_x, length_y, height_z, base_z, mat_gable, mat_wood, mat_dark, ridge_along=ridge_along, is_thatch=is_thatch)

    if ridge_along == "X":
        ridge_z = base_z + height_z + 0.09
        add_box(f"{name}_Ridge", (hx * 1.98, 0.22, 0.22), (cx, cy, ridge_z), mat_dark)
        if is_thatch:
            # 茅草屋脊压风竹竿
            for rx in range(-int(hx), int(hx) + 1, 1):
                add_beam_between(f"{name}_Bind_{rx}", (cx + rx, cy - 0.55, ridge_z - 0.28), (cx + rx, cy + 0.55, ridge_z - 0.28), 0.06, 0.06, mat_wood)
        else:
            for s in (-1, 1):
                add_box(f"{name}_RidgeTip_{s}", (0.28, 0.26, 0.38), (cx + s * (hx * 0.96), cy, ridge_z + 0.16), mat_dark)
        if add_rafters:
            # 连续挑檐檩 + 斜出檐椽
            eave_y = length_y * 0.5 + overhang * 0.85
            eave_z = _roof_pz(0.0, eave_y / hy, base_z, height_z, "X") - 0.16
            top_y = length_y * 0.45
            top_z = _roof_pz(0.0, top_y / hy, base_z, height_z, "X") - 0.14
            for s in (-1, 1):
                add_box(f"{name}_EavePurlin_{s}", (hx * 1.92, 0.11, 0.11), (cx, cy + s * eave_y, eave_z), mat_wood)
            step = max(0.52, width_x / 12.0)
            x, idx = -width_x * 0.48, 0
            while x <= width_x * 0.48 + 0.05:
                for s in (-1, 1):
                    add_beam_between(
                        f"{name}_Raf_{s}_{idx}",
                        (cx + x, cy + s * top_y, top_z),
                        (cx + x, cy + s * (eave_y + 0.12), eave_z - 0.04),
                        0.065, 0.075, mat_wood,
                    )
                x += step
                idx += 1
    else:
        ridge_z = base_z + height_z + 0.09
        add_box(f"{name}_Ridge", (0.22, hy * 1.98, 0.22), (cx, cy, ridge_z), mat_dark)
        for s in (-1, 1):
            add_box(f"{name}_RidgeTipY_{s}", (0.26, 0.28, 0.38), (cx, cy + s * (hy * 0.96), ridge_z + 0.16), mat_dark)
        if add_rafters:
            eave_x = width_x * 0.5 + overhang * 0.85
            eave_z = _roof_pz(eave_x / hx, 0.0, base_z, height_z, "Y") - 0.16
            top_x = width_x * 0.45
            top_z = _roof_pz(top_x / hx, 0.0, base_z, height_z, "Y") - 0.14
            for s in (-1, 1):
                add_box(f"{name}_EavePurlinY_{s}", (0.11, hy * 1.92, 0.11), (cx + s * eave_x, cy, eave_z), mat_wood)
            step = max(0.55, length_y / 12.0)
            y, idx = -length_y * 0.48, 0
            while y <= length_y * 0.48 + 0.05:
                for s in (-1, 1):
                    add_beam_between(
                        f"{name}_RafY_{s}_{idx}",
                        (cx + s * top_x, cy + y, top_z),
                        (cx + s * (eave_x + 0.12), cy + y, eave_z - 0.04),
                        0.065, 0.075, mat_wood,
                    )
                y += step
                idx += 1
    return obj


def add_foliage_card(name, p_center, width, height, rot_euler, mat):
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v00 = bm.verts.new((-hw, 0.0, -hh))
    v10 = bm.verts.new((0.0, 0.14, -hh))
    v20 = bm.verts.new((hw, 0.0, -hh))
    v01 = bm.verts.new((-hw, 0.04, hh))
    v11 = bm.verts.new((0.0, 0.16, hh))
    v21 = bm.verts.new((hw, 0.04, hh))
    f1 = bm.faces.new((v00, v10, v11, v01))
    f2 = bm.faces.new((v10, v20, v21, v11))
    uv_layer = bm.loops.layers.uv.verify()
    uvs = {v00: (0.0, 0.0), v10: (0.5, 0.0), v20: (1.0, 0.0), v01: (0.0, 1.0), v11: (0.5, 1.0), v21: (1.0, 1.0)}
    for f in (f1, f2):
        for loop in f.loops:
            loop[uv_layer].uv = uvs[loop.vert]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = p_center
    obj.rotation_euler = rot_euler
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj["keep_custom_uv"] = True
    return obj


def add_lattice_window(prefix, cx, cy, cz, w, h, mat_frame, mat_paper=None, facing="Y"):
    """宋代直棂格栅窗（带完整四框、暖黄桑皮窗纸背衬、横竖格棂，支持正面与山墙侧面）"""
    if facing == "Y":
        add_box(f"{prefix}_FrameT", (w + 0.10, 0.16, 0.09), (cx, cy, cz + h * 0.5), mat_frame)
        add_box(f"{prefix}_FrameB", (w + 0.14, 0.18, 0.10), (cx, cy, cz - h * 0.5), mat_frame)
        add_box(f"{prefix}_FrameL", (0.09, 0.15, h), (cx - w * 0.5, cy, cz), mat_frame)
        add_box(f"{prefix}_FrameR", (0.09, 0.15, h), (cx + w * 0.5, cy, cz), mat_frame)
        if mat_paper is not None:
            add_box(f"{prefix}_Paper", (w - 0.06, 0.05, h - 0.06), (cx, cy - 0.03, cz), mat_paper)
        add_box(f"{prefix}_MidBar", (w - 0.06, 0.09, 0.055), (cx, cy + 0.01, cz), mat_frame)
        for k in range(-2, 3):
            add_box(f"{prefix}_Bar_{k}", (0.045, 0.10, h), (cx + k * (w * 0.18), cy + 0.02, cz), mat_frame)
    else:
        add_box(f"{prefix}_FrameT", (0.16, w + 0.10, 0.09), (cx, cy, cz + h * 0.5), mat_frame)
        add_box(f"{prefix}_FrameB", (0.18, w + 0.14, 0.10), (cx, cy, cz - h * 0.5), mat_frame)
        add_box(f"{prefix}_FrameL", (0.15, 0.09, h), (cx, cy - w * 0.5, cz), mat_frame)
        add_box(f"{prefix}_FrameR", (0.15, 0.09, h), (cx, cy + w * 0.5, cz), mat_frame)
        if mat_paper is not None:
            add_box(f"{prefix}_Paper", (0.05, w - 0.06, h - 0.06), (cx, cy, cz), mat_paper)
        add_box(f"{prefix}_MidBar", (0.09, w - 0.06, 0.055), (cx, cy, cz), mat_frame)
        for k in range(-2, 3):
            add_box(f"{prefix}_Bar_{k}", (0.10, 0.045, h), (cx, cy + k * (w * 0.18), cz), mat_frame)


def add_song_door(prefix, cx, cy, cz_base, w, h, mat_frame, mat_panel, mat_iron):
    """宋代双扇版门（门框、高门槛、门楣、中缝、穿带横枋、铺首铁环）"""
    cz = cz_base + h * 0.5
    add_box(f"{prefix}_Lintel", (w + 0.24, 0.22, 0.14), (cx, cy + 0.04, cz_base + h + 0.05), mat_frame)
    add_box(f"{prefix}_Thresh", (w + 0.20, 0.22, 0.12), (cx, cy + 0.04, cz_base + 0.06), mat_frame)
    for s in (-1, 1):
        add_box(f"{prefix}_Jamb_{s}", (0.11, 0.20, h), (cx + s * (w * 0.5 + 0.04), cy + 0.03, cz), mat_frame)
        leaf_x = cx + s * (w * 0.25 + 0.01)
        add_box(f"{prefix}_Leaf_{s}", (w * 0.47, 0.10, h - 0.08), (leaf_x, cy, cz), mat_panel)
        for bh in (0.35, 0.68):
            add_box(f"{prefix}_Batten_{s}_{bh}", (w * 0.45, 0.13, 0.06), (leaf_x, cy + 0.02, cz_base + h * bh), mat_frame)
        add_sphere(f"{prefix}_Knocker_{s}", (0.055, 0.04, 0.055), (cx + s * 0.16, cy + 0.09, cz_base + h * 0.52), mat_iron, segments=8, rings=6)


def add_building_timber_frame(prefix, w, d, h, z_base, cx, cy, mat_post, mat_beam, mat_stone):
    """为房屋四面补全宋代木柱、柱础石、地袱、腰枋与檐枋，告别素白盒子外墙"""
    hx, hy = w * 0.5, d * 0.5
    zc = z_base + h * 0.5
    xs = [-hx, -hx * 0.34, hx * 0.34, hx]
    ys = [-hy, 0.0, hy]
    for xi, x in enumerate(xs):
        for yi, y in enumerate(ys):
            if 0 < xi < 3 and yi == 1:
                continue
            px, py = cx + x, cy + y
            add_cyl(f"{prefix}_Post_{xi}_{yi}", 0.105, h, (px, py, zc), mat_post, vertices=8)
            add_cyl(f"{prefix}_Plinth_{xi}_{yi}", 0.16, 0.14, (px, py, z_base + 0.07), mat_stone, vertices=10, radius_top=0.13)
    for y_side in (-hy, hy):
        add_box(f"{prefix}_EaveBeamY_{y_side}", (w + 0.16, 0.15, 0.16), (cx, cy + y_side, z_base + h - 0.08), mat_beam)
        add_box(f"{prefix}_WaistY_{y_side}", (w + 0.12, 0.12, 0.10), (cx, cy + y_side, z_base + 0.85), mat_beam)
        add_box(f"{prefix}_SillY_{y_side}", (w + 0.14, 0.14, 0.12), (cx, cy + y_side, z_base + 0.06), mat_beam)
    for x_side in (-hx, hx):
        add_box(f"{prefix}_EaveBeamX_{x_side}", (0.15, d + 0.16, 0.16), (cx + x_side, cy, z_base + h - 0.08), mat_beam)
        add_box(f"{prefix}_WaistX_{x_side}", (0.12, d + 0.12, 0.10), (cx + x_side, cy, z_base + 0.85), mat_beam)
        add_box(f"{prefix}_SillX_{x_side}", (0.14, d + 0.14, 0.12), (cx + x_side, cy, z_base + 0.06), mat_beam)


def add_song_awning(prefix, cx, cy_front, cz_top, width, depth, mat_cloth, mat_bamboo):
    """《清明上河图》标志性临街斜撑竹编遮阳棚（含下衬竹骨椽子、斜撑杆与前垂布幔）"""
    add_box(f"{prefix}_Canopy", (width, depth, 0.06), (cx, cy_front + depth * 0.45, cz_top - 0.18), mat_cloth, (-0.34, 0.0, 0.0))
    add_box(f"{prefix}_Valance", (width, 0.04, 0.18), (cx, cy_front + depth * 0.90, cz_top - 0.48), mat_cloth)
    for rx in (-width * 0.42, 0.0, width * 0.42):
        add_beam_between(f"{prefix}_Rib_{rx}", (cx + rx, cy_front, cz_top - 0.04), (cx + rx, cy_front + depth * 0.90, cz_top - 0.36), 0.045, 0.045, mat_bamboo)
    for side in (-1, 1):
        add_beam_between(
            f"{prefix}_Strut_{side}",
            (cx + side * (width * 0.44), cy_front, cz_top - 1.05),
            (cx + side * (width * 0.44), cy_front + depth * 0.88, cz_top - 0.36),
            0.065, 0.065, mat_bamboo,
        )


def finalize_and_export(filename, preserve_pivots=False):
    bpy.ops.object.select_all(action="SELECT")
    if preserve_pivots:
        for obj in list(bpy.context.scene.objects):
            if obj.type == "MESH":
                apply_box_uv_object(obj, scale=0.8)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    else:
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        for obj in list(bpy.context.scene.objects):
            if obj.type == "MESH":
                apply_box_uv_object(obj, scale=0.45)

    bpy.context.view_layer.update()
    min_b = [float("inf"), float("inf"), float("inf")]
    max_b = [float("-inf"), float("-inf"), float("-inf")]
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            wc = obj.matrix_world @ Vector(corner)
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
        export_apply=not preserve_pivots,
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
# 一、核心界画地标建筑、虹桥、城门与商铺
# =====================================================================
def build_hongqiao():
    reset_scene()
    P = palette()

    def h_arch(x):
        return 3.2 * 0.5 * (1.0 + math.cos(math.pi * x / 16.0))

    bm = bmesh.new()
    segs, half_w, deck_thick = 64, 3.20, 0.24
    top_l, top_r, bot_l, bot_r = [], [], [], []
    for i in range(segs + 1):
        x = -16.0 + 32.0 * (i / segs)
        zt = h_arch(x)
        zb = zt - deck_thick
        top_l.append(bm.verts.new((x, half_w, zt)))
        top_r.append(bm.verts.new((x, -half_w, zt)))
        bot_l.append(bm.verts.new((x, half_w, zb)))
        bot_r.append(bm.verts.new((x, -half_w, zb)))
    for i in range(segs):
        bm.faces.new((top_r[i], top_r[i + 1], top_l[i + 1], top_l[i]))
        bm.faces.new((bot_l[i], bot_l[i + 1], bot_r[i + 1], bot_r[i]))
        bm.faces.new((top_l[i], top_l[i + 1], bot_l[i + 1], bot_l[i]))
        bm.faces.new((bot_r[i], bot_r[i + 1], top_r[i + 1], top_r[i]))
    bm.faces.new((top_l[0], bot_l[0], bot_r[0], top_r[0]))
    bm.faces.new((top_r[-1], bot_r[-1], bot_l[-1], top_l[-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv_bmesh(bm, scale=0.45)
    mesh = bpy.data.meshes.new("HongqiaoDeck")
    bm.to_mesh(mesh)
    bm.free()
    deck = bpy.data.objects.new("HongqiaoDeck", mesh)
    bpy.context.collection.objects.link(deck)
    deck.data.materials.append(P["timber_light"])
    deck["keep_custom_uv"] = True

    for i in range(1, 32):
        x = -16.0 + 32.0 * (i / 32.0)
        z = h_arch(x) + 0.012
        slope = math.atan2(h_arch(x + 0.05) - h_arch(x - 0.05), 0.1)
        add_box(f"Cleat_{i}", (0.16, 5.7, 0.03), (x, 0.0, z), P["timber"], (0.0, -slope, 0.0))

    rib_ys = [-2.6, -1.3, 0.0, 1.3, 2.6]
    # 拱肋、横梁、铁箍全部严格位于桥面底板 (h_arch(x) - 0.24) 之下，杜绝穿模
    arch_a_xs = [-15.6, -12.8, -9.6, -5.2, 0.0, 5.2, 9.6, 12.8, 15.6]
    arch_b_xs = [-15.2, -12.0, -8.4, -4.4, -1.6, 1.6, 4.4, 8.4, 12.0, 15.2]
    pts_a = [(x, h_arch(x) - 0.48) for x in arch_a_xs]
    pts_b = [(x, h_arch(x) - 0.62) for x in arch_b_xs]
    for ri, ry in enumerate(rib_ys):
        for si in range(len(pts_a) - 1):
            add_beam_between(f"ArchA_{ri}_{si}", (pts_a[si][0], ry, pts_a[si][1]), (pts_a[si + 1][0], ry, pts_a[si + 1][1]), 0.24, 0.26, P["timber_dark"])
        for si in range(len(pts_b) - 1):
            off = 0.28 if ri < 2 else -0.28
            add_beam_between(f"ArchB_{ri}_{si}", (pts_b[si][0], ry + off, pts_b[si][1]), (pts_b[si + 1][0], ry + off, pts_b[si + 1][1]), 0.20, 0.22, P["timber"])

    for px in [-12.0, -8.4, -4.4, 0.0, 4.4, 8.4, 12.0]:
        cz = h_arch(px) - 0.52
        add_box(f"CrossBeam_{px}", (0.26, 6.4, 0.24), (px, 0.0, cz), P["timber_dark"])
        for ry in [-2.6, 0.0, 2.6]:
            add_box(f"Clamp_{px}_{ry}", (0.30, 0.34, 0.30), (px, ry, cz), P["iron"])

    for sx in [-15.8, 15.8]:
        add_box(f"Abutment_{sx}", (1.4, 6.8, 1.9), (sx, 0.0, -0.95), P["stone"])

    num_posts = 17
    for side in (-1, 1):
        ry = side * 3.07
        for i in range(num_posts):
            x = -15.6 + 31.2 * (i / (num_posts - 1))
            bz = h_arch(x)
            is_lamp = i in (0, 4, 8, 12, 16)
            post_h = 1.28 if is_lamp else 1.08
            add_box(f"Post_{side}_{i}", (0.18, 0.18, post_h), (x, ry, bz + post_h * 0.5), P["red_lacquer" if is_lamp else "timber"])
            # 宋代望柱莲瓣柱头（方座托环 + 束腰仰覆莲瓣宝珠顶）
            add_box(f"PostNeck_{side}_{i}", (0.22, 0.22, 0.06), (x, ry, bz + post_h + 0.03), P["timber_dark"])
            add_sphere(f"Cap_{side}_{i}", (0.105, 0.105, 0.13), (x, ry, bz + post_h + 0.13), P["gold_trim" if is_lamp else "red_lacquer"])
            if is_lamp and i in (0, 8, 16):
                add_beam_between(f"LampBracket_{side}_{i}", (x, ry, bz + post_h - 0.04), (x, ry + side * 0.26, bz + post_h - 0.04), 0.06, 0.06, P["timber_dark"])
                add_cyl(f"Lantern_{side}_{i}", 0.18, 0.36, (x, ry + side * 0.26, bz + post_h - 0.24), P["lantern"], vertices=12)
            if i < num_posts - 1:
                nx = -15.6 + 31.2 * ((i + 1) / (num_posts - 1))
                nbz = h_arch(nx)
                add_beam_between(f"RailTop_{side}_{i}", (x, ry, bz + 0.94), (nx, ry, nbz + 0.94), 0.13, 0.11, P["red_lacquer"])
                add_beam_between(f"RailMid_{side}_{i}", (x, ry, bz + 0.50), (nx, ry, nbz + 0.50), 0.09, 0.08, P["timber"])
                add_beam_between(f"RailBot_{side}_{i}", (x, ry, bz + 0.14), (nx, ry, nbz + 0.14), 0.12, 0.10, P["timber_dark"])
                # 寻杖栏板立柱棂格 (每跨 3 根竖向木棂，不再只有三条空横杆)
                for b_sub in (0.25, 0.50, 0.75):
                    bx = x + (nx - x) * b_sub
                    bbz = h_arch(bx)
                    add_box(f"Baluster_{side}_{i}_{b_sub}", (0.065, 0.065, 0.78), (bx, ry, bbz + 0.54), P["timber"])
    return finalize_and_export("hongqiao_bridge.glb")


def build_sunyang_tavern():
    reset_scene()
    P = palette()
    add_box("Podium", (16.4, 11.4, 0.6), (0.0, 0.0, 0.3), P["stone"])
    add_box("StepsFront", (4.8, 1.5, 0.3), (0.0, 6.25, 0.15), P["stone"])
    add_box("StepsTop", (4.3, 0.85, 0.3), (0.0, 5.9, 0.45), P["stone"])
    add_box("WallG", (14.4, 9.2, 3.85), (0.0, -0.4, 2.525), P["plaster"])
    add_building_timber_frame("SunG", 14.4, 9.2, 3.85, 0.60, 0.0, -0.4, P["red_lacquer"], P["timber_dark"], P["stone"])
    for x in [-7.2, -3.6, 0.0, 3.6, 7.2]:
        for y in [-5.0, 4.2, 5.2]:
            if y == 5.2 and abs(x) < 1.0:
                continue
            add_cyl(f"ColG_{x}_{y}", 0.18, 3.8, (x, y, 2.5), P["red_lacquer"], vertices=12)
            add_box(f"ColBase_{x}_{y}", (0.46, 0.46, 0.18), (x, y, 0.69), P["stone"])
            add_box(f"EaveBracketG_{x}_{y}", (0.36, 0.36, 0.24), (x, y, 4.28), P["timber_dark"])
    add_song_door("TavernDoor", 0.0, 4.22, 0.60, 3.1, 3.0, P["timber_dark"], P["timber"], P["iron"])
    for sx in [-5.4, -2.2, 2.2, 5.4]:
        add_lattice_window(f"WinG_{sx}", sx, 4.24, 2.6, 1.8, 1.8, P["timber_dark"], P["window_paper"])
    for sy in [-2.2, 1.4]:
        add_lattice_window(f"WinG_L_{sy}", -7.24, sy, 2.6, 1.6, 1.6, P["timber_dark"], P["window_paper"], facing="X")
        add_lattice_window(f"WinG_R_{sy}", 7.24, sy, 2.6, 1.6, 1.6, P["timber_dark"], P["window_paper"], facing="X")
    add_curved_song_roof("EaveG", 15.6, 10.6, 1.25, 4.35, (0.0, 0.1), P["tile"], P["tile_dark"], P["timber"], overhang=0.75, ridge_along="X", add_gables=True, mat_gable=P["plaster"])

    add_box("WallF2", (13.4, 8.4, 3.6), (0.0, -0.3, 6.7), P["plaster"])
    add_building_timber_frame("SunF2", 13.4, 8.4, 3.6, 4.9, 0.0, -0.3, P["red_lacquer"], P["timber_dark"], P["stone"])
    for x in [-6.7, -3.3, 0.0, 3.3, 6.7]:
        add_cyl(f"ColF2_{x}", 0.16, 3.5, (x, 4.1, 6.65), P["red_lacquer"], vertices=12)
        add_box(f"EaveBracket2_{x}", (0.32, 0.32, 0.22), (x, 4.1, 8.28), P["timber_dark"])
    add_box("BalconyRailF", (14.6, 0.14, 0.92), (0.0, 4.85, 5.36), P["red_lacquer"])
    for bx in range(-6, 7):
        add_box(f"BalPostF_{bx}", (0.08, 0.10, 0.92), (bx * 1.1, 4.85, 5.36), P["timber_dark"])
    add_box("BalconyRailL", (0.14, 9.6, 0.92), (-7.3, 0.0, 5.36), P["red_lacquer"])
    add_box("BalconyRailR", (0.14, 9.6, 0.92), (7.3, 0.0, 5.36), P["red_lacquer"])
    for sx in [-4.8, -1.6, 1.6, 4.8]:
        add_lattice_window(f"WinF2_{sx}", sx, 3.94, 6.7, 1.8, 1.9, P["timber_dark"], P["window_paper"])
    add_curved_song_roof("RoofF2", 14.0, 9.2, 2.9, 8.4, (0.0, -0.2), P["tile"], P["tile_dark"], P["timber"], overhang=1.05, ridge_along="X", add_gables=True, mat_gable=P["plaster"])
    for sx in [-7.6, 7.6]:
        add_box(f"Chiwen_{sx}", (0.48, 0.48, 0.78), (sx, -0.2, 11.65), P["gold_trim"])

    # 《清明上河图》标志性扎彩绑竹式「彩楼欢门」（密织花格木棂 + 彩绸流苏）
    for side in (-1, 1):
        px = side * 2.5
        add_cyl(f"HuanPillar_{side}", 0.16, 7.1, (px, 5.9, 3.55), P["red_lacquer"], vertices=12)
        add_cyl(f"HuanBrace_{side}", 0.11, 6.1, (px + side * 0.85, 5.9, 3.05), P["bamboo"], vertices=10)
        add_box(f"HuanBase_{side}", (0.52, 0.52, 0.25), (px, 5.9, 0.125), P["stone"])
        add_beam_between(f"HuanTie_{side}", (px, 5.9, 4.4), (px + side * 1.1, 5.9, 5.6), 0.09, 0.09, P["bamboo"])
        add_beam_between(f"HuanCross_{side}", (px, 5.9, 3.4), (px + side * 0.85, 5.9, 4.6), 0.06, 0.06, P["bamboo"])
        add_box(f"HuanRibbon_{side}", (0.38, 0.18, 1.25), (px + side * 0.4, 6.08, 4.8), P["cloth_red"])
    add_box("HuanHeader", (7.6, 0.58, 0.92), (0.0, 5.9, 5.65), P["red_lacquer"])
    add_box("HuanUpperTier", (5.6, 0.46, 0.75), (0.0, 5.9, 7.1), P["red_lacquer"])
    for hx in (-2.0, -1.0, 0.0, 1.0, 2.0):
        add_box(f"HuanLattice_{hx}", (0.12, 0.30, 0.75), (hx, 5.9, 6.45), P["bamboo"])
    add_box("HuanPlaque", (3.6, 0.25, 1.05), (0.0, 6.22, 5.85), P["timber_dark"])
    add_box("HuanPlaqueTrim", (3.8, 0.20, 1.20), (0.0, 6.18, 5.85), P["gold_trim"])
    add_curved_song_roof("HuanRoof", 5.8, 1.4, 1.05, 7.45, (0.0, 5.9), P["tile"], P["tile_dark"], P["timber"], overhang=0.4, ridge_along="X", add_rafters=False, add_gables=True, mat_gable=P["red_lacquer"])

    for lx in [-5.8, -2.6, 2.6, 5.8]:
        add_cyl(f"LanternG_{lx}", 0.22, 0.46, (lx, 5.25, 3.7), P["lantern"], vertices=12)
        add_cyl(f"LanternF2_{lx}", 0.20, 0.42, (lx, 4.95, 7.7), P["lantern"], vertices=12)
        # 垂吊铁杆：按实时曲檐公式精确止于瓦面内部 (-0.08m 处)，既不悬空亦不刺穿屋顶
        z_rod_g_top = _roof_pz(lx / 8.55, (5.25 - 0.1) / 6.05, 4.35, 1.25, "X") - 0.08
        z_rod_f2_top = _roof_pz(lx / 8.05, (4.95 + 0.2) / 5.65, 8.4, 2.9, "X") - 0.08
        add_cyl(f"LanternRodG_{lx}", 0.03, z_rod_g_top - 3.70, (lx, 5.25, (3.70 + z_rod_g_top) * 0.5), P["iron"], vertices=6)
        add_cyl(f"LanternRodF2_{lx}", 0.03, z_rod_f2_top - 7.70, (lx, 4.95, (7.70 + z_rod_f2_top) * 0.5), P["iron"], vertices=6)
    # 酒旗竹竿：下端斜撑入前檐口/柱头，上端斜挑出檐外
    add_beam_between("FlagPole", (5.2, 5.1, 4.2), (5.2, 6.9, 8.3), 0.11, 0.11, P["bamboo"])
    add_box("WineFlag", (0.06, 0.95, 2.1), (5.2, 7.1, 7.2), P["cloth_red"])
    # 横向竹横担：自竹竿贯穿酒旗上沿，使酒旗实打实悬挂于竿上
    add_beam_between("WineFlagBar", (5.2, 6.75, 8.15), (5.2, 7.65, 8.15), 0.07, 0.07, P["bamboo"])
    for jx in [-5.2, -4.4]:
        add_cyl(f"WineVat_{jx}", 0.36, 0.72, (jx, 5.7, 0.36), P["ceramic"], vertices=12, radius_top=0.28)
    return finalize_and_export("sunyang_tavern.glb")


def build_city_gate():
    reset_scene()
    P = palette()
    add_box("WallSouth", (10.0, 10.4, 8.4), (0.0, -8.8, 4.2), P["brick"])
    add_box("WallNorth", (10.0, 10.4, 8.4), (0.0, 8.8, 4.2), P["brick"])
    add_box("PlinthS", (10.5, 10.4, 0.7), (0.0, -8.8, 0.35), P["stone"])
    add_box("PlinthN", (10.5, 10.4, 0.7), (0.0, 8.8, 0.35), P["stone"])
    add_box("GateTopDeck", (10.0, 7.4, 2.2), (0.0, 0.0, 7.3), P["brick"])

    spring_z, arch_r, arch_segs = 2.8, 3.6, 14
    for i in range(arch_segs):
        am = math.pi * ((i + 0.5) / arch_segs)
        py = arch_r * math.cos(am)
        pz = spring_z + arch_r * math.sin(am)
        outer_h = max(0.65, 6.55 - pz)
        add_box(f"Voussoir_{i}", (10.1, 0.92, 0.58), (0.0, py, pz + 0.25), P["stone"], (am - math.pi * 0.5, 0.0, 0.0))
        if outer_h > 0.65:
            add_box(f"Spandrel_{i}", (10.0, 0.92, outer_h), (0.0, py, pz + outer_h * 0.5 + 0.2), P["brick"])

    for side in (-1, 1):
        dy = side * 3.45
        # 实心深色木背板（门扇骨架）+ 6 块竖向厚木门板（板缝 0.03 露出深色背板凹槽）
        add_box(f"OpenDoor_{side}", (3.2, 0.14, 4.4), (0.0, dy, 2.2), P["timber_dark"])
        n_planks, groove = 6, 0.03
        plank_w = (3.2 - groove * (n_planks - 1)) / n_planks
        for pi in range(n_planks):
            pxx = -1.6 + plank_w * 0.5 + pi * (plank_w + groove)
            add_box(f"DoorPlank_{side}_{pi}", (plank_w, 0.26, 4.4), (pxx, dy, 2.2), P["red_lacquer"])
        # 内凹厚木门框（上槛 + 下槛 + 两侧门颊，嵌入砖壁）
        add_box(f"DoorFrameTop_{side}", (3.68, 0.30, 0.26), (0.0, side * 3.56, 4.53), P["timber_dark"])
        add_box(f"DoorFrameBot_{side}", (3.68, 0.30, 0.14), (0.0, side * 3.56, 0.07), P["timber_dark"])
        for jx in (-1.72, 1.72):
            add_box(f"DoorJamb_{side}_{jx}", (0.24, 0.30, 4.6), (jx, side * 3.56, 2.3), P["timber_dark"])
        # 门枕石（门轴石墩）
        add_box(f"DoorPivotStone_{side}", (0.34, 0.30, 0.52), (-1.65, side * 3.36, 0.26), P["stone"])
        # 四道重型黑铁门带 + 门轴铁箍 + 5 列 x 4 行鎏金门钉（内外两面均凸出）
        for bz in (0.75, 1.85, 2.95, 3.95):
            add_box(f"DoorBand_{side}_{bz}", (3.2, 0.30, 0.16), (0.0, dy, bz), P["iron"])
            add_box(f"DoorHinge_{side}_{bz}", (0.22, 0.34, 0.30), (-1.55, dy, bz), P["iron"])
            for bx in (-1.2, -0.6, 0.0, 0.6, 1.2):
                add_sphere(f"DoorNailIn_{side}_{bz}_{bx}", (0.075, 0.075, 0.075), (bx, side * 3.30, bz), P["gold_trim"], segments=8, rings=6)
                add_sphere(f"DoorNailOut_{side}_{bz}_{bx}", (0.075, 0.075, 0.075), (bx, side * 3.60, bz), P["gold_trim"], segments=8, rings=6)
        # 铺首衔环（青铜兽面背板 + 衔环鼻钮 + 黑铁门环，位于门道内侧可见面）
        ky = side * 3.28
        add_sphere(f"KnockerPlate_{side}", (0.15, 0.05, 0.16), (0.0, ky, 2.05), P["gold_trim"], segments=12, rings=8)
        add_sphere(f"KnockerBoss_{side}", (0.07, 0.07, 0.07), (0.0, ky - side * 0.05, 2.08), P["gold_trim"], segments=8, rings=6)
        ring_y = ky - side * 0.065
        for k in range(6):
            a0 = (k / 6.0) * math.pi * 2.0
            a1 = ((k + 1) / 6.0) * math.pi * 2.0
            add_beam_between(
                f"KnockerRing_{side}_{k}",
                (math.cos(a0) * 0.10, ring_y, 2.00 + math.sin(a0) * 0.10),
                (math.cos(a1) * 0.10, ring_y, 2.00 + math.sin(a1) * 0.10),
                0.028, 0.028, P["iron"],
            )

    for y in range(-13, 14, 2):
        add_box(f"CrenelE_{y}", (0.55, 1.1, 1.0), (4.72, float(y), 8.9), P["brick"])
        add_box(f"CrenelW_{y}", (0.55, 1.1, 1.0), (-4.72, float(y), 8.9), P["brick"])

    add_box("TowerCore1", (6.2, 13.0, 3.2), (0.0, 0.0, 10.0), P["plaster"])
    for y in [-6.2, -3.1, 0.0, 3.1, 6.2]:
        for x in [-3.1, 3.1]:
            add_cyl(f"TowerCol_{x}_{y}", 0.17, 3.2, (x, y, 10.0), P["red_lacquer"], vertices=10)
    for wy in [-4.5, -1.5, 1.5, 4.5]:
        add_lattice_window(f"TowerWinE_{wy}", 3.12, wy, 10.0, 1.4, 1.5, P["timber_dark"], P["window_paper"], facing="X")
        add_lattice_window(f"TowerWinW_{wy}", -3.12, wy, 10.0, 1.4, 1.5, P["timber_dark"], P["window_paper"], facing="X")
    add_curved_song_roof("TowerRoof1", 7.4, 14.4, 1.45, 11.5, (0.0, 0.0), P["tile"], P["tile_dark"], P["timber"], overhang=0.8, ridge_along="Y", add_gables=True, mat_gable=P["plaster"])
    add_box("TowerCore2", (4.6, 10.2, 2.4), (0.0, 0.0, 13.4), P["red_lacquer"])
    add_curved_song_roof("TowerRoof2", 5.8, 11.6, 2.15, 14.5, (0.0, 0.0), P["tile"], P["tile_dark"], P["timber"], overhang=0.85, ridge_along="Y", add_gables=True, mat_gable=P["plaster"])
    for sy in [-3.8, 3.8]:
        add_cyl(f"GateLanternE_{sy}", 0.22, 0.45, (5.2, sy, 4.8), P["lantern"], vertices=10)
        add_cyl(f"GateLanternW_{sy}", 0.22, 0.45, (-5.2, sy, 4.8), P["lantern"], vertices=10)
        # L 形铁木壁挂挑臂：铁脚板 + 水平挑臂插入砖墙 + 垂吊铁杆连接灯笼，杜绝灯笼悬空
        for sgn, tag in ((1.0, "E"), (-1.0, "W")):
            add_box(f"GateBracketPlate{tag}_{sy}", (0.08, 0.24, 0.32), (sgn * 4.98, sy, 5.15), P["iron"])
            add_beam_between(f"GateBracketArm{tag}_{sy}", (sgn * 4.95, sy, 5.15), (sgn * 5.2, sy, 5.15), 0.07, 0.07, P["timber_dark"])
            add_cyl(f"GateBracketRod{tag}_{sy}", 0.03, 0.36, (sgn * 5.2, sy, 4.98), P["iron"], vertices=6)
    return finalize_and_export("city_gate.glb")


def build_city_wall_segment():
    reset_scene()
    P = palette()
    add_box("WallBody", (10.0, 16.0, 8.4), (0.0, 0.0, 4.2), P["brick"])
    add_box("BasePlinth", (10.5, 16.0, 0.8), (0.0, 0.0, 0.4), P["stone"])
    for y in range(-7, 8, 2):
        add_box(f"CrenelE_{y}", (0.55, 1.1, 1.0), (4.72, float(y), 8.9), P["brick"])
        add_box(f"CrenelW_{y}", (0.55, 1.1, 1.0), (-4.72, float(y), 8.9), P["brick"])
    return finalize_and_export("city_wall_segment.glb")


def build_song_shop_house():
    reset_scene()
    P = palette()
    add_box("Plinth", (10.4, 8.2, 0.4), (0.0, 0.0, 0.2), P["stone"])
    add_box("BodyG", (9.8, 7.2, 3.25), (0.0, -0.2, 2.025), P["plaster"])
    add_building_timber_frame("ShopG", 9.8, 7.2, 3.25, 0.40, 0.0, -0.2, P["timber"], P["timber_dark"], P["stone"])
    for x in [-4.8, -1.6, 1.6, 4.8]:
        add_cyl(f"Col_{x}", 0.14, 3.2, (x, 3.6, 2.0), P["timber"], vertices=10)
    add_box("Counter", (6.2, 0.75, 0.9), (0.0, 3.35, 0.85), P["timber_light"])
    add_song_door("ShopDoor", 0.0, 3.42, 0.40, 2.4, 2.45, P["timber_dark"], P["timber"], P["iron"])
    add_lattice_window("WinG_L", -3.2, 3.45, 2.0, 1.4, 1.4, P["timber_dark"], P["window_paper"])
    add_lattice_window("WinG_R", 3.2, 3.45, 2.0, 1.4, 1.4, P["timber_dark"], P["window_paper"])
    add_lattice_window("WinG_SideW", -4.92, -0.2, 2.0, 1.4, 1.3, P["timber_dark"], P["window_paper"], facing="X")
    add_lattice_window("WinG_SideE", 4.92, -0.2, 2.0, 1.4, 1.3, P["timber_dark"], P["window_paper"], facing="X")
    add_song_awning("Awning", 0.0, 3.6, 3.15, 7.6, 1.5, P["cloth_white"], P["bamboo"])
    add_curved_song_roof("EaveG", 10.4, 8.0, 0.85, 3.55, (0.0, 0.0), P["tile"], P["tile_dark"], P["timber"], overhang=0.6, ridge_along="X", add_gables=True, mat_gable=P["plaster"])

    add_box("BodyF2", (9.2, 6.6, 2.65), (0.0, -0.3, 5.225), P["plaster"])
    add_building_timber_frame("ShopF2", 9.2, 6.6, 2.65, 3.90, 0.0, -0.3, P["timber"], P["timber_dark"], P["stone"])
    for sx in [-2.6, 0.0, 2.6]:
        add_lattice_window(f"Win2_{sx}", sx, 3.05, 5.25, 1.6, 1.4, P["timber_dark"], P["window_paper"])
    add_curved_song_roof("RoofF2", 9.8, 7.0, 2.05, 6.45, (0.0, -0.3), P["tile"], P["tile_dark"], P["timber"], overhang=0.75, ridge_along="X", add_gables=True, mat_gable=P["plaster"])
    for lx in [-3.4, 3.4]:
        add_beam_between(f"ShopLanternArm_{lx}", (lx, 3.35, 3.35), (lx, 4.1, 3.35), 0.06, 0.06, P["timber_dark"])
        add_cyl(f"ShopLantern_{lx}", 0.18, 0.36, (lx, 4.1, 3.1), P["lantern"], vertices=10)
        # 灯笼顶 (z + 0.18) 至挑臂的垂吊铁杆
        add_cyl(f"ShopLanternRod_{lx}", 0.022, 0.09, (lx, 4.1, 3.315), P["iron"], vertices=6)
    return finalize_and_export("song_shop_house.glb")


def build_song_cottage_shop():
    reset_scene()
    P = palette()
    add_box("Plinth", (8.2, 6.4, 0.35), (0.0, 0.0, 0.175), P["stone"])
    add_box("Body", (7.6, 5.6, 3.05), (0.0, -0.1, 1.875), P["plaster"])
    add_building_timber_frame("CotShop", 7.6, 5.6, 3.05, 0.35, 0.0, -0.1, P["timber"], P["timber_dark"], P["stone"])
    for x in [-3.7, -1.2, 1.2, 3.7]:
        add_cyl(f"Col_{x}", 0.12, 3.0, (x, 2.8, 1.85), P["timber"], vertices=8)
    add_song_door("CotShopDoor", 0.0, 2.72, 0.35, 2.0, 2.35, P["timber_dark"], P["timber"], P["iron"])
    for sx in [-2.4, 2.4]:
        add_lattice_window(f"Win_{sx}", sx, 2.72, 1.95, 1.3, 1.2, P["timber"], P["window_paper"])
    add_lattice_window("Win_SideW", -3.82, -0.1, 1.95, 1.3, 1.1, P["timber"], P["window_paper"], facing="X")
    add_lattice_window("Win_SideE", 3.82, -0.1, 1.95, 1.3, 1.1, P["timber"], P["window_paper"], facing="X")
    add_song_awning("ShopAwning", 0.0, 2.9, 2.95, 5.4, 1.35, P["cloth_ochre"], P["bamboo"])
    add_curved_song_roof("Roof", 8.0, 6.0, 1.95, 3.35, (0.0, -0.1), P["tile"], P["tile_dark"], P["timber"], overhang=0.65, ridge_along="X", add_gables=True, mat_gable=P["plaster"])
    add_beam_between("CotLanternArm", (2.2, 2.7, 3.05), (2.2, 3.3, 3.05), 0.05, 0.05, P["timber_dark"])
    add_cyl("Lantern", 0.16, 0.34, (2.2, 3.3, 2.8), P["lantern"], vertices=10)
    # 灯笼顶 (z + 0.18) 至挑臂的垂吊铁杆
    add_cyl("CotLanternRod", 0.02, 0.10, (2.2, 3.3, 3.01), P["iron"], vertices=6)
    add_cyl("Jar", 0.22, 0.48, (-2.9, 3.4, 0.24), P["ceramic"], vertices=10, radius_top=0.16)
    add_cyl("JarSmall", 0.16, 0.36, (-2.4, 3.45, 0.18), P["ceramic"], vertices=10, radius_top=0.11)
    return finalize_and_export("song_cottage_shop.glb")


def build_thatched_cottage():
    reset_scene()
    P = palette()
    add_box("BaseEarth", (7.4, 5.6, 0.25), (0.0, 0.0, 0.125), P["earth"])
    add_box("Walls", (6.8, 5.0, 2.68), (0.0, 0.0, 1.59), P["plaster"])
    # 四面补全农舍木立柱、地袱、腰枋与檐枋 + 山墙密封实心墙体，彻底堵死山墙三角形空洞
    add_building_timber_frame("CotF", 6.8, 5.0, 2.68, 0.25, 0.0, 0.0, P["timber"], P["timber_dark"], P["stone"])
    add_song_door("CotDoor", 0.0, 2.52, 0.25, 1.45, 2.05, P["timber_dark"], P["timber"], P["iron"])
    add_lattice_window("WinL", -2.0, 2.53, 1.68, 1.15, 0.95, P["timber_dark"], P["window_paper"])
    add_lattice_window("WinR", 2.0, 2.53, 1.68, 1.15, 0.95, P["timber_dark"], P["window_paper"])
    add_lattice_window("WinBack", 0.0, -2.53, 1.68, 1.25, 0.95, P["timber_dark"], P["window_paper"])
    add_lattice_window("WinSideW", -3.42, 0.0, 1.68, 1.15, 0.95, P["timber_dark"], P["window_paper"], facing="X")
    add_lattice_window("WinSideE", 3.42, 0.0, 1.68, 1.15, 0.95, P["timber_dark"], P["window_paper"], facing="X")
    add_curved_song_roof("ThatchRoof", 7.4, 5.6, 2.2, 2.8, (0.0, 0.0), P["thatch"], P["timber_dark"], P["timber"], overhang=0.75, ridge_along="X", add_gables=True, mat_gable=P["plaster"], is_thatch=True)
    # 细密竹编篱笆（带竖向竹桩与上下横竹竿）
    for side_x in (-2.1, 2.1):
        for rail_z in (0.35, 0.85):
            add_box(f"PorchRail_{side_x}_{rail_z}", (2.2, 0.08, 0.07), (side_x, 3.18, rail_z), P["bamboo"])
        for px in range(-2, 3):
            add_cyl(f"PorchPicket_{side_x}_{px}", 0.035, 0.92, (side_x + px * 0.48, 3.18, 0.46), P["timber"], vertices=6)
    # 门侧石磨/农家陶罐点缀
    add_cyl("PorchJar", 0.20, 0.42, (-1.15, 2.82, 0.46), P["ceramic"], vertices=10, radius_top=0.14)
    return finalize_and_export("thatched_cottage.glb")


# =====================================================================
# 二、汴河漕船与渡船
# =====================================================================
def build_canal_cargo_boat():
    reset_scene()
    P = palette()
    bm = bmesh.new()
    prof = [(-8.0, 0.6, 0.9), (-5.5, 1.55, 0.45), (0.0, 1.80, 0.3), (5.5, 1.50, 0.45), (8.0, 0.50, 1.05)]
    rings = []
    for y, hw, bz in prof:
        rings.append((bm.verts.new((-hw * 0.72, y, bz)), bm.verts.new((hw * 0.72, y, bz)), bm.verts.new((hw, y, bz + 1.15)), bm.verts.new((-hw, y, bz + 1.15))))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((a[k], a[nk], b[nk], b[k]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv_bmesh(bm, scale=0.45)
    mesh = bpy.data.meshes.new("Hull")
    bm.to_mesh(mesh)
    bm.free()
    hull = bpy.data.objects.new("Hull", mesh)
    bpy.context.collection.objects.link(hull)
    hull.data.materials.append(P["timber"])
    hull["keep_custom_uv"] = True

    add_box("BoatDeck", (2.6, 12.2, 0.08), (0.0, 0.0, 1.12), P["timber_light"])
    add_cyl("CabinAwning", 1.35, 6.2, (0.0, -1.2, 1.65), P["bamboo"], vertices=14, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    for ry in [-4.0, -2.5, -1.0, 0.5, 1.8]:
        add_cyl(f"Rib_{ry}", 1.38, 0.12, (0.0, ry, 1.65), P["timber_dark"], vertices=14, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    add_box("CabinFront", (2.3, 0.16, 1.3), (0.0, 1.9, 1.8), P["timber_dark"])
    add_lattice_window("CabinWin", 0.0, 1.96, 1.9, 0.9, 0.7, P["timber"], P["window_paper"])
    for si, sx in enumerate((-0.7, 0.0, 0.7)):
        add_sphere(f"CargoSack_{si}", (0.36, 0.65, 0.28), (sx, 3.4, 1.38), P["cloth_white"], segments=10, rings=8)
    add_cyl("Mast", 0.13, 6.6, (0.0, 2.8, 4.1), P["timber_light"], vertices=10)
    add_cyl("Yard", 0.07, 4.2, (0.0, 2.8, 6.2), P["bamboo"], vertices=8, rot_euler=(0.0, math.pi * 0.5, 0.0))
    add_box("SailFolded", (3.6, 0.25, 0.55), (0.0, 2.85, 5.95), P["cloth_white"])
    add_box("Rudder", (0.14, 1.6, 1.2), (0.0, -8.3, 1.1), P["timber_dark"])
    add_beam_between("LongOar", (1.65, -2.8, 1.45), (2.25, -6.4, 0.65), 0.08, 0.08, P["timber_light"])
    return finalize_and_export("canal_cargo_boat.glb")


def build_canal_bridge_boat():
    reset_scene()
    P = palette()
    bm = bmesh.new()
    prof = [(-7.2, 0.55, 0.85), (-4.8, 1.45, 0.35), (0.0, 1.72, 0.2), (4.8, 1.40, 0.35), (7.4, 0.45, 0.95)]
    rings = []
    for y, hw, bz in prof:
        rings.append((bm.verts.new((-hw * 0.7, y, bz)), bm.verts.new((hw * 0.7, y, bz)), bm.verts.new((hw, y, bz + 1.05)), bm.verts.new((-hw, y, bz + 1.05))))
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            nk = (k + 1) % 4
            bm.faces.new((a[k], a[nk], b[nk], b[k]))
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bm.faces.new((rings[-1][0], rings[-1][1], rings[-1][2], rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv_bmesh(bm, scale=0.45)
    mesh = bpy.data.meshes.new("BridgeBoatHull")
    bm.to_mesh(mesh)
    bm.free()
    hull = bpy.data.objects.new("BridgeBoatHull", mesh)
    bpy.context.collection.objects.link(hull)
    hull.data.materials.append(P["timber"])
    hull["keep_custom_uv"] = True

    add_box("BridgeBoatDeck", (2.3, 11.4, 0.08), (0.0, 0.0, 1.02), P["timber_light"])
    add_cyl("Cabin", 1.12, 4.6, (0.0, -1.6, 1.38), P["bamboo"], vertices=14, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    for ry in [-3.6, -2.2, -0.8, 0.6]:
        add_cyl(f"Rib_{ry}", 1.15, 0.10, (0.0, ry, 1.38), P["timber_dark"], vertices=14, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    add_box("CabinDoorFrame", (1.8, 0.14, 1.1), (0.0, 0.68, 1.45), P["timber_dark"])
    add_lattice_window("CabinFrontWin", 0.0, 0.74, 1.55, 0.85, 0.55, P["timber"], P["window_paper"])
    add_beam_between("LoweredMast", (0.0, 2.0, 1.30), (0.0, -3.6, 2.48), 0.19, 0.19, P["timber_light"])
    add_box("FoldedSail", (0.34, 3.6, 0.30), (0.0, -0.8, 2.02), P["cloth_white"], (-0.20, 0.0, 0.0))
    add_beam_between("BoatPole1", (-1.1, 4.8, 1.32), (-1.4, 7.6, 2.15), 0.08, 0.08, P["bamboo"])
    add_beam_between("BoatPole2", (1.1, 4.2, 1.32), (1.3, 7.2, 2.05), 0.08, 0.08, P["bamboo"])
    add_box("BridgeBoatRudder", (0.12, 1.4, 1.0), (0.0, -7.4, 1.0), P["timber_dark"])
    return finalize_and_export("canal_bridge_boat.glb")


def build_canal_small_boat():
    reset_scene()
    P = palette()
    create_organic_tube("SmallHull", [
        (0.0, -3.8, 0.72, 0.20, 0.24),
        (0.0, -2.2, 0.42, 0.68, 0.34),
        (0.0, 0.0, 0.34, 0.80, 0.36),
        (0.0, 2.2, 0.42, 0.68, 0.34),
        (0.0, 3.8, 0.75, 0.18, 0.24),
    ], P["timber"], n_ring=10, subsurf=1)
    add_cyl("Awning", 0.78, 2.6, (0.0, -0.3, 0.95), P["timber_dark"], vertices=12, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    return finalize_and_export("canal_small_boat.glb")


# =====================================================================
# 三、有机曲面雕刻动物（彻底告别积木动物）
# =====================================================================
def build_ox_cart():
    reset_scene()
    P = palette()
    # 太平车箱与12辐条大木轮
    add_box("CartBed", (1.6, 2.5, 0.18), (0.0, -0.9, 0.92), P["timber"])
    add_cyl("CartCanopy", 0.82, 2.4, (0.0, -0.9, 1.6), P["bamboo"], vertices=14, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    for side in (-1, 1):
        wx = side * 0.95
        add_cyl(f"WheelRim_{side}", 0.72, 0.12, (wx, -0.9, 0.72), P["timber_dark"], vertices=20, rot_euler=(0.0, math.pi * 0.5, 0.0))
        add_cyl(f"WheelHub_{side}", 0.18, 0.22, (wx, -0.9, 0.72), P["iron"], vertices=10, rot_euler=(0.0, math.pi * 0.5, 0.0))
        for sp in range(6):
            ang = sp * (math.pi / 6.0)
            add_box(f"Spoke_{side}_{sp}", (0.05, 0.06, 1.38), (wx, -0.9, 0.72), P["timber"], (ang, 0.0, 0.0))
        add_beam_between(f"Shaft_{side}", (side * 0.55, 0.3, 0.85), (side * 0.42, 2.05, 1.05), 0.08, 0.08, P["timber"])

    # 有机曲面黄牛 (躯干+肩峰+垂颈+头颅+弯角+关节腿+尾)
    create_organic_tube("OxTorso", [
        (0.0, 0.95, 1.05, 0.28, 0.34),
        (0.0, 1.45, 1.12, 0.44, 0.48),
        (0.0, 2.05, 1.18, 0.42, 0.50),
        (0.0, 2.55, 1.24, 0.34, 0.44),
        (0.0, 2.95, 1.28, 0.22, 0.26),
        (0.0, 3.25, 1.18, 0.15, 0.17),
    ], P["ox_coat"], n_ring=12, subsurf=1)
    # 弯牛角与牛耳
    for sx in (-1, 1):
        create_organic_tube(f"OxHorn_{sx}", [
            (sx * 0.14, 2.95, 1.44, 0.045, 0.045),
            (sx * 0.30, 3.00, 1.56, 0.035, 0.035),
            (sx * 0.34, 3.12, 1.72, 0.015, 0.015),
        ], P["cloth_white"], n_ring=8, subsurf=1)
        add_sphere(f"OxEar_{sx}", (0.11, 0.06, 0.04), (sx * 0.23, 2.86, 1.36), P["ox_coat"])
        add_sphere(f"OxEye_{sx}", (0.03, 0.03, 0.03), (sx * 0.16, 3.06, 1.32), P["charcoal"])
    # 四条带膝/跗关节与深色分趾牛蹄的解剖四肢
    for lx in (-0.25, 0.25):
        for ly in (1.12, 2.42):
            is_front = ly > 1.8
            knee_y = ly + (0.04 if is_front else -0.06)
            create_organic_tube(f"OxLeg_{lx}_{ly}", [
                (lx, ly, 0.90, 0.125, 0.135),
                (lx, knee_y, 0.52, 0.082, 0.088),
                (lx, ly, 0.24, 0.068, 0.072),
                (lx, ly + 0.02, 0.07, 0.072, 0.076),
            ], P["ox_coat"], n_ring=8, subsurf=1)
            add_cyl(f"OxHoof_{lx}_{ly}", 0.078, 0.07, (lx, ly + 0.02, 0.035), P["charcoal"], vertices=8)
    # 木质牛轭与挽绳、货车竹蓬栏杆与粮袋
    add_box("OxYoke", (0.76, 0.12, 0.12), (0.0, 2.52, 1.54), P["timber_dark"])
    for sx in (-1, 1):
        add_beam_between(f"YokeRope_{sx}", (sx * 0.34, 2.50, 1.50), (sx * 0.42, 2.05, 1.05), 0.035, 0.035, P["bamboo"])
    for side in (-1, 1):
        add_box(f"CartRail_{side}", (0.06, 2.52, 0.42), (side * 0.78, -0.9, 1.18), P["timber_dark"])
    for si, sy in enumerate((-1.4, -0.7, 0.0)):
        add_sphere(f"CartSack_{si}", (0.36, 0.38, 0.22), (0.0, sy, 1.16), P["cloth_white"], segments=10, rings=6)
    create_organic_tube("OxTail", [
        (0.0, 0.96, 1.18, 0.035, 0.035),
        (0.0, 0.78, 0.90, 0.03, 0.03),
        (0.0, 0.74, 0.56, 0.04, 0.04),
    ], P["timber_dark"], n_ring=8, subsurf=1)
    return finalize_and_export("ox_cart.glb")


def build_camel_figure():
    reset_scene()
    P = palette()
    create_organic_tube("CamelBody", [
        (0.0, -0.95, 1.25, 0.24, 0.28),
        (0.0, -0.45, 1.36, 0.40, 0.42),
        (0.0, 0.0, 1.34, 0.42, 0.42),
        (0.0, 0.48, 1.38, 0.38, 0.42),
        (0.0, 0.88, 1.28, 0.24, 0.30),
    ], P["camel_coat"], n_ring=12, subsurf=1)
    for hy in (-0.38, 0.36):
        create_organic_tube(f"Hump_{hy}", [
            (0.0, hy, 1.62, 0.25, 0.30),
            (0.0, hy, 1.98, 0.18, 0.22),
            (0.0, hy, 2.22, 0.08, 0.10),
        ], P["camel_coat"], n_ring=10, subsurf=1)
    # 优雅 S 形曲颈、颈鬃毛与骆驼头、皮笼头与铜铃
    create_organic_tube("CamelNeckHead", [
        (0.0, 0.78, 1.32, 0.20, 0.24),
        (0.0, 1.05, 1.18, 0.15, 0.17),
        (0.0, 1.32, 1.56, 0.13, 0.15),
        (0.0, 1.42, 2.08, 0.12, 0.14),
        (0.0, 1.68, 2.18, 0.12, 0.13),
        (0.0, 1.92, 2.06, 0.08, 0.09),
    ], P["camel_coat"], n_ring=10, subsurf=1)
    add_box("CamelHalter", (0.26, 0.34, 0.045), (0.0, 1.72, 2.10), P["timber_dark"], (0.35, 0.0, 0.0))
    add_sphere("CamelBell", (0.055, 0.055, 0.075), (0.0, 1.38, 1.72), P["gold_trim"], segments=8, rings=6)
    for sx in (-1, 1):
        add_sphere(f"Eye_{sx}", (0.025, 0.025, 0.025), (sx * 0.11, 1.64, 2.20), P["charcoal"])
        add_sphere(f"Ear_{sx}", (0.04, 0.04, 0.06), (sx * 0.10, 1.46, 2.26), P["camel_coat"])
    for lx in (-0.23, 0.23):
        for ly in (-0.64, 0.62):
            is_front = ly > 0.0
            knee_y = ly + (0.04 if is_front else -0.06)
            create_organic_tube(f"CamelLeg_{lx}_{ly}", [
                (lx, ly, 1.14, 0.11, 0.13),
                (lx, knee_y, 0.62, 0.068, 0.074),
                (lx, ly, 0.25, 0.058, 0.062),
                (lx, ly + 0.03, 0.06, 0.085, 0.095),
            ], P["camel_coat"], n_ring=8, subsurf=1)
            add_cyl(f"CamelPad_{lx}_{ly}", 0.092, 0.05, (lx, ly + 0.03, 0.025), P["timber_dark"], vertices=10)
    add_box("CamelPadBlanket", (0.86, 1.05, 0.08), (0.0, 0.0, 1.72), P["cloth_indigo"])
    for side in (-1, 1):
        add_box(f"Pack_{side}", (0.34, 0.92, 0.54), (side * 0.52, 0.0, 1.52), P["cloth_red"])
        add_box(f"PackTrim_{side}", (0.36, 0.94, 0.08), (side * 0.52, 0.0, 1.65), P["cloth_ochre"])
        add_box(f"PackStrap_{side}", (0.37, 0.10, 0.56), (side * 0.52, 0.0, 1.52), P["timber_dark"])
    return finalize_and_export("camel_figure.glb")


def build_donkey_charcoal():
    """《清明上河图》卷首运炭毛驴（关节弯曲四肢 + 深蹄 + 短鬃 + 缰绳 + 竹编炭筐）"""
    reset_scene()
    P = palette()
    create_organic_tube("DonkeyBody", [
        (0.0, -0.68, 0.88, 0.18, 0.22),
        (0.0, -0.25, 0.94, 0.25, 0.28),
        (0.0, 0.22, 0.93, 0.24, 0.28),
        (0.0, 0.58, 0.98, 0.20, 0.24),
        (0.0, 0.78, 1.24, 0.12, 0.14),
        (0.0, 0.96, 1.30, 0.11, 0.13),
        (0.0, 1.15, 1.18, 0.07, 0.08),
    ], P["donkey_coat"], n_ring=10, subsurf=1)
    create_organic_tube("DonkeyMane", [
        (0.0, 0.56, 1.18, 0.04, 0.06),
        (0.0, 0.76, 1.36, 0.04, 0.06),
        (0.0, 0.92, 1.40, 0.03, 0.05),
    ], P["charcoal"], n_ring=6, subsurf=1)
    add_box("DonkeyHalter", (0.18, 0.22, 0.035), (0.0, 1.04, 1.24), P["timber_dark"], (0.35, 0.0, 0.0))
    add_box("DonkeyBlanket", (0.52, 0.62, 0.07), (0.0, -0.02, 1.18), P["cloth_indigo"])
    for sx in (-1, 1):
        create_organic_tube(f"Ear_{sx}", [
            (sx * 0.07, 0.86, 1.38, 0.035, 0.03),
            (sx * 0.11, 0.84, 1.60, 0.025, 0.02),
            (sx * 0.12, 0.82, 1.66, 0.01, 0.01),
        ], P["donkey_coat"], n_ring=6, subsurf=1)
        add_sphere(f"Eye_{sx}", (0.02, 0.02, 0.02), (sx * 0.095, 0.98, 1.32), P["charcoal"])
        add_cyl(f"Basket_{sx}", 0.24, 0.42, (sx * 0.34, -0.04, 0.96), P["bamboo"], vertices=10, radius_top=0.28)
        for ci in range(4):
            add_sphere(f"Coal_{sx}_{ci}", (0.08, 0.08, 0.07), (sx * 0.34 + (ci % 2 - 0.5) * 0.12, -0.04 + (ci // 2 - 0.5) * 0.12, 1.18), P["charcoal"])
    for lx in (-0.16, 0.16):
        for ly in (-0.48, 0.46):
            is_front = ly > 0.0
            knee_y = ly + (0.03 if is_front else -0.045)
            create_organic_tube(f"Leg_{lx}_{ly}", [
                (lx, ly, 0.78, 0.075, 0.085),
                (lx, knee_y, 0.44, 0.048, 0.052),
                (lx, ly, 0.18, 0.042, 0.045),
                (lx, ly + 0.015, 0.05, 0.048, 0.052),
            ], P["donkey_coat"], n_ring=8, subsurf=1)
            add_cyl(f"DonkeyHoof_{lx}_{ly}", 0.052, 0.05, (lx, ly + 0.015, 0.025), P["charcoal"], vertices=8)
    create_organic_tube("Tail", [(0.0, -0.68, 0.94, 0.025, 0.025), (0.0, -0.82, 0.62, 0.02, 0.02)], P["timber_dark"], n_ring=6, subsurf=1)
    return finalize_and_export("donkey_charcoal.glb")


def build_horse_official():
    """《清明上河图》虹桥武官枣红骏马（肌肉躯干 + 关节四肢/深蹄 + 流动鬃毛 + 笼头缰绳 + 高桥鞍/障泥/铁蹬）"""
    reset_scene()
    P = palette()
    create_organic_tube("HorseBody", [
        (0.0, -0.94, 1.20, 0.25, 0.30),
        (0.0, -0.35, 1.24, 0.34, 0.38),
        (0.0, 0.28, 1.23, 0.33, 0.36),
        (0.0, 0.74, 1.29, 0.28, 0.34),
        (0.0, 0.98, 1.66, 0.15, 0.19),
        (0.0, 1.18, 1.86, 0.135, 0.165),
        (0.0, 1.44, 1.65, 0.075, 0.095),
    ], P["horse_coat"], n_ring=12, subsurf=1)
    # 沿颈脊起伏的深色鬃毛与鼻梁笼头缰绳
    create_organic_tube("HorseMane", [
        (0.0, 0.72, 1.62, 0.04, 0.08),
        (0.0, 0.94, 1.82, 0.045, 0.09),
        (0.0, 1.14, 1.98, 0.035, 0.07),
    ], P["timber_dark"], n_ring=8, subsurf=1)
    add_box("BridleNose", (0.20, 0.22, 0.035), (0.0, 1.32, 1.74), P["timber_dark"], (0.65, 0.0, 0.0))
    add_box("BridleCheek", (0.24, 0.38, 0.032), (0.0, 1.22, 1.80), P["timber_dark"], (0.45, 0.0, 0.0))
    for sx in (-1, 1):
        add_beam_between(f"Rein_{sx}", (sx * 0.12, 1.32, 1.70), (sx * 0.24, 0.42, 1.62), 0.024, 0.024, P["timber_dark"])
        create_organic_tube(f"Ear_{sx}", [(sx * 0.07, 1.08, 1.96, 0.028, 0.025), (sx * 0.08, 1.10, 2.11, 0.012, 0.012)], P["horse_coat"], n_ring=6, subsurf=1)
        add_sphere(f"Eye_{sx}", (0.022, 0.022, 0.022), (sx * 0.105, 1.20, 1.88), P["charcoal"])
    for lx in (-0.21, 0.21):
        for ly in (-0.68, 0.64):
            is_front = ly > 0.0
            knee_y = ly + (0.04 if is_front else -0.07)
            create_organic_tube(f"Leg_{lx}_{ly}", [
                (lx, ly, 1.04, 0.105, 0.115),
                (lx, knee_y, 0.56, 0.062, 0.068),
                (lx, ly, 0.24, 0.048, 0.052),
                (lx, ly + 0.03, 0.06, 0.058, 0.062),
            ], P["horse_coat"], n_ring=8, subsurf=1)
            add_cyl(f"HorseHoof_{lx}_{ly}", 0.064, 0.06, (lx, ly + 0.03, 0.03), P["charcoal"], vertices=10)
    # 宋代高桥木鞍、绘纹障泥、胸带红缨与铁马镫
    add_box("SaddleCloth", (0.68, 0.82, 0.08), (0.0, 0.02, 1.56), P["cloth_blue"])
    add_box("SaddleSeat", (0.52, 0.56, 0.14), (0.0, 0.02, 1.63), P["cloth_red"])
    add_box("SaddlePommel", (0.50, 0.12, 0.22), (0.0, 0.28, 1.72), P["timber_dark"], (-0.22, 0.0, 0.0))
    add_box("SaddleCantle", (0.52, 0.12, 0.24), (0.0, -0.24, 1.74), P["timber_dark"], (0.25, 0.0, 0.0))
    for sx in (-1, 1):
        add_box(f"Flap_{sx}", (0.06, 0.62, 0.42), (sx * 0.34, 0.02, 1.32), P["cloth_red"])
        add_beam_between(f"StirrupStrap_{sx}", (sx * 0.34, 0.04, 1.48), (sx * 0.36, 0.04, 0.96), 0.03, 0.03, P["timber_dark"])
        add_box(f"StirrupIron_{sx}", (0.06, 0.12, 0.12), (sx * 0.36, 0.04, 0.92), P["iron"])
    add_box("BreastStrap", (0.54, 0.42, 0.06), (0.0, 0.78, 1.34), P["timber_dark"], (0.35, 0.0, 0.0))
    add_sphere("Tassel", (0.09, 0.09, 0.14), (0.0, 0.98, 1.24), P["cloth_red"])
    create_organic_tube("HorseTail", [(0.0, -0.94, 1.26, 0.05, 0.05), (0.0, -1.24, 0.88, 0.07, 0.07), (0.0, -1.32, 0.45, 0.04, 0.04)], P["timber_dark"], n_ring=8, subsurf=1)
    return finalize_and_export("horse_official.glb")


# =====================================================================
# 四、花轿、摊位、牌楼、水井、篱笆与全真 3D 立体树叶古树
# =====================================================================
def build_sedan_chair():
    reset_scene()
    P = palette()
    add_box("CabinFloor", (1.08, 1.18, 0.10), (0.0, 0.0, 0.44), P["timber_dark"])
    add_box("Frame", (1.16, 1.26, 0.14), (0.0, 0.0, 0.42), P["red_lacquer"])
    for sx in (-0.52, 0.52):
        for sy in (-0.55, 0.55):
            add_cyl(f"SedanCol_{sx}_{sy}", 0.055, 1.45, (sx, sy, 1.15), P["red_lacquer"], vertices=8)
            add_cyl(f"Leg_{sx}_{sy}", 0.045, 0.42, (sx, sy, 0.21), P["timber_dark"], vertices=6)
    add_box("CabinBack", (1.02, 0.10, 1.38), (0.0, -0.54, 1.15), P["cloth_blue"])
    for sx in (-0.52, 0.52):
        add_box(f"CabinSide_{sx}", (0.08, 1.06, 1.38), (sx, 0.0, 1.15), P["cloth_blue"])
        add_lattice_window(f"SedanWin_{sx}", sx + (0.02 if sx > 0 else -0.02), 0.0, 1.30, 0.58, 0.60, P["timber_dark"], P["window_paper"], facing="X")
    # 对开垂帘轿幔
    for sx in (-0.28, 0.28):
        add_box(f"SedanCurtain_{sx}", (0.42, 0.06, 1.28), (sx, 0.54, 1.16), P["cloth_red"])
    add_box("SedanValance", (1.04, 0.08, 0.22), (0.0, 0.56, 1.76), P["gold_trim"])
    add_curved_song_roof("SedanRoof", 1.15, 1.25, 0.42, 1.88, (0.0, 0.0), P["red_lacquer"], P["gold_trim"], P["timber"], overhang=0.14, ridge_along="X", add_rafters=False, add_gables=True, mat_gable=P["red_lacquer"])
    add_sphere("SedanFinial", (0.09, 0.09, 0.13), (0.0, 0.0, 2.42), P["gold_trim"], segments=10, rings=8)
    # 顶插真实 3D 清明垂柳枝叶
    bm_sprig = bmesh.new()
    for s_ang, s_tilt in ((0.4, 0.35), (2.5, 0.40), (-1.4, 0.30)):
        _append_3d_willow_tendril(bm_sprig, Vector((math.cos(s_ang) * 0.12, math.sin(s_ang) * 0.12, 2.38)), 0.48, Vector((math.cos(s_ang) * s_tilt, math.sin(s_ang) * s_tilt, 0.18)), int(abs(s_ang) * 100))
    _finalize_tree_canopy("SedanWillow", bm_sprig, P["willow_leaf"], Vector((0.0, 0.0, 2.35)), (0.12, 0.20, 0.07), (0.24, 0.36, 0.12), (0.38, 0.50, 0.18))
    for side in (-1, 1):
        add_cyl(f"Pole_{side}", 0.05, 4.4, (side * 0.65, 0.0, 0.92), P["timber"], vertices=8, rot_euler=(math.pi * 0.5, 0.0, 0.0))
    for py in (-1.45, 1.45):
        add_box(f"PoleCross_{py}", (1.36, 0.08, 0.06), (0.0, py, 0.92), P["timber_dark"])
    return finalize_and_export("sedan_chair.glb")


def build_market_stall():
    reset_scene()
    P = palette()
    add_box("TableTop", (2.8, 1.2, 0.10), (0.0, 0.0, 0.88), P["timber_light"])
    add_box("TableShelf", (2.4, 0.92, 0.06), (0.0, 0.0, 0.28), P["timber"])
    add_box("TableApronF", (2.6, 0.05, 0.52), (0.0, 0.58, 0.60), P["cloth_indigo"])
    for lx in [-1.2, 1.2]:
        for ly in [-0.48, 0.48]:
            add_cyl(f"Leg_{lx}_{ly}", 0.06, 0.86, (lx, ly, 0.43), P["timber"], vertices=6)
    add_cyl("UmbrellaPole", 0.06, 2.85, (0.0, -0.1, 1.425), P["bamboo"], vertices=8)
    add_cyl("UmbrellaCanopy", 1.95, 0.55, (0.0, -0.1, 2.75), P["cloth_ochre"], vertices=14, radius_top=0.15)
    add_sphere("UmbrellaCap", (0.14, 0.14, 0.10), (0.0, -0.1, 3.04), P["timber_dark"], segments=10, rings=6)
    # 伞内八根放射状竹骨支撑
    for k in range(8):
        a = k * (math.pi / 4.0)
        add_beam_between(
            f"UmbrellaRib_{k}",
            (0.0, -0.1, 2.25),
            (math.cos(a) * 1.75, -0.1 + math.sin(a) * 1.75, 2.48),
            0.032, 0.032, P["bamboo"],
        )
    # 丰富摊面货品：陶瓷酒罐、竹编货筐与折叠绸缎匹料
    for i, px in enumerate([-0.95, -0.45]):
        add_cyl(f"Jar_{i}", 0.14, 0.34, (px, 0.12, 1.1), P["ceramic"], vertices=10, radius_top=0.09)
    add_cyl("GoodsBasket", 0.22, 0.18, (0.18, 0.08, 1.02), P["bamboo"], vertices=10, radius_top=0.26)
    for gi, (gx, gy) in enumerate(((0.12, 0.06), (0.24, 0.10), (0.18, 0.16))):
        add_sphere(f"GoodsItem_{gi}", (0.07, 0.07, 0.06), (gx, gy, 1.12), P["cloth_ochre"], segments=8, rings=6)
    for bi, mat_b in enumerate((P["cloth_blue"], P["cloth_red"], P["cloth_white"])):
        add_box(f"ClothBolt_{bi}", (0.44, 0.24, 0.09), (0.82, 0.06, 0.97 + bi * 0.09), mat_b)
    return finalize_and_export("market_stall.glb")


def build_archway_paifang():
    reset_scene()
    P = palette()
    for px in [-5.2, -2.9, 2.9, 5.2]:
        add_box(f"Base_{px}", (0.65, 0.65, 0.55), (px, 0.0, 0.275), P["stone"])
        h = 5.6 if abs(px) < 3.5 else 4.5
        add_cyl(f"Pillar_{px}", 0.18, h, (px, 0.0, h * 0.5 + 0.3), P["red_lacquer"], vertices=12)
    add_box("MainBeam", (6.2, 0.36, 0.48), (0.0, 0.0, 5.25), P["red_lacquer"])
    add_box("Plaque", (2.8, 0.22, 0.92), (0.0, 0.0, 5.85), P["timber_dark"])
    add_curved_song_roof("MainRoof", 6.2, 1.5, 1.15, 6.3, (0.0, 0.0), P["tile"], P["tile_dark"], P["timber"], overhang=0.45, ridge_along="X", add_rafters=False)
    for side in (-1, 1):
        add_box(f"SideBeam_{side}", (2.5, 0.28, 0.38), (side * 4.05, 0.0, 4.35), P["red_lacquer"])
        add_curved_song_roof(f"SideRoof_{side}", 2.6, 1.2, 0.8, 4.8, (side * 4.05, 0.0), P["tile"], P["tile_dark"], P["timber"], overhang=0.35, ridge_along="X", add_rafters=False)
        add_box(f"PaifangLanternArm_{side}", (0.06, 0.36, 0.06), (side * 2.5, 0.24, 5.26), P["timber_dark"])
        add_cyl(f"PaifangLanternRod_{side}", 0.018, 0.26, (side * 2.5, 0.4, 5.15), P["iron"], vertices=8)
        add_cyl(f"PaifangLanternCap_{side}", 0.16, 0.05, (side * 2.5, 0.4, 5.06), P["timber_dark"], vertices=10)
        add_cyl(f"PaifangLantern_{side}", 0.20, 0.42, (side * 2.5, 0.4, 4.85), P["lantern"], vertices=10)
    return finalize_and_export("archway_paifang.glb")


def _append_tapered_branch_bmesh(bm, pts, radii, n_ring=8, uv_scale=0.8):
    """在单一 BMesh 内追加一条带自然收细与连续树皮 UV 的分枝管道"""
    uv_layer = bm.loops.layers.uv.verify()
    rings = []
    v_acc = 0.0
    for idx, p in enumerate(pts):
        if idx == 0:
            tan = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tan = (pts[-1] - pts[-2]).normalized()
        else:
            tan = (pts[idx + 1] - pts[idx - 1]).normalized()
        if idx > 0:
            v_acc += (pts[idx] - pts[idx - 1]).length * uv_scale

        up = Vector((0, 0, 1)) if abs(tan.z) < 0.92 else Vector((0, 1, 0))
        side = tan.cross(up).normalized()
        ortho = side.cross(tan).normalized()
        r = radii[idx]
        ring = []
        for k in range(n_ring):
            ang = (k / n_ring) * math.pi * 2.0
            ring.append(bm.verts.new(p + side * (math.cos(ang) * r) + ortho * (math.sin(ang) * r)))
        rings.append((ring, v_acc))

    for i in range(len(rings) - 1):
        r0, v0 = rings[i]
        r1, v1 = rings[i + 1]
        for k in range(n_ring):
            nk = (k + 1) % n_ring
            f = bm.faces.new((r0[k], r0[nk], r1[nk], r1[k]))
            u0 = (k / n_ring) * 2.0
            u1 = ((k + 1) / n_ring) * 2.0
            f.loops[0][uv_layer].uv = (u0, v0)
            f.loops[1][uv_layer].uv = (u1, v0)
            f.loops[2][uv_layer].uv = (u1, v1)
            f.loops[3][uv_layer].uv = (u0, v1)


def _append_3d_leaf_blade(bm, origin, forward_dir, right_dir, length, width, arch=0.03):
    """添加一片真实 3D 立体拱形叶片（4 顶点 2 三角面，中脉微微拱起，绝非平面贴图卡）"""
    fwd = forward_dir.normalized()
    rgt = right_dir.normalized()
    up_n = rgt.cross(fwd).normalized()
    p_base = origin
    p_mid_l = origin + fwd * (length * 0.44) - rgt * (width * 0.50) + up_n * arch
    p_mid_r = origin + fwd * (length * 0.44) + rgt * (width * 0.50) + up_n * arch
    p_tip = origin + fwd * length - up_n * (arch * 0.65)
    v0 = bm.verts.new(p_base)
    v1 = bm.verts.new(p_mid_l)
    v2 = bm.verts.new(p_tip)
    v3 = bm.verts.new(p_mid_r)
    bm.faces.new((v0, v1, v3))
    bm.faces.new((v1, v2, v3))


def _append_3d_foliage_lobe(bm, center, rx, ry, rz, seed, subdivisions=1):
    """生成有机起伏的真实 3D 树冠叶团体积（细分二十面体 + 确定性噪波褶皱，绝无纸片边界）"""
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdivisions, radius=1.0)
    verts = ret["verts"]
    for i, v in enumerate(verts):
        p = v.co
        n_wob = 0.84 + 0.22 * math.sin(p.x * 3.7 + seed * 0.7) * math.cos(p.y * 4.1 - seed * 0.4) + 0.10 * math.sin(p.z * 5.3 + i)
        v.co = center + Vector((p.x * rx * n_wob, p.y * ry * n_wob, p.z * rz * n_wob))


def _append_3d_willow_tendril(bm, top_pos, length, sway_dir, seed):
    """生成一条真实 3D 下垂柳丝细枝 + 左右交替生长的立体 3D 弧形披针柳叶"""
    rng = seed & 0xFFFF
    s_dir = Vector((sway_dir.x, sway_dir.y, 0.0))
    if s_dir.length < 1e-4:
        s_dir = Vector((1.0, 0.0, 0.0))
    else:
        s_dir.normalize()
    ortho = Vector((-s_dir.y, s_dir.x, 0.0))

    segs = 6
    pts = []
    for k in range(segs + 1):
        t = k / segs
        out_arc = math.sin(t * math.pi * 0.85) * 0.20 + t * 0.14
        lat_w = math.sin(t * 4.5 + seed * 0.3) * 0.03
        pts.append(top_pos + s_dir * out_arc + ortho * lat_w - Vector((0.0, 0.0, t * length)))

    # 细长三棱立体柳条
    prev_ring = None
    for k, pt in enumerate(pts):
        r = 0.015 * (1.0 - 0.65 * (k / segs))
        ring = [
            bm.verts.new(pt + s_dir * r),
            bm.verts.new(pt - s_dir * (r * 0.6) + ortho * (r * 0.85)),
            bm.verts.new(pt - s_dir * (r * 0.6) - ortho * (r * 0.85)),
        ]
        if prev_ring is not None:
            for c in range(3):
                nc = (c + 1) % 3
                bm.faces.new((prev_ring[c], prev_ring[nc], ring[nc], ring[c]))
        prev_ring = ring

    # 沿柳丝左右交替长出真实 3D 立体窄长柳叶
    n_leaves = 7
    for li in range(n_leaves):
        t = 0.12 + 0.84 * (li / max(n_leaves - 1, 1))
        idx_f = t * segs
        i0 = min(segs - 1, int(idx_f))
        frac = idx_f - i0
        orig = pts[i0].lerp(pts[i0 + 1], frac)
        side = 1.0 if li % 2 == 0 else -1.0
        twist = ((li * 1.9 + rng * 0.17) % 1.0 - 0.5) * 0.7
        fwd = (s_dir * 0.24 + ortho * (side * 0.42) + Vector((0.0, 0.0, -0.88))).normalized()
        rgt = (ortho * (0.65 * math.cos(twist)) + s_dir * (0.65 * math.sin(twist))).normalized()
        _append_3d_leaf_blade(bm, orig, fwd, rgt, 0.24 + (li % 3) * 0.035, 0.072, arch=0.025)


def _finalize_tree_canopy(name, bm_canopy, mat_leaf, crown_center, inner_col=(0.11, 0.17, 0.06), outer_col=(0.24, 0.34, 0.11), tip_col=(0.38, 0.48, 0.17)):
    bmesh.ops.recalc_face_normals(bm_canopy, faces=bm_canopy.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm_canopy.to_mesh(mesh)
    bm_canopy.free()
    for p in mesh.polygons:
        p.use_smooth = True

    # 球形自定义法线 + 宋画层次矿物青绿顶点设色（冠心阴翳深绿 -> 中层草绿 -> 顶梢嫩黄绿）
    normals = []
    col_attr = mesh.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT")
    for i, v in enumerate(mesh.vertices):
        d = v.co - crown_center
        if d.length < 1e-4:
            normals.append(Vector((0.0, 0.0, 1.0)))
        else:
            normals.append((d.normalized() * 0.72 + Vector((0.0, 0.0, 0.28))).normalized())

        radial = min(1.0, d.length / 2.6)
        height_t = max(0.0, min(1.0, (v.co.z - (crown_center.z - 1.9)) / 3.6))
        shade = max(0.0, min(1.0, radial * 0.55 + height_t * 0.45))
        jitter = math.sin(v.co.x * 8.3 + v.co.y * 6.7 + v.co.z * 5.9) * 0.035
        if shade < 0.55:
            k = shade / 0.55
            c = [inner_col[j] * (1.0 - k) + outer_col[j] * k for j in range(3)]
        else:
            k = (shade - 0.55) / 0.45
            c = [outer_col[j] * (1.0 - k) + tip_col[j] * k for j in range(3)]
        col_attr.data[i].color = (
            max(0.02, min(1.0, c[0] + jitter)),
            max(0.02, min(1.0, c[1] + jitter * 0.8)),
            max(0.02, min(1.0, c[2] + jitter * 0.4)),
            1.0,
        )

    mesh.normals_split_custom_set_from_vertices(normals)
    if mat_leaf.use_nodes and mat_leaf.node_tree:
        nt = mat_leaf.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf is not None and not bsdf.inputs["Base Color"].is_linked:
            vc_node = nt.nodes.new(type="ShaderNodeVertexColor")
            vc_node.layer_name = "Color"
            nt.links.new(vc_node.outputs["Color"], bsdf.inputs["Base Color"])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_leaf)
    obj["keep_custom_uv"] = True
    return obj


def _finalize_bark_mesh(name, bm_bark, mat_bark):
    bmesh.ops.recalc_face_normals(bm_bark, faces=bm_bark.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm_bark.to_mesh(mesh)
    bm_bark.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_bark)
    obj["keep_custom_uv"] = True
    return obj


def _grow_fractal_branches(bm, p_start, dir_vec, length, r0, depth, max_depth, tips_out, seed):
    rng_state = seed & 0xFFFFFFFF

    def next_rand():
        nonlocal rng_state
        rng_state = (rng_state * 1664525 + 1013904223) & 0xFFFFFFFF
        return rng_state / 4294967296.0

    # 每段分枝 3 个弧形节点，自然弯曲不死板
    d = dir_vec.normalized()
    p0 = p_start
    bend = Vector(((next_rand() - 0.5) * 0.25, (next_rand() - 0.5) * 0.25, 0.12 if depth <= 1 else -0.04))
    p1 = p0 + (d * 0.5 + bend * 0.35).normalized() * (length * 0.5)
    p2 = p1 + (d * 0.5 + bend * 0.5).normalized() * (length * 0.5)
    r1 = r0 * 0.78
    r2 = r0 * 0.58
    _append_tapered_branch_bmesh(bm, [p0, p1, p2], [r0, r1, r2], n_ring=8 if depth <= 1 else 6, uv_scale=0.85)

    if depth >= 1:
        tips_out.append(p1)
        tips_out.append(p2)

    if depth >= max_depth:
        return

    n_children = 3 if depth == 0 else 2
    base_ang = next_rand() * math.pi * 2.0
    for c in range(n_children):
        ang = base_ang + (c / n_children) * math.pi * 2.0 + (next_rand() - 0.5) * 0.55
        spread = 0.52 + next_rand() * 0.28
        up_bias = 0.42 if depth <= 1 else 0.12
        child_dir = Vector((math.cos(ang) * spread, math.sin(ang) * spread, up_bias)) + d * 0.55
        _grow_fractal_branches(
            bm,
            p2,
            child_dir,
            length * (0.68 + next_rand() * 0.14),
            r2 * 0.88,
            depth + 1,
            max_depth,
            tips_out,
            seed + (c + 1) * 7919 + depth * 131,
        )


def build_song_willow_tree():
    """拟真北宋汴河古垂柳：板根抓地 + 4 级分形枝干 + 150+ 垂柳长丝条带 + 球形法线"""
    reset_scene()
    P = palette()
    bm_bark = bmesh.new()

    # 5 条隆起扎地的板根 (Root Flare)
    for k in range(5):
        ang = k * (math.pi * 2.0 / 5.0) + 0.2
        ca, sa = math.cos(ang), math.sin(ang)
        _append_tapered_branch_bmesh(
            bm_bark,
            [Vector((0.0, 0.0, 0.72)), Vector((ca * 0.34, sa * 0.34, 0.24)), Vector((ca * 0.62, sa * 0.62, -0.16))],
            [0.24, 0.17, 0.08],
            n_ring=7,
            uv_scale=1.0,
        )

    # 苍劲斜倚主干 (L0)
    trunk_pts = [
        Vector((0.0, 0.0, -0.10)),
        Vector((0.12, 0.05, 1.05)),
        Vector((0.32, 0.12, 2.20)),
        Vector((0.46, 0.18, 3.15)),
    ]
    _append_tapered_branch_bmesh(bm_bark, trunk_pts, [0.36, 0.30, 0.25, 0.20], n_ring=10, uv_scale=0.8)

    tips = []
    for bi, (dir_v, l, r, sd) in enumerate([
        (Vector((-0.85, -0.45, 0.68)), 1.32, 0.16, 101),
        (Vector((0.90, 0.42, 0.70)), 1.36, 0.16, 202),
        (Vector((-0.25, 0.92, 0.72)), 1.28, 0.15, 303),
        (Vector((0.38, -0.88, 0.66)), 1.30, 0.15, 404),
    ]):
        _grow_fractal_branches(bm_bark, trunk_pts[-1], dir_v, l, r, 1, 3, tips, sd)

    _finalize_bark_mesh("WillowBark", bm_bark, P["bark"])

    # 全真 3D 立体垂柳冠层：顶部有机起伏 3D 叶团体积 + 135 根立体 3D 下垂柳丝与约 950 片真实 3D 拱形柳叶（彻底告别平面贴图卡）
    bm_canopy = bmesh.new()
    crown_center = Vector((0.30, 0.12, 4.45))
    for idx, tip in enumerate(tips):
        _append_3d_foliage_lobe(bm_canopy, tip + Vector((0, 0, 0.24)), 0.72, 0.72, 0.56, idx * 17, subdivisions=2)
        for b in range(6):
            ba = idx * 0.9 + b * (math.pi * 2.0 / 6.0)
            fwd = Vector((math.cos(ba), math.sin(ba), 0.20 + (b % 3) * 0.22)).normalized()
            rgt = Vector((-math.sin(ba), math.cos(ba), 0.0)).normalized()
            _append_3d_leaf_blade(bm_canopy, tip + Vector((0.0, 0.0, 0.26)) + fwd * 0.48, fwd, rgt, 0.32, 0.13, arch=0.04)
        for k in range(3):
            ang = (idx * 1.15 + k * 2.09) % (math.pi * 2.0)
            r_off = 0.24 + (k % 2) * 0.22
            sway = Vector((math.cos(ang), math.sin(ang), 0.0))
            t_pos = tip + sway * r_off + Vector((0.0, 0.0, 0.22))
            t_len = 1.75 + ((idx + k) % 4) * 0.34
            _append_3d_willow_tendril(bm_canopy, t_pos, t_len, sway, idx * 31 + k)

    # 冠心体积叶团与周圈外垂长柳丝，包覆枝干与冠顶
    for k in range(18):
        ang = (k / 18.0) * math.pi * 2.0
        r = 0.45 + (k % 3) * 0.55
        z_off = 0.10 + (k % 4) * 0.36
        c_pos = crown_center + Vector((math.cos(ang) * r, math.sin(ang) * r, z_off))
        _append_3d_foliage_lobe(bm_canopy, c_pos, 0.82, 0.82, 0.64, 500 + k * 13, subdivisions=2)
        for b in range(6):
            ba = ang + (b - 2.5) * 0.52
            fwd = Vector((math.cos(ba), math.sin(ba), 0.22 + (b % 2) * 0.26)).normalized()
            rgt = Vector((-math.sin(ba), math.cos(ba), 0.0)).normalized()
            _append_3d_leaf_blade(bm_canopy, c_pos + fwd * 0.55, fwd, rgt, 0.34, 0.14, arch=0.04)
        if k % 2 == 0:
            sway = Vector((math.cos(ang), math.sin(ang), 0.0))
            _append_3d_willow_tendril(bm_canopy, c_pos - Vector((0, 0, 0.15)), 2.25 + (k % 3) * 0.35, sway, 900 + k)
    _append_3d_foliage_lobe(bm_canopy, crown_center + Vector((0, 0, 0.75)), 1.05, 1.05, 0.75, 777, subdivisions=2)

    _finalize_tree_canopy("WillowCanopy", bm_canopy, P["willow_leaf"], crown_center, (0.14, 0.22, 0.07), (0.28, 0.39, 0.13), (0.44, 0.55, 0.19))
    return finalize_and_export("song_willow_tree.glb")


def build_song_pine_tree():
    """全真 3D 北宋古槐：抓地板根 + 鹿角分形枝干 + 浓密 3D 立体叶团与 550+ 真实 3D 叶片（零贴图卡）"""
    reset_scene()
    P = palette()
    bm_bark = bmesh.new()

    for k in range(5):
        ang = k * (math.pi * 2.0 / 5.0) + 0.5
        ca, sa = math.cos(ang), math.sin(ang)
        _append_tapered_branch_bmesh(
            bm_bark,
            [Vector((0.0, 0.0, 0.70)), Vector((ca * 0.36, sa * 0.36, 0.20)), Vector((ca * 0.68, sa * 0.68, -0.16))],
            [0.25, 0.18, 0.08],
            n_ring=7,
            uv_scale=1.0,
        )

    trunk_pts = [
        Vector((0.0, 0.0, -0.10)),
        Vector((-0.08, 0.04, 1.20)),
        Vector((-0.14, 0.06, 2.35)),
        Vector((0.08, -0.02, 3.30)),
    ]
    _append_tapered_branch_bmesh(bm_bark, trunk_pts, [0.38, 0.31, 0.25, 0.20], n_ring=10, uv_scale=0.8)

    tips = []
    for dir_v, l, r, sd in [
        (Vector((-0.82, 0.45, 0.78)), 1.32, 0.16, 501),
        (Vector((0.86, -0.35, 0.80)), 1.36, 0.16, 602),
        (Vector((0.18, 0.90, 0.78)), 1.30, 0.15, 703),
        (Vector((-0.25, -0.82, 0.74)), 1.28, 0.15, 804),
    ]:
        _grow_fractal_branches(bm_bark, trunk_pts[-1], dir_v, l, r, 1, 3, tips, sd)

    _finalize_bark_mesh("PineBark", bm_bark, P["bark"])

    bm_canopy = bmesh.new()
    crown_center = Vector((0.0, 0.0, 5.05))
    for idx, tip in enumerate(tips):
        c_pos = tip + Vector((0.0, 0.0, 0.22))
        _append_3d_foliage_lobe(bm_canopy, c_pos, 0.85, 0.85, 0.62, idx * 23, subdivisions=2)
        for k in range(20):
            a = idx * 1.1 + k * (math.pi * 2.0 / 20.0)
            elev = -0.15 + (k % 3) * 0.38
            fwd = Vector((math.cos(a), math.sin(a), elev)).normalized()
            rgt = Vector((-math.sin(a), math.cos(a), 0.18)).normalized()
            _append_3d_leaf_blade(bm_canopy, c_pos + fwd * 0.56, fwd, rgt, 0.38, 0.18, arch=0.04)

    for k in range(20):
        ang = (k / 20.0) * math.pi * 2.0
        r = 0.52 + (k % 3) * 0.52
        z_off = -0.35 + (k % 4) * 0.38
        c_pos = crown_center + Vector((math.cos(ang) * r, math.sin(ang) * r, z_off))
        _append_3d_foliage_lobe(bm_canopy, c_pos, 0.96, 0.96, 0.68, 600 + k * 19, subdivisions=2)
        for b in range(9):
            ba = ang + (b - 4) * 0.45
            fwd = Vector((math.cos(ba), math.sin(ba), 0.35 + (b % 2) * 0.25)).normalized()
            rgt = Vector((-math.sin(ba), math.cos(ba), 0.0)).normalized()
            _append_3d_leaf_blade(bm_canopy, c_pos + fwd * 0.65, fwd, rgt, 0.40, 0.19, arch=0.045)
    _append_3d_foliage_lobe(bm_canopy, crown_center + Vector((0, 0, 0.82)), 1.18, 1.18, 0.82, 888, subdivisions=2)

    _finalize_tree_canopy("PineCanopy", bm_canopy, P["pine_leaf"], crown_center, (0.09, 0.16, 0.05), (0.19, 0.30, 0.10), (0.31, 0.43, 0.15))
    return finalize_and_export("song_pine_tree.glb")


def build_song_cypress_tree():
    """全真 3D 宋画苍劲古树：扭曲古干 + 4 枝浓密 3D 叶团 + 外围立体叶片与短垂枝（零贴图卡、零秃洞）"""
    reset_scene()
    P = palette()
    bm_bark = bmesh.new()

    for k in range(4):
        ang = k * (math.pi * 0.5) + 0.3
        ca, sa = math.cos(ang), math.sin(ang)
        _append_tapered_branch_bmesh(
            bm_bark,
            [Vector((0.0, 0.0, 0.65)), Vector((ca * 0.35, sa * 0.35, 0.18)), Vector((ca * 0.60, sa * 0.60, -0.15))],
            [0.24, 0.16, 0.07],
            n_ring=7,
            uv_scale=1.0,
        )

    trunk_pts = [
        Vector((0.0, 0.0, -0.10)),
        Vector((-0.24, 0.10, 1.45)),
        Vector((-0.36, -0.08, 2.75)),
        Vector((-0.14, -0.14, 3.65)),
    ]
    _append_tapered_branch_bmesh(bm_bark, trunk_pts, [0.36, 0.28, 0.22, 0.16], n_ring=10, uv_scale=0.85)

    tips = []
    for anchor, dir_v, l, r, sd in [
        (trunk_pts[-1], Vector((0.88, 0.35, 0.72)), 1.28, 0.14, 901),
        (trunk_pts[-1], Vector((-0.86, -0.42, 0.68)), 1.32, 0.14, 902),
        (trunk_pts[-1], Vector((0.20, -0.88, 0.76)), 1.25, 0.13, 903),
        (trunk_pts[-2], Vector((-0.32, 0.85, 0.78)), 1.34, 0.14, 904),
    ]:
        _grow_fractal_branches(bm_bark, anchor, dir_v, l, r, 1, 3, tips, sd)

    _finalize_bark_mesh("CypressBark", bm_bark, P["bark"])

    bm_canopy = bmesh.new()
    crown_center = Vector((-0.18, -0.08, 4.45))
    for idx, tip in enumerate(tips):
        c_pos = tip + Vector((0.0, 0.0, 0.20))
        _append_3d_foliage_lobe(bm_canopy, c_pos, 0.78, 0.78, 0.58, 120 + idx * 19, subdivisions=2)
        for k in range(14):
            a = idx * 0.9 + k * (math.pi * 2.0 / 14.0)
            fwd = Vector((math.cos(a), math.sin(a), 0.12 + (k % 3) * 0.25)).normalized()
            rgt = Vector((-math.sin(a), math.cos(a), 0.0)).normalized()
            _append_3d_leaf_blade(bm_canopy, c_pos + fwd * 0.52, fwd, rgt, 0.34, 0.14, arch=0.035)
        if idx % 2 == 0:
            ang_d = idx * 1.35
            _append_3d_willow_tendril(bm_canopy, c_pos, 1.35, Vector((math.cos(ang_d), math.sin(ang_d), 0.0)), 400 + idx)

    for k in range(16):
        ang = (k / 16.0) * math.pi * 2.0
        r = 0.45 + (k % 3) * 0.45
        z_off = -0.3 + (k % 4) * 0.38
        c_pos = crown_center + Vector((math.cos(ang) * r, math.sin(ang) * r, z_off))
        _append_3d_foliage_lobe(bm_canopy, c_pos, 0.88, 0.88, 0.62, 700 + k * 11, subdivisions=2)
        for b in range(8):
            ba = ang + (b - 3.5) * 0.48
            fwd = Vector((math.cos(ba), math.sin(ba), 0.20 + (b % 2) * 0.26)).normalized()
            rgt = Vector((-math.sin(ba), math.cos(ba), 0.0)).normalized()
            _append_3d_leaf_blade(bm_canopy, c_pos + fwd * 0.60, fwd, rgt, 0.36, 0.15, arch=0.04)
    _append_3d_foliage_lobe(bm_canopy, crown_center + Vector((0, 0, 0.75)), 1.05, 1.05, 0.74, 999, subdivisions=2)

    _finalize_tree_canopy("CypressCanopy", bm_canopy, P["willow_leaf"], crown_center, (0.12, 0.19, 0.06), (0.24, 0.35, 0.11), (0.37, 0.47, 0.17))
    return finalize_and_export("song_cypress_tree.glb")


def build_song_shrub_cluster():
    """全真 3D 郊野灌木与五瓣春花丛（14 团立体灌叶 + 140 片 3D 拱叶 + 24 朵春花，零贴图卡）"""
    reset_scene()
    P = palette()
    bm_bark = bmesh.new()
    tips = []
    for k in range(10):
        ang = k * (math.pi * 2.0 / 10.0) + 0.15
        ca, sa = math.cos(ang), math.sin(ang)
        r_out = 0.35 + (k % 3) * 0.16
        p1 = Vector((ca * r_out * 0.55, sa * r_out * 0.55, 0.30))
        p2 = Vector((ca * r_out, sa * r_out, 0.55 + (k % 3) * 0.13))
        _append_tapered_branch_bmesh(bm_bark, [Vector((0.0, 0.0, -0.05)), p1, p2], [0.045, 0.032, 0.018], n_ring=6, uv_scale=1.2)
        tips.append(p1)
        tips.append(p2)
    _finalize_bark_mesh("ShrubStems", bm_bark, P["bark"])

    bm_canopy = bmesh.new()
    for idx, tip in enumerate(tips):
        if idx % 2 == 1:
            _append_3d_foliage_lobe(bm_canopy, tip, 0.28, 0.28, 0.22, idx * 17, subdivisions=1)
        for j in range(7):
            ang = idx * 0.85 + j * (math.pi * 2.0 / 7.0)
            fwd = Vector((math.cos(ang), math.sin(ang), 0.28 + (j % 3) * 0.24)).normalized()
            rgt = Vector((-math.sin(ang), math.cos(ang), 0.0)).normalized()
            _append_3d_leaf_blade(bm_canopy, tip + fwd * 0.12, fwd, rgt, 0.24, 0.11, arch=0.03)
    _append_3d_foliage_lobe(bm_canopy, Vector((0.0, 0.0, 0.46)), 0.44, 0.44, 0.34, 333, subdivisions=1)
    _finalize_tree_canopy("ShrubLeaves", bm_canopy, P["pine_leaf"], Vector((0.0, 0.0, 0.45)), (0.10, 0.17, 0.05), (0.21, 0.32, 0.11), (0.34, 0.46, 0.16))

    # 24 朵立体五瓣春日野花 (鹅黄、素白、淡粉)
    blossom_mats = [P["cloth_ochre"], P["cloth_white"], P["cloth_red"]]
    for k in range(24):
        ang = k * 0.82
        rad = 0.25 + (k % 4) * 0.16
        bz = 0.36 + (k % 5) * 0.11
        bx, by = math.cos(ang) * rad, math.sin(ang) * rad
        add_sphere(f"Blossom_{k}", (0.055, 0.055, 0.032), (bx, by, bz), blossom_mats[k % 3], segments=8, rings=6)

    return finalize_and_export("song_shrub_cluster.glb")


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


# =====================================================================
# 五、千人千面精细分节人物生成器（13 名命名 NPC + 6 类市民）
# =====================================================================
def add_face_plate(face_mat, parent):
    """在头部前方 (+Y) 创建严格位于头颅表面外侧的弧形人脸曲面，确保正面法线朝外 (+Y) 清晰显示宋代工笔五官"""
    bm = bmesh.new()
    grid = [[None] * 3 for _ in range(3)]
    xs = [-0.086, 0.0, 0.086]
    zs = [0.044, 0.135, 0.226]
    for ix, x in enumerate(xs):
        for iz, z in enumerate(zs):
            curve_y = 0.125 - (x * x) * 2.5 - ((z - 0.135) ** 2) * 1.35
            grid[ix][iz] = bm.verts.new((x, curve_y, z))
    uv_layer = bm.loops.layers.uv.verify()
    for ix in range(2):
        for iz in range(2):
            # 显式正向绕序使法线朝向 +Y (Three.js -Z 正面朝前)
            f = bm.faces.new((grid[ix][iz], grid[ix][iz + 1], grid[ix + 1][iz + 1], grid[ix + 1][iz]))
            uv_map = {
                grid[ix][iz]: (ix * 0.5, 1.0 - iz * 0.5),
                grid[ix + 1][iz]: ((ix + 1) * 0.5, 1.0 - iz * 0.5),
                grid[ix + 1][iz + 1]: ((ix + 1) * 0.5, 1.0 - (iz + 1) * 0.5),
                grid[ix][iz + 1]: (ix * 0.5, 1.0 - (iz + 1) * 0.5),
            }
            for loop in f.loops:
                loop[uv_layer].uv = uv_map[loop.vert]
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y < 0.0:
            f.normal_flip()
    mesh = bpy.data.meshes.new("FacePlate_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("FacePlate", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(face_mat)
    obj["keep_custom_uv"] = True
    obj.parent = parent
    return obj


def _create_pleated_skirt(name, base_z, top_z, r_bot_x, r_bot_y, r_top_x, r_top_y, mat, parent):
    """构造带宋代衣褶纵向波纹的立体长袍/襦裙下摆"""
    bm = bmesh.new()
    levels = 4
    n_ring = 24
    rings = []
    for lv in range(levels + 1):
        t = lv / levels
        z = base_z + (top_z - base_z) * t
        rx = r_bot_x * (1.0 - t) + r_top_x * t
        ry = r_bot_y * (1.0 - t) + r_top_y * t
        fold_amp = 0.055 * (1.0 - t * 0.75)
        ring = []
        for k in range(n_ring):
            ang = (k / n_ring) * math.pi * 2.0
            flute = 1.0 + fold_amp * math.cos(8.0 * ang)
            ring.append(bm.verts.new((math.cos(ang) * rx * flute, math.sin(ang) * ry * flute, z)))
        rings.append(ring)
    for lv in range(levels):
        a, b = rings[lv], rings[lv + 1]
        for k in range(n_ring):
            nk = (k + 1) % n_ring
            bm.faces.new((a[k], a[nk], b[nk], b[k]))
    c_bot = bm.verts.new((0.0, 0.0, base_z))
    c_top = bm.verts.new((0.0, 0.0, top_z))
    for k in range(n_ring):
        nk = (k + 1) % n_ring
        bm.faces.new((rings[0][nk], rings[0][k], c_bot))
        bm.faces.new((rings[-1][k], rings[-1][nk], c_top))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    apply_box_uv_bmesh(bm, scale=0.8)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj["keep_custom_uv"] = True
    obj.parent = parent
    smooth_shade(obj)
    return obj


def build_character_asset(filename, cfg):
    reset_scene()
    P = palette()
    skin = P[cfg.get("skin", "skin_warm")]
    robe_mat = P[cfg["robe"]]
    pants_mat = P[cfg.get("pants", "timber_dark")]
    sash_mat = P[cfg.get("sash", "cloth_ochre")]
    face_mat = make_mat(f"Mat_Face_{cfg['face_id']}", (0.86, 0.72, 0.58), roughness=0.72)

    width_s = cfg.get("width", 1.0)
    height_s = cfg.get("height", 1.0)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 0.0))
    root = bpy.context.active_object
    root.name = "NPC_Root"

    # 躯干（肩部挺括自然收腰，挂于 (0,0,0) root）
    create_organic_tube("Part_Torso", [
        (0.0, 0.0, 0.72 * height_s, 0.155 * width_s, 0.125 * width_s),
        (0.0, 0.0, 0.98 * height_s, 0.165 * width_s, 0.135 * width_s),
        (0.0, 0.0, 1.28 * height_s, 0.205 * width_s, 0.14 * width_s),
        (0.0, 0.0, 1.38 * height_s, 0.115 * width_s, 0.095 * width_s),
    ], robe_mat, n_ring=14, subsurf=1, parent=root)

    style = cfg.get("style", "robe")
    if style in ("robe", "official", "lady", "monk"):
        # 带宋代垂褶的长袍或襦裙下摆
        _create_pleated_skirt("RobeSkirt", 0.10 * height_s, 0.78 * height_s, 0.255 * width_s, 0.21 * width_s, 0.16 * width_s, 0.13 * width_s, robe_mat, root)
    else:
        # 短褐下摆与衣襟
        _create_pleated_skirt("ShortTunicHem", 0.58 * height_s, 0.88 * height_s, 0.195 * width_s, 0.155 * width_s, 0.165 * width_s, 0.135 * width_s, robe_mat, root)

    # 宋代交领右衽领缘与白中衣衬领
    add_cyl("InnerCollar", 0.088, 0.075, (0.0, 0.015, 1.36 * height_s), P["cloth_white"], vertices=12, rot_euler=(0.18, 0.0, 0.0), parent=root)
    if style not in ("official", "monk"):
        add_beam_between("LapelL", (-0.09 * width_s, 0.115 * width_s, 1.35 * height_s), (0.06 * width_s, 0.145 * width_s, 1.04 * height_s), 0.04, 0.025, P["cloth_white"], parent=root)
        add_beam_between("LapelR", (0.09 * width_s, 0.115 * width_s, 1.35 * height_s), (-0.02 * width_s, 0.142 * width_s, 1.12 * height_s), 0.035, 0.022, sash_mat, parent=root)

    if style in ("vest", "apron"):
        add_box("ApronOrVest", (0.29 * width_s, 0.26 * width_s, 0.52 * height_s), (0.0, 0.032, 0.88 * height_s), P[cfg.get("extra_mat", "cloth_indigo")], parent=root)
    if cfg.get("towel"):
        add_box("ShoulderTowel", (0.10, 0.30, 0.05), (-0.15 * width_s, 0.02, 1.36 * height_s), P["cloth_white"], parent=root)

    # 贴身环绕丝绦玉带与前垂飘带 + 腰间香囊/玉佩（告别生硬方块腰带）
    sash_loop = add_cyl("SashLoop", 0.172 * width_s, 0.075, (0.0, 0.0, 0.94 * height_s), sash_mat, vertices=16, parent=root)
    sash_loop.scale = (1.0, 0.84, 1.0)
    add_box("SashDropL", (0.048, 0.022, 0.34 * height_s), (-0.05 * width_s, 0.165 * width_s, 0.77 * height_s), sash_mat, (-0.08, 0.0, 0.06), parent=root)
    add_box("SashDropR", (0.048, 0.022, 0.30 * height_s), (0.05 * width_s, 0.165 * width_s, 0.79 * height_s), sash_mat, (-0.08, 0.0, -0.06), parent=root)
    add_sphere("WaistJade", (0.036, 0.018, 0.045), (0.12 * width_s, 0.14 * width_s, 0.85 * height_s), P["gold_trim"], segments=8, rings=6, parent=root)

    # 双腿枢轴 (髋关节) + 宋代翘头布履
    for side_name, lx in (("Part_LegL", -0.095 * width_s), ("Part_LegR", 0.095 * width_s)):
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(lx, 0.0, 0.74 * height_s))
        leg_piv = bpy.context.active_object
        leg_piv.name = side_name
        leg_piv.parent = root
        create_organic_tube(f"{side_name}_Mesh", [
            (0.0, 0.0, -0.02, 0.075, 0.08),
            (0.0, 0.0, -0.36 * height_s, 0.062, 0.065),
            (0.0, 0.0, -0.68 * height_s, 0.052, 0.055),
        ], pants_mat if style not in ("robe", "official", "lady", "monk") else robe_mat, n_ring=8, subsurf=1, parent=leg_piv)
        add_sphere(f"{side_name}_Shoe", (0.052, 0.105, 0.042), (0.0, 0.045, -0.705 * height_s), P["timber_dark"], segments=10, rings=6, parent=leg_piv)

    # 双臂枢轴 (肩关节) + 自然微屈肘部与宋式广袖/窄袖
    for side_name, sx, is_right in (("Part_ArmL", -0.215 * width_s, False), ("Part_ArmR", 0.215 * width_s, True)):
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(sx, 0.0, 1.31 * height_s))
        arm_piv = bpy.context.active_object
        arm_piv.name = side_name
        arm_piv.parent = root
        sr = 0.086 if style in ("robe", "official", "lady") else 0.064
        cuff_r = sr * 1.18 if style in ("robe", "official", "lady") else sr * 0.72
        fwd_hand = 0.065 if is_right else 0.04
        create_organic_tube(f"{side_name}_Sleeve", [
            (0.0, 0.0, 0.0, sr * 0.92, sr * 0.92),
            (0.0, 0.02, -0.23 * height_s, sr * 1.05, sr * 1.05),
            (0.0, fwd_hand, -0.44 * height_s, cuff_r, cuff_r),
        ], robe_mat, n_ring=10, subsurf=1, parent=arm_piv)
        add_sphere(f"{side_name}_Hand", (0.046, 0.048, 0.058), (0.0, fwd_hand + 0.02, -0.48 * height_s), skin, parent=arm_piv)

        if is_right:
            prop = cfg.get("prop", "none")
            hy = -0.49 * height_s
            if prop == "scroll":
                add_cyl("Prop_Scroll", 0.032, 0.42, (0.0, 0.13, hy), P["cloth_white"], vertices=10, rot_euler=(math.pi * 0.4, 0.2, 0.0), parent=arm_piv)
            elif prop == "whip":
                add_cyl("Prop_Whip", 0.018, 0.95, (0.0, 0.25, hy + 0.15), P["bamboo"], vertices=8, rot_euler=(1.1, 0.0, 0.0), parent=arm_piv)
            elif prop == "tallies":
                add_box("Prop_Tallies", (0.09, 0.05, 0.34), (0.0, 0.12, hy + 0.06), P["bamboo"], (0.3, 0.0, 0.0), parent=arm_piv)
            elif prop == "long_pole":
                add_cyl("Prop_Pole", 0.025, 2.3, (0.0, 0.19, hy + 0.2), P["bamboo"], vertices=8, rot_euler=(0.25, 0.0, 0.0), parent=arm_piv)
            elif prop == "scissors":
                add_box("Prop_Scissors", (0.03, 0.24, 0.06), (0.0, 0.17, hy), P["iron"], parent=arm_piv)
            elif prop == "fan":
                add_box("Prop_Fan", (0.02, 0.24, 0.18), (0.0, 0.17, hy + 0.04), P["cloth_white"], (0.3, 0.0, 0.0), parent=arm_piv)
            elif prop == "tray":
                add_cyl("Prop_Tray", 0.18, 0.04, (0.0, 0.19, hy + 0.02), P["timber_light"], vertices=12, parent=arm_piv)
                add_cyl("Prop_Pitcher", 0.06, 0.18, (0.0, 0.19, hy + 0.13), P["ceramic"], vertices=10, radius_top=0.03, parent=arm_piv)
            elif prop == "spear":
                add_cyl("Prop_SpearShaft", 0.025, 2.25, (0.0, 0.15, hy + 0.25), P["timber_dark"], vertices=8, rot_euler=(0.12, 0.0, 0.0), parent=arm_piv)
                add_cyl("Prop_SpearTip", 0.04, 0.24, (0.0, 0.28, hy + 1.42), P["iron"], vertices=6, radius_top=0.005, rot_euler=(0.12, 0.0, 0.0), parent=arm_piv)
            elif prop == "gourd_book":
                add_sphere("Prop_Gourd", (0.07, 0.07, 0.10), (0.0, 0.14, hy - 0.04), P["cloth_ochre"], parent=arm_piv)
            elif prop == "ledger":
                add_box("Prop_Ledger", (0.16, 0.22, 0.04), (-0.06, 0.17, hy + 0.04), P["cloth_blue"], (0.2, 0.0, 0.0), parent=arm_piv)
            elif prop == "basket":
                add_cyl("Prop_Basket", 0.14, 0.18, (0.0, 0.11, hy - 0.06), P["bamboo"], vertices=10, radius_top=0.17, parent=arm_piv)

    if cfg.get("prop") == "grain_sack":
        create_organic_tube("Prop_Sack", [
            (-0.34, 0.0, 1.46 * height_s, 0.15, 0.16),
            (0.0, 0.0, 1.48 * height_s, 0.20, 0.21),
            (0.34, 0.0, 1.44 * height_s, 0.15, 0.16),
        ], P["cloth_white"], n_ring=10, subsurf=1, parent=root)
        add_cyl("BackHat", 0.27, 0.10, (0.0, -0.22, 1.12 * height_s), P["bamboo"], vertices=12, radius_top=0.03, rot_euler=(-1.2, 0.0, 0.0), parent=root)
    elif cfg.get("prop") == "pole_baskets":
        add_cyl("CarryPole", 0.03, 1.45, (0.0, 0.0, 1.38 * height_s), P["bamboo"], vertices=8, rot_euler=(0.0, math.pi * 0.5, 0.0), parent=root)
        for bx in (-0.64, 0.64):
            add_cyl(f"CBasket_{bx}", 0.18, 0.24, (bx, 0.0, 0.95 * height_s), P["bamboo"], vertices=10, radius_top=0.22, parent=root)

    # 头部枢轴 + 脖颈 + 椭圆头颅 + 双耳 + 微立体鼻梁 + 清晰外置人脸面片 + 黑发鬓角 + 宋代冠帽
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 1.38 * height_s))
    head_piv = bpy.context.active_object
    head_piv.name = "Part_Head"
    head_piv.parent = root
    add_cyl("Neck", 0.056, 0.09, (0.0, 0.0, 0.03), skin, vertices=10, parent=head_piv)
    add_sphere("Head_Mesh", (0.112, 0.118, 0.135), (0.0, 0.0, 0.135), skin, segments=16, rings=12, parent=head_piv)
    for sx in (-1, 1):
        add_sphere(f"Ear_{sx}", (0.022, 0.028, 0.042), (sx * 0.112, -0.008, 0.132), skin, segments=8, rings=6, parent=head_piv)
    if style != "monk":
        add_sphere("HairCapBack", (0.114, 0.114, 0.125), (0.0, -0.024, 0.152), P["charcoal"], segments=12, rings=10, parent=head_piv)
    add_face_plate(face_mat, head_piv)

    hat = cfg.get("hat", "none")
    if hat == "dongpo":
        add_cyl("Hat_Dongpo", 0.122, 0.17, (0.0, -0.01, 0.265), P["timber_dark"], vertices=14, parent=head_piv)
        add_box("Hat_Fold", (0.25, 0.22, 0.04), (0.0, -0.01, 0.23), P["timber_dark"], parent=head_piv)
    elif hat == "futou":
        add_cyl("Hat_Futou", 0.12, 0.14, (0.0, -0.01, 0.255), P["timber_dark"], vertices=14, parent=head_piv)
        add_box("Hat_Wing", (0.50, 0.04, 0.025), (0.0, -0.05, 0.23), P["timber_dark"], parent=head_piv)
    elif hat == "soft_futou":
        add_cyl("Hat_Soft", 0.122, 0.13, (0.0, -0.01, 0.25), P["cloth_purple"], vertices=14, parent=head_piv)
        for sx in (-1, 1):
            add_box(f"Hat_Drop_{sx}", (0.04, 0.14, 0.03), (sx * 0.14, -0.05, 0.18), P["cloth_purple"], (0.3, 0.0, 0.0), parent=head_piv)
    elif hat == "cloth_wrap":
        add_cyl("Hat_Wrap", 0.122, 0.09, (0.0, 0.0, 0.23), P["cloth_white"], vertices=14, parent=head_piv)
    elif hat == "willow_wrap":
        add_cyl("Hat_Wrap", 0.122, 0.09, (0.0, 0.0, 0.23), P["cloth_ochre"], vertices=14, parent=head_piv)
        add_box("WillowTwig", (0.03, 0.03, 0.18), (0.10, 0.02, 0.28), P["willow_leaf"], (0.2, 0.3, 0.0), parent=head_piv)
    elif hat == "small_cap":
        add_sphere("Hat_Cap", (0.118, 0.122, 0.075), (0.0, 0.0, 0.23), P["timber_dark"], parent=head_piv)
    elif hat == "headband":
        add_cyl("Hat_Band", 0.118, 0.055, (0.0, 0.0, 0.21), P["cloth_red"], vertices=14, parent=head_piv)
    elif hat == "square_cap":
        add_box("Hat_Sq", (0.22, 0.22, 0.13), (0.0, -0.01, 0.26), P["timber_dark"], parent=head_piv)
    elif hat == "helmet":
        add_sphere("Hat_Helm", (0.135, 0.14, 0.12), (0.0, -0.01, 0.22), P["iron"], parent=head_piv)
        add_box("Hat_NeckFlap", (0.24, 0.08, 0.16), (0.0, -0.10, 0.12), P["cloth_red"], parent=head_piv)
    elif hat == "felt_cone":
        add_cyl("Hat_Cone", 0.19, 0.22, (0.0, 0.0, 0.29), P["cloth_white"], vertices=14, radius_top=0.04, parent=head_piv)
        add_cyl("Hat_Brim", 0.21, 0.03, (0.0, 0.0, 0.20), P["cloth_red"], vertices=14, parent=head_piv)
    elif hat == "lady_bun":
        add_sphere("Hair_Base", (0.118, 0.122, 0.13), (0.0, -0.015, 0.15), P["timber_dark"], parent=head_piv)
        add_sphere("Hair_Bun", (0.065, 0.065, 0.075), (0.0, -0.02, 0.29), P["timber_dark"], parent=head_piv)
    elif hat == "straw_hat":
        add_cyl("Hat_Straw", 0.28, 0.11, (0.0, 0.0, 0.26), P["bamboo"], vertices=16, radius_top=0.04, parent=head_piv)

    return finalize_and_export(filename, preserve_pivots=True)


def parse_cli_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build Qingming 3D GLB assets")
    parser.add_argument(
        "--only",
        action="append",
        default=[],
        help="Comma-separated or repeatable model filenames/stems/substrings to rebuild incrementally",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all available GLB asset filenames and exit",
    )
    return parser.parse_args(argv)


def main():
    builders = [
        # 建筑与地标
        ("hongqiao_bridge.glb", build_hongqiao),
        ("sunyang_tavern.glb", build_sunyang_tavern),
        ("city_gate.glb", build_city_gate),
        ("city_wall_segment.glb", build_city_wall_segment),
        ("song_shop_house.glb", build_song_shop_house),
        ("song_cottage_shop.glb", build_song_cottage_shop),
        ("thatched_cottage.glb", build_thatched_cottage),
        # 舟船
        ("canal_cargo_boat.glb", build_canal_cargo_boat),
        ("canal_bridge_boat.glb", build_canal_bridge_boat),
        ("canal_small_boat.glb", build_canal_small_boat),
        # 动物与车轿
        ("ox_cart.glb", build_ox_cart),
        ("camel_figure.glb", build_camel_figure),
        ("donkey_charcoal.glb", build_donkey_charcoal),
        ("horse_official.glb", build_horse_official),
        ("sedan_chair.glb", build_sedan_chair),
        # 道具与树木
        ("market_stall.glb", build_market_stall),
        ("archway_paifang.glb", build_archway_paifang),
        ("song_willow_tree.glb", build_song_willow_tree),
        ("song_pine_tree.glb", build_song_pine_tree),
        ("song_cypress_tree.glb", build_song_cypress_tree),
        ("song_shrub_cluster.glb", build_song_shrub_cluster),
        ("props_well.glb", build_props_well),
        ("props_fence.glb", build_props_fence),
    ]

    # 13 位独立命名历史人物（千人千面千装）
    named_npcs = [
        ("npc_painter.glb", {"face_id": "painter", "skin": "skin_light", "robe": "cloth_celadon", "sash": "cloth_ochre", "style": "robe", "hat": "dongpo", "prop": "scroll", "width": 0.94, "height": 1.02}),
        ("npc_charcoal.glb", {"face_id": "charcoal", "skin": "skin_tan", "robe": "timber", "pants": "timber_dark", "sash": "cloth_white", "style": "short", "hat": "cloth_wrap", "towel": True, "prop": "whip", "width": 1.02, "height": 0.98}),
        ("npc_sedan.glb", {"face_id": "sedan", "skin": "skin_warm", "robe": "cloth_ochre", "pants": "timber_dark", "style": "short", "hat": "willow_wrap", "prop": "none", "width": 1.08, "height": 1.01}),
        ("npc_tally.glb", {"face_id": "tally", "skin": "skin_light", "robe": "cloth_blue", "extra_mat": "timber_dark", "style": "vest", "hat": "small_cap", "prop": "tallies", "width": 1.12, "height": 0.99}),
        ("npc_porter.glb", {"face_id": "porter", "skin": "skin_tan", "robe": "cloth_blue", "pants": "timber_dark", "style": "short", "hat": "headband", "prop": "grain_sack", "width": 1.14, "height": 1.01}),
        ("npc_boatman.glb", {"face_id": "boatman", "skin": "skin_tan", "robe": "cloth_indigo", "pants": "timber_dark", "style": "short", "hat": "headband", "prop": "long_pole", "width": 1.02, "height": 1.00}),
        ("npc_scissors.glb", {"face_id": "scissors", "skin": "skin_warm", "robe": "cloth_ochre", "extra_mat": "cloth_indigo", "style": "apron", "hat": "small_cap", "prop": "scissors", "width": 0.98, "height": 0.98}),
        ("npc_storyteller.glb", {"face_id": "storyteller", "skin": "skin_light", "robe": "earth", "sash": "timber_dark", "style": "robe", "hat": "square_cap", "prop": "fan", "width": 0.92, "height": 1.00}),
        ("npc_waiter.glb", {"face_id": "waiter", "skin": "skin_light", "robe": "cloth_white", "extra_mat": "cloth_blue", "style": "apron", "hat": "small_cap", "towel": True, "prop": "tray", "width": 0.94, "height": 0.97}),
        ("npc_guard.glb", {"face_id": "guard", "skin": "skin_warm", "robe": "cloth_red", "extra_mat": "iron", "style": "vest", "hat": "helmet", "prop": "spear", "width": 1.08, "height": 1.02}),
        ("npc_camel_merchant.glb", {"face_id": "camel_merchant", "skin": "skin_light", "robe": "cloth_red", "sash": "gold_trim", "style": "robe", "hat": "felt_cone", "prop": "none", "width": 1.06, "height": 1.04}),
        ("npc_doctor.glb", {"face_id": "doctor", "skin": "skin_light", "robe": "cloth_celadon", "sash": "iron", "style": "official", "hat": "futou", "prop": "gourd_book", "width": 0.98, "height": 1.01}),
        ("npc_tavern_owner.glb", {"face_id": "tavern_owner", "skin": "skin_light", "robe": "cloth_purple", "sash": "gold_trim", "style": "robe", "hat": "soft_futou", "prop": "ledger", "width": 1.15, "height": 1.02}),
    ]
    for fname, cfg in named_npcs:
        builders.append((fname, lambda fname=fname, cfg=cfg: build_character_asset(fname, cfg)))

    # 6 类差异化市井漫步市民
    citizens = [
        ("citizen_lady.glb", {"face_id": "lady", "skin": "skin_light", "robe": "cloth_celadon", "sash": "cloth_red", "style": "lady", "hat": "lady_bun", "prop": "basket", "width": 0.88, "height": 0.95}),
        ("citizen_monk.glb", {"face_id": "monk", "skin": "skin_warm", "robe": "cloth_monk", "sash": "timber_dark", "style": "monk", "hat": "none", "prop": "none", "width": 0.96, "height": 1.00}),
        ("citizen_peddler.glb", {"face_id": "peddler", "skin": "skin_tan", "robe": "earth", "pants": "timber_dark", "style": "short", "hat": "straw_hat", "prop": "pole_baskets", "width": 1.0, "height": 0.98}),
        ("citizen_scholar.glb", {"face_id": "scholar", "skin": "skin_light", "robe": "cloth_blue", "sash": "cloth_white", "style": "robe", "hat": "square_cap", "prop": "fan", "width": 0.94, "height": 1.01}),
        ("citizen_artisan.glb", {"face_id": "artisan", "skin": "skin_warm", "robe": "plaster", "extra_mat": "cloth_indigo", "style": "apron", "hat": "cloth_wrap", "prop": "none", "width": 1.02, "height": 0.99}),
        ("citizen_porter.glb", {"face_id": "c_porter", "skin": "skin_tan", "robe": "timber", "pants": "timber_dark", "style": "short", "hat": "headband", "prop": "none", "width": 1.04, "height": 1.00}),
    ]
    for fname, cfg in citizens:
        builders.append((fname, lambda fname=fname, cfg=cfg: build_character_asset(fname, cfg)))

    args = parse_cli_args()

    if args.list:
        for fname, _ in builders:
            print(fname)
        return

    tokens = []
    for item in args.only:
        for part in item.split(","):
            part = part.strip()
            if part:
                tokens.append(part.lower())

    if args.only and not tokens:
        print("Error: --only was provided but contained no valid tokens (e.g. ',' or ''). Run with --list to see available models.", file=sys.stderr)
        sys.exit(2)

    manifest_path = os.path.join(OUT_DIR, "manifest.json")

    def _write_manifest_atomic(data):
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=OUT_DIR, prefix="manifest.", suffix=".tmp", delete=False
            ) as f:
                tmp_path = f.name
                json.dump(data, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, manifest_path)
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    if tokens:
        selected = []
        for fname, fn in builders:
            fname_low = fname.lower()
            stem_low = os.path.splitext(fname)[0].lower()
            if any(t == fname_low or t == stem_low or t in stem_low for t in tokens):
                selected.append((fname, fn))

        if not selected:
            print(f"Error: no models matched --only tokens: {tokens}. Run with --list to see available models.", file=sys.stderr)
            sys.exit(2)

        manifest = {}
        if os.path.exists(manifest_path):
            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    raw = f.read()
                loaded = json.loads(raw) if raw.strip() else None
            except (OSError, UnicodeDecodeError, ValueError) as exc:
                print(f"Error: failed to read existing manifest.json ({exc}). Refusing to modify it to avoid losing entries.", file=sys.stderr)
                sys.exit(1)
            if raw.strip() and not isinstance(loaded, dict):
                print("Error: existing manifest.json is not a JSON object. Refusing to modify it to avoid losing entries.", file=sys.stderr)
                sys.exit(1)
            if isinstance(loaded, dict):
                manifest = loaded
            else:
                print("Error: existing manifest.json is empty. Refusing to modify it to avoid losing entries.", file=sys.stderr)
                sys.exit(1)

        for fname, fn in selected:
            manifest[fname] = fn()

        _write_manifest_atomic(manifest)
        print(f"Incrementally exported {len(selected)} model(s): {[n for n, _ in selected]}; manifest.json retains {len(manifest)} total entries")
    else:
        manifest = {}
        for fname, fn in builders:
            manifest[fname] = fn()

        _write_manifest_atomic(manifest)
        print(f"Exported {len(manifest)} Qingming GLB models and wrote {manifest_path}")


if __name__ == "__main__":
    main()
