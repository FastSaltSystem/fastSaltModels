"""Build one D-096 generator from the preferred five-section module."""
import argparse
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/'scripts'), str(root/'src')]
from sg_components import group, instance, mat
from sg_headers import header_tools, sizes
from sg_row import build_row, pipe, step
from textual_graphics.blender_detail import add_detail_argument, save_model

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only', action='store_true')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = root/'outputs/sg-bank-d096'
out.mkdir(exist_ok=True, parents=True)
dest = out/'WISTR-bank-D096.blend'
module = root/'outputs/sg-secondary-access/WISTR-secondary-access.blend'
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
D = bpy.data
C = D.collections


def bounds(obj):
    return [(min(a), max(a)) for a in zip(*(obj.matrix_basis @ v.co for v in obj.data.vertices))]


def link(parent, *groups):
    for child in groups:
        parent.children.link(C[child] if isinstance(child, str) else child)


# Import only the installed station. Omit sample headers, floor and service studies.
unit = group('Source | five-section module')
with D.libraries.load(str(module), link=False) as (_, added):
    added.collections = ['Station | Bolted']
station = added.collections[0]
base = station.children['Study | Module with fixed rims']
lower = C.new('D096 | Welded secondary and removable lower salt covers')
upper = C.new('D096 | Upper salt covers and side collector')
for child in base.children:
    if child.name.startswith(('02 |', 'Access |', 'Study | Lower')):
        link(lower, child)
    elif child.name.startswith(tuple(x + ' |' for x in 'BCDEJKN')):
        link(upper, child)
assert len(upper.children) == 7 and len(lower.children) == 4
header = upper.children['J | Fixed side header and saddles']
header.objects.unlink(next(o for o in header.objects if o.name.startswith('Closed far end')))
for child in base.children:
    if child.name.startswith(('01 |', '03 |', '04 |', '07 |', '08 |', '09 |', '10 |', '12 |')):
        link(unit, child)
assert len(unit.children) == 8
link(unit, lower, upper)
for side in ('Hot', 'Cold'):
    prefix = side + ' | '
    for part in ('Integral elbow and removable cover', 'Elbow through bolts',
                 'Bolts inserted after alignment', 'Lower C-ring'):
        link(lower, prefix + part)
    flange = station.children[prefix + 'Header and fixed drop'].objects[prefix + 'Fixed flange']
    lower.objects.link(flange)

post = C['09 | Five post assemblies'].objects[0].instance_collection
box = next(o for o in post.objects if o.name.startswith('Box'))
frame = build_row(unit, max(map(abs, bounds(box)[1])))
row, ties = frame.modules, frame.ties
ys = sorted(o.location.y for o in row.objects)
assert len(ys) == 10 and all(abs(b-a-step) < 1e-5 for a,b in zip(ys,ys[1:]))
assert all(o.instance_collection == unit for o in row.objects)
assert len(C['08 | Five tube sections'].objects) == 5
assert len(C['02 | Four secondary manifolds'].objects) == len(C['12 | Four inspection plugs'].objects) == 4
assert len(C['Access | Eight removable plugs'].objects) == len(C['Access | Eight hollow saddles'].objects) == 8

# Cope each drop to the stepped header and end it on the fixed flange.
nav = group('Temporary | booleans')
link(win.scene.collection, nav)
tools = header_tools(nav, mat('Machined ends','d4dee0'), mat('Open passage','293d50'))
loft, circle, line = tools[1], tools[2], tools[-1]
pipes = group('V3 | Stepped salt lines and risers')
X, Z = Vector((1,0,0)), Vector((0,0,1))
end = 11.65
for side, sign, color in [('Hot', 1, 'c75329'), ('Cold', -1, '267bab')]:
    branch = group(side+' | Ten branches')
    material = mat(side+' salt '+('supply' if sign == 1 else 'return'), color)
    seat = bounds(lower.objects[side+' | Fixed flange'])[2][1]
    line(branch, side+' | Open stepped header', -end, end, ys, material, None, seat=seat)
    loft(branch, side+' | Header end', [circle(Vector((1.650,y,2.11)), Z, X, sizes[-1]+.025)
                                      for y in (end, end+.025)], material, True)
    instance(pipes, side+' salt header', branch, (0,0,0)).scale.x = sign
    drops = sorted((o for o in branch.objects if o.name.startswith('Riser ')), key=lambda o: o.name)
    assert len(drops) == len(ys)
    for y, drop in zip(ys, drops):
        xlim, ylim, zlim = bounds(drop)
        assert abs(sum(ylim)/2-y) < 1e-5 and abs(sum(xlim)/2-1.650) < 1e-5
        assert abs(zlim[0]-seat) < 1e-5
D.collections.remove(nav)

# +Y in the bank points west after installation. The collector outlet is at -Y.
gas = group('D096 | Intermodule gas connections')
collector = next(o for o in header.objects if 'fixed side header' in o.name)
xlim, ylim, zlim = bounds(collector)
x, z = sum(xlim)/2, sum(zlim)/2
jade = mat('Gas connections','228565')
spans = [(y+ylim[0],y+ylim[1]) for y in ys]
def bridge(name, a, b, radius=.025):
    assert b > a
    pipe(gas, name, [(x,y,z) for y in (b,a)], radius, jade)

for left, right in zip(spans, spans[1:]):
    bridge('gas jumper', left[1], right[0])
bridge('gas end', spans[-1][1], spans[-1][1]+.006, .027)
bridge('gas tail', -12.05, spans[0][0])
assert len(gas.objects) == 11

bank = group('X2 | Generator with headers and covers')
body = group('X1 | Assembly without salt covers')
link(body, row, ties, pipes)
link(bank, body)
shots = []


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
    sh.show_cavity=True;sh.cavity_type='SCREEN';sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.filepath='//'+key+'.png';sc.render.image_settings.file_format='PNG'
    shots.append((sc,key))


view('01 | D-096 ten-module generator','bank',[bank,gas],(0,0,6.65),(1,-.52,.29),30)
view('02 | Upper covers and gas jumpers','crown',[bank,gas],(-.2,0,13.92),(-1,.56,.87),7.3)
view('03 | Removable covers and stepped headers','drops',[bank],(0,0,1.1),(.89,-.54,.22),10.5)
view('04 | Welded manifolds and inspection plugs','ports',[bank],(0,0,-.3),(1,.22,-1.9),7.5)
win.scene = shots[0][0]
for scene in list(D.scenes):
    if scene not in [s for s,_ in shots]:
        D.scenes.remove(scene)
D.orphans_purge(do_recursive=True)
assert all(obj.library is None and (not obj.data or not obj.data.library) for obj in D.objects)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.shading.color_type = 'MATERIAL'
        sp.shading.studio_light = 'paint.sl'
        sp.region_3d.view_location = (0,0,6.65)
        sp.region_3d.view_distance = 28
        sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
export = save_model(dest, args.detail, intermediate=True)
checks = dict(modules=len(ys), sections=5*len(ys), module_pitch_m=step,
              gas_jumpers=len(gas.objects)-2, lower_header_drops=2*len(ys),
              tee_plugs=4*len(ys), additional_plugs=8*len(ys), export=export)
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
if not args.build_only:
    for scene,key in shots:
        win.scene = scene
        scene.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
