"""Route visual fuel gas services in the enlarged-well variant. Metres, world coordinates."""
import bmesh
from math import sqrt
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
elevated='--floor' not in sys.argv
variant='channel' if elevated else 'floor'
OUT=ROOT/('outputs/catwalk-gas-'+variant)
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/catwalk-pressure/WISTR-catwalk-pressure.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['03   Building | elevated units']
active.scene=building
bpy.data.batch_remove(ids=[s for s in bpy.data.scenes if s!=building])
bpy.data.orphans_purge(do_recursive=True)
building.name='04   Building | gas connections'
basis=json.loads((ROOT/'outputs/fuel-maintenance-pid/review.json').read_text())
layout=json.loads((ROOT/'outputs/vessel-storage/study.json').read_text())
targets={i:sorted({x["sector"] for x in basis["circuits"] if x["pressure_unit"]==i}) for i in range(1,4)}
assert targets=={1:[2,3],2:[4,5],3:[1,6]}
# The old terminal tees and floor runs belong to the old placement.
for o in list(building.objects):
    if o.name.startswith(('site.fuel_pressure.server_', 'FM.site.fuel_pressure.server_','Caption ')):
        bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()

def geom():
    return [o for o in building.objects if o.type=='MESH' and o.get('group')]
def pts(o):
    return (o.matrix_world@v.co for v in o.data.vertices)
def ctr(o):
    return o.matrix_world@(sum((V(q) for q in o.bound_box),V())/8)
def rvec(deg):
    a=math.radians(deg)
    return V((math.cos(a),math.sin(a),0))
Z=V((0,0,1))
deck=-.6
radius=6.72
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
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=.23
    return m

sys.path.insert(0,str(ROOT/'src'))
from textual_graphics.installation_piping import fillet_path
main=building
radial=rvec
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

objects=geom()
holes=[]
def slot(o,angle,r,z,size):
    cut([o],angle,r,z,size)
    holes.append(o.name)
def platedrop(p):
    a=math.degrees(math.atan2(p.y,p.x))%360
    panel=int(((a-7.5)%360)//15)+1
    # Remove only grating strands inside the displayed pipe opening.
    ob=building.objects[f'equipment.reactor_catwalk.expanded_panel_{panel}']
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    chosen={v for v in bm.verts if (v.co.xy-p.xy).length<.061}
    while True:
        more={e.other_vert(v) for v in chosen for e in v.link_edges}-chosen
        if not more: break
        chosen.update(more)
    bmesh.ops.delete(bm,geom=list(chosen),context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    holes.append(ob.name)

def original(key):
    name='site.fuel_pressure.'+key+'_common'
    src=building.objects[name]
    v=list(pts(src))
    assert len(v)%10==0
    rings=[sum(v[i:i+10],V())/10 for i in range(0,len(v),10)]
    assert (rings[0]-rings[-1]).length<.0001 and (rings[1]-rings[2]).length<.0001
    center=rings[2:]
    if center[0].y<center[-1].y:
        center.reverse()
    objects.remove(src)
    bpy.data.objects.remove(src,do_unlink=True)
    return name,center

sys.path.insert(0,str(ROOT/"scripts"))
from fuel_gas import build_gas
result = build_gas(building,targets,original,elevated=elevated,platedrop=platedrop,slot=slot)
channel_path = result.channel_path
colors = result.colors
common = result.common
compare = result.compare
new = result.new
piece = result.piece
pipes = result.pipes
units = result.units
channel=[]
if elevated:
    start=V((2.57,19.74,0))
    end=sum((channel_path(j)[1] for j in range(2)),V())/2
    end.z=0
    axis=(end-start).normalized()
    side=Z.cross(axis)
    length=(end-start).length
    def tray(name,distance,offset,z,dims):
        a=piece('Tray.'+name,'panel',start+axis*distance+side*offset+z*Z,axis,dims,0)
        new.remove(a)
        channel.append(a)
    extent=length-1.97
    assert all(0 < p.xy.length < 20.35 for p in (start,end))
    tray('base',extent/2+.34,0,-1.20,(extent,.63,.024))
    for sign in [-1,1]:
        tray('side'+str(sign),extent/2+.34,sign*.304,-1.03,(extent,.022,.32))
    for k in range(9):
        tray('rib'+str(k), .50+k*(extent-.32)/8,0,-1.24,(.079,.655,.056))
bpy.context.view_layer.update()
for o in channel:
    for k in objects+new:
        assert not overlaps(o,k),(o.name,k.name)
collisions=[(o.name,k.name) for o in pipes+common for k in objects if overlaps(o,k)]
pairs=[(o.name,k.name) for i,o in enumerate(pipes) for k in pipes[:i] if o['service']!=k['service'] and overlaps(o,k)]

print('Tested',len(pipes),len(objects),len(collisions),len(pairs),flush=True)

extra=[]
for i,o in enumerate(new):
    if o not in pipes+common:
        for k in objects:
            if overlaps(o,k):extra.append((o.name,k.name))
    for k in new[:i]:
        if overlaps(o,k) and o['service']!=k['service'] and 'panel' not in (o['service'],k['service']) and 'trim' not in (o['service'],k['service']):pairs.append((o.name,k.name))
residual=[]
for o in common:
    key=o['service']
    residual.append((V(o['end_xyz'])-V(building.objects[f'FM.{key}.'+('approach' if elevated else 'riser')]['start_xyz'])).length)
    assert overlaps(o,building.objects[f'FM.{key}.adaptor'])
print('Comparison',compare,flush=True)
print('Crossings',pairs,flush=True)


expected=set()
for i in units:
    expected.add((f'P{i}.supply.branch',f'FM.V-FM-{2*i:02}'))
    for t in targets[i]:
        for j,key in enumerate(('pressure','surge')):
            expected.add((f'TK-FM-{t:02}.{key}',f'FM.V-FM-{2*i-1+j:02}'))
for key in ('supply','offgas'):
    assert compare[key]['terminal_error']<.0001
assert set(collisions+extra)==expected,(set(collisions+extra)^expected)
assert max(residual)<1.e-4 and not pairs,pairs
for key in ('supply','offgas'):
    trunk=building.objects[f'FM.{key}.'+('approach' if elevated else 'riser')]
    assert overlaps(trunk,building.objects[f'FM.{key}.adaptor'])
    segments=[o for o in pipes if o.name.startswith(f'FM.{key}.header.')]
    assert len(segments)==3
    for a,b in zip(segments,segments[1:]):
        assert (V(a['end_xyz'])-V(b['start_xyz'])).length<.0001
    assert (V(trunk['end_xyz'])-V(segments[0]['end_xyz'])).length<.0001
    for o in segments:
        assert max(p.z for p in pts(o))<-.83
for o in pipes:
    if o['tank']:
        assert o['tank'] in targets[o['unit']]
for t in range(1,7):
    n=f'TK-FM-{t:02}'
    panel=building.objects[n+'.gas_rack']
    assert abs(box(panel)[2][0]-layout['top_m'])<.0001
    for key in ('pressure','surge','offgas'):
        p=building.objects[n+'.'+key]
        socket=building.objects[p.name+'.union']
        assert overlaps(socket,panel) and overlaps(socket,p)
        if key=='offgas':
            assert overlaps(p,building.objects[p['origin']])
for i in units:
    assert overlaps(building.objects[f'P{i}.offgas.branch'],building.objects[f'P{i}.offgas.tee'])
    for key in ('supply','offgas'):
        join=building.objects[f'P{i}.{key}.tie']
        assert overlaps(join,building.objects[f'P{i}.{key}.branch'])
        assert any(overlaps(join,o) for o in pipes if o.name.startswith(f'FM.{key}.header'))
        assert overlaps(building.objects[f'FM.{key}.'+('approach' if elevated else 'riser')],building.objects[f'FM.{key}.junction'])
for key,v in compare.items():
    v['original_m']=v['old_common']+v['old_approach']
    v['revised_m']=v['new_common']+v['new_approach']
    assert v['revised_m']<v['original_m']
rows=[dict(name=o.name,service=o['service'],unit=o['unit'],tank=o['tank'],length_m=o['length_m'],
           start=list(o['start_xyz']),end=list(o['end_xyz'])) for o in pipes+common]
assert len([o for o in pipes if o['tank']])==18
(OUT/'routes.json').write_text(json.dumps(dict(scope='Visual routes in metres. Comparison includes both building runs to their header junctions. Header arcs are excluded.',
    variant=variant,channel_length_m=extent if elevated else None,lengths_m=compare,units=targets,header_endpoint_errors_m=residual,contacts=sorted(expected),unexpected_contacts=pairs,routes=rows),indent=2))
trees.clear()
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
    sc.cycles.samples = 9
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"
    if file in ('detail','building'):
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


modules=[o for o in objects if o.get('fuel_pressure_unit')]
tanks=[o for o in objects if o.get('sector')]

assert len(common)==2

pods=[o for o in tanks if not o.name.startswith(('G-FM','F-FM','US-FM')) and 'heated_bundle' not in o.name]
overview=review('01   Tank connections | all six',pods+modules+[o for o in new if o['unit'] or 'header' in o.name or 'junction' in o.name])
pair=review('02   P3 | tanks 6 and 1',[o for o in modules if o['fuel_pressure_unit']==3]+
            [o for o in pods if o['sector'] in (6,1)]+[o for o in new if o['unit']==3 or '.header.45' in o.name])
supply=review('03   Common supply and off-gas',modules+channel+[o for o in new if not o['tank']])
cut=review('05   Deck | branch drops',modules+[o for o in new if o not in common and not o.name.endswith(('riser','adaptor','approach'))]+tanks+
           [o for o in objects if o['group'] in ('Absorber modules','Vessel','Cap pieces','Spider','Gas jackets',
            'Sector tube plugs','Fuel sector tubing supports','Absorber service piping','Absorber plugs') or
            'reactor_catwalk.' in o.name and not 'expanded_panel' in o.name])
# Isolate the route with the catwalk structure and a short floor datum.
# Keep the outer air duct out of this scene so the change of level is visible.
route_parts=channel+[o for o in new if not o['tank'] and not o['unit'] and 'header.' not in o.name]
context=[]
for o in objects:
    if not o.name.startswith('equipment.reactor_catwalk.') or box(o)[1][1]<4.40:
        continue
    if box(o)[1][0]>=4.40:
        context.append(o)
        continue
    cropped=o.copy()
    cropped.data=o.data.copy()
    bm=bmesh.new()
    bm.from_mesh(cropped.data)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                           plane_co=(0,4.40,0),plane_no=(0,1,0),clear_inner=True)
    bm.to_mesh(cropped.data)
    bm.free()
    context.append(cropped)
context+=[o for o in modules if o['fuel_pressure_unit']==3]
sideview=review('06   Gas services | side view',context+route_parts+[
    o for o in new if '.header.45' in o.name or (o['unit']==3 and not o['tank'])])
def datum(name,center,dims):
    ob=piece(name,'trim',V(center),V((1,0,0)),dims,0)
    new.remove(ob)
    for collection in list(ob.users_collection):
        collection.objects.unlink(ob)
    sideview.collection.objects.link(ob)
datum('Floor datum',(0,13.1,-9.16),(11.5,18.5,.12))
total=sum(v['revised_m'] for v in compare.values())
# Display only a slice of the perimeter. Use the dimensions of the host
# file's shared wall inspection segment and shared service opening tool.
# Cropped copies and the wall reference belong only to scene 07.
perimeter=review('07   Wall opening | gas service',common+channel)
def slice_view(o):
    clipped=o.copy()
    clipped.data=o.data.copy()
    mesh=bmesh.new()
    mesh.from_mesh(clipped.data)
    for point,normal in [((1.65,0,0),(1,0,0)),((4.35,0,0),(-1,0,0)),((0,16.5,0),(0,1,0))]:
        bmesh.ops.bisect_plane(mesh,geom=list(mesh.verts)+list(mesh.edges)+list(mesh.faces),
             plane_co=point,plane_no=normal,clear_inner=True)
    mesh.to_mesh(clipped.data)
    mesh.free()
    perimeter.collection.objects.link(clipped)
for o in objects:
    if (o.name.startswith('site.fresh_air.') and '27.19' in o.name) or o.name=='connections.secondary_headers.water_common_header.insulation':
        slice_view(o)
# Short curved wall section around the opening. Mesh coordinates track
# the original rectangular cutter in X and Z, against both curved faces.
def section(label,x0,x1,z0,z1):
    vertices,faces=[],[]
    for j in range(25):
        x=x0+(x1-x0)*j/24
        for r,z in [(20.35,z0),(21,z0),(21,z1),(20.35,z1)]:
            vertices.append((x,sqrt(r*r-x*x),z))
        if j:
            for k in range(4):
                q=4*(j-1)
                t=(k+1)%4
                faces.append((q+k,q+t,q+t+4,q+k+4))
    faces.extend([(0,1,2,3),(99,98,97,96)])
    d=bpy.data.meshes.new(label)
    d.from_pydata(vertices,[],faces)
    d.materials.append(colors['trim'])
    d.update()
    w=bpy.data.objects.new(label,d)
    perimeter.collection.objects.link(w)
    for tube in common:
        assert not overlaps(tube,w),label
section('Wall below opening',1.65,4.35,-9.10,-5.60)
section('Wall above opening',1.65,4.35,-4.30,-4.10)
section('Wall beside opening',1.65,2.16,-5.60,-4.30)
# Isolate the part of each line immediately around the opening.
for ob in list(perimeter.objects):
    if ob in channel+common:
        perimeter.collection.objects.unlink(ob)
        slice_view(ob)
views=[
    setup(perimeter,'opening',(2.8,19.59,-4.91),(1,-.07,.10),15.3,
          'Shared service opening   /   Section',
          'The gas lines cross above the round water header and rectangular air duct.',
          'Above floor    Duct roof  2.62 m      Opening  3.50 to 4.80 m      Catwalk  8.50 m'),
    setup(sideview,'route',(0,13.1,-3.45),(1,.13,.59),30.4,
          'Gas services   /   '+('Elevated channel' if elevated else 'Floor route'),
          'Gold    Supply gas       Purple    Off-gas return       /       %.1f m combined to the headers'%total,
          'Catwalk at left.    Gas treatment building at right.    Other equipment and supports omitted.'),
    setup(overview,'gas',(0,0,-2.55),(.8,-1,.85),26.2,'Fuel maintenance   /   Tank connections',
          'Three pressure modules serve six curved tanks.    Deck, vessel and enclosure hidden.',
          'Blue    Pressure         Green    Surge         Purple    Off-gas         Gold    Gas supply'),
    setup(pair,'pair',(3.12,3.12,-2.95),(.95,1,.72),17.0,'P3   /   Tanks 6 and 1',
          'A pressure, surge and off-gas line serve each tank lid.','Blue    Pressure         Green    Surge         Purple    Off-gas         Gold    Gas supply'),
    setup(supply,'headers',(0,7,-3),(1,.16,1.25),43,'Building connections   /   Fuel gas services',
          'Gold    Gas supply          Purple    Off-gas return',
          'Both lines use the existing wall opening and connect to the headers below the catwalk.'),
    setup(cut,'deck',(0,0,-3),(.47,1,.42),27.8,'Catwalk   /   Under the deck',
          'Grating, well and baffle hidden.','The original absorber modules remain in teal.   /   Fuel pressure modules are orange.')]
active.scene=sideview
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=sideview.camera
            sp.region_3d.view_location=V((0,13.1,-3.45))
            sp.region_3d.view_rotation=sideview.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=21
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f'WISTR-catwalk-gas-{variant}.blend'),compress=True)
for sc in views:
    if '--build-only' in sys.argv:
        break
    if "--views" in sys.argv and Path(sc.render.filepath).stem not in sys.argv: continue
    bpy.ops.render.render(scene=sc.name,write_still=True)
