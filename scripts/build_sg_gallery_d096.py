"""Install the D-096 bank in the insulated gallery. Run from fastSaltModels."""
from pathlib import Path
import argparse
import json
import sys
import bpy
from mathutils import Matrix, Vector

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/'scripts'), str(root/'src')]
from sg_bank_geometry import standalone_geometry
from textual_graphics.blender_detail import add_detail_argument, model_path, save_model

parser = argparse.ArgumentParser(description=__doc__)
modes = parser.add_mutually_exclusive_group()
modes.add_argument('--quick', action='store_true', help='Render previews without saving a model')
modes.add_argument('--build-only', action='store_true', help='Save geometry and checks without rendering')
add_detail_argument(parser)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = root / 'outputs/sg-gallery-d096'
out.mkdir(exist_ok=True, parents=True)
quick = args.quick
source = root / 'outputs/insulation-fit/WISTR-insulation-fit.blend'
generator = root / 'outputs/sg-bank-d096/WISTR-bank-D096-full.blend'
dest = out / 'WISTR-gallery-D096.blend'
# Capture the full bank before switching files. No Blender handles survive the switch.
bpy.ops.wm.open_mainfile(filepath=str(generator), load_ui=False)
bank_geometry = standalone_geometry(bpy.data)
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
D = bpy.data
C = D.collections
win = bpy.context.window
tags = 'A1 A2 B1 B2 C1 C2'.split()
banks = [D.objects[t + ' bank'] for t in tags]
unit = C['Source | five-section module']
stub = C['Module | below the bundle']
repeats = C['A | Ten complete modules']
gas = C['Gas | six collector connections']


def bounds(obj):
    return [(min(a), max(a)) for a in zip(*(obj.matrix_basis @ v.co for v in obj.data.vertices))]


def link(parent, *groups):
    for child in groups:
        parent.children.link(C[child] if isinstance(child, str) else child)


def instance(parent, group, mat, name):
    o = D.objects.new(name, None)
    o.instance_type = 'COLLECTION'
    o.instance_collection = group
    o.matrix_basis = mat
    o.empty_display_size = .06
    parent.objects.link(o)
    return o


# The gallery already contains the preferred banks, side gas lines and end returns.
from sg_gallery_checks import check_gallery
lower = C['D096 | Welded secondary and removable lower salt covers']
upper = C['D096 | Upper salt covers and side collector']
plugs = lower.children['Access | Eight removable plugs']
header = upper.children['J | Fixed side header and saddles']
pipe = next(o for o in header.objects if 'fixed side header' in o.name)
side_offset, _, new_height = [sum(a)/2 for a in bounds(pipe)]
rise = new_height - 14.373
comparison,blocked,pipes,sides,crowns,positions=check_gallery(out,bank_geometry)

# Review cutaways use the same fitted parts as the installed scenes.
# Omit concealed tubes only in the dedicated previews.
tops = C.new('D096 | Upper joint with tube sheets')
link(tops, upper)
for o in C['01 | Drilled fields'].objects:
    if 'tube sheet' in o.name and o.type == 'MESH' and (o.matrix_basis @ Vector(o.bound_box[0])).z > 13:
        tops.objects.link(o)
assert len(tops.objects) == 10, len(tops.objects)
bank_top = C.new('D096 | Ten upper assemblies')
for m in repeats.objects:
    instance(bank_top, tops, m.matrix_basis, m.name+' crown')
a1top = C.new('D096 | A1 upper salt line')
instance(a1top, bank_top, banks[0].matrix_basis, 'A1 crowns')
for o in gas.objects:
    if o.name.startswith('A1 '):
        a1top.objects.link(o)
row = C.new('D096 | Open lower panels and exposed crowns')
link(row, bank_top, 'Bank | below the bundle', 'Jackets | end returns and top seals')
for o in C['K | Removable side panel envelopes'].objects:
    if not o.name.startswith('Lower panel'):
        row.objects.link(o)
overview = C.new('D096 | Six banks with lower panels removed')
for tag, bank in zip(tags, banks):
    instance(overview, row, bank.matrix_basis, tag+' exposed')
    link(overview, tag+' | steam and feedwater')
ties = C.new('D096 | Gallery salt connections')
for loop in 'ABC':
    for o in C['Loop '+loop+' | new connections'].objects:
        if ' tie' in o.name or ' collector' in o.name:
            ties.objects.link(o)
link(overview, gas, 'Coolant gas | H-401', 'Gallery | six open frames',
     'Secondary | twelve turbine transitions', ties)
shots = []


def view(title, key, groups, target, direction, width, horizontal=None):
    sc = D.scenes.new(title)
    link(sc.collection, *groups)
    cam = D.objects.new(key+' camera', D.cameras.new(key))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = width
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.clip_start = .005
    cam.data.clip_end = 250
    eye = Vector(direction).normalized()
    cam.location = Vector(target)+70*eye
    if horizontal is not None:
        r = Vector(horizontal)
        r = (r-eye*eye.dot(r)).normalized()
        cam.rotation_euler = Matrix([r, eye.cross(r), eye]).transposed().to_euler()
    else:
        cam.rotation_euler = (-eye).to_track_quat('-Z','Y').to_euler()
    sc.unit_settings.system = 'METRIC'
    sc.world = D.worlds.new(key)
    sc.world.color = (.90, .94, .97)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.view_settings.view_transform = 'Standard'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.studio_light = 'paint.sl'
    sh.color_type = 'MATERIAL'
    sh.show_cavity = True
    sh.cavity_type = 'SCREEN'
    sh.curvature_ridge_factor = 1.25
    sh.curvature_valley_factor = 1.25
    sh.show_specular_highlight = False
    sc.display.render_aa = '5' if quick else '8'
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1240
    sc.render.resolution_percentage = 40 if quick else 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = '//'+key+'.png'
    shots.append((sc,key))
    return sc


y_axis = (0,1,0)
lead = view('30 | Six generators • open gallery', 'gallery', [overview],
            (-37.5,0,-.65), (.96,-.64,.86), 64)
exposed = C.new('D096 | Secondary manifold detail')
for g in (unit, lower):
    for child in g.children:
        if child.name.startswith(('02 |','03 |','04 |','12 |','Access |')):
            link(exposed, child)
for o in stub.objects:
    if 'Spread' in o.name:
        exposed.objects.link(o)
view('31 | Two new ports per welded manifold', 'ports', [exposed],
     (0,0,-.35), (.38,-.30,-1), 4.66, y_axis)
bottom = ['Bank | below the bundle','Secondary | twenty branch pairs per bank']
view('32 | Under the installed modules', 'frame', bottom+['Frame | all six banks'],
     (0,-1.18,-.72), (0,0,-1), 7.63, y_axis)
view('33 | Lower salt covers and drops', 'lower', bottom,
     (.75,0,.6), (1,-.24,.045), 6.45, y_axis)
view('34 | Upper salt covers and side gas line', 'upper', [a1top],
     (-38.8692,16,7.84), (.45,-1,1.6), 3.83)
view('35 | Collector to H-401', 'outlet', [a1top,'Coolant gas | H-401'],
     (-27.9,15.52,8.43), (.75,-1,.62), 5.75)
jacketed = C.new('D096 | Closed lower panels')
for o in C['K | Removable side panel envelopes'].objects:
    if o.name.startswith('Lower panel'):
        jacketed.objects.link(o)
installed = C.new('D096 | Six enclosures')
for bank in banks:
    instance(installed, jacketed, bank.matrix_basis, bank.name+' panels')
link(installed, overview, 'Air | six collectors', 'Air | three trunks',
     'Air | seams and sleeve trims', 'Air | three tapered adapters')
view('36 | Insulation and exhaust ducts', 'enclosed', [installed],
     (-37.6,0,.7), (1,-.7,.65), 61)
view('37 | Lower assembly in the plenum', 'plenum', bottom+['Frame | all six banks'],
     (0,0,-1.6), (.42,-.38,-1), 9.1, y_axis)
if not quick:
    win.scene = lead
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            sp = area.spaces.active
            sp.use_local_camera = False
            sp.camera = lead.camera
            sp.overlay.show_overlays = False
            sp.clip_start, sp.clip_end = .002, 600
            sp.shading.type = 'SOLID'
            sp.shading.color_type = 'MATERIAL'
            sp.shading.studio_light = 'paint.sl'
            sp.shading.show_specular_highlight = False
            sp.region_3d.view_location = (-37.5,0,-.65)
            sp.region_3d.view_distance = 42
            sp.region_3d.view_rotation = lead.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom = 2
            sp.region_3d.view_perspective = 'CAMERA'
    bpy.data.orphans_purge(do_recursive=True)
    # Keep the installed D-096 identifiers stable when the module comes from a
    # clean build. Blender otherwise numbers copies after discarded study parts.
    # Reserve the original tee plug and its study copy before the two
    # inspection ports. Assign the higher suffix first to avoid collisions.
    for obj in sorted(plugs.objects, key=lambda o: o.name, reverse=True):
        suffix = '.003' if 'positive Y' in obj.name else '.002'
        obj.data.name = obj.name.split(' | ')[0]+' | inspection plug'+suffix
    for obj in upper.all_objects:
        if obj.name.startswith('Crossover '):
            obj.name = obj.name.split('.')[0]+'.001'
        elif obj.name.startswith(('Upper half shell', 'L-101AG | fixed side header')):
            obj.data.name = obj.data.name.split(' cut')[0]+' cut.002'
    bpy.context.preferences.filepaths.save_version = 0
    export = save_model(dest, args.detail)
    (out / (model_path(dest, args.detail).stem + '.json')).write_text(
        json.dumps(export, indent=2) + '\n')

for sc, key in ([] if args.build_only else shots):
    win.scene = sc
    sc.render.filepath = str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath = '//'+key+'.png'

n = len(banks)*len(repeats.objects)
report = dict(banks=tags, modules=n, welded_manifolds=4*n, new_plugs=8*n, tee_plugs=4*n,
              removable_upper_covers=2*n, removable_lower_covers=2*n,
              lower_header_drops=2*n, gas_jumpers=9*len(banks),
              gas_offset_mm=round(1000*side_offset), gas_rise_mm=round(1000*rise),
              sampled_stroke_mm=list(range(0,181,30)), positions_per_bank=positions,
              plug_intersections=blocked, gas_intersections=pipes,
              lower_intersections=sides, upper_intersections=crowns,
              scope='Cold geometry, common frame and piping, six installed gas runs. No tool or pressure qualification.')
(out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')
captions = [
    ('Six generators in three pairs', 'The lower side panels and exhaust hoods are hidden. Each generator has ten five-section modules. The orange and blue headers connect each pair to its coolant loop.'),
    ('Three access points per welded manifold', 'View from below a single module with supports hidden. Each red steam or blue feedwater manifold has a turquoise tee plug between two new gold inspection plugs.'),
    ('Inspection ports between the support beams', 'Looking straight up from the air plenum, the transverse ties cross between modules. The gold plugs face down into the plenum.'),
    ('Lower salt covers and integral elbows', 'The horizontal bolted joint connects each removable cover and elbow to a fixed drop from the stepped header. The tubes are hidden to show both sides.'),
    ('Removable upper salt covers', 'The orange crossovers join the two covers on each module. Three gas branches connect through detachable sleeves to the green line along the side.'),
    ('Gas collection at the salt end', 'The side line rises into the receiver. The outlet continues through the isolation valve to the common H-401 header. The insulation is hidden.'),
    ('Insulated banks and exhaust ducts', 'The six sets of covers fit within the existing generator spacing. The exhaust hoods and ducts are shown in place.'),
    ('Oblique view from the air plenum', 'The posts, ties and beams are included. The floor and surrounding walls are hidden to show the relationship between the inspection points and the supports.')
]
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Steam generator gallery | D-096</title>
<style>body{max-width:1230px;margin:auto;padding:20px 3%;color:#193448;font:16px/1.5 system-ui}a{color:#086260}h1{font-size:1.65rem;margin:0 auto 0 0}h2{font-size:1.2rem;margin:10px 0 0}p{margin:4px 0 10px}header,nav{display:flex;align-items:center;gap:16px;flex-wrap:wrap}nav{gap:5px;margin:15px 0 10px}button{border:0;border-radius:4px;padding:8px 12px;background:#e7eef1;color:inherit;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#096361;color:white}img{width:100%;height:55vh;object-fit:contain;background:#f1f7fb}footer{border-top:1px solid #b4cad3;padding:10px 0;font-size:.95em}strong{color:#075e60}</style>
<header><h1>Steam generator gallery · D-096</h1><a href="WISTR-gallery-D096.blend">Blender model</a><a href="checks.json">Fit checks</a> · <a href="frame-checks.json">Tool approach</a></header>
<nav></nav><a id="full"><img src="gallery.png" alt="Six steam generators"></a><h2></h2><p id="caption"></p>
<footer><strong>Geometry review.</strong> Scenes 10 and 11 retain the complete installation. Scenes 30 to 37 isolate the parts shown here. Use the arrow keys to switch views or click an image to enlarge it.</footer>
<script>const slides="""+json.dumps([[k,*c] for (_,k),c in zip(shots,captions)])+""";
const names=['Gallery','Ports','From below','Lower covers','Upper covers','Gas line','Enclosures','Plenum'];
const el=s=>document.querySelector(s);let active=0;
const buttons=names.map((n,i)=>{let b=document.createElement('button');b.textContent=(i+1)+' '+n;b.onclick=()=>show(i);el('nav').append(b);return b});
function show(i){active=(i+slides.length)%slides.length;let [k,t,c]=slides[active];el('img').src=el('#full').href=k+'.png';el('img').alt=t;el('h2').textContent=t;el('#caption').textContent=c;buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===active));history.replaceState(null,'','#'+k)}
onkeydown=e=>{if(e.key==='ArrowLeft')show(active-1);if(e.key==='ArrowRight')show(active+1)};show(Math.max(0,slides.findIndex(a=>a[0]===location.hash.slice(1))))</script></html>"""
html = html.replace('WISTR-gallery-D096.blend', model_path(dest, args.detail).name)
if not args.build_only:
    (out/'index.html').write_text(html)
