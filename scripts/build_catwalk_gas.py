"""Route visual fuel gas services in the enlarged-well variant. Metres, world coordinates."""
import bmesh
from math import sqrt
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
elevated='--floor' not in sys.argv
variant='channel' if elevated else 'floor'
OUT=ROOT/('outputs/catwalk-gas-'+variant)
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/catwalk-pressure/WISTR-catwalk-pressure.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['03   Building | elevated units']
active.scene=building
bpy.data.batch_remove(ids=[s for s in bpy.data.scenes if s!=building])
bpy.data.orphans_purge(do_recursive=True)
building.name='04   Building | gas connections'
basis=json.loads((ROOT/'outputs/fuel-maintenance-pid/review.json').read_text())
layout=json.loads((ROOT/'outputs/vessel-storage/study.json').read_text())
targets={i:sorted({x["sector"] for x in basis["circuits"] if x["pressure_unit"]==i}) for i in range(1,4)}
assert targets=={1:[2,3],2:[4,5],3:[1,6]}
# The old terminal tees and floor runs belong to the old placement.
for o in list(building.objects):
    if o.name.startswith(('site.fuel_pressure.server_', 'FM.site.fuel_pressure.server_','Caption ')):
        bpy.data.objects.remove(o,do_unlink=True)
bpy.context.view_layer.update()

def geom():
    return [o for o in building.objects if o.type=='MESH' and o.get('group')]
def pts(o):
    return (o.matrix_world@v.co for v in o.data.vertices)
def ctr(o):
    return o.matrix_world@(sum((V(q) for q in o.bound_box),V())/8)
def rvec(deg):
    a=math.radians(deg)
    return V((math.cos(a),math.sin(a),0))
Z=V((0,0,1))
deck=-.6
radius=6.72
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
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Metallic'].default_value=.23
    return m

sys.path.insert(0,str(ROOT/'src'))
from textual_graphics.installation_piping import fillet_path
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

colors={k:finish('FM gas | '+k,c) for k,c in {
    'pressure':(.025,.27,.98),'surge':(.009,.67,.5),'offgas':(.66,.07,.76),'supply':(.97,.54,.024),
    'panel':(.095,.16,.22),'trim':(.46,.61,.72)}.items()}
objects=geom()
new=[]
pipes=[]
holes=[]
groups={}
def put(n,d,key,unit,tank):
    g=f'Gas | P{unit}   '+(f'TK-FM-{tank:02}' if tank else 'Building services')
    if g not in groups:
        groups[g]=bpy.data.collections.new(g)
        building.collection.children.link(groups[g])
    d.materials.append(colors[key])
    o=bpy.data.objects.new(n,d)
    groups[g].objects.link(o)
    o['unit'],o['tank'],o['service']=unit,tank,key
    new.append(o)
    return o

def piece(n,key,at,axis,dims,u,t=0):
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
    return put(n,d,key,u,t)

def line(n,key,controls,u,t=0,r=.016,bend=.075):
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
    o=put(n,d,key,u,t)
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
def slot(o,angle,r,z,size):
    cut([o],angle,r,z,size)
    holes.append(o.name)
def platedrop(p):
    a=math.degrees(math.atan2(p.y,p.x))%360
    panel=int(((a-7.5)%360)//15)+1
    # Remove only grating strands inside the displayed pipe opening.
    ob=building.objects[f'equipment.reactor_catwalk.expanded_panel_{panel}']
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    chosen={v for v in bm.verts if (v.co.xy-p.xy).length<.061}
    while True:
        more={e.other_vert(v) for v in chosen for e in v.link_edges}-chosen
        if not more: break
        chosen.update(more)
    bmesh.ops.delete(bm,geom=list(chosen),context='VERTS')
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()
    holes.append(ob.name)

lid=building.objects['reactor.air_annulus_lid.closure']
units={1:165,2:285,3:45}
for u,theta in units.items():
    er=rvec(theta)
    et=Z.cross(er)
    def local(x,y,z):
        return x*er+y*et+z*Z
    # Supply lands on the surge vessel. The purple collector bypasses the stack.
    joint=local(7.235,.26,.37)
    line(f'P{u}.offgas.cross','offgas',[local(7.235,-.61,.37),local(7.235,.61,.37)],u)
    piece(f'P{u}.offgas.tee','offgas',joint,et,(.039,.105),u)
    for j,key in enumerate(('supply','offgas')):
        x,y=7.235,(-.26,.26)[j]
        tip=local(x,y,.12) if not j else joint
        route=[tip]
        if not j:
            route.insert(0,local(7.018,y,.12))
        platedrop(tip)
        h=(-.96,-1.06)[j]
        dest=at((5.90,5.78)[j],theta,h)
        route.extend([local(x,y,h),dest])
        line(f'P{u}.{key}.branch',key,route,u,r=.025,bend=.058)
    for sign in (-1,1):
        t=targets[u][0 if sign<0 else 1] if u!=3 else (6 if sign<0 else 1)
        a=theta+sign*20.4
        tk=f'TK-FM-{t:02}'
        # Single graphical interface per tank, representing the existing selector rack.
        piece(tk+'.gas_rack','panel',at(4.73,a,-3.89),radial(a),(.40,.18,.22),u,t)
        slot(lid,a,4.73,-1.94,(.36,.135,.16))
        for j,key in enumerate(('pressure','surge','offgas')):
            x=(6.50,6.62,6.77)[j]
            y=sign*.61
            z=(1.28,.15,.37)[j]
            drop=local(x,y,z)
            platedrop(drop)
            start=local(x,sign*sqrt(max(.01,.397**2-(x-6.72)**2)),z) if j!=2 else local(7.235,y,z)
            h=-1.18-j*.085
            r=4.61+.12*j
            end=at(r,a,-3.77)
            controls=[start,drop,local(x,y,h),at(r,a,h),end]
            route=line(tk+'.'+key,key,controls,u,t)
            route['terminal']=tk+'.gas_rack'
            route['origin']=f'V-FM-{2*u-1+j:02}' if j!=2 else f'P{u}.offgas.cross'
            piece(tk+'.'+key+'.union',key,end,Z,(.037,.105),u,t)
            piece(tk+'.'+key+'.seal','trim',at(r,a,-1.94),Z,(.043,.052),u,t)


# Measure the incoming site pipes before replacing them. In the flattened
# source, each capped curve has two cap loops followed by ten-sided rings.
def distance(points):
    return sum((a-b).length for a,b in zip(points,points[1:]))
def original(key):
    name='site.fuel_pressure.'+key+'_common'
    src=building.objects[name]
    v=list(pts(src))
    assert len(v)%10==0
    rings=[sum(v[i:i+10],V())/10 for i in range(0,len(v),10)]
    assert (rings[0]-rings[-1]).length<.0001 and (rings[1]-rings[2]).length<.0001
    center=rings[2:]
    if center[0].y<center[-1].y:
        center.reverse()
    objects.remove(src)
    bpy.data.objects.remove(src,do_unlink=True)
    return name,center

def channel_path(j):
    start=V(((2.42,2.72)[j],19.74,(-.96,-1.06)[j]))
    target=at((5.90,5.78)[j],(111,108.2)[j],start.z)
    return start,target

# Keep the wall passage and both building-side terminals. Start the
# straight floor run inside the perimeter duct or rise just inside the wall.
compare={}
common=[]
for j,key in enumerate(('supply','offgas')):
    name,prev=original(key)
    x=(-1.60,-1.32)[j]
    low=-8.70
    top=(-4.70,-4.45)[j]
    entry=(2.42,2.72)[j]
    y=(21.60,21.30)[j]
    port=prev[0]
    foot=(-.83,-.56)[j]
    route=[port,V((port.x,y,port.z)),V((port.x,y,top)),V((entry,y,top))]
    if elevated:
        rise,end=channel_path(j)
        route.extend([V((entry,19.74,top)),rise,rise.lerp(end,.83)])
    else:
        route.extend([V((entry,19.90,top)),V((foot,17.30,top)),V((foot,17.30,low)),V((x,10,low))])
    ob=line(name,key,route,0,r=(.0375,.075)[j],bend=.15)
    pipes.remove(ob)
    ob['group']='Fuel pressure gas piping'
    common.append(ob)
    compare[key]=dict(old_common=distance(prev),new_common=ob['length_m'],
                      terminal_error=(V(ob['start_xyz'])-port).length)

# Use the same distribution arcs for both options, with movable tie points.
for j,key in enumerate(('supply','offgas')):
    x=(-1.60,-1.32)[j]
    h=(-.96,-1.06)[j]
    r=(5.90,5.78)[j]
    low=-8.70
    turn=(104,101.5)[j]
    rise_y=6.55
    prefix=[V((x,10.,low)),V((x,rise_y,low)),V((x,rise_y,h)),at(r,turn,h)]
    if elevated:
        turn=(111,108.2)[j]
        target=at(r,turn,h)
        start=V(common[j]['end_xyz'])
        prefix=[start,target]
    trunk=line('FM.'+key+('.approach' if elevated else '.riser'),key,prefix,0,r=.032,bend=.18)
    old=[V(((-1.75,-1.95)[j],y,(-8.45,-8.25)[j])) for y in (10.,8.3)]
    old.extend([V((old[-1].x,8.3,h)),at(r,104+2*j,h)])
    compare[key].update(old_approach=distance(fillet_path(old,.18)[0]),new_approach=trunk['length_m'])
    piece('FM.'+key+'.adaptor',key,prefix[0],(prefix[1]-prefix[0]).normalized(),((.044,.082)[j],.11),0)
    piece('FM.'+key+'.junction',key,prefix[-1],Z,(.047,.076),0)
    for a,b in [(45,turn),(turn,165),(165,285)]:
        line(f'FM.{key}.header.{a}',key,arc(r,a,b,h),0,r=.029,bend=0)
    for i,a in units.items():
        piece(f'P{i}.{key}.tie',key,at(r,a,h),Z,(.042,.071),i)
channel=[]
if elevated:
    start=V((2.57,19.74,0))
    end=sum((channel_path(j)[1] for j in range(2)),V())/2
    end.z=0
    axis=(end-start).normalized()
    side=Z.cross(axis)
    length=(end-start).length
    def tray(name,distance,offset,z,dims):
        a=piece('Tray.'+name,'panel',start+axis*distance+side*offset+z*Z,axis,dims,0)
        new.remove(a)
        channel.append(a)
    extent=length-1.97
    assert all(0 < p.xy.length < 20.35 for p in (start,end))
    tray('base',extent/2+.34,0,-1.20,(extent,.63,.024))
    for sign in [-1,1]:
        tray('side'+str(sign),extent/2+.34,sign*.304,-1.03,(extent,.022,.32))
    for k in range(9):
        tray('rib'+str(k), .50+k*(extent-.32)/8,0,-1.24,(.079,.655,.056))
bpy.context.view_layer.update()
for o in channel:
    for k in objects+new:
        assert not overlaps(o,k),(o.name,k.name)
collisions=[(o.name,k.name) for o in pipes+common for k in objects if overlaps(o,k)]
pairs=[(o.name,k.name) for i,o in enumerate(pipes) for k in pipes[:i] if o['service']!=k['service'] and overlaps(o,k)]

print('Tested',len(pipes),len(objects),len(collisions),len(pairs),flush=True)

extra=[]
for i,o in enumerate(new):
    if o not in pipes+common:
        for k in objects:
            if overlaps(o,k):extra.append((o.name,k.name))
    for k in new[:i]:
        if overlaps(o,k) and o['service']!=k['service'] and 'panel' not in (o['service'],k['service']) and 'trim' not in (o['service'],k['service']):pairs.append((o.name,k.name))
residual=[]
for o in common:
    key=o['service']
    residual.append((V(o['end_xyz'])-V(building.objects[f'FM.{key}.'+('approach' if elevated else 'riser')]['start_xyz'])).length)
    assert overlaps(o,building.objects[f'FM.{key}.adaptor'])
print('Comparison',compare,flush=True)
print('Crossings',pairs,flush=True)


expected=set()
for i in units:
    expected.add((f'P{i}.supply.branch',f'FM.V-FM-{2*i:02}'))
    for t in targets[i]:
        for j,key in enumerate(('pressure','surge')):
            expected.add((f'TK-FM-{t:02}.{key}',f'FM.V-FM-{2*i-1+j:02}'))
for key in ('supply','offgas'):
    assert compare[key]['terminal_error']<.0001
assert set(collisions+extra)==expected,(set(collisions+extra)^expected)
assert max(residual)<1.e-4 and not pairs,pairs
for key in ('supply','offgas'):
    trunk=building.objects[f'FM.{key}.'+('approach' if elevated else 'riser')]
    assert overlaps(trunk,building.objects[f'FM.{key}.adaptor'])
    segments=[o for o in pipes if o.name.startswith(f'FM.{key}.header.')]
    assert len(segments)==3
    for a,b in zip(segments,segments[1:]):
        assert (V(a['end_xyz'])-V(b['start_xyz'])).length<.0001
    assert (V(trunk['end_xyz'])-V(segments[0]['end_xyz'])).length<.0001
    for o in segments:
        assert max(p.z for p in pts(o))<-.83
for o in pipes:
    if o['tank']:
        assert o['tank'] in targets[o['unit']]
for t in range(1,7):
    n=f'TK-FM-{t:02}'
    panel=building.objects[n+'.gas_rack']
    assert abs(box(panel)[2][0]-layout['top_m'])<.0001
    for key in ('pressure','surge','offgas'):
        p=building.objects[n+'.'+key]
        socket=building.objects[p.name+'.union']
        assert overlaps(socket,panel) and overlaps(socket,p)
        if key=='offgas':
            assert overlaps(p,building.objects[p['origin']])
for i in units:
    assert overlaps(building.objects[f'P{i}.offgas.branch'],building.objects[f'P{i}.offgas.tee'])
    for key in ('supply','offgas'):
        join=building.objects[f'P{i}.{key}.tie']
        assert overlaps(join,building.objects[f'P{i}.{key}.branch'])
        assert any(overlaps(join,o) for o in pipes if o.name.startswith(f'FM.{key}.header'))
        assert overlaps(building.objects[f'FM.{key}.'+('approach' if elevated else 'riser')],building.objects[f'FM.{key}.junction'])
for key,v in compare.items():
    v['original_m']=v['old_common']+v['old_approach']
    v['revised_m']=v['new_common']+v['new_approach']
    assert v['revised_m']<v['original_m']
rows=[dict(name=o.name,service=o['service'],unit=o['unit'],tank=o['tank'],length_m=o['length_m'],
           start=list(o['start_xyz']),end=list(o['end_xyz'])) for o in pipes+common]
assert len([o for o in pipes if o['tank']])==18
(OUT/'routes.json').write_text(json.dumps(dict(scope='Visual routes in metres. Comparison includes both building runs to their header junctions. Header arcs are excluded.',
    variant=variant,channel_length_m=extent if elevated else None,lengths_m=compare,units=targets,header_endpoint_errors_m=residual,contacts=sorted(expected),unexpected_contacts=pairs,routes=rows),indent=2))
trees.clear()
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
    sc.cycles.samples = 9
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"
    if file in ('detail','building'):
        return sc
    for j,(text,y,size) in enumerate(((head,.357,.028),(sub,.319,.017),(foot,-.358,.016))):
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


modules=[o for o in objects if o.get('fuel_pressure_unit')]
tanks=[o for o in objects if o.get('sector')]

assert len(common)==2

pods=[o for o in tanks if not o.name.startswith(('G-FM','F-FM','US-FM')) and 'heated_bundle' not in o.name]
overview=review('01   Tank connections | all six',pods+modules+[o for o in new if o['unit'] or 'header' in o.name or 'junction' in o.name])
pair=review('02   P3 | tanks 6 and 1',[o for o in modules if o['fuel_pressure_unit']==3]+
            [o for o in pods if o['sector'] in (6,1)]+[o for o in new if o['unit']==3 or '.header.45' in o.name])
supply=review('03   Common supply and off-gas',modules+channel+[o for o in new if not o['tank']])
cut=review('05   Deck | branch drops',modules+[o for o in new if o not in common and not o.name.endswith(('riser','adaptor','approach'))]+tanks+
           [o for o in objects if o['group'] in ('Absorber modules','Vessel','Cap pieces','Spider','Gas jackets',
            'Sector tube plugs','Absorber service piping','Absorber plugs') or
            'reactor_catwalk.' in o.name and not 'expanded_panel' in o.name])
# Isolate the route with the catwalk structure and a short floor datum.
# Keep the outer air duct out of this scene so the change of level is visible.
route_parts=channel+[o for o in new if not o['tank'] and not o['unit'] and 'header.' not in o.name]
context=[]
for o in objects:
    if not o.name.startswith('equipment.reactor_catwalk.') or box(o)[1][1]<4.40:
        continue
    if box(o)[1][0]>=4.40:
        context.append(o)
        continue
    cropped=o.copy()
    cropped.data=o.data.copy()
    bm=bmesh.new()
    bm.from_mesh(cropped.data)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                           plane_co=(0,4.40,0),plane_no=(0,1,0),clear_inner=True)
    bm.to_mesh(cropped.data)
    bm.free()
    context.append(cropped)
context+=[o for o in modules if o['fuel_pressure_unit']==3]
sideview=review('06   Gas services | side view',context+route_parts+[
    o for o in new if '.header.45' in o.name or (o['unit']==3 and not o['tank'])])
def datum(name,center,dims):
    ob=piece(name,'trim',V(center),V((1,0,0)),dims,0)
    new.remove(ob)
    for collection in list(ob.users_collection):
        collection.objects.unlink(ob)
    sideview.collection.objects.link(ob)
datum('Floor datum',(0,13.1,-9.16),(11.5,18.5,.12))
total=sum(v['revised_m'] for v in compare.values())
# Display only a slice of the perimeter. Use the dimensions of the host
# file's shared wall inspection segment and shared service opening tool.
# Cropped copies and the wall reference belong only to scene 07.
perimeter=review('07   Wall opening | gas service',common+channel)
def slice_view(o):
    clipped=o.copy()
    clipped.data=o.data.copy()
    mesh=bmesh.new()
    mesh.from_mesh(clipped.data)
    for point,normal in [((1.65,0,0),(1,0,0)),((4.35,0,0),(-1,0,0)),((0,16.5,0),(0,1,0))]:
        bmesh.ops.bisect_plane(mesh,geom=list(mesh.verts)+list(mesh.edges)+list(mesh.faces),
             plane_co=point,plane_no=normal,clear_inner=True)
    mesh.to_mesh(clipped.data)
    mesh.free()
    perimeter.collection.objects.link(clipped)
for o in objects:
    if (o.name.startswith('site.fresh_air.') and '27.19' in o.name) or o.name=='connections.secondary_headers.water_common_header.insulation':
        slice_view(o)
# Short curved wall section around the opening. Mesh coordinates track
# the original rectangular cutter in X and Z, against both curved faces.
def section(label,x0,x1,z0,z1):
    vertices,faces=[],[]
    for j in range(25):
        x=x0+(x1-x0)*j/24
        for r,z in [(20.35,z0),(21,z0),(21,z1),(20.35,z1)]:
            vertices.append((x,sqrt(r*r-x*x),z))
        if j:
            for k in range(4):
                q=4*(j-1)
                t=(k+1)%4
                faces.append((q+k,q+t,q+t+4,q+k+4))
    faces.extend([(0,1,2,3),(99,98,97,96)])
    d=bpy.data.meshes.new(label)
    d.from_pydata(vertices,[],faces)
    d.materials.append(colors['trim'])
    d.update()
    w=bpy.data.objects.new(label,d)
    perimeter.collection.objects.link(w)
    for tube in common:
        assert not overlaps(tube,w),label
section('Wall below opening',1.65,4.35,-9.10,-5.60)
section('Wall above opening',1.65,4.35,-4.30,-4.10)
section('Wall beside opening',1.65,2.16,-5.60,-4.30)
# Isolate the part of each line immediately around the opening.
for ob in list(perimeter.objects):
    if ob in channel+common:
        perimeter.collection.objects.unlink(ob)
        slice_view(ob)
views=[
    setup(perimeter,'opening',(2.8,19.59,-4.91),(1,-.07,.10),15.3,
          'Shared service opening   /   Section',
          'The gas lines cross above the round water header and rectangular air duct.',
          'Above floor    Duct roof  2.62 m      Opening  3.50 to 4.80 m      Catwalk  8.50 m'),
    setup(sideview,'route',(0,13.1,-3.45),(1,.13,.59),30.4,
          'Gas services   /   '+('Elevated channel' if elevated else 'Floor route'),
          'Gold    Supply gas       Purple    Off-gas return       /       %.1f m combined to the headers'%total,
          'Catwalk at left.    Gas treatment building at right.    Other equipment and supports omitted.'),
    setup(overview,'gas',(0,0,-2.55),(.8,-1,.85),26.2,'Fuel maintenance   /   Tank connections',
          'Three pressure modules serve six curved tanks.    Deck, vessel and enclosure hidden.',
          'Blue    Pressure         Green    Surge         Purple    Off-gas         Gold    Gas supply'),
    setup(pair,'pair',(3.12,3.12,-2.95),(.95,1,.72),17.0,'P3   /   Tanks 6 and 1',
          'A pressure, surge and off-gas line serve each tank lid.','Blue    Pressure         Green    Surge         Purple    Off-gas         Gold    Gas supply'),
    setup(supply,'headers',(0,7,-3),(1,.16,1.25),43,'Building connections   /   Fuel gas services',
          'Gold    Gas supply          Purple    Off-gas return',
          'Both lines use the existing wall opening and connect to the headers below the catwalk.'),
    setup(cut,'deck',(0,0,-3),(.47,1,.42),27.8,'Catwalk   /   Under the deck',
          'Grating, well and baffle hidden.','The original absorber modules remain in teal.   /   Fuel pressure modules are orange.')]
active.scene=sideview
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=sideview.camera
            sp.region_3d.view_location=V((0,13.1,-3.45))
            sp.region_3d.view_rotation=sideview.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=21
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/f'WISTR-catwalk-gas-{variant}.blend'),compress=True)
for sc in views:
    if '--build-only' in sys.argv:
        break
    if "--views" in sys.argv and Path(sc.render.filepath).stem not in sys.argv: continue
    bpy.ops.render.render(scene=sc.name,write_still=True)
