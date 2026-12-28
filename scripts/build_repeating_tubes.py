"""Standalone repeating tube visual study. Run with Blender in background mode."""
import json
import sys
from pathlib import Path
from math import pi, sin, cos, sqrt
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OPTIONS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
RECT = '--rectangular' in OPTIONS
COMMON = '--common-elbow' in OPTIONS and not RECT
PLANAR = RECT or COMMON or '--planar' in OPTIONS
STUDY = 'rectangular-tubes' if RECT else 'common-elbow' if COMMON else 'planar-tubes' if PLANAR else 'repeating-tubes'
OUT = Path(__file__).resolve().parents[1] / 'outputs' / STUDY
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
P = 24.6
ROW = 2*P if PLANAR else sqrt(3)*P
LOW = 42.
CROWN = 900.
N = 96
MM = .001
GAP = 585.
colors = {}
for name,hexcolor in [('Water','2678c8'),('Salt','f18531'),('Air','12baa5'),('Inside','263c52')]:
    m = bpy.data.materials.new(name)
    m.diffuse_color = tuple((v/255)**2.2 for v in bytes.fromhex(hexcolor))+(1,)
    colors[name]=m

# Each section follows the same polar indexing through a smooth transition.
theta=np.arange(N)*2*pi/N
circle=np.column_stack([np.cos(theta),np.sin(theta)])
round_pair=np.stack([circle*12,circle*10])
oval=np.stack([circle*[7.5,15.5],circle*[5.5,13.5]])

def scalloped():
    """Four circular saddles with blended tips and two short flats."""
    def smooth_min(x,y,w):
        return np.minimum(x,y)-np.maximum(w-np.abs(x-y),0)**2/(4*w)
    lo=np.zeros(N)
    hi=np.full(N,20.)
    for _ in range(40):
        radius=(lo+hi)/2
        x,y=np.abs(circle*radius[:,None]).T
        # Match the four surrounding blue circles, leaving a small display gap.
        top=ROW/2-np.sqrt(np.maximum(12.23**2-(P/2-x)**2,0))
        top=smooth_min(top,15.2+(ROW-sqrt(3)*P)/2,2.9)
        inside=smooth_min(12.03-x,top-y,1.55)>0
        lo=np.where(inside,radius,lo)
        hi=np.where(inside,hi,radius)
    profile=lo[:,None]*circle
    return np.stack([profile,.835*profile])

hex_pair=scalloped()
def ramp(x,a,b):
    u=min(max((x-a)/(b-a),0.),1.)
    return u*u*(3-2*u)

def section(z):
    if z<256:
        return oval+(round_pair-oval)*ramp(z,185,256)
    h=ramp(z,410,488)*(1-ramp(z,714,790))
    return round_pair+(hex_pair-round_pair)*h

def leg_profile(kind,z):
    # The straight, open air tubes keep the salt saddle section to both ends.
    if PLANAR and kind=='Air':
        return hex_pair
    return section(z) if kind=='Salt' else round_pair

def mesh(name,kind,rings):
    # rings shape is (stations, outer/inner, polar samples, XYZ), in mm.
    a=np.asarray(rings)
    count=len(a)
    verts=a.transpose(1,0,2,3).reshape(-1,3)*MM
    offset=N*count
    j=np.arange(offset-N)
    q=j+1-(j%N==N-1)*N
    side=np.column_stack([j,q,q+N,j+N])
    j=np.arange(N)
    q=(j+1)%N
    start=np.column_stack([q,j,j+offset,q+offset])
    end=np.column_stack([j,q,q+offset,j+offset])+offset-N
    faces=np.vstack([side,side[:,::-1]+offset,start,end])
    data=bpy.data.meshes.new(name)
    data.from_pydata(verts.tolist(),[],faces.tolist())
    data.update()
    data.materials.append(colors[kind])
    data.materials.append(colors['Inside'])
    idx=np.arange(len(faces))
    data.polygons.foreach_set('use_smooth',idx<2*len(side))
    data.polygons.foreach_set('material_index',((idx>=len(side))&(idx<2*len(side))).astype('i'))
    data['circuit']=kind
    return data

def ring(point,a,b,shape):
    return np.array(point)+shape@np.array([a,b])

X,Y,Z=np.eye(3)
def radius(i):
    return 110+i*P

def salt_shift(j):
    # Moving the complete return keeps the elbows, runs and end preparations
    # interchangeable. The old two outlet heights are preserved.
    return -j*ROW if COMMON else 0.

SIDE_FACE=410.
ELBOW=80.
REPEATS=8
AIR_SLOT=1.5
SALT_SLOTS=tuple(i for i in (.5,1.5,2.5,3.5) if i!=AIR_SLOT)

def elbow_height(i):
    return 165+SALT_SLOTS.index(i)*LOW

def inline_leg(kind,i,j,side):
    """Every centerline stays at y=j*ROW. Salt leaves outward along X."""
    r=radius(i)
    x=radius(2)+(i-2)*LOW
    y=j*ROW
    if kind=='Air':
        return np.array([ring((side*r,y,z),X,Y,hex_pair) for z in (412,870)])
    salt=kind=='Salt'
    z0=CROWN+13.5*int(i)+(140 if salt else 0)
    rings=[]
    if salt:
        # The outer leg turns higher. All three nested elbows use the same
        # arc, with straight tails reaching a common plane on either side.
        tangent=elbow_height(i)
        # Narrow dimension perpendicular to the row at the crossings.
        flat=np.stack([circle*[15.5,7.5],circle*[13.5,5.5]])
        for u in np.linspace(SIDE_FACE,x+ELBOW,26,endpoint=False):
            f=ramp(SIDE_FACE-u,18,83)
            shape=round_pair+(flat-round_pair)*f
            rings.append(ring((side*u,y,tangent-ELBOW),side*Z,Y,shape))
        for a in np.linspace(0,pi/2,51,endpoint=False):
            rings.append(ring((side*(x+ELBOW*(1-sin(a))),y,tangent-ELBOW*cos(a)),
                              X*sin(a)+side*Z*cos(a),Y,flat))
        for z in np.linspace(tangent,300,10,endpoint=False):
            rings.append(ring((side*x,y,z),X,Y,flat))
    else:
        rings.append(ring((side*x,y,0),X,Y,round_pair))
    for z in [*np.linspace(300,390,20,endpoint=False),*np.linspace(390,460,18,endpoint=False),
              *np.linspace(460,530,17),*np.linspace(714,790,19),z0]:
        u=min(1.,(z-300)/160)
        slope=side*(r-x)*6*u*(1-u)/160
        a=np.array((1.,0.,-slope))/sqrt(1+slope*slope)
        shape=round_pair
        if salt:
            shape=flat+(round_pair-flat)*ramp(z,300,390)
            shape=shape+(hex_pair-round_pair)*ramp(z,460,530)*(1-ramp(z,714,790))
        rings.append(ring((side*(x+(r-x)*ramp(z,300,460)),y,z),a,Y,shape))
    return np.array(rings)

def leg(kind,i,j,side):
    """Travel from an open end to the tangent of a return bend."""
    if RECT:return inline_leg(kind,i,j,side)
    salt=kind=='Salt'
    r=radius(i)
    x0=side*(radius(2)+(i-2)*LOW)
    y=j*ROW
    z0=CROWN+13.5*int(i)+(140 if salt else 0)
    rings=[]
    if salt:
        # Use a local longitudinal datum for the shared 80 mm radius.
        datum=y if COMMON else 0.
        R=80+y-datum
        for yy in np.linspace(-198,-80,28,endpoint=False):
            f=ramp(yy,-174,-111)
            rings.append(ring((x0,yy+datum,184-R),X,-Z,round_pair+(oval-round_pair)*f))
        for t in np.linspace(0,pi/2,49,endpoint=False):
            rings.append(ring((x0,datum-80+R*sin(t),184-R*cos(t)),X,
                              Y*sin(t)-Z*cos(t),oval))
    if kind=='Water':
        rings.append(ring((x0,y,0),X,Y,round_pair))
    if kind=='Air':
        stations=[412,714,*np.linspace(790,870,19)]
    else:
        stations=[*np.linspace(184,410,49,endpoint=False),*np.linspace(410,488,19),
                  *np.linspace(714,790,19,endpoint=False),*np.linspace(790,870,19),z0]
    for z in stations:
        x=x0+(side*r-x0)*ramp(z,184,410)
        yy=y if PLANAR else y+(j*62-y)*ramp(z,790,870)
        u=min(max((z-184)/226,0),1)
        v=0 if PLANAR else min(max((z-790)/80,0),1)
        tangent=Vector(((side*r-x0)*6*u*(1-u)/226,(j*62-y)*6*v*(1-v)/80,1)).normalized()
        a=(Vector(X)-tangent*tangent.x).normalized()
        b=tangent.cross(a)
        rings.append(ring((x,yy,z),a,b,leg_profile(kind,z)))
    result=np.array(rings)
    if salt:result[...,2]+=salt_shift(j)
    return result

def complete(kind,i,j):
    r=radius(i)
    z=CROWN+13.5*int(i)+(140 if kind=='Salt' else 0)
    if kind=='Salt':z+=salt_shift(j)
    left=leg(kind,i,j,-1)
    right=leg(kind,i,j,1)
    # Reverse the descending leg and its local X axis to match the crown.
    arc=[ring((-r*cos(t),j*(ROW if PLANAR else 62),z+r*sin(t)),X*cos(t)-Z*sin(t),Y,round_pair)
         for t in np.linspace(0,pi,121)[1:-1]]
    return np.concatenate([left,arc,right[::-1,:, (N//2-np.arange(N))%N, :]])

shapes={}
# Use exact profile and station comparisons up to translation for part families.
masters={}
instances={}
counts={}
origins={}

def register(kind,j,i,rings,suffix=''):
    name=f'{kind} row {j+1:.1f}  position {i+1:g}'+suffix
    if RECT:
        stations=rings[:,0].mean(axis=1)
        assert np.max(abs(stations[:,1]-j*ROW))<1e-7
        if kind=='Salt':
            assert np.allclose(stations[[0,-1],0],[-SIDE_FACE,SIDE_FACE])
            for end in (stations[:78],stations[::-1][:78]):
                elbow=end[26:78][:,[0,2]]
                center=[np.sign(end[0,0])*(radius(2)+(i-2)*LOW+ELBOW),elbow_height(i)]
                assert np.allclose(np.linalg.norm(elbow-center,axis=1),ELBOW)
    elif PLANAR:
        if kind=='Air':
            centered=rings[:,:,:,:2]-rings[:,:,:,:2].mean(axis=2,keepdims=True)
            assert np.allclose(centered,leg_profile('Salt',585),atol=1e-8), name
        stations=rings[:,0].mean(axis=1)
        # Each tube has a single row plane except the two salt ends.
        body=stations[stations[:,2]>=184+salt_shift(j)-1e-6] if kind=='Salt' else stations
        assert np.max(np.abs(body[:,1]-j*ROW))<1e-7, name
        origin=stations[0]
        family=(kind, float(i) if kind!='Air' else 0, j if kind=='Salt' and not COMMON else 0)
        if family not in masters:
            masters[family]=name
            counts[name]=0
            origins[name]=origin
        master=masters[family]
        delta=origin-origins[master]
        instances[name]=(master,delta)
        counts[master]+=1
        if name!=master:
            reference=np.empty(len(shapes[master].vertices)*3,dtype=np.float32)
            shapes[master].vertices.foreach_get('co',reference)
            coordinates=rings.transpose(1,0,2,3).reshape(-1,3)
            assert np.max(np.abs(coordinates-delta-reference.reshape(-1,3)/MM))<.0003
    data=mesh(name,kind,rings)
    data['row']=j
    data['index']=float(i)
    shapes[name]=data
# Two adjacent repeats cover the possible neighboring-row intersections.
for j in (-1,0,1):
    for i in range(5):
        register('Water',j,i,complete('Water',i,j))
for j in (-.5,.5):
    empty=AIR_SLOT if RECT else (2.5 if j<0 else 1.5)
    for i in (.5,1.5,2.5,3.5):
        if i==empty:
            for side in [-1,1]:
                register('Air',j,i,leg('Air',i,j,side),' left' if side<0 else ' right')
        else:
            register('Salt',j,i,complete('Salt',i,j))

def validate():
    """BVH surface intersections between every pair in a repeat."""
    trees={}
    for n,d in shapes.items():
        assert not d.validate(), n
        trees[n]=BVHTree.FromPolygons([v.co[:] for v in d.vertices],
                                      [p.vertices[:] for p in d.polygons])
    hits=[]
    for n,t in trees.items():
        for other,k in trees.items():
            if other<n and t.overlap(k):
                hits.append((n,other))
    width=2*max(max(abs(v.co.x) for v in d.vertices) for d in shapes.values())/MM
    print('Surface intersections',hits, 'Set width in mm',width,flush=True)
    if RECT:
        assert not hits
        assert all(max(abs(v.co.y/MM-d['row']*ROW) for v in d.vertices)<P for d in shapes.values())
        return dict(row_pairs=REPEATS,water_rows=REPEATS+1,salt_rows=REPEATS,
                    surface_intersections=hits,return_plane='XZ',repeat_axis='Y',
                    adjacent_plane_spacing_mm=P,repeat_pitch_mm=ROW,
                    salt_connection_planes_mm=[-SIDE_FACE,SIDE_FACE],
                    salt_end_heights_mm=[elbow_height(i)-ELBOW for i in SALT_SLOTS],
                    salt_elbow_radius_mm=ELBOW,visual_geometry_only=True)
    assert not hits and width<GAP
    return dict(repeated_sets=3,water_U_per_set=15,salt_U_per_set=6,air_per_set=4,
                surface_intersections=hits,repeat_pitch_mm=GAP,spacing_between_sets_mm=round(GAP-width,3),
                min_nominal_oval_to_round_side_gap_mm=LOW/2-12-7.5,
                visual_geometry_only=True)
checks=validate()
if PLANAR and not RECT:
    expected=[1,1,2,2] if COMMON else [1]*6
    assert sorted(counts.values())==expected+[3]*5+[4]
    if COMMON:
        # All cut ends and elbows of the six salt returns, in local coordinates.
        ends=[]
        for name,data in shapes.items():
            if data['circuit']!='Salt':continue
            for side in (-1,1):
                end=leg('Salt',data['index'],data['row'],side)[:78]
                ends.append(end-end[0,0].mean(axis=0))
        assert len(ends)==12 and np.allclose(ends,ends[0],atol=1e-7)
        checks.update(salt_shapes=4,elbow_radius_mm=80,identical_salt_ends_per_set=len(ends),
                      end_face_Y_mm=[-198-ROW/2,-198+ROW/2],end_level_Z_mm=[104+ROW/2,104-ROW/2],
                      centre_salt_stagger_mm=140,shared_profile_span_in_shortened_model_mm=round(714-488-ROW,2))
    checks.update(air_profile='Salt straight-leg section, constant through both open ends',
                  adjacent_plane_pitch_mm=ROW/2,water_row_pitch_mm=ROW,
                  complete_shapes=len(masters),copies_across_three_sets={k:3*v for k,v in counts.items()},
                  plane_check='Water and air throughout. Salt from lower elbow tangencies through the U.')


def shade(sh):
    sh.light='STUDIO'
    sh.studio_light='paint.sl'
    sh.color_type='MATERIAL'
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.15
    sh.curvature_valley_factor=.85
    sh.show_specular_highlight=True
    sh.show_object_outline=False

def scene(name):
    global sc
    sc=bpy.context.scene if not len(bpy.context.scene.objects) else bpy.data.scenes.new(name)
    bpy.context.window.scene=sc
    sc.name=name
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='BLENDER_WORKBENCH'
    sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new(name)
    sc.world.color=(.895,.925,.95)
    sc.view_settings.view_transform='Standard'
    shade(sc.display.shading)
    sc.display.shading.background_type='WORLD'
    sc.display.render_aa='16'
    sc.render.image_settings.file_format='PNG'
    sc['Study']='Illustrative profiles. See docs/dual-u-study.md for dimensions and limits.'

def add(data,coll,xyz=(0,0,0),label=''):
    name=label+data.name
    if PLANAR and not RECT and data.name in instances:
        master,delta=instances[data.name]
        data=shapes[master]
        xyz=np.asarray(xyz)+delta
    o=bpy.data.objects.new(name,data)
    coll.objects.link(o)
    o.location=Vector(xyz)*MM
    return o

def group(label):
    coll=bpy.data.collections.new(label)
    sc.collection.children.link(coll)
    return coll

def draw(label,at,direction,width,w=1400,h=1060):
    assert len(sc.objects)>0,sc.name
    target=Vector(at)*MM
    v=Vector(direction).normalized()
    q=(-v).to_track_quat('-Z','Y')
    cam=bpy.data.cameras.new(sc.name)
    cam.type='ORTHO'
    cam.ortho_scale=width*MM
    cam.clip_start=.001
    ob=bpy.data.objects.new(sc.name,cam)
    sc.collection.objects.link(ob)
    ob.rotation_euler=q.to_euler()
    ob.location=target+v*4
    ob.hide_set(True)
    sc.camera=ob
    sc.render.resolution_x=w
    sc.render.resolution_y=h
    sc.render.filepath=str(OUT/(label+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//review-'+label+'.png'
    return sc

def include(label,filter_fn=lambda d: True):
    coll=group(label)
    for d in shapes.values():
        if filter_fn(d):add(d,coll,label=label+'  ')


def rectangular():
    """Build linked rows from a single master of each manufactured shape."""
    from collections import Counter
    water=[d for d in shapes.values() if d['row']==0]
    salt=[d for d in shapes.values() if d['row']==.5 and d['circuit']=='Salt']
    air=next(d for d in shapes.values() if d['row']==.5 and d.name.endswith(' right'))
    # The active data for complete groups are centered on Y=0 for water,
    # Y=ROW/2 for salt and air. Every subsequent pair is a translation.
    def rows(first=0,last=REPEATS,with_water=True,with_salt=True):
        for j in range(first,last+1):
            name=f'{j+1:02d}'
            shift=(j-REPEATS/2)*ROW
            if with_water:
                c=group('Water '+name)
                for d in water:add(d,c,(0,shift,0),name+' ')
            if with_salt and j<last:
                c=group('Salt and air '+name)
                for d in salt:add(d,c,(0,shift,0),name+' ')
                for side in [-1,1]:
                    add(air,c,((side-1)*radius(AIR_SLOT),shift,0),name+(' L ' if side<0 else ' R '))

    # Thin perforated plates denote tube end locations only.
    plate_mat=bpy.data.materials.new('Sheet  |  illustrative')
    plate_mat.diffuse_color=(.26,.36,.45,1)
    def plate(label,origin,u,v,normal,nu,nv,du,dv):
        verts=[]
        faces=[]
        steps=48
        for i in range(nu):
            for j in range(nv):
                offset=len(verts)
                center=origin+(i-(nu-1)/2)*du*u+(j-(nv-1)/2)*dv*v
                for h in (0,-10):
                    for inner in (False,True):
                        for k in range(steps):
                            angle=2*pi*k/steps
                            a,b=cos(angle),sin(angle)
                            if inner:x,y=12.35*a,12.35*b
                            else:
                                den=max(abs(a),abs(b))
                                x,y=.5*du*a/den,.5*dv*b/den
                            verts.append(tuple((center+h*normal+x*u+y*v)*MM))
                for k in range(steps):
                    a=offset+k
                    b=offset+(k+1)%steps
                    t=steps
                    faces.extend([(a,b,b+t,a+t),(a+3*t,b+3*t,b+2*t,a+2*t),
                                  (a+t,b+t,b+3*t,a+3*t)])
                    angle=(k+.5)*2*pi/steps
                    side=int((angle+pi/4)//(pi/2))%4
                    if [i==nu-1,j==nv-1,i==0,j==0][side]:
                        faces.append((b,a,a+2*t,b+2*t))
        data=bpy.data.meshes.new(label)
        data.from_pydata(verts,[],faces)
        data.materials.append(plate_mat)
        data.update()
        return data

    plates=[]
    for side,name in [(-1,'Left'),(1,'Right')]:
        plates.append(plate(name+' salt sheet',side*SIDE_FACE*X+127*Z,
                            Y,side*Z,side*X,REPEATS,3,ROW,LOW))
        plates.append(plate(name+' bottom sheet',side*radius(2)*X,
                            X,-Y,-Z,5,REPEATS+1,LOW,ROW))
    def sheets():
        c=group('Four illustrative tube sheets')
        for plate_data in plates:add(plate_data,c)
    scene('01   Rectangular bundle   |   Tube sheets')
    rows()
    counts=Counter(o.data.name for o in sc.objects)
    assert sorted(counts.values())==[REPEATS]*3+[REPEATS+1]*5+[2*REPEATS]
    checks.update(complete_tube_shapes=len(counts),total_tubes=sum(counts.values()),
                  copies=dict(counts),salt_sheet_holes_per_side=3*REPEATS,
                  water_sheet_holes_per_side=5*(REPEATS+1))
    sheets()
    opener=draw('assembly',(0,0,570),(.69,-1,.54),1660,1370,1560)
    scene('02   One salt row between two water rows')
    rows(4,5)
    draw('pair',(0,12,605),(.34,-1,.20),1510,1070,1480)
    scene('03   Salt and air   |   One planar row')
    rows(4,5,False)
    draw('salt-row',(0,0,621),(0,-1,0),1455,1020,1520)
    scene('04   Salt elbows   |   In the plane of the U')
    rows(4,5,False)
    draw('turns',(256,0,189),(0,-1,0),413,1290,1090)
    scene('05   Repeated lower bends   |   No sheets')
    rows()
    draw('lower',(224,0,196),(.84,-1,.66),763,1490,1170)
    scene('06   Plan   |   Row repetition along Y')
    rows()
    sheets()
    draw('plan',(0,0,630),(0,0,1),968,1550,902)
    scene('07   Water and steam   |   Underside')
    rows()
    sheets()
    draw('bottom',(0,0,0),(0,0,-1),972,1550,920)
    scene('08   Salt tube sheet   |   End elevation')
    rows()
    sheets()
    draw('face',(0,0,158),(1,0,0),535,1420,930)
    scene('09   Dimpled tubes   |   Straight section')
    c=group('One leg bank at the straight run')
    for j in range(-2,3):
        for i in range(5):
            kind='Water' if j%2==0 else ('Air' if i+.5==AIR_SLOT else 'Salt')
            if j%2 and i==4:continue
            x=radius(i if kind=='Water' else i+.5)
            sample=mesh('Section '+kind,kind,[ring((x,j*P,z),X,Y,leg_profile(kind,z)) for z in [551,595]])
            add(sample,c)
    draw('section',(radius(2),0,572),(.32,-.55,1.4),209,1310,1210)
    scene('10   Successive returns   |   Crown')
    rows()
    draw('crown',(0,0,1070),(.60,-1,.44),960,1360,1110)
    scene('11   One salt shape   |   Eight copies')
    c=group('Identical inner salt tubes')
    for j in range(REPEATS):
        add(salt[0],c,(0,(j-REPEATS/2)*ROW,0),f'{j+1:02d} ')
    draw('copies',(0,0,603),(.58,-1,.48),1630,1250,1470)
    scene('12   Salt and steam ports   |   Lower bundle')
    rows()
    sheets()
    draw('base',(0,0,156),(.64,-1,-.61),1120,1600,1050)
    print('Verified copies',counts,flush=True)
    return opener

if RECT:
    opener=rectangular()
else:
    scene('01   Three identical groups')
    for shift,tag in [(-GAP,'A'),(0,'B'),(GAP,'C')]:
        coll=group(tag+'  |  15 water returns, 6 salt returns, 4 air tubes')
        for data in shapes.values():
            add(data,coll,(shift,0,0),tag+'  ')
    draw('repeats',(0,-45,627),(.52,-1,.48),2160,1650,1350)
    scene('02   One complete group')
    include('All circuits')
    draw('single',(0,-55,641),(.65,-1,.36),1590,970,1520)
    scene('03   Straight leg   |   Cross section')
    def stack_samples(z0,z1):
        for d in shapes.values():
            if d.name.endswith(' left'):continue
            family=d['circuit']
            x=radius(d['index'])
            y=d['row']*ROW
            pair=leg_profile(family,z0)
            sample=mesh('Slice  '+d.name,family,[ring((x,y,z),X,Y,pair) for z in [z0,z1]])
            add(sample,sc.collection)
    stack_samples(520,585)
    draw('section',(radius(2),0,585),(0,0,1),187 if PLANAR else 170,1450,1110)
    scene('04   Straight leg   |   Cutaway')
    stack_samples(520,585)
    opener=draw('cutaway',(radius(2),0,553),(.40,-.69,1.12),223 if PLANAR else 197,1440,1190)
    scene('05   Salt crossings   |   Lower returns')
    include('Lower tube runs',lambda d:d['circuit']!='Air')
    draw('crossings',(170,-45,182),(.47,-1,.55),459,1390,1190)
    scene('06   Crossing   |   One oval between round tubes')
    def example(d):
        return d['circuit']=='Salt' and d['row']==.5 and d['index']==.5
    for i in (0,1):
        add(mesh('Round neighbor','Water',[ring((radius(2)+(i-2)*LOW,-ROW,z),X,Y,round_pair)
                                          for z in [0,184]]),sc.collection)
    detail_leg=leg('Salt',.5,.5,1)
    add(mesh('Oval passing two round tubes','Salt',detail_leg[:78]),sc.collection)
    draw('one-crossing',(96,-82,82 if COMMON else 94),(.50,-1,.66),294,1280,1180)
    scene('07   Salt tube   |   Continuous profile changes')
    include('Single salt return',example)
    draw('salt',(0,-60,595),(.43,-1,.28),1480,825,1580)
    scene('08   Round turns   |   Water turns first')
    include('Upper returns')
    draw('crown',(0,0,1062),(.55,-1,.44),752,1340,1120)
    scene('09   Salt tube   |   Sections along one leg')
    # Place extracted short lengths on the same baseline, viewed toward open ends.
    for i,(shape,tag) in enumerate([(round_pair,'Round end'),(oval,'Oval crossing'),
                                   (round_pair,'Round transition'),(hex_pair,'Contact length'),(round_pair,'Round crown')]):
        x=(i-2)*42
        add(mesh(tag,'Salt',[ring((x,0,z),X,Y,shape) for z in [0,40]]),sc.collection)
    draw('profiles',(0,0,20),(.15,-.54,1),221,1600,600)
    scene('10   Contact   |   Open layer')
    include('One profiled row against a steam row',lambda d:d['row'] in (0,-.5))
    draw('contact',(radius(2),-12,596),(.55,-1,.44),528,1080,1430)
    scene('11   Through the crossing   |   Plan detail')
    for i in range(5):
        for j in [-1,0,1]:
            x=radius(2)+(i-2)*LOW
            add(mesh('Steam slice','Water',[ring((x,j*ROW,z),X,Y,round_pair) for z in [24,119]]),sc.collection)
    for data in shapes.values():
        if data['circuit']!='Salt':continue
        j=data['row']
        if COMMON:
            if j<0:continue
            run=leg('Salt',data['index'],j,1)
            centers=run[:,0].mean(axis=1)
            cut=run[(centers[:,1]>=-110)&(centers[:,2]<=119)]
            add(mesh('Salt slice','Salt',cut),sc.collection)
            continue
        R=80+j*ROW
        x=radius(2)+(data['index']-2)*LOW
        rings=[ring((x,y,184-R),X,-Z,oval) for y in (-110,-80)]
        if 184-R>119:continue
        for t in np.linspace(0,np.arccos((184-119)/R),27)[1:]:
            rings.append(ring((x,-80+R*sin(t),184-R*cos(t)),X,Y*sin(t)-Z*cos(t),oval))
        add(mesh('Salt slice','Salt',rings),sc.collection)
    draw('plan',(radius(2),-25,90),(0,0,1),261 if PLANAR else 246,1270,1000)
    scene('12   One leg   |   From oval to contact profile')
    # Extract the rising run from the same continuous salt shape used in all sets.
    stations=leg('Salt',.5,.5,1)
    piece=stations[(stations[:,:,:,2].mean(axis=(1,2))>=184+salt_shift(.5))&
                   (stations[:,:,:,2].mean(axis=(1,2))<520)]
    add(mesh('Oval to round to saddle', 'Salt', piece),sc.collection)
    draw('transition',(109,ROW/2,342),(.52,-1,.74),351,612,1400)
    if PLANAR:
        scene('13   End elevation   |   Constant row planes')
        include('All rows viewed edge on')
        draw('edge',(0,-50,620),(1,0,0),1480,660,1510)
        scene('14   Planar returns   |   One water and one salt tube')
        include('Water and salt',lambda d:example(d) or
                (d['circuit']=='Water' and d['row']==0 and d['index']==0))
        draw('pair',(0,-40,597),(.60,-1,.26),1410,790,1470)
        scene('15   Water tubes   |   Three copies of one bend')
        include('One interchangeable U per row',lambda d:d['circuit']=='Water' and d['index']==2)
        draw('identical',(0,0,566),(.70,-1,.42),1360,830,1390)
        scene('16   End elevation   |   Only the salt ends turn')
        include('Lower turns viewed edge on',lambda d:d['circuit']!='Air')
        draw('elbows',(0,-80 if COMMON else -71,125),(1,0,0),340 if COMMON else 324,1250,1110)
    if COMMON:
        scene('17   Identical elbows   |   Side elevation')
        # Paired copies taken from the same nested position. Each terminates
        # at the same local point along the rising section.
        for j in [-.5,.5]:
            run=leg('Salt',.5,j,1)
            add(mesh('Shared elbow','Salt',run[:98]),sc.collection)
        draw('side',(0,-96,180),(1,0,0),376,1280,1040)
        scene('18   Shared bends   |   Salt ends and crossings')
        for j in [-.5,.5]:
            for i in [.5,1.5,2.5,3.5]:
                if i==(2.5 if j<0 else 1.5):continue
                add(mesh('Salt end','Salt',leg('Salt',i,j,1)[:101]),sc.collection)
        opener=draw('six',(radius(2),-87,168),(.86,-1,.59),510,1410,1260)
        scene('19   Common return   |   Two installed copies')
        include('Matching pair',lambda d:d['circuit']=='Salt' and d['index']==.5)
        draw('matched',(0,-70,596),(.78,-1,.26),1460,870,1500)
bpy.context.window.scene=opener
for ar in bpy.context.screen.areas:
    if ar.type=='VIEW_3D':
        sp=ar.spaces.active
        sp.overlay.show_overlays=False
        sp.clip_start=.0005
        sp.clip_end=100
        sp.shading.type='SOLID'
        shade(sp.shading)
        sp.region_3d.view_location=(0,0,.57) if RECT else (radius(2)*MM,-.087,.168) if COMMON else (radius(2)*MM,0,.553)
        sp.region_3d.view_distance=2.85 if RECT else 1.1 if COMMON else .44 if PLANAR else .38
        sp.region_3d.view_rotation=opener.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_perspective='CAMERA'
        sp.region_3d.view_camera_zoom=8
        sp.camera=opener.camera
checks.update(round_od_mm=24,oval_axes_mm=[15,31],leg_pitch_mm=P)
if not RECT:checks['tube_positions_per_set' if PLANAR else 'shapes_per_set']=len(shapes)
(OUT/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(STUDY+'.blend')),compress=True)
