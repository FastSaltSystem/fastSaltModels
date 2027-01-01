"""Build the D-096 reactor building and site without any generator study."""
import argparse
import json
import math
from math import cos, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'src')]
from textual_graphics.blender_detail import add_detail_argument, save_model
from cover_envelopes import hook_bounds
import absorber_interface as absorber
import fuel_interface as fuel
import sector_interface as sectors
from storage_installation import SITE, append_groups
from vessel_interface import GROUPS as VESSEL, category as vessel_category, crossings, check_crossings
from building_interface import ACCESS, EXHAUST, INLET, STRUCTURE
from plant_geometry import group, geom, mat, smooth, sweep, fitted_view

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
inputs = ROOT/'outputs'
out = inputs/'reactor-site'
out.mkdir(parents=True, exist_ok=True)
D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window


def load(source, name):
    with D.libraries.load(str(inputs/source), link=False) as (lib, add):
        add.scenes = [name]
    win.scene = add.scenes[0]
    bpy.context.view_layer.update()
    return win.scene


def box(c,n,xyz,sz,m,bev=0):
    pts=[(i*sz[0]/2,j*sz[1]/2,k*sz[2]/2) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    ob=geom(c,n,pts,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
    ob.location=xyz
    if bev:
        mod=ob.modifiers.new('Soft edges','BEVEL')
        mod.width,mod.segments=bev,3
    return ob


def copy_world(c, o):
    obj = o.copy()
    # Preserve the IDs previously allocated when the early site carried
    # another copy of the same installation alongside the vessel study.
    if o.name.startswith(('connections.', 'coolant.', 'equipment.', 'site.', 'reactor.')):
        # The two removed sets each occupied thirteen consecutive band IDs.
        if '.jacket_band' in o.name:
            prefix, _, number = o.name.partition('.jacket_band')
            obj.name = f'{prefix}.jacket_band.{int(number.lstrip(".") or 0)+26:03}'
        else:
            obj.name = obj.name.rsplit('.', 1)[0] + '.002'
    obj.parent = None
    obj.matrix_world = o.matrix_world
    obj.hide_render = obj.hide_viewport = False
    c.objects.link(obj)


def radial(deg,r,z):
    a=math.radians(deg)
    return (r*cos(a),r*sin(a),z)


# Keep the equipment and services from the fin study. The structures and
# insulation come from their own builds.
src = load('double-fins/WISTR-double-fins.blend', '04   Building | gas connections')
react, cut, anc, air, stair, rxshell = groups = [group(name) for name in SITE]
# Reuse the current building, suppressing obsolete branches in this layout study.
win.scene=src
bpy.context.view_layer.update()
excluded=(*ACCESS, 'Insulation ', 'reactor.insulation_', 'equipment.steam_generator_', 'equipment.coolant_pump_', 'connections.loop_', 'connections.secondary_headers.',
     'connections.air.generator_', 'connections.air.hot_header.', 'connections.air.stack_connection.',
     'coolant.pid.routes.H-401','coolant.pid.routes.L-10','coolant.pid.routes.G-10','coolant.pid.AC-10',
     'connections.air.outside_air_intake_','site.fresh_air_intake_','building.shell.pilaster',
     'building.structure.','site.fresh_air.')
for o in list(src.objects):
    if o.type!='MESH':continue
    n=o.name
    if vessel_category(n) or absorber.category(n) or fuel.category(n) or sectors.category(n) or sectors.support_sector(n):continue
    if n.startswith(excluded) or (n.startswith('coolant.pid.symbols.') and '-10' in n):continue
    copy_world(react,o)
sc = D.scenes.new('Site work')
win.scene = sc
for c in groups:
    sc.collection.children.link(c)
for old_scene in list(D.scenes):
    if old_scene != sc:
        D.scenes.remove(old_scene)
D.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()


# The independent caps supply the seated hardware and the cover hook datums.
finishes = {m.name: m for m in D.materials}
sector_groups = append_groups(inputs/sectors.INPUT, [*sectors.GROUPS.values(), *sectors.SUPPORTS.values()])
for collection in sector_groups:
    for ob in collection.objects:
        owner = sectors.support_sector(ob.name)
        if owner:
            assert ob['owner'] == f'reactor.sector_{owner}.core'
            ob['group'] = 'Fuel sector tubing supports'
        react.objects.link(ob)
        label = ob.pop('sector_finish')
        if label in finishes:
            ob.active_material = finishes[label]
D.batch_remove(ids=sector_groups)
D.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()
assert sum(bool(sectors.category(o.name)) for o in react.objects)==330
assert sum(bool(sectors.support_sector(o.name)) for o in react.objects)==36
# Reuse existing finishes where the equipment shares the original palette.
finishes = {m.name: m for m in D.materials}
vessel_groups = append_groups(inputs/'vessel-well/WISTR-vessel-well-full.blend', VESSEL)
for collection in vessel_groups:
    for ob in collection.objects:
        react.objects.link(ob)
        label = ob.pop('vessel_finish')
        if label in finishes:
            ob.active_material = finishes[label]
D.batch_remove(ids=vessel_groups)
D.orphans_purge(do_recursive=True)
finishes = {m.name: m for m in D.materials}
structure = append_groups(inputs/'reactor-building/WISTR-reactor-building-full.blend', STRUCTURE)
for source, target in zip(structure, groups, strict=True):
    for ob in source.objects:
        target.objects.link(ob)
        if source in (structure[0], structure[4]) and ob.active_material:
            base = ob.active_material.name.split('.')[0]
            if base in finishes:
                ob.active_material = finishes[base]
D.batch_remove(ids=structure)
D.orphans_purge(do_recursive=True)
# Keep individual materials where the two stack assemblies share a colour.
named = {}
for obj in anc.objects:
    key = obj.active_material.name.split('.')[0]
    if obj.name.startswith('building.stack_1.'):
        label = {'rail':'rail.002','air_insulation':'air_insulation.001',
                 'air_cladding':'air_cladding.001','dark':'dark.001','exhaust_air':'exhaust_air.001'}.get(key)
    elif obj.name.startswith('site.offgas_release_stack.'):
        label = {'rail':'rail.003','concrete':'concrete.003'}.get(key)
    else:
        label = 'floor.001' if key=='floor' else None
    if label:
        if label not in named:
            named[label] = obj.active_material.copy()
        obj.active_material = named[label]
D.orphans_purge(do_recursive=True)
for label, finish in named.items():
    finish.name = label
bpy.context.view_layer.update()


def vessel_part(prefix):
    return next(o for o in react.objects if o.name.startswith(prefix))


fresh = mat('Outside air','22bbae')
metal = mat('Couplings','b8ccd2')
steel = D.materials['Support trim']
pale = mat('Intake louvres','c7e0e1')


def duct(name, pts, radius, material, bend=1.7):
    ob = sweep(air, name, smooth(pts, bend), radius, material)
    ob['outside_envelope_m'] = 2*radius
    ob['layout_only'] = True


def band(c,pt,d,r,w=.115,m=metal):
    vec=Vector(d).normalized()*w/2
    return sweep(c,'Jacket band',[Vector(pt)-vec,Vector(pt)+vec],r,m,40)
# Align with the two openings in the standalone building.
u = Vector(radial(INLET[0], 1, 0))
z0 = Vector((0, 0, INLET[1]))
def point(r):return u*r+z0
duct('Direct inlet', [point(7.3536),point(23.0)], 1., fresh)
for t in [8.05,13,17.5,20.1,21.24,22.72]:band(air,point(t),u,1.045)
def louvre(name,t,z,sz,m):
    ob=box(air,name,point(t)+Vector((0,0,z)),sz,m,.028)
    ob.rotation_euler.z=math.radians(INLET[0])
louvre('Outside intake | weather hood',23.23,0,(.54,2.54,2.5),fresh)
louvre('Intake face',23.52,0,(.08,2.30,2.24),steel)
for i in range(-4,5):louvre('Intake blade',23.62,i*.24,(.18,2.23,.068),pale)

exmat = vessel_part('connections.air.reactor.hot.cladding').active_material
for ob in list(react.objects):
    if ob.name.startswith('connections.air.reactor.hot_disconnect'):
        react.objects.unlink(ob)
        air.objects.link(ob)
    elif ob.name.startswith(('connections.air.reactor.hot.', 'connections.air.reactor.fresh.')):
        react.objects.unlink(ob)
exZ = EXHAUST[1]
exPath=[radial(EXHAUST[0],7.31,-2.77),radial(EXHAUST[0],8.30,-2.77),(-9.55,5.37,-2.77),(-9.55,5.37,exZ),(-12.90,12.90,exZ),radial(EXHAUST[0],27,exZ)]
duct('Raised exhaust', exPath, 1.101, exmat, 1.37)
# Preserve the established labels of the exhaust bands.
a,b=map(Vector,exPath[3:5])
direction=(b-a).normalized()
for distance in (1.92,5.86):
    band(air,a+direction*distance,direction,1.135)
for distance in (21.24,24.35):
    band(air,radial(EXHAUST[0],distance,exZ),radial(EXHAUST[0],1,0),1.135)

for i, ob in enumerate(list(air.objects)[-4:], 34):
    ob.data.name = ob.name = f'Jacket band.{i:03}'
white = mat('Flow arrows','fffef0')
def mark(c,n,a,b,r,t=.5):
    # A thin arrow follows the outer jacket surface, visible in plan.
    axis=(Vector(b)-Vector(a)).normalized()
    y=Vector((0,0,1)).cross(axis).normalized()
    z=axis.cross(y)
    p=Vector(a).lerp(Vector(b),t)
    verts=[]
    for x,v in [(-1,-.16),(-1,.16),(.06,.16),(.06,.52),(1,0),(.06,-.52),(.06,-.16)]:
        verts.append(p+axis*x+y*v+z*math.sqrt((r+.055)**2-v**2))
    geom(c,n,verts,[(6,2,1,0),(6,4,2),(2,4,3),(5,4,6)],white)

mark(air,'Outside to well',point(19.7),point(17.65),1)
mark(air,'Well to stack',exPath[3],exPath[4],1.101,.62)

# Keep movable assemblies intact. Only the outlet jacket and its seats are
# installed as fixed world-space meshes, as in the D-096 site.
covers = inputs/'insulated-covers'
sectors = [f'Insulation | sector {i}' for i in range(1,7)]
groups_in = append_groups(covers/'WISTR-removable-covers-full.blend',
                          [*sectors,'Insulation | stationary outlet'])
movable = [o for g in groups_in[:-1] for o in g.objects]
roots = [o for o in movable if not o.parent]
assert len(roots)==6 and len(movable)==372
assert sum(o.type=='MESH' for o in movable)==318
for o in movable:
    react.objects.link(o)
fixed = groups_in[-1]
sc.collection.children.link(fixed)
bpy.context.view_layer.update()
assert len(fixed.objects)==4
for o in fixed.objects:
    if o.type=='MESH':
        copy_world(react,o)
D.batch_remove(ids=groups_in)
bpy.context.view_layer.update()
D.orphans_purge(do_recursive=True)
# The historical context study contributes the grating openings, never a second
# copy of the modules. Keep the internal tanks and tubing in the installed view.
finishes = {m.name: m for m in D.materials}
absorber_groups = append_groups(inputs/absorber.INPUT, list(absorber.GROUPS.values()))
for collection in absorber_groups:
    for ob in collection.objects:
        react.objects.link(ob)
        label = ob.pop('absorber_finish')
        if label in finishes:
            ob.active_material = finishes[label]
D.batch_remove(ids=absorber_groups)
D.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()
assert sum(bool(absorber.category(o.name)) for o in react.objects)==850
# Use the independent tank and service geometry. The site owns the penetrations.
finishes = {m.name: m for m in D.materials}
fuel_groups = append_groups(inputs/fuel.INPUT, list(fuel.GROUPS.values()))
for collection in fuel_groups:
    for ob in collection.objects:
        react.objects.link(ob)
        # The gallery adds a rail palette ahead of the two site finishes.
        # Keep the stack rail separate from the equipment feet and saddles.
        installed = ob.pop('fuel_finish')
        label = {'rail.001':'rail', 'rail.002':'rail.001'}.get(installed, installed)
        if label in finishes:
            ob.active_material = finishes[label]
D.batch_remove(ids=fuel_groups)
D.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()
assert sum(bool(fuel.category(o.name)) for o in react.objects)==1093
# Reject stale footprints when attached equipment or services have moved.
check_crossings(crossings(react.objects))
counts = {g.name: len(g.objects) for g in groups}
assert tuple(counts.values()) == (3060, 4, 28, 28, 238, 12), counts
assert sum(m.type == 'BOOLEAN' for g in (cut, rxshell) for o in g.objects for m in o.modifiers) == 4
# Carry the lift and insulation checks alongside the same geometry used by installation.
fit = json.loads((covers/'fit.json').read_text())
for name, box in hook_bounds(react.objects,'.002').items():
    expected = fit['cap_hook_bounds_m'][name]
    if any(math.dist(a,b)>1e-6 for a,b in zip(box,expected)):
        raise ValueError(f'Cover recess no longer matches {name}')
cover_fit = {key: fit[key] for key in ('layer_mm', 'top_m', 'fixed_top_m', 'sampled_lifts_m',
                                      'stroke_mm', 'service_depth_mm')}
report = dict(cover_fit=cover_fit, collections=counts, covers=len(roots), objects=sum(counts.values()),
              scope='Reactor site before installation of the pump services and their four wall openings.')
(out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
print('SITE', report, flush=True)
shots = []
open_site = [react, cut, anc, air, stair]
fitted_view(shots, '01 | Reactor building', 'building', open_site, (-.8,-1,1.1), 1600)
fitted_view(shots, '02 | Plan', 'plan', open_site, (0,0,1), 1960)
fitted_view(shots, '03 | Shell and dome', 'exterior', [rxshell, react, stair, anc, air], (-.40, -1, .53), 1570)
fitted_view(shots, '04 | Vessel and catwalk', 'vessel', [react, stair], (.83,-1,.91), 1550)
cam = shots[-1][0].camera
cam.location = Vector((0, 0, -4)) + Vector((.83, -1, .91)).normalized()*145
cam.data.ortho_scale = 29
fitted_view(shots, '05 | North services', 'services', [anc], (-1,.6,.6), 1600)
win.scene = shots[0][0]
D.scenes.remove(sc)
D.orphans_purge(do_recursive=True)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.clip_end = 600
        sp.use_local_camera = False
        sp.shading.type = 'SOLID'
        sp.shading.color_type = 'MATERIAL'
        sp.region_3d.view_location = (0,0,0)
        sp.region_3d.view_distance = 53
        sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
save_model(out/'WISTR-reactor-site.blend', args.detail, intermediate=True)
if not args.build_only:
    for scene, key in shots:
        win.scene = scene
        scene.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
