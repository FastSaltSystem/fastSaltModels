"""Add vertical fins to the wide-turn installation and render inspection scenes."""
from pathlib import Path
import json, math, sys
import bpy, bmesh
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from math import pi, sin, cos, radians, sqrt

root=Path(__file__).resolve().parents[1]
# The accepted layout includes both shell sections and all six tank passages.
# Keep the two original 100 mm pitch layouts available for comparison.
variants={'--double','--behind-tanks','--exposed-only'}.intersection(sys.argv)
if len(variants)>1:
    raise ValueError("Choose only one fin layout")
layout=next(iter(variants),'--double')
double=layout=='--double'
behind=layout!='--exposed-only'
out=root/'outputs'/('double-fins' if double else 'tank-gap-fins' if behind else 'vessel-fins')
out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'outputs/wide-turn/WISTR-wide-turn.blend'),load_ui=False)
win=bpy.context.window
building=bpy.data.scenes['04   Building | gas connections']
win.scene=building
bpy.context.view_layer.update()
objs=building.objects
wall=objs['reactor.vessel.wall']
sys.path.insert(0,str(root/'scripts'))
from fin_geometry import axis, angular_distance, span, bvh, material, Z, fin_bank
# Use the installed meshes to find the two shell surfaces and tank shadows.
coords=[wall.matrix_world@v.co for v in wall.data.vertices]
lower=max(p.xy.length for p in coords if p.z<-8.3)
upper=max(p.xy.length for p in coords)
tanks=[]
for i in range(1,7):
    lid=objs[f'TK-FM-{i:02d}.lid']
    vs=[lid.matrix_world@v.co for v in lid.data.vertices]
    mid=sum(vs,V())
    if behind:
        back=objs[f'TK-FM-{i:02d}.back']
        edge_angles=[math.atan2(v.co.y,v.co.x) for v in back.data.vertices]
        a0=edge_angles[0]
        az=[a0+(a-a0+pi)%(2*pi)-pi for a in edge_angles]
        tanks.append(((min(az)+max(az))/2,(max(az)-min(az))/2,max(p.z for p in vs)))
        continue
    a=math.atan2(mid.y,mid.x)
    tanks.append((a,max(angular_distance(a,math.atan2(p.y,p.x)) for p in vs),max(p.z for p in vs)))
# Clip by the actual vessel pads, not the full angular spans of the tanks.
mounts=[]
if behind:
    for ob in objs:
        if ob.name.startswith('TK-FM-') and ob.name.endswith('.vessel_pad'):
            vs=[ob.matrix_world@v.co for v in ob.data.vertices]
            c=sum(vs,V())
            a=math.atan2(c.y,c.x)
            half=max(angular_distance(a,math.atan2(p.y,p.x)) for p in vs)
            lo,hi=span([p.z for p in vs])
            mounts.append((a,half,lo,hi))
    assert len(mounts)==24

# Preselect nearby meshes by world bounds. Keep long pipes as possible obstacles.
obstacles={}
for ob in objs:
    if ob==wall or ob.type!='MESH' or not ob.data.polygons:continue
    corners=[ob.matrix_world@V(x) for x in ob.bound_box]
    if any(max(v[k] for v in corners)<a or min(v[k] for v in corners)>b
           for k,(a,b) in enumerate([(-4,4),(-4,4),(-8.32,-2.12)])):continue
    if max(p.xy.length for p in corners)<lower-.01:continue
    obstacles[ob.name]=bvh(ob)
pitch_label="50 mm" if double else "100 mm"
amber=material('Fin highlight | amber',(.81,.29,.046))
fins=[]
stats={}
fin_bank(building,wall,mounts,amber,fins,stats,tanks,obstacles,double,behind)
stats['obstacle_meshes']=len(obstacles)
stats['scope']='Illustrative geometry. Clearance screen uses mesh surfaces. No thermal or structural qualification.'
print('Fin fit',stats,flush=True)
(out/'fit.json').write_text(json.dumps(stats,indent=2)+'\n')

# Keep the full installation, the earlier bottom studies and two exterior views.
# Remove the previous static section copies that would show an unfinned wall.
for s in list(bpy.data.scenes):
    if s.name[:2] in ['47','48','49']:
        bpy.data.scenes.remove(s)
    elif s.name[:2] in ['45','46']:
        for obj in fins:s.collection.objects.link(obj)

draft='--draft' in sys.argv
def review(name,items,file,at,angle,elevation,width,title,detail,foot):
    s=bpy.data.scenes.new(name)
    win.scene=s
    for obj in dict.fromkeys(items):s.collection.objects.link(obj)
    cam=bpy.data.objects.new(name+' camera',bpy.data.cameras.new(name))
    s.collection.objects.link(cam)
    front=axis(radians(angle))
    eye=(front+Z*elevation).normalized()
    cam.location=V(at)+eye*max(20.,width*2)
    cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=width
    s.camera=cam
    s.world=bpy.data.worlds.new('Pale studio')
    if bpy.app.version<(5,0,0):s.world.use_nodes=True
    bg=s.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value=(.87,.926,.98,1)
    bg.inputs['Strength'].default_value=.46
    s.render.film_transparent=False
    s.world.color=(.87,.926,.98)
    nw=s.world.node_tree
    lightpath=nw.nodes.new('ShaderNodeLightPath')
    mix=nw.nodes.new('ShaderNodeMixShader')
    pale=nw.nodes.new('ShaderNodeBackground')
    pale.inputs[0].default_value=(.87,.926,.98,1)
    nw.links.new(lightpath.outputs['Is Camera Ray'],mix.inputs[0])
    nw.links.new(bg.outputs[0],mix.inputs[1])
    nw.links.new(pale.outputs[0],mix.inputs[2])
    nw.links.new(mix.outputs[0],nw.nodes['World Output'].inputs[0])
    for offset,h,power in [(-60,1.12,1.65),(48,.18,.80),(164,.68,.65)]:
        key=bpy.data.lights.new('Strip light','AREA')
        dist=max(11,width)
        key.energy=dist**2*power*7
        key.size=dist*.75
        obj=bpy.data.objects.new(key.name,key)
        s.collection.objects.link(obj)
        delta=(axis(radians(angle+offset))+Z*h).normalized()*dist*1.35
        obj.location=V(at)+delta
        obj.rotation_euler=(-delta).to_track_quat('-Z','Y').to_euler()
    if file in ('detail','gap'):
        for center,height in [(.346,.108),(-.355,.09)]:
            panel=bpy.data.meshes.new('Caption background')
            panel.from_pydata([(x*width,(center+y*height)*width,-.56)
                               for x,y in [(-.51,-.5),(.51,-.5),(.51,.5),(-.51,.5)]],[],[(0,1,2,3)])
            panel.materials.append(paper)
            pane=bpy.data.objects.new('Caption band',panel)
            s.collection.objects.link(pane)
            pane.parent=cam
            pane.visible_shadow=False
    for y,msg,size,mat in [(.351,title,.029,ink),(.312,detail,.016,caption),(-.354,foot,.0153,caption)]:
        data=bpy.data.curves.new('Label','FONT')
        data.body=msg
        data.size=size*width
        data.materials.append(mat)
        o=bpy.data.objects.new(msg,data)
        s.collection.objects.link(o)
        o.parent=cam
        o.location=(-.462*width,y*width,-.5)
        o.visible_shadow=False
    s.render.engine='CYCLES'
    s.cycles.samples=5 if draft else 20
    s.cycles.max_bounces=4
    s.cycles.use_denoising=True
    s.render.resolution_x,s.render.resolution_y=1920,1536
    s.render.resolution_percentage=45 if draft else 100
    s.render.filepath=str(out/(file+'.png'))
    s.view_settings.view_transform='Standard'
    return s

def text_material(name,color):
    m=material(name,color)
    em=m.node_tree.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value=(*color,1)
    m.node_tree.links.new(em.outputs[0],m.node_tree.nodes['Material Output'].inputs[0])
    return m
paper=text_material('Caption paper',(.87,.926,.98))
ink=text_material('Title',(.01,.041,.079))
caption=text_material('Subtitle',(.05,.119,.17))
def select(*prefix):
    return [o for o in objs if o.type=='MESH' and o.name.startswith(prefix)]
vessel=select('reactor.vessel.','reactor.cap_','reactor.spider.')
tanks=[o for o in select('TK-FM-') if o.name.split('.')[1].startswith(
    ('back','lid','edge','outer','floor','band','mount','air','partition'))]
# Show the roots of the nozzles without the long pipe runs hiding the fins.
def stub(o):
    mesh=o.data.copy()
    mesh.transform(o.matrix_world)
    center=sum((v.co for v in mesh.vertices),V())/len(mesh.vertices)
    d=center.xy.normalized().to_3d()
    end=4.42 if 'hot_outlet' in o.name else 3.93
    for v in mesh.vertices:
        if v.co.dot(d)>end:v.co-=d*(v.co.dot(d)-end)
    mesh.update()
    return bpy.data.objects.new('Short view | '+o.name,mesh)
stubs=[stub(ob) for ob in select('reactor.cold_inlet_','reactor.hot_outlet_') if ob.name.endswith('.pipe')]
common=vessel+stubs
overview=review('52   Fins | vessel and tanks',common+tanks,'installed',(0,0,-4.92),20,.24,14.3,
    'Vertical fins on the reactor vessel','The amber fins continue behind all six maintenance tanks.' if behind else 'Amber highlights the exposed fins above and between the six maintenance tanks.',
    'The well, baffles and service lines are hidden. Coolant connections are shortened in this view.')
bare=review('53   Fins | tank clearance',common,'shell',(0,0,-4.92),86,.21,13.9,
    'Fin coverage on the stepped shell','Fins run behind the six tanks with local cutouts for the mounting brackets.' if behind else 'The tanks are hidden to show the six clear areas reserved for them.',
    'The two fin rows follow the lower and upper shell radii. Each row stops at the coolant openings.')
detail=review('54   Fins | nozzle detail',common+tanks,'detail',axis(radians(44))*3.5-Z*4.05,14,-.065,7.25,
    'Fins around the coolant connections',f'50 mm projection     /     5 mm thickness     /     {pitch_label} nominal pitch',
    'The fins stop short of each nozzle. The two rows meet the shoulder at different radii.')
# Actual upper shell and surrounding wall, viewed downward through a local cut.
def cross_section(ob,z=-2.95):
    mesh=ob.data.copy()
    mesh.transform(ob.matrix_world)
    bm=bmesh.new()
    bm.from_mesh(mesh)
    for normal,level in [(Z,z),(-Z,.21-z)]:
        cuts=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=level*normal,plane_no=normal,dist=1e-6,clear_outer=True)
        rim=[e for e in cuts['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        if rim:bmesh.ops.triangle_fill(bm,edges=rim,normal=normal,use_beauty=True)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return bpy.data.objects.new('Slice | '+ob.name,mesh)
slice_objects=[cross_section(o) for o in [wall,fins[1],objs['reactor.baffle.vertical_sheet']]]
section=review('55   Fins | radial profile',slice_objects,'profile',(0,-3.995,-2.95),-90,1000.,1.22,
    'Upper vessel wall and baffle','The fins extend 50 mm into the nominal 250 mm gap.',
    f'Plan section     /     5 mm thick     /     {pitch_label} nominal spacing')
section.camera.rotation_euler=(0,0,0)
section.camera.location=(0,-3.995,15.)
def line(x1,y1,x2,y2,mat=ink):
    data=bpy.data.curves.new('Leader','CURVE')
    data.dimensions='3D'
    data.bevel_depth=.0008
    data.materials.append(mat)
    sp=data.splines.new('POLY')
    sp.points.add(1)
    sp.points[0].co=(x1,y1,-.59,1)
    sp.points[1].co=(x2,y2,-.59,1)
    o=bpy.data.objects.new('Section dimension',data)
    o.parent=section.camera
    o.visible_shadow=False
    section.collection.objects.link(o)
def label(x,y,msg,size=.022):
    data=bpy.data.curves.new('Dimension text','FONT')
    data.body=msg
    data.align_x='CENTER'
    data.size=size
    data.materials.append(ink)
    o=bpy.data.objects.new(msg,data)
    section.collection.objects.link(o)
    o.parent=section.camera
    o.visible_shadow=False
    o.location=(x,y,-.5)
label(-.39,.259,'Vessel wall')
line(-.39,.24,-.39,.146)
label(-.39,-.28,'Inner baffle')
line(-.39,-.246,-.39,-.14)
label(.36,.264,'Vertical fin')
line(.36,.245,.36,.195)
line(.36,.195,.402,.076)
for x,y1,y2 in [(-.025 if double else -.045,.044,.094),(.05 if double else .055,-.157,.044)]:
    line(x,y1,x,y2)
    for y in [y1,y2]:line(x-.012,y,x+.012,y)
label(-.075 if double else -.138,.062,'50 mm',.012 if double else .018)
label(.15,-.063,'200 mm',.02)
label(.15,-.09,'nominal gap',.016)
views=[overview,bare,detail,section]
initial=overview
if behind:
    # Hide tank 06 only in this inspection view, leaving its mountings visible.
    removed=[o for o in tanks if not o.name.startswith('TK-FM-06.') or '.mount' in o.name]
    target=axis(radians(8))*3.27-Z*6.36
    initial=review('56   Fins | behind tank 06',common+removed,'gap',target,14,.105,7.34,
        'Double fin count behind the maintenance tanks' if double else 'Vertical fins behind the maintenance tanks',
        'Tank 06 is hidden. Its four mounting brackets remain in place.',
        'The fins stop locally at each bracket and continue between the upper and lower mounts.')
    # Look down at the passage on the midplane of the same tank.
    from mathutils import Matrix
    parts=[cross_section(o,-6.3) for o in [wall,fins[0],objs['TK-FM-06.back']]]
    for o in parts:o.data.transform(Matrix.Rotation(radians(-98),4,'Z'))
    section=review('57   Fins | tank air gap',parts,'passage',(0,-3.34,-6.3),-90,1000.,.93,
        'Air passage behind tank 06','A horizontal cut through the middle of the tank shows the vessel fins in amber.',
        f'50 mm projection     /     5 mm thick     /     {pitch_label} nominal pitch')
    section.camera.rotation_euler=(0,0,0)
    section.camera.location=(0,-3.34,15.)
    label(-.28,.205,'Vessel wall',.019)
    line(-.28,.189,-.28,.110)
    label(-.28,-.185,'Tank back',.019)
    line(-.28,-.153,-.28,-.074)
    label(.27,.205,'Fin',.019)
    line(.27,.188,.302,.037)
    for x,y1,y2 in [(-.028 if double else -.045,.020,.070),(.048 if double else .055,-.070,.020)]:
        line(x,y1,x,y2)
        for y in (y1,y2):line(x-.009,y,x+.009,y)
    label(-.078 if double else -.14,.038,'50 mm',.012 if double else .017)
    label(.145,-.026,'90 mm',.017)
    label(.145,-.047,'nominal',.014)
    if double:
        # Clear spacing at the approximate mid-depth of two adjacent fins.
        line(-.154,.037,-.104,.037)
        for x in [-.154,-.104]:line(x,.031,x,.043)
        line(-.129,.037,-.129,-.002)
        label(-.129,-.023,'45 mm clear',.016)
    views=[initial,section]+views
win.scene=initial
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type='SOLID'
            sp.shading.color_type='MATERIAL'
            sp.shading.show_cavity=True
            sp.shading.cavity_type='WORLD'
            sp.shading.background_type='VIEWPORT'
            sp.shading.background_color=(.87,.926,.98)
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=initial.camera
            sp.region_3d.view_location=target if behind else V((0,0,-4.92))
            sp.region_3d.view_rotation=initial.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=12
            sp.region_3d.view_camera_zoom=8
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
if not draft:
    bpy.ops.wm.save_as_mainfile(filepath=str(out/('WISTR-double-fins.blend' if double else 'WISTR-tank-gap-fins.blend' if behind else 'WISTR-vessel-fins.blend')),compress=True)
for sc in views:
    bpy.ops.render.render(scene=sc.name,write_still=True)
