"""Spider rim hot-air collector envelope study. Run after render_vessel_air_path.py."""
from pathlib import Path
import math, sys, json
import bpy, bmesh
from mathutils import Matrix, Vector as V

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from textual_graphics.blender_detail import build_input

stepped='--stepped' in sys.argv
OUT=ROOT/'outputs'/('rim-collector' if stepped else 'covered-rim')
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/vessel-air-path/WISTR-vessel-air-path.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['04   Building | gas connections']
active.scene=building
bpy.context.view_layer.update()
objects=building.objects
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))
def axis(angle):
    return Matrix.Rotation(math.radians(angle),3,'Z')@X

def review(name,objects):
    s=bpy.data.scenes.new(name)
    for o in objects:
        s.collection.objects.link(o)
    return s
def setup(sc,file,at,direction,width):
    bpy.context.window.scene = sc
    cam = bpy.data.objects.new("Camera "+file,bpy.data.cameras.new(file))
    sc.collection.objects.link(cam)
    cam.location = V(at)+V(direction).normalized()*max(width*1.55,10)
    cam.rotation_euler = (-V(direction)).to_track_quat("-Z","Y").to_euler()
    cam.data.type, cam.data.ortho_scale = "ORTHO",width
    cam.data.clip_end=250
    sc.camera = cam
    sc.world = bpy.data.worlds.new("Studio "+file)
    if bpy.app.version < (5,0,0): sc.world.use_nodes=True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.845,.89,.93,1)
    bg.inputs[1].default_value = 1
    for offset,power in [((.45,.6,.85),2.35),((-.55,-.26,.75),1.7)]:
        light = bpy.data.lights.new("Softbox","AREA")
        w = max(width,12)
        light.energy,light.size = power*w*w,.6*w
        lamp = bpy.data.objects.new("Studio "+file,light)
        sc.collection.objects.link(lamp)
        lamp.location = V(at)+V(offset)*w
        lamp.rotation_euler = (-V(offset)).to_track_quat("-Z","Y").to_euler()
    sc.render.engine="CYCLES"
    sc.cycles.samples = 4 if '--draft' in sys.argv else 12
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=50 if '--draft' in sys.argv else 100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"

    return sc

def ink(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    if bpy.app.version<(5,0,0): m.use_nodes=True
    e=m.node_tree.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value=m.diffuse_color
    m.node_tree.links.new(e.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])
    return m

navy=ink('Ink',(.013,.042,.085))
muted=ink('Caption',(.051,.126,.189))
blue=ink('Supply',(.014,.37,1.0))
hot=ink('Return',(1,.25,.028))
edge=ink('Baffle section',(.012,.25,.27))
white=ink('White',(.97,.99,1))
def add(sc,d,m,name):
    d.materials.append(m)
    ob=bpy.data.objects.new(name,d)
    sc.collection.objects.link(ob)
    ob.visible_shadow=False
    return ob

def text(sc,x,y,s,size,m=navy,align='CENTER'):
    d=bpy.data.curves.new(s,'FONT')
    d.body,d.size,d.align_x,d.align_y=s,size,align,'CENTER'
    ob=add(sc,d,m,'Caption '+s)
    ob.parent=sc.camera
    ob.location=(x,y,-.55)
    ob.hide_set(True)
    return ob

def clipped(o,planes,matrix=None,mat=None):
    mesh=o.data.copy()
    mesh.transform((matrix or Matrix.Identity(4))@o.matrix_world)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    for n,limit in planes:
        res=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=n*limit,plane_no=n,clear_outer=True,dist=1e-6)
        rim=[e for e in res['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        if rim:
            bmesh.ops.triangle_fill(bm,edges=rim,normal=n,use_beauty=True)
    if not bm.faces:
        bm.free()
        bpy.data.meshes.remove(mesh)
        return None
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if mat:
        mesh.materials.clear()
        mesh.materials.append(mat)
        for p in mesh.polygons:p.material_index=0
    return bpy.data.objects.new('View '+o.name,mesh)

from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(ROOT/'scripts'))
from contoured_baffle import boolean
original=list(objects)
wall=objects['reactor.well.wall']
steel=objects['reactor.baffle.vertical_sheet']
collect=bpy.data.collections.new('Spider | Rim hot air collector')
building.collection.children.link(collect)

def mat(name,c):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*c,1)
    if bpy.app.version<(5,0,0):m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs[0].default_value=(*c,1)
    p.inputs['Metallic'].default_value=.22
    p.inputs['Roughness'].default_value=.38
    return m
copper=mat('Collector jacket',(.87,.255,.046))
def make(name,verts,faces,material):
    d=bpy.data.meshes.new(name)
    d.from_pydata(verts,[],faces)
    bm=bmesh.new()
    bm.from_mesh(d)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d)
    bm.free()
    d.update()
    d.materials.append(material)
    ob=bpy.data.objects.new(name,d)
    collect.objects.link(ob)
    return ob

lid=objects['reactor.air_annulus_lid.closure']
spider=objects['reactor.spider.outer_ring']
sleeve=[objects['reactor.hot_air_manifold.sealed_sleeve']]+[
    objects['reactor.hot_air_insulation.sleeve_'+n] for n in ('insulation','cladding')]
seat=max(v.co.z for v in spider.data.vertices)
deck=max(v.co.z for v in lid.data.vertices)
rim=max(v.co.xy.length for v in spider.data.vertices)
baffle_r=4.15164
# Expose the rising air passage, keeping the outer part of the lid over the cold side.
lid.data=lid.data.copy()
for v in lid.data.vertices:
    if v.co.xy.length<4.10:
        v.co.xy=v.co.xy.normalized()*baffle_r
lid.data.update()
u=axis(135)
t=Z.cross(u)
def shell(name,rows):
    m,n=len(rows),len(rows[0])
    faces=[]
    for i in range(m):
        for j in range(n):
            a,b=i*n,((i+1)%m)*n
            k=(j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    return make(name,[v for row in rows for v in row],faces,copper)

# Inverted U section open between the edge of the spider and the baffle.
# Use a level roof unless reproducing the first, stepped collector.
rows=[]
for i in range(512):
    a=360*i/512
    f=max(0,min(1,(9-abs(a-135))/4.2))
    outer=4.34+.65*f*f*(3-2*f)
    profile=[(rim,seat),(3.79,seat),(3.79,-1.770),(4.148,-1.770),
             (4.148,-1.680),(outer,-1.680),(outer,deck),(baffle_r,deck),
             (baffle_r,deck+.015),(outer-.015,deck+.015),(outer-.015,-1.695),
             (4.163,-1.695),(4.163,-1.785),(3.805,-1.785),(3.805,seat+.015),(rim,seat+.015)]
    if not stepped:
        profile=[(rim,seat),(3.79,seat),(3.79,-1.68),(outer,-1.68),
                 (outer,deck),(baffle_r,deck),(baffle_r,deck+.015),
                 (outer-.015,deck+.015),(outer-.015,-1.695),(3.805,-1.695),
                 (3.805,seat+.015),(rim,seat+.015)]
    rows.append([axis(a)*r+Z*z for r,z in profile])
ring=shell('Rim collector | annular intake',rows)

# Local outlet crosses the lid and meets the existing exhaust at its roof.
def opening(o,x,y,z,h):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(u*4.65+Z*z)@
        Matrix.Rotation(math.radians(135),4,'Z')@Matrix.Diagonal((x,y,h,1)))
    boolean(building,o,bm)
opening(ring,.414,.51,deck,.08)
for ob in [lid]+sleeve:
    opening(ob,.4442,.5402,-2.09,.48)
rows=[]
for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]:
    rows.append([u*(4.65+i*x)+t*(j*y)+Z*z for x,y,z in
        [(.222,.270,deck),(.207,.255,deck),(.207,.255,-2.245),(.222,.270,-2.245)]])
drop=shell('Rim collector | connection to exhaust',rows)
bpy.context.view_layer.update()
def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
new=list(collect.objects)

# The thin casing and insulation are represented as removable envelopes.
# The outer outline also follows the flared connection at the exhaust.
covers=[]
fittings=[[] for _ in range(6)]
tan=mat('Insulation section',(.82,.625,.32))
skin=mat('Stainless cover',(.52,.62,.685))
def sector(name,a,b,profile,material):
    n=math.ceil((b-a)*3)
    rows=[]
    for j in range(n+1):
        ang=a+(b-a)*j/n
        f=max(0,min(1,(9-abs(ang-135))/4.2))
        outer=4.39+.65*f*f*(3-2*f)
        rows.append([axis(ang)*(r or outer)+Z*z for r,z in profile])
    m=len(profile)
    faces=[tuple(range(m)),tuple(range(n*m,(n+1)*m))]
    for j in range(n):
        for k in range(m):
            p=j*m+k
            q=j*m+(k+1)%m
            faces.append((p,q,q+m,p+m))
    return make(name,[v for row in rows for v in row],faces,material)
if not stepped:
    for i in range(6):
        a=45+i*60
        cover=sector(f'Insulation {i+1} | recessed underside',a+.10,a+59.9,[
            (.014,-1.750),(3.77,-1.750),(3.77,-1.660),(None,-1.660),
            (None,-1.036),(.014,-1.036)],tan)
        # Channels open downwards to clear the bundles and the cap hooks.
        def pocket(lo,hi,inner,top):
            tool=sector('Temporary recess',a+lo,a+hi,[(inner,-1.92),(5.2,-1.92),
                (5.2,top),(inner,top)],tan)
            bm=bmesh.new()
            bm.from_mesh(tool.data)
            bpy.data.objects.remove(tool,do_unlink=True)
            boolean(building,cover,bm)
        pocket(4,20.7,1.94,-1.29)
        pocket(-2,10,3.29,-1.315)
        pocket(50,62,3.29,-1.315)
        for j in range(1,5):
            hook=objects[f'reactor.cap_{i+1}.lifting_hook_{j}']
            pts=[hook.matrix_world@v.co for v in hook.data.vertices]
            lo=V([min(v[k] for v in pts) for k in range(3)])-V((.02,.02,.10))
            hi=V([max(v[k] for v in pts) for k in range(3)])+V((.02,.02,.02))
            bm=bmesh.new()
            bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation((lo+hi)/2)@
                Matrix.Diagonal((*(hi-lo),1)))
            boolean(building,cover,bm)
        cover.data.materials.append(skin)
        for p in cover.data.polygons:
            if p.normal.z>0.99 or abs(p.normal.z)<.01 and p.center.xy.length>4.38:
                p.material_index=1
        covers.append(cover)
    # Use the upper lifting hardware from the existing installation if available.
    source=build_input(ROOT/'outputs/installation-under-cover-bundles/wistr-installation.blend')
    if source.exists():
        with bpy.data.libraries.load(str(source)) as (src,dst):
            dst.objects=[name for name in src.objects if name.startswith('reactor.insulation_')
                and name.split('.')[-1].startswith(('raised_guide_support','other_links',
                'other_indicator','other_cold_frame','shell_cold_frame','other_stainless'))]
        for ob in dst.objects:
            i=int(ob.name.split('.')[1].split('_')[1])-1
            fittings[i].append(ob)
            collect.objects.link(ob)
    bpy.context.view_layer.update()

trees={o:tree(o) for o in new+covers}
for c in covers:
    assert not trees[c].overlap(trees[ring])

hits=[]
for o in original:
    if o.type!='MESH':continue
    b=[o.matrix_world@V(c) for c in o.bound_box]
    if any(min(v[i] for v in b)>hi or max(v[i] for v in b)<lo for i,(lo,hi) in enumerate([(-7,7),(-7,7),(-2.66,-1.02)])):continue
    tr=tree(o)
    for ob,t in trees.items():
        if t.overlap(tr):hits.append((ob.name,o.name))
bad={}
for o in new+covers+[lid]+sleeve:
    bm=bmesh.new();bm.from_mesh(o.data)
    n=sum(not e.is_manifold for e in bm.edges)
    if n:bad[o.name]=n
    bm.free()

touch=[(ring.name,o.name) for o in (spider,lid)]
unexpected=[p for p in hits if p not in touch and not (
    p[0].startswith('Insulation ') and p[1].startswith('reactor.cap_') and p[1].endswith('.plate'))]
for deg in range(360):
    origin=axis(deg)*4.085-Z*1.81
    for ob in [lid,ring,steel,spider]:
        assert not ob.ray_cast(origin,-Z,distance=.30)[0],(deg,ob.name)
for ob in new+[lid]+sleeve:
    assert not ob.ray_cast(u*4.65-Z*1.76,-Z,distance=.70)[0],ob.name
report=dict(scope='Mesh surfaces and sampled openings only. No flow or thermal analysis.',
    seat_z_m=seat,lid_z_m=deck,slot_radii_m=[rim,baffle_r],slot_samples=360,
    cover_count=len(covers),level_roof=not stepped,surface_contacts=hits,unexpected=unexpected,nonmanifold=bad)
print(report,flush=True)
(OUT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
assert not bad and not unexpected,report
# Review scenes reuse existing hardware in place. Hide unrelated equipment.
def selected(*prefixes):
    return [o for o in original if o.name.startswith(prefixes) and o.type=='MESH']
def crop(o,normal,limit):
    return clipped(o,[(normal,limit)])
wellparts=selected('reactor.well.','reactor.baffle.','reactor.air_annulus_lid.')
assembly=selected('reactor.vessel.','reactor.spider.','reactor.cap_','reactor.sector_plug_')
risers=[o for o in original if o.name.startswith('TK-FM-') and o.name.endswith('.heated_bundle')]
coolant=selected('reactor.hot_outlet_', 'reactor.cold_inlet_')
air=selected('reactor.hot_air_manifold.','reactor.cold_air_manifold.','reactor.air_ducts.','reactor.hot_air_insulation.')
walk=selected('equipment.reactor_catwalk.')
ends=[]
for ob in selected('connections.loop_','connections.air.reactor.'):
    if '.hot_outlet.' in ob.name or '.cold_inlet.' in ob.name or '.reactor.' in ob.name:
        vs=[v.co for v in ob.data.vertices]
        if '.reactor.' in ob.name:
            u=axis(135 if 'hot' in ob.name else 255)
        else:
            u=sum(vs[:96],V()).xy.normalized().to_3d()
        t=Z.cross(u)
        part=clipped(ob,[(u,7.87),(-u,-6.10),(t,1.55),(-t,1.55)])
        if part:ends.append(part)
installed=wellparts+assembly+risers+coolant+air+ends+new
def captions(sc,title,sub,foot):
    w=sc.camera.data.ortho_scale
    for y,txt,sz,c in ((.354,title,.030,navy),(.316,sub,.0165,muted),(-.355,foot,.0158,muted)):
        text(sc,-.46*w,y*w,txt,sz*w,c,'LEFT')

gas=selected('gas.station_','gas.sleeves_','reactor.absorber_plug_')
for o in selected('TK-FM-'):
    if any('.'+k in o.name for k in ('pressure','surge','offgas')):
        part=crop(o,Z,-.56)
        if part:gas.append(part)
view=setup(review('37   Rim | overview',installed+gas),'rim',(0,0,-2.84),axis(90)+Z*1.8,21.2)
def fitted(exclude=()):
    return [ob for i,c in enumerate(covers) if i not in exclude for ob in [c]+fittings[i]]
cut=[]
for ob in new+covers[1:2]+[wall,steel,lid,spider]+sleeve+selected('reactor.vessel.wall','reactor.vessel.top_flange'):
    section=clipped(ob,[(t,0),(Z,-1.36),(-Z,3.08),(u,5.95),(-u,-3.46)])
    if section:
        if ob in covers:
            section.data.materials.clear()
            section.data.materials.append(tan)
        cut.append(section)
sec=setup(review('38   Rim | outlet section',cut),'section',u*4.64-Z*2.18,t+.14*Z+.09*u,3.45)
captions(sec,'Section through the exhaust connection',
    'A short drop joins the ring to the existing hot-air duct below the annular lid.',
    'The original side opening into the duct remains open.')
text(sec,-.73,-.40,'Existing exhaust duct',.064,white)
text(sec,.885,.235,'Spider rim',.045,white)
text(sec,-.03,.073,'Drop',.05,white)
detail=setup(review('39   Rim | service lines',installed+gas),'detail',u*4.25-Z*1.74,axis(28)+Z*.95,6.5)
def stroke(sc,name,ps,m,r=.02):
    d=bpy.data.curves.new(name,'CURVE')
    d.dimensions='3D'
    d.bevel_depth=r
    d.bevel_resolution=2
    d.use_fill_caps=True
    spl=d.splines.new('POLY')
    spl.points.add(len(ps)-1)
    for q,p in zip(spl.points,ps):
        q.co=(*p,1)
    return add(sc,d,m,name)

def arrow(sc,points,m,r=.022,head=.17):
    pts=[V(p) for p in points]
    vec=(pts[-1]-pts[-2]).normalized()
    root=pts[-1]-vec*head
    stroke(sc,'Air path',pts[:-1]+[root],m,r)
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=r*2.7,radius2=0,depth=head,
        matrix=Matrix.Translation((root+pts[-1])/2)@vec.to_track_quat('Z','Y').to_matrix().to_4x4())
    d=bpy.data.meshes.new('Direction')
    bm.to_mesh(d)
    bm.free()
    add(sc,d,m,'Direction')


# Show a second radial section at an uninterrupted stretch of the rim.
radial=axis(92)
front=radial.cross(Z)
parts=[]
for ob in covers[:1]+[ring,steel,lid,spider]+selected('reactor.vessel.wall','reactor.vessel.top_flange'):
    section=clipped(ob,[(front,0),(-front,.18),(Z,-1.48),(-Z,2.36),(radial,4.625),(-radial,-3.488)],
        mat=edge if ob==steel else tan if ob in covers else None)
    if section:parts.append(section)
if stepped:
    # Rectangular outline of the older removable cassette, for comparison only.
    block=bmesh.new()
    bmesh.ops.create_cube(block,size=1,matrix=Matrix.Translation(radial*3.806-front*.09-Z*1.615)@
        Matrix.Rotation(math.radians(92),4,'Z')@Matrix.Diagonal((.636,.18,.270,1)))
    mesh=bpy.data.meshes.new('Reference cover envelope')
    block.to_mesh(mesh)
    block.free()
    mesh.materials.append(mat('Reference insulation',(.78,.66,.42)))
    parts.append(bpy.data.objects.new('Reference only | cover envelope',mesh))
w=1.56
slot=setup(review('40   Rim | intake section',parts),'intake',radial*4.05-Z*1.924,front,w)
captions(slot,'Air intake at the spider rim',
    'The orange collector spans the gap between the spider and the baffle.',
    'The tan block shows the earlier insulation envelope.' if stepped else
    'The recess in the removable insulation leaves a nominal 20 mm gap above the flat roof.')
def label(r,z,body,m=navy):
    text(slot,r-4.05,z+1.924,body,.029,m)
label(3.803,-1.595,'Removable insulation')
label(3.678,-1.942,'Spider rim',white)
label(4.475,-1.895,'Annular lid')
label(4.246,-1.630,'Collector') if stepped else label(4.219,-1.797,'Collector',navy)
label(3.735,-2.212,'Vessel wall')
label(4.018,-2.232,'Hot air')
label(4.409,-2.232,'Cold air')
label(4.244,-2.02,'Baffle',edge)
def trace(points,material):
    arrow(slot,[radial*r+Z*z+front*.03 for r,z in points],material,.007,.042)
trace([(4.013,-2.19),(4.064,-2.14),(4.085,-2.075),(4.085,-1.824)],hot)
trace([(4.407,-2.000),(4.407,-2.186)],blue)

views=[view,sec,detail,slot]
if not stepped:
    full=setup(review('41   Rim | all six covers',installed+gas+fitted()),'covered',
        (0,0,-2.18),axis(110)+Z*1.48,21.0)
    view=setup(review('42   Rim | one cover removed',installed+gas+fitted([1])),'open',
        axis(135)*2.15-Z*1.41,axis(124)+Z*1.28,13.9)
    views.extend([full,view])
active.scene=view
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type='SOLID','MATERIAL'
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=view.camera
            sp.region_3d.view_location=V((0,0,-2.40))
            sp.region_3d.view_rotation=view.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=13
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('WISTR-rim-collector.blend' if stepped else 'WISTR-covered-rim.blend')),compress=True)
for v in views:
    bpy.ops.render.render(scene=v.name,write_still=True)
