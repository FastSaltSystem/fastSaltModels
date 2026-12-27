"""Air route illustrations. Read the installed plenum study and keep its meshes intact."""
from pathlib import Path
import math, sys, json
import bpy, bmesh
from mathutils import Matrix, Vector as V

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/vessel-air-path'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/plenum-baffle/WISTR-plenum-baffle.blend'),load_ui=False)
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

base=objects['reactor.baffle.floor_sheet']
steel=objects['reactor.baffle.vertical_sheet']
bottom=objects['reactor.vessel.bottom_plate']
well=objects['reactor.well.floor']
def extent(o):
    return [fn((o.matrix_world@v.co).z for v in o.data.vertices) for fn in (min,max)]
def check():
    lo,hi=extent(base)
    assert abs(extent(steel)[0]-lo)<1e-5
    radius=min(v.co.xy.length for v in base.data.vertices)
    assert abs(radius-.65)<.001
    for a in range(360):
        assert not base.ray_cast(axis(a)*.648-8.5*Z,-Z)[0]
    for a in range(8,360,30):
        for r in (.652,1.3,2.1,3.3):
            assert base.ray_cast(axis(a)*r-8.5*Z,-Z)[0]
    # Check that each actual port opens to its own side of the vertical sheet.
    for a in (135,255):
        u=axis(a)
        origin=7.8*u-2.77*Z
        assert not objects['reactor.well.wall'].ray_cast(origin,-u,distance=4)[0]
        assert steel.ray_cast(origin,-u,distance=4)[0]==(a==255)
    bores=[o for o in objects if o.name.startswith('TK-FM-') and '.air.bore.' in o.name and not o.name.endswith('.lip')]
    assert len(bores)==72
    for o in bores:
        p=sum((v.co for v in o.data.vertices),V())/len(o.data.vertices)
        p.z=-8.43
        for k in ('floor','lid'):
            assert not objects[o.name[:8]+'.'+k].ray_cast(p,Z)[0]
    result=dict(central_opening_diameter_m=round(radius*2,3),
        lower_gap_m=round(lo-extent(well)[1],3),upper_gap_m=round(extent(bottom)[0]-hi,3),
        tank_tube_axes_checked=len(bores),scope='Geometry samples only. Arrows indicate intended direction.')
    print(result,flush=True)
    (OUT/'geometry.json').write_text(json.dumps(result,indent=2)+'\n')
check()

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
paper=ink('Air',(.826,.907,.957))
concrete=ink('Well section',(.41,.373,.31))
body=ink('Vessel section',(.095,.171,.24))
tank=ink('Tank section',(.115,.275,.316))
def add(sc,d,m,name):
    d.materials.append(m)
    ob=bpy.data.objects.new(name,d)
    sc.collection.objects.link(ob)
    ob.visible_shadow=False
    return ob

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

# Two separate radial cuts through the actual inlet and outlet and adjacent bores.
# The tank inlet manifold and tube axes differ in azimuth.
sc=setup(review('34   Air path | unfolded section',[]),'path',(0,0,-5.42),(0,-1,0),17.4)
for sign,angle,tk,kind in [(-1,255.18161,'TK-FM-04.','cold'),(1,135.18161,'TK-FM-02.','hot')]:
    rot=Matrix.Rotation(math.radians((180 if sign<0 else 0)-angle),4,'Z')
    for o in objects:
        n=o.name
        if n.startswith(('reactor.baffle.','reactor.air_annulus_lid.')):m=edge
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
for side in (-1,1):
    for a,b in [(3.44,3.528),(3.676,3.72),(3.868,3.88)]:
        fill_section(a*side,b*side,-8.36,-4.402,salt)
    guide([(side*.65,-8.574),(side*4.164,-8.574),(side*4.164,-4.35),(side*4.158,-3.70),(side*4.158,-3.42 if side==1 else -1.95)],edge,.022)
    if side==1:
        guide([(4.158,-2.12),(4.158,-1.95)],edge,.022)
    guide([(side*4.022,-1.944),(side*5.632,-1.944)],edge,.019)
    for z in (-3.303,-2.237):
        guide([(side*(4.158 if side==1 else 5.632),z),(side*6.18,z)],body,.015)
def caption(x,z,s,size=.242,m=navy,align='CENTER'):
    text(sc,x,z+5.42,s,size,m,align)
caption(-7.97,.77,'Vessel cooling air path',.53,navy,'LEFT')
caption(-7.97,.22,'The inlet and outlet are 120° apart. Both radial sections are shown in one plane.',.278,muted,'LEFT')
caption(-6.76,-1.14,'Fresh air in',.34)
caption(6.76,-1.14,'Hot air out',.34)
caption(0,-2.83,'Hot plenum',.32)
caption(0,-4.38,'Reactor vessel',.38)
caption(6.94,-5.08,'Steel baffle',.254)
guide([(6.86,-5.32),(6.62,-5.55),(4.16,-5.55)],edge,.015)
caption(-7.04,-5.08,'Air descends',.245)
caption(-7.04,-5.42,'outside the steel',.245)
guide([(-6.59,-5.68),(-6.16,-5.89),(-5.1,-5.89)])
caption(0,-5.54,'Air rises along three paths',.292)
for z,name,end in [(-6.07,'Between vessel and tank',3.336),(-6.62,'Through the tank air tubes',3.602),(-7.17,'Between tank and baffle',4.02)]:
    caption(-1.97,z,name,.243,navy,'LEFT')
    guide([(1.19,z),(end,z)],muted,.009)
    stroke(sc,'Endpoint',grid([(end,z-.02),(end,z+.02)],-.40),hot,.043)
path([(-7.9,-2.77),(-5.25,-2.77),(-5.07,-2.84),(-4.94,-3.04),(-4.94,-4.44)],blue,.064,.34)
path([(-4.94,-4.76),(-4.94,-7.96)],blue,.064,.34)
path([(-4.94,-8.13),(-4.94,-8.49),(-4.86,-8.64),(-4.72,-8.69),(-2.8,-8.69)],blue,.032,.2)
path([(-2.68,-8.69),(-.82,-8.69)],blue,.032,.20)
path([(4.94,-3.86),(4.94,-6.16)],blue,.056,.29)
path([(4.94,-6.41),(4.94,-8.48),(4.82,-8.69),(2.7,-8.69)],blue,.031,.19)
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
caption(-1.5,-9.7,'1.30 m center opening',.28,navy,'RIGHT')
guide([(2.17,-8.57),(2.17,-9.4),(2.55,-9.64)])
caption(2.68,-9.7,'Horizontal baffle',.28,navy,'LEFT')
caption(0,-10.55,'Air rises inside the baffle and travels around the hot plenum to the outlet.',.274)
caption(-7.97,-11.43,'Intended flow only. Supports and service lines are hidden. The tank inlet is projected into the section.',.25,muted,'LEFT')

# Remove vessel and tanks for a clear view of the original floor and supports.
front=axis(103)
supports=[o for o in objects if o.name.startswith(('reactor.vessel_support_','reactor.vessel_absorber_support_'))]
def crop(o,z,dist):
    return clipped(o,[(Z,z),(front,dist)])
view=setup(review('35   Air path | baffle floor',[well,base,*supports,
    crop(steel,-7.71,.65),crop(objects['reactor.well.wall'],-7.54,-.42)]),
    'floor',(0,0,-8.44),front+Z*.96,16.8)
text(view,-7.66,5.94,'The baffle continues under the vessel',.46,navy,'LEFT')
text(view,-7.66,5.31,'The vessel and tanks are hidden to expose the steel floor and its central opening.',.286,muted,'LEFT')
text(view,-7.66,-5.99,'Blue arrows show air entering from below. Orange arrows show the outward path beneath the vessel.',.24,muted,'LEFT')
for deg in (15,75,135,195,255,315):
    u=axis(deg)
    if deg in (15,135,255): arrow(view,[u*.36-8.75*Z,u*.36-8.14*Z],blue,.032,.14)
    arrow(view,[u*.77-8.47*Z,u*3.18-8.47*Z],hot,.032,.235)
# A shallow angle exposes both air passages without exaggerating the height.
verts=[well,base,bottom,steel,objects['reactor.vessel.wall'],objects['reactor.well.wall']]
front=axis(105)
parts=[clipped(o,[(Z,-7.89),(front,0)]) for o in verts+supports]
low=setup(review('36   Air path | bottom turn',[o for o in parts if o]),
          'turn',(0,0,-8.61),front+Z*.12,9.9)
text(low,-4.50,2.32,'The turn beneath the vessel',.31,navy,'LEFT')
text(low,-4.50,1.91,'Air moves inward below the steel sheet and outward above it.',.185,muted,'LEFT')
text(low,-4.50,-2.29,'The opening in the baffle is 1.30 m across. The vessel bottom remains above it.',.17,muted,'LEFT')
low.render.resolution_y=880
right=Z.cross(front)
def point(r,z):
    return r*right+Z*z+front*.06
for sign in (-1,1):
    for a,b in [(3.81,2.32),(2.19,.72)]:
        arrow(low,[point(sign*a,-8.688),point(sign*b,-8.688)],blue,.029,.2)
    arrow(low,[point(sign*.63,-8.688),point(sign*.35,-8.688),point(sign*.25,-8.62),point(sign*.25,-8.435)],blue,.023,.114)
    for a,b in [(.47,1.86),(2,3.24)]:
        arrow(low,[point(sign*a,-8.482),point(sign*b,-8.482)],hot,.022,.14)

for sign in (-1,1):
    stroke(low,'Highlighted baffle edge',[point(sign*.65,-8.574),point(sign*4.158,-8.574)],edge,.015)
def mark(x,y,tx,ty,msg):
    ob=stroke(low,'Leader',[(x,y,-.71),(tx,ty+.15,-.71)],navy,.009)
    ob.parent=low.camera
    ob.hide_set(True)
    text(low,tx,ty,msg,.177)
mark(-2.63,-.085,-3.0,-1.09,'220 mm below')
mark(-.08,.0,-.08,-1.09,'Center opening')
mark(2.5,.12,3,-1.09,'168 mm above')
views=[sc,view,low]
active.scene=view
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type='SOLID','MATERIAL'
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=view.camera
            sp.region_3d.view_location=V((0,0,-8.44))
            sp.region_3d.view_rotation=view.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=13
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-vessel-air-path.blend'),compress=True)
for v in views:
    bpy.ops.render.render(scene=v.name,write_still=True)
