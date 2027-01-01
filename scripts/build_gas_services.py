"""Build the shared D-096 nitrogen and coolant gas services in plant coordinates."""
import argparse
import json
from pathlib import Path
import sys
import tomllib

import bmesh
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/p) for p in ('scripts', 'src', 'models')]
import gas_interface as gas
import nitrogen_draft
import wistr_coolant_pid_draft as cfg
from coolant_symbols import bind, route
from plant_geometry import fitted_view, group, mat
from reactor_building_layout import FLOOR_Z
from textual_graphics.blender_detail import add_detail_argument, save_model
from textual_graphics.building_hardware import palette
from textual_graphics.installation_utilities import nitrogen_skid
from textual_graphics.installation_clearance import segdist
from textual_graphics.static_scene import SiteBuilder
from wistr_attached_services_draft import NITROGEN_XY, NITROGEN_TANK_DIAMETER, NITROGEN_LIQUID_DIAMETER

D = bpy.data
ROOMS = ('N-601', 'N-602')


def cylinder_ids():
    """Keep the published mesh names without replaying the old creation order."""
    source = 'equipment.nitrogen_supply.'
    result = {source+'vacuum_jacket': 521, source+'bollard-2.8': 545, source+'bollard2.5': 546}
    for x, numbers in zip((-.55,0,.55), ((523,524),(534,536),(537,543))):
        for y, number in zip((-3.95,-3.05), numbers):
            result[source+f'vaporizer_tube{x}_{y}'] = number
    for name, numbers in (
        ('header_bracket', (437,512,514,515,707,710,714)),
        ('feed_wall_bracket', (715,718,722,723)),
        ('feed_rack_skid_post', (730,734)), ('feed_rack_rail', (726,731)),
        ('feed_rack_crossmember', (738,739,742,746)),
    ):
        for i, number in enumerate(numbers):
            result[f'site.nitrogen_distribution.{name}_{i}'] = number
    return result


def order_head_faces():
    """Keep D-096 face numbering on the two Blender UV spheres.

    Blender emits 48 longitude strips of 24 faces. The cyclic starting face
    in a strip depends on prior allocations. Reorder the generated faces,
    retaining their winding, UVs and vertex indices.
    """
    latitudes = (0,15,8,23,1,16,9,2,17,10,3,18,11,4,19,12,5,20,13,6,21,14,7,22)
    offsets = {
        'bottom': (1,6,21,12,3,17,9,0,14,6,20,11,3,17,8,23,14,5,19,11,2,16,8,22,
                   13,5,18,10,2,15,7,22,12,4,21,12,3,17,9,0,14,6,20,11,3,17,8,23),
        'top': (5,10,2,15,7,22,12,4,18,9,1,15,6,21,12,3,17,9,0,14,6,20,11,3,
                17,8,23,14,5,19,11,2,16,8,14,5,19,11,2,16,8,22,13,5,18,10,2,15),
    }
    for end, starts in offsets.items():
        mesh = D.objects['equipment.nitrogen_supply.'+end+'_head'].data
        bm = bmesh.new()
        bm.from_mesh(mesh)
        assert len(bm.faces) == 48*24
        faces = list(bm.faces)
        order = {}
        for strip, start in enumerate(starts):
            base = strip*24
            rows = sorted(faces[base:base+24], key=lambda f: -f.calc_center_median().z)
            for i, row in enumerate(latitudes):
                order[rows[row]] = base + (i+start)%24
        bm.faces.sort(key=order.get)
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()


def stations_and_branches(pid):
    b = SiteBuilder()
    palette(b)
    b.material('pid_gas','#397D83',metallic=.35,roughness=.36)
    nitrogen_skid(b, (*NITROGEN_XY, FLOOR_Z), NITROGEN_TANK_DIAMETER, NITROGEN_LIQUID_DIAMETER)
    order_head_faces()
    # D-096 retains this named modifier with no cutting tool attached.
    pad = D.objects['equipment.nitrogen_supply.pad']
    cut = pad.modifiers.new('Use existing reactor sub-floor inside its footprint', 'BOOLEAN')
    cut.operation, cut.solver = 'DIFFERENCE', 'EXACT'
    data = dict(model=pid, coverage=[], routes={})
    b.assembly('coolant.pid.routes','Coolant gas piping')
    nitrogen_draft.preparation_station(b, data, cfg.GAS['panel'], bind)
    nitrogen_draft.distribution(b, data, cfg, FLOOR_Z, route, bind)
    nitrogen_draft.add_return(b, data, cfg, FLOOR_Z, route, bind, rooms=False)
    bpy.context.view_layer.update()
    stations = group(gas.STATIONS)
    rooms = group('Review only | N-601 and N-602')
    names = cylinder_ids()
    # Match installation order for the downstream contact report.
    parts = (o for o in bpy.context.scene.objects if o.type in {'MESH','CURVE'})
    for ob in sorted(parts, key=lambda o: o.name, reverse=True):
        world = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = world
        if ob.name in names:
            ob.data.name = f'Cylinder.{names.pop(ob.name):03}'
        # D-096 moved the B-401 terminal north to clear the enlarged TK-401 bay.
        if ob.name.startswith('coolant.pid.B-401.'):
            ob.location.y += 2.60
        if ob.name in ('coolant.pid.routes.G-403','coolant.pid.routes.N-603'):
            for point in ob.data.splines[0].points:
                if point.co.y < 27.2 and point.co.x > 14:
                    point.co.y += 2.60
        target = rooms if ob.get('pid_tag') in ROOMS else stations
        target.objects.link(ob)
    assert not names, names
    assert len(stations.objects) == 67 and len(rooms.objects) == 2
    return stations, rooms


def check_interfaces(pid, stations, headers, rooms):
    """Check the installed centerlines and the two additional room takeoffs."""
    def points(ob):
        return [ob.matrix_world @ pt.co.xyz for pt in ob.data.splines[0].points]

    def contact(point, path):
        return min(segdist(point, point, a, b)[0] for a,b in zip(path, path[1:]))

    routes = {ob['pid_tag']: points(ob) for c in (stations, headers, rooms)
              for ob in c.objects if 'pid_tag' in ob}
    offsets = {tag:contact(routes[tag][0], routes['H-601']) for tag in ('N-601','N-602','N-603')}
    offsets['N-600A'] = (routes['N-600'][-1]-routes['H-601'][0]).length
    offsets['J-600'] = contact(routes['N-604'][0], routes['N-600'])
    vaporizer = stations.objects['equipment.nitrogen_supply.vaporizer_upper_header']
    offsets['B-601'] = (routes['N-600'][0]-points(vaporizer)[-1]).length
    prep = stations.objects['coolant.pid.B-401.station_envelope'].matrix_world.translation
    receiver = stations.objects['coolant.pid.B-404.receiving_interface'].matrix_world.translation
    offsets['B-401 supply'] = (routes['N-603'][-1]-prep-Vector((0,.225,0))).length
    offsets['B-401 return'] = (routes['G-403'][0]-prep-Vector((0,0,.50))).length
    offsets['B-404 top'] = (routes['G-403'][-1]-receiver-Vector((0,0,.50))).length
    offsets['B-404 side'] = (routes['G-404'][-1]-receiver+Vector((.425,0,-.05))).length
    assert max(offsets.values()) < 1e-5, offsets
    return dict(installed_parts=len(stations.objects)+len(headers.objects), review_only=ROOMS,
                interface_offsets_m=offsets, pump_ports=gas.check_pid(pid))


def annotate_plan(scene, stations, headers, ports):
    """Add readable line weights and pump handoffs in the plan view only."""
    overlay = group('Plan only | enlarged lines and labels')
    scene.collection.children.link(overlay)
    ink = mat('Plan | text', '22394b')
    supply = mat('Plan | nitrogen', '00669c')
    coolant = mat('Plan | coolant return', 'a11d62')
    leakage = mat('Plan | leakage', '743494')
    colors = {'N-600': supply, 'H-601': supply, 'N-603': supply,
              'N-604': supply, 'G-403': coolant, 'G-404': leakage}
    for obj in (*stations.objects, *headers.objects):
        tag = obj.get('pid_tag')
        if tag in colors:
            curve = obj.data.copy()
            curve.bevel_depth = .081
            curve.materials.clear()
            curve.materials.append(colors[tag])
            copy = D.objects.new('Plan | '+tag, curve)
            copy.matrix_world = obj.matrix_world
            overlay.objects.link(copy)

    def label(text, x, y, material=ink, size=.82):
        font = D.curves.new('Plan | '+text, 'FONT')
        font.body, font.size, font.align_y = text, size, 'CENTER'
        font.materials.append(material)
        obj = D.objects.new(font.name, font)
        obj.location = (x, y, 4)
        overlay.objects.link(obj)

    label('H-601   Clean nitrogen', -6.8, 32.9, supply)
    label('N-603   Coolant preparation', 10.1, 38.3, supply)
    label('G-403   Coolant return', 3, 29.8, coolant)
    label('B-404   Gas treatment', 3, 27.7)
    label('B-401   Makeup and return', 12, 27.6)
    label('B-601   Nitrogen tank and vaporizer', -13, 18.2)
    label('N-600', -10.2, 20.65, supply)
    label('J-600', -6.5, 23.25)
    label('Pump headers', -11, 10.2, size=1.05)
    label('H-604   Nitrogen supply', -11, 8.6, supply)
    label('H-404   Seal leakage return', -11, 7.3, leakage)
    for pump, port in ports.items():
        x, y, _ = port['supply']
        label(pump, x+.8, y+.6)
        for service, color in (('supply', supply), ('leakage', leakage)):
            px, py, _ = port[service]
            label('●', px-.22, py, color, .7)
    label('D-096   Gas services', -11, 1, size=1.45)
    label('Lines enlarged for visibility. Use scene 01 for dimensions.', -11, -.7, size=.76)
    scene.display.shading.light = 'FLAT'
    scene.display.shading.show_cavity = False


def views(stations, headers, rooms, ports):
    def subset(title, prefixes):
        c = group(title)
        for obj in stations.objects:
            if obj.name.startswith(prefixes):
                c.objects.link(obj)
        return c
    skid = subset('Detail | bulk nitrogen', ('equipment.nitrogen_supply.',))
    north = subset('Detail | room services', ('site.nitrogen_distribution.header_',
                   'coolant.pid.routes.H-601','coolant.pid.routes.N-603','coolant.pid.B-401.',
                   'coolant.pid.B-404.', 'coolant.pid.routes.G-403'))
    shots = []
    fitted_view(shots, '01 | D-096 gas services', 'services', [stations,headers], (.65,-.55,1.6))
    fitted_view(shots, '02 | Nitrogen tank and vaporizer', 'source', [skid], (-.65,-1,.48))
    fitted_view(shots, '03 | Distribution and returns', 'distribution', [stations,headers], (0,0,1), 1800, 1880)
    annotate_plan(shots[-1][0], stations, headers, ports)
    fitted_view(shots, '04 | Room feeds with N-601 and N-602 for review', 'rooms', [north,rooms], (.12,-.45,1.0))
    return shots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-only', action='store_true')
    add_detail_argument(parser)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    pid = tomllib.loads((ROOT.parent/'fastSalt'/cfg.PID).read_text())
    out = ROOT/'outputs/gas-services'
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    win = bpy.context.window
    initial = win.scene
    stations, rooms = stations_and_branches(pid)
    headers = group(gas.HEADERS)
    gas.pump_headers(headers, mat('Nitrogen | supply','1687d9'), mat('Gas | leakage return','9540be'))
    bpy.context.view_layer.update()
    report = check_interfaces(pid, stations, headers, rooms)
    shots = views(stations, headers, rooms, report['pump_ports'])
    win.scene = shots[0][0]
    D.scenes.remove(initial)
    D.orphans_purge(do_recursive=True)
    bpy.context.view_layer.update()
    assert not D.libraries and len(headers.objects)==2
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            sp = area.spaces.active
            sp.overlay.show_overlays = False
            sp.clip_end = 600
            sp.use_local_camera = False
            sp.shading.type = 'SOLID'
            sp.shading.color_type = 'MATERIAL'
            sp.region_3d.view_location = (0,15,-4)
            sp.region_3d.view_distance = 45
            sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_perspective = 'CAMERA'
    (out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
    bpy.context.preferences.filepaths.save_version = 0
    save_model(out/'WISTR-gas-services.blend', args.detail, intermediate=True)
    if not args.build_only:
        for scene, key in shots:
            win.scene = scene
            scene.render.filepath = str(out/(key+'.png'))
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
