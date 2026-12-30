"""Prepare the commoner GLB in background Blender. Coordinates below are metres."""
from pathlib import Path
import bpy, bmesh
from math import pi
from mathutils import Vector

out = Path(__file__).resolve().parents[1] / "out_tpose_commoner"
ops = bpy.ops
ops.wm.read_factory_settings(use_empty=True)
ops.import_scene.gltf(filepath=str(out / "raw_tpose.glb"))
scene = bpy.context.scene
obj, = [o for o in scene.objects if o.type == 'MESH']
bpy.context.view_layer.objects.active = obj
mesh = obj.data
uv_count = len(mesh.uv_layers)
assert uv_count and obj.dimensions.x > obj.dimensions.y

def normalize():
    ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.update()
    lo, hi = Vector(obj.bound_box[0]), Vector(obj.bound_box[6])
    k = 1.62 / (hi.z - lo.z)
    obj.scale = (k,) * 3
    obj.location = (-k*(lo.x+hi.x)/2, -k*(lo.y+hi.y)/2, -k*lo.z)
    ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.context.view_layer.update()

def inspect(stage):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    if stage == 'clean':
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-6)
        bmesh.ops.dissolve_degenerate(bm, edges=list(bm.edges), dist=1e-7)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bmesh.ops.delete(bm, geom=[e for e in bm.edges if e.is_wire], context='EDGES')
        defects = {v for e in bm.edges if not e.is_manifold for v in e.verts}
        if defects:
            print("Local repair vertices",len(defects),flush=True)
            assert len(defects)<100
            bmesh.ops.delete(bm,geom=list(defects),context="VERTS")
        holes = [e for e in bm.edges if e.is_boundary]
        if holes:
            bmesh.ops.holes_fill(bm, edges=holes, sides=64)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
        bm.to_mesh(mesh)
        mesh.update()
    if stage == "final":
        # Two coincident opposite triangles can appear closed but lose a face on FBX import.
        pairs = [f for f in bm.faces if len({g for e in f.edges for g in e.link_faces}) == 2]
        print("Isolated paired faces",len(pairs))
        if pairs:
            bmesh.ops.delete(bm,geom=pairs,context="FACES")
            bm.to_mesh(mesh)
            mesh.update()
    # Count edges entering the measured empty region below each sleeve.
    counts = [0, 0]
    bad = 0
    for e in bm.edges:
        bad += not e.is_manifold
        a,b = (v.co for v in e.verts)
        if max(a.z,b.z) < 1.01 or min(a.z,b.z) > 1.135:
            continue
        for t in (0,.25,.5,.75,1):
            x,y,z = a.lerp(b,t)
            if .18 < abs(x) < .36 and 1.01 < z < 1.135:
                counts[int(x<0)] += 1
                break
    print(stage, 'faces',len(bm.faces),'nonmanifold edges',bad,
          'armpit edges L(+X) R(-X)',counts,flush=True)
    bm.free()

normalize()
inspect('clean')
group = obj.vertex_groups.new(name='Collapse')
group.add(range(len(mesh.vertices)),1.0,'REPLACE')
detail = [v.index for v in mesh.vertices if v.co.z > 1.345 or abs(v.co.x) > .635]
group.add(detail,.12,'REPLACE')
mod = obj.modifiers.new('Reduce','DECIMATE')
mod.decimate_type = 'COLLAPSE'
mod.ratio = 45000 / len(mesh.loop_triangles)
mod.vertex_group = group.name
mod.vertex_group_factor = 2
mod.use_collapse_triangulate = True
ops.object.modifier_apply(modifier=mod.name)
obj.vertex_groups.remove(obj.vertex_groups['Collapse'])
normalize()
inspect('final')
print('BBox metres',obj.dimensions[:],'min Z',obj.bound_box[0][2],flush=True)
assert len(mesh.uv_layers)==uv_count
mat = mesh.materials[0]
tree = mat.node_tree
shader = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
base = shader.inputs['Base Color'].links[0].from_node
images = [n for n in tree.nodes if n.type=='TEX_IMAGE']
for n in images:
    im = n.image
    assert tuple(im.size)==(4096,4096)
    ext = '.png' if im.packed_file.data.startswith(b'\x89PNG') else '.jpg'
    im.filepath_raw = '//' + im.name + ext
    print(im.name, [l.to_node.type for l in n.outputs[0].links],flush=True)
# FBX exporter only follows direct texture connections. Retain the packed ORM bytes.
for n in images:
    if any(l.to_node.type=='SEPARATE_COLOR' for l in n.outputs[0].links):
        tree.links.new(n.outputs[0],shader.inputs['Roughness'])
fbx = out / 'tpose_for_mixamo.fbx'
ops.export_scene.fbx(filepath=str(fbx),object_types={'MESH'},use_selection=True,
                     path_mode='COPY',embed_textures=True,bake_anim=False,
                     axis_forward='-Y',axis_up='Z')
blob = fbx.read_bytes()
print('Embedded originals', [n.image.packed_file.data in blob for n in images],flush=True)

# Four linked instances share the same lighting and orthographic scale.
tree.nodes.active = base
for i,angle in enumerate((0,pi/2,pi,pi/4)):
    view = obj.copy()
    scene.collection.objects.link(view)
    view.rotation_mode = 'XYZ'
    view.rotation_euler.z = angle
    view.location = ((i%2-.5)*1.78,0,-(i//2)*1.78)
obj.hide_render = True
ops.object.camera_add(location=(0,-6,-.08),rotation=(pi/2,0,0))
scene.camera = bpy.context.object
scene.camera.data.type = 'ORTHO'
scene.camera.data.ortho_scale = 3.56
scene.render.engine = 'BLENDER_WORKBENCH'
shade = scene.display.shading
shade.light = 'STUDIO'
shade.color_type = 'TEXTURE'
shade.show_specular_highlight = False
scene.world = bpy.data.worlds.new('Background')
scene.world.color = (.65,.67,.7)
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = scene.render.resolution_y = 2048
scene.render.resolution_percentage = 100
scene.render.filepath = str(out / 'raw_tpose_audit.png')
ops.render.render(write_still=True)




