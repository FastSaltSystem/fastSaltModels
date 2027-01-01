"""Geometry for the optional in-plenum reservoir bottom connections."""
import math
import bpy
from mathutils import Vector
from textual_graphics.perforated import perforated_prism, perforated_profile
from textual_graphics.reactor_checks import closed_mesh

# Coordinates in the local vertical plane of one fixed absorber tank.
# Pair: radial drop, lower traverse, upper traverse (m).
ROUTES = {'centre': (3.00, .881, 4.835), 'outer': (2.74, .987, 4.940)}
BASE = 1.05


def replace_mesh(obj, temp):
    closed_mesh(temp)
    temp.data.materials.append(obj.active_material)
    obj.data = temp.data
    bpy.data.objects.remove(temp, do_unlink=True)


def socket_mesh(b, obj, ports):
    """A single tank envelope with two gas sockets above and salt sockets below."""
    # Retain the offset origin of the prior cropped tank.
    x, _, z = obj.location
    outline = tuple((a-x, y) for a,y in ((.1,-.04),(2.2,-.04),(2.2,.04),(.1,.04)))
    verts, faces, corners = [], [], []
    for h, depth, typ, radius in [(BASE,.04,'b',.023),(4.70,-.04,'a',.0105)]:
        holes = tuple((ports[p,typ]-x,0.,radius) for p in ROUTES)
        pts, tris, edges = perforated_profile(outline, holes, 32)
        n = len(verts)
        verts.extend((a,y,h-z) for a,y in pts)
        faces.extend(tuple(n+i for i in tri) for tri in tris)
        corners.append([n+min(range(len(pts)), key=lambda i: math.dist(pts[i],pt)) for pt in outline])
        lower = {}
        for i,j in edges:
            if n+i in corners[-1]:
                continue
            for k in (i,j):
                if k not in lower:
                    lower[k] = len(verts)
                    verts.append((*pts[k], h+depth-z))
            faces.append((n+i,n+j,lower[j],lower[i]))
        for a,y,r in holes:
            circle = [k for k in lower if abs(math.dist(pts[k],(a,y))-r)<1e-5]
            assert len(circle)==32
            faces.append(tuple(lower[k] for k in sorted(circle,key=lambda k: math.atan2(pts[k][1]-y,pts[k][0]-a))))
    low, high = corners
    faces.extend((low[j-1],low[j],high[j],high[j-1]) for j in range(4))
    replace_mesh(obj,b.mesh('socket_envelope',obj.parent,verts,faces,None))


def prepare(b, objects, root, i):
    ports = {(pair,kind): objects[root.name+'.'+pair+'_'+kind]['connection_point'][0]
             for pair in ROUTES for kind in ('a','b')}
    tank = objects[f'reactor.absorber_{i}.rectangular_tank']
    socket_mesh(b, tank, ports)
    # Show local penetrations in the two fixed braces and the strip between
    # the moving separator edges. No change to core or reflector dimensions.
    holes = [(x,0,.033) for x,_,_ in ROUTES.values()]
    for level in ('middle','top'):
        obj = objects[f'reactor.separator_supports.absorber_{i}_{level}']
        dx,dy,dz = obj.dimensions*.5
        replace_mesh(obj,perforated_prism(b,'ports',obj.parent,
                     [(-dx,-dy),(dx,-dy),(dx,dy),(-dx,dy)],
                     [(x-2.705,y,r) for x,y,r in holes],-dz,dz,None,segments=32))
    # The lower traverse passes through an open recess in the bottom brace.
    obj = objects[f'reactor.separator_supports.absorber_{i}_bottom']
    yz = [(-.08,-.1),(.08,-.1),(.08,.1),(.035,.1),(.035,-.006),
          (-.035,-.006),(-.035,.1),(-.08,.1)]
    verts = [(x,y,z) for x in (-.505,.505) for y,z in yz]
    faces = [(k,(k+1)%8,(k+1)%8+8,k+8) for k in range(8)]
    faces.extend([tuple(range(8)),tuple(range(8,16))])
    replace_mesh(obj,b.mesh('recess',obj.parent,verts,faces,None))
    if f'reactor.sector_{i}.separator' in objects:
        sep = objects[f'reactor.sector_{i}.separator']
        sep.data = sep.data.copy()
        for v in sep.data.vertices:
            for normal in (Vector((0,1,0)),Vector((math.sqrt(3)/2,-.5,0))):
                distance = v.co.dot(normal)
                if distance < .01:
                    v.co += normal*(.042-distance)
        sep.data.update()
        closed_mesh(sep)
    strip = perforated_prism(b,'fixed_strip',root,
        [(2.20,-.040),(3.199,-.040),(3.199,.040),(2.20,.040)],
        holes,4.66,4.70,'rim',segments=32)
    closed_mesh(strip)
    strip['scope'] = 'Illustrative clearance at separator joint. Seal and strength unassessed.'
    return tank,strip


def route(pair,x):
    down,low,high = ROUTES[pair]
    return [(x,0,BASE),(x,0,low),(down,0,low),(down,0,high)], high


def verify(lines):
    for tube,reservoir,tank in lines:
        start = tank.matrix_world.inverted() @ (tube.matrix_world @ Vector(tube['connection_point']))
        end = reservoir.matrix_world.inverted() @ (tube.matrix_world @ Vector(tube['termination']))
        assert abs(start.z+1.675)<1e-5 and abs(start.y)<1e-5
        assert not tank.ray_cast(start-Vector((0,0,.01)), Vector((0,0,1)),distance=.035)[0]
        assert (end-Vector((.125,0,.017))).length<1e-5
        assert abs(tube['outside_diameter']-.050)<1e-6
    assert len(lines)==len({res.name for _,res,_ in lines})==12
    assert len({(tank.name,tube['pair']) for tube,_,tank in lines})==12
