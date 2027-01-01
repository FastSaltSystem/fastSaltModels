"""Build all six seated caps and sector tube plugs directly from Python."""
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
from textual_graphics.reactor_plugs import build_sector_plugs
from textual_graphics.reactor_tubing import build_sector_tubing_support
from sector_interface import category, labels, GROUPS, SUPPORTS, support_sector
from cover_envelopes import hook_bounds
from plant_geometry import group, fitted_view

D = bpy.data
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = ROOT/'outputs/sector-caps'
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
source = win.scene
b = SceneBuilder()
geo.palette(b)
d = reactor.dimensions()
for i in range(6):
    geo.build_sector_cap(b,reactor,d,i)
    # The plug travels with its core in the maintenance study. Only its seated
    # coordinate frame is needed here, with no core or presentation crops.
    b.assembly(f'reactor.sector_{i+1}.core','Datum',angle=i*60)
build_sector_plugs(b,reactor,d,inspection=False)
# Match the original cutaway preparation without adding its cutter.
for i in range(1,7):
    build_sector_tubing_support(b,reactor,d,i)
    geo.triangulate_shell(D.objects[f'reactor.sector_plug_{i}.stepped_body'])
datum = b.assembly('equipment.reactor_vessel','Datum',(0,0,layout.ORIGIN_Z),layout.ROTATION)
for ob in b.assemblies.values():
    if ob != datum and ob.parent is None:
        ob.parent = datum
bpy.context.view_layer.update()
# Freeze the installed pose in world coordinates as in the reference site.
scene = D.scenes.new('Assembly')
groups = {k:group(n) for k,n in GROUPS.items()}
supports = {i:group(n) for i,n in SUPPORTS.items()}
for c in (*groups.values(), *supports.values()):
    scene.collection.children.link(c)
dg = bpy.context.evaluated_depsgraph_get()
baked = {}
for ob in list(source.objects):
    sector = support_sector(ob.name)
    key = sector or category(ob.name)
    if ob.type != 'MESH' or not key:
        continue
    mesh = D.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
    mesh.transform(ob.matrix_world)
    mesh.update()
    obj = D.objects.new('tmp',mesh)
    obj['source_id'] = ob.name
    for prop in ('role','attachment','station_index','scope'):
        if prop in ob:
            obj[prop] = ob[prop]
    if sector:
        assert ob.parent.parent.name == ob['owner'] == f'reactor.sector_{sector}.core'
        obj['owner'] = ob['owner']
        supports[sector].objects.link(obj)
    else:
        groups[key].objects.link(obj)
    baked[ob.name] = obj
win.scene = scene
D.scenes.remove(source)
D.orphans_purge(do_recursive=True)
for obj in baked.values():
    obj.data.name = 'tmp'
for name,obj in baked.items():
    obj.name,obj.data.name = labels(name)
    assert (obj.name,obj.data.name)==labels(name)
    obj['sector_finish'] = obj.active_material.name
counts = {k:len(c.objects) for k,c in groups.items()}
frame_counts = {k:len(c.objects) for k,c in supports.items()}
assert len(baked)==366 and all(count==55 for count in counts.values()), counts
assert all(count==6 for count in frame_counts.values()), frame_counts
for i in groups:
    cap = f'reactor.cap_{i}.'
    plug = f'reactor.sector_plug_{i}.'
    assert cap+'plate' in baked and cap+'plug_face_seal' in baked
    assert plug+'stepped_body' in baked and plug+'core_side_attachment' in baked
    assert all(plug+f'support_frame_{j}' in baked for j in range(1,6))
    assert all(cap+f'plug_bolt_{j}_shaft' in baked for j in range(1,7))
    assert sum(n.startswith(plug) and n.endswith('_seal_weld') for n in baked)==6
bpy.context.view_layer.update()
bounds = hook_bounds(D.objects,'.002')
(out/'checks.json').write_text(json.dumps(dict(groups=counts,sector_supports=frame_counts,meshes=len(baked),
    hook_bounds=bounds),indent=2)+'\n')
shots = []
fitted_view(shots,'01 | Six seated caps','overview',list(groups.values()),(.5,-1,1.35))
fitted_view(shots,'02 | Caps and plugs from below','underside',list(groups.values()),(-.6,-1,-.85))
fitted_view(shots,'03 | Cap and plug 1','sector',[groups[1]],(1,-.6,.65),1650,1420)
# Share the installed hardware with a detail scene. Hide the plate and frame here only.
detail = group('Review | Plug 1 and fasteners')
for name,ob in baked.items():
    if name.startswith(('reactor.cap_1.plug_', 'reactor.sector_plug_1.stepped_body',
                        'reactor.sector_plug_1.pair_')):
        detail.objects.link(ob)
fitted_view(shots,'04 | Sector 1 plug detail','plug',[detail],(.8,-1,1.2),1650,1420)
# The supports are independent of the cap. Show one at its mating face for context.
joint = group('Review | Sector 1 plug body')
joint.objects.link(baked['reactor.sector_plug_1.stepped_body'])
fitted_view(shots,'05 | Fuel tank sector 1 support','support',[supports[1],joint],(1,-.65,.32),1650,1420)
fitted_view(shots,'06 | Six fuel tank sector supports','frames',list(supports.values()),(-.6,-1,-.85))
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
save_model(out/'WISTR-sector-caps.blend',args.detail,intermediate=True)
if not args.build_only:
    for sc,key in shots:
        win.scene = sc
        sc.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
