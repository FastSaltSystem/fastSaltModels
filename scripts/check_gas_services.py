"""Compare the two shared Gas Services collections to an installed D-096 plant."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_reactor_site import record
import gas_interface as gas


def snapshot(path, standalone):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    d = bpy.data
    assert not d.libraries
    stations = d.collections[gas.STATIONS]
    lines = d.collections[gas.HEADERS if standalone else gas.LINES]
    if standalone:
        assert len(d.scenes) == 4 and all(s.camera for s in d.scenes)
        assert len(lines.objects) == 2
        scenes = ['01 | D-096 gas services', '03 | Distribution and returns']
        review = d.scenes['04 | Room feeds with N-601 and N-602 for review']
        assert all('coolant.pid.routes.'+tag in review.objects for tag in ('N-601','N-602'))
    else:
        scenes = ['10 | Installed gallery','11 | Full installation']
    objects = [*stations.objects, lines.objects[gas.SUPPLY], lines.objects[gas.RETURN]]
    assert len(objects) == 69
    for name in scenes:
        scene = d.scenes[name]
        assert all(ob.name in scene.objects for ob in objects)
        assert all('coolant.pid.routes.'+tag not in scene.objects for tag in ('N-601','N-602'))
    return {ob.name: record(ob, False, set()) for ob in objects}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = snapshot(args.model, True)
    expected = snapshot(args.reference, False)
    assert actual.keys() == expected.keys(), actual.keys() ^ expected.keys()
    diff = [(k,[v for v in rec if rec[v] != expected[k][v]]) for k,rec in actual.items() if rec != expected[k]]
    for k, fields in diff[:6]:
        for field in fields:
            print(k, field, str(actual[k][field])[:120], str(expected[k][field])[:120])
    if diff:
        raise ValueError(f'{len(diff)} differences, first 10: {diff[:10]}')
    print(f'Matched {len(actual)} gas service objects in both installed views.')


if __name__ == '__main__':
    main()
