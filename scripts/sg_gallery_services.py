"""Header branches and interfaces for the six generators."""
from math import sin,cos,sqrt
from turbine_interface import STEAM_HEADER, WATER_HEADER
from plant_geometry import smooth, sweep
from coolant_headers import collectors, ease, line
from sg_components import group, mat

import numpy as np
from sg_row import pipe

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
    loops = collectors()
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
