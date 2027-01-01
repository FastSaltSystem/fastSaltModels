"""Site-owned connections between the independent D-096 assemblies."""
import tomllib

import bpy
from mathutils import Vector

from coolant_symbols import bind, symbols, transfer_path
from fuel_gas import channel_layout, finish, PANEL_COLOR, piece_mesh
from reactor_building_layout import FLOOR_Z
from textual_graphics.installation_utilities import polar, service_line
from textual_graphics.static_scene import SceneBuilder


def build_transfer(target, pid):
    line = pid['lines']['L-401']
    valve = pid['valves']['V-401']
    sensor = pid['instruments']['TT-401']
    assert (line['from'], line['to']) == ('R-101.bottom', 'P-401.reactor_side')
    assert valve['line'] == sensor['on'] == 'L-401'
    spec = dict(bare_od=line['od_mm']/1000, bore=line['bore_mm']/1000,
                jacket_od=(line['od_mm'] + 2*line['radial_insulation_mm'])/1000)
    b = SceneBuilder()
    b.material('rail', '#768895', metallic=.5, roughness=.28)
    b.material('cold', '#3E7468', metallic=.25, roughness=.4)
    b.material('pid_proposed', '#BA8834', metallic=.35, roughness=.36)
    root = b.assembly('connections.coolant_transfer', 'Utility piping')
    tap = Vector(polar(2.90, 45, -8.32))
    inlet = Vector((20.5, 13.575, FLOOR_Z+.40))
    guide = service_line(b, 'reactor_to_pump', root, transfer_path(tap, inlet, FLOOR_Z), spec)
    bpy.context.view_layer.update()
    route = dict(points=[list(guide.matrix_world @ Vector(q.co[:3]))
                         for q in guide.data.splines[0].points], radius=spec['jacket_od']/2)
    data = dict(model=dict(lines={'L-401': line}, valves={'V-401': valve},
                           instruments={'TT-401': sensor}, relief_devices={}),
                routes={'L-401': route}, coverage=[])
    bind(data, 'lines', 'L-401', [guide.name+'.metal', guide.name+'.insulation'])
    symbols(b, data, FLOOR_Z, relief_scope=None)

    # Preserve the published D-096 object and mesh IDs independently of import order.
    cylinders = {'coolant.pid.symbols.V-401.stem': 'Cylinder.1712',
                 'coolant.pid.symbols.TT-401.mount_reservation': 'Cylinder.1737'}
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert len(parts) == 7
    for part in parts:
        mesh = bpy.data.meshes.new_from_object(part.evaluated_get(dg), depsgraph=dg)
        mesh.transform(part.matrix_world)
        mesh.update()
        suffix = '.002' if part.name.startswith(guide.name+'.') else '.001'
        mesh.name = cylinders.get(part.name, part.name+suffix)
        ob = bpy.data.objects.new(part.name+'.002', mesh)
        ob['source_id'] = part.name
        ob['group'] = part.users_collection[0].name
        for key in part.keys():
            if key.startswith('pid_'):
                ob[key] = part[key]
        target.objects.link(ob)


def build_services(target, pid_path):
    build_transfer(target, tomllib.loads(pid_path.read_text()))
    panel = finish('FM gas | panel', PANEL_COLOR)
    _, panels = channel_layout()
    assert len(panels) == 12
    for name, at, axis, dims in panels:
        mesh = piece_mesh(name, at, axis, dims)
        mesh.materials.append(panel)
        ob = bpy.data.objects.new(name+'.001', mesh)
        ob['unit'] = ob['tank'] = 0
        ob['service'] = 'panel'
        target.objects.link(ob)
