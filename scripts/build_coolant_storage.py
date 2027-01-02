"""Standalone coolant preparation room, TK-401, silo and local connections in site coordinates (m)."""
import argparse, bpy, math, json, tomllib, sys
from math import pi, cos, sin
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'outputs'
hub=root.parent/'fastSalt'
out=src/'coolant-storage-standalone'
sys.path.insert(0, str(root/'src'))
from textual_graphics.blender_detail import add_detail_argument, save_model

parser=argparse.ArgumentParser(description=__doc__)
mode=parser.add_mutually_exclusive_group()
mode.add_argument('--build-only', action='store_true', help='Save models and layout without rendering')
mode.add_argument('--quick', action='store_true', help='Render small previews only')
add_detail_argument(parser)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out.mkdir(parents=True,exist_ok=True)
spec=tomllib.loads((hub/'design/engineering/coolant-storage.toml').read_text())
tank=spec['equipment']['TK-401']
report=json.loads((hub/'calculations/reactor/coolant-inventory-results.json').read_text())
v=report['hurmet_checks']
inputs=report['inputs']
cap=spec['capacity_screen']
# Keep the section and capacity labels on the same basis as the saved study.
for key,expected in {
    'TankOD': tank['bare_diameter_m'], 'TankHeight': tank['bare_height_m'],
    'TankEndAllowance': cap['total_end_height_allowance_m'],
    'TankWall': cap['radial_wall_allowance_m'],
    'FreeboardFraction': cap['freeboard_fraction'], 'HeelFraction': cap['heel_fraction'],
    'InventoryMargin': cap['inventory_uncertainty_fraction'],
    'FillTemperature': spec['temperatures']['fill_and_storage_K'],
    'StoreTemperature': spec['temperatures']['fill_and_storage_K'],
}.items():
    if not math.isclose(inputs[key]['value'], expected, rel_tol=1e-10):
        raise ValueError(f'TK-401 {key} changed. Refresh the coolant inventory before rebuilding.')
D=tank['bare_diameter_m']
H=tank['bare_height_m']
jacket=tank['radial_insulation_m']+tank['cladding_m']
R=D/2+jacket
assert abs(2*R-v['OutsideDiameter'])<1e-5 and H==report['inputs']['TankHeight']['value']
assert v['TankWorking']>=v['RequiredWorking']
bpy.ops.wm.read_factory_settings(use_empty=True)
win=bpy.context.window
def group(n):
    return bpy.data.collections.new(n)
def mat(label,hexcode):
    m=bpy.data.materials.new(label)
    m.diffuse_color=tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
def geom(c,n,v,f,m):
    mesh=bpy.data.meshes.new(n)
    mesh.from_pydata(v,[],f)
    mesh.materials.append(m)
    o=bpy.data.objects.new(n,mesh)
    c.objects.link(o)
    return o
def block(c,n,x1,x2,y1,y2,z1,z2,m,b=.015):
    assert min(x2-x1,y2-y1,z2-z1)>0,n
    v=[(x,y,z) for z in (z1,z2) for x,y in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]]
    a=geom(c,n,v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)],m)
    if b:
        mod=a.modifiers.new('Edge','BEVEL');mod.width=b;mod.segments=2
    return a
shots=[]
def view(title,key,groups,point,eye,width,h=1360,w=2080):
    sc=bpy.data.scenes.new(title)
    win.scene=sc;sc.name=title
    for g in groups:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    sc.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*145
    if eye.z!=1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.clip_end=500
    cam.data.sensor_fit='HORIZONTAL'
    sc.camera=cam
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new(key);sc.world.color=(.91,.94,.97)
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='BOTH';sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.filepath='//'+key+'.png';sc.render.image_settings.file_format='PNG'
    shots.append((sc,key))

# Curved silo shares the reactor drum and the western service wall.
F=-9.1
x,y=20.35,20.70
base=F+.9
top=base+H
roof=top+2.6
ro=R+1.799
ri=ro-.35
theta=math.atan2(y,x)-math.asin(ro/math.hypot(x,y))
a0=theta-pi/2
a1=math.acos((13-x)/ro)
junction=math.acos(13/21)
assert 10<=roof<=15.305 and x-13>R+.6
def arc(x,y,r,a,b,N=96):
    return [(x+r*cos(a+(b-a)*i/N),y+r*sin(a+(b-a)*i/N)) for i in range(N+1)]
def slab(g,n,p,z,Z,m):
    count=len(p)
    f=[tuple(reversed(range(count))),tuple(range(count,count*2))]
    f+=[(j,(j+1)%count,(j+1)%count+count,j+count) for j in range(count)]
    return geom(g,n,[(i,j,k) for k in (z,Z) for i,j in p],f,m)
def ring(g,n,r,s,z,Z,m,a=0,b=2*pi):
    # Separate faces around the cut edges so a full shell has no end seams.
    pts=arc(x,y,1,a,b,160)
    verts=[(x+(i-x)*d,y+(j-y)*d,k) for i,j in pts for d,k in [(r,z),(s,z),(s,Z),(r,Z)]]
    faces=[(4*i+j,4*(i+1)+j,4*(i+1)+(j+1)%4,4*i+(j+1)%4) for i in range(160) for j in range(4)]
    if b-a<2*pi-.00001:faces.extend([(0,1,2,3),(643,642,641,640)])
    return geom(g,n,verts,faces,m)
def disk(g,n,r,z,Z,m,X=x,Y=y):
    return slab(g,n,arc(X,Y,r,0,2*pi,144)[:-1],z,Z,m)
def pipe(g,n,p,r,m):
    data=bpy.data.curves.new(n,'CURVE')
    data.dimensions='3D';data.bevel_depth=r;data.bevel_resolution=4;data.use_fill_caps=True
    sp=data.splines.new('POLY');sp.points.add(len(p)-1)
    for q,t in zip(sp.points,p):q.co=(*t,1)
    data.materials.append(m)
    ob=bpy.data.objects.new(n,data);g.objects.link(ob)
    return ob
concrete=mat('Enclosure | concrete','cbd0d1')
edge=mat('Steel | straps','456577')
blue=mat('TK-401 | metal jacket','76afbc')
silver=mat('TK-401 | vessel','b8cdd4')
wool=mat('TK-401 | insulation','eacd92')
orange=mat('Coolant service','de792e')
gas=mat('Gas service','168282')
pale=mat('Preparation | side walls','afbdc4')
slate=mat('Base','8c9da9')
body=group('TK-401 | removable outer jacket')
bay=group('Silo | west side and base')
shell=group('Silo | removable walls')
lid=group('Silo | roof')
prep=group('Coolant preparation | shared wall')
services=group('TK-401 | floor connections')
up=group('TK-401 | top services')
steel=group('TK-401 | bare tank')
partial=group('TK-401 | volume cross section')
inside=group('TK-401 | section through wall')
front=arc(x,y,ro,a0,a1)
poly=front+arc(0,0,21,junction,theta)
slab(bay,'Silo base',poly,F-.35,F,slate)
slab(lid,'Silo roof',poly,roof,roof+.25,concrete)
s,e=poly[-1],poly[0]
delta=(-.35*sin(theta),.35*cos(theta))
slab(shell,'Tangent wall',[s,e,(e[0]+delta[0],e[1]+delta[1]),(s[0]+delta[0],s[1]+delta[1])],F,roof,concrete)
door=math.asin(.8/ri)
ring(shell,'East wall',ri,ro,F,roof,concrete,a0,-door)
ring(shell,'Entry header',ri,ro,F+2.5,roof,concrete,-door,door)
ring(bay,'Curved partition',ri,ro,F,roof,concrete,door,a1)
block(bay,'Common wall above process rooms',12.65,13,math.sqrt(21**2-13**2),front[-1][1],F+5,roof,concrete)
east=x+ro
cp=arc(x,y,ro,a1,0)+[(east,36.5),(13,36.5)]
slab(prep,'Preparation floor',cp,F-.35,F,slate)
slab(lid,'Preparation roof',cp,F+5,F+5.25,pale)
block(prep,'East',east-.35,east,y,36.5,F,F+5,pale)
block(prep,'West',12.65,13,31,36.5,F,F+5,pale)
for i,(l,r,h) in enumerate([(13,16.5,0),(16.5,20.5,4.2),(20.5,east,0)]):
    block(prep,'Receiving wall '+str(i),l,r,36.15,36.5,F+h,F+5,pale)
block(prep,'Receiving apron',13,east,36.5,40.5,F-.1,F,slate)
# Access from the outside, without narrowing the original receiving doorway.
block(bay,'Entry apron',east-.04,east+2.2,y-1.1,y+1.1,F-.12,F,slate)
bare=disk(steel,'TK-401 | bare cylinder',D/2,base,top,silver)
bare['working_volume_m3']=v['TankWorking']
bare['hot_charge_m3']=v['FullDrainHot']
disk(body,'TK-401 | insulated envelope',R,base-jacket,top+jacket,blue)
for i in range(11):
    h=base+H*i/10
    ring(body,'Retaining band',R-.01,R+.055,h-.047,h+.047,edge)
for j in range(24):
    t=j*pi/12
    X,Y=x+R*cos(t),y+R*sin(t)
    pipe(body,'Jacket join',[(X,Y,base),(X,Y,top)],.013,silver)
for i in range(12):
    t=(i+.5)*pi/6
    X,Y=x+(R-.81)*cos(t),y+(R-.81)*sin(t)
    disk(services,'Foot',.34,F,F+.08,edge,X,Y)
    disk(services,'Support',.22,F+.08,base,slate,X,Y)
disk(up,'Access neck',.58,top,top+.60,edge)
disk(up,'Access plate',.70,top+.60,top+.69,silver)
for i in range(12):
    disk(up,'Access fastener',.042,top+.69,top+.76,edge,x+.61*cos(i*pi/6),y+.61*sin(i*pi/6))
for i,n in enumerate(['PT-402','TT-402','LT-401']):
    X=x+1.8
    Y=y+1.55*(i-1)
    disk(up,n+' tap',.07,top,top+.76,edge,X,Y)
    disk(up,n,.16,top+.76,top+.99,orange,X,Y)
tee=(x,y,F+.20)
block(services,'P-401 | transfer pump',20.32,20.68,13.575,14.025,F+.23,F+.57,gas,.06)
block(services,'P-401 | base',20.28,20.72,13.56,14.04,F,F+.23,edge)
paths={'L-402':[(20.5,14.025,F+.40),(20.5,14.20,F+.35),tee],
       'L-403':[(x,y+ro+1.45,F+.70),(x,y+ro+.75,F+.55),(x,y+ri-.36,F+.40),tee],
       'L-404':[tee,(x,y,base)]}
for n,p in paths.items():
    pipe(services,n+' | insulated',p,.075,orange)
    assert min(t[2] for t in p)==tee[2]
for i,n in enumerate(['V-402','V-403']):
    X,Y,Z=paths[['L-402','L-403'][i]][1]
    disk(services,n,.096,Z-.09,Z+.09,edge,X,Y)
    disk(services,n+' stem',.038,Z+.08,Z+.19,edge,X,Y)
    disk(services,n+' actuator',.095,Z+.19,Z+.32,gas,X,Y)
disk(services,'J-401',.116,tee[2]-.1,tee[2]+.1,edge)
block(services,'B-401 | preparation tie',x-.28,x+.28,y+ro+1.45,y+ro+2.05,F,F+1,gas)
riser=[(x-1.2,y,top),(x-1.2,y,top+1.5),(13.65,y,top+1.5),(13.65,y,F+1.4),(13.7,21.5,F+1.4)]
pipe(up,'G-402 | to H-401 interface',riser,.06,gas)
disk(up,'H-401 | common tee',.10,F+1.3,F+1.5,edge,13.7,21.5)
# Full charge, allowance and reserves share a single vertical scale.
r=v['TankID']/2
end_allowance=inputs['TankEndAllowance']['value']/2
z=base+end_allowance
ring(inside,'Cut metal',r,D/2,base,top,silver,0,pi)
ring(inside,'Cut insulation',D/2,R,base,top,wool,0,pi)
disk(inside,'Floor plate',D/2,base,z,silver)
for name,V,color in [('Heel',v['Heel'],'667985'),(f"Charge at {inputs['HotTemperature']['value']:g} K",v['FullDrainHot'],'2497aa'),
                    ('Inventory allowance',v['RequiredWorking']-v['FullDrainHot'],'e59c40'),
                    ('Working surplus',v['WorkingSurplus'],'a2cfb7')]:
    Z=z+V/(pi*r*r)
    slab(partial,name,arc(x,y,r,0,pi),z,Z,mat(name,color))
    z=Z
assert abs(z+v['Freeboard']/(pi*r*r)-top+end_allowance)<1e-5
checks=dict(tank_center_m=[x,y],bare_diameter_m=D,bare_height_m=H,insulated_od_m=2*R,
            clearance_to_drum_m=math.hypot(x,y)-21-R-.055,clearance_to_west_m=x-13-R-.055,
            clearance_to_arc_m=ri-R-.055,roof_above_gas_m=roof-top-1.56,
            tee_above_floor_m=tee[2]-F,working_m3=v['TankWorking'],surplus_m3=v['WorkingSurplus'])
# Check jacket to floor equipment and make sure pipes miss the support feet.
assert math.hypot(20.5-x,14.2-y)-.095>R
assert math.hypot(20.5-x,14.025-y)-.18>R
from mathutils.geometry import intersect_point_line
for j in range(12):
    t=(j+.5)*pi/6
    foot=Vector((x+(R-.81)*cos(t),y+(R-.81)*sin(t)))
    for points in list(paths.values())[:2]:
        for u,w in zip(points,points[1:]):
            start,end=Vector(u[:2]),Vector(w[:2])
            _,f=intersect_point_line(foot,start,end)
            assert (start.lerp(end,max(0,min(f,1)))-foot).length>.34+.075
assert min(value for key,value in checks.items() if 'clearance' in key or 'roof' in key)>.60
(out/'layout.json').write_text(json.dumps(checks,indent=2)+'\n')
unit=[bay,prep,body,up,services]
view('01 TK-401 | open silo','silo',unit,(x,y+3,-.1),(1,-.43,.41),36,1640,1940)
view('02 TK-401 | plan','plan',unit+[shell],(x,26,0),(0,0,1),34,1800,1860)
view('03 TK-401 | inventory','volume',[inside,partial],(x,y,-.20),(0,-1,.17),22,1750,1400)
view('04 TK-401 | connections','connections',[services],(x,y+1,F+.8),(.81,-.38,1.32),24)
view('05 TK-401 | preparation and storage','preparation',unit+[shell],(x,26,-.7),(-.52,1,.82),47,1480,1900)
view('06 TK-401 | closed silo','closed',unit+[shell,lid],(x,26,-.7),(1,.56,.55),51)
view('07 TK-401 | bare vessel','bare',[steel,services,up],(x,y,-.20),(1,-.5,.42),36,1680,1800)
win.scene=shots[0][0]
for sc in list(bpy.data.scenes):
    if sc not in [q for q,_ in shots]:bpy.data.scenes.remove(sc)
bpy.data.orphans_purge(do_recursive=True)
assert not bpy.data.libraries and len(bpy.data.scenes)==7
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(x,y,-.1);sp.region_3d.view_distance=34
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not args.quick:
    bpy.context.preferences.filepaths.save_version=0
    save_model(out/'WISTR-coolant-storage.blend', args.detail, intermediate=True)
if not args.build_only:
    for sc,key in shots:
        if args.quick:
            sc.render.resolution_percentage=32
            sc.display.render_aa='FXAA'
        win.scene=sc
        sc.render.filepath=str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
