"""Fit study on the complete saved site. Run with Blender from fastSaltModels.
Append -- --bottom-feed or -- --maintenance-ports for the bottom-connected variants. This is an illustration, not a flow model.
"""
from pathlib import Path
import bpy, math, sys, json, hashlib
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT = Path.cwd()
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'models')]
from textual_graphics.static_scene import SceneBuilder
from textual_graphics.installation_catwalk import expanded_panel
from textual_graphics.reactor_checks import closed_mesh
from textual_graphics.installation_clearance import bounds, gapbox

source = ROOT/'outputs/absorber-review/fast-salt-absorber-review.blend'
maintenance_ports = '--maintenance-ports' in sys.argv
bottom = maintenance_ports or '--bottom-feed' in sys.argv
if bottom:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import absorber_bottom_feed as feed
out = ROOT/('outputs/absorber-bottom-feed' if bottom else 'outputs/absorber-plenum')
if maintenance_ports:
    import absorber_maintenance as service
    pid,pid_hash=service.tags()
    out=ROOT/'outputs/absorber-reservoir-maintenance'
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
site = bpy.context.scene
site.name = '04   Complete installation'
site['section_cutaway'] = False
site['maintenance_position'] = False
site['draft_scope'] = 'Internal reservoir placement study. Existing chamber-top salt endpoints remain illustrative.'
if bottom:
    site['draft_scope']='In-plenum reservoirs with external lines to absorber tank undersides. Visual study.'
site.update_tag()
bpy.context.view_layer.update()
O = bpy.data.objects
b = SceneBuilder()
b.collections.update({c.name:c for c in bpy.data.collections})
frames=('Fuel sector tubing supports',) if 'Fuel sector tubing supports' in b.collections else ()
b.materials['catwalk_mesh']=O['equipment.reactor_catwalk.expanded_panel_1'].active_material

# Keep the existing controls. Close the unused holes in the catwalk grating.
discard = [o for o in site.objects if o.name.startswith((
    'equipment.absorber_reservoir_', 'equipment.reactor_catwalk.reservoir_',
    'equipment.reactor_catwalk.expanded_panel_', 'connections.absorber_services.',
    'reactor.absorber_tube_mounts_'))]
assert sum(o.type=='EMPTY' and o.name.startswith('equipment.absorber_reservoir_') for o in discard)==12
bpy.data.batch_remove(discard)
# Former reservoir seats have been removed from the existing deck assembly.
walk=O['equipment.reactor_catwalk']
mods=[O[f'equipment.absorber_module_{n}'] for n in range(1,13)]
openings=[((o.matrix_world.translation.x,o.matrix_world.translation.y,0),.18) for o in mods]
for j in range(24):
    a=7.5+15*j
    expanded_panel(b,walk,f'expanded_panel_{j+1}',walk['inner_radius']+.015,walk['outer_radius']-.015,
                   a+.1,a+14.9,0,openings)

sys.path.insert(0,str(Path(__file__).resolve().parent))
from absorber_equipment import build_equipment
parts=build_equipment(b,site,mods,bottom=bottom,maintenance_ports=maintenance_ports,
                      pid=pid if maintenance_ports else None)
lines=parts.lines
strips=parts.strips
inlets=parts.inlets
equipment=parts.equipment
new_parts=parts.new_parts
bodies=parts.bodies
inside=parts.inside
outside=parts.outside
pair_detail=parts.pair_detail
junctions=parts.junctions
color=parts.color
records=parts.records
print('RESERVOIRS BUILT',flush=True)
def pose(raised):
    site['maintenance_position']=raised
    site.update_tag()
    bpy.context.view_layer.update()

def limits(o):
    return bounds([o.matrix_world@Vector(v) for v in o.bound_box])

def checks(raised):
    cache={}
    def tree(o):
        if o not in cache:
            cache[o]=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                          [tuple(p.vertices) for p in o.data.polygons])
        return cache[o]
    def check(o,p):
        if gapbox(box[o],box[p])>0.0001:return
        if tree(o).overlap(tree(p)):intersections.append((o.name,p.name))
    pose(raised)
    other=[obj for c in ('Vessel','Side connections','Maintenance locks','Core tubing','Absorber plugs',
                         'Sector tube plugs',*frames,'Core sectors','Reflector lifting points','Spider','Cap pieces')
           for obj in b.collections[c].objects if obj.type=='MESH' and 'cutter' not in obj.name]
    if bottom:
        other.extend(o for c in ('Separator supports','Core supports','Four-bar hardware')
                     for o in b.collections[c].objects if o.type=='MESH' and 'cutter' not in o.name)
        other.extend(strips)
    if maintenance_ports:
        nearby=[o for c in ('Gas jackets','Insulation covers','Fuel service piping','Absorber tanks','Absorber reservoirs','Absorber service piping')
                for o in b.collections[c].objects if o.type=='MESH' and 'cutter' not in o.name]
        nearby+=inlets
    else:nearby=[]
    box={o:limits(o) for o in other+inside+bodies+outside+new_parts+nearby}
    intersections=[]
    for j,o in enumerate(inside+bodies):
        for p in other+(inside+bodies)[:j]:
            if o in bodies and p in inside and p in (inside[3*(bodies.index(o))+1],inside[3*(bodies.index(o))+2]):continue
            if p.name.endswith('_seal_weld'):continue
            check(o,p)
    for j,o in enumerate(outside):
        for p in outside[:j]:check(o,p)
    service_set=set(new_parts)
    for j,o in enumerate(new_parts):
        for p in other+inside+bodies+nearby+new_parts[:j]:
            if p.get('circuit')==o['circuit'] and p in service_set:continue
            if p.name==o.get('reservoir_body'):continue
            if p.name.endswith('.stepped_body') and o.name.endswith('_rim'):continue
            check(o,p)
    print('CLASHES',raised,len(intersections),intersections[:10],flush=True)
    return intersections

for c in ('Vessel','Absorber tubing','Absorber plugs','Tube wall mounts','Absorber service piping','Absorber reservoirs',
          'Maintenance locks','Core sectors','Spider','Cap pieces','Side connections','Sector tube plugs',*frames,'Core tubing',
          'Reflector lifting points','Absorber modules','Reactor catwalk','Gas jackets','Absorber tanks','Four-bar hardware'):
    b.collections[c].hide_viewport=False
    b.collections[c].hide_render=False
pose(False)
seat=checks(False)
up=checks(True)
pose(False)
print('checked',flush=True)
# Only the front corners of the moving separators approach the relocated salt runs.
# Sweep a triangulated separator mesh along the same arc as the original model.
sep=O['reactor.sector_3.separator']
v=[sep.matrix_world@p.co for p in sep.data.vertices]
sep.data.calc_loop_triangles()
f=[tuple(t.vertices) for t in sep.data.loop_triangles]
tubes=[o for o in inside if o.parent['absorber_number'] in (3,4)]
tubes.extend(o for o,_,_,_ in equipment if o.parent['absorber_number'] in (3,4))
trees={o:BVHTree.FromPolygons([o.matrix_world@a.co for a in o.data.vertices],
                            [tuple(p.vertices) for p in o.data.polygons]) for o in tubes}
arc=[]
for k in range(91):
    t=math.radians(k)
    direction=O['reactor.fourbar_3'].matrix_world.to_3x3()
    delta=direction@Vector((1-math.cos(t),0,math.sin(t)))*O['reactor.fourbar_3']['link_length']
    moving=BVHTree.FromPolygons([p+delta for p in v],f,all_triangles=True)
    for obj,tree in trees.items():
        if tree.overlap(moving):arc.append((k,obj.name))
print('ARC',arc[:3],flush=True)
if bottom:
    for tube,_,tank in lines:
        assert abs((tube.matrix_world @ Vector(tube['connection_point'])).z+7.27)<1e-5
        for ob in (tank,tube):
            closed_mesh(ob)
assert (delta.length-.52051*math.sqrt(2))**2<1e-8
# The four largest bore vertices must now be on the gas-size profile.
for i in range(1,7):
    ob=O[f'reactor.absorber_plug_{i}.stepped_body']
    for j in range(4):
        y=(j-1.5)*.06
        assert sum(abs(math.hypot(v.co.x-3.53,v.co.y-y)-.013)<.00003 for v in ob.data.vertices)>=32


assert not (seat or up or arc)
# Make orbitable inspection scenes using mesh instances of the revised site.
# Each scene has its own pose, camera and visibility. No external libraries.
site['section_cutaway']=False
for o in O:
    if o.type=='FONT' and 'reservoir' in o.data.body.lower() and 'absorber' in o.data.body.lower():
        o.data.body='12 absorber reservoirs in the hot plenum | 12 controls on the catwalk'
for col in b.collections.values():
    if col.name.startswith(('Site annotations','Annotations.')):
        col.hide_render=col.hide_viewport=True

def review(name,objects,eye,look,width,cut=False):
    scene=bpy.data.scenes.new(name)
    scene.unit_settings.system='METRIC'
    scene['scope']='Placement review only. Tops of the in-core absorber tanks retain placeholder endpoints.'
    if bottom:scene['scope']=site['draft_scope']
    groups={}
    for obj in objects:
        if obj.type not in ('MESH','CURVE') or 'cutter' in obj.name or obj.name.startswith('study.'):continue
        category=obj.users_collection[0].name
        if category not in groups:
            group=bpy.data.collections.new(name[:2]+'   '+category)
            scene.collection.children.link(group)
            groups[category]=group
        cp=bpy.data.objects.new(name[:2]+'.'+obj.name,obj.data)
        groups[category].objects.link(cp)
        cp.matrix_world=obj.matrix_world.copy()
        for target,m in zip(cp.material_slots,obj.material_slots):
            target.link='OBJECT'
            target.material=m.material
        if category in ('Vessel','Core sectors','Absorber tanks','Four-bar hardware','Reactor catwalk','Maintenance locks'):
            color(cp,'rim' if category in ('Vessel','Absorber tanks','Maintenance locks') else 'light')
        if obj.name.endswith('.stepped_body'):color(cp,'plug')
        if cut and obj.name in ('reactor.vessel.wall','reactor.vessel.top_flange'):
            m=cp.modifiers.new('Open front of vessel','BOOLEAN')
            m.solver='EXACT';m.operation='DIFFERENCE';m.object=O['study.section_tool.front_half']
    cam=bpy.data.objects.new(name+' lens',bpy.data.cameras.new(name))
    scene.collection.objects.link(cam)
    cam.location=eye
    cam.rotation_euler=(Vector(look)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width;scene.camera=cam
    for j,(p,energy,rad) in enumerate([((-4,-6,8),1200,6),((6,1,4),850,6),((1,6,6),950,6)]):
        lamp=bpy.data.lights.new(name+str(j),'AREA')
        lamp.shape='DISK';lamp.size=rad;lamp.energy=energy
        light=bpy.data.objects.new(lamp.name,lamp)
        scene.collection.objects.link(light)
        light.location=p
        light.rotation_euler=(Vector(look)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    scene.world=bpy.data.worlds.new(name+' world')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.81,.87,.94,1)
    scene.world.node_tree.nodes.get('Background').inputs[1].default_value=.8
    scene.render.engine='CYCLES'
    scene.cycles.samples=10
    scene.cycles.use_denoising=True
    scene.cycles.max_bounces=3
    scene.render.resolution_x=1440;scene.render.resolution_y=1050
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath=str(out/(name[:2]+'.png'))
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    return scene

def collect(*categories):
    return [o for cat in categories for o in b.collections[cat].objects if o.type in ('MESH','CURVE')]
visible=collect('Absorber reservoirs','Absorber tubing','Absorber plugs','Absorber tanks',
                'Core sectors','Core tubing','Sector tube plugs',*frames,'Maintenance locks',
                'Reflector lifting points','Four-bar hardware','Vessel')
if maintenance_ports:visible+=new_parts
overview=review('01   Hot plenum',visible,(2,-15,14.5),(0,0,-3.40),12.9,True)
pose(True)
maintenance=review('03   Raised sector',visible,(-11,-5,6.3),(0,0,-3.75),12.7,True)
pose(False)
tr=O['reactor.absorber_tubes_1'].matrix_world
pair_detail+=[O['reactor.absorber_1.rectangular_tank']]
pair_detail+=[o for o in b.collections['Spider'].objects if o.name.startswith('reactor.absorber_plug_fasteners_1.')]
# Show the two tank tops and the four gas lines. The overhead spider ring is hidden.
pair=review('02   One pair',pair_detail,tr@Vector((7.4,1.65,7.15)),tr@Vector((3.26,0,5.80)),3.25)
walkview=review('05   Catwalk and gas connections',collect('Reactor catwalk','Absorber modules',
    'Absorber reservoirs','Absorber service piping','Absorber tubing','Absorber plugs','Absorber tanks',
    'Spider','Cap pieces','Core sectors','Vessel')+new_parts,(1,-19,16),(0,0,-1.5),21.0,True)
# A local window through the spider shows how the gas lines pass through the plug.
detail=review('06   Gas penetrations',pair_detail+[O['reactor.spider.outer_ring']],
              tr@Vector((6.3,-1.12,7.9)),tr@Vector((3.5,0,6.32)),1.61)
clip=b.box('local_clip',O['study.section_tool'],(.96,1.68,.38),(0,0,0),None)
clip.parent=None
clip.matrix_world=tr @ Matrix.Translation((3.53,0,6.395))
clip.hide_render=True
clip.hide_set(True)
clip.display_type='WIRE'
part=next(o for o in detail.objects if o.name.endswith('spider.outer_ring'))
m=part.modifiers.new('Local spider segment','BOOLEAN')
m.operation='INTERSECT';m.solver='EXACT';m.object=clip
initial=overview
if bottom:
    station=[o for o in pair_detail if not o.name.startswith(('gas.','reactor.absorber_plug_fasteners'))]
    initial=review('07   Bottom feeds',station,tr@Vector((11.5,-10.5,5.6)),tr@Vector((1.95,0,3.82)),6.65)
    initial.render.resolution_x=1180
    initial.render.resolution_y=1400
    lower=review('08   Tank underside',station,tr@Vector((3.6,-7,-1.9)),tr@Vector((2.07,0,1.18)),2.60)
    supports=[O['reactor.separator_supports.absorber_1_'+s] for s in ('top','middle','bottom')]
    framed=review('10   Fixed supports', station+supports+[strips[0]],tr@Vector((8,-10,6.1)),tr@Vector((2.16,0,3.45)),6.95)
    framed.render.resolution_x=1050
    framed.render.resolution_y=1400
    array=review('09   Twelve absorber circuits' if maintenance_ports else '09   Twelve salt lines',collect('Absorber reservoirs','Absorber tubing','Absorber plugs','Absorber tanks')+new_parts,
                 (4,-14,4.5),(0,0,-4.53),12.55)
if maintenance_ports:
    full_station=initial
    initial=review('11   Maintenance valves and ports',[o for o in pair_detail if not o.name.startswith('gas.')]+[O['reactor.spider.outer_ring']],
                   tr@Vector((4.63,-.21,6.95)),tr@Vector((3.555,0,6.54)),.56)
    segment=next(o for o in initial.objects if o.name.endswith('spider.outer_ring'))
    mod=segment.modifiers.new('Local spider segment','BOOLEAN')
    mod.operation='INTERSECT';mod.solver='EXACT';mod.object=clip
    plugview=review('12   Six plug passages',pair_detail,tr@Vector((4.85,-.55,6.73)),tr@Vector((3.53,0,6.42)),.84)
    valves=initial
    initial=review('13   Reservoir maintenance',station,tr@Vector((8.4,-2.25,3.60)),tr@Vector((3.37,0,5.85)),2.38)
    underside=review('14   Reservoir undersides',station,tr@Vector((6.8,-1.3,2.05)),tr@Vector((3.38,0,5.37)),2.20)
bpy.context.window.scene=initial
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type!='VIEW_3D':continue
        space=area.spaces.active
        space.overlay.show_overlays=False
        space.shading.type='SOLID'
        space.shading.color_type='MATERIAL'
        space.shading.light='STUDIO'
        space.shading.show_cavity=True
        space.shading.cavity_type='WORLD'
        space.shading.show_specular_highlight=True
        space.clip_start=.01
        space.camera=initial.camera
        space.region_3d.view_location=(tr@Vector((3.37,0,5.85))) if maintenance_ports else (0,0,-3.35)
        space.region_3d.view_distance=2.38 if maintenance_ports else 7.8
        space.region_3d.view_rotation=initial.camera.rotation_euler.to_quaternion()
        space.region_3d.view_perspective='CAMERA'
        space.region_3d.view_camera_zoom=5
notes=bpy.data.texts.new('Read me - plenum draft')
notes.write('Select the numbered scenes at top right. 01 and 03 hide the roof and open the vessel. 02 isolates a pair. 04 is the editable full installation. 05 shows the catwalk with gas jackets hidden. 06 shows a section of the spider ring. Inspection scenes share mesh data with 04 but have independent object transforms. See the active scene scope for the connection variant. Hangers, fittings and insulation are graphic allowances only.')
if bottom:
    notes.write('\n07 isolates one station. 08 shows the two underside entries. 09 shows all twelve runs. 10 includes the fixed braces. Orange = salt, blue = gas. Review the local rise at each inlet and changes to the fixed supports and separator edges.')
if maintenance_ports:
    notes.write('\\n13 shows the reservoir bottom maintenance lines and 14 shows their sockets. Orange lines still serve the chamber bottoms. 11 shows the external valves and capped ports with external gas runs hidden. 12 omits the spider ring. Magenta identifies maintenance lines, red the valves, and gold the caps. Scene 07 traces a full pair. Scene 04 carries P&ID tags. A inner / B outer is provisional. Piping and hardware sizes are illustrative.')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/('WISTR-reservoir-maintenance.blend' if maintenance_ports else 'WISTR-bottom-feed.blend' if bottom else 'WISTR-hot-plenum.blend')),compress=True)
(out/'checks.json').write_text(json.dumps(dict(source=str(source.relative_to(ROOT)),sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    units='metres',reservoirs=len(bodies),diameter=.68,height=.89,modules=len(mods),gas_tubes=len(outside),salt_tubes=12,
    maintenance=dict(revision=pid['revision'],pid_sha256=pid_hash,connections=records,
        illustrative_od=service.RADIUS*2,assignment='Provisional A inner and B outer') if maintenance_ports else None,
    bottom_connections=len(lines),salt_od=.05,
    bottom_routes=[dict(reservoir=r.name,line=s.name,tank=t.name,pair=s['pair'],
        bottom_world_z=(s.matrix_world@Vector(s['connection_point'])).z,
        terminal_rise=feed.BASE-min(pt[2] for pt in s['centreline'])) for s,r,t in lines],
    seated_intersections=seat,raised_intersections=up,separator_sweep_step_degrees=1,separator_tube_intersections=arc,
    scope='Visual placement. Raw mesh surface checks for bodies and interior tubing against selected hardware, external gas tube pairs, and sector 3 separator sweep only. No hydraulic, thermal, structural or full installation clearance assessment.'),indent=2))
print('SAVED',flush=True)
for scene in ([initial,underside,valves,full_station,lower,plugview,array] if maintenance_ports else [initial,lower,array,framed] if bottom else [detail,pair,overview,maintenance,walkview]):
    if "--build-only" in sys.argv:break
    bpy.ops.render.render(scene=scene.name,write_still=True)
    print('RENDER',scene.name,flush=True)
