"""Current concrete well and return baffle. Inputs are the service footprints."""
import math
import bpy
import bmesh
from mathutils import Vector as V, Matrix
from contoured_baffle import boolean

Z=V((0,0,1))
X=V((1,0,0))
ri,ro=5.1,5.5
inlet_z=-7.60
inner,outer=4.730,4.742
top=-2.35


def axis(angle):
    return Matrix.Rotation(math.radians(angle),3,'Z')@X


def outer_shells(building,wall,floor_z,routes):
    ports=concrete_wall(building,wall,floor_z,routes)
    return return_baffle(building,floor_z),ports


def concrete_wall(building,wall,floor_z,routes):
    segments=256
    # Rebuild the wall so the openings stay round and in line with the original pipes.
    verts=[]
    faces=[]
    for i in range(segments):
        u=axis((i+.33)*360/segments)
        for r,z in [(ri,floor_z),(ro,floor_z),(ro,-1.90),(ri,-1.90)]:
            verts.append(u*r+z*Z)
        for j in range(4):
            a,b=4*i,4*((i+1)%segments)
            k=(j+1)%4
            faces.append((a+j,b+j,b+k,a+k))
    mesh=bpy.data.meshes.new('Well | low inlet')
    mesh.from_pydata(verts,[],faces)
    mesh.materials.append(wall.data.materials[0])
    mesh.update()
    wall.data=mesh
    assert len(routes)==6
    ports=[]
    def bore(deg,z,r,ob=wall):
        u=axis(deg)
        bm=bmesh.new()
        bmesh.ops.create_cone(bm,cap_ends=True,segments=96,radius1=r,radius2=r,depth=1.55,
            matrix=Matrix.Translation(u*(ri+.14)+Z*z)@u.to_track_quat('Z','Y').to_matrix().to_4x4())
        boolean(building,wall,bm)
        ports.append((deg,z))
    for a in (45,165,285):
        bore(a,-4.59,.77)
        bore(a+30,-2.82,.77)
    bore(45,-8.70,.09)
    for a,dy,dz in [(135,2.93,1.31),(255,2.83,1.12)]:
        bm=bmesh.new()
        bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(axis(a)*ri+Z*(inlet_z if a==255 else -2.77))@
            Matrix.Rotation(math.radians(a),4,'Z')@Matrix.Diagonal((1.55,dy,dz,1)))
        boolean(building,wall,bm)
        ports.append((a,inlet_z if a==255 else -2.77))
    for row in routes:
        bore(row['wall_angle'],row['z'],.145)
    bpy.context.view_layer.update()
    for a,z in ports:
        assert not wall.ray_cast(axis(a)*(ri-.5)+Z*z,axis(a),distance=1.3)[0],(a,z)

    return ports


def return_baffle(building,floor_z):
    segments=256
    faces=[]
    for i in range(segments):
        for j in range(4):
            a,b=4*i,4*((i+1)%segments)
            k=(j+1)%4
            faces.append((a+j,b+j,b+k,a+k))
    # The added sheet meets the concrete floor. The upper edge stops below the lid.
    mesh=bpy.data.meshes.new('Outer steel | return turn')
    mesh.from_pydata([axis((i+.33)*360/segments)*r+z*Z for i in range(segments)
                      for r,z in [(inner,floor_z),(outer,floor_z),(outer,top),(inner,top)]],[],faces)
    jacket=bpy.data.materials.new('Outer baffle | blue')
    jacket.diffuse_color=(.04,.35,.62,1)
    if bpy.app.version<(5,0,0):jacket.use_nodes=True
    jacket.node_tree.nodes['Principled BSDF'].inputs[0].default_value=jacket.diffuse_color
    mesh.materials.append(jacket)
    mesh.update()
    sheet=bpy.data.objects.new('reactor.baffle.outer_sheet',mesh)
    building.collection.objects.link(sheet)
    bm=bmesh.new()
    for a,z,r in [(a,-4.59,.77) for a in (45,165,285)]+[(a,-2.82,.77) for a in (75,195,315)]+[(45,-8.70,.09)]:
        u=axis(a)
        bmesh.ops.create_cone(bm,cap_ends=True,segments=96,radius1=r,radius2=r,depth=1.55,
            matrix=Matrix.Translation(u*inner+Z*z)@u.to_track_quat('Z','Y').to_matrix().to_4x4())
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(axis(135)*inner-Z*2.77)@
        Matrix.Rotation(math.radians(135),4,'Z')@Matrix.Diagonal((1.55,2.93,1.31,1)))
    boolean(building,sheet,bm)
    return sheet


def slot_profiles(objects):
    for name,ob in objects:
        if not name.startswith('TK-FM-') or not name.endswith(('.heated_bundle','.FA.cladding','.FR.cladding','.offgas','.surge','.pressure')):continue
        vs=[v.co.copy() for v in ob.data.vertices]
        region=[p for p in vs if inner-.004<=p.xy.length<=outer+.004 and p.z<top+.03]
        for e in ob.data.edges:
            p,q=[vs[i] for i in e.vertices]
            if p.xy.length>q.xy.length:p,q=q,p
            for r in (inner-.004,outer+.004):
                if p.xy.length<r<q.xy.length:
                    lo,hi=p,q
                    for _ in range(15):
                        mid=(lo+hi)*.5
                        if mid.xy.length<r:lo=mid
                        else:hi=mid
                    if mid.z<top+.03:region.append(mid)
        if not region:continue
        if name.endswith('.surge'):
            region.append(max(region,key=lambda p:p.z).copy())
            region[-1].z=top+.05
        u=sum(region,V()).xy.normalized().to_3d()
        t=Z.cross(u)
        span=[p.dot(t) for p in region]
        zz=[p.z for p in region]
        center=inner*u+(min(span)+max(span))*.5*t+(min(zz)+max(zz))*.5*Z
        yield dict(tag=name,center=list(center),rotation=math.atan2(u.y,u.x),
                   width=max(span)-min(span)+.024,height=max(zz)-min(zz)+.024)


def cut_slots(building,sheet,profiles):
    slots=[]
    for p in profiles:
        bm=bmesh.new()
        bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(V(p['center']))@
            Matrix.Rotation(p['rotation'],4,'Z')@
            Matrix.Diagonal((.52,p['width'],p['height'],1)))
        boolean(building,sheet,bm)
        slots.append(p['tag'])
    return slots
