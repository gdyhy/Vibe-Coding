import math
from pathlib import Path
import bmesh
import bpy

OUT_DIR = Path(r"e:\代码\Vibe Coding Test\song_courtyard\models")
OUT_DIR.mkdir(parents=True, exist_ok=True)
TEX_DIR = Path(r"E:\develop\资产\OpenSource\PolyHaven_Textures")


def apply_metric_box_uv(obj, tex_scale=0.5):
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in f.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * tex_scale, co.y * tex_scale
            elif ax >= ay and ax >= az:
                u, v = co.y * tex_scale, co.z * tex_scale
            else:
                u, v = co.x * tex_scale, co.z * tex_scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(me)
    bm.free()


def finalize_mesh(obj, bevel=True, tex_scale=0.55):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    apply_metric_box_uv(obj, tex_scale=tex_scale)
    if bevel:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.012
        bev.segments = 2
        bev.limit_method = "ANGLE"
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True


def make_pbr_mat(name, cat, tint=(1.0, 1.0, 1.0), rough_min=0.78):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    cdir = TEX_DIR / cat
    alb = bpy.data.images.load(str(cdir / "Diffuse.jpg"), check_existing=True)
    rgh = bpy.data.images.load(str(cdir / "Rough.jpg"), check_existing=True)
    nrm = bpy.data.images.load(str(cdir / "nor_gl.jpg"), check_existing=True)
    rgh.colorspace_settings.name = "Non-Color"
    nrm.colorspace_settings.name = "Non-Color"

    t_alb = nt.nodes.new("ShaderNodeTexImage"); t_alb.image = alb
    t_rgh = nt.nodes.new("ShaderNodeTexImage"); t_rgh.image = rgh
    t_nrm = nt.nodes.new("ShaderNodeTexImage"); t_nrm.image = nrm
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.inputs["Strength"].default_value = 0.72
    for t in (t_alb, t_rgh, t_nrm):
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])

    if tint != (1.0, 1.0, 1.0):
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*tint, 1.0)
        nt.links.new(t_alb.outputs["Color"], mix.inputs["A"])
        nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    else:
        nt.links.new(t_alb.outputs["Color"], b.inputs["Base Color"])

    m_max = nt.nodes.new("ShaderNodeMath")
    m_max.operation = "MAXIMUM"
    m_max.inputs[1].default_value = rough_min
    nt.links.new(t_rgh.outputs["Color"], m_max.inputs[0])
    nt.links.new(m_max.outputs["Value"], b.inputs["Roughness"])
    nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def make_matte_color_mat(name, color, rough=0.86):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = 0.0
    return m


def make_emissive_mat(name, color=(1.0, 0.74, 0.32), strength=1.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = 0.72
    b.inputs["Emission Color"].default_value = (*color, 1.0)
    b.inputs["Emission Strength"].default_value = strength
    return m


def add_box(col, name, loc, size, mat, rot=(0, 0, 0), bevel=True):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
    o.data.materials.append(mat)
    finalize_mesh(o, bevel=bevel)
    return o


def add_cyl(col, name, loc, rad, depth, mat, rot=(0, 0, 0), segs=12):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=rad, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    for c in list(o.users_collection): c.objects.unlink(o)
    col.objects.link(o)
    o.data.materials.append(mat)
    finalize_mesh(o, bevel=False)
    return o


def build_pavilion():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Pavilion")
    bpy.context.scene.collection.children.link(col)

    m_stone = make_pbr_mat("Pav_Stone", "stone", (0.78, 0.80, 0.82))
    m_wood = make_pbr_mat("Pav_Wood", "wood", (0.50, 0.34, 0.22))
    m_wall = make_pbr_mat("Pav_Wall", "wall", (0.86, 0.80, 0.68))
    m_tile = make_matte_color_mat("Pav_GreyTile", (0.20, 0.23, 0.25), 0.88)
    m_lantern = make_emissive_mat("Pav_Lantern", (1.0, 0.72, 0.30), 1.8)
    m_paper = make_emissive_mat("Pav_PaperWin", (0.94, 0.80, 0.52), 0.45)

    # 1. Bluestone water-side plinth + underwater pilings + 3 stone steps
    add_box(col, "Plinth", (0, 0, -0.35), (6.4, 5.2, 1.30), m_stone)
    for sx in (-2.7, -0.9, 0.9, 2.7):
        for sy in (-2.2, 2.2):
            add_cyl(col, f"Pile_{sx}_{sy}", (sx, sy, -0.75), 0.14, 1.6, m_wood)
    for i in range(3):
        add_box(col, f"Step_{i}", (0, -2.85 - i * 0.38, 0.15 - i * 0.16), (2.2, 0.42, 0.22), m_stone)

    # 2. Turned wooden columns + stone bases
    for px in (-2.4, -0.8, 0.8, 2.4):
        for py in (-1.9, 1.9):
            add_cyl(col, f"Base_{px}_{py}", (px, py, 0.36), 0.19, 0.16, m_stone, segs=12)
            add_cyl(col, f"Col_{px}_{py}", (px, py, 1.65), 0.11, 2.55, m_wood, segs=14)

    # 3. Full railings with balusters & corner posts
    for sy in (-1.9, 1.9):
        for seg_x in (-1.6, 1.6):
            add_box(col, f"RailT_{sy}_{seg_x}", (seg_x, sy, 0.90), (1.5, 0.08, 0.08), m_wood, bevel=False)
            add_box(col, f"RailB_{sy}_{seg_x}", (seg_x, sy, 0.52), (1.5, 0.07, 0.07), m_wood, bevel=False)
            for bx in (-0.45, 0, 0.45):
                add_box(col, f"Bal_{sy}_{seg_x}_{bx}", (seg_x + bx, sy, 0.71), (0.05, 0.05, 0.36), m_wood, bevel=False)
    for sx in (-2.4, 2.4):
        add_box(col, f"RailSideT_{sx}", (sx, 0, 0.90), (0.08, 3.7, 0.08), m_wood, bevel=False)
        add_box(col, f"RailSideB_{sx}", (sx, 0, 0.52), (0.07, 3.7, 0.07), m_wood, bevel=False)
        for by in (-1.2, -0.4, 0.4, 1.2):
            add_box(col, f"BalS_{sx}_{by}", (sx, by, 0.71), (0.05, 0.05, 0.36), m_wood, bevel=False)

    # 4. Back wall + framed lattice windows (vertical + horizontal mullions)
    add_box(col, "BackWall", (0, 1.85, 1.65), (4.7, 0.16, 2.50), m_wall)
    for wx in (-1.5, 0.0, 1.5):
        add_box(col, f"WinPaper_{wx}", (wx, 1.76, 1.75), (0.95, 0.04, 1.05), m_paper, bevel=False)
        for lx in (-0.48, -0.16, 0.16, 0.48):
            add_box(col, f"WinV_{wx}_{lx}", (wx + lx, 1.73, 1.75), (0.04, 0.06, 1.08), m_wood, bevel=False)
        for lz in (-0.52, -0.17, 0.17, 0.52):
            add_box(col, f"WinH_{wx}_{lz}", (wx, 1.73, 1.75 + lz), (0.98, 0.06, 0.04), m_wood, bevel=False)

    # 5. Tea table & 2 stools inside pavilion
    add_box(col, "TeaTableTop", (0, 0.2, 0.92), (1.15, 0.75, 0.06), m_wood)
    for tx in (-0.48, 0.48):
        for ty in (-0.28, 0.28):
            add_box(col, f"TTLeg_{tx}_{ty}", (tx, 0.2 + ty, 0.60), (0.06, 0.06, 0.62), m_wood, bevel=False)
    for sx in (-0.85, 0.85):
        add_cyl(col, f"Stool_{sx}", (sx, 0.2, 0.50), 0.20, 0.42, m_wood, segs=10)

    # 6. Beams, rafters, dedicated matte grey-tile roof + 3D tile ribs + ridge finials
    add_box(col, "EaveBeamF", (0, -1.9, 2.86), (5.2, 0.18, 0.18), m_wood)
    add_box(col, "EaveBeamB", (0, 1.9, 2.86), (5.2, 0.18, 0.18), m_wood)
    for i in range(-10, 11):
        add_cyl(col, f"Rafter_{i}", (i * 0.28, -2.18, 2.82), 0.035, 0.72, m_wood, rot=(1.18, 0, 0), segs=8)
        add_cyl(col, f"RafterB_{i}", (i * 0.28, 2.18, 2.82), 0.035, 0.72, m_wood, rot=(-1.18, 0, 0), segs=8)

    hw, hd, z_eave, ridge_h = 3.45, 2.65, 2.95, 1.45
    for sgn in (-1, 1):
        slope_len = math.hypot(hd, ridge_h)
        ang = math.atan2(ridge_h, hd) * (-sgn)
        add_box(col, f"RoofSlab_{sgn}", (0, sgn * hd * 0.5, z_eave + ridge_h * 0.5), (hw * 2, slope_len, 0.12), m_tile, rot=(ang, 0, 0))
        for rx in range(-11, 12):
            add_cyl(col, f"TileRib_{sgn}_{rx}", (rx * 0.29, sgn * hd * 0.5, z_eave + ridge_h * 0.5 + 0.08), 0.045, slope_len, m_tile, rot=(math.pi * 0.5 + ang, 0, 0), segs=8)
    add_box(col, "RoofRidge", (0, 0, z_eave + ridge_h + 0.08), (hw * 2 + 0.15, 0.22, 0.22), m_tile)
    for fx in (-hw + 0.1, hw - 0.1):
        add_box(col, f"Finial_{fx}", (fx, 0, z_eave + ridge_h + 0.26), (0.22, 0.24, 0.24), m_tile)

    # 7. Two hexagonal warm lanterns with wooden caps, bases & L-brackets
    for lx in (-1.6, 1.6):
        add_box(col, f"LanternArm_{lx}", (lx, -2.15, 2.82), (0.07, 0.62, 0.07), m_wood, bevel=False)
        add_box(col, f"LanternBrace_{lx}", (lx, -2.02, 2.66), (0.05, 0.36, 0.05), m_wood, rot=(0.75, 0, 0), bevel=False)
        add_cyl(col, f"LanternCord_{lx}", (lx, -2.42, 2.64), 0.015, 0.32, m_wood, segs=6)
        add_cyl(col, f"LanternCap_{lx}", (lx, -2.42, 2.48), 0.18, 0.05, m_wood, segs=6)
        add_cyl(col, f"LanternBody_{lx}", (lx, -2.42, 2.28), 0.16, 0.36, m_lantern, segs=6)
        add_cyl(col, f"LanternBot_{lx}", (lx, -2.42, 2.08), 0.14, 0.05, m_wood, segs=6)

    out_glb = OUT_DIR / "Pavilion_WaterTeaHouse.glb"
    bpy.ops.export_scene.gltf(filepath=str(out_glb), export_format="GLB", export_yup=True, export_apply=True)
    print("PAVILION_BUILT:", out_glb, "size=", out_glb.stat().st_size)


def build_arch_bridge():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = bpy.data.collections.new("Bridge")
    bpy.context.scene.collection.children.link(col)

    m_wood = make_pbr_mat("Br_Wood", "wood", (0.52, 0.36, 0.24))
    m_stone = make_pbr_mat("Br_Stone", "stone", (0.76, 0.78, 0.80))

    span, width, arch_h = 8.4, 2.3, 1.05
    for sx in (-span * 0.5 - 0.3, span * 0.5 + 0.3):
        add_box(col, f"Abut_{sx}", (sx, 0, -0.25), (0.95, width + 0.5, 0.85), m_stone)

    segs = 18
    for i in range(segs):
        t0 = -0.5 + i / segs
        t1 = -0.5 + (i + 1) / segs
        tm = (t0 + t1) * 0.5
        xm = tm * span
        zm = arch_h * math.cos(tm * math.pi)
        dz = -arch_h * math.pi * math.sin(tm * math.pi) / span
        ang = -math.atan(dz)
        seg_len = (span / segs) * 1.06
        add_box(col, f"Deck_{i}", (xm, 0, zm), (seg_len, width, 0.12), m_wood, rot=(0, ang, 0), bevel=False)
        for ry in (-0.85, 0.85):
            add_box(col, f"Rib_{i}_{ry}", (xm, ry, zm - 0.16), (seg_len, 0.14, 0.18), m_wood, rot=(0, ang, 0), bevel=False)
        # Continuous curved handrails & mid-rails on both sides!
        for sy in (-width * 0.46, width * 0.46):
            add_box(col, f"Handrail_{i}_{sy}", (xm, sy, zm + 0.82), (seg_len, 0.08, 0.08), m_wood, rot=(0, ang, 0), bevel=False)
            add_box(col, f"Midrail_{i}_{sy}", (xm, sy, zm + 0.44), (seg_len, 0.06, 0.06), m_wood, rot=(0, ang, 0), bevel=False)

    for i in range(0, segs + 1, 2):
        t = -0.5 + i / segs
        x = t * span
        z = arch_h * math.cos(t * math.pi)
        for sy in (-width * 0.46, width * 0.46):
            add_box(col, f"Post_{i}_{sy}", (x, sy, z + 0.44), (0.10, 0.10, 0.88), m_wood, bevel=False)

    out_glb = OUT_DIR / "Bridge_SongArch.glb"
    bpy.ops.export_scene.gltf(filepath=str(out_glb), export_format="GLB", export_yup=True, export_apply=True)
    print("BRIDGE_BUILT:", out_glb, "size=", out_glb.stat().st_size)


if __name__ == "__main__":
    build_pavilion()
    build_arch_bridge()
