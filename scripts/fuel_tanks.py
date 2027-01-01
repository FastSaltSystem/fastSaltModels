"""Curved storage tanks, mounts and transfer runs shared with the vessel study."""
from types import SimpleNamespace
import math
import bpy
import bmesh
from mathutils import Matrix, Vector
from textual_graphics.installation_piping import fillet_path, shell_mesh
from textual_graphics.installation_bundles import jacket, frames
rad = math.radians
V = Vector
Z = V((0,0,1))


def polar(r,a,z):
    return V((r*math.cos(rad(a)), r*math.sin(rad(a)), z))


def mesh_points(o):
    return [o.matrix_world@v.co for v in o.data.vertices]


def path(o):
    # Opposing outer vertices on each station of installation_piping.shell_mesh.
    pts = mesh_points(o)
    assert len(pts)%96 == 0
    return [(pts[k]+pts[k+24])/2 for k in range(0,len(pts),96)]


def length(pts):
    return sum((p-q).length for p,q in zip(pts,pts[1:]))


def material(name, hexcolor, metal=.35, rough=.32):
    color = tuple((v/255)**2.2 for v in bytes.fromhex(hexcolor))+(1.,)
    m = bpy.data.materials.new("Arc | "+name)
    m.diffuse_color = color
    m.use_nodes = True
    shader = m.node_tree.nodes.get("Principled BSDF")
    for key,value in [("Base Color",color),("Metallic",metal),("Roughness",rough)]:
        shader.inputs[key].default_value = value
    return m




def build_tanks(main,data,rv,floor,gross,*,src=None,heads=None,lip_z=None):
    mats = {k:material(k,c) for k,c in dict(
        vessel="778393", lid="a7b4be", spider="41586c", hot="d56737", cold="3883b8",
        bracket="d09a4d", mount="866336", edge="315262", tank="568c96", tank2="6fa3aa",
        roof="93b3b9", seam="467481", liner="b4cbd1", weld="516d7c", fuel="df7625",
        gas="236697", sensor="ffbf28", ink="21364a", label="eff9ff",
        absorber_jacket="c4d1d7", bolt="c1cbd1").items()}
    groups = {}
    all_parts = []
    group = None
    block = 0


    def select_group(title):
        nonlocal group
        group = bpy.data.collections.new(title)
        main.collection.children.link(group)
        groups[title] = group
        return group


    def put(name,d,mat,at=None,rotation=None):
        obj = bpy.data.objects.new(name,d)
        group.objects.link(obj)
        if at is not None:
            obj.location = at
        if rotation is not None:
            obj.rotation_euler = rotation
        d.materials.clear()
        d.materials.append(mats[mat])
        obj["sector"] = block
        obj["part"] = mat
        all_parts.append(obj)
        return obj


    def mesh(name,verts,faces,mat,bevel=0):
        d = bpy.data.meshes.new(name)
        d.from_pydata(verts,[],faces)
        d.update()
        ob = put(name,d,mat)
        if bevel:
            mod = ob.modifiers.new("Soft edges","BEVEL")
            mod.width = bevel
            mod.segments = 2
        return ob


    class Adapter:
        def mesh(self,name,parent,verts,faces,mat):
            return mesh(name,verts,faces,mat)


    adapter = Adapter()


    def arc(name,r0,r1,a,b,lo,hi,mat,bevel=.002,steps=None):
        # Four vertices per vertical radial cross section.
        n = steps or max(1,math.ceil(abs(b-a)*2))
        verts,faces = [],[]
        for i in range(n+1):
            t = a+(b-a)*i/n
            verts.extend(polar(r,t,z) for r,z in [(r0,lo),(r1,lo),(r1,hi),(r0,hi)])
            if i:
                for j in range(4):
                    u,v = 4*i+j,4*i+(j+1)%4
                    faces.append((u-4,u,v,v-4))
        faces += [(0,1,2,3),tuple(4*n+j for j in (3,2,1,0))]
        ob = mesh(name,verts,faces,mat,bevel)
        for f in ob.data.polygons:
            f.use_smooth = f.index<4*n and f.index%2==1
        return ob


    def box(name,at,dims,a,mat,bevel=.006):
        r = Matrix.Rotation(rad(a),3,"Z")
        p = [at + r @ V((x*dims[0]/2,y*dims[1]/2,z*dims[2]/2))
             for z in (-1,1) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
        f = [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
        return mesh(name,p,f,mat,bevel)


    def pin(name,at,axis,r,h,mat,sides=32):
        axis = axis.normalized()
        side = axis.orthogonal().normalized()
        up = axis.cross(side)
        vs = [at+axis*z+side*(r*math.cos(i*math.tau/sides))+up*(r*math.sin(i*math.tau/sides))
              for z in (-h/2,h/2) for i in range(sides)]
        fs = [(i,(i+1)%sides,(i+1)%sides+sides,i+sides) for i in range(sides)]
        fs += [tuple(reversed(range(sides))),tuple(range(sides,2*sides))]
        ob = mesh(name,vs,fs,mat,.002)
        for f in list(ob.data.polygons)[:sides]:
            f.use_smooth = sides>8
        return ob


    def label(name,body,at,angle,size):
        d = bpy.data.curves.new(name,"FONT")
        d.align_x = d.align_y = "CENTER"
        d.body,d.size,d.extrude = body,size,.001
        return put(name,d,"label",at,(math.pi/2,0,rad(angle+90)))


    def volume(obj):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        assert all(e.is_manifold for e in bm.edges)
        v = bm.calc_volume()
        bm.free()
        return v

    inner = rv+.14
    top = -4.0
    width = 44.
    nseg = 132
    # Polygon correction keeps the meshed envelope equal to the old box volume.
    outer = math.sqrt(inner**2+2*gross/((top-floor)*nseg*math.sin(rad(width/nseg))))
    if src is not None:
        assert top<lip_z
        select_group("Vessel | shell, caps and spider")
    fixed = []
    if src is not None:
        for o in src:
            if o.type!="MESH" or not o.name.startswith(("reactor.vessel.","reactor.spider.",
                        "reactor.hot_outlet_","reactor.cold_inlet_","reactor.cap_",
                        "reactor.sector_plug_","reactor.absorber_plug_")):
                continue
            if "support_" in o.name or o.hide_render or o.get("utility_opening_tool"):
                continue
            n = o.name
            mat = ("hot" if "hot_outlet" in n else "cold" if "cold_inlet" in n else
                   "spider" if "spider" in n or "hook" in n else "lid" if "cap_" in n else
                   "vessel" if "vessel." in n else "edge")
            # Mesh data is copied in world coordinates, independent of site parents.
            d = o.data.copy()
            d.transform(o.matrix_world)
            ob = put("Study."+n,d,mat)
            for p in d.polygons:
                p.material_index = 0
            if mat in ("cold","hot","vessel","spider","lid") or "stepped_body" in n:
                fixed.append(ob)
        assert len([o for o in fixed if o["part"]=="hot"])==6
        print("Radii / base / volume",rv,inner,outer,floor,gross,flush=True)


    def bracket(name,a,z):
        # Two curved shoes linked by a pair of gussets. All hardware is illustrative.
        arc(name+".vessel_pad",rv-.002,rv+.034,a-2.3,a+2.3,z-.184,z+.184,"mount")
        arc(name+".tank_pad",inner-.035,inner+.002,a-2.3,a+2.3,z-.184,z+.184,"mount")
        arc(name+".shelf",rv+.023,inner-.023,a-2.2,a+2.2,z+.046,z+.092,"bracket")
        for side in (-1,1):
            angle = a+side*1.52
            arc(name+f".web{side}",rv+.031,inner-.031,angle-.19,angle+.19,
                z-.121,z+.06,"bracket")
            pin(name+f".fastener{side}",polar((rv+inner)/2,angle,z+.101),Z,.026,.024,"bolt",6)


    def build_tank(tk,a,b):
        mid = (a+b)/2
        material = "tank" if block%2 else "tank2"
        select_group(tk+" | shell and compartments")
        # The outside envelope includes the end plates and lid.
        body = arc(tk+".gross",inner,outer,a,b,floor,top,material,0,nseg)
        v = volume(body)
        assert abs(v-gross)<.0001, v
        all_parts.remove(body)
        bpy.data.objects.remove(body,do_unlink=True)
        arc(tk+".floor",inner,outer,a,b,floor,floor+.04,"edge")
        shell = arc(tk+".outer",outer-.028,outer,a,b,floor+.04,top-.052,material)
        shell["pid_tag"],shell["gross_m3"] = tk,v
        shell["original_tank"] = rows[0]["tank_3d"]
        arc(tk+".back",inner,inner+.03,a,b,floor+.04,top-.052,"liner")
        arc(tk+".lid",inner,outer,a,b,top-.052,top,"roof")
        for j in range(4):
            angle = a+(b-a)*j/3
            l,r = max(a,angle-.2),min(b,angle+.2)
            arc(tk+f".partition{j}",inner+.029,outer-.027,l,r,floor+.04,top-.052,"edge")
        for i,z in enumerate((floor+.11,floor+1.47,floor+2.93,top-.13)):
            arc(tk+f".band{i}",outer-.001,outer+.022,a,b,z-.033,z+.033,"seam")
        for i,x in enumerate((a+.22,b-.22)):
            arc(tk+f".edge{i}",outer,outer+.016,x-.2,x+.2,floor+.05,top-.05,"edge")
        box(tk+".badge",polar(outer+.008,mid,top-.65),(.044,1.24,.34),mid,"ink")
        label(tk+".tag",tk,polar(outer+.034,mid,top-.65),mid,.194)
        for j,row in enumerate(rows):
            angle = a+(j+.5)*width/3
            box(tk+f".bay{j}",polar(inner+.067,angle,top-.95),(.063,.73,.32),angle,"ink")["pid_tag"]=row["storage"]
            label(tk+f".pair{j}",row["pair"],polar(inner+.101,angle,top-.95),angle,.145)
        select_group(tk+" | mounting brackets")
        for i,angle in enumerate((a+5,b-5)):
            for k,z in enumerate((floor+.45,top-.49)):
                bracket(tk+f".mount{i}{k}",angle,z)
        return v


    def metrics(row,kind,old,new):
        tag = row["transfer_line"] if kind=="fuel" else "G-FM-C"+row["transfer_line"][-2:]
        if src is None:
            runs.append(dict(tag=tag, tank=rows[0]["storage"][:-1], service=kind, pair=row["pair"]))
            return tag
        result = dict(sector=block, tank=rows[0]["storage"][:-1], pair=row["pair"], service=kind,
                      tag=tag,original_m=round(length(old),4),proposed_m=round(length(new),4))
        result["saved_m"] = round(length(old)-length(new),4)
        assert result["saved_m"] > 0
        runs.append(result)
        return tag


    def build_bundle(tk,a,b):
        select_group(tk+" | six service tubes")
        # Keep the original plug-end bends and the six existing plug positions.
        # Shift the outer bend between the existing nozzle azimuths.
        phi = 45+(block-1)*60
        base_line = path(src[rows[1]["tube_object"]]) if src is not None else heads[block,1,"fuel"]
        start = base_line[22]+Z*.055
        if block%2:
            theta = phi+16.5
            control = [start,start+polar(.32,phi,0),polar(3.84,theta,-1.455),
                       polar(4.57,theta,-1.455),polar(4.57,theta,top)]
        else:
            theta = phi+6.3
            control = [start,polar(4.57,theta,-1.455),polar(4.57,theta,top)]
        pts = fillet_path(control,.30)[0]
        ff = frames(pts)
        # The existing plug exits point along the sector radial axis.
        ff[0] = (polar(1,phi+90,0),Z)
        sheath, _ = jacket(adapter,tk+".heated_bundle",None,pts,.12,.083,sideframes=ff)
        sheath["role"]="Six-tube visual jacket"
        for j,row in enumerate(rows):
            for kind,h,od in (("fuel",-.055,.050),("gas",.055,.025)):
                if src is not None:
                    old_obj = src[row["tube_object"].replace("bottom_50mm","top_25mm") if kind=="gas" else row["tube_object"]]
                    old = path(old_obj)
                    label = old_obj.name.split(".")[-1]
                    tank_number = int(row["tank_3d"][1:])
                    old_nozzle = path(src[f"connections.fuel_services.tank_{tank_number}.{label}.nozzle"])
                    assert (old_nozzle[-1]-old[-1]).length < .0001
                    old = old + old_nozzle[-2::-1]
                else:
                    old = heads[block,j,kind]
                offset = [p+side*((j-1)*.09)+up*h for p,(side,up) in zip(pts,ff)]
                assert (offset[0]-old[22]).length<.0001
                member = old[:22]+offset
                tag = metrics(row,kind,old,member)
                tube = shell_mesh(adapter,tag,None,member,od/2,od/2-.002,kind)
                tube["pid_tag"],tube["tank"],tube["pair"] = tag,tk,row["pair"]
                tube["length_m"] = length(member)
                anchor = member[-1]
                pin(tag+".port",anchor+Z*.025,Z,od*.72,.05,"weld")
                assert inner+.1<anchor.xy.length<outer-.1
                pa = math.degrees(math.atan2(anchor.y,anchor.x))
                while pa<a-5:
                    pa += 360
                assert a<pa<b,(tk,tag,pa,a,b)
                if kind=="fuel":
                    p,q = max(((p,q) for p,q in zip(member,member[1:])
                               if min(p.z,q.z)>max(v.z for v in member)-.00001),
                              key=lambda pair:(pair[1]-pair[0]).length)
                    assert (q-p).length>.15
                    us = row["high_point_sensor"]
                    pin(us,p.lerp(q,.5+.13*(j-1)),q-p,.034,.126,"sensor")["pid_tag"]=us
                    # Show the tank-side drop for each compartment in the cutaway.
                    angle = a+(j+.5)*(b-a)/3
                    z = top-.20-j*.15
                    radius = 4.08+j*.065
                    # Route along a circular path within the shell.
                    approach = [polar(radius,pa+(angle-pa)*i/12,z) for i in range(13)]
                    end = polar(radius,angle,floor+.14)
                    drop = fillet_path([anchor,V((anchor.x,anchor.y,z)),*approach,end],.064)[0]
                    shell_mesh(adapter,tag+".drop",None,drop,.025,.023,"fuel")
                    pin(tag+".end",end+Z*.02,Z,.036,.04,"weld")
                else:
                    pin(tag+".stub",anchor-Z*.092,Z,.0125,.184,"gas")
        return theta


    tank_report,runs = [],[]
    for block in range(1,7):
        rows = [row for row in data["circuits"] if row["sector"]==block]
        assert len(rows)==3
        tk = rows[0]["storage"][:-1]
        # Each pair spans the gap between successive cold inlet nozzles.
        a = 59+120*((block-1)//2) + (47 if block%2==0 else 0)
        b = a+width
        v = build_tank(tk,a,b)
        theta = build_bundle(tk,a,b)
        tank_report.append(dict(tank=tk, sector=block,start_deg=a,end_deg=b,entry_deg=theta,gross_m3=v))
    bpy.context.view_layer.update()

    return SimpleNamespace(
        all_parts=all_parts,
        arc=arc,
        fixed=fixed,
        group=group,
        inner=inner,
        outer=outer,
        runs=runs,
        select_group=select_group,
        tank_report=tank_report,
        top=top,
    )
