"""Blender background only. Read one standalone source; stage a new package."""
import argparse, sys, json, hashlib, shutil, re, math, uuid, datetime
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576), b''):
            h.update(block)
    return h.hexdigest()

def clean_degenerate_meshes(scene):
    for o in scene.objects:
        if o.type!='MESH' or o.hide_render or not o.data.polygons:
            continue
        bm=bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.dissolve_degenerate(bm,dist=1e-6,edges=bm.edges)
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()

def inspect(scene):
    deps=bpy.context.evaluated_depsgraph_get()
    points=[]; rows=[]
    for o in scene.objects:
        if o.type not in {'MESH','CURVE','SURFACE','FONT','META'} or o.hide_render:
            continue
        ev=o.evaluated_get(deps)
        mesh=ev.to_mesh()
        try:
            if not mesh.polygons:
                continue
            require(all(math.isfinite(n) for v in mesh.vertices for n in v.co),'Invalid coordinates')
            points.extend(ev.matrix_world @ Vector(p) for p in ev.bound_box)
            bm=bmesh.new()
            bm.from_mesh(mesh)
            rows.append(dict(name=o.name,triangles=sum(len(p.vertices)-2 for p in mesh.polygons),
                empty_faces=sum(f.calc_area()<=1e-12 for f in bm.faces),
                open_or_nonmanifold=sum(not e.is_manifold for e in bm.edges),
                inconsistent_winding=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
                close_vertices=len(bmesh.ops.find_doubles(bm,verts=list(bm.verts),dist=1e-6)['targetmap']),
                uv=bool(mesh.uv_layers),materials=len(mesh.materials)))
            bm.free()
        finally:
            ev.to_mesh_clear()
    require(rows,'No evaluated geometry. Realize instances before packing.')
    lo=Vector(map(min,zip(*points))); hi=Vector(map(max,zip(*points)))
    return rows,(hi+lo)/2,hi-lo

def configure_cycles_device(scene,mode):
    scene.render.engine='CYCLES'
    if mode=='cpu':
        scene.cycles.device='CPU'
        return 'CPU'
    try:
        prefs=bpy.context.preferences.addons['cycles'].preferences
        for backend in ('OPTIX','CUDA'):
            try:
                devices=prefs.get_devices_for_type(backend)
            except Exception:
                devices=[]
            if devices:
                prefs.compute_device_type=backend
                enabled=False
                for dev in devices:
                    if dev.type==backend:
                        dev.use=True
                        enabled=True
                if enabled:
                    scene.cycles.device='GPU'
                    return f'GPU:{backend}'
    except Exception:
        pass
    scene.cycles.device='CPU'
    return 'CPU'

def render(scene,center,dims,out,size,device_mode='auto',render_iso=False,allow_thin_side=False):
    # Preview rig exists only after saving both deliverables.
    span=max(dims)
    thin_axes=set()
    if allow_thin_side:
        if dims.y/span<0.005: thin_axes.add('front')
        if dims.x/span<0.005: thin_axes.add('right')
        if dims.z/span<0.005: thin_axes.add('top')
    for obj in scene.objects:
        if obj.type=='LIGHT':
            obj.hide_render=True
    scene.world=bpy.data.worlds.new('Neutral')
    scene.world.color=(0.45,)*3
    active_dev=configure_cycles_device(scene,device_mode)
    print('RENDER_DEVICE',active_dev)
    scene.cycles.samples=4
    scene.cycles.use_denoising=True
    scene.render.use_compositing=False
    scene.render.use_sequencer=False
    scene.render.use_border=False
    scene.render.use_multiview=False
    scene.render.film_transparent=True
    scene.render.resolution_x=scene.render.resolution_y=size
    scene.render.resolution_percentage=100
    scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.image_settings.color_depth='8'
    cam=bpy.data.cameras.new('Ortho')
    cam.type='ORTHO';cam.ortho_scale=span*1.18
    cam.clip_start=span*.001;cam.clip_end=span*10
    ob=bpy.data.objects.new('Ortho',cam)
    scene.collection.objects.link(ob);scene.camera=ob
    for i,pos in enumerate([(-2,-4,5),(4,1,2),(-1,3,4)]):
        light=bpy.data.lights.new('Studio','AREA')
        light.energy=span**2*[280,155,90][i];light.size=span*3
        lamp=bpy.data.objects.new('Studio',light)
        scene.collection.objects.link(lamp)
        lamp.location=center+Vector(pos)*span
        lamp.rotation_euler=(center-lamp.location).to_track_quat('-Z','Y').to_euler()
    views=[('front',Vector((0,-1,0)),tuple(map(math.radians,(90,0,0)))),
           ('right',Vector((1,0,0)),tuple(map(math.radians,(90,0,90)))),
           ('top',Vector((0,0,1)),(0.0,0.0,0.0))]
    if render_iso or thin_axes:
        iso_dir=Vector((1,-1,0.85)).normalized()
        views.append(('iso',iso_dir,None))
    import numpy as np
    for name,axis,rot in views:
        cam.ortho_scale=span*1.25 if name=='iso' else span*1.18
        ob.location=center+axis*span*3
        ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler() if rot is None else rot
        scene.render.filepath=str(out/(name+'.png'))
        require('FINISHED' in bpy.ops.render.render(write_still=True),'Render failed')
        img=bpy.data.images.load(scene.render.filepath,check_existing=False)
        buf=np.empty(size*size*4,dtype=np.float32)
        img.pixels.foreach_get(buf)
        alpha=buf.reshape(size,size,4)[:,:,3]
        if name not in thin_axes:
            require(alpha.max()>.01 and alpha.min()<.01,'Blank or opaque preview: '+name)
        require(max(alpha[0].max(),alpha[-1].max(),alpha[:,0].max(),alpha[:,-1].max())<.02,'Clipped preview: '+name)
        bpy.data.images.remove(img)
    return sorted(thin_axes)

def main():
    if '--' not in sys.argv:
        sys.exit('Usage: blender -b ... -P pack.py -- [--check | --source ... --id ... --prompts ... --stage ...]')
    parser=argparse.ArgumentParser()
    parser.add_argument('--check',action='store_true')
    for key in ('source','prompts','stage','id','recipe'):
        parser.add_argument('--'+key)
    parser.add_argument('--size',type=int,default=1024)
    parser.add_argument('--device',choices=['auto','gpu','cpu'],default='auto')
    parser.add_argument('--clean-degenerate',action='store_true')
    parser.add_argument('--iso',action='store_true')
    parser.add_argument('--allow-thin-side',action='store_true')
    parser.add_argument('--keep-failed',action='store_true')
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    require(bpy.app.background,'Run in a dedicated background Blender process')
    if a.check:
        print('Blender',bpy.app.version_string,'GLB',bpy.ops.export_scene.gltf.poll())
        try:
            print([(x.type,x.name) for x in bpy.context.preferences.addons['cycles'].preferences.get_devices_for_type('OPTIX')])
        except Exception as e:
            print('GPU check unavailable',e)
        return
    require(a.id and re.fullmatch(r'[\w-]{1,48}',a.id) and not re.fullmatch(r'(?i:con|prn|aux|nul|com\d|lpt\d)',a.id),'Invalid ID')
    require(256<=a.size<=4096,'Invalid resolution')
    src=Path(a.source).resolve(strict=True)
    prompts=Path(a.prompts).read_text(encoding='utf-8-sig')
    require(any(len(x.strip())>=8 for x in prompts.splitlines() if not x.strip().startswith('#')),'Missing prompt text')
    ver=datetime.datetime.now().strftime('v%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:6]
    out=Path(a.stage).resolve()/a.id/ver
    out.mkdir(parents=True,exist_ok=False)
    try:
        (out/'prompts.md').write_text(prompts,encoding='utf-8')
        if a.recipe:
            shutil.copyfile(a.recipe,out/'recipe.py')
        if src.suffix.lower()=='.blend':
            bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
        else:
            require(src.suffix.lower()=='.glb','Use one .blend or .glb')
            bpy.ops.wm.read_factory_settings(use_empty=True)
            require('FINISHED' in bpy.ops.import_scene.gltf(filepath=str(src)),'Import failed')
        sc=bpy.context.scene
        require(not bpy.data.libraries and len(bpy.data.scenes)==1,'Make a standalone local single scene')
        require(abs(sc.unit_settings.scale_length-1)<1e-6,'Normalize to meters first')
        if a.clean_degenerate:
            clean_degenerate_meshes(sc)
        rows,center,dims=inspect(sc)
        require(max(dims)>0 and not any(row['empty_faces'] for row in rows),'Degenerate geometry')
        bpy.ops.file.pack_all()
        for img in bpy.data.images:
            if img.users and img.source in {'FILE','TILED','SEQUENCE','MOVIE'}:
                require(bool(img.packed_files),'Missing or unpacked image: '+img.name)
        require('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(out/'model.blend'),copy=True),'Save failed')
        has_keys=any(o.type=='MESH' and o.data.shape_keys for o in sc.objects)
        require('FINISHED' in bpy.ops.export_scene.gltf(filepath=str(out/'model.glb'),export_format='GLB',use_renderable=True,export_apply=not has_keys,export_cameras=False,export_lights=False),'Export failed')
        thin_axes=render(sc,center,dims,out,a.size,device_mode=a.device,render_iso=a.iso,allow_thin_side=a.allow_thin_side)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        require('FINISHED' in bpy.ops.import_scene.gltf(filepath=str(out/'model.glb')),'GLB reload failed')
        check,_,d2=inspect(bpy.context.scene)
        require(max(abs(x-y) for x,y in zip(dims,d2))<=max(dims)*.02,'GLB bounds changed by >2% of span')
        require(sum(x['triangles'] for x in check)>=sum(x['triangles'] for x in rows),'GLB lost triangles. Check modifiers and shape keys')
        record=dict(id=a.id,version=ver,blender=bpy.app.version_string,source_sha256=digest(src),
            dimensions_m=list(dims),triangles=sum(r['triangles'] for r in check),mesh_checks=rows,
            axes={'front':'-Y','right':'+X','top':'+Z'},resolution=a.size,
            sha256={f.name:digest(f) for f in out.iterdir() if f.is_file()})
        if thin_axes:
            record['thin_axis']=thin_axes
        (out/'manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        print('STAGED',out)
    except Exception:
        if not a.keep_failed and out.exists():
            shutil.rmtree(out,ignore_errors=True)
        raise

main()
