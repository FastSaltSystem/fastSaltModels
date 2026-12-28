"""Compare rectangular steam generator envelopes in the current building. Blender 5.2."""
import bpy, json, math, sys
from pathlib import Path
import numpy as np
from mathutils import Vector, geometry
from math import sin,cos,pi
ROOT=Path.cwd()
OUT=ROOT/'outputs/sg-building-fit'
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
# Same whole rows, pitch and allowance for spread as the rectangular comparison.
def envelope(a,k):
    m=math.ceil(1634/k)
    w=.400+.084*(4*k+1)
    raw=.0492*(m+1)
    length=max(raw,a*w)
    return dict(aspect=a,length=length,width=length/a,raw=raw,lower=.530+.446*(k-1),
                heated=8.085,crown=.4222+.1524*k,groups=k,rows=m)
specs=[envelope(4,7),envelope(8,5)]
angles=[pi,pi/3,-pi/3]
def frame(angle):
    return np.array([[cos(angle),sin(angle),0],[-sin(angle),cos(angle),0],[0,0,1.]])
obs=[o for o in src.objects if o.type=='MESH' and not o.name.startswith('equipment.steam_generator_')]
def category(n):
    for pattern,key in [('equipment.coolant_pump','Pump'),('equipment.catwalk_stair','Stair'),
            ('site.fresh_air.','Fresh air ring'),('connections.air.reactor.','Vessel duct'),
            ('connections.air.generator','Old air branch'),('connections.coolant_transfer','Coolant transfer'),('connections.loop_','Coolant loop'),
            ('connections.secondary_headers','Water or steam header'),('building.equipment','Door'),
            ('equipment.maintenance_laydown','Laydown'),('site.salt_distribution','Fuel services'),
            (('site.fuel_pressure','N-700','G-700'),'Gas service'),('Tray','Gas tray'),('coolant.pid','Coolant P&ID')]:
        if n.startswith(pattern):return key
    return n.split('.')[0]
def corners(o):
    return np.array([o.matrix_world @ Vector(p) for p in o.bound_box])
bounds={o:corners(o) for o in obs}
cache={}
def mesh(o):
    if o not in cache:
        d=o.data
        v=np.empty((len(d.vertices),3),np.float32)
        d.vertices.foreach_get('co',v.ravel())
        mat=np.array(o.matrix_world)
        t=np.empty((len(d.loop_triangles),3),np.int32)
        d.loop_triangles.foreach_get('vertices',t.ravel())
        cache[o]=(v@mat[:3,:3].T+mat[:3,3],t)
    return cache[o]
# Clip candidate triangles to the interior of the proposed oriented box.
def clip(poly,j,sign,r):
    result=[]
    a=poly[-1]
    d=r-sign*a[j]
    for b in poly:
        e=r-sign*b[j]
        if (e>=0)!=(d>=0): result.append(a+(b-a)*(d/(d-e)))
        if e>=0:result.append(b)
        a,d=b,e
    return result
def screen(spec,angle,radius=14,offset=0):
    w,L=spec['width'],spec['length']
    H=spec['lower']+spec['heated']+spec['crown']
    M=frame(angle)
    origin=np.array([radius,offset,floor+H/2])
    half=np.array([w,L,H])/2-.001
    hits={}
    for o,bb in bounds.items():
        q=bb@M.T-origin
        if (q.min(0)>half).any() or (q.max(0)<-half).any():continue
        v,t=mesh(o)
        p=v@M.T-origin
        tris=p[t]
        cand=tris[((tris.min(1)<=half)&(tris.max(1)>=-half)).all(1)]
        if len(cand)==0:continue
        inside=(np.abs(cand)<=half).all((1,2))
        pts=list(cand[inside].reshape(-1,3))
        for tri in cand[~inside]:
            poly=list(tri)
            for j in range(3):
                if poly:poly=clip(poly,j,1,half[j])
                if poly:poly=clip(poly,j,-1,half[j])
            pts.extend(poly)
        if len(pts):
            pts=np.array(pts)
            hull=geometry.convex_hull_2d([Vector(p[:2]) for p in pts])
            hits[o.name]=dict(group=category(o.name),hull=pts[hull,:2].tolist(),
                              z=(pts[:,2].min()+H/2,pts[:,2].max()+H/2))
    return hits
report={}
for o in obs:
    if o.name.startswith('site.fresh_air.inner.'):
        v=mesh(o)[0];print(o.name,np.percentile(np.linalg.norm(v[:,:2],axis=1),[0,10,50,95,100]))
ring=min(np.linalg.norm(mesh(o)[0][:,:2],axis=1).min() for o in obs if o.name.startswith('site.fresh_air.inner.'))
for sp in specs:
    a=sp['aspect']
    outer=math.hypot(14+sp['width']/2,sp['length']/2)
    row=report[a]=dict(sp,wall_gap=20.35-outer,outer_radius=outer,minimum_ring_vertex_radius=float(ring),units=[])
    for i,angle in enumerate(angles,1):
        orig=src.objects[f'equipment.steam_generator_{i}.casing']
        assert np.allclose(corners(orig).mean(0)[:2],14*frame(angle)[0,:2],atol=.001)
        hits=screen(sp,angle)
        row['units'].append(hits)
        from collections import Counter
        print(a,i,Counter(d['group'] for d in hits.values()),flush=True)
    print('Outer radius',outer,'ring',ring,flush=True)
(OUT/'fit.json').write_text(json.dumps(report,indent=1))
# Matched oblique and plan views. Source geometry stays at its surveyed position.
for s in list(bpy.data.scenes):
    if s!=src:bpy.data.scenes.remove(s)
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
tall=col('Full columns and overhead lines')
short=col('Sectioned wall columns')
fixed=col('Building and installed equipment')
old=col('Old SG services | toggle for context')
high=col('Overhead air ring | hidden for clarity')
wall=col('42 m building | low cut with door opening')
arc(wall,'Concrete | 650 mm',20.35,21,floor,floor+1.15,concrete,25,371)
arc(wall,'Wall cap',20.34,21.01,floor+1.15,floor+1.20,steel,25,371)
def old_service(n):
    return n.startswith(('connections.air.generator_','connections.loop_','coolant.pid.AC-10','coolant.pid.routes.L-10','coolant.pid.routes.G-10')) or ('secondary_headers' in n and 'branch' in n) or ('coolant.pid.symbols.' in n and ('-10' in n or '-20' in n))
for ob in obs:
    n=ob.name
    target=high if n.startswith(('connections.air.hot_header','connections.air.stack_connection')) else old if old_service(n) else fixed
    if n.startswith(('building.shell.pilaster','connections.secondary_headers.steam_common_header','coolant.pid.routes.H-401')):
        target=tall
    target.objects.link(ob)
    if n.startswith('building.shell.pilaster'):
        bb=bounds[ob]
        lo=bb.min(0)
        hi=bb.max(0)
        if lo[2]<floor+1.5:
            o=box(short,'Cut | '+n,(*((lo+hi)/2)[:2],floor+1.03),(.45,.45,2.06),concrete,.024)
def text_at(c,n,where,size):
    d=bpy.data.curves.new(n,'FONT')
    d.body=n;d.size=size;d.align_x='CENTER';d.align_y='CENTER';d.materials.append(ink)
    ob=bpy.data.objects.new(n,d);ob.location=where;c.objects.link(ob)
    return ob
def arrange(sp):
    a=sp['aspect']
    w,L=sp['width'],sp['length']
    h=sp['lower']+sp['heated']+sp['crown']
    full=col(f'{a} to 1 | Three generator envelopes')
    plan=col(f'{a} to 1 | Footprints and projected conflicts')
    wire=col(f'{a} to 1 | Outlines only')
    for j,t in enumerate(angles,1):
        M=frame(t)
        pos=lambda x,y,z:tuple(np.array([14+x,y,floor+z])@M)
        tag=f'SG {j} | {a} to 1 | '
        def block(c,n,x,y,z,dx,dy,dz,m,b=.0):
            o=box(c,tag+n,pos(x,y,z),(dx,dy,dz),m,b)
            o.rotation_euler.z=t
            return o
        z=0
        for key,m in [('lower',gold),('heated',teal),('crown',dark)]:
            dz=sp[key]
            o=block(full,key,0,0,z+dz/2,w,L,dz,m,.035)
            o['layout_only']=True
            o['generator']=j
            o['width_m']=w;o['length_m']=L;o['overall_height_m']=h
            z+=dz
        for side in [-1,1]:
            for end in [-1,1]:
                block(full,'corner',side*(w/2-.04),end*(L/2-.04),h/2,.08,.08,h,steel,.01)
            for y in np.linspace(-L/2,L/2,round(L/1.85)+1)[1:-1]:
                block(full,'rib',side*(w/2-.01),y,sp['lower']+sp['heated']/2,.025,.045,sp['heated'],panel)
            for y in np.linspace(-L/2,L/2,round(L/1.85)+1)[1:-1]:
                if side==1:block(full,'crown joint',0,y,h-.01,w-.1,.035,.024,panel)
        for key,z in [('bottom',sp['lower']),('top',h-sp['crown'])]:
            block(full,key+' seam',0,0,z,w+.01,L+.01,.072,steel)
        block(plan,'top projection',0,0,h-.02,w,L,.04,dark)
        block(plan,'plan area',0,0,h+.008,w-.13,L-.13,.019,teal)
        for part in (full,plan):
            text_at(part,'SG '+str(j),pos(0,0,h+.065),.69)
        for x in [-w/2,w/2]:
            for y in [-L/2,L/2]:
                block(wire,'upright',x,y,h/2,.06,.06,h,teal)
            for z in [.04,h]:
                block(wire,'long edge',x,0,z,.06,L,.06,teal)
        for y in [-L/2,L/2]:
            for z in [.04,h]:
                block(wire,'short edge',0,y,z,w,.06,.06,teal)
        for n,d in report[a]['units'][j-1].items():
            if old_service(n):continue
            poly=d['hull']
            if len(poly)<3:continue
            is_hard=d['group'] in ('Stair','Pump')
            p=[pos(x,y,h+(.045 if is_hard else .034)) for x,y in poly]
            o=geom(plan,'Overlap | '+n,p,[tuple(range(len(p)))],red if is_hard else orange)
            o['source']=n
            o['height_range_m']=list(d['z'])
    return full,plan,wire
def scene(name,c,plan,stem,show_old=False):
    sc=bpy.data.scenes.new(name)
    win.scene=sc
    for group in [fixed,wall,c,old,high,tall,short]:sc.collection.children.link(group)
    layer=sc.view_layers[0].layer_collection.children
    layer[high.name].exclude=True
    layer[tall.name].exclude=not show_old
    layer[short.name].exclude=show_old
    layer[old.name].exclude=not show_old
    cam=bpy.data.objects.new(name+' camera',bpy.data.cameras.new(name))
    sc.collection.objects.link(cam)
    at=Vector((0,0,-2.4 if not plan else 0))
    eye=Vector((0,0,1) if plan else (0.49,-1,1.10)).normalized()
    cam.location=at+eye*83
    if not plan:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=51 if plan else 57
    sc.camera=cam
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH'
    sc.view_settings.view_transform='Standard'
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.25;sh.curvature_valley_factor=1.1
    sh.show_specular_highlight=False
    sc.display.render_aa='16'
    sc.world=bpy.data.worlds.new(name+' world')
    sc.world.color=(.91,.94,.97)
    sc.render.resolution_x=1450 if plan else 1700
    sc.render.resolution_y=1360 if plan else 1400
    sc.render.resolution_percentage=100
    sc.render.filepath='//'+stem+'.png'
    sc.render.image_settings.file_format='PNG'
    sc['description']='Envelope study. Red marks pumps and stairs. Orange marks retained services. Original SG branches on outline scenes only.'
    return sc
groups=[arrange(s) for s in specs]
scenes=[]
for idx,(desc,plan) in enumerate([('Building',False),('Plan',True),('Old services',False)]):
    for j,sp in enumerate(specs):
        a=sp['aspect']
        scenes.append(scene(f'{2*idx+j+1:02}   {a} to 1   |   {desc}',groups[j][idx],plan,['view','plan','routes'][idx]+str(a),idx==2))
src.name='07   Original layout   |   Reference'
win.scene=scenes[0]
for s in scenes:
    assert all(f'equipment.steam_generator_{j}.casing' not in s.objects for j in range(1,4))
    assert all(f'equipment.coolant_pump_{j}.motor_envelope' in s.objects for j in range(1,4))
    assert s.camera and s.camera.type=='CAMERA'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.use_local_camera=False
            sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
            sp.shading.studio_light='paint.sl';sp.shading.show_cavity=True
            sp.overlay.show_overlays=False
            sp.region_3d.view_distance=40
            sp.region_3d.view_location=(0,0,-2)
            sp.region_3d.view_rotation=scenes[0].camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=0
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'WISTR-generator-fit.blend'),compress=True,relative_remap=False)
for sc in scenes[:4]:
    print('Render',sc.name,flush=True)
    bpy.ops.render.render(scene=sc.name,write_still=True)
