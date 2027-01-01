"""Inspect existing fuel-maintenance surfaces and names; no engineering changes."""
from pathlib import Path
import sys, json, hashlib, re
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
from render_pms import text_on_camera
source=ROOT/'outputs/absorber-review/fast-salt-absorber-review.blend'
out=ROOT/'outputs/fuel-maintenance-review';out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
for c in bpy.data.collections:c.hide_render=False;c.hide_viewport=False

def enable(layer):
 layer.exclude=False;layer.hide_viewport=False
 for child in layer.children:enable(child)
enable(bpy.context.view_layer.layer_collection)
selected=[]
for o in bpy.data.objects:
 n=o.name
 keep=n.startswith(('equipment.fuel_storage_','equipment.fuel_pressure_server_','connections.fuel_services.','site.fuel_pressure.','site.offgas_gas_supply.','reactor.vessel.','reactor.sector_plug_'))
 if n.startswith('site.salt_distribution.') and 'coolant' not in n:keep=True
 if keep and o.type in ('MESH','CURVE') and not o.get('utility_opening_tool'):
  o.hide_viewport=False;o.hide_set(False);selected.append(o)
bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
objects={};centers={}
for original in selected:
 mesh=bpy.data.meshes.new_from_object(original.evaluated_get(deps),depsgraph=deps)
 ob=bpy.data.objects.new('Review.'+original.name,mesh);ob.matrix_world=original.matrix_world.copy()
 mesh.materials.clear()
 for slot in original.material_slots:
  if slot.material:mesh.materials.append(slot.material)
 objects[original.name]=ob
 centers[original.name]=sum((original.matrix_world@Vector(q) for q in original.bound_box),Vector())/8
s=bpy.data.scenes.new('Fuel maintenance inspection');bpy.context.window.scene=s
for o in objects.values():s.collection.objects.link(o)
col=bpy.data.collections.new('Fuel review annotations');s.collection.children.link(col)
d=bpy.data.cameras.new('Fuel review camera');cam=bpy.data.objects.new('Fuel review camera',d);col.objects.link(cam);d.type='ORTHO';s.camera=cam
s.world=bpy.data.worlds.new('Fuel review studio');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.85,.90,.95,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.7
for name,loc,power,size in [('Key',(5,-10,25),10000,18),('Fill',(-20,5,20),8000,15),('Rim',(10,25,20),12000,15)]:
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.size=size;o=bpy.data.objects.new(name,data);col.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,4,-6))-o.location).to_track_quat('-Z','Y').to_euler()
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True;s.render.resolution_x=1800;s.render.resolution_y=1450;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX'

def aim(loc,target,scale):
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();d.ortho_scale=scale;bpy.context.view_layer.update()
def title(name,body,x,y,size):return text_on_camera(name,body,x,y,size,cam,col)
aim((32,-48,62),(0,5,-5.7),59)
labels=[]
labels.append(title('Fuel review title','FUEL MAINTENANCE | Existing layout',-27,21.5,1.05))
labels.append(title('Fuel review subtitle','Six tanks, three pressure servers; unrelated equipment hidden',-27,19.7,.60))
labels.append(title('Fuel review footer','Saved routes and equipment envelopes only. No geometry or connection changes.',-27,-22,.55))
for i in range(1,7):
 center=centers[f'equipment.fuel_storage_{i}.closed_tank']
 local=cam.rotation_euler.to_quaternion().inverted()@(center-cam.location)
 labels.append(title('Tank label '+str(i),'F'+str(i),local.x-.45,local.y+1.1,.65))
s.render.filepath=str(out/'fuel-maintenance-overview.png')
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'fuel-maintenance-review.blend'))
bpy.ops.render.render(write_still=True)
# Show one existing tank pair and its server, using the retained source geometry.
for name,o in objects.items():
 o.hide_render=not name.startswith(('equipment.fuel_storage_1.','equipment.fuel_storage_2.','equipment.fuel_pressure_server_1.','site.fuel_pressure.server_1_tank_'))
for o in labels:o.hide_render=True
# Position follows the existing detail camera direction, centered on this pair.
aim((-8,0,3),(-6.5,9.3,-6.0),16)
title('Pair title','F1 / F2 | Existing pressure-server connections',-7.3,5.5,.39)
title('Pair subtitle','Blue supply-gas and purple off-gas lines; other services hidden',-7.3,4.85,.23)
title('Pair footer','Tank and server interiors are not represented.',-7.3,-5.7,.24)
s.render.filepath=str(out/'fuel-maintenance-pair.png');bpy.ops.render.render(write_still=True)
names=list(objects)
record={'source':str(source.relative_to(ROOT)),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scope':'Existing object inventory and visualization only; no capacity, pressure, flow, clearance or process validation.', 'inventory':{'maintenance_tank_exteriors':len([n for n in names if re.fullmatch(r'equipment\.fuel_storage_\d+\.closed_tank',n)]),'pressure_server_groups':len({n.split('.')[1] for n in names if n.startswith('equipment.fuel_pressure_server_')}),'sector_bundle_envelopes':len([n for n in names if re.fullmatch(r'connections\.fuel_services\.sector_\d+\.heated_bundle',n)]),'tank_gas_tubes':len([n for n in names if re.fullmatch(r'site\.fuel_pressure\.server_\d+_tank_\d+_(supply|return)',n)])},'visible_source_objects':names}
(out/'review-record.json').write_text(json.dumps(record,indent=2)+'\n')
print('FUEL_REVIEW_COMPLETE',record['inventory'])
