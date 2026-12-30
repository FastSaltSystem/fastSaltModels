"""Ten five-section modules and removable cross-row bracing. Run after build_sg_five."""
import sys, json
import bpy
from pathlib import Path
from math import pi, sin, cos
from mathutils import Vector, Matrix
import numpy as np
quick="--quick" in sys.argv
root=Path(__file__).resolve().parents[1]
src=root/'outputs'
out=src/('sg-ten-quick' if quick else 'sg-ten')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-five/WISTR-five-section.blend'),load_ui=False)
win=bpy.context.window
def group(n):
    return bpy.data.collections.new(n)
def clone(c,o,delta=(0,0,0),name=None):
    a=o.copy();c.objects.link(a)
    if name:a.name=name
    a.location+=Vector(delta)
    return a
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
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
# Module long axis Y, adjacent rows spaced along X. All dimensions in metres.
original=next(s for s in bpy.data.scenes if s.name.startswith('05 |'))
source={int(c.name[:2]):c for c in original.collection.children}
assert set(source)==set(range(1,13))
basis=json.loads((src/'sg-five/checks.json').read_text())
assert basis['continuous_side_plates']==2
assert basis['post_count']==basis['sections']==5 and basis['solid_ends']==8
assert basis['bounds_xyz_m'][1]==[-1.147,1.147]
assert len(source[12].objects)==4 and len(source[8].objects)==5
tube=source[8].objects[0].instance_collection
post=source[9].objects[0].instance_collection
box=next(o for o in post.objects if o.name.startswith('Box'))
hx,hy=[max(abs(i) for i in p) for p in bounds(box)[:2]]
pitch=basis['pitch_m']
row=6.4
step=2.36
end=5*step
stations=[(i-4.5)*step for i in range(10)]
joints=[(i-5)*step for i in range(11)]
planes=[joints[i] for i in (2,5,8)]
levels=[3.80,7.85,11.25]
extent=2*pitch+hy
frame_gap=step/2-extent
steel=mat('Lengthwise rails','21465b')
spine=mat('Center supports','587688')
lug=mat('Tab and bolster','e6a239')
endcap=mat('Splice face','e4aa4b')
bolt=mat('Bolt caps','d0e0e5')
cross=mat('Row strut','177d84')
brace=mat('Diagonal brace','e05924')
slate=mat('Clevis plate','304855')
panel=mat('Insulation cassette','b8cbd4')
panel2=mat('Panel joint','7e99a6')
X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))

def part(g,label,p,size,m,b=.002):
    a=Vector(p)-Vector(size)/2;v=a+Vector(size)
    return block(g,label,a.x,v.x,a.y,v.y,a.z,v.z,m,b)
def link(g,label,a,b,w,h,m):
    d=Vector(b)-Vector(a)
    obj=part(g,label,(0,0,0),(d.length,w,h),m,.004)
    obj.rotation_euler=d.to_track_quat('X','Z').to_euler()
    obj.location=(Vector(a)+Vector(b))/2
    return obj
def fastener(g,name,p,axis,r=.017,depth=.013):
    # Simplified hex heads for the layout study.
    obj=bolt_cache.get((r,depth))
    if obj is None:
        n=6
        vertices=[(r*cos(2*pi*j/n),r*sin(2*pi*j/n),z) for z in (0,depth) for j in range(n)]
        faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
        obj=geom(g,name,vertices,faces,bolt)
        bolt_cache[r,depth]=obj
    else:obj=clone(g,obj,name=name)
    obj.location=p;obj.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler()
    return obj
bolt_cache={}
def assemble(name,numbers):
    c=group(name)
    for i in numbers:c.children.link(source[i])
    return c
module=assemble('Source | five-section module',range(1,13))
skeleton=group('Source | central support tubes')
post_copy=clone(skeleton,box)
post_copy.material_slots[0].link='OBJECT';post_copy.material_slots[0].material=spine
foot=group('Source | support structure')
for o in source[7].objects:
    foot.objects.link(o)
for o in post.objects:
    if o.instance_collection and "braced transverse frame" in o.instance_collection.name:skeleton.objects.link(o)
for j in range(-2,3):instance(foot,'Rectangular support',skeleton,(0,j*pitch,0))
single=group('A | Ten complete modules')
bare=group('B | Central supports and bases')
each=group('C | Within-module post links')
rails=group('D | Longitudinal ties')
nodes=group('E | Post tabs at module seams')
studs=group('F | Removable splice plates')
# Link adjacent central posts in the clear gap midway between strap levels.
for j in range(-2,2):
    for z in levels:
        part(each,'Interpost link',(0,(j+.5)*pitch,z),(.138,pitch-2*hy,.145),lug,.001)
for i,y in enumerate(stations,1):
    instance(single,'Module %02d'%i,module,(0,y,0))
    instance(bare,'Frame %02d'%i,foot,(0,y,0))
    instance(nodes,'Module %02d internal ties'%i,each,(0,y,0))
    for s in [-1,1]:
        for z in levels:
            part(rails,'Rail %02d'%i,(s*.610,y,z),(.110,step-.006,.158),steel,.004)
# Two cheeks at an internal seam. They sit on the exposed end faces of
# adjacent posts. Edge stations carry only the inboard half.
for i,y in enumerate(joints):
    for z in levels:
        for hand in [-1,1]:
            if not 0<=i+(hand-1)//2<10:continue
            part(nodes,'Tab root %02d'%i,(0,y+hand*(frame_gap-.013),z),(.173,.026,.265),lug)
            part(nodes,'Crosshead %02d'%i,(0,y+hand*(frame_gap-.026+.004)/2,z),
                 (1.062,frame_gap-.026-.004,.166),lug)
            for s in [-1,1]:
                part(nodes,'End shoe',(s*.543,y+hand*(frame_gap-.026+.004)/2,z),
                     (.024,frame_gap-.026-.004,.218),slate)
        if 0<i<10:
            for s in [-1,1]:
                part(studs,'Rail splice %02d'%i,(s*.676,y,z),(.022,.36,.154),endcap)
                for dy in [-.134,-.058,.058,.134]:
                    for dz in [-.043,.043]:
                        fastener(studs,'Splice bolt',(s*.687,y+dy,z+dz),s*X,.014)
ties=group('G | Ties and tabs')
for g in [nodes,rails,studs]:ties.children.link(g)
# Template for a single transverse braced frame, from row X=0 to X=6.4.
# Bolt plates sandwich the splice. All diagonals start outside the jacket.
portal=group('H | Transverse link and removable zigzag')
def gusset(cx,z,side,direction):
    x=cx+side*.39
    v=[(cx,z),(x,z),(cx,z+direction*.39)]
    for sy in [-1,1]:
        pts=[(a,y*sy,b) for y in [.052,.065] for a,b in v]
        faces=[(2,1,0),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]
        if sy*side*direction>0:faces=[f[::-1] for f in faces]
        geom(portal,'Clevis cheek',pts,faces,slate)
        fastener(portal,'Pin cap',(cx+side*.137,.065*sy,z+direction*.14),sy*Y,.033)
for z in levels:
    for s in [-1,1]:
        x=0 if s==1 else row
        # Bolt heads outside the center of the splice leave room for the tongue.
        part(portal,'Adapter',(x+s*.699,0,z),(.024,.076,.16),cross)
        part(portal,'Through panel stub',(x+s*1.0505,0,z),(.679,.105,.132),cross)
        for offset in [1.402,1.426]:
            part(portal,'Bolted flange',(x+s*offset,0,z),(.024,.209,.237),endcap)
        for dy in [-.08,.08]:
            for dz in [-.085,.085]:
                fastener(portal,'Coupling bolt',(x+s*1.438,dy,z+dz),X*s,.015)
    part(portal,'Horizontal strut',(row/2,0,z),(row-2*1.438,.125,.156),cross,.003)
for j in range(2):
    lo,hi=levels[j:j+2]
    a,b=(1.58,row-1.58) if j==0 else (row-1.58,1.58)
    direction=1 if b>a else -1
    # Place the brace between the two clevis cheeks.
    gusset(a,lo+.078,direction,1)
    gusset(b,hi-.078,-direction,-1)
    link(portal,'Diagonal %d'%(j+1),(a+direction*.07,0,lo+.148),(b-direction*.07,0,hi-.148),.104,.137,brace)
pair=group('J | Three braced bays across A and B')
for j,y in enumerate(planes,1):instance(pair,'Cross-frame %d'%j,portal,(0,y,0))
# Each connection is at a cassette seam. At the frame stations a fixed
# narrow strip around the stub leaves the neighboring broad panels free.
jacket=group('K | Removable side panel envelopes')
for s in [-1,1]:
    for i,y in enumerate(stations):
        part(jacket,'Lower panel',(s*2.40,y,1.0),(.4,step-.014,3.56),panel,.009)
        part(jacket,'Shoulder',(s*1.72,y,2.98),(1.76,step-.014,.40),panel2,.008)
        y0,y1=joints[i:i+2]
        y0+=.18 if y0 in planes else .007
        y1-=.18 if y1 in planes else .007
        for j in range(6):
            part(jacket,'Upper lift-out panel',(s*1.04,(y0+y1)/2,3.18+1.895*(j+.5)),(.4,y1-y0,1.883),panel,.008)
    for y in planes:
        for lo,hi in zip([3.18]+[z+.115 for z in levels],[z-.115 for z in levels]+[14.55]):
            part(jacket,'Fixed strip',(s*1.04,y,(lo+hi)/2),(.4,.34,hi-lo),panel2,.006)
        for z in levels:
            for q in [-1,1]:
                part(jacket,'Stub reveal',(s*1.04,y+q*.13,z),(.4,.080,.23),panel2)
def rows(name,gs,count=2):
    srcg=group(name+' template')
    for g in gs:srcg.children.link(g)
    dst=group(name)
    for i in range(count):
        instance(dst,'Generator %d'%(i+1),srcg,(row*i,0,0))
    return dst
two=rows('L | Two full generators',[single,ties])
two_frames=rows('M | Pair without pressure parts',[bare,ties])
two_panels=rows('N | Paired panel envelopes',[jacket])
bank=rows('O | Six generator support frames',[bare,ties],6)
bridges=rows('P | Five repeating gaps',[pair],5)
# Small joint study with a cut plane on both sides of the overlapping post pair.
local=group('Q | Exposed joint between modules 05 and 06')
z=levels[1]
for i in [-1,1]:
    part(local,'Support face',(0,i*(frame_gap+hy),z),(2*hx,2*hy,1.22),spine,.003)
for g in [nodes,studs]:
    for o in g.objects:
        if o.type=='MESH' and abs(sum(bounds(o)[1])/2)<.22 and abs(sum(bounds(o)[2])/2-z)<.32:
            local.objects.link(o)
for s in [-1,1]:
    for q in [-1,1]:part(local,'Rail ends',(s*.61,q*.392,z),(.11,.778,.158),steel)
for o in portal.objects:
    if bounds(o)[0][1]<=1.47 and abs(sum(bounds(o)[2])/2-z)<.17:
        local.objects.link(o)

# Expose a single bay at the center seam. Keep the two end posts of
# neighboring modules and the local side rails on each side of the aisle.
cut=group('R | Frame at center seam')
for i in [-1,1]:
    instance(cut,'End support',skeleton,(0,i*(frame_gap+hy),0))
for g in [nodes,studs]:
    for o in g.objects:
        if o.type=='MESH' and abs(sum(bounds(o)[1])/2)<.22:
            cut.objects.link(o)
for level in levels:
    for s in [-1,1]:
        for q in [-1,1]:
            part(cut,'Rail section',(s*.61,q*.30,level),(.11,.594,.158),steel)
# Show the insulated shoulders and a slice through the fixed strips.
for o in jacket.objects:
    if abs(sum(bounds(o)[1])/2)<.22:cut.objects.link(o)
for s in [-1,1]:
    part(cut,'Lower panel section',(s*2.40,0,1.0),(.4,.34,3.56),panel,.009)
    part(cut,'Shoulder section',(s*1.72,0,2.98),(1.76,.34,.40),panel2,.008)
pair_cut=rows('S | Cross section at 05 and 06',[cut])
view('01 | Ten modules • assembled','ten',[single,ties],(0,0,6.75),(1,-.48,.31),26.5,1760,2420)
view('02 | Center posts and ties','posts',[bare,ties],(0,0,6.75),(.98,-.45,.32),26.3,1710,2420)
view('03 | Post tabs • modules 05 and 06','joint',[local],(.32,0,z),(.63,-1,.64),2.88,1480,2190)
view('04 | Two rows • three frames','two',[two,pair],(row/2,0,6.75),(.22,-1,.43),25.4,2110,2040)
view('05 | Braced structure','structure',[two_frames,pair],(row/2,0,6.75),(.255,-1,.40),23.4,2110,2060)
view('06 | Cross-section through one frame','portal',[portal,pair_cut],(row/2,0,6.88),(.09,-1,.085),13.7,2120,1740)
view('07 | Side panels and access','panels',[two_frames,two_panels,pair],(row/2,0,6.75),(.33,-1,.58),28.3,2010,2050)
view('08 | Six-row support layout','gallery',[bank,bridges],(row*2.5,0,6.75),(.55,-1,.73),48.4,1690,2290)
view('09 | Full bank viewed from below','below',[single,ties],(0,0,.30),(.018,-.00001,-1),24.8,800,2700)
aisle=group('T | Open joint and first module behind it')
instance(aisle,'Sixth module',module,(0,step/2,0))
instance(aisle,'Post from module 05',skeleton,(0,-frame_gap-hy,0))
for g in [nodes,rails,studs]:
    for o in g.objects:
        if -.22 <= (o.location.y if o.type=="EMPTY" else sum(bounds(o)[1])*.5) < step-.01:
            aisle.objects.link(o)
for level in levels:
    for s in [-1,1]:
        part(aisle,'Near rail end',(s*.61,-.30,level),(.11,.594,.158),steel)
aisle_pair=rows('U | Cut through two rows',[aisle])
view('10 | Aisle at the middle joint','aisle',[aisle_pair,portal],(row/2,1,6.78),(.255,-1,.20),12.45,2290,1670)
# Sample the actual straight sections where the ties run. Include every vertex
# between cuts, plus interpolated edges on the top and bottom boundary planes.
zlo,zhi=min(levels)-.14,max(levels)+.14
def straight_bounds(obj):
    mesh=obj.data
    a=np.empty(3*len(mesh.vertices),np.float32)
    mesh.vertices.foreach_get('co',a)
    M=np.array(obj.matrix_basis)
    v=a.reshape((-1,3))@M[:3,:3].T+M[:3,3]
    e=np.empty(2*len(mesh.edges),np.int32)
    mesh.edges.foreach_get('vertices',e)
    i,j=e.reshape((-1,2)).T
    pts=[v[(v[:,2]>=zlo)&(v[:,2]<=zhi)]]
    for at in (zlo,zhi):
        mask=(v[i,2]<at)!=(v[j,2]<at)
        a=v[i[mask]];d=v[j[mask]]-a
        pts.append(a+d*((at-a[:,2])/d[:,2])[:,None])
    p=np.abs(np.concatenate(pts))
    if not len(p):return None
    return tuple(map(float,(p[:,0].min(),p[:,0].max(),p[:,1].max())))
stems=[straight_bounds(o) for o in tube.objects if o.type=='MESH']
def visit(collection,M):
    for o in collection.objects:
        transform=M@o.matrix_basis
        if o.instance_collection is not None:
            if o.instance_collection!=tube:yield from visit(o.instance_collection, transform)
        elif o.type=='MESH':
            yield o,[(min(ax),max(ax)) for ax in zip(*(transform@Vector(v) for v in o.bound_box))]
    for c in collection.children:yield from visit(c,M)
parts0=list(visit(module,Matrix.Translation((0,step/2,0))))
brackets=[(o,b) for o,b in visit(ties,Matrix.Identity(4)) if b[1][1]>=0 and b[1][0]<=step]
def clashes(g1,g2):
    return [(o.name,a.name) for o,u in g1 for a,v in g2 if
            all(min(i[1],j[1])-max(i[0],j[0])>1.e-5 for i,j in zip(u,v))]
# Check one frame against both panel rows. Look only near the middle seam.
cover=[(o,b) for o,b in visit(two_panels,Matrix.Identity(4)) if b[1][0]<.15 and b[1][1]>-.15]
contacts=clashes(parts0,brackets)
panel_hits=clashes(visit(portal,Matrix.Identity(4)),cover)
assert len(stems)==334 and all(stems)
assert not contacts and not panel_hits,(contacts,panel_hits)
xmin=min(p[0] for p in stems)
xmax=max(p[1] for p in stems)
ymax=max(p[2] for p in stems)
bands=max(b[0][1] for o,b in parts0 if 'common band' in o.name)
assert len(single.objects)==10 and len(pair.objects)==3
checks={
    'tab_root_to_tubes':xmin-.0865,
    'interpost_link_to_tubes':xmin-.069,
    'crosshead_to_tube_ends_in_plan':hy+.026-ymax,
    'rails_to_tubes':.555-xmax,
    'rails_to_bands':.555-bands,
    'between_module_envelopes':step-2*basis['bounds_xyz_m'][1][1],
    'panel_opening_per_side':.090-.105/2,
    'panel_opening_top_and_bottom':.115-.132/2,
    'between_lower_enclosures':row-5.2,
}
assert min(checks.values())>0,checks
report=dict(modules=len(single.objects),module_pitch_m=step,
    counts_per_generator={key:basis[key]*10 for key in ['sections','water_U','salt_tubes','air_tubes','post_count']},
    downward_inspection_plugs=10*len(source[12].objects),outer_rail_length_m=round(2*end-.006,3),
    row_pitch_m=row,frame_y_m=planes,tie_z_m=levels,diagonals_per_gap=2*len(pair.objects),
    clearances_mm={k:round(v*1000,2) for k,v in checks.items()},
    support_and_fitting_box_overlaps=sorted(contacts),panel_box_overlaps=panel_hits,
    scope='Static assembly. Checks use one repeated module, straight tube field and one transverse frame. No load or movement analysis.')
(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
win.scene=shots[0][0]
for sc in list(bpy.data.scenes):
    if sc not in [a for a,k in shots]:bpy.data.scenes.remove(sc)
bpy.data.orphans_purge(do_recursive=True)
for sc,key in shots:
    if quick:
        sc.render.resolution_percentage=32
        sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[-1][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(row/2,1,6.78);sp.region_3d.view_distance=21
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-ten-module.blend'),compress=True)
labels=['Ten modules','Post ties','Tab detail','Two generators','Braced frames','Aisle section','Panels','Six rows','Plug access','Joint cutaway']
captions=[
'One generator with ten five-section modules. The dark rails on both faces join at the gold plates. Each module retains its own pipe connections.',
'With the tubes hidden, the 50 central posts and three pairs of longitudinal rails are visible. Short gold links connect the posts within each module.',
'At the seam between modules 05 and 06 each post carries its own gold tab. The rail splice and teal stub meet outside the tube bundle.',
'Three frames connect two generators on 6.4 m centers at the seams after modules 02, 05 and 08.',
'Removing the tube bundles exposes the alternating diagonal braces and the three horizontal ties at each frame.',
'Section through the center frame. The lowest tie clears the wide lower enclosure. The two lower panel faces leave a 1.2 m aisle.',
'The struts pass through narrow fixed strips between the removable upper panels. The bolts sit outside the panel faces. End closures are omitted.',
'The same pattern across all five aisles gives 15 transverse frames and 30 diagonal braces. Only the support structure is shown.',
'Looking up from below the generator. All 40 turquoise inspection plugs face down. The deck, plenum and common headers are omitted.',
'The near modules are cut away to show how the center posts, side rails and detachable cross-frame fit beside the tubes.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Ten-module steam generator</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Ten-module steam generator</h1><div><a href="WISTR-ten-module.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Gold tabs and splices · Navy rails · Teal cross ties · Orange diagonal braces · Use the arrow keys to change views.</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===(location.hash||"#aisle")));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
