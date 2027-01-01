"""Vessel air cooling ownership and installed interfaces, in plant metres."""
from mathutils import Vector

INPUT = 'vessel-cooling/WISTR-vessel-cooling-full.blend'
GROUPS = {
    'Cooling | Fins': ('reactor.vessel.fins.',),
    'Cooling | Inner baffle': ('reactor.baffle.vertical_sheet',),
    'Cooling | Bottom divider': ('reactor.baffle.floor_sheet',),
    'Cooling | Outer baffle': ('reactor.baffle.outer_sheet',),
    'Cooling | Closure': ('reactor.air_annulus_lid.',),
    'Cooling | Rim collector': ('Rim collector |',),
    'Cooling | Inlet fittings': ('reactor.cold_air_manifold.', 'reactor.air_ducts.cold_', 'connections.air.reactor.fresh_disconnect'),
    'Cooling | Exhaust fittings': ('reactor.hot_air_manifold.', 'reactor.air_ducts.hot_', 'reactor.hot_air_insulation.'),
    'Cooling | Inlet duct': ('Direct inlet','Outside intake |','Intake face','Intake blade','Outside to well'),
    'Cooling | Exhaust duct': ('Raised exhaust','Well to stack','connections.air.reactor.hot_disconnect'),
}
DUCTS = tuple(GROUPS)[-2:]


BANDS = {'Jacket band': DUCTS[0], **{f'Jacket band.{i:03}': DUCTS[0] for i in range(1,6)},
         **{f'Jacket band.{i:03}': DUCTS[1] for i in range(34,38)}}


def category(name):
    if name in BANDS:
        return BANDS[name]
    return next((key for key, prefixes in GROUPS.items() if name.startswith(prefixes)),None)


# Centers of the three vertical maintenance services at the outlet sleeve.
# The site checks these against the installed tubes on every assembly.
SLEEVE = {
    'TK-FM-02.pressure': (-3.757740020751953, 2.6704866886138916),
    'TK-FM-02.surge': (-3.8555545806884766, 2.7400002479553223),
    'TK-FM-02.offgas': (-3.9533698558807373, 2.809513568878174),
}


def check_sleeve(objects):
    for name, center in SLEEVE.items():
        tube = objects[name+'.001']
        vertices = tube.data.vertices[-14:]
        p = sum((tube.matrix_world @ v.co for v in vertices),Vector())/len(vertices)
        if (p.xy-Vector(center)).length > 1e-6:
            raise ValueError(f'Check the vessel exhaust sleeve opening for {name}')
