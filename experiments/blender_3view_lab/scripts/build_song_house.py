import os
import sys
import math
import numpy as np
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from studio_render_sheet import reset_scene, export_glb, render_turnaround_sheet

TEX_ROOT = os.path.join(os.path.dirname(SCRIPT_DIR), "textures")


def surface(name, color, roughness, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return mat


def aged_albedo(source, stem):
    # Bake periodic variation into a packed copy for both Cycles and glTF.
    key = "R21_" + stem
    if key in bpy.data.images:
        return bpy.data.images[key]
    w, h = source.size
    rgba = np.empty((h, w, 4), np.float32)
    source.pixels.foreach_get(rgba.ravel())
    rgb = rgba[:, :, :3]
    rng = np.random.default_rng(1204)

    def field(nx, ny):
        grid = rng.standard_normal((ny, nx)).astype(np.float32)
        for axis, length in ((1, w), (0, h)):
            pos = np.arange(length) * grid.shape[axis] / length
            idx = pos.astype(int)
            t = (pos - idx).astype(np.float32)
            t = (t * t * (3 - 2 * t)).reshape((-1, 1) if axis == 0 else (1, -1))
            grid = (1-t)*grid.take(idx, axis) + t*grid.take(idx+1, axis, mode="wrap")
        return grid[..., None]

    if stem == "plaster_wall":
        # Keep the limewash dominant and let fine cracks show through.
        rgb[:] = .91*rgb + .09*np.array([.87, .79, .65], np.float32)
        stain = .045*field(9, 7) + .029*field(39, 24) + .016*field(154, 130)
        rgb[:] -= np.clip(.043 + 1.82*stain, -.022, .24) * (.76, .96, 1.18)
        wear = field(7, 6) + .48*field(26, 23) + .21*field(98, 92)
        rgb[:] *= 1 - .215*np.clip((wear-.95)*4, 0, 1)
        # Fine, tapering fissures and runoff below the timber.
        height = np.arange(h)[:, None, None] / h
        rgb[:] *= 1 - np.clip((height-.73)*.82, 0, .19) * np.clip(.85+.23*field(44,4), .3, 1)
        # Branching hairlines with a diffuse dirt halo, wrapped across UV seams.
        def fissure(x, y, angle, steps, branch=False):
            for j in range(steps):
                heading = angle + rng.normal(0, .53)
                length = rng.uniform(.002, .009)
                dx, dy = length*np.sin(heading), -length*np.cos(heading)
                t = np.linspace(0, 1, int(max(w,h)*length*1.5)+2)
                row = ((y+t*dy)*h).astype(int)%h
                col = ((x+t*dx)*w).astype(int)%w
                fade = (1-j/steps)**.55 * (.65 if branch else 1)
                for offset, depth in ((-1,.27),(1,.27),(0,.76)):
                    rgb[row, (col+offset)%w] *= 1-depth*fade
                x, y = x+dx, y+dy
                if not branch and rng.random() < .09:
                    fissure(x, y, angle+rng.choice([-1,1])*.95, 8, True)

        for _ in range(43):
            fissure(*rng.random(2), rng.uniform(-1,1), rng.integers(14,34))
    elif stem == "door":
        mean = rgb.mean((0, 1))
        rgb[:] = 1.29*mean + .86*(rgb-mean)
        rgb[:] *= 1 + .068*field(6, 16) + .055*field(180, 5)
        rgb[:] = .62*rgb + .38*rgb.mean(2, keepdims=True)
    elif stem == "walnut_wood":
        mean = rgb.mean((0, 1))
        rgb[:] = mean + 1.26*(rgb-mean)
        rgb[:] *= 1.19 + .15*field(11, 31) + .19*field(5, 175) + .08*field(14, 450)
        rgb[:] = .47*rgb + .53*(rgb @ np.array([.213,.715,.072], np.float32))[...,None]
    elif stem == "grey_brick":
        rgb[:] = rgb.mean((0,1)) + 1.26*(rgb-rgb.mean((0,1)))
        rgb[:] *= .78 + .079*field(12, 16) + .04*field(56, 69)
    elif stem == "roof_tile":
        soot = np.maximum(0, field(14, 11) + .55*field(93, 74))
        gray = rgb.mean(2, keepdims=True)
        rgb[:] = .22*rgb + .42*gray + .36*gray.mean()
        rgb[:] *= (.96 + .089*field(8, 14) - .085*soot) * np.array([.95,.99,1.045], np.float32)
    if stem in ("plaster_wall", "walnut_wood"):
        rgb[:] *= (1.026, .992, .945)
    if stem in ("walnut_wood", "door"):
        rgb[:] = .95 * (.72*rgb + .28*rgb.mean(2, keepdims=True))
    image = bpy.data.images.new(key, width=w, height=h, alpha=False)
    image.pixels.foreach_set(np.clip(rgba, 0, 1).ravel())
    image.pack()
    return image


def song_material(name, stem, strength):
    # Direct UV/image links preserve all three maps in the glTF exporter.
    mat = surface(name, (1, 1, 1), 0.8)
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    for i, (suffix, socket) in enumerate((("diffuse", "Base Color"),
                                          ("rough", "Roughness"),
                                          ("nor_gl", "Normal"))):
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.location = (-760, 360 - i * 320)
        path = os.path.join(TEX_ROOT, f"song_{stem}_{suffix}.jpg")
        tex.image = bpy.data.images.load(path, check_existing=True)
        tex.image.colorspace_settings.name = "sRGB" if i == 0 else "Non-Color"
        if i == 0:
            tex.image = aged_albedo(tex.image, "door" if name == "DoorWood" else stem)
        if stem == "roof_tile" and socket == "Roughness":
            # Retain fine variation while tightening highlights on the curved clay.
            rough = np.empty(tex.image.size[0] * tex.image.size[1] * 4, np.float32)
            tex.image.pixels.foreach_get(rough)
            rough.reshape(-1, 4)[:, :3] = .18 + .37 * rough.reshape(-1, 4)[:, :3]
            tex.image = tex.image.copy()
            tex.image.pixels.foreach_set(rough)
            tex.image.pack()
        output = tex.outputs["Color"]
        if socket == "Normal":
            normal = tree.nodes.new("ShaderNodeNormalMap")
            normal.location = (-440, -280)
            normal.inputs["Strength"].default_value = strength
            tree.links.new(output, normal.inputs["Color"])
            output = normal.outputs["Normal"]
        if socket == "Base Color" and stem in ("roof_tile", "walnut_wood"):
            tint = tree.nodes.new("ShaderNodeMix")
            tint.data_type = "RGBA"
            tint.blend_type = "MULTIPLY"
            tint.inputs[0].default_value = 1
            tint.inputs[7].default_value = ((0.81, 0.82, 0.84, 1) if stem == "roof_tile"
                                            else (0.94, 0.91, 0.86, 1))
            tree.links.new(output, tint.inputs[6])
            output = tint.outputs[2]
        tree.links.new(output, shader.inputs[socket])
    return mat


def map_surfaces():
    # World-space metre scales keep mortar joints aligned across separate meshes.
    bpy.context.view_layer.update()
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.active_material:
            continue
        mesh = obj.data
        name = obj.active_material.name
        if not mesh.polygons or not obj.active_material.use_nodes:
            continue
        coords = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get("co", coords.ravel())
        matrix = np.asarray(obj.matrix_world)
        world = coords @ matrix[:3, :3].T + matrix[:3, 3]
        indices = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", indices)
        x, y, z = world[indices].T
        normals = np.empty((len(mesh.polygons), 3), np.float32)
        mesh.polygons.foreach_get("normal", normals.ravel())
        counts = np.empty(len(mesh.polygons), np.int32)
        mesh.polygons.foreach_get("loop_total", counts)
        axis = np.repeat(abs(normals @ np.linalg.inv(matrix[:3, :3])).argmax(1), counts)
        u = np.where(axis == 0, y, x)
        v = np.where(axis == 2, y, z)
        if name == "SlateTile":
            if obj.name == "SweptRidge":
                u, v = np.where(axis == 2, y, z) / 2.2, np.where(axis == 0, y, x) / 4.2
            else:
                u, v = x / 1.9867, (abs(y) - 0.25 * z) / 2.93
                # Each shell samples a different patch of all three PBR maps.
                shift = np.empty_like(coords)
                mesh.attributes["TileShift"].data.foreach_get("vector", shift.ravel())
                u += shift[indices, 0]
                v += shift[indices, 1]
        elif name in ("DarkTimber", "DoorWood"):
            if obj.dimensions.z > max(obj.dimensions.x, obj.dimensions.y):
                u, v = v, u
            u, v = u / 2.65, v / 0.91
        elif name == "GrayBrick":
            u, v = u / 1.23, (v - 0.36) / 1.47
        elif name == "LimePlaster":
            u, v = u / 5.55 + np.where(y < 0, .39, .63) * (axis == 1) + .63 * (axis == 0), (v - .34) / 2.50
        elif name == "ThresholdStone":
            offset = sum(i * ord(c) for i, c in enumerate(obj.name, 1)) * .137 % 1
            u, v = u / 1.32 + offset, v / 1.32 + offset
        else:
            u, v = u / 2.9 + 0.48, v / 2.9
        layer = mesh.uv_layers.active or mesh.uv_layers.new()
        layer.data.foreach_set("uv", np.column_stack((u, v)).astype(np.float32).ravel())
        mesh.update()


def add_box(name, size, loc, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        b = obj.modifiers.new("Bevel", "BEVEL")
        b.width = bevel
        b.segments = 2
    if mat:
        obj.data.materials.append(mat)
    return obj


def add_cyl(name, radius, depth, loc, mat, verts=16, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    return obj


def build_song_house():
    reset_scene()

    mat_plaster = song_material("LimePlaster", "plaster_wall", 0.38)
    mat_brick = song_material("GrayBrick", "grey_brick", 1.05)
    mat_wood = song_material("DarkTimber", "walnut_wood", 0.52)
    mat_door = song_material("DoorWood", "walnut_wood", 0.15)
    mat_tile = song_material("SlateTile", "roof_tile", 0.28)
    mat_stone = surface("ThresholdStone", (0.22, 0.20, 0.17), 0.89)
    # Store seamless mineral grain as image data so it survives GLB export.
    rng = np.random.default_rng(31)
    grain = np.zeros((512, 512))
    k = np.fft.fftfreq(512)
    radius2 = k[:, None]**2 + k[None, :]**2
    for scale in (0.013, 0.045, 0.18):
        noise = np.fft.fft2(rng.normal(size=grain.shape))
        band = np.fft.ifft2(noise * np.exp(-radius2 / scale**2)).real
        grain += band / band.std()
    pixels = np.ones((512, 512, 4), dtype=np.float32)
    pixels[:, :, :3] = (0.50, 0.48, 0.445) + grain[:, :, None] * 0.026
    pixels[:, :, :3] *= .88
    image = bpy.data.images.new("DressedStone", width=512, height=512, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    tree = mat_stone.node_tree
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tree.links.new(tex.outputs["Color"], tree.nodes.get("Principled BSDF").inputs["Base Color"])
    mat_paper = surface("WindowPaper", (0.38, 0.30, 0.205), 0.9)
    mat_bronze = surface("DarkBronze", (0.075, 0.043, 0.022), 0.4, 0.76)

    height_scale, frame_scale, pull_scale = .94, .88, .82
    W, D, H_wall = 5.18, 3.72, 2.51 * height_scale
    H_plinth = 0.36
    Z_floor = H_plinth
    ridge_z = Z_floor + H_wall + 1.225

    # 1. Stone plinth + 3-step stone stairs flanked by angled cheek walls (垂带)
    # Stagger the ashlar joints, with projecting foot and coping courses.
    mortar = surface("RecessedMortar", (0.155, 0.141, 0.119), 0.96)
    masonry = np.random.default_rng(1303)
    def blocks(length, count):
        cuts = np.linspace(-length/2, length/2, count+1)
        cuts[1:-1] += masonry.uniform(-.36, .36, count-1) * length/count
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            yield i, (a+b)/2, b-a-.004, masonry.uniform(.008, .019)

    def worn_stone(name, size, center, material, bevel):
        stone = add_box(name, size, center, material, bevel * 1.38)
        # Small losses along exposed arrises, keeping bed joints and grade intact.
        for v in stone.data.vertices:
            loss = masonry.uniform(.001, .009)
            v.co.x -= math.copysign(loss, v.co.x)
            v.co.y -= math.copysign(masonry.uniform(.001, .010), v.co.y)
            if v.co.z > 0:
                v.co.z -= masonry.uniform(0, .015)
        return stone

    z = 0.0
    for row, (depth, height, count) in enumerate(((0.15, 0.11, 14), (0.133, 0.12, 12),
                                                   (0.18, H_plinth - 0.23, 11))):
        width, length = W + 2 * depth, D + 2 * depth
        edging = 0.23
        bed_h = height - (.021 if row == 2 else 0)
        add_box(f"MortarBed_{row}", (width - 0.032, length - 0.032, bed_h),
                (0, 0, z + bed_h / 2), mortar)
        # Lay transverse slabs between the front and rear edging stones.
        span = length - 2 * edging
        for i, y, size, edge in blocks(span, count-2):
            worn_stone(f"Plinth_{row}_{i}", (width + masonry.uniform(-.018,.018), size, height - 0.003),
                    (0, y, z + height / 2), mat_stone, bevel=edge)
        for sign in (-1, 1):
            for i, x, size, edge in blocks(width, count):
                worn_stone(f"PlinthEdge_{row}_{sign}_{i}", (size, edging + masonry.uniform(-.014,.014), height - 0.003),
                        (x, sign * (length - edging) / 2, z + height / 2), mat_stone, bevel=edge)
        z += height

    landing = D / 2 + 0.18
    tread, rise, stair_w = 0.214, H_plinth / 3, 1.32
    for i in range(3):
        # Stacked slabs project slightly beyond the risers.
        run = (3 - i) * tread
        worn_stone(f"Step_{i}", (stair_w, run + .014, rise),
                (0, -landing - run / 2 + .007, (i + 0.5) * rise), mat_stone, bevel=.015)

    # A solid ramp on either side meets grade along its entire length.
    for sign in (-1, 1):
        cheek_width = 0.20
        front, back = -landing - 3 * tread - 0.045, -landing + 0.040
        section = [(front, 0), (back, 0), (back, H_plinth + .085),
                   (back - .075, H_plinth + .085), (front + .040, .125), (front, .115)]
        center = sign * (stair_w + cheek_width) / 2
        verts = [(center + offset, y, z) for offset in (-cheek_width / 2, cheek_width / 2)
                 for y, z in section]
        n = len(section)
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        for i in range(n):
            j = (i + 1) % n
            faces.append((i, j, j + n, i + n))
        mesh = bpy.data.meshes.new(f"StepCheek_{sign}")
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(mat_stone)
        cheek = bpy.data.objects.new(mesh.name, mesh)
        bpy.context.scene.collection.objects.link(cheek)
        bevel = cheek.modifiers.new("Dressed stone edges", "BEVEL")
        bevel.width, bevel.segments = 0.019, 3

    # 2. Main lime-plaster walls + grey-brick wainscot (with doorway gap!) + gable triangles
    add_box("MainWalls", (W - 0.12, D - 0.12, H_wall), (0, 0, Z_floor + H_wall * 0.5), mat_plaster)
    dado_h = 0.68
    jamb_axis = .725
    bay_width = W / 2 - .04 - jamb_axis
    bay_center = jamb_axis + bay_width / 2
    add_box("BrickWainscot_Back", (W - 0.08, 0.10, dado_h), (0, D * 0.5 - 0.08, Z_floor + dado_h * 0.5), mat_brick, bevel=0.008)
    for sx in (-1, 1):
        add_box(f"BrickWainscot_Side_{sx}", (0.10, D - 0.08, dado_h), (sx * (W * 0.5 - 0.08), 0, Z_floor + dado_h * 0.5), mat_brick, bevel=0.008)
        add_box(f"BrickWainscot_Front_{sx}", (bay_width, 0.10, dado_h), (sx * bay_center, -(D * 0.5 - 0.08), Z_floor + dado_h * 0.5), mat_brick, bevel=0.008)

    # One section governs the plaster infill, timber, sheathing and tile courses.
    span = D / 2 + 0.58
    half_width = W / 2 + 0.315
    wall_top = Z_floor + H_wall
    fall = ridge_z - (wall_top - 0.08)

    def roof_z(y):
        t = abs(y) / span
        return ridge_z - fall * (t + 0.185 * t * (1 - t))

    def finish_mesh(bm, name, material):
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        mesh.materials.append(material)
        return obj

    def sweep(bm, sections, smooth=(), *, ceramic=False):
        if ceramic:
            shift = (*tile_rng.uniform(-.32, .32, 2), 0.0)
        # Connect closed cross sections. Keep the lip edges crisp.
        previous = None
        for section in sections:
            ring = [bm.verts.new(point) for point in section]
            if ceramic:
                for vertex in ring:
                    vertex[tile_shift] = shift
            if previous is None:
                bm.faces.new(ring[::-1])
            else:
                for i in range(len(ring)):
                    j = (i + 1) % len(ring)
                    face = bm.faces.new((previous[i], previous[j], ring[j], ring[i]))
                    face.smooth = i in smooth
            previous = ring
        bm.faces.new(previous)

    gables = bmesh.new()
    for sx in (-1, 1):
        # Solid wall with a curved top embedded in the deck above the tie beam.
        xs = (sx * (W / 2 - 0.19), sx * (W / 2 - 0.06))
        sections = []
        for i in range(-12, 13):
            y = (D / 2 - 0.06) * i / 12
            sections.append([(x, y, z) for x, z in (
                (xs[0], wall_top), (xs[1], wall_top),
                (xs[1], roof_z(y) + 0.05 * (1 - abs(y) / span)**2 - 0.01),
                (xs[0], roof_z(y) + 0.04 * (1 - abs(y) / span)**2 - 0.01))])
        sweep(gables, sections)
    finish_mesh(gables, "GableInfill", mat_plaster)
    for sy in (-1, 1):
        top = roof_z(D / 2 - 0.03) - 0.035
        add_box(f"Frieze_{sy}", (W - 0.16, 0.10, top - wall_top + 0.02),
                (0, sy * (D / 2 - 0.10), (top + wall_top) / 2 - 0.01), mat_wood)

    # 3. Chunky square timber columns + stone bases + complete front/back/side timber framing
    col_xs = [-W * 0.5 + 0.04, -0.70, 0.70, W * 0.5 - 0.04]
    transom_z = Z_floor + H_wall - 0.32
    for y_sign in (-1, 1):
        yc = y_sign * (D * 0.5 - 0.03)
        axes = [col_xs[0], -jamb_axis, jamb_axis, col_xs[-1]] if y_sign < 0 else col_xs
        for i, xc in enumerate(axes):
            add_box(f"ColBase_{y_sign}_{i}", (0.275, 0.275, 0.105), (xc, yc, Z_floor + 0.0525), mat_stone, bevel=0.01)
            add_box(f"BaseNeck_{y_sign}_{i}", (.235, .235, .045),
                    (xc, yc, Z_floor + .1275), mat_stone, bevel=.008)
            add_box(f"Col_{y_sign}_{i}", (0.188, 0.188, H_wall - .15), (xc, yc, Z_floor + (H_wall + .15) * .5), mat_wood, bevel=0.008)
        add_box(f"EaveBeam_{y_sign}", (W + 0.12, 0.19, 0.175), (0, yc, Z_floor + H_wall - 0.05), mat_wood, bevel=0.008)
        add_box(f"TransomBeam_{y_sign}", (W + 0.06, 0.15, 0.135), (0, yc, transom_z), mat_wood, bevel=0.005)
        if y_sign == 1:
            add_box(f"SillBeam_{y_sign}", (W + 0.04, 0.13, 0.10), (0, yc, Z_floor + dado_h), mat_wood, bevel=0.005)
        else:
            for sx in (-1, 1):
                add_box(f"SillBeam_F_{sx}", (bay_width, 0.13, 0.10), (sx * bay_center, yc, Z_floor + dado_h), mat_wood, bevel=0.005)

    # Complete Side/Gable Timber Framing: dado beam, upper transom beam, eave tie-beam, mid-gable collar beam, 3 lower gable struts, upper king-post!
    collar_z = roof_z(0.95) - 0.11
    for x_sign in (-1, 1):
        xc = x_sign * (W * 0.5 - 0.03)
        add_box(f"SideSill_{x_sign}", (0.13, D + 0.02, 0.10), (xc, 0, Z_floor + dado_h), mat_wood, bevel=0.005)
        add_box(f"SideTransom_{x_sign}", (0.13, D + 0.02, 0.135), (xc, 0, transom_z), mat_wood, bevel=0.005)
        add_box(f"SideTie_{x_sign}", (0.175, D + 0.06, 0.175), (xc, 0, Z_floor + H_wall - 0.05), mat_wood, bevel=0.006)
        add_box(f"SideCollar_{x_sign}", (0.15, D * 0.56, 0.14), (xc, 0, collar_z), mat_wood, bevel=0.005)
        for sy in (-0.95, 0.0, 0.95):
            top = roof_z(sy) - 0.055 + 0.065 * (1 - abs(sy) / span)**2
            add_box(f"GableStrut_{x_sign}_{sy}", (0.135, 0.135, top - wall_top),
                    (xc, sy, (top + wall_top) / 2), mat_wood, bevel=0.004)

    # 4. Slimmer double-leaf wooden plank door with dark bronze ring pulls
    door_y = -D / 2
    door_h = 1.70 * height_scale
    clear = 0.94
    add_box("DoorRecess", (2 * jamb_axis - .16, 0.035, transom_z - Z_floor),
            (0, door_y + 0.081, Z_floor + (transom_z - Z_floor) / 2), mat_wood)
    # Bring the lintel infill forward to catch the softbox under the eaves.
    panel_bottom = Z_floor + door_h + .161 * frame_scale
    panel_top = transom_z - .0675
    add_box("DoorHeadInfill", (2 * jamb_axis - .19, .055, panel_top - panel_bottom),
            (0, door_y + .009, (panel_top + panel_bottom) / 2), mat_plaster, bevel=.003)
    # Fine bead inside the broad outer casing.
    for layer, inner, width, depth in (("Stop", clear / 2, 0.028, 0.124),
                                       ("Bead", 0.448, 0.019, 0.154),
                                       ("Reveal", 0.467, 0.024, 0.097),
                                       ("Fascia", 0.491, 0.061, 0.125),
                                       ("Casing", 0.552, 0.029, 0.167)):
        if layer != "Stop":
            inner = clear / 2 + (inner - .42) * frame_scale
        width *= frame_scale
        h = door_h + inner - clear / 2
        add_box(f"DoorLintel_{layer}", (2 * (inner + width), depth, width),
                (0, door_y, Z_floor + h + width / 2), mat_wood, bevel=0.004)
        for sign in (-1, 1):
            add_box(f"DoorJamb_{layer}_{sign}", (width, depth, h),
                    (sign * (inner + width / 2), door_y, Z_floor + h / 2), mat_wood, bevel=0.004)
    door_y += .038  # Recess both leaves and all bronze fittings together.
    for sign in (-1, 1):
        pitch_leaf = (clear / 2 - 0.006) / 4
        for i in range(4):
            px = sign * (0.006 + (i + 0.5) * pitch_leaf)
            add_box(f"DoorPlank_{sign}_{i}", (pitch_leaf - 0.003, 0.055, door_h),
                    (px, door_y + 0.006, Z_floor + door_h / 2), mat_door, bevel=0.003)
        x, z = sign * 0.086, Z_floor + 0.91 * height_scale
        facing = (math.pi / 2, 0, 0)
        add_cyl(f"RingPlate_{sign}", 0.045 * pull_scale, 0.014, (x, door_y - 0.028, z),
                mat_bronze, verts=24, rot=facing)
        add_cyl(f"RingPin_{sign}", 0.017 * pull_scale, 0.049, (x, door_y - 0.052, z),
                mat_bronze, rot=facing)
        bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=8,
            major_radius=0.049 * pull_scale, minor_radius=0.010 * pull_scale, rotation=facing,
            location=(x, door_y - 0.064, z - 0.045 * pull_scale))
        ring = bpy.context.object
        ring.name = f"DoorRing_{sign}"
        ring.data.materials.append(mat_bronze)

    # 5. Paired paper casements with close vertical bars and banded rails.
    vent = surface("VentShadow", (0.009, 0.006, 0.004), 0.95)
    def add_lattice_window(tag, center, w, h, side=False, paper=False):
        x, y, z = center
        h *= height_scale
        outward = 1 if side or y > 0 else -1

        def member(name, u, v, width, height, depth, offset, material=mat_wood):
            pos = (x + offset, y + u, z + v) if side else (x + u, y + outward * offset, z + v)
            size = (depth, width, height) if side else (width, depth, height)
            add_box(f"{tag}_{name}", size, pos, material, bevel=0.003)

        member("Backing", 0, 0, w, h, 0.042, 0, mat_paper if paper else vent)
        for sign in (-1, 1):
            member(f"Stile_{sign}", sign * w / 2, 0, 0.045, h, 0.08, 0.016)
            member(f"Rail_{sign}", 0, sign * h / 2, w + 0.045, 0.05, 0.085, 0.016)
        member("Sill", 0, -h / 2 - 0.035, w + 0.10, 0.038, 0.115, 0.025)
        cells = 12 if paper else 10
        for i in range(1, cells):
            thick = paper and i == cells // 2
            member(f"Bar_{i}", w * (i / cells - 0.5), 0, 0.036 if thick else 0.016,
                   h, 0.045 if thick else 0.032, 0.037)
        rails = (-.415, -.342, -.27, -.055, 0, .055, .27, .342, .415) if paper else (-0.3, -0.1, 0.1, 0.3)
        for i, frac in enumerate(rails):
            member(f"Cross_{i}", 0, h * frac, w, 0.016 if paper else 0.017, 0.028, 0.042)

    for wx in (-bay_center, bay_center):
        add_lattice_window(f"Front_{wx}", (wx, -D / 2 + 0.02, Z_floor + 1.45 * height_scale), 0.875, 1.095, paper=True)
    add_lattice_window("Back", (bay_center, D / 2 - 0.02, transom_z - 0.285), 0.73, 0.41)
    add_lattice_window("Side", (W / 2 - 0.02, 0, transom_z - 0.285), 0.72, 0.41, side=True)

    # 6. Concave roof with fine, lapped ceramic shells on a timber deck.
    timber, tiles, ridge = bmesh.new(), bmesh.new(), bmesh.new()
    tile_rng = np.random.default_rng(1919)
    tile_shift = tiles.verts.layers.float_vector.new("TileShift")
    bays, courses = 32, 14  # 33 barrel runs, with one pan between each pair
    pitch = (2 * half_width - 0.124) / bays
    centers = [(i - bays / 2) * pitch for i in range(bays + 1)]

    def round_section(radius, count=16):
        return [(radius * math.cos(math.tau * k / count),
                 radius * math.sin(math.tau * k / count)) for k in range(count)]

    def rectangle(width, bottom, top):
        return [(-width / 2, bottom), (width / 2, bottom),
                (width / 2, top), (-width / 2, top)]

    def along_slope(x, side, a, b, segments, profile):
        return [[(x + dx, side * y, roof_z(y) + dz) for dx, dz in profile]
                for y in (a + (b - a) * i / segments for i in range(segments + 1))]

    def shell(radius, angle, divisions, sign, height):
        angles = [angle * (2 * k / divisions - 1) for k in range(divisions + 1)]
        return [(r * math.sin(t), height + sign * r * math.cos(t))
                for r, arc in ((radius, angles), (radius - 0.009, angles[::-1]))
                for t in arc]

    barrel = shell(0.061, math.pi / 2, 14, 1, 0.040)
    pan = shell(pitch * 0.86, 0.68, 6, -1, pitch * 0.86 + 0.006)
    for side in (-1, 1):
        # Sample the transverse lift across the deck. A single full-width
        # board would interpolate the raised corners through the tile field.
        board_width = (2 * half_width - .05) / 64
        for board in range(64):
            sweep(timber, along_slope((board - 31.5) * board_width, side,
                                      0, span - .085, 24,
                                      rectangle(board_width, -.065, -.006)))
        for sx in (-1, 1):
            sweep(timber, along_slope(sx * (half_width - 0.058), side, 0,
                                      span - 0.035, 24, rectangle(0.106, -0.147, 0.012)))
            sweep(timber, along_slope(sx * (half_width - 0.048), side, 0,
                                      span - 0.017, 24, rectangle(0.123, -0.042, 0.006)))
        # Recessed fascia behind exposed rafter tips and a thin projecting drip ledge.
        for setback, depth, low, high in ((0.158, 0.071, -0.132, -0.045),
                                           (0.088, 0.065, -0.055, -0.011),
                                           (0.047, 0.054, -0.024, 0.004)):
            sweep(timber, along_slope(0, side, span - setback, span - setback + depth,
                                      1, rectangle(2 * half_width - 0.14, low, high)))
        for i, x in enumerate(centers):
            if i % 2 == 0:
                sweep(timber, along_slope(x, side, D / 2 - 0.15, span - 0.042, 5,
                                          [(dx, dz - 0.103) for dx, dz in round_section(0.041)]),
                      range(16))
            # The uphill tile overlaps the next tile. A small flared lip
            # catches the light at each joint without thickening the run.
            for row in range(courses):
                start = max(0, row * span / courses - 0.031)
                end = (row + 1) * span / courses
                for cx, profile, n in ((x, barrel, 14), (x + pitch / 2, pan, 6)):
                    if i == bays and profile is pan:
                        continue
                    sections = []
                    for t in (0, 0.55, 1):
                        y = start + t * (end - start)
                        if profile is barrel and row == courses - 1:
                            y += 0.026 * t
                        sections.append([(cx + dx * (1 + 0.078 * t), side * y,
                                          roof_z(y) + dz + 0.029 * t)
                                         for dx, dz in profile])
                    sweep(tiles, sections, set(range(2*n + 2)) - {n, 2*n + 1}, ceramic=True)

            # Circular eave discs with a raised rim and central boss.
            sections = []
            for d, r in ((-0.012, 0.054), (0.034, 0.059), (0.043, 0.056),
                         (0.043, 0.048), (0.032, 0.044), (0.032, 0.023),
                         (0.040, 0.019), (0.046, 0.011)):
                sections.append([(x + .90*dx, side * (span + .031 + .55*(d-.031)), roof_z(span) + .047 + .90*dz)
                                 for dx, dz in round_section(r, 24)])
            sweep(tiles, sections, ceramic=True)

    for y in (-D / 2, -0.95, 0, 0.95, D / 2):
        add_cyl(f"Purlin_{y}", 0.084, 2 * half_width - 0.12,
                (0, y, roof_z(y) - 0.125), mat_wood, verts=20, rot=(0, math.pi / 2, 0))

    # Carry the lift into the rake and tile field so the end reads as a
    # continuous gable silhouette instead of a finial rising above the deck.
    def lift(x):
        t = min(1.0, abs(x / half_width))
        return .8 * (0.031 * t**2 + 0.095 * t**8)

    for bm in (timber, tiles):
        for vertex in bm.verts:
            x, y, z = vertex.co
            vertex.co.z += (lift(x) * max(0.0, 1 - abs(y) / span)**2
                            + .056 * (abs(x)/half_width)**7 * (abs(y)/span)**3)

    def crest(x):
        return ridge_z + 0.169 + lift(x) + .8 * 0.035 * (abs(x) / half_width)**24

    stations = [half_width * i / 48 for i in range(-48, 49)]
    # Stepped bedding, projecting lower bead and recessed neck under the coping.
    edge = [(.078, -.23), (.108, -.091), (.119, -.083), (.119, -.065),
            (.109, -.058), (.081, -.058), (.081, -.025), (.099, -.018),
            (.099, -.008), (.088, .001)]
    profile = edge + [(-y, z) for y, z in reversed(edge)]
    sweep(ridge, [[(x, y * 1.12, crest(x) + z) for y, z in profile] for x in stations])
    # Individual crowned cap blocks with chamfered joints following the upsweep.
    cap = [(-.095, -.009), (.095, -.009), (.105, .002), (.105, .018),
           (.086, .032), (.045, .045), (0, .049), (-.045, .045),
           (-.086, .032), (-.105, .018), (-.105, .002)]
    step = 2 * (half_width + .024) / 21
    for i in range(21):
        start = (i - 10.5) * step
        sections = []
        for t, inset in ((0, .006), (.03, 0), (.33, 0), (.67, 0), (.97, 0), (1, .006)):
            x = start + step * t
            sections.append([(x, y * 1.12 * (1 - 8 * inset), crest(x) + z - inset) for y, z in cap])
        sweep(ridge, sections)
    finish_mesh(timber, "DeckRaftersAndBargeboards", mat_wood)
    mesh = finish_mesh(tiles, "BarrelsPansAndEaveDiscs", mat_tile).data
    # Bake small firing differences into shared maps for both Cycles and GLB.
    for tone, roughness in ((.91, 1.12), (.96, .93), (1.045, 1.07), (1.09, .89)):
        variant = mat_tile.copy()
        mesh.materials.append(variant)
        shader = variant.node_tree.nodes["Principled BSDF"]
        for socket, factor in (("Base Color", tone), ("Roughness", roughness)):
            node = shader.inputs[socket].links[0].from_node
            if socket == "Base Color":
                tint = node.inputs[7]
                tint.default_value = (*[v * tone for v in tint.default_value[:3]], 1)
                continue
            src = node.image
            data = np.empty(len(src.pixels), np.float32)
            src.pixels.foreach_get(data)
            data.reshape(-1, 4)[:, :3] *= factor
            node.image = src.copy()
            node.image.pixels.foreach_set(np.clip(data, 0, 1))
            node.image.pack()
    # Each shell has a constant seeded UV offset, including its end caps.
    offsets = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.attributes["TileShift"].data.foreach_get("vector", offsets.ravel())
    starts = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    indices = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", indices)
    slots = ((offsets[indices[starts], 0] + .32) * (5 / .64)).astype(np.int32)
    mesh.polygons.foreach_set("material_index", slots.clip(0, 4))
    finish_mesh(ridge, "SweptRidge", mat_tile)


def main():
    round_idx = 21
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        if "--round" in args:
            round_idx = int(args[args.index("--round") + 1])

    build_song_house()
    map_surfaces()
    base_dir = os.path.dirname(SCRIPT_DIR)
    out_dir = os.path.join(base_dir, "out")
    export_glb(os.path.join(out_dir, "song_house.glb"))
    # Render-only short-range occlusion keeps the exported PBR graph portable.
    for name, distance in (*[(m.name, .095) for m in bpy.data.materials if m.name.startswith("SlateTile")],
                           ("DarkTimber", .32),
                           ("LimePlaster", .42), ("DoorWood", .22), ("GrayBrick", .16)):
        tree = bpy.data.materials[name].node_tree
        base = tree.nodes["Principled BSDF"].inputs["Base Color"]
        ao = tree.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = distance
        tree.links.new(base.links[0].from_socket, ao.inputs["Color"])
        tree.links.new(ao.outputs["Color"], base)

    def light_house(scene):
        sun = scene.objects["StudioSun"].data
        sun.angle = math.radians(1.1)
        sun.energy = 6.45
        for name in ("FillLight", "RearFill", "KeyLight"):
            scene.objects[name].data.energy *= .78
        bpy.app.handlers.render_init.remove(light_house)

    bpy.app.handlers.render_init.append(light_house)
    render_turnaround_sheet(os.path.join(out_dir, f"song_house_r{round_idx}.png"), views="front_side_back_persp", res=768, samples=64, crisp_sun=True)


if __name__ == "__main__":
    main()
