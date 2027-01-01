"""Pressure units, instrumentation and distributor shared with the P&ID study."""
from types import SimpleNamespace
import math
import bpy
import bmesh
from mathutils import Matrix, Vector
from textual_graphics.installation_piping import fillet_path


def make_equipment(site,spec):
    objects = site.objects
    state = SimpleNamespace()
    collection = None
    colors = dict(steel="849cad", edge="38526a", inside="e2edf2", fuel="d97c24",
                  core="207cb9", storage="1c9b91", offgas="9456ae", sensor="f4be31",
                  pressure="366db4", surge="1b978b", returnline="b35430", ink="173652",
                  face="e1e9ed", light="f4fbff")
    materials = {}
    for key, value in colors.items():
        m = bpy.data.materials.new("FM " + key)
        m.diffuse_color = tuple((x / 255)**2.2 for x in bytes.fromhex(value)) + (1,)
        m.metallic, m.roughness = .14, .36
        m.use_nodes = True
        shader = m.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = m.diffuse_color
        shader.inputs["Metallic"].default_value = .18
        shader.inputs["Roughness"].default_value = .4
        materials[key] = m

    parts, tags, schedule, audits, nodes = {}, {}, [], [], {}
    state.T = Matrix.Identity(4)


    def group(name):
        nonlocal collection
        collection = bpy.data.collections.new("FM | " + name)
        site.collection.children.link(collection)


    def register(ob, tag, **meta):
        if tag:
            assert tag not in tags, tag
            tags[tag] = ob.name
            ob["pid_tag"] = tag
        for key, val in meta.items():
            ob[key] = val
        return ob


    def add(name, data, xyz, mat, tag=None, rot=None):
        obj = bpy.data.objects.new("FM." + name, data)
        collection.objects.link(obj)
        obj.matrix_world = state.T @ Matrix.Translation(Vector(xyz)) @ (rot or Matrix.Identity(4))
        data.materials.append(materials[mat])
        parts[obj.name] = obj
        return register(obj, tag)


    def solid(name, xyz, dims, mat, tag=None, axis=None):
        bm = bmesh.new()
        if axis is None:
            bmesh.ops.create_cube(bm, size=1)
            bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts[:])
            rot = None
        else:
            r, h = dims
            bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=r, depth=h)
            rot = Vector(axis).to_track_quat("Z", "Y").to_matrix().to_4x4()
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        ob = add(name, mesh, xyz, mat, tag, rot)
        bevel = ob.modifiers.new("Edge", "BEVEL")
        bevel.width = min(.014, min(dims)*.13)
        bevel.segments = 2
        return ob


    def drum(name, xyz, r, h, mat, tag=None, axis=(0, 0, 1)):
        return solid(name, xyz, (r, h), mat, tag, axis)


    def line(name, pts, mat, radius=.016, tag=None, bend=.043):
        points = fillet_path(pts, bend)[0] if bend else list(map(Vector, pts))
        c = bpy.data.curves.new(name, "CURVE")
        c.dimensions = "3D"
        c.bevel_depth, c.bevel_resolution, c.use_fill_caps = radius, 3, True
        sp = c.splines.new("POLY")
        sp.points.add(len(points)-1)
        for v, p in zip(sp.points, points):
            v.co = (*p, 1)
        ob = add(name, c, (0, 0, 0), mat, tag)
        nodes[name] = [state.T @ points[0], state.T @ points[-1]]
        return ob


    def local_curve(name):
        obj = objects[name]
        return [state.T.inverted() @ obj.matrix_world @ p.co.xyz for p in obj.data.splines[0].points]


    def plate(name, body, pos, size):
        font = bpy.data.curves.new(name, "FONT")
        font.body, font.size = body, size
        font.align_x = font.align_y = "CENTER"
        return add(name, font, pos, "light", rot=Matrix.Rotation(math.pi/2, 4, "X"))


    def build_server(unit,server):
        for kind, height, sensor in (("surge", .72, "surge_sensor"), ("pressure", 1.93, "pressure_sensor")):
            tag = unit[kind+"_tank"]
            drum(tag, (0, 0, height), .403, 1.13, kind, tag)
            for k in (-1, 1):
                drum(tag+f".band{k}", (0, 0, height+.45*k), .414, .04, "steel")
            solid(tag+".badge", (0, -.4, height), (.57, .04, .18), "edge")
            plate(tag+".text", tag, (0, -.422, height), .094)
            pt = unit[sensor]
            drum(pt, (0, -.44, height+.26), .087, .14, "sensor", pt, (0, 1, 0))
            drum(pt+".face", (0, -.514, height+.26), .063, .012, "face", axis=(0, 1, 0))
        drum(server+".mount", (0,0,.12), .36,.09,"edge")
        drum(server+".spacer", (0,0,1.33), .30,.11,"edge")
        k = unit["compressor"]
        drum(k, (-.11, 0, 2.65), .16,.54, "steel", k, (0,1,0))
        solid(unit["controller"], (.18,0,2.7), (.29,.55,.38), "edge", unit["controller"])
        solid(k+".display", (.18,-.281,2.73), (.22,.025,.14), "surge")
        line(k+".P", [(-.13,0,2.49),(-.13,0,2.7)], "pressure",.032)
        line(k+".S", [(.38,0,.65),(.49,0,.65),(.49,0,2.92),(-.11,0,2.92),(-.11,0,2.8)], "surge",.032)

    def build_distributor():
        # Show a representative pair inside the distributor reservation. Sharing is TBD.
        group("Metering functions | sharing open")
        state.T = Matrix.Translation((0,9.1,-8.45))
        solid("distributor.floor",(0,0,-.535),(1.6,3,.07),"edge")
        for side in (-1,1):
            solid(f"distributor.side{side}",(.77*side,0,0),(.06,3,1.08),"steel")
            solid(f"distributor.end{side}",(0,1.47*side,0),(1.48,.06,1.08),"steel")
        for key,side,color,service in (("add_pump",-1,"fuel","supply"),("remove_pump",1,"returnline","return")):
            tag = spec["equipment"][key]
            pump = drum(tag,(.35*side,0,0),.157,.63,color,tag,(0,1,0))
            pump["scope"] = "Representative metering function only. Sharing TBD."
            for end in (-1,1):
                drum(tag+str(end),(.35*side,.31*end,0),.19,.061,"edge",axis=(0,1,0))
            p = local_curve("site.salt_distribution.refiner_to_distributor."+service)[-1]
            line(tag+".external",[p,(p.x,1.26,p.z),(.35*side,1.26,p.z),(.35*side,1.26,0),
                                  (.35*side,.33,0)],color,.024)
            line(tag+".boundary",[(.35*side,-.33,0),(.35*side,-.9,0),(.35*side,-.9,-.49)],color,.024)
            solid(tag+".legend",(.35*side,0,.18),(.545,.246,.035),"ink")
            font = bpy.data.curves.new(tag+".caption","FONT")
            font.body, font.size, font.align_x, font.align_y = tag,.099,"CENTER","CENTER"
            add(tag+".caption",font,(.35*side,0,.201),"light")
        state.T = Matrix.Identity(4)

    return SimpleNamespace(
        audits=audits,
        build_distributor=build_distributor,
        build_server=build_server,
        drum=drum,
        group=group,
        line=line,
        local_curve=local_curve,
        materials=materials,
        nodes=nodes,
        plate=plate,
        register=register,
        schedule=schedule,
        solid=solid,
        state=state,
        tags=tags,
    )
