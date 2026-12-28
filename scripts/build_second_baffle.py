"""Second well baffle and lower fresh-air inlet. Run after build_compact_well.py."""
from pathlib import Path
import math, sys, json
import bpy, bmesh
from mathutils import Matrix, Vector as V

ROOT=Path(__file__).resolve().parents[1]
wide='--wide' in sys.argv
OUT=ROOT/'outputs'/('wide-turn' if wide else 'second-baffle')
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/compact-well/WISTR-compact-well.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['04   Building | gas connections']
active.scene=building
bpy.context.view_layer.update()
objects=building.objects
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))
def axis(angle):
    return Matrix.Rotation(math.radians(angle),3,'Z')@X

def review(name,objects):
    s=bpy.data.scenes.new(name)
    for o in objects:
        s.collection.objects.link(o)
    return s
def setup(sc,file,at,direction,width):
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
    sc.cycles.samples = 4 if '--draft' in sys.argv else 12
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=50 if '--draft' in sys.argv else 100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"

    return sc

def ink(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    if bpy.app.version<(5,0,0): m.use_nodes=True
    e=m.node_tree.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value=m.diffuse_color
    m.node_tree.links.new(e.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])
    return m

navy=ink('Ink',(.013,.042,.085))
muted=ink('Caption',(.051,.126,.189))
blue=ink('Supply',(.014,.37,1.0))
hot=ink('Return',(1,.25,.028))
edge=ink('Baffle section',(.012,.25,.27))
white=ink('White',(.97,.99,1))
def add(sc,d,m,name):
    d.materials.append(m)
    ob=bpy.data.objects.new(name,d)
    sc.collection.objects.link(ob)
    ob.visible_shadow=False
    return ob

def text(sc,x,y,s,size,m=navy,align='CENTER'):
    d=bpy.data.curves.new(s,'FONT')
    d.body,d.size,d.align_x,d.align_y=s,size,align,'CENTER'
    ob=add(sc,d,m,'Caption '+s)
    ob.parent=sc.camera
    ob.location=(x,y,-.55)
    ob.hide_set(True)
    return ob

def clipped(o,planes,matrix=None,mat=None):
    mesh=o.data.copy()
    mesh.transform((matrix or Matrix.Identity(4))@o.matrix_world)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    for n,limit in planes:
        res=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=n*limit,plane_no=n,clear_outer=True,dist=1e-6)
        rim=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        if rim:
            bmesh.ops.triangle_fill(bm,edges=rim,normal=n,use_beauty=True)
    if not bm.faces:
        bm.free()
        bpy.data.meshes.remove(mesh)
        return None
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if mat:
        mesh.materials.clear()
        mesh.materials.append(mat)
        for p in mesh.polygons:p.material_index=0
    return bpy.data.objects.new('View '+o.name,mesh)


from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(ROOT/'scripts'))
from contoured_baffle import boolean

wall=objects['reactor.well.wall']
floor=objects['reactor.well.floor']
steel=objects['reactor.baffle.vertical_sheet']
lid=objects['reactor.air_annulus_lid.closure']
cold=objects['reactor.cold_air_manifold.sealed_sleeve']

# Keep the separate base file for previous study scenes. New views use the installation.
base=bpy.data.scenes['37   Rim | overview']
context=[o for o in base.objects if o.type=='MESH' and not o.name.startswith('View connections.air.reactor.fresh')]
for sc in list(bpy.data.scenes):
    if sc!=building and sc!=base:
        bpy.data.scenes.remove(sc)
if wide:
    import well_passages as passages
    changes=passages.revise(building)
floor_z=passages.FLOOR if wide else -8.8
ri,ro=5.1,5.5
inlet_z=-7.60
inner,outer=4.730,4.742
top=-2.35
duct=objects['connections.air.reactor.fresh']
disc=objects['connections.air.reactor.fresh_disconnect']
box=objects['reactor.cold_air_manifold.plenum']
fittings=[cold,box,disc,objects['reactor.air_ducts.cold_stub'],objects['reactor.air_ducts.cold_stub_flange']]
for ob in fittings:
    ob.data=ob.data.copy()
    ob.data.transform(Matrix.Translation(Z*(inlet_z+2.77)))
    ob.data.update()
# Retain the header endpoint and nominal bore of the old air run.
u=axis(255)
t=Z.cross(u)
ends=[sum((v.co for v in vs),V())/10 for vs in (duct.data.vertices[:10],duct.data.vertices[-10:])]
x0,x1=[p.dot(u) for p in ends]
assert abs(ends[1].z-inlet_z)<.0001 and abs(x0-7.2536)<.0001
N=64
mesh=bpy.data.meshes.new('Fresh air | horizontal run')
mesh.from_pydata([x*u+inlet_z*Z+axis(360*i/N).x*t+axis(360*i/N).y*Z for x in (x0,x1) for i in range(N)],
    [],[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)])
mesh.materials.append(duct.data.materials[0])
mesh.update()
duct.data=mesh
# Carry the existing header cutout through the full depth of the curved inlet face.
header=objects['site.fresh_air.inner.180']
bm=bmesh.new()
bmesh.ops.create_cone(bm,cap_ends=True,segments=96,radius1=1.006,radius2=1.006,depth=1.7,
    matrix=Matrix.Translation(u*17.65+Z*inlet_z)@u.to_track_quat('Z','Y').to_matrix().to_4x4())
boolean(building,header,bm)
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
routes=json.loads((ROOT/'outputs/fuel-pairs/routes.json').read_text())['pairs']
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
def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def contacts(subjects):
    checks=[(o,tree(o)) for o in subjects]
    hits=[]
    for o in objects:
        if o.type!='MESH' or not o.data.vertices:continue
        corners=[o.matrix_world@V(p) for p in o.bound_box]
        if any(min(v[i] for v in corners)>hi or max(v[i] for v in corners)<lo for i,(lo,hi) in
               enumerate([(-19.5,19.5),(-19.5,19.5),(-9.11,-1.89)])):continue
        other=tree(o)
        for obj,tr in checks:
            if obj!=o and tr.overlap(other): hits.append((obj.name,o.name))
    return hits
def watertight(ob):
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    ok=all(e.is_manifold for e in bm.edges)
    bm.free()
    return ok

# Cut around the existing jacket outlines at both faces of the new sheet.
slots=[]
for ob in objects:
    if not ob.name.startswith('TK-FM-') or not ob.name.endswith(('.heated_bundle','.FA.cladding','.FR.cladding','.offgas','.surge','.pressure')):continue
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
    if ob.name.endswith('.surge'):
        region.append(max(region,key=lambda p:p.z).copy())
        region[-1].z=top+.05
    u=sum(region,V()).xy.normalized().to_3d()
    t=Z.cross(u)
    span=[p.dot(t) for p in region]
    zz=[p.z for p in region]
    bm=bmesh.new()
    center=inner*u+(min(span)+max(span))*.5*t+(min(zz)+max(zz))*.5*Z
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(center)@
        Matrix.Rotation(math.atan2(u.y,u.x),4,'Z')@
        Matrix.Diagonal((.52,max(span)-min(span)+.024,max(zz)-min(zz)+.024,1)))
    boolean(building,sheet,bm)
    slots.append(ob.name)
bpy.context.view_layer.update()
hits=contacts([sheet,wall,duct]+fittings)
expected=[{wall.name,floor.name},{wall.name,lid.name},{sheet.name,floor.name}]
inlet_parts={ob.name for ob in fittings+[duct]}
unexpected=[(x,y) for x,y in hits if {x,y} not in expected and not {x,y}<=inlet_parts]
u=axis(255)
assert wall.ray_cast(4.95*u-2.77*Z,u,distance=.75)[0]
assert sheet.ray_cast(5.02*u+Z*inlet_z,-u,distance=.42)[0]
for ob in [wall,header]+fittings+[duct]:
    assert not ob.ray_cast(5.01*u+Z*inlet_z,u,distance=13.05)[0],ob.name
for a in range(360):
    assert not sheet.ray_cast(axis(a)*4.45-2.10*Z,axis(a),distance=.54)[0]

bad=[o.name for o in [wall,sheet] if not watertight(o)]
report=dict(outer_baffle_radii_m=[inner,outer],top_gap_m=round(-1.948-top,3),inlet_center_z_m=inlet_z,
    wall_openings_checked=len(ports),service_cutouts=slots,contacts=hits,unexpected=unexpected,nonmanifold=bad)
if wide:
    report['bottom_turn']=passages.check(building,changes,tree,watertight)
print(report,flush=True)
assert not bad and not unexpected
(OUT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
def captions(sc,title,sub,foot):
    w=sc.camera.data.ortho_scale
    for y,txt,sz,c in ((.354,title,.030,navy),(.316,sub,.0165,muted),(-.355,foot,.0158,muted)):
        text(sc,-.46*w,y*w,txt,sz*w,c,'LEFT')


def tanks_at(z):
    tanks=[o for o in objects if o.type=='MESH' and o.name.startswith('TK-FM-')
           and o.name.split('.')[1].startswith(('mount','air','floor','lid','edge','back','outer','band','partition'))]
    return [o for o in tanks if min((o.matrix_world@v.co).z for v in o.data.vertices)<z]
def crop_all(obs,planes):
    return [part for o in obs if (part:=clipped(o,planes))]
shell=objects['reactor.vessel.wall']
under=[o for o in objects if o.name.startswith(('reactor.vessel.bottom_plate','reactor.vessel_support_',
       'reactor.vessel_absorber_support_','reactor.baffle.floor_sheet')) and o.type=='MESH']
def stroke(sc,name,ps,m,r=.02):
    d=bpy.data.curves.new(name,'CURVE')
    d.dimensions='3D'
    d.bevel_depth=r
    d.bevel_resolution=2
    d.use_fill_caps=True
    spl=d.splines.new('POLY')
    spl.points.add(len(ps)-1)
    for q,p in zip(spl.points,ps):
        q.co=(*p,1)
    return add(sc,d,m,name)

def arrow(sc,points,m,r=.022,head=.17):
    pts=[V(p) for p in points]
    vec=(pts[-1]-pts[-2]).normalized()
    root=pts[-1]-vec*head
    stroke(sc,'Air path',pts[:-1]+[root],m,r)
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=r*2.7,radius2=0,depth=head,
        matrix=Matrix.Translation((root+pts[-1])/2)@vec.to_track_quat('Z','Y').to_matrix().to_4x4())
    d=bpy.data.meshes.new('Direction')
    bm.to_mesh(d)
    bm.free()
    add(sc,d,m,'Direction')


# New scenes use only the updated geometry. Remove the old cropped duct examples.
short=clipped(duct,[(u,10.55)])
# Remove the section cap on this review-only excerpt of the open air duct.
bm=bmesh.new()
bm.from_mesh(short.data)
bmesh.ops.delete(bm,geom=[p for p in bm.faces if all(v.co.dot(u)>10.549 for v in p.verts)],context='FACES_ONLY')
bm.to_mesh(short.data)
bm.free()
short.data.update()
context.extend([short,disc])
front=axis(192)
show=[o for o in context if o not in (wall,lid,steel)
      and (not o.name.startswith(('reactor.hot_outlet_','reactor.cold_inlet_','View connections.loop_'))
           or sum(v.co.dot(front) for v in o.data.vertices)<0)]
show+=tanks_at(-2)+under
show+=[clipped(wall,[(front,-.18)]),clipped(sheet,[(front,3.40)]),
       clipped(steel,[(front,3.76)]),clipped(lid,[(front,-.18)])]
view=setup(review('45   Air | second baffle',list(dict.fromkeys(show))),'cutaway',
    (0,-1.45,-4.6),front+.36*Z,19.9)
outside=setup(review('46   Air | floor inlet',context+[sheet]),'outside',
    (0,-1.6,-4.70),axis(203)+Z*.26,20.3)
# Upper annulus exposed to show where the two passages communicate.
z=-6.05
parts=[floor]+under+crop_all([wall,steel,shell,sheet]+tanks_at(z),[(Z,z)])
plan=setup(review('47   Air | plan',parts),'plan',(0,0,z),Z,18.7)
plan.camera.rotation_euler=(0,0,0)
# Emphasize sheet edges on the horizontal section.
stroke(plan,'Outer baffle edge',[axis(i)*4.736+Z*(z+.016) for i in range(361)],blue,.030)
def label(x,y,txt,m=navy,size=.305):
    text(plan,x,y,txt,size,m)
label(0,6.42,'Three air passages around the vessel',navy,.505)
label(0,-6.42,'The blue sheet separates the outer upflow from the downward flow between the two baffles.',muted,.29)
label(0,0,'Reactor vessel',white,.41)
for deg,r,y,title,sub in [(149,4.91,3.55,'Up','Along concrete'),(160,4.49,.80,'Down','Between baffles'),(198,4.02,-2.13,'Up','Past the tanks')]:
    p=axis(deg)*r
    ob=stroke(plan,'Leader',[(p.x,p.y,-.65),(-5.98,y,-.65),(-6.40,y,-.65)],navy,.018)
    ob.parent=plan.camera
    label(-7.49,y+.24,title,navy,.394)
    label(-7.49,y-.22,sub,muted,.26)
    dot=stroke(plan,'Point',[(p.x,p.y,-.58),(p.x+.01,p.y,-.58)],hot,.069)
    dot.parent=plan.camera
for r,y,txt in [(5.29,3.21,'Concrete wall'),(4.736,.57,'New baffle'),(4.16,-2.72,'Inner baffle')]:
    p=axis(21 if y>1 else 3 if y>0 else -35)*r
    ob=stroke(plan,'Leader',[(p.x,p.y,-.65),(5.94,y,-.65),(6.24,y,-.65)],navy,.018)
    ob.parent=plan.camera
    label(7.50,y,txt,navy,.33)
bpy.data.scenes.remove(base)
paper=ink('Air',(.826,.907,.957))
concrete=ink('Well section',(.41,.373,.31))
body=ink('Vessel section',(.095,.171,.24))
tank=ink('Tank section',(.115,.275,.316))
steelblue=ink('Outer steel',(.02,.28,.68))
# Two separate radial cuts through the actual inlet and outlet and adjacent bores.
# The tank inlet manifold and tube axes differ in azimuth.
sc=setup(review('48   Air | flow section',[]),'path',(0,0,-5.42),(0,-1,0),17.4)
for sign,angle,tk,kind in [(-1,255.18161,'TK-FM-04.','cold'),(1,135.18161,'TK-FM-02.','hot')]:
    rot=Matrix.Rotation(math.radians((180 if sign<0 else 0)-angle),4,'Z')
    for o in objects:
        n=o.name
        if o==sheet:m=steelblue
        elif n.startswith('Rim collector'):m=hot
        elif n.startswith(('reactor.baffle.','reactor.air_annulus_lid.')):m=edge
        elif n.startswith('reactor.well.'):m=concrete
        elif n.startswith(('reactor.vessel.', 'reactor.air_ducts.'+kind+'_stub','reactor.'+kind+'_air_manifold.')):m=body
        elif n.startswith(tk) and n.split('.')[1] in ('back','floor','outer','lid','air'):m=tank
        else:continue
        if o.type!='MESH':continue
        part=clipped(o,[(-X*sign,0),(-Y,0),(Y,.038)],rot,m)
        if part:sc.collection.objects.link(part)
    # Show the bottom takeoff at its actual radius, projected to the cut.
    for suffix in ('air.inlet','air.flange'):
        o=objects[tk+suffix]
        center=sum((v.co for v in o.data.vertices),V())/len(o.data.vertices)
        mtx=Matrix.Rotation((math.pi if sign<0 else 0)-math.atan2(center.y,center.x),4,'Z')
        sc.collection.objects.link(clipped(o,[(-Y,0),(Y,.038)],mtx,tank))

def grid(ps,y=-.15):
    return [(x,y,z) for x,z in ps]
def path(ps,m,r=.02,h=.135):
    if wide:
        # Match the arrow heights to the new passage centerlines.
        ps=[(x,z-.139*max(0,min(1,(-8.4-z)/.29))) for x,z in ps]
    arrow(sc,grid(ps),m,r,h)
def guide(ps,m=muted,r=.011):
    stroke(sc,'Leader',grid(ps,-.32),m,r)
def fill_section(x0,x1,z0,z1,mat):
    d=bpy.data.meshes.new('Section tone')
    d.from_pydata(grid([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],.09),[],[(0,1,2,3)])
    add(sc,d,mat,'Section tone')
# Diagram-only edge emphasis and light fills for the voids in the cutaway.
inside=ink('Vessel interior',(.66,.77,.83))
salt=ink('Tank section tone',(.095,.29,.35))
fill_section(-3.2,3.2,-8.32,-3.62,inside)
fill_section(-3.83,3.83,-3.62,-2.02,inside)
turn_r,mid_z=(passages.RADIUS,passages.LOWER+.006) if wide else (.65,-8.574)
for side in (-1,1):
    for a,b in [(3.44,3.528),(3.676,3.72),(3.868,3.88)]:
        fill_section(a*side,b*side,-8.36,-4.402,salt)
    guide([(side*turn_r,mid_z),(side*4.164,mid_z),(side*4.164,-4.35),(side*4.158,-3.70),(side*4.158,-3.42 if side==1 else -1.95)],edge,.022)
    if side==1:
        guide([(4.158,-2.12),(4.158,-1.95)],edge,.022)

    guide([(side*4.152,-1.944),(side*5.10,-1.944)],edge,.018)
    guide([(side*4.736,floor_z),(side*4.736,-3.43 if side==1 else top)],steelblue,.024)
    if side==1:guide([(4.736,-2.115),(4.736,top)],steelblue,.024)
    for z1 in (-.533,.533):
        guide([(side*(4.158 if side==1 else 5.10),z1+(-2.77 if side==1 else inlet_z)),
               (side*6.18,z1+(-2.77 if side==1 else inlet_z))],body,.015)
def caption(x,z,s,size=.242,m=navy,align='CENTER'):
    text(sc,x,z+5.42,s,size,m,align)
caption(-7.97,.77,'Larger passages beneath the vessel' if wide else 'Low inlet and second baffle',.53,navy,'LEFT')
caption(-7.97,.22,'The inlet and exhaust are 120° apart. This view brings both cuts into one plane.',.29,muted,'LEFT')
caption(6.76,-1.14,'Hot air out',.34)
caption(-6.94,-5.98,'Fresh air in',.335)
caption(0,-2.85,'Hot plenum',.32)
caption(0,-4.36,'Reactor vessel',.38)
caption(-6.88,-2.43,'Over the top',.29)
guide([(-6.70,-2.65),(-6.38,-2.65),(-4.80,-2.19)])
caption(-6.99,-4.16,'New baffle',.28,steelblue)
guide([(-6.14,-4.18),(-4.74,-4.18)],steelblue)
caption(6.90,-5.44,'Inner baffle',.29,edge)
guide([(6.12,-5.44),(4.16,-5.44)],edge)
caption(0,-5.55,'Air rises along three paths',.292)
for z1,name,end in [(-6.07,'Between vessel and tank',3.336),(-6.62,'Through the tank air tubes',3.602),(-7.17,'Between tank and baffle',4.02)]:
    caption(-1.97,z1,name,.242,navy,'LEFT')
    guide([(1.19,z1),(end,z1)],muted,.009)
    stroke(sc,'Endpoint',grid([(end,z1-.02),(end,z1+.02)],-.40),hot,.043)
path([(-7.98,-7.60),(-5.25,-7.60),(-5.02,-7.55),(-4.91,-7.33),(-4.91,-6.22)],blue,.048,.23)
path([(-4.91,-5.90),(-4.91,-3.19)],blue,.044,.21)
path([(-4.91,-2.95),(-4.91,-2.31),(-4.85,-2.18),(-4.73,-2.12),(-4.57,-2.12),(-4.44,-2.24),(-4.44,-3.14)],blue,.041,.207)
path([(-4.44,-3.4),(-4.44,-5.96)],blue,.044,.22)
path([(-4.44,-6.21),(-4.44,-8.49),(-4.39,-8.63),(-4.26,-8.69),(-2.8,-8.69)],blue,.032,.2)
path([(-2.68,-8.69),(-.82,-8.69)],blue,.032,.20)
path([(4.44,-3.86),(4.44,-6.16)],blue,.044,.24)
path([(4.44,-6.41),(4.44,-8.55),(4.34,-8.69),(2.7,-8.69)],blue,.031,.19)
path([(2.59,-8.69),(.77,-8.69)],blue,.032,.20)
path([(.7,-8.69),(.24,-8.69),(.12,-8.65),(.12,-8.425)],blue,.025,.13)
path([(-.74,-8.69),(-.21,-8.69),(-.12,-8.65),(-.12,-8.425)],blue,.025,.13)
for side in (-1,1):
    def branch(ps,r=.018,h=.118):
        path([(x*side,z) for x,z in ps],hot,r,h)
    branch([(.13,-8.49),(1.44,-8.49)],.026,.15)
    branch([(1.52,-8.49),(3.08,-8.49)],.026,.15)
    branch([(3.13,-8.49),(3.31,-8.49),(3.338,-8.41),(3.338,-7.61)])
    branch([(3.21,-8.526),(3.56,-8.526),(3.655,-8.51),(3.655,-8.426),(3.602,-8.426),(3.602,-7.61)])
    branch([(3.52,-8.536),(3.97,-8.536),(4.036,-8.46),(4.036,-7.61)])
    for x in (3.338,3.602,4.036):
        branch([(x,-7.38),(x,-6.02)])
        branch([(x,-5.82),(x,-4.53)])
    branch([(3.338,-4.33),(3.338,-4.14),(3.4,-4.02),(3.57,-3.94),(3.97,-3.94)])
    branch([(3.602,-4.33),(3.602,-4.22),(3.79,-4.14),(3.97,-4.14)])
    branch([(4.036,-4.33),(4.036,-3.33)],.03,.185)
path([(4.036,-3.18),(4.036,-2.9),(4.19,-2.77),(7.93,-2.77)],hot,.056,.3)
path([(-4.036,-3.18),(-4.036,-2.14)],hot,.03,.18)
guide([(-.47,-8.61),(-.47,-9.36),(-1.39,-9.64)])
caption(-1.5,-9.7,'2.00 m center opening' if wide else '1.30 m center opening',.28,navy,'RIGHT')
guide([(2.17,mid_z),(2.17,-9.4),(2.55,-9.64)])
caption(2.68,-9.7,'Horizontal baffle',.28,navy,'LEFT')

caption(0,-10.55,'330 mm below the baffle    /    252 mm above the baffle' if wide else 'Air passes beneath the vessel and rises to the hot-air collector and exhaust.',.288)
caption(-7.97,-11.43,'Arrows show intended motion only. Supports and service lines are hidden. Tank inlets are projected.',.244,muted,'LEFT')
for scene in (plan,sc):
    active.scene=scene
    for ob in scene.objects:
        if ob.parent==scene.camera:ob.hide_set(False)
# A single vertical slice through the actual supply connection.
u=axis(255)
cutnormal=Z.cross(u)
section_objs=crop_all([wall,floor,sheet,steel,lid,shell,short,*fittings,objects['reactor.baffle.floor_sheet'],
    objects['reactor.vessel.bottom_plate']]+tanks_at(-3),
    [(cutnormal,0),(-cutnormal,1.2),(-u,-3.02),(u,8.35)])
inlet_view=setup(review('49   Air | inlet section',section_objs),'inlet',u*5.37-Z*5.43,
    cutnormal+u*.19+Z*.09,11.8)
captions(inlet_view,'Section through the lower inlet',
    'The blue baffle rises from the well floor and stops below the lid.',
    'The opening over the blue sheet connects the outer passage to the downflow between the two sheets.')
for ob in inlet_view.objects:
    if ob.parent==inlet_view.camera:ob.hide_set(False)
views=[view,sc,plan,outside,inlet_view]
if wide:
    views=passages.detail_views(objects,changes,review,setup,clipped,text,arrow,stroke,navy,muted,blue,hot,edge)+views
    view=views[0]
active.scene=view
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type='SOLID','MATERIAL'
            if wide:
                sp.shading.background_type='VIEWPORT'
                sp.shading.background_color=(.83,.89,.95)
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=view.camera
            sp.region_3d.view_location=V((0,0,-8.62)) if wide else V((0,-1.45,-4.6))
            sp.region_3d.view_rotation=view.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=13
            sp.region_3d.view_camera_zoom=0 if wide else 6
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('WISTR-wide-turn.blend' if wide else 'WISTR-second-baffle.blend')),compress=True)
for v in views:
    if '--views' not in sys.argv or Path(v.render.filepath).stem in sys.argv[sys.argv.index('--views')+1:]:
        bpy.ops.render.render(scene=v.name,write_still=True)
