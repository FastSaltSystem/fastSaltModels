"""Compare the independent circulation assembly with an existing full D-096 file."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry_signature import signature
from coolant_interface import check_circulation


def inspect(path, installed, legacy=False):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    d = bpy.data
    assert not d.libraries
    pumps = d.collections['Circulation pumps | existing locations']
    loops = [d.collections[f'Loop {k} | new connections'] for k in 'ABC']
    branches = loops if installed else [d.collections['Gallery connections | '+k] for k in 'ABC']
    groups = [pumps, *loops] if installed else [pumps, *loops, *branches]
    if installed:
        views = [d.scenes['10 | Installed gallery'], d.scenes['11 | Full installation']]
    else:
        assert len(d.scenes) == 6
        views = [d.scenes['01 | Coolant circulation'], d.scenes['02 | Plan']]
        for i, k in enumerate('ABC'):
            scene, = (s for s in d.scenes if s.name.startswith(f'0{i+3} | Loop {k} '))
            assert len(scene.objects) == 34 and f'P-{101+i} | Loop {k}' in scene.objects
    assert all(g.name in s.collection.children for s in views for g in groups)
    offsets = check_circulation(pumps, loops, branches, views[-1] if installed else None)
    print(path.name, len(offsets), 'interface checks, largest offset (mm)', max(offsets.values())*1000)
    parts = {}
    for g in groups:
        for ob in g.objects:
            if legacy:
                # Earlier builds used different local origins for the trim rings.
                matrix = np.asarray(ob.matrix_basis)
                if ob.type == 'EMPTY':
                    parts[ob.name] = (ob.instance_collection.name, matrix)
                else:
                    record = signature(ob)
                    xyz = np.array([v.co for v in ob.data.vertices])
                    parts[ob.name] = ((record['indices'], record['polygons']),
                                      xyz @ matrix[:3,:3].T + matrix[:3,3])
            elif ob.type == 'EMPTY':
                parts[ob.name] = (ob.instance_type, ob.instance_collection.name, tuple(map(tuple, ob.matrix_basis)))
            else:
                parts[ob.name] = signature(ob)
    assert len(parts) == 99
    # Automatic numeric suffixes on fasteners change on append. Compare part
    # families and exact geometry with multiplicity, including the fitted heads.
    unit = pumps.objects['P-101 | Loop A'].instance_collection
    cartridge = Counter()
    for ob in unit.objects:
        record = signature(ob)
        del record['data']
        family = re.sub(r'\.\d{3}$', '', ob.name)
        cartridge[family, json.dumps(record, sort_keys=True)] += 1
    return parts, cartridge


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--legacy-world', action='store_true',
                        help='Earlier D-096 only. Compare topology and world coordinates within 0.01 mm.')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    parts, pump = inspect(args.model, False, args.legacy_world)
    baseline, original = inspect(args.reference, True, args.legacy_world)
    if args.legacy_world:
        assert parts.keys() == baseline.keys()
        delta = {}
        for key, (identity, xyz) in parts.items():
            other, ref = baseline[key]
            assert identity == other and xyz.shape == ref.shape, key
            if xyz.shape == (4, 4):
                assert np.array_equal(xyz[:3,:3], ref[:3,:3]), key
                xyz, ref = xyz[:3,3], ref[:3,3]
            delta[key] = float(np.linalg.norm(xyz-ref, axis=-1).max())*1000
        print('Largest world offset (mm)', max(delta.values()), max(delta, key=delta.get))
        changed = [k for k, value in delta.items() if value > .01]
    else:
        changed = sorted(k for k in parts.keys() | baseline.keys() if parts.get(k) != baseline.get(k))
    if changed or pump != original:
        raise ValueError(f'Assembly differences {changed}, pump parts added {(pump-original).total()}, '
                         f'removed {(original-pump).total()}')
    print(f'Matched {len(parts)} circulation objects and {pump.total()} shared pump parts.')
