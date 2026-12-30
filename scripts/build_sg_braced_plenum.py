"""Braced plenum framing option. See docs/sg-braced-plenum.md."""
import sys, json

from pathlib import Path
import bpy
from mathutils import Vector


src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
out=src/('sg-braced-plenum-quick' if quick else 'sg-braced-plenum')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-open-plenum/WISTR-open-plenum.blend'),load_ui=False)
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
braces=group('Frame | end bracing')
for parent in ('Frame | all six banks','Frame | posts and girders'):
    col(parent).children.link(braces)
data=json.loads((src/'sg-open-plenum/checks.json').read_text())
cx=col('Detail | one frame').objects[0].location.x
stations=data['post_stations_m']
orange=mat('End diagonals','e55b2a')
clay=mat('Brace end plates','a9411e')
cut=mat('Cut steel','92adc2')
web=.020
wall=.016
size=.100
pad=.012

# The section view has its own shortened web. Both sets share the stiffeners.
changed=0
for o in set(frame.objects)|set(short.objects):
    if o.name in ('Central | web','Section | Central | web') or (
            o.name.startswith('Central ') and 'bearing stiffener' in o.name):
        for v in o.data.vertices:
            if abs(abs(v.co.x)-.008)<1e-5:
                v.co.x=web/2 if v.co.x>0 else -web/2
                changed+=1
        o.data.update()
assert changed==64,changed

def hollow_post(o):
    (l,r),(a,b),(lo,hi)=bounds(o)
    pts=[]
    faces=[]
    for z in (lo,hi):
        for t in (0,wall):
            pts.extend([(l+t,a+t,z),(r-t,a+t,z),(r-t,b-t,z),(l+t,b-t,z)])
    for i in range(4):
        j=(i+1)%4
        faces.extend([(i,j,j+8,i+8),(j+4,i+4,i+12,j+12),
                      (j,i,i+4,j+4),(i+8,j+8,j+12,i+12)])
    mesh=bpy.data.meshes.new(o.name+' | SHS 210 x 16')
    mesh.from_pydata(pts,[],faces)
    mesh.materials.append(o.active_material)
    mesh.materials.append(cut)
    for f in mesh.polygons:
        if f.index%4>=2:f.material_index=1
    o.data=mesh
    o.modifiers[0].width=.002
    o['wall_mm']=wall*1000

posts=[o for o in legs.objects if o.name.endswith(' | post')]
assert len(posts)==18
for o in posts:hollow_post(o)
def center(o):
    return Vector([sum(v)/2 for v in bounds(o)])
def brace(name,p,q):
    # Square envelope with plumb cuts against two flat pads on the post faces.
    u=Vector((q.x-p.x,q.y-p.y,0)).normalized()
    side=Vector((-u.y,u.x,0))
    ends=[]
    for s,post,z in [(1,p,-3.27),(-1,q,-1.505)]:
        c=Vector((post.x,post.y,z))+s*u*(.105+pad/2)
        d=Vector((abs(u.x)*pad/2+abs(side.x)*.08,abs(u.y)*pad/2+abs(side.y)*.08,.148))
        block(braces,name+' | pad',c.x-d.x,c.x+d.x,c.y-d.y,c.y+d.y,c.z-d.z,c.z+d.z,clay,.002)
        ends.append(c+s*u*pad/2)
    run=ends[1]-ends[0]
    dz=.5*size*run.length/run.dot(u)
    assert dz<.148
    v=[c+i*side*size/2+Vector((0,0,j*dz)) for c in ends
        for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
    o=geom(braces,name+' | diagonal',v,f,orange)
    mod=o.modifiers.new('Edge','BEVEL');mod.width=.003;mod.segments=2
    o['envelope_mm']=size*1000

for end,idx,next_idx in [('A',1,2),('B',6,5)]:
    def axis(rail,k):return center(legs.objects[f'{rail} {k:02} | post'])
    for rail in ['Steam','Feedwater']:
        outer=axis(rail,idx)
        brace(end+' '+rail+' transverse',outer,axis('Central',idx))
        brace(end+' '+rail+' longitudinal',axis(rail,next_idx),outer)
for o in braces.objects:
    if bounds(o)[1][1]<-4.72:short.objects.link(o)
assert len(braces.objects)==24

# Conservative plan clearance to each vertical plug projection, including pads.
clear=[]
for plug in col('12 | Four inspection plugs').objects:
    (l,r),(a,b),_=bounds(plug)
    for module in col('Bank | below the bundle').objects:
        y=module.location.y
        distances=[]
        for o in braces.objects:
            (u,v),(j,k),(lo,hi)=bounds(o)
            assert lo>-3.434 and hi<-1.318
            distances.append(max(u-r,l-v,j-b-y,a+y-k))
        clear.append(min(distances))
assert len(clear)==40 and min(clear)>0
data.update(center_web_mm=web*1000,post_wall_mm=wall*1000,post_outside_mm=210,
    brace_envelope_mm=size*1000,brace_pad_mm=pad*1000,diagonals_per_generator=8,
    total_diagonals=48,plug_projections_checked_per_generator=len(clear),
    minimum_brace_plan_gap_mm=round(1000*min(clear),1),
    scope='Nominal geometry only. Brace sections and joints are illustrative. No load or tooling verification.')
(out/'checks.json').write_text(json.dumps(data,indent=2)+'\n')
print(data,flush=True)


for sc in sorted(bpy.data.scenes,key=lambda sc:sc.name):
    shots.append((sc,Path(sc.render.filepath).stem))
view('12 | Longitudinal bracing','steel',[col('Detail | one frame')],
     (cx,-16,-8.35),(.24,-1,.36),25.6,620)
detail=group('Detail | girder and post profiles')
for part in ['foot','web','head']:
    ob=frame.objects['Central | '+part]
    (l,r),_,(a,b)=bounds(ob)
    block(detail,'Web sample | '+part,l-.14,r-.14,-.14,.14,a+1.29,b+1.29,ob.active_material,.001)
ob=legs.objects['Central 01 | post']
sample=clone(detail,ob,name='Post sample | open end')
sample.scale.z=.36/(bounds(ob)[2][1]-bounds(ob)[2][0])
sample.location=(.26-center(ob).x,-center(ob).y,-bounds(ob)[2][0]*sample.scale.z)
view('13 | Center web and post wall','profiles',[detail],(.01,0,.24),(.35,-1,.67),1.12,1500)

# Offset the two long diagonals in projection for the opening cutaway.
cam=shots[0][0].camera
eye=Vector((.90,-1,.27)).normalized()
cam.location=Vector((cx+8.24,-16,-7.74))+eye*130
cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
cam.data.ortho_scale=8.95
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
win.scene=shots[0][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(cx+8.24,-16,-7.74);sp.region_3d.view_distance=9
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-braced-plenum.blend'),compress=True)
labels=['Three modules','One bank','End section','Original deck','Beam option','Vanes removed','Six frames','Underside','Inside plenum','Gallery','Plant','End bays','Steel sections']
captions=[
'Three module bases on a gold center girder and two blue outrigger girders. Orange diagonals connect the end posts in both directions. The aisle slabs, header piping, dampers and upper bundles are hidden.',
'Ten modules over six rows of posts. The outer deck strips retain the low steam and feedwater header seats. The upper bundles are hidden.',
'Looking along the beams. The two teal damper rows sit between the center and outrigger beams. The side deck strips separate the inlet from the aisles.',
'Original 650 mm slots, viewed from below. The outer steam inspection plug has 8 mm clearance to the concrete edge.',
'Same camera with the three girders. The nearest fixed damper channel is 74 mm from the outer steam plug and 58 mm from the outer feedwater plug.',
'The open damper assemblies are hidden to show the two rows of downward inspection ports. Tool and removal clearances still need checking.',
'The common plenum floor, eighteen longitudinal girders and three supply fans. The upper deck and pressure parts are hidden.',
'Looking up into the six pairs of inlets. The lower slab and plenum walls are hidden. The deck remains beneath the aisles and header seats.',
'Inside the plenum, looking across the rows toward the opposite wall. The illustrative 500 mm beams leave 2.20 m below the flanges between posts.',
'The generator elevations, gallery footprint and pipe connections are unchanged. The roof and exhaust stack are hidden.',
'The complete site retains all six modular generators, the enclosing gallery and the existing air routes.',

'Both outer post lines have a diagonal in each end bay. Three middle bays stay open on both sides.',
'At the same scale, the 500 mm center beam has a 20 mm web and 26 mm flanges. The 210 mm square post has 16 mm walls and a 178 mm clear opening.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Braced plenum supports</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Braced plenum supports</h1><div><a href="../sg-open-plenum/index.html">Unbraced study</a> &nbsp; <a href="WISTR-braced-plenum.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Layout study · Gold center beams · Blue outrigger beams · Orange braces · Teal dampers · Use the arrow keys to change views.</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===(location.hash||"#framing")));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
