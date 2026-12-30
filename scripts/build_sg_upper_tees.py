"""Upper tee crossovers for the ten-module bank. Run after build_sg_salt_tees.py."""
import sys, json
import numpy as np
from pathlib import Path
from math import cos, sin, sqrt, pi
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
out=src/('sg-upper-tees-quick' if quick else 'sg-upper-tees')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-salt-tees/WISTR-salt-tees.blend'),load_ui=False)
win=bpy.context.window
def col(name):
    return bpy.data.collections[name]
def group(n):
    return bpy.data.collections.new(n)
def clone(c,o,delta=(0,0,0),name=None):
    a=o.copy();c.objects.link(a)
    if name:a.name=name
    a.location+=Vector(delta)
    return a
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
    cam.location=Vector(point)+eye*145
    if eye.z!=1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.clip_end=500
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
rim=mat('Machined ends','d4dee0')
bore=mat('Open passage','293d50')
cutmetal=mat('Cut steel','e69f46')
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
N=64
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
    mod=obj.modifiers.new('Service port','BOOLEAN')
    mod.operation=op;mod.solver='EXACT';mod.object=tool
    win.view_layer.update()
    data=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear();obj.data=data
    nav.objects.unlink(obj)
    bpy.data.objects.remove(tool,do_unlink=True)
    obj.data.update()
    # Coalesce coincident vertices left by the intersecting saddle facets.
    bm=bmesh.new();bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=3e-7)
    bm.to_mesh(obj.data);bm.free();obj.data.update()
    verify_fitting(obj,openings)

X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
bank=col('X2 | Generator with headers and covers')
pair=col('X5 | Two rows with header connections')
module=col('Source | five-section module')
top=col('06 | Three crossovers and gas line')
old=sorted([o for o in top.objects if o.name.startswith('Crossover')],key=lambda o:o.location.y)
stations=[o.location.y for o in old]
taps=sorted([o for o in top.objects if ' | tap ' in o.name],key=lambda o:o.location.y)
run=next(o for o in top.objects if 'common tube' in o.name)
shells=sorted([o for o in top.objects if 'Upper half' in o.name],key=lambda o:o.bound_box[0][0])
assert len(old)==len(taps)==3 and len(shells)==2
assert all(abs(t.location.y-y)<1e-5 for t,y in zip(taps,stations))
for o in old:top.objects.unlink(o)
copper=old[0].active_material
turquoise=mat('Upper | plug','18b6ae')
nose_mat=mat('Upper | spigot','086878')
metal=mat('Upper | hex heads','c3d3dc')
dark=mat('Upper | washers','405c71')
grip=mat('Upper | pull grip','ffb934')
deck=13.580
crown=14.006
hub=.2699
R=.107
r=.100
seat=.189
nose=.104
flange=.155
stroke=.240
# All booleans are evaluated relative to the crossover axis.
fixed=group('Upper | twin tee casting')
caps=group('Upper | recessed plug and grip')
bolts=group('Upper | illustrated fasteners')
closed=group('Upper | seated plug')
closed.children.link(caps);closed.children.link(bolts)
def tube(g,label,loops,m):
    return loft(g,label,loops,m,True)
def vertical(x,z,radius,cope=False):
    return [Vector((x+radius*cos(a),radius*sin(a),
                    deck-crown+sqrt(.189**2-(radius*cos(a))**2) if cope else z))
            for a in angles]
def across(x,radius):
    return [Vector((x,radius*cos(a+pi/N),radius*sin(a+pi/N))) for a in angles]
def axial(x,z1,z2,radius):
    return [vertical(x,z,radius) for z in (z1,z2)]
def holes(o,x,lo,hi,n):
    pts=[];faces=[]
    for j in range(8):
        t=(j+.5)*pi/4
        u=x+.132*cos(t);v=.132*sin(t)
        a=len(pts);k=24
        pts.extend((u+.008*cos(q*pi/12),v+.008*sin(q*pi/12),z)
                   for z in [lo,hi] for q in range(k))
        faces.extend([tuple(range(a+k-1,a-1,-1)),tuple(range(a+k,a+2*k))])
        for j in range(k):
            i=a+j;h=a+(j+1)%k
            faces.append((i,h,h+k,i+k))
    combine(o,geom(nav,'Bolt circle',pts,faces,bore),'DIFFERENCE',n)
bridge=tube(fixed,'Crossover | two upper tees',[across(x,R) for x in (-hub,hub)],copper)
for x in (-hub,hub):
    loops=[vertical(x,0,R,True)]
    loops.extend(vertical(x,z,radius) for z,radius in
                 [(.128,R),(.143,.115),(.152,.149),(.158,flange),(seat-.003,flange),(seat,flange-.003)])
    combine(bridge,tube(nav,'Upright',loops,copper),'UNION',1)
# Two full bores, one cross passage, one crown takeoff.
for i,x in enumerate((-hub,hub)):
    combine(bridge,tube(nav,'Vertical passage',axial(x,-.34,.212,r),bore),'DIFFERENCE',2+i)
combine(bridge,tube(nav,'Branch',[across(x,r) for x in (-hub,hub)],bore),'DIFFERENCE',4)
combine(bridge,tube(nav,'Gas opening',axial(0,.080,.135,.0095),bore),'DIFFERENCE',5)
for x in (-hub,hub):holes(bridge,x,.162,.200,5)
bridge.data.materials.append(bore);bridge.data.materials.append(rim)
for f in bridge.data.polygons:
    x,y,z=f.center
    a=Vector((abs(x)-hub,y,0));a.x*=1 if x>=0 else -1
    b=Vector((0,y,z))
    if (a.length<r+.0001 and f.normal.dot(a)<-.00001) or (abs(x)<hub and b.length<r+.0001 and f.normal.dot(b)<-.00001):
        f.material_index=1
    if abs(z-seat)<.0001:f.material_index=2
    f.use_smooth=abs(f.normal.z)<.999
bm=bmesh.new();bm.from_mesh(bridge.data)
for e in bm.edges:e.smooth=e.calc_face_angle()<.41
bm.to_mesh(bridge.data);bm.free()
plug=tube(caps,'Plug | recessed nose and shoulder',
          [vertical(0,z,v) for z,v in [(nose,.093),(nose+.005,.098),(seat,.098),
           (seat,.152),(seat+.003,flange),(.217,flange),(.221,.151)]],turquoise)
holes(plug,0,seat-.005,.229,9)
plug.data.materials.append(nose_mat)
for f in plug.data.polygons:
    if f.center.z<seat-.0002:f.material_index=1
    f.use_smooth=abs(f.normal.z)<.1
def pin(g,label,x,y,z,h,radius,m,n=32):
    points=[(x+radius*cos(2*pi*j/n),y+radius*sin(2*pi*j/n),v) for v in (z,z+h) for j in range(n)]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))
    o=geom(g,label,points,faces,m)
    for f in list(o.data.polygons)[2:]:f.use_smooth=n>6
for i in range(8):
    x=.132*cos((i+.5)*pi/4);y=.132*sin((i+.5)*pi/4)
    pin(bolts,'Shank',x,y,.165,.056,.0065,metal)
    pin(bolts,'Washer',x,y,.221,.003,.014,dark)
    pin(bolts,'Cap screw',x,y,.224,.014,.0115,metal,6)
for i in (-1,1):
    x=i*.056
    pin(caps,'Grip seat',x,0,.221,.007,.020,dark)
    block(caps,'Grip side',x-.009,x+.009,-.010,.010,.228,.272,grip,.002)
block(caps,'Grip',-.065,.065,-.010,.010,.272,.290,grip,.004)
print('Built twin tee body and removable plug',flush=True)

# Replace only the three curved crossovers in the shared source collection.
# Every full generator view inherits these instances and the original taps.
for j,y in enumerate(stations,1):
    instance(top,'Twin tee %02d'%j,fixed,(0,y,crown))
    for s in (-1,1):
        instance(top,'Top inspection plug %02d %s'%(j,'L' if s<0 else 'R'),closed,(s*hub,y,crown))
def show(g,src,xyz=(0,0,0)):
    return instance(g,src.name,src,xyz)
one=group('Detail | central bridge and gas takeoff')
show(one,fixed,(0,0,crown))
# In closeups, clip the outer spans at the adjacent section joints.
def crop(g,o,lo,hi):
    a=clone(g,o)
    bm=bmesh.new();bm.from_mesh(o.data)
    bm.transform(o.matrix_basis)
    for y,n in [(lo,-1),(hi,1)]:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=(0,y,0),plane_no=(0,n,0),clear_outer=True,dist=1e-6)
    a.matrix_world=Matrix.Identity(4)
    a.data=bpy.data.meshes.new(o.name+' cut')
    for m in o.data.materials:a.data.materials.append(m)
    bm.to_mesh(a.data);bm.free();a.data.update()
    return a
one.objects.link(taps[1])
for ob in shells:crop(one,ob,-.6642,.6642)
crop(one,run,-.17,.36)
for o in col('01 | Drilled fields').objects:
    if bounds(o)[2][0]>13 and abs(o.location.y)<.65:one.objects.link(o)

def lids(g,a,b):
    for x,dz in [(-hub,a),(hub,b)]:
        if dz is not None:show(g,caps if dz else closed,(x,0,crown+dz))
seated=group('Detail | both seated')
lift=group('Detail | lifted')
single=group('Detail | one open')
lids(seated,0,0);lids(lift,0,stroke);lids(single,0,None)
# Cross-section copies. Keep the original solids in the assembly.
def cut_copy(g,o,plane):
    obj=clone(g,o,name='Section | '+o.name)
    xyz=bounds(obj)
    lo,hi=[v-.05 for v,w in xyz],[w+.05 for v,w in xyz]
    if xyz[1][1]<=plane:
        bpy.data.objects.remove(obj,do_unlink=True)
        return
    if xyz[1][0]>=plane:return obj
    cutter=block(nav,'Section tool',lo[0],hi[0],lo[1],plane,lo[2],hi[2],cutmetal,0)
    nav.objects.link(obj)
    mod=obj.modifiers.new('Section','BOOLEAN')
    mod.operation='DIFFERENCE';mod.object=cutter;mod.solver='EXACT'
    win.view_layer.update()
    obj.data=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    obj.modifiers.clear();nav.objects.unlink(obj)
    bpy.data.objects.remove(cutter,do_unlink=True)
    obj.data.materials.append(nose_mat if o==plug else cutmetal)
    for f in obj.data.polygons:
        if abs((obj.matrix_basis@f.center).y-plane)<.00001 and f.normal.y<-.999:
            f.material_index=len(obj.data.materials)-1;f.use_smooth=False
    return obj

cutbody=group('Cut | Both tees')
cutplug=group('Cut | Seated plug')
cutbodyobj=cut_copy(cutbody,bridge,-.0007)
for ob in [*caps.objects,*bolts.objects]:cut_copy(cutplug,ob,-.0007)
sliced=group('Detail | flow section and clear upper port')
show(sliced,cutbody,(0,0,crown))
show(sliced,cutplug,(-hub,0,crown))
show(sliced,caps,(hub,0,crown+stroke))
for ob in [*shells,run,taps[1]]:cut_copy(sliced,ob,-.0007)
# Shorten the common gas line behind the cutaway.
for ob in list(sliced.objects):
    if ob.type=='MESH' and 'common tube' in ob.name:
        crop(sliced,ob,-.01,.36)
        sliced.objects.unlink(ob)
for o in col('01 | Drilled fields').objects:
    if bounds(o)[2][0]>13:cut_copy(sliced,o,-.0007)
for ob in col('11 | Salt end caps').objects:
    if bounds(ob)[2][0]>13 and bounds(ob)[1][0]>0:sliced.objects.link(ob)

# All three tees left in place with plugs removed for an overhead sightline.
unplugged=group('Detail | view down six ports')
for o in top.objects:
    if not o.name.startswith('Top inspection plug'):unplugged.objects.link(o)
for c in module.children:
    if c!=top:unplugged.children.link(c)
# Geometry of the previous hood near the bank. A reference rim only.
rimstudy=group('Detail | original hood seating elevation')
for s in [-1,1]:
    block(rimstudy,'Hood rail',s*.772-.020,s*.772+.020,-1.107,1.107,14.55,14.59,dark,.003)
    block(rimstudy,'Air shroud',s*.775-.017,s*.775+.017,-1.107,1.107,12.37,14.55,metal,.004)

view('01 | Upper crossover and tap','pair',[one,seated],(0,0,13.997),(.325,-1,.49),1.52,1550,2230)
view('02 | Right plug withdrawn','lift',[one,lift],(0,0,14.066),(.29,-1,.54),1.61,1640,2170)
view('03 | Vertical section and open branch','cut',[sliced],(0,0,14.046),(.085,-1,.10),1.38,1600,2060)
view('04 | Looking into the right tee','open',[one,single],(.15,0,14.117),(.04,-.11,1),.957,1700,2050)
view('05 | Three crossovers per module','module',[module],(0,0,13.796),(1,-.39,1.37),2.98,1580,2170)
view('06 | Through all six ports','overhead',[unplugged],(0,0,13.887),(0,.00001,1),2.46,1300,2300)
# Orient the top view with the long axis horizontal.
shots[-1][0].camera.location=(0,0,150)
shots[-1][0].camera.rotation_euler=(0,0,pi/2)
view('07 | Hood rail reference','hood',[module,rimstudy],(0,-.13,14.024),(.15,-1,.18),2.54,1310,2130)
view('08 | Adjacent modules','repeat',[bank],(0,-.10,13.822),(1,-.34,.65),5.58,1280,2440)
view('09 | Complete generator','bank',[bank],(0,0,6.73),(.95,-.46,.37),27.6,1800,2390)
view('10 | Two braced generators','rows',[pair],(3.2,0,6.73),(.24,-1,.46),26.4,1980,2110)

# Check actual mesh passages in the repeated unit, in metres.
def clear(o,p,v,len_m):
    assert tree(o).ray_cast(p,v,len_m)[0] is None,(o.name,tuple(p))
for a in angles[::2]:
    clear(bridge,-hub*X+(Y*cos(a)+Z*sin(a))*.099,X,hub*2)
    for x in [-hub,hub]:
        p=x*X+(X*cos(a)+Y*sin(a))*.099
        clear(bridge,p+Z*.20,-Z,.59)
        for y in stations:
            for shell in shells:clear(shell,p+Y*y+Z*(crown+.2),-Z,.60)
        assert tree(plug).ray_cast((X*cos(a)+Y*sin(a))*.09,Z,.24)[0] is not None
for y,stem in zip(stations,taps):
    for dx in (0,-.007,.007):
        clear(bridge,X*dx,Z,.20)
        for o in [stem,run]:clear(o,Y*y+X*dx+Z*crown,Z,.367)
clear(run,Z*14.373-Y*1.100,Y,2.2)
def moved(o,p):
    return BVHTree.FromPolygons([o.matrix_basis@v.co+p for v in o.data.vertices],[q.vertices[:] for q in o.data.polygons])
# Check the initial withdrawal from the flange and travel past the full gas line.
for x in (-hub,hub):
    for mm in (1,20,40,60,80,100,145,185,215,240):
        shift=X*x+Z*(mm/1000)
        assert not tree(bridge).overlap(moved(plug,shift))
        for o in caps.objects:
            lifted=moved(o,shift+Z*crown)
            for gas in [run,taps[1]]:assert not tree(gas).overlap(lifted)
def visit(c):
    for o in c.objects:
        yield o
        if o.instance_collection:yield from visit(o.instance_collection)
    for part in c.children:yield from visit(part)
def count(prefix):
    return sum(o.name.startswith(prefix) for o in bank_nodes)
bank_nodes=list(visit(bank))
assert count('Crossover | two upper tees')==30 and count('Plug | recessed nose')==60
assert count('L-101AG | tap')==30 and count('Crossover ')==30
assert len(col('V2 | Twenty removable plugs').objects)==20
# Count projected salt tube mouths entirely within the three access bores per side.
pts=[]
for bay in col('08 | Five tube sections').objects:
    for o in bay.instance_collection.objects:
        if 'Salt ' not in o.name:continue
        v=np.empty(len(o.data.vertices)*3,dtype=np.float32)
        o.data.vertices.foreach_get('co',v)
        centers=v.reshape(2,-1,48,3)[1].astype(float).mean(axis=1)
        pts.append(tuple((bay.matrix_basis@o.matrix_basis)@Vector(centers[centers[:,2].argmax()])))
assert len(pts)==720
visible=[]
for side in [-1,1]:
    half=[(x,y) for x,y,h in pts if x*side>0]
    assert len(half)==360
    visible.append(sum(min((x-side*hub)**2+(y-st)**2 for st in stations)<=(r-.010)**2 for x,y in half))
assert visible==[48,48]
highest=crown+max(bounds(o)[2][1] for o in caps.objects)
span=max(abs(q) for q in bounds(plug)[0])
dist=hub-span-max(abs(q) for q in bounds(run)[0])
checks={'seat_to_vertical_nose':seat-nose,'nose_above_horizontal_bore':nose-r,
        'plug_edge_to_gas_line_in_plan':dist,
        'withdrawn_nose_above_seat':stroke+nose-seat,
        'seated_handle_below_hood_rail_base':14.55-highest,
        'seated_handle_below_gas_line_top':bounds(run)[2][1]-highest,
        'lifted_handle_below_hood_rail_base':14.55-highest-stroke}
assert min(checks.values())>0
report=dict(per_generator=dict(crossovers=30,upper_plugs=60,gas_taps=30,lower_salt_plugs=20),
    nominal_access_diameter_mm=200,withdrawal_mm=round(stroke*1000),
    clearance_mm={k:round(d*1000,2) for k,d in checks.items()},
    full_mouth_projections_per_side=visible,
    scope='Nominal geometry, repeated unit. Hood rail is a height reference only. No thermal, pressure, lifting or tool qualification.')
(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
win.scene=shots[0][0]
for sc in list(bpy.data.scenes):
    if sc not in [a for a,k in shots]:bpy.data.scenes.remove(sc)
bpy.data.orphans_purge(do_recursive=True)
for sc,key in shots:
    if quick:
        sc.render.resolution_percentage=32
        sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[0][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,0,14.08);sp.region_3d.view_distance=2.4
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-upper-tees.blend'),compress=True)
labels=['Twin tees','Plug lifted','Section','Open port','One module','Sightlines','Hood rails','Adjacent modules','Generator','Braced rows']
captions=[
'The two orange tees replace the elbows. A central gold tap rises from the horizontal branch to the existing green gas line. Nearby spans are cut away.',
'The right plug is 240 mm above its seat with the screws removed. The left plug remains seated.',
'The section shows the salt passage, the gas takeoff and the two tube sheets. The left plug nose stops 4 mm above the horizontal bore.',
'Looking into the right-hand inspection port. The opening is 200 mm across.',
'Three bridges, six removable plugs and three gas taps per five-section module.',
'All six closures hidden. Each 200 mm opening has a direct view of 16 complete tube mouths. This view does not indicate tool reach.',
'The side rails show the earlier hood seating elevation. The hood is omitted to expose the plugs.',
'The repeated modules retain separate gas line segments. The connections between modules are outside this study.',
'Ten modules with 60 top plugs and 20 lower salt inspection plugs. Side panels are hidden.',
'Two generators retain the three cross-frames between rows.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Upper salt crossover tees</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Upper salt crossover tees</h1><div><a href="WISTR-upper-tees.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Orange crossovers · Turquoise plugs · Green gas collection · Use the arrow keys to change views.</p><nav>''']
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
(out/'index.html').write_text('\n'.join(parts))
