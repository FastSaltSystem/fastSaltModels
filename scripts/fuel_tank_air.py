"""Tank fit, dividers, air passages and fittings."""
from types import SimpleNamespace
import bpy, bmesh, math
from mathutils import Vector as V, Matrix
from fuel_gas import pts, rvec, Z, finish


def build_air(building,study,*,compact=True,narrow=True,tall=True):
    bottom,top=study['bottom_m'],study['top_m']
    r_in,r_out=study['tank_inner_m']+.055,study['tank_outer_m']-.055
    port_radius=.076
    tube_r=.075
    shaft_z=bottom-.085
    mats={k:finish('Tank air | '+k,v) for k,v in {
        'B4C':(.76,.05,.095), 'tube':(.03,.47,.71),'rim':(.27,.75,.91),'lining':(.014,.066,.112),
        'chamber':(.075,.147,.22),'trim':(.28,.39,.49),'valve':(.87,.21,.024),
        'shaft':(.54,.65,.73),'disc':(1,.455,.035),'steel':(.10,.18,.23)}.items()}
    new=[]
    groups={}
    def at(r,a,z):
        return r*rvec(a)+z*Z

    def add(label,mesh,key):
        ob=bpy.data.objects.new(tk+'.air.'+label,mesh)
        mesh.materials.append(mats[key])
        groups[tk].objects.link(ob)
        ob['air_part']=key
        ob['tank']=tk
        new.append(ob)
        return ob

    def mesh(label,v,f,key):
        d=bpy.data.meshes.new(tk+'.'+label)
        d.from_pydata(v,[],f)
        d.update()
        return add(label,d,key)

    def pin(label,center,axis,r,h,key,sides=48):
        bm=bmesh.new()
        bmesh.ops.create_cone(bm,cap_ends=True,segments=sides,radius1=r,radius2=r,depth=h)
        bm.transform(Matrix.Translation(center)@axis.to_track_quat('Z','Y').to_matrix().to_4x4())
        d=bpy.data.meshes.new(label)
        bm.to_mesh(d)
        bm.free()
        ob=add(label,d,key)
        for face in d.polygons:
            face.use_smooth=len(face.vertices)==4 and sides>8
        return ob

    def strip(label,lo,hi,a,b,z0,z1,key):
        count=max(1,math.ceil(b-a))
        v,f=[],[]
        for i in range(count+1):
            angle=a+i*(b-a)/count
            v.extend(at(r,angle,z) for r,z in [(lo,z0),(hi,z0),(hi,z1),(lo,z1)])
            if i:
                for j in range(4):
                    u,w=4*i+j,4*i+(j+1)%4
                    f.append((u-4,u,w,w-4))
        f.extend([(0,1,2,3),tuple(4*count+j for j in (3,2,1,0))])
        return mesh(label,v,f,key)

    def sleeve(label,point,axis,inner,outer,length,key):
        v,f=[],[]
        x=axis.orthogonal().normalized()
        y=axis.cross(x)
        count=64
        for i in range(count):
            angle=i*math.tau/count
            u=math.cos(angle)*x+math.sin(angle)*y
            v.extend(point+u*r+axis*z for r,z in [(inner,-length/2),(outer,-length/2),
                                                 (outer,length/2),(inner,length/2)])
            for j in range(4):
                p,q=4*i,4*((i+1)%count)
                k=(j+1)%4
                f.append((p+j,q+j,q+k,p+k))
        ob=mesh(label,v,f,key)
        ob.data.materials.append(mats['lining'])
        for face in ob.data.polygons:
            face.use_smooth=face.index%2==1
            if face.index%4==3:
                face.material_index=1
        return ob

    def openings(plates,centers,radius):
        # Bore the plate meshes with an array of disjoint cylinders in one pass.
        bm=bmesh.new()
        for p in centers:
            bmesh.ops.create_cone(bm,cap_ends=True,segments=64,radius1=radius,radius2=radius,
                                  depth=top-bottom+1,matrix=Matrix.Translation(p+Z*((bottom+top)/2)))
        d=bpy.data.meshes.new('Bores')
        bm.to_mesh(d)
        bm.free()
        tool=bpy.data.objects.new('Bores',d)
        building.collection.objects.link(tool)
        for plate in plates:
            # Replace the study copy only. Drop the old presentation bevel at the bores.
            plate.modifiers.clear()
            md=plate.modifiers.new('Air passages','BOOLEAN')
            md.object=tool
            md.operation='DIFFERENCE'
            md.solver='EXACT'
            dg=bpy.context.evaluated_depsgraph_get()
            piece=bpy.data.meshes.new_from_object(plate.evaluated_get(dg),depsgraph=dg)
            plate.modifiers.remove(md)
            plate.data=piece
            assert len(piece.polygons)>0
            for p in centers:
                assert not plate.ray_cast(p+Z*(top+1),-Z)[0],plate.name
        bpy.data.objects.remove(tool,do_unlink=True)
        bpy.data.meshes.remove(d)


    def dividers(row):
        # Both faces of each internal partition. The physical drawing allowance is
        # independent of any assumed neutron absorption. Clear existing crossovers.
        from compact_tanks import PLATE, INSET
        lo=study['tank_inner_m']+.030+INSET
        hi=layout['tank_outer_m']-.028-INSET
        z0,z1=bottom+.040+INSET,top-.052-INSET
        for j in (1,2):
            mid=row['start_deg']+layout['bays'][j]['start_deg']-.2
            sep=building.objects[tk+'.partition'+str(j)]
            panels=[sep]
            for sign,face in [(-1,'left'),(1,'right')]:
                ray=rvec(mid+sign*.2)
                n=Z.cross(ray)
                verts=[ray*x+n*y+Z*z for z in (z0,z1) for x,y in [
                   (lo,min(0,sign*PLATE)),(hi,min(0,sign*PLATE)),
                   (hi,max(0,sign*PLATE)),(lo,max(0,sign*PLATE))]]
                ob=mesh(f'B4C.{j}.{face}',verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),
                         (1,2,6,5),(2,3,7,6),(3,0,4,7)],'B4C')
                ob['illustrative_thickness_m']=PLATE
                panels.append(ob)
            if tall: continue
            for k in range(j,3):
                bore=at(3.87+.065*k,mid,top-.20-.15*k)
                axis=Z.cross(rvec(mid))
                bm=bmesh.new()
                bmesh.ops.create_cone(bm,cap_ends=True,segments=48,radius1=.032,radius2=.032,
                    depth=.18,matrix=Matrix.Translation(bore)@axis.to_track_quat('Z','Y').to_matrix().to_4x4())
                data=bpy.data.meshes.new('Crossover')
                bm.to_mesh(data)
                bm.free()
                tool=bpy.data.objects.new('Crossover',data)
                building.collection.objects.link(tool)
                for panel in panels:
                    panel.modifiers.clear()
                    md=panel.modifiers.new('Crossover','BOOLEAN')
                    md.object=tool
                    md.operation='DIFFERENCE'
                    md.solver='EXACT'
                    dg=bpy.context.evaluated_depsgraph_get()
                    cut=bpy.data.meshes.new_from_object(panel.evaluated_get(dg),depsgraph=dg)
                    panel.modifiers.remove(md)
                    panel.data=cut
                    assert len(cut.polygons)>6
                bpy.data.objects.remove(tool,do_unlink=True)
                bpy.data.meshes.remove(data)

    valve_radius=3.655 if tall else 4.02 if narrow else 4.38
    def inlet(a,b):
        mid=(a+b)/2
        radial=rvec(mid)
        side=Z.cross(radial)
        z=bottom-.053
        center=radial*valve_radius
        plate=strip('pan',r_in,r_out,a,b,z-.008,z,'chamber')
        openings([plate],[center],port_radius)
        for label,r in [('inner',r_in),('outer',r_out-.009)]:
            strip('skirt.'+label,r,r+.009,a,b,z,bottom,'trim')
        for j,t in enumerate([a,b-.12]):
            strip('skirt.end'+str(j),r_in+.009,r_out-.009,t,t+.12,z,bottom,'trim')
        pivot=center+shaft_z*Z
        sleeve('inlet',center+Z*(z-.029),Z,port_radius,.095,.052,'valve')
        sleeve('flange',center+Z*(z-.010),Z,.095,.113,.014,'trim')
        for j in range(8):
            p=center+.103*rvec(mid+22.5+45*j)+Z*(z-.018)
            pin('bolt.%d'%j,p,Z,.0065,.009,'shaft',6)
        # A single intermediate pose, with a spindle pointing out from the vessel.
        normal=Matrix.Rotation(math.radians(34),3,radial)@Z
        pin('butterfly',pivot,normal,port_radius-.003,.006,'disc',80)
        pin('spindle',(valve_radius+(r_out-valve_radius)/2-.025)*radial+Z*shaft_z,radial,.009,r_out-valve_radius+.18,'shaft')
        for j,sign in enumerate([-1,1]):
            pin('bearing.%d'%j,pivot+radial*(.098*sign),radial,.017,.030,'steel')
        pin('boss',at(r_out+.019,mid,shaft_z),radial,.032,.038,'valve')
        pin('pointer',at(r_out+.048,mid,shaft_z),radial,.019,.022,'steel')
        pin('index',at(r_out+.063,mid,shaft_z),normal,.006,.063,'disc')
        return pivot

    layout=None
    if compact:
        from compact_tanks import resize
        if tall:
            from tall_tanks import tube_centers,bore_shell
        layout=resize(building,study,tube_r,narrow,tall)
        r_out=layout['tank_outer_m']-.055
        top=layout['top_m']
        bpy.context.view_layer.update()
    records=[]
    tubes=[]
    for row in study['tanks']:
        tk=row['tank']
        groups[tk]=bpy.data.collections.new('Tank air | '+tk)
        start,end=row['start_deg'],row['end_deg']
        for scene in list(bpy.data.scenes):
            if tk+'.floor' in scene.objects:
                scene.collection.children.link(groups[tk])
        if tall: bore_shell(building,row,top)
        if narrow: dividers(row)
        a,b=start+.65,end-.65
        centers=list(tube_centers(row,layout)) if tall else []
        for j in range(0 if tall else 3):
            for radius in (3.745,4.80):
                for offset in (.28,.72):
                    if j==2 and radius>4.5 and offset>.5:
                        offset=.82  # clear the gas rack on the mirrored tanks
                    angle=start+(j+offset)*(end-start)/3
                    if compact:
                        bay=layout['bays'][j]
                        angle=start+bay['start_deg']+offset*(bay['end_deg']-bay['start_deg'])
                        if radius>4.5 and j==0:
                            radius=4.86
                            angle=start+(4.0 if offset>.5 else 1.55)
                        if radius>4.5 and j==2 and offset>.5:
                            angle=start+41.75
                    if narrow:
                        # Use a uniform four-tube pattern except beside the service bundle.
                        rr=3.65 if radius<4.0 else 4.38
                        if j==0 and radius>4:
                            rr=4.44
                            angle=start+(3.95 if offset>.5 else 1.6)
                        centers.append(at(rr,angle,0))
                    else:
                        centers.append(at(radius,angle,0))
        assert min((p-q).length for i,p in enumerate(centers) for q in centers[:i])>2*(tube_r+.013)
        openings([building.objects[tk+'.'+key] for key in ('floor','lid')],centers,tube_r+.0004)
        for count,p in enumerate(centers,1):
            n='bore.%02d'%count
            lo,hi=bottom-.012,top+.026
            ob=sleeve(n,p+Z*((lo+hi)/2),Z,tube_r-.006,tube_r,hi-lo,'tube')
            ob['bay']='ABC'[(count-1)//4]
            tubes.append(ob)
            sleeve(n+'.lip',p+Z*(top+.008),Z,tube_r-.0004,tube_r+.013,.016,'rim')
        pivot=inlet(a,b)
        records.append(dict(tank=tk,bores=len(centers),damper_center=list(pivot)))
    bpy.context.view_layer.update()

    return SimpleNamespace(
        bottom=bottom,
        groups=groups,
        layout=layout,
        mats=mats,
        new=new,
        port_radius=port_radius,
        records=records,
        shaft_z=shaft_z,
        top=top,
        tubes=tubes,
        valve_radius=valve_radius,
    )
