"""Drawing helpers for the tall tank comparison. No thermal or safety model."""
import math
from mathutils import Vector as V, Matrix

# Relative to outside bottom. Top leaves a service gap under the vessel step.
HEIGHT=4.05
LANE=3.676


def radial(a):
    return V((math.cos(math.radians(a)),math.sin(math.radians(a)),0))


def tube_centers(row, layout):
    start=row['start_deg']
    for j,bay in enumerate(layout['bays']):
        for r in (3.602,3.794):
            for f in ((.22,.78) if j==0 else (.21,.79)):
                yield r*radial(start+bay['start_deg']+f*(bay['end_deg']-bay['start_deg']))

def port_angle(row,j):
    return row['start_deg']+(5.0,17.4,34.55)[j]


def fuel_port_depth(j):
    # First fuel outlet below the other two branches, leaving room to rise.
    return .316 if j==0 else .205


def bore_shell(building, row, top):
    import bpy,bmesh
    ob=building.objects[row['tank']+'.outer']
    ob.modifiers.clear()
    bm=bmesh.new()
    for j in range(3):
        a=port_angle(row,j)
        for dz,r in ((fuel_port_depth(j),.026),(.082,.0135)):
            axis=radial(a)
            pos=3.892*axis+V((0,0,top-dz))
            bmesh.ops.create_cone(bm,cap_ends=True,segments=48,radius1=r,radius2=r,depth=.16,
                matrix=Matrix.Translation(pos)@axis.to_track_quat('Z','Y').to_matrix().to_4x4())
    data=bpy.data.meshes.new('Side openings')
    bm.to_mesh(data)
    bm.free()
    tool=bpy.data.objects.new('Side openings',data)
    building.collection.objects.link(tool)
    md=ob.modifiers.new('Side ports','BOOLEAN')
    md.object=tool
    md.operation='DIFFERENCE'
    md.solver='EXACT'
    dg=bpy.context.evaluated_depsgraph_get()
    copy=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
    ob.modifiers.clear()
    ob.data=copy
    assert len(copy.polygons)>400
    bpy.data.objects.remove(tool,do_unlink=True)
    bpy.data.meshes.remove(data)

def connections(get,objects,row,top,tail):
    from textual_graphics.installation_piping import shell_mesh,fillet_path
    class Adapter:
        def mesh(self,name,root,vs,fs,mat):
            obj=objects[name]
            obj.data.clear_geometry()
            obj.data.from_pydata(vs,[],fs)
            obj.data.update()
            return obj

    Z=V((0,0,1))
    # Keep the upper stiffener clear of the gas and fuel side ports.
    get("band3").data.transform(Matrix.Translation((0,0,-.36)))
    # Schematic reductions at the pressure module. Keep its original vertical
    # connections above the shoulder and translate the rack as a unit below.
    a=row['start_deg']+(6.4 if row['sector']%2 else 38.6)
    rack_az=row['start_deg']+(17.4 if row['sector']%2 else 34.55)
    dg=3.66*radial(rack_az)-4.73*radial(a)
    rack=get('gas_rack')
    rack.data.transform(Matrix.Translation(3.66*radial(rack_az)) @
                        Matrix.Rotation(math.radians(rack_az-a),4,'Z') @
                        Matrix.Translation(-4.73*radial(a)))
    for key in ('pressure','surge','offgas'):
        tail(get(key),-3.73,top+.23,dg)
        get(key+'.union').data.transform(Matrix.Translation(dg))
    fa=3.66*radial(row['start_deg']+(34.55 if row['sector']%2 else 17.4))-4.57*radial(row['end_deg']-(7 if row['sector']%2 else 11))
    for key in ('FA.branch','FA.branch.electric_trace','FA.cladding','FA.insulation'):
        tail(get(key),-3.94,top,fa)
    get('FA.socket').data.transform(Matrix.Translation(fa))
    def center(o):
        return sum((v.co for v in o.data.vertices),V())/len(o.data.vertices)
    def join_at(o,p,axis):
        o.data.transform(Matrix.Translation(p)@axis.to_track_quat('Z','Y').to_matrix().to_4x4()@
                         Matrix.Translation(-center(o)))
    def route(tag,pts,bend,r):
        path=fillet_path(pts,bend)[0]
        ob=shell_mesh(Adapter(),tag,None,path,r,r-.002,None)
        ob['length_m']=sum((p-q).length for p,q in zip(path,path[1:]))
        return ob
    # Preserve all six individual lines in the vertical jacket. The external
    # branches enter the curved shell normal to their own compartment.
    for j in range(3):
        ix=f"{(row['sector']-1)*3+j+1:02}"
        a=port_angle(row,j)
        ray=radial(a)
        for gas in (False,True):
            tag=('G-FM-C' if gas else 'F-FM-')+ix
            radius=.0125 if gas else .025
            z=top-(.082 if gas else fuel_port_depth(j))
            p=ray*3.916+Z*z
            riser=objects[tag]
            end=sum((v.co for v in riser.data.vertices[-96:]),V())/96
            theta=math.degrees(math.atan2(end.y,end.x))%360
            if theta<row['start_deg']-1: theta+=360
            # Branches curve around the shell in separate horizontal lanes.
            rr=(4.065,4.17,4.285)[j]+(.018 if gas else 0)
            approach=theta+((-.64,(-.58 if row['sector']%2 else .68),.80)[j] if gas else 0)
            count=max(1,round(abs(theta-a)/4))
            angle0=a+(.01 if a<theta else -.01)
            z2=z-(.057 if j==0 and gas else 0)
            pts=[p,ray*3.993+Z*z,ray*rr+Z*z2]
            if abs(theta-a)>4:
                pts.extend(radial(angle0+(approach-angle0)*i/count)*rr+Z*z2 for i in range(1,count+1))
            if gas:
                pts.extend([radial(approach)*r+Z*z2 for r in (4.47,4.558)])
            pts.extend([V((end.x,end.y,z2)),end])
            if j==0 and not gas:
                # Pitch each span from the penetration to the riser bend.
                # No sag, including at the transition out of the wall.
                for q in pts[1:-1]:
                    q.z=z+.067*(q.xy.length-p.xy.length)
            suffix='.stub' if gas else '.drop'
            if gas:
                internal=[ray*3.82+Z*z,p]
            else:
                foot=LANE*ray+Z*(-8.26)
                internal=[foot,LANE*ray+Z*z,p]
                join_at(objects[tag+'.end'],foot+Z*.02,Z)
            branch=route(tag+suffix,internal+pts[1:],.042 if gas else .062,radius)
            branch['radial_exit_deg']=a
            # The first horizontal crossing of the outer cylinder divides the
            # continuous centreline into in-tank and external portions.
            path=fillet_path(internal+pts[1:],.042 if gas else .062)[0]
            if j==0 and not gas:
                assert all(v.z>=u.z-1e-6 for u,v in zip(path,path[1:])),tag
                branch['minimum_external_z_m']=min(q.z for q in path if q.xy.length>=p.xy.length-.0001)
                branch['fuel_outlet_z_m']=z
            outer=max(v.co.xy.length for v in get('outer').data.vertices)
            ext=0.
            for u,v in zip(path,path[1:]):
                if u.xy.length>=outer:
                    ext+=(v-u).length
                elif v.xy.length>outer:
                    ext+=(v-u).length*(v.xy.length-outer)/(v.xy.length-u.xy.length)
            branch['external_branch_m']=ext
            branch['external_total_m']=riser['length_m']+ext
            join_at(objects[tag+'.port'],p,ray)


def compare(building,layout,setup,review,single,one,out):
    import bpy,json
    base=layout['bottom_m']
    mid=(base+layout['top_m'])/2
    z=V((0,0,1))
    look=radial(81)
    focus=3.66*look+mid*z
    core=-8.32+.75+.30
    surface=base+.040+layout['net_height_m']/(1+layout['extra_fraction'])
    items=[o for o in single if not o.name.split('.')[1].startswith(('outer','band','edge'))]
    sc=review('24   Tank 01 | levels',items+one)
    width=7.8
    setup(sc,'levels',focus,look,width,'Stored fuel level   /   Tank 01',
          'The orange line shows the nominal inventory. The lower line marks the active core base.',
          'Heights use the building datum. The 25% volume allowance is unchanged.')
    mat=next(o for o in sc.objects if o.type=='FONT').data.materials[0]
    for name,h,color in [('Fuel surface',surface,(.85,.21,.01)),('Core base',core,(.02,.15,.24))]:
        m=bpy.data.materials.new(name)
        if bpy.app.version < (5,0,0): m.use_nodes=True
        e=m.node_tree.nodes.new('ShaderNodeEmission')
        e.inputs[0].default_value=(*color,1)
        m.node_tree.links.new(e.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])
        d=bpy.data.curves.new(name,'CURVE')
        d.dimensions='3D'
        d.bevel_depth=.018
        line=d.splines.new('POLY')
        line.points.add(1)
        for i,x in enumerate((-2.02,1.82)):
            line.points[i].co=(x,h-mid,-1,1)
        d.materials.append(m)
        marker=bpy.data.objects.new(name,d)
        sc.collection.objects.link(marker)
        marker.parent=sc.camera
        marker.visible_shadow=False
        marker.hide_set(True)
        for i,text in enumerate((name,f'{h:.2f} m')):
            d=bpy.data.curves.new(name,'FONT')
            d.size=.16
            d.body=text
            d.materials.append(mat)
            tag=bpy.data.objects.new(name,d)
            sc.collection.objects.link(tag)
            tag.parent=sc.camera
            tag.location=(1.91,h-mid+.035-i*.19,-.9)
            tag.visible_shadow=False
            tag.hide_set(True)
    paths={o.name:o['external_total_m'] for o in building.objects if
           o.name.startswith('F-FM-') and 'external_total_m' in o}
    assert len(paths)==18
    (out/'comparison.json').write_text(json.dumps(dict(surface_m=surface,core_base_m=core,
        difference_m=surface-core,external_runs_m=paths,mean_m=sum(paths.values())/len(paths)),indent=2))
    return sc
