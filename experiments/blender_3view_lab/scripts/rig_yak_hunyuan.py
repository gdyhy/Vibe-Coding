"""Track A. Run with Blender 5.3 in background. All distances in metres."""
from pathlib import Path
import json, struct, math
from math import sin, cos, pi, radians
import bpy, bmesh, numpy as np
from mathutils import Vector as V, Quaternion
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot

out = Path(__file__).resolve().parents[1] / 'out_yak'
raw = out/'yak_raw.glb'
dst = out/'yak_hunyuan_rigged.glb'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = 30
bpy.ops.import_scene.gltf(filepath=str(raw))
body = max(sc.objects, key=lambda o: len(o.data.vertices) if o.type=='MESH' else 0)
def active(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active=o

def coords(o):
    a=np.empty(len(o.data.vertices)*3,np.float32)
    o.data.vertices.foreach_get('co',a)
    return a.reshape(-1,3)

active(body)
world=body.matrix_world.copy()
body.parent=None
body.matrix_world=world
body.scale*=2.5
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
P=coords(body)
body.location.z=-float(P[:,2].min())
bpy.ops.object.transform_apply(location=True,rotation=False,scale=False)
P=coords(body)
x,y,z=P.T
tip=P[(y<y.min()+.012)&(z<1)].mean(0)
print('RAW',len(P),P.min(0),P.max(0),'nose',tip,flush=True)
feet={}
for front in (True,False):
    for side in (1,-1):
        mask=((y<0)==front)&(side*x>0)&(z<.16)
        foot=P[mask].mean(0)
        feet[front,side]=foot
        print('FOOT',front,side,foot,z[mask].min(),flush=True)
assert len(P)>900000 and tip[0]>.2 and tip[1]<-1.4
scores=[]
for name in ('Codex','Claude'):
    fp=out/'raw_audit'/(name+'_human.json')
    if fp.exists():
        record=json.loads(fp.read_text(encoding='utf8'))
        if record[1]==0 and isinstance(record[-1],(float,int)):
            scores.append(record[-1])
passed=len(scores)==2 and sum(scores)/2>=8.5
import hashlib
# User-approved Track A comparison only.
exception=hashlib.sha256(raw.read_bytes()).hexdigest()=='77efc9db8a29eb5c91f2aa92a7068b3af5a7601572e79393e35e937f826b377f'
if not (passed or exception):
    (out/'yak_hunyuan_qa.json').write_text(json.dumps(dict(
        status='blocked_before_rigging',raw_vertices=len(P),scale=2.5,
        raw_scores=scores,required_average=8.5,raw_gate_passed=False,
        scaled_bounds=[P.min(0).tolist(),P.max(0).tolist()],
        nose_sample=tip.tolist(),bone_count=None,animations=None,
        max_influences=None,poses=None,jaw_open_rad=None),indent=2),encoding='utf8')
    print('BLOCKED: raw asset gate',scores,'required 8.5. No rig or export performed.')
    raise SystemExit(0)

# Bake the packed metallic/roughness channels for glTF, which cannot store a clamp node.
for mat in body.data.materials:
    nt=mat.node_tree
    bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    for link in bs.inputs['Base Color'].links:
        im=link.from_node.image
        px=np.empty(len(im.pixels),np.float32)
        im.pixels.foreach_get(px)
        rgb=px.reshape(-1,4)[:,:3]
        # Deepen the undercoat while preserving pale horn and muzzle highlights.
        rgb*=np.array((.92,.907,.895),dtype='f')
        rgb*=1-np.clip((.42-rgb.max(axis=1,keepdims=True))/.35,0,1)*(.145,.16,.14)
        im.pixels.foreach_set(px)
        im.update()
        im.pack()
    for node in nt.nodes:
        if node.type=='TEX_IMAGE' and node.image and node.image.colorspace_settings.name=='Non-Color':
            if any(link.to_node.type=='SEPARATE_COLOR' for link in node.outputs[0].links):
                im=node.image
                px=np.empty(len(im.pixels),np.float32)
                im.pixels.foreach_get(px)
                px[1::4]=np.maximum(.78,px[1::4])
                px[2::4]=0
                im.pixels.foreach_set(px)
                im.update()
                im.pack()
    for link in list(bs.inputs['Metallic'].links):
        nt.links.remove(link)
    bs.inputs['Metallic'].default_value=0
    bs.inputs['Roughness'].default_value=1

def editmesh():
    bm=bmesh.new()
    bm.from_mesh(body.data)
    return bm
def commit(bm):
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()
bm=editmesh()
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
commit(bm)
dec=body.modifiers.new('UV collapse','DECIMATE')
dec.ratio=51500/len(body.data.vertices)
dec.use_collapse_triangulate=True
bpy.ops.object.modifier_apply(modifier=dec.name)
assert len(body.data.uv_layers)
# Face-local axes: lateral, rostral, vertical. Determine the lip height from the chin.
up=V((0,0,1))
F=V((.54,-.842,0)).normalized()
R=F.cross(up)*-1
nose=V(tip)+R*.047
def local(p):
    d=p-nose
    return d.dot(R),d.dot(F),p.z
def pt(u,t,h):
    return V((nose.x,nose.y,h))+R*u+F*t
bm=editmesh()
chin=min(v.co.z for v in bm.verts if abs(local(v.co)[0])<.07 and -.12<local(v.co)[1]<0)
lip=chin+.055
hinge=pt(0,-.225,lip+.155)
print('CHIN LIP TMJ',chin,lip,hinge,flush=True)


def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)

def tissue(name,color,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    return m

mucosa=tissue('Wet mucosa',(.064,.012,.016),.46)
enamel=tissue('Ivory',(.81,.68,.46),.31)
pink=tissue('Tongue',(.52,.105,.14),.31)
gum=tissue('Gingiva',(.36,.073,.081),.38)
pad=tissue('Keratin',(.49,.28,.19),.42)
# Bisect the snout, split the anterior arc and bridge its boundary to a recessed throat.
region=[v for v in bm.verts if local(v.co)[1]>-.32 and abs(v.co.z-lip)<.13]
edges={e for v in region for e in v.link_edges}
faces={f for e in edges for f in e.link_faces}
cut=bmesh.ops.bisect_plane(bm,geom=region+list(edges)+list(faces),
    plane_co=pt(0,0,lip),plane_no=up,dist=.000001)['geom_cut']
arc=[e for e in cut if isinstance(e,bmesh.types.BMEdge) and
     min(local(v.co)[1] for v in e.verts)>-.112]
assert arc
bmesh.ops.split_edges(bm,edges=arc)
border=[e for e in bm.edges if e.is_boundary and all(
    abs(v.co.z-lip)<.00001 and local(v.co)[1]>-.16 for v in e.verts)]
loop=[border[0].verts[0]]
while border:
    e=next((e for e in border if loop[-1] in e.verts),None)
    if not e: break
    border.remove(e)
    loop.append(e.other_vert(loop[-1]))
    if loop[-1]==loop[0]:break
assert loop.pop()==loop[0] and len(loop)>8
body.data.materials.append(mucosa)
mi=len(body.data.materials)-1
bm.verts.index_update()
dark=tissue('Charcoal muzzle',(.022,.014,.013),.52)
body.data.materials.append(dark)
di=len(body.data.materials)-1
# The two sides of the split share endpoints. Preserve their correspondence
# for a virtual QA closure, including when the mandible rotates.
pairs={}
for i,v in enumerate(loop):
    pairs.setdefault(tuple(v.co),[]).append(i)
ends=[a[0] for a in pairs.values() if len(a)==1]
assert len(ends)==2 and all(len(a)<=2 for a in pairs.values())
start=max(ends,key=lambda i:local(loop[i].co)[0])
loop=loop[start:]+loop[:start]
mid=len(loop)//2
assert all((loop[i].co-loop[-i].co).length<1e-6 for i in range(1,mid))
if sum(f.calc_center_median().z-lip for f in loop[mid//2].link_faces)<0:
    loop=[loop[0]]+loop[:0:-1]
length=np.cumsum([0]+[(loop[i].co-loop[i-1].co).length for i in range(1,mid+1)])
angles=[pi*length[min(i,len(loop)-i)]/length[-1]*(1 if i<=mid else -1) for i in range(len(loop))]
base=[local(v.co) for v in loop]
for v,(u,t,h),a in zip(loop,base,angles):
    v.co.z=lip+.004*max(-1,min(1,sin(a)*5))
rim=[v.co.copy() for v in loop]
previous=loop
for k in range(1,15):
    ring=[]
    for (u,t,h),angle in zip(base,angles):
        sn=sin(angle)
        side=max(-1,min(1,sn*6))
        d=math.hypot(u,t+.075)
        if k<=5:
            # Rounded vermilion roll, with separate upper and lower margins.
            a=k*pi/5
            scale=1-(.007-.007*cos(a)-.002*sin(a))/d
            q=pt(u*scale,-.075+(t+.075)*scale,lip+side*(.004-.0039*sin(a)))
        else:
            a=(k-5)/9
            scale=(1-.014/d)*(1-a)
            width=.037-.011*a
            depth=.016 if sn<0 else .024
            # Tuck the cheek walls medially before descending past the
            # thin lateral fur folds beneath the muzzle.
            inward=1-(1-a)**(3.8+2.2*smooth((-u-.035)/.035))
            lateral=u*(1-.014/d)*(1-inward)+width*cos(angle)*inward
            q=pt(lateral,-.075+(t+.075)*scale-.109*a,
                 lip+side*.0018*(1-a)+sn*(depth*sin(pi*a)+.009*a))
        ring.append(bm.verts.new(q))
    for i in range(len(loop)):
        f=bm.faces.new((previous[i-1],previous[i],ring[i],ring[i-1]))
        f.material_index=di if k<=5 else mi
    previous=ring
f=bm.faces.new(previous)
f.material_index=mi
bmesh.ops.triangulate(bm,faces=[f])
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
assert all(e.is_manifold for v in loop for e in v.link_edges)
commit(bm)
body.name='Yak_Body'
# Keep the lining welded to the lips. Its material primitive is named for glTF.
mucosa.name='Yak_OralCavity'
for f in body.data.polygons:f.use_smooth=True
P=coords(body)
for (front,side),foot in feet.items():
    mask=((P[:,1]<0)==front)&(side*P[:,0]>0)&(P[:,2]<.23)
    P[mask,2]-=P[mask,2].min()*np.clip((.23-P[mask,2])/.1,0,1)
body.data.vertices.foreach_set('co',P.ravel())
arm=bpy.data.armatures.new('YakRig')
rig=bpy.data.objects.new('YakRig',arm)
sc.collection.objects.link(rig)
active(rig)
bpy.ops.object.mode_set(mode='EDIT')
B={}
def bone(name,h,t,parent=None,connected=False):
    b=arm.edit_bones.new(name)
    b.head,b.tail=h,t
    if parent:
        b.parent=arm.edit_bones[parent]
        b.use_connect=connected
    b.align_roll(V((0,0,1)) if abs(b.vector.normalized().z)<.97 else V((0,1,0)))
    B[name]=(b.head.copy(),b.tail.copy())
    return name

def chain(names,points,parent):
    for i,n in enumerate(names):
        parent=bone(n,points[i],points[i+1],parent,i>0)

bone('Root',(0,0,0),(0,0,.25))
axial=['Pelvis','Spine_01','Spine_02','Spine_03','Withers','Neck_01','Neck_02','Neck_03','Head']
chain(axial,[(0,.91,1.05),(0,.65,1.1),(0,.33,1.14),(0,0,1.16),
    (0,-.3,1.2),(0,-.55,1.23),(0,-.72,1.2),(.035,-.89,1.15),
    (.09,-1.03,1.09),pt(0,-.025,lip+.08)],'Root')
bone('Jaw',hinge,pt(0,-.018,lip-.025),'Head')
tongues=['Tongue_%02d'%i for i in range(1,4)]
chain(tongues,[pt(0,t,lip+h) for t,h in [(-.21,.009),(-.14,-.002),(-.077,-.004),(-.018,.002)]],'Jaw')
legs={}
for s,side in [(1,'L'),(-1,'R')]:
    bone('Ear_'+side,pt(.12*s,-.36,1.16),pt(.25*s,-.37,1.2),'Head')
    chain(['Skirt_'+side+'_01','Skirt_'+side+'_02'],[(s*.27,0,.91),(s*.31,0,.71),(s*.31,0,.5)],'Spine_02')
    for front in (True,False):
        x,y,_=feet[front,s]
        if front:
            names=['FrontShoulder','FrontUpper','FrontLower','FrontCannon','FrontHoof']
            yz=[(-.38,1.24),(-.59,.95),(y+.075,.69),(y-.015,.365),(y+.035,.118),(y-.055,.018)]
        else:
            names=['HindUpper','HindLower','HindCannon','HindHoof']
            yz=[(.77,1.11),(.63,.715),(.88,.407),(y+.04,.122),(y-.055,.018)]
        names=[n+'_'+side for n in names]
        legs[front,s]=names
        chain(names,[(x,j,k) for j,k in yz],'Withers' if front else 'Pelvis')
tails=['Tail_%02d'%i for i in range(1,7)]
chain(tails,[(0,1.02,1.31),(0,1.13,1.25),(0,1.19,1.13),(0,1.23,1),
    (0,1.25,.86),(0,1.26,.72),(0,1.26,.56)],'Pelvis')
arm.edit_bones['Neck_01'].use_connect=False
bpy.ops.object.mode_set(mode='OBJECT')
for b in rig.pose.bones:b.rotation_mode='QUATERNION'


def capsule(p,names,width):
    distances=[]
    for n in names:
        a,b=B[n]
        d=b-a
        distances.append((p-a-d*max(0,min(1,(p-a).dot(d)/d.length_squared))).length_squared)
    w=[math.exp((min(distances)-d)/width**2) for d in distances]
    return {n:v/sum(w) for n,v in zip(names,w)}

def mix(a,b,t):
    return {n:a.get(n,0)*(1-t)+b.get(n,0)*t for n in a.keys()|b.keys()}

def skin(p,i):
    x,y,z=p
    s=1 if x>-.03 else -1
    side='L' if s==1 else 'R'
    u,t,h=local(p)
    if t>-.31 and y<-.97 and abs(u)<.24 and h<lip+.11:
        band=.00008+.016*smooth((-t-.090)/.078)
        vertical=smooth(.5+.5*(lip-h)/band)
        # Feather both lips into a shared commissure without moving the teeth.
        corner=smooth((abs(u)-.036)/.062)*smooth((.052-abs(h-lip))/.04)
        jaw=(vertical*(1-corner)+.5*corner)*smooth((t+.31)/.117)
        return {'Jaw':jaw,'Head':1-jaw}
    w=capsule(p,axial,.145)
    if y<-.87:
        w=mix(w,{'Head':1},smooth((-y-.87)/.21))
        if abs(u)>.125 and 1.06<z<1.32 and -.5<t<-.27:
            w=mix(w,{'Ear_'+('L' if u>0 else 'R'):1},smooth((abs(u)-.125)/.08))
    if y>1.01:
        w=mix(w,capsule(p,tails,.063),smooth((y-1.01)/.14))
    front=y<0
    names=legs[front,s]
    fx,fy,_=feet[front,s]
    dist=math.hypot(x-fx,y-fy)
    factor=smooth((1.15-z)/.58)*smooth((.45-dist)/.23)
    if z<.43 and dist<.25:factor=1
    if factor:w=mix(w,capsule(p,names,.075),factor)
    if -.28<y<.49 and z<.87:
        w=mix(w,capsule(p,['Skirt_'+side+'_01','Skirt_'+side+'_02'],.09),
              .68*smooth((.87-z)/.34)*smooth((.4-abs(y-.08))/.18))
    return w

meshes=[]
def bind(obj,weights):
    groups={}
    for v in obj.data.vertices:
        w=weights(v.co,v.index)
        top=sorted(((a,n) for n,a in w.items() if a>1e-5),reverse=True)[:4]
        total=sum(a for a,n in top)
        assert total>0
        for a,n in top:
            if n not in groups:groups[n]=obj.vertex_groups.new(name=n)
            groups[n].add([v.index],a/total,'REPLACE')
    obj.parent=rig
    obj.modifiers.new('Skin','ARMATURE').object=rig
    meshes.append(obj)
bind(body,skin)

# Sweep elliptical cross sections along the snout. End caps share the rim vertices.
def anatomy(name,sections,material,parent):
    verts=[]; faces=[]
    N=24
    for rings in sections:
        base=len(verts)
        for j,(u,t,h,rx,rz) in enumerate(rings):
            for k in range(N):
                a=2*pi*k/N
                verts.append(pt(.86*(u+rx*cos(a)), -.104+.86*(t+.104),lip+.86*(h+rz*sin(a))))
                if j:
                    l=base+j*N+k; r=base+j*N+(k+1)%N
                    faces.append((l-N,r-N,r,l))
        faces.append(tuple(reversed(range(base,base+N))))
        faces.append(tuple(range(len(verts)-N,len(verts))))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(material)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh);bm.free()
    for f in mesh.polygons:f.use_smooth=True
    obj=bpy.data.objects.new(name,mesh)
    sc.collection.objects.link(obj)
    bind(obj,lambda p,i:{parent:1} if parent else capsule(p,tongues,.025))
    return obj

def crown(u,t,h,w,d,r):
    return [(u,t+d*a,h,w*b,r*b) for a,b in
            [(-1,.4),(-.76,.91),(0,1),(.76,.91),(1,.4)]]
anatomy('Yak_DentalPad',[crown(0,-.062,.012,.059,.019,.011)],pad,'Head')
anatomy('Yak_LowerGum',[crown(0,-.072,-.019,.056,.015,.010)],gum,'Jaw')
anatomy('Yak_LowerIncisors',[crown(i*.014,-.056-.001*i*i,-.009,.0068,.007,.010)
    for i in np.arange(-3.5,4)],enamel,'Jaw')
for upper in (True,False):
    anatomy('Yak_'+('Upper' if upper else 'Lower')+'Molars',
        [crown(s*.034,-.098-i*.010,.022 if upper else -.010,.008,.0049,.008)
        for s in (-1,1) for i in range(6)],enamel,'Head' if upper else 'Jaw')
tongue=anatomy('Yak_Tongue',[[(0,t,h,w,r) for t,h,w,r in [
    (-.185,.006,.019,.007),(-.166,.003,.026,.010),(-.14,0,.039,.016),
    (-.11,-.002,.036,.014),(-.078,-.003,.035,.012),(-.052,-.001,.032,.01),
    (-.045,.001,.025,.009),(-.039,.002,.012,.005)]]],pink,None)
# Separate the lining as a named primitive after weighting, retaining coincident rim weights.
active(body)
for f in body.data.polygons:f.select=f.material_index==mi
before=set(sc.objects)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.object.mode_set(mode='OBJECT')
for f in body.data.polygons:f.select=f.material_index==mi
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.separate(type='SELECTED')
bpy.ops.object.mode_set(mode='OBJECT')
cavity=(set(sc.objects)-before).pop()
cavity.name=cavity.data.name='Yak_OralCavity'
meshes.append(cavity)


active(rig)
pb=rig.pose.bones
anim=rig.animation_data_create()
durations={'Idle':120,'Walk':36,'Graze':120,'KneelDrink':150}
actions={}
X=V((1,0,0))
def rot(n,angle,axis=X):
    b=pb[n]
    b.rotation_quaternion=Quaternion(b.bone.matrix_local.to_3x3().inverted()@axis,angle)

def offset(n,d):
    b=pb[n]
    b.location=b.bone.matrix_local.to_3x3().inverted()@V(d)

P=coords(body)
contact={}
for (front,s),(fx,fy,_) in feet.items():
    near=np.hypot(P[:,0]-fx,P[:,1]-fy)<.22
    contact[front,s,False]=near&(P[:,2]<.15)
    contact[front,s,True]=near&(abs(P[:,2]-.365)<.065)
def pose(name,t):
    phase=2*pi*t
    low=smooth(min(t,1-t)/.28) if name in ('Graze','KneelDrink') else 0
    kneel=low if name=='KneelDrink' else 0
    walk=name=='Walk'
    for b in pb:b.matrix_basis=Quaternion().to_matrix().to_4x4()
    graze=low-kneel
    back=.066*graze
    rot('Pelvis',.34*kneel+back)
    offset('Pelvis',(0,0,-.012*kneel))
    rot('Spine_01',back)
    rot('Spine_02',back+.008*sin(phase)*(1-low))
    rot('Spine_03',back)
    for i,n in enumerate(tails):
        rot(n,.052*sin(phase-i*.45),up)
    for side,sign in [('L',1),('R',-1)]:
        rot('Ear_'+side,.09*sign*sin(phase*2),F)
        rot('Skirt_'+side+'_02',.035*sign*sin(phase))
    for (front,s),chain_names in legs.items():
        step=phase+(pi if s<0 else 0)+(0 if front else .86*pi)
        swing=sin(step) if walk else 0
        lift=max(0,cos(step)) if walk else 0
        # Absolute orientations in sagittal plane, converted to chain-local deltas.
        angles=([-.42,.26,-.19,1.555 if s>0 else 1.568,2.02] if front else [0,0,0,0])
        prev=.34*kneel+back*(4 if front else 1)
        for j,n in enumerate(chain_names):
            theta=angles[j]*kneel-.225*swing
            if j==len(chain_names)-2:theta+=.42*lift
            if j==len(chain_names)-1:theta=.26*lift+angles[j]*kneel
            rot(n,theta-prev)
            prev=theta
    for n in ['Neck_01','Neck_02','Neck_03','Head']:
        pitch=.135*graze+(.01 if n=='Head' else -.065)*kneel
        rot(n,pitch+(.012*sin(phase)*(1-low) if n!='Head' else 0))
    bite=max(0,1-abs(t-.5)*120/42)
    opening=sin(pi*bite*1.5)**2 if name=='Graze' else 0
    lap=.5-.5*cos(phase*5)
    degrees=22*opening+(16+2*lap)*kneel
    if name=='Idle':
        # Closed cud grinding about a vertical axis through the dental arcade.
        yaw=radians(.8)*sin(phase*3)
        rot('Jaw',yaw,up)
        pivot=pt(0,-.07,lip)-hinge
        offset('Jaw',pivot-Quaternion(up,yaw)@pivot+R*(.0014*sin(phase*3)))
    else:
        rot('Jaw',radians(degrees),R)
    for j,n in enumerate(tongues):
        rot(n,(-.075,.035,-.15)[j]*opening+
            (-.09+.06*lap,.07-.16*lap,-.12-.14*lap)[j]*kneel,R)
    offset('Tongue_01',F*(-.024+(.002*sin(phase*3) if name=='Idle' else 0)+.029*opening+(.023+.018*lap)*kneel))
    bpy.context.view_layer.update()
    # Calibrate neck elevation from posed muzzle rather than the armature origin.
    # Hold the neck steady through the bites instead of cancelling jaw motion.
    chin_open=hinge+Quaternion(R,radians(18 if kneel else 22))@(pt(0,-.055,chin)-hinge)
    muzzle=pb['Head'].matrix@arm.bones['Head'].matrix_local.inverted()@chin_open
    correction=(.105-.085*kneel-muzzle.z)*low
    parent_rot=pb['Withers'].matrix.to_3x3()@arm.bones['Withers'].matrix_local.to_3x3().inverted()
    offset('Neck_01',parent_rot.inverted()@V((0,0,correction)))
    if walk or low or name=='Idle':
        deformed=coords(body.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        for (front,s),names in legs.items():
            mask=contact[front,s,False]
            if front and kneel:
                # Include the full folded cannon, including vertices between the probes.
                mask=(P[:,1]<-.20)&(s*P[:,0]>0)&(P[:,2]<.43)
            dz=-float(deformed[mask,2].min())
            if walk:dz+=.075*max(0,cos(phase+(pi if s<0 else 0)+(0 if front else .86*pi)))
            parent=pb[names[0]].parent
            basis=parent.matrix.to_3x3()@parent.bone.matrix_local.to_3x3().inverted()
            offset(names[0],basis.inverted()@V((0,0,dz)))
    bpy.context.view_layer.update()

for name,duration in durations.items():
    act=bpy.data.actions.new(name)
    slot=act.slots.new('OBJECT',rig.name)
    bag=action_ensure_channelbag_for_slot(act,slot)
    actions[name]=(act,slot)
    tracks={}
    for f in range(duration+1):
        pose(name,f/duration)
        for b in pb:
            for prop in ('rotation_quaternion','location'):
                for i,value in enumerate(getattr(b,prop)):
                    tracks.setdefault((b.path_from_id(prop),i),[]).append(value)
    for (path,i),values in tracks.items():
        if max(values)-min(values)<1e-7:continue
        curve=bag.fcurves.new(path,index=i)
        curve.keyframe_points.add(len(values))
        curve.keyframe_points.foreach_set('co',np.column_stack((np.arange(len(values)),values)).astype('f').ravel())
        for k in curve.keyframe_points:k.interpolation='LINEAR'
        curve.update()
    track=anim.nla_tracks.new()
    track.name=name
    strip=track.strips.new(name,0,act)
    strip.action_slot=slot
    track.mute=True
    print('ACTION',name,len(bag.fcurves),flush=True)
for b in pb:b.matrix_basis=Quaternion().to_matrix().to_4x4()
sc.frame_start=0;sc.frame_end=150
sc.frame_set(0)
active(rig)
for o in meshes:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(dst),export_format='GLB',use_selection=True,
    export_animations=True,export_animation_mode='ACTIONS',export_all_influences=False,
    export_force_sampling=True,export_frame_range=False,export_optimize_animation_size=False)
with dst.open('rb') as stream:
    stream.seek(12)
    length,kind=struct.unpack('<II',stream.read(8))
    gltf=json.loads(stream.read(length))
    stream.seek(8,1)
    binary=stream.read()
def accessor(i):
    a=gltf['accessors'][i]
    v=gltf['bufferViews'][a['bufferView']]
    dtype={5126:'<f4',5121:'u1',5123:'<u2'}[a['componentType']]
    return np.ndarray((a['count'],4),dtype=dtype,buffer=binary,
        offset=v.get('byteOffset',0)+a.get('byteOffset',0),
        strides=(v.get('byteStride',4*np.dtype(dtype).itemsize),np.dtype(dtype).itemsize))
attrs=[p['attributes'] for m in gltf['meshes'] for p in m['primitives']]
weights=[accessor(a['WEIGHTS_0']) for a in attrs if 'WEIGHTS_0' in a]
qa=dict(exported_body_vertices=gltf['accessors'][attrs[0]['POSITION']]['count'],
    bone_count=len(gltf['skins'][0]['joints']),animations={
    a['name']:round(max(gltf['accessors'][s['input']]['max'][0] for s in a['samplers'])*30)
    for a in gltf['animations']},max_influences=max(int((w>0).sum(1).max()) for w in weights),
    body_vertices=len(body.data.vertices),raw_scores=scores,raw_gate_waived=exception,raw_gate_passed=passed,
    extra_weights=any('WEIGHTS_1' in a for a in attrs),poses={})
def show(name,frame):
    anim.action=None
    for b in pb:b.matrix_basis=Quaternion().to_matrix().to_4x4()
    if name!='Rest':
        anim.action,anim.action_slot=actions[name]
    sc.frame_set(frame)
    bpy.context.view_layer.update()

def measured(obj):
    return coords(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
def record(name):
    p=measured(body)
    m={}
    for (front,s),names in legs.items():
        x,y,_=feet[front,s]
        mask=(np.hypot(P[:len(p),0]-x,P[:len(p),1]-y)<.22)
        m[names[-1]]=float(p[mask&(P[:len(p),2]<.15),2].min())
        if front:
            m[names[-2]+'_carpus']=float(p[mask&(abs(P[:len(p),2]-.365)<.065),2].min())
    m['jaw_rad']=float(pb['Jaw'].rotation_quaternion.angle)
    m['incisor_min_z']=float(measured(bpy.data.objects['Yak_LowerIncisors'])[:,2].min())
    m['mesh_min_z']=float(p[:,2].min())
    if name=='Walk':
        horizontal=p@np.array([1,5,0])/math.sqrt(26)
        for front,label in [(True,'fore'),(False,'hind')]:
            a,b=[horizontal[contact[front,s,False]] for s in (1,-1)]
            m[label+'_projected_gap_m']=float(max(a.min()-b.max(),b.min()-a.max()))
    if name in ('Graze','KneelDrink'):
        m['neck_root_offset_m']=pb['Neck_01'].location.length
        m['pitch_rad']=[float(pb[n].rotation_quaternion.angle) for n in axial[-4:]]
        head_inv=arm.bones['Head'].matrix_local@pb['Head'].matrix.inverted()
        arc_depth=[local(head_inv@V(p[i]))[1] for i in indices]
        m['lip_setback_m']=max(arc_depth[:mid+1])-max(arc_depth[mid:])
    qa['poses'][name]=m


P=coords(body)
# Close only the aperture for containment tests. Exclude the inward roll.
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
kd=KDTree(len(P))
for i,p in enumerate(P):kd.insert(p,i)
kd.balance()
indices=[kd.find(p)[1] for p in rim]
assert len(set(indices))==len(rim)
outer=[tuple(f.vertices) for f in body.data.polygons if f.material_index!=di
       and local(f.center)[1]>-.40]
for i in range(mid):
    face=tuple(dict.fromkeys(indices[j] for j in (i,i+1,-i-1,-i)))
    outer.append(face)
used=np.unique([i for face in outer for i in face])
idx=dict(zip(used,range(len(used))))
outer=[tuple(idx[i] for i in face) for face in outer]
def inside(tree,p,direction):
    count=0
    for _ in range(32):
        q,_,_,_=tree.ray_cast(p,direction)
        if q is None:return count%2
        count+=1
        p=q+direction*.000002
    raise ValueError('nonconvergent ray')
def audit_frame():
    skin_xyz=measured(body)[used]
    tree=BVHTree.FromPolygons(skin_xyz.tolist(),outer)
    basis=(pb['Head'].matrix@arm.bones['Head'].matrix_local.inverted()).to_3x3()
    rays=[basis@v.normalized() for v in (R+up*.077,-R+up*.113,R-up*.153)]
    result={}
    for obj in meshes[1:]:
        bad=0
        for xyz in measured(obj).tolist():
            p=V(xyz)
            a,b=inside(tree,p,rays[0]),inside(tree,p,rays[1])
            if (a if a==b else inside(tree,p,rays[2]))==0:
                if sc.frame_current==0 and bad<4:print('OUTSIDE',obj.name,local(p),flush=True)
                bad+=1
        result[obj.name]=bad
    return result
qa['poke_through']={}
for clip,end in {'Rest':0,**durations}.items():
    stats=dict(frames=end+1,peak_by_mesh={},worst_frame=0,max_outside=0)
    angles_deg=[]
    for frame in range(end+1):
        show(clip,frame)
        angles_deg.append(round(math.degrees(pb['Jaw'].rotation_quaternion.angle),3))
        counts=audit_frame()
        for key,n in counts.items():
            stats['peak_by_mesh'][key]=max(stats['peak_by_mesh'].get(key,0),n)
        if sum(counts.values())>stats['max_outside']:
            stats.update(max_outside=sum(counts.values()),worst_frame=frame)
    stats['jaw_deg']=[min(angles_deg),max(angles_deg)]
    stats['peaks']=[i for i in range(1,end) if angles_deg[i]>angles_deg[i-1]
                    and angles_deg[i]>=angles_deg[i+1] and angles_deg[i]>15]
    qa['poke_through'][clip]=stats
    print('CONTAINMENT',clip,stats,flush=True)
sc.render.engine='CYCLES'
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.world=bpy.data.worlds.new('Studio')
sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.64,.71,.8,1)
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
def light(loc,power,size,target):
    bpy.ops.object.light_add(type='AREA',location=loc)
    o=bpy.context.object
    o.data.energy=power;o.data.shape='DISK';o.data.size=size
    o.rotation_euler=(V(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o
light((3,-4,5),620,3,(0,0,.8))
light((-2,2,4),850,2,(0,0,1))
bpy.ops.mesh.primitive_plane_add(size=200)
floor=bpy.context.object
floor.data.materials.append(tissue('Slate',(.19,.22,.24),.91))
bpy.ops.object.camera_add()
cam=sc.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.clip_start=.002
def render(target,direction,span,w,h,path):
    cam.location=V(target)+V(direction)
    cam.rotation_euler=(-V(direction)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=span
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)
W,H=960,640
sheet=np.ones((2*H,2*W,4),np.float32)
for j,(name,frame,direction) in enumerate([
        ('Rest',0,(4,-4,1.55)),('Walk',9,(5,-1,1)),
        ('Graze',60,(4,-2,.65)),('KneelDrink',75,(5,-.6,.55))]):
    show(name,frame)
    record(name)
    path=out/('yak_hunyuan_'+name+'.png')
    p=measured(body)
    center=(p.min(0)+p.max(0))/2
    render(center,direction,3.65,W,H,path)
    im=bpy.data.images.load(str(path),check_existing=False)
    im.colorspace_settings.name='sRGB'
    row,col=1-j//2,j%2
    sheet[row*H:(row+1)*H,col*W:(col+1)*W]=np.power(np.array(im.pixels[:]).reshape(H,W,4),2.2)
atlas=bpy.data.images.new('QA',width=W*2,height=H*2,float_buffer=True)
atlas.pixels.foreach_set(sheet.ravel())
sc.view_settings.view_transform='Standard'
atlas.save_render(str(out/'yak_hunyuan_qa.png'),scene=sc)
sc.view_settings.view_transform='AgX'
show('Graze',60)
floor.hide_render=True
upper=V(measured(bpy.data.objects['Yak_DentalPad']).mean(0))
bottom=V(measured(bpy.data.objects['Yak_LowerIncisors']).mean(0))
target=(upper+bottom)/2
view=(pb['Head'].matrix@arm.bones['Head'].matrix_local.inverted()).to_3x3()@F
view=Quaternion(R,.22)@view
light(target+view*.38+R*.12,4,.22,target)
render(target,view*.65,.39,1200,900,out/'yak_hunyuan_mouth_qa.png')
qa['jaw_open_rad']=qa['poses']['Graze']['jaw_rad']
qa['checks']={
    'stride':all(qa['poses']['Walk'][k+'_projected_gap_m']>0 for k in ('fore','hind')),
    'tuck':all(qa['poses'][k]['lip_setback_m']>0 for k in ('Graze','KneelDrink')),
    'folded_hooves':all(abs(qa['poses']['KneelDrink']['FrontHoof_'+k])<.01 for k in ('L','R')),
    'zero_poke_through':all(v['max_outside']==0 for v in qa['poke_through'].values()),
    'closed':qa['poke_through']['Walk']['jaw_deg'][1]==0 and qa['poke_through']['Idle']['jaw_deg'][1]<=3,
    'bites':len(qa['poke_through']['Graze']['peaks'])==3,
    'drink':16<=qa['poke_through']['KneelDrink']['jaw_deg'][1]<=20,
    'skeleton':qa['bone_count']>=44,
    'clips':qa['animations']==durations,
    'weights':qa['max_influences']<=4 and not qa['extra_weights'] and len(weights)==len(attrs),
    'jaw':qa['jaw_open_rad']>.35,
    'rest':all(abs(v)<.005 for k,v in qa['poses']['Rest'].items() if 'Hoof' in k),
    'kneel':all(abs(v)<.015 for k,v in qa['poses']['KneelDrink'].items() if 'HindHoof' in k or 'carpus' in k),
    'graze':.06<=qa['poses']['Graze']['incisor_min_z']<=.14}
(out/'yak_hunyuan_qa.json').write_text(json.dumps(qa,indent=2),encoding='utf8')
print(json.dumps(qa,indent=2))



