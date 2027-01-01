"""Exact Blender geometry and appearance records for standalone comparisons."""
import hashlib
import numpy as np


def digest(items, key, width, dtype):
    data = np.empty(width * len(items), dtype=dtype)
    items.foreach_get(key, data)
    return hashlib.sha256(data.tobytes()).hexdigest()


def signature(ob):
    m = ob.active_material
    geo = ob.data
    result = dict(transform=tuple(map(tuple, ob.matrix_basis)), data=geo.name,
                  material=(tuple(m.diffuse_color), m.metallic, m.roughness),
                  bevel=[(b.width, b.segments) for b in ob.modifiers if b.type == 'BEVEL'])
    if ob.type == 'MESH':
        result.update(vertices=digest(geo.vertices, 'co', 3, 'f'),
                      indices=digest(geo.loops, 'vertex_index', 1, 'i'),
                      polygons=digest(geo.polygons, 'loop_total', 1, 'i'))
    else:
        assert ob.type == 'CURVE'
        result.update(profile=(geo.bevel_depth, geo.bevel_resolution, geo.use_fill_caps),
                      splines=[(s.type, [(tuple(p.co), p.radius) for p in s.points]) for s in geo.splines])
    return result
