"""Eight-row top manifold alternative. Build the spread-leg C/S sample first."""
import bpy
import bmesh
import sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from math import pi, sin, cos, hypot
import csv, json

ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'outputs/sg-top'
out.mkdir(exist_ok=True,parents=True)
source=ROOT/'outputs/sg-cs'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
with bpy.data.libraries.load(str(source/'sg-cs.blend'),link=False) as (src,dst):
    dst.collections=['01  Water and steam U tubes','03  Air passages','Water | four low manifolds',
                     'C | salt runs, eight repeats','C | upper and lower side headers',
                     'S | salt runs, eight repeats','S | upper and lower side headers']
water,air,base,original,headers,sruns,sbanks=dst.collections
assert [len(g.objects) for g in dst.collections]==[126,64,8,144,4,144,4]
P=24.6
ROW=2*P
N=48
PITCH=42.
SHORT=6350.
X,Y,Z=np.eye(3)
a=np.arange(N)*2*pi/N
circle=np.stack([np.cos(a),np.sin(a)],axis=1)
round_end=np.stack([12*circle,10*circle])
def material(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=tuple((int(color[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m

salt=material('Salt | amber','f49828')
accent=material('Reference salt tube','ce4715')
metal=material('Side tube sheet','8095a6')
upper=material('Top manifold','247585')

bore=material('Bores','192f41')
ink=material('Type','183348')
def group(name):
    return bpy.data.collections.new(name)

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

def skin(name,rings,col):
    m=len(rings)*N
    j=np.arange(m-N)
    k=j+1-(j%N==N-1)*N
    walls=np.column_stack([j,k,k+N,j+N])
    ends=np.column_stack([k[:N],j[:N],j[:N]+m,k[:N]+m])
    faces=np.vstack([walls,walls[:,::-1]+m,ends,ends[:,::-1]+m-N])
    d=mesh(name,rings.transpose(1,0,2,3).reshape(-1,3),faces.tolist(),col)
    d.materials.append(bore)
    ids=np.arange(len(faces))
    d.polygons.foreach_set('material_index',((ids>=len(walls))&(ids<2*len(walls))).astype('i'))
    d.polygons.foreach_set('use_smooth',ids<2*len(walls))
    return d

def ease(t):
    return t*t*(3-2*t)

def move_mesh(d,dz,above):
    for v in d.vertices:
        if v.co.z>above/1000:v.co.z+=dz/1000
    d.update()

def tree(d,y=0):
    return BVHTree.FromPolygons([v.co+Vector((0,y/1000,0)) for v in d.vertices],[p.vertices[:] for p in d.polygons])

copies={}
def display(src,name,dx=0,short=False):
    c=group(name)
    for o in src.objects:
        d=o.data
        if short:
            if d not in copies:
                cp=d.copy()
                move_mesh(cp,-SHORT,START+350)
                copies[d]=cp
            d=copies[d]
        b=put(c,o.name+' | '+name,d)
        b.location=o.location+Vector((dx/1000,0,0))
    return c

def text_object(g,txt,x,z,size,col=ink):
    d=bpy.data.curves.new(txt,'FONT')
    d.body=txt;d.align_x='CENTER';d.align_y='CENTER';d.size=size/1000
    d.materials.append(col)
    obj=put(g,txt,d,x,0,z)
    obj.rotation_euler.x=pi/2

shots=[]
win=bpy.context.window
def view(title,key,groups,point,eye,w,h=1500,width=1900):
    sc=bpy.data.scenes.new(title) if shots else win.scene
    win.scene=sc;sc.name=title
    for c in groups:sc.collection.children.link(c)
    cam=put(sc.collection,key+' camera',bpy.data.cameras.new(key))
    d=Vector(eye).normalized()
    cam.location=Vector(point)/1000+d*30
    if eye!=(0,0,1):cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=w/1000;cam.data.clip_end=120
    sc.camera=cam
    cam.hide_set(True)
    sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='BLENDER_WORKBENCH';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new(key);sc.world.color=(.923,.948,.965)
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='BOTH';sh.curvature_ridge_factor=1.3
    sh.curvature_valley_factor=1.2;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=width;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.filepath=str(out/(key+'.png'));sc.render.image_settings.file_format='PNG'
    shots.append((sc,key))

START=2372.
TOP=START+7000

def elevations(g):
    zs=[(o.location.z+v.co.z)*1000 for o in {o.data:o for o in g.objects}.values() for v in o.data.vertices]
    return min(zs),max(zs)
crown=elevations(water)[1]
air_top=elevations(air)[1]
assert abs(air_top-TOP-156)<.01
# Normal tube entry, after the U returns. Working dimensions in mm.
BEND_START=np.ceil(crown/10)*10+20
RISE=320.
SHEET=BEND_START+RISE+30
THICK=30.
DECK=SHEET+THICK
RADIUS=9*PITCH/2
CAP=8.
def rings(o):
    return np.array([tuple(v.co) for v in o.data.vertices]).reshape(2,-1,N,3).transpose(1,0,2,3)*1000

def preserved(o):
    r=rings(o)
    idx=int(np.argmin(abs(r[:,0,:,2].mean(axis=1)-(TOP+70))))
    assert abs(r[idx,0,:,2].mean()-TOP-70)<.01
    return r[:idx+1]

# Minimize the largest lateral offset using a shared uniform grid of ports.
profiles={}
residuals=[]
for o in original.objects:
    key=o.name.split(' |')[0]
    if key in profiles:continue
    lower=preserved(o)
    rank=int(key[-2:])-1
    side=-1 if rank<9 else 1
    slot=8-rank if side<0 else rank-9
    x=lower[-1,0,:,0].mean()
    residuals.append(abs(x)-(slot-4)*PITCH)
    profiles[key]=(lower,side,slot)
assert len(profiles)==36
CENTER=round((min(residuals)+max(residuals))/2,3)
assert abs(CENTER-269.9)<.001
def sheet():
    v=[]; f=[]; cache={}
    def pt(x,y,z):
        q=(round(x,6),round(y,6),z)
        if q not in cache:
            cache[q]=len(v)
            v.append(q)
        return cache[q]
    def bridge(a,b):
        for j in range(N):
            k=(j+1)%N
            f.append((a[j],a[k],b[k],b[j]))
    for row in range(8):
        for slot in range(9):
            x=(slot-4)*PITCH
            y=(row-3.5)*ROW
            outer=[];inner=[]
            for z in (SHEET,DECK):
                outer.append([pt(x+PITCH/2*c/max(abs(c),abs(s)),y+ROW/2*s/max(abs(c),abs(s)),z) for c,s in circle])
                inner.append([pt(x+12.35*c,y+12.35*s,z) for c,s in circle])
            bridge(outer[0],inner[0]); bridge(inner[1],outer[1]);bridge(inner[0],inner[1])
            for j in range(N):
                k=(j+1)%N
                p,q=v[outer[0][j]],v[outer[0][k]]
                if any(abs(p[ax]-lim)<1e-5 and abs(q[ax]-lim)<1e-5 for ax,lim in
                       [(0,-RADIUS),(0,RADIUS),(1,-4*ROW),(1,4*ROW)]):
                    f.append((outer[0][k],outer[0][j],outer[1][j],outer[1][k]))
    return mesh('Upper sheet | 72 through holes',v,f,metal)

def chamber():
    v=[];f=[]
    for y in (-4*ROW,4*ROW):
        for r in (RADIUS,RADIUS-CAP):
            for t in np.linspace(0,pi,65):
                v.append([r*cos(t),y,DECK+r*sin(t)])
    for j in range(64):
        for a,b in [(0,130),(130,195),(195,65),(65,0)]:
            f.append((a+j,a+j+1,b+j+1,b+j))
    for j in (0,64):
        cap=(j,j+65,j+195,j+130)
        f.append(cap[::-1] if not j else cap)
    return mesh('Open manifold section',v,f,upper)

tubes=group('Top entry | salt tubes')
sheets=group('Top entry | sheets')
shells=group('Top entry | manifolds')
low=group('Top entry | lower connection')
row=group('Top entry | salt row A')
for o in headers.objects:
    if 'lower' in o.name: low.objects.link(o)
assert len(low.objects)==2
plate=sheet()
hood=chamber()
for s,label in [(-1,'Left'),(1,'Right')]:
    put(sheets,label+' tube sheet',plate,s*CENTER)
    put(shells,label+' salt manifold',hood,s*CENTER)
# Check the plate once in its own coordinates, using all fitted end surfaces.
plate_tree=tree(plate)
water_trees=[tree(d,dy) for d in {o.data for o in water.objects} for dy in (-P,P)]
assert len(water_trees)==28
results=[]
meshes={}
shapes={'A':[],'B':[]}
for key,(path,sign,slot) in profiles.items():
    x=path[-1,0,:,0].mean()
    target=sign*(CENTER+(slot-4)*PITCH)
    dx=target-x
    ext=[]
    for t in np.linspace(0,1,41):
        slope=dx*6*t*(1-t)/RISE
        axis=(X-slope*Z)/hypot(1,slope)
        ext.append(np.array([x+dx*ease(t),0,BEND_START+RISE*t])+round_end@np.array([axis,Y]))
    for z in (SHEET,DECK):
        ext.append(np.array([target,0,z])+round_end@np.array([X,Y]))
    r=np.concatenate([path,ext])
    center=r[:,0].mean(axis=1)
    assert np.all(np.diff(center[:,2])>0) and np.all(np.diff(r[:,:,:,2],axis=0)>-1e-5)
    assert np.max(abs(r[:,:,:,1]))<ROW/2
    d=skin('Salt '+key[2:],r,salt)
    tr=tree(d)
    repeat=key[2]
    for other,prev in shapes[repeat]:
        assert not tr.overlap(prev),(key,other)
    shapes[repeat].append((key,tr))
    assert all(not tr.overlap(w) for w in water_trees),key
    meshes[key]=d
    results.append([repeat,int(key[-2:]),'left' if sign<0 else 'right',slot+1,round(x,2),
                    round(target,2),round(dx,2),round(np.linalg.norm(np.diff(center,axis=0),axis=1).sum(),2)])
for src in original.objects:
    key=src.name.split(' |')[0]
    d=meshes[key]
    ry=src.location.y*1000
    obj=put(tubes,'Salt'+src.name[1:],d,0,ry)
    if abs(ry-P)<.01: row.objects.link(obj)
    # The last two rings of each tube are at the lower and upper sheet faces.
    _,side,slot=profiles[key]
    pos=Vector((side*CENTER,-ry,0))/1000
    last=np.array([tuple(v.co) for v in d.vertices[len(d.vertices)//2-N:len(d.vertices)//2]])
    assert abs(last[:,0].mean()*1000-side*(CENTER+(slot-4)*PITCH))<.001
    origin=Vector(last.mean(axis=0))-pos+Vector((0,0,.001))
    assert plate_tree.ray_cast(origin,Vector((0,0,-1)),.032)[0] is None
    # Check the tube mesh over the actual engagement length at every hole.
    idx=len(d.vertices)//2-2*N
    points=[v.co-pos for v in d.vertices[idx:idx+2*N]]
    quads=[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
    assert not plate_tree.overlap(BVHTree.FromPolygons(points,quads))
assert len({(r[0],r[2],r[3]) for r in results})==36
assert len(tubes.objects)==144 and len(row.objects)==18
for o in air.objects:
    ry=o.location.y*1000
    if not any(abs(ry-r)<.01 for r in (P,3*P)):continue
    q=BVHTree.FromPolygons([v.co+Vector((o.location.x,0,0)) for v in o.data.vertices],
                           [p.vertices[:] for p in o.data.polygons])
    for name,tr in shapes['A' if ry<2*P else 'B']:
        assert not tr.overlap(q),(name,o.name)
assert crown<SHEET and air_top<BEND_START
# Plan projection of every outlet against the actual sheet edges.
outlets=[]
for o in air.objects:
    bounds_x=[(o.location.x+v.co.x)*1000 for v in o.data.vertices]
    outlets.append(min(map(abs,bounds_x))>CENTER-RADIUS and max(map(abs,bounds_x))<CENTER+RADIUS)
assert len(outlets)==sum(outlets)==64
old_height=elevations(headers)[1]
assert abs(old_height-11076)<2

with (out/'lengths.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['pattern','lower_rank','bank','port_from_center','start_x_mm','end_x_mm','offset_mm','length_mm'])
    w.writerows(sorted(results))
print('Crown, start, sheet, deck',crown,BEND_START,SHEET,DECK,flush=True)

# Illustrative restraint belts on the two straight banks of the eight-row
# sample. Derive each envelope from an actual transverse cut of every tube.
STRIP_HEIGHT, STRIP_DEPTH = 96., 8.
BELT_HEIGHT, BELT_DEPTH = 54., 3.
LEVELS = [START + 500 + 1500*i for i in range(5)]
MID=LEVELS[2]
strip_mat=material('Face strips | brushed steel','bdcbd4')
belt_mat=material('Straps | steel','536b81')
clasp_mat=material('Band splice | steel','8598a7')
belts=group('Twin top | straps')
pads=group('Twin top | load-spreading strips')
joins=group('Twin top | illustrative band splices')
belt_groups=[pads,belts,joins]

def transverse_sample(obj):
    # Interpolate rings along a straight run between the two contact ends.
    r=rings(obj)+np.array(obj.location)*1000
    z=r[:,0,:,2].mean(axis=1)
    for i in np.flatnonzero((z[:-1]-MID)*(z[1:]-MID)<0):
        assert min(z[i:i+2])<=START+.01 and max(z[i:i+2])>=TOP-.01
        assert np.allclose(r[i,:,:,:2],r[i+1,:,:,:2],atol=.001)
        cut=r[i].copy()
        cut[:,:,2]=0
        yield cut

cuts=group('Section | open tube ends')
cloud={-1:[],1:[]}
for g in (water,tubes,air):
    for obj in g.objects:
        for r in transverse_sample(obj):
            side=1 if r[0,:,0].mean()>0 else -1
            cloud[side].append(r[0,:,:2])
            d=skin('Exposed tube section',np.array([r-165*Z,r+127*Z]),obj.active_material)
            put(cuts,obj.name+' | exposed',d,0,0,MID)
assert len(cuts.objects)==460
boxes=[]
for side in (-1,1):
    xy=np.vstack(cloud[side])
    boxes.append((xy.min(axis=0),xy.max(axis=0)))
assert np.allclose(boxes[1][0],-boxes[0][1],atol=.001)
half=(boxes[1][1]-boxes[1][0])/2
hx,hy=np.round(half,3)
cx=round(float((boxes[1][1][0]+boxes[1][0][0])/2),3)
assert abs(cx-CENTER)<.01 and cx>hx+STRIP_DEPTH+BELT_DEPTH
assert all(START+STRIP_HEIGHT/2<z<TOP-STRIP_HEIGHT/2 for z in LEVELS)
# Curved corners are tangent to the outside faces of adjacent strips.
corner=18.
ax,ay=hx+STRIP_DEPTH-corner,hy+STRIP_DEPTH-corner
assert np.hypot(hx-ax,hy-ay)<corner
assert ax>hx-12 and ay>hy-12
def band_mesh():
    v=[];f=[]
    for height,r in [(-BELT_HEIGHT/2,corner),(-BELT_HEIGHT/2,corner+BELT_DEPTH),
                     (BELT_HEIGHT/2,corner+BELT_DEPTH),(BELT_HEIGHT/2,corner)]:
        for k,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for t in np.linspace(k*pi/2,(k+1)*pi/2,17):
                v.append([sx*ax+r*cos(t),sy*ay+r*sin(t),height])
    count=len(v)//4
    for j in range(4):
        a=j*count;b=((j+1)%4)*count
        for i in range(count):
            k=(i+1)%count
            f.append((a+i,a+k,b+k,b+i))
    return mesh('Continuous rounded strap',v,f,belt_mat)

def bar(label,x,y,z,mat):
    v=[(i*x/2,j*y/2,k*z/2) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    f=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    return mesh(label,v,f,mat)
band=band_mesh()
front=bar('Front and back strips',2*ax,STRIP_DEPTH,STRIP_HEIGHT,strip_mat)
edge=bar('Side strips',STRIP_DEPTH,2*ay,STRIP_HEIGHT,strip_mat)
lap=bar('Overlap detail',76,4,BELT_HEIGHT,clasp_mat)
rib=bar('Overlap rib',5,2,BELT_HEIGHT-6,belt_mat)
def add_level(z,index,groups):
    strips,wraps,seams=groups
    for side,bank in [(-1,'Left'),(1,'Right')]:
        x=side*cx
        tag=f'{bank} {index} | '
        put(wraps,tag+'strap',band,x,0,z)
        for sign in (-1,1):
            put(strips,tag+('front' if sign==-1 else 'back'),front,x,sign*(hy+STRIP_DEPTH/2),z)
            put(strips,tag+('west' if sign==-1 else 'east'),edge,x+sign*(hx+STRIP_DEPTH/2),0,z)
        y=-(hy+STRIP_DEPTH+BELT_DEPTH)
        put(seams,tag+'lap',lap,x,y-2,z)
        for shift in (-25,25):
            put(seams,tag+'rib',rib,x+shift,y-5,z)
for idx,z in enumerate(LEVELS,1):
    add_level(z,idx,belt_groups)
assert [len(g.objects) for g in belt_groups]==[40,10,30]
# Keep one representative level in the abbreviated assembly.
short_belts=[group('Compact | '+g.name) for g in belt_groups]
add_level(START+(TOP-START-SHORT)/2,'sample',short_belts)
section_belts=[group('Section | '+g.name) for g in belt_groups]
for g,h in zip(belt_groups,section_belts):
    for o in g.objects:
        if abs(o.location.z*1000-MID)<.01:h.objects.link(o)
print('Straight bank half extents',hx,hy,'levels',LEVELS,flush=True)

# Independent guide frame for the eight-row sample. Coordinates in mm.
# The upright shoes are fixed to crossbars, with open ends for vertical slip.
PX,PY=583.,356.
POST=80.
RAIL=60.
BASE_Z=-620.
ROOF=LEVELS[-1]+225
SHOE_H=310.
PLAY=1.5
TRAVEL=100.
steel=material('Columns | slate','40596a')
rail_col=material('Cross rails | blue steel','607e90')
edge_col=material('Gussets | light slate','8da6b6')
runner=material('Sliding faces | ochre','df982e')
bracket=material('Backing blocks','758995')
head=material('Foot hardware','364656')
columns=group('Frame | posts and feet')
braces=group('Frame | rear and end braces')
rails=group('Frame | five cross frames')
supports=group('Frame | fixed slide backings')
shoes=group('Frame | guide faces')
frame=[columns,braces,rails,supports,shoes]
stock={}
def member(g,name,center,size,mat,rad=1.8):
    key=tuple(size)+(mat.name,)
    if key not in stock:
        stock[key]=bar(name,*size,mat)
    o=put(g,name,stock[key],*center)
    if rad:
        bevel=o.modifiers.new('Edge highlights','BEVEL')
        bevel.width=rad/1000;bevel.segments=2
        bevel.harden_normals=True
    return o

def diagonal(name,a,b):
    d=Vector(b)-Vector(a)
    o=member(braces,name,(Vector(a)+Vector(b))/2,(34,34,d.length),rail_col)
    o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    return o

for sx in (-1,1):
    for sy in (-1,1):
        x,y=sx*PX,sy*PY
        corner=('Left ' if sx<0 else 'Right ')+('front' if sy<0 else 'rear')
        member(columns,corner+' | column',(x,y,(BASE_Z+ROOF+18)/2),
               (POST,POST,ROOF-BASE_Z-18),steel,3)
        member(columns,corner+' | cap',(x,y,ROOF+4),(86,86,8),edge_col)
        member(columns,corner+' | foot',(x,y,BASE_Z+9),(196,178,18),edge_col)
        for i in (-66,66):
            for j in (-58,58):
                member(columns,corner+' | anchor head',(x+i,y+j,BASE_Z+25),(23,23,14),head,3)

# Put diagonal bracing only behind the bank and outside the tube planes.
# Below the lowest guide keep both ends clear of the lower tube fan.
spans=[BASE_Z+70,(BASE_Z+LEVELS[0])/2,*LEVELS]
for j,(a,b) in enumerate(zip(spans,spans[1:])):
    s=1 if j%2 else -1
    diagonal('Rear diagonal',(s*(PX-37),PY,a+42),(-s*(PX-37),PY,b-42))
    if j>=2:
        for sign in (-1,1):
            diagonal('End diagonal',(sign*PX,s*(PY-38),a+42),(sign*PX,-s*(PY-38),b-42))

BX=hx+STRIP_DEPTH+BELT_DEPTH
BY=hy+STRIP_DEPTH+BELT_DEPTH
SHOE_T=10.
SHOE_W=55.
rail_inner=PY-RAIL/2
cross=PX-RAIL/2
def fixed_pad(tag,axis,sign,along,contact,wall,z):
    near=contact+sign*PLAY
    rear=near+sign*SHOE_T
    depth=sign*(wall-rear)
    assert depth>0
    def orient(v,w):return (v,w) if axis==0 else (w,v)
    # Pad and backing are flush. All four directions are open vertically.
    member(shoes,tag+' | runner',(*orient((near+rear)/2,along),z),
           (*orient(SHOE_T,SHOE_W),SHOE_H),runner,1.2)
    member(supports,tag+' | fixed slide',(*orient((wall+rear)/2,along),z),
           (*orient(depth,SHOE_W-6),SHOE_H-8),bracket,1.2)
    assert abs(near-contact-sign*PLAY)<1.e-6

for j,z in enumerate(LEVELS,1):
    tag=f'Level {j}'
    for sy in (-1,1):
        member(rails,tag+' | long rail',(0,sy*PY,z),(2*PX-POST,RAIL,78),rail_col)
    for sx in (-1,0,1):
        length=2*PY-(POST if sx else RAIL)
        member(rails,tag+' | cross tie',(sx*PX,0,z),(RAIL,length,78),rail_col)
    for side in (-1,1):
        x=side*cx
        t=tag+(' | left' if side<0 else ' | right')
        for s in (-1,1):
            # Centered side guides. Split the front and rear contacts around
            # the strap splice so that the splice can pass either way.
            fixed_pad(t,0,s,0,x+s*BX,side*(cross if side==s else RAIL/2),z)
            for offset in (-95,95):
                fixed_pad(t,1,s,x+offset,s*BY,s*rail_inner,z)

assert len(shoes.objects)==len(supports.objects)==60 and len(rails.objects)==25
assert 95-SHOE_W/2>76/2 and 95+SHOE_W/2<ax
assert (cx-BX)>RAIL/2 and (SHOE_H-BELT_HEIGHT)/2>TRAVEL
assert LEVELS[0]-SHOE_H/2>START and LEVELS[-1]+SHOE_H/2<TOP
# Check fixed frame vs modeled surfaces with bounding envelopes. Contact-zone
# material is bounded by the measured rectangles, including strap and lap.
bpy.context.view_layer.update()
def extents(o):
    pts=np.array([tuple(o.location+o.rotation_euler.to_matrix() @ Vector(v)) for v in o.bound_box])*1000
    return pts.min(axis=0),pts.max(axis=0)
def envelope(g):
    boxes=[extents(o) for o in g.objects]
    return np.min([b[0] for b in boxes],axis=0),np.max([b[1] for b in boxes],axis=0)
def apart(a,b):
    return np.any(a[1]<b[0]-.01) or np.any(b[1]<a[0]-.01)
all_tubes=[o for g in (water,air,tubes) for o in g.objects]
tube_y=max(abs(v) for o in all_tubes for v in np.array(extents(o))[:,1])
assert tube_y<PY-POST/2
limits=[envelope(g) for g in (base,low,sheets,shells)]
for g in frame:
    for o in g.objects:
        box=extents(o)
        assert all(apart(box,b) for b in limits),o.name
        if box[0][2]<START or box[1][2]>TOP:
            assert box[0][1]>tube_y or box[1][1]<-tube_y,o.name
        else:
            for sx in (-1,1):
                tube_box=(np.array([sx*cx-hx,-hy,START]),np.array([sx*cx+hx,hy,TOP]))
                assert apart(box,tube_box),o.name
# Bounding boxes cover all intermediate strap positions in the vertical sweep.
fixed_boxes=[(o.name,extents(o)) for g in frame for o in g.objects]
for g in belt_groups:
    for obj in g.objects:
        bottom,top=extents(obj)
        swept=(bottom-TRAVEL*Z,top+TRAVEL*Z)
        for name,box in fixed_boxes:
            assert apart(swept,box),(obj.name,name)

core=[tubes,water,air,base,low,shells,sheets]
assembly=core+belt_groups
cut=group('One water row behind the salt')
for o in water.objects:
    if abs(o.location.y*1000-ROW)<.01:cut.objects.link(o)
arow=group('Air outlets in row A')
for o in air.objects:
    if abs(o.location.y*1000-P)<.01:arow.objects.link(o)
assert len(cut.objects)==14 and len(arow.objects)==8
view('01   Top manifolds | eight rows','top',assembly,(0,0,10100),(.46,-1,.33),2020,1660,1850)
view('02   Front section | one row','section',[row,cut,arow,shells,sheets],(0,0,10045),(0,-1,0),1670,1720,1700)
view('03   Upper offsets | salt only','offsets',[row,shells,sheets],(0,0,10423),(0,-1,0),1190,1300,2040)
view('04   Tube sheets | covers lifted off','ports',[tubes,sheets,water,air],(0,0,DECK),(0,0,1),1110,1070,2000)
shots[-1][0].camera.data.clip_end=30.27
view('05   Plan | both manifolds','plan',assembly,(0,0,SHEET),(0,0,1),1110,1070,2000)
shots[-1][0].camera.data.clip_end=30.25
# In this projection the lower region is excluded by using the top
# surfaces of the air passages as a transverse cut through the sample.
outlet_cut=group('Air outlet planes')
for o in air.objects:
    rr=rings(o)
    rr[0]=rr[-1]-Z*50
    put(outlet_cut,o.name+' cut',skin('Air outlet',rr,o.active_material),o.location.x*1000,o.location.y*1000,0)
outline=group('Projected sheet edges')
for face in [-1,1]:
    for j,x in enumerate([face*(CENTER-RADIUS),face*(CENTER+RADIUS)]):
        v=[(x+u,y,air_top+z) for z in (2,5) for y in (-4*ROW,4*ROW) for u in (-1.6,1.6)]
        faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
        put(outline,'Sheet edge',mesh('Projected edge',v,faces,upper))
view('06   Outlet plan | projected sheet edges','airplan',[outlet_cut,outline],(0,0,air_top),(0,0,1),1110,1070,2000)
view('07   Under the sheets | water hidden','under',[sheets,shells,air,tubes],(0,0,10050),(.58,-1,-.64),1980,1760,1750)
view('08   Full height | eight rows','full',assembly+frame,(245,0,5030),(.37,-1,.08),12600,2670,920)
view('09   Lower end | spread legs','lower',assembly+frame,(160,0,900),(.32,-1,.23),3950,1570,1900)
compact=[display(g,'Compact | '+g.name,0,True) for g in core]+short_belts
view('10   Assembly | shortened middle','bundle',compact,(260,0,1875),(.39,-1,.22),5900,2480,1690)
compare=[]
titles=group('Layout captions')
for dx,title,groups in [(-3270,'C   /   Same side',[original,headers]),(0,'S   /   Opposite sides',[sruns,sbanks]),
                        (3130,'Twin top manifolds',[tubes,low,shells,sheets])]:
    text_object(titles,title,dx,5050,171)
    for g in groups+[air,water,base]:
        compare.append(display(g,title+' | '+g.name,dx,True))
for g in short_belts:
    compare.append(display(g,'Twin | '+g.name,3130))
view('11   Three alternatives | shortened middle','three',compare+[titles],(100,0,2180),(0,-1,0),9750,1640,2400)
view('12   Straps | two banks in section','straps',[cuts]+section_belts,(0,0,MID),(.43,-1,.76),1350,1270,2000)
view('13   Load strips | outer strap hidden','strips',[cuts,section_belts[0]],(0,0,MID),(.43,-1,.76),1350,1270,2000)
view('14   Bundle section | plan','cross',[cuts]+section_belts,(0,0,MID),(0,0,1),1110,1080,2000)
view('15   Full contact length | five levels','levels',assembly+frame,(0,0,MID),(.46,-1,.09),7550,2540,930)
single=group('Section | right bank alone')
for o in cuts.objects:
    if o.data.vertices[0].co.x>0:single.objects.link(o)
assert len(single.objects)==230
right=[single]
for g in section_belts:
    rg=group('Single bank | '+g.name)
    for o in g.objects:
        if o.location.x>0:rg.objects.link(o)
    right.append(rg)
view('16   One bundle | band detail','detail',right,(cx,0,MID),(.56,-1,.66),768,1690,1800)
# Show how the four strips sit underneath the band in an exploded copy.
parts=group('Exploded view | displaced hardware')
for idx,g in enumerate(right[1:]):
    for o in g.objects:
        b=put(parts,'Exploded | '+o.name,o.data)
        b.location=o.location.copy()
        if idx==0:
            b.location+=Vector((o.location.x-cx/1000,o.location.y,0)).normalized()*.084
        else:
            b.location.z+=.252
view('17   Exploded view | strap and four strips','exploded',[single,parts],
     (cx,0,MID+65),(.58,-1,.59),950,1660,1920)
# A short length of post at each corner keeps the transverse detail open.
detail_frame=group('Detail | fixed guide frame')
for g in (rails,supports,shoes):
    for o in g.objects:
        if abs(o.location.z*1000-MID)<.01:detail_frame.objects.link(o)
for sx in (-1,1):
    for sy in (-1,1):
        member(detail_frame,'Column section',(sx*PX,sy*PY,MID),(POST,POST,405),steel)
view('18   Guide frame | one level','frame',[cuts,detail_frame]+section_belts,(0,0,MID),(.42,-1,.85),1760,1450,2020)
view('19   Guide frame | plan','frameplan',[cuts,detail_frame]+section_belts,(0,0,MID),(0,0,1),1420,1260,1920)
view('20   Frame | bundle removed','skeleton',frame,(0,0,4240),(.58,-1,.12),11100,2430,840)
view('21   Frame | pair of levels','pair',assembly+frame,(0,0,MID+750),(.53,-1,.22),2760,2020,1760)
# Remove the front transverse rail and show the front guides in section.
detail=group('Detail | outer guide pair')
for o in detail_frame.objects:
    if o.location.x>0 and o.location.y<-.22 and 'Level' in o.name:detail.objects.link(o)
view('22   Slide | nominal position','slide',right+[detail],(cx,-56,MID+36),(.95,-1,.33),885,1440,1810)
raised=[]
for g in right:
    dup=group('Raised | '+g.name)
    for obj in g.objects:
        obj2=obj.copy();dup.objects.link(obj2)
        obj2.location.z+=TRAVEL/1000
    raised.append(dup)
view('23   Slide | raised sample','raised',raised+[detail],(cx,-56,MID+36),(.95,-1,.33),885,1440,1810)
# Matched elevation views show motion against the same fixed corner guides.
travel_groups=[]
caption_group=group('Slide comparison | labels')
for dx,dz,txt in [(-365,0,'Centered'),(365,TRAVEL,'Raised 100 mm')]:
    for g in right+[detail]:
        h=display(g,txt+' | '+g.name,dx-cx)
        if g!=detail:
            for o in h.objects:o.location.z+=dz/1000
        travel_groups.append(h)
    text_object(caption_group,txt,dx,MID+353,51)
view('24   Compare | vertical travel','travel',travel_groups+[caption_group],
     (0,0,MID+63),(.46,-1,0),1510,950,1980)
for sc,key in shots:
    win.scene=sc
    if '--build-only' not in sys.argv:
        bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[17][0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=150
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,0,MID/1000);sp.region_3d.view_distance=1.8
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
lengths=[rec[-1] for rec in results]
metrics=dict(frame=dict(levels_mm=LEVELS,posts=4,guide_faces=len(shoes.objects),
             guides_per_bank_per_level=6,nominal_gap_mm=PLAY,face_height_mm=SHOE_H,
             checked_vertical_shift_mm=[-TRAVEL,TRAVEL],guide_end_margin_mm=(SHOE_H-BELT_HEIGHT)/2-TRAVEL,
             post_centers_mm=[PX,PY],base_z_mm=BASE_Z),straps=dict(bank_size_mm=[float(2*hx),float(2*hy)],elevations_mm=LEVELS,
             wraps=len(belts.objects),spreaders=len(pads.objects),strap_height_mm=BELT_HEIGHT,
             strap_thickness_mm=BELT_DEPTH,strip_height_mm=STRIP_HEIGHT,strip_depth_mm=STRIP_DEPTH,
             center_gap_mm=round(float(2*(cx-hx-STRIP_DEPTH-BELT_DEPTH)),2)),salt_tubes=len(tubes.objects),water_tubes=len(water.objects),air_outlets=len(air.objects),
             rows=8,ports_per_sheet=72,hole_pitch_mm=PITCH,row_pitch_mm=ROW,sheet_centers_mm=[-CENTER,CENTER],
             max_offset_mm=max(abs(r[-2]) for r in results),sheet_width_mm=2*RADIUS,
             height_reduction_mm=round(old_height-DECK-RADIUS,1),central_gap_mm=round(2*(CENTER-RADIUS),1),projected_outlets_under_sheets=int(sum(outlets)),
             air_outlet_to_sheet_mm=round(SHEET-air_top,1),crown_to_sheet_mm=round(SHEET-crown,1),
             salt_length_mm=dict(min=min(lengths),max=max(lengths),mean=round(np.mean(lengths),2)),
             upper_centerlines_rising=True,checked_intersections=[],views=[k for _,k in shots])
(out/'checks.json').write_text(json.dumps(metrics,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'sg-top.blend'),compress=True)

captions=[
    ('Top manifolds','The two open-ended manifold sections sit above the blue water and steam returns. Each sheet receives 72 amber salt tubes.'),
    ('One row','One salt row and its air passages are in front of one adjacent water and steam row. The upper offsets begin above the highest blue U-bend.'),
    ('Upper offsets','Nine tubes on each side move at most 27.6 mm sideways. Each enters a horizontal sheet vertically.'),
    ('Port pattern','The shells are hidden to show the two arrays of 9 × 8 holes at 42 mm by 49.2 mm pitch.'),
    ('Plan view','Looking down at the two shells. The clear distance between the sheet edges is 161.8 mm.'),
    ('Air outlets','The four vertical lines mark the edges of the two sheets projected onto the outlet plane. All 64 air outlets lie under the sheets.'),
    ('From below','The blue tubes are hidden to reveal the green air outlets. The vertical distance to the sheets is 1,022 mm.'),
    ('Full assembly','The full 7 m contact section and the common lower salt connection are shown at true proportions.'),
    ('Lower spread','The salt tubes follow the spreading water and steam tubes toward the original lower manifolds.'),
    ('Compact view','This display copy omits 6.35 m of straight tubing. One of five strap levels is shown.'),
    ('Three layouts','The C, S and twin top layouts share a lower assembly. All omit 6.35 m of tubing. One strap level represents the five on the twin top version.')]
captions.extend([
    ('Strapped banks','Two independent straps around the actual tube profiles. The straight tubes are cut short to reveal their cross sections.'),
    ('Load strips','The straps are hidden to show the four bearing strips around each bank.'),
    ('Section plan','The two straps leave the central space between the banks open.'),
    ('Five levels','The five pairs of straps lie entirely within the 7 m straight contact region.'),
    ('One bank','The darker strap wraps around four silver strips. The small overlap represents a splice. Its fastening method is open.'),
    ('Exploded view','For clarity, the band is lifted 252 mm and each bearing strip is moved 84 mm away from the tubes. These displacements apply only to this view.')])
captions.extend([
    ('Guide frame','Each bank has six fixed ochre guide faces. The front and rear pairs clear the band splice. The posts and tubes are cut short for this detail.'),
    ('Guide plan','The center tie carries the inner guides. Separate slides allow each bank to move vertically.'),
    ('Bare frame','Four columns, rear and end diagonals and five cross frames. The open lower sides leave room for the water and steam spread and the lower salt manifold.'),
    ('Two levels','The frame stays outside the tube banks. The guide faces are open at the top and bottom.'),
    ('Slide at center','The foreground rail is hidden to reveal the two fixed faces on the near side of the right bank. Compare with the next view.'),
    ('Slide raised','The tube and strap sample is shown 100 mm higher, with the fixed guides in the same position. This is a geometric illustration of relative motion.'),
    ('Compare travel','The foreground rail is hidden. Both pairs of fixed guides are at the same height. Only the right-hand tube and band sample has been lifted.')])
assert len(shots)==len(captions)
links=''.join(f'<a href="#{key}" data-key="{key}" data-text="{desc}"><small>{i:02}</small> {name}</a>'
              for i,((sc,key),(name,desc)) in enumerate(zip(shots,captions),1))
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Twin top manifolds | Steam generator</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:22px 3vw;max-width:1430px;color:#183347;font:16px/1.45 system-ui,sans-serif}a{color:#0d666a;text-underline-offset:4px}header{display:flex;gap:20px;align-items:center;flex-wrap:wrap}h1{font-size:clamp(22px,3vw,33px);margin:0 auto 0 0;letter-spacing:-.035em}
main{display:grid;grid-template-columns:205px 1fr;gap:22px;margin:22px 0}nav{display:grid;gap:1px;max-height:74vh;overflow-y:auto;align-content:start}nav a{color:inherit;padding:6px;text-decoration:none;border-radius:5px}small{margin-right:8px;opacity:.75}nav a:hover{background:#eaf4f4}nav a[aria-current=true]{background:#166369;color:white}
img{width:100%;height:67vh;object-fit:contain;display:block;background:#f6f9fb}figure{margin:0}figcaption{margin-top:10px}footer{border-top:1px solid #b2c8cb;color:#486173;font-size:14px;padding:12px 0}
@media(max-width:770px){main{display:block}nav{display:flex;overflow:auto;white-space:nowrap;margin-bottom:14px}img{height:53vh}}
</style>
<header><h1>Twin top salt manifolds</h1><a href="sg-top.blend">Blender model</a><a href="lengths.csv">Tube lengths</a></header>
<main><nav>__VIEWS__</nav><figure><a id="zoom" href="frame.png"><img src="frame.png" alt="Lateral guides at a strap level"></a><figcaption></figcaption></figure></main>
<footer>Use the arrow keys to change views. Click a rendering to enlarge it. This study shows undeformed geometry. The frame and guides illustrate placement only. Contact loads, stiffness and thermal movement have not been calculated.</footer>
<script>
const views=[...document.querySelectorAll('nav a')],img=document.querySelector('img');let i=0;
function show(){i=location.hash?Math.max(0,views.findIndex(a=>a.hash===location.hash)):17;const a=views[i];
views.forEach(v=>v.setAttribute('aria-current',String(v===a)));img.src=document.getElementById('zoom').href=a.dataset.key+'.png';img.alt=a.textContent;document.querySelector('figcaption').textContent=a.dataset.text;
if(innerWidth<=770)a.parentElement.scrollLeft=a.offsetLeft-15;else a.parentElement.scrollTop=a.offsetTop-a.parentElement.offsetTop-135}
addEventListener('hashchange',show);addEventListener('keydown',e=>{if(['ArrowRight','ArrowLeft'].includes(e.key)){
e.preventDefault();location.hash=views[(i+views.length+(e.key==='ArrowRight'?1:-1))%views.length].hash}});show();
</script></html>"""
if '--build-only' not in sys.argv:
    (out/'index.html').write_text(html.replace('__VIEWS__',links))
