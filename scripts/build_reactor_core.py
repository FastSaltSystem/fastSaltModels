"""Standalone seated WISTR sectors in plant coordinates, from local Python sources."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/p) for p in ('scripts', 'src', 'models')]
import absorber_layout as layout
import core_interface as core
import wistr_reactor as reactor
from plant_geometry import fitted_view, group
from sector_interface import labels
from textual_graphics import reactor_geometry as geo
from textual_graphics.blender_detail import add_detail_argument, save_model
from textual_graphics.reactor_checks import check_bores
from textual_graphics.reactor_extraction import build_pickups
from textual_graphics.reactor_plugs import plug_steel
from textual_graphics.reactor_tubing import build_core_tubing, build_sector_tubing_support
from textual_graphics.static_scene import SceneBuilder

D = bpy.data


def build():
    b = SceneBuilder()
    geo.palette(b)
    d = reactor.dimensions()
    geo.build_core(b, reactor, d, include_absorbers=False)
    geo.build_supports(b, reactor, d, core_only=True)
    build_core_tubing(b, reactor, d)
    plug_steel(b)
    for i in core.SUPPORTS:
        build_sector_tubing_support(b, reactor, d, i)
    # The study cuts the lifting reliefs in the maintenance pose. Blender's
    # Boolean triangulation depends on the world transform even for local cuts.
    number = reactor.MAINTENANCE['sector']
    moving = b.assemblies[f'reactor.sector_{number}']
    if reactor.MAINTENANCE['enabled']:
        # Use the same angle precision as the four-bar assembly in Blender.
        angle = Euler((0, 0, math.radians(30+60*(number-1)))).z
        travel = reactor.linkage_dimensions()['length']
        moving.location = geo.raised_sector_delta(travel, angle)
    build_pickups(b, reactor, d)
    moving.location = (0,0,0)
    bpy.context.view_layer.update()
    checks = check_bores(b, d, reactor)
    # Linkage hardware stays in the extraction study.
    checks.pop('link_pin_holes_and_overhang_checked')
    datum = b.assembly('equipment.reactor_vessel','Datum',(0,0,layout.ORIGIN_Z),layout.ROTATION)
    for root in b.assemblies.values():
        if root != datum and root.parent is None:
            root.parent = datum
    bpy.context.view_layer.update()
    return checks


def freeze(source):
    """Bake the seated pose. Keep the support IDs required by the installed model."""
    groups = {key: group(name) for key, name in core.GROUPS.items()}
    work = D.scenes.new('Assembly')
    for c in groups.values():
        work.collection.children.link(c)
    dg = bpy.context.evaluated_depsgraph_get()
    parts = {}
    for ob in source.objects:
        if ob.type != 'MESH':
            continue
        key = core.classify(ob.name)
        assert key in groups, ob.name
        mesh = D.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
        mesh.transform(ob.matrix_world)
        mesh.update()
        obj = D.objects.new('tmp', mesh)
        obj['source_id'] = ob.name
        obj['sector'] = key[0]
        if key[1] == 'frame':
            assert ob.parent.parent.name == ob['owner'] == f'reactor.sector_{key[0]}.core'
            obj['sector_finish'] = ob.active_material.name
        for prop in ('owner', 'role', 'through_hole_count', 'hole_pattern', 'attachment',
                     'station_index', 'connection_type', 'pair_number', 'outside_diameter'):
            if prop in ob:
                obj[prop] = ob[prop]
        groups[key].objects.link(obj)
        parts[ob.name] = obj
    bpy.context.window.scene = work
    D.scenes.remove(source)
    D.orphans_purge(do_recursive=True)
    for obj in parts.values():
        obj.data.name = 'tmp'
    for name, obj in parts.items():
        ids = labels(name) if core.classify(name)[1] == 'frame' else (name, name)
        obj.name, obj.data.name = ids
        assert (obj.name, obj.data.name) == ids
    for i in core.SUPPORTS:
        counts = {k:len(groups[i,k].objects) for k in core.PARTS}
        assert counts == dict(tank=1, reflectors=4, services=6, pickups=12, top_pickups=4, frame=6), counts
    assert len(groups[0,'base'].objects) == 30
    return work, groups


def views(groups):
    shots = []
    def show(title, key, indices, parts, direction, h=1600, w=1720, base=False):
        selected = [groups[i,p] for i in indices for p in parts]
        if base:
            selected.append(groups[0,'base'])
        fitted_view(shots, title, key, selected, direction, h, w)

    all_six = range(1,7)
    show('01 | Six fuel sectors', 'sectors', all_six, ('tank','services','frame','pickups'), (.48,-1,.83))
    show('02 | Core and reflectors', 'assembled', all_six, core.PARTS, (.48,-1,.83), base=True)
    show('03 | Sector 1 with reflectors', 'sector', [1], core.PARTS, (.88,-.55,.45), 1780, 1150)
    show('04 | Sector 1 tank and tubing', 'tank', [1], ('tank','services','frame'), (.88,-.55,.52), 1780, 1150)
    show('05 | Coolant passages', 'plan', all_six, ('tank',), (0,0,1), 1750, 1750)
    show('06 | Sector 1 service tubes and frame', 'tubes', [1], ('services','frame'), (.55,-1,.27), 1780, 1100)
    show('07 | Installed tubing supports', 'frames', all_six, ('frame',), (-.6,-1,.76))
    return shots


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build-only', action='store_true')
    add_detail_argument(parser)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    out = ROOT/'outputs/reactor-core'
    out.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    win = bpy.context.window
    report = build()
    work, groups = freeze(win.scene)
    report.update(collections={c.name:len(c.objects) for c in groups.values()},
                  installed_in_d096=list(core.SUPPORTS.values()),
                  scope='Visual geometry. Passage pattern from the reactor study.')
    shots = views(groups)
    win.scene = shots[0][0]
    D.scenes.remove(work)
    D.orphans_purge(do_recursive=True)
    assert not D.libraries and len(D.meshes) == 228
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            sp = area.spaces.active
            sp.overlay.show_overlays = False
            sp.clip_end = 600
            sp.use_local_camera = False
            sp.shading.type = 'SOLID'
            sp.shading.color_type = 'MATERIAL'
            sp.region_3d.view_location = (0,0,-5)
            sp.region_3d.view_distance = 10
            sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_perspective = 'CAMERA'
    (out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
    bpy.context.preferences.filepaths.save_version = 0
    save_model(out/'WISTR-reactor-core.blend', args.detail, intermediate=True)
    if not args.build_only:
        for scene,key in shots:
            win.scene = scene
            scene.render.filepath = str(out/(key+'.png'))
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
