"""Round steam generator section. Geometry in mm, native Blender units in m."""
from pathlib import Path
import bpy,bmesh,numpy as np,json
from math import pi,sin,cos,hypot,sqrt
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
out=root/'outputs/sg-round'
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
cut=material('Section face','e6b16d')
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
F=575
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
  for s,dep in [(-1,214.4),(1,284.6)]:
   leg=[ring(s*foot,-dep),ring(s*foot,0)]+spread(s,foot,x,1102)+[ring(s*x,2372)]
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
    a=[ring(s*1110,z,-s*pi/2)]
    a+=[ring(s*(foot+radius-radius*sin(t)),z+radius*(1-cos(t)),s*(t-pi/2)) for t in np.linspace(0,pi/2,17)]
    a+=spread(s,foot,x,1102)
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
# Independent drilled disks. A constrained triangulation retains all 126 circular bores.
from mathutils.geometry import delaunay_2d_cdt
def sheet(name,x,dep,r):
 pts=[];edges=[];owner=[]
 for k,(u,y) in enumerate([(0,0)]+holes):
  count=24 if k else 128
  start=len(pts)
  for i in range(count):
   a=2*pi*i/count
   pts.append(Vector((x+u+(12.35 if k else r)*cos(a),y+(12.35 if k else r)*sin(a))))
   edges.append((start+i,start+(i+1)%count));owner.append(k)
 vs,_,fs,orig,_,_=delaunay_2d_cdt(pts,edges,[],0,1e-5)
 assert len(vs)==len(pts)
 remap={i:t[0] for i,t in enumerate(orig)}
 faces=[tuple(remap[i] for i in f) for f in fs]
 faces=[f for f in faces if len({owner[i] for i in f})>1]
 n=len(pts);v=[(*p,z) for z in (0,-dep) for p in pts]
 f=faces+[tuple(i+n for i in reversed(t)) for t in faces]
 for i,j in edges:f.append((i,j,j+n,i+n) if owner[i] else (j,i,i+n,j+n))
 o=mesh(plates,name,v,f,satin)
 bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
 assert all(e.is_manifold for e in bm.edges)
 bm.to_mesh(o.data);bm.free();o.data.update()
 o.data.materials.append(dark)
 for p in o.data.polygons:
  if abs(p.normal.z)<.1:
   p.use_smooth=True
   if hypot(p.center.x*1000-x,p.center.y*1000)<r-1:p.material_index=1
 return o
def bowl(name,x,d,t,m):
 # Separate hollow hemispheres with a flat annular seating face.
 radii=[330,330+t];v=[];f=[];n=128
 for layer,r in enumerate(radii):
  start=len(v)
  for a in np.arange(32)*pi/64:
   v.extend((x+r*cos(a)*cos(b),r*cos(a)*sin(b),-d-r*sin(a)) for b in np.arange(n)*2*pi/n)
  f.extend(tuple(start+i for i in (p if not layer else p[::-1])) for p in bridge(32,n))
  pole=len(v);v.append((x,0,-d-r))
  for i in range(n):
   tri=(pole-n+i,pole-n+(i+1)%n,pole)
   f.append(tri if not layer else tri[::-1])
 for i in range(n):
  j=(i+1)%n;f.append((j,i,i+start,j+start))
 o=mesh(domes,name,v,f,m,True)
 for p in o.data.polygons[-n:]:p.use_smooth=False
 return o
span=830
for s,d,t,col,name in [(-1,214.4,44.4,sky,'Water'),(1,284.6,73.7,hot,'Steam')]:
 sheet(name+' | 126 drilled holes',s*F,d,330+t)
 bowl(name+' | Hemisphere',s*F,d,t,col)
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
report=dict(rows=rows,intermediate_rows=mixed,water_U=len(water.objects),salt=len(salt.objects),air=len(air.objects),
  post_mm=[193,414.6],strap_levels=7,straight_tube_envelope_mm=2*float(limit),band_OD_mm=476,
  post_center_to_bundle_mm=R,strap_to_saddle_mm=1.5,nearest_hole_edge_to_bowl_mm=330-max(hypot(*h) for h in holes)-12.35,
  water_steam_OD_mm=[748.8,807.4],repeat_mm=span,steam_gap_mm=span-807.4,steam_bottom_z_mm=-688.3)
assert len(set(salt_slots))==144 and report['nearest_hole_edge_to_bowl_mm']>15
assert min(R-238-96.5,F-403.7-96.5)>0
def bvh(o):return BVHTree.FromPolygons([v.co[:] for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
trees={o:bvh(o) for o,y in paths}
hits=[];checks=0
for i,(o,y) in enumerate(paths):
 for p,yy in paths[:i]:
  if abs(y-yy)>38:continue
  checks+=1
  if trees[o].overlap(trees[p]):hits.append([o.name,p.name])
assert not hits
for label,items in [('post',[post]),('straps',list(bands.objects)),('saddles',list(saddles.objects)),('sheets',list(plates.objects))]:
 conflicts=[]
 for p in items:
  other=bvh(p)
  conflicts.extend([o.name for o,t in trees.items() if t.overlap(other)])
 report[label+'_tube_intersections']=conflicts
 print(label,'intersections',len(conflicts),conflicts[:4],flush=True)
 assert not conflicts
report.update(tube_pairs_tested=checks,tube_intersections=hits)
print('Mesh tests',checks,'contacts',len(hits),hits[:4],flush=True)
for s,d in [(-1,214.4),(1,284.6)]:
 ends=[]
 for o in water.objects:
  v=o.data.vertices;i=0 if s<0 else len(v)//2-48
  p=np.mean([v[j].co[:] for j in range(i,i+48)],axis=0)*1000
  ends.append((round(s*p[0]-F,2),round(p[1],2)))
  assert abs(p[2]+d)<.002
 assert sorted(ends)==sorted((round(x,2),round(y,2)) for x,y in holes)
report['matched_water_and_steam_ends']=252
cutaway=group('Section | Through both lower chambers')
for o in [*domes.objects,*plates.objects]:
 t=copy(cutaway,o);t.data=o.data.copy();me=t.data;me.materials.append(cut)
 bm=bmesh.new();bm.from_mesh(me)
 res=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(0,.04921,0),plane_no=(0,-1,0),clear_outer=True,dist=1e-7)
 edges=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
 for f in bmesh.ops.triangle_fill(bm,edges=edges,use_beauty=True,use_dissolve=False)['geom']:
  if isinstance(f,bmesh.types.BMFace):f.material_index=len(me.materials)-1;f.smooth=False
 bm.to_mesh(me);bm.free();me.update()
multi=group('Five stations | Lower assemblies')
for i in range(-2,3):
 for g in [domes,plates,sub,foot]:instance(multi,g,g.name+' '+str(i+3),i*span)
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

view('01 | Two round bundles','round',[seat,sample],(0,0,-.016),(.16,-.58,1.32),1.43,1120)
view('02 | Packing and saddles','plan',[seat,sample],(0,0,0),(0,-.003,1),1.35,880)
view('03 | Water and steam hemispheres','heads',[foot,sub,plates,domes],(0,0,1.185),(.29,-1,-.25),3.13,1800,1350)
view('04 | Open tube sheets','bores',[plates],(0,0,-.12),(0,-.32,-1),2.28,1040)
view('05 | Through the chambers','cut',[cutaway],(0,.07,-.32),(.06,-1,-.14),2.21,850)
view('06 | Water turns and salt outlets','upper',[arch,bands,saddles,water,salt,air],(0,0,12.705),(.38,-1,.21),2.37,1730)
view('07 | Selected paths','paths',[arch,select,plates,domes],(0,0,6.46),(.26,-1,.05),4.65,2750,855)
view('08 | Full height','tower',[arch,bands,saddles,water,salt,air,plates,domes],(0,0,6.46),(.38,-1,.08),4.65,2750,855)
view('09 | Five repeats','five',[multi],(0,0,1.11),(.95,-.46,-.59),5.9,1660)
view('10 | Open shell interiors','open',[domes],(0,0,-.39),(0,-.44,1),2.26,1030)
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
path=out/'WISTR-round.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
for sc,key in shots:
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
(out/'checks.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
C=bpy.data.collections
assert len(bpy.data.scenes)==10 and not bpy.data.libraries and bpy.context.scene.name.startswith('01 |')
assert all((out/(k+'.png')).stat().st_size>15000 for _,k in shots)
assert len(C['04 | Water and steam U tubes'].objects)==126
captions=[
('Independent bands around two bundles','Blue shows the water legs and red the steam legs. Gold marks salt and green marks air. The gray saddles fit the flat faces of the rectangular post.'),
('Looking down through one band level','Nine water rows contain 8, 12, 16, 18, 18, 18, 16, 12 and 8 tubes. The spaces at the perimeter show where the round bearing ring needs additional contact pieces.'),
('Water and steam manifolds','Each bank spreads to its own drilled disk. Both hemispheres have a 660 mm inside diameter. Their wall allowances come from the preceding shape study. The gold tubes end at the lower salt interface.'),
('View from the chambers with covers hidden','Each disk has 126 through holes. The 35 mm transverse pitch and 49.2 mm row pitch preserve the order of the tubes in each plane.'),
('Section through the drilled sheets and chambers','The cut passes through one 18-hole row. The chambers end in a flat annular face. Closure hardware and branches remain open.'),
('Nested planar U-bends','All 126 U-tubes turn in their own row planes. The salt legs continue above the crowns to the upper interface. Air passages end just below the bends.'),
('A selection from the center rows','This true-height view hides most tubes, straps and saddles so the spread and nested turns are visible.'),
('One full-height section','A 10 m straight run and seven band levels on the 193 × 414.6 mm post. The support foot, salt headers and branch fittings are omitted.'),
('Five lower assemblies at 830 mm pitch','The steam shells have 22.6 mm between them. The bands have 354 mm between sections. This spacing leaves a substantial open air path without a separate casing.'),
('Inside the hemispheres','Both covers are shown separately. The trial shell thicknesses are 44.4 mm for water and 73.7 mm for steam.')]
print('VERIFIED',path)
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Circular tube bundles</title>
<style>body{max-width:1230px;margin:auto;padding:20px 3%;color:#193448;font:16px/1.5 system-ui}a{color:#086260}h1{font-size:1.65rem;margin:0 auto 0 0}h2{font-size:1.2rem;margin:10px 0 0}p{margin:4px 0 10px}header,nav{display:flex;align-items:center;gap:16px;flex-wrap:wrap}nav{gap:5px;margin:15px 0 10px}button{border:0;border-radius:4px;padding:8px 12px;background:#e7eef1;color:inherit;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#096361;color:white}img{width:100%;height:55vh;object-fit:contain;background:#f1f7fb}footer{border-top:1px solid #b4cad3;padding:10px 0;font-size:.95em}strong{color:#075e60}</style>
<header><h1>Circular bundles and hemispherical manifolds</h1><a href="WISTR-round.blend">Blender model</a><a href="checks.json">Fit checks</a></header>
<nav></nav><a id="full"><img src="round.png" alt="Two round bundles"></a><h2></h2><p id="caption"></p>
<footer><strong>Separate geometry study.</strong> Profile and support checks cover cold geometry only. The wall and sheet thicknesses are placeholders. Branches, access fittings, pressure design and new support details remain open.</footer>
<script>const slides="""+json.dumps([[k,*c] for (_,k),c in zip(shots,captions)])+""";
const names=['Bands','Packing','Domes','Drilling','Section','Turns','Paths','Full height','Five sections','Inside'];
const el=s=>document.querySelector(s);let active=0;
const buttons=names.map((n,i)=>{let b=document.createElement('button');b.textContent=(i+1)+' '+n;b.onclick=()=>show(i);el('nav').append(b);return b});
function show(i){active=(i+slides.length)%slides.length;let [k,t,c]=slides[active];el('img').src=el('#full').href=k+'.png';el('img').alt=t;el('h2').textContent=t;el('#caption').textContent=c;buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===active));history.replaceState(null,'','#'+k)}
onkeydown=e=>{if(e.key==='ArrowLeft')show(active-1);if(e.key==='ArrowRight')show(active+1)};show(Math.max(0,slides.findIndex(a=>a[0]===location.hash.slice(1))))</script></html>"""
(out/'index.html').write_text(html)
