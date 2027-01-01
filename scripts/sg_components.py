"""Local tube, chamber and support geometry shared by the gallery and module builds."""
import numpy as np, bmesh
from types import SimpleNamespace
import math, bpy
from sg_dimensions import SECTION_PITCH, STOCK_LENGTH
from math import sin, cos, pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def load(path,prefixes):
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.collections=[n for n in src.collections if n.startswith(prefixes)]
    return dst.collections
def group(n):return bpy.data.collections.new(n)
def clone(c,o,delta=(0,0,0),name=None):
    a=o.copy();c.objects.link(a)
    if name:a.name=name
    a.location+=Vector(delta)
    return a
def mat(label,hexcode):
    m=bpy.data.materials.new(label)
    m.diffuse_color=tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
def geom(c,n,v,f,m):
    mesh=bpy.data.meshes.new(n)
    mesh.from_pydata(v,[],f)
    mesh.materials.append(m)
    o=bpy.data.objects.new(n,mesh)
    c.objects.link(o)
    return o
def oldbounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
def block(c,n,x1,x2,y1,y2,z1,z2,m,b=.015):
    assert min(x2-x1,y2-y1,z2-z1)>0,n
    v=[(x,y,z) for z in (z1,z2) for x,y in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]]
    a=geom(c,n,v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],m)
    if b:
        mod=a.modifiers.new('Edge','BEVEL');mod.width=b;mod.segments=2
    return a
def instance(g,label,src,point):
    o=bpy.data.objects.new(label,None);g.objects.link(o)
    o.instance_type='COLLECTION';o.instance_collection=src;o.location=point;o.empty_display_size=.05
    return o
def endplate(c,name,s,poly,y,depth,m):
    n=len(poly)
    v=[(s*x,j,z) for j in (y,y+depth) for x,z in poly]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    if s*depth<0:f=[q[::-1] for q in f]
    return geom(c,name,v,f,m)
def slab(c,n,s,x,X,y,Y,z,Z,m,b=0):
    return block(c,n,*sorted((s*x,s*X)),y,Y,z,Z,m,b)


def build_section(root, P, L, *, include_collector=True):
    """Extend the repeating bundle and make the stock used for the crown."""
    win=bpy.context.window
    model=load(root/'outputs/sg-repeat/sg-repeat.blend',('Assembly | Air tubes','Assembly | Upper sheets','Assembly | local','Counterflow |','Split | mirrored','Split | lower outlets','Complete |','Gas |'))
    def prev(key):return next(c for c in model if c.name.startswith(key))
    def tree(d):
        return BVHTree.FromPolygons([v.co for v in d.vertices],[p.vertices[:] for p in d.polygons])
    R_OUT,R_IN=107.,100.
    BEND=165.
    pipe_mat=mat('Crossover | copper','cc7131')
    lining=mat('Bore | charcoal','263846')
    header_mat=mat('Salt chambers','24748b')
    gas_mat=mat('Gas tube','178369')
    taps_mat=mat('Taps','f1b840')
    gas_rim=mat('End fittings','9aa9b2')
    def put(g,name,data,x=0,y=0,z=0):
        o=bpy.data.objects.new(name,data)
        g.objects.link(o)
        o.location=Vector((x,y,z))/1000
        return o

    def mesh(name,v,f,col):
        d=bpy.data.meshes.new(name)
        d.from_pydata((np.array(v)/1000).tolist(),[],f)
        d.materials.append(col)
        d.update()
        bm=bmesh.new()
        bm.from_mesh(d)
        assert all(e.is_contiguous for e in bm.edges),name
        if bm.calc_volume(signed=True)<0:
            bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
            bm.to_mesh(d)
        bm.free()
        return d

    def fastener(r,z,h,n,m):
        v=[];f=[]
        for k in (z,z+h):
            for t in np.arange(n)*2*pi/n:v.append((r*cos(t),r*sin(t),k))
        link_rings(f,0,n,n)
        f+=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        return mesh('Anchor hardware',v,f,m)

    HUB=269.9
    DECK=13580.
    R_H=189.
    W_H=8.
    SPRING=DECK+R_H+72
    CROWN=SPRING+BEND
    NPIPE=64
    theta=np.arange(NPIPE)*2*pi/NPIPE
    def link_rings(f,a,b,n):
        f.extend((a+i,a+(i+1)%n,b+(i+1)%n,b+i) for i in range(n))

    def bridge_mesh():
        # Exterior and interior run from left to right.
        v=[];f=[];starts=[]
        for radius in (R_OUT,R_IN):
            starts.append(len(v))
            def ring(x,z,angle,saddle=False):
                u=radius*np.cos(theta)
                h=(DECK+np.sqrt(R_H**2-u*u)) if saddle else z-u*sin(angle)
                v.extend(zip(x+u*cos(angle),radius*np.sin(theta),h))
            ring(-HUB,0,0,True)
            for t in np.linspace(0,pi/2,33):ring(-HUB+BEND*(1-cos(t)),SPRING+BEND*sin(t),t)
            for t in np.linspace(pi/2,pi,33):ring(HUB-BEND*(1+cos(t)),SPRING+BEND*sin(t),t)
            ring(HUB,0,pi,True)
            for i in range(starts[-1],len(v)-NPIPE,NPIPE):
                link_rings(f,i,i+NPIPE,NPIPE)
            if radius==R_IN:f[(len(f)//2):]=[q[::-1] for q in f[len(f)//2:]]
        link_rings(f,starts[1],0,NPIPE)
        link_rings(f,starts[1]-NPIPE,len(v)-NPIPE,NPIPE)
        d=mesh('Hollow crossover | two saddles',v,f,pipe_mat)
        d.materials.append(lining)
        for j,p in enumerate(d.polygons):
            p.use_smooth=j<len(f)-2*NPIPE
            if (len(f)-2*NPIPE)//2<=j<len(f)-2*NPIPE:p.material_index=1
        return d

    def barrel(length,ports):
        # Parameterize a semicircle by angle from the crown. Drill the crown
        # through both radii and join the rims with a vertical bore wall.
        v=[];f=[];cache={}
        def vertex(x,y,z):
            key=tuple(round(float(k),6) for k in (x,y,z))
            if key not in cache:
                cache[key]=len(v)
                v.append(key)
            return cache[key]
        def surface(r,u,y):
            return vertex(r*sin(u),y,DECK+r*cos(u))
        def quad(a,b,c,d):
            f.append((a,b,c,d))
        def band(u0,u1,y0,y1,r,rev=False):
            a,b,c,d=surface(r,u0,y0),surface(r,u1,y0),surface(r,u1,y1),surface(r,u0,y1)
            quad(*( (d,c,b,a) if rev else (a,b,c,d) ))
        radii=(R_H,R_H-W_H)
        # Match the angle samples on all four sides of each port patch.
        A=.78
        L=145.
        patch=np.tan(np.linspace(-pi/4,pi/4,NPIPE//4+1))
        angles=np.r_[np.linspace(-pi/2,-A,19)[:-1],patch*A,np.linspace(A,pi/2,19)[1:]]
        ends=[-length/2]+[v for y in ports for v in (y-L,y+L)]+[length/2]
        assert np.all(np.diff(ends)>0)
        for lo_y,hi_y in zip(ends[::2],ends[1::2]):
            for a,b in zip(angles,angles[1:]):
                for j,r in enumerate(radii):band(a,b,lo_y,hi_y,r,j)
        for y in ports:
            rim=[]
            for j,r in enumerate(radii):
                outer=[];hole=[]
                for t in theta:
                    c,s=cos(t),sin(t)
                    norm=max(abs(c),abs(s))
                    outer.append(surface(r,A*c/norm,y+L*s/norm))
                    hole.append(vertex(R_IN*c,y+R_IN*s,DECK+np.sqrt(r*r-(R_IN*c)**2)))
                last=hole
                for level in range(1,6):
                    ring=[]
                    for k in range(NPIPE):
                        a,b=np.array(v[hole[k]]),np.array(v[outer[k]])
                        x,coord,_=a+(b-a)*level/5
                        ring.append(outer[k] if level==5 else vertex(x,coord,DECK+np.sqrt(r*r-x*x)))
                    for k in range(NPIPE):
                        m=(k+1)%NPIPE
                        q=(ring[k],ring[m],last[m],last[k])
                        quad(*(q[::-1] if j else q))
                    last=ring
                rim.append(hole)
                for a,b in zip(angles,angles[1:]):
                    if abs((a+b)/2)<A:continue
                    for i,h in zip(patch,patch[1:]):band(a,b,y+L*i,y+L*h,r,j)
            for k in range(NPIPE):
                m=(k+1)%NPIPE
                quad(rim[0][k],rim[0][m],rim[1][m],rim[1][k])
        # Close material along edges and ends while leaving header bores open.
        ysamp=sorted(set(ends+[y+L*i for y in ports for i in patch[1:-1]]))
        for i,u in enumerate((-pi/2,pi/2)):
            for a,b in zip(ysamp,ysamp[1:]):
                q=[surface(r,t,k) for r,t,k in [(radii[0],u,a),(radii[0],u,b),(radii[1],u,b),(radii[1],u,a)]]
                quad(*(q[::-1] if i else q))
        for i,y in enumerate((-length/2,length/2)):
            for a,b in zip(angles,angles[1:]):
                q=[surface(r,t,y) for r,t in [(radii[0],a),(radii[0],b),(radii[1],b),(radii[1],a)]]
                quad(*(q if i else q[::-1]))
        d=mesh('Open header | drilled crown',v,f,header_mat)
        d.materials.append(lining)
        for p in d.polygons:
            p.use_smooth=abs(p.normal.z)>.015 and abs(p.normal.y)<.02
            if p.normal.z<-.001:p.material_index=1
        return d
    bridge=bridge_mesh()
    TAG='SG-101A'
    TAP_R,TAP_BORE=12.5,9.5
    COMMON_R,COMMON_BORE=25.,21.
    GZ=CROWN+R_OUT+260
    TAU=np.arange(48)*pi/24
    def gas_mesh(name,profiles,mat):
        # profiles is a list of circumferential stations around a closed wall.
        v=np.array(profiles).reshape(-1,3)
        f=[]
        for i in range(len(profiles)):
            link_rings(f,48*i,48*((i+1)%len(profiles)),48)
        d=mesh(name,v,f,mat)
        for j,p in enumerate(d.polygons):p.use_smooth=(j//48 not in (len(profiles)//2-1,len(profiles)-1))
        return d

    def circle_at(center,r,axis='Z'):
        point=np.zeros((48,3))
        u,v={'Z':(0,1),'Y':(2,0),'X':(1,2)}[axis]
        point[:,u]=r*np.cos(TAU)
        point[:,v]=r*np.sin(TAU)
        return point+center

    def tube_wall(name,a,b,axis,r,t,mat):
        return gas_mesh(name,[circle_at(p,R,axis) for R,p in [(r,a),(r,b),(t,b),(t,a)]],mat)

    def drill(src,holes):
        # One disconnected cutter mesh makes every opening in one evaluation.
        f=[];v=[]
        for a,b,axis,r in holes:
            j=len(v)
            v.extend(circle_at(a,r,axis))
            v.extend(circle_at(b,r,axis))
            link_rings(f,j,j+48,48)
            f.extend([tuple(range(j+47,j-1,-1)),tuple(range(j+48,j+96))])
        bit=mesh('Port tool',v,f,src.materials[0])
        p=put(win.scene.collection,'Temporary blank',src)
        q=put(win.scene.collection,'Temporary cutter',bit)
        op=p.modifiers.new('Gas bores','BOOLEAN')
        op.operation='DIFFERENCE';op.solver='EXACT';op.object=q
        deps=bpy.context.evaluated_depsgraph_get()
        d=bpy.data.meshes.new_from_object(p.evaluated_get(deps))
        for o in (p,q):bpy.data.objects.remove(o,do_unlink=True)
        bm=bmesh.new();bm.from_mesh(d)
        assert len(bm.faces)>0 and all(e.is_contiguous for e in bm.edges),src.name
        bm.free()
        return d

    def tap_section(r):
        # Lower saddle lies on the crossover, upper on the common gas tube.
        x=r*np.cos(TAU);y=r*np.sin(TAU)
        return [np.c_[x,y,CROWN+np.sqrt(R_OUT**2-y*y)],
                np.c_[x,y,GZ-np.sqrt(COMMON_R**2-x*x)]]
    tap_data=gas_mesh('Crown tap | 25 OD',tap_section(TAP_R)+tap_section(TAP_BORE)[::-1],taps_mat)
    ported=drill(bridge,[((0,0,CROWN),(0,0,CROWN+130),'Z',TAP_BORE)])
    ported.name='Salt crossover | open crown'
    def gas_row(tag,stations,end_a,end_b,cap=False):
        taps=group(tag+' | gas taps')
        run=group(tag+' | common gas tube')
        for j,y in enumerate(stations,1):
            put(taps,f'L-101AG | tap {j:02}',tap_data,0,y)
        tube=tube_wall('Collection tube',(0,end_a,GZ),(0,end_b,GZ),'Y',COMMON_R,COMMON_BORE,gas_mat)
        bore=drill(tube,[((0,y,GZ-55),(0,y,GZ),'Z',TAP_BORE) for y in stations])
        put(run,'L-101AG | common tube',bore)
        if cap:
            d=fastener(27,0,6,48,gas_rim)
            q=put(run,'Closed far end',d,0,end_b,GZ)
            q.rotation_euler.x=-pi/2
        # Check that the centerline passes both drilled surfaces, and
        # that there is continuous open space inside the common tube.
        def clear(bvh,start,stop):
            v=Vector(start)/1000; delta=Vector(stop)/1000-v
            assert bvh.ray_cast(v,delta.normalized(),delta.length)[0] is None
        upper=tree(bore);stem=tree(tap_data);bottom=tree(ported)
        for x in (0,7,-7):
            for branch in (bottom,stem):clear(branch,(x,0,CROWN),(x,0,GZ))
            for y in stations:clear(upper,(x,y,CROWN),(x,y,GZ))
        clear(upper,(0,end_b,GZ),(0,end_a,GZ))
        return [taps,run]
    bend_r=130.

    total=L*1000
    stations=[(j-12)*885.6 for j in range(25)]
    upper=group('Crown | crossover ports')
    tube=barrel(total,stations);crown_tree=tree(tube)
    for side in (-1,1):
        put(upper,'Upper half shell',tube,side*HUB)
        for y in stations:
            assert crown_tree.ray_cast(Vector((0,y/1000,13.58)),Vector((0,0,1)),.22)[0] is None
    for j,y in enumerate(stations):put(upper,'Crossover %02d'%(j+1),ported,0,y)
    # Collector stands just beyond the reactor-end hood face. A straight takeoff crosses it.
    COL_Y=-total/2-530
    line_start=COL_Y+bend_r
    gasparts=gas_row('Crown',stations,line_start,stations[-1]+85,True)
    collector=None
    if include_collector:
        collector=group('Crown | collector and valve')
        for key in ['Gas | AC-','Gas | G-']:
            for o in prev(key).objects:clone(collector,o,(0,COL_Y/1000+9.746,3.027))
    # One actual module, keeping all profiled transitions outside the straight extension.
    module=group('Repeat | 126 water U + 144 salt + 64 air')
    section=group('Repeat | support and straps')
    boxparts=group('Repeat | lower and upper connections')
    def mid(o,i):
        a,b=oldbounds(o)[i];return (a+b)/2
    def first(o):return abs(mid(o,1)+P*1.5)<P/2-.00001
    lengthened={}
    def extend(o):
        # All local tube meshes from the source have no intermediate nodes in the active length.
        if o.data not in lengthened:
            m=o.data.copy()
            z=o.matrix_basis.translation.z
            assert abs(o.matrix_basis[2][2]-1)<.0001
            for v in m.vertices:
                if v.co.z+z>5.872:v.co.z+=3.
            m.update()
            lengthened[o.data]=m
        return lengthened[o.data]
    for key,count in [('Counterflow | widened',126),('Split | mirrored',144),('Assembly | Air',64)]:
        chosen=[o for o in prev(key).objects if first(o)]
        assert len(chosen)==count,(key,len(chosen))
        for o in chosen:
            ob=clone(module,o,(0,1.5*P,0))
            ob.data=extend(o)
    for key,z in [('Assembly | Upper sheets',3),('Counterflow | separated',0),('Split | lower outlets',0)]:
        for o in prev(key).objects:
            if not first(o) or (key.startswith('Split') and 'chamber' in o.name):continue
            clone(boxparts,o,(0,1.5*P,z))
    # Preserve the box dimensions, increase only the straight span, and repeat the existing bearing detail.
    oldY0=-10.086+P/2
    box=next(o for o in prev('Complete | hollow').objects if 'Box 01' in o.name)
    ob=clone(section,box,(0,-oldY0,0));ob.data=extend(box)
    for key in ['Complete | air closures','Complete | plate']:
        for o in prev(key).objects:
            if 'baseplate' in o.name or 'Joint' in o.name or abs(mid(o,1)-oldY0)>.22:continue
            clone(section,o,(0,-oldY0,3 if 'Closed top' in o.name else 0))
    for key in ['Assembly | local bands','Assembly | local bearings']:
        for o in prev(key).objects:
            if first(o) and abs(mid(o,2)-2.872)<.002:
                for j in range(7):clone(section,o,(0,1.5*P,1.5*j))

    assert len(module.objects)==334
    assert len([o for o in section.objects if 'common band' in o.name])==7
    return SimpleNamespace(source=prev, mid=mid, origin_y=oldY0, tubes=module, support=section,
                           connections=boxparts, upper=upper, gas=gasparts, collector=collector,
                           gas_material=gas_mat, gas_rim=gas_rim, header_material=header_mat)


def blind_ends(saltparts,sign,col,header_mat,L):
    # Blind ends on both upper and both lower salt chambers.
    for x,z in ((.2699,13.58),(1.130,.247)):
        for q in (-1,1):
            rim=[(sign*(x+.189*math.sin(t)),z+.189*math.cos(t)) if x>1 else
                 (sign*x+.189*math.cos(t),z+.189*math.sin(t)) for t in np.linspace(0,pi,49)]
            v=[(xx,q*(L/2+offset),zz) for offset in (0,.010) for xx,zz in rim]
            f=[tuple(range(49)),tuple(range(97,48,-1))]+[(i,i+49,(i+1)%49+49,(i+1)%49) for i in range(49)]
            if q*(sign if x>1 else -1)<0:f=[tuple(reversed(a)) for a in f]
            geom(saltparts,'Salt chamber | blind end',v,f,header_mat if x<1 else col)


def transverse_frame():
    post=.0965
    low,high=-.595,-.525
    width=.048
    frame=group('Support | braced transverse frame')
    beam=mat('Outrigger steel','177284')
    web=mat('Profiled gusset','DB6B32')
    seat=mat('Tube sheet bearing','F8B836')
    fix=mat('Foot hardware','455668')
    # One section. Local X is transverse, local Y runs along the bank.
    for side,s,d,r in [('Feed',-1,.2144,.1969),('Steam',1,.2846,.2262)]:
        rail=.815+r+.05
        end=rail-.024
        def part(n,x,X,z,Z,m,w=width,b=.001):
            return slab(frame,side+' | '+n,s,x,X,-w/2,w/2,z,Z,m,b)
        part('Outrigger',post,end,low,high,beam)
        part('Foot on side plate',rail-.113,end,-.605,low,beam,.095)
        # The two scallops clear the shells. The outer corner steps under the side seat.
        radius=r+.006
        poly=[(post,high),(post,-d)]
        for cx,stop in [(.335,0),(.815,math.asin(.146/radius))]:
            for i in range(65):
                t=pi-(pi-stop)*i/64
                poly.append((cx+radius*cos(t),-d-radius*sin(t)))
        poly.extend([(end,-d-.146),(end,high)])
        endplate(frame,side+' | Contoured gusset',s,poly[::-1],-.008,.016,web)
        # The individual sheet edges bear on the cap of the narrow upstand.
        part('Post pad',post,.335-radius,-d,-d+.012,beam,.078,.0004)
        part('Post edge lug',post,.335-r,-d+.012,-d+.044,seat,.078,.0006)
        part('Bearing cap',.335+radius,.815-radius,-d,-d+.025,beam,.078)
        part('Inner edge lug',.335+r,.574,-d+.025,-d+.057,seat,.075)
        part('Outer edge lug',.576,.815-r,-d+.025,-d+.057,seat,.075)
        part('Side rail lug',.815+r,.815+r+.065,-d+.09,-d+.119,seat,.078)
        for n,N,R,z,Z in [('Washer',32,.026,-.605,-.600),('Nut',6,.020,-.600,-.577),('Stud',24,.011,-.577,-.568)]:
            v=[(s*(rail+.072)+R*cos(2*pi*i/N),R*sin(2*pi*i/N),h) for h in (z,Z) for i in range(N)]
            f=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
            geom(frame,side+' | Side anchor '+n,v,f,fix)

    return frame,fix,width,high


def bracket(side,s,tag,rail,level,beam,rib):
    def add(g,n,x,X,y,Y,z,Z,m,b=.0008):
        return slab(g,tag+' | '+n,s,x,X,y,Y,z,Z,m,b)
    # A flared bracket clears both the existing outer lug and the air slots.
    x=rail+.018
    add(side,'Rail shoe',x,rail+.040,-.053,.053,level,level+.014,beam)
    profile=[(x,level+.014),(rail+.040,level+.014),(1.13,-.075),(1.10,-.075)]
    endplate(side,tag+' | Cheek',s,profile,-.012,.024,rib)
    add(side,'Sill cap',1.10,1.13,-.050,.050,-.075,-.060,beam)


def crown_support(crown,beam,bronze,rib):
    # Two thin risers at opposite longitudinal edges of each box post flank the U-bends.
    block(crown,'Post cap extension',-.086,.086,-.220,.220,12.297,12.339,beam,.001)
    for s in (-1,1):
        def interval(a,b):return sorted([s*a,s*b])
        block(crown,'Blade',-.069,.069,*interval(.211,.219),12.339,13.455,beam,.0006)
        block(crown,'Crossarm',-.452,.452,*interval(.193,.219),13.455,13.528,beam,.001)
        for k in (-1,1):
            endplate(crown,'Crown gusset',k,[(.069,13.235),(.334,13.455),(.069,13.455)],interval(.198,.215)[0],.017,rib)
            slab(crown,'Top seat',k,.096,.446,*interval(.193,.219),13.528,13.55,bronze,.0006)



def build_module_parts(root):
    """Create local source collections without loading any installation scenes."""
    length=STOCK_LENGTH
    # Preserve the crown stock and end planes used by the five-section cuts.
    parts=build_section(root,SECTION_PITCH,length,include_collector=False)
    section,header_mat=parts.support,parts.header_material
    saltparts=group('Lower | split headers')
    for sign,col in [(-1,mat('Return','3285a1')),(1,mat('Inlet','c65e29'))]:
        blind_ends(saltparts,sign,col,header_mat,length)
    frame,_,_,_=transverse_frame()
    instance(section,'Base | transverse support',frame,(0,0,0))
    side=group('Salt | rail brackets')
    crown=group('Salt | crown frames')
    beam=mat('Salt frame teal','167487')
    bronze=mat('Salt bearing','F5B632')
    rib=mat('Salt haunch','D46732')
    for s,tag,rail,level in [(-1,'Cold',1.0619,-.1244),(1,'Hot',1.0912,-.1946)]:
        bracket(side,s,tag,rail,level,beam,rib)
    crown_support(crown,beam,bronze,rib)
    instance(section,'Salt | bracket pair',side,(0,0,0))
    instance(section,'Salt | crown',crown,(0,0,0))
