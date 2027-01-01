"""Check the Full fuel maintenance model against a reference D-096 installation."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fuel_interface import category, GROUPS
from check_reactor_site import record, compare
from storage_installation import SITE


def read(path, standalone):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    d = bpy.data
    assert not d.libraries
    if standalone:
        objects = []
        for key, name in GROUPS.items():
            group = d.collections[name]
            assert not group.children
            for ob in group.objects:
                assert category(ob.name) == key and ob.type == 'MESH', ob.name
                objects.append(ob)
        assert len(objects) == sum(o.type == 'MESH' for o in d.objects)
    else:
        objects = [o for o in d.collections[SITE[0]].objects if category(o.name)]
    result = {}
    for ob in objects:
        assert ob.name not in result, ob.name
        item = record(ob, False, set())
        item['site_finish'] = ob['fuel_finish'] if standalone else ob.active_material.name
        result[ob.name] = item
    assert len(result) == 1093, len(result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = read(args.model, True)
    expected = read(args.reference, False)
    compare(actual, expected)
    print(f'Matched {len(actual):,} fuel maintenance meshes across {len(GROUPS)} collections.')
