import math
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector, Euler

OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "rolly_mouse.glb"

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def make_mat(name, hex_color, roughness=0.8, metallic=0.0, coat=0.0, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    c = int(hex_color.lstrip("#"), 16)
    r = ((c >> 16) & 255) / 255.0
    g = ((c >> 8) & 255) / 255.0
    b = (c & 255) / 255.0
    # sRGB to linear
    lin = tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (r, g, b))
    bsdf.inputs["Base Color"].default_value = (*lin, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*lin, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat

def add_uv_sphere(name, loc, scale, mat, rot=(0, 0, 0), subsurf=2, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    if parent:
        obj.parent = parent
    return obj

def add_torus(name, loc, major_r, minor_r, mat, rot=(0, 0, 0), subsurf=1, parent=None):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=32, minor_segments=16,
        major_radius=major_r, minor_radius=minor_r,
        location=loc, rotation=rot
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    if parent:
        obj.parent = parent
    return obj

def add_curve_tube(name, points, radii, mat, parent=None):
    curve_data = bpy.data.curves.new(name + "_curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 16
    curve_data.bevel_depth = 1.0
    curve_data.bevel_resolution = 6
    curve_data.use_fill_caps = True
    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(points) - 1)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        spline.points[i].radius = rad
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    mesh_obj = bpy.context.active_object
    for p in mesh_obj.data.polygons:
        p.use_smooth = True
    if parent:
        mesh_obj.parent = parent
    return mesh_obj

def make_pivot(name, loc):
    empty = bpy.data.objects.new(name, None)
    empty.location = loc
    bpy.context.collection.objects.link(empty)
    return empty

def join_children_to_pivot(pivot_name, children):
    loc = Vector(children[0].location)
    # Create a single mesh object whose origin is at the pivot
    bpy.ops.object.select_all(action="DESELECT")
    for obj in children:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = children[0]
    bpy.ops.object.convert(target="MESH")
    if len(children) > 1:
        bpy.ops.object.join()
    merged = bpy.context.active_object
    merged.name = pivot_name
    # Set origin to world_pivot
    return merged

def build():
    clear_scene()
    mats = {
        "fur": make_mat("FurWhite", "#faf6f0", roughness=0.82),
        "belly": make_mat("BellyCream", "#fffdf8", roughness=0.85),
        "ear_pink": make_mat("EarPink", "#f79ca4", roughness=0.62),
        "paw": make_mat("PawPink", "#ffb0a8", roughness=0.55),
        "nose": make_mat("NosePink", "#ff7c8a", roughness=0.25, coat=0.4),
        "eye_dark": make_mat("EyeDark", "#1a1218", roughness=0.05, coat=0.9),
        "eye_amber": make_mat("EyeAmber", "#e29622", roughness=0.08, coat=0.7),
        "eye_white": make_mat("EyeWhite", "#ffffff", roughness=0.1, emission=1.2),
        "scarf": make_mat("ScarfRed", "#e62632", roughness=0.78),
        "gold": make_mat("ScarfGold", "#f8cf58", roughness=0.60),
        "blush": make_mat("BlushPink", "#f58a92", roughness=0.75),
        "whisker": make_mat("WhiskerDark", "#4a3838", roughness=0.6),
    }

    pivots = {}

    def build_part(name, pivot_loc, builder_fn):
        objs = builder_fn()
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.convert(target="MESH")
        if len(objs) > 1:
            bpy.ops.object.join()
        merged = bpy.context.active_object
        merged.name = name
        # Move origin to pivot_loc
        bpy.context.scene.cursor.location = pivot_loc
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
        pivots[name] = merged
        return merged

    # 1. Body (chubby pear torso + cream belly)
    build_part("Body", (0, 0, 0.21), lambda: [
        add_uv_sphere("b_torso", (0, 0, 0.21), (0.19, 0.20, 0.21), mats["fur"], subsurf=2),
        add_uv_sphere("b_belly", (0, 0.08, 0.19), (0.145, 0.14, 0.17), mats["belly"], subsurf=2),
    ])

    # 2. Head (big chibi round head, puffy cheeks, short cute snout, big Pixar eyes)
    def make_head():
        items = [
            add_uv_sphere("h_skull", (0, 0.02, 0.48), (0.22, 0.21, 0.19), mats["fur"], subsurf=2),
            add_uv_sphere("h_muzzle", (0, 0.19, 0.44), (0.105, 0.095, 0.078), mats["belly"], subsurf=2),
            add_uv_sphere("h_nose", (0, 0.275, 0.465), (0.028, 0.024, 0.022), mats["nose"], subsurf=1),
        ]
        for s in (-1, 1):
            items.append(add_uv_sphere(f"h_cheek_{s}", (s*0.125, 0.12, 0.44), (0.095, 0.085, 0.075), mats["fur"], subsurf=2))
            items.append(add_uv_sphere(f"h_blush_{s}", (s*0.145, 0.175, 0.435), (0.038, 0.018, 0.024), mats["blush"], subsurf=1))
            # Big glossy Pixar eyes
            ex, ey, ez = s * 0.095, 0.178, 0.515
            items.append(add_uv_sphere(f"e_base_{s}", (ex, ey, ez), (0.052, 0.042, 0.054), mats["eye_dark"], subsurf=1))
            items.append(add_uv_sphere(f"e_iris_{s}", (ex - s*0.004, ey + 0.014, ez + 0.002), (0.040, 0.034, 0.042), mats["eye_amber"], subsurf=1))
            items.append(add_uv_sphere(f"e_pupil_{s}", (ex - s*0.006, ey + 0.022, ez + 0.003), (0.026, 0.026, 0.028), mats["eye_dark"], subsurf=1))
            items.append(add_uv_sphere(f"e_hi1_{s}", (ex - s*0.014, ey + 0.034, ez + 0.018), (0.011, 0.009, 0.012), mats["eye_white"], subsurf=0))
            items.append(add_uv_sphere(f"e_hi2_{s}", (ex + s*0.012, ey + 0.032, ez - 0.006), (0.005, 0.005, 0.006), mats["eye_white"], subsurf=0))
            # Delicate brow & whiskers
            items.append(add_curve_tube(f"brow_{s}", [(s*0.055, 0.175, 0.575), (s*0.095, 0.168, 0.588), (s*0.135, 0.145, 0.575)], [0.004, 0.007, 0.003], mats["whisker"]))
            for j in (-1, 0, 1):
                items.append(add_curve_tube(f"wh_{s}_{j}", [(s*0.065, 0.22, 0.44 + j*0.012), (s*0.17, 0.20, 0.44 + j*0.022), (s*0.25, 0.16, 0.435 + j*0.032)], [0.0022, 0.0018, 0.0008], mats["whisker"]))
        return items
    build_part("Head", (0, 0.02, 0.40), make_head)

    # 3. Ears (giant round saucer ears with soft pink inner cups)
    for s, side in ((-1, "L"), (1, "R")):
        def make_ear(sign=s):
            cx, cy, cz = sign * 0.175, 0.0, 0.645
            rot = (0.18, sign * -0.35, sign * 0.22)
            outer = add_uv_sphere(f"ear_out_{sign}", (cx, cy, cz), (0.135, 0.038, 0.138), mats["fur"], rot=rot, subsurf=2)
            inner = add_uv_sphere(f"ear_in_{sign}", (cx, cy + 0.018, cz - 0.004), (0.098, 0.026, 0.102), mats["ear_pink"], rot=rot, subsurf=2)
            return [outer, inner]
        build_part("Ear" + side, (s * 0.145, 0.01, 0.60), make_ear)

    # 4. Scarf + Twin Ribbons
    build_part("Scarf", (0, 0, 0.36), lambda: [
        add_torus("sc_ring", (0, 0.01, 0.365), 0.145, 0.042, mats["scarf"], rot=(0.12, 0, 0), subsurf=1),
        add_uv_sphere("sc_knot", (0, -0.145, 0.355), (0.045, 0.038, 0.042), mats["scarf"], subsurf=1),
    ])
    for s, side in ((-1, "L"), (1, "R")):
        build_part("ScarfTail" + side, (s * 0.025, -0.155, 0.355), lambda sign=s: [
            add_curve_tube(f"st_{sign}", [(sign*0.025, -0.155, 0.355), (sign*0.06, -0.22, 0.31), (sign*0.10, -0.29, 0.25)], [0.022, 0.028, 0.024], mats["scarf"]),
            add_uv_sphere(f"st_stripe_{sign}", (sign*0.09, -0.27, 0.265), (0.026, 0.012, 0.012), mats["gold"], subsurf=0),
        ])

    # 5. Arms (chubby plush arms at chest level, bipedal)
    for s, side in ((-1, "L"), (1, "R")):
        build_part("Arm" + side, (s * 0.16, 0.04, 0.30), lambda sign=s: [
            add_curve_tube(f"arm_t_{sign}", [(sign*0.15, 0.02, 0.305), (sign*0.20, 0.05, 0.275), (sign*0.23, 0.08, 0.245)], [0.042, 0.038, 0.028], mats["fur"]),
            add_uv_sphere(f"hand_{sign}", (sign*0.24, 0.09, 0.238), (0.032, 0.028, 0.026), mats["paw"], subsurf=1),
        ])

    # 6. Legs (chubby thighs + pink feet + 3 toes, grounded at z = 0)
    for s, side in ((-1, "L"), (1, "R")):
        def make_leg(sign=s):
            items = [
                add_curve_tube(f"leg_t_{sign}", [(sign*0.11, -0.02, 0.155), (sign*0.115, 0.0, 0.08), (sign*0.115, 0.02, 0.035)], [0.064, 0.048, 0.032], mats["fur"]),
                add_uv_sphere(f"foot_{sign}", (sign*0.115, 0.045, 0.024), (0.050, 0.072, 0.024), mats["paw"], subsurf=1),
            ]
            for j in (-1, 0, 1):
                items.append(add_uv_sphere(f"toe_{sign}_{j}", (sign*0.115 + j*0.022, 0.112 - abs(j)*0.008, 0.018), (0.015, 0.022, 0.015), mats["paw"], subsurf=1))
            return items
        build_part("Leg" + side, (s * 0.11, -0.02, 0.15), make_leg)

    # 7. Tail (smooth curled J-hook pink tail)
    build_part("Tail", (0, -0.175, 0.14), lambda: [
        add_curve_tube("tail_tube", [
            (0, -0.175, 0.14), (0.02, -0.26, 0.11), (0.09, -0.34, 0.10),
            (0.16, -0.37, 0.15), (0.17, -0.35, 0.23), (0.13, -0.32, 0.27)
        ], [0.024, 0.020, 0.016, 0.014, 0.011, 0.007], mats["paw"]),
    ])

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(OUTPUT),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
    )
    print(f"Exported chibi Pixar Rolly mouse to {OUTPUT} ({OUTPUT.stat().st_size} bytes)")

if __name__ == "__main__":
    build()
