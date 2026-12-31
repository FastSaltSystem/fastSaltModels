"""Bolted water and steam chambers and separate air ducts. Geometry in mm, native Blender units in m."""
import math
from pathlib import Path
import bpy,bmesh,numpy as np,json
from math import pi,sin,cos,hypot,sqrt
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
out=root/'outputs/sg-skirtless'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'baselines/sg-lower-covers-2026-12-31/WISTR-lower-assembly.blend'),load_ui=False)
win=bpy.context.window
C=bpy.data.collections
group=C.new
base=C['Study | Module with fixed rims']
repeat=next(c for c in base.children if c.name.startswith('08 |')).objects[2].instance_collection
post=next(o for o in C['Repeat | support without foundation bolts'].objects if o.name.startswith('Box 01'))
assert np.allclose(np.array(post.dimensions)*1000,[193,414.6,12889],atol=.1)
def material(name,color):
 m=bpy.data.materials.new(name)
 m.diffuse_color=tuple((x/255)**2.2 for x in bytes.fromhex(color))+(1,)
 return m
navy=material('Steel support','344962')
satin=material('Machined steel','a6bbcc')
sky=material('Water','268cd3')
hot=material('Steam','ce5033')
gold=material('Salt','f5aa33')
teal=material('Air','00ae98')
dark=material('Tube interiors','20364b')
shoe=material('Saddle','617b91')
band=material('Band','435681')
sheetcut=material('Tube sheet cut','8aafc7')
cut=material('Cover cut','e6b16d')
def mesh(g,label,v,f,m,smooth=False):
 me=bpy.data.meshes.new(label);me.from_pydata((np.array(v)/1000).tolist(),[],f);me.update()
 me.materials.append(m)
 o=bpy.data.objects.new(label,me);g.objects.link(o)
 if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
 return o
def instance(g,source,name,y):
 o=bpy.data.objects.new(name,None);o.instance_type='COLLECTION';o.instance_collection=source
 g.objects.link(o);o.location.y=y/1000
def copy(g,o):
 b=o.copy();g.objects.link(b);return b
def bridge(arr,n,close=False):
 return [(j*n+i,j*n+(i+1)%n,((j+1)%arr)*n+(i+1)%n,((j+1)%arr)*n+i) for j in range(arr-1+int(close)) for i in range(n)]
def lathe(g,name,x,rz,m):
 n=128
 v=[(x+r*cos(i*2*pi/n),r*sin(i*2*pi/n),z) for r,z in rz for i in range(n)]
 obj=mesh(g,name,v,bridge(len(rz),n,True),m,True)
 for p in obj.data.polygons:
  if abs(p.normal.z)>.99999:p.use_smooth=False
 return obj
def prism(g,name,xy,a,b,m):
 n=len(xy)
 v=[(x,y,z) for z in [a,b] for x,y in xy]
 o=mesh(g,name,v,bridge(2,n)+[tuple(reversed(range(n))),tuple(range(n,2*n))],m)
 return o
def rect(x,y):return [(-x,-y),(x,-y),(x,y),(-x,y)]
arch=group('01 | Center box from D-095')
post=copy(arch,post);post.data=post.data.copy();post.data.materials.clear();post.data.materials.append(navy)
for p in post.data.polygons:p.material_index=0
bands=group('02 | Seven independent straps per bank')
saddles=group('03 | Curved saddles')
water=group('04 | Water and steam U tubes')
salt=group('05 | Salt legs to interface planes')
air=group('06 | Air passages')
plates=group('07 | Drilled circular sheets')
domes=group('08 | Hemispherical chambers')
sample=group('Slice | Tube pattern')
seat=group('Slice | Support and bands')
sub=group('Detail | Tube approaches')
select=group('Detail | One U and neighboring paths')
R=356
F=720
H=12558
rows=[8,12,16,18,18,18,16,12,8]
mixed=[7,13,15,17,17,15,13,7]
assert sum(rows)==126 and sum(mixed)==104
# Preserve the actual dimpled cross-section from the straight D-095 salt and air tubes.
def section(tag):
 o=next(o for o in repeat.objects if tag in o.name)
 q=np.array([v.co[:] for v in o.data.vertices]).reshape(2,-1,48,3)*1000
 mid=q[0].mean(1);j=np.argmin(abs(mid[:,2]-2372))
 return q[:,j,:,:2]-mid[j,:2]
shape=section('Salt')
assert np.allclose(shape,section('Air'),atol=.002)
circle=np.stack((np.cos(np.arange(48)*pi/24),np.sin(np.arange(48)*pi/24)),1)
round_pair=np.array([12*circle,10*circle])
# Frames are normal to the centerline. All paths stay in their assigned y plane.
def ring(x,z,angle=0,weight=0):
 q=(1-weight)*round_pair+weight*shape
 return np.stack((x+q[:,:,0]*cos(angle),q[:,:,1],z-q[:,:,0]*sin(angle)),axis=-1)
def pipe(g,name,a,y,m,split=False):
 a=np.array(a);a[:,:,:,1]+=y
 n=len(a)
 v=np.concatenate([a[:,0],a[::-1,1]]).reshape(-1,3)
 o=mesh(g,name,v,bridge(2*n,48,True),m,True)
 me=o.data;me.materials.append(dark)
 if split:me.materials.append(hot)
 ids=np.zeros(2*n,dtype=np.int32);ids[n:-1]=1
 if split:ids[n//2:n]=2
 me.polygons.foreach_set('material_index',np.repeat(ids,48))
 for i in (n-1,2*n-1):
  for p in me.polygons[i*48:(i+1)*48]:p.use_smooth=False
 return o
def spread(s,foot,top,z0):
 ans=[]
 for t in np.linspace(0,1,23):
  x=foot+(top-foot)*t*t*(3-2*t)
  a=np.arctan((top-foot)*6*t*(1-t)/(2302-z0))
  ans.append(ring(s*x,z0+t*(2302-z0),s*a))
 return ans
holes=[]
paths=[]
limit=0
for j,n in enumerate(rows):
 y=(j-4)*49.2
 for k in range(n):
  u=k-(n-1)/2;x=R+u*24.6;foot=F+u*35
  holes.append((foot-F,y));limit=max(limit,hypot(x-R,y)+12)
  tag=f'U {j+1:02}.{k+1:02}'
  legs=[]
  for s,dep in [(-1,420),(1,570)]:
   leg=[ring(s*foot,-dep),ring(s*foot,0)]+spread(s,foot,x,880)+[ring(s*x,2372)]
   legs.append(leg)
   pipe(sub,tag+f' / {s}',leg+[ring(s*x,3200)],y,sky if s<0 else hot)
   pipe(sample,tag+f' / {s}',[ring(s*x,-122),ring(s*x,42)],y,sky if s<0 else hot)
  arc=[ring(-x*cos(t),H+x*sin(t),t) for t in np.linspace(0,pi,49)]
  rev=[a[:,(24-np.arange(48))%48] for a in legs[1][::-1]]
  tube=pipe(water,tag,legs[0]+arc+rev,y,sky,True)
  paths.append((tube,y))
  if j==4 and k%3==1:copy(select,tube)
print('Water U tubes',len(holes),flush=True)
# Keep salt and air interleaved. Mirror the horizontal salt exits.
salt_slots=[]
for j,n in enumerate(mixed):
 y=(j-3.5)*49.2
 pattern=[[1,5],[1,4,8,11],[0,3,7,11,14],[1,5,8,11,15]][min(j,7-j)]
 if j>=4:pattern=[(p+1)%n for p in pattern]
 rank=0
 for k in range(n):
  u=k-(n-1)/2;is_air=k in pattern
  x=R+u*24.6;foot=F+u*35
  limit=max(limit,np.linalg.norm(shape[0]+[x-R,y],axis=1).max())
  for s in (-1,1):
   tag=('Air' if is_air else 'Salt')+f' {j+1:02}.{k+1:02} / {s}'
   m=teal if is_air else gold
   pipe(sample,tag,[ring(s*x,-122,0,1),ring(s*x,42,0,1)],y,m)
   if is_air:
    a=[ring(s*x,2372,0,1),ring(s*x,12528,0,1)]
    short=[a[0],ring(s*x,3200,0,1)]
   else:
    radius=80;z=110+rank*44
    a=[ring(s*1160,z,-s*pi/2)]
    a+=[ring(s*(foot+radius-radius*sin(t)),z+radius*(1-cos(t)),s*(t-pi/2)) for t in np.linspace(0,pi/2,17)]
    a+=spread(s,foot,x,880)
    a+=[ring(s*x,2302+70*t,0,t*t*(3-2*t)) for t in np.linspace(0,1,7)[1:]]
    short=a+[ring(s*x,3200,0,1)]
    a+=[ring(s*x,12372+70*t,0,1-t*t*(3-2*t)) for t in np.linspace(0,1,7)]
    a+=[ring(s*x,13580)]
    salt_slots.append((s,y,z))
   pipe(sub,tag,short,y,m)
   tube=pipe(air if is_air else salt,tag,a,y,m)
   paths.append((tube,y))
   if j==4 and k%3==0:copy(select,tube)
  if not is_air:rank+=1
assert (len(water.objects),len(salt.objects),len(air.objects))==(126,144,64)
assert limit<227
print('Tube envelope radius',limit,flush=True)
# Nominal geometry only. Distinct bolted joints at the head and elbow.
from mathutils.geometry import delaunay_2d_cdt
steel=material('Bolt steel','485b70')
zinc=material('Nut flats','8494a4')
jacket=material('Air duct panels','69adae')
lip=material('Duct end hoops','1c777e')
flange=material('Dome flange','758a9e')
bolts=group('09 | Peripheral fasteners')
joints=group('10 | Nozzle joints')
elbows=group('11 | Fixed branch connections')
clad=group('12 | Air jackets')
ductfoot=group('13 | Air jackets below level one')
ductsample=group('Slice | Air jackets')
cutaway=group('Section | Through both lower chambers')
detached=group('Service | Lowered domes')
shifted=group('Service | Stationary pipe ends')
span=1180
joint=1400
zturn=-1220
zpipe=zturn-200
def solid(o):
 bm=bmesh.new();bm.from_mesh(o.data)
 assert all(e.is_manifold for e in bm.edges),o.name
 bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 assert bm.calc_volume()>0
 bm.to_mesh(o.data);bm.free();o.data.update()
 return o
def holes_at(x,p,n):
 return [(x+p*cos(2*pi*(i+.5)/n),p*sin(2*pi*(i+.5)/n)) for i in range(n)]
def plate(g,name,x,z0,z1,r,ports,m):
 # Boundary-constrained planar caps, connected by separate bore walls.
 pts=[];edges=[];owner=[]
 for k,(u,y,b) in enumerate([(x,0,r)]+ports):
  n=32 if k else 128
  start=len(pts)
  for i in range(n):
   a=2*pi*i/n
   pts.append(Vector((u+b*cos(a),y+b*sin(a))))
   edges.append((start+i,start+(i+1)%n));owner.append(k)
 vs,_,fs,orig,_,_=delaunay_2d_cdt(pts,edges,[],0,1e-5)
 assert len(vs)==len(pts)
 remap={i:t[0] for i,t in enumerate(orig)}
 faces=[tuple(remap[i] for i in f) for f in fs]
 faces=[f for f in faces if len({owner[i] for i in f})>1]
 n=len(pts);v=[(*p,z) for z in [z0,z1] for p in pts]
 f=faces+[tuple(i+n for i in reversed(t)) for t in faces]
 for i,j in edges:f.append((i,j,j+n,i+n) if owner[i] else (j,i,i+n,j+n))
 o=solid(mesh(g,name,v,f,m))
 o.data.materials.append(dark)
 for p in o.data.polygons:
  if abs(p.normal.z)<.1:
   p.use_smooth=True
   if hypot(p.center.x*1000-x,p.center.y*1000)<r-1:p.material_index=1
 return o
def fasteners(g,tag,positions,a,b,r):
 # A hex head below, shank, upper nut and exposed thread silhouette.
 v=[];f=[];colors=[]
 def part(x,y,n,rz,c):
  first=len(v)
  for radius,z in rz:
   v.extend((x+radius*cos(2*i*pi/n),y+radius*sin(2*i*pi/n),z) for i in range(n))
  faces=bridge(len(rz),n)
  faces.extend([tuple(reversed(range(n))),tuple(range((len(rz)-1)*n,len(rz)*n))])
  f.extend(tuple(j+first for j in q) for q in faces)
  colors.extend([c]*len(faces))
 for x,y in positions:
  for z,k in [(a,-1),(b,1)]:
   lo,hi=sorted([z,z+k*.18*r])
   part(x,y,32,[(1.8125*r,lo),(1.8125*r,hi)],0)
   lo,hi=sorted([z+k*.18*r,z+k*1.65*r])
   part(x,y,6,[(1.57*r,lo),(1.72*r,lo+.09*r),(1.72*r,hi-.09*r),(1.57*r,hi)],1)
  part(x,y,24,[(r,a),(r,b)],0)
  part(x,y,24,[(r,b+1.65*r),(r,b+2.02*r),(.92*r,b+2.1*r)],0)
 o=mesh(g,tag,v,f,steel);o.data.materials.append(zinc)
 o.data.polygons.foreach_set('material_index',np.array(colors,dtype=np.int32))
 return o
# Turn, throat and chamber are one continuous hollow mesh.
# The inner hemisphere begins in the seal plane. The outside blends into a full-depth rim.
specs=[(-1,420,90,sky,'Water',32.5,45,230),(1,570,155,hot,'Steam',37.5,58,330)]
sizes={'Water':(18,455,540),'Steam':(20,490,575)}
def shell(s,d,t,m,name,rb,ro,h):
 n=128
 def loop(u,z,angle,r):
  return [(s*(u+r*cos(b)*cos(angle)),r*sin(b),z+r*cos(b)*sin(angle)) for b in np.arange(n)*2*pi/n]
 def skin(r,rp,outer):
  crown=-d
  end=math.acos((rp+30 if outer else rp)/r)
  start=math.asin(h/r) if outer else 0
  split=354.
  levels=[loop(F,-d,0,split),loop(F,-d-h,0,split)] if outer else []
  assert start<end
  levels.extend(loop(F,crown-r*sin(a),0,r*cos(a)) for a in np.linspace(start,end,49))
  if outer:levels.extend([loop(F,crown-r-28,0,rp+12),loop(F,crown-r-60,0,rp)])
  assert crown-r-60>zturn
  levels.extend(loop(F+200*(1-cos(t)),zturn-200*sin(t),t,rp) for t in np.linspace(0,pi/2,41))
  levels.append(loop(joint-45,zpipe,pi/2,rp))
  return levels
 outside=skin(330+t,ro,True);inside=skin(330,rb,False)
 rings=outside+inside[::-1]
 o=solid(mesh(domes,name+' | Hemisphere with integral elbow',np.array(rings).reshape(-1,3),bridge(len(rings),n,True),m,True))
 for p in o.data.polygons:
  if p.index//n in (len(outside)-1,len(rings)-1):p.use_smooth=False
def horizontal(o,s):
 o.data.transform(Matrix.Translation((s*joint*.001,0,zpipe*.001)) @ Matrix.Rotation(s*pi/2,4,'Y'))
 o.data.update()
for s,d,t,m,name,rb,ro,h in specs:
 count,pc,fr=sizes[name]
 x=s*F;positions=holes_at(x,pc,count);boltbores=[(a,b,44) for a,b in positions]
 plate(plates,name+' | Tube sheet',x,-d,0,fr,[(x+u,y,12.35) for u,y in holes]+boltbores,satin)
 plate(domes,name+' | Rim',x,-d-h,-d,fr,[(x,0,354)]+boltbores,flange)
 fasteners(bolts,name+' | Cover bolts',positions,-d-h,0,40)
 shell(s,d,t,m,name,rb,ro,h)
 ports=holes_at(0,100,10)
 both=[(0,0,rb)]+[(a,b,14) for a,b in ports]
 horizontal(plate(domes,name+' | Integral elbow flange',0,-45,0,135,both,satin),s)
 horizontal(plate(elbows,name+' | Fixed flange',0,0,45,135,both,flange),s)
 horizontal(fasteners(joints,name+' | Horizontal branch bolts',ports,-45,45,12),s)
 horizontal(lathe(elbows,name+' | Fixed line',0,[(rb,45),(ro,45),(ro,275),(rb,275)],m),s)
print('Integral heads built',flush=True)
def collar(g,hg,z):
 for s in [-1,1]:
  lathe(g,'Bearing ring',s*R,[(227,z-48),(235,z-48),(235,z+48),(227,z+48)],satin)
  lathe(g,'Band',s*R,[(235,z-27),(238,z-27),(238,z+27),(235,z+27)],band)
  points=[(s*96.5,-166)]+[(s*(R-sqrt(239.5**2-y*y)),y) for y in np.linspace(-166,166,81)]+[(s*96.5,166)]
  prism(hg,'Guide saddle',points[::s],z-65,z+65,shoe)
for i in range(7):collar(bands,saddles,2872+1500*i)
collar(seat,seat,0)
def post_detail(g,z0,z1):
 loops=[(96.5,207.3,z0),(96.5,207.3,z1),(88.5,199.3,z1),(88.5,199.3,z0)]
 mesh(g,'Hollow box detail',[(x,y,z) for a,b,z in loops for x,y in rect(a,b)],bridge(4,4,True),navy)
post_detail(seat,-122,42)
# A swept fixture silhouette, separate from the packing and drilling views.
foot=group('Lower | Post')
post_detail(foot,-602,3200)
collar(foot,foot,2872)
levels=[2872+1500*i for i in range(7)]
def ducts(g,start,stop,stations):
 # The load rings continue the duct through each strap and its curved saddle.
 for s in [-1,1]:
  x=s*R
  for i,(a,b) in enumerate(zip([start]+[z+48 for z in stations],[z-48 for z in stations]+[stop])):
   rz=[(230,a),(233,a),(233,b),(230,b)]
   solid(lathe(g,f'Open duct {s} | panel {i+1}',x,rz,jacket))
   for z in (a+7,b-7):lathe(g,'Duct edge bead',x,[(233,z-5),(236,z-5),(236,z+5),(233,z+5)],lip)
ducts(clad,2302,12442,levels)
ducts(ductfoot,2302,3200,[2872])
ducts(ductsample,-122,104,[0])
report=dict(rows=rows,intermediate_rows=mixed,water_U=len(water.objects),salt=len(salt.objects),air=len(air.objects),
  post_mm=[193,414.6],strap_levels=7,straight_tube_envelope_mm=2*float(limit),band_OD_mm=476,
  post_center_to_bundle_mm=R,strap_to_saddle_mm=1.5,nearest_hole_edge_to_bowl_mm=330-max(hypot(*h) for h in holes)-12.35,
  water_steam_OD_mm=[840,970],repeat_mm=span,bare_steam_gap_mm=span-970,steam_outer_crown_reference_mm=-1055)
assert len(set(salt_slots))==144 and report['nearest_hole_edge_to_bowl_mm']>15
assert min(R-238-96.5,F-485-96.5)>0
def bvh(o):return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
trees={o:bvh(o) for o,y in paths}
hits=[];checks=0
for i,(o,y) in enumerate(paths):
 for p,yy in paths[:i]:
  if abs(y-yy)>38:continue
  checks+=1
  if trees[o].overlap(trees[p]):hits.append([o.name,p.name])
assert not hits,(len(hits),hits[:6])
for label,items in [('post',[post]),('straps',list(bands.objects)),('saddles',list(saddles.objects)),('sheets',list(plates.objects)),('ducts',list(clad.objects)),('bolts',list(bolts.objects))]:
 conflicts=[]
 for p in items:
  other=bvh(p)
  conflicts.extend([o.name for o,t in trees.items() if t.overlap(other)])
 report[label+'_tube_intersections']=conflicts
 print(label,'intersections',len(conflicts),conflicts[:4],flush=True)
 assert not conflicts
report.update(tube_pairs_tested=checks,tube_intersections=hits)
print('Mesh tests',checks,'contacts',len(hits),hits[:4],flush=True)
for s,d in [(-1,420),(1,570)]:
 ends=[]
 for o in water.objects:
  v=o.data.vertices;i=0 if s<0 else len(v)//2-48
  p=np.mean([v[j].co[:] for j in range(i,i+48)],axis=0)*1000
  ends.append((round(s*p[0]-F,2),round(p[1],2)))
  assert abs(p[2]+d)<.002
 assert sorted(ends)==sorted((round(x,2),round(y,2)) for x,y in holes)
report['matched_water_and_steam_ends']=252
report.update(branch_ID_mm=[65,75],disconnect_offset_mm=joint,branch_elevation_mm=zpipe,bolt_nominal_mm=80,duct_ID_mm=460,
 panel_OD_mm=466,duct_panels_per_bank=8,head_center_offset_mm=F,displaced_inward_mm=20,cover_drop_mm=500)
for s,d,t,m,name,rb,ro,h in specs:
 n,pc,fr=sizes[name]
 report[name]=dict(count=n,sheet_mm=d,skirt_mm=0,dome_wall_mm=t,bearing_clearance_mm=pc-72.5-sqrt((330+t)**2-h*h),bolt_circle_mm=2*pc,flange_OD_mm=2*fr,rim_thickness_mm=h,gap_to_post_mm=F-fr-96.5,
  gap_to_next_mm=span-2*fr,minimum_width_including_elbow_mm=fr+joint-F,
  pad_gap_mm=2*pc*sin(pi/n)-145,old_slot_mm=740.9 if s<0 else 770.2)
 assert F-fr>96.5+20 and span>2*fr and pc-72.5>sqrt((330+t)**2-h*h) and fr-pc>72.5 and 2*pc*sin(pi/n)>145
 assert joint>F+fr
for o in [*clad.objects,*bolts.objects,*domes.objects]:
 tr=bvh(o)
 assert not tr.overlap(bvh(post))
 if o in list(clad.objects):
  for p in saddles.objects:assert not tr.overlap(bvh(p))
rays=0
for s,d,t,m,name,rb,ro,h in specs:
 parts=[bvh(o) for g in (domes,elbows,joints) for o in g.objects if o.name.startswith(name)]
 for i in range(9):
  a=i*pi/4;r=.85*rb if i else 0
  pts=[Vector((s*(F+r*cos(a)),r*sin(a),-d-10))/1000]
  pts.extend(Vector((s*(F+200-(200-r*cos(a))*cos(t)),r*sin(a),zturn-(200-r*cos(a))*sin(t)))/1000 for t in np.linspace(0,pi/2,41))
  pts.append(Vector((s*(joint+276),r*sin(a),zpipe+r*cos(a)))/1000)
  for u,v in zip(pts,pts[1:]):
   for tr in parts:assert tr.ray_cast(u,(v-u).normalized(),(v-u).length)[0] is None
  rays+=1
report['open_elbow_paths']=rays
# Bolts absent in the service view. The line stays fixed, the whole head moves.
for o in domes.objects:
 a=copy(detached,o)
 a.location.z=-.50
 a.location.x=.02 if 'Water' in o.name else -.02
for o in elbows.objects:copy(shifted,o)
for o in [*domes.objects,*plates.objects,*elbows.objects]:
 t=copy(cutaway,o);t.data=o.data.copy();me=t.data;me.materials.append(sheetcut if o in list(plates.objects) else cut)
 bm=bmesh.new();bm.from_mesh(me)
 res=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(0,.00001,0),plane_no=(0,-1,0),clear_outer=True,dist=1e-7)
 edges=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
 for f in bmesh.ops.triangle_fill(bm,edges=edges,use_beauty=True,use_dissolve=False)['geom']:
  if isinstance(f,bmesh.types.BMFace):f.material_index=len(me.materials)-1;f.smooth=False
 bm.to_mesh(me);bm.free();me.update()
multi=group('Five stations | Lower assemblies')
for i in range(-2,3):
 for g in [domes,plates,sub,foot,ductfoot,bolts,joints,elbows]:instance(multi,g,g.name+' '+str(i+3),i*span)
shots=[]
def view(name,key,gs,target,eye,width,h=1260,w=1920,roll=0):
    sc=bpy.data.scenes.new(name);shots.append((sc,key));win.scene=sc
    for g in gs:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key,bpy.data.cameras.new(key));sc.collection.objects.link(cam)
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.sensor_fit='HORIZONTAL'
    cam.data.clip_start=.005;cam.data.clip_end=100
    v=Vector(eye).normalized();cam.location=Vector(target)+v*20
    cam.rotation_euler=((-v).to_track_quat('-Z','Y').to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler()
    sc.camera=cam;sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new(key);sc.world.color=(.90,.94,.97)
    sh=sc.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='SCREEN';sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.25;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.filepath='//'+key+'.png'

view('01 | Centered branches and bolted heads','heads',[foot,sub,ductfoot,plates,domes,bolts,joints,elbows],(0,0,-.32),(.18,-1,-.36),3.88,1430)
view('02 | Through both connections','cut',[cutaway],(0,0,-.74),(0,-1,-.036),3.82,1080)
view('03 | Five lower stations','five',[multi],(0,0,.68),(.94,-.45,-.59),7.54,1600)
view('04 | Head removal study','service',[plates,detached,shifted],(0,0,-.94),(.14,-1,-.25),4.36,1450)
view('05 | Drilling and perimeter bolts','bores',[plates],(0,0,-.13),(0,-.26,-1),2.98,1260)
view('06 | Duct shells at one strap','ducts',[ductsample,seat,sample],(0,0,0),(.14,-.69,1.25),1.48,1150)
view('07 | Air intake at the tube spread','mouth',[foot,ductfoot,sub],(0,0,2.57),(.34,-1,-.35),1.95,1140)
view('08 | Outlet at the crowns','upper',[arch,bands,saddles,water,salt,air,clad],(0,0,12.68),(.38,-1,.25),2.32,1740)
view('09 | Full assembly','tower',[arch,bands,saddles,water,salt,air,plates,domes,bolts,joints,elbows,clad],(0,0,6.14),(.38,-1,.08),5.1,2750,855)
view('10 | Duct panels removed','bare',[arch,bands,saddles,water,salt,air,plates,domes,bolts,joints,elbows],(0,0,6.14),(.38,-1,.08),5.1,2750,855)
view('11 | Chamber interiors','open',[domes],(0,0,-.46),(0,-.34,1),2.95,1210)
win.scene=shots[0][0]
for sc in list(bpy.data.scenes):
    if sc not in [a for a,k in shots]:bpy.data.scenes.remove(sc)
bpy.data.orphans_purge(do_recursive=True)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_start=.0005;sp.clip_end=600
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,0,-.34);sp.region_3d.view_distance=2.8
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=8;sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
path=out/'WISTR-skirtless.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
for sc,key in shots:
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
(out/'checks.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
C=bpy.data.collections
assert len(bpy.data.scenes)==11 and not bpy.data.libraries and bpy.context.scene.name.startswith('01 |')
assert all((out/(k+'.png')).stat().st_size>15000 for _,k in shots)
assert len(C['04 | Water and steam U tubes'].objects)==126
captions=[
('Integral elbow on each cover','The water and steam lines disconnect at vertical flange faces beyond the 90 degree bends. The elbow moves with its dome.'),
('Skirtless hemispherical covers','Blue-gray sections are tube sheets and gold sections are the covers. Both chambers start at the seal plane. Tube sheets measure 420 and 570 mm. Cover rims measure 230 and 330 mm. The horizontal joints are 1,400 mm from the center plane and 1,420 mm below the tube-sheet tops.'),
('Five sections on 1,180 mm centers','The new pitch leaves 30 mm between steam flanges. Fixed stubs represent the external piping.'),
('Head and elbow removed together','The fixed pipe ends remain. The bolts are absent and the covers are shown 20 mm inboard and 500 mm lower. This exploded view omits the plenum supports.'),
('Bolting and tube sheet faces','The left sheet takes 18 bolts on a 910 mm circle. The right takes 20 on a 980 mm circle. The stiffness study uses an equivalent solid model. Local ligament strength remains open.'),
('Each bundle has its own duct','The green shell meets the ring above and below each strap. The curved guide saddle remains attached to the center post. The two colors of tube legs distinguish the water and steam banks.'),
('Duct entrance above the spread','A 460 mm inside diameter shell starts 70 mm below the air tube mouths. Air bypass at the lower openings and around the edges still needs evaluation.'),
('Duct exits below the turns','The panels end 86 mm below the ends of the straight air passages. The U-bends and upper salt interfaces remain exposed.'),
('Full height with individual air ducts','Each bank has eight shell sections connecting the seven strap levels. The spacing lets each dome have its own bolted rim. Use the next view to see the internal arrangement.'),
('Same view with ducts hidden','The original post and straight runs stay fixed. The lower tube transitions spread an additional 145 mm per side. Gold salt legs stop at their connection planes.'),
('Open hemispheres from above','Each central hole runs through the nozzle. The bolt holes in the matching rims surround the open chamber.')]
assert len(captions)==len(shots)
print('VERIFIED',path)
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Horizontal dome connections</title>
<style>body{max-width:1230px;margin:auto;padding:20px 3%;color:#193448;font:16px/1.5 system-ui}a{color:#086260}h1{font-size:1.65rem;margin:0 auto 0 0}h2{font-size:1.2rem;margin:10px 0 0}p{margin:4px 0 10px}header,nav{display:flex;align-items:center;gap:16px;flex-wrap:wrap}nav{gap:5px;margin:15px 0 10px}button{border:0;border-radius:4px;padding:8px 12px;background:#e7eef1;color:inherit;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#096361;color:white}img{width:100%;height:55vh;object-fit:contain;background:#f1f7fb}footer{border-top:1px solid #b4cad3;padding:10px 0;font-size:.95em}strong{color:#075e60}</style>
<header><h1>Skirtless covers with integral elbows</h1><a href="WISTR-skirtless.blend">Blender model</a><a href="checks.json">Fit checks</a></header>
<nav></nav><a id="full"><img src="heads.png" alt="Centered connections"></a><h2></h2><p id="caption"></p>
<footer><strong>Separate geometry study.</strong> Profile and support checks cover cold geometry only. Bolt sizes and thicknesses are illustrative. Air distribution, joint strength and installed removal access remain open.</footer>
<script>const slides="""+json.dumps([[k,*c] for (_,k),c in zip(shots,captions)])+""";
const names=['Connections','Section','Five stations','Removal','Tube sheets','Ducts','Inlet','Outlet','Full height','Bare tubes','Inside'];
const el=s=>document.querySelector(s);let active=0;
const buttons=names.map((n,i)=>{let b=document.createElement('button');b.textContent=(i+1)+' '+n;b.onclick=()=>show(i);el('nav').append(b);return b});
function show(i){active=(i+slides.length)%slides.length;let [k,t,c]=slides[active];el('img').src=el('#full').href=k+'.png';el('img').alt=t;el('h2').textContent=t;el('#caption').textContent=c;buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===active));history.replaceState(null,'','#'+k)}
onkeydown=e=>{if(e.key==='ArrowLeft')show(active-1);if(e.key==='ArrowRight')show(active+1)};show(Math.max(0,slides.findIndex(a=>a[0]===location.hash.slice(1))))</script></html>"""
(out/'index.html').write_text(html)
