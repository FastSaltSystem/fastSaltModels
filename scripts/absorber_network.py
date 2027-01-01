"""Shared absorber service routes and connection checks."""
import bpy, bmesh, math
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from textual_graphics.installation_piping import fillet_path
R=.0125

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
    if bpy.app.version < (5,0,0): m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=.23
    return m


def overlap_test():
    bbox={}
    trees={}
    def box(o):
        if o not in bbox:
            bbox[o]=[(min(x),max(x)) for x in zip(*(o.matrix_world@V(p) for p in o.bound_box))]
        return bbox[o]
    def overlaps(a,b):
        if any(x1<=y0+.0001 or y1<=x0+.0001 for (x0,x1),(y0,y1) in zip(box(a),box(b))):
            return False
        for ob in (a,b):
            if ob not in trees:
                trees[ob]=BVHTree.FromPolygons(list(pts(ob)),[p.vertices[:] for p in ob.data.polygons])
        return bool(trees[a].overlap(trees[b]))
    return overlaps


def build_network(building,spec,objects,platedrop=None):
    overlaps=overlap_test()
    colors={k:finish('Absorber | '+k,c) for k,c in {
        'N':(.005,.48,.98),'G':(.98,.042,.02),'metal':(.48,.62,.73),'dark':(.07,.11,.16)}.items()}
    new=[]
    groups={}
    pipes=[]
    def put(n,d,key,unit):
        title='AS | '+(str(unit) if unit else 'Elevated gas services')
        if title not in groups:
            groups[title]=bpy.data.collections.new(title)
            building.collection.children.link(groups[title])
        d.materials.append(colors[key])
        o=bpy.data.objects.new(n,d)
        groups[title].objects.link(o)
        o['circuit'],o['gas_service']=str(unit),key
        new.append(o)
        return o

    def piece(n,key,at,axis,dims,u):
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
        return put(n,d,key,u)

    def line(n,key,controls,u,r=.0125,bend=.075):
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
        o=put(n,d,key,u)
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
    tags=[]
    def tagged(o,tag,d,code=''):
        o['pid_tag']=tag
        o['from']=d['from'].format(circuit=code)
        o['to']=d['to'].format(circuit=code)
        tags.append(tag)
        return o
    def local(a,x,y,z):
        return rvec(a)*x+Z.cross(rvec(a))*y+Z*z
    modules={}
    connections=[]
    headers={}
    for j,k in enumerate(('N','G')):
        sign=2*j-1
        r=5.43+.12*j
        z=-.94-.085*j
        name='H-700'+('N','R')[j]
        tap=110.65-.9*j
        stops=sorted([0,tap,330]+[30*i for i in range(1,11)])
        points=[]
        for a,b in zip(stops,stops[1:]):
            points.extend(arc(r,a,b,z)[:-1])
        points.append(at(r,330,z))
        header=line(name,k,points,0,r=R,bend=0)
        header['pid_tag']=name
        headers[k]=header
        tags.append(name)
        # Dedicated boundary symbols occupy separate positions in the service room.
        # Both runs pass between the existing fuel lines on the channel floor.
        svc=('N-700','G-700')[j]
        end=at(r,tap,z)
        port=V(((-3.28,-.65)[j],(21.8,21.75)[j],(-7.15,-6.32)[j]))
        entry=(2.515,2.61)[j]
        cross=(-4.84,-4.58)[j]
        y=21.48-.28*j
        h=(-.955,-1.04)[j]
        path=[port,V((port.x,y,port.z)),V((port.x,y,cross)),
              V((entry,y,cross)),V((entry,19.74,cross)),V((entry,19.74,h)),
              V((entry-3.95,7.38,h)),V((entry-4.13,6.86,-.89-.25*j)),
              at(5.70,tap,-.89-.25*j),end]
        service=tagged(line(svc,k,path if not j else path[::-1],0,r=R,bend=.105),svc,spec['service_lines'][svc])
        symbol=('B-700N','B-700T')[j]
        piece(symbol,'dark',port+V((0,.125,0)),V((1,0,0)),(.28,.25,.34),0)['pid_tag']=symbol
        piece(symbol+'.port',k,port,V((0,1,0)),(.035,.11),0)
        piece(name+'.feed',k,end,Z,(.024,.068),0)
        for m in range(1,13):
            deg=30*m
            code=str(701+(m-1)//2)+'AB'[(m-1)%2]
            label='equipment.absorber_module_'+str(m)+'.salt_vessel_envelope'
            module=building.objects[label]
            modules[code]=module
            center=ctr(module)
            assert (center.xy-at(6.6,deg,0).xy).length<.001
            module['provisional_circuit']=code
            a=deg%360
            p=at(r,a,z)
            delta=sign*.585
            q=local(a,6.6,delta,-.1)
            if platedrop:platedrop(q)
            # Offset the two service entries from the existing pair below the module.
            approach=-1.145
            port=local(a,6.6,sign*.387,-.13)
            run=[p,at(r+.12,a,z),local(a,5.70,delta,approach),
                 local(a,6.6,delta,approach),local(a,6.6,delta,port.z),port]
            branch=spec['service_branches'][('charge','discharge')[j]]
            tag=branch['tag'].format(circuit=code)
            lineob=tagged(line(tag,k,run if not j else run[::-1],code,r=R,bend=.060),tag,branch,code)
            piece(tag+'.port',k,local(a,6.6,sign*.423,port.z),Z.cross(rvec(a)),(.034,.075),code)
            piece(tag+'.tee',k,p,Z,(.023,.065),code)
            connections.append(dict(tag=tag,circuit=code,module=label,header=name,service=k))
    bpy.context.view_layer.update()
    touch=[(o.name,k.name) for o in new for k in objects if overlaps(o,k)]
    crossings=[(o.name,k.name) for i,o in enumerate(new) for k in new[:i] if overlaps(o,k)]


    assert len(modules)==len(set(modules.values()))==12
    assert len(set(tags))==len(pipes)==28 and len(connections)==24
    expected=set()
    internal=set()
    for row in connections:
        n,h=row['tag'],row['header']
        expected.update([(n,row['module']),(n+'.port',row['module'])])
        internal.update([(n,h),(n+'.port',n),(n+'.tee',h),(n+'.tee',n)])
    for n,h,b in [('N-700','H-700N','B-700N'),('G-700','H-700R','B-700T')]:
        internal.update([(n,h),(b+'.port',n),(b+'.port',b),(h+'.feed',h),(h+'.feed',n)])
    assert set(touch)==expected, set(touch)^expected
    assert set(crossings)==internal, set(crossings)^internal
    for code in modules:
        assert sorted(row['service'] for row in connections if row['circuit']==code)==['G','N']
    return new,pipes,modules,headers,connections,touch,crossings
