"""C and S salt paths in an eight-repeat sample. Dimensions in mm until meshing."""
import bpy
import bmesh
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
from math import pi, sin, cos, radians, tan, hypot
import csv, json, sys

ROOT = Path(__file__).resolve().parents[1]
# Keep the original upper-only study available as a reference.
DIRECT = '--' in sys.argv and '--straight-lower' in sys.argv[sys.argv.index('--')+1:]
out = ROOT/'outputs'/('sg-cs-lower' if DIRECT else 'sg-cs')
out.mkdir(exist_ok=True, parents=True)
detail = ROOT/'outputs/sg-detail'
ref = json.loads((detail/'checks.json').read_text())
assert ref['branch_entry']=='top' and ref['pitch_mm']==[42,49.2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
with bpy.data.libraries.load(str(detail/'sg-detail.blend'),link=False) as (src,dst):
    dst.collections=[n for n in src.collections if n[:2] in ('01','03','06','07')]
water,air,chambers,plates=sorted(dst.collections,key=lambda c:c.name)
assert len(water.objects)==126 and len(air.objects)==64
P=24.6
ROW=49.2
N=48
FACE=1100.
R=80.
INC=radians(2)
SHIFT=550.
START=1822+SHIFT
TOP=START+7000
# Reflect the upper ends about a different datum, dropping the upper bank
# 800 mm while keeping even the first elbow above the water return bends.
UPPER_DROP=800.
UPPER_DATUM=TOP+START+190-UPPER_DROP
SHORT=6350.   # Display copies only
GAP=3600.
X,Y,Z=np.eye(3)
a=np.arange(N)*2*pi/N
circle=np.stack([np.cos(a),np.sin(a)],axis=1)
round_end=np.stack([12*circle,10*circle])
oval=np.stack([circle*[15.5,7.5],circle*[13.5,5.5]])
sample=air.objects[0].data
formed=np.array([tuple(v.co) for v in sample.vertices]).reshape(2,2,N,3)[:,0,:,:2]*1000
formed-=formed.mean(axis=1,keepdims=True)
assert abs(formed[0,:,0].max()-12.03)<.01

def material(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=tuple((int(color[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m

salt=material('Salt | amber','f49828')
accent=material('Reference salt tube','ce4715')
metal=material('Side tube sheet','8095a6')
upper=material('Upper side chamber','276578')
lower=material('Lower side chamber','af4b21')
bore=material('Bores','192f41')
ink=material('Type','183348')
def group(name):
    return bpy.data.collections.new(name)

def put(g,name,data,x=0,y=0,z=0):
    o=bpy.data.objects.new(name,data)
    g.objects.link(o)
    o.location=Vector((x,y,z))/1000
    return o

def mesh(name,v,f,col):
    d=bpy.data.meshes.new(name)
    d.from_pydata((np.array(v)/1000).tolist(),[],f)
    d.materials.append(col)
    d.update()
    bm=bmesh.new()
    bm.from_mesh(d)
    assert all(e.is_contiguous for e in bm.edges),name
    if bm.calc_volume(signed=True)<0:
        bmesh.ops.reverse_faces(bm,faces=bm.faces[:])
        bm.to_mesh(d)
    bm.free()
    return d

def skin(name,rings,col):
    m=len(rings)*N
    j=np.arange(m-N)
    k=j+1-(j%N==N-1)*N
    walls=np.column_stack([j,k,k+N,j+N])
    ends=np.column_stack([k[:N],j[:N],j[:N]+m,k[:N]+m])
    faces=np.vstack([walls,walls[:,::-1]+m,ends,ends[:,::-1]+m-N])
    d=mesh(name,rings.transpose(1,0,2,3).reshape(-1,3),faces.tolist(),col)
    d.materials.append(bore)
    ids=np.arange(len(faces))
    d.polygons.foreach_set('material_index',((ids>=len(walls))&(ids<2*len(walls))).astype('i'))
    d.polygons.foreach_set('use_smooth',ids<2*len(walls))
    return d

def ease(t):
    return t*t*(3-2*t)

def toe(i):
    def center(k):return (255 if k<7 else 735)+42*(k%7-3)
    return (center(int(i))+center(int(i)+1))/2

def end_path(i,side,rank,face,upper_end=False,direct=DIRECT):
    # From the outside of a side plate to the start of the formed region.
    v=side*(110+P*i)
    round_bend=upper_end or direct
    x=v if round_bend else side*toe(i)
    h=80+42*rank
    xc=x+face*R*(1-sin(INC))
    zc=h+(FACE-face*xc)*tan(INC)
    path=[]
    def add(px,pz,axis,profile):
        path.append(np.array([px,0,pz])+profile@np.array([axis,Y]))
    # Keep the flattened crossing only in the reference lower geometry.
    straight=[FACE+30,FACE]
    if not round_bend:
        straight.extend(np.linspace(FACE-10,FACE-172,10))
    for u in straight:
        w=ease(max(0,min(1,(FACE-10-u)/162)))
        add(face*u,h+(FACE-u)*tan(INC),X*sin(INC)+face*Z*cos(INC),round_end if round_bend else round_end+(oval-round_end)*w)
    assert face*xc<FACE-172
    for angle in np.linspace(INC,pi/2,27):
        add(x+face*R*(1-sin(angle)),zc+R*(cos(INC)-cos(angle)),
            X*sin(angle)+face*Z*cos(angle),round_end if round_bend else oval)
    if direct and not upper_end:
        assert zc+R*cos(INC)<START-70
        for t in np.linspace(0,1,11):
            add(v,START-70+70*t,X,round_end+(formed-round_end)*ease(t))
        return np.array(path)
    if upper_end:
        # The reflected path arrives at the contact profile from above.
        # Its final ring is supplied by at_top so omit it here.
        for t in np.linspace(0,1,11)[:-1]:
            add(v,UPPER_DATUM-TOP-70+70*t,X,round_end+(formed-round_end)*ease(t))
        return np.array(path)
    assert zc+R*cos(INC)<514+SHIFT
    for t in np.linspace(0,1,9):
        add(x,514+SHIFT+38*t,X,oval+(round_end-oval)*ease(t))
    for t in np.linspace(0,1,49)[1:]:
        slope=(v-x)*6*t*(1-t)/1200
        add(x+(v-x)*ease(t),552+SHIFT+1200*t,(X-Z*slope)/hypot(1,slope),round_end)
    for t in np.linspace(0,1,11)[1:]:
        add(v,START-70+70*t,X,round_end+(formed-round_end)*ease(t))
    return np.array(path)

def bank(kind,high):
    # Build the sleeve plate as a continuous grid of through-drilled cells.
    face=-1 if high and kind=='S' else 1
    v=[];f=[];lookup={}
    def point(y,z,depth):
        t=(round(y,6),round(z,6),depth)
        if t not in lookup:
            lookup[t]=len(v)
            level=z-depth*tan(INC)
            v.append([face*(FACE+depth),y,UPPER_DATUM-level if high else level])
        return lookup[t]
    def bridge(a,b):
        for j in range(len(a)):
            k=(j+1)%len(a)
            f.append([a[j],a[k],b[k],b[j]])
    for row in range(8):
        y=(row-3.5)*ROW
        for level in range(18):
            z=80+42*level
            outer=[];inner=[]
            for depth in (0,30):
                outer.append([point(y+ROW/2*c/max(abs(c),abs(s)),z+21*s/max(abs(c),abs(s)),depth) for c,s in circle])
                inner.append([point(y+12.35*c,z+12.35*s/cos(INC),depth) for c,s in circle])
            bridge(outer[0],inner[0]);bridge(inner[1],outer[1]);bridge(inner[0],inner[1])
            for j in range(N):
                k=(j+1)%N
                # Close only perimeter edges on the four outside faces.
                p,q=v[outer[0][j]],v[outer[0][k]]
                if any(abs(p[ax]-lim)<1e-5 and abs(q[ax]-lim)<1e-5 for ax,lim in
                       [(1,-4*ROW),(1,4*ROW),(2,UPPER_DATUM-59 if high else 59),(2,UPPER_DATUM-815 if high else 815)]):
                    f.append([outer[0][k],outer[0][j],outer[1][j],outer[1][k]])
    plate=mesh(kind+' side sheet',v,f,metal)
    # A thin open section of header, for orientation only.
    v=[];f=[]
    for y in (-4*ROW,4*ROW):
        for rad in (378,368):
            for t in np.linspace(0,pi,65):
                h=437-30*tan(INC)+rad*cos(t)
                v.append([face*(FACE+30+rad*sin(t)),y,UPPER_DATUM-h if high else h])
    for j in range(64):
        for a,b in [(0,130),(130,195),(195,65),(65,0)]:
            f.append((a+j,a+j+1,b+j+1,b+j))
    for j in (0,64):
        cap=(j,j+65,j+195,j+130)
        f.append(cap[::-1] if not j else cap)
    return plate,mesh(kind+' chamber section',v,f,upper if high else lower)

def move_mesh(d,dz,above):
    for v in d.vertices:
        if v.co.z>above/1000:v.co.z+=dz/1000
    d.update()

# Keep the inlet and outlet plates fixed. Lengthen the water toes for 18 salt levels.
for d in {o.data for g in (water,air) for o in g.objects}:
    move_mesh(d,SHIFT,500)
base=group('Water | four low manifolds')
for o in [*plates.objects,*chambers.objects]:
    if o.name.startswith(('Steam','Feed')):base.objects.link(o)

def tree(d,y=0):
    return BVHTree.FromPolygons([v.co+Vector((0,y/1000,0)) for v in d.vertices],[p.vertices[:] for p in d.polygons])

# Check both interleaved tube planes against their neighbours before display.
water_profiles={o.data for o in water.objects}
assert len(water_profiles)==14
water_trees=[tree(d,dy) for d in water_profiles for dy in (-P,P)]
assert len(base.objects)==8
# All four lower water/steam chambers and their sheets lie at or below z=0.
base_top=1000*max((o.matrix_world @ v.co).z for o in base.objects for v in o.data.vertices)
lower_min_z=[]
if DIRECT:
    old_row=group('Reference | lower salt fan')
    cross_section=group('Comparison | lower salt and adjacent water row')
    for o in water.objects:
        if abs(o.location.y*1000-ROW)<.01:
            cross_section.objects.link(o)
    assert len(cross_section.objects)==14
    for o in base.objects:
        cross_section.objects.link(o)
    # Verify the nominal row separation and round water radius used below.
    assert np.allclose(sorted({round(o.location.y*1000,2) for o in water.objects}),np.arange(-4,5)*ROW)
    assert all(abs(max(v.co.y for v in d.vertices)*1000-12)<.001 for d in water_profiles)

water_crown=max(max(v.co.z for v in d.vertices) for d in {o.data for o in water.objects})*1000
reports={}
tangent_gaps=[]

banks={};salts={};rows={};samples={}
for kind in 'CS':
    salts[kind]=group(kind+' | salt runs, eight repeats')
    banks[kind]=group(kind+' | upper and lower side headers')
    rows[kind]=group(kind+' | single row')
    samples[kind]=group(kind+' | selected runs')
    for high in (False,True):
        for d,label in zip(bank(kind,high),['sheet','chamber']):
            put(banks[kind],kind+(' upper ' if high else ' lower ')+label,d)
    results=[]
    assert GAP>2*(FACE+30+378)
    for j in range(2):
        slots=[i+.5 for i in range(13) if i+1 not in ref['air_slots'][j]]
        assert len(slots)==9
        # Air slot numbering is one-based, counted between adjacent water tubes.
        order=[(s,i) for s in (-1,1) for i in (slots[::-1] if s<0 else slots)]
        shapes=[]
        tangents=[]
        lower_tangents=[]
        for rank,(side,i) in enumerate(order):
            highrank=rank if kind=='C' else 17-rank
            part=end_path(i,side,rank,1)
            lower_min_z.append(part[:,:,:,2].min())
            if DIRECT:
                # From the start of the lower vertical tangent (11 final
                # profile stations plus the tangent itself), x stays fixed.
                legs=part[-12:,0].mean(axis=1)
                assert np.allclose(legs[:,0],side*(110+P*i))
                lower_tangents.append(legs[0,2])
                if kind=='C' and j==0:
                    reference=end_path(i,side,rank,1,direct=False)
                    put(old_row,f'Reference {rank+1}',skin('Earlier end',reference,salt),0,ROW/2,0)
            other=end_path(i,side,highrank,1 if kind=='C' else -1,upper_end=True)[::-1].copy()
            other[:,:,:,2]=UPPER_DATUM-other[:,:,:,2]
            # The ten profile stations and vertical tangent remain on pitch.
            upper_centers=other[:,0].mean(axis=1)
            # Index 10 is where the 88-degree turn starts. The elbow is
            # tangent to a straight vertical leg at its original x coordinate.
            assert np.allclose(upper_centers[:11,0],side*(110+P*i))
            tangents.append(upper_centers[10,2])
            gap=upper_centers[10,2]-water_crown
            tangent_gaps.append(gap)
            assert gap>0,(kind,rank,gap)
            at_top=part[-1:].copy();at_top[:,:,:,2]=TOP
            rings=np.concatenate([part,at_top,other])
            centers=rings[:,0].mean(axis=1)
            assert np.all(np.diff(centers[:,2])>0)
            assert np.all(np.diff(rings[:,:,:,2],axis=0)>-1e-6)
            name=f'{kind} {chr(65+j)}{rank+1:02}'
            d=skin(name,rings,salt)
            # The neighbouring salt/air planes are 49.2 mm apart.
            assert abs(rings[:,:,:,1]).max()<ROW/2
            tr=tree(d)
            for label,q in shapes:
                assert not tr.overlap(q),(name,label)
            for ix,q in enumerate(water_trees):
                assert not tr.overlap(q),(name,'Water',ix)
            shapes.append((name,tr))
            length=np.linalg.norm(np.diff(centers,axis=0),axis=1).sum()
            results.append((kind,'AB'[j],rank+1,highrank+1,round(length,2)))
            for rid in range(j,8,2):
                o=put(salts[kind],f'{name} | row {rid+1}',d,0,(rid-3.5)*ROW)
                if rid==4:
                    rows[kind].objects.link(o)
                    if rank in (0,8,17):
                        samples[kind].objects.link(o)
        # Walk away from the sheet. Each subsequent elbow starts higher.
        assert np.all(np.diff(tangents[::-1] if kind=='C' else tangents)>0)
        if DIRECT:
            assert np.all(np.diff(lower_tangents)>0)
        for o in air.objects:
            if abs(o.location.y*1000-(j-3.5)*ROW)<.01:
                q=tree(o.data,0)
                if o.location.x!=0:
                    q=BVHTree.FromPolygons([v.co+Vector((o.location.x,0,0)) for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
                for name,tr in shapes:
                    assert not tr.overlap(q),(name,o.name)
    reports[kind]=results
    print(kind,'length range',min(r[-1] for r in results),max(r[-1] for r in results),flush=True)

# Limit all newly created data to this study. The two layouts share identical
# water/steam and air meshes and have a common lower port pattern.
with (out/'lengths.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['layout','repeat','lower_level_from_bottom','upper_level_from_top','centerline_mm'])
    for table in reports.values():w.writerows(table)
stats={}
for kind,records in reports.items():
    lengths=[r[-1] for r in records]
    stats[kind]=dict(min_mm=min(lengths),max_mm=max(lengths),mean_mm=round(np.mean(lengths),2),
                     spread_mm=round(max(lengths)-min(lengths),2))
assert abs(stats['S']['mean_mm']-stats['C']['mean_mm'])<.1
assert stats['S']['spread_mm']<stats['C']['spread_mm']
assert min(lower_min_z)>base_top
if DIRECT:
    assert stats['S']['spread_mm']<.01
    # Rows are interleaved. Along the straight crossing, the outer profiles
    # project on the row normal by 12 mm and 7.5 mm respectively.
    cross_gap=float(P-12.-round_end[0,:,1].max())
    oval_gap=float(P-12.-oval[0,:,1].max())
    assert cross_gap>0
# Check end registration for all 288 terminals per bundle.
for kind in 'CS':
    faces=[o for o in banks[kind].objects if o.name.endswith('sheet')]
    assert len(faces)==2
    planes=[tree(o.data) for o in faces]
    assert len(salts[kind].objects)==144
    for o in salts[kind].objects:
        rank=int(o.name.split(' |')[0][-2:])-1
        top_rank=17-rank if kind=='S' else rank
        v=o.data.vertices
        for high,level in ((False,rank),(True,top_rank)):
            side=-1 if high and kind=='S' else 1
            start=len(v)//2-N if high else 0
            end=sum((v[i].co for i in range(start,start+N)),Vector())/N
            h=80+42*level-30*tan(INC)
            target=Vector((side*(FACE+30),0,UPPER_DATUM-h if high else h))/1000
            assert (end-target).length<.00001
            assert planes[int(high)].ray_cast(end+o.location,Vector((-side,0,-tan(INC) if high else tan(INC))),.032)[0] is None
    # Check the full fitted surface where each end passes through its side sheet.
    for o in salts[kind].objects:
        if o.name.endswith(('row 4','row 5')):
            tr=tree(o.data,o.location.y*1000)
            assert not any(tr.overlap(p) for p in planes),o.name

# The middle section is shortened only in separate display copies.
copies={}
def display(src,name,dx=0,short=False):
    c=group(name)
    for o in src.objects:
        d=o.data
        if short:
            if d not in copies:
                cp=d.copy()
                move_mesh(cp,-SHORT,START+350)
                copies[d]=cp
            d=copies[d]
        b=put(c,o.name+' | '+name,d)
        b.location=o.location+Vector((dx/1000,0,0))
    return c

def text_object(g,txt,x,z,size,col=ink):
    d=bpy.data.curves.new(txt,'FONT')
    d.body=txt;d.align_x='CENTER';d.align_y='CENTER';d.size=size/1000
    d.materials.append(col)
    obj=put(g,txt,d,x,0,z)
    obj.rotation_euler.x=pi/2

def labels(titlez,footz):
    c=group('Labels | '+str(titlez))
    for kind,dx in [('C',-GAP/2),('S',GAP/2)]:
        text_object(c,kind+'   /   '+('Same side' if kind=='C' else 'Opposite sides'),dx,titlez,228)
        t=stats[kind]
        label=(f"All tubes   {t['mean_mm']/1000:.3f} m" if t['spread_mm']<.01
               else f"Full length   {t['min_mm']/1000:.2f} – {t['max_mm']/1000:.2f} m")
        text_object(c,label,dx,footz,165)
    return c

full=[];short=[];highlight=[];plane=[]
for k,dx in [('C',-GAP/2),('S',GAP/2)]:
    for g in (salts[k],banks[k],air,water,base):
        full.append(display(g,k+' full | '+g.name,dx))
        short.append(display(g,k+' compact | '+g.name,dx,True))
    for g in (banks[k],samples[k]):
        highlight.append(display(g,k+' selected | '+g.name,dx,True))
    plane.append(display(rows[k],k+' planar | one salt row',dx,True))
    plane.append(display(banks[k],k+' planar | end sections',dx,True))
    for o in highlight[-1].objects:
        if 'A09' in o.name:
            o.data=o.data.copy()
            o.data.materials[0]=accent

# Use a real transverse slice at the contact section, shared by both layouts.
section=group('Shared | contact profiles')
for g,mat in ((water,water.objects[0].active_material),(air,air.objects[0].active_material),(salts['C'],salt)):
    for o in g.objects:
        if abs(o.location.y)>.11:continue
        if g==water:
            centers=[s*(110+P*int(o.name.split('slot ')[1])) for s in (-1,1)]
            shape=round_end
        else:
            coords=np.array([tuple(v.co) for v in o.data.vertices]).reshape(2,-1,N,3)*1000
            nearest=np.argmin(abs(coords[0,:,:,2].mean(axis=1)-START))
            centers=[coords[0,nearest,:,0].mean()+o.location.x*1000]
            shape=formed
        for x in centers:
            rings=np.array([np.array([x,0,z])+shape@np.array([X,Y]) for z in (0,55)])
            put(section,o.name+' | cut',skin('Cut',rings,mat),0,o.location.y*1000,0)

shots=[]
win=bpy.context.window
def view(title,key,groups,point,eye,w,h=1500,width=1900):
    sc=bpy.data.scenes.new(title) if shots else win.scene
    win.scene=sc;sc.name=title
    for c in groups:sc.collection.children.link(c)
    cam=put(sc.collection,key+' camera',bpy.data.cameras.new(key))
    d=Vector(eye).normalized()
    cam.location=Vector(point)/1000+d*30
    if eye!=(0,0,1):cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=w/1000;cam.data.clip_end=120
    sc.camera=cam
    cam.hide_set(True)
    sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='BLENDER_WORKBENCH';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new(key);sc.world.color=(.923,.948,.965)
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='BOTH';sh.curvature_ridge_factor=1.3
    sh.curvature_valley_factor=1.2;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=width;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.filepath=str(out/(key+'.png'));sc.render.image_settings.file_format='PNG'
    shots.append((sc,key))
end=UPPER_DATUM-SHORT
cover=labels(end+260,-360)
view('01   C and S | three paths, shortened','compare',highlight+[cover],(0,0,end/2-45),(-.075,-1,.045),7410,1720,1950)
view('02   C and S | one row, shortened','row',plane+[cover],(0,0,end/2-45),(-.075,-1,.045),7410,1720,1950)
view('03   Matched bundles | shortened','both',short+[labels(end+320,-855)],(0,0,end/2-230),(.23,-1,.16),7670,1880,1930)
view('04   C and S | true height','full',full+[labels(UPPER_DATUM+335,-855)],(0,0,UPPER_DATUM/2-250),(0,-1,0),14900,2600,1690)
for idx,k in enumerate('CS'):
    assembly=[salts[k],air,water,base,banks[k]]
    view(f'0{5+idx}   {k} | upper ends',k.lower()+'top',assembly,(0,0,UPPER_DATUM-945),(.36 if k=='C' else -.36,-1,.22),3340,1410)
    view(f'0{7+idx}   {k} | full bundle',k.lower()+'full',assembly,(0,0,UPPER_DATUM/2-200),(.38,-1,.08),13750,2560,900)
view('09   Common lower end | inclined branches','low',[salts['C'],air,water,base,banks['C']],(160,0,740),(.39,-1,.2),3800,1400)
view('10   C and S | contact profiles','profiles',[section],(270,0,20),(0,0,1),429,1150)
view('11   Common lower end | salt only','turns',[rows['C'],banks['C']],(150,0,650),(.28,-1,.23),3000,1200)
# Two oblique views of display copies. The individual layouts remain separate.
for idx,k in enumerate('CS'):
    view(f'{12+idx}   {k} | oblique, shortened',k.lower()+'angle',
         [g for g in short if g.name.startswith(k+' compact')],((-1 if k=='C' else 1)*GAP/2,0,end/2-225),
         (.81,-1,.37),6910,2080,1400)
# Keep this close-up in real coordinates, with one row of each layout.
detail_rows=group('Upper bends | captions')
for k,dx in [('C',-GAP/2),('S',GAP/2)]:
    text_object(detail_rows,k+'   /   '+('Same side' if k=='C' else 'Opposite sides'),dx,UPPER_DATUM+175,164)
upper_groups=[detail_rows]
for k,dx in [('C',-GAP/2),('S',GAP/2)]:
    for g in (rows[k],banks[k]):
        upper_groups.append(display(g,k+' upper study | '+g.name,dx))
view('14   Staggered turns | one upper row per layout','stagger',upper_groups,
     (0,0,UPPER_DATUM-630),(0,-1,0),6120,740,2200)
if DIRECT:
    # One salt plane in front of a complete adjacent water plane. Show only
    # the lower end, preserving true elevations and the same manifolds.
    lower_views=[]
    titles=group('Lower end captions')
    for dx,row,title in ((-1480,old_row,'Earlier   /   spread legs'),(1480,rows['C'],'Trial   /   straight legs')):
        text_object(titles,title,dx,-880,142)
        for g in (row,cross_section,banks['C']):
            lower_views.append(display(g,title+' | '+g.name,dx-252))
    view('15   Lower ends | one row and four chambers','lowercompare',lower_views+[titles],
         (0,0,805),(0,-1,0),5950,1440,2300)
    view('16   Lower ends | one row in front of water tubes','lowerrow',
         [rows['C'],cross_section,banks['C']],(238,0,950),(.15,-1,.08),3380,1670,1840)
for sc,key in shots:
    win.scene=sc
    if '--build-only' not in sys.argv:
        bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[-2 if DIRECT else 2][0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=150
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,0,end/2000);sp.region_3d.view_distance=6
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
(out/'checks.json').write_text(json.dumps(dict(centerline_lengths=stats,rows=8,
    salt=144,water=126,air=64,terminal_incline_deg=2,levels=18,full_contact_mm=7000,
    shortened_by_mm=SHORT,lower_spread_shift_mm=SHIFT,upper_bank_drop_mm=UPPER_DROP,upper_spread_mm=0,
    upper_stagger_verified=True,upper_tangent_above_water_crown_mm=round(min(tangent_gaps),2),
    lower_trial=(dict(lower_stagger_verified=True,salt_spread_mm=0,
        round_crossing_nominal_gap_mm=round(cross_gap,3),oval_crossing_nominal_gap_mm=round(oval_gap,3),
        vertical_separation_from_base_mm=round(min(lower_min_z)-base_top,2)) if DIRECT else None),
    rising_paths=True,sampled_mesh_conflicts=[],views=[k for _,k in shots]),indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(out/'sg-cs.blend'),compress=True)

# Self-contained offline navigation, with each view named for its Blender scene.
captions={
    'stagger':('Upper bends','C on the left, S on the right. The tube nearest its upper sheet turns first. Each successive turn brings the next tube to a higher port.'),
    'compare':('Three paths','Follow the dark orange tube through each layout. The S pairs a long approach with a short one.'),
    'row':('One salt row','All 18 salt tubes in a single row. The lower connection is on the right in both layouts.'),
    'both':('Eight rows','Amber shows the salt tubes. Blue shows the inverted water and steam U-tubes. The upper salt tubes now turn at successive heights, with no lateral spread.'),
    'full':('True height','Both assemblies use the full 7 m contact section. Use this view to compare overall proportions.'),
    'ctop':('C upper end','On the right, the upper header sits over the lower one. The salt tubes stay on pitch until their staggered turns.'),
    'stop':('S upper end','The upper header moves to the left. The upper turns start nearest the left sheet.'),
    'cfull':('C full bundle','The upper and lower side connections are on the same face.'),
    'sfull':('S full bundle','The side connections occupy opposite faces.'),
    'low':('Lower end','The lower salt tubes pass between the water and steam rows in both layouts.'),
    'profiles':('Contact section','Looking down through the bundle. Amber salt and teal air passages alternate beside round blue water and steam tubes.'),
    'turns':('Lower salt bends','The end runs slope down 2° toward the lower tube sheet. The side chamber is shown open.'),
    'cangle':('C oblique','Both sets of side ports are visible from this angle.'),
    'sangle':('S oblique','The upper chamber is on the far side of the bundle.')}
if DIRECT:
    captions['lowercompare']=('Lower comparison','One salt row in front of an adjacent water and steam row. The four lower manifolds and all side ports remain fixed. The projected crossings are in different planes.')
    captions['lowerrow']=('Single lower row','Only the blue tubes spread toward the paired manifolds. Round crossings leave a nominal 0.6 mm gap between adjacent rows.')
    captions['both']=('Eight rows','The amber salt tubes turn at staggered heights at both ends. Only the blue water and steam tubes spread at the bottom.')
nav=[]
for sc,key in sorted(shots,key=lambda s:s[0].name):
    title,caption=captions[key]
    note='Display only · 6.35 m omitted from the straight section' if 'shortened' in sc.name else 'Upper detail · 42 mm port pitch' if key=='stagger' else 'Full scale'
    nav.append(f'<button data-key="{key}" data-img="{key}.png" data-note="{note}" data-caption="{caption}"><small>{sc.name[:2]}</small> {title}</button>')
table=''
for k,title in [('C','Same side'),('S','Opposite sides')]:
    t=stats[k]
    table+=f'<tr><th>{k} · {title}</th>'+''.join(f'<td>{t[col+"_mm"]/1000:.2f} m</td>' for col in ('min','max','mean','spread'))+'</tr>'
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Steam generator | C and S salt tubes</title>
<style>
*{box-sizing:border-box}body{margin:auto;padding:2vw 4vw;max-width:1440px;color:#133347;font:16px/1.4 system-ui,sans-serif}
header,footer{display:flex;align-items:center;gap:20px;flex-wrap:wrap}h1{font-size:clamp(22px,3vw,34px);margin:0 auto 0 0;letter-spacing:-.04em}
a{color:#09665c;text-underline-offset:4px}main{display:grid;grid-template-columns:215px 1fr;gap:24px;margin:22px 0}button{border:0;background:none;text-align:left;font:inherit;padding:7px 10px;color:inherit;border-radius:5px;cursor:pointer}button:hover{background:#edf4f4}button[aria-pressed=true]{color:white;background:#12635e}small{opacity:.8;margin-right:8px;font-variant-numeric:tabular-nums}
nav{display:grid;align-content:start;gap:2px}figure{margin:0}img{width:100%;height:65vh;object-fit:contain;display:block;background:#f6f9fb}
figcaption{margin:10px 0}strong{color:#97460d}p{margin:5px 0 12px}table{border-collapse:collapse;width:100%;text-align:right;font-variant-numeric:tabular-nums}th,td{border-bottom:1px solid #d4e1e5;padding:8px 0}th:first-child{text-align:left}footer{padding:12px 0;color:#466070;font-size:14px}
@media(max-width:760px){main{display:flex;flex-direction:column;gap:8px}nav{display:flex;overflow:auto}button{white-space:nowrap}img{height:50vh}table{font-size:12px}}
</style>
<header><h1>C and S salt tubes</h1><a href="sg-cs.blend">Blender model</a><a href="lengths.csv">Tube lengths (CSV)</a></header>
<main><nav>__NAV__</nav><figure><a id="zoom" href="both.png"><img id="view" src="both.png" alt="Eight rows"></a>
<figcaption><strong id="note"></strong><p id="desc"></p>Use the arrow keys to change views. Click the image to enlarge.</figcaption></figure></main>
<table><thead><tr><th>Salt tube length</th><th>Shortest</th><th>Longest</th><th>Mean</th><th>Spread</th></tr></thead><tbody>__TABLE__</tbody></table>
<footer>Lengths follow full tube centerlines between the outer faces of the tube sheets. The comparison shows undeformed geometry.</footer>
<script>
const views=Array.from(document.querySelectorAll('button')),get=id=>document.getElementById(id);
let current=2;
function show(i){
 current=(i+views.length)%views.length;
 const b=views[current],d=b.dataset;
 views.forEach(v=>v.setAttribute('aria-pressed',v===b));
 get('view').src=get('zoom').href=d.img;get('view').alt=b.textContent;get('note').textContent=d.note;get('desc').textContent=d.caption;
 if(innerWidth<=760)b.parentElement.scrollLeft=b.offsetLeft-16;
}
views.forEach((b,i)=>b.onclick=()=>show(i));
document.addEventListener('keydown',e=>{if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();show(current+(e.key==='ArrowLeft'?-1:1))}});
const idx=views.findIndex(b=>b.dataset.key===location.hash.slice(1));show(idx<0?2:idx);
</script></html>"""
if DIRECT:
    page=page.replace('C and S salt tubes','C and S with straight lower legs').replace('idx<0?2:idx','idx<0?14:idx').replace('src="both.png"','src="lowercompare.png"').replace('href="both.png"','href="lowercompare.png"')
    page=page.replace('<footer>','<footer>Nominal gap at the round crossings is 0.6 mm. The earlier oval crossing has 5.1 mm. ')
if '--build-only' not in sys.argv:
    (out/'index.html').write_text(page.replace('__NAV__',''.join(nav)).replace('__TABLE__',table))
