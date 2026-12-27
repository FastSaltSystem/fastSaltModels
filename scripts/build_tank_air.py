"""Inspect the curved storage tanks with illustrative vertical air tubes and dampers."""
import bpy, bmesh, json, math, sys
from pathlib import Path
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
tall='--tall' in sys.argv
narrow=tall or '--narrow' in sys.argv
compact=narrow or '--compact' in sys.argv
OUT=ROOT/('outputs/tall-tanks' if tall else 'outputs/narrow-tanks' if narrow else 'outputs/compact-tanks' if compact else 'outputs/tank-air')
OUT.mkdir(exist_ok=True)
study=json.loads((ROOT/'outputs/vessel-storage/study.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/fuel-pairs/WISTR-fuel-pairs.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['04   Building | gas connections']
active.scene=building
bpy.context.view_layer.update()
objects=[o for o in building.objects if o.type=='MESH']
def pts(o):
    return (o.matrix_world@v.co for v in o.data.vertices)
def rvec(deg):
    a=math.radians(deg)
    return V((math.cos(a),math.sin(a),0))
Z=V((0,0,1))
bbox={}
trees={}
def box(o):
    if o not in bbox:
        bbox[o]=[(min(x),max(x)) for x in zip(*(o.matrix_world@V(p) for p in o.bound_box))]
    return bbox[o]
def overlaps(a,b):
    if any(x1<=y0+.0001 or y1<=x0+.0001 for (x0,x1),(y0,y1) in zip(box(a),box(b))):
        return False
    for ob in (a,b):
        if ob not in trees:
            trees[ob]=BVHTree.FromPolygons(list(pts(ob)),[p.vertices[:] for p in ob.data.polygons])
    return bool(trees[a].overlap(trees[b]))
def finish(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    if bpy.app.version < (5,0,0): m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=.23
    return m



# Only the visual study uses these allowances, in metres. The tube count
# illustrates each bay and is unrelated to the old capacity worksheet.
bottom,top=study['bottom_m'],study['top_m']
r_in,r_out=study['tank_inner_m']+.055,study['tank_outer_m']-.055
port_radius=.076
tube_r=.075
shaft_z=bottom-.085
baffle_z=box(building.objects['reactor.baffle.floor_sheet'])[2][1]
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
            bore=at(LANE if tall else 3.87+.065*k,mid,top-.20-.15*k)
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
    sys.path.insert(0,str(ROOT/'scripts'))
    from compact_tanks import resize
    if tall:
        sys.path.insert(0,str(ROOT/'src'))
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
hits=[]
for o in new:
    for other in objects:
        if other.name in (o['tank']+'.floor',o['tank']+'.lid'): continue
        if o['air_part']=='B4C' and other.name==o['tank']+'.partition'+o.name.split('.')[-2]:
            continue
        if overlaps(o,other):
            hits.append([o.name,other.name])
if compact:
    # Check only the newly extended lengths below the previous lid.
    for tk in groups:
        for key in ('pressure','surge','offgas','heated_bundle','FA.cladding'):
            obj=building.objects[tk+'.'+key]
            for other in objects:
                if box(other)[2][0]>=(-3.69 if tall else study['top_m']) or box(other)[2][1]<=top+.001:
                    continue
                if other.name.startswith((tk+'.','F-FM-','G-FM-C')): continue
                if overlaps(obj,other): hits.append([obj.name,other.name])
if narrow:
    for o in tubes:
        for panel in new:
            if panel['air_part']=='B4C' and overlaps(o,panel): hits.append([o.name,panel.name])
    assert sum(o['air_part']=='B4C' for o in new)==24
if tall:
    paths=[o for o in objects if o.name.startswith(('F-FM-','G-FM-C')) and o.name.endswith(('.drop','.stub'))]
    assert len(paths)==36
    for idx,obj in enumerate(paths):
        for other in paths[:idx]:
            if overlaps(obj,other): hits.append([obj.name,other.name])
        for other in objects:
            if ('.partition' in other.name or other.name.startswith(('reactor.hot_outlet_', 'reactor.cold_inlet_', 'reactor.vessel.')) or other.name.endswith(('.outer','.back','.band3','.gas_rack','.FA.cladding','.lid'))) and overlaps(obj,other):
                hits.append([obj.name,other.name])
print('CONTACTS',len(hits),flush=True)
for item in hits:print(*item)
print('Clearance',min(box(o)[2][0] for o in new)-baffle_z,flush=True)

gap=min(box(o)[2][0] for o in new)-baffle_z
assert gap>0 and not hits and len(tubes)==72
assert sum(o.name.endswith('.air.butterfly') for o in new)==6
for name in groups:
    for component in ('butterfly','spindle'):
        assert not overlaps(building.objects[name+'.air.'+component],building.objects[name+'.air.pan'])
# The disc stays within a sphere about the spindle through its full rotation.
envelope=math.hypot(port_radius-.003,.006/2)
sweep_gap=shaft_z-envelope-baffle_z
assert sweep_gap>0 and shaft_z+envelope<bottom
assert envelope<port_radius*math.cos(math.pi/64)
(OUT/'fit.json').write_text(json.dumps(dict(layout=layout,tanks=records,mesh_contacts=hits,
    displayed_clearance_to_floor_m=gap,disc_sweep_floor_gap_m=sweep_gap,
    scope='Illustrative geometry. Bare disc sweep bound against floor, tank base and inlet bore only.'),indent=2)+'\n')
def review(name,objects):
    s=bpy.data.scenes.new(name)
    for o in objects:
        s.collection.objects.link(o)
    return s
def setup(sc,file,at,direction,width,head,sub,foot):
    bpy.context.window.scene = sc
    cam = bpy.data.objects.new("Camera "+file,bpy.data.cameras.new(file))
    sc.collection.objects.link(cam)
    cam.location = V(at)+V(direction).normalized()*max(width*1.55,10)
    cam.rotation_euler = (-V(direction)).to_track_quat("-Z","Y").to_euler()
    cam.data.type, cam.data.ortho_scale = "ORTHO",width
    cam.data.clip_end=250
    sc.camera = cam
    sc.world = bpy.data.worlds.new("Studio "+file)
    if bpy.app.version < (5,0,0): sc.world.use_nodes=True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.845,.89,.93,1)
    bg.inputs[1].default_value = 1
    for offset,power in [((.45,.6,.85),2.35),((-.55,-.26,.75),1.7)]:
        light = bpy.data.lights.new("Softbox","AREA")
        w = max(width,12)
        light.energy,light.size = power*w*w,.6*w
        lamp = bpy.data.objects.new("Studio "+file,light)
        sc.collection.objects.link(lamp)
        lamp.location = V(at)+V(offset)*w
        lamp.rotation_euler = (-V(offset)).to_track_quat("-Z","Y").to_euler()
    sc.render.engine="CYCLES"
    sc.cycles.samples = 9
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"
    for j,(text,y,size) in enumerate(((head,.357,.028),(sub,.319,.017),(foot,-.358,.016))):
        d=bpy.data.curves.new(text,"FONT")
        if file=='r1-profile':
            if j==0: text='Tank 01     /     R1 and R2'
            if j==1: text='Fuel tube in side elevation'
            if j==2: text='The bend rises to the bundle.'
        d.body,d.align_y,d.size=text,"CENTER",size*width
        m=bpy.data.materials.new("Caption")
        if bpy.app.version < (5,0,0): m.use_nodes=True
        shade=m.node_tree.nodes.new("ShaderNodeEmission")
        shade.inputs[0].default_value=(1,1,1,1) if file=="damper" else (.015,.048,.089,1)
        m.node_tree.links.new(shade.outputs[0],m.node_tree.nodes["Material Output"].inputs[0])
        d.materials.append(m)
        o=bpy.data.objects.new("Caption "+file+str(j),d)
        sc.collection.objects.link(o)
        o.parent=cam
        o.location=((-.21 if file=='radial' else -.457)*width,y*width,-.5)
        if file=='r1-profile':
            o.location.x=(-.10 if j==2 else -.46)*width
        if file=='radial' and j==2: o.hide_render=True
        o.hide_set(True)
        o.visible_shadow=False
    return sc



u=rvec(81)
side=Z.cross(u)
focus=(3.66 if tall else 3.99 if narrow else 4.15)*u+Z*((bottom+top)/2)
one=[o for o in new if o['tank']=='TK-FM-01']
shells=[o for o in objects if o.name.startswith('TK-FM-') and
    o.name.split('.')[1].startswith(('floor','outer','back','lid','partition','band','edge'))]
single=[o for o in shells if o.name.startswith('TK-FM-01.')]
drops=[o for o in objects if o.get('sector')==1 and o.name.startswith('F-FM-')
       and o.name.endswith(('.end','.drop','.port'))]
interior=[o for o in single if o.name.split('.')[1].startswith(('floor','back','lid','partition'))]
base=[o for o in one if o['air_part'] not in ('tube','rim','B4C')]
if compact:
    interior=[o for o in interior if not o.name.endswith('.lid')]
cutaway=review('16   Tank air | cutaway',interior+one+drops)
under=review('17   Tank air | underside',base+[building.objects['TK-FM-01.floor']])
detail=review('18   Tank air | butterfly',base)
array=review('19   Tank air | all six',shells+new)
views=[
    setup(cutaway,'cutaway',focus,u+side*(-.19 if narrow else .06)+Z*(.38 if tall else .96 if compact else .42),7.65 if tall else 4.6 if narrow else 4.85 if compact else 8.70,
        'Maintenance tank 01   /   Cutaway','Boron carbide plates in red on both sides of each divider. Cooling tubes in blue.' if narrow else 'The partitions allow for four blue air tubes in each compartment.' if compact else 'Four blue air tubes pass through each of the three fuel compartments.',
        'Volumes exclude walls, cooling tubes and plates. Small fittings are omitted.' if narrow else 'Volumes exclude walls and cooling tubes. Small internal fittings are omitted.' if compact else 'The shallow chamber below the tank supplies all twelve tubes.'),
    setup(under,'underside',(3.63 if tall else 4.04)*u+Z*(bottom-.055),u*.72-Z,4.75,
        'Air inlet   /   View from below','One butterfly valve per tank feeds a common air chamber.',
        'The spindle runs toward the outer edge of the tank.'),
    setup(detail,'damper',(valve_radius+.033)*u+shaft_z*Z,u*.53-side*.41-Z,.54,
        'Butterfly valve   /   Detail','The disc is shown partly open.',
        'The valve sits below the chamber. The baffle floor is hidden.'),
    setup(array,'six-tanks',Z*(top+bottom)/2,(.34,-1,1.68),19.8,
        'Six maintenance tanks   /   View from above','Each tank has twelve air tubes and one inlet valve.',
        'The vessel and surrounding well are hidden to show the tank arrangement.')]
if compact:
    if narrow:
        # Show the new envelope in place with the two forward shells opened.
        body=[o for o in objects if o.name.startswith('reactor.vessel.') or
              (o.name.startswith('TK-FM-') and '.mount' in o.name)]
        opened=[o for o in shells if not (o.name.startswith(('TK-FM-01.','TK-FM-02.')) and
                o.name.split('.')[1].startswith(('outer','edge','band','lid')))]
        service=[o for o in objects if o.name.startswith('F-FM-') and o.name.endswith(('.drop','.end','.port'))]
        if tall:
            service=[o for o in objects if o.name.startswith(('F-FM-','G-FM-C','reactor.sector_plug_','reactor.cap_')) and 'support_frame' not in o.name]
        installed=review('20   Vessel | maintenance tanks',body+opened+service+new)
        views.append(setup(installed,'vessel',Z*(-5.35),(.04,1,.30 if tall else .42),16.5,
            'Vessel-mounted maintenance tanks','The two forward tanks are open to show the partitions and cooling tubes.',
            'Tall tank comparison     /     Well and insulation hidden.' if tall else 'Tank height 1.30 m     /     Radial width 1.21 m     /     The well and external lines are hidden.'))
        # Separate face view for inspecting the plates and transfer-line openings.
        mid=math.radians(59+layout['bays'][1]['start_deg']-.2)
        r=V((math.cos(mid),math.sin(mid),0))
        stack=[o for o in one if '.B4C.1.' in o.name]+[building.objects['TK-FM-01.partition1']]
        inspect=review('21   Divider | boron carbide',stack)
        views.append(setup(inspect,'divider',r*(3.66 if tall else 4.015)+Z*((bottom+top)/2),r*.58+Z.cross(r)+Z*.26,6.85 if tall else 2.48,
            'Tank 01   /   First separator','The steel divider has a red boron carbide plate on each face.',
            'The radial connections leave the divider intact.' if tall else 'The two holes show where transfer lines cross the divider. Plate thickness is illustrative.'))
    if tall:
        # Keep connections visible as individual tubes in the two inspection scenes.
        fuel=[o for o in objects if o.name.startswith(('F-FM-','G-FM-C')) and o.get('sector')==1]
        for ob in objects:
            if ob.name.startswith('G-FM-C'):
                ob.data.materials.clear()
                ob.data.materials.append(mats['shaft'])
        detail=review('22   Tank 01 | radial outlets',single+one+fuel)
        views.append(setup(detail,'radial',rvec(81)*3.98+Z*(top-.09),(-.03,1,.68),4.37,
            'Tank 01   /   External connections','Three fuel lines in orange. Gas lines in silver.',
            'The outer jacket is hidden to show the individual lines.'))
        risers=review('23   Tank 01 | vessel connections',single+one+fuel+
            [o for o in objects if o.name.startswith(('reactor.sector_plug_1.','reactor.cap_1.')) and 'support_frame' not in o.name and 'core_side_attachment' not in o.name])
        views.append(setup(risers,'risers',rvec(81)*3.4-Z*4.58,(-.22,1,.25),12.6,
            'Tank 01   /   Full height','Three pairs rise together to the sector plug. The lines stay separate.',
            'The vessel wall and insulation are hidden.'))
        profile=review('25   R1-R2 | side elevation',
            [building.objects[n] for n in ('F-FM-01.drop','F-FM-01.port','F-FM-01')])
        profile_center=4.22*rvec(64)+Z*(top-.18)
        views.append(setup(profile,'r1-profile',profile_center,rvec(-26),1.39,
            'R1/R2   /   Side elevation','',
            ''))
        from tall_tanks import compare
        views.append(compare(building,layout,setup,review,single,one,OUT))
    active.scene=cutaway
    # Match in-view labels to angular centers in the open tank.
    for i,bay in enumerate(layout['bays']):
        lab=bpy.data.curves.new(bay['pair'],'FONT')
        lab.body=bay['pair'] if tall else f"{bay['pair']}   {bay['after_tubes_m3']*1000:,.0f} L"
        lab.size=.104 if tall else .090
        lab.align_x,lab.align_y='CENTER','CENTER'
        lab.materials.append(next(o for o in cutaway.objects if o.type=='FONT').data.materials[0])
        tag=bpy.data.objects.new('Compartment '+bay['pair'],lab)
        cutaway.collection.objects.link(tag)
        tag.parent=cutaway.camera
        x=-(4.0 if narrow else 4.3)*math.sin(math.radians(22-(bay['start_deg']+bay['end_deg'])/2))
        tag.location=(x,-2.37 if tall else -1.24 if narrow else -1.16,-.50)
        tag.visible_shadow=False
        tag.hide_set(True)
    for ob in bpy.data.scenes['13   Fuel pair | tank 01'].objects:
        if ob.name.startswith("F-FM-01."):
            if narrow:
                ob.data=building.objects['F-FM-01'].data.copy()
                continue
            for v in ob.data.vertices:
                if abs(v.co.z-study['top_m'])<.001:
                    v.co.z=top
    bpy.data.scenes['13   Fuel pair | tank 01'].camera.data.ortho_scale=8.5
    bpy.data.scenes['13   Fuel pair | tank 01'].camera.location.z-=.3 if tall else 1.8
if tall:
    cutaway=detail
    focus=rvec(81)*3.98+Z*(top-.09)
active.scene=cutaway
for sc in bpy.data.scenes:
    sc.render.filepath=str(OUT/Path(sc.render.filepath).name)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=cutaway.camera
            sp.region_3d.view_location=focus
            sp.region_3d.view_rotation=cutaway.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=6
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('WISTR-tall-tanks.blend' if tall else 'WISTR-narrow-tanks.blend' if narrow else 'WISTR-compact-tanks.blend' if compact else 'WISTR-tank-air.blend')),compress=True)
for sc in views:
    if '--build-only' in sys.argv: break
    if '--views' in sys.argv and Path(sc.render.filepath).stem not in sys.argv: continue
    bpy.ops.render.render(scene=sc.name,write_still=True)
