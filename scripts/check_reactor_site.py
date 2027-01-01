"""Compare a full reactor-site build with the six site collections in a D-096 plant."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry_signature import digest, signature
from storage_installation import SITE

# Station service cutters belong to the pump gas installation, not the site.
SHELL_OPENINGS = {('Lower drum', 'Clean supply sleeve'), ('Lower drum', 'Leakage sleeve')}
ROOM_OPENINGS = {('site.combined_process.roof.001', 'Return entry'),
                 ('site.combined_process.north_10.001', 'G-403 entry')}
OPENINGS = SHELL_OPENINGS | ROOM_OPENINGS


def record(ob, installed, openings):
    data = {} if ob.type == 'EMPTY' else signature(ob)
    if ob.type == 'MESH':
        data['face_materials'] = digest(ob.data.polygons, 'material_index', 1, 'i')
    data.update(kind=ob.type, parent=ob.parent and ob.parent.name,
                matrix=tuple(map(tuple, ob.matrix_basis)),
                parent_inverse=tuple(map(tuple, ob.matrix_parent_inverse)),
                visibility=(ob.hide_render, ob.hide_viewport),
                finishes=[(tuple(m.diffuse_color), m.metallic, m.roughness)
                          if (m := slot.material) else None for slot in ob.material_slots])
    mods = []
    for m in ob.modifiers:
        if installed and (ob.name, m.name) in OPENINGS:
            assert m.type == 'BOOLEAN' and m.operation == 'DIFFERENCE' and m.object
            openings.add((ob.name, m.name))
            continue
        if m.type == 'BOOLEAN':
            mods.append((m.name, m.operation, m.solver, m.object and m.object.name))
        elif m.type == 'BEVEL':
            mods.append((m.name, m.width, m.segments))
        else:
            raise ValueError((ob.name, m.type))
    data['modifiers'] = mods
    return data


def inspect(path, installed):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    d = bpy.data
    assert not d.libraries
    if installed:
        scene = d.scenes['11 | Full installation']
        assert all(name in scene.collection.children for name in SITE)
    else:
        assert all(name in d.scenes['01 | Reactor building'].collection.children for name in SITE[:-1])
        assert SITE[-1] in d.scenes['03 | Shell and dome'].collection.children
    openings = set()
    parts = {}
    for name in SITE:
        group = d.collections[name]
        assert not group.children
        for ob in group.objects:
            parts[name, ob.name] = record(ob, installed, openings)
    assert openings == (OPENINGS if installed else set())
    return parts


def compare(actual, expected, report_mesh_names=False):
    if report_mesh_names:
        for key in sorted(actual.keys() & expected.keys()):
            if actual[key]['kind'] == expected[key]['kind'] == 'MESH':
                a, b = actual[key].pop('data'), expected[key].pop('data')
                if a != b:
                    print(f'Mesh name for {key[1]}: {a} (model), {b} (reference)')
    errors = []
    for key in sorted(actual.keys() | expected.keys()):
        if key not in actual or key not in expected:
            errors.append((key, 'missing' if key not in actual else 'extra'))
        elif actual[key] != expected[key]:
            errors.append((key, [k for k in expected[key] if expected[key][k] != actual[key].get(k)]))
    if errors:
        raise ValueError(f'{len(errors)} differences, first 12: {errors[:12]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--maintenance-reference', type=Path,
                        help='Include the in-vessel geometry omitted from the original D-096 installation.')
    parser.add_argument('--report-mesh-names', action='store_true',
                        help='Report differing mesh datablock names separately for older files.')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = inspect(args.model, False)
    expected = inspect(args.reference, True)
    if args.maintenance_reference:
        from check_absorber_system import read
        extra = read(args.maintenance_reference, 'maintenance')
        assert len(extra) == 174 and len(expected) == 3196
        expected.update({(SITE[0],name): data for name,data in extra.items()})
    compare(actual, expected, args.report_mesh_names)
    print(f'Matched {len(actual)} objects across {len(SITE)} site collections. '
          f'Confirmed {len(OPENINGS)} additional pump service cuts in the installation.')
