"""Blender 5.2. Build the bottom-entry study from the side-inlet comparison file."""
import bpy, math, json, sys
from math import pi,cos,sin
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'outputs/sg-counterflow-casing'
out=root/'outputs/sg-counterflow-bottom'
out.mkdir(exist_ok=True)
cfg=json.loads((src/'checks.json').read_text())
assert cfg['sections_per_unit']==50
bpy.ops.wm.open_mainfile(filepath=str(src/'WISTR-counterflow-casing.blend'),load_ui=False)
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
def smooth(pts,r):
    pts=[Vector(p) for p in pts]
    path=[pts[0]]
    for idx,(a,b,c) in enumerate(zip(pts,pts[1:],pts[2:])):
        u=(b-a).normalized();v=(c-b).normalized()
        angle=u.angle(v)
        if angle<.001:continue
        turn=r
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
    sh.show_cavity=True;sh.cavity_type='BOTH';sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.filepath='//'+key+'.png';sc.render.image_settings.file_format='PNG'
    shots.append((sc,key))
def panel(c,name,s,a,b,y0,y1,m,t=.008):
    x,z=a;X,Z=b
    k=t/math.hypot(X-x,Z-z)
    dx,dz=(Z-z)*k,(x-X)*k
    v=[(s*h,y,j) for y in (y0,y1) for h,j in [a,b,(X+dx,Z+dz),(x+dx,z+dz)]]
    f=[(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)]
    if s<0:f=[q[::-1] for q in f]
    return geom(c,name,v,f,m)
def endplate(c,name,s,poly,y,depth,m):
    n=len(poly)
    v=[(s*x,j,z) for j in (y,y+depth) for x,z in poly]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    if s*depth<0:f=[q[::-1] for q in f]
    return geom(c,name,v,f,m)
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
def arrow(g,s,pts,r,m,y=-1.52):
    points=[Vector((s*x,y,z)) for x,z in pts]
    d=(points[-1]-points[-2]).normalized()
    tip=points[-1];points[-1]=tip-d*4.9*r
    sweep(g,'Illustrative flow',smooth(points,3*r),r,m,24)
    sweep(g,'Arrowhead',[tip-d*5*r,tip],lambda i,p:2.55*r if not i else .0004,m,32)
def label(g,t,x,z,h=.096):
    f=bpy.data.curves.new(t,'FONT')
    f.body=t;f.align_x='CENTER';f.align_y='CENTER';f.size=h;f.materials.append(ink)
    ob=bpy.data.objects.new(t,f);g.objects.link(ob)
    ob.location=(x,-.74,z);ob.rotation_euler.x=pi/2
def leader(g,pts):
    sweep(g,'Leader',[Vector((x,-.725,z)) for x,z in pts],.005,ink,10)
# Check against the detailed surfaces at a complete repeating section, independent of gallery envelopes.
cache={}
def tree(o):
    if o not in cache:
        cache[o]=BVHTree.FromPolygons([o.matrix_basis@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return cache[o]
bbcache={}
def dims(o):
    if o not in bbcache:bbcache[o]=bounds(o)
    return bbcache[o]
def clash(a,b):
    A,B=dims(a),dims(b)
    if not all(min(u,v)-max(x,y)>1e-5 for (x,u),(y,v) in zip(A,B)):return False
    return bool(tree(a).overlap(tree(b)))
# Align the repeat to the actual installed center. Test sections in front of a
# branch, at the change of panel and beside a blind end.
# Local dimensions are in metres. Z = 0 on the upper face of the steam and water sheets.
P=.4428
E=25*P
old=list(bpy.data.scenes)
def existing(i):
    return list(next(s for s in old if s.name.startswith(f'{i:02} ')).collection.children)
def remove(c,prefix):
    for o in list(c.objects):
        if o.name.startswith(prefix):bpy.data.objects.remove(o,do_unlink=True)
base=col('Annex | deck and access')
support=col('Annex | generator support frames')
module=col('Repeat | 126 water U + 144 salt + 64 air')
posts=col('Repeat | support and straps')
heads=col('Repeat | lower and upper connections')
turn=col('02 | Lower casing')
cover=col('01 | Removable jacket')
borders=col('05 | Perimeter closures')
ends=col('04 | End panels')
slices=col('Cut | inlet and duct')
back=col('Cut | continuation')
floorcut=col('Cut | floor and seats')
single=col('Cut | lower context')
loc=col('Cut | some panels removed')
detail=existing(5)[:10]
units={o.name[:2]:sum(bounds(o)[1])/2 for o in support.objects if 'grout' in o.name}
assert len(units)==6
origin=Vector((sum(bounds(support.objects['A1 grout'])[0])/2,units['A1'],-6.35))
def install(y):return Matrix.Translation((origin.x,y,origin.z))@Matrix.Rotation(pi/2,4,'Z')
def localcopy(o):
    t=clone(single,o)
    t.matrix_world=install(units['A1']).inverted()@o.matrix_basis
# End and side covers outside the existing chamber edges. Keep all four chamber ends exposed.
for c in (turn,slices,back,loc):
    remove(c,('Intake boot','Inlet guide','Boot joint','Open vane','Frame','Closed between','Closed at end','Lower seal','Foot | bridge','Foot | return'))
remove(base,('Deck between','Outer deck',*(u+' '+k for u in units for k in ('solid deck','center beam','slot bridge','end bridge'))))
remove(floorcut,('Deck','Center beam'))
remove(single,('A1 center beam','A1 slot bridge','A1 end bridge'))
steel=mat('Skirt | sea green','247f86')
flow=mat('Arrows | supply','00bfd9')
ink=mat('Callouts | navy','133958')
edge=mat('Side profile | dark teal','0e5365')
gold=mat('Arrows | outlet','f38b33')
water=mat('Water and steam section','207bc3')
salt=mat('Salt section','e17a21')
postcol=mat('Center post cut','496878')
concrete=mat('Inlet edge | concrete','bacbd4')
rail=mat('Damper | blade','446379')
box=group('Lower | under-sheet air chamber')
frame=group('Lower | open floor dampers')
wall=group('Lower | end closures')
half=group('Lower | cut supply chamber')
arrowmat=flow
mouths=[o for o in module.objects if 'Air | row' in o.name]
assert len(mouths)==64
def intervals(s):
    faces=sorted([bounds(o)[0] for o in heads.objects if 'sheet' in o.name and abs(bounds(o)[2][1])<1e-5 and s*sum(bounds(o)[0])>0],key=lambda q:abs(sum(q)))
    (a,b),(c,d)=[sorted(map(abs,ab)) for ab in faces]
    return [(.0965,round(a,4)),(round(b,4),round(c,4)),(round(d,4),1.1)]
gaps={s:intervals(s) for s in (-1,1)}
print('Three gaps each side',gaps,flush=True)
# The existing web seats end below the sheets. The lower skirt steps out around them.
profile=[(1.245,-.65),(1.245,-.077),(1.10,-.027),(1.10,.05795)]
a,b=.235,.885
lo,hi=-E+.32,E-.12
def skirt(c,s,y,Y):
    slab(c,'Close previous side inlet',s,1.10,1.11,y,Y,.49,1.10,steel)
    for q,r in zip(profile,profile[1:]):
        panel(c,'Air chamber side',s,q,r,y,Y,steel,.009)
    slab(c,'Foot flange',s,1.245,1.297,y,Y,-.65,-.631,edge)
def damper(c,s,y,Y):
    for x in (a,b-.03):slab(c,'Damper rail',s,x,x+.03,y,Y,-1.12,-.65,edge)
    for t in (y,Y-.02):slab(c,'End rail',s,a+.03,b-.03,t,t+.02,-1.12,-.65,edge)
    for i in range(50):
        p=(i-24.5)*P
        if y+.04<p<Y-.04:slab(c,'Open blade',s,a+.032,b-.032,p-.012,p+.012,-1.08,-.71,rail,.002)
for s in (-1,1):
    skirt(box,s,-E,E)
    damper(frame,s,lo,hi)
    skirt(half,s,0,4*P)
    # First section cut starts in a gap between blades.
    for o in frame.objects:
        if sum(bounds(o)[0])*s>0 and bounds(o)[1][1]>0 and bounds(o)[1][0]<4*P:clipped(half,o,0,4*P)
    for x,X in ((.2,a),(b,2.35)):
        slab(half,'Deck',s,x,X,0,4*P,-1.05,-.65,concrete,.002)
    # Thin end diaphragms cut to the manifold and rail profiles. Position just inside each end.
    depth,rad,seat=(-.2846,.2262,1.0912) if s>0 else (-.2144,.1969,1.0619)
    for k in (-1,1):
        y=k*(E-.012)
        # Build a polygon from the deck, tracing around the support rail and the two shells.
        r=rad+.001
        outer=[(seat+.026,-.603),(seat+.122,-.603),(seat+.122,-.65),
               *profile[:-1],(1.10,0),(.815+r,0),(.815+r,depth+.092),
               (seat+.052,depth+.092),(seat+.052,depth-.142),(seat+.026,depth-.142)]
        endplate(wall,'End | outside rail',s,outer,y,k*.008,steel)
        q=[(.187,-.65),(seat-.122,-.65),(seat-.122,-.603),(seat-.026,-.603),
           (seat-.026,depth-.142),(seat-.052,depth-.142),(seat-.052,depth-.041)]
        for x in (.815,.335):
            if x<.8:q.append((x+r,0))
            q.extend((x+r*cos(i*pi/96),depth-r*sin(i*pi/96)) for i in range(6 if x>.8 else 0,97))
            q.append((x-r,0))
        q.extend([(0,0),(0,-.600),(.183,-.600),(.183,-.628),(.187,-.628)])
        endplate(wall,'Removable end diaphragm',s,q,y,k*.008,steel)
block(half,'Center beam',-.2,.2,0,4*P,-1.05,-.65,concrete,.002)
start=-18.5
for u,y in sorted(units.items(),key=lambda t:t[1]):
    for l,h in ((start,y-b),(y-a,y-.2),(y-.2,y+.2),(y+.2,y+a)):
        part=block(base,u+' new deck',origin.x-E+.07,origin.x+E-.27,l,h,-7.4,-7,concrete,.002)
        if u=='A1' and l>=y-a-.00001:localcopy(part)
    for s in (-1,1):
        for l,h in ((-E+.27,lo),(hi,E-.07)):
            part=block(base,u+' new deck return',origin.x-h,origin.x-l,*sorted((y+s*a,y+s*b)),-7.4,-7,concrete,.002)
            if u=='A1':localcopy(part)
    start=y+b
block(base,'North edge',origin.x-E+.07,origin.x+E-.27,start,19.5,-7.4,-7,concrete,.002)
for s in (-1,1):slab(single,'Deck outside opening',s,b,2.4,-E,E,-1.05,-.65,concrete,.002)
installed=group('Air | six bottom-entry assemblies')
for u,y in units.items():
    for c in [turn,cover,borders,ends,box,frame,wall]:
        t=instance(installed,u+' / '+c.name,c,(0,0,0))
        t.matrix_world=install(y)
# Keep the side seats and sole plates. Replace solid webs with short webs under each repeat.
# End panels coincide with solid end supports.
for c in [support,single,floorcut]:
    for q in list(c.objects):
        if ' web' in q.name:bpy.data.objects.remove(q,do_unlink=True)
stands=group('Support | openings under side rails')
pairs=[]
for j in range(50):
    p=(j-24.5)*P
    pairs.append((p-.060,p+.060))
pairs.extend([(-E,-E+.055),(E-.055,E+.8)])
webcut=group('Cut | spaced webs behind section')
for s,x,z in [(-1,1.0619,-.3544),(1,1.0912,-.4246)]:
    for l,h in pairs:
        t=slab(stands,'Spaced web',s,x-.024,x+.024,l,h,-.605,z,rail,.002)
        if l>=0 and h<=4*P:clone(webcut,t)
    for u,y in units.items():
        if s<0:instance(support,u+' spaced webs',stands,(0,0,0)).matrix_world=install(y)
# Positions on the drawing are projected into one transverse plane through an open web bay.
def lowroute(s,j):
    l,h=gaps[s][j]
    x=(l+h)/2
    if j==2:
        return [(.82,-.565),(1.178,-.565),(1.178,-.139),(x,-.097),(x,.055)]
    if j==1:return [(x,-.565),(x,.055)]
    return [(.317,-.565),(x,-.525),(x,.055)]

baseview=[half,*existing(3)]
labels_low=group('Diagram | slot labels')
guide=group('Diagram | six entrances')
overview=group('Diagram | flow direction')
lines=group('Diagram | edges')
for s in (-1,1):
    ramp=[(1.10,.437),(1.10,1.10),(.82,1.92),(.49,2.372),(.49,12.37),(.775,12.37),(.775,14.55)]
    for points in (profile,ramp):
        sweep(lines,'Section',[Vector((s*x,-.06,z)) for x,z in points],.008,edge,10)
    arrow(guide,s,[(.45,-1.28),(.45,-.656)],.023,flow)
    for j,(l,h) in enumerate(gaps[s]):
        x=(l+h)/2
        r=min(.009,(h-l)*.26)
        arrow(guide,s,lowroute(s,j),r,flow)
        label(labels_low,f'{1000*(h-l):.1f}',s*[.225,.58,.965][j],.406,.083)
        leader(labels_low,[(s*[.225,.58,.965][j],.35),(s*x,.21),(s*x,.085)])
    arrow(overview,s,[(.575,-1.49),(.575,-.59)],.045,flow)
    arrow(overview,s,[(.575,.06),(.575,.78),(.28,2.4),(.28,3.68)],.047,flow)
    for z,m in [(4.1,flow),(7.1,steel),(10.1,gold)]:arrow(overview,s,[(.27,z),(.27,z+2.48)],.05,m)
    arrow(overview,s,[(.28,12.78),(.66,13.4),(.66,14.72),(.19,15.35),(.19,16.24)],.05,gold)
    label(labels_low,'Feedwater' if s<0 else 'Steam',s*.57,-1.45,.093)
    label(labels_low,'650 mm',s*.685,-.9,.067)
    leader(labels_low,[(s*.245,-1.105),(s*.875,-1.105)])
    for x in (a,b):leader(labels_low,[(s*x,-1.07),(s*x,-1.14)])
label(labels_low,'Center beam',0,-.874,.059)
label(labels_low,'Clear gaps at the tube sheets (mm)',0,.732,.094)
# Label the six slots over a light field for contrast, above the simplified leaders.
for s in (-1,1):
    for x in (.225,.58,.965):
        slab(labels_low,'Label back',s,x-.117,x+.117,-.698,-.695,.347,.465,concrete)
block(labels_low,'Label back',-1.05,1.05,-.695,-.689,.65,.82,concrete,0)
def layout(i,k,groups,point,eye,w,h=1470,W=2050):
    view(f'{len(shots)+1:02}   '+i,k,groups,point,eye,w,h,W)
layout('Six clearances | bottom entry','entry',baseview+[labels_low,guide,lines],(0,0,-.30),(0,-1,0),3.48,1630,2210)
layout('Bottom chamber | manifolds','bends',baseview+[webcut],(0,.36,.16),(.47,-1,.285),4.89,1600,2040)
layout('Full path | projected collector','path',baseview+[lines,overview,col('Cut | hood')],(0,0,7.48),(0,-1,0),7.7,2550,1010)
layout('Generator | exposed panels','cut',detail+[single,stands,loc,borders,box,frame,col('Cut | removable hood')],(0,1,7.0),(1,-.41,.29),30.8,1740,2480)
layout('Full gallery | bottom air feed','gallery',existing(7)[:-1]+[installed],(-36,0,3),(.56,-1,.46),77,1650)
layout('Lower end | air openings','mouths',existing(9),(0,0,2.38),(0,-.02,-1),1.15,1290,2120)
# Horizontal cuts through one repeated section. Use mesh/plane intersections in
# actual coordinates, including oblique cuts across the lower elbows.
import numpy as np
def trace(o,z):
    # Retrieve the crossing edges of every face. Walk each closed contour.
    low,high=dims(o)[2]
    if low>z or high<z:return []
    me=o.data
    if me not in arrays:
        v=np.empty((len(me.vertices),3),np.float32)
        me.vertices.foreach_get('co',v.ravel())
        ed=np.empty((len(me.edges),2),np.int32)
        me.edges.foreach_get('vertices',ed.ravel())
        arrays[me]=(v,ed)
    coords,edges=arrays[me]
    M=np.array(o.matrix_basis)
    heights=coords@M[2,:3]+M[2,3]
    mask=heights<z
    active=np.where(mask[edges[:,0]]!=mask[edges[:,1]])[0]
    if not len(active):return []
    if me not in links:
        adj=[[] for i in me.edges]
        for f in me.polygons:
            for i in f.loop_indices:adj[me.loops[i].edge_index].append(f.index)
        links[me]=adj
    chain={}
    faces={}
    for i in active:
        for j in links[me][i]:faces.setdefault(j,[]).append(i)
    for pair in faces.values():
        if len(pair)!=2:continue
        for i,j in [pair,pair[::-1]]:chain.setdefault(i,[]).append(j)
    curves=[]
    while chain:
        i=next(iter(chain));pts=[]
        while i in chain:
            p,q=edges[i]
            r=(z-heights[p])/(heights[q]-heights[p])
            pt=M[:2,:3]@(coords[p]+r*(coords[q]-coords[p]))+M[:2,3]
            pts.append(tuple(pt))
            opts=chain.pop(i)
            i=next((j for j in opts if j in chain),None)
        if len(pts)>2:curves.append(pts)
    return sorted(curves,key=lambda ps:-abs(sum(x*r-y*q for (x,y),(q,r) in zip(ps,ps[1:]+ps[:1]))))
def flat(g,t,x,y,h,m):
    f=bpy.data.curves.new(t,'FONT');f.body=t;f.size=h;f.align_x='CENTER';f.align_y='CENTER'
    ob=bpy.data.objects.new(t,f);ob.location=(x,y,.02);g.objects.link(ob);f.materials.append(m)
def fill(g,n,p,x,y,z,m):
    v=[(i+x,j+y,z) for i,j in p]
    return geom(g,n,v,[tuple(range(len(v)))],m)
arrays={};links={}
cuts=group('Analysis | transverse sections')
levels=[.230,.800,1.650,2.25,2.400]
notes=['230 mm    Lower elbows','800 mm    Above the salt bends','1,650 mm    Tube spacing narrows','2,250 mm    Just below the air tubes','2,400 mm    Inside the air tubes']
figcounts=[]
for idx,z in enumerate(levels):
    y=(2-idx)*.60
    flat(cuts,notes[idx],0,y+.269,.052,ink)
    rect=lambda l,h:[(l,-P/2),(h,-P/2),(h,P/2),(l,P/2)]
    # Maintain the same horizontal scale in all four sections.
    xmax=np.interp(z,[0,1.1,1.92,2.372],[1.10,1.10,.82,.49])
    fill(cuts,'Casing limits',rect(-xmax,xmax),0,y,-.003,mat('Open region %d'%idx,'ffffff'))
    for s in [-1,1]:
        fill(cuts,'Side sheet',rect(s*xmax,s*(xmax+.009)),0,y,0,edge)
    fill(cuts,'Box post',[(u,v) for u,v in [(-.0965,-.2073),(.0965,-.2073),(.0965,.2073),(-.0965,.2073)]],0,y,0,postcol)
    n=[0,0,0]
    for ob in module.objects:
        k=2 if 'Air | row' in ob.name else (1 if 'Water |' not in ob.name else 0)
        seq=trace(ob,z)
        # Each U tube crosses the plane twice. Contours are sorted by area.
        for sign in [-1,1]:
            points=next((ps for ps in seq if sign*sum(x for x,v in ps)>0),None)
            if points:
                n[k]+=1
                fill(cuts,'Tube footprint',points,0,y,.001+k*.0002,[water,salt,flow][k])
    figcounts.append(n)
    print('cut',z,n,flush=True)
    if idx==4:
        for s in [-1,1]:fill(cuts,'Outer filler',rect(s*.4425,s*.490),0,y,0,steel)
for t,x,m in [('Water / steam',-.83,water),('Salt',-.32,salt),('Air',.08,flow),('Post',.45,postcol),('Open space',.89,ink)]:
    flat(cuts,t,x,-1.51,.055,m)
layout('Plan cuts | from sheet to air entrances','sections',[cuts],(0,0,0),(0,0,1),2.43,3100,2280)
layout('Under the rails | view from the chamber','rails',[half,webcut,floorcut,col('Cut | tube array')],(1,.67,-.32),(-.42,-1,-.23),1.85,1540,2130)
# Test six polylines through the intake chamber in local coordinates. At y = 73.8 mm
# the section is between the supports, and the transverse cut crosses a water row.
assert figcounts[-1]==[252,144,64],figcounts
extern=[o for c in detail if c.name.startswith(('Lower |','Service end |')) for o in c.objects if o.type=='MESH']
hits=[]
for u in [*box.objects,*frame.objects,*stands.objects,*wall.objects]:
    for o in [*single.objects,*extern,*heads.objects]:
        if clash(u,o):hits.append((u.name,o.name))
for t in wall.objects:
    for other in stands.objects:
        if clash(t,other):hits.append((t.name,other.name))
print('Clashes',len(hits),hits[:10],flush=True)
traces=[]
for s in [-1,1]:
    for j in range(3):
        track=[Vector((s*x,.0738,z)) for x,z in lowroute(s,j)]
        track=[Vector((s*.45,.0738,-1.22)),Vector((s*.45,.0738,-.565)),*track]
        blockers=[]
        for p,q in zip(track,track[1:]):
            delta=q-p
            for obj in [*half.objects,*webcut.objects,*floorcut.objects,*slices.objects,*back.objects,*col('Cut | chambers').objects]:
                if obj.type!='MESH':continue
                if tree(obj).ray_cast(p,delta.normalized(),delta.length)[0] is not None: blockers.append(obj.name)
            for obj in [*module.objects,*posts.objects,*heads.objects]:
                start=p-Vector((0,P/2,0))
                if not overlap(dims(obj),[(min(x,y),max(x,y)) for x,y in zip(start,start+delta)]):continue
                if tree(obj).ray_cast(start,delta.normalized(),delta.length)[0] is not None: blockers.append(obj.name)
        traces.append(blockers)
print('Supply traces',traces,flush=True)
# Check actual deck cutouts against plenum and damper frames, including ends.
tested=0
for u,y in units.items():
    for s in (-1,1):
        for j in range(51):
            v=max(lo+.05,min(hi-.05,(j-25)*P))
            for x in (.285,.575,.835):
                q=Vector((s*x,v,-1.20))
                for obj in frame.objects:
                    if tree(obj).ray_cast(q,Vector((0,0,1)),.60)[0] is not None: raise ValueError((obj.name,v,x))
                q=install(y)@q
                for obj in [*base.objects,*col('Annex | shared air plenum').objects]:
                    if obj.type=='MESH' and all(dims(obj)[k][0]<=q[k]<=dims(obj)[k][1] for k in (0,1)):
                        assert tree(obj).ray_cast(q,Vector((0,0,1)),.60)[0] is None,(obj.name,v,x)
                tested+=1
print('Deck samples',tested,flush=True)
summary=dict(units=6,bank_m=2*E,side_webs_per_bank=50,slot_width_m=b-a,slot_length_m=round(hi-lo,3),
  slots_per_unit=2,upper_air_openings_per_section=len(mouths),plan_cuts_m=levels,
  counts_water_salt_air=figcounts,deck_samples=tested,
  supply_path_hits=traces,fit_hits=hits,views=[k for sc,k in shots])
for s,key in [(-1,'feedwater'),(1,'steam')]:
    w=[round((h-l)*1000,1) for l,h in gaps[s]]
    summary[key]=dict(clear_widths_mm=w,plane_area_m2=round(sum(w)*2*E/1000,3))
# Cast from a slot into the first 0.8 m. The sample measures vertical line of
# sight. Hits below the plane imply a turn, not closure of the air path.
rays=[]
for s in [-1,1]:
    for l,h in gaps[s]:
        clear=0
        candidates=[obj for obj in module.objects if dims(obj)[2][0]<.8 and dims(obj)[0][1]>min(s*l,s*h) and dims(obj)[0][0]<max(s*l,s*h)]
        for i in range(173):
            for x in [(k+.5)/9 for k in range(9)]:
                start=Vector((s*(l+x*(h-l)),P*((i+.5)/173-.5),.0001))
                blocked=False
                for obj in candidates:
                    if not all(dims(obj)[k][0]<start[k]<dims(obj)[k][1] for k in (0,1)):continue
                    if tree(obj).ray_cast(start,Vector((0,0,1)),.7999)[0] is not None:
                        blocked=True
                        break
                clear+=int(not blocked)
        rays.append(clear)
print('Straight rays',rays,flush=True)
summary['clear_vertical_rays_to_800mm']=rays
summary['rays_per_slot']=1557
(out/'checks.json').write_text(json.dumps(summary,indent=2)+'\n')
assert not any(traces) and not hits and tested==1836
assert all(abs(summary[k]['plane_area_m2']-a0)<.002 for k,a0 in [('feedwater',4.780),('steam',2.185)])
assert len(installed.objects)==42
for sc in list(bpy.data.scenes):
    if not any(sc==a for a,k in shots):bpy.data.scenes.remove(sc)
win.scene=shots[0][0]
for sc,key in shots:
    if '--quick' in sys.argv:sc.render.resolution_percentage=35;sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[0][0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,0,.15);sp.region_3d.view_distance=5.5
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
# Purge the previous side-inlet instances left unlinked by the scene replacement.
bpy.data.orphans_purge(do_recursive=True)
assert not any(o.name.startswith("Intake boot") for o in bpy.data.objects)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-counterflow-bottom.blend'),compress=True)
labels=['Bottom entry','Lower bends','Full height','Open cover','Gallery','Air bores','Five plan cuts','Rail openings']
captions=[
'Looking along the bank between support webs. The arrows show the proposed supply path. Dimensions across the six gaps are in millimetres.',
'Air enters from below the four secondary chambers. The side covers close the previous inlet openings above the salt manifolds.',
'The exhaust outlet is projected into this cut. Arrows indicate the intended direction only.',
'Three removable panel bays are open. The two salt headers and lower drops remain outside the casing.',
'All six units retain the original tube bank, gallery and support centerlines.',
'Looking up at the air tube entrances. Cyan highlights the 32 open bores on each side.',
'Five horizontal cuts through the same 442.8 mm section at heights above the steam and feedwater sheets. Colored footprints show the outside contours of the tubes. The air tubes begin at 2,372 mm.',
'Looking underneath the steam manifolds. The gaps between the short webs leave a path to the outer slot. The seat rail above them is continuous.']
assert len(labels)==len(shots)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Steam generator bottom entry</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Steam generator bottom entry</h1><div><a href="WISTR-counterflow-bottom.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>50 sections per unit &nbsp; · &nbsp; 10 m active legs &nbsp; · &nbsp; Six gaps above two deck slots &nbsp; · &nbsp; Geometry study</p><nav>''']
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
