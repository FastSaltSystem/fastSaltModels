"""Compare the standalone north service buildings with an installed D-096 reference."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_reactor_site import ROOM_OPENINGS, SITE, compare, record
from site_buildings_interface import GROUPS, ROOMS, ROOF, category


def inspect(path, installed):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    d = bpy.data
    assert not d.libraries, list(d.libraries)
    if installed:
        groups = [SITE[2]]
        assert SITE[2] in d.scenes['11 | Full installation'].collection.children
    else:
        groups = GROUPS
        assert set(d.collections.keys()) == set(groups)
        views = [set(groups), {ROOMS}, {ROOMS}, {ROOMS, ROOF}]
        for scene, expected in zip(sorted(d.scenes, key=lambda s: s.name), views, strict=True):
            assert set(scene.collection.children.keys()) == expected, scene.name
            assert all(o.type == 'CAMERA' for o in scene.collection.objects)
    openings = set()
    parts = {}
    for name in groups:
        source = d.collections[name]
        assert not source.children and source.objects
        for ob in source.objects:
            owner = category(ob.name)
            assert installed or owner == name, ob.name
            assert (owner, ob.name) not in parts, ob.name
            parts[owner, ob.name] = record(ob, installed, openings)
    assert openings == (ROOM_OPENINGS if installed else set()), openings
    return parts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = inspect(args.model, False)
    compare(actual, inspect(args.reference, True))
    print(f'Matched {len(actual)} site building objects across {len(GROUPS)} collections. '
          f'Confirmed {len(ROOM_OPENINGS)} additional pump service cuts in the installation.')
