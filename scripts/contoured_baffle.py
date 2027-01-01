"""Preview the contoured sheet in the tall-tank Blender assembly."""
import bpy, bmesh, math, json
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

Z=V((0,0,1))
R_VESSEL=3.27
GAP=.25
THICK=.012
TOP_R=5.40
N=720

def axis(deg):
    a=math.radians(deg)
    return V((math.cos(a),math.sin(a),0))

def ease(x):
    t=min(1.,max(0.,x))
    return t*t*(3-2*t)

def profile(deg,tank_r):
    # Three 29-degree open sectors centered on the cold nozzles.
    delta=abs((deg-44.5+60)%120-60)
    return R_VESSEL+GAP+(tank_r-R_VESSEL)*ease((delta-5)/7)

def sheet(tank_r,plenum_r=None):
    # Retain the upper ring and its interfaces, with a rolled shoulder.
    levels=[(-8.58,0)]+[(-5.42+.88*i/24,ease(i/24)) for i in range(25)]+[(-1.948,1)]
    if plenum_r:
        levels=[(-8.58,0)]+[(-4.35+.66*i/20,ease(i/20)) for i in range(21)]+[(-1.948,1)]
    verts,faces=[],[]
    for z,f in levels:
        for j in range(N):
            a=360*j/N+(.123 if plenum_r else 0)
            r=profile(a,tank_r)*(1-f)+(plenum_r or TOP_R)*f
            verts.append(axis(a)*r+Z*z)
    for i in range(len(levels)-1):
        for j in range(N):
            a=i*N+j
            b=i*N+(j+1)%N
            faces.append((a,b,b+N,a+N))
    return verts,faces

def apply(ob,mod):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    new=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
    ob.modifiers.remove(mod)
    ob.data=new
    assert len(new.polygons)>0,ob.name

def boolean(scene,ob,bm,mode='DIFFERENCE'):
    mesh=bpy.data.meshes.new('Section tool')
    bm.to_mesh(mesh)
    bm.free()
    cutter=bpy.data.objects.new('Section tool',mesh)
    scene.collection.objects.link(cutter)
    mod=ob.modifiers.new('Section','BOOLEAN')
    mod.object=cutter
    mod.operation,mod.solver=mode,'EXACT'
    apply(ob,mod)
    bpy.data.objects.remove(cutter,do_unlink=True)
    bpy.data.meshes.remove(mesh)

def opening_profiles(objects,tank_r,plenum_r):
    # Project each crossing onto a local tangent plane. A jacket can run almost tangent
    # to the steel, so a circular hole centered on its axis would clip it.
    def distance(p):
        a=math.degrees(math.atan2(p.y,p.x))
        r=profile(a,tank_r)
        return p.xy.length-(r+(plenum_r-r)*ease((p.z+4.35)/.66))
    for tag,ob in objects:
        if tag.startswith('TK-FM-') and tag.endswith(('.pressure','.offgas','.surge','.FA.cladding','.FR.cladding')):
            kind='service'
        elif tag.startswith(('F-FM-','G-FM-C')) and tag.endswith(('.stub','.drop')):
            kind='transfer'
        else:
            continue
        # Sample actual tube mesh edges at both faces of the sheet.
        group=tag.split('.',1)[1] if kind=='service' else (tag.split('-')[0],(int(tag.split('.')[0][-2:])-1)%3)
        pts=[ob.matrix_world@v.co for v in ob.data.vertices]
        ds=[distance(p) for p in pts]
        region=[p for p,d in zip(pts,ds) if -.002<=d<=THICK+.002]
        for edge in ob.data.edges:
            i,j=edge.vertices
            for face in (-.002,THICK+.002):
                if (ds[i]-face)*(ds[j]-face)<0:
                    lo,hi=(pts[i],pts[j]) if ds[i]<ds[j] else (pts[j],pts[i])
                    for _ in range(16):
                        mid=(lo+hi)*.5
                        if distance(mid)>face: hi=mid
                        else: lo=mid
                    region.append(mid)
        assert region,tag
        a=math.degrees(math.atan2(sum(p.y for p in region),sum(p.x for p in region)))
        u=axis(a)
        t=Z.cross(u)
        uv=[V((p.dot(t),p.z)) for p in region]
        # Bound the projected mesh by tangent lines. Offset is illustrative.
        normals=[axis(i*15).xy for i in range(24)]
        allowance=.013 if tag.endswith(('.pressure','.offgas','.surge')) else .007
        spans=[max(p.dot(n) for p in uv)+allowance for n in normals]
        yield dict(tag=tag, group=group, kind=kind, angle=a, spans=spans,
                   radii=[min(p.dot(u) for p in region)-.08,max(p.dot(u) for p in region)+.09])


def cut_profiles(scene,steel,profiles):
    counts={}
    tools={}
    for profile_data in profiles:
        group=tuple(profile_data['group']) if isinstance(profile_data['group'], list) else profile_data['group']
        if group not in tools:
            tools[group]=bmesh.new()
        bm=tools[group]
        kind=profile_data['kind']
        spans=profile_data['spans']
        u=axis(profile_data['angle'])
        t=Z.cross(u)
        normals=[axis(i*15).xy for i in range(24)]
        loop=[]
        for i,b in enumerate(normals):
            c=normals[i-1]
            det=c.x*b.y-c.y*b.x
            p=V(((spans[i-1]*b.y-spans[i]*c.y)/det,(c.x*spans[i]-b.x*spans[i-1])/det))
            loop.append(p)
        rings=[[bm.verts.new(u*r+t*p.x+Z*p.y) for p in loop]
            for r in profile_data['radii']]
        for j in range(len(loop)):
            bm.faces.new([rings[0][j-1],rings[0][j],rings[1][j],rings[1][j-1]])
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[1])
        counts[kind]=counts.get(kind,0)+1
    assert counts=={'transfer':36,'service':30},counts
    for group,bm in tools.items():
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        boolean(scene,steel,bm)
        assert len(steel.data.polygons)>0,group
    return counts

def service_openings(scene,steel,tank_r,plenum_r):
    profiles=opening_profiles(((ob.name,ob) for ob in scene.objects),tank_r,plenum_r)
    return cut_profiles(scene,steel,profiles)


def sleeve_ports(scene,tree,walltree):
    # The hot air connection now spans the three vertical tank 02 gas tubes.
    sleeve=[o for o in scene.objects if o.name.startswith(
        ('reactor.hot_air_manifold.sealed_sleeve','reactor.hot_air_insulation.sleeve_'))]
    pipes=[scene.objects['TK-FM-02.'+n] for n in ('pressure','surge','offgas')]
    assert len(sleeve)==3
    for layer in sleeve:
        bm=bmesh.new()
        for tube in pipes:
            points=[v.co for v in tube.data.vertices[-14:]]
            p=sum(points,V())/len(points)
            p.z=-2.77
            bmesh.ops.create_cone(bm,cap_ends=True,segments=36,radius1=.023,radius2=.023,
                depth=1.7,matrix=Matrix.Translation(p))
        boolean(scene,layer,bm)
        check=bmesh.new()
        check.from_mesh(layer.data)
        assert all(e.is_manifold for e in check.edges),layer.name
        check.free()
        t=tree(layer)
        assert not t.overlap(walltree)
        assert not any(t.overlap(tree(o)) for o in pipes)
    return [o.name for o in pipes]

def shape_sheet(scene,steel,base,tank_r,plenum_r,root=None):
    plenum = plenum_r is not None
    vertices,faces=sheet(tank_r,plenum_r)
    mesh=bpy.data.meshes.new('Contoured steel sheet')
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(steel.active_material)
    mesh.update()
    steel.data=mesh
    mod=steel.modifiers.new('Steel thickness','SOLIDIFY')
    mod.offset,mod.thickness=1.,THICK
    mod.use_even_offset=True
    apply(steel,mod)
    # Keep all openings in the original floor. Trim the perimeter to meet the wall.
    bm=bmesh.new()
    loop=[bm.verts.new(v-Z*.2) for v in vertices[:N]]
    second=[bm.verts.new(v+Z*.2) for v in vertices[:N]]
    bm.faces.new(loop[::-1])
    bm.faces.new(second)
    for j in range(N):
        bm.faces.new([loop[j-1],loop[j],second[j],second[j-1]])
    boolean(scene,base,bm,'INTERSECT')
    # Recut the existing interfaces, extending the lower tools through the contour.
    bm=bmesh.new()
    def port(a,z,r,mid,length):
        u=axis(a)
        bmesh.ops.create_cone(bm,cap_ends=True,segments=96,radius1=r,radius2=r,
            depth=length,matrix=Matrix.Translation(mid*u+Z*z)@u.to_track_quat('Z','Y').to_matrix().to_4x4())
    for a in (45,165,285):
        port(a,-4.59,.77,4.5,3.45)
        port(a+30,-2.82,.77,plenum_r or TOP_R,1.65)
    if not plenum:
        for row in json.loads((root/'outputs/fuel-pairs/routes.json').read_text())['pairs']:
            port(row['wall_angle'],row['z'],.145,5.4,1.65)
    u=axis(135)
    if plenum:
        for ob in scene.objects:
            if ob.name.startswith(('reactor.hot_air_manifold.sealed_sleeve','reactor.hot_air_insulation.sleeve_')):
                for v in ob.data.vertices:
                    if abs(v.co.xy.length-TOP_R)<.001:
                        x=v.co.dot(u)
                        v.co+=u*(math.sqrt(plenum_r**2-(v.co.xy.length_squared-x*x))-x)
                ob.data.update()
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation((plenum_r or 5.7)*u-2.77*Z)@
        Matrix.Rotation(math.radians(135),4,'Z')@Matrix.Diagonal((1.55,2.93,1.31,1)))
    boolean(scene,steel,bm)


def geometry(scene,steel,root,out,plenum=False):
    base=scene.objects['reactor.baffle.floor_sheet']
    tank_r=max(v.co.xy.length for v in scene.objects['TK-FM-01.outer'].data.vertices)
    assert abs(tank_r-3.908)<.001
    plenum_r=max(v.co.xy.length for v in scene.objects['reactor.vessel.wall'].data.vertices)+GAP if plenum else None
    shape_sheet(scene,steel,base,tank_r,plenum_r,root)
    crossings=service_openings(scene,steel,tank_r,plenum_r) if plenum else {}
    bpy.context.view_layer.update()
    def tree(o):
        return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                   [p.vertices[:] for p in o.data.polygons])
    walltree=tree(steel)
    hits=[]
    for ob in scene.objects:
        if ob in (steel,base) or ob.type!='MESH':continue
        bounds=[ob.matrix_world@V(c) for c in ob.bound_box]
        if any(min(v[i] for v in bounds)>hi or max(v[i] for v in bounds)<lo
               for i,(lo,hi) in enumerate([(-5.42,5.42),(-5.42,5.42),(-8.58,-1.94)])):continue
        if walltree.overlap(tree(ob)):
            if ob.name=='reactor.air_annulus_lid.closure':
                delta=min(v.co.z for v in ob.data.vertices)-max(v.co.z for v in steel.data.vertices)
                assert abs(delta)<.00001,delta
                continue
            hits.append(ob.name)
    report=dict(tank_shell_radius=tank_r,tank_arc_radius=profile(81,tank_r),
        gap_arc_radius=profile(44.5,tank_r),upper_radius=plenum_r or TOP_R,
        crossings=crossings,baffle_surface_contacts=hits)
    for ob in [steel,base]:
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        report[ob.name+' open edges']=sum(not e.is_manifold for e in bm.edges)
        bm.free()
    report['lid_to_sheet_m']=min(v.co.z for v in scene.objects['reactor.air_annulus_lid.closure'].data.vertices)-max(v.co.z for v in steel.data.vertices)
    assert abs(report['lid_to_sheet_m'])<.00001
    assert not hits,hits
    assert all(not value for key,value in report.items() if key.endswith('open edges'))
    if plenum:
        report['sleeve_crossings']=sleeve_ports(scene,tree,walltree)
    print(report,flush=True)
    (out/'review.json').write_text(json.dumps(report,indent=2)+'\n')
    return tank_r
