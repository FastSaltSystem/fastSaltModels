"""Curved shared-wall service rooms."""
import math
import wistr_attached_services_draft as cfg
from reactor_building_layout import FLOOR_Z as FLOOR


def arced_footprint(x0,x1,north,cx,cy,r):
    # Floors/roofs terminate at the existing circular wall; no duplicate facade.
    arc=[(x,cy+math.sqrt(r*r-(x-cx)**2)) for x in [x0+(x1-x0)*i/120 for i in range(121)]]
    return [*arc,(x1,north),(x0,north)]


def curved_slab(b,name,root,poly,z0,z1,material):
    # Explicit quad strips avoid unstable tessellation of the long concave edge.
    arc=poly[:-2];north=poly[-1][1];verts=[];faces=[]
    for x,y in arc:verts.extend([(x,y,z0),(x,north,z0),(x,y,z1),(x,north,z1)])
    for i in range(len(arc)-1):
        k=4*i;j=k+4
        faces.extend([(k+2,j+2,j+3,k+3),(k,k+1,j+1,j),
                      (k,j,j+2,k+2),(k+1,k+3,j+3,j+1)])
    end=4*(len(arc)-1);faces.extend([(0,2,3,1),(end,end+1,end+3,end+2)])
    return b.mesh(name,root,verts,faces,material)


def wall_y(b,name,root,x0,x1,y,height,mat,door=None,t=.35):
    spans=[(x0,x1,0,height)]
    if door:
        a,c,h=door;spans=[(x0,a,0,height),(c,x1,0,height),(a,c,h,height)]
    objects=[]
    for i,(a,c,z0,z1) in enumerate(spans):
        if c-a<.001 or z1-z0<.001:continue
        ob=b.box(name+str(i),root,(c-a,t,z1-z0),((a+c)/2,y,FLOOR+(z0+z1)/2),mat)
        ob['annex_outer_wall']=True;objects.append(ob)
    return objects


def building(b,name,params,circle,material,doors):
    x0,x1=params['x_bounds'];north=params['north_y'];h=params['height'];t=params['wall'];cx,cy,r=circle
    root=b.assembly(name,'Attached service buildings');root['scope']=cfg.SCOPE
    poly=arced_footprint(x0,x1,north,cx,cy,r)
    curved_slab(b,'floor',root,poly,FLOOR-.35,FLOOR,'floor')
    roof=curved_slab(b,'roof',root,poly,FLOOR+h,FLOOR+h+.25,material);roof['site_roof']=True
    for key,x in [('west',x0+t/2),('east',x1-t/2)]:
        # At the outer boundary the side-wall nose meets the circular wall.
        start=cy+math.sqrt(r*r-((x0 if key=='west' else x1)-cx)**2)
        ob=b.box(key,root,(t,north-start,h),(x,(north+start)/2,FLOOR+h/2),material)
        ob['annex_outer_wall']=True
    # Divide the north wall around independent receiving/service doors.
    cursor=x0
    for i,(a,c,height) in enumerate(doors):
        wall_y(b,'north_'+str(i),root,cursor,c,north-t/2,h,material,(a,c,height),t);cursor=c
    if cursor<x1:wall_y(b,'north_end',root,cursor,x1,north-t/2,h,material,t=t)
    return root,poly
