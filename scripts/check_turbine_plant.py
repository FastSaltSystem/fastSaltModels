"""Compare standalone turbine geometry against an independently saved full D-096 plant."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry_signature import signature
from turbine_interface import ENDS, check_connections

HALL = 'Turbine hall | machinery and piping'
SHELL = 'Site | turbine exterior'
MAINS = 'Pipes | steam and feedwater'


def inspect(path, installed):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    data = bpy.data
    assert not data.libraries
    hall, shell, mains = [data.collections[k] for k in (HALL, SHELL, MAINS)]
    assert len(mains.objects) == (16 if installed else 2)
    if installed:
        assert all(g.name in data.scenes['11 | Full installation'].collection.children
                   for g in (hall, shell, mains))
    check_connections(hall, mains, installed)
    return {(g.name, o.name): (signature(o), o.active_material.name) for g in (hall, shell, mains)
            for o in g.objects if g != mains or o.name in ENDS}


if __name__ == '__main__':
    model, reference = map(Path, sys.argv[sys.argv.index('--')+1:])
    actual = inspect(model, False)
    expected = inspect(reference, True)
    # Material IDs can be suffixed during append. Compare appearance above,
    # and separately report ID differences between the two files.
    ids = [key for key in actual.keys() & expected.keys() if actual[key][1] != expected[key][1]]
    if ids:
        print('Material name differences:', len(ids), sorted({(actual[k][1], expected[k][1]) for k in ids}))
    actual = {k:v[0] for k,v in actual.items()}
    expected = {k:v[0] for k,v in expected.items()}
    errors = []
    for key in sorted(actual.keys() | expected.keys()):
        if key not in actual or key not in expected:
            errors.append((key, 'missing' if key not in actual else 'extra'))
        elif actual[key] != expected[key]:
            errors.append((key, [k for k in expected[key] if expected[key][k] != actual[key].get(k)]))
    if errors:
        raise ValueError(f'{len(errors)} differences, first 20: {errors[:20]}')
    print(f'Matched all {len(actual)} turbine objects and both gallery connections.')
