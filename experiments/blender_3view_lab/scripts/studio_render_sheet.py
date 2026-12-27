import os
import math
import bpy
import numpy as np
from mathutils import Vector


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def center_and_ground_meshes():
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and not o.is_shadow_catcher]
    if not meshes:
        return Vector((0, 0, 0)), Vector((1, 1, 1))
    bpy.context.view_layer.update()
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in meshes:
        for corner in o.bound_box:
            wc = o.matrix_world @ Vector(corner)
            mn.x = min(mn.x, wc.x)
            mn.y = min(mn.y, wc.y)
            mn.z = min(mn.z, wc.z)
            mx.x = max(mx.x, wc.x)
            mx.y = max(mx.y, wc.y)
            mx.z = max(mx.z, wc.z)
    cx = (mn.x + mx.x) * 0.5
    cy = (mn.y + mx.y) * 0.5
    dz = -mn.z
    for o in meshes:
        if o.parent is None:
            o.location.x -= cx
            o.location.y -= cy
            o.location.z += dz
    bpy.context.view_layer.update()
    size = mx - mn
    center = Vector((0.0, 0.0, size.z * 0.5))
    return center, size


def export_glb(filepath):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and not o.is_shadow_catcher:
            o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
    )


def _setup_cycles(samples=64, res=768):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dev_type in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = dev_type
                prefs.get_devices()
                devs = [d for d in prefs.devices if d.type == dev_type]
                if devs:
                    for d in devs:
                        d.use = True
                    scene.cycles.device = "GPU"
                    break
            except Exception:
                continue
    except Exception:
        scene.cycles.device = "CPU"

    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.film_transparent = True
    scene.view_settings.exposure = -0.72
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.085, 0.092, 0.104, 1.0)
        bg.inputs[1].default_value = 1.65


def _add_area_light(name, loc, target, energy, size, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name=name, type="AREA")
    ld.energy = energy
    ld.size = size
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = loc
    direction = Vector(target) - Vector(loc)
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lo


def _add_sun_light(name, loc, target, energy=3.2, angle_deg=10.0, color=(1.0, 0.97, 0.92)):
    ld = bpy.data.lights.new(name=name, type="SUN")
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = loc
    direction = Vector(target) - Vector(loc)
    lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lo


def render_turnaround_sheet(out_png, views="front_side_back_persp", res=768, samples=64, *, crisp_sun=False):
    out_png = os.path.abspath(out_png)
    view_dir = os.path.splitext(out_png)[0] + "_views"
    os.makedirs(view_dir, exist_ok=True)
    center, size = center_and_ground_meshes()
    max_dim = max(size.x, size.y, size.z, 0.1)
    dist = max_dim * 2.2
    _setup_cycles(samples=samples, res=res)

    # Shadow-catcher ground plane for contact shadows
    bpy.ops.mesh.primitive_plane_add(size=max_dim * 6.0, location=(0.0, 0.0, 0.0))
    sc_plane = bpy.context.active_object
    sc_plane.name = "StudioShadowCatcher"
    sc_plane.is_shadow_catcher = True

    # Directional sun + 3-point soft studio lights
    _add_sun_light("StudioSun", (dist * 0.8, -dist * 1.0, dist * 1.2), center, energy=5.7 if crisp_sun else 2.85,
                   angle_deg=1.8 if crisp_sun else 16.0)
    scale_e = (max_dim ** 2) * (20.0 if crisp_sun else 28.0)
    _add_area_light("KeyLight", (center.x + dist * 0.9, center.y - dist * 1.1, center.z + dist * 0.9), center, scale_e * 1.9, max_dim * 1.4, (1.0, 0.97, 0.92))
    _add_area_light("FillLight", (center.x - dist * 1.1, center.y - dist * 0.7, center.z + dist * 0.4), center, scale_e * 1.23, max_dim * 1.8, (0.88, 0.94, 1.0))
    _add_area_light("RimLight", (center.x + dist * 0.3, center.y + dist * 1.2, center.z + dist * 0.8), center, scale_e * 1.2, max_dim * 1.2, (0.95, 0.98, 1.0))

    # Broad, low rear softbox reaches under the eaves. Aim straight at the
    # wall to keep both outer bays at the same exposure.
    _add_area_light("RearFill", (0, dist * 0.86, center.z + max_dim * 0.42),
                    center, scale_e * 2.15, max_dim * 1.85, (1.0, 0.97, 0.93))

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.clip_start = 0.01
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # Match the reference plate: equal world scale across the three
    # elevations, a narrower side panel, and a larger long-lens portrait.
    # Render only the occupied bands and add the quiet margins in memory.
    unit = max_dim * 1.115
    side_ratio = min(1.0, size.y / max_dim + 0.09)
    ortho_h = round(res * max(0.84, size.z / unit + 0.12))
    hero_w = round(res * 1.78)
    hero_h = round(hero_w * max(0.85, size.z / max_dim + 0.17))
    eye = center + Vector((1.58, -2.95, 0.59)) * max_dim
    view_defs = [
        ("front", (0, -dist, center.z), res, ortho_h),
        ("side", (dist, 0, center.z), round(res * side_ratio), ortho_h),
        ("back", (0, dist, center.z), res, ortho_h),
        ("persp", eye, hero_w, hero_h),
    ]
    sw = sum(v[2] for v in view_defs)
    sh = max(round(sw * 9 / 16), hero_h)
    stitched = np.empty((sh, sw, 4), dtype=np.float32)
    stitched[:] = (0.292, 0.304, 0.318, 1.0)
    render = bpy.context.scene.render
    x = 0
    for name, loc, w, h in view_defs:
        render.resolution_x, render.resolution_y = w, h
        cam_data.type = "PERSP" if name == "persp" else "ORTHO"
        cam_data.ortho_scale = unit * w / res
        cam_data.lens = 84.0
        cam_obj.location = loc
        cam_obj.rotation_euler = (center - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        render.filepath = os.path.join(view_dir, name + ".png")
        bpy.ops.render.render(write_still=True)

        # Loaded byte PNGs have straight alpha. The output is also a byte image.
        # Composite the shadow catcher over the same grey as the margins.
        img = bpy.data.images.load(render.filepath, check_existing=False)
        pixels = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(pixels)
        panel = pixels.reshape((h, w, 4))
        y = max(0, round(sh * 0.48 - h / 2))
        region = stitched[y:y + h, x:x + w, :3]
        alpha = panel[:, :, 3:4]
        if name == "persp":
            alpha[:] = np.clip((alpha - 0.18) / 0.82, 0, 1)
            # Feather the far reaches of the shadow plane into the backdrop.
            yy, xx = np.ogrid[:h, :w]
            edge = np.minimum(np.minimum(yy, h - 1 - yy), np.minimum(xx, w - 1 - xx))
            alpha *= np.clip(edge[:, :, None] / (0.065 * w), 0, 1)
        # A ground-level orthographic camera sees the floor edge-on. Build a
        # soft contact shadow from the lowest opaque pixel in each column.
        opaque = alpha[:, :, 0] > 0.95
        bottom = opaque.argmax(axis=0)
        distance = np.arange(h)[:, None] - bottom
        contact = np.exp(-np.maximum(-distance, 0) / (w * 0.013))
        contact *= (distance <= 0) & opaque.any(axis=0)
        radius = max(1, round(w * 0.022))
        for _ in range(2):
            sums = np.pad(contact, ((0, 0), (radius + 1, radius))).cumsum(axis=1)
            contact = (sums[:, 2*radius+1:] - sums[:, :-2*radius-1]) / (2*radius+1)
        region *= 1 - 0.36 * contact[:, :, None]
        region *= 1.0 - alpha
        region += panel[:, :, :3] * alpha
        bpy.data.images.remove(img)
        x += w

    out_img = bpy.data.images.new("StitchedSheet", width=sw, height=sh, alpha=True)
    out_img.pixels.foreach_set(stitched.ravel())
    out_img.filepath_raw = out_png
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)
