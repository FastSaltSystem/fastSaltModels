"""Build a local reactor-building fit study from two generated, unmodified inputs."""
import bpy, bmesh, json, sys
from math import sin, cos, radians, sqrt, pi
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/storage-well'
OUT.mkdir(exist_ok=True)
OLD=ROOT/'outputs/vessel-storage'
report=json.loads((OLD/'study.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/fuel-maintenance-pid/WISTR-fuel-maintenance.blend'),load_ui=False)
active=bpy.context.window
src=bpy.data.scenes['04   Complete installation']
active.scene=src
bpy.context.view_layer.update()
# Omit the obsolete branch cutouts along with the old tank ducts. Work
# on the in-memory source before baking its meshes into the new model.
fresh_ports = {}
hot_ports = {}
for i in range(1, 7):
    key = f'fuel_tank_{i}'
    fresh_ports[key] = src.objects['site.fresh_air_openings.'+key].matrix_world.translation.copy()
    duct = src.objects[f'connections.air.{key}.hot']
    hot_ports[key] = (duct.matrix_world @ V(duct.data.splines[0].points[-1].co[:3])).xy

for ob in src.objects:
    fresh_wall = ob.name.startswith('site.fresh_air.inner.')
    hot_floor = ob.name.startswith('connections.air.hot_header.') and '.floor.' in ob.name
    if not (fresh_wall or hot_floor):
        continue
    for mod in list(ob.modifiers):
        if mod.type != 'BOOLEAN' or mod.operation != 'DIFFERENCE' or not mod.object:
            continue
        cutter = mod.object
        if fresh_wall and cutter.name.startswith('site.fresh_air_openings.fuel_tank_'):
            ob.modifiers.remove(mod)
        elif hot_floor and any((cutter.matrix_world.translation.xy-p).length < .001
                               for p in hot_ports.values()):
            ob.modifiers.remove(mod)
live_ports = {key:src.objects['site.fresh_air_openings.'+key].matrix_world.translation.copy()
              for key in ('generator_1','generator_2','generator_3','reactor')}
bpy.context.view_layer.update()
oldsc=list(bpy.data.scenes)
dg=bpy.context.evaluated_depsgraph_get()
main=bpy.data.scenes.new('01   Building | enlarged well')
parts={}
groups={}
def link(o,c,tag=None):
    if c not in groups:
        groups[c]=bpy.data.collections.new('Fit | '+c)
        main.collection.children.link(groups[c])
    groups[c].objects.link(o)
    tag=tag or o.name
    o['source_id']=tag
    o['group']=c
    parts[tag]=o
    return o

def radial(a):
    return V((cos(radians(a)),sin(radians(a)),0))

Z=V((0,0,1))
steel=5.40
sheet=.012
well=steel+sheet+.22
outside=well+.40
terminal=6.25
def fit_duct(n,verts):
    hot='hot' in n
    u=radial(135 if hot else 255)
    t=Z.cross(u)
    for v in verts:
        x,y=v.co.dot(u),v.co.dot(t)
        if 'stub' in n:
            if x<6.7:
                v.co+=u*(6.77-6.2536)
            continue
        # Keep the duct bore round and narrow the outside edges of the box.
        y2=y if abs(y)<1.2 else (1 if y>0 else -1)*(1.2+(abs(y)-1.2)*.45)
        if 'sleeve' in n:
            r=steel if hot else well
            x2=sqrt(r*r-y2*y2) if x<4.7 else x+6.18-4.8536
        else:
            x2=x+(6.18-4.8536 if x<5.6 else 6.77-6.2536)
        v.co+=u*(x2-x)+t*(y2-y)

wanted=set("""Structure|Building columns|Steam generators|Coolant pumps|Coolant PID reservations|Coolant gas vessels|Reactor catwalk|Maintenance laydown|Absorber modules|Absorber service piping|Gas jackets|Absorber maintenance|Vessel supports|Vessel|Cap pieces|Spider|Sector tube plugs|Fuel sector tubing supports|Absorber plugs|Side connections|Air collectors|Air ducts|Pipe insulation|Pressure pipe metal|Utility piping|Hot air insulation|Hot air duct metal|Air distribution|Internal fresh-air duct|Access|Fuel pressure servers|Fuel pressure gas piping|Salt storage distribution|Coolant gas piping""".split('|'))
for o in src.objects:
    n=o.name
    if o.type not in ('MESH','CURVE','FONT') or o.hide_render or not o.visible_get() or o.get('fm_superseded'):
        continue
    c=o.users_collection[0].name
    if c not in wanted and not c.startswith(('FM | P','FM | Meter')) and n not in ('reactor.well.floor','reactor.baffle.floor_sheet'):
        continue
    if 'fuel_tank_' in n or 'tank_' in n and ('fuel_pressure' in n or 'salt_distribution' in n):
        continue
    if n in ('reactor.air_annulus_lid.closure','site.salt_distribution.cladding_saddle_47','site.salt_distribution.cladding_saddle_51'):
        continue
    mesh=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg)
    mesh.transform(o.matrix_world)
    vv=mesh.vertices
    if c in ('Coolant gas piping','Coolant PID reservations','Utility piping') and vv and min(v.co.xy.length for v in vv)>21:
        continue
    if not vv:
        continue
    if c=='Side connections':
        u=sum((v.co for v in vv),V()).xy.normalized().to_3d()
        end=max(v.co.dot(u) for v in vv)+(.01 if n.endswith('flange') else 0)
        for v in vv:
            if v.co.dot(u)>5:
                v.co+=u*(terminal-end)
    elif n.startswith('connections.loop_') and ('.cold_inlet.' in n or '.hot_outlet.' in n):
        u=sum((v.co for v in vv[:96]),V()).xy.normalized().to_3d()
        for v in vv[:96]:
            v.co+=u*(terminal-v.co.dot(u))
    elif c in ('Air collectors','Air ducts'):
        fit_duct(n,vv)
    elif c in ('Concrete well','Cooling air baffle'):
        for v in vv:
            if v.co.xy.length>(4.11 if c=='Concrete well' else 3.48):
                v.co.xy=v.co.xy.normalized()*(outside if c=='Concrete well' else steel)
    mesh.update()
    link(bpy.data.objects.new(n,mesh),c,n)
active.scene=main
bpy.data.batch_remove(ids=oldsc)
bpy.data.orphans_purge(do_recursive=True)
for n,o in parts.items():
    o.name=n
print('Building objects',len(parts),flush=True)
with bpy.data.libraries.load(str(OLD/'WISTR-vessel-storage.blend'),link=False) as (a,b):
    b.objects=[n for n in a.objects if n.startswith(('TK-FM-','F-FM-','G-FM-C','US-FM-'))]
for o in b.objects:
    if o.get('sector'):
        o.hide_viewport=o.hide_render=False
        link(o,'Storage %02d'%o['sector'])
bpy.context.view_layer.update()
tanks=[o for o in parts.values() if o.get('sector')]
print('Storage objects',len(tanks),flush=True)
assert sum(o.name.endswith('.outer') for o in tanks)==6
def mat(name,col):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*col,1)
    m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=m.diffuse_color
    return m
concrete=mat('Well | concrete',(.57,.51,.426))
metal=mat('Baffle | steel',(.214,.345,.444))
def ring(n,c,m,ri,ro,lo,hi):
    v,f=[],[]
    N=256
    for i in range(N):
        u=radial((i+.33)*360/N)
        v.extend([u*r+Z*z for r,z in [(ri,lo),(ro,lo),(ro,hi),(ri,hi)]])
        for j in range(4):
            k=(j+1)%4
            a=4*i
            b=4*((i+1)%N)
            f.append((a+j,b+j,b+k,a+k))
    d=bpy.data.meshes.new(n)
    d.from_pydata(v,[],f)
    d.materials.append(m)
    d.update()
    return link(bpy.data.objects.new(n,d),c)
wall=ring('reactor.well.wall','Concrete well',concrete,well,outside,-8.8,-1.90)
baffle=ring('reactor.baffle.vertical_sheet','Cooling air baffle',metal,steel,steel+sheet,-8.58,-1.94)
lid=ring('reactor.air_annulus_lid.closure','Cooling air baffle',metal,4.022,well,-1.948,-1.940)
def cut(objects,angle,r,z,size):
    u=radial(angle)
    bm=bmesh.new()
    if isinstance(size,tuple):
        bmesh.ops.create_cube(bm,size=1.)
        for v in bm.verts:
            x,y,h=v.co
            v.co=u*(x*size[0])+Z.cross(u)*(y*size[1])+Z*(h*size[2])
    else:
        bmesh.ops.create_cone(bm,cap_ends=True,segments=96,radius1=size,radius2=size,depth=1.65)
        bm.transform(u.to_track_quat('Z','Y').to_matrix().to_4x4())
    bm.transform(Matrix.Translation(u*r+Z*z))
    d=bpy.data.meshes.new('Opening')
    bm.to_mesh(d)
    bm.free()
    tool=bpy.data.objects.new('Opening',d)
    main.collection.objects.link(tool)
    for o in objects:
        md=o.modifiers.new('Opening','BOOLEAN')
        md.object=tool
        md.operation='DIFFERENCE'
        md.solver='EXACT'
        dg=bpy.context.evaluated_depsgraph_get()
        m=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg)
        o.modifiers.remove(md)
        o.data=m
        assert len(m.vertices)>0,o.name
    bpy.data.objects.remove(tool,do_unlink=True)
for a in (45,165,285):
    cut([wall,baffle],a,5.7,-4.59,.77)
    cut([wall,baffle],a+30,5.7,-2.82,.77)
cut([wall],45,5.8,-8.7,.09)
cut([wall,baffle],135,5.7,-2.77,(1.55,2.93,1.31))
cut([wall],255,5.7,-2.77,(1.55,2.83,1.12))
for row in report['tanks']:
    cut([lid],row['entry_deg'],4.57,-1.94,(.41,.46,.4))
bpy.context.view_layer.update()

def points(o):
    return [o.matrix_world@v.co for v in o.data.vertices]
def bounds(o):
    p=[o.matrix_world@V(c) for c in o.bound_box]
    return [(min(a),max(a)) for a in zip(*p)]
boxes={o:bounds(o) for o in parts.values()}
trees={}
def hit(a,b):
    if any(u<=x+.00001 or y<=l+.00001 for (l,u),(x,y) in zip(boxes[a],boxes[b])):
        return False
    for ob in (a,b):
        if ob not in trees:
            trees[ob]=BVHTree.FromPolygons(points(ob),[p.vertices[:] for p in ob.data.polygons])
    return bool(trees[a].overlap(trees[b]))
def check(aa,bb):
    return [(a.name,b.name) for a in aa for b in bb if a!=b and a.type==b.type=='MESH' and hit(a,b)]
def by(*names):
    return [o for o in parts.values() if o['group'] in names]
# Check the former duct centerlines against the finished header meshes.
def crosses_header(surfaces, center, axis):
    return any(t.ray_cast(center-axis, axis, 2)[0] is not None for t in surfaces)

def header_meshes(prefix):
    return [BVHTree.FromPolygons(points(ob), [p.vertices[:] for p in ob.data.polygons])
            for name,ob in parts.items() if name.startswith(prefix)]

fresh_wall = header_meshes('site.fresh_air.inner.')
for key,p in {**fresh_ports, **live_ports}.items():
    normal = V((p.x, p.y, 0)).normalized()
    assert crosses_header(fresh_wall, p, normal) == (key in fresh_ports), key
for layer in ('metal','insulation','cladding'):
    prefix = f'connections.air.hot_header.{layer}.floor.'
    floor_meshes = header_meshes(prefix)
    floor_z = next(boxes[o][2][0] for n,o in parts.items() if n.startswith(prefix))
    for key,p in hot_ports.items():
        assert crosses_header(floor_meshes, V((p.x,p.y,floor_z)), Z), (key,layer)
assert not any('air.fuel_tank_' in n for n in parts)
print('Checked former tank air openings and retained fresh-air ports', flush=True)
duct=by('Air collectors','Air ducts')
floors=by('Cooling air baffle','Concrete well')
nearby=[o for o in parts.values() if o not in floors+duct and o['group']!='Structure']
clashes=check(floors,nearby+duct)+check(duct,nearby)+check(tanks,[o for o in nearby if o not in tanks and o['group'] not in ('Vessel','Sector tube plugs','Fuel sector tubing supports')])
for x,y in clashes:
    print('Contact',x,y)
for ob in floors:
    v=points(ob)
    print(ob.name, min(p.xy.length for p in v),max(p.xy.length for p in v),len(v))
gap=steel-max(p.xy.length for o in tanks if o.type=='MESH' for p in points(o))
base=min(p.xy.length for n,o in parts.items() if 'reactor_catwalk.baseplate_' in n for p in points(o))-outside
print('Tanks, baseplate gaps',gap,base,flush=True)

expected=[(a,b) for a,b in clashes if 'stub' in a and b.startswith('connections.air.reactor.')]
issues=[pair for pair in clashes if pair not in expected]
assert gap>.22 and base>0 and len(tanks)==450
assert len([o for o in parts.values() if 'reactor_catwalk.column_' in o.name])==12
(OUT/'fit.json').write_text(json.dumps(dict(baffle_ID_m=steel*2,baffle_OD_m=2*(steel+sheet),
    well_ID_m=well*2,well_OD_m=outside*2,tank_clearance_nominal_m=gap,
    baseplate_clearance_m=base,tanks=report['tanks'],duct_terminal_contacts=expected,
    closed_tank_air_ports=dict(fresh=len(fresh_ports),hot=len(hot_ports)),
    retained_fresh_ports=list(live_ports),other_screen_contacts=issues),indent=2))
assert not issues,issues
trees.clear()
def scene(title,objects):
    s=bpy.data.scenes.new(title)
    for ob in objects:
        s.collection.objects.link(ob)
    return s

# The cutaway and plan use separate meshes. The assembled view stays intact.
def excerpt(ob):
    copy=ob.copy()
    copy.data=ob.data.copy()
    copy.name='Section | '+ob.name
    main.collection.objects.link(copy)
    return copy
shell=by('Vessel','Vessel supports','Cap pieces','Sector tube plugs','Fuel sector tubing supports','Spider','Absorber plugs')
walls=[wall,baffle,lid]
front=[excerpt(o) for o in walls]
cut(front,-88,5.8,-4.5,(11.65,18,12))
plate=[excerpt(o) for o in (wall,baffle)]
cut(plate,0,0,0,(18,18,11.8))
for o in front+plate:
    main.collection.objects.unlink(o)
baseparts=[o for o in floors if o not in walls]
detail=scene('02   Cutaway | tank installation',shell+tanks+baseparts+front+
             [o for o in by('Side connections')+duct if boxes[o][1][0]>0]+
             [o for o in by('Reactor catwalk') if 'reactor_catwalk.column_' in o.name and boxes[o][1][0]>1])
posts=[o for o in by('Reactor catwalk') if 'reactor_catwalk.' in o.name and ('column_' in o.name or 'baseplate_' in o.name)]
plan=scene('03   Plan | deck removed',plate+baseparts+posts+by('Vessel')+
           [o for o in tanks if o.name.startswith('TK-FM-') and not 'heated_bundle' in o.name])
# Local view under the deck, retaining all collecting boxes, nozzles and stubs.
local=scene('05   Well | connections',shell+tanks+floors+duct+by('Side connections')+posts+
            [o for o in by('Reactor catwalk') if 'reactor_catwalk.knee_' in o.name])
inside=scene('06   Building | below deck cutaway',
             [o for o in parts.values() if o not in walls and not o.name.startswith(('connections.air.reactor.fresh','coolant.pid.symbols.')) and o['group'] not in ('Side connections','Air collectors','Air ducts') and not
              (o['group'] in ('Pressure pipe metal','Pipe insulation') and 'loop_' in o.name and boxes[o][1][1]<0)]
             +front+[o for o in by('Side connections')+duct if boxes[o][1][0]>0])
opendeck=scene('04   Building | plan',[o for o in parts.values() if 'hot_header.' not in o.name])
bpy.data.orphans_purge(do_recursive=True)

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
    sc.world.use_nodes=True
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
    sc.cycles.samples = 10
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"
    if file=='inside':
        return sc
    for j,(text,y,size) in enumerate(((head,.357,.028),(sub,.319,.017),(foot,-.358,.016))):
        d=bpy.data.curves.new(text,"FONT")
        d.body,d.align_y,d.size=text,"CENTER",size*width
        m=bpy.data.materials.new("Caption")
        m.use_nodes=True
        shade=m.node_tree.nodes.new("ShaderNodeEmission")
        shade.inputs[0].default_value=(.015,.048,.089,1)
        m.node_tree.links.new(shade.outputs[0],m.node_tree.nodes["Material Output"].inputs[0])
        d.materials.append(m)
        o=bpy.data.objects.new("Caption "+file+str(j),d)
        sc.collection.objects.link(o)
        o.parent=cam
        o.location=(-.457*width,y*width,-.5)
        o.hide_set(True)
        o.visible_shadow=False
    return sc

views=[
    setup(main,'fit',(0,0,.7),(.45,-1,1.25),82,'Reactor building   /   Vessel-mounted storage',
          'The enlarged well fits inside the catwalk.','Building diameter   42 m    /    Six curved tanks    /    Roof and exterior wall omitted'),
    setup(detail,'cutaway',(0,0,-4.35),(.29,-1,.45),21.7,'Vessel and storage   /   Cutaway',
          'Front half of the concrete well and steel baffle removed.','Tank bottoms align with the vessel bottom.   /   Gross envelope per tank    23.625 m³'),
    setup(plan,'plan',(0,0,-5),(0,0,1),25.0,'Well footprint   /   Catwalk supports',
          'Steel baffle inside diameter    10.80 m     /     Concrete well outside diameter    12.06 m',
          'Nearest catwalk baseplate    0.85 m beyond well     /     Minimum nominal tank gap    0.27 m'),
    setup(local,'connections',(0,0,-4.8),(-.5,-1,.31),23.5,'Under the catwalk   /   Well connections',
          'Steam generator piping attaches at the flanges outside the concrete wall.',
          'The collector boxes fit between the existing support columns.    /    Deck omitted'),
    setup(opendeck,'building-plan',(0,0,0),(0,0,1),82,'Reactor building   /   Plan',
          'Three steam generators around the existing catwalk and vessel.','Overhead air header hidden.    /    Tank services beyond the vessel omitted.')
]

inside_view=setup(inside,'inside',(0,0,-4.05),(.21,-1,.155),19.9,'Reactor building   /   Below the catwalk',
                  'Cutaway through the well and baffle.   /   Front coolant pipes removed.',
                  'The existing catwalk, stairs and adjacent equipment stay in place.')
inside_view.camera.data.clip_start=19.9*1.55-8.3
fill=bpy.data.lights.new('Under deck fill','AREA')
fill.energy,fill.size=180,7
lamp=bpy.data.objects.new('Under deck fill',fill)
inside.collection.objects.link(lamp)
lamp.location=(1,-8,-4)
lamp.rotation_euler=V((-2,7,-1)).to_track_quat('-Z','Y').to_euler()
views.append(inside_view)
bpy.context.window.scene=main
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=main.camera
            sp.region_3d.view_location=V((0,0,-4.7))
            sp.region_3d.view_rotation=main.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=43.
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"WISTR-storage-well.blend"),compress=True)
for sc in views:
    if "--build-only" in sys.argv:
        break
    if "--views" in sys.argv and Path(sc.render.filepath).stem not in sys.argv[sys.argv.index("--views")+1:]:
        continue
    bpy.ops.render.render(scene=sc.name,write_still=True)
