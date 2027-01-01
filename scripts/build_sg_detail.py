"""One gallery generator. Millimetres internally, metres in the saved Blender file."""
from pathlib import Path
import sys, json, csv
from math import pi, sin, cos, sqrt, hypot
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import sg_dimensions as dimensions
OUT=ROOT/'outputs/sg-detail'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
# x across, y along the repeats, z from the bottom water sheet (bundle face)
P=24.6
ROW=2*P
LOW=42.
FACE=1030.
TANGENT=165.
ELBOW=80.
Z=1822.
TOP=Z+dimensions.LEG*1000
WATER=list(range(14))
# A and B rows. The air tubes stay straight. Each slot has the same
# crown, but the salt elbow height is set by rank in the active row.
AIR=([1.5,4.5,8.5,11.5],[2.5,5.5,7.5,10.5])
SALT=tuple([i+.5 for i in range(13) if i+.5 not in a] for a in AIR)
NROW=dimensions.ROWS
DEMO=8
# Geometric study parameters only. No pressure or joint sizing is implied.
BORE=24.7
LIFT=650.
# Each bottom plate is a separate part. Dimensions from the 305 mm screen,
# rounded to tenths for the mesh. Shared drilling centers at both ends.
CENTERS=(255.,735.)
INSIDE=152.5
STOCK={-1:(214.4,44.4),1:(284.6,73.7)}
BOTTOM={s:[(mid,INSIDE+t,d,t) for mid in CENTERS] for s,(d,t) in STOCK.items()}
SIDE=(253.,213.,30.,15.)
def toe(i):
    if not float(i).is_integer():return (toe(int(i))+toe(int(i)+1))/2
    return CENTERS[int(i)//7]+LOW*(int(i)%7-3)
def leg(i):return 110.+P*i
def port(rank):return TANGENT-ELBOW+LOW*rank
def bend(k,i):return TOP+186+13.5*int(i)+(140 if k=='Salt' else 0)
def ramp(t,a,b):
    u=max(0,min(1,(t-a)/(b-a)))
    return u*u*(3-2*u)

mats={}
for name,h in dict(Water='3189da',Salt='f09733',Air='14bba8',Bore='1a3247',Sheet='99acbb',
                   Cover='e2a74a',Hardware='dadfe4',Trim='374d62',Access='42c5a2',Feed='2165a4',Steam='9c477e',Hot='cd5128',Cold='178289',Edge='344c64').items():
    m=bpy.data.materials.new(name)
    m.diffuse_color=tuple((v/255)**2.2 for v in bytes.fromhex(h))+(1,)
    mats[name]=m
X,Y,V=np.eye(3)
def mesh(name,verts,faces,mat):
    data=bpy.data.meshes.new(name)
    data.from_pydata((np.asarray(verts)/1000).tolist(),[],faces)
    data.update()
    data.materials.append(mats[mat])
    return data

def profiles(n):
    # Same saddles and oval crossings as the rectangular eight-row sample.
    t=np.arange(n)*2*pi/n
    c=np.column_stack([np.cos(t),np.sin(t)])
    def blend(x,y,w):return np.minimum(x,y)-np.maximum(w-np.abs(x-y),0)**2/(4*w)
    lo=np.zeros(n);hi=np.full(n,20.)
    for _ in range(40):
        d=(lo+hi)/2
        x,y=np.abs(c*d[:,None]).T
        high=ROW/2-np.sqrt(np.maximum(12.23**2-(P/2-x)**2,0))
        high=blend(high,15.2+(ROW-sqrt(3)*P)/2,2.9)
        ok=blend(12.03-x,high-y,1.55)>0
        lo=np.where(ok,d,lo);hi=np.where(ok,hi,d)
    h=c*lo[:,None]
    return np.stack([c*12,c*10]),np.stack([c*[15.5,7.5],c*[13.5,5.5]]),np.stack([h,.835*h])

def tubes(k,i,rank=None,n=48):
    rnd,flat,formed=profiles(n)
    r,x=leg(i),toe(i)
    def ring(x,z,axis,shape):
        return np.array((x,0,z))+shape@np.array([axis,Y])
    if k=='Air':
        return np.array([ring(r,z,X,formed) for z in (Z,TOP+156)])
    def half(s):
        a=[]
        if k=='Salt':
            h=port(rank)
            assert h+ELBOW<514
            for u in [FACE+SIDE[2],FACE,*np.linspace(FACE-18,FACE-83,9)]:
                profile=rnd+(flat-rnd)*ramp(FACE-u,18,83)
                a.append(ring(s*u,h,s*V,profile))
            assert FACE-83>x+ELBOW
            for t in np.linspace(0,pi/2,23):
                a.append(ring(s*(x+ELBOW*(1-sin(t))),h+ELBOW*(1-cos(t)),
                              X*sin(t)+s*V*cos(t),flat))
        else:
            a.append(ring(s*x,-STOCK[s][0],X,rnd))
        for z in [*np.linspace(514,552,8,endpoint=False),*np.linspace(552,1752,41,endpoint=False),
                  *np.linspace(1752,Z,11),*np.linspace(TOP,TOP+76,10),bend(k,i)]:
            u=max(0,min(1,(z-552)/1200))
            slope=s*(r-x)*6*u*(1-u)/1200
            axis=(X-slope*V)/hypot(1,slope)
            profile=rnd
            if k=='Salt':
                profile=flat+(rnd-flat)*ramp(z,514,552)
                profile=profile+(formed-rnd)*ramp(z,1752,Z)*(1-ramp(z,TOP,TOP+76))
            a.append(ring(s*(x+(r-x)*ramp(z,552,1752)),z,axis,profile))
        return np.array(a)
    arc=[ring(-r*cos(t),bend(k,i)+r*sin(t),X*cos(t)-V*sin(t),rnd)
         for t in np.linspace(0,pi,65)[1:-1]]
    return np.concatenate([half(-1),arc,half(1)[::-1,:,(n//2-np.arange(n))%n,:]])

def tube_mesh(k,i,a):
    cnt,_,n,_=a.shape
    size=cnt*n
    j=np.arange(size-n);q=j+1-(j%n==n-1)*n
    f=np.column_stack([j,q,q+n,j+n])
    j=np.arange(n);q=(j+1)%n
    ends=np.column_stack([q,j,j+size,q+size])
    faces=np.vstack([f,f[:,::-1]+size,ends,ends[:,::-1]+size-n])
    d=mesh(f'{k} slot {i}',a.transpose(1,0,2,3).reshape(-1,3),faces.tolist(),k)
    d.materials.append(mats['Bore'])
    j=np.arange(len(faces))
    d.polygons.foreach_set('material_index',((j>=len(f))&(j<2*len(f))).astype('i'))
    d.polygons.foreach_set('use_smooth',j<2*len(f))
    return d

def frame(s,salt,idx):
    # local across-sheet unit, longitudinal unit, chamber direction
    if salt:return s*FACE*X+SIDE[0]*V,V,Y,s*X
    return s*BOTTOM[s][idx][0]*X,s*X,Y,-V
def sheet(key,s,salt,idx,rows):
    base,u,v,w=frame(s,salt,idx)
    mid,R,th,_=SIDE if salt else BOTTOM[s][idx]
    coords=[port(i)-mid for i in range(9)] if salt else [LOW*i for i in range(-3,4)]
    count=rows if salt else rows+1
    extent=(rows+1)*ROW/2
    # Stitch hole cells at their shared vertices. The outer frame includes
    # a wider margin at the first and last columns and at the salt row ends.
    verts=[];faces=[];lookup={}
    def vert(x,y,z):
        p=tuple(round(t,6) for t in (x,y,z))
        if p not in lookup:
            lookup[p]=len(verts);verts.append(base+x*u+y*v+z*w)
        return lookup[p]
    for j in range(count):
        y=(j-(count-1)/2)*ROW
        for col,x in enumerate(coords):
            x0=-R if col==0 else x-LOW/2
            x1=R if col==len(coords)-1 else x+LOW/2
            y0=-extent if j==0 else y-ROW/2
            y1=extent if j==count-1 else y+ROW/2
            corners=[(x1,y1),(x0,y1),(x0,y0),(x1,y0),(x1,y1)]
            loops=[]
            for z in (0,th):
                outside=[];inside=[]
                for k in range(32):
                    a,b=corners[k//8:k//8+2]
                    t=k%8/8
                    outside.append(vert(a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t,z))
                    angle=pi/4+2*pi*k/32
                    inside.append(vert(x+BORE/2*cos(angle),y+BORE/2*sin(angle),z))
                loops.append((outside,inside))
            (a,b),(c,d)=loops
            for k in range(32):
                q=(k+1)%32
                faces.extend([(a[q],a[k],b[k],b[q]),(c[k],c[q],d[q],d[k]),(b[k],d[k],d[q],b[q])])
                if (j==count-1,col==0,j==0,col==len(coords)-1)[k//8]:
                    faces.append((a[k],a[q],c[q],c[k]))
    if np.dot(np.cross(u,v),w)<0:faces=[f[::-1] for f in faces]
    d=mesh(key+' perforated sheet',verts,faces,'Sheet')
    d['holes']=len(coords)*count
    return d

def chamber(key,s,salt,idx,rows):
    base,u,v,w=frame(s,salt,idx)
    _,R,th,wall=SIDE if salt else BOTTOM[s][idx]
    # Half-pipe back with an open end for the section view.
    pts=[];faces=[]
    for y in (-1,1):
        for r in (R,R-wall):
            for t in np.linspace(0,pi,65):
                pts.append(base+r*cos(t)*u+y*(rows+1)*ROW/2*v+(th+r*sin(t))*w)
    for i in range(64):
        for a,b in [(0,130),(130,195),(195,65),(65,0)]:
            faces.append((a+i,a+i+1,b+i+1,b+i))
    for i in (0,64):
        f=(i,i+65,i+195,i+130)
        faces.append(f[::-1] if i==0 else f)
    if np.dot(np.cross(u,v),w)>0:faces=[f[::-1] for f in faces]
    return mesh(key+' half shell',pts,faces,key.split()[0])

def coll(label):
    return bpy.data.collections.new(label)
def obj(c,data,name,xyz=(0,0,0)):
    o=bpy.data.objects.new(name,data)
    c.objects.link(o)
    o.location=Vector(xyz)/1000
    return o

import bmesh

def pattern(j):
    return [('Salt',i,rank) for rank,i in enumerate(SALT[j])]+[('Air',i,None) for i in AIR[j]]
families={}
waters=[('Water',i,None) for i in WATER]
for k,i,rank in waters+pattern(0)+pattern(1):
    if (k,i,rank) in families:continue
    a=tubes(k,i,rank)
    families[k,i,rank]=tube_mesh(k,i,a)
    if k!='Air':
        centers=a[:,0].mean(axis=1)
        assert np.all(np.diff(centers[:len(a)//2,2])>=-1e-6)
        for s,p in zip((-1,1),centers[[0,-1]]):
            target=([s*toe(i),0,-STOCK[s][0]] if k=='Water' else [s*(FACE+SIDE[2]),0,port(rank)])
            assert np.allclose(p,target)

def verify():
    # A water plane between both staggered patterns and the adjacent water
    # planes. Further planes are separated by more than their combined radii.
    group=[]
    for y,keys in [(0,waters),(-P,pattern(0)),(P,pattern(1)),(-ROW,waters),(ROW,waters)]:
        for k,i,rank in keys:
            d=families[k,i,rank]
            for side in ([-1,1] if k=='Air' else [1]):
                off=Vector(((side-1)*leg(i),y,0))/1000
                points=[v.co+off for v in d.vertices]
                bvh=BVHTree.FromPolygons(points,[p.vertices[:] for p in d.polygons])
                label=f'{k} {i} plane {y} side {side}'
                for other,name in group:
                    if bvh.overlap(other):raise ValueError((name,label))
                group.append((bvh,label))
    return len(group)
tested=verify()
print('Tube intersection check passed',tested,flush=True)
bottom_ports=[(name+' '+label,s,False,idx) for s,name in [(-1,'Feed'),(1,'Steam')]
              for idx,label in enumerate(['inner','outer'])]
ports=bottom_ports+[('Cold',-1,True,0),('Hot',1,True,0)]
plates={};backs={}
def orient(d):
    bm=bmesh.new();bm.from_mesh(d)
    assert all(e.is_manifold for e in bm.edges),d.name
    if bm.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
        bm.to_mesh(d)
    bm.free()
for key,s,salt,idx in ports:
    plates[key]=sheet(key,s,salt,idx,DEMO)
    backs[key]=chamber(key,s,salt,idx,DEMO)
    for d in (plates[key],backs[key]):orient(d)
    assert plates[key]['holes']==(9*DEMO if salt else 7*(DEMO+1))
    mid,R,th,wall=SIDE if salt else BOTTOM[s][idx]
    assert R-wall>(4 if salt else 3)*LOW+BORE/2
assert BORE*cos(pi/32)>24
gaps=[CENTERS[1]-CENTERS[0]-2*BOTTOM[s][0][1] for s in (-1,1)]
depths=[sum(BOTTOM[s][0][1:3]) for s in (-1,1)]
assert min(gaps)>0 and min(CENTERS)-max(BOTTOM[s][0][1] for s in (-1,1))>0
assert max(CENTERS)+max(BOTTOM[s][0][1] for s in (-1,1))<FACE
assert LIFT>max(depths)
count=0
with (OUT/'layout.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['manifold','row','column','tube_slot','x_mm','y_mm','z_mm','visual_hole_mm'])
    for key,s,salt,idx in ports:
        for j in range(NROW+int(not salt)):
            y=(j-(NROW-int(salt))/2)*ROW
            for col,i in enumerate(SALT[j%2] if salt else WATER[idx*7:idx*7+7]):
                pos=(s*FACE,y,port(col)) if salt else (s*toe(i),y,0.)
                writer.writerow([key,j+1,col+1,i,*[round(v,3) for v in pos],BORE])
                count+=1
assert count==2*(14*(NROW+1)+9*NROW)
report=dict(rows=NROW,water_positions=(NROW+1)*14,salt_paths=NROW*9,air_paths=NROW*8,
    air_slots=[[int(i+.5) for i in a] for a in AIR],checked_tubes=tested,intersections=[],
    csv_positions=count,full_length_mm=round(dimensions.LENGTH*1000,3),width_mm=2*(FACE+SIDE[2]+SIDE[1]),
    floor_raise_mm=LIFT,under_chamber_mm=[round(LIFT-d,1) for d in depths],
    height_above_floor_mm=LIFT+bend('Salt',12.5)+leg(12.5)+12,
    pitch_mm=[LOW,ROW],split_pitch_mm=toe(7)-toe(6),bank_centers_mm=CENTERS,bank_gaps_mm=[round(g,1) for g in gaps],
    bottom_sections_mm=BOTTOM,nominal_web_mm=[round(LOW-BORE,2),round(ROW-BORE,2)],
    salt_half_area_m2=pi/2*((SIDE[1]-SIDE[3])/1000)**2,
    salt_branch_m2=pi/4,bottom_half_area_m2=pi/2*(INSIDE/1000)**2,envelope_only=True)
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(report,flush=True)
if '--test' in sys.argv:sys.exit(0)

def color_view(sh):
    sh.light='STUDIO';sh.studio_light='paint.sl'
    sh.color_type='MATERIAL';sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.2;sh.curvature_valley_factor=.95
    sh.show_specular_highlight=True;sh.show_object_outline=False

shots=[]
def view(title,stem,groups,center,direction,scale,w=1720,h=1080):
    sc=bpy.context.scene if not shots else bpy.data.scenes.new(title)
    sc.name=title;bpy.context.window.scene=sc
    for c in groups:sc.collection.children.link(c)
    sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new(title);sc.world.color=(.89,.92,.95)
    sc.view_settings.view_transform='Standard'
    color_view(sc.display.shading);sc.display.shading.background_type='WORLD'
    sc.display.render_aa='8';sc.render.image_settings.file_format='PNG'
    sc.render.resolution_x=w;sc.render.resolution_y=h
    cam=bpy.data.cameras.new(title)
    cam.type='ORTHO';cam.ortho_scale=scale/1000;cam.clip_start=.001;cam.clip_end=150
    d=Vector(direction).normalized()
    o=obj(sc.collection,cam,title,center)
    o.location+=d*30;o.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    sc.camera=o;o.hide_set(True)
    sc['scope']='Geometric trial only. See docs/sg-detail.md for assumptions and open interfaces.'
    sc.render.filepath=str(OUT/(stem+'.png'))
    shots.append((sc,stem))

cwater=coll('01  Water and steam U tubes')
csalt=coll('02  Salt U tubes')
cair=coll('03  Air passages')
row=coll('04  Single repeat')
for j in range(DEMO+1):
    keys=[('Water',i,None) for i in WATER]
    if j<DEMO:keys+=pattern(j%2)
    for k,i,rank in keys:
        c={'Water':cwater,'Salt':csalt,'Air':cair}[k]
        y=(j-(DEMO-int(k!='Water'))/2)*ROW
        for s in ([-1,1] if k=='Air' else [1]):
            o=obj(c,families[k,i,rank],f'{k} | row {j+1:02} | slot {i}',((s-1)*leg(i),y,0))
            if j==DEMO//2:row.objects.link(o)
tubeset=[cwater,csalt,cair]
pieces=coll('05  Six perforated sheets')
shells=coll('06  Sectioned chambers')
bottom=coll('07  Bottom sheets')
sides=coll('08  Side sheets')
for k,_,st,idx in ports:
    o=obj(pieces,plates[k],k+' sheet')
    (sides if st else bottom).objects.link(o)
    obj(shells,backs[k],k+' chamber')
view('01   Lower assembly  |  eight repeats','assembly',tubeset+[pieces,shells],
     (0,0,510),(.32,-1,.28),3160,1700,1410)
view('02   Lower bends  |  one repeat','elbows',[row,pieces,shells],(0,0,240),(0,-1,0),2800,1800,1040)
view('03   Tube ends  |  shells removed','ends',tubeset+[pieces],(0,0,80),(.54,-1,-.67),2900,1750,1120)
view('04   Bottom sheets  |  from above','bottom',[bottom],(0,0,0),(0,0,-1),2110,1760,760)
view('05   Hot salt sheet  |  outside face','side',[sides],(FACE,0,253),(1,0,0),534,1260,1180)
view('06   Crown  |  nested returns','crown',tubeset,(0,0,TOP+345),(.39,-1,.30),1500,1550,1350)
cut=coll('11  Section through all contact rows')
for k,i,rank in families:
    r=leg(i)
    shape=profiles(64)[0 if k=='Water' else 2]
    # Short cut specimens of the right bank. The pitch and profiles are unchanged.
    part=tube_mesh(k,'cut '+str(i),np.array([np.array([r,0,z])+shape@np.array([X,Y]) for z in (0,50)]))
    for j in range(4+(k=='Water')):
        if k!='Water' and (k,i,rank) not in pattern(j%2):continue
        obj(cut,part,f'{k} profile {i}',(0,(j-(4-int(k!='Water'))/2)*ROW,0))
view('07   Tube profiles  |  contact section','air',[cut],(270,0,25),(0,0,1),410,1590,1070)
view('08   Full height  |  one repeat','row',[row,pieces,shells],(0,0,4610),(.14,-1,.05),11100,770,1750)
# Width comparison with distributed takeoffs. Long shells are continuous.
def ring_pipe(name,k,path,r,wall):
    c=np.arange(48)*2*pi/48
    shape=np.column_stack([np.cos(c),np.sin(c)])
    rings=[]
    for x,y,z,u,v in path:
        rings.append(np.array([x,y,z])+np.stack([r*shape,(r-wall)*shape])@np.array([u,v]))
    return tube_mesh(k,name,np.asarray(rings))
def block(name,width,length,height,mat):
    pts=[(x*width/2,y*length/2,z*height/2) for z in (-1,1) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return mesh(name,pts,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],mat)

L=1000*dimensions.LENGTH
BX=1374.
H=2110.
BAYS=8
man=coll('09  Salt header trial | bare envelopes')
half_long=coll('15  Half-shell salt envelopes')
pack=coll('10  Full length | tube bank envelopes')
for k,s,salt,idx in ports:
    obj(half_long if salt else pack,chamber(k,s,salt,idx,NROW),k+' full shell')
    _,R,th,_=SIDE if salt else BOTTOM[s][idx]
    base,u,v,w=frame(s,salt,idx)
    dims=(th,L,2*R) if salt else (2*R,L,th)
    obj(pack,block(k+' land',*dims,'Sheet'),k+' slab envelope',base+th/2*w)
    if not salt:continue
    main=ring_pipe(k,k,[(s*BX,y,H,X,-V) for y in (-L/2,L/2)],525,25)
    obj(man,main,k+' 1 m side header')
    path=[]
    for t in np.linspace(0,pi/2,24):
        path.append((s*(1124+250*sin(t)),0,253+250*(1-cos(t)),Y,s*cos(t)*V-sin(t)*X))
    path.append((s*BX,0,H-460,Y,-X))
    pipe=ring_pipe(k+' 360',k,path,195,15)
    for j in range(BAYS):
        obj(man,pipe,k+' takeoff '+str(j+1),(0,L*((j+.5)/BAYS-.5),0))
for s in (-1,1):
    obj(pack,block('Contact bank',345,L,7000,'Sheet'),'Contact envelope',(s*270,0,Z+3500))
    obj(pack,block('Lower fan',846,L,Z,'Edge'),'Spread envelope',(s*493,0,Z/2))
obj(pack,block('Crown',889,L,report['height_above_floor_mm']-LIFT-TOP,'Edge'),'Crown envelope',(0,0,(TOP+report['height_above_floor_mm']-LIFT)/2))
view('09   Distributed taps  |  bare envelopes','trial',[pack,man,half_long],(0,0,4300),(1,-.46,.33),20900,1800,1250)
view('10   Side header clearance  |  single unit','width',[man,row,pieces,shells],(0,0,1250),(0,-1,.0001),4470,1650,1360)
view('11   Manifolds  |  longitudinal view','headers',[man],(0,0,1050),(1,-.47,.66),19800,1860,840)
# End section corresponding to the previous gallery position. No plant routing changes.
report.update(salt_taps_per_side=BAYS,tap_bore_mm=360,header_centers_mm=[-BX,BX],
              bare_width_trial_mm=2*(BX+525),available_pitch_mm=2685.1,
              required_pitch_jackets_touching_mm=2*BX+925+875,
              chamber_end_feed_ratio=report['salt_branch_m2']/report['salt_half_area_m2'],
              chamber_centered_bay_ratio=report['salt_branch_m2']/report['salt_half_area_m2']/(2*BAYS))
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
# Alternative: two continuous side chambers widen above the elbow bank.
# Build open-ended sections, with a slot at the tube-sheet face.
slim=coll('12  Integral side plenums | open ends')
lower=coll('13  Bottom half shells')
for o in shells.objects:
    if o.name.startswith(('Steam','Feed')):lower.objects.link(o)
inner=[(1060,65),(1184,65),(1184,2900),(560,2900),(560,1850),(1060,600),(1060,466)]
outer=[(1060,40),(1209,40),(1209,2925),(535,2925),(535,1845),(1030,596),(1030,466)]

def poly_area(loop):
    return abs(sum(x*v-z*u for (x,z),(u,v) in zip(loop,loop[1:]+loop[:1])))/2
def channel(s,key,rows):
    # Thicken the ends of the section between the inside and outside outlines.
    v=[];f=[];n=len(inner)
    for j in (-1,1):
        for points in [inner,outer]:
            for x,z in points:v.append((s*x,j*(rows+1)*ROW/2,z))
    for i in range(n-1):
        for a,b in [(0,n),(n,3*n),(3*n,2*n),(2*n,0)]:
            f.append((a+i,a+i+1,b+i+1,b+i))
    for i in (0,n-1):
        end=(i,i+n,i+3*n,i+2*n)
        f.append(end if i==0 else end[::-1])
    if s>0:f=[face[::-1] for face in f]
    return mesh(key+' integral channel',v,f,key)
long_slim=coll('14  Long side plenums')
for s,key in [(-1,'Cold'),(1,'Hot')]:
    for c,rows in [(slim,DEMO),(long_slim,NROW)]:
        obj(c,channel(s,key,rows),key+' integral side chamber')
# Check the solid channel faces against the tube surfaces in the section.
def tree(o):
    return BVHTree.FromPolygons([v.co+o.location for v in o.data.vertices],
                                [p.vertices[:] for p in o.data.polygons])
view('12   Integral salt chambers  |  alternative','integral',[slim,pieces,lower,row],
     (0,0,1290),(0,-1,0),3700,1390,1710)
view('13   Side chamber  |  inner shoulder','shoulder',[slim,pieces,lower,*tubeset],
     (0,0,685),(.33,-1,.23),3190,1540,1350)
view('14   Integral manifolds  |  full length','long',[pack,long_slim],
     (0,0,4300),(1,-.46,.33),20900,1800,1250)
# Gallery envelope includes the two different insulation reservations.
report.update(integral_clear_area_m2=poly_area(inner)/1e6,
              gross_two_side_volume_m3=poly_area(inner)*2*L/1e9,
              integral_outer_width_mm=2*max(x for x,z in outer),
              integral_jacket_gap_mm=2685.1-2*max(x for x,z in outer)-400-350)
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')

# Both longitudinal ends have detachable D-shaped covers. Closure thickness,
# grip and fastener outlines are illustrations only, excluded from sheet mass.
seated=coll('16  Removable covers | near end')
rear=coll('17  Removable covers | far end')
exploded=coll('18  Covers | withdrawn 380 mm')
longends=coll('19  Full length | both sets of covers')
service=coll('20  Tool travel | envelope only')
def extrude(name,points,depth,material):
    n=len(points)
    pts=[(x,y,z) for y in (0,depth) for x,z in points]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    d=mesh(name,pts,faces,material)
    orient(d)
    return d

def cap_profile(r,top):
    return [(-r,top),(r,top)]+[(r*cos(t),-r*sin(t)) for t in np.linspace(0,pi,65)]
def polygon(r,n):
    return [(r*cos(t),r*sin(t)) for t in np.arange(n)*2*pi/n]
head=extrude('Closure head',polygon(10,6),10,'Hardware')
washer=extrude('Closure washer',polygon(13,32),3,'Trim')
extension=380.
for key,s,_,idx in bottom_ports:
    mid,R,d,t=BOTTOM[s][idx]
    face=extrude(key+' | cover',cap_profile(R-3,45),40,'Cover')
    edge=extrude(key+' | joint',cap_profile(R-2,46),4,'Trim')
    grip=extrude(key+' | handling boss',polygon(27,40),18,'Trim')
    hub=extrude(key+' | handling boss face',polygon(21,40),6,'Hardware')
    radius=(R+INSIDE)/2
    bolts=[(radius*cos(a),-radius*sin(a)) for a in np.linspace(.1,pi-.1,9)]
    bolts+=[(x,23) for x in np.linspace(-R+28,R-28,6)]
    for c,end,run,extra in [(seated,-1,DEMO,0),(rear,1,DEMO,0),(exploded,-1,DEMO,extension),
                            (longends,-1,NROW,0),(longends,1,NROW,0)]:
        y=(run+1)*ROW/2+extra
        def place(data,title,dy,x=0,z=0):
            part=obj(c,data,key+' | '+title+(' near' if end<0 else ' far'),(s*mid+x,end*(y+dy),-d+z))
            if end<0:part.rotation_euler.z=pi
        place(edge,'joint',0)
        place(face,'removable cover',4)
        place(grip,'boss',44,0,-63)
        place(hub,'boss face',62,0,-63)
        for x,z in bolts:
            place(washer,'washer',44,x,z)
            place(head,'hex head',47,x,z)
    assert R-3>INSIDE and d>46 and mid+R<FACE
    assert R+0.1<min(CENTERS[0],(CENTERS[1]-CENTERS[0])/2)

# A small offset head illustrates the reserved straight path. No tooling loads
# or kinematics are inferred. The guide stops flush with the outer tube mouth.
x=CENTERS[1];z=-STOCK[1][0]
for name,w,l,h,dx,y,depth,mat in [
    ('Carriage envelope',76,245,46,0,-95,57,'Access'),
    ('Sliding head',44,48,17,0,0,25.5,'Trim'),
    ('Index arm',114,22,11,49,0,11.5,'Cover'),
    ('Retrieval stem',20,330,20,0,-382,57,'Trim')]:
    obj(service,block(name,w,l,h,mat),name,(x+dx,y,z-depth))
socket=ring_pipe('Tool socket','Cover',[(0,0,u,X,Y) for u in (-17,-6)],20,10)
obj(service,socket,'Guide socket',(x+126,0,z))
probe=ring_pipe('Inspection guide','Hardware',[(0,0,u,X,Y) for u in (-24,0)],10,3)
obj(service,probe,'Outer tube guide',(x+126,0,z))
# Check the tool against the inner arc in all seven indexing positions.
# A translation along the open length leaves this cross-section unchanged.
tool_radius=max(hypot(126+10,24),hypot(146,17),hypot(38,80))
assert tool_radius<INSIDE*cos(pi/128) and 20<BORE
for part in service.objects:
    assert not tree(part).overlap(tree(lower.objects['Steam outer chamber']))
    assert not tree(part).overlap(tree(bottom.objects['Steam outer sheet']))
    orient(part.data)
# Test shoulder and drilled plates using actual tube surfaces from A, B
# and their neighboring water rows. Use interior and endmost repeats.
boundaries=[(o.name,tree(o)) for o in [*slim.objects,*pieces.objects]]
checked=0
for c in tubeset:
    for tube in c.objects:
        if not any(f'row {j:02}' in tube.name for j in (1,2,8,9)):continue
        tmesh=tree(tube)
        for name,bvh in boundaries:
            assert not bvh.overlap(tmesh),(name,tube.name)
        checked+=1
report.update(boundary_tubes_checked=checked,access_ends=8,access_bore_mm=305,
              cover_projection_mm=68,cover_display_offset_mm=extension,
              max_tool_envelope_radius_mm=round(tool_radius,2),
              minimum_axial_tool_radius_margin_mm=round(INSIDE*cos(pi/128)-tool_radius,2),
              gallery_roof_interface_shift_mm=round(report['height_above_floor_mm']-dimensions.HEIGHT*1000,1))
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
shots[13][0].collection.children.link(longends)
shots[8][0].collection.children.link(longends)
base=[pieces,lower,*tubeset]
view('15   Four manifolds  |  near covers removed','open',base+[rear],
     (0,0,313),(.32,-1,-.24),2820,1940,1220)
view('16   End access  |  seated','closed',base+[seated,rear],
     (0,0,195),(.26,-1,-.19),2760,1940,1110)
view('17   End access  |  withdrawn','withdrawn',base+[exploded,rear],
     (0,-154,16),(.54,-1,-.68),2760,1940,1100)
view('18   Open steam end  |  tool envelope','tool',[bottom,lower,service,rear,cwater],
     (735,-180,-295),(.31,-1,-.39),840,1540,1130)
view('19   Opposite end  |  covers removed','far',base+[seated],
     (0,0,155),(-.3,1,-.3),2760,1940,1120)
view('20   All eight covers  |  full length','service',[pack,longends],
     (0,0,0),(.86,-.48,-.53),19200,1880,830)
view('21   Outer tube access  |  shell removed','guide',[bottom,service,cwater],
     (788,-65,-277),(.29,-.52,-1),645,1540,1160)
view('22   Four open shells  |  below the sheets','below',[bottom,lower,rear,cwater],
     (0,0,-246),(.28,-1,-.44),2260,1920,780)
# Stepped alternative. Both plant tie-ins face -Y. Lengths in mm.
AX=1600.
SCHEDULE=(1000,875,700,500)
TAPS=[L*((j+.5)/BAYS-.5) for j in range(BAYS)]
TRANSITIONS=[TAPS[j]+300 for j in (1,3,5)]
RUNOUT=400.
PAIR=5500.
GAS_X=-AX  # Cold salt outlet, large end of the return header.
GAS_Y=(TAPS[0]+TAPS[1])/2
stepped=coll('21  Stepped round headers')
branches=coll('22  Curved 360 mm connections')
compact=coll('23  Compact salt manifolds with ports')
gas=coll('24  Gas collector | cold outlet')
paired=coll('25  Adjacent generator | widened pitch')
cutaway=coll('26  First station | open section')
pitch=coll('27  Insulation allowances at inlet')
# Section shown on its own, centered on the first station.
def solid(name,a,b,r,mat='Trim',n=80):
    p,q=np.asarray(a),np.asarray(b)
    normal=(q-p)/np.linalg.norm(q-p)
    u=Y if abs(normal[1])<.9 else X
    v=np.cross(normal,u)
    pts=[z+r*(u*cos(t)+v*sin(t)) for z in (p,q) for t in np.arange(n)*2*pi/n]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n))
    d=mesh(name,pts,faces,mat)
    for f in list(d.polygons)[2:]:f.use_smooth=True
    return d

def subtract(data,cutter):
    # Evaluate in an isolated collection. The resulting mesh has real nozzle openings.
    a=obj(bpy.context.scene.collection,data,'Blank')
    b=obj(bpy.context.scene.collection,cutter,'Cutter')
    mod=a.modifiers.new('Machine opening','BOOLEAN')
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=b
    deps=bpy.context.evaluated_depsgraph_get()
    result=bpy.data.meshes.new_from_object(a.evaluated_get(deps))
    for o in (a,b):bpy.data.objects.remove(o,do_unlink=True)
    assert len(result.polygons)>0
    bm=bmesh.new();bm.from_mesh(result)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=0.000002)
    bm.to_mesh(result);bm.free()
    orient(result)
    return result

def round_main(k,s):
    stations=[(-L/2,SCHEDULE[0])]
    for i,y in enumerate(TRANSITIONS):
        stations.extend([(y,SCHEDULE[i]),(y+RUNOUT,SCHEDULE[i+1])])
    stations.append((L/2,SCHEDULE[-1]))
    circ=np.array([X*cos(t)-V*sin(t) for t in np.arange(96)*2*pi/96])
    rings=np.array([s*AX*X+y*Y+H*V+np.stack([(d/2+25)*circ,d/2*circ]) for y,d in stations])
    d=tube_mesh(k,'stepped bore',rings);orient(d)
    for j,y in enumerate(TAPS):
        r=SCHEDULE[j//2]/2
        d=subtract(d,solid('Port',(s*AX,y,H-r-80),(s*AX,y,H),180))
    if s*AX==GAS_X:
        d=subtract(d,solid('Gas port',(GAS_X,GAS_Y,H),(GAS_X,GAS_Y,H+590),65))
    return d

def drop(k,s,d):
    # Sweep out from the chamber, then tangent up to the changing header radius.
    path=[(s*1100,0,SIDE[0],Y,s*V)]
    for t in np.linspace(0,pi/2,41):
        path.append((s*(1290+310*sin(t)),0,SIDE[0]+310*(1-cos(t)),Y,s*cos(t)*V-sin(t)*X))
    path.append((s*AX,0,H,Y,-X))
    wall=ring_pipe(k+' curved drop',k,path,195,15);orient(wall)
    for x,z,r,n in [(FACE+SIDE[2],SIDE[0],SIDE[1],128),(AX,H,d/2+25,96)]:
        wall=subtract(wall,solid('Seat',(s*x,-240,z),(s*x,240,z),r,k,n))
    return wall

def half_section(data,y0,extent):
    # Cut 1.5 mm off center to avoid coincident faces at the bore seam.
    for y in [y0+1.5-10000,y0+extent+10000]:
        blank=block('Section plane',6000,20000,10000,'Trim')
        for v in blank.vertices:v.co.y+=y/1000
        data=subtract(data,blank)
    return data

for s,k in [(-1,'Cold'),(1,'Hot')]:
    main=round_main(k,s)
    h=obj(stepped,main,k+' header | 1000 - 875 - 700 - 500')
    h['bore_mm']=list(SCHEDULE);h['direction']='inlet' if s>0 else 'return'
    ch=chamber(k,s,True,0,NROW);orient(ch)
    for j,y in enumerate(TAPS):
        ch=subtract(ch,solid('Branch opening',(s*1070,y,SIDE[0]),(s*1340,y,SIDE[0]),180))
    obj(compact,ch,k+' semicircle | eight ports')
    for i,d in enumerate(SCHEDULE):
        data=drop(k,s,d)
        for j in (2*i,2*i+1):
            o=obj(branches,data,f'{k} drop {j+1:02} | {d} to 360',(0,TAPS[j],0))
            o['station_mm']=TAPS[j];o['header_bore_mm']=d
        if not i:
            obj(cutaway,half_section(data,0,650),k+' open elbow')
    for data,label in [(main,'header'),(ch,'half shell')]:
        obj(cutaway,half_section(data,TAPS[0],650),k+' open '+label,(0,-TAPS[0],0))
    for c,x,z,r in [(stepped,AX,H,275),(compact,FACE+SIDE[2],SIDE[0],SIDE[1])]:
        if c==stepped:
            obj(c,solid(k+' plug',(s*x,L/2,z),(s*x,L/2+25,z),r,k,96),k+' blind end')
        else:
            pts=[(s*(x+r*sin(t)),z+r*cos(t)) for t in np.linspace(0,pi,65)]
            for sign in (-1,1):
                obj(c,extrude(k+' closure',pts,15,k),k+' half shell end',(0,sign*L/2-(15 if sign<0 else 0),0))

# One vessel per generator, using the nominal 600 x 1000 envelope in the coolant draft.
def vertical(label,z1,z2,r,mat):
    obj(gas,solid(label,(GAS_X,GAS_Y,z1),(GAS_X,GAS_Y,z2),r,mat),label)
base_z=H+525+180
neck=ring_pipe('Gas riser','Cover',[(GAS_X,GAS_Y,z,X,Y) for z in (H+400,base_z)],80,15)
orient(neck)
neck=subtract(neck,solid('Gas seat',(GAS_X,GAS_Y-200,H),(GAS_X,GAS_Y+200,H),525,'Cold',96))
obj(gas,neck,'Gas collector neck')
vertical('Gas collector | envelope',base_z,base_z+1000,300,'Cover')
for dz in (65,935):vertical('Collector band',base_z+dz-15,base_z+dz+15,310,'Trim')
vertical('Gas connection stub',base_z+1000,base_z+1150,25,'Hardware')
vertical('Gas connection flange',base_z+1120,base_z+1140,56,'Trim')
groups=[stepped,branches,compact,gas]
# Turbine end (+Y). Both Y fittings and all four nozzles are open wall meshes.
# Keep the existing water and steam branch envelopes at the gallery interface.
connections=coll('28  Feedwater split and steam merge')
ported=coll('29  Bottom manifolds with top ports')
tie=coll('30  Insulated tie-in sections')
deck=coll('31  Trial deck platform')
inner_view=coll('32  Section through both Y bores')
shell_view=coll('35  Secondary chambers and plates')
end_view=coll('33  Turbine end | removable covers')
withdrawn=coll('34  Turbine end | withdrawn covers')
YEND=L/2
# Extend only the four secondary sheets and half shells at the turbine end.
EXTRA=800.
YFACE=YEND+EXTRA
YPORT=YEND+EXTRA/2
BEND_R=460.
YCURVE=YPORT+BEND_R
YFORK=YCURVE+200+1160
YMAIN=YFORK+1300
ZMAIN=900.
# (bore, OD) per step, radial jacket at tie-in. Provisional transition geometry.
services={'Feed':(-1,(375,525),(275,385),(195,275),175),
          'Steam':(1,(425,655),(305,475),(220,340),350)}
# A Y wall is built directly as a pair of partially overlapping circular
# lobes. At each station keep the exposed arcs only. Split each skin at its
# own tangency station to avoid phantom diaphragms across the junction.
def fork(key,s,trunk,legpair):
    n=64
    verts=[];faces=[];ids={}
    def vertex(x,y,z):
        pt=tuple(round(v,6) for v in (x,y,z))
        if pt not in ids:
            ids[pt]=len(verts)
            verts.append(pt)
        return ids[pt]
    def stitch(a,b):
        for i in range(n):
            faces.append((a[i],a[i+1],b[i+1],b[i]))
    def profile(t,skin):
        q=t*t*(3-2*t)
        return 240*q,(trunk[skin]*(1-q)+legpair[skin]*q)/2
    skins=[]
    for skin in range(2):
        lo,hi=0.,1.
        for _ in range(50):
            m=(lo+hi)/2
            dx,rad=profile(m,skin)
            if dx<rad:lo=m
            else:hi=m
        split=(lo+hi)/2
        ends={}
        for hand in (-1,1):
            prev=None
            # Denser sampling at the crotch of the tee.
            times=[split*(1-u*u) for u in np.linspace(1.,0.,32)]
            times+=list(np.linspace(split,1.,20)[1:])
            for t in times:
                dx,rad=profile(t,skin)
                theta=pi if t>=split else np.arccos(-dx/rad)
                ring=[vertex(s*495+hand*(dx+rad*cos(a)),YFORK-1160*t,ZMAIN+rad*sin(a))
                      for a in np.linspace(-theta,theta,n+1)]
                if prev is not None:stitch(prev,ring)
                else:ends[hand,0]=ring
                prev=ring
            ends[hand,1]=prev
        skins.append(ends)
    for end in skins[0]:stitch(skins[0][end],skins[1][end])
    data=mesh(key+' swept Y',verts,faces,key)
    bm=bmesh.new();bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    assert all(v.is_manifold for v in bm.verts),key
    bm.to_mesh(data);bm.free()
    orient(data)
    data.materials.append(mats['Bore'])
    count=(32+19-1)*2*n
    for p in data.polygons:
        p.use_smooth=p.index<2*count
        if p.index<count:p.material_index=1
    return data

def reducer(key,s,full,trunk):
    circ=np.array([X*cos(t)+V*sin(t) for t in np.arange(128)*2*pi/128])
    rings=[]
    for y in [YMAIN,*np.linspace(YFORK+910,YFORK+100,25),YFORK]:
        q=ramp(y,YFORK+100,YFORK+910)
        loc=s*(495+155*q)*X+y*Y+ZMAIN*V
        rings.append([loc+(.5*(full[i]*q+trunk[i]*(1-q)))*circ for i in (1,0)])
    d=tube_mesh(key,'eccentric reducer',np.array(rings))
    orient(d)
    return d

def section_y(data):
    cut=block('Through bore',4500,26000,5000,'Trim')
    for v in cut.vertices:v.co.z+=(ZMAIN-1.5-2500)/1000
    return subtract(data,cut)

def downturn(key,x,legpair):
    path=[(x,YFORK-1160,ZMAIN,X,V)]
    for a in np.linspace(0,pi/2,41):
        path.append((x,YCURVE-BEND_R*sin(a),ZMAIN-BEND_R*(1-cos(a)),X,-Y*sin(a)+V*cos(a)))
    path.append((x,YPORT,0,X,-Y))
    circle=np.array([(cos(t),sin(t)) for t in np.arange(64)*2*pi/64])
    rings=[np.array([x,y,z])+np.stack([circle*(D/2) for D in legpair[::-1]])@np.array([a,b])
           for x,y,z,a,b in path]
    elbow=tube_mesh(key,'top elbow',np.asarray(rings))
    orient(elbow)
    return elbow

# Keep the salt end, tube field and all original inspection studies unchanged.
for o in pack.objects:
    if not o.name.startswith(('Steam','Feed')):ported.objects.link(o)
for o in longends.objects:
    if ' far' in o.name:o.location.y+=EXTRA/1000
for o in longends.objects:
    if ' far' in o.name:
        end_view.objects.link(o)
        cp=o.copy();cp.location.y+=extension/1000;withdrawn.objects.link(cp)
obj(deck,block('Annex deck',5100,L+6000,90,'Sheet'),'Deck top | below water sheet',(0,1200,-LIFT-45))
# Side seats match the low steel rails in the gallery.
for sign in (-1,1):
    mid,radius,depth,_=BOTTOM[sign][-1]
    x=sign*(mid+radius+50)
    for name,w,lo,hi in [('seat',100,-depth-140,-depth+90),('web',48,-LIFT+45,-depth-140),
                         ('sole',240,-LIFT,-LIFT+45)]:
        obj(deck,block(name,w,L+EXTRA,hi-lo,'Edge'),'Side rail | '+name,(x,EXTRA/2,(hi+lo)/2))
for key,(s,full,trunk,legpair,jacket) in services.items():
    tee=fork(key,s,trunk,legpair)
    red=reducer(key,s,full,trunk)
    for part,label in [(tee,'Y branch'),(red,'taper to gallery')]:
        obj(connections,part,key+' | '+label)
        obj(inner_view,section_y(part),key+' | section '+label)
    jacket_R=full[1]/2+jacket
    wrap=ring_pipe(key+' jacket','Sheet',[(s*650,y,ZMAIN,X,V) for y in (YMAIN-230,YMAIN)],jacket_R,jacket)
    orient(wrap)
    obj(tie,wrap,key+' | jacket section')
    for idx,tag in enumerate(('inner','outer')):
        mid,R,d,t=BOTTOM[s][idx]
        x=s*mid
        label=key+' '+tag
        # Use the original thickness through the extension. Machine the port
        # through the flat face and leave the curved chamber wall continuous.
        slab=block(label+' plate',2*R,L+EXTRA,d,'Sheet')
        for v in slab.vertices:
            v.co+=Vector((x,EXTRA/2,-d/2))/1000
        slab.update()
        slab=subtract(slab,solid('Top port',(x,YPORT,-d-10),(x,YPORT,10),legpair[0]/2,key,64))
        shell=chamber(key,s,False,idx,NROW)
        for v in shell.vertices:
            if v.co.y>0:v.co.y+=EXTRA/1000
        shell.update()
        orient(shell)
        bm=bmesh.new();bm.from_mesh(shell)
        assert all(e.is_contiguous for e in bm.edges),label
        assert abs(bm.calc_volume(signed=True)*1e9/((L+EXTRA)*pi*(R**2-(R-t)**2)/2)-1)<.0005,label
        bm.free()
        for data,name in [(slab,'top entry sheet'),(shell,'continuous shell')]:
            part=obj(ported,data,label+' | '+name)
            shell_view.objects.link(part)
        bendpipe=downturn(key,x,legpair)
        obj(connections,bendpipe,key+' | '+tag+' top elbow')
        obj(inner_view,section_y(bendpipe),key+' '+tag+' | section')

unit=groups+[ported,longends,connections]
for c in unit:
    for o in c.objects:
        cp=o.copy();cp.name='B | '+o.name;cp.location.x+=PAIR/1000
        paired.objects.link(cp)
for x,s,r in [(AX,1,925),(PAIR-AX,-1,875)]:
    obj(pitch,ring_pipe('Jacket','Sheet',[(x,y,H,X,-V) for y in [-L/2-5,-L/2+240]],r,r-525),'Insulation allowance')
view('23   Stepped salt headers  |  eight drops per side','stepped',groups,(0,0,1610),(-.98,-.50,.62),19400,2150,945)
view('24   Cold outlet  |  gas collector and last expansion','collector',unit,(-1300,-6400,1650),(-1,-.52,.32),6200,1650,1430)
view('25   Flow path  |  section through first station','passage',[cutaway,pieces,lower,*tubeset],(0,0,1090),(.09,-1,.125),4750,1840,1440)
view('26   Complete generator  |  cold side','complete',unit,(0,760,3950),(-1,-.49,.30),22600,1880,1320)
view('27   Widened pitch  |  large-end insulation sections','spacing',unit+[paired,pitch],(PAIR/2,-L/2,1100),(0,-1,0),10650,2100,1290)
view('28   Cold return  |  four diameters','return',groups,(0,0,1470),(-1,.37,.18),19600,2180,725)

view('29   Feedwater split and steam merge  |  top entry','split',[connections,shell_view,end_view],
     (0,YEND+1310,410),(-.54,1,1.5),4760,1780,1330)
view('30   End access  |  covers withdrawn','clearance',[shell_view,connections,withdrawn,tie,deck],
     (0,YFACE,490),(0,1,0),3580,1720,1230)
view('31   Twin Y connections  |  open bores','bores',[inner_view],
     (0,YEND+1670,ZMAIN),(0,.001,-1),4260,1640,1460)
view('32   Platform steam generator  |  turbine end','raised',unit+[tie,deck],
     (0,1450,3600),(.90,.67,.31),24000,1980,1510)
view('33   Four curved takeoffs  |  from above','risers',[connections,shell_view,end_view],
     (40,YEND+1050,360),(.96,.46,.65),5700,1840,1260)

view('34   Inspection covers  |  axial withdrawal','access_split',[shell_view,connections,withdrawn,tie,deck],
     (0,YFACE+410,345),(-.59,1,.20),5040,1790,1210)

# Section through the outboard steam port. Cut away the near half of
# the shell, port and elbow to show the continuous passage.
section=coll('36  Steam entry | section at outer port')
for c in (shell_view,connections):
    for o in c.objects:
        if not o.name.startswith(('Steam outer |','Steam | outer top elbow')):continue
        cutter=block('Section cut',3000,26000,4000,'Trim')
        for v in cutter.vertices:v.co.x+=(735+1.5+1500)/1000
        cutter.update()
        obj(section,subtract(o.data.copy(),cutter),'Section / '+o.name)
for o in end_view.objects:
    if o.name.startswith('Steam outer |'):section.objects.link(o)
# A small section of the tube-field envelope shows where the extra land starts.
obj(section,block('Tube field',160,1500,1800,'Edge'),'Tube bank limit',(650,YEND-750,900))
obj(section,block('Platform',500,3500,90,'Sheet'),'Platform section',(650,YPORT,-LIFT-45))
view('35   Steam entry  |  section through the sheet','port',[section],
     (735,YPORT+130,115),(1,.20,.15),2750,1740,1360)

# Test every bore on the finished meshes. Sample both legs and chords of the elbow.
def clear_line(bvhs,a,b):
    q=Vector(a)/1000
    vec=Vector(b)/1000-q
    for bvh in bvhs:
        assert bvh.ray_cast(q,vec.normalized(),vec.length)[0] is None,(a,b)
assert len(branches.objects)==16
for s,k in [(-1,'Cold'),(1,'Hot')]:
    main=tree(next(o for o in stepped.objects if o.name.startswith(k+' header')))
    shell=tree(next(o for o in compact.objects if o.name.startswith(k+' semicircle')))
    clear_line([main],(s*AX,-L/2,H),(s*AX,L/2,H))
    for j,y in enumerate(TAPS):
        drop_tree=tree(branches.objects[f'{k} drop {j+1:02} | {SCHEDULE[j//2]} to 360'])
        for off in (-155,0,155):
            path=[(s*1100,y+off,SIDE[0])]
            path.extend((s*(1290+310*sin(t)),y+off,SIDE[0]+310*(1-cos(t))) for t in np.linspace(0,pi/2,9))
            path.append((s*AX,y+off,H))
            for a,b in zip(path,path[1:]):clear_line([main,shell,drop_tree],a,b)
    if k=='Cold':
        neck_tree=tree(gas.objects['Gas collector neck'])
        for offset in (-50,0,50):
            clear_line([main,neck_tree],(-AX+offset,GAS_Y,H),(-AX+offset,GAS_Y,base_z-1))
    else:
        # At the former riser the hot header must have an intact 500 mm bore radius.
        hit=main.ray_cast(Vector((AX,GAS_Y,H))/1000,Vector((0,0,1)))
        assert hit[0] is not None and abs(hit[3]-.5)<.0001,hit
for c in groups+[cutaway,pitch]:
    for o in c.objects:orient(o.data)
bare=2*AX+SCHEDULE[0]+50
gap=PAIR-bare-400-350
assert gap>0 and all(t+RUNOUT<TAPS[2*i+2]-195 for i,t in enumerate(TRANSITIONS))
report.update(stepped_header_ids_mm=SCHEDULE,stepped_header_axes_mm=[-AX,AX],
    stepped_header_elevation_mm=H,stepped_bare_width_mm=bare,stepped_spacing_mm=PAIR,
    stepped_jacket_gap_mm=gap,stepped_taps_y_mm=TAPS,reducer_starts_mm=TRANSITIONS,
    reducer_length_mm=RUNOUT,curved_connections_checked=len(branches.objects),
    gas_collector_header="cold outlet",gas_collector_center_mm=[GAS_X,GAS_Y,base_z+500],gas_collector_envelope_mm=[600,1000])
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')

# Independently trace each nominal route through the finished walls. The
# longitudinal and vertical tests continue inside each 305 mm chamber.
clearances={}
checked_routes=0
for key,(s,full,trunk,legpair,jacket) in services.items():
    walls=[tree(o) for o in connections.objects if o.name.startswith(key+' |')]
    walls.extend(tree(o) for o in ported.objects if o.name.startswith(key))
    for i,mid in enumerate(CENTERS):
        x=s*mid
        d=STOCK[s][0]
        points=[(s*650,YMAIN,ZMAIN)]
        points.extend((s*(495+155*ramp(y,YFORK+100,YFORK+910)),y,ZMAIN)
                      for y in np.linspace(YFORK+910,YFORK,18))
        points.extend((s*495+(x-s*495)*ramp(t,0,1),YFORK-1160*t,ZMAIN)
                      for t in np.linspace(0,1,25)[1:])
        points.extend((x,YCURVE-BEND_R*sin(a),ZMAIN-BEND_R*(1-cos(a)))
                      for a in np.linspace(0,pi/2,21))
        points.append((x,YPORT,-d-75))
        for off in (-45,0,45):
            for a,b in zip(points,points[1:]):
                clear_line(walls,np.array(a)+off*X,np.array(b)+off*X)
        clear_line(walls,(x,-YEND+1,-d-75),(x,YFACE-1,-d-75))
        checked_routes+=1
    clearances[key]=LIFT+ZMAIN-full[1]/2-jacket
    assert clearances[key]>=150
assert checked_routes==4
assert not any(tree(a).overlap(tree(b)) for a in connections.objects if a.name.startswith('Feed')
               for b in connections.objects if b.name.startswith('Steam'))
# The 380 mm cover stroke sweeps the axial space in front of each half shell.
# Conservative bound over the entire service-end span, including the jackets.
bottom=min(1000*v.co.z for c in (connections,tie) for o in c.objects for v in o.data.vertices
           if v.co.y*1000>=YFACE-10)
assert bottom>0 and YMAIN-230>YFACE+extension+68
assert YPORT-max(v[3][1]/2 for v in services.values())>YEND
assert not any(tree(o).overlap(tree(q)) for o in withdrawn.objects for q in connections.objects)
report.update(turbine_bores_mm={k:[a[0],b[0],c[0]] for k,(s,a,b,c,j) in services.items()},
    checked_secondary_routes=checked_routes,branch_inset_mm=YFACE-YPORT,
    secondary_extension_mm=EXTRA,secondary_length_mm=L+EXTRA,secondary_stub_mm=YMAIN-YEND,
    branch_entry="top",branch_outboard_mm=YPORT-YEND,
    gallery_tie_in_above_deck_mm=ZMAIN+LIFT,insulated_deck_gap_mm=clearances,
    service_end_clearance_bound_mm=round(bottom+min(STOCK[s][0] for s in (-1,1))-46,1),
    lowered_mm=2200-LIFT)
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n')

from sg_detail_review import review,dimensioned
dimensioned(OUT,inner,outer,report,650.,BOTTOM)
review(OUT,report,shots)

# Set outward normals for the closed channel wall meshes.
for c in (slim,long_slim,half_long,shells,pack,man):
    for ob in c.objects:
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        assert all(e.is_manifold for e in bm.edges), ob.name
        if bm.calc_volume(signed=True)<0:
            bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
            bm.to_mesh(ob.data)
        bm.free()
for sc,stem in shots:
    bpy.context.window.scene=sc
    if '--build-only' not in sys.argv and ('--headers-only' not in sys.argv or (sc, stem) in shots[22:]):
        bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+stem+'.png'
opener=shots[28][0];bpy.context.window.scene=opener
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active
        sp.overlay.show_overlays=False;sp.clip_start=.0005;sp.clip_end=200
        sp.shading.type='SOLID';color_view(sp.shading)
        sp.use_local_camera=False
        sp.region_3d.view_location=(0,(YEND+1310)/1000,.41);sp.region_3d.view_distance=3.5
        sp.region_3d.view_rotation=opener.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=4
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'sg-detail.blend'),compress=True)
