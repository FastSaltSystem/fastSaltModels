"""Open plenum framing option. See docs/sg-open-plenum.md."""
import sys, json

from pathlib import Path
from math import pi
import bpy
from mathutils import Vector


src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
out=src/('sg-open-plenum-quick' if quick else 'sg-open-plenum')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-modular-gallery/WISTR-modular-gallery.blend'),load_ui=False)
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


baseline=src/'sg-modular-gallery'
base=json.loads((baseline/'checks.json').read_text())
cx=base['bank_center_x_m']
z0=base['bank_datum_z_m']
rows=base['generator_centres_y_m']
deck=col('Annex | deck and access')
plenum=col('Annex | shared air plenum')
old=col('Inlets | twin slots with open dampers')
lower=col('Bank | below the bundle')
def find(g,n):return next(o for o in g.objects if o.name.startswith(n))
def near(a,b):assert abs(a-b)<.0001,(a,b)
def row(g,name,c,y):
    o=instance(g,name,c,(cx,y,z0))
    o.rotation_euler.z=pi/2
    return o

top=base['deck_z_m']-z0
ground=bounds(find(plenum,'Plenum floor'))[2][1]-z0
near(ground,-3.49)
near(top,-.79)
half=11.75
gapend=11.70
depth=.50
flange=.026
post_y=[-11.40,-7.08,-2.36,2.36,7.08,11.40]
# X is across a generator. Local Y runs from reactor end to turbine end.
ochre=mat('Central girder','d38a2b')
blue=mat('Outrigger girder','2c6596')
iron=mat('Post and cleat','41576c')
shoe=mat('Base and cap','788c97')
edge=mat('Inlet edge rail','597681')
teal=mat('Damper vane','22858b')
bolt=mat('Anchor','bbcbd2')
concrete=find(deck,'North edge').active_material
frame=group('Frame | three longitudinal I beams')
legs=group('Frame | plenum posts and shoes')
damper=group('Air | two open damper cassettes')
lip=group('Air | edge seals and end returns')
deck2=group('Access | retained aisles and pipe seats')
full=group('Frame | all six banks')
original=group('Previous | slotted deck')
sample=group('Section | three modules')
sills=col('07 | Base rails and risers')
plugs=col('12 | Four inspection plugs')
spec=[]
for seat,side,width,m in [('Feedwater sole',-1,.24,blue),('Central plinth',0,.362,ochre),('Steam sole',1,.24,blue)]:
    x,_,z=bounds(find(sills,seat))
    near(z[0],top)
    axis=round(sum(x)/2,5)
    halfwidth=width/2+.010
    left,right=axis-halfwidth,axis+halfwidth
    assert left<x[0]<x[1]<right
    spec.append((left,right))
    name=seat.split()[0]
    for level,Z in [('head',top-flange),('foot',top-depth)]:
        block(frame,name+' | '+level,left,right,-half,half,Z,Z+flange,m,.003)
    block(frame,name+' | web',axis-.008,axis+.008,-half,half,top-depth+flange,top-flange,m,.002)
    for i,y in enumerate(post_y):
        key=name+' %02d'%(i+1)
        for s in (-1,1):
            low,high=sorted((axis+s*.008,axis+s*(halfwidth-.016)))
            block(frame,key+' | bearing stiffener',low,high,y-.008,y+.008,top-depth+flange,top-flange,m,.002)
        cap=top-depth
        block(legs,key+' | cap',left,right,y-.17,y+.17,cap-.028,cap,shoe,.004)
        block(legs,key+' | post',axis-.105,axis+.105,y-.105,y+.105,ground+.034,cap-.028,iron,.009)
        block(legs,key+' | shoe',axis-.192,axis+.192,y-.205,y+.205,ground,ground+.034,shoe,.005)
        for a in (-1,1):
            for b in (-1,1):
                u,v=axis+.15*a,y+.158*b
                block(legs,key+' | anchor',u-.018,u+.018,v-.018,v+.018,ground+.034,ground+.056,bolt,.006)
slots=[(spec[0][1],spec[1][0]),(spec[1][1],spec[2][0])]
bladeY=sorted(sum(bounds(o)[1])/2 for o in old.objects if o.name.startswith('Open blade') and bounds(o)[0][0]>0)
assert len(bladeY)==50
for l,r in slots:
    for y in bladeY:
        block(damper,'Open blade',l+.010,r-.010,y-.008,y+.008,top-.36,top-.04,teal,.002)
    for x in (l,r-.010):
        block(damper,'Side channel',x,x+.010,-gapend,gapend,top-.39,top,edge,.002)
    for s in (-1,1):
        a,b=sorted([s*gapend,s*half])
        block(lip,'End trim',l,r,a,b,top-.12,top,edge,.003)
for a,b in [(-1.25,spec[0][0]),(spec[2][1],1.25)]:
    block(lip,'Outer seat closure',a,b,-half,half,top-.12,top,edge,.003)
for o in old.objects:
    if o.name.startswith('Skirt splice'):lip.objects.link(o)
assert len(lip.objects)==24
# Keep the aisles, end decks, stair, header supports and building interfaces.
for o in deck.objects:
    if 'new deck' not in o.name and not o.name.startswith('North edge'):deck2.objects.link(o)
limits=sorted(rows.values())
for a,b in zip([-20.75]+[y+1.25 for y in limits],[y-1.25 for y in limits]+[21.75]):
    block(deck2,'Retained deck strip',cx-half,cx+half,a,b,-7.4,-7,concrete,.004)
for g in (frame,legs,lip,damper):full.children.link(g)
# Short local cutaway of the first three modules. Retain the first two bearings.
short=group('Detail | three-module section')
for g in [frame,legs]:
    for o in g.objects:
        low,high=bounds(o)[1]
        if low>=-4.72:continue
        if high<=-4.72:
            short.objects.link(o)
        else:
            (l,r),_,(a,b)=bounds(o)
            block(short,'Section | '+o.name,l,r,low,-4.72,a,b,o.active_material,.002)

# Separate views for the supporting steel, the damper cassettes and the floor.
def copies(n,c,keys):
    g=group(n)
    for tag in keys:row(g,tag+' | '+n,c,rows[tag])
    return g
allframes=copies('Gallery | six open frames',full,rows)
allbases=copies('Gallery | lower pressure parts',lower,rows)
steel=group('Frame | posts and girders')
for c in (frame,legs):steel.children.link(c)
allsteel=copies('Gallery | all steelwork',steel,rows)
one=copies('Detail | one frame',steel,['C2'])
shutters=copies('Detail | one damper set',damper,['C2'])
closure=copies('Detail | one skirt',lip,['C2'])
basepart=copies('Detail | one bank',lower,['C2'])
pipe=col('C2 | steam and feedwater')
for g in (deck,col('C2 | floor dampers')):original.children.link(g)
basis=col('Module | below the bundle')
for j,y in enumerate([-10.62,-8.26,-5.90]):
    instance(sample,'Visible base '+str(j+1),basis,(0,y,0))
detail=copies('Detail | cut beams',short,['C2'])
sliceFloor=group('Detail | plenum floor section')
block(sliceFloor,'Lower slab',cx+4.72,cx+11.80,-17.7,-14.3,-9.9,-9.70,shoe,.012)
sectionDeck=group('Detail | retained side decks')
for sign in (-1,1):
    a,b=sorted([-16+sign*1.25,-16+sign*2.5])
    block(sectionDeck,'Side slab',cx-half,cx+half,a,b,-7.4,-7,concrete,.007)
visible=copies('Detail | three bases',sample,['C2'])
inlet=[col('SG air | Three supply fans'),col('SG air | South louvres')]
bottom=[col(tag+' | steam and feedwater') for tag in rows]
# Keep the full connected site with the alternative substituted for the original slab.
def replacement(prefix):
    sc=next(s for s in bpy.data.scenes if s.name.startswith(prefix+' |'))
    return [g for g in sc.collection.children if g!=deck and not g.name.endswith(' | floor dampers')]+[deck2,allframes]
whole=replacement('12')
open_install=replacement('02')
for o in legs.objects:
    if o.name.endswith(' | shoe'):near(bounds(o)[2][0]+z0,ground+z0)
for i,span in enumerate(spec):
    assert span[0]>-1.25 and span[1]<1.25
assert len(allframes.objects)==6 and all(o.instance_collection==full for o in allframes.objects)
assert len([o for o in legs.objects if o.name.endswith(' | post')])==18
assert len([o for o in frame.objects if o.name.endswith(' | web')])==3
assert len([o for o in damper.objects if o.name.startswith('Open blade')])==100
slots0=[(-.885,-.235),(.235,.885)]
margins={}
for o in plugs.objects:
    (l,r),(a,b),_=bounds(o)
    i=int(l>0)
    lo,hi=slots[i]
    clear=min(l-lo,hi-r)
    before=min(l-slots0[i][0],slots0[i][1]-r)
    blade=min(max(y-.008-b-q,q+a-y-.008) for y in bladeY for q in [ob.location.y for ob in lower.objects])
    assert clear>.010 and blade>0
    # Check the vertical projection down to the slab, including post caps and feet.
    axial=20
    for q in (module.location.y for module in lower.objects):
        for ob in legs.objects:
            (u,v),(j,k),_=bounds(ob)
            axial=min(axial,max(u-r,l-v,j-b-q,a+q-k))
    assert axial>0
    margins[o.name.split(' |')[0]]=dict(deck_mm=round(before*1000,1),flange_mm=round(clear*1000,1),
        channel_mm=round((clear-.010)*1000,1),post_hardware_mm=round(axial*1000,1),blade_mm=round(blade*1000,1))
areas=[round(2*gapend*sum(r-l for l,r in opt),3) for opt in [slots0,slots]]
data=dict(scope='Nominal fit only. Beam sizes and post stations are illustrative.',girders_per_bank=3,
    post_stations_m=post_y,post_count=len(rows)*len(post_y)*3,beam_depth_m=depth,
    clear_below_lower_flange_m=round(top-ground-depth,3),slot_widths_m=[round(r-l,4) for l,r in slots],
    gross_opening_per_bank_m2=areas,gross_change_percent=round((areas[1]/areas[0]-1)*100,1),
    nominal_plug_edges=margins)
(out/'checks.json').write_text(json.dumps(data,indent=2)+'\n')
print(data,flush=True)


point=(cx+8.24,-16,-7.74)
view('01 | Support under one generator','framing',[detail,visible,sliceFloor],point,(1,-1,.41),8.8,1520)
view('02 | Three lines of posts','bank',[one,basepart,pipe,sectionDeck],(cx,-16,-6.6),(.54,-1,.28),24.9,1130)
view('03 | Air inlet and beams','end',[one,visible,shutters,closure,sliceFloor,sectionDeck],(cx,-16,-7.83),(1,0,0),6.1,1500)
view('04 | Original deck','before',[original,basepart,pipe],(cx-1.18,-16,-7),(0,-.018,-1),4.65,1520)
view('05 | Replacement beams','after',[one,shutters,closure,basepart,pipe,sectionDeck],(cx-1.18,-16,-7),(0,-.018,-1),4.65,1520)
view('06 | Access with vanes removed','access',[one,closure,basepart,pipe,sectionDeck],(cx-1.18,-16,-7),(0,-.018,-1),4.65,1520)
view('07 | Six support frames','six',[allsteel,plenum]+inlet,(cx,-1.5,-8.25),(.93,-.6,.82),54,1510)
view('08 | Plenum cutaway','plenum',[allframes,deck2,allbases]+bottom+inlet,(cx,0,-7),(.97,-.46,-.52),57,1400)
view('09 | Inside the plenum','inside',[allframes,deck2,allbases,plenum]+inlet+bottom,(cx,0,-8),(1,-1,0),54,1320)
inside=shots[-1][0].camera
inside.data.type='PERSP'
inside.data.lens=19
inside.data.clip_start=.01
inside.location=Vector((cx+9.60,-19.4,-8.72))
inside.rotation_euler=(Vector((cx+4,-12.7,-7.68))-inside.location).to_track_quat('-Z','Y').to_euler()
view('10 | Installed gallery','installed',open_install,(-38,0,1),(-.82,-.62,.54),69,1480)
view('11 | Full installation','site',whole,(-44,1,2),(-.2,-1,.7),174)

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
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-open-plenum.blend'),compress=True)
labels=['Three modules','One bank','End section','Original deck','Beam option','Vanes removed','Six frames','Underside','Inside plenum','Gallery','Plant']
captions=[
'Three module bases on a gold center girder and two blue outrigger girders. The posts bear on the plenum floor. The aisle slabs, header piping, dampers and upper bundles are hidden.',
'Ten modules over six rows of posts. The outer deck strips retain the low steam and feedwater header seats. The upper bundles are hidden.',
'Looking along the beams. The two teal damper rows sit between the center and outrigger beams. The side deck strips separate the inlet from the aisles.',
'Original 650 mm slots, viewed from below. The outer steam inspection plug has 8 mm clearance to the concrete edge.',
'Same camera with the three girders. The nearest fixed damper channel is 74 mm from the outer steam plug and 58 mm from the outer feedwater plug.',
'The open damper assemblies are hidden to show the two rows of downward inspection ports. Tool and removal clearances still need checking.',
'The common plenum floor, eighteen longitudinal girders and three supply fans. The upper deck and pressure parts are hidden.',
'Looking up into the six pairs of inlets. The lower slab and plenum walls are hidden. The deck remains beneath the aisles and header seats.',
'Inside the plenum, looking across the rows toward the opposite wall. The illustrative 500 mm beams leave 2.20 m below the flanges between posts.',
'The generator elevations, gallery footprint and pipe connections are unchanged. The roof and exhaust stack are hidden.',
'The complete site retains all six modular generators, the enclosing gallery and the existing air routes.']

assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Open air plenum</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Open air plenum</h1><div><a href="WISTR-open-plenum.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Layout study · Gold center beams · Blue outrigger beams · Teal dampers · Use the arrow keys to change views.</p><nav>''']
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
