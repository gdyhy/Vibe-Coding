"""blender -b -t 8 --python-exit-code 1 -P scripts/build_mouse.py -- --round 23"""
import argparse
import sys
from pathlib import Path
from math import sin, cos, pi, exp
import bpy
import bmesh
import numpy as np
from mathutils import Vector as V, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import studio_render_sheet as studio

parser = argparse.ArgumentParser()
parser.add_argument('--round', type=int, default=23)
parser.add_argument('--reference',type=Path,default=Path('C:/Users/22534/.gemini/antigravity/brain/05c9b6ec-b64f-4f3c-9c25-e97b9c6874ac/mouse_3view_sheet.jpg'))
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = ROOT / 'out_mouse'
out.mkdir(exist_ok=True)
studio.reset_scene()
scene = bpy.context.scene

def material(name, rgb, rough=.55, sss=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*rgb, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Subsurface Weight'].default_value = sss
    p.inputs['Subsurface Scale'].default_value = .045
    return m

fur = material('Agouti', (1,1,1))
tree = fur.node_tree
shader = tree.nodes.get('Principled BSDF')
def texture(key):
    n = tree.nodes.new('ShaderNodeTexImage')
    n.image = bpy.data.images.load(str(ROOT/'textures'/('mouse_fur_'+key+'.jpg')))
    if key != 'diffuse':
        n.image.colorspace_settings.name = 'Non-Color'
    return n.outputs[0]

link = tree.links.new
shader.inputs['Specular IOR Level'].default_value = .035
link(texture('diffuse'), shader.inputs['Base Color'])
normal = tree.nodes.new('ShaderNodeNormalMap')
normal.inputs[0].default_value = .18
link(texture('nor_gl'), normal.inputs['Color'])
link(normal.outputs[0], shader.inputs['Normal'])
link(texture('rough'), shader.inputs['Roughness'])
skin = material('Rose skin', (.478,.258,.222), .74,.26)
ear = material('Pinna', (.386,.173,.146), .61,.46)
_pb = ear.node_tree.nodes.get('Principled BSDF')
_pb.inputs['Subsurface Scale'].default_value = .015
_pb.inputs['Subsurface Radius'].default_value = (1.0,.44,.28)
# Fine peach fuzz on the pinna reads as a soft velvet sheen.
_pb.inputs['Sheen Weight'].default_value = .045
_pb.inputs['Sheen Roughness'].default_value = .42
_pb.inputs['Sheen Tint'].default_value = (.26,.14,.095,1)
pink = material('Nose', (.57,.211,.194), .55,.29)
dark = material('Nares', (.09,.024,.018))
crease = material('Crease', (.205,.079,.069), .64,.12)
lid = material('Lid', (.030,.016,.011), .67)
lid.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value = .065
eye = material('Obsidian', (.0055,.0036,.0022), .106)
_eb = eye.node_tree.nodes.get('Principled BSDF')
_eb.inputs['Specular IOR Level'].default_value = .52
_eb.inputs['Coat Weight'].default_value = .31
_eb.inputs['Coat Roughness'].default_value = .072
whisker_mat = material('Vibrissae', (1,1,1), .38)
cream = material('Ivory claw', (.66,.47,.345),.22)

pad = material('Digital cushion',(.51,.226,.193),.76,.18)
for mat in (skin,ear,pink,pad):
    nt = mat.node_tree
    p = nt.nodes.get('Principled BSDF')
    p.inputs['Specular IOR Level'].default_value = .24
    grain = nt.nodes.new('ShaderNodeTexNoise')
    grain.inputs['Scale'].default_value = 123
    coords = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(coords.outputs['Object'],grain.inputs['Vector'])
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .32
    bump.inputs['Distance'].default_value = .003
    nt.links.new(grain.outputs['Fac'],bump.inputs['Height'])
    nt.links.new(bump.outputs[0],p.inputs['Normal'])

def articulated_paw(s, hind):
    count = 5 if hind else 4
    x,y = (.51,.715) if hind else (.325,-.684)
    length = .485 if hind else .217
    bm = bmesh.new()
    # A strip of shared quads across the palm gives each digit a root face.
    def section(t,w,h):
        return [[bm.verts.new((s*(x+w*u),y-length*t,
                 h*(1+v*(1-.24*u*u)))) for v in (-1,1)]
                 for u in np.linspace(-1,1,count+1)]
    prev = None
    for t,w,h in [(-.26,.044,.048),(-.06,.082,.079),(.24,.094,.068),
                  (.63,.11,.051),(.84,.135 if hind else .099,.042)]:
        row = section(t,w if hind else min(w,.099),h)
        for j in range(count):
            if prev is None:
                bm.faces.new(row[j]+row[j+1][::-1])
            else:
                for v in (0,1):
                    bm.faces.new([prev[j][v],prev[j+1][v],row[j+1][v],row[j][v]])
        if prev:
            for j in (0,count):
                bm.faces.new(prev[j]+row[j][::-1])
        prev = row
    roots = [bm.faces.new(row[j]+row[j+1][::-1]) for j in range(count)]
    for j,face in enumerate(roots):
        k = j-(count-1)/2
        reach = 1.14*(1+.058*sin(j*5+s))*((.193 if hind else .174)-.019*k*k)
        pitch = .054 if hind else .049
        # Stations describe the proximal joint, flexion crease, distal pad and nail.
        for t,r,lo,hi in [(.12,.025,0,.084),(.33,.028,.002,.094),
                          (.48,.029,.003,.096),(.59,.024,.003,.069),
                          (.76,.029,-.002,.064),(.91,.029,-.003,.058),
                          (.98,.021,0,.047),(1,.014,.019,.047),
                          (1.05,.013,.017,.042),(1.15,.007,.008,.025),
                          (1.22,.001,.001,.004)]:
            cx = s*(x+k*(pitch+(.10-pitch)*min(t,1)**2))
            cy = y-length*.85-t*reach
            mid = face.calc_center_median()
            face = bmesh.ops.extrude_discrete_faces(bm,faces=[face])['faces'][0]
            for v in face.verts:
                v.co = (cx+(r if v.co.x>mid.x else -r),cy,hi if v.co.z>mid.z else lo)
            for edge in face.edges:
                wall = next(f for f in edge.link_faces if f != face)
                wall.material_index = 2 if t>1 else int(t>=.76 and wall.calc_center_median().z<.015)
        face.material_index = 2
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    data = bpy.data.meshes.new('Paw')
    for m in (skin,pad,cream):
        data.materials.append(m)
    bm.to_mesh(data)
    bm.free()
    pivot = V((s*x,y,0))
    data.transform(Matrix.Translation(pivot)@Matrix.Scale(.91,4)@Matrix.Rotation(s*(.130 if hind else .115),4,'Z')@Matrix.Translation(-pivot))
    data.polygons.foreach_set('use_smooth',[True]*len(data.polygons))
    obj = bpy.data.objects.new('Sole hind' if hind else 'Sole front',data)
    scene.collection.objects.link(obj)
    sub = obj.modifiers.new('Joint smoothing','SUBSURF')
    sub.levels = sub.render_levels = 3

def mesh(name, verts, faces, mat, levels=3):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    data.materials.append(mat)
    data.polygons.foreach_set('use_smooth', [True]*len(data.polygons))
    if levels:
        mod = obj.modifiers.new('Silken contours','SUBSURF')
        mod.levels = mod.render_levels = levels
    return obj

def loft(name, rows, mat, levels=3):
    n = len(rows[0])
    end = (len(rows)-1)*n
    faces = [(i+j,i+(j+1)%n,i+n+(j+1)%n,i+n+j)
             for i in range(0,end,n) for j in range(n)]
    return mesh(name, sum(rows,[]), faces+[tuple(range(n)),tuple(range(end,end+n))], mat, levels)

def angles(n):
    return [2*pi*i/n for i in range(n)]

def sweep(name, path, mat, levels=3, n=10):
    pts = [V(p[:3]) for p in path]
    rows = []
    axis = V((1,0,0))
    for i, (*_,r) in enumerate(path):
        t = (pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        if abs(axis.dot(t))>.98:
            axis = V((0,0,1))
        axis = (axis-t*axis.dot(t)).normalized()
        rows.append([pts[i]+float(r)*(axis*cos(a)+t.cross(axis)*sin(a)) for a in angles(n)])
    return loft(name,rows,mat,levels)

def oval(name, center, radii, mat, levels=3):
    return loft(name, [[V(center)+V((radii[0]*cos(a)*cos(b),radii[1]*sin(a)*cos(b),
                    radii[2]*sin(b))) for a in angles(14)]
                    for b in np.linspace(-1.55,1.55,10)],mat,levels)

# Longitudinal sections (station, half breadth, ventral and dorsal heights).
# The rib cage narrows behind the shoulder. Separate thigh masses carry the rump.
profile = [
    (-1.82,.064,1.028,1.156),(-1.74,.133,.990,1.284),(-1.56,.247,.911,1.463),
    (-1.32,.376,.865,1.656),(-1.09,.446,.810,1.780),(-.9,.472,.651,1.821),
    (-.73,.451,.492,1.772),(-.55,.461,.435,1.696),(-.385,.492,.397,1.618),
    (-.27,.517,.352,1.599),(-.13,.529,.323,1.633),(.07,.544,.255,1.684),
    (.22,.561,.233,1.686),(.36,.582,.229,1.670),
    (.55,.601,.222,1.635),(.779,.574,.231,1.516),(.99,.452,.279,1.353),
    (1.123,.347,.311,1.161),(1.227,.219,.372,.931),(1.31,.07,.46,.735)]
oval('Chin',(0,-1.552,.974),(.169,.217,.093),fur,0)
body = loft('Mantle', [[(w*cos(a),y,(hi+lo)/2+(hi-lo)*sin(a)/2)
                        for a in angles(32)] for y,w,lo,hi in profile],fur,0)
for s in (-1,1):
    oval('Pad',(s*.083,-1.646,1.066),(.158,.198,.147),fur,0)
    oval('Cheek',(s*.208,-1.077,1.159),(.290,.401,.314),fur,0)
    oval('Brow',(s*.255,-1.271,1.496),(.088,.136,.058),fur,0)
    oval('Shoulder',(s*.313,-.403,.865),(.232,.431,.485),fur,0)
    # Tall, low haunches swell smoothly from the flank down to the feet.
    oval("Haunch",(s*.346,.667,.760),(.337,.547,.567),fur,0)
    for hind,sections in enumerate([
        [(.327,-.774,.062,.065,.079),(.325,-.751,.111,.059,.075),(.318,-.742,.160,.065,.082),
         (.322,-.694,.262,.094,.124),(.344,-.569,.411,.135,.184),
         (.384,-.417,.59,.165,.196),(.398,-.411,.782,.208,.222),
         (.372,-.501,1.01,.209,.237)],
        [(.517,.691,.063,.082,.108),(.515,.755,.094,.095,.126),(.519,.789,.146,.091,.112),
         (.529,.822,.197,.104,.121),(.528,.768,.289,.104,.121),
         (.517,.566,.392,.145,.19),(.506,.431,.555,.228,.268),
         (.462,.483,.710,.261,.355),(.431,.605,.940,.260,.363),
         (.382,.665,1.172,.189,.257)]]):
        loft('Limb',[[(s*x+(w*(.76 if z<.25 else .86) if hind else w)*cos(a),y+d*sin(a),z) for a in angles(18)]
                     for x,y,z,w,d in sections],fur,0)

def active(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

oval('Nasal tip',(0,-1.815,1.102),(.086,.076,.068),fur,0)
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
body.data.remesh_voxel_size = .016
bpy.ops.object.voxel_remesh()
def apply(kind, **kw):
    m = body.modifiers.new(kind,kind)
    for k,v in kw.items():
        setattr(m,k,v)
    bpy.ops.object.modifier_apply(modifier=m.name)
apply('SMOOTH',factor=.80,iterations=17)
apply('DECIMATE',ratio=.235)
# Diffuse fusion ridges over the trunk, protecting the muzzle and wrists.
blend_group = body.vertex_groups.new(name='Trunk blend')
for v in body.data.vertices:
    x,y,z = v.co
    w = min(1.,max(0.,(y+1.28)/.46))*min(1.,max(0.,(z-.16)/.27))
    blend_group.add([v.index],w*w*(3-2*w),'REPLACE')
apply('SMOOTH',factor=.72,iterations=24,vertex_group=blend_group.name)
apply('SMOOTH',factor=.45,iterations=2)
data = body.data
# Verify the fused skin before subdivision, including both distal hocks.
check = bmesh.new()
check.from_mesh(data)
assert all(e.is_manifold for e in check.edges), "Open skin"
seen, stack = set(), [next(iter(check.verts))]
while stack:
    point = stack.pop()
    if point not in seen:
        seen.add(point)
        stack.extend(e.other_vert(point) for e in point.link_edges)
assert len(seen) == len(check.verts), "Detached anatomy"
print("Connected closed mantle:",len(seen),"vertices")
check.free()
data.polygons.foreach_set('use_smooth',[True]*len(data.polygons))
uv = data.uv_layers.new()
def pale_border(x,y):
    """Height of the dorsal/ventral countershading line: throat, chest ruff, belly
    and inner legs; the dorsal back and rear haunches keep the warm agouti tone."""
    throat = np.exp(-((y+.99)/.37)**2)
    chin = np.exp(-((y+1.61)/.28)**2)
    return (.632+.345*np.clip((-y-.36)/.88,0,1)-.418*np.abs(x)
            +.092*throat+.040*chin-.58*np.maximum(0,y-.29)
            +.117*np.exp(-((y+.008)/.298)**2))
# Grow the head ~7% about eye level with a smooth falloff into the neck, so
# the head reads larger against the torso. Applied to every head part.
HEAD_PIVOT = np.array([0,-.75,1.35])
HEAD_GROW = .07
def head_weight(y,z):
    t = np.clip((-y-.6)/.4,0,1)*np.clip((z-.45)/.3,0,1)
    return t*t*(3-2*t)
def warp_head(co):
    k = 1+HEAD_GROW*float(head_weight(co.y,co.z))
    result = V(HEAD_PIVOT)+(co-V(HEAD_PIVOT))*k
    result.y += .263*max(0,-co.y-1.36)**2
    result.z += .082*float(head_weight(co.y,co.z))
    return result
def unwarp(p):
    q = p.copy()
    for _ in range(9):
        k = 1+HEAD_GROW*head_weight(q[:,1],q[:,2])[:,None]
        offset = .263*np.maximum(0,-q[:,1]-1.36)**2
        q = HEAD_PIVOT+(p-HEAD_PIVOT)/k
        q[:,1] -= offset/k[:,0]
        q[:,2] -= .082*head_weight(q[:,1],q[:,2])/k[:,0]
    return q
# Socket, globe and lid share an orthonormal frame, mirrored about the nose.
def eye_frame(side):
    center = V((side*.231,-1.304,1.386))
    outward = V((side*.704,-.71,.10)).normalized()
    across = V((side*.71,.704,0)).normalized()
    return center,outward,across,outward.cross(across)*side

orbits = {side:eye_frame(side) for side in (-1,1)}
color = data.color_attributes.new(name='Mantle',type='FLOAT_COLOR',domain='POINT')
data.color_attributes.active_color = color
for v in data.vertices:
    x,y,z = v.co
    # Recess orbital centres cleanly so eyes sit tucked inside the brow/snout bridge.
    q = ((y+1.334)/.160)**2+((z-1.386)/.139)**2
    side = 1 if x>0 else -1
    center,outward,across,up = orbits[side]
    delta = v.co-center
    if delta.length_squared < .27**2:
        # Blend the cheek into a continuous oval rim. Keep the surface
        # behind the cornea inside the rim, including the lower inner corner.
        u = delta.dot(across)/.106
        height = delta.dot(up)-.014*u
        r2 = u*u+(height/(.093 if height>0 else .083))**2
        depth = delta.dot(outward)
        rim = .039-.071*exp(-2.5*r2)+.020*exp(-((r2-1.53)/.72)**2)
        blend = max(0,min(1,(4.2-r2)/3.1))
        v.co += outward*((rim-depth)*blend**2*(3-2*blend))
    # Gently flatten the crown between the ears so Front view reads softly rounded.
    v.co.z -= .028*exp(-(x/.28)**2-((y+1.0)/.45)**2)*np.clip((z-1.52)/.28,0,1)
    # Define the leading edge of the quadriceps.
    knee = .155+.69*(z-.58)**2+.12*(z-.58)
    valley = exp(-((y-knee)/.094)**2-((z-.76)/.38)**2)
    v.co.x *= 1-.084*valley+.056*exp(-((y-knee-.223)/.196)**2-((z-.77)/.34)**2)
    # Soft haunch muscle swell above the crease so Back view reads a defined thigh.
    v.co.x += side*.015*exp(-((abs(x)-.42)/.19)**2-((y-.74)/.34)**2-((z-.76)/.26)**2)
    rump = exp(-((y-1.22)/.29)**2-((z-.69)/.424)**2)
    # Separate the thighs below the sacrum without displacing the tail socket.
    v.co.y += rump*(.063*exp(-((abs(x)-.391)/.20)**2)-.025*exp(-(x/.2)**2))
    v.co.x *= 1-.008*exp(-((z-1.18)/.20)**2-((y-.61)/.47)**2)
    scapula = exp(-((y+.19+.29*(z-.84))/.134)**2-((z-.84)/.38)**2)
    neck = exp(-((y+.756-.30*(z-1.15))/.186)**2-((z-1.15)/.32)**2)
    v.co.x *= 1-.022*scapula-.017*neck
    # Seat the ear against the skull without crossing the inner concha.
    seat = exp(-((y+.733)/.160)**2-((z-1.556)/.142)**2)
    v.co.x *= 1-.120*seat
    v.co.x *= 1-.045*exp(-((y+.042)/.54)**2-((z-1.193)/.24)**2)
    # Carry the rib cage up toward the scapula without raising the spine.
    v.co.x *= 1+.085*exp(-((y-.364)/.382)**2-((z-1.344)/.196)**2)
    v.co.x *= 1+.020*exp(-((y-.674)/.282)**2-((z-.826)/.232)**2)
    # Sleek, softly rounded mystacial cushions meeting at a delicate V-philtrum cleft.
    v.co.x *= 1-.012*exp(-((y+1.51)/.095)**2-((z-1.056)/.13)**2)
    v.co.y -= .020*exp(-((abs(x)-.108)/.072)**2-((y+1.845)/.080)**2-((z-1.032)/.065)**2)
    v.co.y += .032*exp(-(x/.028)**2-((y+1.80)/.085)**2-((z-.995)/.058)**2)
    v.co.y += .012*exp(-(x/.022)**2-((y+1.81)/.065)**2-((z-1.052)/.035)**2)
    # Softly feathered, slightly irregular countershading boundary.
    feather = .034*sin(23*y+7*x)*cos(17*z+3*y)
    f = .5+.5*np.tanh((pale_border(x,y)+feather-z)*6.2)
    nose = np.clip((-y-1.795)/.063,0,1)*exp(-((x/.092)**4+((z-1.102)/.076)**4))
    # Warm earthy brown-agouti back over brighter creamy-ivory throat/chest/belly.
    coat = np.array([.377,.322,.279])+f*np.array([1.18,1.105,.963])
    coat *= 1-.155*np.clip((y-.44)/.64,0,1)
    coat *= 1-.12*exp(-((y-.47)/.38)**2-((z-.41)/.17)**2)
    # Ivory underlip and chin fade laterally into the whisker cushions.
    chin = exp(-(x/.182)**2-((y+1.704)/.235)**2-((z-.911)/.098)**2)
    coat += chin*np.array([1.41,1.38,1.31])
    # Subtle pale-buff orbital halo around a recessed inner eye socket.
    halo = exp(-((q-1.25)/.48)**2)
    coat += halo*np.array([.14,.125,.09])
    fleck = sin(11*y+4*sin(5*z))*cos(13*z+6*x)+.22*sin(28*x+19*y)*cos(26*z)
    coat *= 1-.27*valley-.095*scapula-.075*neck-.59*exp(-q*1.68)
    # The bib stays light along the midline and falls into a darker forelimb.
    brisket = exp(-((y+.575)/.52)**2-((z-.57)/.404)**2)
    whisker_pad = exp(-((y+1.687)/.181)**2-((z-1.061)/.106)**2)
    coat *= 1-.225*brisket-.21*whisker_pad
    coat *= 1-.16*exp(-(x/.287)**2-((y+.684)/.42)**2-((z-.60)/.36)**2)
    belly_patch = exp(-((y+.015)/.29)**2-((z-.436)/.182)**2)
    coat *= 1+.43*belly_patch+.21*exp(-((y+.924)/.28)**2-((z-.76)/.185)**2)
    coat *= 1-.19*exp(-((y+1.51)/.082)**2-((z-1.056)/.12)**2)
    coat *= 1+(.096-.041*f)*fleck
    # Let the pink skin show through the thinning coat over the wrist and heel.
    ankle = np.clip((.316-z)/.20,0,1)
    coat = coat*(1-ankle)+np.array([1.37,.693,.593])*ankle
    color.data[v.index].color = (*((1-nose)*coat+nose*np.array([2.55,1.12,.96])),1)
for l in data.loops:
    x,y,z = data.vertices[l.vertex_index].co
    uv.data[l.index].uv = (y*1.54+.027*sin(7*z+3*y),((x*x+.032)**.5*.61-z*.88)*1.54+.042*sin(y*6+z*3))
for v in data.vertices:
    v.co = warp_head(v.co)
mod = body.modifiers.new('Sculpt polish','SUBSURF')
mod.levels = mod.render_levels = 2

for s in (-1,1):
    # A shallow bowl with a continuous lip and a gently tilted oval perimeter.
    c = V((s*.496,-.762-.010*s,1.796-.012*s))
    u = V((s*(.711+.054*s),.706,0)).normalized()
    front = V((s*.706,-(.711+.054*s),0)).normalized()
    rows = []
    radii = [*np.linspace(.012,.90,32),.931,.953,.974,.988,.997,1]
    for back in (False,True):
        for r in (reversed(radii) if back else radii):
            ring = []
            for a in angles(48):
                h,b = r*cos(a),r*sin(a)
                fold = .041*exp(-((b+.077-.53*h+1.03*h*h)/.105)**2-((h+.10)/.37)**2)
                fold += .031*exp(-((h-.18+.24*b-.46*b*b)/.096)**2-((b+.28)/.33)**2)
                fold += .048*exp(-((h+.44)/.116)**2-((b+.43)/.24)**2)
                fold += .016*exp(-((b-.257-.29*h+.99*h*h)/.098)**2-((h+.10)/.41)**2)
                fold += .018*exp(-((h+.43-.22*b+.14*b*b)/.082)**2-((b-.045)/.39)**2)
                fold += .006*exp(-((b-.46-.30*h+.52*h*h)/.071)**2-((h+.16)/.39)**2)
                fold += .016*exp(-((h-.16+.28*b+.38*b*b)/.075)**2-((b+.40)/.28)**2)
                fold *= .66*min(1.,(1-r)*6)
                bowl = -.135*(1-r*r)**1.38-.043*exp(-((h+.18)/.29)**2-((b+.42)/.23)**2)
                # Thin membrane with a rounded, forward-curling helix.
                roll = exp(-((r-.968)/.044)**2)
                wall = .0014+.009*(1-r*r)+.006*roll
                depth = bowl+.013*h*b+.012*roll
                depth += -wall if back else fold
                ring.append(c+u*(.303*h*(1-.018*b+.022*sin(3*a+s))+.104*b)+
                            V((s*.034*exp(-((b+.42)/.36)**2-((h+.15)/.62)**2),
                               .038*b,.321*b-(.012+.016*s)*h-.009*h*h))+front*depth)
            rows.append(ring)
    shell = loft('Ear',rows,ear,2)
    tint = shell.data.color_attributes.new(name='Cartilage',type='FLOAT_COLOR',domain='POINT')
    shell.data.color_attributes.active_color = tint
    rim_mask = shell.data.attributes.new('Thin rim','FLOAT','POINT')
    for vertex in shell.data.vertices:
        ring_index = vertex.index//48
        radius = radii[min(ring_index,2*len(radii)-1-ring_index)]
        rim_mask.data[vertex.index].value = float(np.clip((radius-.865)/.128,0,1))
        rel = vertex.co-c
        h,b = (rel.dot(u)-.131*rel.z/.321)/.303,rel.z/.321
        # Broad warm reddish-brown concha dish gradient deepening into canal pocket.
        dish = exp(-((h+.08)/.80)**2-((b+.08)/.78)**2)
        canal = exp(-((h+.18)/.175)**2-((b+.405)/.23)**2)
        canal_core = exp(-((h+.24)/.10)**2-((b+.44)/.09)**2)
        base_shade = .55*exp(-((h+.18)/.40)**2-((b+.38)/.36)**2)
        cartilage = exp(-((b+.077-.53*h+1.03*h*h)/.121)**2-((h+.10)/.39)**2)
        shade = .88*base_shade + .53*canal + .22*canal_core - .17*cartilage
        shade -= .08*exp(-((b-.257-.29*h+.99*h*h)/.124)**2-((h+.10)/.41)**2)
        vein = .058*sin(27*h+4*sin(6*b))*exp(-((b-.10)/.62)**2)
        vein -= .13*exp(-((h+.31-.37*b-.048*sin(7*b))/.048)**2-((b-.13)/.48)**2)
        vein -= .085*exp(-((h+.29+.43*b)/.045)**2-((b-.30)/.29)**2)
        flush = exp(-((b+.55)/.42)**2)
        rgb = (max(.042,(1.00-.26*dish-shade*.76+vein)*(1+.08*flush)),
               max(.019,(.97-.35*dish-shade*.68+vein)*(1-.14*flush)),
               max(.018,(.96-.38*dish-shade*.69+vein)*(1-.16*flush)))
        if vertex.index >= len(radii)*48:
            # Blend muted grey-taupe fur tone onto the lower 65% of the outer ear back.
            back_rgb = (max(.18,(1.06-base_shade*.45+vein*.5)*(1+.04*flush)),
                        max(.14,(.98-base_shade*.54+vein*.5)*(1-.10*flush)),
                        max(.14,(.94-base_shade*.56+vein*.5)*(1-.10*flush)))
            fuzz_t = float(np.clip((.32-b)/.92,0,1))
            base_back = (back_rgb[0]*.80,back_rgb[1]*.73,back_rgb[2]*.74)
            taupe_back = (.59,.52,.49)
            rgb = tuple(base_back[i]*(1-fuzz_t)+taupe_back[i]*fuzz_t for i in range(3))
        rim = min(1.,max(0.,(radius-.73)/.21))
        # Higher chroma in the thin exposed margin, with a small natural flush.
        blush = 1+.155*s-.09*exp(-((b-.56)/.33)**2)
        tint.data[vertex.index].color = (rgb[0]*(1-.27*rim)*blush,
                                         rgb[1]*(1-.36*rim)*blush,
                                         rgb[2]*(1-.43*rim)*blush,1)
    # Recess eyes deeper into orbital sockets so far eye stays tucked behind 3/4 snout
    # while preserving a wide, bright, innocent Front-view expression.
    center,outward,across,up = orbits[s]
    globe = oval('Eye',center,(.122,.122,.108),eye)
    for v in globe.data.vertices:
        v.co -= outward*(.296*(v.co-center).dot(outward))
    for sign in (-1,1):
        arc = []
        for t in np.linspace(0,pi,17):
            arch = (.091 if sign>0 else .079)*sin(t)*(1+.16*cos(t))
            pt = center+across*(.101*cos(t))+up*(sign*arch+.014*cos(t))
            arc.append((*(pt+outward*(.048+(.008 if sign>0 else .001)*sin(t))),.003+(.007 if sign>0 else .0016)*sin(t)))
        sweep('Eyelid',arc,lid,2)
    for hind in (False,True):
        articulated_paw(s,hind)
    for j in range(11):
        x,y,z = .085+.023*(j%3),-1.768+.029*(j%3),1.012+.026*(j%5)
        slope = (j-4.5)*.082+.024*sin(37*j+s)
        # Long (~38% extended), gracefully sweeping whiskers with fine needle tips
        # and a dark-root-to-silvery-pale-tip gradient.
        reach = (.66+.12*(j%4)+.05*cos(j*13+s))*(.82 if j>9 else 1.0)
        wobj = sweep('Whisker',[(s*(x+t*reach),
                          y+t*(.04+.07*(j%4))+.22*t*t-.119*sin(pi*t),
                          z+.75*t*slope+(.06+.025*sin(j*7+s))*sin(pi*t)-.123*t*t,
                          .00218*(1-t)**1.32+.00017)
                         for t in np.linspace(0,1,9)],whisker_mat,2,6)
        wcol = wobj.data.color_attributes.new(name='Tip',type='FLOAT_COLOR',domain='POINT')
        wobj.data.color_attributes.active_color = wcol
        tone = .86+.26*(j%3)/2.0
        for vi in range(len(wobj.data.vertices)):
            wt = (vi//6)/8.0
            k = wt**2.25 if j%3 else wt**.68
            c0, c1 = (.041,.031,.023), (.64*tone,.59*tone,.52*tone)
            wcol.data[vi].color = (*(c0[i]*(1-k)+c1[i]*k for i in range(3)),1)
rhinarium = oval('Rhinarium',(0,-1.848,1.092),(.085,.059,.062),pink)
# Taper the lower half of the pink pad into a sharp V that seats into the
# philtrum cleft between the sleek whisker pads.
for vertex in rhinarium.data.vertices:
    t = float(np.clip((1.092-vertex.co.z)/.064,0,1))
    vertex.co.x *= 1-.38*t**1.1
    vertex.co.z -= .008*t*t
    vertex.co.y -= .010*t*t
for s in (-1,1):
    # Small heart-shaped tip: twin upper lobes, comma nostrils.
    oval('Rhinarium lobe',(s*.029,-1.849,1.115),(.040,.045,.038),pink,2)
    sweep('Nostril',[(s*.018,-1.901,1.076,.0015),(s*.036,-1.898,1.079,.0075),
                     (s*.050,-1.891,1.089,.0065),(s*.060,-1.883,1.100,.0015)],dark,2)
# Trace the lip on the fused, warped cushions so the crease cannot float.
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update()
face_surface = BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
def lip_point(x,z,r):
    start = warp_head(V((x,-2.1,z)))
    hit = face_surface.ray_cast(start,V((0,1,0)))[0]
    assert hit is not None
    return (hit.x,hit.y-.001,hit.z,r)
for s in (-1,1):
    for j in range(6):
        pore = lip_point(s*(.092+.030*(j%3)),1.034+.059*(j//3)+.012*(j%3),0)
        oval('Pore',pore[:3],(.0075,.006,.0065),crease,1)
    sweep('Mouth',[lip_point(s*.108*t,.949-.007*sin(pi*t)+.010*t*t,
                             .001+.0065*(1-t*t)) for t in np.linspace(0,1,17)],crease,2)
sweep('Lip',[lip_point(0,z,.002) for z in np.linspace(.949,1.029,13)],crease,2)
for part in scene.objects:
    if part.name.startswith(('Ear','Eye','Whisker','Rhinarium','Nostril')):
        for vertex in part.data.vertices:
            vertex.co = warp_head(vertex.co)
            if part.name.startswith('Ear'):
                # Stagger the pinnae in depth, leaving the lower attachments seated.
                free = min(1.,max(0.,(vertex.co.z-1.49)/.37))
                vertex.co.y -= (.096 if vertex.co.x>0 else .007)*free
# Tangent-space scales along the tail, with staggered seams across rings.
tail_mat = skin.copy()
tail_mat.name = 'Caudal scales'
nt = tail_mat.node_tree
image = bpy.data.images.new('Tail rings',width=256,height=256,alpha=False)
image.colorspace_settings.name = 'Non-Color'
v,u = np.mgrid[:256,:256]/256
phase = 2*pi*(8*v+.029*np.sin(32*pi*u))
height = -.64*np.exp(-4*(1-np.cos(phase)))+.048*np.cos(64*pi*u+.95*np.sin(phase/2))
dx,dy = [np.roll(height,1,i)-np.roll(height,-1,i) for i in (1,0)]
vec = np.stack([dx,dy,np.ones_like(dx)],axis=-1)
pixels = np.ones((256,256,4),np.float32)
pixels[:,:,:3] = .5+.5*vec/np.linalg.norm(vec,axis=-1,keepdims=True)
image.pixels.foreach_set(pixels.ravel())
image.pack()
tex = nt.nodes.new('ShaderNodeTexImage')
tex.image = image
norm = nt.nodes.new('ShaderNodeNormalMap')
nt.links.new(tex.outputs[0],norm.inputs['Color'])
nt.links.new(norm.outputs[0],nt.nodes.get('Principled BSDF').inputs['Normal'])
norm.inputs['Strength'].default_value = 1.32
_tb = nt.nodes.get('Principled BSDF')
_tb.inputs['Roughness'].default_value = .44
_tb.inputs['Coat Weight'].default_value = .28
_tb.inputs['Coat Roughness'].default_value = .26
_tb.inputs['Sheen Weight'].default_value = .22
albedo = bpy.data.images.new('Tail scale pigment',width=256,height=256,alpha=False)
pigment = 1+.118*height+.014*np.sin(2*pi*32*u+np.sin(phase))
pixels[:,:,:3] = pigment[:,:,None]*np.array([.735,.575,.534])
albedo.pixels.foreach_set(pixels.ravel())
albedo.pack()
pigment_node = nt.nodes.new('ShaderNodeTexImage')
pigment_node.image = albedo
nt.links.new(pigment_node.outputs[0],nt.nodes.get('Principled BSDF').inputs[0])
tail_path = [(0,1.035,.487,.100),(-.013,1.213,.398,.094),(-.054,1.376,.296,.088),
             (-.085,1.511,.206,.083),(-.153,1.646,.126,.078),(-.252,1.738,.080,.074),
             (-.338,1.785,.070,.070),(-.435,1.790,.066,.066),(-.546,1.748,.061,.062),
             (-.645,1.670,.057,.058),(-.736,1.547,.054,.054),(-.836,1.39,.051,.050),
             (-.949,1.168,.047,.045),(-1.055,.942,.042,.040),(-1.148,.747,.036,.033),
             (-1.218,.601,.028,.027),(-1.245,.517,.02,.021),(-1.247,.423,.014,.012)]
# Keep the lower edge of the taper on the floor.
tail_path = [(x,y,z-.08*r if i<5 else .865*r,.92*r)
             for i,(x,y,z,r) in enumerate(tail_path)]
# Refine the centerline and taper together before constructing sweep frames.
rest_stations = tail_path[6:]
for _ in range(2):
    points = np.asarray(tail_path)
    delta = np.diff(points,axis=0)
    pairs = np.stack((points[:-1]+.25*delta,points[1:]-.25*delta),axis=1)
    tail_path = np.vstack((points[0],pairs.reshape(-1,4),points[-1])).tolist()
tail = sweep('Tail',tail_path,tail_mat,2,16)
distance = np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(tail_path)[:,:3],axis=0),axis=1))]
tail_uv = tail.data.uv_layers.new()
for i,face in enumerate(tail.data.polygons[:-2]):
    row,col = divmod(i,16)
    for loop in face.loop_indices:
        station,j = divmod(tail.data.loops[loop].vertex_index,16)
        tail_uv.data[loop].uv = ((16 if col==15 and j==0 else j)/16,distance[station]*4.85)
# Subdivision shrinks the control cage. Flatten the actual contact patches.
for part in list(scene.objects):
    if part.name.startswith(('Sole','Tail')):
        active(part)
        bpy.ops.object.modifier_apply(modifier=part.modifiers[0].name)
        low = min(v.co.z for v in part.data.vertices)
        flatten = .0003 if part.name.startswith('Tail') else .005
        for vertex in part.data.vertices:
            if part == tail:
                # Preserve each resting section independently of the deepest ring.
                vertex.co.z = max(0,vertex.co.z-.0004)
            else:
                vertex.co.z = max(0,vertex.co.z-low-flatten)
        if part.name.startswith('Sole'):
            assert min(v.co.z for v in part.data.vertices)<1e-6, part.name
        if part.name.startswith('Tail'):
            for station in rest_stations:
                assert any(v.co.z == 0 and (v.co.xy-V(station[:2])).length < .042
                           for v in part.data.vertices), station
            part.data.update()
            dcol = part.data.color_attributes.new(name='Dorsal',type='FLOAT_COLOR',domain='POINT')
            part.data.color_attributes.active_color = dcol
            for vi,vertex in enumerate(part.data.vertices):
                d = float(np.clip((vertex.normal.z-.12)/.75,0,1))
                dcol.data[vi].color = (1-.11*d,1-.15*d,1-.16*d,1)
# Compress the midsection, translating the pelvis, toes and tail as a unit.
def torso_shift(y):
    t = min(1.,max(0.,(y+.36)/.81))
    return .089*t*t*(3-2*t)
for obj in scene.objects:
    if obj.type == 'MESH':
        for vertex in obj.data.vertices:
            vertex.co.y -= torso_shift(vertex.co.y)
studio.center_and_ground_meshes()


# Subdivision interpolates UVs per corner. Resolve floating-point differences
# on this seamless projection before glTF splits vertices at UV boundaries.
active(body)
bpy.ops.object.modifier_apply(modifier=mod.name)
skin_mesh = body.data
corners = np.empty(len(skin_mesh.loops),np.int32)
skin_mesh.loops.foreach_get('vertex_index',corners)
coords = np.empty((len(corners),2),np.float32)
skin_uv = skin_mesh.uv_layers.active.data
skin_uv.foreach_get('uv',coords.ravel())
per_vertex = np.empty((len(skin_mesh.vertices),2),np.float32)
per_vertex[corners] = coords
assert np.max(np.abs(per_vertex[corners]-coords)) < 2e-6
skin_uv.foreach_set('uv',per_vertex[corners].ravel())
skin_mesh.update()

def project_markings(mesh):
    # Use the same camera basis and horizontal flip as the final sheet.
    # Bake the two overlapping UV samples into COLOR_0 so standard glTF
    # viewers multiply them by the original high frequency fur texture.
    src = bpy.data.images.load(str(args.reference))
    if tuple(src.size) != (2048,2048):
        raise ValueError('Expected the aligned 2048 x 2048 mouse sheet')
    pixels = np.empty((2048,2048,4),np.float32)
    src.pixels.foreach_get(pixels.ravel())
    pixels = pixels[::-1,:,:3]
    xyz = np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',xyz.ravel())
    x,y,z = xyz.T
    layer = mesh.color_attributes['Mantle']
    colors = np.empty((len(x),4),np.float32)
    layer.data.foreach_get('color',colors.ravel())

    def smooth(t):
        t = np.clip(t,0,1)
        return t*t*(3-2*t)

    def paint(crop,direction,scale,height,offset,mask):
        basis = V(direction).to_track_quat('-Z','Y').to_matrix()
        u,v,_ = ((xyz-(0,.026,height))@np.asarray(basis)).T
        u = 512-(u-offset)*1024/scale
        v = 512-v*1024/scale
        weight = mask(u,v)
        left,top,img = crop
        # Bilinear lookup in crop-local UVs, with a smooth zero border.
        a,b = u-left,v-top
        h,w = img.shape[:2]
        weight *= smooth(np.minimum.reduce([a,b,w-1-a,h-1-b])/16)
        keep = weight>0
        a,b = a[keep],b[keep]
        i,j = a.astype(int),b.astype(int)
        du,dv = (a-i)[:,None],(b-j)[:,None]
        sample = ((1-du)*img[j,i]+du*img[j,i+1])*(1-dv)
        sample += ((1-du)*img[j+1,i]+du*img[j+1,i+1])*dv
        # Normalize out studio illumination, retaining local pigment variation.
        tint = np.clip(sample/np.array([.205,.146,.105]),.38,1.85)
        colors[keep,:3] *= 1+.58*weight[keep,None]*(tint-1)

    def face(u,v):
        d = abs(u-512)
        oval = ((d/131)**2+((v-463)/139)**2)
        eyes = ((d-77)/34)**2+((v-445)/39)**2
        nose = (d/39)**2+((v-557)/36)**2
        return (smooth((1-oval)/.32)*smooth((eyes-1)/.8)*
                smooth((nose-1)/.8)*smooth((-y-.94)/.29))

    def flank(u,v):
        ribs = ((u-521)/182)**2+((v-510)/113)**2
        thigh = ((u-675)/124)**2+((v-549)/148)**2
        return smooth((1-np.minimum(ribs,thigh))/.35)*smooth((abs(x)-.12)/.32)

    paint((372,315,pixels[315:610,1396:1676]),(0,-1,.094),3.67,1.11,0,face)
    paint((326,380,pixels[1404:1734,326:815]),(-1,-.036,.103),4.24,1.073,.145,flank)
    layer.data.foreach_set('color',colors.ravel())
    mesh.update()

project_markings(skin_mesh)

# Export the active colors directly. A shader mix alone can produce a white
# COLOR_0 and park the actual tint in COLOR_1, ignored by most viewers.
bpy.ops.export_scene.gltf(filepath=str(out/'mouse.glb'),export_format='GLB',
                          export_yup=True,export_apply=True,export_materials='EXPORT',
                          export_vertex_color='ACTIVE')
for mat,layer in [(fur,'Mantle'),(ear,'Cartilage'),(tail_mat,'Dorsal'),(whisker_mat,'Tip')]:
    nt = mat.node_tree
    base = nt.nodes.get('Principled BSDF').inputs[0]
    mul = nt.nodes.new('ShaderNodeMixRGB')
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1
    mul.inputs[1].default_value = base.default_value
    if base.is_linked:
        nt.links.new(base.links[0].from_socket,mul.inputs[1])
    attr = nt.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = layer
    nt.links.new(attr.outputs[0],mul.inputs[2])
    nt.links.new(mul.outputs[0],base)
# Fade the textured wrist into the same rose as the foot before the overlap.
height_node = tree.nodes.new('ShaderNodeSeparateXYZ')
link(tree.nodes.new('ShaderNodeNewGeometry').outputs['Position'],height_node.inputs[0])
wrist = tree.nodes.new('ShaderNodeMapRange')
wrist.interpolation_type = 'SMOOTHERSTEP'
wrist.inputs['From Min'].default_value = .135
wrist.inputs['From Max'].default_value = .258
link(height_node.outputs['Z'],wrist.inputs['Value'])
transition = tree.nodes.new('ShaderNodeMixRGB')
transition.inputs[1].default_value = skin.node_tree.nodes.get('Principled BSDF').inputs[0].default_value
link(wrist.outputs[0],transition.inputs[0])
link(shader.inputs[0].links[0].from_socket,transition.inputs[2])
link(transition.outputs[0],shader.inputs[0])
# Render-only inner-ear finish: the bare, shaded concha reads a touch glossier
# and less velvety than the furred rim and outer back (mask = front-facing
# normal times darkness of the cartilage tint).
_nt = ear.node_tree
_p = _nt.nodes.get('Principled BSDF')
_thin = _nt.nodes.new('ShaderNodeAttribute')
_thin.attribute_name = 'Thin rim'
_scatter = _nt.nodes.new('ShaderNodeMapRange')
_scatter.inputs['To Min'].default_value = .29
_scatter.inputs['To Max'].default_value = .57
_nt.links.new(_thin.outputs['Fac'],_scatter.inputs['Value'])
_nt.links.new(_scatter.outputs[0],_p.inputs['Subsurface Weight'])
_geo = _nt.nodes.new('ShaderNodeNewGeometry')
_sep = _nt.nodes.new('ShaderNodeSeparateXYZ')
_nt.links.new(_geo.outputs['Normal'],_sep.inputs[0])
_ax = _nt.nodes.new('ShaderNodeMath'); _ax.operation = 'ABSOLUTE'
_nt.links.new(_sep.outputs['X'],_ax.inputs[0])
_ny = _nt.nodes.new('ShaderNodeMath'); _ny.operation = 'MULTIPLY'; _ny.inputs[1].default_value = -1
_nt.links.new(_sep.outputs['Y'],_ny.inputs[0])
_sm = _nt.nodes.new('ShaderNodeMath'); _sm.operation = 'ADD'
_nt.links.new(_ax.outputs[0],_sm.inputs[0]); _nt.links.new(_ny.outputs[0],_sm.inputs[1])
_front = _nt.nodes.new('ShaderNodeMath'); _front.operation = 'MULTIPLY'; _front.inputs[1].default_value = .7071
_nt.links.new(_sm.outputs[0],_front.inputs[0])
_vc = _nt.nodes.new('ShaderNodeVertexColor'); _vc.layer_name = 'Cartilage'
_bw = _nt.nodes.new('ShaderNodeRGBToBW')
_nt.links.new(_vc.outputs[0],_bw.inputs[0])
_inv = _nt.nodes.new('ShaderNodeMath'); _inv.operation = 'SUBTRACT'; _inv.inputs[0].default_value = 1
_nt.links.new(_bw.outputs[0],_inv.inputs[1])
_mask = _nt.nodes.new('ShaderNodeMath'); _mask.operation = 'MULTIPLY'; _mask.use_clamp = True
_nt.links.new(_front.outputs[0],_mask.inputs[0]); _nt.links.new(_inv.outputs[0],_mask.inputs[1])
for _socket,_rim,_concha in (('Roughness',.73,.61),('Specular IOR Level',.21,.32),('Sheen Weight',.034,.017)):
    _mr = _nt.nodes.new('ShaderNodeMapRange')
    _mr.inputs['To Min'].default_value = _rim
    _mr.inputs['To Max'].default_value = _concha
    _nt.links.new(_mask.outputs[0],_mr.inputs['Value'])
    _nt.links.new(_mr.outputs[0],_p.inputs[_socket])

# Render-only guard hairs. Sample the limit surface by area and comb along
# the tangent projection of the spine, downward over the legs and haunches.
def groom():
    rng = np.random.default_rng(1127)
    surface = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    surface.calc_loop_triangles()
    def array(seq, field, dtype):
        a = np.empty((len(seq),3),dtype)
        seq.foreach_get(field,a.ravel())
        return a
    positions = array(surface.vertices,'co',np.float32)
    triangles = array(surface.loop_triangles,'vertices',np.int32)
    a,b,c = positions[triangles].transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    weights = np.linalg.norm(normals,axis=1).astype(float)
    idx = rng.choice(len(weights),720000,p=weights/weights.sum())
    root = (rng.dirichlet([1,1,1],len(idx))[:,:,None]*positions[triangles[idx]]).sum(1)
    normal = normals[idx]/weights[idx,None]
    # Masks are authored in the pre-warp head coordinates.
    # Undo the pelvis translation before sampling the same anatomical masks
    # as the fused skin. Fixed point iteration converges (max slope < .17).
    rest = root.astype(np.float64)
    for _ in range(6):
        t = np.clip((rest[:,1]+.36)/.81,0,1)
        rest[:,1] = root[:,1]+.089*t*t*(3-2*t)
    rest = unwarp(rest)
    # A graded hair density keeps the wrists from ending in a solid cuff.
    keep = (rest[:,1]>-1.799) & (rng.random(len(rest)) < np.clip((rest[:,2]-.056)/.187,0,1))
    root,normal,rest = root[keep],normal[keep],rest[keep]
    x,y,z = rest.T
    comb = rng.normal(0,.085,root.shape)
    # Curve the coat around the forward edge of the haunch and under the cheekbone.
    arc = y-.155-.69*(z-.58)**2-.12*(z-.58)
    fold = np.exp(-(arc/.096)**2-((z-.76)/.36)**2)
    comb[:,2] += .89*np.tanh(-arc*14)*np.exp(-(arc/.28)**2-((z-.75)/.38)**2)
    comb[:,2] -= .45*np.exp(-((y+1.04)/.24)**2-((z-1.10)/.18)**2)
    comb[:,0] += .42*np.tanh(8*x)*np.clip((y-.45)/.6,0,1)+.15*np.sin(6*y+3*z)*np.tanh(12*x)
    # Sweep around the shoulder and fan down over the hindquarter.
    wave = np.sin(11*y+8*z+2*np.sin(5*x))
    comb[:,0] += .24*np.tanh(9*x)*np.clip(z-.65,0,1)
    # Follow the thigh instead of pointing into the surface at the rump.
    rump_flow = np.clip((y-.64)/.43,0,1)
    comb[:,1] += 1+.12*wave-.69*rump_flow
    comb[:,2] -= 1.22*rump_flow
    comb[:,2] += .44*np.exp(-((y-.015)/.22)**2-((z-.72)/.33)**2)
    comb[:,2] += .15*wave-.78*np.exp(-((y-.48)/.40)**2-((z-.86)/.51)**2)
    comb[:,2] += .18*np.sin(8*y+4*z)+.53*np.tanh((-y-1)*2.6)-1.38*np.clip((.87-z)/.53,0,1)
    # Sweep up the nose bridge, around the orbit and down the cheek.
    mask = np.exp(-((y+1.31)/.32)**2-((z-1.38)/.24)**2)
    comb[:,2] += .83*mask*np.tanh((z-1.371)*16)
    comb[:,0] += .34*np.tanh(x*10)*mask
    comb[:,2] += .13*np.sin(21*z+9*y+2*np.sin(8*y))*np.clip((y+1.7)/.6,0,1)
    comb[:,2] -= .52*np.exp(-((y+.72)/.145)**2-((z-1.15)/.30)**2)
    comb[:,2] -= .35*np.exp(-((y+.39)/.27)**2-((z-.74)/.33)**2)
    def unit(a):
        return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-7)
    width = unit(np.cross(normal,comb))*rng.uniform(.00039,.00069,(len(x),1))
    tangent = unit(np.cross(width,normal))
    orbit = np.exp(-((y+1.323)/.172)**2-((z-1.386)/.152)**2)
    face = np.clip((y+1.785)/.69,.09,1)*(1-.87*orbit)
    chin = np.exp(-(x/.19)**2-((y+1.70)/.23)**2-((z-.90)/.094)**2)
    face += .24*chin
    # Lift short hairs around the pinna to soften the transition to skin.
    pinna = np.exp(-(((np.abs(x)-.48)**2+(y+.85)**2+(z-1.52)**2)/.14**2))[:,None]
    # Longer, layered guard hairs along flanks/cheeks/chest with sleek flush spine.
    crest = np.clip((normal[:,2:3]-.45)/.38,0,1)
    flank = np.clip((y+.35)/.9,0,1)
    cheek = np.exp(-((np.abs(x)-.36)/.16)**2-((y+1.12)/.24)**2-((z-1.06)/.25)**2)
    chest = np.exp(-(x/.365)**2-((y+.68)/.34)**2-((z-.69)/.30)**2)
    belly = np.exp(-((y+.04)/.68)**2-((z-.39)/.212)**2)
    down = np.maximum.reduce([cheek,chest,belly])
    width *= (.94-.21*down[:,None])
    wisp_zone = np.clip(np.maximum.reduce([flank,cheek,chest]),0,1)*(1-.68*crest[:,0])
    flank_boost = 1+.21*flank
    wispy = np.where(rng.random(len(x))<.28,1.30*(1+.22*wisp_zone),1.0)
    length = (rng.uniform(.036,.103,len(x))*face*flank_boost*wispy)[:,None]*(1-.12*pinna)
    length *= np.clip((z[:,None]-.049)/.142,.035,1)
    # Keep the dorsal spine arc sleek and combed flush (no stray mid-spine tufts).
    lift = (rng.uniform(.085,.286,(len(x),1)))*(1+.35*crest)*(1+.42*pinna)
    length *= (1-.39*rump_flow[:,None])*(1+.59*down[:,None])
    lift *= 1+.46*down[:,None]
    scruff = np.exp(-((y+.66)/.32)**2-((z-1.51)/.32)**2)
    length *= (.94+.41*scruff+.11*wave+.23*rump_flow)[:,None]
    stray = (rng.random(len(x)) < .023+.041*scruff) & (z>.34) & (y>-1.52)
    # Keep the undercoat continuous behind the ears. Only shorten strands
    # within the fold so the guard hairs do not pierce the concha.
    ear_base = np.exp(-((np.abs(x)-.345)/.116)**2-((y+.782)/.127)**2-((z-1.565)/.107)**2)
    length *= (1-.69*ear_base)[:,None]
    lift *= (1-.40*ear_base)[:,None]
    stray &= ear_base<.16
    length[stray] *= 1.60
    lift[stray] += rng.uniform(.12,.32,(stray.sum(),1))
    width[stray] *= .74
    tip = root+length*(tangent+lift*normal)
    # Loosely group hairs along the comb axis while retaining individual tips.
    jitter = rng.normal(0,.006,root.shape)
    cell = np.floor((root+jitter+np.array([.011,.017,.006]))/np.array([.035,.067,.035])).astype(np.int64)
    # Opposite signed cells can collide under XOR and stretch hairs across the belly.
    cell -= cell.min(axis=0)
    key = np.ravel_multi_index(cell.T,cell.max(axis=0)+1)
    _,inv = np.unique(key,return_inverse=True)
    inv = inv.ravel()
    count = np.bincount(inv)[:,None]
    ctip = np.stack([np.bincount(inv,tip[:,i]) for i in range(3)],1)/count
    croot = np.stack([np.bincount(inv,root[:,i]) for i in range(3)],1)/count
    target_tip = ctip[inv]+.19*(root-croot[inv])
    # Gather tips across each lock, retaining length variation along the shaft.
    gather = target_tip-tip
    gather -= .68*tangent*np.sum(gather*tangent,axis=1,keepdims=True)
    strength = rng.uniform(.34,.72,(len(x),1))*(1-.25*crest)
    strength *= (1-.82*ear_base)[:,None]
    strength[stray] *= .12
    tip += strength*gather
    # Fine muted grey-taupe velvety fuzz over the lower ~65% of the outer ear backs.
    ear_roots, ear_tips, ear_widths = [], [], []
    for obj in scene.objects:
        if obj.name.startswith('Ear'):
            ed = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            ed.calc_loop_triangles()
            epos = array(ed.vertices,'co',np.float32) + np.array(obj.location-body.location,np.float32)
            etri = array(ed.loop_triangles,'vertices',np.int32)
            ea,eb,ec = epos[etri].transpose(1,0,2)
            enorm = np.cross(eb-ea,ec-ea)
            ew = np.linalg.norm(enorm,axis=1).astype(float)
            # Outer back faces point rearward (+Y); cover lower ~70% of ear height.
            ecent = (ea+eb+ec)/3
            ez_lo, ez_hi = float(epos[:,2].min()), float(epos[:,2].max())
            ez_frac = (ecent[:,2]-ez_lo)/max(ez_hi-ez_lo,1e-5)
            back_mask = (enorm[:,1]/np.maximum(ew,1e-7) > .25) & (ez_frac < .78)
            root_mask = np.clip((.245-ez_frac)/.21,0,1)
            ew *= .067+back_mask*np.clip((.82-ez_frac)/.55,0,1)+.39*root_mask
            if ew.sum() > 0:
                eidx = rng.choice(len(ew),26000,p=ew/ew.sum())
                er = (rng.dirichlet([1,1,1],len(eidx))[:,:,None]*epos[etri[eidx]]).sum(1)
                en = enorm[eidx]/np.maximum(np.linalg.norm(enorm[eidx],axis=1,keepdims=True),1e-7)
                # Taper length upward toward the upper outer rim.
                eb_h = np.clip((.80-(er[:,2]-ez_lo)/max(ez_hi-ez_lo,1e-5))/.65,0,1)[:,None]
                ecomb = np.column_stack([np.sign(er[:,0])*.35, np.full(len(er),.3), np.full(len(er),1.0)])
                ewid = unit(np.cross(en,ecomb))*.00036
                etan = unit(np.cross(ewid,en))
                elen = rng.uniform(.011,.027,(len(er),1))*(.36+.64*eb_h**2)
                ear_roots.append(er+.0004*en)
                ear_tips.append(er+elen*(etan+.22*en))
                ear_widths.append(ewid)
    # Feather sparse, short hairs where the coat meets bare skin: the immediate
    # tail root and the upper surfaces of the paws.
    feather_roots, feather_tips, feather_widths, feather_mats = [], [], [], []
    def feather(obj, count, weight_fn, length_range, lift_range, comb_fn, pale_mix=False):
        ed = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        ed.calc_loop_triangles()
        ppos = array(ed.vertices,'co',np.float32) + np.array(obj.location-body.location,np.float32)
        ptri = array(ed.loop_triangles,'vertices',np.int32)
        pa,pb,pc = ppos[ptri].transpose(1,0,2)
        pn = np.cross(pb-pa,pc-pa)
        pw = np.linalg.norm(pn,axis=1).astype(float)
        pn = pn/np.maximum(pw[:,None],1e-9)
        w = pw*weight_fn((pa+pb+pc)/3,pn)
        if w.sum() <= 0:
            return
        pick = rng.choice(len(w),count,p=w/w.sum())
        r = (rng.dirichlet([1,1,1],count)[:,:,None]*ppos[ptri[pick]]).sum(1)
        n = pn[pick]
        c = comb_fn(r)
        c = c-n*(c*n).sum(1,keepdims=True)+.05*n
        c = unit(c)
        wid = unit(np.cross(n,c))*.00052
        tan = unit(np.cross(wid,n))
        ln = rng.uniform(*length_range,(len(r),1))
        lift = rng.uniform(*lift_range,(len(r),1))
        feather_roots.append(r+.0003*n)
        feather_tips.append(r+ln*(tan+lift*n))
        feather_widths.append(wid)
        if pale_mix:
            feather_mats.append(np.where(rng.random(len(r))<.55,2,1).astype(np.int32))
        else:
            feather_mats.append((rng.random(len(r))<.38).astype(np.int32))
    tail_root = np.array([0,1.035-torso_shift(1.035),.476],np.float32)
    def tail_weight(cen,nrm):
        d = np.linalg.norm(cen-tail_root,axis=1)
        return np.clip((d-.16)/.12,0,1)*np.clip((.58-d)/.24,0,1)
    def tail_comb(r):
        return (r-tail_root)*np.array([1.0,1.0,.45],np.float32)+np.array([0,.26,.08],np.float32)
    def paw_weight(cen,nrm):
        return np.clip((nrm[:,2]-.22)/.50,0,1)*np.clip((cen[:,2]-.014)/.032,0,1)
    for obj in scene.objects:
        if obj.name.startswith('Tail'):
            feather(obj,4800,tail_weight,(.020,.048),(.06,.22),tail_comb)
        elif obj.name.startswith('Sole'):
            spread = .130 if float(np.mean([v.co.y for v in obj.data.vertices])) > 0 else .115
            def paw_comb(r,spread=spread):
                return np.column_stack([np.sign(r[:,0])*spread,-np.ones(len(r)),np.full(len(r),-.10)])
            feather(obj,2050,paw_weight,(.012,.030),(.05,.20),paw_comb,pale_mix=True)
    base = root+.0004*normal
    pieces = [(base,tip,width)]+list(zip(feather_roots,feather_tips,feather_widths))
    if ear_roots:
        pieces.append((np.concatenate(ear_roots,0),np.concatenate(ear_tips,0),np.concatenate(ear_widths,0)))
    all_base = np.concatenate([p[0] for p in pieces],0)
    all_tip = np.concatenate([p[1] for p in pieces],0)
    all_w = np.concatenate([p[2] for p in pieces],0)
    n_feather = sum(len(p[0]) for p in pieces[1:-1 if ear_roots else None])
    n_ear = len(pieces[-1][0]) if ear_roots else 0
    n_all = len(all_base)
    fibers = mesh('Guard hairs',np.stack([all_base-all_w,all_base+all_w,all_tip],axis=1).reshape(-1,3),
                  np.arange(3*n_all).reshape(-1,3),material('Umber',(.067,.057,.049)),0)
    fibers.location = body.location
    fibers.data.materials.append(material('Oat',(.302,.265,.226)))
    fibers.data.materials.append(material('Down',(.462,.427,.377)))
    # Neutral brown guard hairs with softly lightened tips.
    shade = fibers.data.color_attributes.new(name='Tip',type='FLOAT_COLOR',domain='POINT')
    grad = np.ones((3*n_all,4),np.float32)
    grad[0::3,:3] = grad[1::3,:3] = (.56,.52,.49)
    grad[2::3,:3] = (1.42,1.31,1.22)
    # Rear grazing angles expose the darker bases of the scruff. Blend their
    # pigment into the neighboring guard hairs across the full shoulder.
    nape = np.exp(-((y+.40)/.44)**2-((z-1.69)/.23)**2)
    # Modulate whole locks together so the comb direction survives denoising.
    lock = rng.normal(0,.112,len(count))[inv]
    bib = np.exp(-((y+1.04)/.54)**2-((z-.76)/.19)**2)
    gain = 1+.54*chin+.10*nape+.13*bib-.13*fold+lock
    bib_shadow = np.exp(-((y+.54)/.59)**2-((z-.576)/.41)**2)
    pad_shadow = np.exp(-((y+1.683)/.198)**2-((z-1.057)/.12)**2)
    gain *= 1-.27*bib_shadow-.17*pad_shadow
    gain *= 1-.21*np.exp(-(x/.287)**2-((y+.684)/.42)**2-((z-.60)/.36)**2)
    gain *= 1+.29*np.exp(-((y+.015)/.29)**2-((z-.436)/.18)**2)
    gain *= 1+.12*np.exp(-((y+.946)/.29)**2-((z-.764)/.158)**2)
    gain *= 1-.12*np.exp(-((y+.36)/.26)**2-((z-.427)/.218)**2)
    gain *= 1+.31*np.exp(-((y-.61)/.34)**2-((z-.84)/.31)**2)
    gain -= .145*np.clip((y-.54)/.60,0,1)
    grad[:3*len(x),:3] *= np.repeat(gain,3)[:,None]
    for corner in (0,1):
        grad[corner:3*len(x):3,:3] *= 1+.29*nape[:,None]
    warmth = .09*np.sin(8*y+3*z)+.065*wave+.12*cheek
    grad[:3*len(x),:3] *= 1+np.repeat(warmth,3)[:,None]*np.array([.68,.23,-.17])
    shade.data.foreach_set('color',grad.ravel())
    # Thin blades seen end-on receive very little direct light; a soft silky
    # sheen comes from tighter roughness, specular, and warm sheen.
    for mat in fibers.data.materials:
        nt = mat.node_tree
        bsdf = nt.nodes.get('Principled BSDF')
        col = tuple(bsdf.inputs['Base Color'].default_value)[:3]
        attr = nt.nodes.new('ShaderNodeVertexColor')
        attr.layer_name = 'Tip'
        for scale,socket in ((.81,'Base Color'),(1,'Emission Color')):
            mix = nt.nodes.new('ShaderNodeMixRGB')
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1
            mix.inputs[1].default_value = (*(v*scale for v in col),1)
            nt.links.new(attr.outputs[0],mix.inputs[2])
            nt.links.new(mix.outputs[0],bsdf.inputs[socket])
        bsdf.inputs['Emission Strength'].default_value = .43
        bsdf.inputs['Roughness'].default_value = .74
        bsdf.inputs['Specular IOR Level'].default_value = .035
        bsdf.inputs['Sheen Weight'].default_value = .035
        bsdf.inputs['Sheen Roughness'].default_value = .26
        bsdf.inputs['Sheen Tint'].default_value = (1,.88,.72,1)
    fibers.visible_shadow = False
    light = z + rng.normal(0,.130,len(z)) < pale_border(x,y)
    body_idx = np.where(light,2,rng.random(len(x))<.285).astype(np.int32)
    ear_idx = (rng.random(n_ear)<.38).astype(np.int32)
    feather_idx = np.concatenate(feather_mats,0) if feather_mats else np.zeros(0,np.int32)
    assert len(feather_idx) == n_feather
    fibers.data.polygons.foreach_set('material_index',np.concatenate([body_idx,feather_idx,ear_idx]))
groom()
res = 1024
studio._setup_cycles(samples=28,res=res)
scene.cycles.max_bounces = 4
scene.view_settings.exposure = -.025
bpy.ops.mesh.primitive_plane_add(size=50)
bpy.context.object.is_shadow_catcher = True
# A dark floor gives the cornea a restrained lower reflection.
bpy.context.object.data.materials.append(material('Studio floor',(.16,.14,.13),.86))
target = V((0,0,1))
for name,pos,power,width,tint in [
    ('Window',(-3.1,-3.8,6.1),685,3.55,(1,.95,.89)),
    ('Bounce',(4,-3,2.6),171,5.6,(.93,.96,1)),
    ('Face fill',(-.4,-3.8,1.34),31,3.2,(1,.976,.954)),
    ('Hair light',(1.8,3.6,5),328,4.2,(1,.96,.91)),
    ('Catchlight',(-.85,-4.4,3.55),38,.56,(1,1,1))]:
    lobj = studio._add_area_light(name,pos,target,power,width,tint)
    if name in ('Bounce','Window','Face fill'):
        lobj.visible_glossy = False
# Reflect a broad window on either side of the bridge independently of fill.
for side in (-1,1):
    card = studio._add_area_light('Corneal window',(side*3.7,-3.6,4.2),
                                  target,445 if side<0 else 185,2.48,(.96,.98,1))
    card.data.shape = 'RECTANGLE'
    card.data.size_y = 1.88
    card.rotation_euler.rotate_axis('Z',side*.32)
    glint = studio._add_area_light('Sky glint',(side*4.6,-1.4,3.1),target,42,.52,(.88,.94,1))
    glint.data.shape = 'DISK'
    glint.visible_diffuse = False
    card.visible_diffuse = False
    card.visible_transmission = False
cam = bpy.data.cameras.new('Portrait')
scene.camera = camera = bpy.data.objects.new('Camera',cam)
scene.collection.objects.link(camera)
cam.type = 'ORTHO'
sheet = np.ones((2*res,2*res,4),np.float32)
bg = np.array([224,222,217])/255
views = out / f'mouse_r{args.round}_views'
views.mkdir(exist_ok=True)
for name, direction, scale, offset, col, row in [
    ('quarter',(-.705,-1,.119),3.84,.046,0,1),
    ('front',(0,-1,.094),3.67,0,1,1),
    ('left',(-1,-.036,.103),4.24,.145,0,0),
    ('back',(0,1,.146),3.93,0,1,0)]:
    # The rear plate has visible foreshortening between the ears and hips.
    # Match the orthographic framing at the focus plane using a long lens.
    distance_to_subject = 12 if name == 'back' else 10
    cam.type = 'PERSP' if name == 'back' else 'ORTHO'
    cam.lens = cam.sensor_width*distance_to_subject/scale
    cam.ortho_scale = scale
    camera.rotation_euler = (-V(direction)).to_track_quat('-Z','Y').to_euler()
    aim_height = dict(quarter=1.115, front=1.11, left=1.073, back=1.10)[name]
    camera.location = (body.location+V((0,.026,aim_height))+V(direction).normalized()*distance_to_subject+
                       camera.rotation_euler.to_matrix() @ V((offset,0,0)))
    scene.render.filepath = str(views/(name+'.png'))
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(scene.render.filepath,check_existing=False)
    rgba = np.empty(res*res*4,np.float32)
    img.pixels.foreach_get(rgba)
    panel = rgba.reshape(res,res,4)
    # Show the tail-side camera angles facing left in the reference layout.
    if name in ('quarter','left','front'):
        panel = panel[:,::-1]
    a = panel[:,:,3:]
    yy,xx = np.ogrid[:res,:res]
    edge = np.minimum(np.minimum(xx,res-1-xx),np.minimum(yy,res-1-yy))
    # Fade the catcher only in the floor band, preserving the fine facial hairs.
    # Lift the penumbra while retaining contact. The long-lens rear view
    # projects a wider shadow across the foreground than the elevations.
    floor = np.clip((.40-yy[:,:,None]/res)/.125,0,1)
    catcher = np.clip((.99-a)/.14,0,1)
    penumbra = np.clip((.76-a)/.56,0,1)
    fade = dict(front=.32, quarter=.32, left=.374, back=.805)[name]
    fade += dict(front=.225, quarter=.37, left=.457, back=.052)[name]*penumbra
    a *= 1-fade*floor*catcher
    a *= np.where(a>.85,1,np.clip(edge[:,:,None]/(.083*res),0,1))
    paper = bg+(.018*np.tanh((.46-yy/res)*4))[:,:,None]
    sheet[row*res:(row+1)*res,col*res:(col+1)*res,:3] = panel[:,:,:3]*a+paper*(1-a)
result = bpy.data.images.new('Mouse sheet',width=res*2,height=res*2,alpha=True)
result.pixels.foreach_set(sheet.ravel())
result.filepath_raw = str(out/f'mouse_r{args.round}.png')
result.file_format = 'PNG'
result.save()
