import bpy as b, numpy as np, json
from pathlib import Path
from math import sin,cos,tau,atan2,acos
from mathutils import Vector as V, Quaternion as Q, Matrix
from bpy_extras import anim_utils
out=Path(__file__).resolve().parents[1]/'out_mouse'
target=str(out/'mouse_rigged.glb')
ctx=b.context
def fresh(path):
    b.ops.wm.read_factory_settings(use_empty=True)
    s=ctx.scene
    s.render.fps=30
    b.ops.import_scene.gltf(filepath=str(path))
    return s
s=fresh(out/'mouse.glb')
meshes=[o for o in s.objects if o.type=='MESH']
b.ops.object.select_all(action='SELECT')
b.ops.object.transform_apply(location=True,rotation=True,scale=True)
def coords(o):
    a=np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)
def center(o):
    return V(coords(o).mean(0))
# Follow surface distance from the proximal cap, averaging narrow rings.
import heapq
tail=s.objects['Tail']
p=coords(tail)
links=[[] for v in p]
weld={}
for i,v in enumerate(p):
    j=weld.setdefault(tuple(v.round(5)),i)
    links[i].append((j,0))
    links[j].append((i,0))
for edge in tail.data.edges:
    i,j=edge.vertices
    w=float(np.linalg.norm(p[i]-p[j]))
    links[i].append((j,w))
    links[j].append((i,w))
dist=np.full(len(p),np.inf)
queue=[]
for i in np.where(np.linalg.norm(p-[.044,1.035,.48],axis=1)<.104)[0]:
    dist[i]=0
    heapq.heappush(queue,(0,int(i)))
while queue:
    d,i=heapq.heappop(queue)
    if d>dist[i]:continue
    for j,w in links[i]:
        if d+w<dist[j]:
            dist[j]=d+w
            heapq.heappush(queue,(d+w,j))
print("Disconnected",np.isinf(dist).sum())
valid=np.flatnonzero(np.isfinite(dist))
line=np.array([p[g].mean(0) for g in np.array_split(valid[dist[valid].argsort()],100)])
arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
joints=[V([np.interp(u,arc,c) for c in line.T]) for u in np.linspace(0,arc[-1],7)]
print('CENTER',list(map(tuple,joints)),flush=True)
def active(o):
    b.ops.object.select_all(action='DESELECT')
    ctx.view_layer.objects.active=o
    o.select_set(True)
for o in meshes:
    ratio={'Mantle':.06,'Ear':.08,'Sole':.12,'Tail':.15}.get(o.name.split()[0].split('.')[0])
    if ratio:
        active(o)
        mod=o.modifiers.new('Reduce','DECIMATE')
        mod.ratio=ratio
        b.ops.object.modifier_apply(modifier=mod.name)
    if o.name.startswith('Sole'):
        o.data.transform(Matrix.Translation((0,0,-float(coords(o)[:,2].min()))))
b.ops.object.armature_add(enter_editmode=True)
rig=ctx.object
rig.name='MouseRig'
bones=rig.data.edit_bones
root=bones[0]
root.name='Root'
root.head=(.044,-.2,0)
root.tail=(.044,-.2,.24)
def bone(name,parent,a,z,connected=False):
    e=bones.new(name)
    e.parent=bones[parent]
    e.head=a
    e.tail=z
    e.use_connect=connected
axis=['Pelvis','Spine_01','Spine_02','Chest','Neck','Head','Nose']
points=[(.044,y,z) for y,z in [( .87,.85),(.47,1),(.05,1.09),(-.47,1.12),(-.8,1.26),(-1.04,1.34),(-1.54,1.2),(-1.82,1.15)]]
for i,n in enumerate(axis):
    bone(n,(['Root']+axis)[i],points[i],points[i+1])
tails=['Tail_%02d'%i for i in range(1,7)]
for i,n in enumerate(tails):
    bone(n,(['Pelvis']+tails)[i],joints[i],joints[i+1])
# Intersect Mantle edges with horizontal planes. At the haunch and
# shoulder the ring merges into the body, so follow only the local arc.
mantle=s.objects['Mantle']
vertices=coords(mantle)
edges=np.empty(2*len(mantle.data.edges),np.int32)
mantle.data.edges.foreach_get('vertices',edges)
A,B=vertices[edges.reshape(-1,2)].transpose(1,0,2)
def section(z):
    cut=(A[:,2]<z)!=(B[:,2]<z)
    a,d=A[cut],B[cut]-A[cut]
    return a+d*((z-a[:,2])/d[:,2])[:,None]
rings=[section(z) for z in (.12,.38,.68)]
def centerline(seed,front):
    centers=[]
    for ring,r in zip(rings,((.16,.19),(.20,.29),(.26,.30)) if front else
                           ((.16,.23),(.25,.35),(.31,.42))):
        local=ring[np.linalg.norm((ring[:,:2]-seed)/r,axis=1)<1]
        if len(local)<5:raise ValueError('Insufficient limb section')
        point=local.mean(0)
        centers.append(V(point))
        seed=point[:2]
    return centers

legs={}
sections={}
for side,k,suffix in [('L',-1,''),('R',1,'.001')]:
    ear=center(s.objects['Ear'+suffix])
    bone('Ear_'+side,'Head',(.044+k*.29,ear.y,1.56),ear+V((0,0,.16)))
    bone('Whisker_'+side,'Nose',(.044+k*.12,-1.59,1.18),(.044+k*.65,-1.74,1.2))
    for kind,parent in [('Front','Chest'),('Hind','Pelvis')]:
        foot=s.objects['Sole '+kind.lower()+suffix]
        xyz=coords(foot)
        # The long hind toes skew the whole-foot centroid away from the ankle.
        seed=xyz[xyz[:,2]>xyz[:,2].max()-.01,:2].mean(0)
        ankle,joint,top=centerline(seed,kind=='Front')
        sections[foot.name]=[list(v) for v in (ankle,joint,top)]
        upper,lower,paw=[kind+n+'_'+side for n in ('Upper','Lower','Paw')]
        bone(upper,parent,top,joint)
        bone(lower,upper,joint,ankle,True)
        bone(paw,lower,ankle,(ankle.x,xyz[:,1].min(),.03),True)
        legs[foot.name]=(upper,lower,paw,ankle)
bone('Jaw','Head',(.044,-1.42,1.04),(.044,-1.73,.96))
b.ops.object.mode_set(mode='OBJECT')
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)
def blend(a,c,t):
    t=smooth(t)
    return {a:1-t,c:t}
def project(xyz,a,b):
    d=np.array(b)-a
    length=np.linalg.norm(d)
    unit=d/length
    delta=xyz-a
    along=delta@unit
    radial=np.linalg.norm(delta-np.clip(along,0,length)[:,None]*unit,axis=1)
    return along,radial

def limb_weights(foot_name,xyz):
    upper,lower,paw,_=legs[foot_name]
    a,j,t=np.array(sections[foot_name])
    along,lower_dist=project(xyz,a,j)
    above,upper_dist=project(xyz,j,t)
    # One rigid contact patch through the cuff, then a broad blend on
    # the shank. A toe projecting up a sloped tibia stays distal.
    shank=smooth((np.minimum(along,xyz[:,2]-a[2])-.017)/.19)
    u=smooth((above+.116)/.232)
    radius=.18 if upper.startswith('Front') else .265
    dist=np.minimum(lower_dist,upper_dist)
    # Fade into the trunk on the proximal segment only. Keep the
    # capsule fully active through the entire lower segment.
    proximal=np.minimum(above,xyz[:,2]-j[2])
    mask=(1-smooth((dist-radius)/.16))*(1-smooth(proximal/.34))
    return mask,{upper:shank*u,lower:shank*(1-u),paw:1-shank}
for o in meshes:
    active(o)
    n=o.name
    xyz=coords(o)
    x,y,z=xyz.T
    if n=='Mantle':
        weights={name:np.exp(-((y-(a[1]+c[1])/2)/.32)**2) for name,a,c in zip(axis,points,points[1:])}
        total=sum(weights.values())
        fields=[limb_weights(foot_name,xyz) for foot_name in legs]
        masks=np.array([m for m,_ in fields])
        m_leg=np.maximum.reduce(masks)
        for key in weights:
            weights[key]=weights[key]/total*(1-m_leg)
        scale=m_leg/np.maximum(masks.sum(0),1e-12)
        for mask,groups in fields:
            for key,w in groups.items():
                weights[key]=scale*mask*w
        chin=smooth((-1.45-y)/.15)*smooth((1.015-z)/.039)*smooth((.21-abs(x-.044))/.10)
        for key in weights:
            weights[key]*=1-chin
        weights['Jaw']=chin
    elif n in ('Mouth','Mouth.001'):
        chin=.5*smooth((1.003-z)/.012)
        weights={'Nose':1-chin,'Jaw':chin}
    elif n=='Tail':
        from mathutils.kdtree import KDTree
        tree=KDTree(len(line))
        for i,v in enumerate(line):tree.insert(v,i)
        tree.balance()
        u=np.array([arc[tree.find(v)[1]] for v in xyz])*6/arc[-1]
        weights={name:np.maximum(0,1-abs(u-i+.5)) for i,name in enumerate(['Pelvis']+tails)}
        weights['Pelvis']=np.maximum(0,1-u*4)
    elif n in legs:
        _,weights=limb_weights(n,xyz)
    elif n.startswith('Ear'):
        weights=blend('Head','Ear_'+('L' if n=='Ear' else 'R'),(z-1.55)/.29)
    elif n.startswith('Whisker'):
        weights=blend('Nose','Whisker_'+('L' if int(n.split('.')[-1] if '.' in n else 0)<11 else 'R'),(abs(x-.044)-.1)/.28)
    else:
        weights={'Head' if n.startswith('Eye') else 'Nose':np.ones(len(x))}
    for name,w in weights.items():
        group=o.vertex_groups.new(name=name)
        for i in np.flatnonzero(w>1e-6):group.add([int(i)],float(w[i]),'REPLACE')
    b.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4)
    b.ops.object.vertex_group_normalize_all(lock_active=False)
    o.parent=rig
    skin_mod=o.modifiers.new('Skin','ARMATURE')
    skin_mod.object=rig
    skin_mod.use_deform_preserve_volume=True
ad=rig.animation_data_create()
pb=rig.pose.bones
clips={'Idle':120,'Walk':30,'Alert':96,'Eat':60}
def diagonal(upper):
    return 1 if upper in ('FrontUpper_L','HindUpper_R') else -1

def stride(chain,t,walk,bounce,pitch):
    upper,lower,paw,a=chain
    first,second=pb[upper].bone,pb[lower].bone
    # Solve in the parent's sagittal plane. Walk spine yaw preserves height.
    sign=diagonal(upper)
    reach=.135*sign*cos(t) if walk else 0
    lift=.085*max(0,sign*sin(t))**2 if walk else 0
    if not upper.startswith('Front'):
        pitch=0
    origin=first.head_local
    pivot=pb['Spine_01'].bone.head_local
    shoulder=pivot+Q((1,0,0),pitch)@(origin-pivot)
    down=shoulder.z+bounce-a.z-lift
    dy=a.y+reach-shoulder.y
    l1,l2=[np.hypot(*(bone.tail_local-bone.head_local)[1:]) for bone in (first,second)]
    # Let the shoulder glide down when a planted foot exceeds full reach.
    drop=max(0.,down-np.sqrt(max(0.,(l1+l2)**2-dy*dy)))
    down-=drop
    basis=first.matrix_local.to_quaternion()
    pb[upper].location=basis.inverted()@Q((1,0,0),-pitch)@V((0,0,-drop))
    bend=acos(np.clip((dy*dy+down*down-l1*l1-l2*l2)/(2*l1*l2),-1,1))
    if upper.startswith('Front'):
        bend=-bend
    angle=atan2(dy,down)-atan2(l2*sin(bend),l1+l2*cos(bend))
    def rest(bone):
        v=bone.tail_local-bone.head_local
        return atan2(v.y,-v.z)
    u=angle-rest(first)
    d=angle+bend-rest(second)
    for key,theta in ((upper,u-pitch),(lower,d-u),(paw,-d)):
        rotate(key,(1,0,0),theta)

def rotate(n,axis,angle):
    basis=pb[n].bone.matrix_local.to_3x3()
    pb[n].rotation_quaternion=Q(basis.inverted()@V(axis),angle)

def eat_pose(t):
    bite=6*t
    pitch=-.26-.012*sin(t)
    hip=.14*pitch
    X=(1,0,0)
    for n,fraction in zip(axis[:4],(.14,.30,.30,.26)):
        rotate(n,X,pitch*fraction)
    # Keep the hip joint fixed in world space and cancel inherited pitch.
    pelvis=pb['Pelvis'].bone.head_local
    offset=pb['HindUpper_L'].bone.head_local-pelvis
    shift=offset-Q(X,hip)@offset
    pb['Root'].location=pb['Root'].bone.matrix_local.to_3x3().inverted()@shift
    # The measured hips are slightly asymmetric. Cancel the residual
    # pitch displacement individually to plant both hind soles.
    for side in 'LR':
        p=pb['HindUpper_'+side]
        arm=p.bone.head_local-pelvis
        correction=arm-Q(X,hip)@arm-shift
        p.location=p.bone.matrix_local.to_quaternion().inverted()@Q(X,-hip)@correction
    # Restore distal tail height at the second joint before adding yaw.
    base=pb['Tail_01'].bone
    arm=base.head_local-pelvis
    drop=(shift+Q(X,hip)@arm-arm).z
    correction=-drop/(base.tail_local-base.head_local).y
    rotate('Tail_01',X,-hip+correction)
    rotate('Tail_02',X,-correction)
    for i,n in enumerate(tails[2:]):
        rotate(n,(0,0,1),.009*sin(t-i*.45))
    rotate('Neck',X,.30)
    rotate('Head',X,.38+.023*sin(bite))
    rotate('Jaw',X,.078*(1-cos(bite)))
    rotate('Nose',X,.021*sin(bite+.4))
    for side,k in [('L',1),('R',-1)]:
        rotate('HindUpper_'+side,X,-hip)
        rotate('Whisker_'+side,(0,0,1),k*.074*sin(bite+.3))
        # Build absolute segment rotations, then remove each parent's
        # rotation before converting to the bone's own rest frame.
        parent=Q(X,pitch)
        for part,aim,twist in [
            ('Upper',(.23*k,-1,-.31),.28*k),
            ('Lower',(.24*k,-1,.22+.045*sin(bite)),.94*k)]:
            p=pb['Front'+part+'_'+side]
            rest=p.bone.tail_local-p.bone.head_local
            direction=V(aim).normalized()
            q=Q(direction,twist)@rest.rotation_difference(direction)
            basis=p.bone.matrix_local.to_quaternion()
            p.rotation_quaternion=basis.inverted()@parent.inverted()@q@basis
            parent=q
        paw=pb['FrontPaw_'+side]
        basis=paw.bone.matrix_local.to_quaternion()
        normal=V((k*.91,.35,.44)).normalized()
        toes=V((0,-1,.19+.035*sin(bite)))
        y=-(toes-normal*normal.dot(toes)).normalized()
        z=-normal
        cup=Matrix((y.cross(z),y,z)).transposed().to_quaternion()
        paw.rotation_quaternion=basis.inverted()@parent.inverted()@cup@basis

for name,length in clips.items():
    action=b.data.actions.new(name)
    ad.action=action
    ad.action_slot=action.slots.new('OBJECT',rig.name)
    anim_utils.action_ensure_channelbag_for_slot(ad.action,ad.action_slot)
    for f in range(length+1):
        s.frame_set(f)
        t=tau*f/length
        walk=name=='Walk'
        alert=name=='Alert'
        for pose in pb:
            pose.rotation_mode='QUATERNION'
            pose.matrix_basis=Matrix.Identity(4)
        if name=='Eat':
            eat_pose(t)
        else:
            rotate('Spine_01',(0,0,1) if walk else (1,0,0),.035*sin(t) if walk else .014*sin(2*t))
            rotate('Head',(1,0,0),-.28*(1-cos(t))/2 if alert else .035*sin(2*t))
            rotate('Neck',(0,0,1),.52*sin(t) if alert else 0)
            rotate('Nose',(1,0,0),.065*cos(12*t))
            for k,side in enumerate('LR'):
                rotate('Ear_'+side,(0,1,0),(-1)**k*(.27+.16*sin(t+k) if alert else .32*max(0,cos(t-2-k))**50))
                rotate('Whisker_'+side,(0,0,1),(-1)**k*.11*sin(12*t+k))
            for i,n in enumerate(tails):
                rotate(n,(0,0,1),.085*sin(t-i*.84) if walk else .045*sin(t+i*.3))
                if alert and i>=3:rotate(n,(1,0,0),-.08*(1-cos(t)))
            bounce=.008*sin(t)**2 if walk else 0
            pb['Root'].location=pb['Root'].bone.matrix_local.to_3x3().inverted()@V((0,0,bounce))
            for chain in legs.values():
                stride(chain,t,walk,bounce,0 if walk else .014*sin(2*t))
        for pose in pb:
            pose.keyframe_insert('rotation_quaternion',frame=f)
        for upper,_,_,_ in legs.values():
            pb[upper].keyframe_insert('location',frame=f)
        pb['Root'].keyframe_insert('location',frame=f)
    slot=ad.action_slot
    ad.action=None
    track=ad.nla_tracks.new()
    track.name=name
    strip=track.strips.new(name,0,action)
    strip.action_slot=slot
    strip.extrapolation='NOTHING'
s.frame_start=0
s.frame_end=120
s.frame_set(0)
b.ops.export_scene.gltf(filepath=target,export_format='GLB',export_yup=True,export_all_influences=False,export_nla_strips=True,export_animation_mode='NLA_TRACKS',export_frame_range=False)
s=fresh(target)
rig=next(o for o in s.objects if o.type=='ARMATURE')
ad=rig.animation_data
objects=[o for o in s.objects if o.type=='MESH']
# glTF stores skin weights but has no preserve-volume flag.
for o in objects:
    for mod in o.modifiers:
        if mod.type=='ARMATURE':mod.use_deform_preserve_volume=True
feet=[o for o in objects if o.name.startswith('Sole')]
# glTF activates the first action and offsets imported strips to scene start.
ad.action=None
tracks={tr.name:tr for tr in ad.nla_tracks}
ad.use_nla=False
def show(name,f):
    if name=='Rest':
        ad.action=None
        for pose in rig.pose.bones:
            pose.matrix_basis=Matrix.Identity(4)
        s.frame_set(0)
        return
    strip=tracks[name].strips[0]
    if ad.action!=strip.action:
        ad.action=strip.action
        ad.action_slot=strip.action_slot
    s.frame_set(round(strip.action_frame_start)+f)

def world(o):
    e=o.evaluated_get(ctx.evaluated_depsgraph_get())
    mat=np.array(e.matrix_world)
    return coords(e)@mat[:3,:3].T+mat[:3,3]

lengths={tr.name:round(tr.strips[0].frame_end-tr.strips[0].frame_start) for tr in ad.nla_tracks}
report=dict(vertices=sum(len(o.data.vertices) for o in objects),bones=len(rig.data.bones),animations=lengths,max_influences=max(sum(g.weight>0 for g in v.groups) for o in objects for v in o.data.vertices),min_z={})
show('Rest',0)
mantle=s.objects['Mantle']
skin=world(mantle)
report['limb_sections']=sections
seams={}
bottom={}
for o in feet:
    p=world(o)
    if o.name.startswith('Sole front'):
        bottom[o.name]=p[:,2]<p[:,2].min()+.012
    rim=p[:,2]>=p[:,2].max()-.010
    c=p[rim].mean(0)
    # Freeze correspondences in bind pose so sliding cannot hide behind rematching.
    distances=np.linalg.norm(skin-c,axis=1)
    ids=distances.argsort()[:8]
    seams[o.name]=(rim,ids,distances[ids])
drift=stance=walk_stance=0.
hind_error={n:0. for n in legs if n.startswith('Sole hind')}
clip_drift={}
tail_error=0.
jaw_angles={}

peaks={o.name:0. for o in feet}
for name,count in [('Rest',0),*clips.items()]:
    clip_drift[name]={o.name:0. for o in feet}
    jaw_angles[name]=[]
    minima={o.name:float('inf') for o in feet}
    for f in range(count+1):
        show(name,f)
        jaw_angles[name].append(rig.pose.bones['Jaw'].rotation_quaternion.angle)
        if name=='Eat':
            tail_error=max(tail_error,abs(float(world(s.objects['Tail'])[:,2].min())))
        skin=world(mantle)
        for o in feet:
            p=world(o)
            z=float(p[:,2].min())
            minima[o.name]=min(minima[o.name],z)
            rim,ids,baseline=seams[o.name]
            d=np.linalg.norm(skin[ids]-p[rim].mean(0),axis=1)
            error=float(abs(d-baseline).max())
            drift=max(drift,error)
            clip_drift[name][o.name]=max(clip_drift[name][o.name],error)
            if name=='Eat':
                if o.name in hind_error:
                    hind_error[o.name]=max(hind_error[o.name],abs(z))
                continue
            if name=='Walk':
                if diagonal(legs[o.name][0])*sin(tau*f/count)>1e-6:
                    peaks[o.name]=max(peaks[o.name],z)
                    continue
                walk_stance=max(walk_stance,abs(z))
            stance=max(stance,abs(z))
    report['min_z'][name]=minima
# Freeze the rest contact vertices, then measure the deformed mesh,
# including the normal transform, at the middle bite.
bite_frame=25
show('Eat',bite_frame)
mouth=np.mean([world(s.objects[n]).mean(0) for n in ('Mouth','Mouth.001')],axis=0)
palms=[]
report['eat_measurement_frame']=bite_frame
report['eat_mouth']=mouth.tolist()
for side,n in zip('LR',('Sole front','Sole front.001')):
    o=s.objects[n]
    e=o.evaluated_get(ctx.evaluated_depsgraph_get())
    normals=np.empty((len(e.data.vertices),3),'f')
    e.data.vertices.foreach_get('normal',normals.ravel())
    normals=normals[bottom[n]]@np.linalg.inv(np.array(e.matrix_world)[:3,:3])
    normals/=np.linalg.norm(normals,axis=1,keepdims=True)
    normal=normals.mean(0)
    normal/=np.linalg.norm(normal)
    palm=world(o)[bottom[n]].mean(0)
    palms.append(palm)
    toward=mouth-palm
    report['eat_palm_center_'+side]=palm.tolist()
    report['eat_palm_normal_'+side]=normal.tolist()
    report['eat_palm_to_mouth_dot_'+side]=float(normal@toward/np.linalg.norm(toward))
    report['eat_palm_inward_x_'+side]=float(normal[0])
report['eat_palm_gap']=float(np.linalg.norm(palms[1]-palms[0]))
report['eat_palms_ok']=(report['eat_palm_gap']<.32 and
    report['eat_palm_inward_x_L']>.35 and report['eat_palm_inward_x_R']<-.35 and
    all(report['eat_palm_to_mouth_dot_'+k]>.55 and min(report['eat_palm_normal_'+k][1:])>0 for k in 'LR'))
angles=jaw_angles['Eat']
bites=sum(a<b>c for a,b,c in zip(angles,angles[1:],angles[2:]))
closed_error=max(max(jaw_angles[n]) for n in ('Idle','Walk','Alert'))
report.update(eat_tail_max_abs_min_z=tail_error,eat_bites=bites,
              eat_jaw_peak_rad=max(angles),closed_jaw_error_rad=closed_error,
              ankle_drift=clip_drift,walk_stance_error=walk_stance,eat_hind_max_abs_min_z=hind_error,
              max_ankle_drift=drift,max_stance_error=stance,peak_lift=peaks)
report['ok']=(lengths==clips and report['bones']==31 and 'Jaw' in rig.data.bones
              and bites==6 and .12<=max(angles)<=.18 and closed_error<.001
              and tail_error<.002 and walk_stance<.001
              and len(hind_error)==2 and max(hind_error.values())<.002 and report['max_influences']<=4
              and len(feet)==4 and drift<.005 and report['eat_palms_ok'] and stance<.001 and min(peaks.values())>.05
              and all(z>=-.005 for row in report['min_z'].values() for z in row.values()))
report['vertex_budget_ok']=30000<=report['vertices']<=50000
report['pass']=report['ok'] and report['vertex_budget_ok']
(out/'mouse_rig_qa.json').write_text(json.dumps(report,indent=2))
print('QA',json.dumps(report),flush=True)
s.render.engine='CYCLES'
s.cycles.samples=10
s.render.resolution_x=640
s.render.resolution_y=480
s.render.resolution_percentage=100
s.world=b.data.worlds.new('Sky')
s.world.color=(.55,.55,.55)
b.ops.mesh.primitive_plane_add(size=100)
b.ops.object.light_add(type='AREA',location=(2,-3,6))
ctx.object.data.energy=550
ctx.object.data.size=5
b.ops.object.camera_add()
cam=s.camera=ctx.object
cam.data.type='ORTHO'
sheet=b.data.images.new('Sheet',1280,960)
pixels=np.zeros((960,1280,4),'f')
views=[('Eat',bite_frame,(-1.85,-5,-.12),(.044,-1.21,1.01),1.55),
       ('Eat',bite_frame,(5,-.4,.32),(.044,-.24,1.04),3.14),
       ('Walk',7,(5,-.7,.42),(.044,-.30,.77),3.27),
       ('Walk',22,(5,-.7,.42),(.044,-.30,.77),3.27)]
for i,(name,f,offset,target_point,scale) in enumerate(views):
    show(name,f)
    focus=V(target_point)
    cam.location=focus+V(offset)
    cam.data.ortho_scale=scale
    cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(out/'mouse_rig_qa.png')
    b.ops.render.render(write_still=True)
    img=b.data.images.load(s.render.filepath,check_existing=False)
    row=480*(1-i//2)
    col=640*(i%2)
    pixels[row:row+480,col:col+640]=np.array(img.pixels[:]).reshape(480,640,4)
sheet.pixels.foreach_set(pixels.ravel())
sheet.filepath_raw=s.render.filepath
sheet.file_format='PNG'
sheet.save()


