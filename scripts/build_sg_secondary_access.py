"""Double access ports on each welded secondary manifold. Run from fastSaltModels in Blender 5.2."""
from pathlib import Path
import json, math, bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from math import cos,sin,pi,sqrt
root=Path(__file__).resolve().parents[1]
out=root/'outputs/sg-secondary-access'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'baselines/sg-lower-covers-2026-12-31/WISTR-lower-assembly.blend'),load_ui=False)
win=bpy.context.window
C=bpy.data.collections
base=C['Study | Module with fixed rims']
installed=C['Station | Bolted']
group=C.new
def col(i):return next(c for c in base.children if c.name.startswith(f'{i:02d} |'))
shells=col(2)
plugs=group('Access | Eight removable plugs')
ports=group('Access | Eight hollow saddles')
pulled=group('Access | Withdrawn by 180 mm')
base.children.link(ports);base.children.link(plugs)
detail=group('Access | Below the sheets')
for i in (1,2,3,4):detail.children.link(col(i))
detail.children.link(ports)
work=bpy.data.scenes.new('Construction')
win.scene=work
work.collection.children.link(detail)
def material(label,h):
    m=bpy.data.materials.new(label)
    m.diffuse_color=tuple((int(h[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
gold=material('New inspection plug | ocher','ffb32f')
bore=material('Inside port','263e4c')
neck=material('Saddle and collar','778fa0')
edge=material('Machined edge','ced9df')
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
def difference(o,tool):
    m=o.modifiers.new('Machine opening','BOOLEAN')
    m.operation='DIFFERENCE';m.solver='EXACT';m.object=tool
    win.view_layer.update()
    o.data=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    bpy.data.objects.remove(tool,do_unlink=True)
    solidcheck(o)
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
def cyl(x,y,z1,z2,r):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=r,depth=z2-z1,location=(x,y,(z1+z2)/2))
    return bpy.context.object
def make_port(label,x,y,z,R,ri,foot,tip,rise,lip):
    # Saddle follows the same 144-facet half-cylinder as the welded shell.
    N=96
    def surface(u):
        theta=math.acos(u/R);step=pi/144
        return R*cos(step/2)/cos(theta%step-step/2)
    def row(r,h,curve):
        result=[]
        for i in range(N):
            a=2*pi*i/N;u=r*cos(a)
            height=sqrt(max(0,surface(u)**2-u*u)) if curve else R
            result.append((x+u,y+r*sin(a),z-height-h))
        return result
    rings=[row(ri,0,True),row(foot,0,True),row(foot,.005,True),row(tip,rise,True),
           row(lip,rise+.012,False),row(lip,rise+.026,False),row(lip-.003,rise+.029,False),row(ri,rise+.029,False)]
    v=sum(rings,[]);f=[]
    for j in range(len(rings)):
        k=(j+1)%len(rings)
        for i in range(N):
            n=(i+1)%N;f.append((j*N+i,j*N+n,k*N+n,k*N+i))
    mesh=bpy.data.meshes.new(label);mesh.from_pydata(v,[],f)
    o=bpy.data.objects.new(label,mesh);ports.objects.link(o)
    for m in (neck,bore,edge):mesh.materials.append(m)
    solidcheck(o)
    for p in mesh.polygons:
        i=p.index//N;p.material_index=1 if i==7 else 2 if i in (5,6) else 0
        p.use_smooth=i in (1,2,4,7)
    return o,z-R-rise-.029
win.view_layer.update()
report={'scope':'Five-section geometry only. No pressure, tooling or plugging qualification.','manifolds':{}}
hardware=[]
for s,name,d,R,ri,foot,tip,rise,lip,oldface in [
        (-1,'Feedwater',.2144,.1969,.0315,.088,.072,.045,.054,-.684),
        (1,'Steam',.2846,.2262,.0365,.125,.103,.055,.067,-.744)]:
    for bank,where,tee in [('inner',.335,-.2214),('outer',.815,.2214)]:
        x=s*where;label=name+' '+bank
        o=shells.objects[label+' half shell']
        plug=col(12).objects[label+' | inspection plug']
        locs=[-.615,tee,.615]
        sheet=[v for v in col(1).objects if label.replace('Feedwater','Feed')+' sheet' in v.name]
        assert len(sheet)==5,(label,[v.name for v in col(1).objects][:18])
        faces=[tree(v) for v in sheet]
        distances=[]
        for j in range(-22,23):
            y=.0492*j
            for k in range(-3,4):
                u=x+.042*k
                assert not any(b.ray_cast((u,y,-d-.001),(0,0,1),.002)[0] for b in faces),(label,j,k)
                assert any(b.ray_cast((u+.014,y,-d-.001),(0,0,1),.002)[0] for b in faces),(label,j,k,'sheet')
                distances.append([math.hypot(u-x,y-l) for l in locs])
        for i,y in enumerate([locs[0],locs[-1]]):
            tag=label+(' | negative Y' if i==0 else ' | positive Y')
            difference(o,cyl(x,y,-d-R-.02,-d-.110,ri))
            collar,face=make_port(tag+' saddle',x,y,-d,R,ri,foot,tip,rise,lip)
            new=clone(plugs,plug,tag+' plug',(0,y-tee,face-oldface))
            new.data=plug.data.copy();new.data.materials[0]=gold
            new['bore_mm']=ri*2000;new['trial_station_mm']=round(y*1000,1)
            clone(pulled,new,tag+' withdrawn',(0,0,-.18))
            hardware.append((new,collar,x,y,face,ri,o,d))
        report['manifolds'][label]=dict(axes_y_mm=[round(a*1000,1) for a in locs],bore_mm=round(2000*ri),mouths=len(distances),
            max_tee_only_mm=round(1000*max(row[1] for row in distances),1),
            max_three_mm=round(1000*max(min(row) for row in distances),1),
            nearest_counts=[sum(r.index(min(r))==i for r in distances) for i in range(3)])
print('MOUTHS',report,flush=True)
win.view_layer.update()
# Sweep a bounding cylinder containing the plug, including its shoulder and hex.
def nearby(bb,x,y,r,lo,hi):
    (a,b),(c,d),(e,f)=bb
    return x+r>=a and x-r<=b and y+r>=c and y-r<=d and lo<=f and hi>=e
targets=[]
for g in [col(i) for i in [1,2,3,4,7,9,10,12]]+[C['Local | Secondary mains and deck'],ports]:
    for o,t in members(g):
        bb=bounds(o,t)
        if bb[2][0]<-.17:targets.append((o,t,bb))
report['checks']=[]
for new,collar,x,y,face,ri,shell,d in hardware:
    t1,t2=tree(collar),tree(shell)
    for i in range(32):
        a=i*pi/16
        for r in (0,ri-.0005):
            start=(x+cos(a)*r,y+sin(a)*r,face-.001)
            assert all(t.ray_cast(start,(0,0,1),-d-face)[0] is None for t in (t1,t2))
        assert t1.ray_cast((x+cos(a)*(ri+.003),y+sin(a)*(ri+.003),face-.001),(0,0,1),.003)[0]
    b=bounds(new,new.matrix_basis)
    radius=(b[0][1]-b[0][0])/2
    assert abs((b[0][0]+b[0][1])/2-x)<1e-5 and abs((b[1][0]+b[1][1])/2-y)<1e-5
    problems=[]
    # The shank passes inside its own collar. Only check the external zone against other parts.
    for r,lo,hi,kind in [(radius+.0001,b[2][0]-.180,face-.00001,'plug'),
                         (.080,-1.4,face-.00001,'160 mm approach'),
                         (.13,face,-d,'boss')]:
        probe=cyl(x,y,lo,hi,r)
        win.view_layer.update()
        surface=tree(probe) if kind!='boss' else t1
        for o,t,bb in targets:
            if o==collar or (kind=='boss' and o==shell):continue
            if not nearby(bb,x,y,r,lo,hi):continue
            # Check surface intersections and small components wholly inside the cylinder.
            if surface.overlap(tree(o,t)) or (kind!='boss' and any(lo<q.z<hi and (q.x-x)**2+(q.y-y)**2<r*r for q in (t@v.co for v in o.data.vertices))):
                problems.append([kind,o.name])
        bpy.data.objects.remove(probe,do_unlink=True)
    print('SWEEP',new.name,problems,flush=True)
    assert not problems,problems
    report['checks'].append(dict(part=new.name,plug_radius_mm=round(1000*radius,1),face_z_mm=round(1000*face,1),withdrawal_mm=180,approach_diameter_mm=160,intersections=problems))
# Optionally append only the frame to check repeated projections.
framefile=root/'outputs/sg-cross-braced-plenum/WISTR-cross-braced-plenum.blend'
if framefile.exists():
    with bpy.data.libraries.load(str(framefile),link=False) as (lib,added):
        added.collections=['Frame | posts and girders']
    frame=added.collections[0]
    print('FRAME',[(c.name,len(c.objects))for c in frame.children],flush=True)
    boxes=[(o.name,bounds(o,t)) for o,t in members(frame)]
    print('FRAME HEADS',[(name,bb) for name,bb in boxes if name.endswith(' | head')][:3],flush=True)
    gaps=[];prior=[]
    for j in range(10):
        for new,collar,x,y,face,ri,shell,d in hardware:
            yc=y+(j-4.5)*2.36
            gap,who=min((math.hypot(max(0,x-b,a-x),max(0,yc-f,e-yc))-.080,name) for name,((a,b),(e,f),(_,top)) in boxes if top>=-3.19)
            gaps.append((gap,who,j,new.name))
            trial=yc+math.copysign(.0492,y)
            prior.append(min(math.hypot(max(0,x-b,a-x),max(0,trial-f,e-trial))-.080 for name,((a,b),(e,f),(_,top)) in boxes if top>=-3.19))
    print('GAP',min(gaps),flush=True)
    report['frame']=dict(stations=len(gaps),minimum_approach_gap_mm=round(1000*min(gaps)[0],1),nearest=min(gaps)[1])
    assert min(gaps)[0]>0
    report['frame']['original_trial_gap_mm']=round(min(prior)*1000,1)
    assert len(gaps)==80 and min(prior)<0
    report['frame']['lower_limit_z_mm']=-3190
    report['frame']['floor_clearance_mm']=300
    # At the end post the floor shoes also occupy part of the approach below this limit.
    report['frame']['floor_shoes_excluded']=True
# Isolated midplane view cut through the steam inspection bores and their tube field.
section=group('Review | Steam inner longitudinal cut')
cutface=material('Section | cut surface','f5b875')
def section_part(o):
    p=clone(section,o,'Cut | '+o.name)
    p.data=o.data.copy()
    bm=bmesh.new();bm.from_mesh(p.data)
    bm.transform(p.matrix_basis);p.matrix_basis=Matrix.Identity(4)
    # Slight offset from the exact symmetry plane avoids coincident facet edges.
    res=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(.33507,0,0),
        plane_no=(1,0,0),clear_outer=True,dist=1e-7)
    edges=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    p.data.materials.append(cutface)
    if edges:
        new=bmesh.ops.triangle_fill(bm,edges=edges,use_beauty=True,use_dissolve=False)
        for f in new['geom']:
            if isinstance(f,bmesh.types.BMFace):
                f.material_index=len(p.data.materials)-1;f.smooth=False
    bm.to_mesh(p.data);bm.free();p.data.update()
for g in [col(1),shells,col(3),col(4),ports]:
    for o in g.objects:
        if 'Steam inner' in o.name:section_part(o)
only=group('Review | Three entries open')
for g in [col(1),shells,col(3),col(4),ports]:
    for o in g.objects:
        if 'Steam inner' in o.name:only.objects.link(o)
single=group('Review | Steam plugs extracted')
for g in (pulled,col(12)):
    for o in g.objects:
        if 'Steam inner' in o.name:
            if g==pulled:single.objects.link(o)
            else:clone(single,o,'Steam tee | withdrawn',(0,0,-.18))
framedetail=group('Review | Frame and access')
for i in [7,9,10]:framedetail.children.link(col(i))
framedetail.children.link(detail);framedetail.children.link(plugs);framedetail.children.link(col(12))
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
view('01 | Welded manifolds, eight new plugs','ports',[detail,col(12),plugs],(0,0,-.32),(.27,-.46,-1),4.02,1650)
view('02 | Plenum side with supports','under',[framedetail],(0,0,-.45),(0,0,-1),3.27,1490)
view('03 | Steam manifold open','open',[only,single],(.335,0,-.43),(1,-.18,-.62),2.8,1080)
view('04 | Steam longitudinal section','section',[section,single],(.335,0,-.45),(1,0,0),2.49,930)
view('05 | Inspection port detail','bore',[section,single],(.335,.615,-.434),(1,.20,-.12),1.184,1530)
view('06 | Module lower assembly','base',[installed],(0,0,-.08),(.47,-1,-.68),5.85,1520)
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
path=out/'WISTR-secondary-access.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
for sc,key in shots:
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
(out/'checks.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
C=bpy.data.collections
assert len(bpy.data.scenes)==6 and not bpy.data.libraries and bpy.context.scene.name.startswith('01 |')
assert len(C['Access | Eight removable plugs'].objects)==8 and len(C['Access | Eight hollow saddles'].objects)==8
assert len(C['12 | Four inspection plugs'].objects)==4
assert all((out/(k+'.png')).stat().st_size>15000 for _,k in shots)
print('VERIFIED',path)
captions=[
('Four welded manifolds','Gold plugs mark the eight added access ports. Turquoise plugs remain in the four existing pipe tees. Blue is feedwater and orange is steam.'),
('Access from below','The fittings sit between the five transverse supports. Both rows of gold plugs are 615 mm from the module midplane.'),
('Three openings in one manifold','All three plugs on the inner steam manifold are shown 180 mm below their seats. The center tee still carries the steam branch.'),
('Longitudinal cutaway','The two short openings flank the existing tee. The upper block is the drilled tube sheet. Tubes and the neighboring manifolds are hidden.'),
('Through the inspection bore','Cut through a 73 mm steam access opening. A tool would need to turn inside the curved cavity to approach individual tube ends.'),
('Lower assembly','The installed standalone module retains the removable salt covers, pipe stubs and frame. The six-generator gallery has not been changed.')]
frame_note=('A 160 mm diameter approach clears the repeated frame by at least 35 mm above a plane 300 mm off the floor. The end braces limit the clearance.' if 'frame' in report else 'Frame file absent. Only the standalone module was checked.')
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Welded manifolds · Inspection access</title>
<style>body{max-width:1230px;margin:auto;padding:20px 3%;color:#193448;font:16px/1.5 system-ui}a{color:#086260}h1{font-size:1.65rem;margin:0 auto 0 0}h2{font-size:1.2rem;margin:10px 0 0}p{margin:4px 0 10px}header,nav{display:flex;align-items:center;gap:16px;flex-wrap:wrap}nav{gap:5px;margin:15px 0 10px}button{border:0;border-radius:4px;padding:8px 12px;background:#e7eef1;color:inherit;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#096361;color:white}img{width:100%;height:55vh;object-fit:contain;background:#f1f7fb}footer{border-top:1px solid #b4cad3;padding:10px 0;font-size:.95em}strong{color:#075e60}</style>
<header><h1>Inspection access from the air plenum</h1><a href="WISTR-secondary-access.blend">Blender model</a><a href="checks.json">Fit checks</a></header>
<nav></nav><a id="full"><img src="ports.png" alt="Welded manifolds with plugs"></a><h2></h2><p id="caption"></p>
<footer><strong>Three entries for 315 tube ends per manifold.</strong> Maximum horizontal distance to an opening center falls from 1,310 to 484 mm. """+frame_note+""" The check covers geometry. A plugging tool’s articulation, the port closures and the local pressure reinforcement still need evaluation.</footer>
<script>const slides="""+json.dumps([[k,*c] for (_,k),c in zip(shots,captions)])+""";
const names=['Manifolds','Supports','Plugs removed','Section','Port detail','Assembly'];
const el=s=>document.querySelector(s);let active=0;
const buttons=names.map((n,i)=>{let b=document.createElement('button');b.textContent=(i+1)+' '+n;b.onclick=()=>show(i);el('nav').append(b);return b});
function show(i){active=(i+slides.length)%slides.length;let [k,t,c]=slides[active];el('img').src=el('#full').href=k+'.png';el('img').alt=t;el('h2').textContent=t;el('#caption').textContent=c;buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===active));history.replaceState(null,'','#'+k)}
onkeydown=e=>{if(e.key==='ArrowLeft')show(active-1);if(e.key==='ArrowRight')show(active+1)};show(Math.max(0,slides.findIndex(a=>a[0]===location.hash.slice(1))))</script></html>"""
(out/'index.html').write_text(html)
