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
from textual_graphics.installation_piping import fillet_path, shell_mesh
from textual_graphics.installation_bundles import jacket, fixed_frames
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
for name, color in [('reservoir','#139B92'),('edge','#0A5E63'),('rim','#92B7BB'),
                    ('gas','#2086DD'),('salt','#EF862C'),('jacket','#7999B2'),
                    ('light','#E0E8EB'),('plug','#EAB354')]:
    b.material(name,color,metallic=.23,roughness=.34)
b.materials['absorber_jacket']=b.materials['jacket']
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

def ring(name,parent,x,y,z0,z1,ri,ro,mat):
    obj=b.annulus(name,parent,ri,ro,z0,z1,mat,steps=64)
    obj.location=(x,y,0)
    return obj

def lathe(parent):
    # Rounded shoulder and shallow ends inside the 680 x 890 mm visual envelope.
    profile=[(.065,0),(.257,.008),(.301,.016),(.322,.025),(.334,.04),(.34,.060),
             (.34,.830),(.334,.85),(.322,.865),(.301,.874),(.257,.882),(.065,.89)]
    if maintenance_ports:
        # Central socket recess for the separate maintenance line.
        bore=service.RADIUS-.002
        profile=[(bore,.032),(bore,0)]+profile
    n=80
    pts=[(r*math.cos(math.tau*i/n),r*math.sin(math.tau*i/n),z) for r,z in profile for i in range(n)]
    faces=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i)
           for k in range(len(profile)-1) for i in range(n)]
    faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))])
    body=b.mesh('body',parent,pts,faces,'reservoir')
    for p in body.data.polygons:p.use_smooth=len(p.vertices)==4
    closed_mesh(body)
    for j,z in enumerate((.072,.801)):
        ring('band_'+str(j),parent,0,0,z,z+.017,.337,.341,'rim')
    for side in (-1,1):
        b.box('hanger_'+str(side),parent,(.06,.072,.098),(side*.18,0,.919),'rim',.005)
        b.box('shoe_'+str(side),parent,(.10,.103,.012),(side*.18,0,.974),'edge',.003)
    return body

def resize(obj,x,y,rad,scale):
    # Preserve the original six-bolt stepped plug and shrink only the two oversize bores.
    if obj.data.users>1:obj.data=obj.data.copy()
    count=0
    for v in obj.data.vertices:
        if abs(math.hypot(v.co.x-x,v.co.y-y)-rad)<.00002:
            v.co.x=x+scale*(v.co.x-x)
            v.co.y=y+scale*(v.co.y-y)
            count+=1
    assert count>=32,(obj.name,count)
    obj.data.update()
    closed_mesh(obj)

def pipe(parent,name,controls,service,bend=.05):
    path=fillet_path(controls,bend)[0]
    rad=.025 if service=='salt' else .0125
    ob=shell_mesh(b,name,parent,path,rad,rad-.002,service)
    ob['service']=service
    ob['centreline']=[list(p) for p in path]
    ob['outside_diameter']=2*rad
    ob['termination']=list(path[-1])
    ob['connection_point']=list(path[0])
    closed_mesh(ob)
    return ob,path

def assembly(name,category,tr):
    root=b.assembly(name,category)
    root.matrix_world=tr
    return root

def color(obj,name):
    for m in obj.material_slots:
        m.link='OBJECT'
        m.material=b.materials[name]

lines=[];strips=[];inlets=[]
equipment=[];new_parts=[]
if maintenance_ports:
    site['draft_scope']='Rev D reservoir maintenance connections. Illustrative hardware and provisional A/B positions.'
    service.setup(b)
bodies=[];inside=[];outside=[];pair_detail=[];junctions=[]
for i in range(1,7):
    root=O[f'reactor.absorber_tubes_{i}']
    tr=root.matrix_world.copy()
    inv=tr.inverted()
    assert abs(tr.translation.z+8.32)<1e-5
    if bottom:
        receiver,strip=feed.prepare(b,O,root,i)
        strips.append(strip)
    plug=O[f'reactor.absorber_plug_{i}']
    body=O[plug.name+'.stepped_body']
    color(body,'plug')
    plug['maintenance_sequence']='Study only. Connections and reservoir supports require review before removing the spider.'
    plug['service']='Four gas passages only'
    if i==1:pair_detail.extend(plug.children)
    ext=assembly(f'gas.station_{i}','Absorber service piping',tr)
    wraps=assembly(f'gas.sleeves_{i}','Gas jackets',tr)
    for j in (1,3):
        y=(j-1.5)*.06
        resize(body,3.53,y,.0255,.013/.0255)
        weld=O[plug.name+f'.tube_{j+1}_seal_weld']
        weld.scale.x=weld.scale.y=.5
    for pair,sign in [('centre',-1),('outer',1)]:
        idx=(i-1)*2+(1 if sign<0 else 2)
        mod=mods[idx-1]
        tank=b.assembly(f'equipment.absorber_reservoir_{idx}','Absorber reservoirs',(3.325,sign*.535,5.32))
        tank.parent=root
        tank['absorber_number']=i
        tank['pair']=pair
        tank['scope']='Internal reservoir envelope, nominal 680 mm OD x 890 mm high'
        bodies.append(lathe(tank))
        if i==1:pair_detail.extend(tank.children)
        # Local chamber positions come from the original visual model.
        for suffix in ('a','b'):
            old=O[root.name+'.'+pair+'_'+suffix]
            x=old['connection_point'][0]
            level=old['floor_run_height']
            bpy.data.objects.remove(old,do_unlink=True)
            prefix=[(x,0,4.70),(x,0,level)]
            if suffix=='b':
                if bottom:
                    prefix,level=feed.route(pair,x)
                parts=[(3.37,0,level),(3.45,sign*.068,level),(3.45,sign*.068,5.270),
                       (3.45,sign*.535,5.270),(3.45,sign*.535,5.337)]
                salt,path=pipe(root,pair+'_salt',prefix+parts,'salt',.048 if bottom else .065)
                salt['pair']=pair
                if bottom:
                    salt['scope']='External bottom feed with short return bend under the tank'
                    salt['reservoir']=tank.name
                    salt['receiver']=receiver.name
                    lines.append((salt,tank,receiver))
                    inlet=ring(pair+'_inlet',root,x,0,feed.BASE-.012,feed.BASE,.025,.031,'edge')
                    inlets.append(inlet)
                    if i==1:pair_detail.append(inlet)
                else:
                    salt['scope']='Ends at existing chamber-top placeholder'
                inside.append(salt)
                ring('salt_collar',tank,.125,0,-.023,.023,.025,.041,'edge')
            else:
                parts=[(3.35,0,level),(3.445,sign*.03,level),(3.53,sign*.03,level),(3.53,sign*.03,6.67)]
                vent,path=pipe(root,pair+'_chamber_gas',prefix+parts,'gas')
                vent['pair']=pair
                inside.append(vent)
        head,path=pipe(root,pair+'_reservoir_gas',[(3.53,sign*.267,6.09),(3.53,sign*.09,6.09),
                                                  (3.53,sign*.09,6.67)],'gas',.041)
        inside.append(head)
        # Both gas services continue through the existing removable plug into the under-cover channel.
        for ob,offset,tag in [(vent,.03,'chamber'),(head,.09,'reservoir')]:
            y=sign*offset
            side=sign*(.15+offset)
            foot=inv @ (mod.matrix_world @ Vector((0,sign*(offset-.06),.12)))
            start=Vector(ob['termination'])
            points=[start,(3.53,y,6.81),(3.92,side,6.85),(5.4,side,7.01),
                    (5.58,side,6.80),(foot.x,foot.y,6.80),foot]
            dest,path=pipe(ext,pair+'_'+tag,points,'gas',.09)
            dest['module']=mod.name
            dest['source']=ob.name
            dest['electrical_resistance_tape']=False
            outside.append(dest)
            junctions.append((ob,dest,mod))
            ring(pair+'_'+tag+'_union',ext,3.53,y,6.68,6.71,.0125,.0205,'rim')
            if i==1:pair_detail.append(dest)
            if tag=='reservoir':
                # Jacket the gas pair together, leaving the actual disconnects visible.
                mid=inv @ (mod.matrix_world @ Vector((0,0,.12)))
                pts=fillet_path([(3.92,.21*sign,6.85),(5.4,.21*sign,7.01),(5.58,.21*sign,6.8),
                                 (mid.x,mid.y,6.8),mid],.09)[0]
                sleeve,_=jacket(b,pair+'_gas_jacket',wraps,pts,.052,.048,.034)
                sleeve['scope']='Shared unheated gas insulation, illustrative'
        if i==1:pair_detail.extend([salt,vent,head])
    if maintenance_ports:
        added=service.add(b,root,i,pid,bodies[-2:],plug,body,ring)
        equipment.extend(added)
        for _,_,_,group in added:
            new_parts.extend(group)
            if i==1:pair_detail.extend(group)
    boot=fillet_path([(3.53,0,6.72),(3.53,0,6.81),(3.92,0,6.85)],.065)[0]
    sleeve,_=jacket(b,'plug_cover',wraps,boot,.274,.028,.045,fixed_frames(boot,Vector((0,1,0))))
    sleeve['scope']='Removable gas service cover'
    if i==1:pair_detail.extend([o for o in ext.children if o.name.endswith('_union')])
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
                         'Sector tube plugs','Core sectors','Reflector lifting points','Spider','Cap pieces')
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
          'Maintenance locks','Core sectors','Spider','Cap pieces','Side connections','Sector tube plugs','Core tubing',
          'Reflector lifting points','Absorber modules','Reactor catwalk','Gas jackets','Absorber tanks','Four-bar hardware'):
    b.collections[c].hide_viewport=False
    b.collections[c].hide_render=False
pose(False)
assert len(bodies)==12 and len(inside)==36 and len(outside)==24
assert len([o for o in inside if o['service']=='salt'])==12
for o in inside:
    if o['service']=='salt':assert max(p[2] for p in o['centreline'])<6.3
for a,d,m in junctions:
    assert a['service']==d['service']=='gas'
    assert abs(a['outside_diameter']-.025)<1e-6
    assert (a.matrix_world@Vector(a['termination'])-d.matrix_world@Vector(d['connection_point'])).length<1e-5
    end=m.matrix_world.inverted()@(d.matrix_world@Vector(d['termination']))
    assert abs(end.z-.12)<1e-5 and abs(end.y)<.031 and abs(end.x)<1e-5
    plugbody=O['reactor.absorber_plug_'+str(a.parent['absorber_number'])+'.stepped_body']
    origin=Vector(a['termination'])
    assert not plugbody.ray_cast(origin,Vector((0,0,-1)),distance=.5)[0]
if bottom:feed.verify(lines)
if maintenance_ports:records=service.validate(equipment)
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
                'Core sectors','Core tubing','Sector tube plugs','Maintenance locks',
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
    bpy.ops.render.render(scene=scene.name,write_still=True)
    print('RENDER',scene.name,flush=True)
