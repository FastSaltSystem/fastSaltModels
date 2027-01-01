"""Gas Services handoffs to the gallery and the local pump seal branches."""
from math import sin, cos, tan
import bpy
from mathutils import Vector
from pump_row import PUMP_PITCH

STATIONS = 'Pump service | nitrogen source and coolant receiver'
HEADERS = 'Gas services | pump headers'
LINES = 'Pump service | supply and return'
INPUT = 'gas-services/WISTR-gas-services-full.blend'
SUPPLY = 'Seal nitrogen | N-600 to row'
RETURN = 'Seal leakage | row to B-404'
SUPPLY_X, RETURN_X = -18.23, -18.46
SUPPLY_Z, RETURN_Z = -.54, -.32
SUPPLY_Y, RETURN_Y = 23.4, 23.65


# Round tangent bends on the centerline. Retain the unsmoothed waypoints for
# endpoint and tee verification, and the sweep path for the overview overlay.
def sweep(c, name, points, m, r, bend, ports=None):
    p=list(map(Vector,points))
    v=[p[0]]
    for a,b,d in zip(p,p[1:],p[2:]):
        u=(b-a).normalized()
        w=(d-b).normalized()
        angle=u.angle(w)
        off=min(bend*tan(angle/2),.45*(b-a).length,.45*(d-b).length)
        R=off/tan(angle/2)
        n=u.cross(w).normalized().cross(u)
        q=b-u*off
        for j in range(11):
            t=angle*j/10
            v.append(q+R*(sin(t)*u+(1-cos(t))*n))
    v.append(p[-1])
    cr=bpy.data.curves.new(name,'CURVE')
    cr.dimensions='3D'
    cr.bevel_depth=r
    cr.bevel_resolution=4
    cr.use_fill_caps=True
    sweeps=[v]
    if ports:
        inlet,outlet=ports
        def between(a,x,b):
            return abs((a-x).length+(b-x).length-(a-b).length)<1.e-5
        i,= [i for i,(a,b) in enumerate(zip(v,v[1:]))
             if between(a,inlet,b) and between(a,outlet,b)]
        sweeps=[v[:i+1]+[inlet],[outlet]+v[i+1:]]
    for sweep in sweeps:
        poly=cr.splines.new('POLY')
        poly.points.add(len(sweep)-1)
        for pt,x in zip(poly.points,sweep):pt.co=(*x,1)
    ob=bpy.data.objects.new(name,cr)
    c.objects.link(ob)
    cr.materials.append(m)
    ob['OD_mm_illustrative'] = round(2000*r)
    ob['waypoints_m'] = [list(x) for x in p]
    return ob


def pump_headers(group, blue, purple):
    sx, rx = SUPPLY_X, RETURN_X
    sz, rz = SUPPLY_Z, RETURN_Z
    sy, ry = SUPPLY_Y, RETURN_Y
    # Use the same single-precision datum as the installed pump instances.
    bottom = Vector((0,-PUMP_PITCH,0)).y
    sweep(group, SUPPLY,[(-7.4,sy,-4.45),(-7.4,sy,sz),(-14.0,sy,sz),
        (-14.0,10.0,sz),(sx,10.0,sz),(sx,bottom,sz)],blue,.025,.22)
    sweep(group, RETURN,[(rx,bottom+1.2,rz),(rx,10.23,rz),
        (-14.23,10.23,rz),(-14.23,ry,rz),(-6.,ry,rz),(-6.,ry,-5.18),
        (-6.,28.,-5.18),(.85,28.,-5.18),(.85,28.,-7.65),(1.375,28.,-7.65)],purple,.025,.20)
    for name, tag, service in ((SUPPLY, 'N-604', 'Nitrogen supply'),
                               (RETURN, 'G-404', 'Leakage return')):
        obj = group.objects[name]
        obj['pid_tag'] = tag
        obj['service'] = service


def check_pid(pid):
    """Fail if a room, pump, regulator or return is reassigned in the coolant P&ID."""
    def line(tag, start, end, od=None):
        item = pid['lines'][tag]
        assert (item['from'], item['to'], item['flow_direction']) == (start, end, 'from_to'), tag
        if od is not None:
            assert item['od_mm'] == od, tag

    line('N-600', 'B-601.gas_supply', 'J-600.inlet')
    line('N-600A', 'J-600.rooms', 'H-601.supply')
    line('N-601', 'H-601.offgas', 'B-602.nitrogen_makeup')
    line('N-602', 'H-601.fuel', 'B-603.nitrogen_makeup')
    line('N-603', 'H-601.coolant', 'B-401.nitrogen_makeup')
    line('N-604', 'J-600.pumps', 'H-604.inlet', 50)
    line('G-403', 'B-401.gas_return', 'B-404.coolant_return')
    line('G-404', 'H-404.outlet', 'B-404.pump_seal_return', 50)
    ports = {}
    for i, suffix in enumerate('ABC', 101):
        tag = f'P-{i}'
        regulator = pid['valves']['PDCV-604'+suffix]
        assert (regulator['reference_pump'], regulator['line']) == (tag, 'N-604'+suffix)
        line('N-604'+suffix, 'H-604.'+suffix, tag+'.seal_supply', 25)
        line('G-404'+suffix, tag+'.seal_return', 'H-404.'+suffix, 25)
        y = Vector((0, (102-i)*PUMP_PITCH, 0)).y
        ports[tag] = dict(supply=(SUPPLY_X,y,SUPPLY_Z), leakage=(RETURN_X,y+1.2,RETURN_Z))
    return ports
