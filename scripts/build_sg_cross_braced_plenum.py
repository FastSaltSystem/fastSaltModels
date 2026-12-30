"""Center girder cross-bracing and open inlet slots. See docs/sg-cross-braced-plenum.md."""
import sys, json

from pathlib import Path
import bpy
from mathutils import Vector


src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
out=src/('sg-cross-braced-plenum-quick' if quick else 'sg-cross-braced-plenum')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-braced-plenum/WISTR-braced-plenum.blend'),load_ui=False)
win=bpy.context.window
def col(name):
    return bpy.data.collections[name]
def group(n):
    return bpy.data.collections.new(n)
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
shots=[]
def view(title,key,groups,point,eye,width,h=1360,w=2080):
    sc=bpy.data.scenes.new(title)
    win.scene=sc;sc.name=title
    for g in groups:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    sc.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*130
    if eye.z!=1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.clip_end=800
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


frame=col('Frame | three longitudinal I beams')
legs=col('Frame | plenum posts and shoes')
short=col('Detail | three-module section')
cx=col('Detail | one frame').objects[0].location.x
data=json.loads((src/'sg-braced-plenum/checks.json').read_text())
# Remove the two under-manifold assemblies only. The external intakes stay.
full=col('Frame | all six banks')
cassette=col('Air | two open damper cassettes')
assert len([o for o in cassette.objects if o.name.startswith('Open blade')])==100
full.children.unlink(cassette)
for sc in list(bpy.data.scenes):
    if sc.name.startswith(('04 |','06 |')):
        bpy.data.scenes.remove(sc)
    elif 'Detail | one damper set' in sc.collection.children:
        sc.collection.children.unlink(col('Detail | one damper set'))
# The previous deck and cassette comparison views live in the earlier file.
bpy.data.orphans_purge(do_recursive=True)
cross=group('Frame | center X braces')
for parent in (full,col('Frame | posts and girders')):
    parent.children.link(cross)
teal=mat('Center cross braces','149d93')
joint=mat('Center brace pads','176369')
section=.080
offset=.055
pad=.012
foot=bounds(frame.objects['Central | foot'])[2][0]
z_heel=-3.245
def add_diagonal(name,start,end):
    # Cut vertically against the post plate and horizontally against the girder plate.
    # Separate planes allow the X members to pass without a mesh intersection.
    s=1 if end>start else -1
    x=s*offset
    y=start+s*.105
    y0=y+s*pad
    y1=end-s*.36
    z1=foot-pad
    block(cross,name+' post pad',x-.047,x+.047,min(y,y0),max(y,y0),
          z_heel-.115,z_heel+.115,joint,.001)
    block(cross,name+' girder pad',x-.075,x+.075,y1-.15,y1+.15,z1,foot,joint,.001)
    dy,dz=y1-y0,z1-z_heel
    d=section*.5*(dy**2+dz**2)**.5
    # Profile is counterclockwise in YZ when viewed from +X.
    profile=[(y0,z_heel-d/abs(dy)),(y1+s*d/dz,z1),
             (y1-s*d/dz,z1),(y0,z_heel+d/abs(dy))]
    if s<0:profile.reverse()
    vertices=[(xx,yy,zz) for xx in (x-section/2,x+section/2) for yy,zz in profile]
    faces=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
    o=geom(cross,name+' diagonal',vertices,faces,teal)
    bevel=o.modifiers.new('Edges','BEVEL');bevel.width=.002;bevel.segments=2
    o['envelope_mm']=section*1000
stations=data['post_stations_m']
for tag,i in [('A',0),('B',4)]:
    a,b=stations[i:i+2]
    add_diagonal(tag+' | center forward',a,b)
    add_diagonal(tag+' | center reverse',b,a)
for o in cross.objects:
    if bounds(o)[1][1]<-4.72:short.objects.link(o)
assert len(cross.objects)==12

# Keep removed blades and channels out of the clearance report.
for edge in data['nominal_plug_edges'].values():
    for key in ('channel_mm','blade_mm'):edge.pop(key)
clear=[]
for plug in col('12 | Four inspection plugs').objects:
    (l,r),(a,b),_=bounds(plug)
    for module in col('Bank | below the bundle').objects:
        y=module.location.y
        distances=[]
        for o in cross.objects:
            (u,v),(j,k),_=bounds(o)
            distances.append(max(u-r,l-v,j-b-y,a+y-k))
        clear.append(min(distances))
assert len(clear)==40 and min(clear)>0
data['minimum_end_brace_plan_gap_mm']=data.pop('minimum_brace_plan_gap_mm')
data['end_brace_envelope_mm']=data.pop('brace_envelope_mm')
data.update(center_diagonal_envelope_mm=section*1000,center_pairs_per_generator=2,
    center_crossing_gap_mm=round((2*offset-section)*1000),total_center_diagonals=24,
    diagonals_per_generator=12,total_diagonals=72,under_manifold_louver_rows=0,
    minimum_center_brace_plan_gap_mm=round(1000*min(clear),1),
    scope='Illustrative geometry. Access paths, loads, joints and air control require separate review.')
(out/'checks.json').write_text(json.dumps(data,indent=2)+'\n')


for sc in sorted(bpy.data.scenes,key=lambda sc:sc.name):
    shots.append((sc,Path(sc.render.filepath).stem))
# Pull away the outrigger lines for a direct look at the center connections.
cut=group('Detail | center line only')
for o in short.objects:
    if 'Central' in o.name or o.name in cross.objects:cut.objects.link(o)
view('04 | Center girder detail','center',[cut],(0,-8.57,-2.10),(.99,-.30,.25),7.92,1180)
center=group('Detail | full center girder')
for obj in list(frame.objects)+list(legs.objects):
    if obj.name.startswith('Central'):center.objects.link(obj)
center.children.link(cross)
view('06 | Both center crosses','long',[center],(0,0,-2.1),(1,-.12,.28),25.6,590)
shots.sort(key=lambda item:item[0].name)
shots[4][0].name='05 | Open manifold inlets'

win.scene=shots[3][0]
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
win.scene=shots[3][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,-8.57,-2.10);sp.region_3d.view_distance=9
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-cross-braced-plenum.blend'),compress=True)
labels=['Three modules','One bank','End section','Center detail','Open inlets','Center span','Six frames','Underside','Inside plenum','Gallery','Plant','End bays','Steel sections']
captions=[
'Three module bases on a gold center girder and two blue outrigger girders. The new teal diagonals cross beneath the center girder. The aisle slabs, header piping and upper bundles are hidden.',
'Ten modules over six rows of posts. The outer deck strips retain the low steam and feedwater header seats. The upper bundles are hidden.',
'Looking along the beams. The manifold slots are open between the center and outrigger beams. The side deck strips separate the inlet from the aisles.',
'Each teal diagonal runs from the base of one post to the underside of the girder near the next post. The members pass with a nominal 30 mm gap.',
'Looking up at the water and steam inspection plugs through the open slots. Both rows of blades and their channels have been removed.',
'Two braced end bays and three clear middle bays along the center girder. The outrigger lines are hidden.',
'The common plenum floor, eighteen longitudinal girders and three supply fans. The upper deck and pressure parts are hidden.',
'Looking up into the six pairs of inlets. The lower slab and plenum walls are hidden. The deck remains beneath the aisles and header seats.',
'Inside the plenum, looking across the rows toward the opposite wall. The illustrative 500 mm beams leave 2.20 m below the flanges in the middle bays.',
'The generator elevations, gallery footprint and pipe connections are unchanged. The roof and exhaust stack are hidden.',
'The complete site retains all six modular generators, the enclosing gallery and the existing air routes.',

'Both outer post lines have a diagonal in each end bay. Three middle bays stay open on both sides.',
'At the same scale, the 500 mm center beam has a 20 mm web and 26 mm flanges. The 210 mm square post has 16 mm walls and a 178 mm clear opening.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Center bracing and open inlets</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Center bracing and open inlets</h1><div><a href="../sg-braced-plenum/index.html">Previous layout</a> &nbsp; <a href="WISTR-cross-braced-plenum.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Layout study · Gold center beams · Blue outrigger beams · Orange end braces · Teal center crosses · Use the arrow keys to change views.</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===(location.hash||"#center")));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
