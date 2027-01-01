"""Build the D-096 reactor building and site without any generator study."""
import argparse
import json
import math
from math import cos, sin, pi
from pathlib import Path
import sys

import bpy
from mathutils import Vector, Matrix
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'scripts'), str(ROOT/'src')]
from textual_graphics.blender_detail import add_detail_argument, save_model
from storage_installation import SITE
from plant_geometry import group, geom, mat, smooth, sweep, fitted_view

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
inputs = ROOT/'outputs'
out = inputs/'reactor-site'
out.mkdir(parents=True, exist_ok=True)
D = bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
floor = -9.1


def load(source, name):
    with D.libraries.load(str(inputs/source), link=False) as (lib, add):
        add.scenes = [name]
    win.scene = add.scenes[0]
    bpy.context.view_layer.update()
    return win.scene


def box(c,n,xyz,sz,m,bev=0):
    pts=[(i*sz[0]/2,j*sz[1]/2,k*sz[2]/2) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    ob=geom(c,n,pts,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
    ob.location=xyz
    if bev:
        mod=ob.modifiers.new('Soft edges','BEVEL')
        mod.width,mod.segments=bev,3
    return ob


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


def copy_world(c, o, transform=None):
    obj = o.copy()
    obj.parent = None
    obj.matrix_world = o.matrix_world if transform is None else transform @ o.matrix_world
    obj.hide_render = obj.hide_viewport = False
    c.objects.link(obj)


def bounds(ob):
    a=np.array([ob.matrix_world@Vector(p) for p in ob.bound_box])
    return a.min(0),a.max(0)


def radial(deg,r,z):
    a=math.radians(deg)
    return (r*cos(a),r*sin(a),z)


# Preserve the original scene append order and local mesh IDs. Site owns
# the dome, shared process building and stacks. TK-401 is assembled separately.
src = load('support-clearances/WISTR-support-clearances.blend', '04   Building | gas connections')
site = load('site-control-annex/fast-salt-control-annex.blend', 'Scene')
base = mat('Existing floor', 'cdd5d9')
concrete = mat('Wall section', 'a9b5be')
steel = mat('Frame', '41596e')
trim = mat('Roof joint', '94a7b5')
react, cut, anc, air, stair, rxshell = groups = [group(name) for name in SITE]
for ob in list(site.objects):
    if ob.type not in ('MESH', 'CURVE'):
        continue
    n = ob.name
    if n.startswith(('site.combined_process.', 'building.stack_1.', 'site.offgas_release_stack.')) and 'opening_tool' not in n:
        copy_world(anc, ob)
    elif n.startswith('building.shell.retained_dome'):
        copy_world(rxshell, ob)
        copy_world(rxshell, ob, Matrix.Rotation(pi, 4, 'Z'))

# Reuse the current building, suppressing obsolete branches in this layout study.
win.scene=src
bpy.context.view_layer.update()
excluded=('equipment.steam_generator_', 'equipment.coolant_pump_', 'connections.loop_', 'connections.secondary_headers.',
     'connections.air.generator_', 'connections.air.hot_header.', 'connections.air.stack_connection.',
     'coolant.pid.routes.H-401','coolant.pid.routes.L-10','coolant.pid.routes.G-10','coolant.pid.AC-10',
     'connections.air.outside_air_intake_','site.fresh_air_intake_','building.shell.pilaster',
     'building.structure.','site.fresh_air.')
for o in list(src.objects):
    if o.type!='MESH':continue
    n=o.name
    if n.startswith(excluded) or (n.startswith('coolant.pid.symbols.') and '-10' in n):continue
    copy_world(react,o)
# Same 21 m outside radius. Gallery side walls hit the circle at +/-11 m.
ang = math.degrees(math.asin(11 / 21))
for a,b in [(25,180-ang),(180+ang,371)]:
    arc(cut,'Concrete section',20.35,21,floor,floor+1.12,concrete,a,b)
    arc(cut,'Cut edge',20.34,21.01,floor+1.12,floor+1.17,steel,a,b)
arc(rxshell,'Upper drum',20.35,21,floor+17.4,15.305,concrete)
for a,b in [(0,180-ang),(180+ang,360)]:
    arc(rxshell,'Lower drum',20.35,21,floor, floor+17.4,concrete,a,b)
for z in (7,12,17.5,23.9):
    for a,b in ([(0,180-ang),(180+ang,360)] if z<17.4 else [(0,360)]):
        arc(rxshell,'Drum joint',21,21.04,floor+z,floor+z+.06,trim,a,b)
arc(react,'Floor',.003,21,floor-.45,floor,base)

# The stairs and the air ducts were located in the original gallery routing
# model. Build them directly, leaving the coolant loops to circulation.
sc = D.scenes.new('Site work')
win.scene = sc
for c in groups:
    sc.collection.children.link(c)
for old_scene in list(D.scenes):
    if old_scene != sc:
        D.scenes.remove(old_scene)
D.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()


def vessel_part(prefix):
    return next(o for o in react.objects if o.name.startswith(prefix))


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
# Reuse the installed stub and stack connection. Break the wall only in this file.
u=Vector(radial(255,1,0));z0=Vector((0,0,-7.6))
def point(r):return u*r+z0
duct('Direct inlet', [point(7.3536),point(23.0)], 1., fresh)
for t in [8.05,13,17.5,20.1,21.24,22.72]:band(air,point(t),u,1.045)
def louvre(name,t,z,sz,m):
    ob=box(air,name,point(t)+Vector((0,0,z)),sz,m,.028)
    ob.rotation_euler.z=math.radians(255)
louvre('Outside intake | weather hood',23.23,0,(.54,2.54,2.5),fresh)
louvre('Intake face',23.52,0,(.08,2.30,2.24),steel)
for i in range(-4,5):louvre('Intake blade',23.62,i*.24,(.18,2.23,.068),pale)

exmat = vessel_part('connections.air.reactor.hot.cladding').active_material
for ob in list(react.objects):
    if ob.name.startswith('connections.air.reactor.hot_disconnect'):
        react.objects.unlink(ob)
        air.objects.link(ob)
    elif ob.name.startswith(('connections.air.reactor.hot.', 'connections.air.reactor.fresh.')):
        react.objects.unlink(ob)
exZ=1.35
exPath=[radial(135,7.31,-2.77),radial(135,8.30,-2.77),(-9.55,5.37,-2.77),(-9.55,5.37,exZ),(-12.90,12.90,exZ),radial(135,27,exZ)]
duct('Raised exhaust', exPath, 1.101, exmat, 1.37)
# Mirror the three flights toward the south at the new landing, away from the laydown deck.
entry=315
delta=Matrix.Rotation(math.radians(entry-195),4,'Z')
mirror=Matrix.Rotation(math.radians(2*entry),4,'Z')@Matrix.Diagonal((1,-1,1,1))
cat='equipment.reactor_catwalk.'
railmat=vessel_part(cat+'outer_rail_0_').active_material
toemat=vessel_part(cat+'outer_toeplate_').active_material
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
half=math.degrees(math.asin(.65/7.35))
for start,end in [(15+half,entry-half),(entry+half,375-half)]:
    angles = np.linspace(start,end,math.ceil(end-start)+1)
    for z in [-.05,.50]:
        sweep(react,cat+'outer_rail',[Vector(radial(a,7.35,z)) for a in angles],.025,railmat,12)
    verts=[radial(a,r,z) for a in angles for r,z in [(7.345,-.6),(7.355,-.6),(7.355,-.5),(7.345,-.5)]]
    faces=[(4*i+j,4*i+4+j,4*i+4+(j+1)%4,4*i+(j+1)%4) for i in range(len(angles)-1) for j in range(4)]
    geom(react,cat+'outer_toeplate',verts,faces+[(0,1,2,3),tuple(range(len(verts)-1,len(verts)-5,-1))],toemat)
# Sleeve both the exterior wall and the low cut at the duct crossings.
for angle,z,r in [(255,-7.60,1.08),(135,exZ,1.19)]:
    pts=[Vector(radial(angle,v,z)) for v in (19,22)]
    tool=sweep(air,'Wall opening tool',pts,r,steel,64)
    for o in [*cut.objects, *rxshell.objects]:
        if (o.name.startswith(('Concrete section','Cut edge','Lower drum','Drum joint')) and o.type=='MESH'):
            lo,hi=bounds(o)
            if np.any(lo>np.array(pts).max(0)+r) or np.any(hi<np.array(pts).min(0)-r):continue
            mod=o.modifiers.new('Air opening','BOOLEAN');mod.operation='DIFFERENCE';mod.object=tool
            mod.solver='EXACT'
    tool.hide_render=True;tool.hide_viewport=True;tool.display_type='WIRE'
# Preserve the established labels of the exhaust bands.
a,b=map(Vector,exPath[3:5])
direction=(b-a).normalized()
for distance in (1.92,5.86):
    band(air,a+direction*distance,direction,1.135)
for distance in (21.24,24.35):
    band(air,radial(135,distance,exZ),radial(135,1,0),1.135)

for i, ob in enumerate(list(air.objects)[-4:], 34):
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

# Use the six current insulated covers, including their parented lifting gear.
vessel = react
old = [o for o in vessel.objects if o.name.startswith(('Cover 0','Insulation '))]
assert len(old)==222
for o in old:
    vessel.objects.unlink(o)
covers = inputs/'insulated-covers'
names = [f'Insulation {i} | recessed underside' for i in range(1,7)]
with D.libraries.load(str(covers/'WISTR-removable-covers.blend'),link=False) as (lib,new):
    new.objects = [n for n in lib.objects if n in names or n.startswith('Cover 0')]
for o in new.objects:
    vessel.objects.link(o)
roots = [o for o in new.objects if not o.parent]
assert len(roots)==6, [o.name for o in roots]
assert sum(o.type=='MESH' for o in new.objects)==318
bpy.context.view_layer.update()

D.orphans_purge(do_recursive=True)
counts = {g.name: len(g.objects) for g in groups}
assert tuple(counts.values()) == (2886, 4, 28, 28, 238, 12), counts
assert sum(m.type == 'BOOLEAN' for g in (cut, rxshell) for o in g.objects for m in o.modifiers) == 4
# Carry the lift and insulation checks alongside the same geometry used by installation.
fit = json.loads((covers/'fit.json').read_text())
cover_fit = {key: fit[key] for key in ('layer_mm', 'top_m', 'fixed_top_m', 'sampled_lifts_m',
                                      'stroke_mm', 'service_depth_mm')}
report = dict(cover_fit=cover_fit, collections=counts, covers=len(roots), objects=sum(counts.values()),
              scope='Reactor site before installation of the pump services and their four wall openings.')
(out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
print('SITE', report, flush=True)
shots = []
open_site = [react, cut, anc, air, stair]
fitted_view(shots, '01 | Reactor building', 'building', open_site, (-.8,-1,1.1), 1600)
fitted_view(shots, '02 | Plan', 'plan', open_site, (0,0,1), 1960)
fitted_view(shots, '03 | Shell and dome', 'exterior', [rxshell, react, stair, anc, air], (-.40, -1, .53), 1570)
fitted_view(shots, '04 | Vessel and catwalk', 'vessel', [react, stair], (.83,-1,.91), 1550)
cam = shots[-1][0].camera
cam.location = Vector((0, 0, -4)) + Vector((.83, -1, .91)).normalized()*145
cam.data.ortho_scale = 29
fitted_view(shots, '05 | North services', 'services', [anc], (-1,.6,.6), 1600)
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
save_model(out/'WISTR-reactor-site.blend', args.detail, intermediate=True)
if not args.build_only:
    for scene, key in shots:
        win.scene = scene
        scene.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
