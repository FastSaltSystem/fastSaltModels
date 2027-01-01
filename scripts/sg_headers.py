"""Build stepped gallery headers or single-station samples with identical fittings."""
from math import cos, sin, sqrt, pi
import bpy, bmesh
from mathutils import Vector
from sg_components import geom

sizes=[.500,.450,.400,.325,.225]


def header_tools(nav, rim, bore):
    """Bind cutting operations to the caller's temporary construction collection."""
    win=bpy.context.window
    X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
    axis=1.650
    join=.740
    r,R=.1625,.1775
    H=2.11
    def orient(ob):
        bm=bmesh.new();bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
        assert all(e.is_manifold for e in bm.edges),ob.name
        bm.to_mesh(ob.data);bm.free();ob.data.update()
        return ob
    N=96
    angles=[2*pi*j/N for j in range(N)]
    def loft(g,name,loops,m,solid=False,smooth=True):
        verts=[tuple(q) for row in loops for q in row]
        faces=[]
        for j in range(len(loops)-int(solid)):
            a=j*N;b=(j+1)%len(loops)*N
            for k in range(N):
                l=(k+1)%N
                faces.append((a+k,a+l,b+l,b+k))
        if solid:faces.extend([tuple(range(N-1,-1,-1)),tuple(range(len(verts)-N,len(verts)))])
        o=orient(geom(g,name,verts,faces,m))
        if smooth and not solid:
            o.data.materials.append(bore);o.data.materials.append(rim)
            h=len(loops)//2
            for f in o.data.polygons:
                j=f.index//N
                f.use_smooth=j not in (h-1,2*h-1)
                f.material_index=2 if not f.use_smooth else int(j>=h)
        return o
    def circle(center,T,U,r):
        return [center+r*(T*cos(t)+U*sin(t)) for t in angles]
    def cut(o,C,D,T,U,r,length):
        bit=loft(nav,'Cutting tool',[circle(C+D*i,T,U,r) for i in (0,length)],rim,True)
        nav.objects.link(o)
        mod=o.modifiers.new('Bore','BOOLEAN')
        mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=bit
        win.view_layer.update()
        data=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear();o.data=data
        nav.objects.unlink(o)
        bpy.data.objects.remove(bit,do_unlink=True)
        orient(o)
    def verify_fitting(o,openings=2):
        bm=bmesh.new()
        bm.from_mesh(o.data)
        issues=[(len(e.link_faces),tuple(e.verts[0].co),tuple(e.verts[1].co)) for e in bm.edges if not (e.is_manifold and e.is_contiguous)]
        if issues:print('Edges',len(issues),issues[:4],flush=True)
        assert not issues,o.name
        assert all(f.calc_area()>0 for f in bm.faces),o.name
        seen=set()
        todo=[next(iter(bm.verts))]
        while todo:
            v=todo.pop()
            if v in seen:continue
            seen.add(v)
            todo.extend(e.other_vert(v) for e in v.link_edges)
        assert len(seen)==len(bm.verts) and bm.calc_volume(signed=True)>0,o.name
        assert len(bm.verts)-len(bm.edges)+len(bm.faces)==4-2*openings,o.name
        volume=bm.calc_volume()
        bm.free()
        return volume

    def line(g,label,lo,hi,ys,m,steel,*,seat=None):
        bottom = join if seat is None else seat
        knots=[(lo,sizes[0])]
        for j in range(1,(len(ys)+1)//2):
            mid=(ys[2*j-1]+ys[2*j])/2
            knots.extend([(mid-.20,sizes[j-1]),(mid+.20,sizes[j])])
        knots.append((hi,sizes[(len(ys)-1)//2]))
        def span(y,a):
            return circle(Vector((axis,y,H)),Z,X,a)
        obj=loft(g,label,[span(y,a+.025) for y,a in knots]+[span(y,a) for y,a in knots[::-1]],m)
        for j,y in enumerate(ys):
            radius=sizes[j//2]+.025
            cut(obj,Vector((axis,y,H)), -Z, X,Y,r,radius+.05)
            def coping(a):
                return [Vector((axis+a*cos(q),y+a*sin(q),H-sqrt(radius**2-(a*cos(q))**2)))
                        for q in angles]
            loft(g,'Riser %02d'%(j+1),[circle(Vector((axis,y,bottom)),X,Y,R),coping(R),coping(r),
                circle(Vector((axis,y,bottom)),X,Y,r)],m)
            if seat is not None:
                continue  # Flanged drops have no legacy band.
            loft(g,'Riser band',[circle(Vector((axis,y,join+l)),X,Y,u)
                 for l,u in [(-.022,.184),(.022,.184),(.022,R),(-.022,R)]],steel)
        verify_fitting(obj,2+len(ys))
        return obj

    return orient,loft,circle,cut,verify_fitting,N,angles,line


def header_samples(group, mat):
    nav=group('Temporary | booleans')
    scene=bpy.context.window.scene
    scene.collection.children.link(nav)
    try:
        *_,line=header_tools(nav,mat('Machined ends','d4dee0'),mat('Open passage','293d50'))
        steel=mat('Retaining hardware','46586c')
        samples=[]
        for name,m in [('Supply',mat('Hot salt supply','c75329')),('Return',mat('Cold salt return','267bab'))]:
            run=group(name+' | Header sample')
            line(run,name+' | Header cut',-1.15,1.15,[0],m,steel)
            samples.append(run)
        return samples
    finally:
        bpy.data.collections.remove(nav)
