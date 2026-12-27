"""Build two metre-scale assets. Run with Blender 5.3.1 in background mode."""
from pathlib import Path
from math import cos, sin, tau
from random import Random
import json
import struct

import bpy
import bmesh
from mathutils import Vector

OUT = Path(__file__).resolve().parents[1] / "models"
OUT.mkdir(exist_ok=True)
rng = Random(960)
verts, faces, slots = [], [], []
palette = {}


def finish(name, rgb, roughness=.78, metallic=0):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    color = tuple((int(rgb[i:i+2], 16)/255)**2.2 for i in (0, 2, 4)) + (1,)
    m.diffuse_color = color
    shader = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    for key, val in (("Base Color", color), ("Roughness", roughness), ("Metallic", metallic)):
        shader.inputs[key].default_value = val
    return m


wood = finish("Chestnut heartwood", "69402b")
edge = finish("Worn timber", "96603b", .67)
dark = finish("Smoked oak", "442b21")
boards = [finish(f"Elm {i}", c) for i, c in enumerate(("a97448","95623e","b17c50","996741"))]
stones = [finish(f"Fieldstone {i}", c, .94) for i, c in enumerate(("827b70","938b7c","766f66","a29987"))]
earth = [finish(f"Compacted loam {i}", c, .96) for i, c in enumerate(("c5aa80","c9ae85","c2a77d"))]
reed = [finish(f"Rice straw {i}", c, .94) for i, c in enumerate(("a47237","b58242","bf904f","cc9d59","91602f"))]
paper = finish("Oiled paper", "e4cfa0")
iron = finish("Forged iron", "39312b", .51, .68)
rope = finish("Hemp", "d1ac70")


def sweep(mat, rings):
    """Close both ends of a sequence of matching cross sections."""
    n = len(rings[0])
    start = len(verts)
    for ring in rings:
        verts.extend(ring)
    last = len(verts)-n
    before = len(faces)
    faces.append(tuple(reversed(range(start, start+n))))
    for a in range(start, last, n):
        for i in range(n):
            p, q = a+i, a+(i+1)%n
            faces.append((p, q, q+n, p+n))
    faces.append(tuple(range(last, last+n)))
    slots.extend([palette.setdefault(mat, len(palette))]*(len(faces)-before))


def block(mat, x, y, z, w, d, h, cut=0):
    a, b = w/2, d/2
    xy = [(-a,-b),(a,-b),(a,b),(-a,b)]
    if cut:
        c = min(a*.85, b*.85, cut)
        xy = [(-a+c,-b),(a-c,-b),(a,-b+c),(a,b-c),(a-c,b),(-a+c,b),(-a,b-c),(-a,-b+c)]
    sweep(mat, [[(x+i,y+j,k) for i,j in xy] for k in (z-h/2,z+h/2)])


def beam(mat, a, b, w, h=None, sides=0):
    a, b = Vector(a), Vector(b)
    axis = (b-a).normalized()
    u = axis.cross(Vector((0,0,1) if abs(axis.z)<.99 else (0,1,0))).normalized()
    v = axis.cross(u)
    shape = [(cos(tau*i/sides),sin(tau*i/sides)) for i in range(sides)] if sides else [(-1,-1),(1,-1),(1,1),(-1,1)]
    sweep(mat, [[p+u*(i*w/2)+v*(j*(h or w)/2) for i,j in shape] for p in (a,b)])


def masonry(x, y, w, d, h, rows, nx, ny):
    block(stones[2], x,y,(h-.016)/2,w-.08,d-.08,h-.016)
    for r in range(rows):
        for side in (-1,1):
            for along, length, count in [(True,w,nx),(False,d-.4,ny)]:
                count += r%2
                breaks = [0]+[(i+rng.uniform(-.21,.21))*length/count for i in range(1,count)]+[length]
                for a,b in zip(breaks,breaks[1:]):
                    p = (a+b-length)/2
                    depth = .2-rng.uniform(0,.014)
                    args = (x+p,y+side*(d/2-.1),b-a-.008,depth) if along else (x+side*(w/2-.1),y+p,depth,b-a-.008)
                    X,Y,W,D = args
                    block(rng.choice(stones),X,Y,(r+.5)*h/rows,W,D,h/rows-.009,.025)


def window(x,y,z,side=False):
    def part(m,u,out,v,w,d,h):
        if side:
            block(m,x+out*(1 if x>0 else -1),y+u,z+v,d,w,h)
        else:
            block(m,x+u,y+out*(1 if y>0 else -1),z+v,w,d,h)
    part(dark,0,.021,0,1.32,.09,1.14)
    part(paper,0,.07,0,1.17,.035,.97)
    for s in (-1,1):
        part(wood,.616*s,.096,0,.086,.12,1.11)
        part(wood,0,.1,s*.515,1.39,.15,.085)
    part(edge,0,.135,-.58,1.46,.23,.07)
    for i in range(-3,4):
        part(wood,i*.145,.106,0,.064 if i==0 else .029,.05,.96)
    for v in (-.32,-.19,.19,.32):
        part(wood,0,.095,v,1.17,.045,.031)


def roof():
    # Each lift wraps continuously around four hips, with a raised corner at the eave.
    def rim(t, dz=0):
        a,b = 3.25-1.75*t, 2.4-2.32*t
        z = 2.31+1.08*t+.47*t*t+dz
        return [(i*a,j*b,z+.135*abs(i*j)*(1-t)**2) for i,j in
                [(-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0)]]
    # Planar caps avoid fan triangulation across the lifted corners.
    sweep(reed[4], [[(x,y,2.295) for x,y,z in rim(0)],rim(.012,.105),rim(.5,.105),rim(1,.105)])
    for k in range(5):
        lo,hi = k/5, (k+1)/5
        # A solid annular skirt, split at the hips and face centres.
        rings = [rim(lo+.006,.07),rim(lo+.006,.215),rim(hi,.155),rim(hi,.04)]
        for i in range(8):
            sweep(reed[[1,2,1,2,1][k]], [[r[j] for r in rings] for j in (i,(i+1)%8)])
        for i in range(8):
            for n in range(5 if i in (0,1,4,5) else 2):
                f = (n+rng.uniform(.12,.88))/(5 if i in (0,1,4,5) else 2)
                def point(t, lift):
                    r = rim(t,lift)
                    return Vector(r[i]).lerp(Vector(r[(i+1)%8]),f)
                end = rng.uniform(.44,.99)
                beam(rng.choice(reed[1:4]),point(lo+.01,.213),point(lo+.2*end,.216-.06*end),rng.uniform(.018,.049),.017)
    # Short bundled ends break up the silhouette of the lowest course.
    for i in range(8):
        count = 11 if i in (0,1,4,5) else 8
        for j in range(count):
            drop = rng.uniform(.015,.065)
            def tuft(f):
                def at(t, lift):
                    r = rim(t,lift)
                    return Vector(r[i]).lerp(Vector(r[(i+1)%8]),f)
                return [at(0,.07-drop),at(0,.218),at(.085,.191),at(.065,.043)]
            sweep(rng.choice(reed[:3]),[tuft((j+.015)/count),tuft((j+.985)/count)])
    beam(reed[0],(-1.68,0,4.015),(1.68,0,4.015),.37,sides=10)
    for i in range(-4,5):
        beam(rope,(i*.38-.025,0,4.015),(i*.38+.025,0,4.015),.386,sides=10)


def cottage():
    masonry(0,0,5.64,3.96,.38,2,8,5)
    # Full rear core and thick front returns leave a shallow, backed door recess.
    block(earth[0],0,.13,1.43,5.38,3.48,2.16)
    for i in range(10):
        w = 2.696+rng.uniform(0,.011)
        for s in (-1,1):
            block(earth[i%3],s*(w+.62)/2,-1.722,.46+i*.21,w-.62,.302+rng.uniform(0,.012),.21)
    block(earth[1],0,-1.74,2.367,1.25,.27,.236)
    for s in (-1,1):
        for t in (-1,1):
            block(wood,s*2.65,t*1.84,1.42,.192,.192,2.2,.016)
            block(stones[1],s*2.65,t*1.84,.455,.25,.25,.18,.022)
        block(dark,0,s*1.91,2.225,6.04,.18,.18)
        block(wood,s*2.73,0,2.22,.18,4.3,.18)
        block(edge,0,s*1.94,2.295,6.14,.21,.055)
        for i in range(-6,7):
            block(wood,i*.46,s*2.11,2.259,.095,.47,.108)
        window(s*1.68,-1.875,1.405)
        window(s*2.69,0,1.405,True)
        window(s*1.43,1.87,1.405)
        block(wood,s*.661,-1.831,1.314,.133,.264,1.91,.012)
    block(dark,0,-1.676,1.32,1.25,.15,1.92)
    for i in range(8):
        block(boards[i%4],(i-3.5)*.15,-1.762,1.31,.146,.067,1.845,.006)
    for s in (-1,1):
        for z in (.62,1.95):
            block(wood,s*.302,-1.819,z,.58,.059,.092)
            block(iron,s*.52,-1.855,z,.14,.022,.054)
        block(iron,s*.105,-1.81,1.27,.078,.043,.135,.012)
        beam(edge,(s*.105,-1.831,1.27),(s*.105,-1.91,1.27),.055,sides=8)
    block(wood,0,-1.86,2.21,1.61,.28,.16)
    block(edge,0,-1.89,.404,1.44,.3,.085)
    block(stones[1],0,-2.119,.095,1.74,.556,.19,.052)
    block(stones[3],0,-2.024,.265,1.53,.362,.17,.032)
    roof()


def bridge():
    def deck(x):
        return 1.35-.97*(x/4.25)**2

    def curve(mat,y,offset,w,h,start=-4.25,end=4.25,n=22):
        sections = []
        for i in range(n+1):
            x = start+(end-start)*i/n
            sections.append([(x,y+a*w/2,deck(x)+offset+b*h/2)
                             for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]])
        sweep(mat,sections)

    for s in (-1,1):
        masonry(s*3.845,0,.81,2.2,.29,2,1,3)
        block(stones[1],s*3.59,0,.345,.36,2.15,.13,.026)
    for y in (-.79,0,.79):
        curve(wood,y,-.253,.21,.306,-3.86,3.86)
        curve(dark,y,-.377,.226,.06,-3.86,3.86)
    curve(dark,0,-.105,1.97,.052)
    for i in range(40):
        a = -4.25+i*8.5/40
        b = a+8.5/40
        curve(rng.choice(boards),0,-.056,2.085+rng.uniform(0,.015),.112,
              a+(.003 if i else 0),b-(.003 if i<39 else 0),1)
    for i in range(-4,5):
        x = i*1.01
        z = deck(x)
        block(dark,x,0,z-.16,.185,2.19,.166,.013)
        for s in (-1,1):
            y = s*.953
            block(wood,x,y,z+.393,.144,.144,1.156,.014)
            block(edge,x,y,z+.081,.19,.19,.153)
            block(dark,x,y,z+.926,.195,.195,.062)
            block(edge,x,y,z+.982,.218,.218,.066,.018)
            block(wood,x,y,z+1.044,.137,.137,.066,.032)
            beam(iron,(x,y+s*.065,z+.55),(x,y+s*.083,z+.55),.042,sides=8)
    for s in (-1,1):
        y = s*.953
        curve(edge,y,.834,.123,.113,-4.21,4.21)
        curve(wood,y,.313,.086,.091,-4.12,4.12)
        curve(dark,y,.744,.079,.079,-4.12,4.12)
        for i in range(-4,4):
            for t in (.333,.667):
                x = (i+t)*1.01
                block(wood,x,y,deck(x)+.54,.058,.058,.428)


def export(name, builder):
    verts.clear()
    faces.clear()
    slots.clear()
    palette.clear()
    builder()
    mesh = bpy.data.meshes.new(name)
    mid = [(min(v[i] for v in verts)+max(v[i] for v in verts))/2 for i in (0,1)]
    mesh.from_pydata([(x-mid[0],y-mid[1],z) for x,y,z in verts],[],faces)
    for mat in palette:
        mesh.materials.append(mat)
    for poly, slot in zip(mesh.polygons, slots):
        poly.material_index = slot
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    mesh.calc_loop_triangles()
    assert all(t.area > 1e-9 for t in mesh.loop_triangles)
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    path = OUT / (name+".glb")
    assert len(mesh.loop_triangles)<8000, len(mesh.loop_triangles)
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
                              export_yup=True,export_animations=False,export_texcoords=False)
    data = path.read_bytes()
    doc = json.loads(data[20:20+struct.unpack_from("<I",data,12)[0]])
    primitives = doc["meshes"][0]["primitives"]
    acc = doc["accessors"]
    count = sum(acc[p["indices"]]["count"] for p in primitives)//3
    pos = [acc[p["attributes"]["POSITION"]] for p in primitives]
    low = [min(p["min"][i] for p in pos) for i in range(3)]
    high = [max(p["max"][i] for p in pos) for i in range(3)]
    assert count == len(mesh.loop_triangles) and count < 8000

    assert abs(low[1]) < .0001 and all(abs(low[i]+high[i])<.001 for i in (0,2))
    print(name, count, "triangles, GLB bounds",low,high,len(data),"bytes")


export("Arch_SongCottage", cottage)
export("Arch_WoodenFootbridge", bridge)
