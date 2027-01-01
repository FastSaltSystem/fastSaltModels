"""Check the swept D-096 mains against the pump, vessel and gallery interfaces."""
import numpy as np

from coolant_headers import ROWS
from coolant_routes import VESSEL_PORTS
from plant_geometry import caps


def vertices(ob):
    return np.array([ob.matrix_basis @ v.co for v in ob.data.vertices])


def check_circulation(pumps, loops, branches, site=None):
    """Measure centre offsets in metres. The installed view includes the vessel."""
    offsets = {}

    def check(label, a, b):
        offsets[label] = float(np.linalg.norm(a-b))
        if offsets[label] > 1e-5:
            raise ValueError(f"{label} offset {offsets[label]} m")

    def ends(group, name):
        a, b = caps(group.objects[name])
        return a[0], b[0]

    def on_header(label, point, axis):
        a, b = axis
        direction = b-a
        t = np.dot(point-a, direction)/np.dot(direction, direction)
        check(label, point, a + np.clip(t, 0, 1)*direction)

    unit = pumps.objects['P-101 | Loop A'].instance_collection

    def face(prefix, axis):
        halves = [vertices(o) for o in unit.objects if o.name.startswith(prefix)]
        assert len(halves) == 2
        xyz = np.vstack(halves)
        center = (xyz.min(0)+xyz.max(0))/2
        center[axis] = xyz[:, axis].min()
        return center

    outlet = face('Nozzle face', 0)
    inlet = face('Inlet flange', 2)
    for i, (k, mains, connections) in enumerate(zip('ABC', loops, branches, strict=True), 1):
        pump = pumps.objects[f'P-{100+i} | Loop {k}']
        assert pump.instance_collection == unit and not any(unit.instance_offset)
        transform = np.asarray(pump.matrix_basis)
        hot, feed = ends(mains, k+' hot supply')
        cold, discharge = ends(mains, k+' cold.001')
        draw, suction = ends(mains, k+' suction.001')
        for name, end, nozzle in [('suction', suction, inlet), ('discharge', discharge, outlet)]:
            check(k+' '+name, end, transform[:3,:3] @ nozzle + transform[:3,3])
        for point, port, stem in zip((hot, cold), VESSEL_PORTS[k], ('hot_outlet', 'cold_inlet')):
            if site:
                flange, = (o for o in site.objects if o.name.startswith(f'reactor.{stem}_{i}.end_flange'))
                xyz = vertices(flange)
                # Outermost flange face, along the radial vessel axis.
                axis = xyz[:, :2].mean(0)
                axis /= np.linalg.norm(axis)
                projected = xyz[:, :2] @ axis
                port = xyz[projected > projected.max()-1e-5].mean(0)
            check(k+' '+stem, point, port)
        for service, sign, point in [('hot', 1, feed), ('cold', -1, draw)]:
            axis = ends(connections, k+' '+service+' collector')
            on_header(k+' '+service+' main', point, axis)
            for tag in (k+'1', k+'2'):
                label = tag+' '+service+' tie'
                start, end = ends(connections, label)
                check(label+' at gallery', start, (-27.2192, ROWS[tag]+sign*1.65, -4.10))
                on_header(label+' at header', end, axis)
    return offsets
