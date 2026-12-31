"""Five adjoining dome chambers per service, in metres. Independent Blender study."""
import bpy, bmesh, numpy as np, json, math
from math import pi,sin,cos,sqrt
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
out=root/'outputs/sg-domes'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'baselines/sg-lower-covers-2026-12-31/WISTR-lower-assembly.blend'),load_ui=False)
win=bpy.context.window
C=bpy.data.collections
base=C['Study | Module with fixed rims']
group=C.new
def col(i):return next(c for c in base.children if c.name.startswith(f'{i:02d} |'))
def material(label,h):
    m=bpy.data.materials.new(label)
    m.diffuse_color=tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
def clone(g,o,name,delta=(0,0,0)):
    a=o.copy();a.name=name;g.objects.link(a);a.location+=Vector(delta)
    return a
def solidcheck(o):
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.0000003)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges),o.name
    assert bm.calc_volume()>0
    bm.to_mesh(o.data);bm.free();o.data.update()
def tree(o,t=None):
    t=o.matrix_basis if t is None else t
    return BVHTree.FromPolygons([t@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def members(g,T=Matrix.Identity(4)):
    for o in g.objects:
        t=T@o.matrix_basis
        if o.instance_collection:yield from members(o.instance_collection,t)
        elif o.type=='MESH':yield o,t
    for child in g.children:yield from members(child,T)
def bounds(o,t):
    return [(min(v),max(v)) for v in zip(*(t@Vector(p) for p in o.bound_box))]

def mesh(g,name,v,f,m):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    me.materials.append(m);o=bpy.data.objects.new(name,me);g.objects.link(o)
    solidcheck(o)
    return o
pitch=.4428
centers=[i*pitch for i in range(-2,3)]
cx=.575
sx=.035
sy=.0492
hole=.01235
# Nominal geometry to see the envelope and drill pattern, not wall sizing.
jump=.007
half=.254
lip=.022
N=96
plate=group('Trial | Two continuous sheets')
heads=group('Trial | Welded five-cell banks')
frame=group('Trial | Old rail and outrigger comparison')
tubes=group('Trial | Lower bundle transitions')
steel=material('Tube sheet | satin','99b3c0')
bronze=material('Cut metal','ffc161')
inside=material('Shadow | drilled walls','345263')
aqua=material('Feedwater domes','2588ba')
orange=material('Steam domes','d8642d')
red=material('Original outriggers','b92f54')
report=dict(section_pitch_mm=442.8,transverse_pitch_mm=35,row_pitch_mm=49.2,drilling_mm=24.7,
    inner_width_mm=508,inner_length_mm=428.8,divider_mm=14,minimum_longitudinal_land_mm=5.25,
    transverse_land_mm=14.15,web_between_holes_mm=10.3,per_service={})
# A continuous perforated plate. Weld the mapped cell borders, leaving the circular holes.
def shared_sheet(x,d,w,label):
    v=[];f=[];n=24
    for j in range(45):
        y=(j-22)*sy
        for i in range(14):
            u=(i-6.5)*sx
            left=-w if i==0 else u-sx/2
            right=w if i==13 else u+sx/2
            lo=-1.147 if j==0 else y-sy/2
            hi=1.147 if j==44 else y+sy/2
            p=len(v)
            for z in [0,-d]:
                for k in range(n):
                    a=k*2*pi/n
                    v.append((x+u+hole*cos(a),y+hole*sin(a),z))
                for k in range(n):
                    side,rem=divmod(k,n//4);t=rem/(n//4)
                    corners=[(right,lo),(right,hi),(left,hi),(left,lo)]
                    a,b=corners[side];c,e=corners[(side+1)%4]
                    v.append((x+a+(c-a)*t,b+(e-b)*t,z))
            for k in range(n):
                l=(k+1)%n
                for q in [p,p+2*n]:
                    f.append((q+(k-3)%n,q+(l-3)%n,q+n+l,q+n+k))
                f.append((p+k,p+l,p+2*n+l,p+2*n+k))
                if [i==13,j==44,i==0,j==0][k//6]:
                    f.append((p+n+k,p+n+l,p+3*n+l,p+3*n+k))
    o=mesh(plate,label+' | 630 holes in one sheet',v,f,steel)
    o.data.materials.append(inside)
    for q in o.data.polygons:
        if abs(q.normal.z)<.1 and abs(q.center.x-x)<w-.0001 and abs(q.center.y)<1.1469:
            q.material_index=1;q.use_smooth=True
    o['tube_count']=630
    return o
# Rounded rectangular meridians shrink toward each crown. The outer shoulder loops
# meet edge-to-edge on four seams, leaving one solid web between adjacent cavities.
def bank(x,d,wall,rise,label,m):
    v=[];f=[]
    def loop(points):
        p=len(v);v.extend(points)
        return list(range(p,p+N))
    def connect(a,b):
        f.extend((a[i],a[(i+1)%N],b[(i+1)%N],b[i]) for i in range(N))
    def perimeter(a,b,y,z):
        pts=[]
        for i in range(N):
            q=i*2*pi/N
            u=cos(q);w=sin(q);k=max(abs(u),abs(w))
            pts.append((x+a*u/k,y+b*w/k,z))
        return pts
    for j,y in enumerate(centers):
        b=pitch/2
        a=half+wall
        rect=perimeter(a,b,y,-d)
        for i,(u,l,z) in enumerate(rect):
            if j==0 and abs(l+1.107)<1e-6:rect[i]=(u,-1.147,z)
            if j==4 and abs(l-1.107)<1e-6:rect[i]=(u,1.147,z)
        top=loop(rect)
        # Build the exposed outer rim and underside. No doubled end walls at a shared boundary.
        bot=loop([(u,l,z-lip)for u,l,z in rect])
        for i in range(N):
            k=(i+1)%N
            if abs(rect[i][1]-rect[k][1])<1e-7 and abs(rect[i][1])<1.14:continue
            f.append((top[i],top[k],bot[k],bot[i]))
        for inner in [False,True]:
            shell=top if inner else bot
            A=half if inner else a-.004
            B=b-jump if inner else b-.002
            H=rise if inner else rise+wall
            for l in range(33):
                phi=pi/2*l/33
                pts=[]
                for i in range(N):
                    q=i*2*pi/N
                    u=cos(q);w=sin(q)
                    # Squared shoulders and a smoothly rounded, doubly curved crown.
                    e=2+22*cos(phi)**3
                    k=(abs(u)**e+abs(w)**e)**(-1/e)*cos(phi)
                    pts.append((x+A*u*k,y+B*w*k,-d-lip-H*sin(phi)))
                if inner and l==0:
                    rim=loop([(u,w,-d)for u,w,_ in pts])
                    connect(shell,rim);shell=rim
                new=loop(pts)
                connect(shell,new)
                shell=new
            p=len(v);v.append((x,y,-d-lip-H))
            f.extend((shell[i],shell[(i+1)%N],p) for i in range(N))
    o=mesh(heads,label+' | Five domes and four common walls',v,f,m)
    for q in o.data.polygons:
        q.use_smooth=q.center.z<-d-lip-.000001
    o['cavities']=5;o['partitions']=4
    return o
parts=[]
for label,s,d,wall,rise,m in [('Feedwater',-1,.2144,.0444,.167,aqua),('Steam',1,.2846,.0737,.167,orange)]:
    x=s*cx
    p=shared_sheet(x,d,half+wall,label)
    o=bank(x,d,wall,rise,label,m)
    parts.append((p,o))
    t=tree(p);shell=tree(o)
    for i in range(14):
        for j in range(45):
            u=x+(i-6.5)*sx;y=(j-22)*sy
            assert t.ray_cast((u,y,.01),(0,0,-1),d+.02)[0] is None
            assert t.ray_cast((u+.014,y,.01),(0,0,-1),.02)[0]
            assert shell.ray_cast((u,y,-d+.001),(0,0,-1),.022)[0] is None,(i,j)
    for y in centers:
        hit=shell.ray_cast((x,y,-d+.001),(0,0,-1),.3)[0]
        assert hit and abs(hit.z+d+lip+rise)<1e-5
    for y in np.array(centers[:-1])+pitch/2:
        assert shell.ray_cast((x,y,-d+.001),(0,0,-1),.002)[0]
    # Probe the edge of each of the four corner holes at every rounded opening.
    for yy in centers:
        for a in [-1,1]:
            for b in [-1,1]:
                for j in range(72):
                    q=j*2*pi/72
                    start=(x+a*6.5*sx+hole*cos(q),yy+b*4*sy+hole*sin(q),-d+.001)
                    assert not shell.ray_cast(start,(0,0,-1),.022)[0]
    report['per_service'][label]=dict(holes=630,sheet_thickness_mm=1000*d,width_mm=round(2000*(half+wall),1),outside_drop_mm=round(1000*(lip+rise+wall),1))
    print('Built',label,flush=True)
# Adapt the existing profiles below the straight bundle. Preserve the U-bends,
# upper salt connections, salt nozzle positions and the staggered air passages.
repeat=col(8).objects[2].instance_collection
updated=set()
def ramp(t):
    t=np.clip(t,0,1)
    return (1-t)**2*(1+2*t)
for o in repeat.objects:
    me=o.data
    if me.name in updated or 'Air' in o.name:continue
    updated.add(me.name)
    v=np.empty(len(me.vertices)*3,dtype=np.float32)
    me.vertices.foreach_get('co',v)
    a=v.reshape(2,-1,48,3)
    axis=a[0].mean(1).astype(float)
    z=axis[:,2];u=axis[:,0]
    if 'Water' in o.name:
        k=int(o.name.split('slot ')[-1].split('.')[0])
        target=cx+(k-6.5)*sx
        dx=target-abs(u[0])
        assert abs(abs(u[-1])-abs(u[0]))<.00001
        move=np.sign(u)*dx*ramp((z-1.102)/1.2)
        mask=(z>1.102)&(z<2.302)
    else:
        assert 'Salt' in o.name
        old=u[39]
        slot=(old-.150)/.042 if old<.48 else (old-.630)/.042+7
        if abs(old-.495)<.001:slot=6
        assert abs(round(slot)-slot)<.001,(o.name,old,slot)
        target=cx+(round(slot)-6)*sx
        dx=target-old
        move=dx*ramp((z-1.102)/1.2)
        move[:12]=0
        # Extend or shorten the sloping starter and translate its elbow.
        a[:,12:39,:,2]-=dx*math.tan(pi/90)
        mask=(z>1.102)&(z<2.302)
    # Rotate circular sections to follow the adjusted slope.
    for j in np.where(mask)[0]:
        if j==0 or j==len(z)-1:continue
        theta=math.atan2(u[j+1]-u[j-1],z[j+1]-z[j-1])
        tilt=math.atan2(u[j+1]+move[j+1]-u[j-1]-move[j-1],z[j+1]-z[j-1])-theta
        X=a[:,j,:,0]-u[j];Z=a[:,j,:,2]-z[j]
        a[:,j,:,0]=u[j]+X*cos(tilt)+Z*sin(tilt)
        a[:,j,:,2]=z[j]+Z*cos(tilt)-X*sin(tilt)
    a[:,:,:,0]+=move[None,:,None]
    me.vertices.foreach_set('co',v);me.update()
print('Reshaped',len(updated),'profiles',flush=True)
for o in col(8).objects:tubes.objects.link(o)
for o in col(1).objects:
    if 'Spread' not in o.name:tubes.objects.link(o)
assert len(updated)==27
# Confirm end centers against the drilled pattern in every section.
for sign,dep in [(-1,.2144),(1,.2846)]:
    ends=[]
    for o,t in members(col(8)):
        if 'Water' not in o.name:continue
        k=0 if sign<0 else len(o.data.vertices)//2-48
        u=t@(sum((v.co for v in o.data.vertices[k:k+48]),Vector())/48)
        ends.append((round(1000*u.x,2),round(1000*u.y,2),round(1000*u.z,2)))
    assert sorted(ends)==sorted((round(1000*sign*(cx+(k-6.5)*sx),2),round(1000*j*sy,2),-1000*dep)for k in range(14) for j in range(-22,23)),ends[:3]
# Existing outer rails and contoured gussets are shown separately, as a clash overlay.
oldframe=C['Support | braced transverse frame']
for i,y in enumerate(centers):
    for o in oldframe.objects:
        p=clone(frame,o,f'Station {i+1} | '+o.name,(0,y,0))
        p.data=o.data.copy();p.data.materials.clear();p.data.materials.append(red)
for o in col(7).objects:frame.objects.link(o)
win.view_layer.update()
for label,(sheet,bank_obj) in zip(['Feedwater','Steam'],parts):
    tr=tree(bank_obj);tp=tree(sheet)
    conflicts=[p.name for p in frame.objects if tr.overlap(tree(p)) or tp.overlap(tree(p))]
    print(label,'frame',len(conflicts),conflicts[:6],flush=True)
    report['per_service'][label]['old_frame_intersections']=conflicts
    report['per_service'][label]['outrigger_gap_mm']=round(1000*(.525+min(v.co.z for v in bank_obj.data.vertices)),1)
# Show a saved full-module study without incompatible lower fittings or supports.
full=group('Trial | Module without obsolete frame and branches')
for g in [heads,plate,tubes]:full.children.link(g)
for c in base.children:
    if c.name[:2] not in ('01','02','03','04','07','08','10','12'):full.children.link(c)
station=C['Station | Bolted']
for c in station.children:
    if c!=base and not c.name.startswith('Local |'):full.children.link(c)
for o in station.objects:full.objects.link(o)
for o in list(C['Repeat | support without foundation bolts'].objects):
    if o.instance_collection==oldframe:C['Repeat | support without foundation bolts'].objects.unlink(o)
# Cut a longitudinal section through the steam chambers, on the inner tube column.
section=group('Review | One continuous steam sheet and five chambers')
for o in parts[1]:
    p=clone(section,o,'Longitudinal section | '+o.name)
    p.data=o.data.copy()
    bm=bmesh.new();bm.from_mesh(p.data)
    res=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(cx+.01751,0,0),
        plane_no=(1,0,0),clear_outer=True,dist=1e-7)
    edges=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    p.data.materials.append(bronze)
    if edges:
        new=bmesh.ops.triangle_fill(bm,edges=edges,use_beauty=True,use_dissolve=False)
        for f in new['geom']:
            if isinstance(f,bmesh.types.BMFace):
                f.material_index=len(p.data.materials)-1;f.smooth=False
    bm.to_mesh(p.data);bm.free();p.data.update()
# Pairwise BVH check of adapted lower tube meshes in a repeating section.
def lower(o):
    t=o.matrix_basis
    points=[t@v.co for v in o.data.vertices]
    faces=[p.vertices[:] for p in o.data.polygons if all(points[i].z<2.303 for i in p.vertices)]
    return BVHTree.FromPolygons(points,faces)
lower_tubes=[o for o in repeat.objects if 'Air' not in o.name]
# Repeated offsets are identical along the bank. Evaluate one example per profile pair and offset.
seen=set();hits=[];trees={}
for i,o in enumerate(lower_tubes):
    for p in lower_tubes[:i]:
        dy=o.location.y-p.location.y
        if abs(dy)>.037:continue
        key=(o.data.name,p.data.name,round(dy,5),round(o.matrix_basis[0][0]),round(p.matrix_basis[0][0]))
        if key in seen:continue
        seen.add(key)
        for ob in [o,p]:
            if ob not in trees:trees[ob]=lower(ob)
        if trees[p].overlap(trees[o]):hits.append(key)
print('LOWER',len(seen),len(hits),hits[:5],flush=True)
report['lower_pairs']=len(seen)
report['lower_profile_contacts']=hits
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

view('01 | Twin banks of five domes','domes',[plate,heads],(0,0,-.20),(.97,-.32,-.67),3.1,1490)
view('02 | Inside the welded banks','inside',[heads],(0,0,-.33),(.65,-.28,1.2),3.25,1440)
view('03 | Longitudinal cut through steam','cut',[section],(.59,0,-.26),(1,-.065,.08),2.53,730)
view('04 | Two continuous drilled sheets','drilling',[plate],(0,0,-.16),(0,-.025,1),2.55,1490,1920,pi/2)
view('05 | Tube approaches','bundle',[plate,heads,tubes],(0,0,.67),(.18,-1,-.16),3.6,1570)
view('06 | Original supports in red','clash',[plate,heads,frame],(0,0,-.36),(.4,-.24,-1),3.87,1610)
view('07 | Lower module context','module',[full],(0,0,.35),(.78,-1,-.83),5.46,1440)
view('08 | Full module','tower',[full],(0,0,6.75),(.42,-1,.18),10.3,2050,1260)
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
path=out/'WISTR-domes.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
for sc,key in shots:
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
(out/'checks.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
C=bpy.data.collections
assert len(bpy.data.scenes)==8 and not bpy.data.libraries and bpy.context.scene.name.startswith('01 |')
assert len(C['Trial | Welded five-cell banks'].objects)==2
assert len(C['Trial | Two continuous sheets'].objects)==2
assert all((out/(k+'.png')).stat().st_size>15000 for _,k in shots)
print('VERIFIED',path)
captions=[
('Five sections on each continuous tube sheet','Blue is feedwater. Orange is steam. Each welded bank has five domes sharing four intermediate walls. The lower connection fittings are omitted.'),
('Inside the chambers','With the sheets hidden the four internal partitions are visible in each bank. The 14 mm partitions leave 5.25 mm of flat land to the nearest drilled row.'),
('Section through the steam bank','The gold cut exposes all five curved chambers, the common walls and a longitudinal row of 45 bores through the continuous sheet.'),
('Continuous drilling pattern','Each sheet has 630 holes, 14 columns at 35 mm by 45 rows at 49.2 mm. Each chamber serves nine rows.'),
('Lower tube transitions','The lower profiles converge on one regular grid per service. The original upper bends and stepped salt connections remain in place.'),
('Existing supports in red','The old seats and gussets overlap the new geometry. Feedwater crowns clear the transverse beams by 77.2 mm. Steam crowns intersect them by 22.3 mm.'),
('Lower assembly with the salt covers in place','The old transverse supports and secondary connections are hidden here to show the new fit. No replacement supports or fittings are assumed.'),
('Whole five-section module','The internal post, upper crossovers and salt system remain. The installed gallery and D-095 baseline have not changed.')]
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Continuous sheets · Five domes</title>
<style>body{max-width:1230px;margin:auto;padding:20px 3%;color:#193448;font:16px/1.5 system-ui}a{color:#086260}h1{font-size:1.65rem;margin:0 auto 0 0}h2{font-size:1.2rem;margin:10px 0 0}p{margin:4px 0 10px}header,nav{display:flex;align-items:center;gap:16px;flex-wrap:wrap}nav{gap:5px;margin:15px 0 10px}button{border:0;border-radius:4px;padding:8px 12px;background:#e7eef1;color:inherit;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#096361;color:white}img{width:100%;height:55vh;object-fit:contain;background:#f1f7fb}footer{border-top:1px solid #b4cad3;padding:10px 0;font-size:.95em}strong{color:#075e60}</style>
<header><h1>Five domes per tube sheet</h1><a href="WISTR-domes.blend">Blender model</a><a href="checks.json">Fit checks</a></header>
<nav></nav><a id="full"><img src="domes.png" alt="Five domes per service"></a><h2></h2><p id="caption"></p>
<footer><strong>Shape study · 35 mm transverse pitch.</strong> Profile and support checks cover cold geometry only. The wall and sheet thicknesses are placeholders. Branches, access fittings, pressure design and new support details remain open.</footer>
<script>const slides="""+json.dumps([[k,*c] for (_,k),c in zip(shots,captions)])+""";
const names=['Domes','Inside','Section','Drilling','Tubes','Supports','Lower assembly','Full module'];
const el=s=>document.querySelector(s);let active=0;
const buttons=names.map((n,i)=>{let b=document.createElement('button');b.textContent=(i+1)+' '+n;b.onclick=()=>show(i);el('nav').append(b);return b});
function show(i){active=(i+slides.length)%slides.length;let [k,t,c]=slides[active];el('img').src=el('#full').href=k+'.png';el('img').alt=t;el('h2').textContent=t;el('#caption').textContent=c;buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===active));history.replaceState(null,'','#'+k)}
onkeydown=e=>{if(e.key==='ArrowLeft')show(active-1);if(e.key==='ArrowRight')show(active+1)};show(Math.max(0,slides.findIndex(a=>a[0]===location.hash.slice(1))))</script></html>"""
(out/'index.html').write_text(html)
