"""Build the installed D-096 fuel maintenance assembly from source and P&ID tags."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import tomllib

import bpy
from mathutils import Vector as V, Matrix, Euler

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/f) for f in ('scripts','src','models')]
import wistr_site as site
import wistr_reactor as reactor
from absorber_layout import ORIGIN_Z, ROTATION
from textual_graphics.static_scene import SceneBuilder
from textual_graphics.blender_detail import add_detail_argument, save_model
from textual_graphics.installation_piping import fillet_path, shell_vertices
from textual_graphics.installation_bundles import frames
from textual_graphics.site_salt_distribution import fuel_bundle
from plant_geometry import group, fitted_view
from fuel_equipment import make_equipment
from fuel_tanks import build_tanks
from fuel_gas import build_gas
from fuel_pairs import build_pairs
from fuel_tank_air import build_air
from fuel_mounts import place_units
from fuel_interface import category, circuits, GROUPS

D = bpy.data
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = ROOT/'outputs/fuel-maintenance'
out.mkdir(exist_ok=True, parents=True)
pid = (ROOT.parent/'fastSalt/design/pids/fuel-maintenance/pid.toml').read_bytes()
spec = tomllib.loads(pid.decode())
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
source = win.scene
b = SceneBuilder()


def distributor(b):
    cfg=site.SALT_DISTRIBUTION
    floor=site.PAD_Z
    root=b.assembly('site.salt_distribution','Salt storage distribution')
    b.material('rail','#768895',metallic=.5,roughness=.28)
    b.material('fuel_supply','#BE9140',metallic=.2,roughness=.4)
    b.material('fuel_return','#BB556C',metallic=.2,roughness=.4)
    x,y,z=cfg['valve_box_centre'];dx,dy,dz=cfg['valve_box_size']
    b.box('valve_box_removable_lid',root,(dx+.06,dy+.06,.06),(x,y,z+dz/2+.03),'rail',.025)
    for yy in (y-dy/2+.2,y+dy/2-.2):
        b.box('valve_box_skid'+str(yy),root,(dx+.12,.12,.08),(x,yy,floor+.04),'rail')
    for key,color,metal in [('fuel_bundle_cladding','#BCC5CC',.65),('fuel_bundle_insulation','#E3D7B7',0),('fuel_trace','#A25835',.5)]:
        b.material(key,color,metallic=metal,roughness=.4)
    z = floor
    entry=fuel_bundle(b,root,'refiner_to_distributor',[
        (7.5,21.225,z+.70),(7.5,20.7,z+.70),(7.5,20.7,-5.35),(4.55,20.7,-5.35),
        (4.55,20.7,z+4.55),(4.55,16.5,z+4.55),(4.55,16.5,z+.18),(0,16.5,z+.18),(0,10.6,z+.18)],site)
    last = entry['controls'][-3:]
    for i,(u,v) in enumerate(zip(last,last[1:]),7):
        mid=(V(u)+V(v))/2
        h=mid.z-entry['outside_envelope_m']/2-floor
        b.box(f'cladding_saddle_{i}',root,(.18,.18,h),(mid.x,mid.y,floor+h/2),'rail',.015)


def plug_heads():
    heads = {}
    top = reactor.dimensions()['top_z']+.15+reactor.PRESENTATION['cap_thickness']+reactor.CORE_TUBES['above_cap']
    def rotation(a):
        return Euler((0,0,math.radians(a))).to_matrix().to_4x4()
    origin = Matrix.Translation((0,0,ORIGIN_Z)) @ rotation(ROTATION)
    for i in range(1,7):
        tr = origin @ rotation((i-1)*60)
        start,end = [tr @ V((x,.50,0)) for x in (2.60,4.23)]
        start.z = end.z = -1.455
        # The first tangent is set by the fillet at the old bundle exit.
        bend=tr @ V((5.05,.50,0))
        bend.z=-1.85
        path=fillet_path([start,end,bend],.25)[0]
        ff=frames(path)
        for j in range(3):
            for kind,connection,h in [('fuel','bottom',-.055),('gas','top',.055)]:
                source=tr @ V((*reactor.core_tube_terminal(j,connection),top))
                members=[p+side*((j-1)*.09)+up*h for p,(side,up) in zip(path[:2],ff)]
                member=members[0]
                head=fillet_path([source,V((source.x,source.y,member.z)),member],.09)[0]
                # The curved study recovers its centreline from opposite vertices
                # on the original plug-end mesh. Keep that float32 convention.
                r=.025 if kind=='fuel' else .0125
                vs=shell_vertices(head+[members[1]],r,r-.002)
                heads[i,j,kind]=[(vs[k]+vs[k+24])/2 for k in range(0,len(head)*96,96)]
    return heads


def port(key):
    # Endpoints at the shared building services boundary in world coordinates.
    terminals = {'supply':(-3.5,21.80000114440918,-6.900001049041748),'offgas':(-1,21.75,-6.5)}
    return 'site.fuel_pressure.'+key+'_common',[V(terminals[key])]


distributor(b)
equipment = make_equipment(source,spec)
rows = circuits(spec)
targets = {}
for unit in spec['pressure_units']:
    i = unit['unit']
    targets[i] = sorted(unit['sectors'])
    angle,side = [(120,1),(240,-1),(0,1)][i-1]
    a=math.radians(angle)
    position=(10.5*math.cos(a)-side*2.7*math.sin(a),10.5*math.sin(a)+side*2.7*math.cos(a),site.PAD_Z)
    server=b.assembly(unit['server_3d'],'Fuel pressure servers',position,angle)
    b.box('foot',server,(.95,.95,.08),(0,0,.04),'rail',.02)
    bpy.context.view_layer.update()
    equipment.state.T = server.matrix_world.copy()
    equipment.group(f'P{i} shared gas unit')
    equipment.build_server(unit,server.name)
equipment.build_distributor()
bpy.context.view_layer.update()
scene = D.scenes.new('Assembly')
dg = bpy.context.evaluated_depsgraph_get()
baked = {}
for ob in source.objects:
    if ob.type=='EMPTY':
        continue
    mesh = D.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
    mesh.transform(ob.matrix_world)
    mesh.update()
    obj = D.objects.new('tmp',mesh)
    obj['source_id'] = ob.name
    obj['group'] = ob.users_collection[0].name
    for prop in ('pid_tag','scope','service','heat_traced'):
        if prop in ob:
            obj[prop] = ob[prop]
    scene.collection.objects.link(obj)
    baked[ob.name] = (obj,ob.type)
win.scene = scene
D.scenes.remove(source)
D.orphans_purge(do_recursive=True)
for name,(obj,kind) in baked.items():
    obj.name = name
bpy.context.view_layer.update()
# Retain the Blender precision of the original vessel and storage envelope
# datums. The tall tank transformation replaces the historical box envelope.
floor = -8.399999618530273
tanks = build_tanks(scene,dict(circuits=rows),3.270000155241843,floor,23.625000417232513,heads=plug_heads())
study = dict(tanks=tanks.tank_report,lengths=tanks.runs,tank_inner_m=tanks.inner,
             tank_outer_m=tanks.outer,top_m=tanks.top,bottom_m=floor)
for ob in tanks.all_parts:
    ob['source_id'] = ob.name
    ob['group'] = 'Storage %02d'%ob['sector']
mounts = place_units(scene,study,targets,lambda:[o for o,t in baked.values()])
build_gas(scene,targets,port)
bpy.context.view_layer.update()
pairs = build_pairs(scene,study)
bpy.context.view_layer.update()
air = build_air(scene,study)
bpy.context.view_layer.update()
groups = {k:group(n) for k,n in GROUPS.items()}
parts = {}


def order(ob):
    # The numeric header suffixes were allocated along the arc.
    if '.header.' in ob.name:
        prefix,angle = ob.name.split('.header.')
        return prefix+'.header.'+format(float(angle),'06.1f')
    return ob.name


for ob in sorted(scene.objects,key=order):
    if ob.type!='MESH':
        continue
    n = ob.name
    key = category(n)
    assert key,n
    obj = ob.copy()
    if n.startswith('G-FM-C'):
        obj.data.materials.clear()
        obj.data.materials.append(air.mats['shaft'])
    obj.hide_render = obj.hide_viewport = False
    groups[key].objects.link(obj)
    parts[n] = obj
    if n.startswith(('site.','equipment.')):
        if '.jacket_band' in n:
            prefix,_,idx=n.partition('.jacket_band')
            obj.name=f'{prefix}.jacket_band.{int(idx.lstrip(".") or 0)+26:03}'
        else:
            obj.name=n.rsplit('.',1)[0]+'.002' if 'valve_box_skid' in n else n+'.002'
for n,ob in parts.items():
    # Retain the air hardware IDs assigned by the original tank builder.
    if '.air.' not in n:
        ob.data.name='tmp'
for n,obj in parts.items():
    mesh = n
    if n in baked:
        mesh=n.removeprefix('FM.')+('.001' if baked[n][1]=='MESH' or n.startswith('site.') else '')
        if '.jacket_band' in n:
            prefix,_,idx=n.partition('.jacket_band')
            mesh=f'{prefix}.jacket_band.{int(idx.lstrip(".") or 0)+1:03}'
        elif n.endswith(('.cladding','.insulation')):
            mesh=n+'.002'
    elif '.air.' in n:
        mesh=obj.data.name
    elif n.endswith('.floor'):
        mesh+='.002'
    elif n.endswith(('.lid','.outer','.end')) or n.startswith('US-FM-'):
        mesh+='.001'
    if 'valve_box_skid' in n:
        mesh=n.rsplit('.',1)[0]+'.001'
    obj.data.name=mesh
    finish = obj.active_material.name
    if finish=='rail':
        finish = 'rail.001' if '.jacket_band' in n else 'rail.002'
    obj['fuel_finish']=finish
counts = {k:len(c.objects) for k,c in groups.items()}
assert len(parts)==sum(counts.values())==1093, counts
assert len(rows)==18 and len(study['tanks'])==len(pairs.routes)==6
assert len(mounts.units)==3 and len(air.tubes)==72
for row in rows:
    for key in ('transfer_line','high_point_sensor'):
        assert parts[row[key]]['pid_tag']==row[key]
assert targets=={1:[2,3],2:[4,5],3:[1,6]}, targets
print(counts,len(parts),flush=True)
(out/'checks.json').write_text(json.dumps(dict(groups=counts,meshes=len(parts),
    pid_sha256=hashlib.sha256(pid).hexdigest(),tanks=len(study['tanks']),circuits=len(rows),
    pressure_units=len(mounts.units),pairs=len(pairs.routes),air_tubes=len(air.tubes)),indent=2)+'\n')
shots = []
overview = group('Review | Local services')
for name,ob in parts.items():
    key = category(name)
    if key in ('Storage','Air','Transfer','Pressure') or (
            key=='Gas' and name.startswith(('P1.', 'P2.', 'P3.', 'TK-FM-'))):
        overview.objects.link(ob)
fitted_view(shots,'01 | Fuel maintenance','overview',[overview],(.4,-1,.62))
fitted_view(shots,'02 | Complete services','services',list(groups.values()),(1,-.55,.65))
station = group('Review | Tank 1')
for name,ob in parts.items():
    if (name.startswith('TK-FM-01.') and category(name) in ('Storage','Air')) or ob.get('sector')==1:
        station.objects.link(ob)
fitted_view(shots,'03 | One tank','tank',[station],(1,.65,.45),1650,1420)
cut = group('Review | Tank 1 cutaway')
for ob in station.objects:
    if category(ob.name) in ('Air','Transfer') or ob.name.startswith((
            'TK-FM-01.floor','TK-FM-01.partition','TK-FM-01.back')):
        cut.objects.link(ob)
fitted_view(shots,'04 | Tank cutaway','cutaway',[cut],(.65,1,.42),1650,1420)
win.scene = shots[0][0]
D.scenes.remove(scene)
D.orphans_purge(do_recursive=True)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.clip_end = 600
        sp.use_local_camera = False
        sp.shading.type = 'SOLID'
        sp.shading.color_type = 'MATERIAL'
        sp.region_3d.view_location = (0,0,-5)
        sp.region_3d.view_distance = 15
        sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
save_model(out/'WISTR-fuel-maintenance.blend',args.detail,intermediate=True)
if not args.build_only:
    for sc,key in shots:
        win.scene = sc
        sc.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
