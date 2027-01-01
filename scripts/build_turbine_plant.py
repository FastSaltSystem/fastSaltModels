"""Build the D-096 turbine hall and its two gallery runs directly from source."""
import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/p) for p in ('src', 'models', 'scripts')]
from textual_graphics.static_scene import SceneBuilder
from textual_graphics.blender_detail import add_detail_argument, save_model
import wistr_site as site
from turbine_equipment import add_equipment
from turbine_pipe_geometry import add_piping
from site_envelope import envelope
from plant_geometry import group, geom, mat
from turbine_interface import check_connections, sweep, smooth, STEAM_HEADER, WATER_HEADER

parser = argparse.ArgumentParser(description=__doc__)
add_detail_argument(parser)
parser.add_argument('--build-only', action='store_true', help='Skip the PNG views')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out = root/'outputs/turbine-d096'
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
D = bpy.data

# Keep the two site moves separate to preserve the stored Blender float transforms.
ANNEX_SHIFT = 4.4772
GALLERY_SHIFT = 17.182
cx, cy = site.TURBINE['centre']
length, width, height = site.TURBINE['size']
wall = cx + length/2 - ANNEX_SHIFT - GALLERY_SHIFT
builder = SceneBuilder()
for key, color, metal, rough in (
        ('floor', '#D6D8D4', 0, .65), ('dark', '#354755', .35, .42),
        ('crane', '#D4A143', .25, .35), ('rail', '#768895', .5, .28),
        ('turbine_envelope', '#9BAFC0', 0, .7)):
    builder.material(key, color, metallic=metal, roughness=rough)
# Keep D-096 material IDs that originated in the larger site scene.
for key in ('floor', 'crane'):
    builder.materials[key].name = key+'.002'
envelope(builder, 'turbine', site.TURBINE, 'turbine_envelope')
equipment = add_equipment(builder, root, site)
piping = add_piping(builder, root, site)
bpy.context.view_layer.update()

hall = group('Turbine hall | machinery and piping')
shell = group('Site | turbine exterior')
trunk = group('Pipes | steam and feedwater')
# Bake only the physical layout, leaving the local reservations and labels behind.
for ob in list(win.scene.objects):
    if ob.type not in ('MESH', 'CURVE'):
        continue
    if ob.name == 'site.turbine.slab' or (
            ob.name.startswith(('turbine.equipment.', 'turbine.piping.')) and not ob.hide_render):
        dest = hall
    elif ob.name.startswith('site.turbine.') and 'panel_joint' not in ob.name:
        dest = shell
    else:
        continue
    part = ob.copy()
    part.parent = None
    part.matrix_world = ob.matrix_world
    dest.objects.link(part)
    part.hide_render = part.hide_viewport = False
    part.location.x -= ANNEX_SHIFT

def box(name, center, size, material):
    corners = [(i*size[0]/2, j*size[1]/2, k*size[2]/2)
               for k in (-1, 1) for i, j in ((-1,-1), (1,-1), (1,1), (-1,1))]
    faces = [(3,2,1,0), (4,5,6,7)] + [(i, (i+1)%4, (i+1)%4+4, i+4) for i in range(4)]
    ob = geom(hall, name, corners, faces, material)
    ob.location = center
    return ob


# Cutaway parapet and its service opening use the same datum as the shell.
concrete = mat('Wall section.001', 'a9b5be')
steel = mat('Frame', '41596e')
for x, y, w, d in [(cx, cy+width/2-.2, length, .4), (cx, cy-width/2+.2, length, .4),
                   (cx-length/2+.2, cy, .4, width-.8), (cx+length/2-.2, cy, .4, width-.8)]:
    for name, dz, h, finish in [('Turbine hall | section', .59, 1.18, concrete),
                                ('Section cap', 1.19, .05, steel)]:
        ob = box(name, (x, y, site.PAD_Z+dz), (w, d, h), finish)
        ob.location.x -= ANNEX_SHIFT
        if x > cx:
            points = np.array([ob.matrix_basis @ Vector(p) for p in ob.bound_box])
            lo, hi = points.min(0), points.max(0)
            for a, b in [(lo[1], site.TURBINE_PIPE_BAY[0]), (site.TURBINE_PIPE_BAY[1], hi[1])]:
                box('Turbine wall | sleeve reveal', ((lo[0]+hi[0])/2, (a+b)/2, (lo[2]+hi[2])/2),
                    (hi[0]-lo[0], b-a, hi[2]-lo[2]), finish)
            D.objects.remove(ob, do_unlink=True)
for collection in (hall, shell):
    for ob in collection.objects:
        ob.location.x -= GALLERY_SHIFT


def terminal(name, index):
    ob, = [o for o in hall.objects if o.get('route_name') == name]
    return ob.matrix_basis @ ob.data.splines[0].points[index].co.xyz


def main(name, header, end, points, bend, finish):
    x, z, radius, span = header
    assert span[0] < points[0][1] < span[1]
    assert (points[0][0], points[0][2]) == (x, z)
    ob = sweep(trunk, name, smooth([*points, end], bend), radius, finish, 48)
    ob['layout_radius_m'] = radius
    return dict(header_m=points[0], turbine_m=list(end), jacket_radius_m=radius)


s = terminal('Main steam to HP', 0)
f = terminal('HP4 feedwater to SG interface', -1)
xs, zs = STEAM_HEADER[:2]
xw, zw = WATER_HEADER[:2]
interfaces = {
    'Steam to HP': main('Steam to HP', STEAM_HEADER, s, [(xs, s.y, zs), (xs, s.y, s.z)],
                        1.45, mat('Steam jacket', '9859b6')),
    'HP4 to water': main('HP4 to water', WATER_HEADER, f,
                         [(xw, -5.1, zw), (xw, -5.1, f.z), (xw-1.25, -5.1, f.z),
                          (wall-.65, f.y, f.z)], 1., mat('Feedwater jacket', '407fb5')),
}
check_connections(hall, trunk, installed=False)
upper = group('Turbine view | shaft train and upper equipment')
lower = group('Turbine view | floor equipment')
pipes = group('Turbine view | pipe routes')
for ob in hall.objects:
    target = pipes if ob.type == 'CURVE' else upper if ob.get('turbine_upper') else lower
    target.objects.link(ob)
assert len(pipes.objects) == len(piping['routes']) and len(equipment['shaft_links']) == 5
report = dict(equipment=equipment, source_hashes=piping["source_hashes"],
              piping=piping['verification'], routes=len(pipes.objects),
              interfaces=interfaces, east_wall_x_m=wall,
              counts={c.name: len(c.objects) for c in (hall, shell, trunk)})
(out/'checks.json').write_text(json.dumps(report, indent=2)+'\n')

shots = []


def view(title, key, groups, direction, h=1360, w=2080):
    sc = D.scenes.new(title)
    win.scene = sc
    for g in groups:
        sc.collection.children.link(g)
    cam = D.objects.new(key+' camera', D.cameras.new(key))
    sc.collection.objects.link(cam)
    sc.camera = cam
    eye = Vector(direction).normalized()
    if eye.z != 1:
        cam.rotation_euler = (-eye).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.clip_end = 500
    bpy.context.view_layer.update()
    # Fit the apron, electrical annex and elevated crossovers in every view.
    rot = cam.rotation_euler.to_matrix()
    inverse = rot.transposed()
    corners = np.array([inverse @ (o.matrix_world @ Vector(p))
                        for g in groups for o in g.objects for p in o.bound_box])
    lo, hi = corners.min(0), corners.max(0)
    cam.location = rot @ Vector((hi+lo)/2) + eye*145
    cam.data.ortho_scale = 1.09*max(hi[0]-lo[0], (hi[1]-lo[1])*w/h)
    sc.unit_settings.system = 'METRIC'
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.view_settings.view_transform = 'Standard'
    sc.world = D.worlds.new(key)
    sc.world.color = (.91, .94, .97)
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.color_type = 'MATERIAL'
    sh.studio_light = 'paint.sl'
    sh.show_cavity = True
    sh.cavity_type = 'BOTH'
    sh.curvature_ridge_factor = 1.25
    sh.curvature_valley_factor = 1.2
    sh.show_specular_highlight = False
    sc.display.render_aa = '8'
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.filepath = '//'+key+'.png'
    sc.render.image_settings.file_format = 'PNG'
    shots.append((sc, key))


center = (wall-length/2, cy, -2)
view('01 | Turbine plant', 'hall', [hall, trunk], (.4,-1,.85), 1580)
view('02 | Plan', 'plan', [hall, trunk], (0,0,1), 1820)
view('03 | Shaft train and upper equipment', 'upper', [upper], (.22,-1,.57), 1020)
view('04 | Floor equipment', 'floor', [lower], (.35,-1,.9), 1500)
view('05 | Steam and feedwater circuits', 'piping', [pipes, trunk], (.5,-1,.63))
view('06 | Building and gallery connections', 'building', [hall, shell, trunk], (1,-.62,.52), 1720)
win.scene = shots[0][0]
for scene in list(D.scenes):
    if scene not in [sc for sc, _ in shots]:
        D.scenes.remove(scene)
D.orphans_purge(do_recursive=True)
# Use stable D-096 shell identifiers independent of Blender's copy order.
for ob in shell.objects:
    ob.name = 'shell.'+ob.data.name
for ob in shell.objects:
    stem, _, segment = ob.data.name.rpartition('.')
    if segment == 'roof':
        ob.name = ob.data.name+'.002'
    elif stem.endswith(('.east', '.west')):
        ob.name = stem+{'0': '.001', '1': '.003', '3': '.006'}[segment]
    else:
        ob.name = stem+'.002'
assert not D.libraries and len(D.scenes) == len(shots)
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        sp = area.spaces.active
        sp.overlay.show_overlays = False
        sp.clip_end = 600
        sp.use_local_camera = False
        sp.shading.type = 'SOLID'
        sp.shading.color_type = 'MATERIAL'
        sp.region_3d.view_location = center
        sp.region_3d.view_distance = 65
        sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
save_model(out/'WISTR-turbine-D096.blend', args.detail, intermediate=True)
if not args.build_only:
    for scene, key in shots:
        win.scene = scene
        scene.render.filepath = str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
