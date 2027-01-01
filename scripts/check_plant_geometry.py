"""Compare D-096 geometry with the tracked reference fingerprints, without a .blend baseline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('model', type=Path)
parser.add_argument('--print-only', action='store_true', help='Print a candidate record for manual review')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
bpy.ops.wm.open_mainfile(filepath=str(args.model.resolve()), load_ui=False)
data = bpy.data
if data.libraries:
    raise RuntimeError('The plant has external Blender libraries')


def digest(items):
    return hashlib.sha256(json.dumps(sorted(items), separators=(',', ':')).encode()).hexdigest()


def mesh_entry(mesh):
    xyz = np.empty(3 * len(mesh.vertices), dtype='<f4')
    mesh.vertices.foreach_get('co', xyz)
    loops = np.empty(len(mesh.loops), dtype='<i4')
    mesh.loops.foreach_get('vertex_index', loops)
    return (mesh.name, hashlib.sha256(xyz.tobytes() + loops.tobytes()).hexdigest())


def object_entry(obj):
    return (obj.name, obj.type, obj.data.name if obj.data else None,
            obj.parent.name if obj.parent else None,
            obj.instance_collection.name if obj.instance_collection else None,
            [v for row in obj.matrix_basis for v in row],
            [s.material.name if s.material else None for s in obj.material_slots],
            sorted(c.name for c in obj.users_collection))


def modules(collection):
    if collection == data.collections['Source | five-section module']:
        return 1
    return (sum(modules(child) for child in collection.children)
            + sum(modules(o.instance_collection) for o in collection.objects if o.instance_collection))


record = dict(scenes=len(data.scenes), objects=len(data.objects), meshes=len(data.meshes),
              vertices=sum(len(m.vertices) for m in data.meshes),
              modules={n: modules(data.scenes[n].collection)
                       for n in ('10 | Installed gallery', '11 | Full installation')},
              mesh_sha256=digest(mesh_entry(m) for m in data.meshes),
              object_sha256=digest(object_entry(o) for o in data.objects))
print('GEOMETRY', json.dumps(record, sort_keys=True))
if not args.print_only:
    references = json.loads((root/'models/plant-d096-geometry.json').read_text())
    if record not in references.values():
        raise ValueError("Geometry differs from both D-096 references. Review the changes before adoption.")
    print('Matched D-096', next(k for k, value in references.items() if value == record))
