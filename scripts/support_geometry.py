"""Mesh operations shared by the clearance study and the building frame."""
import math
import bmesh
import numpy as np
from mathutils import Vector as V

Z = V((0,0,1))


def axis(angle):
    a = math.radians(angle)
    return V((math.cos(a), math.sin(a), 0))


def coords(o):
    vertices = np.empty(3*len(o.data.vertices), dtype=np.float32)
    o.data.vertices.foreach_get('co', vertices)
    matrix = np.asarray(o.matrix_world, dtype=float)
    return vertices.reshape(-1,3) @ matrix[:3,:3].T + matrix[:3,3]


def replace(o, vertices):
    # Edit only this instance. Keep the original object, collection and material.
    o.data = o.data.copy()
    inverse = o.matrix_world.inverted()
    for v, p in zip(o.data.vertices, vertices, strict=True):
        v.co = inverse @ V(p)
    o.data.update()
    bm = bmesh.new()
    bm.from_mesh(o.data)
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume() > 0, o.name
    bm.free()


def refit_knee(o, radial, side):
    transverse = Z.cross(radial)
    lower = 7.15*radial - 1.80*Z
    # Meet the middle ring under the module bearer opposite the gas approach.
    upper = 6.135*radial + side*.43*transverse - .810*Z
    old = 6.15*radial - .83*Z
    rot = (old-lower).rotation_difference(upper-lower)
    points = []
    for v in coords(o):
        top = (V(v)-old).length < .1
        offset = V(v)-(old if top else lower)
        assert abs(offset.length-.045) < .0001
        points.append((upper if top else lower) + rot @ offset)
    replace(o, points)
