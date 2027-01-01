"""Shared turbine and gallery header axes and connection checks."""
import numpy as np
from plant_geometry import caps

# D-096 battery limits. Each main terminates on its cross-header axis.
# (X, Z, jacket radius, Y bounds) in plant metres.
STEAM_HEADER = (-54.542, 2.65, .9075, (-15.82, 17.28))
WATER_HEADER = (-56.032, -5.45, .620, (-17.28, 15.82))


ENDS = {'Steam to HP': ('Main steam to HP', 0, 'Steam cross header'),
        'HP4 to water': ('HP4 feedwater to SG interface', -1, 'Water cross header')}


def check_connections(hall, mains, installed):
    """Check jacket radii and terminal centers, including the installed header axes."""
    for name, (route, index, header) in ENDS.items():
        pipe, = [ob for ob in hall.objects if ob.get('route_name') == route]
        endpoint = pipe.matrix_basis @ pipe.data.splines[0].points[index].co.xyz
        (start, r1), (end, r2) = caps(mains.objects[name])
        assert np.linalg.norm(end-endpoint) < 1e-5 and abs(r2-pipe.data.bevel_depth) < 1e-5, name
        if installed:
            (a, r), (b, _) = caps(mains.objects[header])
            t = np.dot(start-a, b-a) / np.dot(b-a, b-a)
            assert 0 < t < 1 and np.linalg.norm(start-a-t*(b-a)) < 1e-5 and abs(r-r1) < 1e-5, name
