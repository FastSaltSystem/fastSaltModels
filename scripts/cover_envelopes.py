"""Shared rim geometry and underside recesses for the D-096 insulation."""
import math

import bpy
import bmesh
from mathutils import Matrix, Vector as V
from contoured_baffle import boolean

Z=V((0,0,1))
X=V((1,0,0))


def axis(angle):
    return Matrix.Rotation(math.radians(angle),3,'Z')@X


def hook_bounds(objects, suffix=''):
    result = {}
    for sector in range(1,7):
        for index in range(1,5):
            name = f'reactor.cap_{sector}.lifting_hook_{index}'
            hook = objects[name+suffix]
            pts = [hook.matrix_world@v.co for v in hook.data.vertices]
            result[name] = [[fn(coord) for coord in zip(*pts)] for fn in (min,max)]
    return result


def mat(name,c):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*c,1)
    if bpy.app.version<(5,0,0):m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs[0].default_value=(*c,1)
    p.inputs['Metallic'].default_value=.22
    p.inputs['Roughness'].default_value=.38
    return m


def make(collect,name,verts,faces,material):
    d=bpy.data.meshes.new(name)
    d.from_pydata(verts,[],faces)
    bm=bmesh.new()
    bm.from_mesh(d)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d)
    bm.free()
    d.update()
    d.materials.append(material)
    ob=bpy.data.objects.new(name,d)
    collect.objects.link(ob)
    return ob


def sector(collect,name,a,b,profile,material):
    n=math.ceil((b-a)*3)
    rows=[]
    for j in range(n+1):
        ang=a+(b-a)*j/n
        f=max(0,min(1,(9-abs(ang-135))/4.2))
        outer=4.39+.65*f*f*(3-2*f)
        rows.append([axis(ang)*(r or outer)+Z*z for r,z in profile])
    m=len(profile)
    faces=[tuple(range(m)),tuple(range(n*m,(n+1)*m))]
    for j in range(n):
        for k in range(m):
            p=j*m+k
            q=j*m+(k+1)%m
            faces.append((p,q,q+m,p+m))
    return make(collect,name,[v for row in rows for v in row],faces,material)


def envelopes(building,collect,bounds,tan,skin):
    covers=[]
    for i in range(6):
        a=45+i*60
        cover=sector(collect,f'Insulation {i+1} | recessed underside',a+.10,a+59.9,[
            (.014,-1.750),(3.77,-1.750),(3.77,-1.660),(None,-1.660),
            (None,-1.036),(.014,-1.036)],tan)
        # Channels open downwards to clear the bundles and the cap hooks.
        def pocket(lo,hi,inner,top):
            tool=sector(collect,'Temporary recess',a+lo,a+hi,[(inner,-1.92),(5.2,-1.92),
                (5.2,top),(inner,top)],tan)
            bm=bmesh.new()
            bm.from_mesh(tool.data)
            bpy.data.objects.remove(tool,do_unlink=True)
            boolean(building,cover,bm)
        pocket(4,20.7,1.94,-1.29)
        pocket(-2,10,3.29,-1.315)
        pocket(50,62,3.29,-1.315)
        for j in range(1,5):
            lo,hi=bounds[f'reactor.cap_{i+1}.lifting_hook_{j}']
            lo=V(lo)-V((.02,.02,.10))
            hi=V(hi)+V((.02,.02,.02))
            bm=bmesh.new()
            bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation((lo+hi)/2)@
                Matrix.Diagonal((*(hi-lo),1)))
            boolean(building,cover,bm)
        cover.data.materials.append(skin)
        for p in cover.data.polygons:
            if p.normal.z>0.99 or abs(p.normal.z)<.01 and p.center.xy.length>4.38:
                p.material_index=1
        covers.append(cover)
    return covers
