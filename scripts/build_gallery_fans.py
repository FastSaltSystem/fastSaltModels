"""Add three centrifugal supply fans to the raised, long-bundle annex study."""
import json
import math
from pathlib import Path
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
src = root/'outputs/sg-gallery-annex/WISTR-gallery-annex.blend'
out = root/'outputs/sg-gallery-fans'
out.mkdir(exist_ok=True)
if Path(bpy.data.filepath) != src:
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False)
win = bpy.context.window
scenes = {int(s.name[:2]): s for s in bpy.data.scenes}
win.scene = scenes[10]
bpy.context.view_layer.update()
G = -9.1  # site elevation of original grade
Y, Z = -14.12, 1.29
face = -12.45
intake = bpy.data.collections['SG air | South louvres']
section = bpy.data.collections['SG air | Section | air direction']
def bounds(obj):
    return [(min(v),max(v)) for v in zip(*(obj.matrix_world@Vector(pt) for pt in obj.bound_box))]
left,right = bounds(intake.objects['Weather blade'])[0]
assert abs(right-left-16.9572)<.001
cap = bounds(intake.objects['Weather cap'])
annex = max(bounds(o)[1][1] for o in scenes[10].objects if o.name.startswith('site.control_annex.north'))
assert abs(annex+16)<.001
original = [(o.name,bounds(o)) for o in scenes[10].objects if o.type in ('MESH','CURVE')
            and o.name not in intake.objects]
pitch = (right-left)/3
centers = [left+(i+.5)*pitch+.75 for i in range(3)]
arrows=sorted((o for o in intake.objects if o.name.startswith('Direction')), key=lambda o: bounds(o)[0][0])
assert len(arrows)==3
for obj,center in zip(arrows,centers):
    obj.location.x+=center-sum(bounds(obj)[0])/2
half = .708
zlo,zhi = 1.36,2.47
def paint(name, rgb):
    mat=bpy.data.materials.new('SG fans | '+name)
    mat.diffuse_color=tuple((int(rgb[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
    return mat

blue=paint('Motor enamel','265690')
rib=paint('Cooling fins','5087b6')
shell=paint('Fan scroll','109296')
edge=paint('Scroll flange','62cbc8')
dark=paint('Recess','132e3f')
steel=paint('Skid','42596b')
zinc=paint('Galvanized','acbfc8')
slab=paint('Concrete','d2d9dc')
guard=paint('Guards','ffae30')
white=paint('White','ffffff')
ice=bpy.data.materials['Ventilation | Louvres']
bank=bpy.data.collections.new('SG air | Three supply fans')
panels=bpy.data.collections.new('SG air | Natural draft bays')
bank.children.link(panels)
for s in list(scenes.values()):
    if intake.name in s.collection.children:
        s.collection.children.link(bank)
# Keep the earlier inlet section as a slice through a louvred bay.
for obj in list(intake.objects):
    if obj.name.startswith(('Weather blade','Mullion')):
        intake.objects.unlink(obj)
        if obj.users == 0:
            bpy.data.objects.remove(obj)

def mesh(name, pts, faces, mat, bevel=0):
    data=bpy.data.meshes.new(tag+' | '+name)
    data.from_pydata(pts,[],faces)
    data.materials.append(mat)
    data.update()
    o=bpy.data.objects.new(data.name,data)
    group.objects.link(o)
    o.location=(xc,Y,G+Z)
    if bevel:
        b=o.modifiers.new('Rounded edges','BEVEL')
        b.width=bevel
        b.segments=3
    return o

def extrude(name, a, b, mat, bevel=0):
    n=len(a)
    return mesh(name,a+b,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[
        (i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],mat,bevel)

def box(name,x,X,y,H,z,T,mat,b=0):
    assert X>x and H>y and T>z,name
    def layer(h):return [(x,y,h),(X,y,h),(X,H,h),(x,H,h)]
    return extrude(name,layer(z),layer(T),mat,b)

def ring(name,x,X,r,R,mat,y=0,z=0,n=64):
    pts=[(ax,y+rad*math.cos(t*math.tau/n),z+rad*math.sin(t*math.tau/n))
         for ax,rad in [(x,r),(x,R),(X,R),(X,r)] for t in range(n)]
    faces=[]
    for k in range(4):
        for i in range(n):
            j=(i+1)%n
            h=(k+1)%4
            faces.append((k*n+i,k*n+j,h*n+j,h*n+i))
    obj=mesh(name,pts,faces,mat)
    for p in obj.data.polygons:
        p.use_smooth=p.index//n in (1,3)
    return obj

def cyl(name,x,X,r,mat,y=0,z=0,n=48):
    def rim(a):return [(a,y+r*math.cos(i*math.tau/n),z+r*math.sin(i*math.tau/n)) for i in range(n)]
    obj=extrude(name,rim(x),rim(X),mat)
    for p in list(obj.data.polygons)[2:]:p.use_smooth=True
    return obj

def badge(text,x,y,z,size):
    data=bpy.data.curves.new(text,'FONT')
    data.body=text
    data.size=size
    data.align_x=data.align_y='CENTER'
    data.materials.append(white)
    o=bpy.data.objects.new(tag+' | '+text,data)
    group.objects.link(o)
    o.location=(xc+x,Y+y,G+Z+z)
    o.rotation_euler.x=math.pi/2

group=panels
tag='Bypass'
xc=0
def louvre(x,X,top):
    # Closed damper behind each weather grille for the fan-on view.
    y=face-Y
    box('Damper face',x,X,y+.31,y+.35,.28-Z,top-Z,dark)
    for a in (x,X-.07):
        box('Jamb',a,a+.07,y-.04,y+.31,.28-Z,top-Z,steel)
    for i in range(9):
        h=.34+.25*i
        if h+.14>top:break
        def lip(z,d):return [(x+.07,d,z),(X-.07,d,z),(X-.07,d+.08,z),(x+.07,d+.08,z)]
        extrude('Weather blade',lip(h-Z,y-.06),lip(h+.14-Z,y+.22),ice)
start=left
for xc0 in centers:
    louvre(start,xc0-half-.055,2.55)
    louvre(xc0-half-.055,xc0+half+.055,zlo-.05)
    box('Header trim',xc0-half-.055,xc0+half+.055,face-Y,face-Y+.30,zhi-Z+.048,2.55-Z,steel)
    start=xc0+half+.055
louvre(start,right,2.55)

def scroll():
    # Tangential top discharge. The hub axis runs east-west.
    stop=math.atan2(zlo-Z,.81)
    yz=[(1.17,zhi-Z),(1.17,zlo-Z)]
    for i in range(97):
        t=i/96
        ang=stop-(stop+1.5*math.pi)*t
        radius=math.hypot(.81,zlo-Z)*(1-t)+(zhi-Z)*t
        yz.append((radius*math.cos(ang),radius*math.sin(ang)))
    yz.reverse()
    def rim(x):return [(x,y,z) for y,z in yz]
    body=extrude('Volute',rim(-half+.041),rim(half-.041),shell,.015)
    for face_poly in list(body.data.polygons)[2:98]:
        face_poly.use_smooth=True
    body['wheel_diameter_m']=1.378
    body['nominal_outlet_m2']=2*half*(zhi-zlo)
    for x in (-half,half-.042):
        extrude('Rolled seam',[(x,y*1.023,z*1.023) for y,z in yz],
                [(x+.042,y*1.023,z*1.023) for y,z in yz],edge,.006)
    # Intake bell, wheel representation and front guard.
    cyl('Inlet shadow',half+.001,half+.011,.703,dark)
    cyl('Wheel backplate',.72,.745,.689,steel)
    cyl('Hub',.746,.98,.16,zinc)
    for i in range(12):
        t=math.tau*i/12
        blade=[(.16,0),(.16,.03),(.60,.21),(.60,.18)]
        def vane(x):
            return [(x,y*math.cos(t)-z*math.sin(t),z*math.cos(t)+y*math.sin(t)) for y,z in blade]
        extrude('Wheel vane',vane(.748),vane(.87),zinc)
    ring('Intake neck',.717,1.05,.615,.665,steel)
    ring('Bell mouth',.99,1.08,.59,.725,edge)
    ring('Guard rim',1.08,1.112,.585,.635,guard)
    for i in range(1,9):
        ring('Guard hoop',1.084,1.105,i*.071-.007,i*.071+.007,dark)
    for i in range(8):
        t=math.tau*i/8
        def spoke(x):
            return [(x,y*math.cos(t)-z*math.sin(t),z*math.cos(t)+y*math.sin(t)) for y,z in
                    [(0,-.012),(.6,-.012),(.6,.012),(0,.012)]]
        extrude('Guard spoke',spoke(1.106),spoke(1.122),dark)
    cyl('Cap',1.1,1.13,.1,guard)
    for i in range(16):
        t=math.tau*i/16
        cyl('Flange bolt',1.08,1.1,.018,zinc,.677*math.cos(t),.677*math.sin(t),8)
    for a,b,m in [(1.17,1.28,zinc),(1.28,1.4,dark),(1.4,face-Y,zinc)]:
        box('Delivery neck',-half,half,a,b,zlo-Z,zhi-Z,m,.009)
    for y in (1.17,1.28,1.4,face-Y-.038):
        box('Discharge flange',-half-.047,half+.047,y,y+.038,zlo-Z-.048,zhi-Z+.048,steel,.005)
    # Skid, bearing stand and coupling
    box('Inertia pad',-2.9,.91,-1.10,1.06,-Z,-Z+.15,slab,.025)
    for y in (-.46,.32):
        box('Base rail',-2.81,.855,y,y+.14,-Z+.15,-Z+.28,steel,.012)
    for x in (-.7,.56):
        for y in (-.54,.34):
            box('Scroll shoe',x,x+.14,y,y+.20,-Z+.28,-.53,shell,.012)
    box('Bearing pedestal',-1.24,-.8,-.29,.29,-Z+.28,-.15,steel,.02)
    cyl('Drive shaft',-1.74,-.705,.09,zinc)
    cyl('Bearing housing',-1.17,-.80,.214,blue)
    cyl('Coupling guard',-1.64,-1.19,.19,guard)
    for y in (-.32,.23):
        box('Motor pedestal',-2.75,-1.58,y,y+.09,-Z+.28,-.40,steel,.01)
    box('Mounting plate',-2.78,-1.55,-.38,.38,-.41,-.335,zinc,.012)
    drive=cyl('185 kW motor',-2.57,-1.64,.356,blue)
    drive['rated_power_kW']=185
    for i in range(24):
        t=math.tau*i/24
        cyl('Cooling rib',-2.52,-1.73,.022,rib,.355*math.cos(t),.355*math.sin(t),8)
    for x in (-2.56,-1.72):cyl('End shield',x,x+.075,.39,blue)
    cyl('Motor cowl',-2.8,-2.56,.372,rib)
    cyl('Motor grille',-2.814,-2.8,.302,dark)
    for i in range(1,6):ring('Motor guard',-2.83,-2.815,i*.053,i*.053+.012,zinc)
    box('Terminal box',-2.36,-1.93,-.17,.17,.32,.55,blue,.028)
    box('Cover',-2.38,-1.91,-.187,.187,.53,.57,rib,.012)
    box('Motor rating',-2.56,-1.68,-.405,-.35,-.108,.108,dark,.01)
    badge('185 kW',-2.12,-.41,0,.158)
    box('Identification plate',-.50,.50,-1.097,-.914,-.17,.17,steel,.017)
    badge(tag,0,-1.10,0,.235)

fans=[]
for i,xc in enumerate(centers,1):
    tag=f'SF-0{i}'
    group=bpy.data.collections.new(tag+' | Centrifugal fan and drive')
    bank.children.link(group)
    fans.append(group)
    scroll()

bpy.context.view_layer.update()
def union(group):
    return [(min(v[0] for v in a),max(v[1] for v in a))
            for a in zip(*(bounds(o) for o in group.objects))]
def intersects(a,b):
    return all(min(u[1],v[1])-max(u[0],v[0])>.001 for u,v in zip(a,b))

extents=[union(f) for f in fans]
conflicts=[(group.name,name) for group,env in zip(fans,extents)
           for name,b in original if intersects(env,b)
           and any(intersects(bounds(o),b) for o in group.objects)]
for a,b in zip(extents,extents[1:]):assert a[0][1] < b[0][0]
checks=dict(units='m',site_grade=G,centre_x=centers,pitch=pitch,
            envelope_xyz=extents,control_wall_gap=min(e[1][0]-annex for e in extents),
            between_units=min(b[0][0]-a[0][1] for a,b in zip(extents,extents[1:])),
            inlet_opening=[left,right],outlet_area_m2=2*half*(zhi-zlo),
            conflicts=conflicts,motors_kW=[185]*3)
print('FAN CHECK',checks,flush=True)
(out/'check.json').write_text(json.dumps(checks,indent=2)+'\n')
assert checks['control_wall_gap']>0 and not conflicts
assert len([o for o in bank.all_objects if 'rated_power_kW' in o])==3

def scene(i,name,key,groups,point,eye,width,h=1120,w=2000):
    s=bpy.data.scenes.new(f'{i}   SG fans  |  '+name)
    scenes[i]=s
    for g in groups:s.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    s.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*125
    if eye.z != 1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=width
    cam.data.clip_end=500
    s.camera=cam
    s.unit_settings.system='METRIC'
    s.render.engine='BLENDER_WORKBENCH'
    s.view_settings.view_transform='Standard'
    s.world=bpy.data.worlds.new(key)
    s.world.color=(.91,.94,.97)
    sh=s.display.shading
    sh.light='STUDIO'
    sh.color_type='MATERIAL'
    sh.studio_light='paint.sl'
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2
    sh.show_specular_highlight=False
    s.display.render_aa='16'
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.resolution_percentage=100
    s.render.filepath='//'+key+'.png'
    s.render.image_settings.file_format='PNG'
    s['scope']='Layout study. Fans and drives are illustrative envelopes.'
    return s

mid=(left+right)/2
base=bpy.data.collections['SG air | Common plenum']
# Keep only the receiving face and a short context strip in the close view.
curb=bpy.data.collections.new('SG fans | Inlet detail cut')
for o in base.objects:
    if o.name.startswith('South sill'):curb.objects.link(o)
scene(31,'South intake','bank',[intake,bank,curb],(mid,-13.45,G+1.32),(.62,-1,.50),17.9,1160,2260)
scene(32,'Drive and coupling','drive',[fans[1]],(centers[1]-.86,Y,G+1.25),(-.73,-1,.46),5.95,1500)
scene(33,'Inlet and delivery neck','inlet',[fans[1]],(centers[1]-.45,Y+.25,G+1.25),(1,-.64,.54),5.6,1510)
scene(34,'Underfloor supply','supply',list(scenes[18].collection.children),
      (mid,-3.45,G+.65),(.54,-1,1.23),35,1690)
scene(35,'South service aisle','aisle',list(scenes[10].collection.children),
      (mid,-13.6,G+1),(0,0,1),20.8,850)
scene(36,'Gallery and fans','gallery-fans',list(scenes[28].collection.children),
      (-28.8,-1.9,G+6.65),(.56,-1,.53),39.7,1530)
initial=scenes[31]
win.scene=initial
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.use_local_camera=False
            sp.overlay.show_overlays=False
            sp.region_3d.view_location=(mid,-13.45,G+1.32)
            sp.region_3d.view_distance=10
            sp.region_3d.view_rotation=initial.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=0
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
filename='WISTR-gallery-fans.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out/filename),compress=True,relative_remap=False)
nav=[]
for i,label in [(31,'Fan bank'),(36,'Six generators'),(33,'Intake guard'),(32,'Motor side'),
                (34,'Underfloor supply'),(35,'Aisle'),(9,'Site')]:
    s=scenes[i]
    k=Path(s.render.filepath).stem
    nav.append(f'<a href="#{k}">{label}</a>')
    bpy.ops.render.render(scene=s.name,write_still=True)
    assert (out/(k+'.png')).exists()
html=(src.parent/'index.html').read_text()
html=html.split('<nav>')[0]+'<nav>'+''.join(nav)+'</nav><p>Three 185 kW drives · 1.38 m wheels · Common south intake · 45 m stack</p>\n<a id="large"'+html.split('<a id="large"')[1]
html=html.replace('Long bundles on the raised annex floor','Centrifugal supply fans').replace(src.name,filename).replace('elevated.png','bank.png').replace('Routing cutaway','Three supply fans')
html=html.replace('Section hides the near plenum wall. The open stack view omits the outer enclosure.', 'The aisle view includes the facing control annex. Equipment envelopes are provisional.')
(out/'index.html').write_text(html)
