"""Header branches and interfaces for the six generators."""
import math
from math import sin,cos,pi,sqrt
from mathutils import Vector
from turbine_interface import smooth, sweep, STEAM_HEADER, WATER_HEADER
from sg_components import group, geom, mat

import numpy as np
from sg_row import pipe

def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

def line(c,name,a,b,r,m,n=40):
    return sweep(c,name,[Vector(a),Vector(b)],r,m,n)


def headers():
    common=group('Coolant gas | H-401')
    trunk=group('Pipes | steam and feedwater')
    purple=mat('Steam header','9859b6')
    water=mat('Water header','407fb5')
    edge=mat('Bands','9aa9b2')
    x,z=-25.5692,9.653
    line(common,'H-401 | gallery interface',(x,-17.25,z),(x,17.25,z),.025,mat('Gas','178369'))
    for y in (-17.25,17.25):
        line(common,'H-401 | continuation',(x,y-.009,z),(x,y+.009,z),.047,edge)
    for label, (hx, hz, radius, span), finish in (
            ('Steam', STEAM_HEADER, purple), ('Water', WATER_HEADER, water)):
        line(trunk, label+' cross header', (hx, span[0], hz), (hx, span[1], hz), radius, finish, 48)
    loops=[]
    for k,hot,cold in [('A',(8.81,17.75),(6.2202,14.55)),('B',(-3.23,4.95),(-4.95,1.75)),
                       ('C',(-14.55,-7.85),(-17.75,-6.2202))]:
        col=group('Loop '+k+' | new connections')
        loops.append(col)
        for service,(a,b),x,z,r,color in [('hot',hot,-21.75,-2.91,1.1375,'e75929'),
                                         ('cold',cold,-24.15,-5.61,1.0875,'1575c6')]:
            line(col,k+' '+service+' collector',(x,a,z),(x,b,z),r,mat(service,color),48)
    return common,trunk,loops


def takeoffs(tag,y,west,trunk,racks):
    for sign,service,R,r in [(1,'steam',.6775,.335),(-1,'water',.4375,.255)]:
        m=trunk.objects[service.capitalize()+' cross header'].active_material
        Y=y+sign*.73
        x, z = (STEAM_HEADER if sign == 1 else WATER_HEADER)[:2]
        a=(-52.8792,Y,-5.45)
        if sign==1:
            sweep(trunk,tag+' steam',smooth([a,(x,Y,a[2]),(x,Y,z)],1.18),R,m,48)
        else:
            line(trunk,tag+' water',a,(x,Y,z),R,m,48)
        pts=[]
        radii=[]
        # Two tangent reverse arcs keep the jacket clear of the floor.
        run=2.21-.15
        step=sqrt(1.11**2+1.16**2)
        radius=(run**2+step**2)/(4*step)
        angle=2*float(np.arctan(step/run))
        pts.append((west,y+sign*1.84,-6.61))
        radii.append(r)
        for t in np.linspace(0,1,57):
            theta=min(t,1-t)*2*angle
            along=radius*sin(theta)
            f=radius*(1-cos(theta))/step
            if t>.5:along,f=run-along,1-f
            pts.append((west-.15-along,y+sign*(1.84-1.11*f),-6.61+1.16*f))
            radii.append(r+(R-r)*ease(t))
        pipe(racks,tag+' | '+service+' transition',pts,radii,m)


def salt_tie(col,tag,y,hot):
    service='hot' if hot else 'cold'
    name=tag+' '+service+' tie'
    m=next(o for o in col.objects if service+' collector' in o.name).active_material
    side=1 if hot else -1
    x0=-27.2192
    axis=y+side*1.6
    length=(-21.75 if hot else -24.15)-x0
    fall=1.33 if hot else -1.37
    def path(x):
        ramp=min(1,max(0,(x-.66)/((.73 if hot else .92)*length-.66)))
        return -4.24+fall*(.5-.5*cos(pi*ramp))
    stations=[0,.12,.15,.18,.52,.64,.66]+[.66+(length-.66)*j/64 for j in range(1,65)]
    points=[]
    for x in stations:
        R=.525 if x<=.12 else (.925 if hot else .875)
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
    line(col,name+' trim',(-26.5842,t,-4.10),(-26.5642,t,-4.10),.950 if hot else .900,mat('Trim','718c9e'),40)
