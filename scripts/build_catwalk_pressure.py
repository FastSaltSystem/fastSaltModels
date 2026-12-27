"""Compare three shared pressure-unit positions on the existing catwalk."""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/catwalk-pressure'
OUT.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/storage-well/WISTR-storage-well.blend'),load_ui=False)
active=bpy.context.window
building=bpy.data.scenes['01   Building | enlarged well']
active.scene=building
bpy.data.batch_remove(ids=[s for s in bpy.data.scenes if s!=building])
bpy.data.orphans_purge(do_recursive=True)
building.name='03   Building | elevated units'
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
ochre=finish("Fuel pressure units | brass",(.94,.31,.042))
rim=finish("Fuel pressure units | bright trim",(1,.57,.09))
units={}
results={}
for i,theta in enumerate((165,285,45),1):
    foot=building.objects[f'equipment.fuel_pressure_server_{i}.foot']
    group=[o for o in geom() if o['group'].startswith(f'FM | P{i} ')]+[foot]
    units[i]=group
    base=ctr(foot)
    base.z=min(p.z for p in pts(foot))
    new=radius*rvec(theta)+deck*Z
    # Orient the existing gauge faces toward the inner aisle.
    first=building.objects[f'FM.V-FM-0{2*i}']
    d=ctr(building.objects[first.name+'.badge'])-ctr(first)
    R=Matrix.Rotation(math.radians(theta+180)-math.atan2(d.y,d.x),4,'Z')
    transform=Matrix.Translation(new)@R@Matrix.Translation(-base)
    ref=(ctr(first)+ctr(building.objects[f'FM.V-FM-0{2*i-1}']))*.5
    compare=[]
    for sector in targets[i]:
        row=layout['tanks'][sector-1]
        angle=(row['start_deg']+row['end_deg'])/2
        center=rvec(angle)*((layout['tank_inner_m']+layout['tank_outer_m'])/2)+Z*layout['top_m']
        compare.append(dict(tank=row['tank'],floor_m=(ref-center).length,catwalk_m=(transform@ref-center).length))
    results[i]=dict(degrees=theta,distances=compare)
    for o in group:
        o.matrix_world=transform@o.matrix_world
        o['fuel_pressure_unit']=i
        if o.name.startswith('FM.V-FM-') and (o.name.count('.')==1 or '.band' in o.name):
            o.data.materials.clear()
            o.data.materials.append(rim if '.band' in o.name else ochre)
    print(i,base,new,len(group),compare,flush=True)
bpy.context.view_layer.update()
placed=sum(units.values(),[])
others=[o for o in geom() if o not in placed]
contacts=[(a.name,b.name) for a in placed for b in others if overlaps(a,b)]
print('Intersections:',contacts,flush=True)
rail=max(p.xy.length for o in others if 'reactor_catwalk.inner_' in o.name for p in pts(o))
abs_in=min(p.xy.length for o in others if o['group']=='Absorber modules' for p in pts(o))
fm_in=min(p.xy.length for o in placed for p in pts(o))
fm_out=max(p.xy.length for o in placed for p in pts(o))
print('Inner rail, absorber, fuel min and max',rail,abs_in,fm_in,fm_out,flush=True)


assert not contacts and len(placed)==66
assert fm_in>=abs_in and fm_out<7.32
assert all(abs(min(p.z for p in pts(group[-1]))-deck)<.0001 for group in units.values())
rows=[row for m in results.values() for row in m["distances"]]
avg=lambda key:sum(r[key] for r in rows)/len(rows)
(OUT/'comparison.json').write_text(json.dumps(dict(units=results,mean_floor_m=avg("floor_m"),
    mean_deck_m=avg("catwalk_m"),aisle_at_fuel_m=fm_in-rail,aisle_at_absorbers_m=abs_in-rail,
    scope='From midpoint of vessel centres to mid-radius and mid-angle on each tank lid. Straight lines only.',
    selected_contacts=contacts),indent=2))
def review(name,objects):
    s=bpy.data.scenes.new(name)
    for o in objects:
        s.collection.objects.link(o)
    return s
deck_items=[o for o in geom() if o in placed or o['group'] in
    ('Reactor catwalk','Absorber modules','Absorber service piping','Vessel','Concrete well',
     'Cap pieces','Spider','Cooling air baffle','Absorber plugs','Sector tube plugs','Gas jackets',
     'Absorber maintenance') or o.get('sector')]
deck_items=[o for o in deck_items if 'catwalk_stair' not in o.name]
main=review('01   Catwalk | pressure modules',deck_items)
plan=review('02   Catwalk | plan',deck_items)
detail=review('04   Pressure module | aisle side', [o for o in deck_items if
            o in units[3] or o['group']=='Reactor catwalk' or o.name.startswith(('equipment.absorber_module_1.','equipment.absorber_module_2.'))])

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
    sc.cycles.samples = 10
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

views=[setup(main,'catwalk',(0,0,-2.6),(.71,-.71,1.12),27.5,
    'Fuel pressure modules on the catwalk','Three shared fuel pressure units in orange   /   Twelve absorber units in teal',
    'Enlarged well and curved tanks below the deck.   /   External fuel gas lines omitted.'),
    setup(plan,'plan',(0,0,0),(0,0,1),25.5,
    'Catwalk layout','Each fuel pressure unit serves two maintenance tanks.',
    'Inner aisle at both module types    1.22 m'),
    setup(detail,'detail',(4.72,4.72,.8),(-.94,-1,.42),9.2,'','','')]
detail.camera.data.clip_start=9.2*1.55-3.85
plan.camera.rotation_euler=(0,0,0)
# Label positions in the plan only, outside the perimeter rail.
for i,theta in enumerate((165,285,45),1):
    pos=rvec(theta)*8.05
    if i==2:
        pos=V((3.3,-7.18,0))
    elif i==3:
        pos.x+=.5
    for j,string in enumerate([f'P{i}', 'Tanks '+' and '.join(str(x) for x in targets[i])]):
        d=bpy.data.curves.new(string,'FONT')
        d.body=string
        d.align_x='RIGHT' if pos.x<0 else 'LEFT'
        d.size=.65 if not j else .41
        d.materials.append(bpy.data.materials['Caption'])
        note=bpy.data.objects.new('Unit label',d)
        plan.collection.objects.link(note)
        note.location=pos+V((0,-j*.55,3))
        note.visible_shadow=False
active.scene=main
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=main.camera
            sp.region_3d.view_location=V((0,0,-2.6))
            sp.region_3d.view_rotation=main.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=21
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-catwalk-pressure.blend'),compress=True)
for sc in views:
    if '--build-only' in sys.argv:
        break
    bpy.ops.render.render(scene=sc.name,write_still=True)
