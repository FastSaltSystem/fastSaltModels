"""Square insulated gallery ducts. Build with Blender from the two existing gallery studies."""
import bpy, json, sys, math
from pathlib import Path
from math import pi,cos,sin
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
src=root/'outputs'
out=src/'sg-square-exhaust'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-counterflow-bottom/WISTR-counterflow-bottom.blend'),load_ui=False)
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
cache={}
def tree(o):
    if o not in cache:
        cache[o]=BVHTree.FromPolygons([o.matrix_basis@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return cache[o]
# The compact bottom-entry file omits the building exterior. Bring back its original geometry.
keys=['SG air | Stack enclosure','SG air | Open flues','Gallery | walls and roof']
with bpy.data.libraries.load(str(src/'sg-gallery-counterflow/WISTR-gallery-counterflow.blend'),link=False) as (available,copy):
    assert set(keys)<=set(available.collections)
    copy.collections=keys.copy()
skin,flues,shell=map(col,keys)
gallery=next(s for s in bpy.data.scenes if s.name.startswith('05 '))
win.scene=gallery
bridge=col('Gallery | overhead crane and columns')
trunks=col('Air | three trunks')
hood=col('Air | six collectors')
win.view_layer.update()
def resize(o,i,l,h):
    p,q=bounds(o)[i]
    assert h>l and q>p
    o.data=o.data.copy()
    matx=o.matrix_basis.copy()
    for v in o.data.vertices:
        pos=matx@v.co;pos[i]=l+(pos[i]-p)*(h-l)/(q-p)
        v.co=matx.inverted()@pos
    o.data.update()
def lift(o,delta):
    o.location.z+=delta
def first(c,n):return next(o for o in c.objects if o.name.startswith(n))
def remove(o):bpy.data.objects.remove(o,do_unlink=True)
low=bounds(first(trunks,'A | exhaust'))[2][0]
bore=2.13
th=.100
r=bore/2+th
top=low+2*r
z=low+r
y0=19.66
y1=21.74
fx=1.11
centers={k:sum(bounds(first(trunks,k+' | exhaust'))[0])/2 for k in 'ABC'}
axes={k+j:sum(bounds(first(hood,k+j+' | neck'))[1])/2 for k in 'ABC' for j in '12'}
colors={k:first(trunks,k+' | stripe').data.materials[0] for k in centers}
jacket=mat('Duct | aluminium jacket','a4bac9')
lining=mat('Duct | interior','507082')
edge=mat('Duct | seams','405c71')
pale=mat('Duct | lettering','ffffff')
warm=mat('Duct | section edges','df9c49')
counter=mat('Duct | transition jacket','7596a9')
# Hold all nozzle elevations and the crane track. Shorten the displayed suspension only.
park=.35
hoist=first(bridge,'Hoist')
lift(hoist,park)
for o in bridge.objects:
    if not o.name.startswith('Line'):continue
    o.data=o.data.copy()
    for sp in o.data.splines:
        for pt in sp.points:
            if (o.matrix_basis@pt.co.xyz).z<18:pt.co.z+=park
# All six original names and colors follow their respective connections.
for o in list(trunks.objects):
    if 'nameplate' in o.name or o.type=='FONT':lift(o,top-low-1.32)
    else:remove(o)
# Adjust the gallery penetrations leaving 120 mm nominal clear around the jacket.
wallopen=r+.12
for o in shell.objects:
    if o.name.startswith('North lower'):resize(o,2,-9.1,z-wallopen)
    if o.name.startswith('North upper'):resize(o,2,z+wallopen,20.75)
    if o.name.startswith('North pier'):
        l,h=bounds(o)[0]
        resize(o,0,l+(.055 if l>-57 else 0),h-(.055 if h<-24 else 0))
        resize(o,2,z-wallopen,z+wallopen)
# Stack enclosure slots sized to clear even the wide end of each reducer.
for o in skin.objects:
    l,h=bounds(o)[2]
    if o.name.startswith('Stack face'):
        if l<0:resize(o,2,l,low-.10)
        else:resize(o,2,top+.10,h)
    if o.name.startswith(('Stack pier','Stack corner')):
        a,b=bounds(o)[0]
        resize(o,0,a+(.055 if a>-41.37 else 0),b-(.055 if b<-29.90 else 0))
        resize(o,2,low-.10,top+.10)
    if 'vertical seam' in o.name:resize(o,2,top+.1,h)
    if 'Horizontal joint' in o.name and l<top+.1 and h>low-.1 and bounds(o)[1][0]<22:
        lift(o,top+.22-l)
# Maintain square turn throat and open risers. The 95 mm lining continues to the elbow.
for o in flues.objects:
    n=o.name; l,h=bounds(o)[2]
    if 'turn floor' in n:resize(o,2,z-fx,z-1.015)
    if 'flue wall' in n or 'flue back' in n:resize(o,2,z-fx,h)
    if 'upturn' in n:resize(o,2,z+1.015,h)
reducers=group('Air | three tapered adapters')
cuffs=group('Air | seams and sleeve trims')
# Each transition has four walls and no end caps. The flue axes are taken from the actual liners.
def transition(k,x,xf):
    outer=[];inner=[]
    for y,xc,a,b in [(y0,x,r,1.065),(y1,xf,fx,1.015)]:
        for target,d in [(outer,a),(inner,b)]:
            target.extend([(xc+i*d,y,z+j*d) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])
    faces=[]
    for i in range(4):
        j=(i+1)%4
        faces.extend([(i,j,j+4,i+4),(i+8,i+12,j+12,j+8),(i,i+8,j+8,j),(i+4,j+4,j+12,i+12)])
    obj=geom(reducers,k+' | square reducer',outer+inner,faces,counter)
    obj.data.materials.append(lining)
    for p in obj.data.polygons:
        if p.index%4==1:p.material_index=1
    return obj
def ring(c,k,x,y,a,dep,t,m):
    for j in (-1,1):
        w=x+j*(a+t/2)
        block(c,k+' | vertical trim',w-t/2,w+t/2,y-dep/2,y+dep/2,z-a,z+a,m,.005)
        b=z+j*(a+t/2)
        block(c,k+' | horizontal trim',x-a-t,x+a+t,y-dep/2,y+dep/2,b-t/2,b+t/2,m,.005)
def channel(k,label,x0,x1,a,b,l,h,inside):
    o=block(trunks,k+' | '+label,x0,x1,a,b,l,h,jacket,0)
    o.data.materials.append(lining)
    o.data.polygons[inside].material_index=1
    return o
def openhood(key,x,y):
    old=first(hood,key+' | collector')
    lower,upper=bounds(old)[2]
    base=bounds(old)[0]
    color=old.data.materials[0]
    for piece in ['collector','neck','flange','skirt']:remove(first(hood,key+' | '+piece))
    # Open, tapered sheet surfaces fitted to the old support rails.
    rings=[]
    for a,b,h,zz in [(base[0],base[1],.792,lower-.08),(base[0],base[1],.792,lower),(x-r,x+r,.68,upper)]:
        rings.append([(a,y-h,zz),(b,y-h,zz),(b,y+h,zz),(a,y+h,zz)])
    faces=[(4*i+j,4*i+(j+1)%4,4*i+4+(j+1)%4,4*i+4+j) for i in (0,1) for j in range(4)]
    o=geom(hood,key+' | open collector',sum(rings,[]),faces,color)
    o.data.materials.append(colors[key[0]])
    for p in list(o.data.polygons)[:4]:p.material_index=1
    for sign in (-1,1):
        for label,w,h,l,up,m in [('neck',r,.68,upper,low-.07,colors[key[0]]),('rim',r+.04,.72,low-.07,low,edge)]:
            t=x+sign*w
            block(hood,key+' | '+label+' sides',min(t,x+sign*1.065),max(t,x+sign*1.065),y-h,y+h,l,up,m,.003)
            t=y+sign*h
            block(hood,key+' | '+label+' ends',x-1.065,x+1.065,min(t,y+sign*.58),max(t,y+sign*.58),l,up,m,.003)
for k,x in centers.items():
    m=colors[k];u=axes[k+'2'];v=axes[k+'1']
    start=u-.91
    channel(k,'west liner',x-r,x-1.065,start,y0,low,top,3)
    channel(k,'east liner',x+1.065,x+r,start,y0,low,top,5)
    channel(k,'roof',x-1.065,x+1.065,start,y0,top-th,top,0)
    channel(k,'end closure',x-1.065,x+1.065,start,start+th,low,top-th,4)
    for a,b in [(start+th,u-.58),(u+.58,v-.58),(v+.58,y0)]:
        channel(k,'soffit',x-1.065,x+1.065,a,b,low,low+th,1)
    block(trunks,k+' | stripe',x-.33,x+.33,start+.03,y0-.10,top,top+.012,m,.004)
    for j in '12':openhood(k+j,x,axes[k+j])
    for i in range(1,25):
        y=start+2.36*i
        if y>18.42:break
        if abs(y-v)>.82:ring(cuffs,k,x,y,r,.052,.024,edge)
    for y in (start+.08,18.90,19.58):ring(cuffs,k,x,y,r,.082,.039,m)
    xf=sum(bounds(first(flues,k+' | flue back'))[0])/2
    transition(k,x,xf)
    ring(cuffs,k,xf,21.61,fx+.006,.084,.04,m)
    # Arrow marks identify northward flow for each pair.
    for y in (u+2.65,v+1.8):
        if y<18 and all(abs(y-(start+2.36*i))>.46 for i in range(16)):
            geom(trunks,k+' | direction',[(x+a,y+b,top+.014) for a,b in [(-.09,-.52),(.09,-.52),(.09,.02),(.23,.02),(0,.45),(-.23,.02),(-.09,.02)]],[tuple(range(7))],pale)
win.view_layer.update()
# Retain the bottom-entry detail views. The new installation gets a dedicated set.
base=list(gallery.collection.children)
full=base+[cuffs,reducers,flues,skin]
exposed=[c for c in full if c!=bridge]
grouping=[trunks,hood,cuffs,reducers,flues]
check=[o for c in (shell,bridge,skin) for o in c.objects if o.type=='MESH' and not o.hide_render]
hits=[]
for o in [*trunks.objects,*reducers.objects,*cuffs.objects]:
    for q in check:
        if all(min(b,d)-max(a,c)>.0001 for (a,b),(c,d) in zip(bounds(o),bounds(q))):
            hits.append([o.name,q.name])
print('Overlaps',hits,flush=True)
assert not hits
air_objects=[o for c in grouping+[shell,skin] for o in c.objects if o.type=='MESH' and not o.hide_render]
box={o:bounds(o) for o in air_objects}
tests=0
def clear(a,b):
    global tests
    start=Vector(a);v=Vector(b)-start
    for o in air_objects:
        if any(max(u,w)<l or min(u,w)>h for u,w,(l,h) in zip(a,b,box[o])):continue
        assert tree(o).ray_cast(start,v.normalized(),v.length)[0] is None,(o.name,a,b)
    tests+=1
for k,x in centers.items():
    for j in '12':
        y=axes[k+j]
        for dx in (-1.,0.,1.):
            for dy in (-.5,0,.5):clear((x+dx,y+dy,8.65),(x+dx,y+dy,z))
    for dx in (-1.,0.,1.):
        for dh in (-1.,0.,1.):
            clear((x+dx,axes[k+'2'],z+dh),(x+dx,22.85,z+dh))
            clear((x+dx,22.85+dh,z),(x+dx,22.85+dh,36))
hoist_clear=bounds(hoist)[2][0]-max(bounds(o)[2][1] for o in trunks.objects)
assert hoist_clear>5 and tests==108
print('Tests',tests,'headroom',hoist_clear,flush=True)
# Make a longitudinal section through the center of B using the same duct meshes.
import bmesh
section=group('Detail | B open elbow')
xc=centers['B']
for c in [trunks,reducers,flues,cuffs]:
    for o in c.objects:
        if not o.name.startswith('B |') or o.type!='MESH':continue
        if bounds(o)[0][0]>=xc or bounds(o)[1][1]<16 or bounds(o)[2][0]>16:continue
        bm=bmesh.new()
        bm.from_mesh(o.data);bm.transform(o.matrix_basis)
        for point,norm in [((xc,0,0),(1,0,0)),((0,16,0),(0,-1,0)),((0,0,16),(0,0,1))]:
            bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=point,plane_no=norm,clear_outer=True,dist=1e-6)
        if bm.faces:
            d=bpy.data.meshes.new(o.name+' cut')
            bm.to_mesh(d);d.update()
            d.materials.append(jacket);d.materials.append(lining)
            a=bpy.data.objects.new('Section | '+o.name,d);section.objects.link(a)
        bm.free()
# Dimensioned front cut of a straight length with the actual 100 mm allowance.
profile=group('Detail | clear section')
ink=mat('Lettering | navy','173147')
def text2(c,t,x,y,z,h,rot):
    d=bpy.data.curves.new(t,'FONT');d.body=t;d.size=h
    d.align_x='CENTER';d.align_y='CENTER';d.materials.append(pale if c.name.endswith("direction") and z<11 else ink)
    o=bpy.data.objects.new(t,d);c.objects.link(o);o.location=(x,y,z);o.rotation_euler=rot
for a in [-1,1]:
    g=a*(r-.05)
    block(profile,'Side',g-.05,g+.05,0,.72,-1.065,1.065,edge,0)
    block(profile,'Face',-r,r,0,.72,g-.05,g+.05,counter,0)
    block(profile,'Witness',a*r-.004,a*r+.004,-.01,0,1.22,1.53,ink,0)
    block(profile,'Tick',a*r-.008,a*r+.008,-.02,0,1.33,1.43,ink,0)
block(profile,'Width',-r,r,-.015,0,1.373,1.386,ink,0)
text2(profile,'2.33 m overall',0,-.03,1.56,.15,(pi/2,0,0))
text2(profile,'2.13 m × 2.13 m',0,-.04,.13,.20,(pi/2,0,0))
text2(profile,'4.54 m² clear area',0,-.04,-.13,.14,(pi/2,0,0))
text2(profile,'100 mm jacket allowance per face',0,-.04,-1.4,.135,(pi/2,0,0))
# Flow arrows are separate annotations, confined to the elbow section.
notices=group('Detail | air direction')
gold=mat('Direction | amber','f69b2b')
def annotation(t,y,zz,h=.25):
    text2(notices,t,xc+.13,y,zz,h,(pi/2,0,pi/2))
def arrow3(pts):
    pts=[Vector((xc+.09,a,b)) for a,b in pts]
    d=(pts[-1]-pts[-2]).normalized()
    tip=pts[-1];pts[-1]=tip-.38*d
    sweep(notices,'Flow',smooth(pts,.65),.059,gold,24)
    sweep(notices,'Direction',[tip-.4*d,tip],lambda i,p:.18 if not i else .001,gold,28)
arrow3([(16.5,z),(19.05,z)])
arrow3([(19.9,z),(22.85,z),(22.85,12.65)])
arrow3([(22.85,13.1),(22.85,15.65)])
annotation('2.13 m clear',17.6,z-.60)
annotation('2.08 m taper',20.70,z-.60)
annotation('2.03 m flue',20.84,14.7,.31)
annotation('To stack',20.84,14.25)
for yy in (y0,y1):
    block(notices,'Taper mark',xc+.03,xc+.05,yy-.012,yy+.012,z-1.46,z-1.04,warm,0)
# Cameras are also selectable scenes in the saved file.
north=group('Detail | gallery north wall')
for o in shell.objects:
    if o.name.startswith('North '):north.objects.link(o)
measure=group('Detail | parked clearance')
for zz in (top+.084,bounds(hoist)[2][0]):
    block(measure,'Limit',-21,-20.97,4.98,7.25,zz-.021,zz+.021,ink,0)
    block(measure,'Tick',-21,-20.96,5.56,6.18,zz-.05,zz+.05,ink,0)
block(measure,'Parked clearance',-21,-20.97,5.85,5.89,top+.084,bounds(hoist)[2][0],ink,0)
text2(measure,'5.12 m',-20.8,8.23,(top+.084+bounds(hoist)[2][0])/2,.82,(pi/2,0,pi/2))
def shot(title,key,groups,pos,eye,width,h=1480,w=2110):
    view(f'{len(shots)+1:02}   '+title,key,groups,pos,eye,width,h,w)
shot('Square ducts | six generators','gallery',exposed,(-34.5,3,10.8),(.68,-1,.57),76,1890,2100)
shot('Three flues | stack face','throats',[trunks,cuffs,reducers,flues,skin,hood],(-35.6,19.8,10.9),(.50,-1,.55),19,1370)
shot('Duct B | turn into flue','turn',[section,notices],(xc,20.18,12.38),(1,0,0),9.5,1690,1910)
shot('Clear dimensions | all three ducts','bore',[profile],(0,0,.06),(0,-1,0),4.55,1610,2010)
shot('Gallery | top view','plan',exposed,(-30.5,0,3),(0,0,1),80,1670,2130)
shot('Hoist clearance | bridge crane','crane',[c for c in full if c not in [skin,flues]]+[measure],(-36,1,5),(1,0,0),52,1490,2150)
shot('Shell | wall openings','wall',[north,trunks,cuffs,reducers],(-35.7,20.3,10.56),(.30,1,.38),17,1160)
shot('Overhead | six takeoffs','overall',[trunks,cuffs,hood,reducers,skin,flues],(-37.5,3.8,10.3),(.95,-.36,.91),49,1460,2110)
shot('Gallery exterior | 45 m stack','outside',full+[shell],(-38,0,10),(.72,1,.52),79,1540)
for i,s in enumerate(sorted(list(bpy.data.scenes),key=lambda a:a.name)):
    if s in [sc for sc,key in shots]:continue
    if s==gallery:
        bpy.data.scenes.remove(s)
    else:s.name='Detail '+s.name
win.scene=shots[0][0]
bpy.data.orphans_purge(do_recursive=True)
quick='--quick' in sys.argv
for sc,key in shots:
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
        sp.region_3d.view_location=(-34.5,3,10.8);sp.region_3d.view_distance=65
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
checks=dict(clear_m=bore,envelope_m=2*r,area_m2=bore**2,transition_m=y1-y0,flue_clear_m=2.03,lip_above_grade_m=45,
    hoist_lift_m=park,hoist_gap_m=hoist_clear,deck_units=6,open_path_samples=tests,interferences=hits,
    views=[key for _,key in shots],center_z_m=z,duct_axes=centers,hood_centers=axes)
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-square-exhaust.blend'),compress=True)
labels=['Gallery','Stack connections','Flue cutaway','Duct dimensions','Plan','Hoist clearance','Wall openings','Six takeoffs','Exterior']
captions=[
'Each of the three square exhaust ducts connects two generator hoods to one flue. The roof and crane are hidden.',
'The three tapered adapters meet the existing stack. The gallery wall is hidden here.',
'Longitudinal section of duct B. The taper ends at the 2.03 m clear flue. Arrows indicate direction only.',
'Cross section of the straight runs. The 100 mm allowance on each face includes the wall, insulation and jacket.',
'The original three stack axes and all six hood centers remain in place. The reactor is outside this view.',
'The hoist is shown parked 350 mm higher. Its underside is 5.12 m above the highest duct detail. The runways and roof stay at their original elevations.',
'Viewed from outside the gallery with the stack hidden. The three new wall openings are 2.57 m square.',
'The generator casings are hidden to show the six collector hoods and their vertical connections.',
'The gallery and the 45 m stack retain their exterior dimensions. The adjoining buildings are hidden.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Square exhaust ducts</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Square exhaust ducts</h1><div><a href="WISTR-square-exhaust.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>2.13 m clear &nbsp; · &nbsp; 2.33 m overall &nbsp; · &nbsp; Three 2.03 m flues &nbsp; · &nbsp; Geometry study</p><nav>''']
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
