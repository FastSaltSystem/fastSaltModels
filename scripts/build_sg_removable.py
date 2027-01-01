"""Five-section module with removable covers and a fixed gas header. Run after build_sg_five.py."""
import sys, json
import numpy as np
from pathlib import Path
from math import cos, sin, sqrt, pi
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

build_only = '--build-only' in sys.argv
src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
# D-094 is the default. Keep --tapped valid for earlier build commands.
if '--through' in sys.argv and '--tapped' in sys.argv:
    raise ValueError('Choose one stud arrangement')
tapped='--through' not in sys.argv
variant='sg-tapped' if tapped else 'sg-removable'
out=src/(variant+('-quick' if quick else ''))
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-five/WISTR-five-section.blend'),load_ui=False)
win=bpy.context.window
def col(name):
    return bpy.data.collections[name]
def group(n):
    return bpy.data.collections.new(n)
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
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
shots=[]
def view(title,key,groups,point,eye,width,h=1360,w=2080):
    sc=bpy.data.scenes.new(title)
    win.scene=sc;sc.name=title
    for g in groups:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    sc.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*(width*2+0.1)
    if eye.z!=1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.clip_end=100;cam.data.clip_start=.0005
    cam.data.sensor_fit='HORIZONTAL'
    sc.camera=cam
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new(key);sc.world.color=(.91,.94,.97)
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='SCREEN';sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.filepath='//'+key+'.png';sc.render.image_settings.file_format='PNG'
    shots.append((sc,key))
cache={}
def tree(o):
    if o not in cache:
        cache[o]=BVHTree.FromPolygons([o.matrix_basis@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return cache[o]
nav=group('Temporary | booleans')
work=bpy.data.scenes.new('Construction')
win.scene=work
work.collection.children.link(nav)
def orient(ob):
    bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
    assert all(e.is_manifold for e in bm.edges),ob.name
    bm.to_mesh(ob.data);bm.free();ob.data.update()
    return ob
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

def combine(obj,tool,op,openings):
    nav.objects.link(obj)
    mod=obj.modifiers.new('Stud drilling','BOOLEAN')
    mod.operation=op;mod.solver='EXACT';mod.object=tool
    win.view_layer.update()
    data=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear();obj.data=data
    nav.objects.unlink(obj)
    bpy.data.objects.remove(tool,do_unlink=True)
    obj.data.update()
    # Coalesce coincident vertices from the Boolean.
    bm=bmesh.new();bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=3e-7)
    bm.to_mesh(obj.data);bm.free();obj.data.update()
    verify_fitting(obj,openings)

X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))

# Dimensions in mm relative to the old tube sheet face. Blender coordinates in metres.
deck=13.580
hubs=(-269.9,269.9)
free=25.4*3/16
depth=3.91
width=6.35
brass=mat('C jacket | highlight','ffb327')
spring=mat('Spring | highlight','9ee0e8')
fixed=mat('Stationary rim','527c98')
moving=mat('Removable flange','9ec4d0')
steel=mat('Stud','3e5162')
nickel=mat('Flat washer','c4d4dd')
hexsteel=mat('Nut','617483')
base=group('A | Original five sections and lower services')
body=group('B | Fixed raised rims')
top=group('C | Covers with curved crossovers')
hardware=group('D | Two patterns of 64 M18 studs')
seated=group('E | Installed seals')
loose=group('F | Free seals for exploded view')
module=next(s.collection for s in bpy.data.scenes if s.name.startswith('05 |'))
assert sorted(int(c.name[:2]) for c in module.children)==list(range(1,13))
for c in sorted(module.children,key=lambda c:c.name):
    if c.name.startswith('06 |'):
        bridges=[]
        for o in c.objects:
            if o.name.startswith(('Upper half','Crossover')):
                a=o.copy();top.objects.link(a);a.location.z+=.120
                if o.name.startswith('Crossover'):bridges.append(a)
    elif c.name.startswith('11 |'):
        for o in c.objects:
            if bounds(o)[2][0]>13:
                a=o.copy();top.objects.link(a);a.location.z+=.12
            else:base.objects.link(o)
    else:base.children.link(c)
assert len(base.objects)==4 and len(top.objects)==9 and len(bridges)==3

def sweep(g,name,loops,m,cap=False):
    n=len(loops[0])
    verts=[tuple(.001*q for q in v) for row in loops for v in row]
    faces=[]
    for i in range(len(loops)-int(cap)):
        a=i*n;b=(i+1)%len(loops)*n
        for j in range(n):
            k=(j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    if cap:faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    return orient(geom(g,name,verts,faces,m))

# Header remains on the shroud side. The gas branches stay with the covers.
# Only the three union sleeves are omitted for the lifted view.
line=group('J | Fixed side header and saddles')
joins=group('K | Three detachable sleeves')
branches=group('L | Cover gas takeoffs')
top.children.link(branches)
supports=group('M | Shroud side reference')
green=mat('Fixed collector','008974')
pipe=mat('Cover gas branches','15afa1')
gold=mat('Disconnect sleeves','f5ad34')
dark=mat('Gas ferrules','3d5667')
header_x=-665
gas_z=14493
crown_z=14126
cross_y=(-885.6,0,885.6)
fixed_face=-586
moving_face=-570
gas_source=col('06 | Three crossovers and gas line')
run=next(o for o in gas_source.objects if 'common tube' in o.name)
cap=next(o for o in gas_source.objects if 'Closed far' in o.name)
# Rotate the ported tube about its axis to present the original tap bores
# horizontally toward the module center. Keep the end cap and axial spacing.
transform=(Matrix.Translation((header_x*.001,0,gas_z*.001)) @
           Matrix.Rotation(-pi/2,4,'Y') @ Matrix.Translation((0,0,-14.373)))
header=run.copy();line.objects.link(header)
header.matrix_basis=transform@run.matrix_basis
header.name='L-101AG | fixed side header'
end=cap.copy();line.objects.link(end)
end.matrix_basis=transform@cap.matrix_basis
block(supports,'Shroud wall reference',-.792,-.758,-1.107,1.107,13.59,14.55,fixed,.002)
block(supports,'Hood rail reference',-.792,-.752,-1.107,1.107,14.55,14.59,dark,.003)

def xring(x,y,r,n=48):
    return [(x,y+r*cos(a),gas_z+r*sin(a)) for a in 2*pi*np.arange(n)/n]
def ferrule(g,label,x1,x2,y,r,m,n=48,bore=12.5):
    def outer(x,rad):
        vertices=xring(x,y,rad,n)
        if n!=6:return vertices
        return [tuple((1-j/8)*a+j/8*b for a,b in zip(vertices[i],vertices[(i+1)%6]))
                for i in range(6) for j in range(8)]
    return sweep(g,label,[xring(x1,y,bore),outer(x1,r-1),outer(x1+1,r),
                          outer(x2-1,r),outer(x2,r-1),xring(x2,y,bore)],m)

for y in (-442.8,442.8):
    # Saddle foot terminates at the shroud datum, away from the cover path.
    block(line,'Shroud bracket',-.758,-.749,.001*y-.047,.001*y+.047,14.456,14.530,dark,.002)
    block(line,'Saddle web',-.749,-.697,.001*y-.012,.001*y+.012,14.481,14.505,steel,.001)
    sweep(line,'Fixed header saddle',[
        [(header_x+r*cos(a),y+j,gas_z+r*sin(a)) for a in np.arange(48)*pi/24]
        for j,r in [(-14,25),(-14,32),(14,32),(14,25)]],dark)

def gas_route(y,r):
    # Cope the riser to the original curved crossover. Sweep the branch over
    # the near shell and terminate it outside the entire flange footprint.
    angles=np.arange(48)*pi/24
    route=[[(r*cos(a),y+r*sin(a),crown_z+sqrt(107**2-(r*sin(a))**2)) for a in angles]]
    bend=65
    for t in np.linspace(0,pi/2,25):
        route.append([(-bend+(bend+r*cos(a))*cos(t),y+r*sin(a),
                        gas_z-bend+(bend+r*cos(a))*sin(t)) for a in angles])
    route.append([(moving_face,y+r*sin(a),gas_z+r*cos(a)) for a in angles])
    return route
def fixed_tail(y,r):
    return [[(header_x+sqrt(25**2-(r*sin(a))**2),y+r*cos(a),gas_z+r*sin(a))
             for a in np.arange(48)*pi/24],xring(fixed_face,y,r)]
for i,y in enumerate(cross_y,1):
    for g,name,path in [(line,'Fixed branch',fixed_tail),(branches,'L-101AG | bent tap',gas_route)]:
        obj=sweep(g,name+' %02d'%i,path(y,12.5)+path(y,9.5)[::-1],pipe if g==branches else green)
        for face in obj.data.polygons:
            face.use_smooth=abs(face.normal.x)<.999
    ferrule(line,'Fixed ferrule',fixed_face-18,fixed_face,y,18,dark)
    ferrule(branches,'Moving ferrule',moving_face,moving_face+18,y,18,dark)
    ferrule(joins,'Detachable union %02d'%i,fixed_face,moving_face,y,23,gold,6,9.5)

def rounded(x,y,r,z):
    # Half dimensions. Four arcs with shared tangents along the straight runs.
    return [(sx*(x-r)+r*cos(t),sy*(y-r)+r*sin(t),z)
            for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)])
            for j in range(17) for t in [(i+j/16)*pi/2]]

def seal_path(dr,z):
    return rounded(197+dr,1125+dr,35+dr,z)
def opening(z):return rounded(181,1107,4,z)
def edge(z,s=0):return rounded(239-s,1167-s,14-s,z)
def foot(z):return rounded(189,1117,5,z)
def slot(side,z):return seal_path(side*width/2,z)
def repeat(o,x,extra=0):
    b=o.copy();o.users_collection[0].objects.link(b)
    o.location=(-x*.001,0,deck+extra)
    b.location=(x*.001,0,deck+extra)
    o.name+=' | L';b.name=b.name.split('.')[0]+' | R'
    return [o,b]

stations=[]
for side in (-1,1):
    stations.extend((side*213.5,y) for y in np.linspace(-1141.5,1141.5,28))
    stations.extend((x,side*1141.5) for x in np.linspace(-213.5,213.5,6)[1:-1])
assert len(set(stations))==64
all_xy=[(x+h,y) for h in hubs for x,y in stations]
reference=src.parents[1]/'fastSalt/calculations/steam-generator/outputs/upper-studs/fit.json'
compare_studs='--check-studs' in sys.argv
if compare_studs:
    assert np.allclose(all_xy,json.loads(reference.read_text())['64-M18-24.5']['studs'])

# Blind bores are major-diameter envelopes, not machined thread profiles.
embed=36
blind_depth=43
def flange(g,name,loops,m):
    blind=tapped and g==body
    radius=.009 if blind else .010
    bottom=(60-blind_depth)*.001 if blind else -.010
    plate=sweep(g,name,loops,m)
    v=[];f=[]
    for x,y in stations:
        p=len(v);n=32
        for z in [bottom,.14]:
            v.extend((.001*x+radius*cos(2*pi*i/n),.001*y+radius*sin(2*pi*i/n),z) for i in range(n))
        f.extend([(p+i,p+(i+1)%n,p+n+(i+1)%n,p+n+i) for i in range(n)])
        f.extend([tuple(range(p+n-1,p-1,-1)),tuple(range(p+n,p+2*n))])
    combine(plate,geom(nav,'64 bore tools',v,f,m),'DIFFERENCE',2 if blind else 66)
    for x,y in stations:
        hit=tree(plate).ray_cast((x*.001,y*.001,.14),-Z,.15)[0]
        if blind:assert hit and abs(hit.z-bottom)<1e-5
        else:assert hit is None
    return repeat(plate,269.9)
low=flange(body,'55 mm rim and 5 mm neck',[opening(0),foot(0),foot(5),
    edge(5,1.5),edge(6.5),edge(59.5),edge(60,.5),opening(60)],fixed)
high=flange(top,'60 mm grooved cover',[opening(60),slot(-1,60),slot(-1,60+depth),
    slot(1,60+depth),slot(1,60),edge(60,.5),edge(60.5),edge(118.5),edge(120,1.5),opening(120)],moving)
cache.clear()
for h in hubs:
    for sign in (-1,1):
        block(body,'End of raised neck',(h-189)*.001,(h+189)*.001,
              sign*1.112-.005,sign*1.112+.005,deck-.03,deck,fixed,0)

def circular(radius,z,n=32):
    return [(radius*cos(i*2*pi/n),radius*sin(i*2*pi/n),z) for i in range(n)]
kit=group('M18 | Retained stud' if tapped else 'M18 | Through assembly')
nuts=group('N | Upper nuts and washers') if tapped else hardware
fasteners=group('M18 | Top hardware') if tapped else kit
profile=[(8,-22),(9,-21),(9,146),(8,147)]
if tapped:
    profile=[(8,60-embed),(9,61-embed),(9,144),(6,147)]
stud=sweep(kit,'M18 | nominal major diameter',[circular(r,z) for r,z in profile],steel,True)
for face,s in ([(120,1)] if tapped else [(5,-1),(120,1)]):
    sweep(fasteners,'Washer 34 OD',[circular(r,face+s*z) for r,z in
          [(9.5,0),(16.5,0),(17,.5),(17,2.5),(16.5,3),(9.5,3)]],nickel)
    def nutrow(r,z):
        return [(r*cos(t),r*sin(t),face+s*z) for t in np.arange(6)*pi/3]
    # Hex body with circular clearance through its center.
    def hexrow(r,z):
        pts=nutrow(r,z)
        return [tuple((1-j/4)*a+j/4*b for a,b in zip(pts[i],pts[(i+1)%6])) for i in range(6) for j in range(4)]
    sweep(fasteners,'Nut 27 AF',[circular(9,face+s*3,24),hexrow(14,3),hexrow(27/sqrt(3),4),
        hexrow(27/sqrt(3),18),hexrow(14,19),circular(9,face+s*19,24)],hexsteel)
for i,(x,y) in enumerate(all_xy):
    if tapped:instance(nuts,'Upper hardware %03d'%(i+1),fasteners,(x*.001,y*.001,deck))
    instance(hardware,'M18 %s %02d'%('LR'[i//64],1+i%64),kit,(x*.001,y*.001,deck))

# Inside-facing C opening. The full loops use the spring envelope.
def jacket(h):
    return [((free/2-d)*cos(a),h/2+(h/2-d)*sin(a))
            for d in (0,.30) for a in np.linspace(-.75*pi,.75*pi,37)[::1 if d==0 else -1]]
for g,h,offset in [(seated,depth,0),(loose,free,.18)]:
    for name,profile,m in [('3/16 in C-ring',jacket(h),brass),
             ('Energizer envelope',[(1.655*cos(t),h/2+1.655*sin(t)) for t in np.arange(24)*pi/12],spring)]:
        o=sweep(g,name,[seal_path(dr,60+z) for dr,z in profile],m)
        repeat(o,269.9,offset)
raised=group('G | Lifted covers')
retained=[hardware] if tapped else []
assembled=[hardware,nuts] if tapped else [hardware]
instance(raised,'Both covers raised together',top,(0,0,1.38))
print('Joint complete',flush=True)
pts=[]
for bay in col('08 | Five tube sections').objects:
    for o in bay.instance_collection.objects:
        if 'Salt ' not in o.name:continue
        v=np.empty(len(o.data.vertices)*3,dtype=np.float32)
        o.data.vertices.foreach_get('co',v)
        centers=v.reshape(2,-1,48,3)[1].astype(float).mean(axis=1)
        pts.append(tuple((bay.matrix_basis@o.matrix_basis)@Vector(centers[centers[:,2].argmax()])))
assert len(pts)==720
for x,y,z in pts:
    for obj in low+high:
        assert tree(obj).ray_cast((x,y,deck-.003),Z,.13)[0] is None,(obj.name,x,y)
print('All 720 axes clear',flush=True)

view('01 | Paired covers','pair',[base,body,top,*assembled,seated,line,joins],(-.075,0,14.07),(1,-.46,.86),3.17)
view('02 | Lift and seals','lift',[base,body,*retained,raised,loose,line],(-.085,0,14.56),(-1,-.33,.37),3.18,1950)
view('03 | Stud pattern','fasteners',[base,body,top,*assembled,seated,line,joins],(.31,-.935,13.696),(.76,-1,.65),.74)
view('04 | Open tube sheets','open',[base,body,*retained,line],(-.105,0,13.58),(0,0,1),1.43,2280,1300)
view('05 | Cover underside','groove',[top],(.28,-1.03,13.64),(.2,-.3,-1),.675)

def meshes(g,transform=Matrix.Identity(4)):
    for o in g.objects:
        t=transform@o.matrix_basis
        if o.instance_collection:
            yield from meshes(o.instance_collection,t)
        elif o.type=='MESH':
            yield o,t
    for c in g.children:yield from meshes(c,transform)
boxes=[(o, np.array([tuple(t@Vector(v)) for v in o.bound_box])) for o,t in meshes(base)]
lowest=min(a[:,2].min() for o,a in boxes)
highest=max(a[:,2].max() for o,a in boxes)
arms=[a[:,2].max() for o,a in boxes if o.name.startswith('Crossarm')]
assert len(arms)==10 and abs(highest-deck)<1e-5
topmax=max((t@Vector(v)).z for o,t in meshes(top) for v in o.bound_box)
assert len(hardware.objects)==128 and len(seated.objects)==4
# Confirm the through holes, the two slot edges and the actual machined floor.
for x,y in all_xy:
    hits=0
    for o in low+high:
        hit=tree(o).ray_cast((x*.001,y*.001,deck+.14),-Z,.16)[0]
        if hit is not None:
            assert tapped and o in low and abs(hit.z-deck-.001*(60-blind_depth))<1.e-5
            hits+=1
    assert hits==int(tapped)
    if tapped:
        # Entire shank must pass through the cover, even between bore facets.
        for a in np.arange(32)*pi/16+pi/32:
            pt=((x+9.9*cos(a))*.001,(y+9.9*sin(a))*.001,deck+.059)
            for o in high:assert tree(o).ray_cast(pt,Z,.065)[0] is None
for o,h in zip(high,hubs):
    for sign in [-1,1]:
        for r,z in [(193,60),(197,60+depth),(201,60)]:
            p=tree(o).ray_cast(((h+sign*r)*.001,0,deck+.05),Z,.09)[0]
            assert p and abs((p.z-deck)*1000-z)<.004
# Independent of the light source, projection or camera. Use the outside
# radius of the washer and the complete hardware height as a bounding cylinder.
def hardware_check(g,zlo,zhi,radius=17):
    gap=1e6
    for o,t in meshes(g):
        bb=np.array([tuple(t@Vector(v)) for v in o.bound_box])*1000
        if bb[:,2].max()<zlo or bb[:,2].min()>zhi:continue
        # The stud holes through both flanges have already been checked.
        if o in high:continue
        data=np.empty(len(o.data.vertices)*3,dtype=np.float32)
        o.data.vertices.foreach_get('co',data)
        points=(data.reshape(-1,3)@np.array(t)[:3,:3].T+np.array(t)[:3,3])*1000
        tri=np.empty(len(o.data.loop_triangles)*3,dtype=np.int32)
        o.data.loop_triangles.foreach_get('vertices',tri)
        a=points[tri.reshape(-1,3)]
        lo=a.min(axis=1);hi=a.max(axis=1)
        sel=(hi[:,2]>=zlo)&(lo[:,2]<=zhi)
        lo,hi=lo[sel,:2],hi[sel,:2]
        for p in all_xy:
            nearest=np.maximum(np.maximum(lo-p,p-hi),0)
            gap=min(gap,np.linalg.norm(nearest,axis=1).min(initial=1e6)-radius)
    assert gap>0,gap
    return round(float(gap),2)
def clearance(o):
    a=np.array(bounds(o))*1000
    return a[0,1]-a[0,0],a[1,1]-a[1,0]
dx,dy=clearance(low[0])
toptip=max(1000*bounds(o)[2][1] for o in kit.objects)
bottomtip=min(1000*bounds(o)[2][0] for o in kit.objects)
# A plane separating the disconnected pieces holds at every lift height.
def extrema(groups,axis):
    values=[(t@Vector(v))[axis]*1000 for g in groups for o,t in meshes(g) for v in o.bound_box]
    return min(values),max(values)
left=extrema([top],0)[0]
right=extrema([line],0)[1]
assert abs(left-moving_face)<.01 and abs(right-fixed_face)<.01,(left,right)
assert len(joins.objects)==3 and len(branches.objects)==6
assert all(not o.name.startswith(('Twin tee','Top inspection')) for o,t in meshes(top))
assembled_z=extrema([top,joins,line],2)[1]
path_clearance=dict(disconnected_lateral_gap=round(left-right,2),
                    cover_to_rail_elevation=round(14550-topmax*1000,2))
# Actual flange footprint, excluding the moving gas branches in the same collection.
path_clearance['flange_to_fixed_connection']=round(min(bounds(o)[0][0] for o in high)*1000-right,2)
def clear_ray(nodes,a,b):
    origin=Vector(a)*.001
    d=Vector(b)*.001-origin
    for o in nodes:
        hit=tree(o).ray_cast(origin,d.normalized(),d.length)[0]
        assert hit is None,(o.name,hit)
gas_parts=bridges+list(branches.objects)+list(joins.objects)+list(line.objects)
for y in cross_y:
    for offset in (-7,0,7):
        route=[(0,y+offset,crown_z)]+[(-65+65*cos(t),y+offset,gas_z-65+65*sin(t)) for t in np.linspace(0,pi/2,9)]
        route.append((header_x,y+offset,gas_z))
        for a,b in zip(route,route[1:]):clear_ray(gas_parts,a,b)
clear_ray(gas_parts,(header_x,-1100,gas_z),(header_x,1100,gas_z))

checks=dict(**path_clearance,gap_between_covers=hubs[1]-hubs[0]-dx,at_module_pitch=2360-dy,
            below_hood_rail_datum=round((14.55-assembled_z*.001)*1000,2),
            stud_tip_above_crossarm=(deck-max(arms))*1000+bottomtip,
            upper_hardware=hardware_check(top,13700-.01,13580+toptip),

            tube_bore_to_rim=min(min(181-abs(abs(x*1000)-269.9),1107-abs(y*1000))-12.35 for x,y,z in pts),
            groove_to_hole=min(np.hypot(max(abs(x)-162,0),max(abs(y)-1090,0))-35-width/2-10 for x,y in stations))
if tapped:
    assert len(nuts.objects)==128
    checks.update(blind_bottom_stock=55-blind_depth,tip_to_hole_bottom=blind_depth-embed,
                  nominal_radial_clearance=(20-18)/2,
                  tool_clearance=hardware_check(top,13699.99,13900,22))
else:
    checks.update(lower_hardware=hardware_check(base,13580+bottomtip,13585))
assert min(checks.values())>0
report=dict(curved_crossovers=len(bridges),upper_tees=0,illustrated_lift_mm=1380,removable_unions=len(joins.objects),header_x_mm=header_x,header_z_mm=gas_z,studs_per_cover=len(stations),studs_per_module=len(hardware.objects),stud='M18',
    holes_drilled=4*len(stations),tube_axes_clear=len(pts),cover_size_mm=[round(dx,2),round(dy,2),60],
    face_above_sheet_mm=60,stationary_rim_mm=55,upper_assembly_shift_mm=120,
    top_mm=round(assembled_z,2),lifted_part_seated_top_mm=round(topmax*1000,2),seal_free_mm=round(free,4),groove_mm=[width,depth],
    matched_study_coordinates=compare_studs,clearance_mm={k:round(float(v),3) for k,v in checks.items()},
    scope='Nominal five-section geometry. Hardware screening uses a 34 mm envelope and projected triangle bounds. Hood rail elevation and module pitch are reference dimensions. No tool, pressure, lift or hot service qualification.')
if tapped:
    overhead=[];over_bridge=0
    for x,y in all_xy:
        hits=[tree(o).ray_cast((x*.001,y*.001,13.70),Z,1.1)[3]
              for o in bridges+list(branches.objects)]
        hits=[h for h in hits if h is not None]
        if any(tree(o).ray_cast((x*.001,y*.001,13.70),Z,1.1)[0] is not None for o in bridges):over_bridge+=1
        if hits:overhead.append((x,y,min(hits)*1000))
    report.update(blind_bores=128,through_bores=128,embed_envelope_mm=embed,blind_envelope_mm=blind_depth,
                  obstructed_vertical_axes=len(overhead),under_crossover_axes=over_bridge,
                  first_overhead_mm=round(min(q[2] for q in overhead),1),
                  sleeve_and_tool_scope='44 mm cylinder seated to 200 mm above flange. No insertion route, drive, wrench or hot thread qualification.')
print(report,flush=True)
(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
# Enlarged section of one straight run. Separate meshes keep the spring readable.
detail=group('H | Cutaway through the compressed seal')
def section(name,points,y0,y1,m,g=detail):
    return sweep(g,name,[[(x,y,z) for x,z in points] for y in (y0,y1)],m,True)
w=width/2
section('Grooved upper cover',[(-9,0),(-w,0),(-w,depth),(w,depth),(w,0),(9,0),(9,6),(-9,6)],0,9,moving)
section('Fixed seating face',[(-9,-2),(9,-2),(9,0),(-9,0)],0,9,fixed)
section('Cut jacket',jacket(depth),0,9,brass)
coil=[]
for t in np.linspace(0,2*pi*16,16*48+1):
    coil.append([((1.425+.23*cos(u))*cos(t),.25+.52*t/(2*pi)+.23*sin(u),
                  depth/2+(1.425+.23*cos(u))*sin(t)) for u in np.arange(16)*pi/8])
wire=sweep(detail,'Illustrative spring winding',coil,spring,True)
for f in wire.data.polygons:f.use_smooth=True
view('06 | C-ring section','seal',[detail],(0,0,depth*.0005),(-.21,-1,.05),.0099)
view('07 | Installed ring from below','seated',[top,seated],(.465,-1.094,13.64),(.1,-.18,-1),.19)
view('08 | Five sections','module',[base,body,top,*assembled,seated,line,joins],(0,0,(lowest+topmax)/2),(.87,-1,.24),8.55,2600,1250)
view('09 | Header disconnects','union',[body,top,*assembled,line,joins,supports],(-.42,-.86,14.34),(.65,-1,.67),1.22)
view('10 | Vertical lift clearance','end',[base,body,*retained,raised,line,supports],(-.10,0,14.67),(0,-1,0),1.91,2670)
if tapped:
    part=group('P | Cover just clearing studs')
    instance(part,'Covers 110 mm above seats',top,(0,0,.110))
    view('11 | Retained studs','retained',[base,body,hardware,part],(.307,-.967,13.739),(.69,-1,.42),.76)
    view('12 | Rim and exposed studs','rim',[base,body,hardware],(.295,-.94,13.617),(.70,-1,.62),.76)
    # Transverse cut through the straight side of one joint. The illustrative
    # axial profile distinguishes the threaded zone from the uncut rim floor.
    cut=group('Q | M18 section, thread profile schematic')
    def slab(name,x1,x2,z1,z2,m):
        return block(cut,name,x1*.001,x2*.001,0,.025,z1*.001,z2*.001,m,0)
    # x=0 stud axis, salt on the left. Section planes stop at the bore.
    section('Stationary rim with blind hole',[(-32.5,5),(25.5,5),(25.5,60),(9,60),
            (9,60-blind_depth),(-9,60-blind_depth),(-9,60),(-32.5,60)],0,25,fixed,cut)
    slab('Cover outboard',10,25.5,60,120,moving)
    section('Cover inboard',[(-32.5,60),(-16.5-w,60),(-16.5-w,60+depth),(-16.5+w,60+depth),
            (-16.5+w,60),(-10,60),(-10,120),(-32.5,120)],0,25,moving,cut)
    section('Jacket',[(-16.5+x,60+z) for x,z in jacket(depth)],0,25,brass,cut)
    section('Spring envelope',[(-16.5+1.65*cos(a),60+depth/2+1.65*sin(a)) for a in np.arange(32)*pi/16],0,25,spring,cut)
    thread=mat('Thread zone highlight','d39243')
    slab('Embedded stud',-9,9,60-embed,60,thread)
    for j in range(14):
        slab('Pitch mark',-9,9,25+2.5*j,25.48+2.5*j,steel).location.y=-.0001
    slab('Stud core',-9,9,60,147,steel)
    for sign in [-1,1]:
        slab('Washer',min(9.5*sign,17*sign),max(9.5*sign,17*sign),120,123,nickel)
        slab('Hex nut',min(9*sign,13.5*sign),max(9*sign,13.5*sign),123,139,hexsteel)
    view('13 | Blind stud section','section',[cut],(-.003,0,.076),(0,-1,0),.10,2130,1320)
win.scene=shots[10 if tapped else 0][0]
for sc in list(bpy.data.scenes):
    if sc not in [a for a,k in shots]:bpy.data.scenes.remove(sc)
bpy.data.orphans_purge(do_recursive=True)
for sc,key in ([] if build_only else shots):
    if quick:
        sc.render.resolution_percentage=42
        sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[10 if tapped else 0][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_start=.0005;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(.307,-.967,13.739) if tapped else (0,0,14.08)
        sp.region_3d.view_distance=.78 if tapped else 2.4
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=8;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/('WISTR-tapped.blend' if tapped else 'WISTR-removable.blend')),compress=True)
labels=['Covers','Paired lift','Studs','Open sheets','Groove','Seal section','Seated ring','Module','Gas connections','Lift clearance']
captions=[
'Three curved crossovers connect the covers. Each gas tap bends toward the fixed side header. Gold sleeves mark the three disconnects.',
'With the sleeves and studs removed, both covers lift together with their gas branches. The fixed header remains on the shroud side. The two seals are shown separately.',
'Each cover has 64 M18 studs. The 60 mm cover flange rests on a 55 mm fixed rim. The stud holes are 20 mm in diameter.',
'All 360 tube openings on each side are visible. The outermost bores have 0.65 mm nominal clearance to the fixed rim.',
'The underside of the cover has a continuous 6.35 mm wide groove with a 35 mm centerline radius at each corner.',
'The gold jacket opens toward the salt on the left. The 3/16-inch C-ring is shown in the 3.91 mm groove. The winding and jacket thickness are illustrative.',
'Looking up at the seal in the cover with the fixed rim hidden. The narrowest distance from groove to stud hole is 3.325 mm.',
'The complete five-section module retains its lower inspection ports and supports. The installed gallery model is unchanged.',
'The gold union separates the moving branch from the fixed green header. Two saddles locate the header against the shroud reference.',
'End view with the covers lifted 1,380 mm. The branch ends pass the fixed ferrules with 16 mm nominal clearance. The hood is omitted.']
if tapped:
    labels+=['Stud retention','Exposed rim','Tapped section']
    captions[1]='The covers lift together while 128 studs remain in the fixed rims. The upper nuts, washers and gas sleeves are removed.'
    captions[2]='Each cover has 64 M18 studs. Only the covers have 20 mm through holes. The fixed rims have blind tapped holes.'
    captions+=['The cover is 110 mm above its seat, 23 mm above the stud tips. The C-ring is hidden in this view.',
        'The upper hardware is off. No lower nut or washer is required.',
        'The amber band shows a trial 36 mm stud insertion in a 43 mm blind envelope. The fixed rim has 12 mm of stock below it. Thread marks are symbolic.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Removable upper salt manifold covers</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Removable upper salt manifold covers</h1><div><a href="WISTR-removable.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Five sections · 64 M18 studs per cover · 3/16-inch spring-energized C-rings · Use the arrow keys to change views.</p><nav>''']
if quick:
    parts[0]=parts[0].replace('href="WISTR-removable.blend"','href="../sg-removable/WISTR-removable.blend"')
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===(location.hash||"#pair")));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
page='\n'.join(parts)
if tapped:
    page=page.replace('WISTR-removable.blend','WISTR-tapped.blend').replace('sg-removable/','sg-tapped/')
    page=page.replace('Removable upper salt manifold covers','Tapped studs in the fixed rims').replace('#pair','#retained')
if not build_only:
    (out/'index.html').write_text(page)
