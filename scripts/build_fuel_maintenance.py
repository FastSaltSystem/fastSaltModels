"""Apply the fuel P&ID to a copy of the G-403 site. Run in Blender from the repo root."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
import tomllib

import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from textual_graphics.installation_piping import fillet_path

SOURCE = ROOT / "outputs/site-coolant-pid/WISTR-coolant-gas-return.blend"
OUT = ROOT / "outputs/fuel-maintenance-pid"
OUT.mkdir(exist_ok=True)
PID = ROOT.parent / "fastSalt/design/pids/fuel-maintenance"
spec = tomllib.loads((PID / "pid.toml").read_text())
# Revision D adds cooling notes. The circuit and tag definitions are unchanged.
assert spec["revision"] in {"C-working", "D-working"}, spec["revision"]
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
site = bpy.data.scenes["04   Complete installation"]
bpy.context.window.scene = site
bpy.context.view_layer.update()
objects = site.objects
ident = spec["identification"]
sharing = spec["sharing"]
assert len(spec["pairs"]) == 3 and spec["sector_count"] == 6
assert sorted(sharing["sector_to_3d_tank"]) == list(range(1, 7))
sys.path.insert(0,str(ROOT/"scripts"))
from fuel_equipment import make_equipment
from fuel_interface import circuits
assignments = circuits(spec)
result = make_equipment(site,spec)
audits = result.audits
build_distributor = result.build_distributor
build_server = result.build_server
drum = result.drum
group = result.group
line = result.line
local_curve = result.local_curve
materials = result.materials
nodes = result.nodes
plate = result.plate
register = result.register
schedule = result.schedule
solid = result.solid
state = result.state
tags = result.tags
def hide_old(name):
    obj = objects[name]
    obj.hide_render = obj.hide_viewport = True
    obj["fm_superseded"] = True


def centers(obj):
    # installation_piping.shell_mesh uses 48 outer and 48 inner vertices per station.
    vs = obj.data.vertices
    assert len(vs) % 96 == 0
    return [obj.matrix_world @ ((vs[j].co + vs[j+24].co)*.5)
            for j in range(0, len(vs), 96)]


def match(p, q, name):
    err = (p-q).length
    assert err < .0001, (name, err, p, q)
    audits.append(dict(joint=name, error_m=err))


def high_point(obj, row, j):
    pts = centers(obj)
    z = max(p.z for p in pts)
    runs = [(p, q) for p, q in zip(pts, pts[1:]) if min(p.z, q.z) > z-.00001]
    a, b = max(runs, key=lambda ab: (ab[0]-ab[1]).length)
    assert (b-a).length > .4
    pos = a.lerp(b, .50 + (j-1)*.16)
    tag = row["high_point_sensor"]
    collar = drum(tag, pos, .036, .155, "sensor", tag, axis=b-a)
    collar["line"] = row["transfer_line"]
    collar["indications"] = "Flow and local liquid presence"
    collar["representation"] = "Location marker inside heated bundle"
    row["maximum_z_m"] = z
    row["sensor_xyz_m"] = list(pos)
    row["tube_object"] = obj.name
    assert abs(pos.z-z) < .00001
    return pts


def instrument(tag, pos, color):
    x, y, z = pos
    drum(tag+".stem", (x, y, z-.093), .026, .16, "steel")
    drum(tag+".base", (x, y, z-.145), .065, .03, "edge")
    return drum(tag, pos, .067, .112, color, tag)


# Preserve the service-building branches. Split the visual server volume into
# two distinct vessel symbols and show compressor and controller separately.
for unit in spec["pressure_units"]:
    u, server = unit["unit"], unit["server_3d"]
    group(f"P{u} shared gas unit")
    state.T = objects[server].matrix_world.copy()
    assert list(objects[server]["tank_pair"]) == unit["tanks_3d"]
    for old in ("buffer_tank", "control_box", "front_panel"):
        hide_old(server+"."+old)
    build_server(unit,server)
    feed = "site.fuel_pressure.server_"+str(u)
    objects[feed+"_supply"]["destination"] = unit["surge_tank"]
    ret = objects[feed+"_return"]
    ret["service"] = "Off-gas collection"
    # Terminate the return at the external tee, clear of the surge shell.
    pts = local_curve(ret.name)
    tee = pts[-1]+(pts[-2]-pts[-1]).normalized()*.26
    ret.data.splines[0].points[-1].co = (*(ret.matrix_world.inverted() @ state.T @ tee), 1.)
    assert tee.xy.length > .60
    drum(feed+".tee",tee,.049,.115,"offgas")
    objects[server]["scope"] = "Shared P&ID unit. Illustrative equipment only."
    for sector, f in zip(unit["sectors"], unit["tanks_3d"]):
        assert sharing["sector_to_3d_tank"][sector-1] == f
        name = f"{feed}_tank_{f}"
        # Reuse existing paths for pressure and surge. The third follows their
        # corridor but returns to the collection branch, bypassing both vessels.
        for end, kind in (("supply","pressure"), ("return","surge")):
            o = objects[name+"_"+end]
            o["service"] = kind+" header"
            o["source_tag"] = unit[kind+"_tank"]
            o["scope"] = "Retained route to selector rack"
            o.data.materials.clear()
            o.data.materials.append(materials[kind])
            p = local_curve(o.name)[0]
            if kind == "surge":
                line(name+".surge_link", [p,(-.437,p.y,p.z),(-.437,p.y,1.02),(-.34,p.y,1.02)],kind)
            else:
                line(name+".pressure_link", [p,(-.32,p.y,p.z)],kind)
        pts = local_curve(name+"_return")
        takeoff = local_curve(feed+"_return")[-1]
        # Offset the full path sideways and below the surge run.
        pp = [p+Vector((-.085,.10,-.06)) for p in pts]
        line(name+".offgas", [takeoff,(tee.x,pp[0].y,.85),(tee.x,pp[0].y,pp[0].z),
                              *pp[1:], pts[-1]+Vector((0,.10,-.06))], "offgas", .015, bend=0)
        match(nodes[name+".offgas"][0],state.T@takeoff,name+".offgas tee")



def tank_shell(tk):
    solid(tk+".floor", (0, 0, -5.43), (3.5, 1.25, .06), "edge")
    solid(tk+".rear", (0, .6, -2.745), (3.5,.05,5.31), "steel")
    solid(tk+".front", (0,-.6,-2.745), (3.5,.05,5.31), "steel")
    for i,x in enumerate((-1.725,-.58,.58,1.725)):
        solid(tk+f".wall{i}", (x,0,-2.74), (.05,1.15,5.34), "steel" if i in (0,3) else "edge")
    for sign in (-1,1):
        solid(tk+f".badge{sign}", (0,.64*sign,-1.42), (2.05,.048,.39), "edge")
        if sign == -1:
            plate(tk+".name",tk,(0,-.667,-1.42),.235)


def gas_rack(tk, f, u):
    # Common headers on each tank. The bank has two selectors per compartment.
    name = f"site.fuel_pressure.server_{u}_tank_{f}"
    for i, (mat,y,z) in enumerate((("pressure",-.28,.52),("surge",0,.61),("offgas",.28,.7))):
        inlet = (state.T.inverted() @ nodes[name+".offgas"][-1] if i==2
                 else local_curve(name+("_supply" if i==0 else "_return"))[-1])
        x = -1.85-i*.074
        h = tk+"."+mat
        line(h,[inlet,(x,inlet.y,inlet.z),(x,y,inlet.z),(x,y,z),(1.47,y,z)],mat,.021)
        match(nodes[h][0],state.T@inlet,h)
    for post in (-.66,.66,1.45):
        for y in (-.535,.535):
            solid(tk+f".post{post}.{y}",(post,y,.402),(.04,.04,.66),"edge")
        solid(tk+f".frame{post}",(post,0,.738),(.04,1.11,.037),"edge")


def circuit(row,j,x,entry,gas):
    tank, tag = row["storage"], row["transfer_line"]
    # Only a back panel represents the compartment, so no fill level is implied.
    panel = solid(tank,(x,.566,-2.74),(1.09,.017,5.25),"inside",tank)
    panel["paired_regions"] = row["pair"]
    solid(tank+".badge",(x+.184,.535,-1.38),(.672,.035,.53),"ink")
    plate(tank+".text",tank+"\n"+row["pair"],(x+.184,.514,-1.38),.112)
    for key,offset,color in (("level_sensor",-.14,"sensor"),("pressure_sensor",.16,"steel")):
        instrument(row[key],(x+.23+offset,.04,.238),color)
    fx = x-.22
    # Three independent drops, each from its existing lid nozzle.
    depth = -.28-.14*j
    line(tag+".drop",[entry,(entry.x,entry.y,depth),(fx,entry.y,depth),
                       (fx,entry.y,-5.29)],"fuel",.025)
    match(nodes[tag+".drop"][0], state.T@entry, tag+".nozzle")
    drum(tag+".end",(fx,entry.y,-5.26),.045,.075,"returnline")
    for key, y, color in (("core_valve",-.407,"core"),("storage_valve",.407,"storage")):
        v = row[key]
        block = solid(v,(x,y,.317),(.235,.187,.135),color,v)
        block["positions"] = "Add pressure / Reduce pressure / Maintain / Off-gas"
        block["region"] = tank
        drum(v+".drive",(x,y,.442),.078,.12,"edge")
        drum(v+".cap",(x,y,.505),.084,.034,color)
        for i,(mat,hy,hz) in enumerate((("pressure",-.28,.52),("surge",0,.61),("offgas",.28,.7))):
            dx = x+(.072*(i-1))
            yy = y+(.09 if y<0 else -.09)
            # Opposing bank branches approach each header from different stations.
            tx = dx+(.032 if y>0 else -.032)
            line(v+"."+mat,[(tx,hy,hz),(tx,hy,.4+i*.02),(dx,yy,.4+i*.02),
                              (dx,yy,.317)],mat,.011,bend=.016)
        if key=="core_valve":
            # The old top tube stops at the roof. Redirect its extension above
            # the compartment to the core-side selector within the header space.
            lane = -.355 + j*.076
            depth_gas = -.15 - .042*j
            line(v+".gas",[gas,(gas.x,gas.y,depth_gas),(gas.x,lane,depth_gas),
                            (x,lane,depth_gas),(x,lane,.175),(x,y,.175),(x,y,.27)],color,.0125)
            match(nodes[v+".gas"][0],state.T@gas,v+".gas")
        else:
            line(v+".gas",[(x,y,.27),(x,y,-.24)],color,.0125, "G-FM-S"+tag[-2:])
    return fx,entry.y


for sector,f in enumerate(sharing["sector_to_3d_tank"],1):
    unit = next(q for q in spec["pressure_units"] if sector in q["sectors"])
    u = unit["unit"]
    tk = ident["storage_tank"].format(sector=sector)
    group(f"{tk}  F{f}  Sector {sector}")
    tank = f"equipment.fuel_storage_{f}"
    lid = objects[tank+".lid"]
    for modifier in list(lid.modifiers):
        if modifier.type == "BEVEL":
            lid.modifiers.remove(modifier)
    for face in lid.data.polygons:
        face.use_smooth = False
    lid.data.materials.clear()
    lid.data.materials.append(materials["steel"])
    state.T = lid.matrix_world.copy()
    assert all(abs(a-b)<.001 for a,b in zip(objects[tank+".closed_tank"].dimensions,(3.5,1.25,5.4)))
    register(objects[tank],tk,sector=sector,pressure_unit=u)
    hide_old(tank+".closed_tank")
    tank_shell(tk)
    gas_rack(tk,f,u)
    for j,pair in enumerate(spec["pairs"]):
        idx = (sector-1)*3+j+1
        row = assignments[idx-1]
        nozzles = {}
        state.T = Matrix.Identity(4)
        for kind in ("bottom_50mm","top_25mm"):
            member = f"pair_{j+1}_{kind}"
            obj = objects[f"connections.fuel_services.sector_{sector}."+member]
            nozzle = objects[f"connections.fuel_services.tank_{f}."+member+".nozzle"]
            core = objects[f"reactor.core_tubes_{sector}."+member]
            if kind.startswith("bottom"):
                tag = row["transfer_line"]
                register(obj,tag,compartment=row["storage"])
                points = high_point(obj,row,j)
                color = "fuel"
            else:
                tag = f"G-FM-C{idx:02d}"
                register(obj,tag,selector=row["core_valve"])
                points = centers(obj)
                color = "core"
            for item in (nozzle,obj):
                item.data.materials.clear()
                item.data.materials.append(materials[color])
            lower, upper = centers(nozzle)
            match(points[-1],upper,tag+".roof")
            match(points[0],core.matrix_world@Vector(core["termination"]),tag+".plug")
            nozzles[color] = lid.matrix_world.inverted() @ lower
        state.T = lid.matrix_world.copy()
        fx,fy = circuit(row,j,(j-1)*1.16,nozzles["fuel"],nozzles["core"])
        schedule.append(row)
        pair_name = f"site.salt_distribution.tank_{f}_pair."
        if j==0:
            start = local_curve(pair_name+"return")[-1]
            end = Vector((fx,fy,-4.92))
            line(tk+".FR",[start,(-1.64,start.y,start.z),(-1.64,start.y,end.z),end],"returnline",.024)
            objects[pair_name+"return"]["takeoff"] = row["transfer_line"]
            match(nodes[tk+".FR"][0],state.T@start,tk+".FR floor")
            match(nodes[tk+".FR"][1],state.T@end,tk+".FR tee")
        if j==2:
            start = local_curve(pair_name+"supply")[-1]
            line(tk+".FA",[start,(-1.65,start.y,start.z),(-1.65,-.43,start.z),
                            (fx,-.43,start.z),(fx,-.43,-4.95),(fx,fy,-4.95)],"fuel",.024)
            match(nodes[tk+".FA"][0],state.T@start,tk+".FA floor")
            match(nodes[tk+".FA"][1],state.T@Vector((fx,fy,-4.95)),tk+".FA tee")
            objects[pair_name+"supply"]["destination"] = row["storage"]

hide_old("site.salt_distribution.fuel_valve_box")
build_distributor()
bpy.context.view_layer.update()
assert len(schedule)==18 and len(audits)==156, len(audits)
for prefix, expected in (("TK-FM-",24),("US-FM-",18),("LT-FM-",18),("PT-FM-",24),
                         ("XV-FM-",36),("G-FM-C",18),("G-FM-S",18),("F-FM-",18),
                         ("K-FM-",3),("V-FM-",6),("PDC-FM-",3),("P-FM-",2)):
    assert sum(t.startswith(prefix) for t in tags) == expected,prefix
assert all(objects[obj]["pid_tag"]==key for key,obj in tags.items())
check_dir = PID/"outputs/current"
if (check_dir/"pid-checks.json").exists():
    manifest = json.loads((check_dir/"pid-checks.json").read_text())
    assert manifest["inputs"]["pid.toml"] == hashlib.sha256((PID/"pid.toml").read_bytes()).hexdigest()
    with (check_dir/"sector-tag-schedule.csv").open() as src:
        rows = list(csv.DictReader(src))
    assert len(rows)==len(schedule)
    for expected,row in zip(rows,schedule):
        assert all(str(row[key])==val for key,val in expected.items()),row
    assert manifest["shared_units"] == spec["pressure_units"]
    print("Verified all 18 sector assignments and three units against P&ID registers.")
report = dict(source=SOURCE.name,revision=spec["revision"],tag_objects=tags,circuits=schedule,
              endpoint_checks=audits,scope="Visual model only. Pump sharing, sealing and detailed equipment fit open.")
(OUT/"review.json").write_text(json.dumps(report,indent=2)+"\n")
print("PID verification",len(tags),len(audits))


# These are linked views. Omit the selected covers here only.
def review(title, filename, keep, target, eye, width, heading, sub, legend):
    scene = bpy.data.scenes.new(title)
    for ob in site.objects:
        if (ob.type in {"MESH","CURVE","FONT"} and not ob.get("fm_superseded")
                and not ob.hide_render and keep(ob)):
            scene.collection.objects.link(ob)
    bpy.context.window.scene = scene
    cam = bpy.data.objects.new(title+".camera",bpy.data.cameras.new(title))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = width
    cam.location = Vector(target)+Vector(eye).normalized()*width*1.8
    cam.rotation_euler = (-Vector(eye)).to_track_quat("-Z","Y").to_euler()
    cam.data.clip_end = 300
    scene.world = bpy.data.worlds.new(title)
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (.82,.87,.91,1)
    bg.inputs[1].default_value = 1
    for offset,strength in [((-.45,-.55,.9),2.6),((.6,.32,.75),1.65)]:
        light = bpy.data.lights.new("FM studio", "AREA")
        light.energy,light.size = strength*width**2,.63*width
        lamp = bpy.data.objects.new(title+".light",light)
        scene.collection.objects.link(lamp)
        lamp.location = Vector(target)+Vector(offset)*width
        lamp.rotation_euler = (-Vector(offset)).to_track_quat("-Z","Y").to_euler()
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 6
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.resolution_x,scene.render.resolution_y = 1600,1120
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(OUT / (filename+".png"))
    scene.view_settings.view_transform = "Standard"
    caption = bpy.data.collections.new(title[:2]+"   Camera labels")
    scene.collection.children.link(caption)

    def label(body, x, y, size, color):
        font = bpy.data.curves.new(body,"FONT")
        font.body, font.size = body,size*width
        font.align_y = "CENTER"
        mat = bpy.data.materials.new("Caption "+color)
        mat.use_nodes = True
        mat.diffuse_color = materials[color].diffuse_color
        shader = mat.node_tree.nodes.new("ShaderNodeEmission")
        shader.inputs[0].default_value = mat.diffuse_color
        mat.node_tree.links.new(shader.outputs[0],mat.node_tree.nodes["Material Output"].inputs[0])
        font.materials.append(mat)
        ob = bpy.data.objects.new("FM caption "+body[:35],font)
        caption.objects.link(ob)
        ob.parent = cam
        ob.location = (x*width,y*width,-.45)
        ob.visible_shadow = False
        ob.hide_set(True)
    label(heading,-.464,.311,.028,"ink")
    label(sub,-.463,.275,.016,"edge")
    if filename=="overview":
        for tank_id, text in ((1,"P1"),(3,"P2"),(5,"P3")):
            loc = objects[f"equipment.fuel_storage_{tank_id}.lid"].matrix_world.translation
            local = cam.rotation_euler.to_quaternion().inverted() @ (loc-Vector(target))
            if tank_id == 1:
                label(text,-.123,.188,.021,"ink")
            else:
                label(text,local.x*1.36/width-.014,local.y*1.27/width-.032,.021,"ink")
    for j, (description,color) in enumerate(legend):
        label(description,-.463+j*.93/len(legend),-.313,.016,color)
    bpy.context.view_layer.update()
    scene["focus"] = target
    return scene


def overview(ob):
    n = ob.name
    if n.startswith("site.salt_distribution.cladding_saddle"):
        return False
    if n.startswith("site.salt_distribution."):
        return "coolant" not in n and "refiner_to" not in n
    return n.startswith(("FM.","equipment.fuel_storage_", "equipment.fuel_pressure_server_",
                         "connections.fuel_services.", "reactor.vessel.", "reactor.sector_plug_",
                         "site.fuel_pressure.server_"))


def six(ob):
    n = ob.name
    if n.startswith("FM.US-FM-"):
        return False
    if n.startswith("equipment.fuel_storage_6."):
        return "stiffener" not in n and "lifting" not in n
    if n.startswith("connections.fuel_services.tank_6."):
        return True
    return any(c.name.startswith("FM | TK-FM-01 ") for c in ob.users_collection) and not (
        n.endswith((".front",".wall0",".wall3",".name")) or ".badge-" in n or ".badge1" in n)


def pair(ob):
    n = ob.name
    if n.startswith("FM.US-FM-"):
        return False
    if n.startswith("FM."):
        return any(c.name.startswith(("FM | TK-FM-01 ","FM | TK-FM-06 ","FM | P3 ")) for c in ob.users_collection)
    return n.startswith(("equipment.fuel_storage_5.","equipment.fuel_storage_6.",
                         "equipment.fuel_pressure_server_3.","site.fuel_pressure.server_3_tank_",
                         "connections.fuel_services.tank_5.","connections.fuel_services.tank_6."))


def instruments(ob):
    n = ob.name
    return ((n.startswith("connections.fuel_services.sector_1.pair_") and "bottom" in n)
            or n in ("FM.US-FM-01","FM.US-FM-02","FM.US-FM-03"))


def selectors(ob):
    if not six(ob) or ".drop" in ob.name:
        return False
    if ob.name.startswith("FM.TK-FM-01"):
        return any(k in ob.name for k in (".pressure",".surge",".offgas",".post",".frame"))
    return True


def pump(ob):
    return ob.name.startswith(("FM.P-FM-", "FM.distributor.","site.salt_distribution.valve_box_skid"))


views = [
    review("16   Fuel maintenance","overview",overview,(0,0,-5),(10,-24,36),53,
           "Fuel maintenance    /    Six sectors", "Six storage tanks and three shared gas units around the reactor vessel",
           [("P1    F1 + F2    /    sectors 2 + 3","ink"),("P2    F3 + F4    /    sectors 4 + 5","ink"),("P3    F5 + F6    /    sectors 6 + 1","ink")]),
    review("17   Pressure unit and tanks","pair",pair,(12.25,.65,-6.14),(-7,-12,8),14.8,
           "Shared pressure unit    /    P3", "TK-FM-06 and TK-FM-01 share V-FM-05, V-FM-06, K-FM-03 and PDC-FM-03",
           [("Pressure header","pressure"),("Surge header","surge"),("Off-gas return","offgas")]),
    review("18   Tank section","tank",six,(12.52,1,-5.99),(-1,-14,4),13.45,
           "TK-FM-01    /    Storage compartments", "Sector 1    /    F6      •      Three paired regions in one tank      •      Front and end panels removed",
           [("Fuel transfer and addition","returnline"),("Core gas","core"),("Storage gas","storage"),("LT and PT on each bay","ink")]),
    review("19   Gas selectors","selectors",selectors,(12.46,1,-3.36),(-2,-6,8),5.95,
           "Gas selectors    /    Sector 1","Three core selectors in front and three storage selectors behind",
           [("Pressure","pressure"),("Surge","surge"),("Off-gas","offgas"),("LT   Level","ink"),("PT   Pressure","edge")]),
    review("20   High point sensors","sensors",instruments,(8.17,.68,-1.45),(.10,-1,.09),3.27,
           "Ultrasonic sensors    /    Sector 1","Gas lines and insulation hidden      •      Gold collars mark the three transfer-line high points",
           [("US-FM-01    /    R1 + R2","ink"),("US-FM-02    /    R3 + R4","ink"),("US-FM-03    /    R5 + R6","ink")]),
    review("21   Metering functions","metering",pump,(0,9.1,-8.46),(3,-7,12),7.35,
           "Fuel metering    /    Distributor cutaway","Representative pumps only      •      Sharing and internal distribution remain open",
           [("P-FM-01    /    Addition to R5 + R6","ink"),("P-FM-02    /    Withdrawal from the R1 + R2 line","ink")])
]
bpy.context.window.scene = views[2]
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            sp = area.spaces.active
            sp.overlay.show_overlays = False
            sp.shading.type, sp.shading.color_type = "SOLID","MATERIAL"
            sp.region_3d.view_location = Vector(views[2]["focus"])
            sp.region_3d.view_distance = 8.1
            sp.region_3d.view_rotation = views[2].camera.rotation_euler.to_quaternion()
            sp.use_local_camera = False
            sp.camera = views[2].camera
            sp.region_3d.view_camera_zoom = 4
            sp.region_3d.view_perspective = "CAMERA"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"WISTR-fuel-maintenance.blend"),compress=True)
if "--build-only" not in sys.argv:
    for scene in views:
        bpy.ops.render.render(scene=scene.name,write_still=True)
