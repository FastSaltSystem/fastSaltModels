"""Install six ten-module generators in the TK-401 site. See docs/sg-modular-gallery.md."""
import sys, json
import numpy as np
from pathlib import Path
from math import cos, sin, sqrt, pi
import bpy
from mathutils import Vector, Matrix


src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
out=src/('sg-modular-gallery-quick' if quick else 'sg-modular-gallery')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'coolant-storage/WISTR-coolant-storage.blend'),load_ui=False)
win=bpy.context.window
def col(name):
    return bpy.data.collections[name]
def group(n):
    return bpy.data.collections.new(n)
def clone(c,o,delta=(0,0,0),name=None):
    a=o.copy();c.objects.link(a)
    if name:a.name=name
    a.location+=Vector(delta)
    return a
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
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
def instance(g,label,src,point):
    o=bpy.data.objects.new(label,None);g.objects.link(o)
    o.instance_type='COLLECTION';o.instance_collection=src;o.location=point;o.empty_display_size=.05
    return o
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

def append(path,*names):
    with bpy.data.libraries.load(str(src/path),link=False) as (avail,load):
        assert set(names)<=set(avail.collections),names
        load.collections=list(names)
    return load.collections

def adjust(o,fn):
    if o.type!='MESH':return
    trans=o.matrix_basis.copy()
    rev=trans.inverted()
    if o.data.users>1:o.data=o.data.copy()
    for v in o.data.vertices:
        v.co=rev@Vector(fn(*(trans@v.co)))
    o.data.update()

def pipe(g,name,points,r,m,ref=(0,0,1)):
    """Continuous outside envelope. The branch junctions are schematic."""
    pts=list(map(Vector,points))
    nr=36
    verts=[]
    faces=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        if i==0 or i==len(pts)-1:
            t=Vector([round(c) if abs(c-round(c))<.045 else c for c in t]).normalized()
        u=t.cross(Vector(ref)).normalized()
        v=t.cross(u)
        R=r[i] if isinstance(r,list) else r
        for k in range(nr):
            a=2*pi*k/nr
            verts.append(p+float(R)*(u*cos(a)+v*sin(a)))
            if i:
                l=(i-1)*nr+k
                j=(i-1)*nr+(k+1)%nr
                faces.append((l,j,j+nr,l+nr))
    faces.extend([tuple(reversed(range(nr))),tuple(range(len(verts)-nr,len(verts)))])
    o=geom(g,name,verts,faces,m)
    for f in list(o.data.polygons)[:-2]:f.use_smooth=True
    return o

def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)

context=list(next(sc for sc in bpy.data.scenes if sc.name.startswith('05 TK-401')).collection.children)
context=context[context.index(col('Current vessel, well, catwalk and fixed services')):]
deck,plenum=[col('Annex | '+k) for k in ('deck and access','shared air plenum')]
inlet=[plenum,col('SG air | Three supply fans'),col('SG air | South louvres')]
ducts=[col('Air | '+k) for k in ('six collectors','three trunks','seams and sleeve trims','three tapered adapters')]
stack=[col('SG air | Open flues'),col('SG air | Stack enclosure')]
loops=[col('Loop '+k+' | new connections') for k in 'ABC']
salt=loops+[col('Circulation pumps | existing locations')]
trunk=col('Pipes | steam and feedwater')
common=col('Coolant gas | H-401')
crane,walls=append('sg-wool-panels/WISTR-wool-panels.blend','Gallery | overhead crane and columns','Gallery | walls and roof')
hall,hull=append('sg-gallery-counterflow/WISTR-gallery-counterflow.blend','Turbine hall | machinery and piping','Site | turbine exterior')
panels,=append('sg-ten/WISTR-ten-module.blend','K | Removable side panel envelopes')
bank,portal=append('sg-upper-tees/WISTR-upper-tees.blend','X2 | Generator with headers and covers','J | Three braced bays across A and B')
modules=next(c for c in bank.children_recursive if c.name.startswith('A | Ten complete'))
unit=modules.objects[0].instance_collection
crown=next(c for c in unit.children if c.name.startswith('06 |'))
stop,=[o for o in crown.objects if o.name.startswith('Closed far end')]
crown.objects.unlink(stop)
stations=sorted(round(o.location.y,5) for o in modules.objects)
assert stations==[round((j-4.5)*2.36,5) for j in range(10)]
assert len(portal.objects)==3
print('Loaded banks and site',flush=True)
tags='A1 A2 B1 B2 C1 C2'.split()
rows={tag:round((2.5-i)*6.4,2) for i,tag in enumerate(tags)}
cx,z0=-38.8692,-6.21
west,east=cx-11.8,cx+11.8

def place(g,label,source,y):
    ob=instance(g,label,source,(cx,y,z0))
    ob.rotation_euler.z=pi/2
    return ob

# Preserve all external interfaces and fit the new seats to the existing deck elevation.
floor=group('Inlets | twin slots with open dampers')
braces=group('Structure | fifteen transverse frames')
shell=group('Jackets | end returns and top seals')
air=mat('Damper blades','4c8794')
grey=mat('Jacket edging','819aaa')
case=mat('End cassettes','b8cbd4')
jade=mat('Gas connections','228565')
dark=mat('Bands','3d5161')
steam=mat('Module steam','af6190')
feed=mat('Module feedwater','409bcb')
def stretch(x,y,z):
    a=np.interp(x,[-57.6592,-49.2892,-49.2392,-27.5392,-27.4892,-26.9292],
                [-57.6592,west+.05,west+.10,east-.10,east-.05,-26.9292])
    return (a if -57.66<x<-26.9291 else x,y,z)
for o in deck.objects:
    if bounds(o)[0][0]<-27.1:adjust(o,stretch)
for o in plenum.objects:
    adjust(o,lambda x,y,z:(x+(-1.33 if x<-49 else .37 if x>-27.5 else 0),y,z))
block(plenum,'East plenum return',-27.78,-27.0492,-21.87,-21.61,-8.82,-7.4,grey)
for o in ducts[0].objects:
    def hood(x,y,z):
        tx=np.interp(x,[-49.3592,-42,-29,-27.2192],[west,-42,-29,east])
        return tx,y,z+.14*max(0,min(1,(9.1736-z)/.9336))
    adjust(o,hood)
for o in common.objects:o.location.z+=.14
for g in loops:
    for o in g.objects:
        if o.name[:2] not in tags or ' tie' not in o.name:continue
        side=1 if 'hot' in o.name else -1
        finish=-21.75 if side==1 else -24.15
        def tie(x,y,z):
            f=1-ease((x+26.55)/(finish+26.55))
            # Carry the unjacketed section past the new end panel.
            dx=.265*min(1,max(0,(x+27.2192)/.12),max(0,(-26.6992-x)/.34))
            return x+dx,y+side*.05*f,z+.14*f
        adjust(o,tie)

# Inlet and casing components in local coordinates. The blades sit between inspection axes.
for side in (-1,1):
    lo,hi=sorted([side*.235,side*.885])
    for q in stations:
        for j in range(-2,3):
            d=q+j*.4428
            block(floor,'Open blade',lo,hi,d-.008,d+.008,-1.15,-.83,air,.002)
    for d in (lo-.005,hi+.005):
        block(floor,'Blade channel',d-.005,d+.005,-11.70,11.70,-1.19,-1.15,dark,.002)
    for q in stations[:-1]:
        block(floor,'Skirt splice',side*1.25-.005,side*1.25+.005,q+1.107,q+1.253,-.79,-.077,grey,.001)
    block(shell,'Collector ledge',*sorted([side*.792,side*.84]),-11.8,11.8,14.48,14.55,grey,.005)
    a,b=sorted([side*11.80,side*11.93])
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
under=[]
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
    base=group(tag+' | floor dampers')
    place(bare,tag+' bank',bank,y)
    place(dressed,tag+' side panels',panels,y)
    place(dressed,tag+' ends',shell,y)
    place(low,tag+' takeoffs',utility,y)
    place(base,tag+' blades',floor,y)
    sites.append(bare)
    cases.append(dressed)
    bottom.append(low)
    under.append(base)
    if y<16:place(braces,tag+' north link',portal,y)
    g=loops['ABC'.index(tag[0])]
    for sign,key,service,R,r in [(1,'hot','steam',.6775,.335),(-1,'cold','water',.4375,.255)]:
        obj=get(g,tag+' '+key+' tie')
        test[tag+' '+key]=port(obj,0,False,(cx+11.65,y+sign*1.65,z0+2.11),.525)
        srcpipe=get(trunk,tag+' '+service)
        test[tag+' '+service]=port(srcpipe,0,True,(-52.8792,y+sign*.73,-5.45),R)
        pts=[]
        radii=[]
        # Two tangent reverse arcs keep the jacket clear of the floor.
        run=2.21-.15
        step=sqrt(1.11**2+1.16**2)
        radius=(run**2+step**2)/(4*step)
        angle=2*float(np.arctan(step/run))
        pts.append((west,y+sign*1.84,-6.61))
        radii.append(r)
        for t in np.linspace(0,1,57):
            theta=min(t,1-t)*2*angle
            along=radius*sin(theta)
            f=radius*(1-cos(theta))/step
            if t>.5:along,f=run-along,1-f
            pts.append((west-.15-along,y+sign*(1.84-1.11*f),-6.61+1.16*f))
            radii.append(r+(R-r)*ease(t))
        pipe(racks,tag+' | '+service+' transition',pts,radii,srcpipe.active_material)
    old=col('Unit '+tag+' | full assembly')
    for obj in old.objects:
        n=obj.name.split(' / ')[-1]
        if n.startswith(('AC-','G-','V-')) or 'inlet elbow' in n or 'to bottom of AC-' in n:
            clone(connections,obj,(0,0,.14),tag+' gas | '+n)
    zg=z0+14.373
    def bridge(x1,x2,n,r=.025):
        pipe(connections,tag+' | '+n,[(x,y,zg) for x in (x1,x2)],r,jade)
    for a,b in zip(stations,stations[1:]):
        bridge(cx+a+1.107,cx+b-1.107,'gas jumper')
    bridge(cx-11.733,cx-11.727,'gas end',.027)
    bridge(cx+11.727,-26.8192,'gas tail')
    elbow=next(o for o in connections.objects if o.name.startswith(tag+' gas') and 'inlet elbow' in o.name)
    test[tag+' gas']=port(elbow,0,False,(-26.8192,y,zg),.025)

gas=[common,connections]
water=bottom+[racks,trunk]
installed=sites+cases+[braces,deck]+under+inlet+salt+gas+water+ducts
exposed=sites+[braces,deck]+under+inlet+salt+gas+water
print('Installed services',flush=True)


# Test mating faces against source vertices, including both sides of each repeated tee.
tees=next(c for c in unit.children if c.name.startswith('03 |'))
for sign,label,z,r in [(1,'Steam',-.609,.058),(-1,'Feedwater',-.569,.045)]:
    for pos,d in [('inner',-.2214),('outer',.2214)]:
        key=label+' '+pos
        test[key]=port(get(tees,key),0,sign>0,(sign*1.45,d,z),r)
gasline=get(crown,'L-101AG | common tube')
for sign in (-1,1):
    test['Gas segment '+str(sign)]=port(gasline,1,sign>0,(0,sign*1.107,14.373),.025)
for o in racks.objects:
    sign=1 if 'steam' in o.name else -1
    y=rows[o.name[:2]]
    test[o.name]=port(o,0,False,(-52.8792,y+sign*.73,-5.45),.6775 if sign==1 else .4375)
    assert bounds(o)[2][0]>-7
    test[o.name+' low end']=port(o,0,True,(west,y+sign*1.84,-6.61),.335 if sign==1 else .255)
rails=next(c for c in unit.children if c.name.startswith('07 |'))
assert abs(bounds(get(rails,'Central plinth'))[2][0]+z0+7)<.0001
shoes=next(c for c in unit.children if c.name.startswith('12 |'))
blades=[o for o in floor.objects if o.name.startswith('Open blade')]
assert len(blades)==100 and len(shoes.objects)==4
blade_ranges=[bounds(v)[1] for v in blades]
clearance=1.
for o in shoes.objects:
    (l,h),(a,b),_=bounds(o)
    assert .235<min(abs(l),abs(h)) and max(abs(l),abs(h))<.885
    for q in stations:
        d=min(max(q+a-hi,lo-q-b) for lo,hi in blade_ranges)
        clearance=min(clearance,d)
assert clearance>0
for tag,y in rows.items():
    rail=get(ducts[0],tag+' | seating rail')
    x,_,z=bounds(rail)
    assert abs(x[0]-west)<.001 and abs(x[1]-east)<.001 and abs(z[0]-8.34)<.001
    assert abs(bounds(get(ducts[0],tag+' | rim ends'))[2][1]-9.4236)<.001
    returns=[bounds(o) for o in deck.objects if o.name.startswith(tag+' new deck return')]
    assert len(returns)==4
    for side in (-1,1):
        pair=sorted(b[0] for b in returns if (sum(b[1])/2-y)*side>0)
        assert len(pair)==2 and abs(pair[0][1]-west-.1)<.0001 and abs(pair[1][0]-east+.1)<.0001
    assert len([o for o in connections.objects if o.name.startswith(tag+' | gas jumper')])==9
    assert len([o for o in connections.objects if o.name.startswith(tag+' gas') and 'branch to H-401' in o.name])==1
assert len([o for o in utility.objects if ' | module' in o.name])==40
assert len([o for o in crown.objects if 'Top inspection plug' in o.name])==6
assert len([o for o in crown.objects if ' | tap ' in o.name])==3
assert len([o for o in bank.all_objects if ' | Inspection plug' in o.name])==20
result=dict(scope='Interface geometry and selected envelopes only. No service, load or flow qualification.',
    generator_centres_y_m=rows,bank_center_x_m=cx,bank_datum_z_m=z0,deck_z_m=-7,
    gallery_m=[34.3592,43.5],lower_jacket_aisle_m=1.20,
    clear_floor_slots=12,slot_size_m=[23.4,.65],nominal_damper_to_plug_gap_mm=round(clearance*1000,2),
    modules=len(sites)*len(stations),sections=len(sites)*len(stations)*5,
    transverse_frames=len(portal.objects)*len(braces.objects),
    steam_branches=120,water_branches=120,gas_taps=180,gas_jumpers=54,
    top_plugs=360,lower_salt_plugs=120,underside_plugs=240,
    max_checked_face_error_mm=round(1000*max(test.values()),5),
    face_errors_mm={k:round(1000*v,5) for k,v in test.items()})
(out/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
print('Interface checks passed',flush=True)

# Hide only the upper parts in both service cutaways. These share the same source meshes.
stub=group('Module | below the bundle')
for c in unit.children:
    if c.name[:2] in ('01','02','03','04','05','07','10','11','12'):stub.children.link(c)
lower=group('Bank | below the bundle')
for c in bank.children_recursive:
    if c.name.startswith(('V1 |','V2 |','V3 |')):lower.children.link(c)
for j,q in enumerate(stations):
    instance(lower,'Lower module %02d'%(j+1),stub,(0,q,0))
stripped=group('Service views | outer banks')
for tag in ('A1','A2','C1','C2'):place(stripped,tag+' | lower',lower,rows[tag])
# In the detail views hide the upper tube sheets and blind ends as well as the tubes.
for c in list(stub.children):
    if c.name.startswith(('01 |','11 |')):
        stub.children.unlink(c)
        for o in c.objects:
            if bounds(o)[2][1]<1:stub.objects.link(o)
# Expose the turbine transitions without the salt risers above them.
secondaryOnly=group('Service view | steam and feedwater modules')
for tag in ('C1','C2'):
    for j,q in enumerate(stations):
        ob=instance(secondaryOnly,tag+' bottom %02d'%(j+1),stub,(cx-q,rows[tag],z0))
        ob.rotation_euler.z=pi/2
view('01 | Six modular steam generators','gallery',exposed+ducts,(-37,0,1),(.94,-.54,.56),66,1570)
view('02 | Installed enclosures','closed',installed,(-38,0,1.4),(-.82,-.62,.54),65)
view('03 | Three coolant loops','loops',exposed+context,(-17,2,0),(.09,-.12,1),108,1700)
view('04 | Salt branches','salt',[stripped,loops[0],deck]+bottom[:2],(-25.7,12.65,-4.1),(-.31,-.18,.99),16)
view('05 | Steam and feedwater','steam',[secondaryOnly,deck]+bottom[4:]+[racks,trunk],(-51.3,-12.7,-5.22),(.45,-.13,1),15.7)
view('06 | Module connections','taps',[sites[5],bottom[5],racks],(-47,-17,-6.12),(-.42,-1,-.47),6.5)
view('07 | Upper gas collection','gas',[sites[1]]+gas,(-28,9.6,8.42),(.52,-.91,.6),6)
view('08 | Deck openings','deck',[deck]+under+[sites[5],bottom[5]],(-46,-16,-7),(-.19,-.3,-1),6)
view('09 | Inlets and exhaust','air',inlet+ducts+stack+under+[deck,cases[0],cases[5]],(-39,1,11),(.88,-.42,.38),85,1650)
view('10 | Crane and ducts','crane',installed+[crane],(-38,0,5.8),(.45,-1,.42),76,1680)
view('11 | Whole plant','plant',installed+stack+context+[hall],(-44,1,1),(-.24,-1,.61),174)
view('12 | Gallery exterior','outside',installed+stack+context+[hall,crane,hull,walls,col('Exterior | reactor shell and dome'),col('Silo | roof')],(-44,1,2),(-.2,-1,.7),174)

win.scene=shots[0][0]
for sc in list(bpy.data.scenes):
    if sc not in [a for a,k in shots]:bpy.data.scenes.remove(sc)
bpy.data.orphans_purge(do_recursive=True)
for sc,key in shots:
    if quick:
        sc.render.resolution_percentage=32
        sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[0][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(-38,0,2);sp.region_3d.view_distance=46
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-modular-gallery.blend'),compress=True)
labels=['Open banks','Insulated','Coolant loops','Salt connections','Turbine end','Lower tees','Gas taps','Below deck','Air path','Crane','Whole plant','Exterior']
captions=[
'Looking from the reactor side. Each generator has ten modules. The three pumps serve pairs of generators. The side panels and stack are hidden.',
'Looking from the turbine hall. Steam rises to the purple header. The blue feedwater header runs along the deck.',
'The three coolant loops retain their vessel nozzles and pump locations. The steam and feedwater headers are at left. The turbine hall is hidden.',
'Pair A with the pump and tall bundles hidden. Each stepped salt header connects to its existing branch through the end of the jacket.',
'The two low headers on each bank turn up and inward to meet the steam and feedwater branches. The salt risers and vertical bundles are hidden to expose the transitions.',
'View from below the feedwater side with the deck hidden. Two branches per module join the low blue header below the circular salt inspection plugs.',
'The crossovers retain their top plugs and gas taps. Short green jumpers link the ten modules to the gas collector and H-401.',
'Looking up from the common air plenum. The two rows of inspection plugs face the open dampers on either side of the central support.',
'Three fans and adjacent louvres feed the shared plenum. Twelve deck slots supply six enclosures. The six hoods discharge through three trunks to the stack.',
'The raised crane and columns retain the existing span. The roof and stack are hidden.',
'The gallery sits between the turbine hall and the reactor, with the coolant tank at far right.',
'The gallery retains the previous exterior footprint. The supply fans are on the near side and the three flues are on the far side.']

assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Modular steam generator gallery</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Modular steam generator gallery</h1><div><a href="WISTR-modular-gallery.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Six banks · Ten modules per bank · Five sections per module · Use the arrow keys to change views.</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===(location.hash||"#gallery")));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
