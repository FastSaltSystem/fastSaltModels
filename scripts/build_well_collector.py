"""External hot-air collector envelope study. Run after render_vessel_air_path.py."""
from pathlib import Path
import math, sys, json
import bpy, bmesh
from mathutils import Matrix, Vector as V

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/well-collector'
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
hotbox=[objects['reactor.hot_air_manifold.plenum']]+[objects['reactor.hot_air_insulation.plenum_'+n] for n in ('insulation','cladding')]
collect=bpy.data.collections.new('Well | External hot air collector')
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
def smooth(x):
    v=min(1,max(0,x))
    return v*v*(3-2*v)
def blend(a,b,t):
    return a+(b-a)*t
def profile(a):
    # Schematic outside dimensions including a drawing allowance for the jacket.
    ri,ro,lo,hi=6.095,6.835,-2.65,-1.775
    hot=abs((a-75+60)%120-60)
    f=smooth((13.9-hot)/7.6)
    lo,hi=blend(lo,-1.605,f),blend(hi,-1.225,f)
    cold=abs(a-255)
    f=smooth((25-cold)/8)
    ri,ro=blend(ri,6.07,f),blend(ro,6.325,f)
    f=smooth((15.56-cold)/1.85)
    lo,hi=blend(lo,-1.565,f),blend(hi,-1.22,f)
    ro=blend(ro,6.79,smooth((15.4-cold)/2.7))
    ri=blend(ri,6.46,smooth((22-min(a-135,495-a))/6))
    return ri,ro,lo,hi

def swept(name,loops,m):
    vs=[p for loop in loops for p in loop]
    n=len(loops[0])
    fs=[]
    for j in range(len(loops)-1):
        for off in (0,4):
            for i in range(4):
                q=off+i;k=off+(i+1)%4
                a=j*n
                fs.append((a+q,a+k,a+n+k,a+n+q))
    for start in (0,len(vs)-n):
        for i in range(4):
            k=(i+1)%4
            fs.append((start+i,start+k,start+k+4,start+i+4))
    ob=make(name,vs,fs,m)
    for i,p in enumerate(ob.data.polygons):
        if i<len(fs)-8 and i%4 in (1,3):
            p.use_smooth=True
    return ob
def cross(a,end=0):
    ri,ro,lo,hi=profile(a)
    row=[]
    for pad in (0,.052):
        for r,z in [(ri+pad,lo+pad),(ro-pad,lo+pad),(ro-pad,hi-pad),(ri+pad,hi-pad)]:
            if end:
                y=1.5155*end
                x=6.285+pad if r<6.6 else 6.625-pad
                p=axis(135)*x+axis(225)*y
            else:p=axis(a)*r
            row.append(p+z*Z)
    return row
angles=[149+i*.2 for i in range(1661)]
ring=swept('Collector | ring',[cross(149,1)]+[cross(a) for a in angles]+[cross(481,-1)],copper)
def opening(ob,a,r,z,dx,dy,dz):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(axis(a)*r+Z*z)@
                          Matrix.Rotation(math.radians(a),4,'Z')@Matrix.Diagonal((dx,dy,dz,1)))
    boolean(building,ob,bm)
def boxport(a,side):
    u=axis(a)
    t=Z.cross(u)
    def loop(y):
        return [x*u+y*t+Z*z for p in (0,.052) for x,z in
                [(6.285+p,-2.65+p),(6.625-p,-2.65+p),(6.625-p,-1.775-p),(6.285+p,-1.775-p)]]
    return swept('Collector | exhaust mouth '+str(side),[loop(side*1.4664),loop(side*1.5155)],copper)
for side in (-1,1):
    for o in hotbox:
        bm=bmesh.new()
        bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(axis(135)*6.455+axis(225)*side*1.49-2.2125*Z)@
            Matrix.Rotation(math.radians(135),4,'Z')@Matrix.Diagonal((.344,.14,.879,1)))
        boolean(building,o,bm)
    boxport(135,side)

ports=[9,98,168,219,282,340]
feeds=[]
for a in ports:
    u=axis(a);t=Z.cross(u)
    def loop(r):
        return [u*math.sqrt(r*r-y*y)+t*y+z*Z for pad in (0,.043)
                for y,z in [(-.39+pad,-2.57+pad),(.39-pad,-2.57+pad),(.39-pad,-2.065-pad),(-.39+pad,-2.065-pad)]]
    for obj,r in [(steel,4.152),(wall,5.82),(ring,6.117)]:
        opening(obj,a,r,-2.3175,.54 if obj==wall else .2,.792,.517)
    feeds.append(swept('Collector | sleeve %03d'%a,[loop(4.152),loop(6.15)],copper))
bpy.context.view_layer.update()
def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
new=list(collect.objects)
trees={o:tree(o) for o in new}
hits=[]
for o in original:
    if o.type!='MESH':continue
    b=[o.matrix_world@V(c) for c in o.bound_box]
    if any(min(v[i] for v in b)>hi or max(v[i] for v in b)<lo for i,(lo,hi) in enumerate([(-7,7),(-7,7),(-2.66,-1.20)])):continue
    tr=tree(o)
    for ob,t in trees.items():
        if t.overlap(tr):hits.append((ob.name,o.name))
bad={}
for o in new+[wall,steel]+hotbox:
    bm=bmesh.new();bm.from_mesh(o.data)
    n=sum(not e.is_manifold for e in bm.edges)
    if n:bad[o.name]=n
    bm.free()
for a,feed in zip(ports,feeds):
    u=axis(a)
    pt=4.07*u-2.3175*Z
    for o in (steel,wall,feed,ring):
        assert not o.ray_cast(pt,u,distance=2.30)[0],(o.name,a)
    assert ring.ray_cast(pt,u,distance=3.0)[0],a
for sign in (-1,1):
    d=axis(225)*sign
    pt=axis(135)*6.455-2.21*Z+d*1.37
    for ob in hotbox+new:
        assert not ob.ray_cast(pt,d,distance=.36)[0],ob.name
report=dict(scope='Collector layout only. Mesh contacts and centerline checks exclude sealing, thermal growth and flow performance.',main_envelope_m=[.74,.875],inlet_crossing_envelope_m=[.72,.345],exhaust_side_openings=2,sleeve_centerlines_checked=len(feeds),surface_contacts=hits,nonmanifold=bad,ports_deg=ports)
print(report,flush=True)
assert not bad and not hits,(bad,hits)
(OUT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')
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
view=setup(review('37   Collector | below catwalk',installed+walk),'installed',(0,0,-3.8),axis(105)+.26*Z,22.2)
captions(view,'Hot-air collector beneath the catwalk',
         'The orange ring runs outside the concrete well and enters both sides of the existing exhaust box.',
         'Layout study     /     The deck and braces are in place. Equipment above the deck and small service lines are hidden.')
opened=setup(review('38   Collector | exposed',installed),'exposed',(0,0,-3.88),axis(104)+Z*.69,23.5)
captions(opened,'Collector with the catwalk hidden',
         'The ring rises over the insulated coolant pipes and joins the exhaust box on the right.',
         'The collector passes over the blue fresh-air inlet at the back of the well.')
plan=setup(review('39   Collector | plan',new+air+coolant+ends+assembly+risers+[steel]+
    [crop(wall,Z,-2.84)]+selected('equipment.reactor_catwalk.column_')),'plan',(0,0,-2.1),Z,26.7)
plan.camera.rotation_euler=(0,0,0)
captions(plan,'Air connections around the well',
    'Six new sleeves carry air across the cold-air passage. The original hot-air connection remains in place.',
    'The well wall is cut down for visibility. The catwalk columns remain in place.')
front=axis(251)
detail=setup(review('40   Collector | inlet crossing',installed+[o for o in walk if 'expanded_panel' not in o.name]),
    'inlet',front*6.07-2.16*Z,axis(256)+Z*.11,9.9)
views=[view,opened,plan,detail]
active.scene=view
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type='SOLID','MATERIAL'
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=view.camera
            sp.region_3d.view_location=V((0,0,-4.24))
            sp.region_3d.view_rotation=view.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=13
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-well-collector.blend'),compress=True)
for v in views:
    bpy.ops.render.render(scene=v.name,write_still=True)
