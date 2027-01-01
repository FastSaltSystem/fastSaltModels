"""Pressure branches and common service runs. Site openings are optional callbacks."""
from types import SimpleNamespace
import bmesh
from math import sqrt
import bpy, math
from mathutils import Vector as V, Matrix
from textual_graphics.installation_piping import fillet_path
def pts(o):
    return (o.matrix_world@v.co for v in o.data.vertices)
def ctr(o):
    return o.matrix_world@(sum((V(q) for q in o.bound_box),V())/8)
def rvec(deg):
    a=math.radians(deg)
    return V((math.cos(a),math.sin(a),0))
Z=V((0,0,1))
def finish(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=.23
    return m



PANEL_COLOR = (.095, .16, .22)


def channel_path(j):
    start=V(((2.42,2.72)[j],19.74,(-.96,-1.06)[j]))
    target=(5.90,5.78)[j]*rvec((111,108.2)[j])+start.z*Z
    return start,target


def channel_layout():
    """Shared catwalk channel in site coordinates, independent of pipe ownership."""
    panels = []
    start=V((2.57,19.74,0))
    end=sum((channel_path(j)[1] for j in range(2)),V())/2
    end.z=0
    axis=(end-start).normalized()
    side=Z.cross(axis)
    length=(end-start).length
    def tray(name,distance,offset,z,dims):
        panels.append(('Tray.'+name, start+axis*distance+side*offset+z*Z, axis, dims))
    extent=length-1.97
    assert all(0 < p.xy.length < 20.35 for p in (start,end))
    tray('base',extent/2+.34,0,-1.20,(extent,.63,.024))
    for sign in [-1,1]:
        tray('side'+str(sign),extent/2+.34,sign*.304,-1.03,(extent,.022,.32))
    for k in range(9):
        tray('rib'+str(k), .50+k*(extent-.32)/8,0,-1.24,(.079,.655,.056))
    return extent, panels


def piece_mesh(n, at, axis, dims):
    bm=bmesh.new()
    if len(dims)==2:
        r,h=dims
        bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=r,radius2=r,depth=h)
        bm.transform(axis.to_track_quat('Z','Y').to_matrix().to_4x4())
    else:
        bmesh.ops.create_cube(bm,size=1.)
        for v in bm.verts:
            x,y,z=v.co
            v.co=axis*(x*dims[0])+Z.cross(axis)*(y*dims[1])+Z*(z*dims[2])
    bm.transform(Matrix.Translation(at))
    d=bpy.data.meshes.new(n)
    bm.to_mesh(d)
    bm.free()
    return d


def build_gas(building,targets,original,*,elevated=True,platedrop=None,slot=None):
    main=building
    radial=rvec
    colors={k:finish('FM gas | '+k,c) for k,c in {
        'pressure':(.025,.27,.98),'surge':(.009,.67,.5),'offgas':(.66,.07,.76),'supply':(.97,.54,.024),
        'panel':PANEL_COLOR,'trim':(.46,.61,.72)}.items()}
    new=[]
    pipes=[]
    groups={}
    def put(n,d,key,unit,tank):
        g=f'Gas | P{unit}   '+(f'TK-FM-{tank:02}' if tank else 'Building services')
        if g not in groups:
            groups[g]=bpy.data.collections.new(g)
            building.collection.children.link(groups[g])
        d.materials.append(colors[key])
        o=bpy.data.objects.new(n,d)
        groups[g].objects.link(o)
        o['unit'],o['tank'],o['service']=unit,tank,key
        new.append(o)
        return o

    def piece(n,key,at,axis,dims,u,t=0):
        return put(n, piece_mesh(n, at, axis, dims), key, u, t)

    def line(n,key,controls,u,t=0,r=.016,bend=.075):
        # Round the corners of the display centreline, keeping terminal points exact.
        path=fillet_path(controls,bend)[0] if bend else controls
        sides=14
        vs,fs=[],[]
        normal=None
        for i,p in enumerate(path):
            axis=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
            if normal is None:
                normal=axis.orthogonal().normalized()
            normal=(normal-axis*axis.dot(normal)).normalized()
            v=axis.cross(normal)
            for k in range(sides):
                a=math.tau*k/sides
                vs.append(p+r*(math.cos(a)*normal+math.sin(a)*v))
                if i:
                    j=(i-1)*sides+k
                    h=(i-1)*sides+(k+1)%sides
                    fs.append((j,h,h+sides,j+sides))
        d=bpy.data.meshes.new(n)
        d.from_pydata(vs,[],fs)
        for p in d.polygons:
            p.use_smooth=True
        d.update()
        o=put(n,d,key,u,t)
        o['start_xyz']=list(path[0])
        o['end_xyz']=list(path[-1])
        o['length_m']=sum((a-b).length for a,b in zip(path,path[1:]))
        pipes.append(o)
        return o
    def at(r,angle,z):
        return r*rvec(angle)+z*Z
    def arc(r,a,b,z):
        count=math.ceil(abs(b-a)/2)
        return [at(r,a+(b-a)*i/count,z) for i in range(count+1)]
    units={1:165,2:285,3:45}
    for u,theta in units.items():
        er=rvec(theta)
        et=Z.cross(er)
        def local(x,y,z):
            return x*er+y*et+z*Z
        # Supply lands on the surge vessel. The purple collector bypasses the stack.
        joint=local(7.235,.26,.37)
        line(f'P{u}.offgas.cross','offgas',[local(7.235,-.61,.37),local(7.235,.61,.37)],u)
        piece(f'P{u}.offgas.tee','offgas',joint,et,(.039,.105),u)
        for j,key in enumerate(('supply','offgas')):
            x,y=7.235,(-.26,.26)[j]
            tip=local(x,y,.12) if not j else joint
            route=[tip]
            if not j:
                route.insert(0,local(7.018,y,.12))
            if platedrop:
                platedrop(tip)
            h=(-.96,-1.06)[j]
            dest=at((5.90,5.78)[j],theta,h)
            route.extend([local(x,y,h),dest])
            line(f'P{u}.{key}.branch',key,route,u,r=.025,bend=.058)
        for sign in (-1,1):
            t=targets[u][0 if sign<0 else 1] if u!=3 else (6 if sign<0 else 1)
            a=theta+sign*20.4
            tk=f'TK-FM-{t:02}'
            # Single graphical interface per tank, representing the existing selector rack.
            piece(tk+'.gas_rack','panel',at(4.73,a,-3.89),radial(a),(.40,.18,.22),u,t)
            if slot:
                slot(building.objects["reactor.air_annulus_lid.closure"],a,4.73,-1.94,(.36,.135,.16))
            for j,key in enumerate(('pressure','surge','offgas')):
                x=(6.50,6.62,6.77)[j]
                y=sign*.61
                z=(1.28,.15,.37)[j]
                drop=local(x,y,z)
                if platedrop:
                    platedrop(drop)
                start=local(x,sign*sqrt(max(.01,.397**2-(x-6.72)**2)),z) if j!=2 else local(7.235,y,z)
                h=-1.18-j*.085
                r=4.61+.12*j
                end=at(r,a,-3.77)
                controls=[start,drop,local(x,y,h),at(r,a,h),end]
                route=line(tk+'.'+key,key,controls,u,t)
                route['terminal']=tk+'.gas_rack'
                route['origin']=f'V-FM-{2*u-1+j:02}' if j!=2 else f'P{u}.offgas.cross'
                piece(tk+'.'+key+'.union',key,end,Z,(.037,.105),u,t)
                piece(tk+'.'+key+'.seal','trim',at(r,a,-1.94),Z,(.043,.052),u,t)


    # Measure the incoming site pipes before replacing them. In the flattened
    # source, each capped curve has two cap loops followed by ten-sided rings.
    def distance(points):
        return sum((a-b).length for a,b in zip(points,points[1:]))
    # Keep the wall passage and both building-side terminals. Start the
    # straight floor run inside the perimeter duct or rise just inside the wall.
    compare={}
    common=[]
    for j,key in enumerate(('supply','offgas')):
        name,prev=original(key)
        x=(-1.60,-1.32)[j]
        low=-8.70
        top=(-4.70,-4.45)[j]
        entry=(2.42,2.72)[j]
        y=(21.60,21.30)[j]
        port=prev[0]
        foot=(-.83,-.56)[j]
        route=[port,V((port.x,y,port.z)),V((port.x,y,top)),V((entry,y,top))]
        if elevated:
            rise,end=channel_path(j)
            route.extend([V((entry,19.74,top)),rise,rise.lerp(end,.83)])
        else:
            route.extend([V((entry,19.90,top)),V((foot,17.30,top)),V((foot,17.30,low)),V((x,10,low))])
        ob=line(name,key,route,0,r=(.0375,.075)[j],bend=.15)
        pipes.remove(ob)
        ob['group']='Fuel pressure gas piping'
        common.append(ob)
        compare[key]=dict(old_common=distance(prev),new_common=ob['length_m'],
                          terminal_error=(V(ob['start_xyz'])-port).length)

    # Use the same distribution arcs for both options, with movable tie points.
    for j,key in enumerate(('supply','offgas')):
        x=(-1.60,-1.32)[j]
        h=(-.96,-1.06)[j]
        r=(5.90,5.78)[j]
        low=-8.70
        turn=(104,101.5)[j]
        rise_y=6.55
        prefix=[V((x,10.,low)),V((x,rise_y,low)),V((x,rise_y,h)),at(r,turn,h)]
        if elevated:
            turn=(111,108.2)[j]
            target=at(r,turn,h)
            start=V(common[j]['end_xyz'])
            prefix=[start,target]
        trunk=line('FM.'+key+('.approach' if elevated else '.riser'),key,prefix,0,r=.032,bend=.18)
        old=[V(((-1.75,-1.95)[j],y,(-8.45,-8.25)[j])) for y in (10.,8.3)]
        old.extend([V((old[-1].x,8.3,h)),at(r,104+2*j,h)])
        compare[key].update(old_approach=distance(fillet_path(old,.18)[0]),new_approach=trunk['length_m'])
        piece('FM.'+key+'.adaptor',key,prefix[0],(prefix[1]-prefix[0]).normalized(),((.044,.082)[j],.11),0)
        piece('FM.'+key+'.junction',key,prefix[-1],Z,(.047,.076),0)
        for a,b in [(45,turn),(turn,165),(165,285)]:
            line(f'FM.{key}.header.{a}',key,arc(r,a,b,h),0,r=.029,bend=0)
        for i,a in units.items():
            piece(f'P{i}.{key}.tie',key,at(r,a,h),Z,(.042,.071),i)

    return SimpleNamespace(
        channel_path=channel_path,
        colors=colors,
        common=common,
        compare=compare,
        new=new,
        piece=piece,
        pipes=pipes,
        units=units,
    )
