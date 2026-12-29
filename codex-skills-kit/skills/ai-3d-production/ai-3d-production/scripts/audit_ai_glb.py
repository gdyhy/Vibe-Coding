"""Blender headless automatic QA & 4-view turnaround audit for Hunyuan3D / TRELLIS GLB models."""
import argparse
import json
import math
import sys
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

def configure_cycles_device(scene):
    scene.render.engine = "CYCLES"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("OPTIX", "CUDA"):
            try:
                devices = prefs.get_devices_for_type(backend)
            except Exception:
                devices = []
            if devices:
                prefs.compute_device_type = backend
                enabled = False
                for dev in devices:
                    if dev.type == backend:
                        dev.use = True
                        enabled = True
                if enabled:
                    scene.cycles.device = "GPU"
                    return f"GPU:{backend}"
    except Exception:
        pass
    scene.cycles.device = "CPU"
    return "CPU"

def render_4_views(scene, center, dims, out_dir, size):
    span = max(dims.x, dims.y, dims.z, 0.1)
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    scene.world = bpy.data.worlds.new("AuditWorld")
    scene.world.color = (0.45, 0.45, 0.45)
    dev = configure_cycles_device(scene)
    scene.cycles.samples = 4
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"

    cam_data = bpy.data.cameras.new("AuditCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = span * 1.25
    cam_data.clip_start = span * 0.001
    cam_data.clip_end = span * 10.0
    cam_obj = bpy.data.objects.new("AuditCam", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    for i, pos in enumerate([(-2, -4, 5), (4, 1, 2), (-1, 3, 4)]):
        light = bpy.data.lights.new(f"Studio_{i}", "AREA")
        light.energy = (span ** 2) * [280, 155, 90][i]
        light.size = span * 3
        lamp = bpy.data.objects.new(f"Studio_{i}", light)
        lamp.location = center + Vector(pos) * span
        lamp.rotation_euler = (center - lamp.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)

    views = {
        "front": center + Vector((0, span * 2.2, 0)),
        "back": center + Vector((0, -span * 2.2, 0)),
        "right": center + Vector((span * 2.2, 0, 0)),
        "iso": center + Vector((span * 1.6, span * 1.6, span * 1.1)),
    }
    rendered = {}
    for name, loc in views.items():
        cam_obj.location = loc
        cam_obj.rotation_euler = (center - loc).to_track_quat("-Z", "Y").to_euler()
        out_path = out_dir / f"{name}.png"
        scene.render.filepath = str(out_path)
        bpy.ops.render.render(write_still=True)
        rendered[name] = str(out_path)
    return dev, rendered

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("glb", help="Path to input .glb/.gltf")
    ap.add_argument("--out", required=True, help="Output audit directory")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args(argv)

    glb_path = Path(args.glb).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))

    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH" and o.data.polygons]
    armatures = [o for o in scene.objects if o.type == "ARMATURE"]
    warnings, errors = [], []

    if not meshes:
        errors.append("No mesh geometry found in GLB.")

    all_pts = []
    mesh_reports = []
    skin_reports = []

    for o in meshes:
        vs = [o.matrix_world @ v.co for v in o.data.vertices]
        if not all(math.isfinite(c) for p in vs for c in p):
            errors.append(f"Non-finite vertex coordinates in {o.name}")
        all_pts.extend(vs)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        open_edges = sum(1 for e in bm.edges if not e.is_manifold)
        tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
        bm.free()

        if open_edges > 0:
            warnings.append(f"{o.name}: {open_edges} open/UV-split edges (do NOT run blind remove_small_islands)")

        ys = [p.y for p in vs]
        min_y, max_y = min(ys), max(ys)
        front_z = [p.z for p in vs if p.y > max_y - 0.03]
        rear_z = [p.z for p in vs if p.y < min_y + 0.03]

        mesh_reports.append({
            "name": o.name,
            "vertices": len(vs),
            "triangles": tris,
            "uv_layers": len(o.data.uv_layers),
            "materials": len(o.data.materials),
            "open_or_uv_split_edges": open_edges,
            "min_y": round(min_y, 3),
            "max_y": round(max_y, 3),
            "front_max_y_avg_z": round(sum(front_z) / len(front_z), 3) if front_z else None,
            "rear_min_y_avg_z": round(sum(rear_z) / len(rear_z), 3) if rear_z else None,
        })

        if o.vertex_groups:
            unweighted = 0
            dom = {vg.name: 0 for vg in o.vertex_groups}
            idx_to_name = {vg.index: vg.name for vg in o.vertex_groups}
            for v in o.data.vertices:
                if not v.groups:
                    unweighted += 1
                    continue
                for g in v.groups:
                    if g.weight >= 0.5 and g.group in idx_to_name:
                        dom[idx_to_name[g.group]] += 1
            if unweighted > 0:
                errors.append(f"{o.name}: {unweighted} unweighted vertices (skinning spike risk)")
            for bname, cnt in dom.items():
                if cnt < 10:
                    warnings.append(f"Bone {bname} has only {cnt} dominant vertices (w>=0.5)")
            skin_reports.append({"mesh": o.name, "unweighted": unweighted, "dominant_verts_per_bone": dom})

    lo = Vector(map(min, zip(*all_pts))) if all_pts else Vector((0, 0, 0))
    hi = Vector(map(max, zip(*all_pts))) if all_pts else Vector((0, 0, 0))
    dims = hi - lo
    center = (hi + lo) * 0.5

    if dims.x > 2.0 * max(dims.z, 0.01):
        warnings.append(f"Wide aspect ratio dx={dims.x:.2f} > 2*dz={dims.z:.2f} (possible multi-view sheet artifact)")
    if abs(lo.z) > 0.02:
        warnings.append(f"Not grounded at Z=0 (min_z={lo.z:.3f})")
    if max(dims.x, dims.y, dims.z) > 10.0 or max(dims.x, dims.y, dims.z) < 0.05:
        warnings.append(f"Extreme scale dims=({dims.x:.3f}, {dims.y:.3f}, {dims.z:.3f})")

    render_info = {}
    if not args.no_render and meshes:
        dev, rendered = render_4_views(scene, center, dims, out_dir, args.size)
        render_info = {"device": dev, "views": rendered}

    verdict = "FAIL" if errors else ("WARN" if warnings else "PASS")
    report = {
        "glb": str(glb_path),
        "verdict": verdict,
        "bounds_min": [round(lo.x, 4), round(lo.y, 4), round(lo.z, 4)],
        "bounds_max": [round(hi.x, 4), round(hi.y, 4), round(hi.z, 4)],
        "dims": [round(dims.x, 4), round(dims.y, 4), round(dims.z, 4)],
        "armatures": [{"name": a.name, "bones": [b.name for b in a.data.bones]} for a in armatures],
        "meshes": mesh_reports,
        "skinning": skin_reports,
        "warnings": warnings,
        "errors": errors,
        "renders": render_info,
    }
    report_path = out_dir / "audit_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"AUDIT_VERDICT={verdict} | dims={report['dims']} | warnings={len(warnings)} | errors={len(errors)} | report={report_path}")
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
