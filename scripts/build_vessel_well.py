"""Generate the D-096 vessel and well directly from dimensions and interface footprints."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Vector as V, Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/f) for f in ('scripts','src','models')]
import wistr_reactor as layout
from textual_graphics.blender_detail import add_detail_argument, save_model
from textual_graphics.static_scene import SceneBuilder
from textual_graphics import reactor_geometry as geo
from textual_graphics.reactor_plugs import spider_opening, screw_passage
from textual_graphics.installation_reactor import resize_nozzles
from textual_graphics.installation_utilities import cut, polar
from vessel_interface import GROUPS, INPUT, category
import contoured_baffle as contour
import well_passages
import well_geometry
import fin_geometry
from plant_geometry import group, fitted_view

D = bpy.data
Z = V((0,0,1))
# Intermediate radii used when adapting the original shell to the D-096 envelope.
STEEL = 5.40
WELL = STEEL+.012+.22
OUTSIDE = WELL+.40
TERMINAL = 6.25


def structure():
    b = SceneBuilder()
    d = layout.dimensions()
    geo.palette(b)
    geo.build_supports(b,layout,d,vessel_only=True)
    geo.build_well(b,layout,d)
    geo.build_vessel(b,layout,d)
    geo.build_spider(b,layout,d)
    p = layout.ABSORBER_PLUG
    cx, seat = p['centre_radius'], d['top_z']
    ring = D.objects['reactor.spider.outer_ring']
    for i in range(6):
        root = b.assembly(f'plug_{i}', 'Tools',angle=i*60)
        roof = b.assembly(f'roof_{i}', 'Tools',angle=i*60)
        roof.parent = b.assemblies['reactor.spider']
        spider_opening(b,p,root,roof,ring,cx,seat)
        for index in range(p['bolt_count']):
            screw_passage(b,p,roof,ring,cx,0,seat,index)

    geo.triangulate_shell(D.objects["reactor.vessel.wall"])
    datum = b.assembly('placement','Datum',(0,0,-8.32),45)
    for root in b.assemblies.values():
        if root!=datum and root.parent is None:
            root.parent = datum
    bpy.context.view_layer.update()
    resize_nozzles(dict(bore=1.425,wall=.025,bare_od=1.475))
    bpy.context.view_layer.update()
    plate = D.objects['reactor.vessel.bottom_plate']
    top = max((plate.matrix_world@V(v)).z for v in plate.bound_box)
    tap = V(polar(2.90,45,top))
    tools = b.assembly('utilities.penetrations','Utility tools')
    cut(b,'vessel_bottom',tools,[(tap.x,tap.y,top+.10),(tap.x,tap.y,top-.18)],.027,[plate])
    cut(b,'baffle_floor',tools,[(tap.x,tap.y,top-.1),(tap.x,tap.y,-8.75)],.09,
        [D.objects['reactor.baffle.floor_sheet']])


def freeze_structure():
    """Evaluate cut tools and place the solids in the common plant coordinate frame."""
    before = bpy.context.scene
    scene = D.scenes.new('Vessel construction')
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    parts = {}
    for ob in list(before.objects):
        n = ob.name
        if ob.type!='MESH' or not category(n) or ob.hide_render:
            continue
        mesh = D.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
        mesh.transform(ob.matrix_world)
        c = ob.users_collection[0].name
        vv = mesh.vertices
        if c=='Side connections':
            u = sum((v.co for v in vv),V()).xy.normalized().to_3d()
            end = max(v.co.dot(u) for v in vv)+(.01 if n.endswith('flange') else 0)
            for v in vv:
                if v.co.dot(u)>5:
                    v.co+=u*(TERMINAL-end)
        elif c in ('Concrete well','Cooling air baffle'):
            for v in vv:
                if v.co.xy.length>(4.11 if c=='Concrete well' else 3.48):
                    v.co.xy=v.co.xy.normalized()*(OUTSIDE if c=='Concrete well' else STEEL)
        mesh.update()
        parts[n] = D.objects.new(n,mesh)
        scene.collection.objects.link(parts[n])
    bpy.context.window.scene = scene
    D.scenes.remove(before)
    D.orphans_purge(do_recursive=True)
    for n,ob in parts.items():
        ob.name = n
    for name in ('vessel','hot','cold','concrete'):
        D.materials[name].name = name+'.001'
    bpy.context.view_layer.update()
    return scene


def finish(name,color):
    mat = D.materials.new(name)
    mat.diffuse_color = (*color,1)
    if bpy.app.version<(5,0,0):
        mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=mat.diffuse_color
    return mat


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
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation((Matrix.Rotation(math.radians(135),3,"Z")@V((1,0,0)))*4.65-Z*2.09)@
        Matrix.Rotation(math.radians(135),4,'Z')@Matrix.Diagonal((.4442,.5402,.48,1)))
    contour.boolean(scene,lid,bm)
    for v in lid.data.vertices:
        if abs(v.co.xy.length-WELL)<.001:
            v.co.xy=v.co.xy.normalized()*5.10
    lid.data.update()


def complete(scene,profiles):
    objects = scene.objects
    concrete = objects['reactor.well.wall']
    concrete.active_material = finish('Well | concrete',(.57,.51,.426))
    steel = objects['reactor.baffle.vertical_sheet']
    steel.active_material = finish('Baffle | steel',(.214,.345,.444))
    closure(scene,steel.active_material)
    floor = objects['reactor.well.floor']
    for v in floor.data.vertices:
        v.co.xy=v.co.xy.normalized()*5.5
    floor.data.update()
    wall = objects['reactor.vessel.wall']
    top = max(v.co.xy.length for v in wall.data.vertices)+contour.GAP
    contour.shape_sheet(scene,steel,objects['reactor.baffle.floor_sheet'],profiles['tank_radius_m'],top)
    contour.cut_profiles(scene,steel,profiles['inner'])
    well_passages.revise(scene,recess=False)
    routes = [dict(wall_angle=a,z=-3.63) for a in (87,119,207,239,327,359)]
    sheet,_ = well_geometry.outer_shells(scene,concrete,well_passages.FLOOR,routes)
    well_geometry.cut_slots(scene,sheet,profiles['outer'])
    amber = fin_geometry.material('Fin highlight | amber',(.81,.29,.046))
    stats = {}
    fin_geometry.fin_bank(scene,wall,list(profiles['fin_pad_limits'].values()),amber,[],stats)
    # No equipment is present in this build. Keep installation clearance results
    # in the equipment study, where those comparisons are actually performed.
    for bank in stats.values():
        for key in ('skipped_segments','excluded_near','remaining_mesh_contacts'):
            bank.pop(key)
    return stats


# Preserve D-096 selection IDs, including the original Blender primitive IDs.
MESH_NAMES = {
    **{f'reactor.vessel_support_{i}.pedestal':f'Cylinder.{1283+i}' for i in range(1,13)},
    'reactor.vessel.bottom_plate':'Cylinder.1297', 'reactor.well.floor':'Cylinder.836',
    'reactor.well.wall':'Well | low inlet.015', 'reactor.baffle.floor_sheet':'reactor.baffle.floor_sheet.005',
    'reactor.baffle.vertical_sheet':'Contoured steel sheet.013',
    'reactor.baffle.outer_sheet':'Outer steel | return turn.025',
    'reactor.air_annulus_lid.closure':'reactor.air_annulus_lid.closure.003',
    'reactor.vessel.fins.lower':'lower', 'reactor.vessel.fins.upper':'upper',
}


def organize(scene):
    D.orphans_purge(do_recursive=True)
    groups = {key:group(key) for key in GROUPS}
    for ob in list(scene.objects):
        n = ob.name
        key = category(n)
        assert key and ob.type=='MESH', n
        ob.name = n+('.001' if key in ('Vessel | Fins','Well | Outer baffle') else '.002')
        ob.data.name = MESH_NAMES.get(n,n+'.001')
        ob['vessel_finish'] = ob.active_material.name
        groups[key].objects.link(ob)
    return groups


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only',action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = ROOT/'outputs/vessel-well'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
profiles = json.loads(INPUT.read_text())
structure()
scene = freeze_structure()
stats = complete(scene,profiles)
groups = organize(scene)
counts = {k:len(g.objects) for k,g in groups.items()}
print('VESSEL',counts,stats,flush=True)
report = dict(collections=counts,objects=sum(counts.values()),fins=stats,
              interfaces={k:len(profiles[k]) for k in ('inner','outer','fin_pad_limits')})
(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
shots = []
vessel = [g for k,g in groups.items() if k.startswith('Vessel')]
well = [g for k,g in groups.items() if k.startswith('Well')]
fitted_view(shots,'01 | Vessel and well','structure',vessel+well,(.54,-1,.79),1580)
fitted_view(shots,'02 | Vessel','vessel',vessel,(.54,-1,.55),1580)
fitted_view(shots,'03 | Well','well',well,(.54,-1,1.25),1580)
fitted_view(shots,'04 | Supports','supports',[groups['Vessel | Supports']],(.35,-1,.68))
fitted_view(shots,'05 | Spider','spider',[groups['Vessel | Spider']],(0,0,1),1650)
# The near clipping plane cuts the view only. No section meshes enter the model.
direction = V((.45,-1,.22)).normalized()
fitted_view(shots,'06 | Section','section',vessel+well,direction,1540)
cam = shots[-1][0].camera
cam.location = V((0,0,-5.45))+direction*145
cam.data.clip_start = 144.95
cam.data.ortho_scale = 15.8
for sc,key in shots:
    if key in ('structure','vessel','well'):
        sc.camera.data.ortho_scale = 17.7
    if key=='supports':
        sc.camera.data.ortho_scale = 8.4
win.scene = shots[0][0]
D.scenes.remove(scene)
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
save_model(out/'WISTR-vessel-well.blend',args.detail,intermediate=True)
if not args.build_only:
    for sc,key in shots:
        win.scene = sc
        sc.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
