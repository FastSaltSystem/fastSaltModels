"""Salt connection tees for the ten-module bank. Run after build_sg_ten.py."""
import sys, json
from pathlib import Path
from math import cos, sin, sqrt, pi
import bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
out=src/('sg-salt-tees-quick' if quick else 'sg-salt-tees')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-ten/WISTR-ten-module.blend'),load_ui=False)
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


# The module ships to the face of each salt stub. All new parts are outboard.
X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
module=col('Source | five-section module')
single=col('A | Ten complete modules')
ties=col('G | Ties and tabs')
panels=col('K | Removable side panel envelopes')
salt=col('05 | Salt manifolds and connections')
info=json.loads((src/'sg-ten/checks.json').read_text())
stations=sorted(o.location.y for o in single.objects)
assert len(stations)==10 and all(abs(a-b-2.36)<1e-5 for a,b in zip(stations[1:],stations))
row=info['row_pitch_m']
assert row==6.4
z=.247
stub=1.45
axis=1.650
seat=1.94
join=.740
r,R=.1625,.1775
face=.237
H=2.11
C=X*axis+Z*z
travel=1.00
hot=mat('Hot salt supply','c75329')
cold=mat('Cold salt return','267bab')
plug_mat=mat('Removable inspection plugs','12b8b0')
plug_side=mat('Recessed nose','12646f')
steel=mat('Retaining hardware','46586c')
silver=mat('Stainless hardware','c2d2da')
gold=mat('Lifting bail','f6b540')
wall=mat('Jacket edge','839ba8')
def radial(x,radius):
    return circle(X*x+Z*z,Y,Z,radius)
def vertical(h,radius):
    return [Vector((axis+radius*cos(t+pi/N),radius*sin(t+pi/N),h)) for t in angles]
def blank(c,n,profile,fn,m):
    return loft(c,n,[fn(t,a) for t,a in profile],m,True)
def tee_shape(g):
    obj=blank(g,'Hot | lower access tee',[(stub,R),(1.838,R),(1.86,.196),
        (1.876,.227),(1.884,face),(seat-.004,face),(seat,face-.004)],radial,hot)
    combine(obj,blank(nav,'Riser',[(z+.001,R),(join,R)],vertical,hot),'UNION',1)
    combine(obj,blank(nav,'Horizontal bore',[(stub-.02,r),(seat+.02,r)],radial,bore),'DIFFERENCE',2)
    combine(obj,blank(nav,'Vertical bore',[(z-.001,r),(join+.02,r)],vertical,bore),'DIFFERENCE',3)
    obj.data.materials.append(bore)
    obj.data.materials.append(rim)
    for f in obj.data.polygons:
        p=f.center-C
        a=Vector((0,p.y,p.z));b=Vector((p.x,p.y,0))
        if (a.length<r+.0003 and f.normal.dot(a)<-.001) or (p.z>0 and b.length<r+.0003 and f.normal.dot(b)<-.001):
            f.material_index=1
        if f.center.x>seat-.00401 or f.center.x<stub+.0001 or f.center.z>join-.0001:f.material_index=2
        f.use_smooth=max(abs(f.normal.x),abs(f.normal.z))<.99999
    bm=bmesh.new();bm.from_mesh(obj.data)
    for e in bm.edges:e.smooth=e.calc_face_angle()<.42
    bm.to_mesh(obj.data);bm.free()
    return obj

def pin(c,name,x1,x2,y,h,radius,material,n=32):
    loops=[[(x,y+radius*cos(2*pi*j/n),h+radius*sin(2*pi*j/n)) for j in range(n)] for x in [x1,x2]]
    fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    fs+=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    o=geom(c,name,loops[0]+loops[1],fs,material)
    for f in list(o.data.polygons)[2:]:f.use_smooth=n>6
    return o
def drill_bolt_circle(obj,lo,hi,openings):
    # A single Boolean tool with twelve disjoint cylinders.
    pts=[];fs=[]
    for j in range(12):
        t=2*pi*(j+.5)/12
        y,h=.204*cos(t),z+.204*sin(t)
        offset=len(pts)
        n=32
        pts.extend((x,y+.012*cos(2*pi*k/n),h+.012*sin(2*pi*k/n))
                   for x in (lo,hi) for k in range(n))
        fs.extend([tuple(range(offset+n-1,offset-1,-1)),tuple(range(offset+n,offset+2*n))])
        for k in range(n):
            a=offset+k;b=offset+(k+1)%n
            fs.append((a,b,b+n,a+n))
    combine(obj,geom(nav,'Bores',pts,fs,bore),'DIFFERENCE',openings)

def hardware(g):
    for j in range(12):
        t=2*pi*(j+.5)/12
        y,h=.204*cos(t),z+.204*sin(t)
        pin(g,'Bolt shank',1.895,1.99,y,h,.010,silver)
        pin(g,'Washer',1.99,1.994,y,h,.020,steel)
        pin(g,'Hex head',1.994,2.013,y,h,.016,silver,6)
def closure(g):
    nose=axis+r+.005
    obj=blank(g,'Closure | recessed plug',[(nose,.151),(nose+.008,.160),
        (seat,.160),(seat,face-.005),(seat+.005,face),(1.982,face),(1.990,face-.008)],radial,plug_mat)
    verify_fitting(obj,1)
    obj.data.materials.append(plug_side)
    for f in obj.data.polygons:
        j=f.index//N
        f.use_smooth=j in (0,1,3,4,5)
        if j in (0,1) or f.index==len(obj.data.polygons)-2:f.material_index=1
    for s in (-1,1):
        pin(g,'Grip base',1.990,2.002,s*.076,z,.029,steel)
        block(g,'Grip end',2.002,2.060,s*.076-.012,s*.076+.012,z-.014,z+.014,gold,.004)
    block(g,'Grip',2.060,2.084,-.088,.088,z-.014,z+.014,gold,.006)
    return obj
def place(g,label,src,s,y,x=0):
    ob=instance(g,label,src,(x,y,0))
    if s<0:ob.rotation_euler.z=pi
    return ob

fixed=group('T1 | Hot tee')
tee=tee_shape(fixed)
drill_bolt_circle(tee,1.89,1.945,3)
other=group('T2 | Return tee')
ret=clone(other,tee,name='Cold | lower access tee')
ret.material_slots[0].link='OBJECT';ret.material_slots[0].material=cold
lid=group('T3 | Plug with recessed nose')
plug=closure(lid)
drill_bolt_circle(plug,1.934,2.0,13)
bolts=group('T4 | Plug fasteners')
hardware(bolts)
installed=group('T5 | Seated plug and hardware')
installed.children.link(lid);installed.children.link(bolts)
print('Tee and closure built',flush=True)

# Repeat the stepped header schedule at the new module stations. Cope the
# risers to the header OD and open the lower wall at every connection.
sizes=[.500,.450,.400,.325,.225]
end=11.65
def line(g,label,lo,hi,ys,m):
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
        loft(g,'Riser %02d'%(j+1),[circle(Vector((axis,y,join)),X,Y,R),coping(R),coping(r),
            circle(Vector((axis,y,join)),X,Y,r)],m)
        loft(g,'Riser band',[circle(Vector((axis,y,join+l)),X,Y,u)
             for l,u in [(-.022,.184),(.022,.184),(.022,R),(-.022,R)]],steel)
    verify_fitting(obj,2+len(ys))
    return obj

drops=group('V1 | Twenty lower connection tees')
covers=group('V2 | Twenty removable plugs')
pipes=group('V3 | Stepped salt lines and risers')
lines=[]
for s,name,fit,m in [(1,'Hot',fixed,hot),(-1,'Cold',other,cold)]:
    branch=group(name+' | Ten branches')
    line_obj=line(branch,name+' | Open stepped header',-end,end,stations,m)
    lines.append(line_obj)
    # Blind end beyond station 10. The large end is open for the external tie-in.
    blank(branch,name+" | Header end",[(end,.250),(end+.025,.250)],
          lambda y,a:circle(Vector((axis,y,H)),Z,X,a),m)
    ob=instance(pipes,name+' salt header',branch,(0,0,0))
    ob.scale.x=s
    for j,y in enumerate(stations,1):
        place(drops,name+' %02d | Access tee'%j,fit,s,y)
        place(covers,name+' %02d | Inspection plug'%j,installed,s,y)
short=group('V4 | Centered module and drops')
short.children.link(module)
seated=group('V5 | Seated pair')
for s,name,fit,m in [(1,'Supply',fixed,hot),(-1,'Return',other,cold)]:
    run=group(name+' | Header sample')
    line(run,name+' | Header cut',-1.15,1.15,[0],m)
    place(short,name+' | One bay',run,s,0)
    place(short,name+' | Tee',fit,s,0)
    place(seated,name+' | Cover',installed,s,0)
withdrawn=group('V6 | Hot plug removed')
place(withdrawn,'Cold | Closed',installed,-1,0)
place(withdrawn,'Hot | Lift clear',lid,1,0,.445)
print('Open headers and drops built',flush=True)

# Cut through the bore of the supply tee. Expose the real tube mouths
# behind it without sectioning the permanently assembled module.
def section(g,o,plane=-.001):
    cp=clone(g,o,name='Section | '+o.name)
    cutter=block(nav,'Section tool',.96,3.6,-1.60,plane,-.6,3.1,cutmetal,0)
    nav.objects.link(cp)
    mod=cp.modifiers.new('Slice','BOOLEAN')
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    win.view_layer.update()
    cp.data=bpy.data.meshes.new_from_object(cp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    cp.modifiers.clear();nav.objects.unlink(cp)
    bpy.data.objects.remove(cutter,do_unlink=True)
    cp.data.materials.append(plug_side if o==plug else cutmetal)
    for f in cp.data.polygons:
        if abs(f.center.y-plane)<.00001 and f.normal.y<-.999:
            f.material_index=len(cp.data.materials)-1
            f.use_smooth=False
    return cp
cutbank=group('W1 | Through the salt port')
section(cutbank,tee)
for o in salt.objects:
    if o.name.startswith("Steam"):section(cutbank,o)
for o in col('01 | Drilled fields').objects:
    if bounds(o)[0][0]>1 and bounds(o)[1][0]>.18:cutbank.objects.link(o)
front=group('W2 | Section through plug')
section(front,plug)
for o in lid.objects:
    if o!=plug:front.objects.link(o)
for o in bolts.objects:
    if bounds(o)[1][0]>0:front.objects.link(o)
open_cut=group('W3 | Plug pulled clear')
instance(open_cut,'Withdrawn plug',lid,(.335,0,0))
# Show the drilled face in place, with the forward skin of the chamber cut.
for o in col('01 | Drilled fields').objects:
    if bounds(o)[0][0]>1 and abs(sum(bounds(o)[1]))<.02:section(cutbank,o)
print('Section built',flush=True)

# Open one cassette in the assembled row. Show the center pair of panels
# and opposite generator to make the service aisle apparent.
base=group('X1 | Assembly without salt covers')
for g in [single,ties,drops,pipes]:base.children.link(g)
assembled=group('X2 | Generator with headers and covers')
assembled.children.link(base);assembled.children.link(covers)
idx=4
sy=stations[idx]
opened=group('X3 | Generator with panel and plug removed')
opened.children.link(base)
for o in panels.objects:
    if o.name.startswith('Lower panel') and abs(sum(bounds(o)[1])*.5-sy)<.05 and bounds(o)[0][0]>0:continue
    opened.objects.link(o)
for o in covers.objects:
    if not o.name.startswith('Hot 05'):opened.objects.link(o)
place(opened,'Hot 05 | Plug in aisle',lid,1,sy,travel)
both=group('X5 | Two rows with header connections')
instance(both,'Supply and return A',assembled,(0,0,0))
instance(both,'Supply and return B',assembled,(row,0,0))
both.children.link(col('J | Three braced bays across A and B'))
# Top-down service slice. Trim away overhead geometry, retaining true spacing.
walk=group('X6 | Open panel plan')
for x,s in [(0,1),(row,-1)]:
    for i in [-1,0,1]:
        y=i*2.36
        place(walk,'Access tee',fixed if s==1 else other,s,y,x)
        if s==1 and i==0:place(walk,'Pulled plug',lid,1,0,travel)
        else:
            place(walk,'Closed',installed,s,y,x)
            block(walk,'Panel',*sorted((x+s*2.20,x+s*2.60)),y-1.173,y+1.173,-.78,.68,wall,.012)
        for o in salt.objects:
            if (bounds(o)[0][0]>0)==(s==1):clone(walk,o,(x,y,0))
        block(walk,'Tube sheet envelope',*sorted((x+s*1.1,x+s*1.13)),y-1.107,y+1.107,.058,.436,steel,.003)
view('01 | Lower salt tee • seated','tee',[short,seated],(1.59,0,.39),(.79,-1,.37),1.75,1540,2210)
view('02 | Plug removed','removed',[short,withdrawn],(1.83,0,.30),(.60,-1,.39),1.94,1540,2220)
view('03 | Plug and tee section','section',[cutbank,front],(1.61,0,.375),(.24,-1,.105),1.39,1570,2230)
view('04 | Open bore to the tube sheet','cut',[cutbank,open_cut],(1.78,0,.35),(.43,-1,.235),1.88,1470,2260)
view('05 | Both sides of one module','module',[short,seated],(0,0,.97),(.395,-1,.37),6.51,1640,2300)
view('06 | Ten hot and ten cold connections','bank',[assembled],(0,0,6.71),(.93,-.46,.34),27.4,1750,2320)
view('07 | Lower header detail','line',[assembled],(1.25,-2.36,.91),(1,-.42,.23),9.46,1320,2420)
view('08 | Access from the aisle','service',[opened],(1.8,sy,.62),(1,-.39,.205),4.36,1700,2050)
view('09 | Panel clearance in plan','plan',[walk],(row/2,0,0),(0,0,1),5.17,1670,2160)
view('10 | Two braced rows','rows',[both],(row/2,0,6.72),(.235,-1,.42),26.6,2080,2170)
# Look from the aisle along the tee axis with just the hot plug omitted.
cold_lid=group('X7 | Only return closed')
place(cold_lid,'Return lid',installed,-1,0)
view('11 | Through the inspection port','sight',[short,cold_lid],(axis,0,z),(1,0,0),.792,1710,2030)

# Check real meshes with cast rays, including the untouched shell opening.
assert len(drops.objects)==len(covers.objects)==20
assert len(assembled.children)==2
assert len([o for o in opened.objects if o.name.startswith('Lower panel')])==19
for s in (-1,1):
    branch=[o for o in salt.objects if (bounds(o)[0][0]>0)==(s>0)]
    assert len(branch)==2
    stub_obj=next(o for o in branch if 'stub' in o.name)
    assert abs(max(abs(x) for x in bounds(stub_obj)[0])-stub)<1e-5
    for q in angles[::3]:
        off=(Y*cos(q)+Z*sin(q))*(r-.0008)
        a=X*seat+Z*z+off
        assert tree(tee).ray_cast(a,-X,seat-stub+.001)[0] is None
        for o in branch:
            assert tree(o).ray_cast(s*X*seat+Z*z+off,-s*X,seat-1.131)[0] is None
        assert tree(plug).ray_cast(a-X*.15,X,.20)[0] is not None
for obj in lines:
    for y in stations:
        for q in angles[::4]:
            d=(X*cos(q)+Y*sin(q))*(r-.0008)
            assert tree(tee).ray_cast(C+d,Z,join-z+.01)[0] is None
            assert tree(obj).ray_cast(C+d+Y*y,Z,H-z)[0] is None
# The shoulder and the flange have intentional face contact at the seated
# location. Sample outward strokes from 1 mm until the nose is clear.
for mm in [1,25,50,75,100,125,150,445,1000]:
    mesh=BVHTree.FromPolygons([v.co+X*(mm*.001) for v in plug.data.vertices],
                             [p.vertices[:] for p in plug.data.polygons])
    assert not tree(tee).overlap(mesh),mm
# The moving assembly is confined to this prism from its seat to the aisle.
def limits(g,k):
    return min(bounds(o)[k][0] for o in g.objects),max(bounds(o)[k][1] for o in g.objects)
start,grip=limits(lid,0)
lower=next(o for o in panels.objects if o.name.startswith('Lower panel')
           and abs(sum(bounds(o)[1])*.5-sy)<.05 and bounds(o)[0][0]>0)
inside,outside=bounds(lower)[0]
slot=bounds(lower)[1][1]-sy
checks={
    'tee_to_stub_joint_from_vertical_leg':axis-R-stub,
    'plug_nose_outside_vertical_bore':start-axis-r,
    'grip_to_fitted_panel':inside-grip,
    'largest_header_to_fitted_panel':inside-axis-sizes[0]-.025,
    'largest_header_to_shoulder':2.78-H-sizes[0]-.025,
    'side_space_in_open_panel':slot-limits(lid,1)[1],
    'withdrawn_nose_beyond_panel':start+travel-outside,
    'withdrawn_grip_to_opposite_panel':row-outside-grip-travel,
}
assert min(checks.values())>0,checks
report=dict(tees=20,removable_salt_plugs=20,branches_per_side=len(stations),
            bore_mm=2*r*1000,riser_center_from_bank_m=axis,
            selected_clearances_mm={k:round(v*1000,2) for k,v in checks.items()},
            plug_withdrawal_m=travel,sample_axial_rays=32,sample_vertical_rays_per_connection=24,
            scope='Static clearance study only. No load, thermal, sealing or probe reach assessment.')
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
        sp.region_3d.view_location=(1.59,0,.39);sp.region_3d.view_distance=2.8
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-salt-tees.blend'),compress=True)
labels=['Installed','Plug withdrawn','Seated section','Open section','One module','Ten modules','Header detail','Panel removed','Aisle plan','Paired rows','Through the port']
captions=[
'The orange tee connects the original green salt manifold to the supply header above. The turquoise inspection plug faces the aisle.',
'With the fasteners removed the plug pulls straight out along the branch axis. The common header stays connected.',
'The dark teal plug nose stops 5 mm outside the vertical bore. Gold marks the cut walls of the tee, the branch and the manifold.',
'With the plug withdrawn, the 325 mm straight passage opens directly onto the drilled salt tube sheet. Only the central part of the sheet is in direct view.',
'The supply and return tees are on opposite sides. Both stepped headers are truncated for this one-module view.',
'The ten modules have ten supply ports on this face and ten return ports on the opposite face. Side panels are hidden.',
'The stepped supply header follows the 2.36 m module pitch. There is one horizontal port per drop.',
'Module 05 with one side panel and the fasteners removed. The plug is shown 1 m out from its seat.',
'Plan at the inspection level. The left panel is removed. The handle has 716 mm to the opposite panel in this position. Upper piping is hidden.',
'Both ten-module rows with the existing structural ties and the new supply and return headers. Insulation panels are hidden.',
'Looking straight through the open supply tee. The visible tube mouths are a subset of the 360 on this side of one module. Tool reach remains to be checked.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Lower salt inspection tees</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Lower salt inspection tees</h1><div><a href="WISTR-salt-tees.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Orange supply · Blue return · Turquoise plugs · Use the arrow keys to change views.</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===(location.hash||"#tee")));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
