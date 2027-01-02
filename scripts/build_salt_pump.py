"""Standalone vertical mixed-flow pump concept. See docs/salt-pump.md."""
from pathlib import Path
from math import pi, sin, cos, sqrt, asin, radians, atan2
import json, sys
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pump_row import circulation_source
source = circulation_source()
CIRC = source.load()
hub, tip = source.hub, source.tip
inlet = CIRC.main / 2
outlet = round(inlet + .05, 12)
reach = CIRC.outlet_reach_m
pitch = CIRC.spacer_pitch_radius_mm / 1000
foot_z = .900 + CIRC.spacer_height_mm / 1000
stud_radius = CIRC.stud_mm / 2000
stud_label = f"M{CIRC.stud_mm:g} stud"

out = Path(__file__).resolve().parents[1] / 'outputs' / 'salt-pump'
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
win = bpy.context.window
start = win.scene
groups = {}
for key, title in enumerate(['Casing and inlet', 'Stationary guide passages', 'Impeller',
                             'Hollow rotor', 'Seal and bearings', 'Pedestal', 'Motor',
                             'Graphite and gas service','Zirconia and sprung studs',
                             'Radial guides','Pedestal cooling fins','Gap insulation',
                             'Study section through one spacer']):
    for side in ['Far','Near']:
        groups[key, side] = bpy.data.collections.new(f'{key+1:02} | {title} | {side}')
def material(name, code):
    m = bpy.data.materials.new(name)
    m.diffuse_color = tuple((int(code[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
shell = material('Casing | deep teal', '197579')
edge = material('Flange | blue steel','355568')
motor = material('Motor | indigo blue','365980')
dark = material('Recess','203442')
steel = material('Machined surfaces','adbfca')
bright = material('Bearing rollers','e4eef2')
trim = material('Seal carrier','c16f3e')
rotor = material('Rotor | amber','eda33a')
bronze = material('Impeller hub','bf712b')
stator = material('Guide vanes','62b5b5')
cut = material('Casing section','8dc8c7')
shaftcut = material('Shaft section','ffcb6c')
circle = 2*pi
def part(g,side,name,verts,faces,mat,bevel=0,flat=(),section=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    obj = bpy.data.objects.new(name,mesh)
    groups[g,side].objects.link(obj)
    mesh.materials.append(mat)
    if section: mesh.materials.append(section)
    for p in mesh.polygons:
        p.use_smooth = p.index not in flat
        if section and p.index in flat: p.material_index=1
    mesh.set_sharp_from_angle(angle=radians(32))
    if bevel:
        mod=obj.modifiers.new('Edge breaks','BEVEL')
        mod.width=bevel
        mod.segments=3
        mod.harden_normals=True
    return obj

def sweep(g,side,name,rings,mat,b=0,section=None):
    count=len(rings[0])
    faces=[]
    for i in range(len(rings)-1):
        for j in range(count):
            k=(j+1)%count
            faces.append((i*count+j,i*count+k,(i+1)*count+k,(i+1)*count+j))
    caps=[len(faces),len(faces)+1]
    faces.extend([list(reversed(range(count))),list(range((len(rings)-1)*count,len(rings)*count))])
    return part(g,side,name,[v for r in rings for v in r],faces,mat,b,caps,section)

def lathe(g,name,profile,mat,b=0,section=None):
    for side,base in [('Far',0),('Near',pi)]:
        rings=[]
        for i in range(97):
            a=base+pi*i/96
            rings.append([(r*cos(a),r*sin(a),z) for r,z in profile])
        # Increasing azimuth, with profile ordered counterclockwise in r,z.
        sweep(g,side,name,[r[::-1] for r in rings],mat,b,section or mat)
def tube(g,name,ri,ro,z1,z2,m,b=0,section=None):
    return lathe(g,name,[(ri,z1),(ro,z1),(ro,z2),(ri,z2)],m,b,section)

def local(g,name,origin,rad,low,high,m,n=12,b=.002,horizontal=False):
    x,y,z=origin
    rings=[]
    for h in [low,high]:
        rings.append([(x+h,y+rad*cos(circle*i/n),z+rad*sin(circle*i/n)) if horizontal
                      else (x+rad*cos(circle*i/n),y+rad*sin(circle*i/n),z+h) for i in range(n)])
    return sweep(g,'Far' if y>=0 else 'Near',name,rings,m,b)
def bolts(g,r,z,n,size):
    for j in range(n):
        a=circle*(j+.5)/n
        p=(r*cos(a),r*sin(a),z)
        local(g,'Washer',p,size*1.22,0,size*.21,dark,24)
        local(g,'Hex head',p,size,size*.21,size,bright,6)
def radial(g,name,r1,r2,z1,z2,w,a,m,b=.004):
    rings=[]
    for z in [z1,z2]:
        rings.append([(r*cos(a)-s*sin(a),r*sin(a)+s*cos(a),z) for r,s in
                      [(r1,-w/2),(r2,-w/2),(r2,w/2),(r1,w/2)]])
    return sweep(g,'Far' if sin(a)>0 else 'Near',name,rings,m,b)

# The horizontal outlet branches from an open cylindrical shell. Trim the
# intersection by computing the nozzle root on both cylinder surfaces.
def chamber(side):
    sign=1 if side=='Far' else -1
    def point(r,y,z):
        return (sqrt(r*r-y*y),sign*y,z)
    def patch(name,grid,m,flip=False):
        n=len(grid[0])
        faces=[]
        for i in range(len(grid)-1):
            for j in range(n-1):
                s=n*i+j
                f=(s,s+1,s+n+1,s+n)
                faces.append(f[::-1] if flip!=(sign==-1) else f)
        part(0,side,name,[p for row in grid for p in row],faces,m)
    for inside,R,a in [(False,1.14,outlet),(True,1.075,inlet)]:
        theta=[-pi/2+i*pi/80 for i in range(81)]
        zz=[-.78]+[a*sin(t) for t in theta]+[.78]
        angles=[0]+[asin(a*cos(t)/R) for t in theta]+[0]
        patch('Collector wall', [[(R*cos(u+(pi-u)*j/100),sign*R*sin(u+(pi-u)*j/100),z)
                                 for j in range(101)] for u,z in zip(angles,zz)],shell,inside)
        patch('Side discharge',[[((1-f)*sqrt(R*R-(a*cos(t))**2)+f*reach,sign*a*cos(t),a*sin(t))
                                 for t in theta] for f in [0,1]],shell,inside)
    # Visible section edges of the casing and the nozzle.
    for s in (-1,1):
        patch('Cut through discharge', [[(x,0,s*z) for x,z in
                  [(1.075,.78),(1.075,inlet),(reach,inlet)]],
                  [(x,0,s*z) for x,z in [(1.14,.78),(1.14,outlet),(reach,outlet)]]],cut)
    patch('Back section', [[(-x,0,z) for x in [1.075,1.14]] for z in [-.78,.78]],cut)
    patch('Nozzle face', [[(reach,sign*a*cos(t),a*sin(t)) for t in theta]
                        for a in [inlet,outlet]],steel)
for s in ['Far','Near']:chamber(s)
tube(0,'Inlet flange',inlet,1.27,-CIRC.rise,CIRC.inlet_length_m-CIRC.rise,shell,.008,cut)
tube(0,'Collector flange',1.075,1.39,.78,.836,shell,.006,cut)
tube(0,'Casing cover',.237,1.39,.836,.9,shell,.007,cut)
bolts(0,1.291,.9,32,.043)
bolts(0,1.21,-.78,32,.038)
lathe(1,'Suction bell',[(inlet,CIRC.inlet_length_m-CIRC.rise),(.814,CIRC.inlet_length_m-CIRC.rise),(.63,-.654),(.502,-.51),
 (.446,-.395),(.431,-.258),(.400,-.258),(.403,-.412),(.46,-.55),(.578,-.685)],steel,.004)
# Contoured impeller hub and five swept blades. The eye and exit radii are
# reference dimensions. The profiles are illustrative, without blade design data.

# Shared meridional profiles for the swept blade edges and housing.
ts=[j/32 for j in range(33)]
lathe(2,'Rotor hub',[(.0001,-.37),(.08,-.352),(.136,-.285)]+[hub(t) for t in ts]+
      [(.395,.13),(CIRC.shaft_ro,.13),(CIRC.shaft_ro,-.2),(.0001,-.2)],bronze,.002)
def blade(i,guide=False):
    rings=[]
    for j in range(33):
        t=j/32
        a=circle*(i+.12)/(6 if guide else 5)
        if guide:
            a+=.34*t-.17
            ri,ro=.414+.325*t,.610+.328*t
            zi=.153+min(ri-.411,.139)*.921+max(ri-.55,0)*.598
            zo=-.12+.153*t
        else:
            a+=.93*t-.52
            ri,zi=hub(t)
            ri-=.004
            ro,zo=tip(t)
        w=(.008+.014*sin(pi*t)**.65) if guide else (.006+.017*sin(pi*t)**.6)
        row=[]
        for s in [1,-1]:
            for k in (range(9) if s==1 else reversed(range(9))):
                u=k/8
                r=ri+u*(ro-ri)
                z=zi+u*(zo-zi)
                phi=a+(.03 if guide else .235)*(u-.5)+s*w/r
                row.append((r*cos(phi),r*sin(phi),z))
        rings.append(row)
    obj=sweep(1 if guide else 2,'Far' if sin(a-.16)>0 else 'Near',
              ('Guide vane ' if guide else 'Runner blade ')+str(i+1),rings,stator if guide else rotor,.002)
    obj['index']=i+1
for j in range(5):blade(j)
for j in range(6):blade(j,True)
lathe(1,'Stationary shroud',[(.400,-.258),(.431,-.258),(.451,-.236),(.621,-.166),(.947,.014),
 (.947,.04)]+[(tip(t)[0]+.011,tip(t)[1]-.008) for t in reversed(ts)],steel,.002)
lathe(1,'Diffuser crown',[(.14,.146),(.411,.146),(.55,.274),(.744,.39),(.744,.42),
 (.54,.322),(.31,.257),(.234,.32),(.234,.836),(.14,.836)],edge,.004,steel)
tube(3,f'Cantilever shaft | {CIRC.shaft_od_mm:g} OD {CIRC.shaft_id_mm:g} ID',CIRC.shaft_ri,CIRC.shaft_ro,-.20,1.925,rotor,.002,shaftcut)
tube(3,'Shaft end closure',.0001,CIRC.shaft_ri,-.20,-.172,bronze)
tube(3,'Hub collar',CIRC.shaft_ro,.182,.13,.141,rotor,.001)

# Lower radial bearing and upper combined bearing shown as envelope races.
for i,z in enumerate([1.20,1.80]):
    label=['Lower radial','Upper radial and thrust'][i]
    tube(4,label+' inner race',CIRC.shaft_ro,.164,z-.084,z+.084,steel,.003)
    tube(4,label+' outer race',.234,.272,z-.084,z+.084,steel,.003)
    tube(4,label+' seat',.272,.388,z-.09,z+.09,edge,.004,steel)
    for j in range(16):
        a=circle*(j+.5)/16
        local(4,label+' roller',(.199*cos(a),.199*sin(a),z),.035,-.065,.065,bright,24,.004)
    for dz in [-.08,.068]:
        tube(4,'Roller cage',.166,.232,z+dz,z+dz+.012,trim,.001)
tube(4,'Thrust collar',CIRC.shaft_ro,.244,1.65,1.708,rotor,.003)
tube(4,'Thrust seat',.15,.388,1.58,1.65,steel,.003)
tube(4,'Coupling | driven',CIRC.shaft_ro,.218,1.892,1.97,rotor,.002)
tube(4,'Coupling spacer',CIRC.shaft_ro,.191,1.97,2.012,dark,.002)
tube(4,'Coupling | drive',CIRC.shaft_ro,.218,2.012,2.057,steel,.002)
tube(4,'Motor spindle',.001,CIRC.shaft_ro,1.97,2.10,steel)
tube(4,'Hollow coupling sleeve',CIRC.shaft_ri,CIRC.shaft_ro,1.925,1.97,rotor)

for key in (0,5,7,8,9,10,11,12):
    for side in ('Far','Near'):
        start.collection.children.link(groups[key,side])
bpy.context.view_layer.update()

# Stationary pedestal support. The model datum and the shaft stay fixed.
ceramic=material('Zirconia | warm ivory','fff0c6')
guide=material('Guide keys | copper tint','e28a36')
finmetal=material('Pedestal fins | turquoise','388e91')
studmetal=material('Stud and nut | nickel grey','8a9fad')
spring=material('Disc springs | dark nickel','415164')
fill=material('Microporous blanket','c4bdab')
def side_for(a):
    return 'Far' if sin(a)>0 else 'Near'

# A closed annular profile about a local vertical axis, including hollow nuts
# and conical disc springs. The review detail can show a diametral section.
def ring_at(g,name,a,profile,mat,n=48,bevel=.00035,half=False):
    x,y=pitch*cos(a),pitch*sin(a)
    rings=[]
    for i in range(n+int(half)):
        q=(pi if half else circle)*i/n
        rings.append([(x+r*cos(q),y+r*sin(q),z) for r,z in profile[::-1]])
    side=side_for(a)
    if half:return sweep(g,side,name,rings,mat,bevel,mat)
    k=len(profile)
    faces=[]
    for i in range(n):
        for j in range(k):
            z1=i*k
            z2=((i+1)%n)*k
            j2=(j+1)%k
            faces.append((z1+j,z1+j2,z2+j2,z2+j))
    return part(g,side,name,[v for ring in rings for v in ring],faces,mat,bevel)

# Fully cut reliefs in the two foot halves. Blind stud sockets are a visual
# reservation only. Keep cutters out of the saved file.
def subtract(ob,tool):
    mod=ob.modifiers.new('Clearance','BOOLEAN')
    mod.operation='DIFFERENCE'
    mod.object=tool
    mod.solver='EXACT'
    ob.modifiers.move(len(ob.modifiers)-1,0)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    assert len(ob.data.polygons)>0,ob.name
    bpy.data.objects.remove(tool,do_unlink=True)
def cyl_cut(ob,x,y,z0,z1,r):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=z1-z0,location=(x,y,(z0+z1)/2))
    subtract(ob,bpy.context.object)
def slot_cut(ob,x,y,lo,hi,a,w,d):
    # Capsule with radial travel beyond the stud diameter.
    rings=[]
    for z in (lo,hi):
        ring=[]
        for sign in (1,-1):
            for j in range(17):
                q=pi*j/16-pi/2
                u=sign*(w-d+d*cos(q))/2
                v=sign*d*sin(q)/2
                ring.append((x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z))
        rings.append(ring)
    subtract(ob,sweep(5,side_for(a),'Slot cutting tool',rings,dark))
def guide_cut(ob,a,z0,z1):
    subtract(ob,radial(5,'Guide slot tool',.376,.452,z0,z1,.121,a,dark,0))
def at(g,side,prefix):
    return next(o for o in groups[g,side].objects if o.name.startswith(prefix))

tube(5,'Pedestal foot',.266,.57,foot_z,1.078,edge,.003,steel)
tube(5,'Bearing pedestal',.388,.439,1.078,2.04,shell,.003,cut)
tube(11,'Insulation infill',.267,.568,.901,1.009,fill,.001)
angles=[circle*(j+.5)/CIRC.spacer_count for j in range(CIRC.spacer_count)]
def stack(j,a,section=False):
    g=12 if section else 8
    def ann(name,ri,ro,z0,z1,m,n=48,bev=.00035):
        return ring_at(g,f'{name} {j+1:02}',a,[(ri,z0),(ro,z0),(ro,z1),(ri,z1)],
                       m,n,bev,section)
    ann('Zirconia spacer',CIRC.spacer_id_mm/2000,CIRC.spacer_od_mm/2000,.900,foot_z,ceramic,64,.001)
    ann('Sliding washer',.013,.032,1.078,1.085,steel)
    for i in range(4):
        z=1.085+i*.006
        bottom,top=(z+.003,z) if i%2==0 else (z,z+.003)
        ring_at(g,f'Belleville {j+1:02} disc {i+1}',a,[
            (.013,bottom),(.029,top),(.029,top+.003),(.013,bottom+.003)],spring,
            48,.00024,section)
    ann('Upper washer',.013,.030,1.109,1.114,steel)
    # The six flats are external. A round bore keeps the nut concentric.
    nut=ann('Retaining nut',stud_radius+.0001,.021,1.114,1.135,studmetal,48,.0006)
    for v in nut.data.vertices:
        x,y=pitch*cos(a),pitch*sin(a)
        d=Vector((v.co.x-x,v.co.y-y))
        if d.length>.020:
            q=atan2(d.y,d.x)
            scale=cos(pi/6)/cos(q%(pi/3)-pi/6)
            v.co.x=x+d.x*scale
            v.co.y=y+d.y*scale
    nut.data.update()
    if not section:
        local(g,f'{stud_label} {j+1:02}',(pitch*cos(a),pitch*sin(a),.9),stud_radius,-.031,.243,studmetal,48,.0007)

# Round only the casing perimeter before cutting the square-bottom sockets.
for side in ('Far','Near'):
    ob=at(0,side,'Casing cover')
    bpy.context.view_layer.objects.active=ob
    bpy.ops.object.modifier_apply(modifier=ob.modifiers[0].name)
for j,a in enumerate(angles):
    side=side_for(a)
    x,y=pitch*cos(a),pitch*sin(a)
    slot_cut(at(5,side,'Pedestal foot'),x,y,1.,1.09,a,.040,.028)
    cyl_cut(at(0,side,'Casing cover'),x,y,.868,.906,.01225)
    cyl_cut(at(11,side,'Insulation infill'),x,y,.89,1.02,.041)
    stack(j,a)
stack(0,angles[0],True)

# Hollow radial keys, 60 radial x 120 tangential, 12 mm walls. The key
# rises into a 76 mm long radial pocket with 8 mm nominal travel each way.
for i in range(4):
    a=pi*(2*i+1)/4
    side=side_for(a)
    guide_cut(at(5,side,'Pedestal foot'),a,1.,1.050)
    guide_cut(at(11,side,'Insulation infill'),a,.89,1.02)
    key=radial(9,f'Radial guide {i+1}',.384,.444,.900,1.049,.120,a,guide,.0015)
    subtract(key,radial(5,'Hollow key tool',.396,.432,.89,1.06,.096,a,dark,0))
    key['radial_travel_each_way_mm']=8

# Retain a full-width spine across the three circumferential bands.
bands=[1.12,1.58,1.84]
for z in bands:
    tube(5,'Bearing support band',.439,.464,z,z+.046,edge,.002)
def rib(g,label,a,width,m):
    prof=[(.4385,1.078),(.475,1.078),(.475,2.),(.4385,2.)]
    for z in reversed(bands):
        prof.extend([(.4385,z+.046),(.4635,z+.046),(.4635,z),(.4385,z)])
    rings=[[(r*cos(a)-s*sin(a),r*sin(a)+s*cos(a),z) for r,z in prof]
           for s in (width/2,-width/2)]
    return sweep(g,side_for(a),label,rings,m,min(.00065,width/8))
for i in range(12):
    rib(5,'Pedestal rib',circle*(i+.5)/12,.036,shell)
    for j in range(8):
        a=circle*i/12+radians(3*(j-3.5))
        rib(10,f'Cooling fin {i*8+j+1:02}',a,.004,finmetal)

tube(5,'Motor mounting flange',.296,.988,2.04,2.10,edge,.006,steel)
tube(5,'Motor flange shoulder',.439,.677,2.0,2.04,edge,.005)
lathe(6,'Lower motor bell',[(.001,2.10),(.99,2.10),(.99,2.17),(.906,2.17),
 (.906,2.34),(1.036,2.46),(.001,2.46)],motor,.012)
tube(6,'Motor stator envelope',.001,1.048,2.46,4.858,motor,.008)
for j in range(72):
    radial(6,'Motor cooling rib',1.04,1.137,2.54,4.789,.036,circle*(j+.5)/72,motor,.009)
for z in [2.46,4.81]:
    tube(6,'Motor end band',1.038,1.16,z,z+.067,edge,.007)
tube(6,'Fan housing',.001,1.087,4.858,5.19,motor,.015)
tube(6,'Fan cover',.001,1.03,5.19,5.30,edge,.012)
tube(6,'Fan inlet',.001,.896,5.30,5.32,dark,.006)
for i in range(9):
    tube(6,'Guard',.094*i+.038,.094*i+.06,5.32,5.348,steel,.004)
for i in range(12):
    radial(6,'Guard spoke',.01,.923,5.348,5.36,.018,circle*(i+.5)/12,edge)
radial(6,'Motor terminal box',1.02,1.375,3.07,3.84,.68,pi,motor,.032)
radial(6,'Terminal cover',1.34,1.40,3.055,3.855,.704,pi,edge,.015)
bolts(6,.955,2.17,28,.028)

# The two stubs are sectioned at Y=0 with the original pump. All dimensions
# of the bushing, collection lip and connections are visual allowances.
graphite = material('Graphite | split bushing', '30323c')
supply = material('Nitrogen | supply', '1687d9')
leak = material('Gas | leakage return', '9540be')
supply_cut = material('Section | supply', '57b6fd')
return_cut = material('Section | return', 'cf91f1')
services = [
    ('Gas supply', -1, .938, supply, supply_cut, 'Coolant nitrogen makeup'),
    ('Leakage return', 1, 1.046, leak, return_cut, 'Coolant gas treatment'),
]

# Recesses in the stationary cartridge on either side of the primary bushing.
tube(7,'Thermal break envelope',.140,.237,.836,.909,dark,.001)
tube(7,'Supply chamber wall',.181,.237,.909,.962,trim,.001)
tube(7,'Graphite bushing',.126,.166,.962,1.014,graphite,.001)
tube(7,'Graphite retainer',.166,.237,.962,1.014,steel,.001)
tube(7,'Leakage chamber wall',.181,.237,1.014,1.076,trim,.001)
tube(7,'Collection lip',.129,.237,1.076,1.096,steel,.001)
tube(7,'Cartridge flange',.237,.261,.971,1.005,edge,.002)

def bore(label, sign, z, radius, wall):
    # Cut the actual two half meshes so the channels stay visible when orbited.
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=radius,depth=.56,
        location=(sign*.36,0,z),rotation=(0,pi/2,0))
    tool=bpy.context.object
    from mathutils import Matrix
    tool.data.transform(Matrix.Rotation(pi/64,4,"Z"))
    for side in ('Far','Near'):
        obj=next(o for group in (5,7,11) for o in groups[group,side].objects
                 if o.name.startswith(wall))
        for v in obj.data.vertices:
            if abs(v.co.y)<1e-8: v.co.y=0
        obj.data.update()
        op=obj.modifiers.new(label+' opening','BOOLEAN')
        op.object=tool
        op.operation='DIFFERENCE'
        op.solver='EXACT'
        obj.modifiers.move(len(obj.modifiers)-1,0)
        bpy.context.view_layer.objects.active=obj
        bpy.ops.object.modifier_apply(modifier=op.name)
        assert len(obj.data.vertices)>380
    bpy.data.objects.remove(tool,do_unlink=True)

def sleeve_x(label,sign,z,profile,m,section,n=40):
    # Meridian coordinates are distance outboard and radius. A separate ring
    # profile is used for each union, leaving the gas passage open throughout.
    for side,offset in [('Far',-pi/2),('Near',pi/2)]:
        rings=[]
        for j in range(n+1):
            a=offset+pi*j/n
            ring=[(sign*x,r*cos(a),z+r*sin(a)) for x,r in profile]
            rings.append(ring if sign>0 else ring[::-1])
        ob=sweep(7,side,label,rings,m,0,section)
        ob['service']=label.split(' | ')[0]

for label,sign,z,m,section,service in services:
    bore(label,sign,z,.009,'Supply chamber wall' if sign<0 else 'Leakage chamber wall')
    bore(label,sign,z,.016,'Insulation infill' if sign<0 else 'Pedestal foot')
    sleeve_x(label+' | tube',sign,z,[(.2365,.009),(.765,.009),(.765,.0125),(.2365,.0125)],m,section)
    for name,x1,x2,r,finish in [
            ('Boss',.2365,.260,.019,steel),
            ('Ferrule',.604,.637,.018,m),
            ('Tail',.703,.732,.019,m),
            ('End ring',.747,.763,.015,steel)]:
        sleeve_x(label+' | '+name,sign,z,[(x1,.0125),(x2,.0125),(x2,r-.002),
                 (x2-.002,r),(x1+.002,r),(x1,r-.002)],finish,section)
    sleeve_x(label+' | union',sign,z,[(.637,.0125),(.703,.0125),(.703,.021),(.698,.026),
             (.642,.026),(.637,.021)],steel,steel,3)
    for side in ('Far','Near'):
        tube_ob=next(o for o in groups[7,side].objects if o.name.startswith(label+' | tube'))
        tube_ob['external_connection']=service
        tube_ob['direction']='in' if sign<0 else 'out'
        tube_ob['OD_mm_illustrative']=25
        tube_ob['end_m']=(sign*.765,0,z)


# All scenes share the component meshes. A near half may be hidden without
# cutting the blades. The side outlet faces local +X and the inlet faces -Z.
shots=[]
def view(key,title,hide,omit,point,eye,width,w,h):
    scene=bpy.data.scenes.new('%02d | %s'%(len(shots)+1,title))
    win.scene=scene
    if 5 in omit:omit=omit+[8,9,10,11]
    if 5 in hide:hide=hide+[8,9,10,11]
    for (k,side),c in groups.items():
        if k==12 or (k==11 and key not in ('section','assembled','shaft','insulated')):continue
        if k not in omit and (side=='Far' or k not in hide):
            scene.collection.children.link(c)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    scene.collection.objects.link(cam)
    v=Vector(eye).normalized()
    cam.location=Vector(point)+v*32
    cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.ortho_scale=width
    scene.camera=cam
    scene.unit_settings.system='METRIC'
    scene.render.engine='BLENDER_WORKBENCH'
    scene.view_settings.view_transform='Standard'
    scene.world=bpy.data.worlds.new(key)
    scene.world.color=(.90,.935,.96)
    sh=scene.display.shading
    sh.light='STUDIO'
    sh.color_type='MATERIAL'
    sh.studio_light='paint.sl'
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.12
    sh.curvature_valley_factor=1.28
    sh.cavity_ridge_factor=.4
    sh.cavity_valley_factor=.9
    scene.display.render_aa='8'
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    shots.append((scene,key,title))
view('section','Pump section and bearings',[0,1,2,3,4,5,7],[6],(0,0,.57),(.22,-1,.142),3.75,1640,1560)
view('assembled','Complete drive and casing',[],[],(0,0,2.21),(.58,-1,.28),4.58,1240,2030)
view('runner','Impeller and diffuser',[0,1],[4,5,6,7],(0,0,-.034),(.28,-1,-.31),2.56,1800,1120)
view('shaft','Cantilever and bearing detail',[3,4,5,7],[0,1,2,6],(0,0,1.495),(.16,-1,.07),1.76,1750,1460)
view('rotor','Removed rotor and open bore',[],[0,1,4,5,6,7],(0,0,.77),(.51,-1,.64),1.95,1360,1870)
view('impeller','Five swept blades',[],[0,1,3,4,5,6,7],(0,0,-.09),(.4,-1,-1.34),1.47,1600,1350)
view('seal','Graphite seal and gas connections',[3,7],[0,1,2,4,5,6],
     (0,0,.995),(0,-1,0),1.69,2180,830)
# Camera-facing labels belong only to the new section scene.
legend=bpy.data.collections.new('14 | Service labels')
shots[-1][0].collection.children.link(legend)
def note(text,x,z,size,color):
    data=bpy.data.curves.new(text,'FONT')
    data.body=text
    data.size=size
    data.align_x='CENTER'
    data.align_y='CENTER'
    data.materials.append(color)
    ob=bpy.data.objects.new(text,data)
    legend.objects.link(ob)
    ob.location=(x,-.32,z)
    ob.rotation_euler.x=pi/2
def path(name,pts,m):
    data=bpy.data.curves.new(name,'CURVE')
    data.dimensions='3D'
    data.bevel_depth=.002
    line=data.splines.new('POLY')
    line.points.add(len(pts)-1)
    for p,(x,z) in zip(line.points,pts):
        p.co=(x,-.31,z,1)
    data.materials.append(m)
    ob=bpy.data.objects.new(name,data)
    legend.objects.link(ob)
def arrow(name,x,z,m):
    path(name,[(x-.105,z),(x+.105,z)],m)
    path(name,[(x+.083,z+.012),(x+.105,z),(x+.083,z-.012)],m)
note('Nitrogen supply',-.535,1.084,.056,supply)
note('To gas cushion',-.535,1.03,.037,dark)
arrow('Makeup direction',-.522,.99,supply)
note('Leakage return',.525,1.19,.056,leak)
note('To coolant gas treatment',.536,1.136,.037,dark)
arrow('Return direction',.521,1.098,leak)
note('Graphite bushing',.524,.859,.049,graphite)
path('Bushing leader',[(.145,.988),(.264,.859),(.321,.859)],graphite)
note('Hollow shaft',-.522,.826,.046,dark)
path('Rotor leader',[(-.10,.785),(-.257,.826),(-.366,.826)],dark)
view('ports','Pedestal and gas unions',[],[1,2,6],(0,0,1.042),(.28,-1,.33),1.925,1800,1010)
view('cartridge','Gas passages at the shaft',[3,7],[0,1,2,4,5,6],
     (0,0,.979),(.08,-1,.09),.584,1600,1020)


view('pedestal','Pedestal and thermal break',[],[1,2,6],(0,0,1.48),(.32,-1,.178),2.27,1890,1510)
view('spacers','Zirconia and disc springs',[],[1,2,6],(0,-.444,1.031),(.43,-1,.225),.913,1820,1050)
view('keys','Support layout from above',[],[1,2,3,4,6],(0,0,.972),(0,0,1),1.68,1770,1430)
plan=shots[-1][0]
plan.camera.rotation_euler=(0,0,0)
for side in ['Far','Near']:
    for g in (5,8,10):plan.collection.children.unlink(groups[g,side])
planpads=bpy.data.collections.new('15 | Exposed pads and anchors')
plan.collection.children.link(planpads)
for side in ('Far','Near'):
    for o in groups[8,side].objects:
        if o.name.startswith(('Zirconia spacer',stud_label)):planpads.objects.link(o)
view('insulated','Insulated pedestal section',[0,3,4,5,7],[1,2,6],(0,0,1.114),(.15,-1,.22),1.83,1890,962)
a=angles[0]
view('spring','Spring-loaded stud section',[],list(range(12)),(pitch*cos(a)+.042,pitch*sin(a),1.003),
     (0,-1,0),.428,1800,1470)
detail=shots[-1][0]
detail.collection.children.link(groups[12,'Far'])
stud_view=bpy.data.collections.new('16 | Section stud')
stud_view.objects.link(at(8,'Far',stud_label+' 01'))
detail.collection.children.link(stud_view)
# Local section through the installed foot and cover in the study scene only.
# Preserve the near half of the stud, revealing the annular hardware around it.
xx,yy=pitch*cos(a),pitch*sin(a)
def section_block(name,x1,x2,z1,z2,m):
    rings=[[(xx+x,yy+y,z) for x,y in [(x1,0),(x2,0),(x2,.035),(x1,.035)]] for z in (z1,z2)]
    return sweep(12,'Far',name,rings,m,.0003)
for x1,x2 in [(-.067,-.020),(.020,.058)]:
    section_block('Foot section',x1,x2,foot_z,1.078,edge)
for x1,x2 in [(-.067,-.01225),(.01225,.067)]:
    section_block('Cover section',x1,x2,.86,.90,shell)
section_block('Socket floor',-.01225,.01225,.86,.868,shell)
legend=bpy.data.collections.new('17 | Section labels')
detail.collection.children.link(legend)
for txt,x,z,end in [(stud_label,.117,1.146,.009),('Disc springs',.13,1.097,.028),
                    ('Raised foot',.13,1.042,.051),('Zirconia',.117,.954,.036),
                    ('Casing cover',.136,.879,.062)]:
    note(txt,xx+x,z,.0148,dark)
    path('Leader | '+txt,[(xx+end,z if txt!=stud_label else 1.141),(xx+.083,z)],dark)
    legend.objects[-1].data.bevel_depth=.00058

win.scene=shots[9][0]
bpy.data.scenes.remove(start)
for sc,key,title in shots:
    win.scene=sc
    if '--quick' in sys.argv:sc.render.resolution_percentage=38
    sc.render.filepath=str(out/(key+'.png'))
    if '--build-only' not in sys.argv:
        bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[9][0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.overlay.show_overlays=False
        sp.use_local_camera=False
        sp.shading.type='SOLID'
        sp.shading.color_type='MATERIAL'
        sp.shading.studio_light='paint.sl'
        sp.shading.show_cavity=True
        sp.region_3d.view_location=(0,0,1.41)
        sp.region_3d.view_distance=2.1
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0
        sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-mixed-flow-pump.blend'),compress=True)

captions = [
    'The shaft is gold. Both bearings sit above the casing. Salt enters from below and leaves through the large side opening at right.',
    'The motor mount remains 1.20 m above the casing cover. The lower pedestal now includes the insulated gap.',
    'View from below the centerline. The amber impeller turns within the silver shroud. Teal guide vanes lead to the collector.',
    'The graphite bushing and both gas connections sit below the lower bearing. The gold thrust collar sits just below the upper row.',
    'Isolated rotating parts. The bore is open at the coupling end and closed at the impeller. This view does not demonstrate a removal path.',
    'The five swept blades and their hub are shown from the suction end. The profiles are illustrative.',
    'Blue brings nitrogen to the shaft annulus below the graphite bushing. Purple takes collected leakage from above it. Both ports end at the pump.',
    'The blue inlet crosses the gap below the raised foot. The purple return passes through a new bore in the foot. The insulation is hidden.',
    'The dark graphite ring separates the two annular spaces. The gold shaft wall separates both gas spaces from the hollow bore.',
    'The 96 slim cooling fins sit between twelve thicker ribs. The motor and insulation are hidden to expose the new base.',
    'Ivory zirconia carries the foot above the casing. Each stud has two opposed pairs of disc springs. The orange keys can slide radially.',
    'Looking down with the foot, spring hardware and insulation removed. Sixteen spacers surround the shaft opening. Four hollow keys transmit torque and allow radial motion.',
    f'Cut through the filled {CIRC.spacer_height_mm:g} mm gap. Nitrogen crosses the insulation, and the return line passes through the steel foot above.',
    'Cutaway of one zirconia spacer, the lower washer, four conical discs, upper washer and nut. The dark blue foot and teal casing are sectioned schematically. Stud anchorage and spring load are illustrative.'
]
assert len(shots)==len(captions)
cards=''.join(f'<figure id="{key}"><a href="{key}.png"><img src="{key}.png" alt="{title}"></a><figcaption><b>{i:02} &nbsp; {title}</b>{cap}</figcaption></figure>'
              for i,((_,key,title),cap) in sorted(enumerate(zip(shots,captions),1),key=lambda p:(p[0]<10,p[0])))
if '--build-only' not in sys.argv:
    (out/'index.html').write_text("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Mixed-flow salt pump</title>
<style>body{margin:3% auto;padding:0 3%;max-width:1240px;background:#f7f9fa;color:#173542;font:16px/1.45 system-ui}
h1{font-size:clamp(26px,4vw,44px);letter-spacing:-.035em;line-height:1.15;margin:8px 0}
header{color:#16706c;font-weight:650;letter-spacing:.09em;font-size:13px}
nav{margin:1rem 0}#pedestal,#seal{grid-column:1/-1}#pedestal img,#seal img{height:auto}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,430px),1fr));gap:28px}
figure{margin:0}img{width:100%;height:clamp(310px,45vw,620px);object-fit:contain;background:#f3f7fa;display:block}
b{display:block;font-size:18px;margin:10px 0 3px}a{color:#006863}footer{margin-top:24px;border-top:1px solid #b3c7cd;padding:14px 0}</style>
<header>WISTR &nbsp; / &nbsp; COLD LEG &nbsp; / &nbsp; CONCEPT STUDY</header>
<h1>Vertical mixed-flow salt pump</h1>
<p>1,175 mm impeller &nbsp; · &nbsp; """+f"{CIRC.shaft_od_mm:g} mm shaft with {CIRC.shaft_id_mm:g} mm bore"+""" &nbsp; · &nbsp; 600 mm bearing spacing &nbsp; · &nbsp; """+f"{CIRC.speed_rpm:g} rpm nominal"+"""</p>
<p><a href="WISTR-mixed-flow-pump.blend">Blender model</a> &nbsp; · &nbsp; Select an image for full resolution.</p>
<nav><a href="#pedestal">10 · Pedestal</a> &nbsp; <a href="#spacers">11 · Spacers</a> &nbsp; <a href="#keys">12 · Guides</a> &nbsp; <a href="#insulated">13 · Insulation</a> &nbsp; <a href="#spring">14 · Spring stack</a> &nbsp; <a href="#seal">07 · Labeled gas connections</a> &nbsp; <a href="#ports">08 · Unions</a> &nbsp; <a href="#cartridge">09 · Seal detail</a></nav>
<main>"""+cards+"""</main><footer>Standalone geometry study. The shaft bore, seal, bearing details and blade shapes are provisional. The stub size and seal clearances are illustrative. Pump performance, sealing and gas retention remain open.</footer></html>""")
