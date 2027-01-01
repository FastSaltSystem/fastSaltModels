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
baffle_z=box(building.objects['reactor.baffle.floor_sheet'])[2][1]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/"scripts"))
from fuel_tank_air import build_air
result = build_air(building,study,compact=compact,narrow=narrow,tall=tall)
bottom = result.bottom
groups = result.groups
layout = result.layout
mats = result.mats
new = result.new
port_radius = result.port_radius
records = result.records
shaft_z = result.shaft_z
top = result.top
tubes = result.tubes
valve_radius = result.valve_radius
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
