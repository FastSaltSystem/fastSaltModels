"""Transverse ties and end crosses. See docs/sg-transverse-plenum.md."""
import sys, json

from pathlib import Path
import bpy
from mathutils import Vector


src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
out=src/('sg-transverse-plenum-quick' if quick else 'sg-transverse-plenum')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-cross-braced-plenum/WISTR-cross-braced-plenum.blend'),load_ui=False)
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


data=json.loads((src/'sg-cross-braced-plenum/checks.json').read_text())
cx=col('Detail | one frame').objects[0].location.x
legs=col('Frame | plenum posts and shoes')
short=col('Detail | three-module section')
longitudinal=col('Frame | end bracing')
# Replace each sloping end member and its pads with a pair in offset planes.
old=[o for o in longitudinal.objects if ' transverse' in o.name]
assert len(old)==12
for o in old:bpy.data.objects.remove(o,do_unlink=True)
ties=group('Frame | top ties')
ends=group('Frame | transverse crosses')
for parent in ('Frame | all six banks','Frame | posts and girders'):
    for g in (ties,ends):col(parent).children.link(g)
green=mat('Horizontal ties','79ad43')
olive=mat('Tie bearing plates','497630')
orange=bpy.data.materials['End diagonals']
rust=bpy.data.materials['Brace end plates']
pad=.012
tie=.100
section=.080
offset=.050

def post(rail,i):
    return legs.objects[f'{rail} {i:02} | post']

def transverse(name,x1,x2,y,z1,z2):
    # End cuts lie in the vertical faces of the connection plates.
    h=.5*section*(1+((z2-z1)/(x2-x1))**2)**.5
    assert h<.116
    for x,sign,z in ((x1,-1,z1),(x2,1,z2)):
        a,b=sorted((x,x+sign*pad))
        block(ends,name+(' left' if sign<0 else ' right'),a,b,y-.046,y+.046,z-.118,z+.118,rust,.001)
    v=[(x,y+i*section/2,z+j*h) for x,z in ((x1,z1),(x2,z2))
       for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    f=[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
    o=geom(ends,name+' diagonal',v,f,orange)
    bevel=o.modifiers.new('Edge','BEVEL');bevel.width=.002;bevel.segments=2
    o['envelope_mm']=section*1000

for i,y in enumerate(data['post_stations_m'],1):
    center=post('Central',i)
    top=bounds(center)[2][1]
    z=top-.072
    for rail in ('Feedwater','Steam'):
        n=f'Row {i} {rail}'
        left,right=sorted((center,post(rail,i)),key=lambda o:bounds(o)[0][0])
        x1=bounds(left)[0][1]+pad
        x2=bounds(right)[0][0]-pad
        block(ties,n+' left',x1-pad,x1,y-.072,y+.072,z-.07,z+.07,olive,.001)
        block(ties,n+' right',x2,x2+pad,y-.072,y+.072,z-.07,z+.07,olive,.001)
        block(ties,n+' tie',x1,x2,y-tie/2,y+tie/2,z-tie/2,z+tie/2,green,.002)
        if i in (1,6):
            transverse(n+' rising',x1,x2,y-offset,-3.27,-1.61)
            transverse(n+' falling',x1,x2,y+offset,-1.61,-3.27)
for o in list(ties.objects)+list(ends.objects):
    if bounds(o)[1][1]<-4.72:short.objects.link(o)

def plug_gap(group):
    distances=[]
    for plug in col('12 | Four inspection plugs').objects:
        (l,r),(a,b),_=bounds(plug)
        for module in col('Bank | below the bundle').objects:
            y=module.location.y
            gaps=[]
            for o in group.objects:
                (u,v),(j,k),_=bounds(o)
                gaps.append(max(u-r,l-v,j-b-y,a+y-k))
            distances.append(min(gaps))
    assert len(distances)==40 and min(distances)>0
    return round(1000*min(distances),1)

ground=bounds(legs.objects['Central 01 | shoe'])[2][0]
data.pop('minimum_end_brace_plan_gap_mm')
data['outer_longitudinal_envelope_mm']=data.pop('end_brace_envelope_mm')
data.update(horizontal_ties_per_generator=12,total_horizontal_ties=72,
    horizontal_tie_mm=100,transverse_diagonal_mm=80,transverse_crossing_gap_mm=20,
    transverse_X_pairs_per_generator=4,total_transverse_diagonals=48,
    diagonals_per_generator=16,total_diagonals=96,
    clear_under_tie_m=round(z-tie/2-ground,3),clear_under_tie_pad_m=round(z-.07-ground,3),
    minimum_tie_plan_gap_mm=plug_gap(ties),minimum_transverse_plan_gap_mm=plug_gap(ends),
    minimum_outer_longitudinal_plan_gap_mm=plug_gap(longitudinal))
(out/'checks.json').write_text(json.dumps(data,indent=2)+'\n')


for sc in sorted(bpy.data.scenes,key=lambda sc:sc.name):
    shots.append((sc,Path(sc.render.filepath).stem))
# Isolate the first two stations so the new horizontal ties can be seen together.
pair=group('Detail | Two transverse frames')
for o in short.objects:
    if o.name in longitudinal.objects or o.name in col('Frame | center X braces').objects:continue
    pair.objects.link(o)
view('14 | End and interior rows','rows',[pair],(0,-8.27,-2.10),(.99,1,-.34),7.8,1320)
# Show the new members and post seats looking up from the plenum.
view('15 | Top ties below seats','seats',[pair],(0,-7.12,-1.33),(.41,1,-.54),3.73,1320)

win.scene=shots[2][0]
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
win.scene=shots[2][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(cx,-16,-7.83);sp.region_3d.view_distance=9
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-transverse-plenum.blend'),compress=True)
labels=['Three modules','One bank','End section','Center detail','Open inlets','Center span','Six frames','Underside','Inside plenum','Gallery','Plant','End bays','Steel sections','Two rows','Tie detail']
captions=[
'Three module bases on a gold center girder and two blue outrigger girders. Green ties link the three post heads. The lengthwise crosses remain teal. The aisle slabs, header piping and upper bundles are hidden.',
'Ten modules over six rows of posts. The outer deck strips retain the low steam and feedwater header seats. The upper bundles are hidden.',
'Two green ties and two orange X-braces connect the center post to both outer posts at each end. The manifold slots above the ties remain open.',
'Each teal diagonal runs from the base of one post to the underside of the girder near the next post. The members pass with a nominal 30 mm gap.',
'Looking up at the water and steam inspection plugs through the open slots. Both rows of blades and their channels have been removed.',
'Two braced end bays and three clear middle bays along the center girder. The outrigger lines are hidden.',
'The common plenum floor, eighteen longitudinal girders and three supply fans. The upper deck and pressure parts are hidden.',
'Looking up into the six pairs of inlets. The lower slab and plenum walls are hidden. The deck remains beneath the aisles and header seats.',
'Inside the plenum, looking across the rows toward the opposite wall. The ties span the interior rows with 2.05 m below the horizontal members and 2.03 m below their end plates.',
'The generator elevations, gallery footprint and pipe connections are unchanged. The roof and exhaust stack are hidden.',
'The complete site retains all six modular generators, the enclosing gallery and the existing air routes.',

'Both outer post lines have a diagonal in each end bay. Three middle bays stay open on both sides.',
'At the same scale, the 500 mm center beam has a 20 mm web and 26 mm flanges. The 210 mm square post has 16 mm walls and a 178 mm clear opening.',
'The near row has top ties only. The far end row also has a full X on each side. Lengthwise diagonals are hidden to show the difference.',
'Looking up at the center post and outer posts. Each horizontal tie sits just below the post caps. The end plates are illustrative.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Transverse ties and end crosses</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Transverse ties and end crosses</h1><div><a href="../sg-cross-braced-plenum/index.html">Previous layout</a> &nbsp; <a href="WISTR-transverse-plenum.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Layout study · Green top ties · Orange end braces · Teal lengthwise crosses · Use the arrow keys to change views.</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===(location.hash||"#end")));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
