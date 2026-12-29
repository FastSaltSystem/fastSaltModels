"""Add transverse outriggers and tube-sheet bearings to the square-exhaust study."""
import bpy, json, sys, math
from pathlib import Path
from math import pi,cos,sin
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
src=root/'outputs'
out=src/'sg-braced-base'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-square-exhaust/WISTR-square-exhaust.blend'),load_ui=False)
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

P=.4428
post=.0965
low,high=-.595,-.525
width=.048
frame=group('Support | braced transverse frame')
beam=mat('Outrigger steel','177284')
web=mat('Profiled gusset','DB6B32')
seat=mat('Tube sheet bearing','F8B836')
fix=mat('Foot hardware','455668')
posts=col('Repeat | support and straps')
envelope=col('Longitudinal | repeating envelopes')
connections=col('Repeat | lower and upper connections')
floor=col('Cut | floor and seats')
webs=col('Cut | spaced webs behind section')
# One section. Local X is transverse, local Y runs along the bank.
for side,s,d,r in [('Feed',-1,.2144,.1969),('Steam',1,.2846,.2262)]:
    rail=.815+r+.05
    end=rail-.024
    def part(n,x,X,z,Z,m,w=width,b=.001):
        return slab(frame,side+' | '+n,s,x,X,-w/2,w/2,z,Z,m,b)
    part('Outrigger',post,end,low,high,beam)
    part('Foot on side plate',rail-.113,end,-.605,low,beam,.095)
    # The two scallops clear the shells. The outer corner steps under the side seat.
    radius=r+.006
    poly=[(post,high),(post,-d)]
    for cx,stop in [(.335,0),(.815,math.asin(.146/radius))]:
        for i in range(65):
            t=pi-(pi-stop)*i/64
            poly.append((cx+radius*cos(t),-d-radius*sin(t)))
    poly.extend([(end,-d-.146),(end,high)])
    endplate(frame,side+' | Contoured gusset',s,poly[::-1],-.008,.016,web)
    # The individual sheet edges bear on the cap of the narrow upstand.
    part('Post pad',post,.335-radius,-d,-d+.012,beam,.078,.0004)
    part('Post edge lug',post,.335-r,-d+.012,-d+.044,seat,.078,.0006)
    part('Bearing cap',.335+radius,.815-radius,-d,-d+.025,beam,.078)
    part('Inner edge lug',.335+r,.574,-d+.025,-d+.057,seat,.075)
    part('Outer edge lug',.576,.815-r,-d+.025,-d+.057,seat,.075)
    part('Side rail lug',.815+r,.815+r+.065,-d+.09,-d+.119,seat,.078)
    for n,N,R,z,Z in [('Washer',32,.026,-.605,-.600),('Nut',6,.020,-.600,-.577),('Stud',24,.011,-.577,-.568)]:
        v=[(s*(rail+.072)+R*cos(2*pi*i/N),R*sin(2*pi*i/N),h) for h in (z,Z) for i in range(N)]
        f=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
        geom(frame,side+' | Side anchor '+n,v,f,fix)

# Check actual shell surfaces, and the existing projecting post hardware.
shells=[o for o in connections.objects if 'chamber' in o.name and bounds(o)[2][1]<0]
hardware=[o for o in posts.objects if o.name.startswith(('Perimeter fillet','Anchor','Hex nut','Washer'))]
assert len(shells)==4 and len(hardware)==13
hits=[(a.name,b.name) for a in frame.objects for b in shells+hardware
      if overlap(bounds(a),bounds(b)) and tree(a).overlap(tree(b))]
assert not hits,hits
for g in [posts,envelope]:
    instance(g,'Base | transverse support',frame,(0,0,0))
for sc in bpy.data.scenes:
    if sc.name[0].isdigit():sc.name='Gallery '+sc.name

# Four bays for the inspection views. Crop only the display copies of the posts.
short=group('Base | post section')
for o in hardware:short.objects.link(o)
box=next(o for o in posts.objects if o.name.startswith('Box 01'))
cut=clipped(short,box,-.61,.25,True)
cut.data.materials.append(box.data.materials[0])
heads=group('Base | four tube sheets and shells')
for o in connections.objects:
    if bounds(o)[2][1]<.0001:heads.objects.link(o)
assert len(heads.objects)==8
base=group('Base | four exposed frames')
load=group('Base | seated sheets')
deck=group('Base | air slots')
for o in col('Lower | cut supply chamber').objects:
    if o.name.startswith(('Deck','Center beam','Open blade','Damper rail')):deck.objects.link(o)
# Flat caps for the sliced rails only. The inherited longitudinal cut leaves them open.
edges=group('Base | section faces')
for o in floor.objects:
    if 'side seat' in o.name or 'sole plate' in o.name:
        (x,X),_,(z,Z)=bounds(o)
        block(edges,'Cut face',x+.0003,X-.0003,-.0006,0,z+.0003,Z-.0003,fix,0)
for j in range(4):
    point=(0,(j+.5)*P,0)
    instance(base,'Cut post',short,point)
    instance(base,'Cut support',frame,point)
    instance(load,'Cut lower head',heads,point)
bare=[base,floor,webs,edges]
built=bare+[load]
view('01   Transverse section | tube sheet seats','section',built,(.015,.3,-.265),(0,-1,.015),2.74,1040,2240)
view('02   Outriggers | sheets removed','frame',bare,(0,.87,-.28),(.58,-1,.63),3.64,1450,2048)
view('03   Assembled | from below','underside',built,(0,.87,-.36),(.48,-1,-.45),3.46,1300)
view('04   Steam side | edge lugs','bearing',built,(.575,.18,-.287),(.008,-1,-.025),.365,1300)
view('05   Deck | inlet slots','inlets',bare+[deck],(.01,.89,-.41),(.16,-.5,1),3.22,1550)
checks=dict(pitch_m=P,frame_width_m=width,clear_between_beams_m=round(P-width,5),frames_per_unit=50,
    steam_shell_to_beam_m=round(min(bounds(o)[2][0] for o in shells)-high,5),
    intersections_with_shells_and_post_hardware=hits,views=[key for _,key in shots])
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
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
        sp.region_3d.view_location=(0,.45,-.28);sp.region_3d.view_distance=3
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-braced-base.blend'),compress=True)
labels=['Cross section','Bare frame','Underside','Bearing detail','Air inlets']
captions=[
'Feedwater is on the left and steam on the right. The outrigger on each side connects the center post to the side plate. The gussets follow the shapes of the two manifolds.',
'Four successive frames with the tube sheets and manifolds hidden. Each beam lands on a side plate beside the existing support web.',
'Looking up at the installed supports. The beams run across the bank below the manifolds. The deck is hidden.',
'Two gold lugs on adjacent steam tube sheets share a support between the shells. The gap between the lugs is shown for clarity. Attachment and thermal movement remain open.',
'Looking down through the frame with the tubes and manifolds hidden. The beams span the two inlet slots above the open damper blades. Air resistance has not been recalculated.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Steam generator base</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Steam generator base</h1><div><a href="WISTR-braced-base.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Teal outriggers &nbsp; · &nbsp; Copper-colored gussets &nbsp; · &nbsp; Gold tube-sheet supports &nbsp; · &nbsp; Concept geometry</p><nav>''']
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
