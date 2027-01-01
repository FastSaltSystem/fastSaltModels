"""Compare repeated D-096 geometry independently of Blender duplicate suffixes."""
from collections import Counter
import hashlib
import numpy as np
from mathutils import Matrix


def mesh_key(mesh):
    h = hashlib.sha256()
    for items, attr, n, dtype in [(mesh.vertices,'co',3,'<f4'), (mesh.loops,'vertex_index',1,'<i4'),
                                  (mesh.polygons,'loop_total',1,'<i4'), (mesh.polygons,'material_index',1,'<i4')]:
        values = np.empty(n*len(items), dtype=dtype)
        items.foreach_get(attr, values)
        h.update(values.tobytes())
    return h.digest()


def placements(collection):
    cache, labels = {}, {}
    def visit(group, parent):
        for obj in group.all_objects:
            m = parent @ obj.matrix_basis
            if obj.instance_collection:
                child = obj.instance_collection
                yield from visit(child, m @ Matrix.Translation(-child.instance_offset))
            elif obj.type == 'MESH':
                if obj.data not in cache:
                    cache[obj.data] = mesh_key(obj.data)
                colors = tuple(tuple(s.material.diffuse_color) if s.material else () for s in obj.material_slots)
                mods = tuple((mod.type, getattr(mod,'width',None), getattr(mod,'segments',None)) for mod in obj.modifiers)
                key = cache[obj.data], tuple(v for r in m for v in r), colors, mods
                labels[key] = obj.name
                yield key
    return Counter(visit(collection, Matrix.Identity(4))), labels


def gas_points(objects, transform):
    def vertices(o):
        mat = transform @ o.matrix_basis
        return np.array([tuple(mat @ v.co) for v in o.data.vertices])
    runs = sorted(map(vertices,objects),key=lambda p:p[:,1].mean())
    assert len(runs) == 11
    return np.stack(runs)


def installed_geometry(data):
    installed = data.collections['X2 | Generator with headers and covers']
    expected, names = placements(installed)
    ends = {}
    for tag in ('A1', 'A2', 'B1', 'B2', 'C1', 'C2'):
        obj = data.objects[tag+' bank']
        assert obj.instance_collection == installed
        gas = [o for o in data.collections['Gas | six collector connections'].objects
               if o.name.startswith(tag+' | gas ')]
        for view in VIEWS:
            scene = data.scenes[view]
            assert scene.objects.get(obj.name) == obj and all(o.name in scene.objects for o in gas)
        ends[tag] = gas_points(gas, obj.matrix_basis.inverted())
    return expected, names, ends


VIEWS = ('10 | Installed gallery', '11 | Full installation')


def standalone_geometry(data):
    root = data.collections['X2 | Generator with headers and covers']
    gas = data.collections['D096 | Intermodule gas connections']
    scene = data.scenes['01 | D-096 ten-module generator']
    assert set(scene.collection.children) == {root, gas}
    return *placements(root), gas_points(gas.objects, Matrix.Identity(4))


def compare(installed, standalone):
    expected, names, ends = installed
    actual, labels, local = standalone
    if actual != expected:
        for side, diff, where in [('missing',expected-actual,names), ('extra',actual-expected,labels)]:
            print(side, sum(diff.values()),Counter(where[k] for k in diff).most_common(18))
        raise ValueError('Generator geometry differs from D-096')
    error = max(float(np.max(np.abs(points-local))) for points in ends.values())
    if error > .00001:
        raise ValueError(f'Gas service offset exceeds 0.01 mm: {error} m')
    return dict(views=VIEWS, banks=list(ends), placed_meshes_per_bank=sum(actual.values()),
                gas_parts_per_bank=len(local), maximum_gas_coordinate_difference_mm=error*1000)
