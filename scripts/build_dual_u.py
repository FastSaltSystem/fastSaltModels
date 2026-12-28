"""Standalone dual inverted U study. Run Blender -b -t 6 -P scripts/build_dual_u.py."""
from pathlib import Path
from math import pi, sin, cos, sqrt
import bpy, json, sys
import numpy as np
from mathutils import Vector, Quaternion
from itertools import combinations
ROOT=Path(__file__).resolve().parents[1]
OPTIONS = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
SPREAD = '--spread' in OPTIONS
LIFT = '--lift' in OPTIONS
if LIFT and SPREAD:
    raise ValueError("Choose one of --lift and --spread")
CUSTOM = LIFT or SPREAD
EXPANDED = CUSTOM or '--expanded' in OPTIONS
OUT = ROOT/'outputs'/('dual-u-lift' if LIFT else 'dual-u-spread' if SPREAD else 'dual-u-expanded' if EXPANDED else 'dual-u-study')
OUT.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
PITCH=24.6
# A 38.1 mm step brings four pitches within 0.1 mm of the 140 mm
# stagger plus half the 24.6 mm leg pitch at the centre plane.
CROWN_PITCH = 38.1 if CUSTOM else PITCH
# Lift both legs equally at each radial position. Missing salt positions
# remain reserved for air, so all rows use the same sequence of heights.
LEG_STEP = round(CROWN_PITCH-PITCH,3) if LIFT else 0
COLS,ROWS=(8,8) if EXPANDED else (4,3)
STEP=140
END=55*ROWS+157
FAN=470 if EXPANDED else 210
SPLAY=210 if EXPANDED else 130
TIP=END+FAN+238+SPLAY+10
SALT_Z=TIP+(240 if SPREAD else 30)  # earlier tangent elevation
WIDTH=50*COLS
DEPTH=55*ROWS
FRONT=-DEPTH/2-119.5
CENTRE=END-55*(ROWS+1)/2
N=28
SCALE=.001
def mat(name,hexcode,metal=.46):
    m=bpy.data.materials.new(name)
    rgb=tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in [0,2,4])+(1,)
    m.diffuse_color=rgb
    m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']
    for key,x in [('Base Color',rgb),('Metallic',metal),('Roughness',.32)]:bs.inputs[key].default_value=x
    return m
W=mat('Water and steam','347fcb')
S=mat('Salt','ea812f')
A=mat('Air','16bdaa',.22)
dark=mat('Bore','183346',.12)
steel=mat('Sheets','8399ae')
navy=mat('Trim','31475c')
ink=mat('Header labels','f3f8ff',.04)
def collection(name):
    c=bpy.data.collections.new(name)
    sc.collection.children.link(c)
    return c
def put(o,c,m):
    for old in list(o.users_collection):old.objects.unlink(o)
    c.objects.link(o)
    if m:o.data.materials.append(m)
    return o
def block(name,xyz,dims,m):
    bpy.ops.mesh.primitive_cube_add(size=1,location=Vector(xyz)*SCALE)
    o=put(bpy.context.object,headers,m);o.name=name
    o.dimensions=Vector(dims)*SCALE
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    b=o.modifiers.new('Edge radii','BEVEL');b.width=min(.008,min(dims)*.00017);b.segments=5
    return o
def cyl(name,xyz,r,h,m,axis='Z',group=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=56,radius=r*SCALE,depth=h*SCALE,location=Vector(xyz)*SCALE,rotation=(pi/2 if axis=='Y' else 0,0,0))
    o=put(bpy.context.object,group or headers,m);o.name=name
    b=o.modifiers.new('Rim','BEVEL');b.width=min(.0015,r*.0001);b.segments=3
    for f in o.data.polygons:f.use_smooth=len(f.vertices)==4
    return o
def tube(name,pts,m,coll):
    # Transport a circular section along a continuous centreline, with open bores.
    pts=np.array(pts,dtype=float)
    pts=pts[np.r_[True,np.linalg.norm(np.diff(pts,axis=0),axis=1)>1e-6]]
    paths[name]=pts
    d=np.diff(pts,axis=0)
    d/=np.linalg.norm(d,axis=1)[:,None]
    normals=np.vstack((d[0],d[:-1]+d[1:],d[-1]))
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    last=Vector(normals[0])
    a=Vector((0,1,0)) if abs(last.x)>.99 else Vector((1,0,0))
    frames=[]
    for t in normals:
        t=Vector(t); a=last.rotation_difference(t)@a
        a=(a-t*a.dot(t)).normalized()
        frames.append([tuple(a),tuple(t.cross(a))]);last=t
    theta=np.linspace(0,2*pi,N,endpoint=False)
    rings=np.stack((np.cos(theta),np.sin(theta)),axis=1)@np.asarray(frames)
    verts=np.concatenate([pts[:,None,:]+r*rings for r in (12,10)]).reshape(-1,3)*SCALE
    k=len(pts)*N;faces=[]
    for j in range(k-N):
        q=j+1 if (j+1)%N else j+1-N
        faces.append((j,q,q+N,j+N))
    faces+= [tuple(i+k for i in reversed(f)) for f in faces]
    for j in range(N):
        q=(j+1)%N
        faces.extend([(q,j,j+k,q+k),(j+k-N,q+k-N,q+2*k-N,j+2*k-N)])
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(),[],faces);me.update()
    o=bpy.data.objects.new(name,me);put(o,coll,m);me.materials.append(dark)
    nf=k-N
    me.polygons.foreach_set("use_smooth", np.arange(len(faces))<2*nf)
    me.polygons.foreach_set("material_index",((np.arange(len(faces))>=nf)&(np.arange(len(faces))<2*nf)).astype('i'))
    o['outside_mm']=24;o['inside_mm']=20
    return o
def ease(x):return x*x*(3-2*x)
def row(i,j,salt):
    r=130+(i+.5*salt)*PITCH
    idx=2*j+salt-ROWS+.5
    return r,idx*PITCH*sqrt(3)/2,idx*31
def leg(i,j,salt,side):
    r,y,yt=row(i,j,salt)
    xb=side*(106+50*i+25*salt)
    yb=(2*j+salt-ROWS+1)*27.5
    if salt:
        # Nested quarter turns share a common centre in the YZ plane.
        R=55+55*j
        bottom=[(xb,FRONT,END-R)]+[(xb,-DEPTH/2+R*sin(u),END-R*cos(u)) for u in np.linspace(0,pi/2,45)]
    else:bottom=[(xb,yb,0),(xb,yb,END)]
    bottom += [(xb+(side*r-xb)*ease(u),yb+(y-yb)*ease(u),END+FAN*u) for u in np.linspace(0,1,46)]
    bottom += [(side*r,y+(yt-y)*ease(u),TIP-10-SPLAY+SPLAY*u) for u in np.linspace(0,1,31)]
    return bottom
def widen(branch, side, i):
    # Both families spread together above the outlets. The salt runs
    # continue vertically for a further STEP before the return bend.
    x,y,_ = branch[-1]
    shift = side*i*(CROWN_PITCH-PITCH)
    return branch+[(x+shift*ease(u),y,TIP+(SALT_Z-TIP)*u)
                   for u in np.linspace(0,1,81)]
def plate(label,x,y,z,size):
    f=bpy.data.curves.new(label,'FONT')
    f.body=label;f.size=size*SCALE
    f.align_x='CENTER';f.align_y='CENTER'
    f.extrude=.00025
    o=put(bpy.data.objects.new(label,f),headers,ink)
    o.location=Vector((x,y,z))*SCALE
    o.rotation_euler.x=pi/2
def make(offset):
    global sc,headers,paths
    paths={}
    cs=collection('01   Water and steam  |  bottom sheets')
    ss=collection('02   Salt  |  both headers toward −Y')
    aa=collection('03   Air  |  open ends')
    headers=collection('04   Partial headers and sheets')
    tips=[]
    for salt in (0,1):
        for j in range(ROWS):
            for i in range(COLS):
                sides=[leg(i,j,salt,v) for v in (-1,1)]
                r,y,yt=row(i,j,salt)
                ident=f'{j+1}.{i+1}'
                if salt and i%4==(1 if j%2 else 3):
                    for side,branch in zip((-1,1),sides):
                        x=side*r
                        # Air ends above the lateral breakout.
                        line=[a for a in branch if a[2]>=END-1e-6]+[(x,yt,TIP)]
                        nm='Air '+ident+(' L' if side<0 else ' R')
                        tube(nm,line,A,aa);tips.append((nm,x,yt))
                    continue
                z=SALT_Z+max(0,-offset if salt else offset)+i*LEG_STEP
                if SPREAD:
                    sides = [widen(b,v,i) for b,v in zip(sides,(-1,1))]
                    r += i*(CROWN_PITCH-PITCH)
                crown=[(-r*cos(u),yt,z+r*sin(u)) for u in np.linspace(0,pi,135)]
                tube(('Salt ' if salt else 'Water ')+ident,sides[0]+crown+sides[1][::-1],S if salt else W,ss if salt else cs)
    for v,n,role in [(-1,'Water','Cold salt'),(1,'Steam','Hot salt')]:
        x=v*(106+25*(COLS-1))
        block(n+' sheet',(x,0,-13),(WIDTH+4,DEPTH,26),steel)
        block(n+' plenum',(x,0,-57),(WIDTH-5,DEPTH-10,66),W)
        block(n+' band',(x,0,-86),(WIDTH-3,DEPTH-8,9),navy)
        cyl(n+' nozzle',(x,0,-114),40,50,W)
        cyl(n+' flange',(x,0,-139),52,10,steel)
        cyl(n+' port',(x,0,-144),31,1,dark)
        plate(n.upper()+(' IN' if v<0 else ' OUT'),x,-DEPTH/2+4.2,-54,21)
        x+=v*25
        block(role+' sheet',(x,FRONT-11,CENTRE),(WIDTH-1,22,DEPTH-1),steel)
        block(role+' box',(x,FRONT-50,CENTRE),(WIDTH-8,60,DEPTH-11),S)
        block(role+' trim',(x,FRONT-78,CENTRE),(WIDTH-7,8,DEPTH-10),navy)
        cyl(role+' nozzle',(x,FRONT-105,CENTRE),35,48,S,'Y')
        cyl(role+' flange',(x,FRONT-130,CENTRE),45,10,steel,'Y')
        cyl(role+' port',(x,FRONT-135,CENTRE),28,1,dark,'Y')
        plate(role.upper()+(' OUT' if v<0 else ' IN'),x,FRONT-83,CENTRE+DEPTH/2-21.5,15)
    return tips
def inspect(tips):
    # Sample each centreline every 3 mm or less. Check separate tubes only.
    result={}
    for name,line in paths.items():
        s=np.linalg.norm(np.diff(line,axis=0),axis=1)
        pts=np.concatenate([np.linspace(a,b,max(1,int(np.ceil(l/3))),endpoint=False) for a,b,l in zip(line,line[1:],s)]+[line[-1:]])
        result[name]=pts
    from mathutils.kdtree import KDTree
    trees={}
    for name,pts in result.items():
        tree=KDTree(len(pts))
        for i,p in enumerate(pts):tree.insert(p,i)
        tree.balance();trees[name]=tree
    boxes={k:(pts.min(axis=0),pts.max(axis=0)) for k,pts in result.items()}
    shortest=(1e5,'','')
    for a,b in combinations(result,2):
        low,high=boxes[a]
        low_b,high_b=boxes[b]
        if (low_b-high>=shortest[0]).any() or (low-high_b>=shortest[0]).any():continue
        # Reject remote points using all three coordinates before the tree search.
        pts=result[b]
        keep=((pts>=low-shortest[0]) & (pts<=high+shortest[0])).all(axis=1)
        if not keep.any():continue
        distance=min(trees[a].find(p)[2] for p in pts[keep])
        shortest=min(shortest,(distance,a,b))
    # For an interior closest pair of line segments, sample errors add in
    # quadrature to the normal separation. Segment endpoints are sampled.
    assert shortest[0]**2 - 3**2 > 24**2,shortest
    checks={}
    for nm,x,y in tips:
        # Distance in plan to each projected crown polyline. Include the
        # straight risers where the crown is later than the open air tips.
        nearest=1e6
        for k,points in paths.items():
            if k.startswith('Air'):continue
            xy=points[points[:,2]>=TIP,:2]
            d=np.diff(xy,axis=0)
            q=xy[:-1]-[x,y]
            u=np.clip(-(d*q).sum(axis=1)/np.maximum((d*d).sum(axis=1),1e-12),0,1)
            nearest=min(nearest,float(np.min(np.linalg.norm(q+d*u[:,None],axis=1))))
        checks[nm]=round(nearest-12,3)
    assert len(checks)==2*ROWS*COLS//4
    assert sum(r>=10 for r in checks.values())==(0 if SPREAD else 2*((ROWS+1)//2))
    assert len(paths)==ROWS*COLS*9//4
    # At the centre plane the highest tube of the low bank and lowest
    # tube of the high bank define a transverse opening through all rows.
    apex={k:float(max(p[:,2])) for k,p in paths.items() if not k.startswith("Air")}
    w=[z for k,z in apex.items() if k.startswith("Water")]
    sa=[z for k,z in apex.items() if k.startswith("Salt")]
    gap=max(0,min(w)-max(sa)-24,min(sa)-max(w)-24)
    return {'clear_strip_at_centre_mm':round(gap,3),
            'projected_bank_overlap_at_centre_mm':round(max(0,min(max(sa),max(w))-max(min(sa),min(w))+24),3),
            'water_U':len(w),'salt_U':len(sa),'air':len(tips),
            'clear_vertical_bores':sum(r>=10 for r in checks.values()),'closest_sampled_distance_mm':shortest,'max_sample_spacing_mm':3,'vertical_clear_radius_from_air_axis_mm':checks}
def view(label,target,direction,span,w,h):
    target=Vector(target)*SCALE
    v=Vector(direction).normalized()
    q=(-v).to_track_quat('-Z','Y') if v.z>-.999 else Quaternion((1,0,0),pi)
    cam=bpy.data.cameras.new(label);cam.type='ORTHO';cam.ortho_scale=span*SCALE
    ob=bpy.data.objects.new(label,cam);sc.collection.objects.link(ob);ob.rotation_euler=q.to_euler()
    ob.location=target+v*3;ob.hide_set(True)
    sc.camera=ob;sc.render.resolution_x=w;sc.render.resolution_y=h
    for ar in bpy.context.screen.areas:
        if ar.type=='VIEW_3D':
            sp=ar.spaces.active;sp.overlay.show_overlays=False;sp.clip_start=.001;sp.clip_end=100
            sp.shading.type='SOLID';shade(sp.shading)
            reg=sp.region_3d;reg.view_location=target;reg.view_distance=span*.00205;reg.view_rotation=q;reg.view_perspective='ORTHO'
    return ob
def shade(sh):
    sh.light='STUDIO';sh.studio_light='paint.sl';sh.color_type='MATERIAL';sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.05;sh.curvature_valley_factor=.8
    sh.show_specular_highlight=True;sh.show_object_outline=False
def render(name):
    sc.render.filepath=str(OUT/(name+'.png'))
    bpy.ops.render.render(write_still=True)
def init(name):
    global sc
    sc=bpy.context.scene;sc.name=name
    sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
    sc.render.engine='BLENDER_WORKBENCH';sc.render.resolution_percentage=100
    sc.world=bpy.data.worlds.new(name);sc.world.color=(.885,.923,.948)
    sc.view_settings.view_transform='Standard'
    shade(sc.display.shading);sc.display.shading.background_type='WORLD'
    sc.display.render_aa='16'
    sc.render.image_settings.file_format='PNG'
    sc.render.film_transparent=False
def comparison():
    global sc
    stats={}
    for ident,offset,label in [('reverse',-STEP,'03   Water turns first'),('aligned',0,'02   Aligned starts'),('offset',STEP,'01   Salt turns first')]:
        if stats:bpy.ops.scene.new(type='EMPTY')
        init(label);tips=make(offset);bpy.context.view_layer.update()
        stats[label]=inspect(tips);print('CHECKS',stats[label],flush=True)
        bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=None
        sc['Salt turn elevation (mm)']=SALT_Z+max(-offset,0)
        sc['Water turn elevation (mm)']=SALT_Z+max(offset,0)
        sc['Concept']='Shortened legs. Partial headers only. Separate from plant. See docs/dual-u-study.md.'
        view('Crown detail',(0,0,1050+abs(offset)*.36),(.55,-1,.48),695,1120,980)
        render(ident)
        view('Front elevation',(0,0,1085),(0,-1,0),span(610,770,770),1050,850)
        render(ident+'-front')
        if offset==STEP:
            view('Bottom detail',(0,-80,195),(-.55,-1,.37),930,1240,1000);render('headers')
            view('Vertical from below',(0,0,910),(0,0,-1),580,1200,510)
            sc.camera.data.clip_start=2.98
            render('under')
            removed=[o for o in sc.objects if o.name.startswith(('Salt 1.','Water 1.','Air 1.','Salt 3.','Water 3.','Air 3.'))]
            for o in removed:o.hide_render=True
            view('Middle rows detail',(0,0,1045),(.68,1,.63),735,1250,1120);render('middle-rows')
            for o in removed:o.hide_render=False
        view('Assembly',(0,-45,565),(.52,-1,.28),1690,1000,1650)
        if offset==STEP:render('dual-u')
        # Keep every scene's Render command from overwriting the inspection stills.
        sc.render.filepath='//review-'+ident+'.png'
    (OUT/'checks.json').write_text(json.dumps(stats,indent=2)+'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'dual-u.blend'))

def cut_faces(reference=False):
    """Orthographic section with the far half removed to expose the gaps."""
    global sc,paths
    originals=paths
    paths={}
    label='10   Section   |   Original spacing' if reference else '09   Section   |   Wider spacing'
    if LIFT and not reference:label='09   Section   |   Longer legs'
    sc=bpy.data.scenes.new(label)
    bpy.context.window.scene=sc
    init(label)
    group=collection(label+'   |   Midspan profiles only')
    for name,points in originals.items():
        if name.startswith('Air'):continue
        _,y,z=points[np.argmax(points[:,2])]
        if reference:
            i=int(name.split('.')[1])-1
            z-=i*(CROWN_PITCH-PITCH)
        # A thin open ring per actual tube in the section, viewed along X.
        tube(label[:2]+' '+name, [(-1,y,z),(1,y,z)], S if name.startswith('Salt') else W, group)
    paths=originals
    view(label,(0,0,SALT_Z+333),(1,0,0),675,1350,1040)
    render('reference-cut' if reference else 'lift-cut' if LIFT else 'spread-cut')
    sc.render.filepath='//review-'+label[:2]+'.png'

def expanded():
    global sc
    init('01   Longer legs   |   Full bundle' if LIFT else '01   Spreading bends   |   Full bundle' if SPREAD else '01   Water first   |   Full bundle')
    tips=make(-STEP)
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=None
    check=inspect(tips)
    upper = [p[p[:,2]>=TIP] for k,p in paths.items() if not k.startswith("Air")]
    top = np.concatenate(upper)
    check.update(crown_width_mm=round(float(np.ptp(top[:,0]))+24,2),
                     crown_height_above_air_outlets_mm=round(float(top[:,2].max())+12-TIP,2),
                     leg_extension_at_fixed_radius_mm=[round(i*LEG_STEP,2) for i in range(COLS)])
    if CUSTOM:
        # Find common openings between the actual projected tube crowns,
        # using the union of all rows at x=0.
        mid = sorted(set(round(float(max(p[:,2]))-SALT_Z,3) for k,p in paths.items()
                         if not k.startswith('Air')))
        windows = [(round(lo+12,2),round(hi-12,2)) for lo,hi in zip(mid,mid[1:]) if hi-lo>24]
        assert len(windows)==11
        check.update(crown_pitch_mm=CROWN_PITCH, straight_pitch_mm=PITCH,
                     at_midspan_clear_intervals_above_water_turn_mm=windows,
                     at_midspan_gap_widths_mm=[round(b-a,2) for a,b in windows])
    print('RESULT',check,flush=True)
    (OUT/'checks.json').write_text(json.dumps(check,indent=2)+'\n')
    full=sc
    full['Salt turn elevation (mm)']=SALT_Z+STEP
    full['Water turn elevation (mm)']=SALT_Z
    full['Concept']='Shortened legs and header placeholders. See docs/dual-u-study.md'
    if LIFT:
        full['Additional leg length per position (mm)']=LEG_STEP
        full['Crown vertical pitch (mm)']=CROWN_PITCH
    if SPREAD:
        full['Crown pitch (mm)']=CROWN_PITCH
        full['Transition above outlets (mm)']=SALT_Z-TIP
    view('Lower connections',(0,-90,270),(-.41,-1,.43),1520,1280,860)
    render('headers')
    view('Full bundle',(0,-60,1050 if SPREAD else 960 if LIFT else 915),(.50,-1,.36),2920 if SPREAD else 2690 if LIFT else 2570,1120,1580)
    render('assembly')
    full.render.filepath='//whole.png'
    def detail(label,frame,name,omit=(),clip=None):
        global sc
        sc=bpy.data.scenes.new(label)
        for o in full.objects:
            if o.type!='CAMERA' and 'outside_mm' in o and not o.name.startswith(omit):
                sc.collection.objects.link(o)
        bpy.context.window.scene=sc
        init(label)
        cam=view(label,*frame)
        if clip:cam.data.clip_start=clip
        render(name)
        sc.render.filepath='//review-'+name+'.png'
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.camera=cam
                space.region_3d.view_perspective='CAMERA'
                space.region_3d.view_camera_zoom=10
    # Leave room for the additional crown height and width.
    def span(old, wide, lift=None): return wide if SPREAD else lift if LIFT and lift is not None else old
    detail('02   Crown   |   All rows',((0,0,SALT_Z+span(145,105,188)),(.60,-1,.55),span(1120,1380,1190),1340,1120),'crown')
    detail('03   Front   |   All rows',((0,0,SALT_Z+span(172,139,223)),(0,-1,0),span(825,1110,970),1280,975),'front')
    hide=tuple(f'{kind} {row}.' for row in [1,2,3,4,6,7,8] for kind in ['Air','Salt','Water'])
    detail('04   Interior   |   One row pair',((0,0,SALT_Z+span(148,112,192)),(-.44,1,.29),span(940,1170,1010),1260,1060),'inside',hide)
    detail('05   Looking up   |   At outlets',((0,0,TIP),(0,0,-1),span(830,970),1530,1020),'up',clip=2.985)
    detail('06   Crown   |   Midplane section',((0,0,SALT_Z+span(286,333,333)),(1,0,0),span(610,770,770),1230,830),'section',clip=3)
    detail('07   From above   |   Air rows',((0,0,SALT_Z+span(135,180,180)),(.42,-.58,1),span(1140,1410,1230),1230,1010),'over')
    if CUSTOM:
        detail('08   Across all rows   |   Lateral gaps',((0,0,SALT_Z+336),(0,-1,0),440,1320,1080),'lateral')
        cut_faces()
        cut_faces(reference=True)
    start=bpy.data.scenes['02   Crown   |   All rows'] if CUSTOM else full
    bpy.context.window.scene=start
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.camera=start.camera
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=8
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('longer-legs.blend' if LIFT else 'spread.blend' if SPREAD else 'water-first.blend')),compress=True)

if EXPANDED:expanded()
else:comparison()
