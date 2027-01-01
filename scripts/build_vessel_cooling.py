"""Build the vessel-cooling equipment around the independently built D-096 structure."""
import argparse
import json
import math
from math import sin, cos, radians, sqrt
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/f) for f in ('scripts','src','models')]
import wistr_reactor as layout
from absorber_layout import ORIGIN_Z, ROTATION
from textual_graphics.blender_detail import add_detail_argument, save_model
from textual_graphics.static_scene import SceneBuilder
from textual_graphics import reactor_geometry as geo
from textual_graphics.reactor_air import build_air_system
from textual_graphics.installation_utilities import cut, polar
from plant_geometry import group, geom, mat, smooth, sweep, fitted_view
from building_interface import INLET, EXHAUST
from storage_installation import append_groups
from cooling_interface import GROUPS, DUCTS, SLEEVE, category
from vessel_interface import INPUT, GROUPS as STRUCTURE
from cover_envelopes import make, mat as finish
from well_geometry import axis, ri, inlet_z
from contoured_baffle import boolean
import contoured_baffle as contour
import fin_geometry
import well_geometry
import well_passages

D = bpy.data
Z = Vector((0,0,1))
WELL = contour.TOP_R+.012+.22


def sources(top):
    """Build the original local fittings and divider, then apply the vessel datum."""
    b = SceneBuilder()
    d = layout.dimensions()
    geo.palette(b)
    geo.build_baffle(b,layout,d)
    q = build_air_system(b,layout,d,ports_only=True)
    datum = b.assembly('placement','Datum',(0,0,ORIGIN_Z),ROTATION)
    for root in b.assemblies.values():
        if root!=datum and root.parent is None:
            root.parent = datum
    tap = Vector(polar(2.90,45,top))
    tools = b.assembly('utilities.penetrations','Utility tools')
    cut(b,'baffle_floor',tools,[(tap.x,tap.y,top-.1),(tap.x,tap.y,-8.75)],.09,
        [D.objects['reactor.baffle.floor_sheet']])
    b.material('rail','#768895',metallic=.5,roughness=.28)
    root = b.assembly('connections.air','Air distribution')
    rotation = radians(ROTATION)
    r = layout.AIR_SYSTEM['duct_diameter']/2
    for kind,service in [('hot','hot'),('fresh','cold')]:
        port = q['ports'][service]
        x,y,z = port['point']
        dx,dy,_ = port['direction']
        direction = Vector((dx*cos(rotation)-dy*sin(rotation), dx*sin(rotation)+dy*cos(rotation),0))
        flange = b.annulus('reactor.'+kind+'_disconnect',root,r,r+.10,0,.10,'rail',steps=48)
        flange.location = (x*cos(rotation)-y*sin(rotation), x*sin(rotation)+y*cos(rotation), z+ORIGIN_Z)
        flange.rotation_euler = direction.to_track_quat('Z','Y').to_euler()
    bpy.context.view_layer.update()


def fit_duct(n,verts):
    hot='hot' in n
    u=contour.axis(EXHAUST[0] if hot else INLET[0])
    t=Z.cross(u)
    for v in verts:
        x,y=v.co.dot(u),v.co.dot(t)
        if 'stub' in n:
            if x<6.7:
                v.co+=u*(6.77-6.2536)
            continue
        # Keep the duct bore round and narrow the outside edges of the box.
        y2=y if abs(y)<1.2 else (1 if y>0 else -1)*(1.2+(abs(y)-1.2)*.45)
        if 'sleeve' in n:
            r=contour.TOP_R if hot else WELL
            x2=sqrt(r*r-y2*y2) if x<4.7 else x+6.18-4.8536
        else:
            x2=x+(6.18-4.8536 if x<5.6 else 6.77-6.2536)
        v.co+=u*(x2-x)+t*(y2-y)


def bake(source,scene):
    dg = bpy.context.evaluated_depsgraph_get()
    parts = {}
    for ob in list(source.objects):
        if ob.type!='MESH' or not category(ob.name):
            continue
        mesh = D.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
        mesh.transform(ob.matrix_world)
        tag = ob.users_collection[0].name
        if tag in ('Air collectors','Air ducts'):
            fit_duct(ob.name,mesh.vertices)
        elif tag=='Cooling air baffle':
            for v in mesh.vertices:
                if v.co.xy.length>3.48:
                    v.co.xy=v.co.xy.normalized()*contour.TOP_R
        mesh.update()
        obj = D.objects.new('tmp',mesh)
        if tag!='Cooling air baffle':
            obj['group'] = tag
            obj['source_id'] = ob.name
        scene.collection.objects.link(obj)
        parts[ob.name] = obj
    bpy.context.window.scene = scene
    D.scenes.remove(source)
    D.orphans_purge(do_recursive=True)
    for name,ob in parts.items():
        ob.name = name
    bpy.context.view_layer.update()


def closure(scene,metal):
    vertices, faces = [], []
    for i in range(256):
        u = contour.axis((i+.33)*360/256)
        vertices.extend(u*r+Z*z for r,z in [(4.022,-1.948),(WELL,-1.948),(WELL,-1.94),(4.022,-1.94)])
        for j in range(4):
            k,a,b = (j+1)%4,4*i,4*((i+1)%256)
            faces.append((a+j,b+j,b+k,a+k))
    mesh = D.meshes.new('Annular closure')
    mesh.from_pydata(vertices,[],faces)
    mesh.materials.append(metal)
    mesh.update()
    lid = D.objects.new('reactor.air_annulus_lid.closure',mesh)
    scene.collection.objects.link(lid)

    def slot(angle,r,size):
        u = contour.axis(angle)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm,size=1.)
        for v in bm.verts:
            x,y,h = v.co
            v.co=u*(x*size[0])+Z.cross(u)*(y*size[1])+Z*(h*size[2])
        bm.transform(Matrix.Translation(u*r-1.94*Z))
        contour.boolean(scene,lid,bm)
    for angle in (61.5,111.3,181.5,231.3,301.5,351.3):
        slot(angle,4.57,(.41,.46,.4))
    for theta in (165,285,45):
        for sign in (-1,1):
            slot(theta+sign*20.4,4.73,(.36,.135,.16))
    for v in lid.data.vertices:
        if v.co.xy.length<4.10:
            v.co.xy=v.co.xy.normalized()*4.15164
    lid.data.update()
    bm = bmesh.new()
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation((Matrix.Rotation(math.radians(135),3,"Z")@Vector((1,0,0)))*4.65-Z*2.09)@
        Matrix.Rotation(math.radians(135),4,'Z')@Matrix.Diagonal((.4442,.5402,.48,1)))
    contour.boolean(scene,lid,bm)
    for v in lid.data.vertices:
        if abs(v.co.xy.length-WELL)<.001:
            v.co.xy=v.co.xy.normalized()*ri
    lid.data.update()


def complete(scene,profiles):
    objects = scene.objects
    steel = objects['reactor.baffle.vertical_sheet']
    steel.active_material = finish('Baffle | steel',(.214,.345,.444))
    closure(scene,steel.active_material)
    wall = objects['reactor.vessel.wall']
    top = max(v.co.xy.length for v in wall.data.vertices)+contour.GAP
    contour.shape_sheet(scene,steel,objects['reactor.baffle.floor_sheet'],profiles['tank_radius_m'],top)
    contour.cut_profiles(scene,steel,profiles['inner'])
    well_passages.lower_turn(scene)
    sheet = well_geometry.return_baffle(scene,well_passages.FLOOR)
    well_geometry.cut_slots(scene,sheet,profiles['outer'])
    amber = fin_geometry.material('Fin highlight | amber',(.81,.29,.046))
    stats = {}
    fin_geometry.fin_bank(scene,wall,list(profiles['fin_pad_limits'].values()),amber,[],stats)
    # Fuel tanks and their services are absent. Keep installation clearance results
    # in the equipment study, where those comparisons are actually performed.
    for bank in stats.values():
        for key in ('skipped_segments','excluded_near','remaining_mesh_contacts'):
            bank.pop(key)
    return stats


def collector(building):
    objects = building.objects
    collect = building.collection
    copper = finish('Collector jacket',(.87,.255,.046))
    lid=objects['reactor.air_annulus_lid.closure']
    spider=objects['reactor.spider.outer_ring']
    sleeve=[objects['reactor.hot_air_manifold.sealed_sleeve']]+[
        objects['reactor.hot_air_insulation.sleeve_'+n] for n in ('insulation','cladding')]
    seat=max(v.co.z for v in spider.data.vertices)
    deck=max(v.co.z for v in lid.data.vertices)
    rim=max(v.co.xy.length for v in spider.data.vertices)
    baffle_r=4.15164

    # Cut the three pipe crossings before the rectangular collector port.
    for layer in sleeve:
        bm=bmesh.new()
        for x,y in SLEEVE.values():
            bmesh.ops.create_cone(bm,cap_ends=True,segments=36,radius1=.023,radius2=.023,
                depth=1.7,matrix=Matrix.Translation((x,y,-2.77)))
        boolean(building,layer,bm)
    cold=objects['reactor.cold_air_manifold.sealed_sleeve']
    u=axis(INLET[0])
    for v in cold.data.vertices:
        p=v.co
        if abs(p.xy.length-WELL)<.001:
            p+=u*(sqrt(ri*ri-p.dot(Z.cross(u))**2)-p.dot(u))
    cold.data.update()
    assert inlet_z==INLET[1]
    for ob in objects:
        if category(ob.name)=='Cooling | Inlet fittings':
            ob.data.transform(Matrix.Translation(Z*(inlet_z+2.77)))
            ob.data.update()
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
        return make(collect,name,[v for row in rows for v in row],faces,copper)

    # Inverted U section open between the edge of the spider and the baffle.
    # Use a level roof over the rising passage.
    rows=[]
    for i in range(512):
        a=360*i/512
        f=max(0,min(1,(9-abs(a-135))/4.2))
        outer=4.34+.65*f*f*(3-2*f)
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
    for ob in sleeve:
        opening(ob,.4442,.5402,-2.09,.48)
    rows=[]
    for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]:
        rows.append([u*(4.65+i*x)+t*(j*y)+Z*z for x,y,z in
            [(.222,.270,deck),(.207,.255,deck),(.207,.255,-2.245),(.222,.270,-2.245)]])
    shell('Rim collector | connection to exhaust',rows)


def box(c,n,xyz,sz,m,bev=0):
    pts=[(i*sz[0]/2,j*sz[1]/2,k*sz[2]/2) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    ob=geom(c,n,pts,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
    ob.location=xyz
    if bev:
        mod=ob.modifiers.new('Soft edges','BEVEL')
        mod.width,mod.segments=bev,3
    return ob


def radial(deg,r,z):
    a=math.radians(deg)
    return (r*cos(a),r*sin(a),z)


def ducts(air, exmat):
    fresh = mat('Outside air','22bbae')
    metal = mat('Couplings','b8ccd2')
    steel = mat('Support trim','334d60')
    pale = mat('Intake louvres','c7e0e1')


    def duct(name, pts, radius, material, bend=1.7):
        ob = sweep(air, name, smooth(pts, bend), radius, material)
        ob['outside_envelope_m'] = 2*radius
        ob['layout_only'] = True


    def band(c,pt,d,r,w=.115,m=metal):
        vec=Vector(d).normalized()*w/2
        return sweep(c,'Jacket band',[Vector(pt)-vec,Vector(pt)+vec],r,m,40)
    # Align with the two openings in the standalone building.
    u = Vector(radial(INLET[0], 1, 0))
    z0 = Vector((0, 0, INLET[1]))
    def point(r):return u*r+z0
    duct('Direct inlet', [point(7.3536),point(23.0)], 1., fresh)
    for t in [8.05,13,17.5,20.1,21.24,22.72]:band(air,point(t),u,1.045)
    def louvre(name,t,z,sz,m):
        ob=box(air,name,point(t)+Vector((0,0,z)),sz,m,.028)
        ob.rotation_euler.z=math.radians(INLET[0])
    louvre('Outside intake | weather hood',23.23,0,(.54,2.54,2.5),fresh)
    louvre('Intake face',23.52,0,(.08,2.30,2.24),steel)
    for i in range(-4,5):louvre('Intake blade',23.62,i*.24,(.18,2.23,.068),pale)

    exZ = EXHAUST[1]
    exPath=[radial(EXHAUST[0],7.31,-2.77),radial(EXHAUST[0],8.30,-2.77),(-9.55,5.37,-2.77),(-9.55,5.37,exZ),(-12.90,12.90,exZ),radial(EXHAUST[0],27,exZ)]
    duct('Raised exhaust', exPath, 1.101, exmat, 1.37)
    # Preserve the established labels of the exhaust bands.
    a,b=map(Vector,exPath[3:5])
    direction=(b-a).normalized()
    bands = [band(air,a+direction*distance,direction,1.135) for distance in (1.92,5.86)]
    for distance in (21.24,24.35):
        bands.append(band(air,radial(EXHAUST[0],distance,exZ),radial(EXHAUST[0],1,0),1.135))

    for i, ob in enumerate(bands, 34):
        ob.data.name = ob.name = f'Jacket band.{i:03}'
    white = mat('Flow arrows','fffef0')
    def mark(c,n,a,b,r,t=.5):
        # A thin arrow follows the outer jacket surface, visible in plan.
        axis=(Vector(b)-Vector(a)).normalized()
        y=Vector((0,0,1)).cross(axis).normalized()
        z=axis.cross(y)
        p=Vector(a).lerp(Vector(b),t)
        verts=[]
        for x,v in [(-1,-.16),(-1,.16),(.06,.16),(.06,.52),(1,0),(.06,-.52),(.06,-.16)]:
            verts.append(p+axis*x+y*v+z*math.sqrt((r+.055)**2-v**2))
        geom(c,n,verts,[(6,2,1,0),(6,4,2),(2,4,3),(5,4,6)],white)

    mark(air,'Outside to well',point(19.7),point(17.65),1)
    mark(air,'Well to stack',exPath[3],exPath[4],1.101,.62)


# Selection labels are part of the installed D-096 comparison.
MESH_NAMES = {
    'reactor.baffle.floor_sheet':'reactor.baffle.floor_sheet.005',
    'reactor.baffle.vertical_sheet':'Contoured steel sheet.013',
    'reactor.baffle.outer_sheet':'Outer steel | return turn.025',
    'reactor.air_annulus_lid.closure':'reactor.air_annulus_lid.closure.003',
    'reactor.vessel.fins.lower':'lower', 'reactor.vessel.fins.upper':'upper',
    'reactor.hot_air_manifold.sealed_sleeve':'reactor.hot_air_manifold.sealed_sleeve.004',
    'Rim collector | connection to exhaust':'Rim collector | connection to exhaust',
}


def organize(scene):
    D.orphans_purge(do_recursive=True)
    groups = {key:group(key) for key in GROUPS}
    for ob in scene.objects:
        key = category(ob.name)
        if key:
            groups[key].objects.link(ob)
            if key not in DUCTS or ob.name.startswith('connections.'):
                name = ob.name
                ob.name += '.001' if key in ('Cooling | Fins','Cooling | Outer baffle','Cooling | Rim collector') else '.002'
                suffix = '.003' if name.startswith(('reactor.air_ducts.cold_', 'connections.air.reactor.fresh',
                                                      'reactor.cold_air_manifold.plenum')) else '.001'
                ob.data.name = MESH_NAMES.get(name,name+suffix)
            ob['cooling_finish'] = 'steel' if '_stub_flange' in ob.name else ob.active_material.name
    return groups


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = ROOT/'outputs/vessel-cooling'
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
source = win.scene

context = dict(zip(STRUCTURE,append_groups(ROOT/'outputs/vessel-well/WISTR-vessel-well-full.blend', STRUCTURE), strict=True))
# Keep the installed structure as shared context for views and fin attachment.
# Strip the installation suffix only while calling the original geometry routines.
scenario = D.scenes.new('Assembly')
for c in context.values():
    scenario.collection.children.link(c)
    for ob in c.objects:
        ob.name = ob.name.removesuffix('.002')
plate = D.objects['reactor.vessel.bottom_plate']
sources(max(v.co.z for v in plate.data.vertices))
bake(source,scenario)
profiles = json.loads(INPUT.read_text())
stats = complete(scenario,profiles)
collector(scenario)
D.materials['air_cladding'].name='air_cladding.014'
D.materials['air_insulation'].name='air_insulation.014'
exmat=D.materials['air_cladding.014'].copy()
exmat.name='air_cladding.012'
ducts(scenario.collection,exmat)
for c in context.values():
    for ob in c.objects:
        ob.name += '.002'
groups = organize(scenario)
counts = {key:len(c.objects) for key,c in groups.items()}
print('COOLING',counts,flush=True)
assert sum(counts.values())==49,counts
assert sum(len(c.objects) for c in context.values())==61
(out/'checks.json').write_text(json.dumps(dict(collections=counts,objects=sum(counts.values()),
    context_objects=61,fins=stats,service_openings=len(SLEEVE),
    interfaces={k:len(profiles[k]) for k in ('inner','outer','fin_pad_limits')}),indent=2)+'\n')
shots = []
structure = list(context.values())
cooling = list(groups.values())
fitted_view(shots,'01 | Vessel cooling','overview',structure+cooling,(-1,-.55,.62))
fitted_view(shots,'02 | Fins','fins',structure[:-1]+[groups['Cooling | Fins']],(.5,-1,.43))
# Cut the camera only to expose the concentric shells and lower opening.
eye = Vector((.55,-1,.70)).normalized()
fitted_view(shots,'03 | Baffles and divider','baffles',cooling[1:5],eye,1550)
cam = shots[-1][0].camera
cam.location = Vector((0,0,-5.3))+eye*145
cam.data.clip_start = 144.95
cam.data.ortho_scale = 16.9
fitted_view(shots,'04 | Bottom turn','bottom',cooling[:4]+[context['Vessel | Supports']],(.47,-1,-1.45),1550)
fitted_view(shots,'05 | Rim collector and exhaust','collector',cooling[4:6]+[groups['Cooling | Exhaust fittings']],(-1,.13,.61))
eye=Vector((.45,-1,.22)).normalized()
fitted_view(shots,'06 | Vessel cooling section','section',structure+cooling[:-2],eye,1550)
cam=shots[-1][0].camera
cam.location=Vector((0,0,-5.45))+eye*145
cam.data.clip_start=144.95
cam.data.ortho_scale=15.8
win.scene = shots[0][0]
D.scenes.remove(scenario)
D.orphans_purge(do_recursive=True)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.clip_end = 600
        sp.use_local_camera = False
        sp.shading.type = 'SOLID'
        sp.shading.color_type = 'MATERIAL'
        sp.region_3d.view_location = (0,0,-5)
        sp.region_3d.view_distance = 15
        sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
save_model(out/'WISTR-vessel-cooling.blend',args.detail,intermediate=True)
if not args.build_only:
    for sc,key in shots:
        win.scene = sc
        sc.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
