"""Fit D-093 panels and covers to the installed gallery. See docs/insulation-fit.md."""
from pathlib import Path
import json
import tomllib

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
src = ROOT/'outputs'
out = src/'insulation-fit'
out.mkdir(exist_ok=True)
basis = tomllib.loads((ROOT.parent/'fastSalt/design/engineering/insulation.toml').read_text())
g = basis['generator']
depth = (g['end_wool_mm']+g['end_facings_total_mm'])/1000
assert .13 < depth < .465
bpy.ops.wm.open_mainfile(filepath=str(src/'gallery-pumps/WISTR-gallery-pumps.blend'), load_ui=False)
win = bpy.context.window
D = bpy.data
O, C = D.objects, D.collections
site = D.scenes['11 | Full installation']
win.scene = site
vessel = C['Current vessel, well, catwalk and fixed services']
old = [o for o in vessel.objects if o.name.startswith(('Cover 0','Insulation '))]
assert len(old)==222
for o in old:
    vessel.objects.unlink(o)
covers = src/'insulated-covers'
fit = json.loads((covers/'fit.json').read_text())
assert fit['layer_mm']==basis['cover']['calcium_silicate_mm']
assert abs(fit['top_m']-fit['fixed_top_m']-basis['cover']['rise_mm']/1000)<1e-6
names = [f'Insulation {i} | recessed underside' for i in range(1,7)]
with D.libraries.load(str(covers/'WISTR-removable-covers.blend'),link=False) as (lib,new):
    new.objects = [n for n in lib.objects if n in names or n.startswith('Cover 0')]
for o in new.objects:
    vessel.objects.link(o)
roots = [o for o in new.objects if not o.parent]
assert len(roots)==6, [o.name for o in roots]
assert sum(o.type=='MESH' for o in new.objects)==318
bpy.context.view_layer.update()
for root in roots:
    body = next(o for o in root.children if 'recessed underside' in o.name)
    assert abs(max((body.matrix_world@v.co).z for v in body.data.vertices)-fit['top_m'])<1e-5

# All six banks share the end meshes. Hold the inner faces and penetrations.
shell = C['Jackets | end returns and top seals']
panels = [o for o in shell.objects if not o.name.startswith('Collector ledge')]
assert len(panels)==15
area = 0.
for o in panels:
    assert o.data.users==1
    for v in o.data.vertices:
        if abs(abs(v.co.y)-11.93)<1e-5:
            v.co.y = (1 if v.co.y>0 else -1)*(11.8+depth)
        else:
            assert abs(abs(v.co.y)-11.8)<1e-5
    o.data.update()
    area += sum(f.area for f in o.data.polygons if abs(f.normal.y)>.999)/2
    o['wool_mm'] = g['end_wool_mm']
    o['facing_pair_mm'] = g['end_facings_total_mm']
tags = [a+b for a in 'ABC' for b in '12']
for tag in tags:
    ends = O[tag+' ends']
    assert ends.instance_collection==shell
    # Move only the jacket step and its trim on the straight neck. The
    # 48-point rings stay concentric and the terminal and bend rings stay put.
    x = ends.matrix_world.translation.x+11.8
    for service in (' hot tie',' cold tie'):
        pipe = O[tag+service]
        assert pipe.data.users==1
        for j,(before,after) in enumerate(zip((.235,.265,.295,.370,.490),
                                            (.465,.484,.490,.497,.504)),1):
            for v in pipe.data.vertices[48*j:48*(j+1)]:
                assert abs((pipe.matrix_world@v.co).x-x-before)<1e-5
                v.co.x += after-before
        pipe.data.update()
        trim = O[tag+service+' trim']
        assert trim.data.users==1
        for v in trim.data.vertices:
            offset=(trim.matrix_world@v.co).x-x
            assert min(abs(offset-u) for u in (.395,.465))<1e-5
            v.co += trim.matrix_world.to_3x3().inverted()@Vector(((.485 if offset<.43 else .505)-offset,0,0))
        trim.data.update()
bpy.context.view_layer.update()

# Keep the guardrail on its deck. Shift both returns and posts together.
rails = [o for o in C['Access | retained aisles and pipe seats'].objects
         if o.name.startswith(('Deck rail','Rail post')) and
         abs((o.matrix_world@Vector(o.bound_box[0])).x+26.61)<.06]
for o in rails:
    o.location.x += .065
bpy.context.view_layer.update()
outer = O['A1 ends'].matrix_world.translation.x + 11.8+depth
rail_x = [(o.matrix_world@Vector(v)).x for o in rails for v in o.bound_box]
assert min(rail_x)-outer>.03 and max(rail_x)<-26.4792

def bounds(o,m):
    return [(min(a),max(a)) for a in zip(*(m@Vector(p) for p in o.bound_box))]

def tree(o,m):
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],
                                [p.vertices[:] for p in o.data.polygons])

# Inspect all direct meshes of the installed scene against the actual panels.
# Ignore contact with faces at the inner datum, including the mating case.
meshes = [(o,bounds(o,o.matrix_world)) for o in site.objects if o.type=='MESH']
hits = []
tests = 0
for tag in tags:
    inst = O[tag+' ends'].matrix_world
    for p in panels:
        m = inst @ p.matrix_world
        bb = bounds(p,m)
        assert abs(bb[0][1]-bb[0][0]-depth)<1e-5
        slab = tree(p,m)
        for o,box in meshes:
            if all(b>u+.00001 and a<v-.00001 for (a,b),(u,v) in zip(box,bb)):
                tests+=1
                if slab.overlap(tree(o,o.matrix_world)):
                    hits.append((tag,p.name,o.name))
print('Installed end tests',tests,'contacts',hits,flush=True)
assert not hits and tests>=30
for rail in rails:
    rr = tree(rail,rail.matrix_world)
    bb = bounds(rail,rail.matrix_world)
    for o,box in meshes:
        if o in rails:
            continue
        if all(b>u+.00001 and a<v-.00001 for (a,b),(u,v) in zip(box,bb)):
            assert not rr.overlap(tree(o,o.matrix_world)),(rail.name,o.name)
# Check the changed envelope against nested module, frame and takeoff
# instances in bank-local coordinates. All banks use these same prototypes.
from mathutils import Matrix
def instances(collection, transform):
    for ob in collection.all_objects:
        m=transform@ob.matrix_world
        if ob.instance_collection:
            yield from instances(ob.instance_collection,m@Matrix.Translation(-ob.instance_collection.instance_offset))
        elif ob.type=='MESH':
            yield ob,m

instance_tests=0
prototype=O['A1 ends'].matrix_world
slabs=[]
for p in panels:
    m=prototype@p.matrix_world
    slabs.append((p,bounds(p,m),tree(p,m)))
for ob in site.objects:
    if ob.name.startswith('A1 ') and ob.instance_collection and ob.instance_collection!=shell:
        for obj,matrix in instances(ob.instance_collection,ob.matrix_world):
            box=bounds(obj,matrix)
            if box[0][0]>x-23.73 and box[0][1]<x+.13:
                continue
            for p,bb,slab in slabs:
                if all(b>u+.00001 and a<v-.00001 for (a,b),(u,v) in zip(box,bb)):
                    instance_tests+=1
                    if slab.overlap(tree(obj,matrix)):
                        hits.append((p.name,obj.name))
print('End extension vs repeated bank',instance_tests,hits[:20],flush=True)
assert not hits

# Repeat the sampled lift with the new installed piping, catwalk and braces.
# Capsule movers are at their upper travel limit during the lift.
def corners(bb):
    return [(min(a),max(a)) for a in zip(*bb)]

obstacles={}
for root in roots:
    parts=[o for o in root.children_recursive if o.type=='MESH']
    omit=set(parts)
    vertices,faces=[],[]
    for part in parts:
        n=len(vertices)
        faces.extend(tuple(n+k for k in face.vertices) for face in part.data.polygons)
        vertices.extend(part.matrix_world@v.co for v in part.data.vertices)
    initial=corners(vertices)
    nearby=[(o,box) for o,box in meshes if o not in omit and
            all(b>=u and a<=v for (a,b),(u,v) in zip(box,initial[:2])) and
            box[2][0]<initial[2][1]+4.55 and box[2][1]>initial[2][0]+.00001]
    for lift in [0]+fit['sampled_lifts_m']:
        if lift==fit['sampled_lifts_m'][0]:
            n=0
            for part in parts:
                if '.slider_' in part.name:
                    for v in vertices[n:n+len(part.data.vertices)]:
                        v.z+=fit['stroke_mm']/1000
                n+=len(part.data.vertices)
        body=BVHTree.FromPolygons([v+Vector((0,0,lift)) for v in vertices],faces)
        for ob,box in nearby:
            if box[2][0]>initial[2][1]+lift+.04 or box[2][1]<initial[2][0]+lift:
                continue
            if ob not in obstacles:
                obstacles[ob]=tree(ob,ob.matrix_world)
            if body.overlap(obstacles[ob]):
                hits.append((root.name,ob.name,lift))
print('Installed lift contacts',hits[:20],flush=True)
assert not hits
report = dict(bank_mesh_tests=instance_tests,lifts_per_cover=len(fit['sampled_lifts_m']),
              rail_clearance_mm=round(1000*(min(rail_x)-outer),2), generator_count=len(tags), end_faces=2*len(tags),depth_mm=round(1000*depth),
              end_projected_m2=round(area,5),outer_length_m=round(23.6+2*depth,4),
              jacket_start_mm=465, panel_mesh_tests=tests, contacts=hits,
              moving_covers=len(roots),minimum_cover_mm=fit['service_depth_mm'],
              basis=basis)
(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')

def closeup(title,key,items,point,eye,width):
    sc = D.scenes.new(title)
    for ob in items:
        sc.collection.objects.link(ob)
    win.scene = sc
    cam = O.new(key+' camera',D.cameras.new(key))
    sc.collection.objects.link(cam)
    eye = Vector(eye).normalized()
    cam.location = Vector(point)+eye*80
    cam.rotation_euler = (-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=width
    sc.camera=cam
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH'
    sc.view_settings.view_transform='Standard'
    sc.world=D.worlds.new(key)
    sc.world.color=(.91,.94,.97)
    sh=sc.display.shading
    sh.light='STUDIO'
    sh.color_type='MATERIAL'
    sh.studio_light='paint.sl'
    sh.show_cavity=True
    sh.cavity_type='SCREEN'
    sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2
    sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x,sc.render.resolution_y=1400,950
    sc.render.resolution_percentage=100
    sc.render.filepath=str(out/(key+'.png'))
    return sc

bank=[o for o in site.objects if o.name.startswith('A1 ') and o.type in ('MESH','EMPTY')]
x,y,z = O['A1 ends'].matrix_world.translation
views=[
    closeup('26 | Salt end','salt',bank,(x+11.9,y,z+2.25),(1,-1.1,.48),9),
    closeup('27 | Steam and water end','steam',bank,(x-12,y,z+.70),(-1,1.1,-.45),8.8),
    closeup('28 | Gas recess','gas',bank,(x+12,y,z+14.45),(1,.72,.55),3.9),
    closeup('29 | Installed covers','covers',new.objects+[o for o in vessel.objects
        if o.name.startswith(('Exhaust |','Rim collector','reactor.vessel.wall'))],
        (0,0,-1.25),(-1,.5,1.65),14.9)]
win.scene=views[0]
for screen in D.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':
            space=a.spaces.active
            space.use_local_camera=False
            space.camera=win.scene.camera
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=5
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            space.shading.color_type='MATERIAL'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-insulation-fit.blend'),compress=True)
for sc in views:
    bpy.ops.render.render(scene=sc.name,write_still=True)
