from pathlib import Path
import bpy, numpy as np
D=Path.home()/".gemini/antigravity/brain/05c9b6ec-b64f-4f3c-9c25-e97b9c6874ac/browser_sandbox/downloads"
O=Path(__file__).resolve().parents[1]/"out_commoner_hunyuan"
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30
bpy.ops.import_scene.fbx(filepath=str(D/"Waving.fbx"))
rig=next(o for o in s.objects if o.type=="ARMATURE")
m=next(o for o in s.objects if o.type=="MESH")
v=m.data.vertices
P=np.array([tuple(m.matrix_world@i.co) for i in v])
B={b.name.split(":")[-1]:np.array(rig.matrix_world@b.head_local) for b in rig.data.bones}
adj=[set() for _ in v]
for e in m.data.edges:
 a,b=e.vertices
 adj[a].add(b);adj[b].add(a)
def flood(seed,allowed):
 seen=set(seed); stack=list(seen)
 while stack:
  for j in adj[stack.pop()]:
   if j not in seen and allowed[j]:
    seen.add(j);stack.append(j)
 return seen

import json, struct, subprocess, tempfile
from mathutils import Vector, Quaternion
tmp=tempfile.TemporaryDirectory()
work=Path(tmp.name)
# Read the embedded images without importing a million-vertex donor.
with (O/"song_commoner_raw.glb").open("rb") as f:
 f.seek(12)
 doc=json.loads(f.read(struct.unpack("<I4x",f.read(8))[0]))
 start=f.tell()+8
 for i,tex in enumerate(doc["textures"]):
  view=doc["bufferViews"][doc["images"][tex["source"]]["bufferView"]]
  f.seek(start+view.get("byteOffset",0))
  (work/f"{i}.jpg").write_bytes(f.read(view["byteLength"]))
# Bake the shared atlas roughness range into G so the glTF exporter preserves it.
subprocess.run(["python","-c", """
from PIL import Image
g=Image.open('1.jpg').getchannel('G').point(lambda x:min(165,max(148,x)))
Image.merge('RGB',(Image.new('L',g.size,255),g,Image.new('L',g.size))).save('mr.png')
"""],cwd=work,check=True)
mat=m.active_material
tree=mat.node_tree
tree.nodes.clear()
def node(kind):
 return tree.nodes.new("ShaderNode"+kind)
link=tree.links.new
bs=node("BsdfPrincipled")
link(bs.outputs[0],node("OutputMaterial").inputs[0])
def texture(name):
 t=node("TexImage")
 t.image=bpy.data.images.load(str(work/name))
 assert tuple(t.image.size)==(4096,4096)
 if name!="0.jpg": t.image.colorspace_settings.name="Non-Color"
 t.image.pack()
 return t.outputs[0]
link(texture("0.jpg"),bs.inputs["Base Color"])
normal=node("NormalMap")
normal.inputs["Strength"].default_value=1.15
link(texture("2.jpg"),normal.inputs[1])
link(normal.outputs[0],bs.inputs["Normal"])
sep=node("SeparateColor")
link(texture("mr.png"),sep.inputs[0])
link(sep.outputs[1],bs.inputs["Roughness"])
bs.inputs["Metallic"].default_value=0

X,Y,Z=P.T
A=abs(X)
sleeve=set()
for sign in (-1,1):
 cuff=np.where((sign*X>.25)&(Z>.79)&(Z<.85))[0]
 region=flood(cuff,(Z<1.02)|((A>.173)&(Z<1.28)))
 assert len(region)>1500
 sleeve.update(region)

# Build panels in world metres, then convert to the FBX's bind space.
strips=("fl","l","bl","br","r","fr")
panels={f"skirt_{side}_{j}" for side in strips for j in range(1,4)}
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
edit=rig.data.edit_bones
inv=rig.matrix_world.inverted()
# The source uses one shared index chain. Fit the remaining digits in metres.
digits={"Thumb":(-.095,.793,.724),"Index":(-.076,.768,.686),
        "Middle":(-.057,.768,.675),"Ring":(-.039,.765,.688),"Pinky":(-.024,.762,.708)}
extra=set()
for finger,(y,top,tip) in digits.items():
 if finger=="Index": continue
 parent=edit["mixamorig:RightHand"]
 for j,(u,vv) in enumerate(zip((0,.45,.76),(.45,.76,1)),1):
  b=edit.new("mixamorig:RightHand"+finger+str(j))
  b.parent=parent
  def point(t):
   return inv@Vector((-.315 if finger=="Thumb" else -.329+.014*t*t,y-.006*t,top+(tip-top)*t))
  b.head,b.tail=point(u),point(vv)
  extra.add(b.name)
  parent=b
for k,side in enumerate(strips):
 theta=np.pi/6+k*np.pi/3
 x,y=.12*np.sin(theta),-.1*np.cos(theta)
 parent=edit["mixamorig:Hips"]
 for j,z in enumerate((.86,.62,.38),1):
  b=edit.new(f"skirt_{side}_{j}")
  b.parent=parent
  b.head=inv@Vector((x,y,z))
  b.tail=inv@Vector((x,y,z-.24))
  b.use_connect=j>1
  parent=b
fore=edit["mixamorig:RightForeArm"]
elbow=B["RightForeArm"]
span=B["RightHand"]-elbow
roll=edit.new("RightForeArmRoll")
roll.parent=fore
roll.head=inv@Vector(elbow+.5*span)
roll.tail=inv@Vector(elbow+span)
roll.align_roll(fore.z_axis)
extra.add(roll.name)
bpy.ops.object.mode_set(mode="OBJECT")
for name in [*sorted(panels),*sorted(extra)]: m.vertex_groups.new(name=name)
groups={g.name.split(":")[-1]:g for g in m.vertex_groups}
names=list(groups)
W=np.zeros((len(v),len(names)))
for vert in v:
 for g in vert.groups: W[vert.index,g.group]=g.weight

def smooth(t):
 t=min(1,max(0,t))
 return t*t*(3-2*t)

for i,(x,y,z) in enumerate(P):
 side="Left" if x>0 else "Right"
 a=abs(x)
 w=W[i]
 if i in sleeve:
  # Preserve the original finger articulation and wrist blend.
  hand=sum(w[j] for j,n in enumerate(names) if n.startswith(side+"Hand"))
  for j,n in enumerate(names):
   if not n.startswith(side+"Hand"): w[j]=0
  axis=B[side+"Hand"]-B[side+"Arm"]
  d=(P[i]-B[side+"ForeArm"])@axis/np.linalg.norm(axis)
  elbow_mix=smooth(.5+d/.095)
  w[names.index(side+"Arm")]=(1-hand)*(1-elbow_mix)
  w[names.index(side+"ForeArm")]=(1-hand)*elbow_mix
 else:
  for j,n in enumerate(names):
   if n.startswith(("Right","Left")) and any(k in n for k in ("Arm","Hand","Shoulder")) and z<1.28: w[j]=0
  if w.sum()>0: w/=w.sum()
 if 1.02<z<1.32 and a>.075:
  # Blend the cuff-connected chain into a lateral shoulder field.
  blend=smooth((z-1.02)/.26)*smooth((a-.075)/.05)*smooth((1.32-z)/.04)
  shoulder=smooth((a-.085)/.075)
  arm=smooth((a-.136+.35*(1.16-z))/.075)
  w*=1-blend
  w[names.index("Spine2")]+=blend*(1-shoulder)*(1-arm)
  w[names.index(side+"Shoulder")]+=blend*shoulder*(1-arm)
  w[names.index(side+"Arm")]+=blend*arm
 if w.sum()<1e-6: w[names.index("Spine2")]=1
 w/=w.sum()

# Crossfade adjacent panels around the coat, reserving two slots for hip and thigh.
# The soles and garment overlap vertically. Follow shoe connectivity up
# through the ankle, fading into the shared garment above the opening.
shoes=flood(np.where(Z<.04)[0],Z<.095)
assert max(A[list(shoes)])<.16
for i,(x,y,z) in enumerate(P):
 side="Left" if x>0 else "Right"
 if i in sleeve: continue
 if z<.86:
  W[i]=0
  if i in shoes:
   W[i,names.index(side+"Foot")]=1
   continue
  drop=smooth((.86-z)/.17)
  thigh=.16*drop*smooth((z-.38)/.18)*smooth(abs(x)/.06)
  W[i,names.index("Hips")]=1-drop
  W[i,names.index(side+"UpLeg")]=thigh
  sector=(np.arctan2(x,-y)-np.pi/6)/(np.pi/3)%6
  k=int(sector)
  radial=smooth(sector-k)
  upper=smooth((.74-z)/.24)
  lower=smooth((.50-z)/.24)
  for strip,r in ((strips[k],1-radial),(strips[(k+1)%6],radial)):
   for j,h in enumerate((1-upper,upper-lower,lower),1):
    W[i,names.index(f"skirt_{strip}_{j}")]=(drop-thigh)*r*h
 elif 1.19<z<1.37 and A[i]<.16:
  blend=smooth((z-1.19)/.045)*smooth((1.37-z)/.045)*smooth((.16-A[i])/.045)
  shoulder=smooth((A[i]-.066)/.045)*(1-smooth((z-1.26)/.06))
  neck=smooth((z-B["Neck"][2]+.038)/.10)
  W[i]*=1-blend
  W[i,[names.index(n) for n in ("Spine2","Neck",side+"Shoulder")]]+=blend*np.array(
   [(1-shoulder)*(1-neck),(1-shoulder)*neck,shoulder])
 # Redistribute only head/neck influence, keeping the collar anchored.
 if 1.29<z<1.46:
  n,h=names.index("Neck"),names.index("Head")
  total=W[i,n]+W[i,h]
  mix=smooth((z-1.29)/.045)*smooth((1.46-z)/.045)
  W[i,h]+=.65*mix*(total*smooth((z-1.30)/.13)-W[i,h])
  W[i,n]=total-W[i,h]
for step in range(7):
 old=W.copy()
 for i in np.where((Z>1.02)&(Z<1.36))[0]:
  if adj[i]: W[i]=.45*old[i]+.55*old[list(adj[i])].mean(0)
# Diffuse only the three arm channels, conserving their combined weight.
chain=[names.index("Right"+part) for part in ("Arm","ForeArm","Hand")]
band={i for i in sleeve if X[i]<0 and W[i,chain].sum()>.1}
neighbors={i:list(adj[i]&band) for i in band}
for step in range(6):
 old=W[:,chain]
 for i,near in neighbors.items():
  if not near: continue
  mean=old[near].mean(0)
  W[i,chain]=.55*old[i]+.45*mean*(old[i].sum()/mean.sum())
hand_ids=[j for j,n in enumerate(names) if n.startswith("RightHand")]
for i in np.flatnonzero((X<-.25)&(Z<.797)):
 total=W[i,hand_ids].sum()
 if not total: continue
 y,z=P[i,1:]
 weights=np.exp(-.5*((y+.006*np.clip((.77-z)/.09,0,1)-np.array([d[0] for d in digits.values()]))/.008)**2)
 W[i,hand_ids]=0
 for finger,share in zip(digits,weights/weights.sum()):
  _,top,tip=digits[finger]
  t=(top-z)/(top-tip)
  bends=[smooth((t-c+.17)/.34) for c in (0,.45,.76)]
  for j,w in enumerate(-np.diff([1,*bends,0])):
   W[i,names.index("RightHand"+(finger+str(j) if j else ""))]+=total*share*w
# Split the diffused forearm budget, leaving hand and elbow blends intact.
for i in band:
 t=np.clip((P[i]-elbow)@span/(span@span),0,1)
 budget=W[i,chain[1]]
 twist_share=smooth((t-.08)/.84)
 W[i,names.index("RightForeArmRoll")]=budget*twist_share
 W[i,chain[1]]=budget*(1-twist_share)
for g in groups.values(): g.remove(list(range(len(v))))
cloth=Z<.85
cloth[list(sleeve|shoes)]=False
bpy.ops.object.select_all(action="DESELECT")
m.select_set(True)
bpy.context.view_layer.objects.active=m
for i,w in enumerate(W):
 for j in np.flatnonzero(w>0):
  groups[names[j]].add([i],float(w[j]),"REPLACE")
for poly in m.data.polygons: poly.select=False
for edge in m.data.edges: edge.select=False
for t in v: t.select=bool(cloth[t.index])
bpy.context.tool_settings.mesh_select_mode=(True,False,False)
bpy.ops.object.mode_set(mode="EDIT")
assert m.data.total_vert_sel==int(cloth.sum())
bpy.ops.object.vertex_group_smooth(group_select_mode="ALL",factor=.8,repeat=12)
# Smoothing can sample adjacent shoe vertices. Clear foot influence before normalization.
bpy.ops.object.mode_set(mode="OBJECT")
feet=("LeftFoot","RightFoot")
for foot in feet: groups[foot].remove(np.flatnonzero(cloth).tolist())
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL",limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL",lock_active=False)
bpy.ops.object.mode_set(mode="OBJECT")
v=m.data.vertices
old=W.copy()
W.fill(0)
for t in v:
 for g in t.groups: W[t.index,g.group]=g.weight
print("Cloth weight change",abs(W-old)[cloth].max(),flush=True)
assert abs(W-old)[cloth].max()>1e-5
assert not W[cloth][:,[names.index(foot) for foot in feet]].any()
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
assert all(len(t.groups)<=4 and abs(sum(g.weight for g in t.groups)-1)<1e-5 for t in v)

for helper in (*sorted(panels),"RightForeArmRoll"):
 weights=W[:,names.index(helper)]
 assert weights.max()>.25,helper
ad=rig.animation_data
actions={}
fingers={"RightHand"+d+str(j) for d in digits for j in range(1,4)}
assert len(fingers)==15 and fingers<=set(names)
# Waving.fbx supplies only the skinned character and bind pose.
ad.action=None
for bone in rig.pose.bones:
 bone.matrix_basis.identity()
for label,stem,count in [("Waving","Standing_Greeting",154),("Idle","Neutral_Idle",264),("Walking","Standard_Walk",36)]:
 bpy.ops.import_scene.fbx(filepath=str(D/(stem+".fbx")))
 other=next(o for o in s.objects if o.type=="ARMATURE" and o!=rig)
 # Animation-only FBXs use a T bind pose. Preserve animated parent-relative
 # orientations while retaining the skinned rig's local bone lengths.
 source=other.animation_data.action
 def local(b):
  return b.parent.matrix_local.inverted()@b.matrix_local if b.parent else b.matrix_local
 offsets={b.name:local(b).to_quaternion().inverted()@local(other.data.bones[b.name]).to_quaternion()
          for b in rig.data.bones if b.name not in panels and b.name not in extra}
 prev={}
 lo,hi=map(int,source.frame_range)
 print(stem,lo,hi,flush=True)
 assert hi-lo+1==count
 if label=="Idle":
  damping=dict.fromkeys(("Hips","Spine","Spine1","Spine2"),0)
  damping.update(LeftShoulder=.055,RightShoulder=.055)
  damping.update(Neck=.30,Head=.30)
  # Neutral_Idle also carries an asymmetric arm offset that cancels
  # the left arm correction. Center both chains before adduction.
  damping.update(dict.fromkeys(("LeftArm","RightArm","LeftForeArm","RightForeArm"),.16))
  samples={n:[] for n in offsets if n.split(":")[-1] in damping}
  assert len(samples)==len(damping)
  for t in range(lo,hi+1):
   s.frame_set(t)
   for n,qs in samples.items():
    qs.append(offsets[n]@other.pose.bones[n].matrix_basis.to_quaternion())
  # Intrinsic mean: iterate until the mean local rotation vector vanishes.
  bias={}
  for n,qs in samples.items():
   mean=qs[0].copy()
   for _ in range(8):
    step=sum(((mean.inverted()@q).to_exponential_map() for q in qs),Vector())/count
    if step.length<1e-7: break
    mean=mean@Quaternion(step)
   bias[n]=mean.inverted()
 if label=="Waving":
  # Filter wrist height in world metres so the clavicle and palm ease together.
  source_arm=other.pose.bones["mixamorig:RightArm"]
  source_hand=other.pose.bones["mixamorig:RightHand"]
  heights=[]
  hand_keys=[]
  for frame in range(lo,hi+1):
   s.frame_set(frame)
   height=(other.matrix_world.to_3x3()@(source_hand.head-source_arm.head)).z
   heights.append(smooth((height+.32)/.45))
  window=np.hanning(17)
  lifts=np.convolve(np.pad(heights,8,mode="edge"),window/window.sum(),mode="valid")
 for frame in range(lo,hi+1):
  s.frame_set(frame)
  # Reconstruct FK in armature space. Dampen absolute leg rotations
  # relative to bind so hip sway cannot roll the planted shoes.
  pose={}
  if label=="Waving":
   lift=lifts[frame-lo]
   t=(frame-lo)/(hi-lo)
  soles=[]
  for bone in rig.pose.bones:
   if bone.name in panels: continue
   src=other.pose.bones.get(bone.name)
   rot=Quaternion() if bone.name in extra else offsets[bone.name]@src.matrix_basis.to_quaternion()
   bind=bone.bone.matrix_local
   parent=pose[bone.parent.name]@local(bone.bone) if bone.parent else bind.copy()
   short=bone.name.split(":")[-1]
   if short.endswith(("UpLeg","Leg","Foot","ToeBase")):
    strength=0 if label=="Idle" else (.28 if short.endswith(("Foot","ToeBase")) else (.48 if label=="Walking" else .65))
    rest=bind.to_quaternion()
    target=rest.slerp(src.matrix.to_quaternion(),strength)
    # Retargeting sets absolute orientations. Carry thigh spread through
    # the lower leg, then keep the original foot and toe orientations.
    if label=="Walking" and short.endswith("Leg"):
     axis=rig.matrix_world.to_3x3().inverted()@Vector((0,1,0))
     spread=-2.5 if short.startswith("Left") else 2.5
     target=Quaternion(axis.normalized(),np.deg2rad(spread))@target
    rot=parent.to_quaternion().inverted()@target
   if label=="Idle" and short in damping:
    rot=Quaternion().slerp(bias[bone.name]@rot,damping[short])
   if label in ("Idle","Walking") and short in fingers: rot=Quaternion()
   if short=="RightForeArmRoll":
    rot=Quaternion((0,1,0),twist*.5)
   if label=="Waving" and short=="RightArm":
    swing,axial=rot.to_swing_twist("Y")
    rot=Quaternion().slerp(swing,.82)@Quaternion((0,1,0),axial*.55)
   if short=="RightForeArm":
    swing,twist=rot.to_swing_twist("Y")
    rot=swing@Quaternion((0,1,0),twist*.50)
   if label=="Waving" and short=="RightForeArm":
    # Include the bind bend when limiting the angle between bone axes.
    relative=local(bone.bone).to_quaternion()
    y=Vector((0,1,0))
    lower=relative@rot@y
    angle=y.angle(lower)
    start,width=np.deg2rad([64,7.99])
    if angle>start:
     capped=start+width*np.tanh((angle-start)/width)
     correction=Quaternion(lower.cross(y).normalized(),angle-capped)
     rot=relative.inverted()@correction@relative@rot
   if label=="Idle" and short in ("LeftArm","RightArm","LeftForeArm","RightForeArm"):
    forearm="ForeArm" in short
    axis=Vector((1,0,0) if forearm else (0,1,0))
    degrees=-5 if forearm else (8.5 if short=="LeftArm" else -8.5)
    rot=Quaternion((rig.matrix_world@parent).to_quaternion().inverted()@axis,np.deg2rad(degrees))@rot
    # Compensate the asymmetric bind carrying angle at the left elbow.
    if short=="LeftForeArm":
     lateral=(rig.matrix_world@parent).to_quaternion().inverted()@Vector((0,1,0))
     rot=Quaternion(lateral,np.deg2rad(-2.4))@rot
   if label=="Waving":
    world=(rig.matrix_world@parent).to_quaternion()
    if short in ("Neck","Head"):
     rot=Quaternion().slerp(rot,.45)
    if short=="RightShoulder":
     rot=Quaternion().slerp(rot,.82)
    if short=="LeftArm": rot=Quaternion()
    if short in ("LeftArm","RightShoulder"):
     degrees=10 if short=="LeftArm" else .82*8*lift
     rot=Quaternion(world.inverted()@Vector((0,1,0)),np.deg2rad(degrees))@rot
    if short=="RightHand":
     # Turn the bind palm (+X) toward the viewer (-Y), fingers up.
     facing=Quaternion((0,0,1),np.deg2rad(-90))@Quaternion((1,0,0),np.pi)
     tilt=Quaternion((0,1,0),np.deg2rad(10*np.cos(8*np.pi*t)))
     target=world.inverted()@tilt@facing@(rig.matrix_world@bind).to_quaternion()
     rot=Quaternion().slerp(target,lift)
     hand_keys.append((world,world@rot))
    if short.startswith("RightHand") and short[-1] in "123":
     finger=short[9:-1]
     spread={"Thumb":-9,"Index":-4,"Middle":0,"Ring":3,"Pinky":6}
     if finger in spread:
      palm=(rig.matrix_world@bind).to_quaternion().inverted()@Vector((1,0,0))
      axis=Vector((0,1,0)).cross(palm).normalized()
      # The scanned fingers are already curled in the bind mesh.
      # Unbend the proximal joints before adding the soft tip curve.
      extension=(-8,-7) if finger=="Thumb" else (-14,-17)
      curl=(*extension,2.5)[int(short[-1])-1]*lift
      rot=Quaternion(axis,np.deg2rad(curl))
      if short[-1]=="1": rot=Quaternion(palm,np.deg2rad(spread[finger]*lift))@rot
   if bone.name in prev: rot.make_compatible(prev[bone.name])
   prev[bone.name]=rot
   bone.rotation_mode="QUATERNION"
   bone.rotation_quaternion=rot
   bone.keyframe_insert("rotation_quaternion",frame=frame)
   if not bone.parent:
    bone.location=offsets[bone.name]@src.location
    root=bone
   pose[bone.name]=parent@bone.matrix_basis
   if short.endswith("Foot"):
    skin=rig.matrix_world@pose[bone.name]@bind.inverted()@rig.matrix_world.inverted()
    points=P[(Z<.04)&((X>0)==short.startswith("Left"))]
    soles.append((points@np.array(skin)[2,:3]+skin[2][3]).min())
  if label!="Walking":
   for n in panels:
    panel=rig.pose.bones[n]
    panel.rotation_mode="QUATERNION"
    panel.rotation_quaternion=Quaternion()
    panel.keyframe_insert("rotation_quaternion",frame=frame)
  root.location+= (rig.matrix_world@root.bone.matrix_local).to_3x3().inverted()@Vector((0,0,-min(soles)))
  root.keyframe_insert("location",frame=frame)
 if label=="Waving":
  # Smooth the changing wrist frame during lift and release only.
  hand_bone=rig.pose.bones["mixamorig:RightHand"]
  previous=None
  for k,(parent_q,q) in enumerate(hand_keys):
   if 0<lifts[k]<1:
    samples=[]
    for _,neighbor in hand_keys[max(0,k-4):k+5]:
     samples.append(np.array(neighbor)*(1 if q.dot(neighbor)>=0 else -1))
    q=Quaternion(np.mean(samples,axis=0)).normalized()
   local_q=parent_q.inverted()@q
   if previous is not None: local_q.make_compatible(previous)
   previous=local_q
   hand_bone.rotation_quaternion=local_q
   hand_bone.keyframe_insert("rotation_quaternion",frame=lo+k)
 actions[label]=ad.action
 ad.action=None
 s.collection.objects.unlink(other)
tracks={}
for label,act in actions.items():
 act.name=label
 tr=ad.nla_tracks.new()
 tr.name=label
 tr.strips.new(label,int(act.frame_range[0]),act)
 tracks[label]=tr
 print(label,act.frame_range,flush=True)
def activate(label):
 for key,tr in tracks.items(): tr.mute=key!=label
 bpy.context.view_layer.update()

def joint(name):
 return rig.matrix_world@rig.pose.bones["mixamorig:"+name].head

def best(label,metric):
 activate(label)
 lo,hi=map(int,actions[label].frame_range)
 def score(frame):
  s.frame_set(frame)
  return metric()
 return max(range(lo,hi+1),key=score)

wave=best("Waving",lambda:joint("RightHand").z)
walk=best("Walking",lambda:abs(joint("RightFoot").y-joint("LeftFoot").y))
arm=next(mod for mod in m.modifiers if mod.type=="ARMATURE")
def evaluated_coords():
 bpy.context.view_layer.update()
 obj=m.evaluated_get(bpy.context.evaluated_depsgraph_get())
 coords=np.empty(len(v)*3,dtype=np.float32)
 obj.data.vertices.foreach_get("co",coords)
 return coords.reshape(-1,3).astype(float)

# Correct contact using final skin weights, including the heel and toe edges.
arm.use_deform_preserve_volume=True
ad.use_nla=False
ad.action=actions["Walking"]
root_axis=(rig.matrix_world@root.bone.matrix_local).to_3x3().inverted()@Vector((0,0,1))
shoe_ids=list(shoes)
def contact_z():
 coords=evaluated_coords()[shoe_ids]
 return (coords@np.array(m.matrix_world)[2,:3]+m.matrix_world.translation.z).min()
start,end=map(int,ad.action.frame_range)
for frame in range(start,end+1):
 s.frame_set(frame)
 root.location-=root_axis*float(contact_z())
 root.keyframe_insert("location",frame=frame)
def bake_skirt(first,last):
 # Sample corrected FK first. Independent colliders avoid a rig/cloth dependency cycle.
 temp=[]
 def proxy(name,verts=None,faces=None):
  mesh=None
  if verts is not None:
   mesh=bpy.data.meshes.new(name)
   mesh.from_pydata(verts,[],faces)
   mesh.update()
  obj=bpy.data.objects.new(name,mesh)
  s.collection.objects.link(obj)
  temp.append(obj)
  return obj

 legs=[side+part for side in ("Left","Right") for part in ("UpLeg","Leg")]
 def segment(n):
  b=rig.pose.bones["mixamorig:"+n]
  return rig.matrix_world@b.head,rig.matrix_world@b.tail
 def hip_matrix():
  h=rig.pose.bones["mixamorig:Hips"]
  return rig.matrix_world@h.matrix@h.bone.matrix_local.inverted()@rig.matrix_world.inverted()
 poses=[]
 for f in range(first,last+1):
  s.frame_set(f)
  poses.append((hip_matrix(),[segment(n) for n in legs]))
 pre=15
 sequence=[poses[0]]*pre+poses
 # Closed capsules along local Z, with outward winding.
 def capsule(name,length,r):
  verts=[(0,0,-r)]
  faces=[]
  for z,a in [(0,-60),(0,-30),(0,0),(length,0),(length,30),(length,60)]:
   for t in np.arange(12)*np.pi/6:
    radius=r*np.cos(np.deg2rad(a))
    verts.append((radius*np.cos(t),radius*np.sin(t),z+r*np.sin(np.deg2rad(a))))
  verts.append((0,0,length+r))
  for i in range(12):
   j=(i+1)%12
   faces.extend([(0,1+j,1+i),(73,61+i,61+j)])
   for k in range(1,61,12):
    faces.append((k+i,k+j,k+j+12,k+i+12))
  obj=proxy(name+"Collider",verts,faces)
  obj.modifiers.new("Leg collision","COLLISION")
  obj.collision.thickness_outer=.004
  return obj
 caps=[capsule(n,(b-a).length,.061 if "Up" in n else .049)
       for n,(a,b) in zip(legs,poses[0][1])]
 # Fit elliptical sections to the garment, excluding sleeves and shoes.
 N=24
 verts=[]
 faces=[]
 for row,z in enumerate(np.linspace(.86,.14,13)):
  section=P[cloth & (abs(Z-z)<.035)]
  low,high=np.percentile(section[:,:2],[1,99],axis=0)
  rx,ry=np.maximum((high-low)/2,[.14,.105])
  for i in range(N):
   theta=np.pi/6+i*2*np.pi/N
   verts.append((rx*np.sin(theta),.5*(low[1]+high[1])-ry*np.cos(theta),z))
   if row:
    a=row*N+i
    b=row*N+(i+1)%N
    faces.append((a,b,b-N,a-N))
 skirt=proxy("SkirtCloth",verts,faces)
 pin=skirt.vertex_groups.new(name="Waist")
 pin.add([i for i,p in enumerate(verts) if p[2]>.80],1,"REPLACE")
 for t,(hip,segments) in enumerate(sequence,1):
  for obj in [skirt,*caps]:
   obj.rotation_mode="QUATERNION"
   if obj==skirt:
    obj.location=hip.translation
    obj.rotation_quaternion=hip.to_quaternion()
   else:
    a,b=segments[caps.index(obj)]
    obj.location=a
    obj.rotation_quaternion=(b-a).to_track_quat("Z","Y")
   obj.keyframe_insert("location",frame=t)
   obj.keyframe_insert("rotation_quaternion",frame=t)
 s.frame_set(1)
 mod=skirt.modifiers.new("Walking cloth","CLOTH")
 mod.settings.vertex_group_mass=pin.name
 mod.settings.quality=8
 mod.settings.mass=.035
 mod.collision_settings.use_collision=True
 mod.collision_settings.collision_quality=5
 mod.collision_settings.distance_min=.005
 mod.point_cache.frame_start=1
 mod.point_cache.frame_end=len(sequence)
 targets={n:proxy(n+"Target") for n in sorted(panels)}
 for t,(hip,_) in enumerate(sequence,1):
  s.frame_set(t)
  obj=skirt.evaluated_get(bpy.context.evaluated_depsgraph_get())
  if t<=pre: continue
  for k,side in enumerate(strips):
   for j in range(1,4):
    n=f"skirt_{side}_{j}"
    idx=4*j*N+4*k
    # Transfer displacement, preserving the inset between fabric and skeleton.
    delta=obj.matrix_world@obj.data.vertices[idx].co-hip@Vector(verts[idx])
    assert delta.length<.65,(t,n,delta)
    target=targets[n]
    target.location=hip@rig.matrix_world@rig.data.bones[n].tail_local+delta
    target.keyframe_insert("location",frame=first+t-pre-1)
 bpy.ops.object.select_all(action="DESELECT")
 rig.select_set(True)
 bpy.context.view_layer.objects.active=rig
 bpy.ops.object.mode_set(mode="POSE")
 for bone in rig.pose.bones:
  bone.select=bone.name in panels
  if bone.name in panels:
   bone.rotation_mode="QUATERNION"
   c=bone.constraints.new("DAMPED_TRACK")
   c.target=targets[bone.name]
   c.track_axis="TRACK_Y"
 result=bpy.ops.nla.bake(frame_start=first,frame_end=last,only_selected=True,
     visual_keying=True,clear_constraints=True,use_current_action=True,bake_types={"POSE"})
 bpy.ops.object.mode_set(mode="OBJECT")
 assert "FINISHED" in result and ad.action==actions["Walking"]
 for obj in temp: bpy.data.objects.remove(obj,do_unlink=True)
 print("Cloth baked",pre,len(poses),len(targets),flush=True)

bake_skirt(start,end)
ad.action=None
ad.use_nla=True
activate("Walking")
errors=[]
for frame in range(start,end+1):
 s.frame_set(frame)
 errors.append(abs(contact_z()))
print("Walking contact",len(errors),"frames, max error (m)",max(errors),flush=True)
assert max(errors)<1e-5

# Test triangle intersections instead of projected silhouettes, which
# overlap near the armpit even when separated in depth.
from mathutils.bvhtree import BVHTree
activate("Idle")
is_sleeve=np.zeros(len(P),dtype=bool)
# Keep the M17 waist audit independent of the new shoulder weighting mask.
audit_cuffs=np.where((A>.25)&(Z>.79)&(Z<.85))[0]
is_sleeve[list(flood(audit_cuffs,Z<1.095))]=True
tri=np.array([tuple(t.vertices) for t in m.data.loop_triangles])
waist_faces=tri[(Z[tri].min(1)<1.095)&(Z[tri].max(1)>.72)]
def surface(mask):
 faces=waist_faces[mask]
 ids,indices=np.unique(faces.ravel(),return_inverse=True)
 assert len(ids)>0
 return ids,indices.reshape(-1,3).tolist()
sleeve_surface=surface(is_sleeve[waist_faces].all(1))
coat_surface=surface(~is_sleeve[waist_faces].any(1))
def tree(coords,surface):
 ids,faces=surface
 return BVHTree.FromPolygons(coords[ids].tolist(),faces,all_triangles=True)
idle_start,idle_end=map(int,actions["Idle"].frame_range)
basis=m.shape_key_add(name="Basis")
# Translate sleeve cross-sections together, fading into the wrist and deltoid.
s.frame_set((idle_start+idle_end)//2)
clearance=m.shape_key_add(name="IdleSleeveClearance",from_mix=False)
inverse=m.matrix_world.to_3x3().inverted()
# Feather across connected underarm faces without flattening individual folds.
offset=np.zeros(len(P))
for i in sleeve:
 offset[i]=.036*smooth((Z[i]-.74)/.11)*smooth((1.23-Z[i])/.20)
edges=np.array([(i,j) for i in range(len(P)) if 1.<Z[i]<1.29 for j in adj[i]])
dst,src=edges.T
degree=np.bincount(dst,minlength=len(P))
gain=.6*np.clip((Z-1.)/.07,0,1)*np.clip((1.29-Z)/.06,0,1)
for _ in range(32):
 mean=np.bincount(dst,weights=offset[src],minlength=len(P))/np.maximum(degree,1)
 offset+=gain*(mean-offset)
for i in np.flatnonzero(offset):
 clearance.data[i].co+=inverse@Vector((np.sign(X[i])*offset[i],0,0))
clearance.value=1
collisions=[]
wrists=[]
for frame in range(idle_start,idle_end+1):
 s.frame_set(frame)
 wrists.append([abs(joint(side+"Hand").x) for side in ("Left","Right")])
 coords=evaluated_coords()
 if tree(coords,sleeve_surface).overlap(tree(coords,coat_surface)):
  if not collisions:
   pairs=tree(coords,sleeve_surface).overlap(tree(coords,coat_surface))
   ids=sleeve_surface[0][np.array(sleeve_surface[1])[np.array(pairs)[:,0]]].flatten()
   q=coords@np.array(m.matrix_world.to_3x3()).T+np.array(m.matrix_world.translation)
   for sign in (-1,1):
    ix=ids[X[ids]*sign>0]
    if len(ix): print("CONTACT",sign,len(ix),P[ix].min(0),P[ix].max(0),q[ix].min(0),q[ix].max(0),flush=True)
  collisions.append(frame)
print("Idle wrist |X| m L/R min mean max",np.min(wrists,0),np.mean(wrists,0),np.max(wrists,0),flush=True)
print("Idle waist intersections",len(collisions),"frames of",idle_end-idle_start+1,flush=True)
assert len(wrists)==264 and not collisions
assert np.min(wrists)>=.23 and np.max(wrists)<=.261


clearance.value=0
fixes=[clearance]
def elbow_bend():
 elbow=joint("RightForeArm")
 upper=(elbow-joint("RightArm")).normalized()
 lower=(joint("RightHand")-elbow).normalized()
 return max(0.,1-upper.dot(lower))
activate("Waving")
bends={}
wrist_steps=[]
last_hand=None
for frame in range(int(actions["Waving"].frame_range[0]),int(actions["Waving"].frame_range[1])+1):
 s.frame_set(frame)
 bends[frame]=elbow_bend()
 hand_rot=rig.pose.bones["mixamorig:RightHand"].matrix.to_quaternion()
 if last_hand is not None:
  wrist_steps.append(np.rad2deg(2*np.arccos(min(1,abs(last_hand.dot(hand_rot))))))
 last_hand=hand_rot
print("Max wave wrist step",max(wrist_steps),"degrees",flush=True)
peak=max(bends.values())
print("Maximum elbow degrees",np.rad2deg(np.arccos(1-peak)),flush=True)
assert 0<peak<=1-np.cos(np.deg2rad(72))
activate("Walking")
def frames(label):
 lo,hi=map(int,actions[label].frame_range)
 return range(lo,hi+1)
stride_y=[]
for frame in frames("Walking"):
 s.frame_set(frame)
 stride_y.append(joint("RightFoot").y-joint("LeftFoot").y)
# Bake posed corrections back through the local skinning map. For fixed
# bone weights, both DQS and linear skinning are affine per vertex.
def ease(x):
 t=np.clip(x,0,1)
 return t*t*(3-2*t)

def corrective(name,label,frame,mask,iterations,factor):
 activate(label)
 s.frame_set(frame)
 key=m.shape_key_add(name=name,from_mix=False)
 key.value=1
 base=evaluated_coords()
 matrix=np.array(m.matrix_world.to_3x3())
 world=base@matrix.T+np.array(m.matrix_world.translation)
 mod=m.modifiers.new(name,"CORRECTIVE_SMOOTH")
 mod.smooth_type="LENGTH_WEIGHTED"
 mod.iterations=iterations
 mod.factor=factor
 delta=(evaluated_coords()-base)@matrix.T
 m.modifiers.remove(mod)
 if label=="Waving":
  # Restore a little thickness normal to the elbow hinge plane.
  pivot=np.array(joint("RightForeArm"))
  radial=world-pivot
  axis=np.array((joint("RightHand")-joint("RightArm")).normalized())
  radial-=np.outer(radial@axis,axis)
  delta+=.055*radial*np.exp(-np.sum((world-pivot)**2,axis=1)/.017)[:,None]
 else:
  # Limit smoothing at disconnected seam tips before sculpting the hem.
  delta/=np.sqrt(1+(np.linalg.norm(delta,axis=1,keepdims=True)/.012)**2)
  x,y,_=world.T
  # Use material coordinates for folds so they follow both strides.
  theta=np.arctan2(X,-Y)
  radius=np.maximum(np.hypot(x,y),.001)
  flare=.016*ease(np.maximum((A-.14)/.04,(Y-.08)/.045))*ease((.65-Z)/.12)
  folds=.006*np.sin(14*theta+2*Z)*ease((.78-Z)/.32)
  delta[:,0]+=(flare+folds)*x/radius
  delta[:,1]+=(flare+folds)*y/radius
  pocket=np.exp(-(X/.049)**2)*ease((.79-Z)/.22)*ease((Z-.12)/.18)
  delta[:,1]-=.032*np.tanh(Y/.055)*pocket
 ids=np.flatnonzero(mask>0)
 rest=np.empty((len(v),3),np.float32)
 basis.data.foreach_get("co",rest.ravel())
 jac=[]
 for step in np.eye(3):
  probe=(rest+.01*step).astype(np.float32)
  key.data.foreach_set("co",probe.ravel())
  m.data.update()
  jac.append((evaluated_coords()[ids]-base[ids])@matrix.T/.01)
 target=delta[ids]*mask[ids,None]
 rest[ids]+=np.linalg.solve(np.stack(jac,axis=2),target[...,None])[...,0]
 key.data.foreach_set("co",rest.ravel())
 m.data.update()
 np.testing.assert_allclose((evaluated_coords()[ids]-base[ids])@matrix.T,target,atol=2e-5)
 print(name,len(ids),"peak displacement m",np.linalg.norm(target,axis=1).max(),flush=True)
 key.value=0
 return key

arm_mask=np.zeros(len(P))
arm_mask[list(band)]=1
for _ in range(12):
 avg=np.bincount(dst,weights=arm_mask[src],minlength=len(P))/np.maximum(degree,1)
 arm_mask+=gain*(avg-arm_mask)
arm_mask*=ease((Z-.76)/.11)*ease((1.4-Z)/.13)
fixes.append(corrective("WaveArmFix","Waving",max(bends,key=bends.get),arm_mask,22,.88))
skirt_mask=cloth*ease((.84-Z)/.16)*ease((Z-.085)/.09)
fixes.append(corrective("WalkSkirtFix","Walking",walk,skirt_mask,25,.90))
stride_peak=max(map(abs,stride_y))
curves={}
mtracks={}
for label in actions:
 activate(label)
 samples=[(float(label=="Idle"),ease(bends[f]/peak) if label=="Waving" else 0,
           (stride_y[i]/stride_peak)**2 if label=="Walking" else 0)
          for i,f in enumerate(frames(label))]
 curves[label]=np.array(samples)
 for frame,values in zip(frames(label),samples):
  for fix,value in zip(fixes,values):
   fix.value=float(value)
   fix.keyframe_insert("value",frame=frame)
 keys=m.data.shape_keys.animation_data
 morph_action=keys.action
 keys.action=None
 mt=keys.nla_tracks.new()
 mt.name=label
 mt.strips.new(label,frames(label).start,morph_action).extrapolation="NOTHING"
 mt.mute=True
 mtracks[label]=mt
 for fix in fixes: fix.value=0
activate("Walking")
mtracks["Walking"].mute=False
errors=[]
for frame in frames("Walking"):
 s.frame_set(frame)
 errors.append(abs(contact_z()))
print("Corrected walking contact",max(errors),flush=True)
assert max(errors)<1e-5
for tr in [*tracks.values(),*mtracks.values()]: tr.mute=False
s.frame_set(0)
bpy.ops.object.select_all(action="DESELECT")
for o in [rig,m]: o.select_set(True)
bpy.context.view_layer.objects.active=rig
glb=O/"song_commoner_mixamo.glb"
bpy.ops.export_scene.gltf(filepath=str(glb),use_selection=True,export_skins=True,
 export_all_influences=False,export_animations=True,export_animation_mode="NLA_TRACKS",
 export_nla_strips=True,export_apply=False,export_morph=True,export_morph_animation=True)
with glb.open("rb") as f:
 f.seek(12)
 out=json.loads(f.read(struct.unpack("<I4x",f.read(8))[0]))
 print(out["materials"],[(a["name"],len(a["channels"])) for a in out["animations"]],flush=True)
 assert {a["name"] for a in out["animations"]}==set(actions)


 binary=f.read()  # Includes the BIN chunk header.
# The loop starts with the arm already up. Some exporter versions sample
# that frame as the mesh default, leaking the correction into other clips.
mesh_doc,=out["meshes"]
assert mesh_doc["extras"]["targetNames"]==[f.name for f in fixes]
assert len(out["skins"][0]["joints"])==33+len(panels)+len(extra)
assert all("JOINTS_1" not in p["attributes"] and len(p["targets"])==len(fixes) for p in mesh_doc["primitives"])
for primitive in mesh_doc["primitives"]:
 attrs=primitive["attributes"]
 assert "WEIGHTS_1" not in attrs
 acc=out["accessors"][attrs["WEIGHTS_0"]]
 assert acc["type"]=="VEC4" and acc["componentType"]==5126
 view=out["bufferViews"][acc["bufferView"]]
 weights=np.ndarray((acc["count"],4),"<f4",binary,8+view.get("byteOffset",0)+acc.get("byteOffset",0),strides=(view.get("byteStride",16),4))
 assert np.all(weights>=0) and np.allclose(weights.sum(1),1,rtol=0,atol=1e-5)
 print("GLB vertices",len(weights),"max influences",(weights>0).sum(1).max(),flush=True)
mesh_doc["weights"]=[0.0]*len(fixes)
for obj in out["nodes"]:
 if "mesh" in obj and "weights" in obj: obj["weights"]=[0.0]*len(fixes)
for clip in out["animations"]:
 channels=[c for c in clip["channels"] if c["target"]["path"]=="weights"]

 channel,=channels
 acc=out["accessors"][clip["samplers"][channel["sampler"]]["output"]]
 view=out["bufferViews"][acc["bufferView"]]
 values=np.frombuffer(binary,"<f4",acc["count"],8+view.get("byteOffset",0)+acc.get("byteOffset",0))

 expected=curves[clip["name"]]
 actual=values.reshape(-1,len(fixes))
 # glTF optimizes a constant morph track to its endpoints.
 if len(actual)==2 and np.all(expected==expected[0]): expected=expected[[0,-1]]
 np.testing.assert_allclose(actual,expected,atol=1e-5)
data=json.dumps(out,separators=(",",":")).encode()
data+=b" "*(-len(data)%4)
glb.write_bytes(struct.pack("<4sIII4s",b"glTF",2,20+len(data)+len(binary),len(data),b"JSON")+data+binary)
# Audit geometry only, after GLB serialization.
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,0))
floor_mat=bpy.data.materials.new("Matte studio floor")
floor_mat.use_nodes=True
shader=floor_mat.node_tree.nodes.get("Principled BSDF")
shader.inputs["Base Color"].default_value=(.21,.24,.28,1)
shader.inputs["Roughness"].default_value=.95
bpy.context.object.data.materials.append(floor_mat)
arm.use_deform_preserve_volume=True
s.render.engine="CYCLES"
s.cycles.samples=32
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=True
s.cycles.max_bounces=3
pref=bpy.context.preferences.addons["cycles"].preferences
pref.compute_device_type="OPTIX"
pref.refresh_devices()
devices=[d.name for d in pref.devices if d.type=="OPTIX"]
assert devices,"No OptiX GPU available"
for d in pref.devices: d.use=d.type=="OPTIX"
s.cycles.device="GPU"
print("OPTIX",devices,s.cycles.samples,flush=True)
s.render.resolution_x=1024
s.render.resolution_y=512
s.render.resolution_percentage=100
s.render.image_settings.file_format="PNG"
s.world=bpy.data.worlds.new("Studio")
s.world.color=(.34,.39,.46)
def aim(o,target):
 o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
for pos,power,size in [((-2,-3,3.6),240,1.2),((3,-2,2),110,3),((1,2,3),240,2)]:
 bpy.ops.object.light_add(type="AREA",location=pos)
 light=bpy.context.object
 light.data.energy=power
 light.data.shape="DISK"
 light.data.size=size
 aim(light,(0,0,1))
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type="ORTHO"
for k,(label,frame,angle) in enumerate([("Idle",idle_start,0),("Waving",wave,.35),("Walking",walk,.68),(None,0,-.18),
 ("Idle",frames("Idle")[len(frames("Idle"))//2],0),("Waving",wave,.73)]):
 ad.use_nla=keys.use_nla=False
 ad.action=actions.get(label)
 keys.action=mtracks[label].strips[0].action if label else None
 if label:
  ad.action_slot=ad.action.slots[0]
  keys.action_slot=keys.action.slots[0]
 s.frame_set(frame)
 if label is None:
  for bone in rig.pose.bones: bone.matrix_basis.identity()
  for fix in fixes: fix.value=0
  bpy.context.view_layer.update()
  np.testing.assert_allclose(evaluated_coords(),[tuple(t.co) for t in v],atol=1e-4)
  if k==3:
   turn=Quaternion((0,0,1),np.deg2rad(14))@Quaternion((1,0,0),np.deg2rad(6))
   for part,share in (("Spine2",.10),("Neck",.36),("Head",.54)):
    bone=rig.pose.bones["mixamorig:"+part]
    basis_rot=(rig.matrix_world@bone.bone.matrix_local).to_quaternion()
    bone.rotation_quaternion=basis_rot.inverted()@Quaternion(turn.axis,turn.angle*share)@basis_rot
   bpy.context.view_layer.update()
 elif k==2:
  assert abs(abs(joint('RightFoot').y-joint('LeftFoot').y)-max(map(abs,stride_y)))<1e-5
 np.testing.assert_allclose([f.value for f in fixes],curves[label][frame-frames(label).start] if label else np.zeros(len(fixes)),atol=1e-5)
 assert arm.use_deform_preserve_volume and len(m.modifiers)==1
 mesh=m.evaluated_get(bpy.context.evaluated_depsgraph_get())
 q=np.array([tuple(mesh.matrix_world@t.co) for t in mesh.data.vertices])
 print(k,frame,joint("RightHand"),q.min(0),q.max(0),flush=True)
 if k==1: q=q[q[:,2]>joint("Spine").z-.035]
 if k==3: q=q[q[:,2]>joint("Neck").z-.11]
 if k==2:
  # Choose the three-quarter side where stride and stance width add on screen.
  separation=joint("LeftFoot")-joint("RightFoot")
  angle=.95 if separation.x*separation.y>=0 else -.95
  print("Foot separation",separation,flush=True)
 direction=Vector((angle,-1,0)).normalized()
 right=np.array((-direction.y,direction.x,0))
 u=q@right
 z=q[:,2]
 center=Vector(right*((u.min()+u.max())/2))+Vector((0,0,(z.min()+z.max())/2))
 if k in (0,2): direction.z=.13
 if k==4:
  center=joint("Spine2")
  center.z=1.07
 if k==5: center=joint("RightForeArm")
 cam.location=center+direction*5
 aim(cam,center)
 cam.data.ortho_scale=max(np.ptp(u),2*np.ptp(z))*1.10
 if k==4: cam.data.ortho_scale=1.65
 if k==5: cam.data.ortho_scale=.78
 s.render.filepath=str(work/f"pose{k}.png")
 bpy.ops.render.render(write_still=True)
subprocess.run(["python","-c", """
from PIL import Image,ImageDraw,ImageFont
import sys
sheet=Image.new('RGB',(2048,1024))
font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',17)
for i,label in enumerate(['REST POSE','WAVING','WALKING','NOD & HEAD TURN']):
 p=Image.open(f'pose{i}.png')
 draw=ImageDraw.Draw(p)
 draw.text((24,20),f'0{i+1}   /   {label}',font=font,fill='white')
 sheet.paste(p,(1024*(i%2),512*(i//2)))
draw=ImageDraw.Draw(sheet)
draw.line((1024,0,1024,1024),fill='#39424c',width=2)
draw.line((0,512,2048,512),fill='#39424c',width=2)
sheet.save(sys.argv[1])
diag=Image.new('RGB',(1024,1024))
for i,label in enumerate(['IDLE FRONT TORSO','WAVING ELBOW CLOSE-UP']):
 p=Image.open(f'pose{i+4}.png')
 ImageDraw.Draw(p).text((24,20),label,font=font,fill='white',stroke_width=1,stroke_fill='#232931')
 diag.paste(p,(0,512*i))
diag.save(sys.argv[2])
""",str(O/"mixamo_audit_m20.png"),str(O/"idle_elbow_check_m20.png")],cwd=work,check=True)




