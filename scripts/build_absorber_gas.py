"""Illustrative two-line absorber services on the shared catwalk tray."""
import bpy, bmesh, json, math, sys, tomllib
from pathlib import Path
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/absorber-gas'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'src'))
from textual_graphics.installation_piping import fillet_path
PID=ROOT.parent/'fastSalt/design/pids/absorber-system/absorber-system.toml'
spec=tomllib.loads(PID.read_text())
assert spec['assemblies']==list(range(701,707)) and spec['chambers']==['A','B']
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/catwalk-gas-channel/WISTR-catwalk-gas-channel.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['04   Building | gas connections']
active.scene=building
bpy.context.view_layer.update()
objects=[o for o in building.objects if o.type=='MESH']
def pts(o):
    return (o.matrix_world@v.co for v in o.data.vertices)
def ctr(o):
    return o.matrix_world@(sum((V(q) for q in o.bound_box),V())/8)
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


colors={k:finish('Absorber | '+k,c) for k,c in {
    'N':(.005,.48,.98),'G':(.98,.042,.02),'metal':(.48,.62,.73),'dark':(.07,.11,.16)}.items()}
new=[]
groups={}
pipes=[]
def put(n,d,key,unit):
    title='AS | '+(str(unit) if unit else 'Elevated gas services')
    if title not in groups:
        groups[title]=bpy.data.collections.new(title)
        building.collection.children.link(groups[title])
    d.materials.append(colors[key])
    o=bpy.data.objects.new(n,d)
    groups[title].objects.link(o)
    o['circuit'],o['gas_service']=str(unit),key
    new.append(o)
    return o

def piece(n,key,at,axis,dims,u):
    bm=bmesh.new()
    if len(dims)==2:
        r,h=dims
        bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=r,radius2=r,depth=h)
        bm.transform(axis.to_track_quat('Z','Y').to_matrix().to_4x4())
    else:
        bmesh.ops.create_cube(bm,size=1.)
        for v in bm.verts:
            x,y,z=v.co
            v.co=axis*(x*dims[0])+Z.cross(axis)*(y*dims[1])+Z*(z*dims[2])
    bm.transform(Matrix.Translation(at))
    d=bpy.data.meshes.new(n)
    bm.to_mesh(d)
    bm.free()
    return put(n,d,key,u)

def line(n,key,controls,u,r=.0125,bend=.075):
    # Round the corners of the display centreline, keeping terminal points exact.
    path=fillet_path(controls,bend)[0] if bend else controls
    sides=14
    vs,fs=[],[]
    normal=None
    for i,p in enumerate(path):
        axis=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        if normal is None:
            normal=axis.orthogonal().normalized()
        normal=(normal-axis*axis.dot(normal)).normalized()
        v=axis.cross(normal)
        for k in range(sides):
            a=math.tau*k/sides
            vs.append(p+r*(math.cos(a)*normal+math.sin(a)*v))
            if i:
                j=(i-1)*sides+k
                h=(i-1)*sides+(k+1)%sides
                fs.append((j,h,h+sides,j+sides))
    d=bpy.data.meshes.new(n)
    d.from_pydata(vs,[],fs)
    for p in d.polygons:
        p.use_smooth=True
    d.update()
    o=put(n,d,key,u)
    o['start_xyz']=list(path[0])
    o['end_xyz']=list(path[-1])
    o['length_m']=sum((a-b).length for a,b in zip(path,path[1:]))
    pipes.append(o)
    return o
def at(r,angle,z):
    return r*rvec(angle)+z*Z
def arc(r,a,b,z):
    count=math.ceil(abs(b-a)/2)
    return [at(r,a+(b-a)*i/count,z) for i in range(count+1)]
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


R=.0125
tags=[]
def tagged(o,tag,d,code=''):
    o['pid_tag']=tag
    o['from']=d['from'].format(circuit=code)
    o['to']=d['to'].format(circuit=code)
    tags.append(tag)
    return o
def local(a,x,y,z):
    return rvec(a)*x+Z.cross(rvec(a))*y+Z*z
modules={}
connections=[]
headers={}
for j,k in enumerate(('N','G')):
    sign=2*j-1
    r=5.43+.12*j
    z=-.94-.085*j
    name='H-700'+('N','R')[j]
    tap=110.65-.9*j
    stops=sorted([0,tap,330]+[30*i for i in range(1,11)])
    points=[]
    for a,b in zip(stops,stops[1:]):
        points.extend(arc(r,a,b,z)[:-1])
    points.append(at(r,330,z))
    header=line(name,k,points,0,r=R,bend=0)
    header['pid_tag']=name
    headers[k]=header
    tags.append(name)
    # Dedicated boundary symbols occupy separate positions in the service room.
    # Both runs pass between the existing fuel lines on the channel floor.
    svc=('N-700','G-700')[j]
    end=at(r,tap,z)
    port=V(((-3.28,-.65)[j],(21.8,21.75)[j],(-7.15,-6.32)[j]))
    entry=(2.515,2.61)[j]
    cross=(-4.84,-4.58)[j]
    y=21.48-.28*j
    h=(-.955,-1.04)[j]
    path=[port,V((port.x,y,port.z)),V((port.x,y,cross)),
          V((entry,y,cross)),V((entry,19.74,cross)),V((entry,19.74,h)),
          V((entry-3.95,7.38,h)),V((entry-4.13,6.86,-.89-.25*j)),
          at(5.70,tap,-.89-.25*j),end]
    service=tagged(line(svc,k,path if not j else path[::-1],0,r=R,bend=.105),svc,spec['service_lines'][svc])
    symbol=('B-700N','B-700T')[j]
    piece(symbol,'dark',port+V((0,.125,0)),V((1,0,0)),(.28,.25,.34),0)['pid_tag']=symbol
    piece(symbol+'.port',k,port,V((0,1,0)),(.035,.11),0)
    piece(name+'.feed',k,end,Z,(.024,.068),0)
    for m in range(1,13):
        deg=30*m
        code=str(701+(m-1)//2)+'AB'[(m-1)%2]
        label='equipment.absorber_module_'+str(m)+'.salt_vessel_envelope'
        module=building.objects[label]
        modules[code]=module
        center=ctr(module)
        assert (center.xy-at(6.6,deg,0).xy).length<.001
        module['provisional_circuit']=code
        a=deg%360
        p=at(r,a,z)
        delta=sign*.585
        q=local(a,6.6,delta,-.1)
        platedrop(q)
        # Offset the two service entries from the existing pair below the module.
        approach=-1.145
        port=local(a,6.6,sign*.387,-.13)
        run=[p,at(r+.12,a,z),local(a,5.70,delta,approach),
             local(a,6.6,delta,approach),local(a,6.6,delta,port.z),port]
        branch=spec['service_branches'][('charge','discharge')[j]]
        tag=branch['tag'].format(circuit=code)
        lineob=tagged(line(tag,k,run if not j else run[::-1],code,r=R,bend=.060),tag,branch,code)
        piece(tag+'.port',k,local(a,6.6,sign*.423,port.z),Z.cross(rvec(a)),(.034,.075),code)
        piece(tag+'.tee',k,p,Z,(.023,.065),code)
        connections.append(dict(tag=tag,circuit=code,module=label,header=name,service=k))
bpy.context.view_layer.update()
touch=[(o.name,k.name) for o in new for k in objects if overlaps(o,k)]
crossings=[(o.name,k.name) for i,o in enumerate(new) for k in new[:i] if overlaps(o,k)]


assert len(modules)==len(set(modules.values()))==12
assert len(set(tags))==len(pipes)==28 and len(connections)==24
expected=set()
internal=set()
for row in connections:
    n,h=row['tag'],row['header']
    expected.update([(n,row['module']),(n+'.port',row['module'])])
    internal.update([(n,h),(n+'.port',n),(n+'.tee',h),(n+'.tee',n)])
for n,h,b in [('N-700','H-700N','B-700N'),('G-700','H-700R','B-700T')]:
    internal.update([(n,h),(b+'.port',n),(b+'.port',b),(h+'.feed',h),(h+'.feed',n)])
assert set(touch)==expected, set(touch)^expected
assert set(crossings)==internal, set(crossings)^internal
for code in modules:
    assert sorted(row['service'] for row in connections if row['circuit']==code)==['G','N']
mains=[building.objects[n] for n in ('N-700','G-700')]
tray=[o for o in objects if o.name.startswith('Tray.')]
fuel=[o for o in objects if o.name.startswith('site.fuel_pressure.') and o.name.endswith('_common')]
assert len(fuel)==2
frame=building.objects['Tray.base']
base=ctr(frame)
axis=(ctr(building.objects['Tray.rib8'])-ctr(building.objects['Tray.rib0'])).normalized()
side=Z.cross(axis)
end=max((p-base).dot(axis) for p in pts(frame))
for ob in mains:
    a,b=sorted((V(ob['start_xyz']),V(ob['end_xyz'])),key=lambda p:p.y)
    assert a.y<6 and b.y>21
    vs=list(pts(ob))
    rings=[sum(vs[i:i+14],V())/14 for i in range(0,len(vs),14)]
    # Check the full display diameter along the shared run, inside both side walls.
    samples=[]
    for a,b in zip(rings,rings[1:]):
        for i in range(101):
            p=a.lerp(b,i/100)-base
            if abs(p.dot(axis))<end:
                assert abs(p.dot(side))+R<.293 and .012+R<p.z<.33-R
                samples.append(p.dot(axis))
    assert max(samples)-min(samples)>2*end-.35
print('Verified 12 pairs, two headers, and channel envelope.',flush=True)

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
    if file == 'building':
        return sc
    for j,(text,y,size) in enumerate(((head,.357,.028),(sub,.319,.017),(foot,-.358,.016))):
        d=bpy.data.curves.new(text,"FONT")
        d.body,d.align_y,d.size=text,"CENTER",size*width
        m=bpy.data.materials.new("Caption")
        if bpy.app.version < (5,0,0): m.use_nodes=True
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


def link(sc,items):
    for o in items:
        if o.name not in sc.objects:
            sc.collection.objects.link(o)
def clip(o,planes):
    copy=o.copy()
    copy.data=o.data.copy()
    bm=bmesh.new()
    bm.from_mesh(copy.data)
    for p,normal in planes:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=p,plane_no=normal,clear_inner=True)
    bm.to_mesh(copy.data)
    bm.free()
    return copy
def scene(i):
    return next(s for s in bpy.data.scenes if s.name.startswith('%02d '%i))
def captions(s,head,sub,foot):
    labels=sorted((o for o in s.objects if o.type=='FONT' and o.parent==s.camera),key=lambda o:-o.location.y)
    for label,body in zip(labels,(head,sub,foot)):
        label.data.body=body

units=[o for o in objects if o.get('group')=='Absorber modules']
assert set(modules.values()).issubset(units)
localparts=[o for o in new if o['circuit']!='0' or o.name.startswith('H-')]
remote=[o for o in new if o not in localparts]
link(scene(3),new+units)
link(scene(5),localparts)
link(scene(6),remote)
walls=[o for o in scene(7).objects if o.name.startswith('Wall ')]
assert len(walls)==3
for ob in mains:
    assert all(not overlaps(ob,w) for w in walls)
    link(scene(7),[clip(ob,[((1.65,0,0),(1,0,0)),((4.35,0,0),(-1,0,0)),((0,16.5,0),(0,1,0))])])
legend='Absorber     Blue   Nitrogen      Red   Discharge           Fuel     Gold   Supply      Purple   Return'
captions(scene(3),'Building connections   /   Gas services',legend,
    'The two pairs share the channel. Each system has its own headers under the catwalk.')
captions(scene(6),'Gas services   /   Elevated channel',legend,
    'Catwalk at left. Gas treatment at right. The absorber terminals mark the building interfaces.')
captions(scene(7),'Shared wall opening   /   Four gas lines',legend,
    'The section shows the wall opening above the air duct and water header.')
# Show only the last part of the channel in the module overview.
inlet=[clip(o,[((0,8,0),(0,-1,0))]) for o in mains]
network=review('08   Absorber | all modules',units+localparts+inlet)
pairparts=[o for o in units if o.name.startswith(('equipment.absorber_module_1.','equipment.absorber_module_2.'))]
pairparts+=[o for o in localparts if o['circuit'] in ('701A','701B')]
pairparts.extend(clip(o,[((1.8,0,0),(1,0,0)),((0,1.8,0),(0,1,0))]) for o in headers.values())
detail=review('09   Absorber | module pair',pairparts)
channel=review('10   Channel | four services',mains+tray+fuel)
blue='Blue    Nitrogen supply  (H-700N)           Red    Gas discharge  (H-700R)'
views=[
    setup(network,'network',(0,0,.81),(.28,-1,.98),20.4,
          'Absorber gas services   /   Twelve modules',blue,
          'Each module has a separate branch to each header. The deck is hidden.'),
    setup(detail,'detail',(4.43,4.43,.6),(-1,-1,.72),8.8,
          'Absorber gas connections   /   701A and 701B',blue,
          'The branches pass through the deck and enter the sides of the modules.'),
    setup(channel,'channel',base,(0,0,1),3.55,
          'Elevated channel   /   Looking down',legend,
          'Catwalk at left. Gas treatment at right.'),
    scene(3),scene(6),scene(7)]
channel.camera.rotation_euler=(0,0,math.atan2(-axis.y,-axis.x))
for sc,name in zip(views[3:],('combined','route','opening')):
    sc.render.filepath=str(OUT/(name+'.png'))
    sc.render.resolution_percentage=100
for sc in bpy.data.scenes:
    sc.render.filepath=str(OUT/Path(sc.render.filepath).name)
(OUT/'routes.json').write_text(json.dumps(dict(
    scope='Illustrative module interfaces. Channel and mesh checks apply to this model only.',
    drawing=PID.name,branch_assignment='Provisional A/B',OD_mm=R*2000,
    branches=connections,checked_module_contacts=touch,checked_fitting_contacts=crossings,
    routes=[dict(tag=o.name,start=list(o['start_xyz']),end=list(o['end_xyz']),
        source=o.get('from'),target=o.get('to'),length_m=o['length_m']) for o in pipes]),indent=2))
trees.clear()
active.scene=network
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=network.camera
            sp.region_3d.view_location=V((0,0,.81))
            sp.region_3d.view_rotation=network.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=15
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-absorber-gas.blend'),compress=True)
for sc in views:
    if '--build-only' in sys.argv: break
    if "--views" in sys.argv and Path(sc.render.filepath).stem not in sys.argv: continue
    bpy.ops.render.render(scene=sc.name,write_still=True)
