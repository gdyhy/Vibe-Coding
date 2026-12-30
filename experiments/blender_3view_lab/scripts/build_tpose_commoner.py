"""Build the native Mixamo commoner and inspect the upright idle pose."""
from pathlib import Path
import os
import json
import struct
import bpy
import numpy as np
from mathutils import Vector, Quaternion

OUT = Path(__file__).resolve().parents[1] / 'out_tpose_commoner'
DOWNLOAD = Path(os.environ.get('MIXAMO_DOWNLOAD_DIR', OUT / 'mixamo_fbx'))
GLB = OUT / 'song_tpose_mixamo.glb'
CHECK = OUT / 'idle_check_t4.png'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30


def load(path, scale=1):
    bpy.ops.import_scene.fbx(filepath=str(path), global_scale=scale)
    return list(bpy.context.selected_objects)


def detach(objects):
    for obj in objects:
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)


source = load(OUT / 'tpose_for_mixamo.fbx')
mat = next(o.active_material for o in source if o.type == 'MESH')
detach(source)
tree = mat.node_tree
bsdf = tree.nodes.get('Principled BSDF')
bsdf.inputs['Metallic'].default_value = 0
bsdf.inputs['Roughness'].default_value = .75
for socket, label in [('Base Color', 'BaseColor'), ('Normal', 'NormalMap'),
                      ('Roughness', 'Roughness')]:
    node = bsdf.inputs[socket].links[0].from_node
    if socket == 'Normal':
        node = node.inputs['Color'].links[0].from_node
    img = node.image
    assert img.size[:] == (4096, 4096) and img.packed_file
    img.name = label
    img.colorspace_settings.name = 'sRGB' if socket == 'Base Color' else 'Non-Color'
    if socket != 'Roughness':
        raw = np.empty(4096*4096*4,dtype="f")
        img.pixels.foreach_get(raw)
        png = bpy.data.images.new(label+"_PNG",4096,4096,alpha=False)
        png.colorspace_settings.name = img.colorspace_settings.name
        png.pixels.foreach_set(raw)
        png.update()
        png.pack()
        node.image = png
        del raw
    if socket == 'Roughness':
        # Keep the packed original intact. glTF reads roughness from green.
        pixels = np.empty(4096 * 4096 * 4, dtype='f')
        img.pixels.foreach_get(pixels)
        print('Source roughness range', pixels[1::4].min(), pixels[1::4].max())
        pixels[1::4] = np.maximum(pixels[1::4], 192/255)
        pixels[2::4] = 0
        derived = bpy.data.images.new('Roughness_G', 4096, 4096, alpha=False)
        derived.colorspace_settings.name = 'Non-Color'
        derived.pixels.foreach_set(pixels)
        derived.update()
        derived.pack()
        del pixels
        node.image = derived
        sep = tree.nodes.new('ShaderNodeSeparateColor')
        tree.links.new(node.outputs['Color'], sep.inputs[0])
        tree.links.new(sep.outputs[1], bsdf.inputs[socket])

def weights():
    return np.array([[next((g.weight for g in v.groups if g.group == i), 0.)
                      for i in ids] for v in mesh.data.vertices])


def prepare():
    global ids, mask, skin
    skin = next(m for m in mesh.modifiers if m.type == 'ARMATURE')
    names = ['Spine2','RightShoulder','RightArm','RightForeArm','RightHand']
    ids = [mesh.vertex_groups['mixamorig:'+n].index for n in names]
    pos = np.array([mesh.matrix_world @ v.co for v in mesh.data.vertices])
    shoulder, elbow, wrist = [np.array(rig.matrix_world @ rig.data.bones['mixamorig:'+n].head_local)
                              for n in names[2:]]
    x = -pos[:,0]
    z = pos[:,2]
    a,b = np.array([e.vertices[:] for e in mesh.data.edges]).T
    src,dst = np.r_[a,b],np.r_[b,a]
    degree = np.maximum(1,np.bincount(dst,minlength=len(pos)))
    blocked = {g.index for g in mesh.vertex_groups if any(s in g.name for s in
               ('Head','Neck','HandThumb','HandIndex','HandMiddle','HandRing','HandPinky'))}
    free = np.array([not any(g.group in blocked and g.weight > 0 for g in v.groups)
                     for v in mesh.data.vertices])
    def ramp(t):
        t = np.clip(t,0,1)
        return t*t*(3-2*t)
    mask = free*ramp((x-.085)/.06)*ramp((z-1.01)/.12)*ramp((.61-x)/.06)
    active = free & (x>.075) & (z>1.01) & (x<.68)
    regions = [np.linalg.norm((pos[a]+pos[b])/2-p,axis=1)<d
               for p,d in [(shoulder,.14),(elbow,.105)]]
    def report(label,w):
        for n,r in zip(('shoulder','elbow'),regions):
            print(label,n,'edges',r.sum(),'max jump',abs(w[a[r]]-w[b[r]]).max(),flush=True)
    w = weights()
    report('before',w)
    for _ in range(6):
        mean = np.stack([np.bincount(dst,weights=c[src],minlength=len(pos))/degree
                         for c in w.T],axis=1)
        w[active] += .65*(mean[active]-w[active])
    # Keep the clavicle engaged across the shoulder cap and upper chest.
    cap = ramp((x-.075)/.055)*ramp((.223-x)/.055)*ramp((z-1.18)/.075)*free
    total = w.sum(axis=1)
    delta = cap*(np.clip(w[:,1],.35*total,.43*total)-w[:,1])
    w[:,[0,2,3,4]] *= (1-delta/np.maximum(total-w[:,1],1e-9))[:,None]
    w[:,1] += delta
    # Span disconnected sleeve and cuff islands with the same bend profile.
    t = ramp((x-.30)/.215)
    h = ramp((x-.563)/.105)
    blend = (ramp((x-.36)/.125)*ramp((.68-x)/.032)*active)[:,None]
    profile = np.column_stack((0*x,0*x,1-t,t*(1-h),t*h))
    w += blend*(profile-w)
    for j,i in enumerate(ids):
        group = mesh.vertex_groups[i]
        group.remove(np.flatnonzero(active).tolist())
        for k in np.flatnonzero(active & (w[:,j]>1e-6)):
            group.add([int(k)],float(w[k,j]),'REPLACE')
    return report


def coords():
    obj = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    obj.data.vertices.foreach_get('co',xyz)
    return xyz.reshape(-1,3).astype(float)


def bake():
    bpy.context.view_layer.objects.active = mesh
    mesh.select_set(True)
    scene.frame_set(60)
    vg = mesh.vertex_groups.new(name='WaveRegion')
    for i in np.flatnonzero(mask):
        vg.add([int(i)],float(mask[i]),'REPLACE')
    skin.use_deform_preserve_volume = True
    mod = mesh.modifiers.new('WaveFit','CORRECTIVE_SMOOTH')
    mod.vertex_group = vg.name
    mod.smooth_type = 'LENGTH_WEIGHTED'
    mod.rest_source = 'BIND'
    mod.factor,mod.iterations,mod.use_only_smooth = .85,14,False
    rig.data.pose_position = 'REST'
    bpy.context.view_layer.update()
    bpy.ops.object.correctivesmooth_bind(modifier=mod.name)
    rig.data.pose_position = 'POSE'
    bpy.context.view_layer.update()
    assert mod.is_bind
    target = coords()
    mesh.modifiers.remove(mod)
    mesh.vertex_groups.remove(vg)
    skin.use_deform_preserve_volume = False
    bpy.context.view_layer.update()
    base = coords()
    # glTF skins linearly. Invert the weighted linear part for posed offsets.
    rel = mesh.matrix_world.inverted() @ rig.matrix_world
    matrices = {g.index:np.array((rel @ p.matrix @ p.bone.matrix_local.inverted()
                                  @ rel.inverted()).to_3x3())
                for g in mesh.vertex_groups if (p:=rig.pose.bones.get(g.name))}
    rest = np.array([v.co[:] for v in mesh.data.vertices])
    idx = np.flatnonzero(mask>0)
    linear = np.array([sum(g.weight*matrices[g.group] for g in mesh.data.vertices[int(i)].groups)
                       for i in idx])
    # Audit the same triangle set in each pose.
    from mathutils.bvhtree import BVHTree
    mesh.data.calc_loop_triangles()
    faces = np.array([t.vertices[:] for t in mesh.data.loop_triangles])
    faces = faces[np.any(mask[faces]>0,axis=1)]
    triangles = faces.tolist()
    goal = base+(target-base)*mask[:,None]
    # Average the correction in rest space across nearby cloth folds.
    # Preserve the cuff rim by tapering before the wrist.
    q = rest[idx]
    distance2 = ((q[:,None,:]-q[None,:,:])**2).sum(axis=2)
    kernel = np.exp(-distance2/(2*.032**2))
    kernel /= kernel.sum(axis=1,keepdims=True)
    delta = kernel @ (target-base)[idx]
    goal[idx] = base[idx]+delta*mask[idx,None]*np.clip((.55+q[:,0])/.09,0,1)[:,None]
    # Separate crossing triangles along the least-displacement face normal.
    best_count = float('inf')
    for iteration in range(120):
        tree = BVHTree.FromPolygons(goal.tolist(),triangles,all_triangles=True)
        pairs = [(i,j) for i,j in tree.overlap(tree)
                 if i<j and set(triangles[i]).isdisjoint(triangles[j])]
        if len(pairs)<best_count:
            best_count,best = len(pairs),goal.copy()
        if not pairs:
            break
        left,right = faces[np.array(pairs).T]
        moving = np.stack((left,right),axis=1)
        plane = goal[moving[:,::-1]]
        normal = np.cross(plane[:,:,1]-plane[:,:,0],plane[:,:,2]-plane[:,:,0])
        normal /= np.maximum(1e-12,np.linalg.norm(normal,axis=2,keepdims=True))
        dist = ((goal[moving]-plane[:,:,:1])*normal[:,:,None]).sum(axis=-1)
        shift = np.stack((np.maximum(.00015-dist,0),np.minimum(-.00015-dist,0)),axis=2)
        cost = (shift**2).sum(axis=3)+((mask[moving][:,:,None]==0)&(shift!=0)).any(axis=3)
        choice = cost.reshape(-1,4).argmin(axis=1)
        row = np.arange(len(pairs))
        side = choice//2
        vertices = moving[row,side]
        offset = shift[row,side,choice%2,:,None]*normal[row,side,None,:]
        accum = np.zeros_like(goal)
        np.add.at(accum,vertices,offset)
        count = np.bincount(vertices[np.linalg.norm(offset,axis=2)>0],minlength=len(goal))
        goal[idx] += .85*accum[idx]/np.maximum(1,count[idx,None])
    goal = best.copy()
    # Resolve residual crossings one vertex at a time. Reject any move
    # that increases crossings. Allow bounded equal-count moves on plateaus.
    rng = np.random.default_rng(60)
    incident = {}
    for fi,face in enumerate(triangles):
        for vi in face:
            incident.setdefault(vi,[]).append(fi)
    for sweep in range(90):
        tree = BVHTree.FromPolygons(goal.tolist(),triangles,all_triangles=True)
        pairs = [(i,j) for i,j in tree.overlap(tree)
                 if i<j and set(triangles[i]).isdisjoint(triangles[j])]
        best_count = len(pairs)
        if not pairs:
            break
        for vi in rng.permutation(np.unique(faces[np.array(pairs).ravel()])):
            if not mask[vi]:
                continue
            ring = incident[vi]
            vertices,local = np.unique(faces[ring].ravel(),return_inverse=True)
            local = local.reshape(-1,3).tolist()
            points = goal[vertices]
            slot = int(np.searchsorted(vertices,vi))
            def crossings(point):
                points[slot] = point
                patch = BVHTree.FromPolygons(points.tolist(),local,all_triangles=True)
                return sum(set(triangles[ring[i]]).isdisjoint(triangles[j])
                           for i,j in patch.overlap(tree))
            score = crossings(goal[vi])
            if not score:
                continue
            original = goal[vi].copy()
            center = points.mean(axis=0)
            trials = original + rng.normal(size=(64,3))*rng.uniform(.0002,.006,(64,1))
            for trial in [original*.75+center*.25,center,*trials]:
                if np.linalg.norm(trial-original)>.012:
                    continue
                count = crossings(trial)
                if count<score or (sweep>=10 and count==score and rng.random()<.025 and np.linalg.norm(trial-best[vi])<.015):
                    goal[vi],score = trial,count
                    if not score:
                        break
            if not np.array_equal(goal[vi],original):
                tree = BVHTree.FromPolygons(goal.tolist(),triangles,all_triangles=True)
    print('remaining pairs',best_count,'max correction',np.linalg.norm(goal-base,axis=1).max())
    rest[idx] += (np.linalg.inv(linear) @ (goal-base)[idx,:,None])[:,:,0]
    mesh.shape_key_add(name='Basis',from_mix=False)
    key = mesh.shape_key_add(name='WaveSmooth',from_mix=False)
    key.data.foreach_set('co',rest.astype('f').ravel())
    key.value = 1
    bpy.context.view_layer.update()
    posed = coords()
    print('inverse error',abs(posed-goal).max(),flush=True)
    from mathutils.bvhtree import BVHTree
    mesh.data.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in mesh.data.loop_triangles if any(mask[i] for i in t.vertices)]
    for label,points in [('rest',np.array([v.co[:] for v in mesh.data.vertices])),('LBS',base),('WaveSmooth',posed)]:
        tree = BVHTree.FromPolygons(points.tolist(),tris,all_triangles=True)
        print(label,'nonadjacent intersections',sum(i<j and set(tris[i]).isdisjoint(tris[j])
                                                   for i,j in tree.overlap(tree)),flush=True)
    key.value = 0
    return key






def relaxed_digits():
    result = {}
    for side in ('Left','Right'):
        for digit, angles in [('Index',(16,22,14)), ('Middle',(18,24,15)),
                              ('Ring',(20,26,17)), ('Pinky',(22,28,18)),
                              ('Thumb',(10,4,2))]:
            for i, angle in enumerate(angles,1):
                n = side+'Hand'+digit+str(i)
                b = rig.data.bones['mixamorig:'+n]
                basis = (rig.matrix_world @ b.matrix_local).to_quaternion()
                # Bind palms face down. Oppose the thumb toward the other digits.
                goal = Vector((0,.85,-.55) if digit=='Thumb' else (0,0,-1))
                axis = Vector((0,1,0)).cross(basis.inverted() @ goal).normalized()
                result[n] = Quaternion(axis,np.radians(angle))
    return result


actions = {}
for name, filename in [('Waving', 'Standing_Greeting_1'), ('Idle', 'Neutral_Idle_1'),
                       ('Walking', 'Standard_Walk_1')]:
    objects = load(DOWNLOAD / (filename + '.fbx'), 100)
    arm = next(o for o in objects if o.type == 'ARMATURE')
    act = arm.animation_data.action
    act.name = name
    actions[name] = act
    if name == 'Waving':
        rig = arm
        mesh = next(o for o in objects if o.type == 'MESH')
        assert mesh.find_armature() == rig and mesh.data.uv_layers.active
        mesh.data.materials.clear()
        mesh.data.materials.append(mat)
        bpy.context.view_layer.objects.active = mesh
        report = prepare()
        bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
        bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)
        report("after",weights())
        assert all(0 < len(v.groups) <= 4 and abs(sum(g.weight for g in v.groups)-1)<1e-5
                   for v in mesh.data.vertices)
    else:
        assert set(arm.data.bones.keys()) == set(rig.data.bones.keys())
        detach(objects)
        curls = relaxed_digits()
        fingers = [p for p in rig.pose.bones if 'Hand' in p.name and not p.name.endswith('Hand')]
        paths = {p.path_from_id(prop): value for p in fingers for prop, value in
                 [('location', (0,0,0)), ('rotation_quaternion', curls.get(p.name.split(':')[-1],Quaternion())), ('scale', (1,1,1))]}
        for curve in act.layers[0].strips[0].channelbags[0].fcurves:
            if curve.data_path in paths:
                for key in curve.keyframe_points:
                    key.co.y = paths[curve.data_path][curve.array_index]
                    key.interpolation = 'LINEAR'
                curve.update()

ad = rig.animation_data
ad.use_nla = False
hips = rig.pose.bones['mixamorig:Hips']
hand = rig.pose.bones['mixamorig:RightHand']
xyz = np.empty(len(mesh.data.vertices)*3, dtype='f')


def floor_z():
    obj = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    obj.data.vertices.foreach_get('co', xyz)
    row = obj.matrix_world[2]
    return float((xyz.reshape(-1,3) @ np.array(row[:3], dtype='f')).min()) + row[3]


def upright_idle(act, frames):
    bones = rig.pose.bones
    def bone(name):
        return bones['mixamorig:'+name]

    # Work in bind-relative coordinates. Hemisphere alignment avoids cancellation.
    curves = act.layers[0].strips[0].channelbags[0].fcurves
    channels = {(c.data_path,c.array_index): c for c in curves}
    def write(b, prop, values):
        for i, column in enumerate(np.asarray(values).T):
            c = channels[b.path_from_id(prop),i]
            if len(c.keyframe_points) == 1:
                assert np.allclose(column,column[0])
                c.keyframe_points[0].co.y = float(column[0])
                c.update()
                continue
            assert len(c.keyframe_points) == len(frames)
            for k,f,v in zip(c.keyframe_points,frames,column):
                assert abs(k.co.x-f)<1e-4
                k.co.y = float(v)
                k.interpolation = 'LINEAR'
            c.update()

    rotations = {n:[q]*len(frames) for n,q in curls.items()}
    for n in ('Spine','Spine1','Spine2','Neck','Head'):
        path = bone(n).path_from_id('rotation_quaternion')
        samples = np.array([[channels[path,i].evaluate(f) for i in range(4)] for f in frames])
        samples[samples @ samples[0]<0] *= -1
        inv = Quaternion(samples.mean(axis=0)).normalized().inverted()
        gain = .28 if n in ('Neck','Head') else .18
        rotations[n] = [Quaternion().slerp(inv @ Quaternion(q).normalized(),gain)
                        for q in samples]

    # Map each bind segment to its desired world direction without axial twist.
    world = rig.matrix_world.to_quaternion()
    for side,sign in [('Left',1),('Right',-1)]:
        shoulder = side+'Shoulder'
        base = world @ bone(shoulder).bone.matrix_local.to_quaternion()
        parent = Quaternion((0,sign,0),np.radians(5.5))
        rotations[shoulder] = [base.inverted() @ parent @ base]*len(frames)
        for part,lateral,forward in [('Arm',.279,.056),('ForeArm',.201,-.182),('Hand',.111,-.182)]:
            n = side+part
            b = bone(n)
            basis = world @ b.bone.matrix_local.to_quaternion()
            direction = Vector((sign*lateral,forward,-1)).normalized()
            swing = (basis @ Vector((0,1,0))).rotation_difference(direction)
            rotations[n] = [basis.inverted() @ parent.inverted() @ swing @ basis]*len(frames)
            parent = swing
    for b in bones:
        n = b.name.split(':')[-1]
        if (b.path_from_id('rotation_quaternion'),0) not in channels:
            continue
        write(b,'rotation_quaternion',rotations.get(n,[(1,0,0,0)]*len(frames)))
        write(b,'location',[(0,0,0)]*len(frames))
        write(b,'scale',[(1,1,1)]*len(frames))
    act.update_tag()
    scene.frame_set(frames[0])
    # Compensate small differences in the scanned soles independently.
    points = coords() @ np.array(mesh.matrix_world.to_3x3()).T + np.array(mesh.matrix_world.translation)
    for side,sign in [('Left',1),('Right',-1)]:
        # Connected ankle bones ignore local translation. Move the leg root.
        leg = bone(side+'UpLeg')
        z = points[points[:,0]*sign>0,2].min()
        offset = (rig.matrix_world @ leg.bone.matrix_local).to_3x3().inverted() @ Vector((0,0,-z))
        write(leg,'location',[offset]*len(frames))
        print(side,'elbow degrees',np.degrees(bone(side+'Arm').vector.angle(bone(side+'ForeArm').vector)),
              'sole correction',-z,flush=True)
    act.update_tag()

def check_curl():
    shifts = []
    for side in ('Left','Right'):
        def joint(part):
            return rig.pose.bones['mixamorig:'+side+'Hand'+part]
        palm = joint('')
        transform = rig.matrix_world @ palm.matrix @ palm.bone.matrix_local.inverted()
        inward = (transform.to_3x3() @ rig.matrix_world.to_3x3().inverted() @ Vector((0,0,-1))).normalized()
        for digit in ('Index','Middle','Ring','Pinky','Thumb'):
            tip = joint(digit+'4')
            shift = rig.matrix_world @ tip.head - transform @ tip.bone.head_local
            shifts.append(shift.dot(inward))
    assert min(shifts)>0, shifts
    return shifts


# Separate distal arms from torso/skirt by their original T-pose positions.
bind = np.array([mesh.matrix_world @ v.co for v in mesh.data.vertices])
outer = np.abs(bind[:,0]) > .355
body = np.abs(bind[:,0]) < .24
wave = bake()
keys = mesh.data.shape_keys
kad = keys.animation_data_create()
kad.use_nla = False
peak = (-1e9, 0)
for name, act in actions.items():
    ad.action = act
    ad.action_slot = act.slots[0]
    start, end = map(round, act.frame_range)
    frames = range(start, end+1)
    if name == "Idle":
        upright_idle(act,frames)
    bends = []
    up = (rig.matrix_world @ hips.bone.matrix_local).to_3x3().inverted() @ Vector((0,0,1))
    corrected = []
    for f in frames:
        scene.frame_set(f)
        if name == "Waving":
            bones = rig.pose.bones
            bends.append(bones["mixamorig:RightArm"].vector.angle(bones["mixamorig:RightForeArm"].vector))
        corrected.append(hips.location - up * floor_z())
    values = np.zeros(len(frames))
    if bends:
        low = min(bends)
        values = np.clip((np.array(bends)-low)/(bends[60-start]-low),0,1)
        values *= np.clip(np.minimum(np.arange(len(frames)),np.arange(len(frames))[::-1])/8,0,1)
    for f,value in zip(frames,values):
        wave.value = float(value)
        wave.keyframe_insert("value",frame=f)
    morph = kad.action
    morph.name = "WaveSmooth_"+name
    kad.action = None
    kt = kad.nla_tracks.new()
    kt.name = name
    kt.strips.new(name,start,morph).extrapolation = "NOTHING"
    kt.mute = False
    wave.value = 0
    for f, loc in zip(frames, corrected):
        hips.location = loc
        hips.keyframe_insert('location', frame=f, group=hips.name)
    act.update_tag()
    errors = []
    tip_shifts, gaps = [], []
    for f in frames:
        scene.frame_set(f)
        errors.append(abs(floor_z()))
        if name in ('Idle','Walking'):
            tip_shifts.append(check_curl())
        if name == 'Idle':
            points = xyz.reshape(-1,3) @ np.array(mesh.matrix_world.to_3x3()).T + np.array(mesh.matrix_world.translation)
            x, z = abs(points[:,0]), points[:,2]
            gaps.append(min(x[outer & (z>=lo) & (z<lo+.025)].min(initial=1) -
                            x[body & (z>=lo-.01) & (z<lo+.035)].max(initial=0)
                            for lo in np.arange(.55,.98,.025)))
        if name == 'Waving':
            peak = max(peak, ((rig.matrix_world @ hand.head).z, f))
    if tip_shifts:
        print(name,'minimum inward tip travel mm L/R',np.min(tip_shifts,axis=0)*1000,flush=True)
    if gaps:
        print('Idle minimum lateral clearance mm',min(gaps)*1000,flush=True)
        assert min(gaps)>0
    print(name, start, end, 'max ground error', max(errors), flush=True)
    assert max(errors) < .0001
    ad.action = None
    track = ad.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, start, act)
    strip.name = name
    strip.extrapolation = 'NOTHING'
    track.mute = True

kad.use_nla = True
ad.use_nla = True
print('peak', peak, flush=True)
bpy.ops.export_scene.gltf(filepath=str(GLB), export_format='GLB', export_yup=True,
                          export_animation_mode='NLA_TRACKS', export_frame_range=False,
                          export_force_sampling=True, export_all_influences=False,
                          export_image_format='AUTO', export_optimize_animation_size=False)
with GLB.open('rb') as file:
    file.seek(12)
    length, kind = struct.unpack('<II', file.read(8))
    doc = json.loads(file.read(length))
print(doc['materials'], [a['name'] for a in doc['animations']], flush=True)
assert {a['name'] for a in doc['animations']} == set(actions)
assert len(doc['images']) == 3 and len(doc['skins']) == 1

ad.use_nla = False
ad.action = actions['Idle']
ad.action_slot = ad.action.slots[0]
kad.use_nla = False
kad.action = bpy.data.actions["WaveSmooth_Idle"]
kad.action_slot = kad.action.slots[0]
scene.frame_set(round(sum(ad.action.frame_range)/2))
target = Vector((0,0,.815))
scene.render.engine = 'CYCLES'
scene.cycles.samples = 10
scene.cycles.use_denoising = True
scene.world = bpy.data.worlds.new('Studio')
scene.world.color = (.32,.35,.40)
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 1.82
for offset, power in [((-2,-3,3),420), ((1,2,2),300), ((-2,0,-1),75)]:
    bpy.ops.object.light_add(type='AREA', location=target+Vector(offset))
    light = bpy.context.object
    light.data.energy = power
    light.data.size = 2.5
    light.rotation_euler = (target-light.location).to_track_quat('-Z','Y').to_euler()

size = 1024
scene.render.resolution_x = scene.render.resolution_y = size
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(CHECK)
panels = []
for direction in [(0,-1,0), (1,0,0), (-.72,-1,-.22)]:
    if len(panels) == 2:
        target = rig.matrix_world @ rig.pose.bones['mixamorig:RightHandMiddle1'].head
        cam.data.ortho_scale = .245
        cam.data.clip_start = .01
    cam.location = target + Vector(direction)*3
    cam.rotation_euler = (target-cam.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.render.render(write_still=True)
    panel = bpy.data.images.load(str(CHECK), check_existing=False)
    data = np.empty(size*size*4, dtype='f')
    panel.pixels.foreach_get(data)
    panels.append(data.reshape(size,size,4))
sheet = bpy.data.images.new('Idle front, side and hand', size*3, size)
sheet.pixels.foreach_set(np.hstack(panels).ravel())
sheet.file_format = 'PNG'
sheet.filepath_raw = str(CHECK)
sheet.save()
