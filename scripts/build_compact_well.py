"""Smaller concrete well around the covered rim model. Run after build_rim_collector.py."""
from pathlib import Path
import math, sys, json
import bpy, bmesh
from mathutils import Matrix, Vector as V

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/compact-well'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/covered-rim/WISTR-covered-rim.blend'),load_ui=False)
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

wall=objects['reactor.well.wall']
floor=objects['reactor.well.floor']
steel=objects['reactor.baffle.vertical_sheet']
lid=objects['reactor.air_annulus_lid.closure']
cold=objects['reactor.cold_air_manifold.sealed_sleeve']
old_inner=max(v.co.xy.length for v in lid.data.vertices)
old_outer=max(v.co.xy.length for v in wall.data.vertices)
ri=5.10
ro=ri+round(old_outer-old_inner,3)
segments=256
# Rebuild the wall so the openings stay round and in line with the original pipes.
verts=[]
faces=[]
for i in range(segments):
    u=axis((i+.33)*360/segments)
    for r,z in [(ri,-8.8),(ro,-8.8),(ro,-1.90),(ri,-1.90)]:
        verts.append(u*r+z*Z)
    for j in range(4):
        a,b=4*i,4*((i+1)%segments)
        k=(j+1)%4
        faces.append((a+j,b+j,b+k,a+k))
mesh=bpy.data.meshes.new('Well | smaller diameter')
mesh.from_pydata(verts,[],faces)
mesh.materials.append(wall.data.materials[0])
mesh.update()
wall.data=mesh
# Keep the ports in the original annular lid fixed.
for o in (floor,lid,cold):
    o.data=o.data.copy()
    for v in o.data.vertices:
        p=v.co
        if o==floor:
            p.xy=p.xy.normalized()*ro
        elif abs(p.xy.length-old_inner)<.001:
            if o==lid:
                p.xy=p.xy.normalized()*ri
            else:
                u=axis(255)
                p+=u*(math.sqrt(ri*ri-p.dot(Z.cross(u))**2)-p.dot(u))
    o.data.update()
routes=json.loads((ROOT/'outputs/fuel-pairs/routes.json').read_text())['pairs']
assert len(routes)==6
ports=[]
def bore(deg,z,r):
    u=axis(deg)
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=96,radius1=r,radius2=r,depth=1.55,
        matrix=Matrix.Translation(u*(ri+.14)+Z*z)@u.to_track_quat('Z','Y').to_matrix().to_4x4())
    boolean(building,wall,bm)
    ports.append((deg,z))
for a in (45,165,285):
    bore(a,-4.59,.77)
    bore(a+30,-2.82,.77)
bore(45,-8.70,.09)
for a,dy,dz in [(135,2.93,1.31),(255,2.83,1.12)]:
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(axis(a)*ri-Z*2.77)@
        Matrix.Rotation(math.radians(a),4,'Z')@Matrix.Diagonal((1.55,dy,dz,1)))
    boolean(building,wall,bm)
    ports.append((a,-2.77))
for row in routes:
    bore(row['wall_angle'],row['z'],.145)
bpy.context.view_layer.update()
for a,z in ports:
    assert not wall.ray_cast(axis(a)*(ri-.5)+Z*z,axis(a),distance=1.3)[0],(a,z)
def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def contacts(subjects):
    checks=[(o,tree(o)) for o in subjects]
    hits=[]
    for o in objects:
        if o.type!='MESH' or not o.data.vertices:continue
        corners=[o.matrix_world@V(p) for p in o.bound_box]
        if any(min(v[i] for v in corners)>hi or max(v[i] for v in corners)<lo for i,(lo,hi) in
               enumerate([(-6.6,6.6),(-6.6,6.6),(-9.11,-1.89)])):continue
        other=tree(o)
        for obj,tr in checks:
            if obj!=o and tr.overlap(other): hits.append((obj.name,o.name))
    return hits
hits=contacts([wall,lid,cold,floor])
def watertight(ob):
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    ok=all(e.is_manifold for e in bm.edges)
    bm.free()
    return ok
bad=[o.name for o in [wall,lid,cold,floor] if not watertight(o)]
# Conservative radius including the polygon chord and the outer face of the baffle.
limit=max(v.co.xy.length for ob in (steel,objects['reactor.baffle.floor_sheet']) for v in ob.data.vertices)
gap=ri*math.cos(math.pi/segments)-limit
assert gap>=.25
report=dict(inside_radius_m=ri,outside_radius_m=ro,previous_radius_m=old_inner,
    baffle_max_radius_m=limit,minimum_radial_gap_lower_bound_m=gap,
    open_centerlines=len(ports),surface_contacts=hits,nonmanifold=bad)
print(report,flush=True)
(OUT/'fit.json').write_text(json.dumps(report,indent=2)+'\n')

allowed=[(floor,objects['building.structure.lower_slab']),(wall,floor),(wall,lid),
         (lid,steel),(cold,objects['reactor.cold_air_manifold.plenum']),
         (lid,objects['Rim collector | annular intake'])]
expected={frozenset((a.name,b.name)) for a,b in allowed}
assert not bad and all(frozenset(pair) in expected for pair in hits)
# Update the detached cutaway copies at the collector outlet.
sec=bpy.data.scenes['38   Rim | outlet section']
u=axis(135)
for o in (wall,lid):
    old=next(x for x in sec.objects if x.name.startswith('View '+o.name))
    sec.collection.objects.unlink(old)
    sec.collection.objects.link(clipped(o,[(Z.cross(u),0),(Z,-1.36),(-Z,3.08),(u,5.95),(-u,-3.46)]))
for sc in bpy.data.scenes:
    if sc.name[:2] in ('37','38','39','40','41','42'):
        sc.render.filepath=str(OUT/Path(sc.render.filepath).name)
        sc.render.resolution_percentage=50 if '--draft' in sys.argv else 100
        sc.cycles.samples=4 if '--draft' in sys.argv else 12
def tanks_at(z):
    tanks=[o for o in objects if o.type=='MESH' and o.name.startswith('TK-FM-')
           and o.name.split('.')[1].startswith(('mount','air','floor','lid','edge','back','outer','band','partition'))]
    return [o for o in tanks if min((o.matrix_world@v.co).z for v in o.data.vertices)<z]
def crop_all(obs,planes):
    return [part for o in obs if (part:=clipped(o,planes))]
shell=objects['reactor.vessel.wall']
under=[o for o in objects if o.name.startswith(('reactor.vessel.bottom_plate','reactor.vessel_support_',
       'reactor.vessel_absorber_support_','reactor.baffle.floor_sheet')) and o.type=='MESH']
z=-6.05
parts=[floor]+under+crop_all([wall,steel,shell]+tanks_at(z),[(Z,z)])
view=setup(review('43   Well | plan',parts),'plan',(0,0,z),Z,20.8)
view.camera.rotation_euler=(0,0,0)
def captions(sc,title,sub,foot):
    w=sc.camera.data.ortho_scale
    for y,txt,sz,c in ((.354,title,.030,navy),(.316,sub,.0165,muted),(-.355,foot,.0158,muted)):
        text(sc,-.46*w,y*w,txt,sz*w,c,'LEFT')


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


captions(view,'Concrete well around the six tanks',
    'The dashed line marks the previous outside wall. The concrete wall moved inward by 532 mm.',
    'Section through the tank bodies. The smallest radial gap to the baffle exceeds 929 mm across all elevations.')
def line(xys,m=navy,r=.014):
    ob=stroke(view,'Plan mark',[V((x,y,-.58)) for x,y in xys],m,r)
    ob.parent=view.camera
def dot(a,r):
    p=axis(a)*r
    return p.x,p.y
for a in range(0,360,6):
    line([dot(a+i*.75,old_outer) for i in range(5)],muted,.015)
for a,x,y,r,tag,dim in [
    (141,-6.58,3.15,5.31,'Concrete wall','400 mm thick'),
    (208,-6.58,-3.0,4.16,'Steel baffle','Outside edge'),
    (21,6.58,3.12,4.63,'Air gap','~930 mm here'),
    (-30,6.58,-3.0,5.10,'Inside diameter','10.20 m')]:
    sign=1 if x>0 else -1
    anchor='LEFT' if x>0 else 'RIGHT'
    line([dot(a,r),(x-.28*sign,y),(x-.09*sign,y)])
    px,py=dot(a,r)
    line([(px-.003,py),(px+.003,py)],hot,.06)
    text(view,x,y+.23,tag,.355,navy,anchor)
    text(view,x,y-.20,dim,.303,muted,anchor)
text(view,0,0,'Reactor vessel',.395,white)
for o in view.objects:
    if o.parent==view.camera:o.hide_set(False)
# Remove only the front of the concrete and steel in this review scene.
front=axis(184)
base=bpy.data.scenes['37   Rim | overview']
show=[o for o in base.objects if o.type=='MESH' and o not in (wall,steel,lid)
      and (not o.name.startswith(('reactor.hot_outlet_','reactor.cold_inlet_','View connections.loop_'))
           or sum(v.co.dot(front) for v in o.data.vertices)<0)]
show+=tanks_at(-2.0)+under+[clipped(wall,[(front,-.5)]),clipped(steel,[(front,2.0)]),clipped(lid,[(front,-.5)])]
oblique=setup(review('44   Well | cutaway',list(dict.fromkeys(show))),'cutaway',
    (0,0,-4.45),front+.40*Z,20.5)
views=[view,oblique,sec,bpy.data.scenes['41   Rim | all six covers'],base,bpy.data.scenes['42   Rim | one cover removed']]
active.scene=view
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type='SOLID','MATERIAL'
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=view.camera
            sp.region_3d.view_location=V((0,0,-6.05))
            sp.region_3d.view_rotation=view.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=13
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-compact-well.blend'),compress=True)
for v in views:
    bpy.ops.render.render(scene=v.name,write_still=True)
