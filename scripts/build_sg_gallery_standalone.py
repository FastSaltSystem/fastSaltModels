"""Build the independent six-bank gallery. Coordinates are in the installed frame."""
from pathlib import Path
import argparse
import json
import sys
import bpy
from mathutils import Matrix, Vector

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/'scripts'), str(root/'src')]
from sg_bank_geometry import standalone_geometry
from textual_graphics.blender_detail import add_detail_argument, save_model

import numpy as np
from math import pi
from sg_components import load, clone, group, instance, mat, block
from sg_row import stations, pipe
from sg_gallery_frame import links_and_panels, underframe
from sg_gallery_services import headers, takeoffs, salt_tie, ease

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build-only',action='store_true')
add_detail_argument(parser)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out=root/'outputs/sg-gallery-standalone'
out.mkdir(parents=True,exist_ok=True)
dest=out/'WISTR-standalone-gallery.blend'
generator=root/'outputs/sg-bank-d096/WISTR-bank-D096-full.blend'
bpy.ops.wm.open_mainfile(filepath=str(generator),load_ui=False)
import sg_gallery_air as air
D=bpy.data
win=bpy.context.window
C=D.collections
bank_geometry=standalone_geometry(D)
bank=C['X2 | Generator with headers and covers']
localgas=C['D096 | Intermodule gas connections']
unit=C['Source | five-section module']
lower=C['D096 | Welded secondary and removable lower salt covers']
upper=C['D096 | Upper salt covers and side collector']
repeats=C['A | Ten complete modules']
assert sorted(round(o.location.y,5) for o in repeats.objects)==[round(x,5) for x in stations]
sources=load(root/'outputs/sg-repeat/sg-repeat.blend',('Gas | AC-','Gas | G-'))
assert len(sources)==2 and sum(len(g.objects) for g in sources)==15
shots=[]
def view(title,key,groups,point,eye,width,h=1360,w=2080):
    sc=bpy.data.scenes.new(title)
    win.scene=sc;sc.name=title
    for g in groups:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    sc.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*300
    if eye.z!=1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.clip_end=800
    cam.data.sensor_fit='HORIZONTAL'
    sc.camera=cam
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new(key);sc.world.color=(.91,.94,.97)
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='SCREEN';sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.filepath='//'+key+'.png';sc.render.image_settings.file_format='PNG'
    shots.append((sc,key))

def bounds(obj):
    return [(min(a), max(a)) for a in zip(*(obj.matrix_basis @ v.co for v in obj.data.vertices))]

tags='A1 A2 B1 B2 C1 C2'.split()
rows={tag:round((2.5-i)*6.4,2) for i,tag in enumerate(tags)}
cx,z0=-38.8692,-6.21
west,east=cx-11.8,cx+11.8

def place(g,label,source,y):
    ob=instance(g,label,source,(cx,y,z0))
    ob.rotation_euler.z=pi/2
    return ob

portal,panels=links_and_panels()
full,steel=underframe(C['07 | Base rails and risers'])
allframes=group('Gallery | six open frames')
common,trunk,loops=headers()
deck=air.access(rows)
inlet=air.supply()
ducts=air.exhaust(rows)
stack=air.stack()
building=air.building()
braces=group('Structure | fifteen transverse frames')
shell=group('Jackets | end returns and top seals')
grey=mat('Jacket edging','819aaa')
case=mat('End cassettes','b8cbd4')
dark=mat('Bands','3d5161')
steam=mat('Module steam','af6190')
feed=mat('Module feedwater','409bcb')
for side in (-1,1):
    block(shell,'Collector ledge',*sorted([side*.792,side*.84]),-11.8,11.8,14.48,14.55,grey,.005)
    a,b=sorted([side*11.80,side*12.256])
    # -Y faces the reactor and +Y faces the turbine hall.
    block(shell,'Crown end',-1.24,1.24,a,b,3.18,14.30,case)
    gap=.065 if side==-1 else 0
    for sign in (-1,1):
        block(shell,'Crown return',*sorted([sign*gap,sign*1.24]),a,b,14.30,14.55,grey,.005)
    if side==-1:
        block(shell,'Salt end apron',-2.6,2.6,a,b,-.79,1.56,case)
        block(shell,'Salt end transom',-2.6,2.6,a,b,2.66,3.18,grey,.005)
        block(shell,'Salt end center',-1.10,1.10,a,b,1.56,2.66,case)
        for sign in (-1,1):
            block(shell,'Salt end jamb',*sorted([sign*2.20,sign*2.60]),a,b,1.56,2.66,grey,.003)
    else:
        block(shell,'West end',-2.60,2.60,a,b,.05,3.18,case)
        block(shell,'Steam and water divider',-1.35,1.35,a,b,-.79,.05,case)
        for sign in (-1,1):
            block(shell,'West edge',*sorted([sign*2.24,sign*2.60]),a,b,-.79,.05,grey)


# The constant-bore branch envelopes land on parallel low-level collecting pipes.
# Each pair leaves the turbine end between the deck and the lower salt fittings.
utility=group('Secondary | twenty branch pairs per bank')
for sign,label,z,r,R,m in [(1,'Steam',-.609,.058,.335,steam),(-1,'Feedwater',-.569,.045,.255,feed)]:
    pipe(utility,label+' | longitudinal header',[(sign*1.84,y,-.40) for y in (-11.30,11.80)],R,m)
    pipe(utility,label+' | blind end',[(sign*1.84,y,-.40) for y in (-11.32,-11.30)],R+.008,dark)
    for j,q in enumerate(stations):
        for offset in (-.2214,.2214):
            path=[(sign*(1.45+.39*t),q+offset,z+(-.40-z)*ease(t)) for t in np.linspace(0,1,12)]
            pipe(utility,label+' | module %02d'%(j+1),path,r,m,(0,1,0))
        for s in (-1,1):
            block(utility,label+' seat',sign*1.84-.18,sign*1.84+.18,q+s*.80-.045,q+s*.80+.045,-.79,-.40-R+.058,dark,.006)
racks=group('Secondary | twelve turbine transitions')
connections=group('Gas | six collector connections')
sites=[]
cases=[]

bottom=[]
test={}
def port(o,k,high,center,r):
    # Check the actual envelope vertices where each model meets the parent pipe.
    pts=[o.matrix_basis@v.co for v in o.data.vertices]
    edge=(max if high else min)(p[k] for p in pts)
    ring=[p for p in pts if abs(p[k]-edge)<.00002]
    assert len(ring)>=8,(o.name,len(ring))
    mid=Vector([(min(v)+max(v))/2 for v in zip(*ring)])
    err=max((mid-Vector(center)).length,abs(max((p-mid).length for p in ring)-r))
    assert err<.00015,(o.name,mid,center,err)
    return err
def get(g,n):
    return next(o for o in g.objects if o.name.startswith(n))
for tag,y in rows.items():
    bare=group(tag+' | ten modules and salt headers')
    dressed=group(tag+' | removable insulation')
    low=group(tag+' | steam and feedwater')
    place(bare,tag+' bank',bank,y)
    place(dressed,tag+' side panels',panels,y)
    place(dressed,tag+' ends',shell,y)
    place(low,tag+' takeoffs',utility,y)
    sites.append(bare)
    cases.append(dressed)
    bottom.append(low)
    if y<16:place(braces,tag+' north link',portal,y)
    g=loops['ABC'.index(tag[0])]
    place(allframes,tag+' | Gallery | six open frames',full,y)
    takeoffs(tag,y,west,trunk,racks)
    for hot in (True,False):
        salt_tie(g,tag,y,hot)
    for sign,key,service,R,r in [(1,'hot','steam',.6775,.335),(-1,'cold','water',.4375,.255)]:
        obj=get(g,tag+' '+key+' tie')
        test[tag+' '+key]=port(obj,0,False,(cx+11.65,y+sign*1.65,z0+2.11),.525)
        srcpipe=get(trunk,tag+' '+service)
        test[tag+' '+service]=port(srcpipe,0,True,(-52.8792,y+sign*.73,-5.45),R)
        transition=get(racks,tag+' | '+service+' transition')
        test[tag+' '+service+' transition']=port(transition,0,False,(-52.8792,y+sign*.73,-5.45),R)
        test[tag+' '+service+' low end']=port(transition,0,True,(west,y+sign*1.84,-6.61),r)
        assert bounds(transition)[2][0]>-7
    ob=D.objects[tag+' bank']
    for obj in localgas.objects:
        clone(connections,obj,name=tag+' | '+obj.name).matrix_basis=ob.matrix_basis@obj.matrix_basis
    to_gallery=Matrix.Translation((-38.2892,y-.665,-6.21))@Matrix.Rotation(pi/2,4,'Z')@Matrix.Translation((0,-1.854,3.027))
    for source in sources:
        for obj in source.objects:
            name=obj.name.replace('101A','10'+str('ABC'.index(tag[0])+1)+'AB'[int(tag[1])-1])
            cp=clone(connections,obj,name=tag+' gas | '+name)
            cp.matrix_basis=to_gallery@obj.matrix_basis
            if 'inlet elbow' in name:
                cp.location.z+=.12
            if 'to bottom of AC-' in name:
                cp.data=cp.data.copy()
                for v in cp.data.vertices:
                    if (cp.matrix_basis@v.co).z<8.294:v.co.z+=.12
                cp.data.update()
    elbow=next(o for o in connections.objects if o.name.startswith(tag+' gas') and 'inlet elbow' in o.name)
    test[tag+' gas']=port(elbow,0,False,(-26.8192,y-.665,8.283),.025)

for tag,y in rows.items():
    rail=get(ducts[0],tag+' | seating rail')
    a,_,b=bounds(rail)
    assert abs(a[0]-west)<.001 and abs(a[1]-east)<.001 and abs(b[0]-8.34)<.001
    assert abs(bounds(get(ducts[0],tag+' | rim ends'))[2][1]-9.4236)<.001
    assert len([o for o in connections.objects if o.name.startswith(tag+' gas') and 'branch to H-401' in o.name])==1
assert len(portal.objects)*len(braces.objects)==15
assert len([o for o in utility.objects if ' | module' in o.name])==40
banks=[D.objects[t+' bank'] for t in tags]
gas=connections
header=upper.children['J | Fixed side header and saddles']
pipe=next(o for o in header.objects if 'fixed side header' in o.name)
side_offset,_,new_height=[sum(a)/2 for a in bounds(pipe)]
notch=[o for o in shell.objects if o.name.startswith('Crown return') and bounds(o)[1][0]<-11.8]
for o in notch:
    for v in o.data.vertices:
        if abs(v.co.x)<.07:v.co.x+=side_offset
    o.data.update()

services=loops+bottom+[racks,trunk,gas,common]
inside=sites+[braces,allframes]+services
installed=inside+cases+[deck]+inlet+ducts
from sg_gallery_views import cutaways
cutaways(view,rows,cx,z0,place,installed,installed+building+stack)
view('16 | Six generators','generators',inside,(-38,0,1),(1,-.46,.48),70)
view('17 | Gallery piping','piping',services,(-38,0,0),(-.58,-1,.76),70)
view('18 | Air path','air',inlet+ducts+stack,(-38,1,11),(1,-.4,.31),87)
for sc in list(D.scenes):
    if sc not in [s for s,_ in shots]:D.scenes.remove(sc)
D.orphans_purge(do_recursive=True)
from sg_gallery_checks import check_gallery
comparison,blocked,pipes,sides,crowns,travel_count=check_gallery(out,bank_geometry)

win.scene=D.scenes['10 | Installed gallery']
assert len(gas.objects)==156 and len(test)==54
assert all(o.library is None and (not o.data or not o.data.library) for o in D.objects)

for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        sp = area.spaces.active
        sp.use_local_camera = False
        sp.camera = win.scene.camera
        sp.region_3d.view_camera_zoom = 0
        sp.overlay.show_overlays = False
        sp.shading.color_type = 'MATERIAL'
        sp.shading.studio_light = 'paint.sl'
        sp.region_3d.view_location = (-38,0,1)
        sp.region_3d.view_distance = 65
        sp.region_3d.view_rotation = win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective = 'CAMERA'
bpy.context.preferences.filepaths.save_version = 0
export = save_model(dest, args.detail, intermediate=True)
modules=len(banks)*len(repeats.objects)
checks=dict(banks=comparison,modules=modules,sections=modules*len(C['08 | Five tube sections'].objects),
            generator_centres_y_m=rows,bank_center_x_m=cx,bank_datum_z_m=z0,
            port_errors_m=test,max_port_error_mm=1000*max(test.values()),plug_positions=travel_count,
            interferences=dict(plugs=blocked,gas=pipes,lower=sides,upper=crowns),export=export)
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
if not args.build_only:
    for scene,key in shots:
        win.scene=scene
        scene.render.filepath=str(out/(key+'.png'))
        bpy.ops.render.render(write_still=True)
