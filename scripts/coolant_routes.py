"""D-096 reactor-to-gallery mains. Coordinates in the installed frame, in metres."""
import math
from mathutils import Vector

from pump_row import PUMP_X, PUMP_PITCH
from coolant_headers import HEADERS, CIRC
from coolant_pump_fit import fit_discharge
from plant_geometry import geom, mat, smooth, sweep

# Hot and cold mating faces at the vessel, captured from the annex route study
# (build_gallery_routes.flange). Keep Blender precision for the tangent bends.
VESSEL_PORTS = {
    'A': ((1.6150301694869995, 6.027376651763916, -2.8199996948242188),
          (4.412347316741943, 4.412344932556152, -4.590001106262207)),
    'B': ((-6.027376651763916, -1.6150306463241577, -2.8199996948242188),
          (-6.027377128601074, 1.61503005027771, -4.590001106262207)),
    'C': ((4.412344932556152, -4.412347316741943, -2.8199996948242188),
          (1.6150314807891846, -6.027376651763916, -4.590001106262207)),
}


def radial(deg, radius, z):
    a = math.radians(deg)
    return (radius*math.cos(a), radius*math.sin(a), z)


def around_well(port, sign, radius, tangent, lead):
    angle = math.degrees(math.atan2(port[1], port[0]))
    first = radial(angle, radius, port[2])
    second = Vector(first) + Vector(radial(angle+sign*90, tangent, 0))
    third = second + Vector(radial(angle+sign*120, lead, 0))
    return [port, first, tuple(second), tuple(third)]


def waypoints(k, center, suction_z):
    h, c = VESSEL_PORTS[k]
    x, y, z = center
    hx, hz, _ = HEADERS['hot']
    cx, cz, _ = HEADERS['cold']
    if k == 'A':
        hot = around_well(h, 1, 8.30, 3.45, 2.4) + [(-6.7, 8.1, -2.20)]
        cold = around_well(c, 1, 8.27, 5.85, 3)
        approach = 8.96
    elif k == 'B':
        hot = [h, radial(195, 9, -2.82), (-12.85, -2.86, -2.82)]
        cold = [c, radial(165, 9, -4.59), (-11.3, 2., -4.59), (-12.4, 1.25, -4.59)]
        approach = -3.08
    else:
        hot = around_well(h, -1, 8.30, 5.55, 2.85)
        cold = around_well(c, -1, 8.25, 3.5, 10.7)
        approach = -8.96
    if k != 'B':
        cold.append((-12.75, y, -4.59))
    hot.extend([(-15.65, approach, hz), (hx, approach, hz)])
    cold.extend([(-14.22, y, z), (x+CIRC.outlet_reach_m, y, z)])
    return hot, cold, [(cx, y, cz), (x, y, cz), (x, y, suction_z)]


def mark(c,n,a,b,r,white,t=.5):
    # A thin arrow follows the outer jacket surface, visible in plan.
    axis=(Vector(b)-Vector(a)).normalized()
    y=Vector((0,0,1)).cross(axis).normalized()
    z=axis.cross(y)
    p=Vector(a).lerp(Vector(b),t)
    verts=[]
    for x,v in [(-1,-.16),(-1,.16),(.06,.16),(.06,.52),(1,0),(.06,-.52),(.06,-.16)]:
        verts.append(p+axis*x+y*v+z*math.sqrt((r+.055)**2-v**2))
    return geom(c,n,verts,[(6,2,1,0),(6,4,2),(2,4,3),(5,4,6)],white)


def mains(loops, specs, centers, suction_z):
    hot = mat('Hot coolant jacket', 'e75929')
    cold = mat('Cold coolant jacket', '1575c6')
    metal = mat('Couplings', 'b8ccd2')
    white = mat('Salt flow arrows', 'ffffff')
    rh, rc = (specs[s]['jacket_od']/2 for s in ('hot', 'cold'))
    assert abs(rh-HEADERS['hot'][2]) < 1e-7 and abs(rc-HEADERS['cold'][2]) < 1e-7
    routes = {}
    for i, (k, group) in enumerate(zip('ABC', loops, strict=True)):
        hp, cp, suction = waypoints(k, centers[k], suction_z)
        for j, (path, radius) in enumerate(((hp, rh), (cp, rc))):
            a, b = map(Vector, path[:2])
            pt = a.lerp(b, .26 if k == 'B' else .055)
            half = (b-a).normalized()*.115/2
            ring = sweep(group, f'Jacket band.{12+i*2+j:03}', [pt-half, pt+half], radius+.03, metal)
            ring.data.name = f'Jacket band.{6+i*2+j:03}'
        discharge = sweep(group, k+' cold.001', smooth(cp, 1.75), rc, cold, 64)
        discharge.data.name = k+' cold.002'
        discharge['bore_m'] = specs['cold']['bore']
        discharge['nominal_wall_m'] = specs['cold']['wall']
        discharge['radial_insulation_m'] = specs['cold']['insulation']
        discharge['outside_envelope_m'] = 2*rc
        discharge['layout_only'] = True
        fit_discharge(discharge, Vector(centers[k]))
        for key, path, radius in [('hot', hp, rh), ('cold', cp, rc)]:
            idx = max(range(len(path)-1), key=lambda j: (Vector(path[j+1])-Vector(path[j])).length)
            if k == 'B' and key == 'hot':
                idx = 2
            a, b = map(Vector, path[idx:idx+2])
            if key == 'cold':
                a, b = b, a
            mark(group, k+' | '+key+' flow.001', a, b, radius, white)
        supply = sweep(group, k+' hot supply', smooth(hp, 1.85), rh, hot, 48)
        supply['layout_radius_m'] = rh
        inlet = sweep(group, k+' suction.001', smooth(suction, 1.32), rc, cold, 48)
        inlet.data.name = k+' suction'
        inlet['layout_radius_m'] = rc
        routes[k] = dict(hot=hp, cold=cp, suction=suction)
    return routes
