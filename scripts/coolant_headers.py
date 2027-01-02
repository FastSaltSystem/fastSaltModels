"""D-096 gallery collector axes and six pairs of branch envelopes in plant metres."""
import math
from math import cos, sin, pi

from mathutils import Vector
from pump_row import circulation_source
from plant_geometry import group, mat, geom, sweep

ROWS = {tag: round((2.5-i)*6.4, 2) for i, tag in enumerate('A1 A2 B1 B2 C1 C2'.split())}
# X, Z and insulated radius. Both builders use these same gallery interfaces.
CIRC = circulation_source().load()
main_outer = CIRC.main/2 + CIRC.wall
branch_outer = CIRC.branch/2 + CIRC.wall
HEADERS = {'hot': (-21.75, -2.91, round(main_outer+CIRC.hot_cover, 10)),
           'cold': (-24.15, -5.61, round(main_outer+CIRC.cold_cover, 10))}


def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def line(c,name,a,b,r,m,n=40):
    return sweep(c,name,[Vector(a),Vector(b)],r,m,n)


def collectors():
    loops=[]
    for k,hot,cold in [('A',(8.81,17.75),(6.2202,14.55)),('B',(-3.23,4.95),(-4.95,1.75)),
                       ('C',(-14.55,-7.85),(-17.75,-6.2202))]:
        col=group('Loop '+k+' | new connections')
        loops.append(col)
        for service,(a,b),x,z,r,color in [('hot',hot,*HEADERS['hot'],'e75929'),
                                         ('cold',cold,*HEADERS['cold'],'1575c6')]:
            line(col,k+' '+service+' collector',(x,a,z),(x,b,z),r,mat(service,color),48)
    return loops


def salt_tie(col,tag,y,hot):
    cover = CIRC.hot_cover if hot else CIRC.cold_cover
    service='hot' if hot else 'cold'
    name=tag+' '+service+' tie'
    m=next(o for o in col.objects if service+' collector' in o.name).active_material
    side=1 if hot else -1
    x0=-27.2192
    axis=y+side*1.6
    length=HEADERS[service][0]-x0
    fall=1.33 if hot else -1.37
    def path(x):
        ramp=min(1,max(0,(x-.66)/((.73 if hot else .92)*length-.66)))
        return -4.24+fall*(.5-.5*cos(pi*ramp))
    stations=[0,.12,.15,.18,.52,.64,.66]+[.66+(length-.66)*j/64 for j in range(1,65)]
    points=[]
    for x in stations:
        R=branch_outer if x<=.12 else branch_outer+cover
        angle=math.atan((path(x+.001)-path(x-.001))/.002)
        for j in range(48):
            a=j*pi/24
            points.append((x0+x-R*sin(a)*sin(angle),axis+R*cos(a),path(x)+R*sin(a)*cos(angle)))
    faces=[]
    for i in range(len(stations)-1):
        for j in range(48):
            a=48*i+j;b=48*i+(j+1)%48
            faces.append((a,b,b+48,a+48))
    faces.extend([tuple(reversed(range(48))),tuple(range(len(points)-48,len(points)))])
    # D-096 jacket step and trim clear the end insulation.
    finish=x0+length
    for i,(x,Y,z) in enumerate(points):
        w=1-ease((x+26.55)/(finish+26.55))
        if 1<=i//48<=5:
            x=x0+.15+(.465,.484,.490,.497,.504)[i//48-1]
        points[i]=(x,Y+side*.05*w,z+.14*w)
    geom(col,name,points,faces,m)
    t=y+side*1.65
    line(col,name+' trim',(-26.5842,t,-4.10),(-26.5642,t,-4.10),branch_outer+cover+.025,mat('Trim','718c9e'),40)
