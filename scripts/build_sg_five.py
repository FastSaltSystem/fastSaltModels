"""Build the five-section counterflow module from the repeating bundle, in metres."""
import bpy, bmesh, sys, json, math
from pathlib import Path
from math import pi, sin, cos, sqrt
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
src=root/'outputs'
out=src/'sg-five'
out.mkdir(exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sg_components import build_module_parts
from sg_dimensions import STOCK_LENGTH, SECTION_PITCH
bpy.ops.wm.read_factory_settings(use_empty=True)
build_module_parts(root)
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
def slab(c,n,s,x,X,y,Y,z,Z,m,b=0):
    return block(c,n,*sorted((s*x,s*X)),y,Y,z,Z,m,b)
def clipped(c,o,lo,hi,vertical=False):
    import bmesh
    a=clone(c,o)
    bm=bmesh.new();bm.from_mesh(o.data)
    bm.transform(o.matrix_basis)
    for y,n in [(lo,-1),(hi,1)]:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(0,0,y) if vertical else (0,y,0),plane_no=(0,0,n) if vertical else (0,n,0),clear_outer=True,dist=1e-6)
    a.matrix_world=Matrix.Identity(4)
    a.data=bpy.data.meshes.new(o.name+' cut')
    bm.to_mesh(a.data);bm.free()
    a.data.update()
    return a

pitch=SECTION_PITCH
E=2.5*pitch
extra=.140
stations=[j*pitch for j in range(-2,3)]
navy=mat('Structural rail','355165')
teal=mat('Bearing web','267680')
silver=mat('Tube sheet face','9aabb6')
water=mat('Water | inlet','207cb4')
steam=mat('Steam | outlet','c95a32')
ice=mat('Water | branch','1bace5')
amber=mat('Steam | branch','ff9631')
salty=mat('Salt | curved wall','177977')
rim=mat('Machined ends','d4dee0')
bore=mat('Open passage','293d50')
boss_gold=mat('Tapered reinforcement','efb943')
cutmetal=mat('Cut steel','e69f46')
gray=mat('Air skirt','a4b7bd')
nav=group('Temporary | booleans')
work=bpy.data.scenes.new('Construction')
win.scene=work
work.collection.children.link(nav)
def get(c,prefix):
    return next(o for o in c.objects if o.name.startswith(prefix))
def paint(o,m):
    o.material_slots[0].link='OBJECT'
    o.material_slots[0].material=m
    return o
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
def half(g,name,c,d,t,r,inner,m):
    # Sweep a hollow semicircle along the bank. d points toward the half-shell crown.
    pts=[c+v*(d*cos(a)+t*sin(a)) for v,sgn in [(r,1),(inner,-1)]
         for a in [sgn*(j/144-.5)*pi for j in range(145)]]
    n=len(pts)
    vs=[(p.x,y,p.z) for y in (-E,E) for p in pts]
    fs=[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
    for j in range(144):
        for i in (0,n):fs.append((i+j,i+j+1,i+n-2-j,i+n-1-j))
    obj=orient(geom(g,name,vs,fs,m))
    obj.data.materials.append(bore)
    for f in obj.data.polygons:
        f.use_smooth=f.index<n and f.index not in (144,n-1)
        if f.use_smooth and f.index>=145:f.material_index=1
    return obj
# Projected base radius, top radius and axial rise from the five-section
# side-opening study. Geometry in metres, relative to the shell saddle.
boss_dims={'Feedwater':(.088,.072,.045),'Steam':(.125,.103,.055)}
fitting_checks=[]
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

def nozzle(g,name,c,d,t,station,r,a,b,m,stop):
    # Unchanged salt stub with a contoured seat.
    C=c+Vector((0,station,0))
    def rings(u):
        return [[C+d*sqrt(r*r-(u*cos(q))**2)+t*(u*cos(q))+Y*(u*sin(q)) for q in angles],
                circle(C+d*stop,t,Y,u)]
    return loft(g,name,rings(b)+rings(a)[::-1],m)

fields=group('01 | Drilled fields')
heads=group('02 | Four secondary manifolds')
branches=group('03 | Four vertical tees')
ends=group('04 | Solid manifold ends')
plugs=group('12 | Four inspection plugs')
loose=group('Review | Plugs withdrawn')
ports=[]
end_depth=.040
travel=.180
plug_color=mat('Removable plug','51d6c5')
rim_dark=mat('Inspection shoulder','354d66')
bottom=group('05 | Salt manifolds and connections')
crown=group('06 | Three crossovers and gas line')
feet=group('07 | Base rails and risers')
body=group('08 | Five tube sections')
supports=group('09 | Five post assemblies')
apron=group('10 | Air skirt and penetration details')
trim=group('Detail | lower tube ends')
cutposts=group('Detail | post bases')
sliceheads=group('Section | cut through ports')
short=group('Detail | lower part of one post')
saltends=group('11 | Salt end caps')
X=Vector((1,0,0));Y=Vector((0,1,0));Z=Vector((0,0,1))
tubes=col('Repeat | 126 water U + 144 salt + 64 air')
frames=col('Repeat | support and straps')
assert len(tubes.objects)==334
for o in col('Repeat | lower and upper connections').objects:
    if 'chamber' not in o.name:
        for j,y in enumerate(stations):
            obj=clone(fields,o,(0,y,0),'Section %d / '%(j+1)+o.name)
            paint(obj,silver)
for o in frames.objects:
    if o.name.startswith('Anchor'):
        # Foundation rods ship loose. Retain installed hardware above the sill.
        continue
    if o.type=='EMPTY':
        if o.instance_collection.name in ('Support | braced transverse frame','Salt | rail brackets'):short.objects.link(o)
    elif o.name.startswith('Box'):
        p=clipped(short,o,-.61,1.06,True)
        p.data.materials.append(navy)
    elif bounds(o)[2][1]<.5:short.objects.link(o)
shipframes=group('Repeat | support without foundation bolts')
for o in frames.objects:
    if not o.name.startswith('Anchor'):shipframes.objects.link(o)
lowtube=group('Detail | tube bends')
for o in tubes.objects:
    if bounds(o)[2][0]>1:continue
    cp=clipped(lowtube,o,-.3,1.03,True)
    for m in o.data.materials:cp.data.materials.append(m)
for j,y in enumerate(stations):
    instance(body,'Bay %d / tubes'%(j+1),tubes,(0,y,0))
    instance(supports,'Bay %d / post'%(j+1),shipframes,(0,y,0))
    instance(trim,'Bay %d / lower bends'%(j+1),lowtube,(0,y,0))
    instance(cutposts,'Bay %d / lower bracing'%(j+1),short,(0,y,0))
    if j:
        block(supports,'Joint closure',-.442,.442,y-pitch/2-.0125,y-pitch/2+.0125,2.372,2.452,navy,0)
def closed_end(label,c,r,side,m):
    # Add the closure outside the drilled field, without obstructing the end row.
    poly=[(c.x+r*cos(pi*i/144),c.z-r*sin(pi*i/144)) for i in range(145)]
    n=len(poly)
    vs=[(x,y,z) for y in (side*E,side*(E+end_depth)) for x,z in poly]
    fs=[tuple(range(n)),tuple(range(n,2*n))]
    fs.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    ob=orient(geom(ends,label+' | solid end '+('near' if side<0 else 'far'),vs,fs,m))
    for f in list(ob.data.polygons)[2:-1]:f.use_smooth=True
    return ob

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

def vertical_tee(label,c,y,s,sz,r,a,b,bright,boss):
    """A solid contoured blank with intersecting axial and transverse bores."""
    C=c+Y*y
    D=-Z
    T=X*s
    run=c.z-sz
    joint=C+D*run
    length=run+(.135 if s>0 else .115)
    port=a-.001
    lip=b+.009
    foot,top,rise=boss
    barrel=b+.014
    assert foot>top>barrel>b>a>port
    def ring(l,u):return circle(C+D*l,T,Y,u)
    def cross(l,u):return circle(joint+T*l,Z,Y,u)
    def saddle(u,h):
        return [C+D*(sqrt(r*r-(u*cos(q))**2)+h)+T*(u*cos(q))+Y*(u*sin(q)) for q in angles]
    # Follow shell curvature up to the gold taper. The tee thickens where
    # the side connection intersects the vertical body, including the steam boss.
    blank=[]
    def band(u,v,h,k,n):
        for j in range(n):
            t=j/n
            blank.append(saddle(u+(v-u)*t,h+(k-h)*t))
    band(.005,foot,0,0,32)
    band(foot,top,0,rise,16)
    band(top,barrel,rise,rise,10)
    blank.append(saddle(barrel,rise))
    blank.extend(ring(l,u) for l,u in [
        (run+b+.008,barrel),(length-.031,b+.004),
        (length-.023,lip),(length-.003,lip),(length,lip-.003)])
    branch=loft(branches,label+' | integral vertical tee',blank,bright,True)
    for matl in [bore,rim,boss_gold,rim_dark]:branch.data.materials.append(matl)
    for f in branch.data.polygons:
        i=f.index//N
        f.material_index=3 if 32<=i<58 else 4 if i>=60 else 0
    # Both nominal pipe bores and the original outlet centerlines are retained.
    stub=loft(nav,'Horizontal stock',[cross(l,u) for l,u in [
        (.004,b+.008),(barrel+.030,b+.008),(barrel+.060,b),(1.45-abs(c.x),b)]],bright,True)
    combine(branch,stub,'UNION',1)
    # Bore the vertical leg, reducing only below the side opening.
    drill=loft(nav,'Vertical passage',[ring(l,u) for l,u in [
        (.100,a),(run+a+.008,a),(run+a+.012,port),(length+.016,port)]],bore,True)
    combine(branch,drill,'DIFFERENCE',2)
    # Offset the tessellation of the transverse drill by half a facet.
    def cutting_ring(l):
        return [joint+T*l+a*(Z*cos(q+pi/N)+Y*sin(q+pi/N)) for q in angles]
    combine(branch,loft(nav,'Transverse passage',[cutting_ring(-.003),cutting_ring(1.47-abs(c.x))],bore,True),'DIFFERENCE',3)
    me=branch.data
    bm=bmesh.new();bm.from_mesh(me)
    for e in bm.edges:e.smooth=e.calc_face_angle()<.40
    bm.to_mesh(me);bm.free();me.update()
    for f in me.polygons:
        rel=f.center-C
        l=rel.dot(D)
        radial=rel-D*l
        side=f.center-joint
        transverse=side-T*side.dot(T)
        if ((radial.length<a+.00025 and f.normal.dot(radial)<-.001) or
            (side.dot(T)>-.004 and transverse.length<a+.00025 and f.normal.dot(transverse)<-.001)):
            f.material_index=1
        elif abs(f.center.x)>1.4499:f.material_index=2
        elif l>length-.0311:f.material_index=4
        f.use_smooth=abs(f.normal.z)<.9999 and abs(f.normal.x)<.9999
    branch['construction']='Integral vertical tee, reinforced saddle and horizontal branch'
    for key,value in [('bore',2*a),('outside',2*b),('boss_base_diameter',2*foot),
                      ('boss_top_diameter',2*top),('boss_height',rise),('inspection_bore',2*port)]:
        branch[key+'_mm']=round(1000*value,3)
    fitting_checks.append(dict(name=branch.name,connected_solids=1,closed_wall=True,**dict(branch.items())))
    # One removable part. The hex drive and shoulder illustrate access only.
    head=lip-.005
    prof=[(-.039,port-.003),(-.036,port-.0007),(0,port-.0007),
          (0,head-.002),(.002,head),(.011,head),(.013,head-.002)]
    rows=[ring(length+z,r) for z,r in prof]
    for l,r in [(.013,b*.72),(.032,b*.72),(.035,b*.65)]:
        # Equal angular samples around six wrench flats.
        rows.append([C+(length+l)*D+(T*cos(q)+Y*sin(q))*
                     (r*cos(pi/6)/cos(q%(pi/3)-pi/6)) for q in angles])
    plug=loft(plugs,label+' | inspection plug',rows,plug_color,True)
    plug.data.materials.append(rim_dark)
    for f in plug.data.polygons:
        if f.index//N in (0,1):f.material_index=1
        if f.index//N==4:f.use_smooth=True
    plug['withdrawal_mm']=1000*travel
    pulled=clone(loose,plug,D*travel,name=label+' | withdrawn')
    ports.append((branch,plug,pulled,C,D,T,length,port,head))
    verify_fitting(plug,1)
    return branch

block(feet,'Central sole plate',-.181,.181,-E,E,-.630,-.602,navy,.001)
block(feet,'Central plinth',-.181,.181,-E,E,-.65-extra,-.630,teal,.002)
# Drop side anchor hardware onto the two new lowered sole plates.
for o in col('Support | braced transverse frame').objects:
    if 'Side anchor' in o.name:o.location.z-=extra
signals=[]
pairs=[]
for s,service,d,r,sz,a,b,m,bright in [
    (-1,'Feedwater',.2144,.1969,-.569,.0325,.045,water,ice),
    (1,'Steam',.2846,.2262,-.609,.0375,.058,steam,amber)]:
    rail=.815+r+.05
    slab(feet,service+' seat',s,rail-.05,rail+.05,-E,E,-d-.14,-d+.09,teal,.002)
    slab(feet,service+' sole',s,rail-.12,rail+.12,-E,E,-.65-extra,-.605-extra,navy,.002)
    for i,y in enumerate(stations):
        slab(feet,service+' web',s,rail-.024,rail+.024,y-.060,y+.060,-.605-extra,-d-.14,teal,.002)
        slab(feet,service+' outrigger riser',s,rail-.113,rail-.024,y-.0475,y+.0475,-.605-extra,-.605,navy,.001)
    for e in (-1,1):
        slab(feet,service+' end web',s,rail-.024,rail+.024,*sorted([e*E,e*(E-.04)]),-.605-extra,-d-.14,teal,.001)
    slab(feet,service+' sill',s,1.10,1.13,-E,E,-.06,.041,teal,.001)
    slab(feet,service+' lower salt bearing',s,1.10,1.13,-E,E,.041,.057952,rim,.001)
    panel=slab(apron,service+' air skirt',s,1.245,1.254,-E,E,-.65-extra,-.077,gray,0)
    for x,tag,y in [(.335,'inner',-pitch/2),(.815,'outer',pitch/2)]:
        label=service+' '+tag
        c=Vector((s*x,0,-d))
        shell=half(heads,label+' half shell',c,-Z,X,r,.1525,m)
        for side in (-1,1):closed_end(label,c,r,side,m)
        D=-Z
        cut(shell,c+Y*y,D,X*s,Y,a,r+.1)
        branch=vertical_tee(label,c,y,s,sz,r,a,b,bright,boss_dims[service])
        cut(panel,Vector((s*1.21,y,sz)),X*s,Z,Y,b+.008,.12)
        sleeve=Vector((s*1.2495,y,sz))
        loft(apron,label+' skirt collar',[circle(sleeve+s*X*l,Z,Y,R) for l,R in
             [(-.018,b+.021),(.018,b+.021),(.018,b+.008),(-.018,b+.008)]],navy)
        pairs.append((shell,branch,c,y,D,a,s,sz))
        signals.append([label,y,2*a,2*b,sz])
    salt=half(bottom,service+' bank | salt shell',X*(s*1.13)+Z*.247,X*s,Z,.189,.179,salty)
    cut(salt,X*(s*1.13)+Z*.247,X*s,Z,Y,.1625,.30)
    nozzle(bottom,service+' bank | salt stub',X*(s*1.13)+Z*.247,X*s,Z,0,.189,.1625,.1775,salty,.32)
for o in col('Lower | split headers').objects:
    if 'blind end' in o.name:
        sign=1 if bounds(o)[1][0]>0 else -1
        clone(saltends,o,(0,sign*(E-STOCK_LENGTH/2),0))
for o in col('Crown | crossover ports').objects:
    if o.name.startswith('Upper half'):
        new=clipped(crown,o,-E,E)
        for m in o.data.materials:new.data.materials.append(m)
    elif abs(o.location.y)<E:clone(crown,o)
for o in col('Crown | gas taps').objects:
    if abs(o.location.y)<E:clone(crown,o)
gas=get(col('Crown | common gas tube'),'L-')
tube=clipped(crown,gas,-E,E)
for m in gas.data.materials:tube.data.materials.append(m)
end=get(col('Crown | common gas tube'),'Closed')
clone(crown,end,(0,E-bounds(end)[1][0],0))
assert sum(o.name.startswith('Crossover') for o in crown.objects)==3

def placed(g,P=Matrix.Identity(4)):
    for o in g.objects:
        M=P@o.matrix_basis
        if o.instance_collection:yield from placed(o.instance_collection,M)
        elif o.type=='MESH':
            box=[(min(v),max(v)) for v in zip(*(M@Vector(p) for p in o.bound_box))]
            yield o,M,box
whole=[fields,heads,branches,ends,plugs,bottom,saltends,feet,body,supports,crown,apron]
parts3d=[row for g in whole for row in placed(g)]
env=[]
for i in range(3):
    lo=min(parts3d,key=lambda p:p[2][i][0]);hi=max(parts3d,key=lambda p:p[2][i][1])
    env.append([round(lo[2][i][0],5),round(hi[2][i][1],5)])
    print(i,env[-1],lo[0].name,hi[0].name,flush=True)
hits=[]
for shell,branch,c,y,D,a,s,sz in pairs:
    assert tree(shell).ray_cast(c+Y*y,D,.29)[0] is None
    path=[c+Y*y,Vector((c.x,y,sz)),Vector((s*1.46,y,sz))]
    # Verify the side passage near the nominal bore perimeter.
    for q in angles[::4]:
        start=path[1]+(Z*cos(q)+Y*sin(q))*(a-.0005)
        assert tree(branch).ray_cast(start,s*X,1.46-abs(c.x))[0] is None
    for p,q in zip(path,path[1:]):
        assert tree(branch).ray_cast(p,(q-p).normalized(),(q-p).length)[0] is None
    for obj,M,box in parts3d:
        if obj in [shell,branch] or any(port[0]==branch and port[1]==obj for port in ports) or not overlap(bounds(branch),box):continue
        check=BVHTree.FromPolygons([M@v.co for v in obj.data.vertices],[p.vertices[:] for p in obj.data.polygons])
        if tree(branch).overlap(check):hits.append([branch.name,obj.name])
print('Pipe clashes',hits,flush=True)
access_checks=[]
for branch,plug,pulled,C,D,T,length,port,head in ports:
    # Check the swept outside diameter of the plug head. The shank stays
    # within the smaller inspection bore until it emerges past the seat.
    def clearance(start,stop,r):
        tool=loft(nav,'Envelope',[circle(C+D*l,T,Y,r) for l in [start,stop]],rim,True)
        bb=bounds(tool)
        for obj,M,box in parts3d:
            if obj in (branch,plug) or not overlap(bb,box):continue
            tmp=BVHTree.FromPolygons([M@v.co for v in obj.data.vertices],[p.vertices[:] for p in obj.data.polygons])
            if tree(tool).overlap(tmp):hits.append([plug.name,obj.name])
        cache.pop(tool,None)
        bpy.data.objects.remove(tool,do_unlink=True)
    clearance(length,length+travel+.035,head)
    clearance(length-.039,length+travel,port-.0007)
    for u in angles[::4]:
        offset=(port-.0008)*(T*cos(u)+Y*sin(u))
        assert not tree(branch).ray_cast(C+offset,D,length+.03)[0],branch.name
    assert tree(plug).ray_cast(C,D,length+.036)[0] is not None
    gap=bounds(plug)[2][0]-env[2][0]
    assert gap>0
    # Check a straight vertical approach, down to the end of the
    # illustrated stroke. No allowance for deck, wrench or handling space.
    # With the plug removed the centerline continues into the chamber.
    assert tree(branch).ray_cast(C,D,length+.03)[0] is None
    host=next(shell for shell,ob,*_ in pairs if ob==branch)
    for q in angles[::4]:
        off=(port-.0008)*(T*cos(q)+Y*sin(q))
        assert tree(host).ray_cast(C+off,D,length+.03)[0] is None
    assert D==-Z and (pulled.location-plug.location+travel*Z).length<1e-6
    sideplate=get(feet,'Steam sole' if C.x>0 else 'Feedwater sole')
    railgap=min(abs(v) for v in bounds(sideplate)[0])-abs(C.x)-head
    postgap=abs(C.x)-.181-head
    assert min(railgap,postgap)>0
    access_checks.append(dict(nearest_base_edge_mm=round(1000*min(railgap,postgap),2),
                              direction='vertical down',above_base_mm=round(1000*gap,2),plug=plug.name,stroke_mm=1000*travel,diameter_mm=round(2000*port)))
print('Withdrawal checks',hits,flush=True)
assert len(ends.objects)==8 and len(plugs.objects)==4
assert len(crown.objects)==10 and len(saltends.objects)==8
assert env==[[-1.45,1.45],[-1.147,1.147],[-.79,14.4]]
assert len(fitting_checks)==4
for side in ['Steam','Feedwater']:
    plate=get(feet,side+' sole')
    assert len(plate.data.vertices)==8 and len(plate.data.polygons)==6
    assert not any(m.type=='BOOLEAN' for m in plate.modifiers)
checks=dict(continuous_side_plates=2,solid_ends=len(ends.objects),end_depth_mm=end_depth*1000,access=access_checks,fittings=fitting_checks,
            sections=5,pitch_m=pitch,bank_m=round(2*E,4),bounds_xyz_m=env,
            water_U=630,salt_tubes=720,air_tubes=320,post_count=5,
            ports_y_id_od_z_m=signals,side_branches_clear_centerlines=4,branch_intersections=hits,
            base_drop_m=extra,steam_outlet_clearance_to_sill_m=round(pairs[2][-1]-signals[2][3]/2-bounds(get(feet,'Steam sole'))[2][1],5),
            steam_outlet_clearance_to_shell_m=round(bounds(pairs[3][0])[2][0]-pairs[2][-1]-signals[2][3]/2,5))
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
quick='--quick' in sys.argv
assert not hits,hits
lowerfields=group('Detail | four tube sheets')
for o in fields.objects:
    if 'Feed' in o.name or 'Steam' in o.name:lowerfields.objects.link(o)
assert len(lowerfields.objects)==20

# Cut through both inner ports. The other two nozzles lie one bay behind.
face=-pitch/2-.00007
mask=block(nav,'Section tool',-3,3,-2,face,-1,1,rim,0)
back=block(nav,'Section back',-3,3,face+.00014,2,-1,1,rim,0)
for shell,branch,c,y,D,a,s,sz in pairs:
    for src_obj in ([shell,branch,next(q[1] for q in ports if q[0]==branch)] if y<0 else [shell]):
        obj=clone(sliceheads,src_obj)
        nav.objects.link(obj)
        mod=obj.modifiers.new('Section','BOOLEAN')
        mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=mask
        mod=obj.modifiers.new('Thin slice','BOOLEAN')
        mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=back
        win.view_layer.update()
        obj.data=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        obj.modifiers.clear();nav.objects.unlink(obj)
        for p in obj.data.polygons:
            if abs(p.center.y-face)<.00001 and p.normal.y<-.999:
                p.material_index=0;p.use_smooth=False
    r=.1969 if s<0 else .2262
    block(sliceheads,'Tube sheet section',c.x-r,c.x+r,face,E,c.z,0,silver,.0008)
bpy.data.objects.remove(mask,do_unlink=True)
bpy.data.objects.remove(back,do_unlink=True)
for o in feet.objects:
    if ' sole' in o.name or 'plinth' in o.name or ' seat' in o.name:
        sliceheads.objects.link(o)
# The dedicated review cut is a copy. Keep the assembly fittings intact.
detail=group('Detail | one-piece steam outlet')
sample=clone(detail,pairs[2][1],name='Cutaway | inner steam outlet')
nav.objects.link(sample)
blade=block(nav,'Cut away front',0,2,-1,face,-1,0,rim,0)
mod=sample.modifiers.new('Open bore','BOOLEAN')
mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=blade
win.view_layer.update()
sample.data=bpy.data.meshes.new_from_object(sample.evaluated_get(bpy.context.evaluated_depsgraph_get()))
sample.modifiers.clear();nav.objects.unlink(sample)
bpy.data.objects.remove(blade,do_unlink=True)
sample.data.materials.append(cutmetal)
for f in sample.data.polygons:
    if all(abs(sample.data.vertices[i].co.y-face)<.000003 for i in f.vertices) and f.normal.y<-.999:
        f.material_index=len(sample.data.materials)-1;f.use_smooth=False
    elif abs(f.center.y-face)<.004 and f.normal.y<-.85:
        f.material_index=1
# A second copy of the fitting is opened along its centerline, with a
# withdrawn plug beside it. The straight sight line shows the approach only.
inner,cap,removed,C,D,T,length,port,head=ports[2]
detail.objects.link(removed)
guide=mat('Inspection axis','009f9f')
for j in range(9):
    t=length+.009+j*.014
    loft(detail,'Inspection axis marker',[circle(C+D*k,T,Y,.0016) for k in (t,t+.007)],guide,True)
withdrawn=[lowerfields,heads,branches,ends,loose,bottom,saltends,feet,trim,cutposts]
base=[lowerfields,heads,branches,ends,plugs,bottom,saltends,feet,trim,cutposts]
view('01 | Vertical tees and bottom plugs','ports',[heads,branches,ends,plugs,lowerfields],
     (0,0,-.31),(.29,-1,-.54),3.93,1420,2100)
view('02 | Inner nozzle section','section',[sliceheads],(0,0,-.365),(0,-1,0),3.17,810,2440)
view('03 | Nozzles and outriggers','under',base,(0,0,.07),(.34,-.65,-1),4.53,1770,2120)
view('04 | Installed lower end','base',base+[apron],(0,0,.14),(.73,-1,.35),4.38,1570,2160)
view('05 | Complete five-section module','module',whole,(0,0,6.79),(.78,-1,.28),7.65,2260,1060)
view('06 | Salt crossovers','top',whole,(0,0,13.55),(.7,-1,.66),4.25,1540,2060)
view('07 | Vertical steam tee cutaway','tee',[detail],(.499,-.22,-.724),(.22,-1,.06),.794,1670,2050)
shots[-1][0].display.shading.show_cavity=False
view('08 | Withdrawn plugs','withdrawn',withdrawn,(0,0,-.09),(-.04,-.55,-1),4.52,1880,2100)
view('09 | Outer plug and continuous rail','rail',[heads,branches,ends,plugs,feet,cutposts],(.895,.22,-.59),(-.26,-.52,-1),.92,1540,2100)
view('10 | Plenum view straight up','plenum',base+[apron],(0,0,-.43),(0,-.00001,-1),3.31,1750,2120)
win.scene=shots[0][0]
for sc in list(bpy.data.scenes):
    if sc not in [a for a,k in shots]:bpy.data.scenes.remove(sc)
bpy.data.orphans_purge(do_recursive=True)
for sc,key in ([] if '--build-only' in sys.argv else shots):
    if quick:sc.render.resolution_percentage=32;sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[0][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,0,-.31);sp.region_3d.view_distance=3
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-five-section.blend'),compress=True)
labels=['Side connections','Inner ports in section','Underneath','Lower assembly','Full module','Top crossovers','Steam tee','Plugs removed','Outer plug','Plenum view']
captions=[
'The eight solid ends replace the former covers. Each tee has a horizontal pipe and a removable turquoise plug directly below the manifold opening.',
'Both inner fittings are sectioned with the plugs seated. The vertical passage leads into the curved manifold. The tube sheets are simplified in this view.',
'The outer plugs sit inboard of the two uninterrupted side plates. This view omits the gallery deck and air skirts.',
'The four solid ends face the viewer. The two steam outlets pass through the right skirt. Tube bundles and center posts are cut short.',
'The module measures 2.294 m along the bank, 2.90 m across the connections and 15.19 m high. The base is 40 mm deeper to clear the steam plugs.',
'Three crossovers join the upper salt manifolds. The upper gas taps and common line are unchanged.',
'The plug is withdrawn 180 mm. The dashed line follows the 73 mm inspection opening into the steam fitting. The horizontal outlet continues to the right.',
'All four plugs shown 180 mm off their seats, looking up between the braces. The openings below the module and the space required for tools need a gallery check.',
'The outer steam plug drops vertically beside the continuous plate. Its head clears the nearest plate edge by 94 mm.',
'Looking straight up from below the module. All four turquoise plugs lie between the central support and the side plates. The deck and air plenum are omitted.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Five-section steam generator · Vertical tees</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Five-section steam generator · Vertical tees</h1><div><a href="WISTR-five-section.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Blue feedwater manifolds &nbsp; · &nbsp; Orange steam manifolds &nbsp; · &nbsp; Gold bosses &nbsp; · &nbsp; Turquoise plugs &nbsp; · &nbsp; Concept geometry</p><nav>''']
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
if '--build-only' not in sys.argv:
    (out/'index.html').write_text('\n'.join(parts))
