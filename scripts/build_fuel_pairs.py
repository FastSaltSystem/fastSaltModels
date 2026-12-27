"""Connect the floor distributor to the vessel-mounted storage study in Blender."""
import bpy, bmesh, json, math, sys
from pathlib import Path
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/fuel-pairs'
OUT.mkdir(exist_ok=True)
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'models')]
import wistr_site as site
from textual_graphics.installation_piping import fillet_path,shell_mesh
from textual_graphics.installation_bundles import frames
study=json.loads((ROOT/'outputs/vessel-storage/study.json').read_text())
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/absorber-gas/WISTR-absorber-gas.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['04   Building | gas connections']
active.scene=building
bpy.context.view_layer.update()
objects=[o for o in building.objects if o.type=='MESH']
def pts(o):
    return (o.matrix_world@v.co for v in o.data.vertices)
def ctr(o):
    return o.matrix_world@(sum((V(q) for q in o.bound_box),V())/8)
def rvec(deg):
    a=math.radians(deg)
    return V((math.cos(a),math.sin(a),0))
Z=V((0,0,1))
bbox={}
trees={}
def box(o):
    if o not in bbox:
        bbox[o]=[(min(x),max(x)) for x in zip(*(o.matrix_world@V(p) for p in o.bound_box))]
    return bbox[o]
def overlaps(a,b):
    if any(x1<=y0+.0001 or y1<=x0+.0001 for (x0,x1),(y0,y1) in zip(box(a),box(b))):
        return False
    for ob in (a,b):
        if ob not in trees:
            trees[ob]=BVHTree.FromPolygons(list(pts(ob)),[p.vertices[:] for p in ob.data.polygons])
    return bool(trees[a].overlap(trees[b]))
def finish(name,color):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    if bpy.app.version < (5,0,0): m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=.23
    return m



main=building
radial=rvec
def cut(objects,angle,r,z,size):
    u=radial(angle)
    bm=bmesh.new()
    if isinstance(size,tuple):
        bmesh.ops.create_cube(bm,size=1.)
        for v in bm.verts:
            x,y,h=v.co
            v.co=u*(x*size[0])+Z.cross(u)*(y*size[1])+Z*(h*size[2])
    else:
        bmesh.ops.create_cone(bm,cap_ends=True,segments=96,radius1=size,radius2=size,depth=1.65)
        bm.transform(u.to_track_quat('Z','Y').to_matrix().to_4x4())
    bm.transform(Matrix.Translation(u*r+Z*z))
    d=bpy.data.meshes.new('Opening')
    bm.to_mesh(d)
    bm.free()
    tool=bpy.data.objects.new('Opening',d)
    main.collection.objects.link(tool)
    for o in objects:
        md=o.modifiers.new('Opening','BOOLEAN')
        md.object=tool
        md.operation='DIFFERENCE'
        md.solver='EXACT'
        dg=bpy.context.evaluated_depsgraph_get()
        m=bpy.data.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg)
        o.modifiers.remove(md)
        o.data=m
        assert len(m.vertices)>0,o.name
    bpy.data.objects.remove(tool,do_unlink=True)


new=[]
pipes=[]
groups={}
colors={k:finish('Fuel pairs | '+k,c) for k,c in dict(
    FA=(1,.20,.008),FR=(.012,.21,.80),trace=(.98,.57,.045),
    jacket=(.43,.57,.67),band=(.09,.19,.25),lagging=(.87,.67,.37),
    trim=(.21,.32,.36)).items()}
def put(n,d,key,u):
    if u not in groups:
        groups[u]=bpy.data.collections.new('Fuel pair | '+u)
        building.collection.children.link(groups[u])
    d.materials.append(colors[key])
    o=bpy.data.objects.new(n,d)
    groups[u].objects.link(o)
    o['branch']=u
    o['layer']=key
    new.append(o)
    return o

class Adapter:
    def mesh(self,n,root,verts,faces,key):
        d=bpy.data.meshes.new(n)
        d.from_pydata(verts,[],faces)
        d.update()
        return put(n,d,key,root)
adapter=Adapter()
def piece(n,key,at,axis,dims,u):
    bm=bmesh.new()
    if len(dims)==2:
        r,h=dims
        bmesh.ops.create_cone(bm,cap_ends=True,segments=24,radius1=r,radius2=r,depth=h)
        bm.transform(axis.to_track_quat('Z','Y').to_matrix().to_4x4())
    else:
        bmesh.ops.create_cube(bm,size=1.)
        for v in bm.verts:
            x,y,z=v.co
            v.co=axis*(x*dims[0])+Z.cross(axis)*(y*dims[1])+Z*(z*dims[2])
    bm.transform(Matrix.Translation(at))
    d=bpy.data.meshes.new(n)
    bm.to_mesh(d)
    bm.free()
    return put(n,d,key,u)

def line(n,key,controls,u,r,bend=0):
    # Round the corners of the display centreline, keeping terminal points exact.
    path=fillet_path(controls,bend)[0] if bend else controls
    sides=14
    vs,fs=[],[]
    normal=None
    for i,p in enumerate(path):
        axis=(path[min(i+1,len(path)-1)]-path[max(0,i-1)]).normalized()
        if normal is None:
            normal=axis.orthogonal().normalized()
        normal=(normal-axis*axis.dot(normal)).normalized()
        v=axis.cross(normal)
        for k in range(sides):
            a=math.tau*k/sides
            vs.append(p+r*(math.cos(a)*normal+math.sin(a)*v))
            if i:
                j=(i-1)*sides+k
                h=(i-1)*sides+(k+1)%sides
                fs.append((j,h,h+sides,j+sides))
    d=bpy.data.meshes.new(n)
    d.from_pydata(vs,[],fs)
    for p in d.polygons:
        p.use_smooth=True
    d.update()
    o=put(n,d,key,u)
    o['start_xyz']=list(path[0])
    o['end_xyz']=list(path[-1])
    o['length_m']=sum((a-b).length for a,b in zip(path,path[1:]))
    pipes.append(o)
    return o
def at(r,angle,z):
    return r*rvec(angle)+z*Z
def arc(r,a,b,z):
    count=math.ceil(abs(b-a)/2)
    return [at(r,a+(b-a)*i/count,z) for i in range(count+1)]

cfg=site.SALT_DISTRIBUTION
od=site.PROCESS_ANNEX['liquid_pipe_od']
spacing=cfg['fuel_pair_spacing']
lag=site.PROCESS_ANNEX['liquid_insulation']
inner=spacing/2+od/2+.002
outer=inner+lag+.001
wall=building.objects['reactor.well.wall']
baffle=building.objects['reactor.baffle.vertical_sheet']
top=study['top_m']
def length(path):
    return sum((a-b).length for a,b in zip(path,path[1:]))
def cover(n,tk,path,core,skin):
    shell_mesh(adapter,n+'.insulation',tk,path,skin-.001,core,'lagging')
    obj=shell_mesh(adapter,n+'.cladding',tk,path,skin,skin-.001,'jacket')
    obj['heat_traced']=True
    return obj

def swept(n,tk,key,path,up):
    ob=line(n,key,path,tk,od/2)
    ob['heat_traced']=True
    ob['bare_OD_m']=od
    trace=line(n+'.electric_trace','trace',[p+(od/2+.001)*v for p,v in zip(path,up)],tk,.001)
    trace['role']='Illustrative electric heat tracing'
    return ob

def branch(row):
    tk=row['tank']
    i=row['sector']
    tag=next(d['tag'] for d in study['lengths'] if d['service']=='fuel' and
             d['tank']==tk and d['pair']=='R1/R2')
    assert building.objects[tag]['pair']=='R1/R2'
    anchor=ctr(building.objects[tag+'.port'])
    a=[87,119,207,239,327,359][i-1]
    r=6.50
    tier=[2,2,1,0,0,1][i-1]
    z=site.PAD_Z+.44+.288*tier
    sign=1 if i in (1,5,6) else -1
    h=-3.63
    x,y,_=cfg['valve_box_centre']
    start=V((x+sign*.42,y-cfg['valve_box_size'][1]/2,z))
    end=at(4.98,a,h)
    if i==1:
        controls=[start,V((start.x,7.35,z)),at(r,a,z),at(r,a,h),end]
    else:
        theta=90-sign*10
        stop=(a if sign<0 else a-360)
        # Space for the bends at the start and end of the circular run.
        mid=arc(r,theta,stop+sign*5,z)
        if sign>0:
            mid=[V((p.x,p.y,p.z+.38*max(0,min(1,(p.x-1.5)/1.6)))) for p in mid]
            z+=.38
        controls=[start,V((start.x,r,start.z)),*mid,at(r,a,z),at(r,a,h),end]
    path,bends=fillet_path(controls,.30)
    key=tk+'.pair'
    assert min(bends)>outer
    cover(key,tk,path,inner,outer)
    # Place one band at each long straight and repeat along the curved runs.
    dist=0
    mark=.45
    for p,q in zip(path,path[1:]):
        delta=(q-p).length
        while mark<dist+delta:
            m=p.lerp(q,(mark-dist)/delta)
            axis=(q-p).normalized()
            if m.xy.length>6.11 and abs(m.z-h)>.20:
                shell_mesh(adapter,key+'.strap',tk,[m-.017*axis,m+.017*axis],outer+.004,outer-.0002,'band')
            mark+=1.55
        dist+=delta
    piece(key+'.outlet','trim',start,V((0,1,0)),(.133,.095),tk)
    piece(key+'.split','trim',end-rvec(a)*.105,rvec(a),(.245,.406,.275),tk)
    ff=frames(path)
    # At the lid the pair separates toward the last bay and the first transfer tube.
    tangent=Z.cross(rvec(a))
    orient=1 if ff[-1][0].dot(tangent)>0 else -1
    # Rotate the cross-section on the straight vertical run to align the pair with the lid.
    k=next(k for k,(p,q) in enumerate(zip(path,path[1:])) if q.z-p.z>2)
    for j in range(k+1,len(ff)):
        normal=(path[min(j+1,len(path)-1)]-path[j-1]).normalized()
        ff[j]=(orient*tangent,normal.cross(orient*tangent))
    # Interpolate the rotation through the rise for both tubes.
    turn=math.atan2(Z.dot(ff[k][0].cross(orient*tangent)),ff[k][0].dot(orient*tangent))
    lower,upper=path[k:k+2]
    for j in range(1,21):
        side=Quaternion(Z,turn*j/21)@ff[k][0]
        ff.insert(k+j,(side,Z.cross(side)))
        path.insert(k+j,lower.lerp(upper,j/21))
    results=[]
    for service,s in [('FA',orient),('FR',-orient)]:
        n=tk+'.'+service
        member=[p+side*(s*spacing/2) for p,(side,up) in zip(path,ff)]
        obj=swept(n,tk,service,member,[up for side,up in ff])
        pos=member[-1]
        if service=='FA':
            target=row['end_deg']-7 if i%2 else row['end_deg']-11
            final=at(4.57,target,top)
            route=[pos,at(4.83,a+1.28,h),at(4.57,a+3.7,h),at(4.57,target,h),final]
            dst=tk+'C'
            piece(n+'.socket',service,final+Z*.02,Z,(.089,.06),tk)
        else:
            target=math.degrees(math.atan2(anchor.y,anchor.x))%360
            final=V((anchor.x,anchor.y,top+.19))
            sweep=arc(4.10,a-6,target+4,top+.19) if a-target>12 else []
            route=[pos,at(4.83,a-1.28,h),at(4.10,a-3,top+.19),*sweep,
                   at(4.10,target,top+.19),final]
            dst=tag
            piece(n+'.tee',service,final,Z,(.041,.092),tk)
        tail=fillet_path(route,.145)[0]
        tf=frames(tail)
        tip=swept(n+'.branch',tk,service,tail,[up for side,up in tf])
        # Short terminal collars surround the ends of the lagging.
        def trim(q,d):
            for j in range(len(q)-1):
                l=(q[j+1]-q[j]).length
                if l>d: return [q[j].lerp(q[j+1],d/l)]+q[j+1:]
                d-=l
            raise ValueError(n)
        exposed=trim(tail,.181)
        if service=='FR':
            exposed=trim(exposed[::-1],.10)[::-1]
        cover(n,tk,exposed,.027,.078)
        obj['interface']=tip['interface']=dst
        results.append(dict(service=service,target=dst,start=list(member[0]),end=list(final),
                            length_m=length(member)+length(tail)))
    return dict(tank=tk,source=tag,pair_length_m=length(path),members=results,wall_angle=a,z=h)

routes=[branch(row) for row in study['tanks']]
for row in routes:
    cut([wall,baffle],row['wall_angle'],5.7,row['z'],.145)
bpy.context.view_layer.update()
def check():
    hits=[]
    for o in new:
        if o['layer']=='trace':continue
        for ob in objects:
            if overlaps(o,ob):hits.append((o.name,ob.name))
    for i,o in enumerate(new):
        if o['layer'] not in ('jacket','trim','FA','FR'):continue
        for ob in new[:i]:
            if ob['layer'] not in ('jacket','trim','FA','FR'):continue
            if o['branch']==ob['branch'] and ('trim' in (o['layer'],ob['layer']) or '.tee' in o.name or '.socket' in o.name or '.socket' in ob.name):continue
            if overlaps(o,ob):hits.append((o.name,ob.name))
    return hits
hits=check()
print('Checked mesh contacts',len(hits),flush=True)
for x,y in hits:
    if not (x.startswith('TK-FM') and y.startswith(('TK-FM','F-FM','FM.distributor.'))):
        print(x,y)

expected=set()
for rec,row in zip(routes,study['tanks']):
    tk=rec['tank']
    first=rec['source']
    expected.add((tk+'.pair.outlet','FM.distributor.end-1'))
    expected.add((tk+'.FA.socket',tk+'.lid'))
    for suffix in ('.FR.tee','.FR.branch'):
        expected.update((tk+suffix,w) for w in (tk+'.heated_bundle',first))
    for v in ('FA','FR'):
        n=tk+'.'+v
        expected.add((n+'.branch',n))
        assert (V(building.objects[n]['end_xyz'])-V(building.objects[n+'.branch']['start_xyz'])).length<.0001
        assert overlaps(building.objects[n],building.objects[tk+'.pair.outlet'])
    expected.add((tk+'.FR.branch',tk+'.FR.tee'))
    assert overlaps(building.objects[tk+'.FA.branch'],building.objects[tk+'.FA.socket'])
    assert row['start_deg']+2*(row['end_deg']-row['start_deg'])/3 < (row['end_deg']-(7 if row['sector']%2 else 11)) < row['end_deg']
assert len(routes)==6 and len(pipes)==48
assert set(hits)==expected,set(hits)^expected
trees.clear()
(OUT/'routes.json').write_text(json.dumps(dict(
    source='WISTR-absorber-gas.blend',units='metres',pairs=routes,contacts=sorted(hits),
    tube_OD=od,insulation=lag,pair_spacing=spacing,jacket_OD=2*outer,
    scope='Visual floor distributor to tank lid and existing transfer tube interfaces. Distributor internals omitted.'),indent=2))
print('Verified six pairs and twelve terminals',flush=True)
def review(name,objects):
    s=bpy.data.scenes.new(name)
    for o in objects:
        s.collection.objects.link(o)
    return s
def setup(sc,file,at,direction,width,head,sub,foot):
    bpy.context.window.scene = sc
    cam = bpy.data.objects.new("Camera "+file,bpy.data.cameras.new(file))
    sc.collection.objects.link(cam)
    cam.location = V(at)+V(direction).normalized()*max(width*1.55,10)
    cam.rotation_euler = (-V(direction)).to_track_quat("-Z","Y").to_euler()
    cam.data.type, cam.data.ortho_scale = "ORTHO",width
    cam.data.clip_end=250
    sc.camera = cam
    sc.world = bpy.data.worlds.new("Studio "+file)
    if bpy.app.version < (5,0,0): sc.world.use_nodes=True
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
    sc.cycles.samples = 9
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"
    if file == 'building':
        return sc
    for j,(text,y,size) in enumerate(((head,.357,.028),(sub,.319,.017),(foot,-.358,.016))):
        d=bpy.data.curves.new(text,"FONT")
        d.body,d.align_y,d.size=text,"CENTER",size*width
        m=bpy.data.materials.new("Caption")
        if bpy.app.version < (5,0,0): m.use_nodes=True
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



def clip(o,planes):
    copy=o.copy()
    copy.data=o.data.copy()
    bm=bmesh.new()
    bm.from_mesh(copy.data)
    for p,normal in planes:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=p,plane_no=normal,clear_inner=True)
    bm.to_mesh(copy.data)
    bm.free()
    return copy

def short(o,z=-3.44):
    return clip(o,[((0,0,z),(0,0,-1))])
tanks=[o for o in objects if o.get('sector') and o.name.startswith('TK-FM-') and
       not ('.mount' in o.name or '.heated_bundle' in o.name)]
dist=[o for o in objects if o.name.startswith(('FM.distributor.','FM.P-FM-','site.salt_distribution.valve_box'))]
mainpair=[o for o in objects if o.name.startswith('site.salt_distribution.refiner_to_distributor.')]
exposed=[o for o in new if o['layer'] in ('FA','FR','trace') or '.outlet' in o.name]
stubs=[short(building.objects[row['source']]) for row in routes]
allpairs=review('11   Fuel pairs | all six',tanks+dist+new+stubs)
inside=review('12   Fuel pairs | under insulation',tanks+dist+exposed+stubs)
detail=review('13   Fuel pair | tank 01',[o for o in tanks if o['sector']==1]+
              [o for o in exposed if o['branch']=='TK-FM-01']+[short(building.objects['F-FM-01'], -3.57)])
context=review('14   Fuel pairs | well and baffle',tanks+dist+new+[wall,baffle])
skid=review('15   Fuel pairs | distributor',dist+[clip(o,[((0,6.86,0),(0,1,0))]) for o in new if box(o)[1][1]>6.86]+mainpair)
views=[
    setup(allpairs,'pairs',(.0,1.5,-6.4),(.66,1,.77),23.6,
          'Fuel recycling   /   Six heated pairs','The floor distributor serves the six curved tanks. The well and baffle are hidden.',
          'Each jacket contains a supply tube and a return tube with separate electric heat tracing.'),
    setup(inside,'plan',(0,2.05,-6),(0,0,1),29.5,
          'Fuel supply and return   /   Plan','Orange    Supply to R5/R6      Blue    Return from the R1/R2 transfer line',
          'The distributor is at the top. Stacked pairs overlap in this view.'),
    setup(detail,'detail',(.84,4.52,-4.07),(.21,.65,1.0),5.85,
          'TK-FM-01   /   Connections at the lid','Orange    Supply to R5/R6      Blue    Return from F-FM-01',
          ''),
    setup(context,'well',(0,1.45,-5.7),(.65,1,.61),24.7,
          'Maintenance tanks   /   Well penetrations','The pairs follow the lower part of the well before rising to the tank lids.',
          'The reactor vessel and catwalk are hidden.'),
    setup(skid,'distributor',(0,8.55,-8.32),(.53,-1,.50),5.7,
          'Floor distributor   /   Six connections','Two banks of three paired outlets face the well. Jackets are cut away at the front.',
          'The existing heated pair from the recycling building enters from behind.')]
inside.camera.rotation_euler=(0,0,0)
# The plan labels follow tank locations, with the text facing the plan camera.
for row in study['tanks']:
    lab=bpy.data.curves.new(row['tank'],'FONT')
    lab.body=row['tank']
    lab.align_x=lab.align_y='CENTER'
    lab.size=.48
    lab.materials.append(next(o for o in inside.objects if o.type=='FONT').data.materials[0])
    ob=bpy.data.objects.new(row['tank']+' plan label',lab)
    ob.location=at(8.52,[68,128,201,233,321,8][row['sector']-1],-3)
    ob.visible_shadow=False
    inside.collection.objects.link(ob)
active.scene=allpairs
for sc in bpy.data.scenes:
    sc.render.filepath=str(OUT/Path(sc.render.filepath).name)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=allpairs.camera
            sp.region_3d.view_location=V((0,1.5,-6.4))
            sp.region_3d.view_rotation=allpairs.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=17
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-fuel-pairs.blend'),compress=True)
for sc in views:
    if '--build-only' in sys.argv: break
    if '--views' in sys.argv and Path(sc.render.filepath).stem not in sys.argv: continue
    bpy.ops.render.render(scene=sc.name,write_still=True)
