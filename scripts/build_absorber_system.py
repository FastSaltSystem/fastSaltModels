"""Build the complete installed absorber assembly directly from Python and P&ID tags."""
import argparse
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/f) for f in ('scripts','src','models')]
import wistr_reactor as reactor
import absorber_layout as layout
from textual_graphics.blender_detail import add_detail_argument, save_model
from textual_graphics.static_scene import SceneBuilder
from textual_graphics import reactor_geometry as geo
from textual_graphics.reactor_tubing import build_absorber_tubing
from textual_graphics.reactor_plugs import build_absorber_plugs
from textual_graphics.installation_catwalk import build_module
from textual_graphics.building_hardware import palette as building_palette
from absorber_equipment import build_equipment
from absorber_network import build_network
from absorber_interface import category, labels, GROUPS, INTERNAL
import absorber_maintenance as service
from plant_geometry import group, fitted_view

D = bpy.data
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = ROOT/'outputs/absorber-system'
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
source = win.scene
b = SceneBuilder()
geo.palette(b)
b.material('plug_steel','#66818D',metallic=.6,roughness=.3)
b.material('plug_seal','#C08A4B',metallic=.7,roughness=.3)
d = reactor.dimensions()
# The spider supplies the fastener seating surfaces. Only absorber hardware is exported.
geo.build_spider(b,reactor,d)
geo.build_separator_supports(b,reactor,d)
for i in range(6):
    geo.build_absorber_tank(b,reactor,d,i)
    # Retain the historical socket mesh origin used in the maintenance study.
    D.objects[f'reactor.absorber_{i+1}.rectangular_tank'].location.z = 2.725
build_absorber_tubing(b,reactor,d,interfaces_only=True)
build_absorber_plugs(b,reactor,d)
datum = b.assembly('equipment.reactor_vessel','Datum',(0,0,layout.ORIGIN_Z),layout.ROTATION)
for ob in b.assemblies.values():
    if ob != datum and ob.parent is None:
        ob.parent = datum
building_palette(b)
b.material('catwalk_frame','#536774',metallic=.5,roughness=.4)
mods = []
for i in range(6):
    for sign,pair in ((-1,'centre'),(1,'outer')):
        angle = layout.ROTATION+i*60+sign*layout.ABSORBER_RESERVOIRS['module_angle_offset']
        mods.append(build_module(b,layout,len(mods)+1,i+1,pair,angle,'equipment.reactor_catwalk'))
bpy.context.view_layer.update()
pid,pid_hash = service.tags()
parts = build_equipment(b,source,mods,bottom=True,maintenance_ports=True,pid=pid)

# Freeze the installed pose in world coordinates as in the reference site.
scene = D.scenes.new('Assembly')
groups = {k:group(n) for k,n in GROUPS.items()}
for c in groups.values():
    scene.collection.children.link(c)
dg = bpy.context.evaluated_depsgraph_get()
baked = {}
for ob in list(source.objects):
    key = category(ob.name)
    if ob.type != 'MESH' or not key:
        continue
    mesh = D.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
    mesh.transform(ob.matrix_world)
    mesh.update()
    obj = D.objects.new('tmp',mesh)
    # The Compact exporter recognizes fixed swept pipes by their original ID.
    obj['source_id'] = ob.name
    for prop in ('pid_tag','service','pair','absorber_number','scope','from','to','reservoir','receiver'):
        if prop in ob:
            obj[prop] = ob[prop]
    groups[key].objects.link(obj)
    baked[ob.name] = obj
win.scene = scene
D.scenes.remove(source)
D.orphans_purge(do_recursive=True)
for name,obj in baked.items():
    obj.name = name
bpy.context.view_layer.update()
network,pipes,modules,headers,connections,touch,crossings = build_network(scene,pid,list(baked.values()))
for obj in network:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    groups['Distribution'].objects.link(obj)
    baked[obj.name] = obj
for obj in baked.values():
    obj.data.name = 'tmp'
for name,obj in baked.items():
    obj.name,obj.data.name = labels(name)
    assert (obj.name,obj.data.name)==labels(name)
    obj['absorber_finish'] = obj.active_material.name
counts = {k:len(c.objects) for k,c in groups.items()}
print(counts,flush=True)
assert len(baked)==850 and sum(counts[k] for k in INTERNAL)==174
assert counts['Tanks']==6 and len(parts.bodies)==12
(out/'checks.json').write_text(json.dumps(dict(groups=counts,meshes=len(baked),pid_sha256=pid_hash,
    receivers=counts['Tanks'],reservoirs=len(parts.bodies),modules=len(modules),
    branches=connections,module_contacts=len(touch),fitting_contacts=len(crossings)),indent=2)+'\n')
shots = []
fitted_view(shots,'01 | Absorber system','overview',[c for k,c in groups.items() if k!='Distribution'],(.4,-1,.6))
fitted_view(shots,'02 | Internal tanks and reservoirs','interior',[groups[k] for k in INTERNAL],(.32,-1,.72))
fitted_view(shots,'03 | Complete services','services',list(groups.values()),(1,-.55,.65))
# A shared-object inspection view keeps both reservoirs and their tank visible.
station = group('Review | Tank 1 and reservoirs')
for name,ob in baked.items():
    if name.startswith(('reactor.absorber_1.', 'reactor.absorber_tubes_1.',
                        'reactor.separator_supports.absorber_1_', 'equipment.absorber_reservoir_1.',
                        'equipment.absorber_reservoir_2.', 'maintenance.station_1.',
                        'reactor.absorber_plug_1.', 'reactor.absorber_plug_fasteners_1.')):
        station.objects.link(ob)
fitted_view(shots,'04 | One tank and two reservoirs','station',[station],(1,-.45,.28),1650,1420)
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
save_model(out/'WISTR-absorber-system.blend',args.detail,intermediate=True)
if not args.build_only:
    for sc,key in shots:
        win.scene = sc
        sc.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
