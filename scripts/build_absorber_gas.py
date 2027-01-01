"""Illustrative two-line absorber services on the shared catwalk tray."""
import bpy, bmesh, json, math, sys, tomllib
from pathlib import Path
from mathutils import Vector as V
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/absorber-gas'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(ROOT/'src'))
PID=ROOT.parent/'fastSalt/design/pids/absorber-system/absorber-system.toml'
spec=tomllib.loads(PID.read_text())
assert spec['assemblies']==list(range(701,707)) and spec['chambers']==['A','B']
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/catwalk-gas-channel/WISTR-catwalk-gas-channel.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['04   Building | gas connections']
active.scene=building
bpy.context.view_layer.update()
objects=[o for o in building.objects if o.type=='MESH']
sys.path.insert(0,str(ROOT/'scripts'))
from absorber_network import build_network,ctr,pts,Z,R,overlap_test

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


new,pipes,modules,headers,connections,touch,crossings=build_network(building,spec,objects,platedrop)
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
overlaps=overlap_test()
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
del overlaps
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
