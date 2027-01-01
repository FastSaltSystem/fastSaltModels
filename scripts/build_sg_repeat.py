"""Repeating paired banks with a center air barrier. Run after build_sg_top.py."""
import bpy
import bmesh
import sys
from pathlib import Path
from mathutils import Vector
import numpy as np
from math import pi, sin, cos
import json

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'outputs/sg-top'
out=ROOT/'outputs/sg-repeat'
out.mkdir(exist_ok=True,parents=True)
cfg=json.loads((source/'checks.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
with bpy.data.libraries.load(str(source/'sg-top.blend'),link=False) as (src,dst):
    dst.collections=['Section | open tube ends','Top entry | salt tubes','01  Water and steam U tubes',
                     '03  Air passages','Water | four low manifolds','Top entry | lower connection',
                     'Top entry | sheets','Top entry | manifolds']
cut,salt,water,air,base,lower,sheets,hoods=dst.collections
assert [len(g.objects) for g in dst.collections]==[460,144,126,64,8,2,2,2]
def material(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=tuple((int(color[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m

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

def bar(label,x,y,z,mat):
    v=[(i*x/2,j*y/2,k*z/2) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
    f=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    return mesh(label,v,f,mat)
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

def extents(o):
    pts=np.array([tuple(o.location+o.rotation_euler.to_matrix() @ Vector(v)) for v in o.bound_box])*1000
    return pts.min(axis=0),pts.max(axis=0)
def envelope(g):
    boxes=[extents(o) for o in g.objects]
    return np.min([b[0] for b in boxes],axis=0),np.max([b[1] for b in boxes],axis=0)
def band_mesh(x,y,mat):
    corner=18.
    ax,ay=x-corner,y-corner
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
    return mesh('Continuous rounded strap',v,f,mat)

green=material('Center air barrier','4caa94')
mint=material('Joint closure at air entry','98d6c4')
blue=material('Individual pair bands','264967')
copper=material('Group tie','c86b34')
silver=material('Load strips','b7cad8')
steel=material('Posts','394f66')
rail=material('Longitudinal rails','668ca1')
shoe=material('Slide faces','f3b739')
seat=material('Slide brackets','869cad')
START,TOP=2372.,9372.
LEVELS=cfg['frame']['levels_mm']
MID=LEVELS[2]
BELT_HEIGHT,BELT_DEPTH=54.,3.
PLAY,SHOE_H,TRAVEL=1.5,310.,100.
ROW=cfg['row_pitch_mm']
PITCH=9*ROW
COUNT=4
ys=[(j-(COUNT-1)/2)*PITCH for j in range(COUNT)]
# Use the actual outermost water rows and the measured straight tube profiles.
bpy.context.view_layer.update()
lo,hi=envelope(cut)
np.testing.assert_allclose(lo[:2],-hi[:2],atol=.002)
X,Y=np.round(hi[:2],2)
G=round(min(extents(o)[0][0] for o in cut.objects if extents(o)[0][0]>0),2)
assert abs(G-98)<.01 and abs(X-441.8)<.01 and abs(Y-208.8)<.01
assert abs(envelope(base)[1][1]*2-PITCH)<.01
D=8.
B=D+BELT_DEPTH
BX,BY=X+B,Y+B
gap=round(PITCH-2*BY,3)
HY=ys[-1]+BY
GX,GY=BX+B,HY+B
assert 0<gap<5
assert abs(HY+gap/2-PITCH*COUNT/2)<.001
# Build display sections from the existing cut tube profiles.
def copies(src,dst,y,tag):
    for o in src.objects:
        q=o.copy()
        dst.objects.link(q)
        q.name=tag+' | '+o.name
        q.location.y+=y/1000

def block(g,label,x,y,z,w,d,h,m):
    return member(g,label,(x,y,z),(w,d,h),m,0)

def barrier(g,y,a,b,tag):
    block(g,tag+' | closed center',0,y,(a+b)/2,2*G,2*Y,b-a,green)

def closure(g,y,z):
    block(g,'Joint | inlet closure',0,y,z+40,2*X,PITCH-2*Y,80,mint)

pair_band=band_mesh(X+D,Y+D,blue)
group_band=band_mesh(BX+D,HY+D,copper)
def pair(y,z,tag,bands,bearings):
    put(bands,tag+' | common band',pair_band,0,y,z)
    for s in (-1,1):
        block(bearings,tag+' | across both banks',0,y+s*(Y+D/2),z,2*(X-10),D,96,silver)
        block(bearings,tag+' | outside bearing',s*(X+D/2),y,z,D,2*(Y-10),96,silver)

def tie(z,g):
    put(g,'Four pairs | perimeter tie',group_band,0,0,z)
    for s in (-1,1):
        block(g,'Bearing | longitudinal',s*(BX+D/2),0,z,D,2*(HY-10),54,silver)
        block(g,'Bearing | end',0,s*(HY+D/2),z,2*(BX-10),D,54,silver)
    for y in joins:
        block(g,'Bearing | between pairs',0,y,z,2*(X-10),gap,54,silver)

joins=[(y+t)/2 for y,t in zip(ys,ys[1:])]
slice_tubes=group('Section | four pairs')
slice_barriers=group('Section | four center inserts')
bands=group('Section | four common bands')
bearing=group('Section | load strips')
tied=group('Section | perimeter tie and spacers')
for j,y in enumerate(ys,1):
    tag='Pair '+str(j)
    copies(cut,slice_tubes,y,tag)
    barrier(slice_barriers,y,lo[2],hi[2],tag)
    pair(y,MID,tag,bands,bearing)
tie(MID,tied)
section=[slice_tubes,slice_barriers,bands,bearing]
single=group('One section | two banks with insert')
copies(cut,single,0,'One pair')
barrier(single,0,lo[2],hi[2],'One pair')
pair(0,MID,'Pair',single,single)
# Each upright stands beyond the tube sheet ends. Side rails are optional.
PX=583.
PY=GY+138.
REACH=LEVELS[-1]+225
def supports(zs,bottom,top,title):
    posts=group(title+' | end posts and ties')
    ends=group(title+' | end guides')
    side=group(title+' | optional side rails and guides')
    for s in (-1,1):
        for t in (-1,1):
            member(posts,'Post',(s*PX,t*PY,(bottom+top)/2),(80,80,top-bottom),steel)
            if bottom<0:
                member(posts,'Foot',(s*PX,t*PY,bottom-9),(196,178,18),seat)
        for z in zs:
            member(posts,'End crossbar',(0,s*PY,z),(2*PX-80,60,78),rail)
            member(side,'Side rail',(s*PX,0,z),(60,2*PY-80,78),rail)
            def pad(g,axis,along,face,wall):
                mid=face+PLAY+5
                back=mid+5
                assert wall>back
                def xy(a,b):
                    return (a,b) if axis==0 else (b,a)
                member(g,'Slide face',(*xy(s*mid,along),z),(*xy(10,62),SHOE_H),shoe)
                member(g,'Backing',(*xy(s*(wall+back)/2,along),z),
                       (*xy(wall-back,56),SHOE_H-8),seat)
            for x in (-270,270):
                pad(ends,1,x,GY,PY-30)
            for y in ys:
                pad(side,0,y,GX,PX-30)
    return [posts,ends,side]

fixed=supports([MID],MID-190,MID+190,'Section')
# A low cut exposes the closures at the base of the straight section.
inlet=group('Section | joint closures at inlet')
for y in joins:closure(inlet,y,lo[2])
view('01   Four pairs | common tie','repeat',section+[tied],(0,0,MID),(.98,-.42,.91),2390,1440,2230)
view('02   One pair | center insert','one',[single],(0,0,MID),(.40,-1,.86),1230,1380,1910)
view('03   Four pairs | local bands only','local',section,(0,0,MID),(.98,-.42,.91),2390,1440,2230)
view('04   Inlet | closure strips','inlet',section+[inlet,tied],(0,0,MID),(1,-.26,-1.7),2210,1350,2130)
view('05   End frames only | no side rails','ends',section+[tied]+fixed[:2],(0,0,MID),(1,-.32,.96),2880,1460,2210)
view('06   End frames and side rails','guided',section+[tied]+fixed,(0,0,MID),(1,-.32,.96),2880,1460,2210)
view('07   Guide positions | plan','plan',section+[tied]+fixed,(0,0,MID),(0,0,1),2380,2170,1510)
# Repeat the full paths and leave every drilled hole where it was.
# Only the outside edges of the two salt sheets and their shells are extended.
banks=[]
for src,label in zip([water,salt,air,base,lower,sheets,hoods],
                     ['Water U tubes','Salt paths','Air tubes','Lower water and steam','Salt outlet','Upper sheets','Upper shells']):
    dst=group('Assembly | '+label)
    banks.append(dst)
    for o in src.objects:
        m=o.data
        if src in (lower,sheets,hoods):
            m=m.copy()
            n=0
            for v in m.vertices:
                if abs(abs(v.co.y*1000)-4*ROW)<.002:
                    v.co.y*=9/8
                    n+=1
            assert n
            m.update()
        for j,y in enumerate(ys,1):
            q=put(dst,str(j)+' | '+o.name,m)
            q.location=o.location+Vector((0,y/1000,0))

barriers=group('Assembly | central barriers and joint closures')
wraps=group('Assembly | local bands')
pads=group('Assembly | local bearings')
links=group('Assembly | common ties and packers')
for j,y in enumerate(ys,1):
    barrier(barriers,y,START,TOP,str(j))
    for z in LEVELS:pair(y,z,str(j),wraps,pads)
for y in joins:closure(barriers,y,START)
for z in LEVELS:tie(z,links)
frame=supports(LEVELS,-602,REACH,'Assembly')
stack=banks+[barriers,wraps,pads,links]
view('08   Four pairs | full height','full',stack+frame,(192,0,5060),(.95,-.46,.13),12300,2630,1100)
view('09   Two strap levels | end frames only','span',stack+frame[:2],(0,0,MID+750),(1,-.26,.24),3250,1700,2070)
view('10   Two strap levels | guided','rails',stack+frame,(0,0,MID+750),(1,-.26,.24),3250,1700,2070)
view('11   Inside the pair | tubes hidden','inside',[barriers,wraps,pads,links]+frame[:2],(0,0,MID+750),(1,-.44,.22),3340,1710,2110)
view('12   Four pairs | upper manifolds','upper',stack+frame,(0,0,9900),(1,-.49,.53),3430,1620,2050)
# Split outlet. Keep the upper and formed sections and lower the nine
# right-hand elbows as a set. Rotate the resulting part onto the left.
split=group('Split | mirrored salt paths')
outlets=group('Split | lower outlets')
lower_sample=group('Split | one row')
fixed_web=group('Split | fixed center posts')
sleeves=group('Split | moving hollow inserts')
mouth=group('Split | bottom air closures')
web_color=material('Fixed spine','93402f')
plate_color=material('Tube sheets','8095a6')
outlet_color=material('Lower salt chambers','ad5024')
PW,PL=40.,160.
SX,SY=PW/2+PLAY,PL/2+PLAY
assert min(58.1,28.8)>PW/2
def insert(dst,y,a,b):
    for sign in (-1,1):
        block(dst,'Moving insert | cheek',sign*(G+SX)/2,y,(a+b)/2,G-SX,2*Y,b-a,green)
        block(dst,'Moving insert | bridge',0,y+sign*(Y+SY)/2,(a+b)/2,2*SX,Y-SY,b-a,green)

POST_TOP=TOP-250
CAP=12.
assert TOP-CAP-TRAVEL>POST_TOP
for y in ys:
    # A blind pocket prevents a straight path through the guide slot.
    block(fixed_web,'Fixed web | upright',0,y,(POST_TOP-602)/2,PW,PL,POST_TOP+602,web_color)
    block(fixed_web,'Foot below both lower sheets',0,y,-611,195,246,18,steel)
    insert(sleeves,y,START,TOP-CAP)
    block(sleeves,"Closed top of sliding insert",0,y,TOP-CAP/2,2*G,2*Y,CAP,green)
for y in joins:closure(mouth,y,START)
def path(o):
    return np.array([v.co[:] for v in o.data.vertices]).reshape(2,-1,48,3)*1000
def signature(c):
    return tuple(np.round(c,2).ravel())
def abc(data):
    return np.array([tuple(v.co) for v in data.vertices]).reshape(2,-1,48,3)[0].mean(axis=1)*1000
families={}
before=set()
after={}
for o in salt.objects:
    tag=o.name.split(' |')[0]
    if tag in families:continue
    r=path(o)
    c=r[0].mean(axis=1)
    before.add(signature(c))
    if c[-1,0]<0:continue
    # Find the end of the 80 mm radius turn and the long straight riser.
    i=int(np.argmax(np.diff(c[:50,2])))+1
    assert i==39 and abs(c[i,2]-1064)<.01
    r[:,:i,:,2]-=9*42
    c=r[0].mean(axis=1)
    sig=signature(c)
    if sig not in after:
        d=o.data.copy()
        d.vertices.foreach_set('co',(r/1000).astype('f').ravel())
        d.update()
        after[sig]=d
    families[tag]=after[sig]
assert len(before)==26 and len(after)==13 and len(families)==18
for o in salt.objects:
    tag=o.name.split(' |')[0]
    if tag not in families:continue
    for j,y in enumerate(ys,1):
        for s in (-1,1):
            tube=put(split,f'{j} | {tag} | side {s}',families[tag],0,y+1000*o.location.y,0)
            if s<0:tube.rotation_euler.z=pi
            if j==1 and abs(o.location.y*1000+172.2)<.01:lower_sample.objects.link(tube)
assert len(split.objects)==576 and len(lower_sample.objects)==18

# A nine-port sheet and a half-round chamber for each lower outlet.
N=48
INC=pi/90
circle=[(cos(t),sin(t)) for t in np.arange(N)*2*pi/N]
def half_header():
    v=[];f=[];lookup={}
    def point(y,z,depth):
        t=(round(y,6),round(z,6),depth)
        if t not in lookup:
            lookup[t]=len(v)
            v.append([1100+depth,y,z-depth*np.tan(INC)])
        return lookup[t]
    def bridge(a,b):
        for j in range(N):
            k=(j+1)%N
            f.append([a[j],a[k],b[k],b[j]])
    for row in range(8):
        y=(row-3.5)*ROW
        for level in range(9):
            z=80+42*level
            outer=[];inner=[]
            for depth in (0,30):
                outer.append([point(y+(ROW if (row==0 and c<0 or row==7 and c>0) else ROW/2)*c/max(abs(c),abs(s)),
                                    z+21*s/max(abs(c),abs(s)),depth) for c,s in circle])
                inner.append([point(y+12.35*c,z+12.35*s/cos(INC),depth) for c,s in circle])
            bridge(outer[0],inner[0]);bridge(inner[1],outer[1]);bridge(inner[0],inner[1])
            for j in range(N):
                k=(j+1)%N
                p,q=v[outer[0][j]],v[outer[0][k]]
                if any(abs(p[ax]-lim)<1e-5 and abs(q[ax]-lim)<1e-5 for ax,lim in
                       [(1,-PITCH/2),(1,PITCH/2),(2,59),(2,437)]):
                    f.append([outer[0][k],outer[0][j],outer[1][j],outer[1][k]])
    plate=mesh('Split | 72 holes',v,f,plate_color)
    v=[];f=[]
    for y in (-PITCH/2,PITCH/2):
        for rad in (189,179):
            for t in np.linspace(0,pi,65):
                v.append([1130+rad*sin(t),y,248-30*np.tan(INC)+rad*cos(t)])
    for j in range(64):
        for a,b in [(0,130),(130,195),(195,65),(65,0)]:
            f.append((a+j,a+j+1,b+j+1,b+j))
    for j in (0,64):
        cap=(j,j+65,j+195,j+130)
        f.append(cap[::-1] if not j else cap)
    return plate,mesh('Split | chamber',v,f,outlet_color)
plate,shell=half_header()
for y in ys:
    for s in (-1,1):
        for data in [plate,shell]:
            q=put(outlets,data.name,data,0,y,0)
            if s<0:q.rotation_euler.z=pi
# Check new centerlines and sampled surfaces of both patterns.
from mathutils.bvhtree import BVHTree
def tree(d,y=0):
    return BVHTree.FromPolygons([v.co+Vector((0,y/1000,0)) for v in d.vertices],[p.vertices[:] for p in d.polygons])
water_trees=[tree(d,y) for d in {o.data for o in water.objects} for y in (-ROW/2,ROW/2)]
plate_tree=tree(plate)
for k in ('A','B'):
    parts=[d for tag,d in families.items() if tag.startswith('Salt '+k)]
    assert len(parts)==9
    assert sorted(round(abc(d)[1,2]) for d in parts)==list(range(80,417,42))
    seen=[]
    for d in parts:
        tr=tree(d)
        assert all(not tr.overlap(w) for w in water_trees+seen)
        seen.append(tr)
        for y in (-3.5*ROW,-.5*ROW,3.5*ROW):
            assert not plate_tree.overlap(tree(d,y))
        assert min(v.co.x for v in d.vertices)>.08
assert len(water_trees)==28
bpy.context.view_layer.update()
for o in fixed_web.objects:
    a,b=extents(o)
    for ob in banks[3].objects:
        u,v=extents(ob)
        assert np.any(a>v) or np.any(b<u)
assert min(extents(o)[0][0] for o in banks[3].objects if extents(o)[0][0]>0)>PW/2
assert max(extents(o)[1][2] for o in outlets.objects)<440
for g in banks[3:]:
    assert abs(envelope(g)[1][1]-PITCH*2)<.01
for g in banks[:3]:
    assert max(abs(np.array(extents(o))[:,1]-ys[int(o.name.split(' |')[0])-1]).max() for o in g.objects)<PITCH/2
assert len(wraps.objects)==20 and len(pads.objects)==80
assert (SHOE_H-BELT_HEIGHT)/2-TRAVEL==28
for g in frame:
    for o in g.objects:
        a,b=extents(o)
        assert a[0]>=GX+PLAY-.01 or b[0]<=-GX-PLAY+.01 or a[1]>=GY+PLAY-.01 or b[1]<=-GY-PLAY+.01
        if a[2]<START:assert a[1]>2*PITCH or b[1]<-2*PITCH
# Compare the two options at identical scales.
split_core=[banks[i] for i in (0,2,3,5,6)]+[split,outlets,fixed_web,sleeves,mouth,wraps,pads]
slotted=group('Detail | slotted blocks and uprights')
for y in ys:
    insert(slotted,y,lo[2],hi[2])
    block(slotted,'Upright',0,y,MID+45,PW,PL,500,web_color)
view('13   Split outlets | paired bands and posts','posts',[slice_tubes,slotted,bands,bearing],(0,0,MID),(1,-.42,.91),2390,1440,2230)
view('14   Single outlet | lower runs','old',stack,(0,0,1050),(.23,-1,.16),4320,1640,1940)
view('15   Split outlets | lower runs','split',split_core,(0,0,1050),(.23,-1,.16),4320,1640,1940)
view('16   One row | mirrored lower elbows','mirror',[lower_sample,outlets,fixed_web,banks[3]],(0,0,920),(0,-1,0),3570,1790,1980)
view('17   Split outlets | full assembly','spine',split_core,(0,0,5030),(.80,-1,.11),12300,2590,1210)
view('18   Split outlets | post detail','web',[slotted,slice_tubes,bands,bearing],(0,ys[0],MID+108),(.38,-1,1.26),1170,1480,1900)
# Count tube families by shape including the duplicate slots shared by A and B.

assert min(abs(v.co.x) for o in {q.data:q for q in water.objects}.values() for v in o.data.vertices if v.co.z<9.372)>.09
assert min(abs(v.co.x) for d in after.values() for v in d.vertices if v.co.z<9.372)>.09
assert min(extents(o)[0][2] for o in split.objects)>0
assert [len(g.objects) for g in banks[:3]]==[504,576,256]
# Model the complete row count as a low-detail elevation. Each section
# adds a boundary row. Keep this consequence visible in the overall length.
sizes=[8]*45+[4]
total=sum(n+1 for n in sizes)*ROW
long=group('Overall | 364 salt rows with 46 posts')
long_bands=group('Overall | 230 common bands')
pack=material('Distant banks','5687ae')
alternate=material('Distant banks alternate','7198b4')
long_header=material('Top salt','217786')
def arch(g,name,y,x,z,r,rot,mat):
    v=[];f=[]
    for end in (-1,1):
        for i in range(33):
            t=i*pi/32
            v.append((x+r*cos(t+rot),y+end*total/2,z+r*sin(t+rot)))
    for j in range(33):
        k=(j+1)%33
        f.append((j,k,k+33,j+33))
    f.extend([tuple(range(32,-1,-1)),tuple(range(33,66))])
    put(g,name,mesh(name,v,f,mat))

pos=-total/2
for j,n in enumerate(sizes,1):
    pitch=(n+1)*ROW
    y=pos+pitch/2
    pos+=pitch
    h=pitch/2-12.6
    block(long,'Center support',0,y,(POST_TOP-602)/2,PW,PL,POST_TOP+602,web_color)
    block(long,'Base',0,y,-611,195,246,18,steel)
    for sign in (-1,1):block(long,"Insert | envelope",sign*(G+SX)/2,y,MID,G-SX,2*h,TOP-START,green)
    band=band_mesh(X+D,h+D,blue)
    for z in LEVELS:put(long_bands,'Pair %02d | strap'%j,band,0,y,z)
    for s in (-1,1):
        block(long,'Bank | straight run',s*269.9,y,MID,343.8,2*h,TOP-START,pack if j%2 else alternate)
        # Envelope of the spread lower runs and upper connections.
        v=[]
        for z,x1,x2 in ((0,116,875),(1100,116,875),(2300,98,X),(START,98,X)):
            for a,b in [(x1,-h),(x2,-h),(x2,h),(x1,h)]:
                v.append((s*a,y+b,z))
        f=[(i,i//4*4+(i+1)%4,i//4*4+(i+1)%4+4,i+4) for i in range(12)]
        f+=[(3,2,1,0),(12,13,14,15)]
        put(long,'Lower fan | envelope',mesh('Lower fan',v,f,pack if j%2 else alternate))
        block(long,'Outlet | envelope',s*985,y,248,220,2*h-ROW,378,outlet_color)
        block(long,'Upper | envelope',s*269.9,y,(TOP+10550)/2,343.8,2*h-ROW,10550-TOP,outlet_color)
for s in (-1,1):
    block(long,'Upper sheet',s*269.9,0,10565,378,total,30,plate_color)
    arch(long,'Top',0,s*269.9,10580,189,0,long_header)
    block(long,'Outer sheet',s*1115,0,248,30,total,378,plate_color)
    arch(long,'Outlet',0,s*1130,248,189,-s*pi/2,outlet_color)
    depth,r=(214.4,196.9) if s<0 else (284.6,226.2)
    for x in (255,735):
        block(long,'Lower sheet',s*x,0,-depth/2,2*r,total,depth,plate_color)
        arch(long,'Base manifold',0,s*x,-depth,r,pi,steel)
assert abs(pos-total/2)<.001 and len(long_bands.objects)==230
assert abs(total-20172)<.001 and sum(sizes)==364
view('19   Overall length | envelopes','length',[long,long_bands],(0,0,5030),(1,-.31,.24),23600,1570,2420)
view('20   Under the lower sheets | center post','foot',[fixed_web,banks[3]],(0,ys[0],-263),(.13,-1,.28),1040,1360,1740)
view('21   Center posts | outer tubes hidden','core',[fixed_web,sleeves,mouth,wraps,pads,banks[3],outlets],(0,0,4050),(.67,-1,.12),11400,2140,1050)

slot=group('Section | blind guide pocket')
block(slot,'Fixed post',0,0,TOP-575,PW,PL,650,web_color)
block(slot,'Cap',0,0,TOP-CAP/2,2*G,2*Y,CAP,green)
block(slot,'Rear cheek',-(G+SX)/2,0,TOP-456,G-SX,2*Y,888,green)
for sign in (-1,1):
    block(slot,'Bridge',0,sign*(Y+SY)/2,TOP-456,2*SX,Y-SY,888,green)
view('22   Guide pocket | near cheek removed','pocket',[slot],(0,0,TOP-450),(1,-.38,.23),1120,1660,1150)
view('23   Split outlets | optional group tie','combined',[slice_tubes,slotted,bands,bearing,tied],
     (0,0,MID),(1,-.42,.91),2390,1440,2230)
# Counterflow trial. Two perforated half-rounds connected by bent pipe.
# Coordinates are mm. Each short bridge ends in two saddle cuts, matching
# the outside of the half-rounds. The bore continues through each shell.
CROSS_COUNT=12
R_OUT,R_IN=80.,73.
BEND=165.
HUB=269.9
DECK=10580.
R_H=189.
W_H=8.
SPRING=DECK+R_H+72
CROWN=SPRING+BEND
cross_pitch=total/CROSS_COUNT
centers=[(i-(CROSS_COUNT-1)/2)*cross_pitch for i in range(CROSS_COUNT)]
header_mat=material('Upper salt headers | petrol','197a89')
pipe_mat=material('Salt crossovers | orange','df742b')
lining=material('Inside of salt headers','30556a')
column_mat=material('Hollow steel support','508c90')
inside=material('Steel inner wall','25435c')
weld_mat=material('Weld detail','ce8a3d')
pad_mat=material('Base | galvanized plate','8499ab')
ground_mat=material('Floor','d0d8dc')
fix_mat=material('Anchor nuts','4b6172')
NPIPE=96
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
            for level in range(1,13):
                ring=[]
                for k in range(NPIPE):
                    a,b=np.array(v[hole[k]]),np.array(v[outer[k]])
                    x,coord,_=a+(b-a)*level/12
                    ring.append(outer[k] if level==12 else vertex(x,coord,DECK+np.sqrt(r*r-x*x)))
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
def top_set(length,ports,tag):
    pair=group(tag+' | drilled headers')
    pipes=group(tag+' | crossover pipes')
    barrel_data=barrel(length,ports)
    for s in (-1,1):put(pair,'Salt manifold',barrel_data,s*HUB)
    for i,y in enumerate(ports,1):put(pipes,'Crossover %02d'%i,bridge,0,y)
    return [pair,pipes]
trial_top=top_set(COUNT*PITCH,[0.],'Detail')
all_top=top_set(total,centers,'Complete')
# Preserve all historical comparison scenes. Move both sheets and half-rounds
# per side together. Re-form just the circular lower legs of each U.
SHIFT_OUT=80.
wide_base=group('Counterflow | separated bottom manifolds')
wide_water=group('Counterflow | widened water U tubes')
def shift_side(obj):
    a,b=extents(obj)
    return -1 if a[0]+b[0]<0 else 1

for ob in banks[3].objects:
    q=ob.copy()
    wide_base.objects.link(q)
    q.location.x+=shift_side(ob)*SHIFT_OUT/1000
    q.name='Spread | '+ob.name

def wider_leg(data):
    # Rings follow the original cubic spread over z=1102 to 2302 mm.
    # Recover each in-plane ring axis and resample it normal to the
    # revised centerline so that width changes do not shear the section.
    r=np.array([v.co[:] for v in data.vertices]).reshape(2,-1,48,3)*1000
    c=r[0].mean(axis=1)
    for sign,end in [(-1,0),(1,-1)]:
        start=c[end,0]
        finish=sign*(110+24.6*round((abs(start)-(255 if abs(start)<500 else 735))/42+3+(0 if abs(start)<500 else 7)))
        idx=np.flatnonzero((sign*c[:,0]>0)&(c[:,2]<2302.01))
        assert np.all(np.diff(idx)==1)
        idx=slice(idx[0],idx[-1]+1)
        z=c[idx,2]
        t=np.clip((z-1102)/1200,0,1)
        ease=t*t*(3-2*t)
        assert np.max(abs(start+(finish-start)*ease-c[idx,0]))<.002
        x=start+sign*SHIFT_OUT
        slope=(finish-x)*6*t*(1-t)/1200
        dx=r[:,idx,:,0]-c[idx,0][None,:,None]
        dz=r[:,idx,:,2]-z[None,:,None]
        du=np.copysign(np.hypot(dx,dz),dx)/np.hypot(1,slope)[None,:,None]
        r[:,idx,:,0]=(x+(finish-x)*ease)[None,:,None]+du
        r[:,idx,:,2]=z[None,:,None]-du*slope[None,:,None]
    d=data.copy()
    d.name='Spread | '+data.name
    d.vertices.foreach_set('co',(r/1000).astype('f').ravel())
    d.update()
    return d
shapes={d:wider_leg(d) for d in {o.data for o in banks[0].objects}}
assert len(shapes)==14
for ob in banks[0].objects:
    q=ob.copy()
    wide_water.objects.link(q)
    q.data=shapes[ob.data]
    q.name='Spread | '+ob.name
# The old drawings retain their original lower geometry.
def revised_envelope(o):
    q=o.copy()
    sign=shift_side(o)
    if o.name.startswith(('Lower sheet','Base manifold')):
        q.location.x+=sign*SHIFT_OUT/1000
    elif o.name.startswith('Lower fan |'):
        q.data=o.data.copy()
        for v in q.data.vertices:
            if v.co.z<1.11:v.co.x+=sign*SHIFT_OUT/1000
        q.data.update()
    elif o.name.startswith('Outlet |'):
        q.data=o.data.copy()
        for v in q.data.vertices:
            v.co.x*=1-SHIFT_OUT/220
        q.data.update()
        q.location.x+=sign*SHIFT_OUT/2000
    else:
        return q

    q.name='Spread | '+o.name
    return q

BOTTOM=-602.
PLATE=28.
WALL=8.
SIDE=G-PLAY
END_GAP=PLAY
BOX_TOP=TOP-75.
def contour(x,w,h,z):
    return [(x+i*w,j*h,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
def hollow(h,cut=None):
    v=[];f=[]
    profiles=[(BOTTOM,0,SIDE),(BOX_TOP-10,0,SIDE)]
    if cut is not None:profiles=[(lo[2],0,SIDE),(hi[2],0,SIDE)]
    size=len(profiles)*4
    for inset in (0,WALL):
        for z,x,w in profiles:
            v+=contour(x,w-inset,h-inset,z)
        for a in range(0,size-4,4):
            if inset:link_rings(f,size+a+4,size+a,4)
            else:link_rings(f,a,a+4,4)
    link_rings(f,size,0,4)
    link_rings(f,size-4,2*size-4,4)
    d=mesh('Fabricated rectangular hollow section',v,f,column_mat)
    d.materials.append(inside)
    for i,p in enumerate(d.polygons):
        if size-4<=i<2*size-8:p.material_index=1
    return d

def fillet(h):
    v=[];f=[]
    for extra,z in [(0,BOTTOM),(6,BOTTOM),(0,BOTTOM+6)]:
        v+=contour(0,SIDE+extra,h+extra,z)
    for j in (0,4,8):link_rings(f,j,(j+4)%12,4)
    return mesh('Perimeter weld at base',v,f,weld_mat)

def fastener(r,z,h,n,m):
    v=[];f=[]
    for k in (z,z+h):
        for t in np.arange(n)*2*pi/n:v.append((r*cos(t),r*sin(t),k))
    link_rings(f,0,n,n)
    f+=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    return mesh('Anchor hardware',v,f,m)

nut=fastener(19,BOTTOM+4,18,6,fix_mat)
washer=fastener(24,BOTTOM,4,32,silver)
anchor=fastener(10,BOTTOM-194,225,24,steel)
def support_set(tag,counts):
    boxes=group(tag+' | hollow steel')
    plate_group=group(tag+' | plate and anchors')
    caps=group(tag+' | air closures')
    floor=group(tag+' | foundation')
    length=sum(n+1 for n in counts)*ROW
    block(plate_group,'Common baseplate',0,0,BOTTOM-PLATE/2,362,length,PLATE,pad_mat)
    block(floor,'Concrete support strip',0,0,BOTTOM-PLATE-125,700,length+150,250,ground_mat)
    pos=-length/2
    for j,n in enumerate(counts,1):
        pitch=(n+1)*ROW
        y=pos+pitch/2
        h=pitch/2-12.6-END_GAP
        if pos>-length/2:closure(caps,pos,START)
        pos+=pitch
        put(boxes,'Box %02d'%j,hollow(h),0,y)
        block(caps,'Closed top',0,y,BOX_TOP-5,SIDE*2,2*h,10,column_mat)
        put(plate_group,'Perimeter fillet %02d'%j,fillet(h),0,y)
        for sx in (-1,1):
            for sy in (-1,1):
                for data,name in [(anchor,'Anchor'),(washer,'Washer'),(nut,'Hex nut')]:
                    put(plate_group,name,data,130*sx,y+sy*h*.61)
    return [boxes,plate_group,caps,floor]

detailed=support_set('Detail',[8]*4)
overall=support_set('Complete',sizes)
sawn=group('Cut | hollow sections')
for y in ys:put(sawn,'Cut box',hollow(Y-END_GAP,True),0,y)
# Reuse the base geometry, without old sockets or slides.
envelopes=group('Complete | simplified banks and chambers')
for o in long.objects:
    if o.name.startswith(('Bank |','Lower fan |','Outlet |','Upper |','Upper sheet','Outer sheet','Outlet.','Lower sheet','Base manifold')) or o.name=='Outlet':
        envelopes.objects.link(revised_envelope(o))
assert not any(o.name.startswith('Top.') for o in envelopes.objects)
# Explicit names avoid accidental reuse of the original center supports.
assert len([o for o in envelopes.objects if o.name.startswith('Upper sheet')])==2
assert len([o for o in envelopes.objects if 'Base manifold' in o.name])==4
counter=[wide_water,banks[2],wide_base,banks[5]]+[split,outlets,wraps,pads]+detailed+trial_top
complete=[envelopes,long_bands]+overall+all_top
# Axial cut through the crossover. Mesh bisection leaves the bores open.
def half_section(src,name):
    g=group(name)
    for obj in src.objects:
        if extents(obj)[1][1]<-.01:continue
        if extents(obj)[0][1]>-.01:g.objects.link(obj);continue
        d=obj.data.copy()
        bm=bmesh.new()
        bm.from_mesh(d)
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                               plane_co=(0,-obj.location.y,0),plane_no=(0,1,0),dist=1e-6,clear_inner=True)
        bm.to_mesh(d)
        bm.free()
        q=obj.copy()
        q.data=d
        g.objects.link(q)
    return g
halves=[half_section(g,'Cut | '+g.name) for g in trial_top]
# In the cut view omit the tubes and sheet to see the lower openings.
view('24   Counterflow | crossover','bridge',counter,(0,0,10390),(.73,-1,.62),2930,1750,2070)
view('25   Twelve crossovers | top','allpipes',complete,(0,0,10500),(1,-.095,1.4),22200,720,3100)
view('26   Full generator | counterflow','overall',complete,(0,0,4960),(1,-.37,.32),23800,1780,2540)
view('27   Center section | open bores','bores',halves,(0,0,10785),(0,-1,.075),1100,1210,1900)
view('28   Manifold crown | pipes hidden','ports',counter[:-1],(0,0,10580),(.61,-.68,1.4),2350,1650,1930)
view('29   Four pairs | hollow steel section','boxes',[sawn,slice_tubes,bands,bearing],(0,0,MID),(1,-.40,1.01),2400,1420,2160)
view('30   Four pairs | full height','installed',counter,(0,0,5100),(.74,-1,.10),12700,2650,1180)
view('31   Support | tubes hidden','postsnew',detailed+[wide_base,outlets,wraps,pads],(0,0,4160),(.75,-1,.10),11600,2190,1060)
view('32   Welded feet | foundation','weld',detailed,(0,0,-115),(.98,-.57,.51),2390,1630,2080)
view('33   Straight support | sheet clearance','neck',detailed+[wide_base],(0,ys[0],-209),(.065,-1,.14),1230,1570,1730)
view('34   Ground anchors | floor hidden','anchors',detailed[:2],(0,ys[0],-523),(1,-.67,.63),855,1560,1920)
view('35   Lower assembly | split salt','bottom',counter,(0,0,829),(.33,-1,.25),4740,1670,1960)
view('36   Assembly | supports alone','array',overall,(0,0,4180),(1,-.39,.32),23500,1540,2400)

bpy.context.view_layer.update()
assert len(overall[0].objects)==46 and len(all_top[1].objects)==12
assert len(detailed[0].objects)==4 and len(trial_top[1].objects)==1
assert len(envelopes.objects)==46*8+14
assert (R_OUT<BEND<HUB and R_IN<R_H-W_H and cross_pitch>2*R_OUT)
assert abs(total-20172)<.001
# Every saddle follows the outside crown. The bore of each shell has the
# same top rim as the inside of its mating pipe, including the reversed end.
for i,s in enumerate((-1,1)):
    indices=np.arange(NPIPE)+len(bridge.vertices)//2+i*(len(bridge.vertices)//2-NPIPE)
    rim=np.array([bridge.vertices[int(k)].co[:] for k in indices])*1000
    rim[:,0]-=s*HUB
    np.testing.assert_allclose(np.hypot(rim[:,0],rim[:,1]),R_IN,atol=.002)
    np.testing.assert_allclose(np.hypot(rim[:,0],rim[:,2]-DECK),R_H,atol=.002)
    for gs,pos in [(trial_top,[0]),(all_top,centers)]:
        verts={tuple(np.round(np.array(v.co[:])*1000,1)) for v in gs[0].objects[i].data.vertices}
        for y in pos:
            for p in rim:
                assert any(tuple(np.round(p+[0,y+adj,0],1)) in verts for adj in (0,.01,-.01))
def gap_to_box(sign):
    return round(min(sign*extents(o)[0 if sign>0 else 1][0] for o in wide_base.objects
                     if shift_side(o)==sign)-SIDE,2)
gaps=[gap_to_box(s) for s in (-1,1)]
assert gaps==[41.6,12.3],gaps
for group_box in (detailed[0],overall[0]):
    for ob in group_box.objects:
        a,b=extents(ob)
        assert abs(a[2]-BOTTOM)<.001 and abs(b[2]-BOX_TOP+10)<.001
        assert all(abs(abs(v.co.x*1000)-SIDE)<.001 or abs(abs(v.co.x*1000)-SIDE+WALL)<.001
                   for v in ob.data.vertices)
assert 130-24>SIDE+6
# Compare the 1008 tube ends with the full set of shifted drilled positions.
def rounded_point(pt):
    return tuple(round(float(u),2) for u in pt)
bores=set()
for ob in wide_base.objects:
    if 'sheet' not in ob.name:continue
    a,b=extents(ob)
    for row in range(-4,5):
        for slot in range(-3,4):
            bores.add(rounded_point(((a[0]+b[0])/2+42*slot,1000*ob.location.y+row*ROW,a[2])))
targets={d:abc(d)[[0,-1]] for d in shapes.values()}
ends=set()
for ob in wide_water.objects:
    for pt in targets[ob.data]:ends.add(rounded_point(pt+1000*np.array(ob.location)))
assert len(ends)==1008 and bores==ends
# Within one row, check all 14 new U shapes against one another, both
# stagger patterns, both mirrored salt banks and the drilled sheets.
new_trees=[tree(d) for d in shapes.values()]
for j,tr in enumerate(new_trees):
    assert not any(tr.overlap(other) for other in new_trees[:j])
for d in after.values():
    for sign in (-1,1):
        t=BVHTree.FromPolygons([Vector((sign*v.co.x,sign*v.co.y+ROW/2000,v.co.z)) for v in d.vertices],
                               [p.vertices[:] for p in d.polygons])
        assert not any(t.overlap(w) for w in new_trees)
for ob in wide_base.objects:
    if 'sheet' not in ob.name or abs(ob.location.y*1000-ys[0])>.01:continue
    qt=tree(ob.data)
    for d in shapes.values():
        shifted=BVHTree.FromPolygons([v.co-Vector((ob.location.x,0,0)) for v in d.vertices],
                                     [p.vertices[:] for p in d.polygons])
        assert not qt.overlap(shifted)
assert max(np.max(abs(abc(d)[:,0])) for d in shapes.values())+12<1100
print('Checked 1008 shifted ports, lower tubes, support sections and gaps',gaps,flush=True)

assert -510.8>BOTTOM+31
assert TOP>BOX_TOP
# Check the fixed steel against the detailed tubes and end plates.
from mathutils.bvhtree import BVHTree
def surface_tree(o):
    rot=o.rotation_euler.to_matrix()
    return BVHTree.FromPolygons([o.location+rot@v.co for v in o.data.vertices],
                                [p.vertices[:] for p in o.data.polygons])
for ob in detailed[0].objects:
    steel_tree=surface_tree(ob)
    a,b=extents(ob)
    for g in (wide_water,banks[2],wide_base,split,outlets,wraps,pads):
        for tube in g.objects:
            u,v=extents(tube)
            if np.any(b<u) or np.any(a>v):continue
            assert not steel_tree.overlap(surface_tree(tube)),(ob.name,tube.name)
trial_data=dict(count=CROSS_COUNT,pitch_mm=cross_pitch,centers_mm=centers,bridge_od_mm=2*R_OUT,
    bridge_id_mm=2*R_IN,bend_radius_mm=BEND,top_mm=CROWN+R_OUT,
    manifold_axis_spacing_mm=2*HUB,boxes=len(sizes),box_mm=[2*SIDE,2*(Y-END_GAP),WALL],
    support_width_mm=2*SIDE,shift_per_side_mm=SHIFT_OUT,sheet_gaps_mm=gaps,
    clear_width_mm=round(sum(gaps)+2*SIDE,2),verified_water_ports=len(ends),
    baseplate_mm=[362,total,PLATE],band_levels=LEVELS,model_gap_mm=PLAY)
# A closer three-pitch view uses the same pitch as the full assembly.
trio=top_set(cross_pitch*3,[-cross_pitch,0.,cross_pitch],'Three pitches')
beds=group('Three pitches | upper sheets')
for s in (-1,1):block(beds,'Sheet envelope',s*HUB,0,10565,2*R_H,3*cross_pitch,30,plate_color)
view('37   Three successive bridges','trio',trio+[beds],(0,0,10740),(1,-.55,.89),5600,1350,2450)

view('38   Straight supports | end elevation','straight',counter,(0,0,660),(0,-1,0),3480,1890,2120)
view('39   Clearances | water and steam','clearance',detailed+[wide_base],(0,0,-228),(0,-1,0),1170,1650,2040)
# Gas takeoff geometry in millimetres. One common line per generator.
# The SG-101A tag set represents all six. Header location is a local interface.
taps_mat=material('Coolant gas | gold','e1ad26')
gas_mat=material('Coolant gas | jade','19856d')
valve_mat=material('Gas isolation | dark blue','294963')
gas_rim=material('Gas fittings | nickel','9cabb4')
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
for sect in (trial_top,all_top,trio):
    for o in sect[1].objects:o.data=ported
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
COL_Y=-total/2+340
line_start=COL_Y+bend_r
line_end=centers[-1]+80
assert line_start<centers[0]-100 and line_end<total/2
full_gas=gas_row('Complete',centers,line_start,line_end,True)
detail_gas=gas_row('Detail',[0.],-2*PITCH,2*PITCH)
sample_gas=gas_row('Three pitches',[-cross_pitch,0.,cross_pitch],-1.5*cross_pitch,1.5*cross_pitch)
# The nominal vessel represents the existing nominal accumulator.
collector=group('Gas | AC-101A collection vessel')
discharge=group('Gas | G-101A and V-101AG')
header=group('Gas | H-401 local interface')
def arc(r,y,z,radius,up):
    # Bend from -Y into +Z, or from +Z into -Y.
    curves=[]
    for t in np.linspace(0,pi/2,25):
        sn,cs=sin(t),cos(t)
        right=np.array([0,-sn,-cs]) if up else np.array([0,cs,sn])
        center=np.array([0,y-radius*sn,z+radius*(1-cs)]) if up else np.array([0,y-radius*(1-cs),z+radius*sn])
        curves.append(center+np.outer(r*np.cos(TAU),[1,0,0])+np.outer(r*np.sin(TAU),right))
    return curves
def elbow(g,name,y,z,radius,r,t,up):
    d=gas_mesh(name,arc(r,y,z,radius,up)+arc(t,y,z,radius,up)[::-1],gas_mat)
    put(g,name,d)
elbow(collector,'L-101AG | inlet elbow',line_start,GZ,bend_r,25,21,True)
AC_Z=GZ+300
put(collector,'L-101AG | to bottom of AC-101A',tube_wall('Riser',(0,COL_Y,GZ+bend_r),(0,COL_Y,AC_Z),'Z',25,21,gas_mat))
def upright(g,name,z,h,r,m):
    put(g,name,fastener(r,0,h,64,m),0,COL_Y,z)
upright(collector,'AC-101A | gas collection envelope',AC_Z,1000,300,header_mat)
for dz in (65,935):upright(collector,'AC-101A | band',AC_Z+dz-15,30,310,gas_rim)
for z in (AC_Z-23,AC_Z+1000):upright(collector,'AC-101A | nozzle flange',z,23,59,valve_mat)
exit_z=AC_Z+1190
put(discharge,'AC-101A.gas | G-101A',tube_wall('Outlet riser',(0,COL_Y,AC_Z+1000),(0,COL_Y,exit_z-95),'Z',12.5,9.5,gas_mat))
elbow(discharge,'G-101A | elbow',COL_Y,exit_z-95,95,12.5,9.5,False)
HY_GAS=COL_Y-1120
put(discharge,'G-101A | branch to H-401',tube_wall('Gas branch',(0,HY_GAS+25,exit_z),(0,COL_Y-95,exit_z),'Y',12.5,9.5,gas_mat))
VY=COL_Y-620
for off,r,depth,m in [(0,53,120,valve_mat),(-89,51,16,gas_rim),(89,51,16,gas_rim)]:
    q=put(discharge,'V-101AG | isolation envelope',fastener(r,0,depth,48,m),0,VY+off+depth/2,exit_z)
    q.rotation_euler.x=pi/2
put(discharge,'V-101AG | stem',fastener(12,0,115,32,valve_mat),0,VY,exit_z+35)
put(discharge,'V-101AG | operator envelope',fastener(58,0,62,48,taps_mat),0,VY,exit_z+129)
header_shell=tube_wall('Coolant-gas header',(-830,HY_GAS,exit_z),(830,HY_GAS,exit_z),'X',25,21,gas_mat)
header_port=drill(header_shell,[((0,HY_GAS,exit_z),(0,HY_GAS+60,exit_z),'Y',9.5)])
put(header,'H-401 | common coolant gas',header_port)
for x in (-794.,794.):
    q=put(header,'H-401 | continue to plant',fastener(47,0,16,48,gas_rim),x-8,HY_GAS,exit_z)
    q.rotation_euler.y=pi/2
full_gas+=[collector,discharge,header]
for i in [24,25,26,30,37]:
    for gr in (sample_gas if i==37 else full_gas if i in (25,26) else detail_gas):
        shots[i-1][0].collection.children.link(gr)
shots[24][0].camera.location=Vector((0,-400,11500))/1000+Vector((1,-.035,1.25)).normalized()*30
shots[24][0].camera.rotation_euler=(-Vector((1,-.035,1.25))).to_track_quat('-Z','Y').to_euler()
shots[24][0].camera.data.ortho_scale=23.3
shots[24][0].render.resolution_y=940
# Section on y=0 through the tap, the salt bore and the longitudinal gas tube.
cuts=[half_section(g,'Gas cut | '+g.name) for g in trial_top+detail_gas]
view('40   Crossover taps | common gas line','gas',trio+sample_gas+[beds],(0,0,10930),(1,-.62,.64),5650,1450,2460)
view('41   Coolant gas | collector and header','collector',complete+full_gas,(0,COL_Y+505,11650),(.96,-.42,.38),4770,1530,2130)
view('42   Crown tap | cutaway','tap',cuts,(0,0,10991),(0,-1,0),1180,1540,1980)
view('43   All twelve gas connections','gasrun',all_top+full_gas,(0,-380,11630),(1,-.028,.36),23300,700,3250)
view('44   AC-101A | gas isolation','isolation',full_gas[2:],(0,COL_Y-450,12050),(1,-.64,.30),2800,1820,2140)
trial_data['gas']=dict(taps=len(centers),tap_od_mm=2*TAP_R,common_od_mm=2*COMMON_R,
    common_axis_mm=GZ,collector_center_mm=[0,COL_Y,AC_Z+500],envelope_diameter_height_mm=[600,1000],
    branch_od_mm=25,route=['SG-101A.gas_top','L-101AG','AC-101A','G-101A','V-101AG','H-401.sg1A'],
    interface_only=True)
# Include the physical common tube up to the collector in the isolation view.
shots[43][0].collection.children.link(full_gas[1])
# The earlier bore section remains archived as scene 27.

for sc,key in shots:
    win.scene=sc
    if '--build-only' not in sys.argv:
        bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[39][0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=150
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,0,10.93);sp.region_3d.view_distance=3.1
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
metrics=dict(crossover_study=trial_data,pair_pitch_mm=PITCH,center_mm=2*G,section_pairs=4,local_band_gap_mm=gap,
    water_rows_per_pair=9,salt_rows_per_pair=8,local_bands=len(wraps.objects),levels_mm=LEVELS,
    guide_play_mm=PLAY,post_mm=[PW,PL],cap_gap_mm=TOP-CAP-POST_TOP,center_clearance_left_right_mm=[58.1-PW/2,28.8-PW/2],
    split_path_count=len(split.objects),single_side_distinct_shapes=len(before),
    split_distinct_shapes=len(after),slot_counts=[18,9],outer_bands_per_group=5,
    layout=dict(salt_rows=sum(sizes),pair_rows=sizes,water_rows=sum(sizes)+len(sizes),
                length_mm=round(total,1),reference_mm=round(365*ROW,1)),views=[k for _,k in shots])
(out/'checks.json').write_text(json.dumps(metrics,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'sg-repeat.blend'),compress=True)
captions=[
    ('Four pairs','One dark blue band joins the two banks around each green insert. A copper-colored band ties four pairs together at the same elevation.'),
    ('One pair','The center insert occupies the 196 mm space between banks. Its material and internal construction are open.'),
    ('Local bands','With the outer band removed, the four shorter bands and silver bearing strips are visible.'),
    ('Air inlet','Looking up from below. The lighter strips close the 25.2 mm joints at the entrance to the straight run. Edge leakage remains open.'),
    ('End frames','This trial removes the longitudinal rails. The end guides alone leave the group free to move across its width.'),
    ('Side guides','A guide on each side of each pair bears against the common outer band after 1.5 mm of travel.'),
    ('Guide plan','The end frames carry four slides and the optional side rails carry eight more at this level.'),
    ('One outlet','The one-sided outlet with four pairs and a common frame. The five levels span the 7 m straight section.'),
    ('Two levels','The outer tie connects the four pairs between the two end frames.'),
    ('With rails','The same two levels including the continuous rails and fixed slide faces.'),
    ('Tubes hidden','The green inserts, bearing strips and bands are visible between the end posts.'),
    ('Top manifolds','End margins on the salt sheets extend to the edge of the water sheet repeat. The drilling locations within each pair stay fixed.'),
    ('Split outlets','One stationary red post passes through each moving insert. This option omits the external frame and the outer tie.'),
    ('Original outlet','One lower salt outlet on the right. The far bank crosses the center of the generator.'),
    ('Split outlets in place','Each salt bank turns outward. The red posts rise between the inner water and steam sheets.'),
    ('Mirrored elbows','Nine elbows on each side. A half turn around the vertical axis places the same part on the opposite side. The water tubes are hidden.'),
    ('Split assembly','Four pairs at full height. The lower outlets are open-ended manifold segments. External piping and anchorage are omitted.'),
    ('Post and sleeve','The fixed 40 × 160 mm post has 1.5 mm nominal clearance on each side. The green insert can slide vertically around it.'),
    ('Full length','Simplified envelopes for 45 eight-row pairs plus a final four-row pair. This alternate packing adds a water row at every internal boundary and increases the length to 20.172 m.'),
    ('Post footing','The 86.9 mm opening is asymmetric. The post clears the water sheet by 38.1 mm and the steam sheet by 8.8 mm.'),
    ('Posts and straps','Tubes hidden. The bands encircle each insert and both banks at five elevations. The uprights stop below the U-bends.'),
    ('Blind pocket','The near cheek is hidden. A 12 mm closure caps the sliding slot, with 238 mm space over the post in the centered geometry.'),
    ('Posts and outer tie','The same four guided pairs with a second band around the perimeter. Compare with view 13.')]
captions.extend([
    ('Short crossover','One bridge connects the crowns of the two intermediate salt headers. The tubes below retain their original upper offsets.'),
    ('Twelve crossovers','Twelve bridges on 1.681 m centers along the 20.172 m stack. The first and last lie half a pitch from the ends.'),
    ('Complete generator','The 46 pairs use simplified tube envelopes. The two lower salt headers now represent a hot inlet and a cold outlet.'),
    ('Section through pipe','The earlier section shows the crossover before the tap was added. See scene 42 for the updated section. The near half of each shell, the tube sheets and the tubes are hidden.'),
    ('Crown openings','The crossover is hidden so the openings through the curved walls are visible.'),
    ('Hollow air blockers','A transverse cut through the four paired banks exposes the hollow steel walls. In the assembly each box has a closed top.'),
    ('Four pairs','The assembly at true height with one representative bridge, straps at five elevations, two lower salt connections and four water and steam chambers.'),
    ('Fixed supports','The tubes are hidden to expose the fixed steel boxes. Strap and bearing strip geometry is unchanged. Relative motion would occur along the outside of each support.'),
    ('Feet and welds','The steel sections run straight to the baseplate with no offset or taper. Orange welds surround each foot at the common baseplate.'),
    ('Sheet clearance','The 193 mm support passes through a 246.9 mm opening. Clearance is 41.6 mm to the feedwater sheet and 12.3 mm to the steam sheet.'),
    ('Ground anchors','The foundation is hidden to show the schematic anchorage through the common plate.'),
    ('Lower assembly','Both pairs of lower water and steam manifolds move 80 mm outward. The lower U-tube legs follow their respective sheets.'),
    ('Support line','All 46 fixed hollow boxes on a common baseplate. The final four-row section has a shorter box along the generator length.'),
    ('Three bridges','The center spacing is 1.681 m. Sheets are shown as solid envelopes in this isolated view.')])

captions.extend([
    ('Straight supports','The full 193 mm section runs between the two inner sheets to the baseplate. All four water and steam chambers have moved outward. The salt manifolds are unchanged.'),
    ('End clearance','The wider steam sheet leaves the smaller clearance on the right. The corresponding water sheet is on the left.')])
captions.extend([
    ('Crown taps','Gold takeoffs on three adjacent crossovers enter the green collection tube. The first and last ends of this sample continue to the neighboring taps.'),
    ('Gas collector','The common tube turns upward into the bottom of AC-101A. The outlet runs through V-101AG to the H-401 interface.'),
    ('Tap section','Cut through the crossover and the gas takeoff. The upper pipe runs perpendicular to the section.'),
    ('All twelve taps','One common line connects all twelve crowns on this generator. The accumulator is at the left end.'),
    ('Gas isolation','The branch from the collector passes through V-101AG to a short section of H-401. Flanges indicate where the plant header continues.')])
assert len(shots)==len(captions)
links=''.join(f'<a href="#{key}" data-key="{key}" data-text="{desc}"><small>{i:02}</small> {name}</a>'
              for i,((sc,key),(name,desc)) in enumerate(zip(shots,captions),1))
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Paired banks | Steam generator</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:22px 3vw;max-width:1430px;color:#183347;font:16px/1.45 system-ui,sans-serif}a{color:#0d666a;text-underline-offset:4px}header{display:flex;gap:20px;align-items:center;flex-wrap:wrap}h1{font-size:clamp(22px,3vw,33px);margin:0 auto 0 0;letter-spacing:-.035em}
main{display:grid;grid-template-columns:205px 1fr;gap:22px;margin:22px 0}nav{display:grid;gap:1px;max-height:74vh;overflow-y:auto;align-content:start}nav a{color:inherit;padding:6px;text-decoration:none;border-radius:5px}small{margin-right:8px;opacity:.75}nav a:hover{background:#eaf4f4}nav a[aria-current=true]{background:#166369;color:white}
img{width:100%;height:67vh;object-fit:contain;display:block;background:#f6f9fb}figure{margin:0}figcaption{margin-top:10px}footer{border-top:1px solid #b2c8cb;color:#486173;font-size:14px;padding:12px 0}
@media(max-width:770px){main{display:block}nav{display:flex;overflow:auto;white-space:nowrap;margin-bottom:14px}img{height:53vh}}
</style>
<header><h1>Steam generator support study</h1><a href="sg-repeat.blend">Blender model</a><a href="checks.json">Dimensions</a></header>
<main><nav>__VIEWS__</nav><figure><a id="zoom" href="gas.png"><img src="gas.png" alt="Crown takeoffs and common gas collection tube"></a><figcaption></figcaption></figure></main>
<footer>Use the arrow keys to change views. Click a rendering to enlarge it. This study shows undeformed geometry. Scenes 24 onward show the counterflow alternative with fixed hollow supports. Orange crossovers connect the two upper manifolds. Sealing and support capacity remain unverified.</footer>
<script>
const views=[...document.querySelectorAll('nav a')],img=document.querySelector('img');let i=0;
function show(){i=location.hash?Math.max(0,views.findIndex(a=>a.hash===location.hash)):39;const a=views[i];
views.forEach(v=>v.setAttribute('aria-current',String(v===a)));img.src=document.getElementById('zoom').href=a.dataset.key+'.png';img.alt=a.textContent;document.querySelector('figcaption').textContent=a.dataset.text;
if(innerWidth<=770)a.parentElement.scrollLeft=a.offsetLeft-15;else a.parentElement.scrollTop=a.offsetTop-a.parentElement.offsetTop-135}
addEventListener('hashchange',show);addEventListener('keydown',e=>{if(['ArrowRight','ArrowLeft'].includes(e.key)){
e.preventDefault();location.hash=views[(i+views.length+(e.key==='ArrowRight'?1:-1))%views.length].hash}});show();
</script></html>"""
if '--build-only' not in sys.argv:
    (out/'index.html').write_text(html.replace('__VIEWS__',links))
