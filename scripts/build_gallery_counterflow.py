"""50-section counterflow gallery. Run in Blender 5.2 after sg-detail, sg-repeat and sg-gallery-branches.
Gallery coordinates in m. Local drill and surface tools in mm from build_sg_repeat.
Preserves the previous gallery study and uses only local copies of mesh data.
"""
import numpy as np, bmesh
from pathlib import Path
import math, json, bpy
from math import sin, cos, pi
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
out=root/'outputs/sg-gallery-counterflow'
out.mkdir(exist_ok=True)
site=root/'outputs/sg-gallery-branches'
detail=root/'outputs/sg-detail'
r=json.loads((detail/'checks.json').read_text())
assert r['checked_secondary_routes']==4 and r['gas_collector_header']=='cold outlet'
assert r['stepped_spacing_mm']==5500 and r['full_length_mm']==17958 and r['floor_raise_mm']==650 and r['branch_entry']=='top'
COUNT=50
P=.4428
L=round(COUNT*P,6)
extra=L-r['full_length_mm']/1000
assert abs(extra-4.182)<1e-7
r.update(full_length_mm=L*1000,secondary_length_mm=L*1000+800)
pitch=r['stepped_spacing_mm']/1000
centers={f'{k}{j+1}':(2.5-2*i-j)*pitch for i,k in enumerate('ABC') for j in range(2)}
grade,deck=-9.1,-7.
sheet=deck+r['floor_raise_mm']/1000
# Allow 151 mm above the common gas line inside the removable air collector.
crown=sheet+14.55
rise=crown-2.3014
east=-27.2192
west=east-r['full_length_mm']/1000
secondary_end=west-r['secondary_extension_mm']/1000
stub=west-r['secondary_stub_mm']/1000
ax=(west+east)/2
wall=-53.4772-extra
half=19.5
dx=east+20.7192
dy=half-11
craneRise=3.7+4.0
roof=13.25+craneRise
XH=-19.34
zh,zc=-2.91,-5.61
port=sheet+r['stepped_header_elevation_mm']/1000
tie=deck+r['gallery_tie_in_above_deck_mm']/1000
bpy.ops.wm.read_factory_settings(use_empty=True)
win=bpy.context.window
def load(path,prefixes):
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.collections=[n for n in src.collections if n.startswith(prefixes)]
    return dst.collections
lib=load(site/'WISTR-gallery-branches.blend',('Turbine hall | machinery','Current vessel','Reactor | cut wall','North services','Air | south','Access | southeast','Exterior | reactor','Exterior | turbine','West gallery | floor','Loop ','Pair ','SG air | South','SG air | Three supply fans','SG air | Stack enclosure','SG air | Open flues','SG air | Six inlet','SG air | A removable','SG air | B removable','SG air | C removable','SG air | A insulated','SG air | B insulated','SG air | C insulated','Gallery | roof'))
def source(n):return next(c for c in lib if c.name.startswith(n))
def group(n):return bpy.data.collections.new(n)
def clone(c,o,delta=(0,0,0),name=None):
    a=o.copy();c.objects.link(a)
    if name:a.name=name
    a.location+=Vector(delta)
    return a
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_world@Vector(p) for p in o.bound_box))]
def overlap(a,b):
    return all(min(x,v)-max(w,u)>-.00001 for (w,x),(u,v) in zip(a,b))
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
def smooth(pts,r):
    pts=[Vector(p) for p in pts]
    path=[pts[0]]
    for idx,(a,b,c) in enumerate(zip(pts,pts[1:],pts[2:])):
        u=(b-a).normalized();v=(c-b).normalized()
        angle=u.angle(v)
        if angle<.001:continue
        turn=1.20 if abs(b.x-XH)<.001 else r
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

def block(c,n,x1,x2,y1,y2,z1,z2,m,b=.015):
    assert min(x2-x1,y2-y1,z2-z1)>0,n
    v=[(x,y,z) for z in (z1,z2) for x,y in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]]
    a=geom(c,n,v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],m)
    if b:
        mod=a.modifiers.new('Edge','BEVEL');mod.width=b;mod.segments=2
    return a
def material(o):return o.active_material
def resize(o,axis,lo,hi):
    # Collection imports may have vertices expressed in either local or site coordinates.
    o.data=o.data.copy()
    M=o.matrix_basis;I=M.inverted()
    a,b=[f((M@v.co)[axis] for v in o.data.vertices) for f in (min,max)]
    for v in o.data.vertices:
        p=M@v.co;p[axis]=lo+(hi-lo)*(p[axis]-a)/(b-a)
        v.co=I@p
    o.data.update()
def oldbounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
floor=mat('Concrete | deck','bdcbd4')
concrete=mat('Concrete | envelope','ccd6dc')
steel=mat('Frame | graphite','4a6479')
edge=mat('Skid | steel','718c9e')
blue=mat('Intake plenum','178891')
yellow=mat('Safety yellow','edb74b')
purple=mat('Steam jacket','9859b6')
water=mat('Feedwater jacket','407fb5')
air=mat('Exhaust trunks','a4b8c7')
trim=mat('Roof seams','93a8bb')
colors=[mat('Pair '+k,h) for k,h in zip('ABC',['008787','335e9d','b3712d'])]
hall=source('Turbine hall | machinery')
plant=[source(n) for n in ('Current vessel','Reactor | cut wall','North services','Air | south','Access | southeast')]
hallShell=group('Site | turbine exterior')
for o in source('Exterior | turbine').objects:
    if o.name.startswith('site.turbine.'):clone(hallShell,o,(-13-extra,0,0))
for o in hall.objects:o.location.x-=13+extra
for o in source('North services').objects:
    if o.name.startswith('site.control_annex.'):o.location+=Vector((-13-extra,-10,0))
base=group('Annex | deck and access')
support=group('Annex | generator support frames')
pit=group('Annex | shared air plenum')
fans=source('SG air | Three supply fans')
inlet=source('SG air | South')
for c in [fans,inlet]:
    for o in c.all_objects:o.location+=Vector((dx,-dy,0))
dampers=group('Air | paired deck inlets')
def oldY(u):return (1-'ABC'.index(u[0]))*6.3702+(1 if u[1]=='1' else -1)*1.34255
# The intake screen stays at the original south opening. Widen the pit west of it.
x0,x1=west-.16,east-.04
a,b=west+.07,east-.27
intake_edge=-38.3972+dx
block(pit,'West plenum return',x0,intake_edge,-half-.12,-half+.14,-8.82,-7.4,blue)
south,north=-12.45-dy,half-1.55
block(pit,'Plenum floor',x0,x1,south,north,-9.9,-9.7,steel)
for x in (x0,x1-.16):block(pit,'Plenum side',x,x+.16,south,north,-9.7,-7.4,blue)
block(pit,'Plenum north',x0,x1,north-.16,north,-9.7,-7.4,blue)
block(pit,'Intake sill',x0,x1,south,south+.16,-9.7,-8.82,blue)
block(pit,'South lintel',x0,x1,-half,-half+1,-7.4,deck,blue)
start=-half+1
for unit,y in centers.items():
    # The two 450 mm air slots share a solid center beam for the 362 mm base.
    block(base,unit+' center beam',a,b,y-.20,y+.20,-7.4,deck,floor)
    block(support,unit+' grout',west,east,y-.185,y+.185,deck,deck+.02,steel,.003)
    for side in (-1,1):
        mid=y+side*.425
        for edge_y in (mid-.21,mid+.21):
            block(dampers,unit+' jamb',a,b,edge_y-.015,edge_y+.015,deck-.49,deck,blue)
        for j in range(COUNT):
            x=west+(j+.5)*P
            if a<x<b:
                block(dampers,unit+' open vane',x-.012,x+.012,mid-.194,mid+.194,deck-.43,deck-.03,edge,.004)
for y in sorted(centers.values()):
    block(base,'Deck between dampers',a,b,start,y-.65,-7.4,deck,floor)
    start=y+.65
block(base,'Deck north',a,b,start,half,-7.4,deck,floor)
for lo,hi in ((wall,a),(b,east+.18)):
    block(base,'Deck end',lo,hi,-half+1,half,-7.4,deck,floor)
    block(base,'Fascia',lo,hi,-half+1,-half+1.17,grade,-7.4,edge)
    block(base,'Base slab',lo,hi,-half,half,grade-.4,grade,floor)
block(base,'North fascia',wall,east+.18,half-.8,half-.62,grade,-7.4,edge)
block(base,'Pump aisle',east+.18,-17.889,-16.65,16.65,grade-.4,grade,floor)
block(base,'Raised deck face',east+.02,east+.18,-half+1,half,grade,-7.4,edge)
for o in source('West gallery | floor').objects:
    if o.name.startswith(('Annex stair','Step nosing','Stair post','Annex rail.00','Annex rail')):
        if o.name.startswith('Annex rail') and o.name not in ['Annex rail','Annex rail.001','Annex rail.002','Annex rail.003']:continue
        clone(base,o,(dx,-7.43,0))
for low,high in [(-18.48,-17.52),(-16.32,18.45)]:
    for z in (.55,1.05):
        block(base,'Deck rail',east+.015,east+.074,low,high,deck+z,deck+z+.05,yellow)
    for y in [low+i*(high-low)/math.ceil(high-low) for i in range(math.ceil(high-low)+1)]:
        block(base,'Rail post',east+.018,east+.067,y-.025,y+.025,deck,deck+1.05,yellow)
# Build a common local assembly with its length along Y, reactor at negative Y.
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
def instance(g,label,src,point):
    o=bpy.data.objects.new(label,None);g.objects.link(o)
    o.instance_type='COLLECTION';o.instance_collection=src;o.location=point;o.empty_display_size=.05
    return o
# Full detail is selectable separately. Use the original envelopes for the six-unit assembly.
long=group('Longitudinal | sections')
plantdetail=group('Longitudinal | full tube array')
local=group('Longitudinal | repeating envelopes')
simple=prev('Complete | simplified')
for o in simple.objects:
    if not o.name.startswith(('Bank |','Spread | Lower fan','Spread | Outlet','Upper |')):continue
    if abs(mid(o,1)-oldY0)>.01:continue
    ob=clone(local,o,(0,-oldY0,3 if o.name.startswith('Upper') else 0))
    if o.name.startswith('Bank'):resize(ob,2,2.372,12.372)
assert len(local.objects)==8
for o in section.objects:
    if 'common band' in o.name or 'Box' in o.name or 'Closed top' in o.name:clone(local,o)
sole=group('Center | sole plate and seals')
block(sole,'Anchor plate',-.181,.181,-L/2,L/2,-.630,-.602,steel,.002)
for i in range(COUNT):
    y=(i+.5)*P-L/2
    instance(long,'Section %02d'%(i+1),local,(0,y,0))
    for g in [module,section,boxparts]:instance(plantdetail,'Bay %02d | '%(i+1)+g.name,g,(0,y,0))
    if i:block(sole,'Joint closure',-.442,.442,y-P/2-.0125,y-P/2+.0125,2.372,2.452,edge,0)
# Extend the secondary containers only through their straight length. Translate removable
# ends and Y fittings intact to match the new 80 mm outward displacement on each side.
master=load(detail/'sg-detail.blend',tuple(f'{v:02}  ' for v in [19,28,29,30]))
baseparts=group('Lower | steam and feedwater')
fittings=group('Lower | extended ends and forks')
for c in master:
    for o in c.objects:
        if not o.name.startswith(('Feed','Steam')):continue
        sign=-1 if o.name.startswith('Feed') else 1
        if c.name.startswith('29'):
            cp=clone(baseparts,o,(sign*.08,0,0));cp.data=o.data.copy()
            for a0 in cp.data.vertices:
                a0.co.y+=math.copysign(extra/2,a0.co.y+o.location.y)
            cp.data.update()
        else:clone(fittings,o,(sign*.08,math.copysign(extra/2,mid(o,1)),0))
# Detailed tube sheets end at the drilled field. Continue the four secondary
# chambers to the Y elbows with the unmodified port detail from the secondary model.
extensions=group('Service end | four chamber extensions')
for ob in baseparts.objects:
    cp=clone(extensions,ob)
    cp.data=ob.data.copy()
    for vt in cp.data.vertices:
        if vt.co.y<L/2:vt.co.y=L/2
    cp.data.update()
    assert abs(oldbounds(cp)[1][1]-L/2-.8)<.0001
for o in simple.objects:
    if o.name.startswith(('Upper sheet','Outer sheet')):
        cp=clone(baseparts,o,(0,0,3 if o.name.startswith('Upper') else 0))
        resize(cp,1,-L/2,L/2)
# Exterior surfaces for the ten distributed salt connections. The end caps and joints
# here indicate the occupied envelope, with no pressure-wall or welding assumptions.
saltparts=group('Lower | split headers')
drops=group('Lower | distributed connections')
chamber=next(o for o in prev('Split | lower outlets').objects if 'chamber' in o.name)
for sign,name,col in [(-1,'Cold',mat('Return','3285a1')),(1,'Hot',mat('Inlet','c65e29'))]:
    cp=clone(saltparts,chamber);cp.rotation_euler.z=0 if sign==1 else pi
    resize(cp,1,-L/2,L/2)
    # Blind ends on both upper and both lower salt chambers.
    for x,z in ((.2699,13.58),(1.130,.247)):
        for q in (-1,1):
            rim=[(sign*(x+.189*math.sin(t)),z+.189*math.cos(t)) if x>1 else
                 (sign*x+.189*math.cos(t),z+.189*math.sin(t)) for t in np.linspace(0,pi,49)]
            v=[(xx,q*(L/2+offset),zz) for offset in (0,.010) for xx,zz in rim]
            f=[tuple(range(49)),tuple(range(97,48,-1))]+[(i,i+49,(i+1)%49+49,(i+1)%49) for i in range(49)]
            if q*(sign if x>1 else -1)<0:f=[tuple(reversed(a)) for a in f]
            geom(saltparts,'Salt chamber | blind end',v,f,header_mat if x<1 else col)
    taps=[-L/2+(j+.5)*L/10 for j in range(10)]
    diam=[1.,.900,.800,.650,.450]
    levels=[(-L/2,1.)]
    for j in range(4):
        p=taps[j*2+1]+.3
        levels.extend([(p,diam[j]),(p+.4,diam[j+1])])
    levels.append((L/2,diam[-1]))
    pts=[Vector((sign*1.6,y,2.11)) for y,d in levels]
    sweep(saltparts,name+' header | stepped',pts,lambda j,p:levels[j][1]/2+.025,col,64)
    for j,y in enumerate(taps):
        rad_drop=diam[j//2]/2
        path=smooth([(sign*1.15,y,.247),(sign*1.6,y,.247),(sign*1.6,y,2.11-rad_drop+.01)],.310)
        sweep(drops,name+' drop %02d'%(j+1),path,.1775,col)
        sweep(drops,name+' collar',[Vector((sign*1.6,y,.74+h)) for h in (-.025,.025)],.194,edge)
shared=[sole,upper,*gasparts,collector,saltparts,drops,fittings]
assemblies=[long,baseparts,*shared]
units={}
hoods=group('Air | six collectors')
trunks=group('Air | three trunks')
for u,y in centers.items():
    g=units[u]=group('Unit '+u+' | full assembly')
    transform=Matrix.Translation((ax,y,sheet))@Matrix.Rotation(pi/2,4,'Z')
    for c in assemblies:
        for ob in c.objects:
            cp=clone(g,ob,name=u+' / '+ob.name.replace('101A','10'+str(1+'ABC'.index(u[0]))+('A' if u[1]=='1' else 'B')))
            cp.matrix_world=transform@ob.matrix_basis
    for sign in (-1,1):
        _,radius,depth,_=r['bottom_sections_mm'][str(sign)][-1]
        center=y+sign*(.815+radius/1000+.05)
        z=sheet-depth/1000
        block(support,u+' side seat',secondary_end,east,center-.05,center+.05,z-.14,z+.09,steel)
        block(support,u+' web',secondary_end,east,center-.024,center+.024,deck+.045,z-.14,edge)
        block(support,u+' sole plate',secondary_end,east,center-.12,center+.12,deck,deck+.045,steel)
    # Move the hood rim out around the taps, hold the original three flue axes.
    for o in source('SG air | '+u[0]+' removable').objects:
        if not o.name.startswith(u+' '):continue
        cp=clone(hoods,o,(dx,y-oldY(u),rise))
        if any(k in o.name for k in ['rail','skirt','collector']):
            cp.data=o.data.copy()
            for vt in cp.data.vertices:
                pos=cp.matrix_basis@vt.co
                if pos.z<crown+.15:
                    pos.x=west if pos.x<ax else east
                    vt.co=cp.matrix_basis.inverted()@pos
            cp.data.update()
    # Side shrouds leave the collection line inside the exhaust hood.
    for s in (-1,1):
        w=y+s*.775
        block(hoods,u+' hood side',west,east,w-.017,w+.017,sheet+12.37,crown,air)
gasmain=group('Coolant gas | H-401')
xgas=east+1.650
zgas=sheet+15.863
sweep(gasmain,'H-401 | gallery interface',[Vector((xgas,-15,zgas)),Vector((xgas,15,zgas))],.025,gas_mat)
for s in (-1,1):
    sweep(gasmain,'H-401 | continuation',[Vector((xgas,s*15+q,zgas)) for q in (-.009,.009)],.047,gas_rim)
stack=[source('SG air | Stack enclosure'),source('SG air | Open flues')]
for c in stack:
    for o in c.objects:
        o.location+=Vector((dx,dy,0))
        if o.type!='MESH':continue
        lo,hi=oldbounds(o)[2]
        # Only raise the inlet panels. Preserve the 45 m flue lip.
        if 3.35<lo<5 or 3.35<hi<5:
            resize(o,2,lo+rise*(3.35<lo<5),hi+rise*(3.35<hi<5))
        if o.name.startswith('Horizontal joint') and 3.35<lo<5+rise:o.hide_render=True;o.hide_viewport=True
ductx=[]
for i,k in enumerate('ABC'):
    x=-24.755-i*4.378+dx
    ductx.append(x)
    low=centers[k+'2']-.77
    top=4.845+rise
    block(trunks,k+' | exhaust',x-1.11,x+1.11,low,13.24+dy,top-1.32,top,air,.045)
    block(trunks,k+' | stripe',x-.33,x+.33,low+.04,13.15+dy,top,top+.016,colors[i])
    for j in range(1,round((13.24+dy-low)/2.4)):
        y=low+j*2.36
        block(trunks,k+' | jacket seam',x-1.14,x+1.14,y-.035,y+.035,top-1.35,top+.034,edge)
    for u in (k+'1',k+'2'):
        for o in source('SG air | '+k+' insulated').objects:
            if o.name.startswith((u+' | nameplate','SG label | '+u)):
                clone(trunks,o,(dx,centers[u]-oldY(u),rise))
# Twin headers serving the turbine hall. Water crosses underneath the high steam header.
secondary=group('Pipes | steam and feedwater')
routes={}
def pipe(g,n,pts,r,m,bend=1.45):
    path=smooth(pts,bend)
    a=sweep(g,n,path,r,m,48)
    a['layout_radius_m']=r
    routes[n]=(a,pts)
    return a
def hall_port(prefix,idx):
    ob=next(o for o in hall.objects if o.name.startswith('turbine.piping.'+prefix))
    return ob.matrix_basis@ob.data.splines[0].points[idx].co.xyz
S=hall_port('Main steam to HP',0)
F=hall_port('HP4 feedwater to SG interface',-1)
xs,xw=-50.36-extra,-51.85-extra
for x,z,off,rad,m,name in [(xs,2.65,.73,.9075,purple,'Steam'),(xw,tie,-.73,.62,water,'Water')]:
    pipe(secondary,name+' cross header',[(x,y+off,z) for y in (-14.3,14.3)],rad,m)
for u,y in centers.items():
    pipe(secondary,u+' steam',[(stub,y+.73,tie),(xs,y+.73,tie),(xs,y+.73,2.65)],.6775,purple,1.18)
    pipe(secondary,u+' water',[(stub,y-.73,tie),(xw,y-.73,tie)],.4375,water)
pipe(secondary,'Steam to HP',[(xs,S.y,2.65),(xs,S.y,S.z),S],.9075,purple)
pipe(secondary,'HP4 to water',[(xw,-5.1,tie),(xw,-5.1,F.z),(xw-1.25,-5.1,F.z),(wall-.65,F.y,F.z),F],.62,water,1.0)
loops=[]
pumps=group('Circulation pumps | existing locations')
data=json.loads((site/'routes.json').read_text())['routes']
for i,k in enumerate('ABC'):
    for o in source('Pair '+k+' | pump').objects:
        if o.name.startswith(('P-'+k,k+' | pump pad')):clone(pumps,o)
    g=group('Loop '+k+' | new connections');loops.append(g)
    old=source('Loop '+k+' | insulated')
    hot=material(old.objects[k+' hot']);cold=material(old.objects[k+' cold'])
    for o in old.objects:
        if o.name.startswith(('Jacket band',k+' | cold flow',k+' | hot flow')) or o.name==k+' cold':clone(g,o)
    cy=(1-i)*6.3702
    hx,cx=-21.75,-24.15
    hp=data[k+' hot']['points'][:-2]
    hp.append((hx,hp[-1][1],zh))
    pipe(g,k+' hot supply',hp,1.1375,hot,1.85)
    pipe(g,k+' suction',[(cx,cy,zc),(-16.50,cy,zc),(-16.50,cy,-4.13)],1.0875,cold,1.32)
    for name,s,x,z,main,rad,m,y0 in [('hot',1,hx,zh,1.1375,.925,hot,hp[-1][1]),('cold',-1,cx,zc,1.0875,.875,cold,cy)]:
        ys=[centers[k+j]+s*1.6 for j in '12']
        lo=min(ys+[y0])-.15;hi=max(ys+[y0])+.15
        pipe(g,k+' '+name+' collector',[(x,lo,z),(x,hi,z)],main,m)
        for j,y in enumerate(ys):
            # Two smooth offsets. All six units have their hot connection on +Y.
            path=[]
            for t in [0]+[.08+.84*f/40 for f in range(41)]+[1]:
                # Rise early so the hot branch clears the crossing cold header.
                span=.65 if name=='hot' else .84
                q=max(0,min(1,(t-.08)/span))
                path.append((east+(x-east)*t,y,port+(z-port)*(.5-.5*cos(pi*q))))
            n=k+str(j+1)+' '+name+' tie'
            o=sweep(g,n,[Vector(p) for p in path],rad,m,48)
            routes[n]=(o,path)
            sweep(g,n+' trim',[Vector((east+u,y,port)) for u in (.055,.125)],rad+.025,edge)
# Wider structural shell, lower link to the existing curved reactor portal.
bridge=group('Gallery | overhead crane and columns')
shell=group('Gallery | walls and roof')
ex=-23.3
eave=roof-.2
for side in (-1,1):
    y=side*(half-.65)
    for x in [wall+.42,-51.78,-47.7,-42.35,-37.85,-33.42,-28.66,ex-.55]:
        block(bridge,'Gallery column',x-.17,x+.17,y-.185,y+.185,grade,10.65+craneRise,steel)
    block(bridge,'Runway',wall,ex-.28,y-.2,y+.2,10.41+craneRise,10.89+craneRise,steel)
    block(bridge,'Track',wall,ex-.28,y-.08,y+.08,10.89+craneRise,11.0+craneRise,edge)
for o in source('Gallery | roof frame').objects:
    if o.name.startswith(('Trolley','Hoist','Travel bridge','Line')):
        cp=clone(bridge,o,(dx,0,craneRise))
        if cp.name.startswith('Travel bridge'):resize(cp,1,-half+.5,half-.5)
block(shell,'Roof',wall,ex,-half,half,eave,roof,concrete)
for i in range(-9,10):
    block(shell,'Standing seam',wall,ex,i*2-.038,i*2+.038,roof,roof+.045,trim)
block(shell,'North lower',wall,ex,half-.38,half,grade,3.405+rise,concrete)
block(shell,'North upper',wall,ex,half-.38,half,4.965+rise,eave,concrete)
p=wall
for x in sorted(ductx):
    block(shell,'North pier',p,x-1.23,half-.38,half,3.405+rise,4.965+rise,concrete)
    p=x+1.23
block(shell,'North pier',p,ex,half-.38,half,3.405+rise,4.965+rise,concrete)
for x,X,z in [(wall,intake_edge,grade),(intake_edge,-21.12+dx,-6.36),(-21.12+dx,ex,grade)]:
    block(shell,'South wall',x,X,-half,-half+.38,z,eave,concrete)
for i in range(1,8):
    x=wall+i*4.45
    block(shell,'Panel joint',x,x+.07,-half-.06,-half,-6.37,eave,trim)
# East wall has a central 22 m opening and two wings outside the salt lines.
link=-20.21
for s in (-1,1):
    ya,yb=sorted((s*16.75,s*half))
    block(shell,'End return',ex-.26,ex,ya,yb,grade,eave,concrete)
    ya,yb=sorted((s*11,s*16.75))
    block(shell,'Over branches',ex-.26,ex,ya,yb,-1.32,eave,concrete)
    block(shell,'Branch sill',ex-.26,ex,ya,yb,grade,-6.94,concrete)
    block(shell,'Branch cap',ex,link,ya,yb,-1.32,-1.12,concrete)
    block(shell,'Branch end',link-.18,link,ya,yb,grade,-1.32,concrete)
    block(shell,'Branch return',ex,link,*sorted((s*16.57,s*16.75)),grade,-1.32,concrete)
    ya,yb=sorted((s*10.62,s*11))
    block(shell,'Close portal',link-.18,-17.889,ya,yb,-6.94,-1.32,concrete)
    block(shell,'Portal side',ex,-17.889,ya,yb,-1.32,13.05,concrete)
    block(shell,'Portal base',ex,-17.889,ya,yb,grade,-6.94,concrete)
block(shell,'Portal head',ex-.26,ex,-11,11,13.05,eave,concrete)
for j in range(96):
    y=-11+j*22/96
    x=-math.sqrt(441-(y+11/96)**2)
    block(shell,'Portal roof',ex,x,y,y+22/96,13.05,13.25,concrete,0)
# Workbench inspection views. Keep the inherited alternatives in the source file only.
gallery=[gasmain,base,pit,fans,inlet,dampers,support,*units.values(),hoods,trunks,secondary,*loops,pumps]
shots=[]
def view(title,key,groups,point,eye,width,h=1360,w=2080):
    sc=bpy.data.scenes.new(title) if shots else win.scene
    win.scene=sc;sc.name=title
    for g in groups:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    sc.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*145
    if eye.z!=1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.clip_end=500
    sc.camera=cam
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new(key);sc.world.color=(.91,.94,.97)
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='BOTH';sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.filepath='//'+key+'.png';sc.render.image_settings.file_format='PNG'
    shots.append((sc,key))
open_gallery=[c for c in gallery if c not in (hoods,trunks)]
view('01   Counterflow | open gallery','gallery',open_gallery,(-35,0,1.4),(.91,-.51,.74),66,1750)
view('02   Six units | overhead','plan',gallery,(-35.5,-.75,0),(0,0,1),62,1640)
view('03   Feedwater and steam | turbine end','steam',[*units.values(),base,support,secondary,hoods,trunks],(-43,0,1.4),(-1,-.42,.52),55,1560)
view('04   Center pair | Y connections','pair',[units['B1'],units['B2'],base,support],
     (-50.8,0,-5.9),(-1,-.35,1.24),13,1340)
view('05   Coolant connections | three loops','coolant',[*loops,pumps,*units.values()],(-27,0,-2),(.04,-.28,1),66,1610)
view('06   Gallery | bridge crane','crane',gallery+[bridge],(-36,0,3),(.5,-1,.42),77,1630)
view('07   Gallery section | six units','section', [*units.values(),support,base,dampers,pit,hoods,trunks,bridge],(-35,0,4.2),(1,0,0),49,1550)
view('08   Supply fans and exhaust stack','air',gallery+stack,(-35,0,10),(.52,-1,.38),80,1750)
view('09   Plant | cutaway','site',[*plant,hall,*gallery,*stack],(-45,0,2),(.23,-1,1.18),167,1310)
view('10   Plant | buildings','outside',[*plant,hall,*gallery,*stack,bridge,shell,hallShell,source('Exterior | reactor')],(-45,0,3),(.39,-1,.58),171,1290)
view('11   Generator | 50 sections','unit',assemblies,(0,1.18,7.25),(1,-.35,.27),30.6,1740,2470)
view('12   Two banks | active legs','module',[module,section,boxparts],(0,0,6.45),(1,-2,.21),17,1780,1700)
view('13   Upper turns | tubes and taps','crown',[plantdetail,upper,collector,*gasparts],(0,-9.36,13.36),(.85,-.62,.59),4.82,1600,2200)
view('14   Lower ends | support and manifolds','foot',[plantdetail,sole,saltparts,drops,fittings],(0,-10.15,.58),(.65,-1,.61),5.8,1600,2200)
view('15   Gas collectors | six units','gas',[*units.values(),gasmain],(-28,0,8.5),(1,-.23,.445),42,1200,2400)
view('16   Service side | detail','services',[units['C2'],gasmain,base,support,dampers],(-31,-13.75,-5.02),(.57,-1,.35),11,1460,2240)
view('17   All 50 sections | detailed tubes','full',[plantdetail,extensions,*shared],(0,1.18,7.25),(1,-.36,.29),30.6,1730,2460)
# Dimensioned elevation. Put all annotation objects in their own scene.
ink=mat('Labels | dark','11364b')
marks=group('Layout | dimensions')
def note(s,x,z,size=.5):
    f=bpy.data.curves.new(s,'FONT')
    f.body=s;f.align_x='CENTER';f.align_y='CENTER';f.size=size
    f.materials.append(ink)
    a0=bpy.data.objects.new('Dimension | '+s,f)
    marks.objects.link(a0);a0.location=(4,x,z)
    a0.rotation_euler=(pi/2,0,pi/2)
def rule(x,y,u,v):
    sweep(marks,'Witness',[Vector((4,x,y)),Vector((4,u,v))],.016,ink,8)
def dim(x,y,u,v,t):
    if x==u:
        rule(x,y,x,(v+y)/2-.48);rule(x,(v+y)/2+.48,u,v)
        for j in (y,v):rule(x-.23,j,x+.23,j)
    else:
        rule(x,y,(u+x)/2-1.7,y);rule((u+x)/2+1.7,y,u,v)
        for j in (x,u):rule(j,y-.23,j,y+.23)
    note(t,(x+u)/2,(y+v)/2,.51)
dim(-L/2,-1.55,L/2,-1.55,'22.14 m')
dim(12.25,2.372,12.25,12.372,'10 m')
dim(-14.3,-.65,-14.3,14.113,'14.76 m')
rule(-14.4,-.65,14.9,-.65)
for z in (2.372,12.372):rule(11.15,z,12.5,z)
rule(-14.3,14.113,-11.25,14.113)
note('50 sections    /    25 crossovers',0,16.1,.61)
view('18   Bank elevation | dimensions','elevation',[*assemblies,marks],(0,0,7.25),(1,0,0),34,1620,2600)
# The support section uses the installed centerline and the real inlet split.
seatview=group('Seat | split deck opening')
block(seatview,'Center support',-.20,.20,-.235,.235,-1.05,-.65,floor)
block(seatview,'Grout',-.185,.185,-.222,.222,-.65,-.63,steel,.001)
block(seatview,'Plate',-.181,.181,-.2214,.2214,-.63,-.602,steel,.001)
for sign in (-1,1):
    xlo,xhi=sorted((sign*.65,sign*1.52))
    block(seatview,'Deck',xlo,xhi,-.235,.235,-1.05,-.65,floor)
    for x in (.215,.635):block(seatview,'Jamb',sign*x-.015,sign*x+.015,-.23,.23,-1.14,-.65,blue)
    block(seatview,'Air vane',sign*.425-.194,sign*.425+.194,-.012,.012,-1.08,-.68,edge)
view('19   Split air inlet | center seat','seat',[module,section,boxparts,seatview],(0,0,-.1),(.18,-1,.16),3.1,1580,2100)

for s,_ in reversed(shots):win.scene=s;bpy.context.view_layer.update()
# Validate interfaces on the placed geometry in site coordinates.
def check_port(unit,part,route):
    ob=next(o for o in units[unit].objects if (' / '+part) in o.name)
    end=Vector(routes[unit+' '+route][1][0])
    rim=[ob.matrix_world@v.co for v in ob.data.vertices]
    rim=[v for v in rim if abs(v.x-end.x)<.0001]
    assert len(rim)>=16,(unit,part)
    center=Vector([(min(v[i] for v in rim)+max(v[i] for v in rim))/2 for i in range(3)])
    assert (center-end).length<.0001,(unit,part,center,end)
for u,g in units.items():
    for part,route in [('Hot header |','hot tie'),('Cold header |','cold tie'),
                       ('Steam | taper','steam'),('Feed | taper','water')]:
        check_port(u,part,route)
    assert sum('removable cover' in o.name for o in g.objects)==8
    assert sum('top entry sheet' in o.name for o in g.objects)==4
    assert sum('top elbow' in o.name for o in g.objects)==4
    assert sum(' drop ' in o.name for o in g.objects)==20
    assert abs(max(bounds(o)[2][1] for o in g.objects)-sheet-16.054)<.001
    for o in g.objects:
        if 'top entry sheet' in o.name:
            box=bounds(o)
            assert abs(box[0][0]-secondary_end)<.0001 and abs(box[2][1]-sheet)<.0001
        if 'top elbow' in o.name:
            assert abs(bounds(o)[2][0]-sheet)<.0001
    assert len(g.objects)==len(units['A1'].objects)
high_duct=max(bounds(o)[2][1] for o in trunks.objects)
hoist=min(bounds(o)[2][0] for o in bridge.objects if o.name.startswith('Hoist'))
assert hoist-high_duct>=5
flue=max(bounds(o)[2][1] for o in stack[1].objects)
assert abs(flue-grade-45)<.001
floor_gap=min(bounds(o)[2][0] for o,_ in routes.values())-deck
assert floor_gap>.15
# Check additions against structures and each other. Tee connections and
# coincident end faces of jackets, stubs and fittings are intentional.
obstacles=[support,base,bridge,shell,fans,inlet,dampers,trunks,hoods,*stack,hallShell]
fixed=[o for g in obstacles for o in g.all_objects if o.type=='MESH']
obs={o:bounds(o) for o in fixed+[o for o,_ in routes.values()]}
cache={}
def mesh_tree(o):
    if o not in cache:
        cache[o]=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return cache[o]
def hits(o,q):
    return overlap(obs[o],obs[q]) and mesh_tree(o).overlap(mesh_tree(q))
def circuit(name):
    if 'water' in name.lower():return 'water'
    if 'steam' in name.lower():return 'steam'
    return name[0]+(' hot' if 'hot' in name else ' cold')
def intentional(a,b):
    if circuit(a)!=circuit(b):return False
    if circuit(a) in ('steam','water'):return 'cross header' in (a+b)
    return not ('tie' in a and 'tie' in b)
clashes=[]
for i,(name,(o,_)) in enumerate(routes.items()):
    for q in fixed:
        if hits(o,q):clashes.append([name,q.name])
    for other,(q,_) in list(routes.items())[:i]:
        if not intentional(name,other) and hits(o,q):clashes.append([name,other])
assert not clashes,clashes
# Check individual ports on the new upper manifold and the six collector interfaces.
for u,y in centers.items():
    g=units[u]
    branch=next(o for o in g.objects if 'branch to H-401' in o.name)
    x,yb,zb=bounds(branch)
    assert abs(x[1]-(xgas-.025))<.0001 and abs(sum(yb)/2-y)<.0001 and abs(sum(zb)/2-zgas)<.0001
    assert sum(o.instance_type=='COLLECTION' for o in g.objects)==COUNT
    assert sum('Crossover ' in o.name for o in g.objects)==25
    assert sum(' | tap ' in o.name for o in g.objects)==25
    assert sum(' drop ' in o.name for o in g.objects)==20
    for o in g.objects:
        if 'gas collection envelope' in o.name:
            assert bounds(o)[0][0]-east>.21
        if 'Split | chamber' in o.name:
            assert np.allclose(bounds(o)[0],(west,east),atol=1e-5)
        if 'operator envelope' in o.name:
            assert hoist-bounds(o)[2][1]>5
# The swept, mid-height run has two long straight contacts for each U and one
# for each salt tube. Check every object of the repeated source section.
runs=0
for o in module.objects:
    xyz=np.empty(len(o.data.vertices)*3,dtype='f')
    o.data.vertices.foreach_get('co',xyz)
    v=xyz.reshape(2,-1,48,3)[0].astype(float).mean(axis=1)
    if 'Air |' in o.name:
        assert abs(v[-1,2]-v[0,2]-10.156)<.0001
        continue
    straight=sum(np.abs(np.abs(np.diff(v[:,2]))-10)<.0001)
    assert straight==(2 if 'Water' in o.name else 1),o.name
    runs+=int(straight)
assert runs==396
study=dict(sections=COUNT,active_leg_m=10,bank_m=L,salt_tubes=COUNT*144,water_U=COUNT*126,air_tubes=COUNT*64,gas_taps=25,crossovers=25,crossover_id_mm=200,crown_m=round(sheet+14.113-deck,3),collector_high_m=round(sheet+16.054-deck,3),
           gallery_gas_connections=6,lower_connections_per_side=10,drop_id_mm=325,center_beam_mm=400,slots_per_unit=2,slot_mm=450,strap_levels=7,
           hoist_to_gas=round(hoist-sheet-16.054,3),bank_extra_m=round(extra,3),straight_legs_per_section_checked=runs)

checks=dict(**study,units='m',axes=centers,parts_per_unit=len(units['A1'].objects),
            port_centers_checked=24,lines_checked=len(routes),route_conflicts=clashes,
            hall_connections=[list(S),list(F)],gallery_width=2*half,main_roof_length=ex-wall,
            roof_above_grade=roof-grade,crane_raise_from_previous_m=craneRise-3.7,deck_above_grade=deck-grade,
            secondary_length=r["secondary_length_mm"]/1000,top_ports=4*len(units),
            tube_sheet_above_deck=sheet-deck,hood_rail_above_deck=round(crown-deck,3),
            hoist_to_duct=round(hoist-high_duct,4),flue_above_grade=round(flue-grade,3),
            min_pipe_to_deck=round(floor_gap,4),header_jacket_gap=r['stepped_jacket_gap_mm']/1000,
            views=[key for _,key in shots])
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print('Gallery check',checks,flush=True)
for sc,key in shots:
    if '--quick' in __import__('sys').argv:sc.render.resolution_percentage=35;sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[0][0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(-33,0,0);sp.region_3d.view_distance=47
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-gallery-counterflow.blend'),compress=True)

# Self-contained local review with full-resolution stills.
labels=['Open gallery','Plan','Turbine end','Connections','Salt circuits','Crane','Section','Fans and stack','Plant cutaway','Buildings','Generator','One section','Crossovers','Lower bends','Gas header','Service side','All tubes']
captions=['Six banks with the air hoods removed. The reactor and pumps retain their previous positions.',
'The 22.14 m banks extend toward the turbine hall. Center spacing stays at 5.5 m.',
'The steam and feedwater headers have moved 4.182 m west with the turbine hall.',
'The twin chambers and top-entry Y fittings move 80 mm outward on each side.',
'Three main circuits each supply two generators. Orange marks hot salt.',
'The crane is 4 m higher. The gallery roof is hidden.',
'End view with %.2f m between hoist body and high duct.'%(hoist-high_duct),
'The extended intake plenum serves two slots under each bank. The flues retain their 45 m height.',
'The turbine hall and control annex move west. The reactor stays in place.',
'The revised main gallery is 34.36 m long and 39 m wide. Roof height is 30.05 m above grade.',
'One bank of 50 paired sections with 10 m straight legs. Seven bands tie each section.',
'One section with its center support, 126 water U-tubes, 144 salt tubes and 64 air passages.',
'Each 200 mm bore crossover serves two sections. Every crown has a gas takeoff.',
'The center support reaches the base between the feedwater and steam manifolds.',
'Individual collectors connect to the shared gallery segment of H-401. Continuation beyond the gallery is omitted.',
'The two stepped headers have ten connections each. Hoods are hidden.',
'All 50 sections shown with profiled tubes. Select a section instance to locate the common source geometry.']
labels+=['Dimensions','Air inlet']
captions+=['Overall bank length, straight contact height and crossover elevation above deck. Service extensions project an additional 0.8 m toward the turbine hall.',
'The 362 mm base plate rests on a 400 mm center beam. Each side has a 450 mm gross air slot. Adjacent sections and support rails are hidden.']
assert len(labels)==len(shots)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Counterflow gallery</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Counterflow gallery</h1><div><a href="WISTR-gallery-counterflow.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>50 sections per unit &nbsp; · &nbsp; 10 m active legs &nbsp; · &nbsp; 34.36 × 39 m gallery &nbsp; · &nbsp; 30.05 m roof above grade</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===location.hash));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
