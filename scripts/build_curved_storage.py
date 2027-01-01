"""Isolated vessel storage layout study. Run in Blender from fastSaltModels."""
import math
import sys
import csv
import json
import re
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from textual_graphics.installation_piping import fillet_path, shell_mesh
from textual_graphics.installation_bundles import jacket, frames

SRC = ROOT / "outputs/fuel-maintenance-pid"
OUT = ROOT / "outputs/vessel-storage"
OUT.mkdir(exist_ok=True)
data = json.loads((SRC/"review.json").read_text())
bpy.ops.wm.open_mainfile(filepath=str(SRC/"WISTR-fuel-maintenance.blend"))
site = bpy.data.scenes["04   Complete installation"]
bpy.context.window.scene = site
bpy.context.view_layer.update()
src = site.objects
old_scenes = list(bpy.data.scenes)
main = bpy.data.scenes.new("01   Vessel and six tanks")
bpy.context.window.scene = main
sys.path.insert(0,str(ROOT/"scripts"))
from fuel_tanks import build_tanks, mesh_points, polar, rad, Z, material, path, length
from mathutils import Vector as V
# Read the actual radii rather than rotated world bounding boxes.
base = mesh_points(src["reactor.vessel.bottom_plate"])
rv = max(p.xy.length for p in base)
floor = min(p.z for p in base)
lip_z = min(p.z for p in mesh_points(src["reactor.vessel.wall"]) if p.xy.length>rv+.2)
assert abs(rv-3.27)<.001 and abs(floor+8.40)<.001
dim = src["equipment.fuel_storage_1.closed_tank"].dimensions
gross = dim.x*dim.y*dim.z
result = build_tanks(main,data,rv,floor,gross,src=src,lip_z=lip_z)
all_parts = result.all_parts
arc = result.arc
fixed = result.fixed
group = result.group
inner = result.inner
outer = result.outer
runs = result.runs
select_group = result.select_group
tank_report = result.tank_report
top = result.top
print(tank_report,flush=True)
for kind in ("fuel","gas"):
    sel = [r for r in runs if r["service"]==kind]
    print(kind,sum(r["original_m"] for r in sel),sum(r["proposed_m"] for r in sel),flush=True)


def tree(o):
    return BVHTree.FromPolygons(mesh_points(o),[p.vertices[:] for p in o.data.polygons])


screen = {o:tree(o) for o in fixed}
clashes = []
for ob in all_parts:
    if not ob["sector"] or ob.type!="MESH" or ob["part"] in ("mount","bracket","bolt"):
        continue
    model = tree(ob)
    for other,t in screen.items():
        if model.overlap(t):
            clashes.append((ob.name,other.name))
print("Shell, cap and nozzle intersections",len(clashes),clashes[:15],flush=True)


# Check jacket/drops, collar locations and bracket seats separately.
for block in range(1,7):
    ours = [o for o in all_parts if o["sector"]==block and o.type=="MESH"]
    loop = [o for o in ours if o["part"] in ("gas","fuel","absorber_jacket") and
            not o.name.endswith((".drop",".stub"))]
    tubes = [o for o in loop if o["part"]!="absorber_jacket"]
    assert len(tubes)==6
    drops = [o for o in ours if o.name.endswith(".drop")]
    for subset in (loop,drops):
        trees = [tree(o) for o in subset]
        for i,o in enumerate(subset):
            for j in range(i):
                if trees[i].overlap(trees[j]):
                    clashes.append((o.name,subset[j].name))
    for ob in ours:
        if ob["part"]=="mount":
            if ob.name.endswith("vessel_pad"):
                assert tree(ob).overlap(screen[next(q for q in fixed if q.name.endswith("vessel.wall"))])
            else:
                assert tree(ob).overlap(tree(next(q for q in ours if q.name.endswith(".back"))))
print("Selected clashes",len(clashes),clashes[:15],flush=True)
assert not clashes, clashes[:5]
assert len(runs)==36
assert len([o for o in all_parts if o.name.endswith("vessel_pad")])==24
assert len([o for o in all_parts if o["part"]=="sensor"])==18
with (OUT/"runs.csv").open("w") as f:
    w=csv.DictWriter(f,fieldnames=runs[0].keys())
    w.writeheader()
    w.writerows(runs)
report = dict(tanks=tank_report,existing_per_tank_m3=gross, vessel_radius_m=rv,
              tank_inner_m=inner,tank_outer_m=outer,top_m=top,bottom_m=floor,
              interfaces="Plug to tank lid including old nozzle. In-tank drops excluded.",
              brackets=24,selected_intersections=clashes, lengths=runs)
(OUT/"study.json").write_text(json.dumps(report,indent=2)+"\n")

# Remove source scenes and unrelated data from the independent study file.
bpy.data.batch_remove(ids=old_scenes)
keep_set = set(all_parts)
bpy.data.batch_remove(ids=[ob for ob in bpy.data.objects if ob not in keep_set])
bpy.data.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()


def study(name,keep):
    sc = bpy.data.scenes.new(name)
    for ob in all_parts:
        if keep(ob):
            sc.collection.objects.link(ob)
    return sc


def open_front(ob):
    if ob["sector"] not in (1,2):
        return True
    n = ob.name
    return not (n.endswith((".outer",".tag",".badge",".heated_bundle",".lid"))
                or re.search(r"\.(edge|band)\d+$",n))


def bare(ob):
    return ob["sector"]==0 or ".mount" in ob.name or ob["sector"] in (2,4,6)


def rack(ob):
    return ob["sector"]==0 or ob["part"] in ("mount","bracket","bolt") or ob["sector"]==1


cut = study("02   Tank cutaway",open_front)
seats = study("03   Vessel brackets",bare)
one = study("04   Single tank and mounts",rack)
plan = study("05   Plan",lambda o:True)
side = study("06   Side elevation",lambda o:True)
zoom = study("07   Bracket detail",lambda o:o.name.startswith("TK-FM-01.mount01"))
# Local skin sections expose the joint without changing the assembly.
group = select_group("Mount detail | local wall excerpts")
for name,r0,r1,material in (("Vessel section",rv-.07,rv,"vessel"),
                             ("Storage section",inner,inner+.03,"tank")):
    sample = arc(name,r0,r1,61.25,67.4,top-.79,top-.18,material)
    zoom.collection.objects.link(sample)
    group.objects.unlink(sample)
# Camera captions live only in renders. The solid view stays clear while orbiting.
def setup(sc,file,at,direction,width,head,sub,foot):
    bpy.context.window.scene = sc
    cam = bpy.data.objects.new("Camera "+file,bpy.data.cameras.new(file))
    sc.collection.objects.link(cam)
    cam.location = V(at)+V(direction).normalized()*max(width*1.9,10)
    cam.rotation_euler = (-V(direction)).to_track_quat("-Z","Y").to_euler()
    cam.data.type, cam.data.ortho_scale = "ORTHO",width
    sc.camera = cam
    sc.world = bpy.data.worlds.new("Studio "+file)
    sc.world.use_nodes=True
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
    sc.cycles.samples = 8
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"
    for j,(text,y,size) in enumerate(((head,.357,.028),(sub,.322,.016),(foot,-.358,.016))):
        d=bpy.data.curves.new(text,"FONT")
        d.body,d.align_y,d.size=text,"CENTER",size*width
        m=bpy.data.materials.new("Caption")
        m.use_nodes=True
        shade=m.node_tree.nodes.new("ShaderNodeEmission")
        shade.inputs[0].default_value=(.015,.048,.089,1)
        m.node_tree.links.new(shade.outputs[0],m.node_tree.nodes["Material Output"].inputs[0])
        d.materials.append(m)
        o=bpy.data.objects.new("Caption "+file+str(j),d)
        sc.collection.objects.link(o)
        o.parent=cam
        o.location=(-.457*width,y*width,-.5)
        o.hide_set(True)
        o.visible_shadow=False
    return sc


views = [
    setup(main,"vessel",(0,0,-4.7),(.25,1,.56),19.4,
          "WISTR    /    Vessel-mounted fuel storage",
          "Six curved tanks beneath the hot outlets     •     23.625 m³ gross per tank",
          "Orange   Hot outlet          Blue   Cold inlet          Silver   Shortened tube bundle"),
    setup(cut,"section",(0,1.15,-4.98),(-.12,1,.26),17.6,
          "Storage compartments    /    Sectors 1 and 2",
          "Front walls, lids and two bundle jackets removed",
          "Orange   Fuel transfer          Blue   Core gas          Gold   High-point sensor"),
    setup(seats,"brackets",(0,.7,-5),(.5,1,.28),17.8,
          "Bracket positions    /    Alternate tanks hidden",
          "Four illustrative mounts per tank     •     Vessel shoes shown in bronze",
          "The mounting gap is a layout allowance. Loads and attachment details remain open."),
    setup(one,"single",(0,0,-4.92),(.7,1,.54),18.6,
          "TK-FM-01    /    One tank in position",
          "Five tank bodies omitted to expose the other mounting positions",
          "The hot outlet passes above the tank. The cold inlet sits alongside it."),
    setup(plan,"plan",(0,0,-4),(0,0,1),20.6,
          "Plan    /    Tanks and coolant nozzles",
          "Two storage tanks between successive cold inlets",
          "Lower vessel radius   3.27 m          Tank inner radius   3.41 m          Outer radius   5.06 m"),
    setup(side,"elevation",(0,0,-4.94),(.259,.966,0),16.65,
          "Elevation    /    Vessel and storage",
          "Tank height   4.40 m     •     Tank roofs at Z = −4.00 m",
          "The bottom plates of the vessel and tanks share the same datum at Z = −8.40 m."),
    setup(zoom,"mount",polar((rv+inner)/2,64,top-.49),(.93,-.36,.37),1.50,
          "Upper mount    /    TK-FM-01",
          "Wall sections shown at the upper bracket",
          "Vessel wall at left     •     Tank wall at right")
]
bpy.context.window.scene=main
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=main.camera
            sp.region_3d.view_location=V((0,0,-4.7))
            sp.region_3d.view_rotation=main.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=12.
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"WISTR-vessel-storage.blend"),compress=True)
for sc in views:
    if "--build-only" in sys.argv:
        break
    if "--views" in sys.argv and Path(sc.render.filepath).stem not in sys.argv[sys.argv.index("--views")+1:]:
        continue
    bpy.ops.render.render(scene=sc.name,write_still=True)
