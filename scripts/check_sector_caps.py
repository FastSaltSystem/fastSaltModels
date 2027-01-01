"""Check the Full sector cap and plug model against a reference D-096 installation."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sector_interface import category, GROUPS, support_sector, SUPPORTS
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
        assert len(objects) == 330
        for sector, name in SUPPORTS.items():
            group = d.collections[name]
            assert not group.children and len(group.objects) == 6
            for ob in group.objects:
                assert support_sector(ob.name) == sector and category(ob.name) is None
                assert ob['owner'] == f'reactor.sector_{sector}.core'
                objects.append(ob)
        assert len(objects) == sum(o.type == 'MESH' for o in d.objects)
    else:
        objects = [o for o in d.collections[SITE[0]].objects if category(o.name) or support_sector(o.name)]
    result = {}
    for ob in objects:
        assert ob.name not in result, ob.name
        item = record(ob, False, set())
        item['site_finish'] = ob['sector_finish'] if standalone else ob.active_material.name
        result[ob.name] = item
    assert len(result) == 366, len(result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = read(args.model, True)
    expected = read(args.reference, False)
    compare(actual, expected)
    print(f'Matched {len(actual):,} meshes (330 cap and plug parts, 36 fuel sector support parts).')
