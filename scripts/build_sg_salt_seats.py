"""Extend the braced gallery study to the salt chambers and stepped headers."""
import bpy, json, sys, math
from pathlib import Path
from math import pi,cos,sin
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
src=root/'outputs'
out=src/'sg-salt-seats'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-braced-base/WISTR-braced-base.blend'),load_ui=False)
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
E=25*P
side=group('Salt | rail brackets')
crown=group('Salt | crown frames')
fixed=group('Salt | continuous ledgers')
saddles=group('Salt | header pedestals')
beam=mat('Salt frame teal','167487')
bronze=mat('Salt bearing','F5B632')
rib=mat('Salt haunch','D46732')
steel=mat('Saddle pillar','37617A')
conn=col('Repeat | lower and upper connections')
detail=col('Repeat | support and straps')
env=col('Longitudinal | repeating envelopes')
array=col('Longitudinal | full tube array')
headers=col('Lower | split headers')
detailed=col('Repeat | 126 water U + 144 salt + 64 air')
for sc in bpy.data.scenes:
    if sc.name[0].isdigit():sc.name='Base '+sc.name

# The envelope study rounded the lower salt sheet elevation to 59 mm.
# Match the drilled part and retain the height of its upper edge.
bottom=min(bounds(o)[2][0] for o in conn.objects if '72 holes' in o.name)
units=[g for g in bpy.data.collections if g.name.startswith('Unit ') and 'full assembly' in g.name]
assert len(units)==6
for g in units:
    z0=next(o.matrix_basis.translation.z for o in g.objects if o.instance_collection==env)
    for o in g.objects:
        if 'Outer sheet' in o.name:
            o.data=o.data.copy()
            T=o.matrix_basis.copy()
            for v in o.data.vertices:
                p=T@v.co
                if p.z-z0<.06:
                    p.z=z0+bottom
                    v.co=T.inverted()@p
            o.data.update()
# Replace the narrow top strip of the skirt with a continuous bearing rail.
# The inclined panel terminates flush on the outside of the new rail.
for name,L,H in [('Lower | under-sheet air chamber',-E,E),('Lower | cut supply chamber',0,4*P)]:
    g=col(name)
    for o in list(g.objects):
        if not o.name.startswith('Air chamber side'):continue
        (x,X),_,(z,Z)=bounds(o)
        if z<-.08:continue
        s=1 if X>0 else -1
        if z<-.04:
            m=o.active_material
            endplate(g,'Salt skirt return',s,[(1.13,-.03735),(1.245,-.077),(1.24793,-.06849),(1.13,-.02783)],L,H-L,m)
        g.objects.unlink(o)
for s,tag,rail,level in [(-1,'Cold',1.0619,-.1244),(1,'Hot',1.0912,-.1946)]:
    def add(g,n,x,X,y,Y,z,Z,m,b=.0008):
        return slab(g,tag+' | '+n,s,x,X,y,Y,z,Z,m,b)
    add(fixed,'Salt sill',1.10,1.13,-E,E,-.060,.041,beam,0)
    add(fixed,'Sheet bearing',1.10,1.13,-E,E,.041,bottom,bronze,0)
    # A flared bracket clears both the existing outer lug and the air slots.
    x=rail+.018
    add(side,'Rail shoe',x,rail+.040,-.053,.053,level,level+.014,beam)
    profile=[(x,level+.014),(rail+.040,level+.014),(1.13,-.075),(1.10,-.075)]
    endplate(side,tag+' | Cheek',s,profile,-.012,.024,rib)
    add(side,'Sill cap',1.10,1.13,-.050,.050,-.075,-.060,beam)
    # One saddle station ahead of each drop. All are on constant-radius runs.
    for j in range(10):
        y=(5*j-23.5)*P
        R=[.525,.475,.425,.350,.250][j//2]
        z=2.11-R
        mark='S%02d '%(j+1)
        def pad(n,l,h,a,b,w,m):
            add(saddles,mark+n,l,h,y-w/2,y+w/2,a,b,m)
        pad('Tie',1.13,1.66,-.015,.039,.070,beam)
        pad('Deck foot',1.455,1.745,-.650,-.617,.24,steel)
        pad('Lower leg',1.54,1.66,-.617,-.015,.112,beam)
        pad('Upright',1.54,1.66,.039,z-.095,.112,beam)
        pad('Cap',1.43,1.77,z-.095,z-.067,.167,steel)
        for k in (-1,1):
            endplate(saddles,tag+' | '+mark+'Knee',s,[(1.60+k*.06,z-.27),(1.60+k*.158,z-.095),(1.60+k*.06,z-.095)],y-.01,.02,rib)
        # Follow the faceted header underside within +/- 22.5 degrees.
        rim=[(1.6+R*sin(k*pi/32),2.11-R*cos(k*pi/32)) for k in range(-4,5)]
        endplate(saddles,tag+' | '+mark+'Saddle',s,[(1.45,z-.067),(1.75,z-.067),*rim[::-1]],y-.073,.146,bronze)

# Two thin risers at opposite longitudinal edges of each box post flank the U-bends.
block(crown,'Post cap extension',-.086,.086,-.220,.220,12.297,12.339,beam,.001)
for s in (-1,1):
    def interval(a,b):return sorted([s*a,s*b])
    block(crown,'Blade',-.069,.069,*interval(.211,.219),12.339,13.455,beam,.0006)
    block(crown,'Crossarm',-.452,.452,*interval(.193,.219),13.455,13.528,beam,.001)
    for k in (-1,1):
        endplate(crown,'Crown gusset',k,[(.069,13.235),(.334,13.455),(.069,13.455)],interval(.198,.215)[0],.017,rib)
        slab(crown,'Top seat',k,.096,.446,*interval(.193,.219),13.528,13.55,bronze,.0006)

# Avoid touching the side lugs and the U-turns. Check the repeating tube envelopes
# from actual vertices rather than relying on the simplified gallery solids.
import numpy as np
def vertices(o):
    raw=np.empty(3*len(o.data.vertices),dtype=np.float32)
    o.data.vertices.foreach_get('co',raw)
    t=np.array(o.matrix_basis)
    return raw.reshape(-1,3)@t[:3,:3].T+t[:3,3]
turn_y=upper_y=lower_x=0.
for o in detailed.objects:
    a=np.abs(vertices(o))
    turns=a[a[:,2]>12.339]
    if len(turns):turn_y=max(turn_y,float(turns[:,1].max()))
    near=a[a[:,2]>13.19]
    if len(near):upper_y=max(upper_y,float(near[:,1].max()))
    feet=a[a[:,2]<bottom-.00001]
    if len(feet):lower_x=max(lower_x,float(feet[:,0].max()))
assert turn_y<.211 and upper_y<.193 and lower_x<1.10,(turn_y,upper_y,lower_x)
# Only check material crossings. Face contacts at bearings are intentional.
def intersects(a,b):
    return all(min(x,X)-max(y,Y)>.00002 for (y,x),(Y,X) in zip(bounds(a),bounds(b))) and bool(tree(a).overlap(tree(b)))
hits=[(a.name,b.name) for a in saddles.objects for b in col('Lower | distributed connections').objects if intersects(a,b)]
hits+=[(a.name,b.name) for a in side.objects for b in col('Support | braced transverse frame').objects if intersects(a,b)]
hits+=[(a.name,b.name) for a in fixed.objects for b in col('Lower | under-sheet air chamber').objects if intersects(a,b)]
assert not hits,hits
for g in (detail,env):
    instance(g,'Salt | bracket pair',side,(0,0,0))
    instance(g,'Salt | crown',crown,(0,0,0))
for g in (fixed,saddles):
    instance(array,'Salt | '+g.name,g,(0,0,0))
    for unit in units:
        t=next(o.matrix_basis.copy() for o in unit.objects if o.instance_collection==env)
        t.translation=sum((o.matrix_basis.translation for o in unit.objects if o.instance_collection==env),Vector())/50
        instance(unit,unit.name[:2]+' / '+g.name,g,(0,0,0)).matrix_world=t

def slice_copy(g,o,a,b,vertical=False):
    item=clipped(g,o,a,b,vertical)
    if o.active_material:item.data.materials.append(o.active_material)
    return item
sills=group('Salt | four sill bays')
for o in fixed.objects:
    (x,X),_,(z,Z)=bounds(o)
    block(sills,'Section | '+o.name,x,X,0,4*P,z,Z,o.active_material,0)
col('Cut | tube array').children.link(sills)
col('Base | four exposed frames').children.link(sills)
for j in range(4):instance(col('Base | four exposed frames'),'Lower salt bracket',side,(0,(j+.5)*P,0))
for o in conn.objects:
    if '72 holes' in o.name:col('Base | four tube sheets and shells').objects.link(o)
low=group('Salt | side shells')
top=group('Salt | upper shells')
pipes=group('Salt | stepped header detail')
for o in col('Cut | chambers').objects:
    if o.name.startswith('Split | chamber'):
        # Show the actual metal at the open section face of each curved shell.
        low.objects.link(o)
        k=1 if bounds(o)[0][0]>0 else -1
        arc=[(1.13+r*sin(i*pi/48),.24695+r*cos(i*pi/48))
             for r,seq in [(.189,range(49)),(.179,range(48,-1,-1))] for i in seq]
        endplate(low,'Salt shell section',k,arc[::-1],-.0004,.0004,steel)
    elif bounds(o)[2][0]>13:top.objects.link(o)
    elif 'stepped' in o.name or 'drop' in o.name or 'collar' in o.name:pipes.objects.link(o)
col('Base | seated sheets').children.link(low)
# Give sliced copies their source colors.
for o in list(low.objects)+list(top.objects)+list(pipes.objects):
    if o.active_material:continue
    base_name=o.name.rsplit('.',1)[0]
    original=next((q for q in bpy.data.objects if q.name.split('.')[0]==base_name and q.active_material),None)
    if original:o.data.materials.append(original.active_material)
for o in saddles.objects:
    if 'S06 ' in o.name:pipes.objects.link(o)
postview=group('Salt | post ends')
topview=group('Salt | top sheets')
turns=group('Salt | tube turns')
for o in detail.objects:
    if o.name.startswith('Box 01'):slice_copy(postview,o,12.03,12.3,True)
    if 'Closed top' in o.name:postview.objects.link(o)
for o in conn.objects:
    if 'tube sheet' in o.name:topview.objects.link(o)
for o in detailed.objects:
    if bounds(o)[2][1]>12.1:turns.objects.link(o)
bare=group('Salt | upper posts and arms')
heads=group('Salt | upper manifolds')
U=group('Salt | bends in place')
for j in range(4):
    pt=(0,(j+.5)*P,0)
    for g,part in [(bare,postview),(bare,crown),(heads,topview),(U,turns)]:instance(g,'Upper cut '+part.name,part,pt)
base=[col(name) for name in ['Base | four exposed frames','Cut | floor and seats','Cut | spaced webs behind section','Base | section faces','Base | seated sheets']]
skirt=group('Salt | lower cut skin')
for o in col('Lower | cut supply chamber').objects:
    if 'Salt skirt' in o.name or 'Air chamber side' in o.name:skirt.objects.link(o)
view('01   Salt seats | both sides','saltbase',base,(0,.30,-.145),(0,-1,0),2.91,1190,2190)
view('02   Lower salt sheet | side rail','shoe',base+[skirt],(1.114,.18,-.003),(.067,-1,.008),.695,1780)
view('03   Salt header | pedestal and branch','pedestal',base+[pipes],(1.48,.9,.90),(.68,-1,.28),2.55,2100,1520)
view('04   Upper manifolds | center posts','upper', [bare,heads,top],(0,.885,13.18),(.72,-1,.21),2.35,2100,1880)
view('05   U-bends | support positions','turns',[bare,heads,top,U],(0,.26,13.28),(.22,-1,.045),1.91,1960,1620)
view('06   Frame | lower salt brackets','ledgers',base[:-1],(.05,.83,-.217),(.51,-1,.47),3.44,1400)

checks=dict(stations_per_unit=50,units=len(units),header_saddles_per_unit=20,
    lower_seat_z_m=round(bottom,6),blade_to_bend_mm=round(1000*(.211-turn_y),3),
    upper_arm_to_tubes_mm=round(1000*(.193-upper_y),3),
    sampled_conflicts=hits,views=[key for _,key in shots])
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
        sp.region_3d.view_location=(0,.45,-.12);sp.region_3d.view_distance=3
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-salt-seats.blend'),compress=True)
labels=['Lower section','Rail seat','Stepped header','Upper supports','Tube clearance','Bare frame']
captions=[
'The two vertical salt sheets and their half-round chambers sit on the outside rails. The water and steam manifolds remain on the original crossframes. The casing is hidden.',
'The bracket on the steam side spans the space between the original rail and the salt sill. The sloping air casing meets the outer face of the sill.',
'The stepped header has a pedestal beside each branch. A horizontal tie runs back to the salt sill. The air skirt and deck are hidden.',
'The two upper sheets sit on crossarms carried by the center posts. Tubes are hidden to show the risers and crossover connections.',
'The thin risers pass between the U-bends. The arms sit under the end margins of the drilled sheets.',
'Four successive side brackets carry a continuous sill above the existing outriggers. The manifolds, sheets and casing are hidden.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Salt manifold supports</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Salt manifold supports</h1><div><a href="WISTR-salt-seats.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Teal frame &nbsp; · &nbsp; Orange gussets &nbsp; · &nbsp; Gold bearings &nbsp; · &nbsp; Geometry study</p><nav>''']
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
