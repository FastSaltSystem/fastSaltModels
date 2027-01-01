"""Build the D-096 reactor building and structure with no input scenes."""
import argparse
import json
import math
from math import cos, sin, pi
from pathlib import Path
import sys
from types import SimpleNamespace

import bmesh
import bpy
from mathutils import Vector, Matrix
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'src'), str(ROOT/'models')]
from textual_graphics.blender_detail import add_detail_argument, save_model
import reactor_building_layout as layout
from wistr_attached_services_draft import COMBINED, RELEASE_STACK_XY
from wistr_site import PROCESS_ANNEX
from wistr_tank_bay_draft import LAYDOWN
from textual_graphics.static_scene import SiteBuilder
from textual_graphics.building_hardware import palette, stacks, crane
from textual_graphics.building_annex import building
from textual_graphics.installation_access import equipment_access
from textual_graphics.installation_catwalk import build_walk_frame, add_seat, xy
from textual_graphics.installation_stairs import build_stairs
from textual_graphics.installation_maintenance import build_laydown
from support_geometry import axis, refit_knee
from building_interface import EXHAUST, INLET, STRUCTURE, assign_access_ids
from plant_geometry import group, geom, mat, sweep, fitted_view

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
inputs = ROOT/'outputs'
out = inputs/'reactor-building'
out.mkdir(parents=True, exist_ok=True)
D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
floor = layout.FLOOR_Z


def arc(c,name,r,R,z,Z,m,start=0,end=360):
    N=280
    vs=[];fs=[]
    for j in range(N+1):
        t=math.radians(start+(end-start)*j/N)
        vs.extend([(a*cos(t),a*sin(t),b) for a,b in ((r,z),(R,z),(R,Z),(r,Z))])
        if j<N:
            for i in range(4):
                k=(i+1)%4
                fs.append((4*j+i,4*j+4+i,4*j+4+k,4*j+k))
    fs.extend([(0,1,2,3),(4*N+3,4*N+2,4*N+1,4*N)])
    return geom(c,name,vs,fs,m)


def bounds(ob):
    a=np.array([ob.matrix_world@Vector(p) for p in ob.bound_box])
    return a.min(0),a.max(0)


def radial(deg,r,z):
    a=math.radians(deg)
    return (r*cos(a),r*sin(a),z)


def service_openings(panels):
    """Clear the existing deck penetrations without building service pipes."""
    z = Vector((0,0,1))
    def opening(angle, x, y):
        direction = axis(angle)
        pt = direction*x + z.cross(direction)*y
        azimuth = math.degrees(math.atan2(pt.y, pt.x)) % 360
        panel = panels[int(((azimuth - 7.5) % 360) // 15)]
        bm = bmesh.new()
        bm.from_mesh(panel.data)
        chosen = {v for v in bm.verts if (v.co.xy-pt.xy).length < .061}
        while True:
            more = {e.other_vert(v) for v in chosen for e in v.link_edges} - chosen
            if not more:
                break
            chosen.update(more)
        bmesh.ops.delete(bm, geom=list(chosen), context='VERTS')
        bm.to_mesh(panel.data)
        bm.free()
        panel.data.update()

    for angle in (165,285,45):
        for y in (-.26,.26):
            opening(angle,7.235,y)
        for y in (-.61,.61):
            for x in (6.50,6.62,6.77):
                opening(angle,x,y)
    for y in (-.585,.585):
        for angle in range(0,360,30):
            opening(angle,layout.CATWALK['module_radius'],y)


def access_frame(b):
    deck = layout.CATWALK
    openings = [(xy(deck['module_radius'], a), .18) for a in range(30,361,30)]
    walk = build_walk_frame(b,layout,openings)
    for i in range(1,13):
        add_seat(b,walk,deck,'module',i,i*30,.97,1.02,.18)
    equipment_access(b,layout)
    build_stairs(b,layout,{},check=False)
    platform = SimpleNamespace(CATWALK=deck, CATWALK_STAIRS=layout.CATWALK_STAIRS,
        MAINTENANCE={**layout.MAINTENANCE, **LAYDOWN}, FLOOR_Z=floor)
    build_laydown(b,platform)
    # D-096 retains both pairs of jambs from the two laydown layouts.
    for o in list(walk.children):
        if '.laydown_entry_jamb_' in o.name:
            b.collection('Reactor catwalk').objects.link(o.copy())
    for o in list(b.collection('Maintenance laydown').objects):
        if '.cap_bearing_' in o.name:
            D.objects.remove(o,do_unlink=True)
    # Seat coordinates in the D-096 laydown interface, without the stored items.
    tray = b.assemblies['equipment.maintenance_laydown']
    for part, (centre, extremes) in layout.LAYDOWN_CONTACTS.items():
        for i,pt in enumerate(extremes):
            x,y = Vector(centre)*.55 + Vector(pt)*.45
            b.box(f'{part}_seat_{i}',tray,(.20,.20,.08),(x,y,deck['deck_z']+.065),'dark')
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    result = []
    for category in ('Reactor catwalk', 'Maintenance laydown', 'Access'):
        for o in list(b.collection(category).objects):
            if o.type not in ('MESH','CURVE') or o.hide_render or '.outer_rail_' in o.name or '.outer_toeplate' in o.name:
                continue
            mesh = D.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg)
            mesh.transform(o.matrix_world)
            mesh.update()
            obj = D.objects.new('Baked access',mesh)
            obj['source_id'] = o.name
            obj['group'] = category
            react.objects.link(obj)
            result.append(obj)
    by_name = {o['source_id']:o for o in result}
    prefix = 'equipment.reactor_catwalk.'
    service_openings([by_name[prefix+f'expanded_panel_{i}'] for i in range(1,25)])
    for i in range(1,13):
        refit_knee(by_name[prefix+f'knee_{i}'],axis((i-1)*30),1 if i%2 else -1)
    return result


def north(b):
    stacks(b,layout)
    b.material('process_gas','#946FA8',metallic=.2,roughness=.4)
    p = PROCESS_ANNEX
    r = p['release_stack_diameter']/2
    stack = b.assembly('site.offgas_release_stack','Off-gas release',(*RELEASE_STACK_XY,floor))
    b.box('footing',stack,(2,2,.35),(0,0,.175),'concrete')
    b.annulus('barrel',stack,r-.025,r,0,p['release_stack_height'],'process_gas')
    b.ring('open_rim',stack,r,p['release_stack_height'],.035,'rail')
    b.material('attached_annex','#BBC4BA',roughness=.72)
    p = COMBINED
    room,_ = building(b,'site.combined_process',p,(0,0,p['shared_radius']),'attached_annex',
                      [(-4,-1,3.5),(7,11,4.2)])
    x = p['divider_x']
    start = math.sqrt(p['shared_radius']**2-x*x)
    b.box('partition',room,(p['divider_thickness'],p['north_y']-start,p['height']),
          (x,(p['north_y']+start)/2,floor+p['height']/2),'attached_annex')
    left,right = p['x_bounds']
    b.box('combined_receiving_apron',room,(right-left,4,.10),
          ((left+right)/2,p['north_y']+2,floor-.05),'floor')
    bpy.context.view_layer.update()
    for category in ('Stacks','Off-gas release','Attached service buildings'):
        for o in b.collection(category).objects:
            if o.type=='EMPTY':
                continue
            obj = o.copy()
            obj.parent = None
            obj.matrix_world = o.matrix_world
            anc.objects.link(obj)
            if o.name in ('building.stack_1.tube','building.stack_1.mouth'):
                obj.data.name = 'Cylinder.063' if o.name.endswith('tube') else 'Cylinder.064'
            # Retain inactive modifier labels from the old site, including null targets.
            labels = {'barrel':['stack_release_nozzle'], 'west':['release_outlet'],
                      'floor':['Use existing reactor sub-floor inside its footprint']}
            label = o.name.split('.')[-1]
            cuts = labels.get(label,[])
            if label.startswith('north_'):
                cuts = ['nitrogen_room_1','nitrogen_room_2']
                if label=='north_10':
                    cuts.append('return_gas')
            for name in cuts:
                mod = obj.modifiers.new(name,'BOOLEAN')
                mod.operation = 'DIFFERENCE'
                mod.solver = 'EXACT'


sc = win.scene
react, cut, anc, air, stair, rxshell = groups = [group(name) for name in STRUCTURE]
for c in groups:
    sc.collection.children.link(c)
builder = SiteBuilder()
palette(builder)
north(builder)
parts = access_frame(builder)
crane(builder,layout)
review = builder.collection('Crane')
review.name = 'Review only | Earlier circular crane'
p = layout.BUILDING
top = p['total_height']-p['lower_level_depth']-p['dome_rise']
shell = builder.assembly('building.shell','Formwork')
dome = builder.dome('retained_dome',shell,p['diameter']/2,p['dome_rise'],top,p['wall_thickness'],'concrete')
for angle in (0,pi):
    ob = dome.copy()
    ob.parent = None
    ob.matrix_world = Matrix.Rotation(angle,4,'Z')
    rxshell.objects.link(ob)
for c in list(sc.collection.children):
    if c not in groups and c != review:
        sc.collection.children.unlink(c)
D.orphans_purge(do_recursive=True)
assign_access_ids(parts)
bpy.context.view_layer.update()
base = mat('Existing floor', 'cdd5d9')
concrete = mat('Wall section', 'a9b5be')
steel = mat('Frame', '41596e')
trim = mat('Roof joint', '94a7b5')
# The gallery side walls meet the drum at +/-11 m from the centreline.
outer = p['diameter']/2
inner = outer - p['wall_thickness']
ang = math.degrees(math.asin(11 / outer))
for a,b in [(25,180-ang),(180+ang,371)]:
    arc(cut,'Concrete section',inner,outer,floor,floor+1.12,concrete,a,b)
    arc(cut,'Cut edge',inner-.01,outer+.01,floor+1.12,floor+1.17,steel,a,b)
arc(rxshell,'Upper drum',inner,outer,floor+17.4,top,concrete)
for a,b in [(0,180-ang),(180+ang,360)]:
    arc(rxshell,'Lower drum',inner,outer,floor, floor+17.4,concrete,a,b)
for z in (7,12,17.5,23.9):
    for a,b in ([(0,180-ang),(180+ang,360)] if z<17.4 else [(0,360)]):
        arc(rxshell,'Drum joint',outer,outer+.04,floor+z,floor+z+.06,trim,a,b)
arc(react,'Floor',.003,outer,floor-.45,floor,base)

# Mirror the three flights toward the south at the new landing, away from the laydown deck.
entry=315
delta=Matrix.Rotation(math.radians(entry-layout.CATWALK_STAIRS['entry_angle']),4,'Z')
mirror=Matrix.Rotation(math.radians(2*entry),4,'Z')@Matrix.Diagonal((1,-1,1,1))
cat='equipment.reactor_catwalk.'
railmat=D.materials['catwalk_rail']
toemat=D.materials['catwalk_frame']
for ob in list(react.objects):
    if ob.name.startswith(('equipment.catwalk_stair.',cat+'stair_entry_jamb_')):
        ob.matrix_world=mirror@delta@ob.matrix_world
        react.objects.unlink(ob)
        stair.objects.link(ob)
    elif ob.name.startswith((cat+'outer_rail_',cat+'outer_toeplate_')):
        react.objects.unlink(ob)
    elif ob.name.startswith(cat+'outer_post_'+str(entry//15)+'.'):
        ob.matrix_world=delta.inverted()@ob.matrix_world
        ob.name=cat+'outer_post_13'
rail_radius = layout.CATWALK['outer_radius']
half = math.degrees(math.asin(.65 / rail_radius))
for start,end in [(15+half,entry-half),(entry+half,375-half)]:
    angles = np.linspace(start,end,math.ceil(end-start)+1)
    for z in [-.05,.50]:
        sweep(react,cat+'outer_rail',[Vector(radial(a,rail_radius,z)) for a in angles],.025,railmat,12)
    verts=[radial(a,r,z) for a in angles for r,z in [(rail_radius-.005,-.6),(rail_radius+.005,-.6),
                                                           (rail_radius+.005,-.5),(rail_radius-.005,-.5)]]
    faces=[(4*i+j,4*i+4+j,4*i+4+(j+1)%4,4*i+(j+1)%4) for i in range(len(angles)-1) for j in range(4)]
    geom(react,cat+'outer_toeplate',verts,faces+[(0,1,2,3),tuple(range(len(verts)-1,len(verts)-5,-1))],toemat)
steel = mat('Support trim','334d60')
# Sleeve both the exterior wall and the low cut at the duct crossings.
for angle,z,r in (INLET, EXHAUST):
    pts=[Vector(radial(angle,v,z)) for v in (19,22)]
    tool=sweep(air,'Wall opening tool',pts,r,steel,64)
    for o in [*cut.objects, *rxshell.objects]:
        if (o.name.startswith(('Concrete section','Cut edge','Lower drum','Drum joint')) and o.type=='MESH'):
            lo,hi=bounds(o)
            if np.any(lo>np.array(pts).max(0)+r) or np.any(hi<np.array(pts).min(0)-r):continue
            mod=o.modifiers.new('Air opening','BOOLEAN');mod.operation='DIFFERENCE';mod.object=tool
            mod.solver='EXACT'
    tool.hide_render=True;tool.hide_viewport=True;tool.display_type='WIRE'
# D-096 gallery portal. Split the trim at the opening and retain its
# existing mesh origins for the installed views.
grade = floor
rise = 4.75
drum = rxshell
for o in list(drum.objects):
    if o.name.startswith(('Upper drum','Lower drum')):
        for v in o.data.vertices:
            if abs(v.co.z-(grade+17.4))<1e-4:
                v.co.z+=rise
        o.data.update()
    elif o.name.startswith('Drum joint') and abs(o.data.vertices[0].co.z-(grade+17.5))<1e-4:
        # Reuse the two split profiles at 12 m for the 17.5 m trim.
        for joint in list(drum.objects):
            if joint.name.startswith('Drum joint') and abs(joint.data.vertices[0].co.z-(grade+12))<1e-4:
                obj=bpy.data.objects.new('Portal trim',joint.data)
                obj.location.z=5.5
                drum.objects.link(obj)
        bpy.data.objects.remove(o,do_unlink=True)

counts = {g.name: len(g.objects) for g in groups}
report = dict(collections=counts,objects=sum(counts.values()),crane_review_only=len(review.objects),
              scope="D-096 structure, access and services. Earlier crane excluded from installation.")
print('STRUCTURE',report,flush=True)
(out/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
shots = []
inside = [react,cut,stair,anc,air]
fitted_view(shots, '01 | Building structure','structure',inside,(-.8,-1,1.1),1600)
fitted_view(shots, '02 | Plan','plan',inside,(0,0,1),1920)
fitted_view(shots, '03 | Exterior','exterior',[rxshell,react,stair,anc,air],(-.40,-1,.53),1570)
fitted_view(shots, '04 | Catwalk and access','access',[react,stair],(.83,-1,.91),1550)
cam = shots[-1][0].camera
cam.location = Vector((3,0,-4)) + Vector((.83,-1,.91)).normalized()*145
cam.data.ortho_scale = 35
fitted_view(shots, '05 | Earlier crane (review only)','crane',[react,stair,cut,review],(.4,-1,.8),1600)
win.scene = shots[0][0]
D.scenes.remove(sc)
D.orphans_purge(do_recursive=True)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.clip_end = 600
        sp.use_local_camera = False
        sp.shading.type = 'SOLID'
        sp.shading.color_type = 'MATERIAL'
        sp.region_3d.view_location = (0,0,0)
        sp.region_3d.view_distance = 53
        sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
save_model(out/'WISTR-reactor-building.blend', args.detail, intermediate=True)
if not args.build_only:
    for scene, key in shots:
        win.scene = scene
        scene.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
