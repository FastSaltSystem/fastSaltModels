"""Shared ten-module layout and longitudinal frame, in local metres."""
from math import cos, pi, sin
from types import SimpleNamespace
from mathutils import Vector
from sg_components import block, clone, geom, group, instance, mat
from sg_dimensions import SECTION_PITCH as pitch

step=2.36
end=5*step
stations=[(i-4.5)*step for i in range(10)]
joints=[(i-5)*step for i in range(11)]
planes=[joints[i] for i in (2,5,8)]
levels=[3.80,7.85,11.25]
X=Vector((1,0,0))

def part(g,label,p,size,m,b=.002):
    a=Vector(p)-Vector(size)/2;v=a+Vector(size)
    return block(g,label,a.x,v.x,a.y,v.y,a.z,v.z,m,b)

def fastener(g,name,p,axis,r=.017,depth=.013):
    # Simplified hex heads for the layout study.
    obj=bolt_cache.get((r,depth))
    if obj is None:
        n=6
        vertices=[(r*cos(2*pi*j/n),r*sin(2*pi*j/n),z) for z in (0,depth) for j in range(n)]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
        if 'material' not in bolt_cache:bolt_cache['material']=mat('Bolt caps','d0e0e5')
        obj=geom(g,name,vertices,faces,bolt_cache['material'])
        bolt_cache[r,depth]=obj
    else:obj=clone(g,obj,name=name)
    obj.location=p;obj.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return obj
bolt_cache={}

def build_row(module, hy, foot=None):
    """The optional bare support view is used only by the cross-row study."""
    bolt_cache.clear()
    frame_gap=step/2-(2*pitch+hy)
    steel=mat('Lengthwise rails','21465b')
    lug=mat('Tab and bolster','e6a239')
    endcap=mat('Splice face','e4aa4b')
    slate=mat('Clevis plate','304855')
    single=group('A | Ten complete modules')
    bare=group('B | Central supports and bases') if foot else None
    each=group('C | Within-module post links')
    rails=group('D | Longitudinal ties')
    nodes=group('E | Post tabs at module seams')
    studs=group('F | Removable splice plates')
    # Link adjacent central posts in the clear gap midway between strap levels.
    for j in range(-2,2):
        for z in levels:
            part(each,'Interpost link',(0,(j+.5)*pitch,z),(.138,pitch-2*hy,.145),lug,.001)
    for i,y in enumerate(stations,1):
        instance(single,'Module %02d'%i,module,(0,y,0))
        if foot:instance(bare,'Frame %02d'%i,foot,(0,y,0))
        instance(nodes,'Module %02d internal ties'%i,each,(0,y,0))
        for s in [-1,1]:
            for z in levels:
                part(rails,'Rail %02d'%i,(s*.610,y,z),(.110,step-.006,.158),steel,.004)
    # Two cheeks at an internal seam. They sit on the exposed end faces of
    # adjacent posts. Edge stations carry only the inboard half.
    for i,y in enumerate(joints):
        for z in levels:
            for hand in [-1,1]:
                if not 0<=i+(hand-1)//2<10:continue
                part(nodes,'Tab root %02d'%i,(0,y+hand*(frame_gap-.013),z),(.173,.026,.265),lug)
                part(nodes,'Crosshead %02d'%i,(0,y+hand*(frame_gap-.026+.004)/2,z),
                     (1.062,frame_gap-.026-.004,.166),lug)
                for s in [-1,1]:
                    part(nodes,'End shoe',(s*.543,y+hand*(frame_gap-.026+.004)/2,z),
                         (.024,frame_gap-.026-.004,.218),slate)
            if 0<i<10:
                for s in [-1,1]:
                    part(studs,'Rail splice %02d'%i,(s*.676,y,z),(.022,.36,.154),endcap)
                    for dy in [-.134,-.058,.058,.134]:
                        for dz in [-.043,.043]:
                            fastener(studs,'Splice bolt',(s*.687,y+dy,z+dz),s*X,.014)
    ties=group('G | Ties and tabs')
    for g in [nodes,rails,studs]:ties.children.link(g)
    return SimpleNamespace(modules=single, bare=bare, ties=ties, nodes=nodes, rails=rails,
                           studs=studs, steel=steel, endcap=endcap, slate=slate)

def pipe(g,name,points,r,m,ref=(0,0,1)):
    """Continuous outside envelope. The branch junctions are schematic."""
    pts=list(map(Vector,points))
    nr=36
    verts=[]
    faces=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        if i==0 or i==len(pts)-1:
            t=Vector([round(c) if abs(c-round(c))<.045 else c for c in t]).normalized()
        u=t.cross(Vector(ref)).normalized()
        v=t.cross(u)
        R=r[i] if isinstance(r,list) else r
        for k in range(nr):
            a=2*pi*k/nr
            verts.append(p+float(R)*(u*cos(a)+v*sin(a)))
            if i:
                l=(i-1)*nr+k
                j=(i-1)*nr+(k+1)%nr
                faces.append((l,j,j+nr,l+nr))
    faces.extend([tuple(reversed(range(nr))),tuple(range(len(verts)-nr,len(verts)))])
    o=geom(g,name,verts,faces,m)
    for f in list(o.data.polygons)[:-2]:f.use_smooth=True
    return o
