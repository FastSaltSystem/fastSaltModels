"""Review three two-generator groups in a west-side gallery. Blender 5.2."""
import bpy, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector, geometry
from math import sin,cos,pi
ROOT=Path.cwd()
OUT=ROOT/'outputs/sg-gallery'
OUT.mkdir(parents=True,exist_ok=True)
SRC=ROOT/'outputs/support-clearances/WISTR-support-clearances.blend'
bpy.ops.wm.read_factory_settings(use_empty=True)
with bpy.data.libraries.load(str(SRC),link=False) as (a,b):
    b.scenes=['04   Building | gas connections']
src=b.scenes[0]
win=bpy.context.window
win.scene=src
bpy.context.view_layer.update()
floor=-9.1

SITE=ROOT/'outputs/site-control-annex/fast-salt-control-annex.blend'
with bpy.data.libraries.load(str(SITE),link=False) as (a,b):
    b.scenes=['Scene']
site=b.scenes[0]
win.scene=site
bpy.context.view_layer.update()
def col(label):
    return bpy.data.collections.new(label)
def mat(label,hexcode):
    m=bpy.data.materials.new(label)
    m.diffuse_color=tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
base=mat('Existing floor','cdd5d9')
concrete=mat('Wall section','a9b5be')
steel=mat('Frame','41596e')
teal=mat('Heated legs','248e90')
dark=mat('Upper bends','17546b')
gold=mat('Lower connections','dc9549')
panel=mat('Panel edge','93c9c9')
red=mat('Equipment conflict','e33835')
orange=mat('Retained line conflict','ff9233')
ink=mat('Unit label','ffffff')
def geom(c,n,v,f,m):
    mesh=bpy.data.meshes.new(n)
    mesh.from_pydata(v,[],f)
    mesh.materials.append(m)
    o=bpy.data.objects.new(n,mesh)
    c.objects.link(o)
    return o
def box(c,n,xyz,sz,m,bev=0):
    pts=[(i*sz[0]/2,j*sz[1]/2,k*sz[2]/2) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    ob=geom(c,n,pts,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
    ob.location=xyz
    if bev:
        mod=ob.modifiers.new('Soft edges','BEVEL')
        mod.width,mod.segments=bev,3
    return ob
def arc(c,name,r,R,z,Z,m,start=0,end=360):
    N=280
    vs=[];fs=[]
    for j in range(N+1):
        t=math.radians(start+(end-start)*j/N)
        vs.extend([(a*cos(t),a*sin(t),b) for a,b in ((r,z),(R,z),(R,Z),(r,Z))])
        if j<N:
            for i in range(4):
                k=(i+1)%4
                fs.append((4*j+i,4*j+4+i,4*j+4+k,4*j+k))
    fs.extend([(0,1,2,3),(4*N+3,4*N+2,4*N+1,4*N)])
    return geom(c,name,vs,fs,m)
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
def p(x,y,z):return (x,y,z+floor)
def block(c,n,x,y,z,dx,dy,dz,m,b=0):
    return box(c,n,p(x,y,z),(dx,dy,dz),m,b)
def pipe(c,n,pts,r,m):
    d=bpy.data.curves.new(n,'CURVE')
    d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=3;d.use_fill_caps=True
    d.materials.append(m)
    s=d.splines.new('POLY')
    s.points.add(len(pts)-1)
    for a,v in zip(s.points,pts):a.co=(*p(*v),1)
    ob=bpy.data.objects.new(n,d);c.objects.link(ob)
    return ob
def text(c,n,x,y,z,size,m,rotate=0):
    d=bpy.data.curves.new(n,'FONT');d.body=n;d.align_x='CENTER';d.align_y='CENTER'
    d.size=size;d.materials.append(m);d.extrude=.004
    ob=bpy.data.objects.new(n,d);c.objects.link(ob);ob.location=p(x,y,z)
    ob.rotation_euler.z=rotate
    return ob
def copy_world(c,o,transform=None,finish=None):
    ob=o.copy();ob.parent=None
    ob.matrix_world=o.matrix_world if transform is None else transform@o.matrix_world
    c.objects.link(ob)
    ob.hide_render=False;ob.hide_viewport=False
    if finish:
        for slot in ob.material_slots:
            slot.link='OBJECT';slot.material=finish
    return ob
def bounds(ob):
    a=np.array([ob.matrix_world@Vector(p) for p in ob.bound_box])
    return a.min(0),a.max(0)
hall=col('Turbine hall | machinery and piping')
anc=col('North services and control annex')
react=col('Current vessel, well, catwalk and fixed services')
cut=col('Reactor | sectioned wall and remaining air ring')
ghost=col('Review only | former west wall and duct space')
slab=col('West gallery | floor and section walls')
structure=col('Gallery | roof frame and crane reservation')
shell=col('Exterior | turbine hall and gallery')
rxshell=col('Exterior | reactor shell and dome')
labels=col('Plan | area titles')
smoke=mat('Architectural grey','e0e6e7')
trim=mat('Roof joint','94a7b5')
shadow=mat('Concrete edge','758593')
deck=mat('Gallery floor','c7d4d6')
tread=mat('Aisle stripe','fbfcf8')
tube=mat('Return tubes','c3d8e0')
bear=mat('Pump steel','657888')
sleeve=mat('Line jacket','90acb6')
warning=mat('Original envelope','f4683b')
colors=[mat('A | ocean','188583'),mat('B | indigo','42679f'),mat('C | ochre','c57b2d')]
for ob in list(site.objects):
    if ob.type not in ('MESH','CURVE'):continue
    n=ob.name
    if n.startswith(('turbine.piping.','turbine.equipment.')) and not ob.hide_render:
        copy_world(hall,ob)
    elif n=='site.turbine.slab':copy_world(hall,ob)
    elif n.startswith('site.turbine.'):
        if 'panel_joint' not in n:copy_world(shell,ob)
    elif n.startswith(('site.control_annex.','site.coolant_preparation.','site.coolant_silo.','site.coolant_silo_curve.','site.combined_process.','building.stack_1.','site.offgas_release_stack.')) and 'opening_tool' not in n:
        copy_world(anc,ob)
    elif n.startswith('building.shell.retained_dome'):
        copy_world(rxshell,ob)
        lo,hi=bounds(ob)
        assert lo[1]>-.01
        copy_world(rxshell,ob,Matrix.Rotation(pi,4,'Z'))
# Reuse the current building, suppressing obsolete branches in this layout study.
win.scene=src
bpy.context.view_layer.update()
old=('equipment.steam_generator_', 'equipment.coolant_pump_', 'connections.loop_', 'connections.secondary_headers.',
     'connections.air.generator_', 'connections.air.hot_header.', 'connections.air.stack_connection.',
     'coolant.pid.routes.H-401','coolant.pid.routes.L-10','coolant.pid.routes.G-10','coolant.pid.AC-10',
     'connections.air.outside_air_intake_1','site.fresh_air_intake_1','building.shell.pilaster',
     'building.structure.','site.fresh_air.')
for o in list(src.objects):
    if o.type!='MESH':continue
    n=o.name
    if n.startswith(old) or (n.startswith('coolant.pid.symbols.') and '-10' in n):continue
    copy_world(react,o)
# Same 21 m outside radius. Gallery side walls hit the circle at +/-11 m.
R=21.;Y=11.;join=-math.sqrt(R*R-Y*Y)
ang=math.degrees(math.asin(Y/R))
for a,b in [(25,180-ang),(180+ang,371)]:
    arc(cut,'Concrete section',20.35,21,floor,floor+1.12,concrete,a,b)
    arc(cut,'Cut edge',20.34,21.01,floor+1.12,floor+1.17,steel,a,b)
# Retain a schematic arc of the low duct, with open ends for review.
for a,b in [(28,142),(218,368)]:
    arc(cut,'Fresh air | remaining route',17.84,20.26,floor+.06,floor+2.60,sleeve,a,b)
arc(ghost,'Former west wall',20.35,21,floor,floor+11.9,warning,180-ang,180+ang)
arc(ghost,'Former air route',17.84,20.26,floor+10.52,floor+10.59,orange,142,218)
arc(rxshell,'Upper drum',20.35,21,floor+17.4,15.305,concrete)
for a,b in [(0,180-ang),(180+ang,360)]:
    arc(rxshell,'Lower drum',20.35,21,floor, floor+17.4,concrete,a,b)
for z in (7,12,17.5,23.9):
    for a,b in ([(0,180-ang),(180+ang,360)] if z<17.4 else [(0,360)]):
        arc(rxshell,'Drum joint',21,21.04,floor+z,floor+z+.06,trim,a,b)
arc(react,'Floor',.003,21,floor-.45,floor,base)
for x,y,w,d in [(-66,19.8,60,.40),(-66,-19.8,60,.40),(-95.8,0,.40,39.2),(-36.20,0,.4,39.2)]:
    block(hall,'Turbine hall | section',x,y,.59,w,d,1.18,concrete)
    block(hall,'Section cap',x,y,1.19,w,d,.05,steel)
block(slab,'Gallery slab',-26.05,0,-.18,19.9,22,.4,deck)
for side in [-1,1]:
    block(slab,'Section | side',(-36+join)/2,side*10.81,.6,36+join,.38,1.2,concrete)
    block(slab,'Section cap',(-36+join)/2,side*10.81,1.22,36+join,.38,.06,steel)
    block(shell,'Gallery wall',(-36+join)/2,side*10.81,8.7,36+join,.38,17.4,smoke)
    for x in np.linspace(-35.6,join-.3,6):
        block(shell,'Panel reveal',x,side*11.02,8.7,.085,.09,17.4,trim)
        block(structure,'Gallery column',x,side*10.35,7.5,.34,.37,15,steel)
    block(structure,'Runway',(-36+join)/2,side*10.35,15,36+join,.4,.48,steel)
    block(structure,'Runway top',(-36+join)/2,side*10.35,15.27,36+join,.16,.12,tube)
block(shell,'Gallery roof',(-36+join)/2,0,17.50,36+join,22.1,.20,trim)
for y in np.arange(-10,11,2):
    block(shell,'Roof seam',-28.75,y,17.62,14.45,.08,.06,smoke)
for x in (-33.4,-32.3):
    block(structure,'Travel bridge',x,0,15.8,.54,21,.84,gold,.04)
block(structure,'Trolley',-32.85,4.3,16.36,2.4,2.1,.48,steel,.05)
for y in (4,4.6):pipe(structure,'Line',[(-32.85,y,16.1),(-32.85,y,13.55)],.033,steel)
block(structure,'Hoist',-32.85,4.3,13.55,.42,1.08,.58,gold,.06)
L=13.4808;W=L/8;H=10.3864
x0=-34.2;x1=x0+L;xc=(x0+x1)/2;xp=-18.25
spacing=2*W+3
pairs=[];report={'nominal_dimensions_m':[L,W,H],'gallery_bounds_xy':[-36,join,-11,11],'pairs':{}}
pumps=[];units=[]
# Reuse pump 1's world-space solids as the common orientation for all three.
source=[o for o in src.objects if o.name.startswith('equipment.coolant_pump_1.') and o.type=='MESH']
assert len(source)==18
for j,letter in enumerate('ABC'):
    color=colors[j];yc=(1-j)*spacing
    group=col('Pair '+letter+' | pump and two bundles')
    pairs.append(group)
    record=report['pairs'][letter]={'pump_xy':[xp,yc],'units':[]}
    block(group,letter+' | pump pad',xp,yc,.048,3.41,3.75,.085,shadow,.03)
    T=Matrix.Translation((xp+13,yc-6,0))
    ps=[]
    for o in source:
        n=o.name.split('.',2)[-1]
        m=color if n in ('motor_envelope','volute_envelope') else (dark if n=='motor_top' else bear)
        ob=copy_world(group,o,T,m)
        ob.name='P-'+letter+' | '+n
        ps.append(ob)
    pumps.append(ps)
    text(group,'P-'+letter,xp,yc,9.27,.69,ink)
    for side,suffix in [(1,'1'),(-1,'2')]:
        name=letter+suffix
        y=yc+side*(W+1)/2
        record['units'].append({'id':name,'centre_xy':[xc,y]})
        units.append((name,np.array([x0,y-W/2,floor]),np.array([x1,y+W/2,floor+H])))
        def part(key,x,dy,z,dx,sy,dz,m,b=0):
            return block(group,name+' | '+key,x,y+dy,z,dx,sy,dz,m,b)
        # The casework and repeated crown ribs identify the outline, not individual tubes.
        core=part('Heated zone',xc,0,1.422+8.085/2,L,W,8.085,color,.04)
        core['unit']=name;core['pump']='P-'+letter;core['layout_only']=True
        part('Lower runs',xc,0,.711,L,W,1.422,steel,.04)
        for dy in [-W/2+.022,W/2-.022]:
            for x in np.linspace(x0+.06,x1-.06,9):
                part('Edge rail',x,dy,5.49,.09,.052,7.96,bear,.01)
            for x in np.linspace(x0+.72,x1-.72,10):
                part('Lower panel',x,dy,.77,1.06,.05,.77,color,.025)
        for z in [.11,1.40,9.45]:
            part('Edge trim',xc,0,z,L,W,.105,tube,.015)
        for x in [x0+.04,x1-.04]:
            for z in np.linspace(2.1,8.9,11):
                part('Face rib',x,0,z,.10,W-.21,.055,bear,.012)
        part('Upper bends',xc,0,9.9007,L-.07,W-.08,.9714,dark,.39)
        for x in np.linspace(x0+.28,x1-.28,27):
            if abs(x-xc)<1.15:continue
            pts=[(x,y+.70*cos(a),9.66+.718*sin(a)) for a in np.linspace(0,pi,19)]
            pipe(group,name+' | crown indication',pts,.022,tube)
        part('Identification',xc,0,10.379,2.40,1.02,.054,color,.025)
        text(group,name,xc,y,10.416,.76,ink)
        # A paired branch reservation stops at the pump suction beneath the stand.
        pts=[(x1,y,1.03),(xp-.42,y,1.03),(xp-.42,yc,1.03)]
        pipe(group,name+' | paired return indication',pts,.177,color)
    pipe(group,'P-'+letter+' | common return',[(xp-.42,yc,1.03),(xp,yc,1.03),(xp,yc,3.61)],.23,color)
    for dy in [-2.27,2.27]:
        block(group,letter+' | floor stripe',-25.6,yc+dy,.041,19.5,.065,.016,color)
text(labels,'TURBINE HALL',-66,-23,.15,2.2,steel)
text(labels,'STEAM GENERATORS',-27.3,-12.8,.18,1.27,steel)
text(labels,'REACTOR',0,-24.4,.15,2.12,steel)
text(labels,'CONTROL',-26,-28.5,5.9,1.68,steel)
text(labels,'TURBINE SIDE',-35.20,0,.06,.60,steel,pi/2)
text(labels,'REACTOR SIDE',-15.97,.25,.1,.57,steel,pi/2)
for y in [-3.19,3.19]:
    for x in np.arange(-34.2,-20.8,1.1):
        block(slab,'Aisle marks',float(x),y,.04,.62,.07,.016,tread)
def view(name,stem,groups,at,vec,scale,w,h):
    sc=bpy.data.scenes.new(name)
    win.scene=sc
    for group in groups:sc.collection.children.link(group)
    cam=bpy.data.objects.new(stem+' camera',bpy.data.cameras.new(stem))
    sc.collection.objects.link(cam)
    eye=Vector(vec).normalized()
    cam.location=Vector(at)+eye*max(95,1.6*scale)
    if vec[:2]!=(0,0):cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=scale;cam.data.clip_end=500
    sc.camera=cam
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH'
    sc.view_settings.view_transform='Standard'
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.25;sh.curvature_valley_factor=1.2
    sh.show_specular_highlight=False
    sc.display.render_aa='16'
    sc.world=bpy.data.worlds.new(name+' world')
    sc.world.color=(.91,.94,.97)
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.resolution_percentage=100
    sc.render.filepath='//'+stem+'.png'
    sc.render.image_settings.file_format='PNG'
    sc['scope']='Layout envelopes only. Coloured suction links illustrate grouping. External routes and west transition remain open.'
    return sc
inside=[hall,react,cut,slab,anc]+pairs
scenes=[
 view('01   Gallery  |  Cutaway','gallery',inside,(-24,0,-2.4),(.34,-1,1.45),61,1800,1310),
 view('02   Site  |  Plan','site-plan',inside+[labels],(-35,-2,0),(0,0,1),136,2150,1360),
 view('03   Gallery  |  Plan','plan',inside+[labels],(-23.8,0,-2),(0,0,1),36,1550,1230),
 view('04   Pairs  |  Pump end','pair',pairs+[slab],(-25.6,0,-3.5),(.94,-.48,.78),36,1550,1150),
 view('05   Gallery  |  Crane','crane',inside+[structure],(-24,0,-1),(.46,-1,1.05),50,1600,1340),
 view('06   Site  |  Exterior','exterior',[hall,anc,slab,shell,rxshell,react]+pairs,(-32,-2,1),(.30,-1,.83),148,1900,1200),
 view('07   West wall  |  Previous alignment','interface',inside+[ghost],(-24,0,-1),(0,0,1),36,1550,1300),
 view('08   Site  |  Cutaway','site',inside,(-34,-3,-2),(.245,-1,1.12),143,1950,1120)]
win.scene=scenes[0]
bpy.context.view_layer.update()
# Check boxes and retained mesh surfaces in the gallery. Use one combined AABB per pump.
def combined(objects):
    bb=[bounds(o) for o in objects]
    return np.min([lo for lo,hi in bb],0),np.max([hi for lo,hi in bb],0)
boxes=units+[('P-'+letter,*combined(ps)) for letter,ps in zip('ABC',pumps)]
def gap(l,u,b,t):return float(np.linalg.norm(np.maximum(0,np.maximum(l-t,b-u))))
def tree(o):
    mat=o.matrix_world
    return BVHTree.FromPolygons([mat@p.co for p in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])
def hit(o,lo,hi):
    points=[(x,y,z) for x in [lo[0],hi[0]] for y in [lo[1],hi[1]] for z in [lo[2],hi[2]]]
    faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    for v in o.data.vertices:
        x=np.array(o.matrix_world@v.co)
        if np.all(x>lo) and np.all(x<hi):return True
    return bool(BVHTree.FromPolygons(points,faces).overlap(tree(o)))
hits={}
ref=[o for c in [hall,react,anc,cut] for o in c.objects if o.type=='MESH' and o.name!='Floor']
candidates=[(o,*bounds(o)) for o in ref]
for name,lo,hi in boxes:
    for o,b,t in candidates:
        if gap(lo,hi,b,t)==0 and hit(o,lo+.002,hi-.002):
            hits.setdefault(name,[]).append(o.name)
    assert lo[0]>-36 and hi[1]<10.62 and lo[1]>-10.62
assert all(gap(l,u,b,t)>.01 for j,(_,l,u) in enumerate(boxes) for _,b,t in boxes[:j])
report.update(retained_mesh_overlaps=hits,pump_bounds=[(n,l.tolist(),h.tolist()) for n,l,h in boxes[6:]],
    annex_gap_m=5,turbine_end_gap_m=x0+36,side_margin_m=10.62-(spacing+W+.5),
    limitations='Envelope and retained mesh screen only. No detailed interfaces, air routing, wall support, utilities or service clearances.')
print('SCREEN',hits,report['pump_bounds'],flush=True)
(OUT/'fit.json').write_text(json.dumps(report,indent=2))
for s in list(bpy.data.scenes):
    if s not in scenes:bpy.data.scenes.remove(s)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.use_local_camera=False
            sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
            sp.shading.studio_light='paint.sl';sp.shading.show_cavity=True
            sp.overlay.show_overlays=False
            sp.region_3d.view_distance=38
            sp.region_3d.view_location=(-24,0,-2.4)
            sp.region_3d.view_rotation=scenes[0].camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=0
            sp.region_3d.view_perspective='CAMERA'
bpy.data.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-gallery.blend'),compress=True,relative_remap=False)
for sc in scenes:
    bpy.ops.render.render(scene=sc.name,write_still=True)
