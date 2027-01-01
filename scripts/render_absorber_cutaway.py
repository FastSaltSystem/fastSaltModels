"""Visibility-only inspection of saved absorber geometry; no new equipment or routing."""
from pathlib import Path
import sys, json, hashlib
import bpy
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
from render_pms import text_on_camera
source=ROOT/'outputs/absorber-review/fast-salt-absorber-review.blend'
out=ROOT/'outputs/absorber-cutaway';out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(source))
s=bpy.context.scene
for c in bpy.data.collections:c.hide_render=False;c.hide_viewport=False

def enable(layer):
 layer.exclude=False;layer.hide_viewport=False
 for c in layer.children:enable(c)
enable(bpy.context.view_layer.layer_collection)
for o in bpy.data.objects:
 o.hide_render=True
 if o.type not in ('CAMERA','LIGHT'):o.hide_set(True)

def material(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=.55
 return m
orange=material('Inspection tank orange',(.65,.19,.035))
blue=material('Inspection existing tubes blue',(.035,.24,.48))
gray=material('Inspection core neutral',(.48,.54,.57))
silver=material('Inspection reflector neutral',(.66,.70,.73))

def reveal(o,m=None):
 o.hide_render=False;o.hide_viewport=False;o.hide_set(False)
 if m is not None:
  # Object-linked material avoids changing shared geometry or source materials.
  if not o.material_slots:o.data.materials.append(m)
  for slot in o.material_slots:slot.link='OBJECT';slot.material=m

direction=Vector((11,-17,0)).normalized()
shown=[]
for o in bpy.data.objects:
 n=o.name
 if o.type not in ('MESH','CURVE'):continue
 show=False;m=None
 if n.startswith('reactor.absorber_') and n.endswith('.rectangular_tank'):show=True;m=orange
 elif n.startswith('reactor.absorber_tubes_'):show=True;m=blue
 elif n.startswith('reactor.absorber_plug_'):show=True;m=silver
 elif n.startswith('reactor.sector_') and n.endswith('.bottom_reflector'):
  points=[o.matrix_world@Vector(v) for v in o.bound_box]
  if max(v.z for v in points)<-6.5:show=True;m=silver
 if show:reveal(o,m);shown.append(n)

# Copy the visible evaluated surfaces into a clean inspection scene. This
# excludes source collection instances, staging objects and old annotations.
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
copies=[]
for name in shown:
 original=bpy.data.objects[name]
 mesh=bpy.data.meshes.new_from_object(original.evaluated_get(deps),depsgraph=deps)
 obj=bpy.data.objects.new('Inspection.'+name,mesh)
 obj.matrix_world=original.matrix_world.copy()
 mesh.materials.clear()
 for slot in original.material_slots:
  if slot.material:mesh.materials.append(slot.material)
 copies.append((name,obj))
s=bpy.data.scenes.new('Absorber inspection only');bpy.context.window.scene=s
shown_objects={}
for name,obj in copies:s.collection.objects.link(obj);shown_objects[name]=obj

col=bpy.data.collections.new('Absorber inspection presentation');s.collection.children.link(col)
camdata=bpy.data.cameras.new('Absorber cutaway');cam=bpy.data.objects.new('Absorber cutaway',camdata);col.objects.link(cam)
cam.location=(11,-17,7);target=Vector((0,0,-4.55));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camdata.type='ORTHO';camdata.ortho_scale=12.5;s.camera=cam
for name,loc,energy,size in [('Key',(3,-8,8),2000,7),('Fill',(-7,-1,2),1300,6),('Rim',(3,6,6),2200,6)]:
 d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;o=bpy.data.objects.new('Inspection '+name,d);col.objects.link(o);o.location=loc;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
s.world=bpy.data.worlds.new('Inspection world');s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs[0].default_value=(.88,.92,.96,1);s.world.node_tree.nodes['Background'].inputs[1].default_value=.8
s.render.engine='CYCLES';s.cycles.samples=24;s.cycles.use_denoising=True
s.render.resolution_x=1600;s.render.resolution_y=1250;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.film_transparent=False
s.view_settings.view_transform='AgX'
texts=[]
def label(name,body,x,y,size,color='#233747'):
 o=text_on_camera(name,body,x,y,size,cam,col,color);texts.append(o);return o
title=label('Title','ABSORBER TANKS | Existing model cut-away',-5.75,4.30,.30)
sub=label('Subtitle','Core and vessel hidden; existing bottom reflectors retained for context',-5.75,3.85,.19)
label('Legend tanks','ORANGE  Tank envelopes',-5.75,-3.45,.19,'#A44919')
label('Legend tubes','BLUE  Existing tubes to the spider plugs',-5.75,-3.80,.19,'#165087')
label('Limit1','Tank partitions are not modeled. Existing tubes still terminate at tank tops.',-5.75,-4.20,.18)
label('Limit2','External bottom-feed routes are absent. This view preserves the saved geometry.',-5.75,-4.52,.18)
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_floor=False;area.spaces.active.shading.color_type='MATERIAL'
s.render.filepath=str(out/'absorber-core-cutaway.png')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'absorber-core-cutaway.blend'))
bpy.ops.render.render(write_still=True)
# Second inspection view isolates one existing tank and its original tubes.
for n in shown:
 o=shown_objects[n]
 if not n.startswith(('reactor.absorber_1.','reactor.absorber_tubes_1.','reactor.absorber_plug_1.')):o.hide_render=True
cam.location=(10,-12,3);target=Vector((1.2,1.2,-4.45));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
title.data.body='ONE ABSORBER TANK | Existing connection detail'
sub.data.body='Isolated from the same saved scene; no tube paths added or modified'
for o in texts:
 if o.name.startswith(('Limit1','Limit2')):o.hide_render=True
s.render.filepath=str(out/'absorber-tank-connections.png');bpy.ops.render.render(write_still=True)
(out/'view-record.json').write_text(json.dumps({'source':str(source.relative_to(ROOT)),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'overview_visible_objects':shown,'changes':'Visibility, inspection materials, camera, lighting and annotations only. Geometry and routes unchanged.'},indent=2)+'\n')
print('ABSORBER_INSPECTION_COMPLETE')
