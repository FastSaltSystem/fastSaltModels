"""Build the attached D-096 service rooms and stacks directly from local Python."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'src'), str(ROOT/'models')]
import reactor_building_layout as layout
from wistr_attached_services_draft import COMBINED, RELEASE_STACK_XY
from wistr_site import PROCESS_ANNEX
from textual_graphics.blender_detail import add_detail_argument, save_model
from textual_graphics.static_scene import SiteBuilder
from textual_graphics.building_hardware import palette, stacks
from textual_graphics.building_annex import building
from plant_geometry import fitted_view, group
from site_buildings_interface import AIR, GROUPS, RELEASE, ROOF, ROOMS, category

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
inputs = ROOT/'outputs'
out = inputs/'site-buildings'
out.mkdir(parents=True, exist_ok=True)
D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
floor = layout.FLOOR_Z


def north(b, targets):
    if not math.isclose(COMBINED['shared_radius'], layout.BUILDING['diameter']/2):
        raise ValueError('Service room floor and roof must meet the reactor drum')
    stacks(b,layout)
    b.material('process_gas','#946FA8',metallic=.2,roughness=.4)
    p = PROCESS_ANNEX
    r = p['release_stack_diameter']/2
    stack = b.assembly('site.offgas_release_stack','Off-gas release',(*RELEASE_STACK_XY,floor))
    b.box('footing',stack,(2,2,.35),(0,0,.175),'concrete')
    b.annulus('barrel',stack,r-.025,r,0,p['release_stack_height'],'process_gas')
    b.ring('open_rim',stack,r,p['release_stack_height'],.035,'rail')
    b.material('attached_annex','#BBC4BA',roughness=.72)
    p = COMBINED
    room,_ = building(b,'site.combined_process',p,(0,0,p['shared_radius']),'attached_annex',
                      [(-4,-1,3.5),(7,11,4.2)])
    x = p['divider_x']
    start = math.sqrt(p['shared_radius']**2-x*x)
    b.box('partition',room,(p['divider_thickness'],p['north_y']-start,p['height']),
          (x,(p['north_y']+start)/2,floor+p['height']/2),'attached_annex')
    left,right = p['x_bounds']
    b.box('combined_receiving_apron',room,(right-left,4,.10),
          ((left+right)/2,p['north_y']+2,floor-.05),'floor')
    bpy.context.view_layer.update()
    for source in ('Stacks','Off-gas release','Attached service buildings'):
        for o in b.collection(source).objects:
            if o.type=='EMPTY':
                continue
            obj = o.copy()
            obj.parent = None
            obj.matrix_world = o.matrix_world
            targets[category(obj.name)].objects.link(obj)
            if o.name in ('building.stack_1.tube','building.stack_1.mouth'):
                obj.data.name = 'Cylinder.063' if o.name.endswith('tube') else 'Cylinder.064'
            # Retain inactive modifier labels from the old site, including null targets.
            labels = {'barrel':['stack_release_nozzle'], 'west':['release_outlet'],
                      'floor':['Use existing reactor sub-floor inside its footprint']}
            label = o.name.split('.')[-1]
            cuts = labels.get(label,[])
            if label.startswith('north_'):
                cuts = ['nitrogen_room_1','nitrogen_room_2']
                if label=='north_10':
                    cuts.append('return_gas')
            for name in cuts:
                mod = obj.modifiers.new(name,'BOOLEAN')
                mod.operation = 'DIFFERENCE'
                mod.solver = 'EXACT'


sc = win.scene
targets = {key: group(key) for key in GROUPS}
builder = SiteBuilder()
palette(builder)
north(builder, targets)
for c in list(sc.collection.children):
    sc.collection.children.unlink(c)
for c in targets.values():
    sc.collection.children.link(c)
D.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()
counts = {key: len(c.objects) for key, c in targets.items()}
assert all(counts.values())
report = dict(collections=counts, objects=sum(counts.values()),
              shared_wall_radius_m=COMBINED['shared_radius'],
              scope='Service rooms and stacks before the two pump service openings.')
print('SITE BUILDINGS', report, flush=True)
(out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
air, release, rooms, roof = (targets[k] for k in GROUPS)
shots = []
fitted_view(shots, '01 | Service buildings and stacks', 'site', [rooms, roof, air, release], (1,1.4,.87), 1640)
fitted_view(shots, '02 | Rooms and receiving apron', 'rooms', [rooms], (-.5,-1,1.3), 1440)
fitted_view(shots, '03 | Shared wall plan', 'plan', [rooms], (0,0,1), 1480)
fitted_view(shots, '04 | Receiving doors', 'doors', [rooms, roof], (.45,1,.55), 1360)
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
save_model(out/'WISTR-site-buildings.blend', args.detail, intermediate=True)
if not args.build_only:
    for scene, key in shots:
        win.scene = scene
        scene.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
