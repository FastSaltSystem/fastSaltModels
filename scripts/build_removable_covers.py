"""Build the independent D-096 covers or reproduce the earlier installation study."""
import argparse
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Vector as V
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'models'), str(ROOT/'src')]
import wistr_tgrid_cover as grid
from textual_graphics.static_scene import SceneBuilder
from textual_graphics.reactor_insulation_cover import materials, pickup, keyed_plate
from textual_graphics.reactor_lifting import build_cap_hooks, build_two_bar_head, check_common_head
from textual_graphics.reactor_checks import closed_mesh

from textual_graphics.blender_detail import add_detail_argument, save_model
from cover_envelopes import envelopes, hook_bounds, mat

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--insulated',action='store_true',help='Build the standalone D-096 assemblies')
parser.add_argument('--build-only',action='store_true')
parser.add_argument('--draft',action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
revised = args.insulated
OUT = ROOT/'outputs'/('insulated-covers' if revised else 'removable-covers')
OUT.mkdir(parents=True, exist_ok=True)
draft = args.draft


def clearance_tools(layout):
    """Use the same sector-cap hooks and placement as the vessel installation."""
    tools = SceneBuilder()
    tools.material('links', '#677585')
    datum = tools.assembly('placement','Tools',(0,0,-8.32),45)
    for i in range(6):
        cap = tools.assembly(f'reactor.cap_{i+1}', 'Tools',angle=i*60)
        cap.parent = datum
        build_cap_hooks(tools,layout,layout.dimensions(),cap)
    bpy.context.view_layer.update()
    bounds = hook_bounds(bpy.context.scene.objects)
    collection = bpy.data.collections['Tools']
    bpy.data.batch_remove(ids=[*collection.objects,collection])
    bpy.data.orphans_purge(do_recursive=True)
    return bounds


if revised:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    building = bpy.context.scene
    building.name = '01 | Seated covers'
    bounds_at_hooks = clearance_tools(grid.reactor)
    envelopes(building,building.collection,bounds_at_hooks,
              mat('Insulation section',(.82,.625,.32)),mat('Stainless cover',(.52,.62,.685)))
else:
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/double-fins/WISTR-double-fins.blend'), load_ui=False)
    building = bpy.data.scenes['04   Building | gas connections']
win = bpy.context.window
win.scene = building
objs = building.objects
Z = V((0,0,1))
R = 4.390
TOP, RIM_BOTTOM = -1.036, -1.660
FIXED_TOP = TOP
if revised:
    import tomllib
    basis = tomllib.loads((ROOT.parent/'fastSalt/design/engineering/insulation.toml').read_text())['cover']
    TOP += basis['rise_mm']/1000
    assert TOP - (-1.290) >= basis['calcium_silicate_mm']/1000
JOINT = .006
# Align the tool to the nominal volume centroid of the recessed envelopes.
# The T-grid study's material-specific mass properties are not transferable.
CX, CY = 2.651, .127
c = dict(grid.COVER)
# Mount the local bearing 10 mm above the earlier internal frame datum.
# This keeps the captive shoulder inside the shallow service recess roof.
datum = TOP - .711 + .010
if revised:
    # Carry the full moving shoulder above the unbroken insulation skin.
    datum = TOP + .014 + c['travel'] + c['shoulder_thickness'] - c['frame_bottom']
    for key in ('guide_bottom','guide_top','hook_foot'):
        c[key] -= .130
    assert c['shoulder_width'] < .144 and c['shoulder_depth'] < .124
cfg = SimpleNamespace(COVER=c, reactor=grid.reactor)
points = [(x-2*c['radius']/math.pi+CX, y+CY, st) for x,y,st in grid.points()]
b = SceneBuilder()
materials(b)
b.material('exhaust', '#CD702F', metallic=.35)
b.material('fixed_foot', '#556672', metallic=.55)
b.material('guide_pad', '#416373', metallic=.4)
b.material('pickup', '#144A5C', metallic=.5)
b.material('band', '#F6B643', metallic=.4)
for o in list(objs):
    if o.name.startswith('reactor.insulation_'):
        bpy.data.objects.remove(o, do_unlink=True)

def world(o):
    q = np.empty(len(o.data.vertices)*3, dtype=np.float32)
    o.data.vertices.foreach_get('co',q)
    m = np.asarray(o.matrix_world, dtype=float)
    return q.reshape((-1,3)) @ m[:3,:3].T + m[:3,3]

def centroid(o):
    p = np.array([v.co[:] for v in o.data.vertices])
    a,d,e = p[np.array([f.vertices[:] for f in o.data.loop_triangles])].transpose(1,0,2)
    w = (a*np.cross(d,e)).sum(1)
    return np.average((a+d+e)/4, axis=0, weights=w)

def axis(degrees):
    return Matrix.Rotation(math.radians(degrees),3,'Z') @ V((1,0,0))

def fixed_piece():
    base = b.assembly('Exhaust | separate insulation','Insulation | stationary outlet',angle=135)
    base['scope'] = 'Separate service piece on two illustrative pads, independent of cover lift'
    verts, faces = [], []
    # Keep the original smooth outlet taper. Stop where the ordinary rim
    # already overlaps the collector side. The split follows a circular arc.
    for i in range(101):
        a = -8.6 + i*.172
        u = axis(a)
        f = min(1.,(9-abs(a))/4.2)
        outer = R + .650*f*f*(3-2*f)
        inner = R+JOINT
        assert outer > inner
        verts.extend([u*r+Z*z for r,z in [(inner,RIM_BOTTOM),(outer,RIM_BOTTOM),
                                          (outer,FIXED_TOP),(inner,FIXED_TOP)]])
        if i:
            for j in range(4):
                k,l = 4*i+j,4*i+(j+1)%4
                faces.append((k-4,l-4,l,k))
    faces.extend([(0,1,2,3),(400,401,402,403)])
    insert = b.mesh('outlet jacket',base,verts,faces,'exhaust')
    insert['joint_mm'] = 1000*JOINT
    for sign in (-1,1):
        b.box('seat '+str(sign),base,(.39,.065,.020),(4.68,sign*.29,RIM_BOTTOM-.010),'fixed_foot')
    return base

fixed = fixed_piece()
bpy.context.view_layer.update()
roots, movers, hooks, guides, bodies = [], [], [], [], []
checks = []
for i in range(1,7):
    angle = 15 + i*60
    root = b.assembly(f'Cover {i:02}',f'Insulation | sector {i}',position=(0,0,datum),angle=angle)
    roots.append(root)
    root['role'] = 'removable_insulation_cassette'
    root['lift_hint'] = 'Translate this parent along world Z. Fixed outlet is separate.'
    cover = objs[f'Insulation {i} | recessed underside']
    bodies.append(cover)
    bpy.context.view_layer.update()
    cover.data = cover.data.copy()
    for v in cover.data.vertices:
        if revised and abs((cover.matrix_world @ v.co).z - FIXED_TOP) < 1e-5:
            v.co += cover.matrix_world.to_3x3().inverted() @ (Z*(TOP-FIXED_TOP))
        if v.co.xy.length > R+.00001:
            assert i == 2
            v.co.xy = v.co.xy.normalized()*R
    cover.data.transform(root.matrix_world.inverted() @ cover.matrix_world)
    cover.parent = root
    cover.matrix_local = Matrix.Identity(4)
    for col in list(cover.users_collection):
        col.objects.unlink(cover)
    root.users_collection[0].objects.link(cover)
    cover.data.update()
    center = centroid(cover)
    if revised and i == 1:
        CX,CY = center[:2]
        points = [(x-2*c['radius']/math.pi+CX, y+CY, st) for x,y,st in grid.points()]
    assert math.dist(center[:2],(CX,CY)) < .002
    checks.append(dict(cover=i, envelope_centroid_xy_m=center[:2].round(5).tolist()))
    hooks.append([])
    movers.append([])
    guides.append([])
    for j,(x,y,station) in enumerate(points):
        # Local pocket below the guide and keyed bearing under the sliding stem.
        bottom = c['frame_bottom']-c['travel']-c['shoulder_thickness']-.004
        z = c['frame_bottom']
        if revised:
            h = z + datum - TOP
            for side in (-1,1):
                b.box(f'pickup rail {j}.{side}',root,(.018,.16,h),
                      (x+side*.081,y,z-h/2),'hot_frame')
                b.box(f'pickup end {j}.{side}',root,(.144,.018,h),
                      (x,y+side*.071,z-h/2),'hot_frame')
        else:
            b.cut(cover,b.box('shoulder slot',root,(.18,.16,z-bottom+.012),
                              (x,y,(z+bottom+.012)/2),None))
            b.cut(cover,b.box('stem slot',root,(.05,.05,.222),(x,y,z+.121),None))
        keyed_plate(b,f'bearing{j}',root,x,y,z,z+.012,.18,.16,.05,'hot_frame')
        slider,hook,guide = pickup(b,cfg,root,j,x,y,station,root['category'])
        hooks[-1].append(hook)
        movers[-1].append(slider)
        guides[-1].append(guide)
        hook.data.materials[0] = b.materials['pickup']
        for part in slider.children:
            if part.name.endswith('stroke_band'):
                part.data.materials[0] = b.materials['band']
        for side in (-1,1):
            # In the raised design, both guide feet land on the bearing plate.
            h = c['guide_bottom'] - (z+.012 if revised else TOP-datum)
            b.box(f'guide seat {j}.{side}',guide,(.025,.10,h),
                  (x+side*.045,y,c['guide_bottom']-h/2),'guide_pad')
    closed_mesh(cover)
    print('Fitted',i,center,flush=True)
bpy.context.view_layer.update()

def meshes(root):
    return [o for o in root.children_recursive if o.type=='MESH']

def geometry(items):
    vertices, faces = [], []
    for ob in items:
        start = len(vertices)
        vertices.extend(world(ob).tolist())
        faces.extend(tuple(start+j for j in p.vertices) for p in ob.data.polygons)
    return np.array(vertices), faces

def tree(points, faces):
    return BVHTree.FromPolygons(points.tolist(),faces)

all_meshes = [o for o in objs if o.type=='MESH' and o.data.polygons]
bounds = np.array([np.array([o.matrix_world@V(corner) for corner in o.bound_box])
                   for o in all_meshes])
low,high = bounds.min(1),bounds.max(1)
trees = {}
def against_building(items, dz, exclude=()):
    p, f = geometry(items)
    skip = set(items) | set(exclude)
    hits = {}
    for step in dz:
        q = p + [0,0,step]
        test = tree(q,f)
        nearby = ((low<=q.max(0)) & (q.min(0)<=high)).all(1)
        for idx in np.flatnonzero(nearby):
            target = all_meshes[idx]
            if target in skip:
                continue
            if target not in trees:
                trees[target] = tree(*geometry([target]))
            if test.overlap(trees[target]):
                hits.setdefault(target.name,[]).append(step)
    return hits

seats = meshes(fixed)
for o in seats:
    closed_mesh(o)
fixed_hits = against_building(seats,[0])
print('Seat contacts',fixed_hits,flush=True)
assert set(fixed_hits) <= {'Rim collector | annular intake'}
poses = [.001,.010,.050,.10,.15,.20,.205,.206,.207,.25,.30,.35,.40,.50,.60,.75,
         .90,1.,1.2,1.5,1.8,2.,2.25,2.5,2.75,3.,3.5,4.,4.5]
for i,root in enumerate(roots):
    parts = meshes(root)
    for ob in parts:
        closed_mesh(ob)
    p = world(bodies[i])
    assert abs(np.linalg.norm(p[:,:2],axis=1).max()-R) < .00001
    assert np.allclose([p[:,2].min(),p[:,2].max()],[-1.750,TOP],atol=.00001)
    for z in (-1.660,-1.475,-1.315,-1.290):
        assert np.any(abs(p[:,2]-z)<.00001)
    stationary = against_building(parts,[0])
    print('At rest',i+1,stationary,flush=True)
    assert set(stationary) <= {f'reactor.cap_{i+1}.plate'}
    for a in movers[i]:
        a.location.z = c['travel']
    bpy.context.view_layer.update()
    lifted = against_building(parts,poses)
    print('Lift',i+1,lifted,flush=True)
    assert not lifted
    for a in movers[i]:
        a.location.z = 0
    bpy.context.view_layer.update()
    checks[i].update(seated_contacts=list(stationary),lift_contacts=lifted)
trees.clear()

# Linked meshes, independent transforms. Leave all six seated in the installation.
def inspect_scene(name, items):
    s = bpy.data.scenes.new(name)
    for ob in dict.fromkeys(items):
        s.collection.objects.link(ob)
    win.scene = s
    return s

def group(parent):
    return [parent]+list(parent.children_recursive)

def copy_group(parent, height):
    copies = {}
    for old in group(parent):
        ob = old.copy()
        ob.name = 'Lift | '+old.name
        bpy.context.scene.collection.objects.link(ob)
        copies[old] = ob
    for old,ob in copies.items():
        if old.parent:
            ob.parent = copies[old.parent]
        elif old == parent:
            ob.location.z += height
    return copies

def select(*prefixes):
    return [o for o in all_meshes if o.name.startswith(prefixes)]

core = select('reactor.vessel.wall','reactor.vessel.top_flange','Rim collector',
              'reactor.cap_', 'reactor.spider.', 'reactor.sector_plug_', 'reactor.absorber_plug_',
              'gas.sleeves_', 'gas.station_', 'reactor.air_annulus_lid.',
              'reactor.hot_air_insulation.', 'reactor.hot_air_manifold.') + [
              ob for ob in all_meshes if ob.name.endswith('.heated_bundle')]
context = core + group(fixed)
seated = building if revised else inspect_scene('58   Covers | seated',context+sum((group(r) for r in roots),[]))
lift = inspect_scene('02 | Sector 2 lift' if revised else '59   Covers | sector 2 lift',context+sum(
    (group(r) for r in roots if r != roots[1]),[])+select('equipment.reactor_catwalk.inner_',
    'equipment.reactor_catwalk.ring_beam_0','equipment.reactor_catwalk.expanded_panel_'))
height = 2.55
copies = copy_group(roots[1],height)
raised = copies[roots[1]]
tool = SceneBuilder()
tool.materials = b.materials
carrier = tool.assembly('Common head | cover 2','Maintenance tool')
carrier.parent = raised
head = build_two_bar_head(tool,grid.reactor,{},carrier,'Two-bar head','cap',c['hook_foot'])
head.driver_remove('location',2)
head.rotation_euler.z = 0
head.location = (CX-sum(grid.reactor.LIFTING_INTERFACE['stations'])/2,CY,0)
tool_checks = []
for travel in [0,c['travel']]:
    for s in movers[1]:
        copies[s].location.z = travel
    head.location.z = travel
    bpy.context.view_layer.update()
    tool_checks.append(check_common_head(head,[copies[h] for h in hooks[1]],grid.reactor,
        [copies[part] for guide in guides[1] for part in meshes(guide)]))
    print('Head check',travel,flush=True)
checks_doc = dict(scope='Mesh intersections at sampled lift heights. No load, thermal or full crane validation.',
                  moving_radius_m=R, joint_mm=round(JOINT*1000), fixed_contacts=fixed_hits,
                  bar_spacing_mm=round((points[1][0]-points[0][0])*1000),
                  stroke_mm=round(1000*c['travel']), sampled_lifts_m=poses,
                  sectors=checks, common_head_at_both_stroke_limits=tool_checks)
if revised:
    checks_doc.update(scope='Isolated cover and outlet contacts. Installed lift checks run in the insulation stage.',
                      cap_hook_bounds_m=bounds_at_hooks, top_m=TOP, fixed_top_m=FIXED_TOP, pickup_center_m=[CX,CY],
                      service_depth_mm=round(1000*(TOP+1.290)), layer_mm=basis['calcium_silicate_mm'])
(OUT/'fit.json').write_text(json.dumps(checks_doc,indent=2)+'\n')

if revised:
    detail = inspect_scene('03 | Fixed exhaust insulation',context+group(roots[1]))
else:
    detail = inspect_scene('60   Covers | exposed outlet',context+group(roots[0])+group(roots[2]))
tool_view = inspect_scene('04 | Two-bar pickup' if revised else '61   Covers | two-bar pickup',list(copies.values())+group(carrier))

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
    sc.world = bpy.data.worlds.new('Cover studio')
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
        delta = (axis(angle+da)+Z*(z if slope>0 else -z)).normalized()*dist*1.28
        light.location = at+delta
        light.rotation_euler = (-delta).to_track_quat('-Z','Y').to_euler()
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 4 if draft or revised else 16
    sc.cycles.max_bounces = 4
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y = 1680,1260
    sc.render.resolution_percentage = 50 if draft else 100
    sc.render.filepath = str(OUT/(stem+'.png'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = .35

camera(seated,'seated',(0,0,-1.32),122,2.1,13.8)
if revised:
    camera(lift,'lift',Z*.15,60,.68,12.4)
else:
    camera(lift,'lift',axis(135)*1.94+Z*.35,60,.68,11.1)
if revised:
    camera(detail,'outlet',axis(135)*4.42-Z*1.26,173,.56,3.4)
else:
    camera(detail,'outlet',axis(135)*4.12-Z*1.68,204,.89,4.55)
camera(tool_view,'pickup',axis(135)*CX+axis(225)*CY+Z*(2.42 if revised else 1.94),224,.50,3.56)
views = [seated,lift,detail,tool_view]
if revised:
    underside = inspect_scene('05 | Underside',group(roots[1]))
    camera(underside,'underside',axis(135)*2.28-Z*1.4,135,-2.3,6.8)
    views.append(underside)
    bpy.data.orphans_purge(do_recursive=True)
    # D-096 assigned these finishes to the second set of cover components.
    for label in ('hot_frame','cold_frame','guide_pad','pickup','band','stainless',
                  'Insulation section','Stainless cover','links'):
        bpy.data.materials[label].name = label+'.001'
    # Keep the mesh IDs of the installed parts across independent builds.
    for root,body in zip(roots,bodies):
        for part in meshes(root):
            name = part.name
            if part == body:
                name += '.002'
            elif 'guide seat' in name and name.endswith('.1'):
                name = name[:-2]+'.002'
            elif '.pickup ' not in name:
                name += '.001'
            part.data.name = name
win.scene = seated
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            sp = area.spaces.active
            sp.shading.type = 'SOLID'
            sp.shading.color_type = 'MATERIAL'
            sp.shading.show_cavity = True
            sp.shading.cavity_type = 'BOTH'
            sp.overlay.show_overlays = False
            sp.use_local_camera = False
            sp.camera = seated.camera
            sp.region_3d.view_distance = 12
            sp.region_3d.view_location = V((0,0,-1.32))
            sp.region_3d.view_rotation = seated.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom = 7
            sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
if revised and not draft:
    save_model(OUT/'WISTR-removable-covers.blend',args.detail,intermediate=True)
elif not draft:
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-removable-covers.blend'),compress=True)
if not args.build_only:
    for sc in views:
        bpy.ops.render.render(scene=sc.name,write_still=True)
