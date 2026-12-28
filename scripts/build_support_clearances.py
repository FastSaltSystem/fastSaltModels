"""Fit the catwalk knees and pump frames to the installed, insulated pipework."""
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'outputs/support-clearances'
OUT.mkdir(parents=True, exist_ok=True)
draft = '--draft' in sys.argv
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/removable-covers/WISTR-removable-covers.blend'),
                         load_ui=False)
win = bpy.context.window
building = bpy.data.scenes['04   Building | gas connections']
win.scene = building
objs = building.objects
Z = V((0,0,1))
WALK = 'equipment.reactor_catwalk.'
PUMP = 'equipment.coolant_pump_'
bpy.context.view_layer.update()


def axis(angle):
    a = math.radians(angle)
    return V((math.cos(a), math.sin(a), 0))


def coords(o):
    vertices = np.empty(3*len(o.data.vertices), dtype=np.float32)
    o.data.vertices.foreach_get('co', vertices)
    matrix = np.asarray(o.matrix_world, dtype=float)
    return vertices.reshape(-1,3) @ matrix[:3,:3].T + matrix[:3,3]


def replace(o, vertices):
    # Edit only this instance. Keep the original object, collection and material.
    o.data = o.data.copy()
    inverse = o.matrix_world.inverted()
    for v, p in zip(o.data.vertices, vertices, strict=True):
        v.co = inverse @ V(p)
    o.data.update()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume() > 0, o.name
    bm.free()


def refit_knee(o, radial, side):
    transverse = Z.cross(radial)
    lower = 7.15*radial - 1.80*Z
    # Meet the middle ring under the module bearer opposite the gas approach.
    upper = 6.135*radial + side*.43*transverse - .810*Z
    old = 6.15*radial - .83*Z
    rot = (old-lower).rotation_difference(upper-lower)
    points = []
    for v in coords(o):
        top = (V(v)-old).length < .1
        offset = V(v)-(old if top else lower)
        assert abs(offset.length-.045) < .0001
        points.append((upper if top else lower) + rot @ offset)
    replace(o, points)


def refit_pump(i):
    base = f'{PUMP}{i}.'
    # Resolve each frame from its existing columns, including its orientation.
    def column(x,y):
        return V(coords(objs[base+f'support.column{x}.{y}']).mean(0))
    u = (column(1,1)-column(-1,1)).normalized()
    v = Z.cross(u)
    center = (column(1,1)+column(-1,-1))*.5
    center.z = 0
    assert abs((column(-1,1)-column(-1,-1)).dot(v)-3) < .0001

    def fit(name, x0,x1,y0,y1):
        o = objs[base+name]
        points = coords(o)
        mid = V(points.mean(0))
        assert len(points) == 8
        replace(o,[center + u*(x1 if (V(q)-mid).dot(u)>0 else x0)
                   + v*(y1 if (V(q)-mid).dot(v)>0 else y0) + Z*float(q[2]) for q in points])

    # A narrow strip between the end of the discharge jacket and the vertical
    # suction jacket accommodates the crossbeam. The columns sit under
    # the longitudinal rails, set back from the suction bend.
    for side in (-1,1):
        y = 1.5*side
        by = 1.27*side
        bx = 1.245*side
        fit(f"support.beam_y{side}",bx-.10,bx+.10,-1.40,1.40)
        fit(f"support.beam_x{side}",-1.345,1.345,y-.10,y+.10)
        fit(f"casing_bearer{side}.0",-1.145,1.145,by-.10,by+.10)
        for x in (-1,1):
            fit(f"support.column{x}.{side}",x-.10,x+.10,y-.10,y+.10)
            fit(f"support.foot{x}.{side}",x-.15,x+.15,y-.15,y+.15)
    return center,u,v


def members(o):
    return o.type=='MESH' and len(o.data.polygons)


def pump_frame(o):
    return o.name.startswith(PUMP) and ('.support.' in o.name or '.casing_bearer' in o.name)


knees = [objs[WALK+f'knee_{k}'] for k in range(1,13)]
frames = [o for o in objs if pump_frame(o)]
assert len(frames)==42
targets = knees+frames


def screen():
    bpy.context.view_layer.update()
    scene = [o for o in objs if members(o)]
    box = np.array([[o.matrix_world @ V(c) for c in o.bound_box] for o in scene])
    low,high = box.min(1),box.max(1)
    cache = {}

    def tree(o):
        if o not in cache:
            cache[o] = BVHTree.FromPolygons(coords(o).tolist(),
                                             [f.vertices[:] for f in o.data.polygons])
        return cache[o]

    contacts = {}
    for ob in targets:
        q = coords(ob)
        nearby = np.flatnonzero(((low<=q.max(0)+1e-5)&(high>=q.min(0)-1e-5)).all(axis=1))
        contacts[ob.name] = [scene[k].name for k in nearby if scene[k]!=ob and
                             tree(ob).overlap(tree(scene[k]))]
    return contacts


def conflicts(contacts):
    bad = {}
    for name, hits in contacts.items():
        if name.startswith(WALK):
            k = int(name.split('_')[-1])
            module = (k-2)%12+1
            allowed = (WALK+f'column_{k}', WALK+'ring_beam_1', WALK+f'module_bearer_{module}_')
        else:
            allowed = (name.split('.',2)[0]+'.'+name.split('.')[1]+'.','building.structure.lower_slab')
        rest = [n for n in hits if not n.startswith(allowed)]
        if rest:
            bad[name] = rest
    return bad


before = conflicts(screen())
print('Before',len(before),sum(map(len,before.values())),flush=True)
for k,ob in enumerate(knees,1):
    refit_knee(ob, axis((k-1)*30), 1 if k%2 else -1)
locations = [refit_pump(i) for i in range(1,4)]
after = screen()
bad = conflicts(after)
print('After',bad,flush=True)
assert not bad
assert len(before)==24 and sum(map(len,before.values()))==48
for k, knee in enumerate(knees,1):
    module = (k-2)%12+1
    side = 1 if k%2 else -1
    assert set(after[knee.name]) == {WALK+'ring_beam_1',WALK+f'column_{k}',
                                     WALK+f'module_bearer_{module}_{side}'}


def surface(o):
    return BVHTree.FromPolygons(coords(o).tolist(), [f.vertices[:] for f in o.data.polygons])


def brace_gap(k):
    # A capsule contains the brace. Nearest surface distance varies by no more
    # than the step along its centre line. Subtract half a step for a lower bound.
    pair = 'outer' if k%2 else 'centre'
    station = ((k-2)%12)//2+1
    jacket = objs[f'gas.sleeves_{station}.{pair}_gas_jacket']
    bvh = surface(jacket)
    radial = axis((k-1)*30)
    a = 7.15*radial - 1.80*Z
    side = 1 if k%2 else -1
    d = 6.135*radial + side*.43*Z.cross(radial) - .810*Z
    steps = math.ceil((d-a).length/.002)
    gap = min(bvh.find_nearest(a.lerp(d,j/steps))[3] for j in range(steps+1))
    return math.floor(1000*(gap-.045-(d-a).length/(2*steps)))


gaps = [brace_gap(k) for k in range(1,13)]
print('Brace lower bounds (mm)',gaps,flush=True)
assert min(gaps)>0


def pump_check(i,basis):
    center,u,v = basis
    base = f'{PUMP}{i}.'
    matrix = np.array([u[:],v[:],Z[:]]).T

    def local(o):
        return (coords(o)-np.array(center)) @ matrix

    def bounds(name):
        q = local(objs[base+name])
        return q.min(0),q.max(0)

    def joint(a,b,axis):
        lo,hi = bounds(a)
        l,h = bounds(b)
        overlap = np.minimum(hi,h)-np.maximum(lo,l)
        assert abs(overlap[axis]) < 1e-5 and min(np.delete(overlap,axis)) > .18,(a,b,overlap)

    for y in (-1,1):
        beam = f'support.beam_x{y}'
        bearing = f'casing_bearer{y}.0'
        joint(bearing,'volute_envelope',2)
        for x in (-1,1):
            column = f'support.column{x}.{y}'
            foot = f'support.foot{x}.{y}'
            cross = f'support.beam_y{x}'
            joint(beam,column,2)
            joint(beam,cross,1)
            joint(cross,bearing,0)
            assert abs(bounds(foot)[0][2]+9.10)<1e-5
            assert abs(bounds(column)[0][2]-bounds(foot)[0][2])<1e-5
            assert np.allclose(local(objs[base+foot]).mean(0)[:2],
                               local(objs[base+column]).mean(0)[:2],atol=1e-5)
        # Check against the circular base, not just the casing bounding box.
        q = local(objs[base+'volute_envelope'])
        radius = np.linalg.norm(q[q[:,2]<q[:,2].min()+.00001,:2],axis=1).min()
        assert radius > 1.27
    # Test the entire triangle surface against a box enlarged on each face.
    # Also catch a jacket triangle completely enclosed by the expanded box.
    routes = [objs[f'connections.loop_{i}.cold_{run}.insulation'] for run in ('inlet','suction')]
    for ob in frames:
        if not ob.name.startswith(base):
            continue
        q = local(ob)
        face = [p.vertices[:] for p in ob.data.polygons]
        enlarged = q + np.sign(q-q.mean(0))*.050
        check = BVHTree.FromPolygons(enlarged.tolist(),face)
        for pipe in routes:
            p = local(pipe)
            jacket = BVHTree.FromPolygons(p.tolist(),[f.vertices[:] for f in pipe.data.polygons])
            assert not check.overlap(jacket),(ob.name,pipe.name)
            assert not ((enlarged.min(0)<=p)&(p<=enlarged.max(0))).all(axis=1).any()
    print('50 mm check passed',base,flush=True)


for number, basis in enumerate(locations,1):
    pump_check(number,basis)

report = dict(previous_conflicts=before, remaining_conflicts=bad,
              catwalk_brace_to_jacket_lower_bounds_mm=gaps,
              pump_frame_to_cold_jackets_checked_allowance_mm=50,
              pump_frames_checked=3, support_meshes_checked=len(targets),
              contacts=after, scope='Nominal mesh and joint checks only. No load or thermal qualification.')
(OUT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')


def finish(name, color, metal):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color,1)
    if bpy.app.version<(5,0,0):
        mat.use_nodes = True
    shader = mat.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = mat.diffuse_color
    shader.inputs['Metallic'].default_value = metal
    shader.inputs['Roughness'].default_value = .39
    return mat


steel = finish('Support review | steel',(.135,.219,.305),.48)
amber = finish('Support review | revised members',(.95,.36,.055),.35)
blue = finish('Support review | jackets',(.065,.42,.57),.27)
pale = finish('Support review | casing',(.46,.57,.64),.40)


def inspection(name, items):
    sc = bpy.data.scenes.new(name)
    win.scene = sc
    # Per-object review finishes leave the installed scene's materials intact.
    for original,mat in items:
        ob = original.copy()
        ob.name = name[:2]+' | '+original.name
        sc.collection.objects.link(ob)
        for slot in ob.material_slots:
            slot.link = 'OBJECT'
            slot.material = mat
    return sc

def camera(sc, stem, target, angle, slope, width):
    win.scene = sc
    at = V(target)
    eye = (axis(angle)+Z*slope).normalized()
    cam = bpy.data.objects.new(stem+' camera', bpy.data.cameras.new(stem))
    sc.collection.objects.link(cam)
    cam.location = at+eye*max(18.,2*width)
    cam.rotation_euler = (-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = width
    sc.camera = cam
    sc.world = bpy.data.worlds.new('Support studio')
    if bpy.app.version < (5,0,0):
        sc.world.use_nodes = True
    sc.world.color = (.78,.84,.90)
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.83,.90,.97,1)
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .63
    for da, z, power in [(-45,1.45,10),(70,.50,4),(160,1,6)]:
        key = bpy.data.lights.new('Softbox','AREA')
        dist = max(5,width)
        key.energy, key.size = power*dist**2, dist*.78
        light = bpy.data.objects.new(key.name,key)
        sc.collection.objects.link(light)
        delta = (axis(angle+da)+Z*z).normalized()*dist*1.28
        light.location = at+delta
        light.rotation_euler = (-delta).to_track_quat('-Z','Y').to_euler()
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 4 if draft else 12
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y = 1600,1200
    sc.render.resolution_percentage = 48 if draft else 100
    sc.render.filepath = str(OUT/(stem+'.png'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = .35

braces = [(objs[WALK+n],steel) for n in
          ('column_2','module_bearer_1_-1','module_bearer_1_1','module_seat_1',
           'ring_beam_1','ring_beam_2')]
braces += [(objs[WALK+'knee_2'],amber),(objs['gas.sleeves_1.centre_gas_jacket'],blue)]
braces += [(objs['gas.station_1.centre_'+part],blue) for part in ('chamber','reservoir')]
braces += [(o,pale) for o in objs if o.name.startswith('equipment.absorber_module_1.') and members(o)]
deck = inspection('62   Fit | absorber gas and brace',braces)
at = axis(30)*6.54-Z*1.27
camera(deck,'brace',at,225,-.22,2.52)

stand = [(o,amber if 'bearer' in o.name or 'beam_y' in o.name else steel)
         for o in frames if o.name.startswith(PUMP+'1.')]
stand += [(objs['connections.loop_1.cold_'+run+'.insulation'],blue)
          for run in ('inlet','suction')]
stand += [(objs['connections.loop_1.cold_'+run+'.metal'],pale)
          for run in ('inlet','suction')]
unit = inspection('63   Fit | coolant pump',stand+[(objs[PUMP+'1.volute_envelope'],pale)])
camera(unit,'pump',locations[0][0]-Z*6.48,64,-.08,8.42)
plan = inspection('64   Fit | casing removed',stand)
camera(plan,'plan',locations[0][0]-Z*5.7,-90,1000.,5.60)
plan.camera.location = locations[0][0]+Z*12
plan.camera.rotation_euler = (0,0,0)
win.scene = deck
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            sp = area.spaces.active
            sp.camera = deck.camera
            sp.use_local_camera = False
            sp.shading.type = 'SOLID'
            sp.shading.color_type = 'MATERIAL'
            sp.overlay.show_overlays = False
            sp.region_3d.view_distance = 3.5
            sp.region_3d.view_location = at
            sp.region_3d.view_rotation = deck.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom = 6
            sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
if not draft:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-support-clearances.blend'),compress=True)
for sc in [deck,unit,plan]:
    bpy.ops.render.render(scene=sc.name,write_still=True)
