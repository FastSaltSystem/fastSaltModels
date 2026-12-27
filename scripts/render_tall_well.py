"""Render isolated review scenes from the current tall-tank assembly."""
from pathlib import Path
import math
import sys
import bpy
import bmesh
from mathutils import Vector as V

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
plenum='--plenum' in sys.argv
contour=plenum or '--contour' in sys.argv
OUT = ROOT / ('outputs/plenum-baffle' if plenum else 'outputs/contoured-baffle' if contour else 'outputs/tall-well')
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'outputs/tall-tanks/WISTR-tall-tanks.blend'),load_ui=False)
active = bpy.context.window
building = bpy.data.scenes['04   Building | gas connections']
active.scene = building
bpy.context.view_layer.update()
objects = list(building.objects)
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
    sc.cycles.samples = 4 if '--draft' in sys.argv else 12
    sc.cycles.max_bounces = 3
    sc.cycles.use_denoising = True
    sc.render.resolution_x,sc.render.resolution_y=1600,1280
    sc.render.resolution_percentage=50 if '--draft' in sys.argv else 100
    sc.render.image_settings.file_format="PNG"
    sc.render.filepath = str(OUT/(file+".png"))
    sc.view_settings.view_transform="Standard"
    if file in ('building','detail'):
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



def section(o, normal, distance):
    # The sliced objects are independent copies in world coordinates.
    mesh = o.data.copy()
    mesh.transform(o.matrix_world)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    cut = bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
        plane_co=V(normal)*distance,plane_no=normal,clear_outer=True,dist=.000001)
    rim = [e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
    if rim:
        bmesh.ops.triangle_fill(bm,edges=rim,normal=V(normal),use_beauty=True)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return bpy.data.objects.new('Cut '+o.name,mesh)

wall = building.objects['reactor.well.wall']
steel = building.objects['reactor.baffle.vertical_sheet']
shell = building.objects['reactor.vessel.wall']
floor = [o for o in objects if o.name.startswith(('reactor.well.floor','reactor.baffle.floor_sheet',
         'reactor.vessel.bottom_plate','reactor.vessel_support_','reactor.vessel_absorber_support_'))]
tanks = [o for o in objects if o.name.startswith('TK-FM-') and o.name.split('.')[1].startswith(
    ('mount','air','floor','lid','edge','back','outer','band','partition','gas_rack'))]
open_tanks = [o for o in tanks if not (o.name.startswith('TK-FM-01.') and
              o.name.split('.')[1].startswith(('lid','edge','outer','band')))]
lines = [o for o in objects if o.name.startswith(('F-FM-','G-FM-C','reactor.cap_','reactor.sector_plug_',
         'reactor.spider.','reactor.vessel.top_flange')) and 'support_frame' not in o.name]
jackets = [o for o in objects if o.name.startswith('TK-FM-') and o.name.endswith('.heated_bundle')]
assert len(jackets)==6
direction = V((-.115,1,0)).normalized()
# Draw camera-space leaders only on the rendered plan.
def ink(name,color):
    mat=bpy.data.materials.new(name)
    if bpy.app.version < (5,0,0): mat.use_nodes=True
    node=mat.node_tree.nodes.new('ShaderNodeEmission')
    node.inputs[0].default_value=(*color,1)
    mat.node_tree.links.new(node.outputs[0],mat.node_tree.nodes['Material Output'].inputs[0])
    return mat

navy=ink('Plan labels',(.012,.055,.104))
white=ink('Plan text',(.95,.99,1))
amber=ink('Plan marker',(1,.46,.025))
def overlay(data,material,x=0,y=0):
    ob=bpy.data.objects.new('Plan label '+data.name,data)
    ob.parent=plan.camera
    ob.location=(x,y,-.6)
    data.materials.append(material)
    plan.collection.objects.link(ob)
    ob.visible_shadow=False
    ob.hide_set(True)

def label(body,x,y,size,mat=navy,align='CENTER'):
    font=bpy.data.curves.new(body,'FONT')
    font.body,font.size,font.align_x,font.align_y=body,size,align,'CENTER'
    overlay(font,mat,x,y)

def line(points,mat=navy,r=.015):
    d=bpy.data.curves.new('Leader','CURVE')
    d.dimensions='3D'
    d.use_fill_caps=True
    d.bevel_depth=r
    d.bevel_resolution=2
    spline=d.splines.new('POLY')
    spline.points.add(len(points)-1)
    for p,(x,y) in zip(spline.points,points):
        p.co=(x,y,.08 if mat==amber else 0,1)
    overlay(d,mat)

def radial(angle,r):
    a=math.radians(angle)
    return (r*math.cos(a),r*math.sin(a))

def pointer(angle,r,x,y,name,note):
    sign=1 if x>0 else -1
    align='LEFT' if sign>0 else 'RIGHT'
    p=radial(angle,r)
    line([p,(x-sign*.42,y),(x-sign*.1,y)])
    line([(p[0]+.057*math.cos(i*math.pi/8),p[1]+.057*math.sin(i*math.pi/8)) for i in range(17)],amber,.057)
    label(name,x,y+.17,.35,navy,align)
    label(note,x,y-.22,.294,navy,align)

def dimension(angle,a,b):
    line([radial(angle,a),radial(angle,b)],white,.021)
    for radius in (a,b):
        p=radial(angle,radius)
        v=radial(angle+90,.117)
        line([(p[0]-v[0],p[1]-v[1]),(p[0]+v[0],p[1]+v[1])],white,.021)

if contour:
    from contoured_baffle import profile
    def views_for_contour():
        from contoured_baffle import geometry
        tank_r=geometry(building,steel,ROOT,OUT,plenum)
        at_tank=profile(81,tank_r)
        at_vessel=profile(44.5,tank_r)
        up=(0,0,1)
        z=-6.05
        contents=[section(o,up,z) for o in [wall,steel,shell]+tanks
            if o.type=='MESH' and min((o.matrix_world@v.co).z for v in o.data.vertices)<z]
        plan=review('28   Contour | tank section',floor+contents)
        setup(plan,'plan',(0,0,-6.2),up,20.1,
            'Steel baffle around the six maintenance tanks',
            'Horizontal section through the lower tank bodies. The baffle turns inward in the three wide gaps.',
            'The 250 mm dimensions are measured radially from the tank shells and the bare vessel wall.')
        plan.camera.rotation_euler=(0,0,0)
        return plan,at_tank,at_vessel,tank_r

    plan,at_tank,at_vessel,tank_r=views_for_contour()
    line([radial(a/2,profile(a/2,tank_r)+.006) for a in range(721)],ink('Baffle highlight',(.04,.78,.82)),.031)
    dimension(133,tank_r,at_tank)
    dimension(44.5,3.27,at_vessel)
    pointer(133,(at_tank+tank_r)/2,-6.44,3.44,'Tank shell','250 mm gap')
    pointer(44.5,(at_vessel+3.27)/2,6.44,3.25,'Vessel wall','250 mm gap')
    pointer(200,at_tank,-6.44,-2.31,'Steel baffle',f'{at_tank:.2f} m radius here')
    pointer(-75.5,at_vessel,6.44,-3.88,'Inward curve',f'{at_vessel:.2f} m radius here')
    pointer(-9,5.8,6.44,-1.1,'Concrete well','11.264 m inside dia.')
    label('Reactor vessel',0,.02,.42,white)
    z=-5.60
    up=(0,0,1)
    lower=[section(o,up,z) for o in [steel,shell]+tanks if o.type=='MESH'
           and min((o.matrix_world@v.co).z for v in o.data.vertices)<z]
    oblique=review('29   Contour | lower wall',floor+lower+[section(section(wall,up,z),direction,-.60)])
    setup(oblique,'lower',(0,0,-7.22),direction+V((0,0,1.02)),18.8,
          'Lower baffle and floor',
          'The front of the concrete well is open. The upper part of the assembly is hidden.',
          'The steel floor now follows the same outline as the vertical sheet.')
    direction=V((.69,.72,0)).normalized()
    back_pipes=[o for o in objects if o.name.startswith(('reactor.hot_outlet_','reactor.cold_inlet_'))
                and sum((o.matrix_world@v.co).dot(direction) for v in o.data.vertices)<0]
    cutaway=review('30   Contour | full height',floor+tanks+lines+back_pipes+jackets+[shell,
        section(wall,direction,-2.35),section(steel,direction,2.64)])
    setup(cutaway,'cutaway',(0,0,-5.35),direction+V((0,0,.48)),20.2,
        'Vessel and tank cutaway' if plenum else 'Transition to the upper ring',
        'The service tubes pass through the baffle below the hot plenum.' if plenum else 'The baffle widens near the tank tops to clear the existing risers and upper connections.',
        'The front coolant pipes, deck and part of the well and baffle are hidden.')
    views=[plan,oblique,cutaway]
    if plenum:
        from contoured_baffle import axis,Z
        # The risers are outside the upper sheet. Show the actual crossings.
        services=[o for o in objects if o.name.startswith('TK-FM-') and o.name.endswith(
            ('.pressure','.surge','.offgas','.FA.cladding','.FR.cladding','.FA.socket','.FR.tee','.pair.split'))]
        sleeve=[o for o in objects if o.name.startswith(('reactor.hot_air_manifold.sealed_sleeve','reactor.hot_air_insulation.sleeve_'))]
        pipes=[o for o in objects if o.name.startswith(('reactor.hot_outlet_','reactor.cold_inlet_'))]
        def trim(o,z):
            return section(o,up,z) if any(v.co.z>z for v in o.data.vertices) else o
        outside=review('31   Plenum | upper baffle',floor+tanks+lines+jackets+[shell,steel,
            section(wall,direction,-1.65)]+back_pipes+[trim(o,-1.94) for o in services]+sleeve)
        setup(outside,'outside',(0,0,-5.25),direction+V((0,0,.58)),19.9,
            'Close-fitting baffle around the hot plenum',
            'Service tubes cross the sheet and rise outside it. The lower wall follows the tanks.',
            'The front of the concrete well, forward coolant pipes and the annulus lid are hidden.')
        z=-2.82
        high=[trim(o,z) for o in [wall,steel,shell]+jackets+lines+services+[o for o in pipes if 'hot_outlet_' in o.name]+sleeve
              if o.type=='MESH' and min(v.co.z for v in o.data.vertices)<z]
        plan=review('32   Plenum | radial gap',floor+tanks+high)
        setup(plan,'plenum',(0,0,-3.46),up,20.8,
            'Section through the hot plenum',
            'The baffle follows the vessel wall. All six insulated risers are outside the baffle.',
            'Horizontal cut through the hot outlet centerlines. Cold pipes, lid and vessel internals are hidden.')
        plan.camera.rotation_euler=(0,0,0)
        vessel_r=max(v.co.xy.length for v in shell.data.vertices)
        r=vessel_r+.25
        for a,b in [(0,64),(86,114),(156,184),(206,304),(326,360)]:
            line([radial(i/2,r+.006) for i in range(2*a,2*b+1)],ink('Upper edge',(.015,.74,.85)),.027)
        dimension(40,vessel_r,r)
        pointer(40,r-.125,6.64,3.45,'Vessel to baffle','250 mm radial gap')
        pointer(164,r,-6.64,2.32,'Steel baffle',f'{2*r:.3f} m inside dia.')
        pointer(231.3,4.57,-6.64,-3.30,'Insulated riser','Outside the sheet')
        pointer(-18,5.82,6.64,-2.72,'Concrete well','11.264 m inside dia.')
        label('Hot plenum',0,.02,.48,white)
        detail=review('33   Plenum | service crossings',[steel,shell]+tanks+jackets+lines+
            [trim(o,-1.94) for o in services]+sleeve+back_pipes)
        setup(detail,'detail',axis(72)*4.18+Z*(-4.27),axis(85)+Z*.23,4.48,
            '', '', '')
        views=[outside,plan,detail,cutaway,oblique,views[0]]
else:
    back_pipes = [o for o in objects if o.name.startswith(('reactor.hot_outlet_','reactor.cold_inlet_'))
                  and sum((o.matrix_world@v.co).dot(direction) for v in o.data.vertices)<0]
    cutaway = review('26   Tall tanks | baffle cutaway', floor+open_tanks+lines+back_pipes+[shell,
        section(wall,direction,-.55),section(steel,direction,1.05)])
    setup(cutaway,'cutaway',(0,0,-5.35),direction+V((0,0,.53)),20.5,
        'Maintenance tanks inside the steel baffle',
        'The front of the concrete well and baffle is cut away. Tank 01 is open to show its vertical air tubes.',
        'Orange fuel lines and silver gas lines are exposed. The front coolant pipes and upper deck are hidden.')

    # Horizontal slice just above the lids. Retain all six jacket cross sections.
    up=(0,0,1)
    level=-4.06
    branches=[o for o in objects if o.name.startswith(('F-FM-','G-FM-C')) and o.type=='MESH'
              and min((o.matrix_world@v.co).z for v in o.data.vertices)<level]
    plan=review('27   Tall tanks | well plan',floor+tanks+
               [section(o,up,level) for o in [wall,steel,shell]+jackets+branches])
    setup(plan,'plan',(0,0,-4.8),up,19.8,
        'Baffle and well at the tank lids',
        'Horizontal section just above the six tanks. The pipe jackets are shown in cross section.',
        'The distances shown are nominal radial gaps. External services and the vessel internals are hidden.')
    plan.camera.rotation_euler=(0,0,0)
    def max_radius(o):
        return max((o.matrix_world@v.co).xy.length for v in o.data.vertices)

    tank_r=max_radius(building.objects['TK-FM-01.outer'])
    # Use nominal design radii. Vertices added at port cuts fall on polygon chords.
    baffle_r=5.40
    well_r=baffle_r+.012+.22
    bundle_r=max(max_radius(o) for o in jackets)
    assert abs(min(v.co.xy.length for v in steel.data.vertices)-baffle_r)<.001
    assert abs(min(v.co.xy.length for v in wall.data.vertices)-well_r)<.001
    assert abs(tank_r-3.908)<.001 and abs(bundle_r-4.715)<.001
    dimension(150,tank_r,baffle_r)
    dimension(-7.453,bundle_r,baffle_r)
    pointer(150,(tank_r+baffle_r)/2,-6.56,3.26,'Tank to baffle',f'{baffle_r-tank_r:.2f} m from shell')
    pointer(205,5.406,-6.56,-3.05,'Steel baffle',f'{2*baffle_r:.2f} m inside dia.')
    pointer(47,5.82,6.46,4.24,'Concrete well',f'{2*well_r:.3f} m inside dia.')
    pointer(-7.453,(bundle_r+baffle_r)/2,6.46,-1.18,'Riser to baffle',f'{baffle_r-bundle_r:.2f} m from jacket')
    pointer(-42,(5.412+well_r)/2,6.46,-4.06,'Outer air gap','0.22 m to concrete')
    label('Reactor vessel',0,.02,.42,white)
    views=[cutaway,plan]
start=outside if plenum else oblique if contour else cutaway
active.scene=start
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.shading.type,sp.shading.color_type="SOLID","MATERIAL"
            sp.overlay.show_overlays=False
            sp.use_local_camera=False
            sp.camera=start.camera
            sp.region_3d.view_location=V((0,0,-7.22 if contour and not plenum else -5.35))
            sp.region_3d.view_rotation=start.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_distance=14
            sp.region_3d.view_camera_zoom=6
            sp.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('WISTR-plenum-baffle.blend' if plenum else 'WISTR-contoured-baffle.blend' if contour else 'WISTR-tall-well.blend')),compress=True)
for sc in views:
    bpy.ops.render.render(scene=sc.name,write_still=True)
