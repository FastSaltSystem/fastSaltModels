"""Build the three D-096 salt circuits from the shared model and one pump."""
import argparse
import json
from pathlib import Path
import sys

import bpy

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/p) for p in ('scripts', 'src', 'models')]
from textual_graphics.blender_detail import add_detail_argument, save_model
from textual_graphics.shared_coolant import coolant, ENGINEERING
from wistr_site import PAD_Z
from plant_geometry import group, fitted_view
from coolant_headers import CIRC, ROWS, collectors, salt_tie
from coolant_pump_fit import cartridge, supports
from coolant_interface import check_circulation
from coolant_routes import PUMP_PITCH, PUMP_X, mains

parser = argparse.ArgumentParser(description=__doc__)
add_detail_argument(parser)
parser.add_argument('--build-only', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
src = root/'outputs'
out = src/'coolant-circulation'
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
D = bpy.data
win = bpy.context.window
specs = coolant.pipe_specs(ENGINEERING)
gallery = ENGINEERING['gallery']
legs = {leg['generator']: leg for leg in coolant.graphics_legs(ENGINEERING)}
circuits = {}
centers = {}
for num, row in gallery['circuits'].items():
    k = row['pair']
    leg = legs['SG-'+num]
    assert leg['pump'] == 'P-'+num and len(row['units']) == 2
    centers[k] = (PUMP_X, (1-'ABC'.index(k))*PUMP_PITCH, round(PAD_Z+gallery['discharge_z_m'], 6))
    circuits[k] = dict(leg, units=row['units'], headers=[row['hot_header'],row['cold_header']])
assert set(centers) == set('ABC') and gallery['branch_bore_mm']/1000 == CIRC.branch
suction_z = round(PAD_Z+gallery['suction_z_m'], 6)
pumps = group('Circulation pumps | existing locations')
loops = [group(f'Loop {k} | new connections') for k in 'ABC']
supports(pumps, centers)
routes = mains(loops, specs, centers, suction_z)
unit = cartridge(src)
for k, location in centers.items():
    ob = D.objects.new(circuits[k]['pump']+' | Loop '+k, None)
    ob.instance_type = 'COLLECTION'
    ob.instance_collection = unit
    ob.location = location
    ob.empty_display_size = .1
    pumps.objects.link(ob)
# Gallery geometry is shared source. Only the mains and pump row are exported
# to installation, where the six banks already have these same connections.
branches = collectors()
for k, g in zip('ABC', branches):
    g.name = 'Gallery connections | '+k
    for n in ('1','2'):
        for hot in (True, False):
            salt_tie(g, k+n, ROWS[k+n], hot)

offsets = check_circulation(pumps, loops, branches)
shots = []
all_parts = [pumps, *loops, *branches]
fitted_view(shots, '01 | Coolant circulation', 'circulation', all_parts, (-.7,-1,1.32), 1730)
fitted_view(shots, '02 | Plan', 'plan', all_parts, (0,0,1), 1980)
for i,k in enumerate('ABC'):
    station = group('Station view | '+k)
    for ob in pumps.objects:
        if ob.name.startswith((k+' | ', 'P-'+k+' | ', circuits[k]['pump']+' | ')):
            station.objects.link(ob)
    assert len(station.objects) == 16
    fitted_view(shots, f'0{i+3} | Loop {k} and '+circuits[k]['pump'], 'loop-'+k,
                [station, loops[i], branches[i]], (-.3,-1,.8), 1130)
fitted_view(shots, '06 | Pump frames and drives', 'pumps', [pumps], (-1,-.38,.32), 1480)
win.scene = shots[0][0]
for scene in list(D.scenes):
    if scene not in [sc for sc,_ in shots]:
        D.scenes.remove(scene)
D.orphans_purge(do_recursive=True)
assert len(D.scenes) == len(shots)
assert all(o.library is None and (not o.data or not o.data.library) for o in D.objects)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.clip_end = 600
        sp.use_local_camera = False
        sp.shading.type = 'SOLID'
        sp.shading.color_type = 'MATERIAL'
        sp.region_3d.view_location = (-12, 0, -3)
        sp.region_3d.view_distance = 36
        sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective = 'CAMERA'
report = dict(units='m', interface_offsets_m=offsets, circuits=circuits, pump_centers=centers, waypoints=routes,
              specifications=specs, source=ENGINEERING['_provenance']['model_sha256'],
              counts={g.name:len(g.objects) for g in [*all_parts,unit]})
(out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
bpy.context.preferences.filepaths.save_version = 0
save_model(out/'WISTR-coolant-circulation.blend', args.detail, intermediate=True)
if not args.build_only:
    for scene, key in shots:
        win.scene = scene
        scene.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
