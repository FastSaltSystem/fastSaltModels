"""Shared turbine and gallery header axes, pipe sweeps and connection checks."""
import math
from math import cos, pi, sin

from mathutils import Matrix, Vector
import numpy as np
from plant_geometry import geom

# D-096 battery limits. Each main terminates on its cross-header axis.
# (X, Z, jacket radius, Y bounds) in plant metres.
STEAM_HEADER = (-54.542, 2.65, .9075, (-15.82, 17.28))
WATER_HEADER = (-56.032, -5.45, .620, (-17.28, 15.82))


ENDS = {'Steam to HP': ('Main steam to HP', 0, 'Steam cross header'),
        'HP4 to water': ('HP4 feedwater to SG interface', -1, 'Water cross header')}


def smooth(pts,r):
    pts=[Vector(p) for p in pts]
    path=[pts[0]]
    for idx,(a,b,c) in enumerate(zip(pts,pts[1:],pts[2:])):
        u=(b-a).normalized();v=(c-b).normalized()
        angle=u.angle(v)
        if angle<.001:continue
        turn=r
        t=min(turn*math.tan(angle/2),(.93 if idx==0 else .485)*(a-b).length,(.93 if idx==len(pts)-3 else .485)*(b-c).length)
        axis=u.cross(v).normalized()
        centre=b-t*u+axis.cross(u)*t/math.tan(angle/2)
        start=b-t*u-centre
        count=max(5,round(angle*13))
        path.extend(centre+Matrix.Rotation(angle*j/count,3,axis)@start for j in range(count+1))
    path.append(pts[-1])
    return path
def sweep(c,n,path,r,m,N=40,cap=True):
    verts=[];faces=[]
    for i,p in enumerate(path):
        f=(path[i+1]-p).normalized() if i<len(path)-1 else (p-path[i-1]).normalized()
        if i:f=(f+(p-path[i-1]).normalized()).normalized()
        if i==0:x=f.orthogonal().normalized()
        else:x=prev.rotation_difference(f)@x
        y=f.cross(x).normalized();prev=f
        radius=r if not callable(r) else r(i,p)
        verts.extend(p+radius*(x*cos(j*2*pi/N)+y*sin(j*2*pi/N)) for j in range(N))
        if i:
            k=i*N
            faces.extend((k+j-N,k+(j+1)%N-N,k+(j+1)%N,k+j) for j in range(N))
    if cap:faces.extend([tuple(reversed(range(N))),tuple(range(len(verts)-N,len(verts)))])
    o=geom(c,n,verts,faces,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return o


def caps(ob):
    # D-096 mains and cross headers have two end polygons following the swept quads.
    mesh = ob.data
    for cap in mesh.polygons[-2:]:
        assert len(cap.vertices) > 4
        xyz = np.array([ob.matrix_basis @ mesh.vertices[i].co for i in cap.vertices], dtype=float)
        yield xyz.mean(axis=0), np.linalg.norm(xyz-xyz.mean(axis=0), axis=1).mean()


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
