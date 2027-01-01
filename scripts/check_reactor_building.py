"""Compare an empty building to the structural subset of a Full D-096 plant."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from building_interface import ACCESS, STRUCTURE
from check_reactor_site import SHELL_OPENINGS, SITE, compare, record


def inspect(path, installed):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    d = bpy.data
    assert not d.libraries, list(d.libraries)
    if installed:
        scene = d.scenes['11 | Full installation']
        assert all(name in scene.collection.children for name in SITE)
    else:
        review = 'Review only | Earlier circular crane'
        views = [(0, 1, 2, 3), (0, 1, 2, 3), (0, 2, 3, 4), (0, 3), (0, 1, 3)]
        assert len(d.scenes) == len(views)
        for i, (scene, indices) in enumerate(zip(sorted(d.scenes, key=lambda s: s.name), views)):
            groups = {STRUCTURE[j] for j in indices}
            if i == 4:
                groups.add(review)
            assert set(scene.collection.children.keys()) == groups, scene.name
            assert all(ob.type == 'CAMERA' for ob in scene.collection.objects), scene.name
        assert len(d.collections[review].objects) == 17
        assert set(d.collections.keys()) == {*STRUCTURE, review}, list(d.collections.keys())
    openings = set()
    parts = {}
    shell = (SITE[0], SITE[1], SITE[3], SITE[4], SITE[5])
    for i, name in enumerate(shell if installed else STRUCTURE):
        group = d.collections[name]
        assert not group.children
        for ob in group.objects:
            if installed and i == 0 and not ob.name.startswith((*ACCESS, 'Floor')):
                continue
            if installed and i == 2 and not ob.name.startswith('Wall opening tool'):
                continue
            parts[i, ob.name] = record(ob, installed, openings)
    assert openings == (SHELL_OPENINGS if installed else set()), openings
    return parts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--report-mesh-names', action='store_true',
                        help='Report generated mesh name differences separately for older files.')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = inspect(args.model, False)
    expected = inspect(args.reference, True)
    compare(actual, expected, args.report_mesh_names)
    print(f'Matched {len(actual)} building objects across {len(STRUCTURE)} collections. '
          f'Confirmed {len(SHELL_OPENINGS)} additional pump service cuts in the installation.')
