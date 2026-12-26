"""Make a roof-off review of G-403 alongside the full site in scene 04."""
from pathlib import Path

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1] / "outputs"
out = root / "site-coolant-pid"
source = root / "absorber-reservoir-maintenance/WISTR-reservoir-maintenance.blend"
bpy.ops.wm.open_mainfile(filepath=str(source))
site = bpy.data.scenes["04   Complete installation"]
bpy.context.window.scene = site
bpy.context.view_layer.update()
assert " ".join(site.objects["Attached.OffgasLabel"].data.body.split()) == "GAS MANAGEMENT AND TREATMENT BUILDING"
line = site.objects["coolant.pid.routes.G-403"]
assert line["process_gas_return"] and not line["clean_nitrogen_supply"]
scene = bpy.data.scenes.new("15   Coolant gas return")
graph = bpy.context.evaluated_depsgraph_get()
prefixes = ("site.combined_process.", "site.coolant_preparation.", "coolant.pid.B-401.",
            "coolant.pid.B-404.", "coolant.pid.routes.G-403", "coolant.pid.routes.N-60",
            "coolant.pid.routes.H-601", "site.offgas_gas_supply.", "site.nitrogen_fuel_station.",
            "site.nitrogen_distribution.", "coolant.pid.V-60", "coolant.pid.PC-60")
for obj in site.objects:
    if obj.type not in {"CURVE", "MESH"} or not obj.name.startswith(prefixes):
        continue
    if "roof" in obj.name or "cutting" in obj.name:
        continue
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph))
    cp = bpy.data.objects.new("View." + obj.name, mesh)
    cp.matrix_world = obj.matrix_world.copy()
    scene.collection.objects.link(cp)

def place(name, data, location):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.location = location
    return obj

bpy.context.window.scene = scene
aim = Vector((7.8, 28.65, -6.8))
cam = place("Service rooms", bpy.data.cameras.new("Return review"), (7.8, 11, 38))
cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 29
scene.camera = cam
for i, point in enumerate([(0, 16, 13), (23, 32, 9)]):
    lamp = bpy.data.lights.new(f"Service light {i}", "AREA")
    lamp.energy = 4800
    lamp.size = 12
    ob = place(lamp.name, lamp, point)
    ob.rotation_euler = (aim - ob.location).to_track_quat("-Z", "Y").to_euler()
scene.world = bpy.data.worlds.new("Light background")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (.88, .93, 1., 1.)
bg.inputs[1].default_value = .75
scene.render.engine = "CYCLES"
scene.cycles.samples = 8
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x = 1680
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

def ink(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    graph = mat.node_tree
    node = graph.nodes.new("ShaderNodeEmission")
    node.inputs[0].default_value = mat.diffuse_color
    graph.links.new(node.outputs[0], graph.nodes["Material Output"].inputs[0])
    return mat

dark = ink("Service text", (.013, .035, .068))
purple = ink("Return text", (.38, .012, .165))
blue = ink("Supply text", (.006, .13, .35))

labels = bpy.data.collections.new("Camera labels (hide to orbit)")
scene.collection.children.link(labels)

def label(body, x, y, size, mat=dark):
    font = bpy.data.curves.new(body, "FONT")
    font.body, font.size = body, size
    font.align_x = font.align_y = "CENTER"
    font.materials.append(mat)
    ob = place("Label " + body, font, (x, y, -2))
    ob.parent = cam
    labels.objects.link(ob)
    scene.collection.objects.unlink(ob)

label("G-403   Coolant gas return", -2, 6.55, .79, purple)
label("H-601   Clean nitrogen supply", -2, 5.5, .48, blue)
label("B-404", -7.7, .05, .52, purple)
label("B-401", 8.2, -1.42, .52)
label("Gas Management and\nTreatment Building", -8.8, -3.83, .56)
label("Fuel refining\nand recycling", .5, -3.83, .56)
label("Coolant\npreparation", 9.9, -3.83, .56)

# Direction marker on the long exterior span.
arrow_mesh = bpy.data.meshes.new("Return flow")
bpy.context.view_layer.update()
span = cam.matrix_world.inverted() @ Vector((7.8, 31.4, -4.62))
arrow_mesh.from_pydata([(-.32, 0, 0), (.21, -.19, 0), (.21, .19, 0)], [], [(0, 1, 2)])
arrow_mesh.materials.append(purple)
arrow = bpy.data.objects.new("Direction of G-403", arrow_mesh)
labels.objects.link(arrow)
arrow.parent = cam
arrow.location = (span.x, span.y, -2)

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            sp = area.spaces.active
            sp.camera = cam
            sp.overlay.show_overlays = False
            sp.shading.type = "SOLID"
            sp.shading.color_type = "MATERIAL"
            sp.region_3d.view_perspective = "CAMERA"
            sp.region_3d.view_camera_zoom = 4
            sp.region_3d.view_location = aim
            sp.region_3d.view_distance = 18
scene.render.filepath = "//gas-return.png"
bpy.ops.wm.save_as_mainfile(filepath=str(out / "WISTR-coolant-gas-return.blend"), compress=True)
bpy.ops.render.render(scene=scene.name, write_still=True)
