from pathlib import Path
import bmesh
import bpy

OUT = Path(r"e:\代码\Vibe Coding Test\models\Arch_VillageGate.glb")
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


def finalize_mesh(obj, bevel=True, tex_scale=0.5):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    apply_metric_box_uv(obj, tex_scale=tex_scale)
    if bevel:
        bev = obj.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.015
        bev.segments = 2
        bev.limit_method = "ANGLE"
        wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
        wn.keep_sharp = True


def make_pbr_mat(name, cat, tint=(1.0, 1.0, 1.0)):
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
    nmap.inputs["Strength"].default_value = 0.7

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

    nt.links.new(t_rgh.outputs["Color"], b.inputs["Roughness"])
    nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], b.inputs["Normal"])
    return m


def add_box(name, loc, size, mat, rot=(0, 0, 0), bevel=True):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.data.materials.append(mat)
    finalize_mesh(o, bevel=bevel, tex_scale=0.6)
    return o


def add_gable_roof(name, mat, width=5.6, depth=1.65, z_eave=4.35, ridge_h=0.85):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hw, hd, thick = width * 0.5, depth * 0.5, 0.12
    for sgn in (-1, 1):
        vs = [
            bm.verts.new((-hw, sgn * hd, z_eave)),
            bm.verts.new((hw, sgn * hd, z_eave)),
            bm.verts.new((hw, 0.0, z_eave + ridge_h)),
            bm.verts.new((-hw, 0.0, z_eave + ridge_h)),
            bm.verts.new((-hw, sgn * hd, z_eave + thick)),
            bm.verts.new((hw, sgn * hd, z_eave + thick)),
            bm.verts.new((hw, 0.0, z_eave + ridge_h + thick)),
            bm.verts.new((-hw, 0.0, z_eave + ridge_h + thick)),
        ]
        for fi in [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]:
            bm.faces.new([vs[i] for i in fi])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.data.materials.append(mat)
    finalize_mesh(o, bevel=True, tex_scale=0.8)
    return o


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_stone = make_pbr_mat("Arch_Stone", "stone", (0.78, 0.80, 0.82))
    m_wood = make_pbr_mat("Arch_Wood", "wood", (0.62, 0.45, 0.32))
    m_tile = make_pbr_mat("Arch_Tile", "stone", (0.32, 0.34, 0.36))

    # 2 main pillars (clear width 4.0m: x = -2.25, +2.25) + 2 outer pillars (x = -3.45, +3.45)
    for sx in (-2.25, 2.25):
        add_box(f"Plinth_{sx}", (sx, 0, 0.10), (0.62, 0.62, 0.60), m_stone)
        add_box(f"Pillar_{sx}", (sx, 0, 2.35), (0.28, 0.28, 4.30), m_wood)
        for sy in (-0.55, 0.55):
            add_box(f"Brace_{sx}_{sy}", (sx, sy * 0.6, 0.95), (0.14, 0.14, 1.55), m_wood, rot=(sy * 0.65, 0, 0), bevel=False)

    # Double crossbeams (E-fang) + plaque + lattice
    add_box("Beam_Lower", (0, 0, 3.55), (5.0, 0.24, 0.24), m_wood)
    add_box("Beam_Upper", (0, 0, 4.18), (5.2, 0.26, 0.26), m_wood)
    add_box("Plaque", (0, 0, 3.86), (1.45, 0.18, 0.48), m_wood)
    for lx in (-1.6, -1.2, 1.2, 1.6):
        add_box(f"Lattice_{lx}", (lx, 0, 3.86), (0.08, 0.10, 0.44), m_wood, bevel=False)

    # Restrained Northern Song pitched grey-tile roof + ridge
    add_gable_roof("Arch_Roof", m_tile, width=5.6, depth=1.65, z_eave=4.32, ridge_h=0.82)
    add_box("Arch_Ridge", (0, 0, 5.22), (5.65, 0.18, 0.16), m_tile)

    bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_yup=True, export_apply=True)
    print("ARCHWAY_BUILT:", OUT, "size=", OUT.stat().st_size)


if __name__ == "__main__":
    build()
