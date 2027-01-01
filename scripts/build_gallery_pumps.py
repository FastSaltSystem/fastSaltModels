"""Install three sealed mixed-flow pumps. See docs/gallery-pumps.md."""
import sys, json, bmesh
from math import sin, cos, pi, tan
from mathutils.bvhtree import BVHTree

from pathlib import Path
import bpy
from mathutils import Vector, Matrix


src=Path(__file__).resolve().parents[1]/'outputs'
quick='--quick' in sys.argv
out=src/('gallery-pumps-quick' if quick else 'gallery-pumps')
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-installed/WISTR-installed-gallery.blend'),load_ui=False)
win=bpy.context.window
def col(name):
    return bpy.data.collections[name]
def group(n):
    return bpy.data.collections.new(n)
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_world@Vector(p) for p in o.bound_box))]
def mat(label,hexcode):
    m=bpy.data.materials.new(label)
    m.diffuse_color=tuple((int(hexcode[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
shots=[]
def view(title,key,groups,point,eye,width,h=1360,w=2080):
    sc=bpy.data.scenes.new(title)
    win.scene=sc;sc.name=title
    for g in groups:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    sc.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*130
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



site=next(s for s in bpy.data.scenes if s.name.startswith('11 '))
gallery=next(s for s in bpy.data.scenes if s.name.startswith('10 '))
win.scene=site
bpy.context.view_layer.update()
pumps=col('Circulation pumps | existing locations')
loops=[col(f'Loop {k} | new connections') for k in 'ABC']
stations=group('Pump service | nitrogen source and coolant receiver')
lines=group('Pump service | supply and return')
for s in (site,gallery):
    for c in (stations,lines):s.collection.children.link(c)

# Only the utility equipment needed for this run. Do not bring the old reactor,
# smaller silo or old steam generators back into the gallery.
prefixes=('equipment.nitrogen_supply.', 'coolant.pid.B-404.',
          'coolant.pid.routes.N-600','coolant.pid.routes.H-601',
          'coolant.pid.routes.G-403','coolant.pid.routes.N-603',
          'coolant.pid.B-401.','site.nitrogen_distribution.')
with bpy.data.libraries.load(str(src/'site-coolant-pid/WISTR-coolant-gas-return.blend')) as (f,t):
    t.objects=[n for n in f.objects if n.startswith(prefixes) and
               not n.startswith(('site.nitrogen_distribution.station_',))]
for ob in t.objects:
    if ob.type in {'MESH','CURVE'}:
        stations.objects.link(ob)
        ob.hide_render=ob.hide_viewport=False
bpy.context.view_layer.update()
for o in stations.objects:
    if o.parent:
        world=o.matrix_world.copy()
        o.parent=None
        o.matrix_world=world

    # The larger TK-401 enclosure now occupies the former gas station site.
    if o.name.startswith('coolant.pid.B-401.'):
        o.location.y+=2.60
    if o.name.startswith(('coolant.pid.routes.G-403','coolant.pid.routes.N-603')):
        for pt in o.data.splines[0].points:
            w=o.matrix_world@pt.co.xyz
            if w.y<27.2 and w.x>14:
                w.y+=2.60
                pt.co=(*(o.matrix_world.inverted()@w),1)
bpy.context.view_layer.update()

with bpy.data.libraries.load(str(src/'salt-pump/WISTR-mixed-flow-pump.blend')) as (f,t):
    t.scenes=['02 | Complete drive and casing']
unit=group('Mixed-flow cartridge | complete pump')
for o in t.scenes[0].objects:
    if o.type=='MESH':
        assert o.parent is None
        unit.objects.link(o)
bpy.data.scenes.remove(t.scenes[0])
def port(name):
    halves=[o for o in unit.objects if o.name.startswith(name+' | tube')]
    assert len(halves)==2 and all(o['OD_mm_illustrative']==25 for o in halves)
    return Vector(halves[0]['end_m']),halves[0].active_material
supply,blue=port('Gas supply')
leak,purple=port('Leakage return')
print('Ports',supply,leak,blue.name,purple.name,flush=True)
# Leave extra space beside the side nozzle on the lower flange. Move
# each washer and head together, only in this installed copy.
shifted=[]
for o in unit.objects:
    if not o.name.startswith(('Washer','Hex head')):continue
    x,y,z=[sum(b)/2 for b in bounds(o)]
    if x>1.18 and abs(y)<.15 and z<-.73:
        o.data=o.data.copy()
        o.data.transform(Matrix.Rotation((1 if y>0 else -1)*pi/32,4,'Z'))
        shifted.append(o.name)
assert len(shifted)==4,shifted
# Require the complete insulated thermal-break assembly, not the old envelope.
features={'Zirconia spacer ':16,'M24 stud ':16,'Belleville ':64,'Radial guide ':4,
          'Cooling fin ':96,'Pedestal rib':12,'Insulation infill':2}
for prefix,count in features.items():
    actual=sum(o.name.startswith(prefix) for o in unit.objects)
    assert actual==count,(prefix,actual,'Rebuild the standalone pump before the gallery')
instances=[]
for i,k in enumerate('ABC'):
    old=[o for o in pumps.objects if o.name.startswith('P-'+k) and
         (' | ' not in o.name or any(n in o.name for n in
          ('volute_envelope','bearing_pedestal','motor_envelope','motor_top')))]
    assert len(old)==5
    center=Vector([sum(pair)/2 for pair in bounds(next(o for o in old if 'volute' in o.name))])
    for o in old:bpy.data.objects.remove(o,do_unlink=True)
    ob=bpy.data.objects.new(f'P-{101+i} | Loop {k}',None)
    ob.instance_type='COLLECTION'
    ob.instance_collection=unit
    ob.location=center
    ob.empty_display_size=.1
    pumps.objects.link(ob)
    instances.append(ob)
    # The old full-radius discharge jacket ran inside the flange and cover bolts.
    # Taper ONLY the cladding envelope at the nozzle. Preserve all ring centers.
    cold=next(o for o in loops[i].objects if o.name.startswith(k+' cold.'))
    cold.data=cold.data.copy()
    verts=cold.data.vertices
    assert len(verts)%64==0
    for end in range(len(verts),0,-64):
        ring=verts[end-64:end]
        # Sum in double precision so tapering preserves the discharge plane.
        mid=Vector(tuple(sum(v.co[axis] for v in ring)/len(ring) for axis in range(3)))
        distance=(cold.matrix_world@mid-(center+Vector((1.18,0,0)))).length
        if end==len(verts):assert distance<1e-4
        if distance>=.9:break
        for v in ring:
            v.co=mid+(v.co-mid).normalized()*(.7625+.325*max(0,distance-.26)/.64)
    # Insert a short straight bare neck where the last sweep interval would
    # otherwise interpolate the insulation across the projecting bolt heads.
    bm=bmesh.new()
    bm.from_mesh(cold.data)
    bm.verts.ensure_lookup_table()
    pairs=[(bm.verts[-64+k],bm.verts[-128+k]) for k in range(64)]
    for a,b in pairs:
        assert b.co.x-a.co.x>.28
        edge,mid=bmesh.utils.edge_split(bm.edges.get((a,b)),a,.5)
        mid.co=a.co+Vector((.28,0,0))
    bm.to_mesh(cold.data)
    bm.free()
    cold.data.update()
    cold['nozzle_jacket']='Taper to 1.525 m OD at pump'


# Round tangent bends on the centerline. Retain the unsmoothed waypoints for
# endpoint and tee verification, and the sweep path for the overview overlay.
routes={}
def run(name,points,m,r=.0125,bend=.09,c=lines,ports=None):
    p=list(map(Vector,points))
    v=[p[0]]
    for a,b,d in zip(p,p[1:],p[2:]):
        u=(b-a).normalized()
        w=(d-b).normalized()
        angle=u.angle(w)
        off=min(bend*tan(angle/2),.45*(b-a).length,.45*(d-b).length)
        R=off/tan(angle/2)
        n=u.cross(w).normalized().cross(u)
        q=b-u*off
        for j in range(11):
            t=angle*j/10
            v.append(q+R*(sin(t)*u+(1-cos(t))*n))
    v.append(p[-1])
    cr=bpy.data.curves.new(name,'CURVE')
    cr.dimensions='3D'
    cr.bevel_depth=r
    cr.bevel_resolution=4
    cr.use_fill_caps=True
    sweeps=[v]
    if ports:
        inlet,outlet=ports
        def between(a,x,b):
            return abs((a-x).length+(b-x).length-(a-b).length)<1.e-5
        i,= [i for i,(a,b) in enumerate(zip(v,v[1:]))
             if between(a,inlet,b) and between(a,outlet,b)]
        sweeps=[v[:i+1]+[inlet],[outlet]+v[i+1:]]
    for sweep in sweeps:
        poly=cr.splines.new('POLY')
        poly.points.add(len(sweep)-1)
        for pt,x in zip(poly.points,sweep):pt.co=(*x,1)
    ob=bpy.data.objects.new(name,cr)
    c.objects.link(ob)
    cr.materials.append(m)
    ob['service']='Nitrogen supply' if m==blue else 'Leakage return'
    ob['OD_mm_illustrative']=round(2000*r)
    if c==lines:routes[name]=dict(points=[list(x) for x in p],OD_mm=round(2000*r))
    return ob

# D-090 / Sheet 6. The supply tube ends at the unions, leaving a real gap
# between its sweeps. Dimensions are illustration allowances in metres.
regulators=group('Pump service | mechanical differential regulators')
for scene in (site,gallery):
    scene.collection.children.link(regulators)
amber=mat('Regulator | amber diaphragm shell','e99325')
alloy=mat('Regulator | stainless','a5bac7')
slate=mat('Regulator | trim','354964')
seal=mat('Regulator | gasket','213540')
regdata={}
def regulator(index, pump, center):
    suffix='ABC'[index]
    tag='PDCV-604'+suffix
    branch='N-604'+suffix
    origin=Vector(center)
    # Revolve profiles about the line or actuator axis. The valve body is
    # an envelope, without internal trim, spring sizing or a flow model.
    def turn(part,profile,material,axis='Z',offset=(0,0,0),n=48):
        verts=[];faces=[]
        for d,r in profile:
            for j in range(n):
                a=2*pi*j/n
                u,v=r*cos(a),r*sin(a)
                verts.append({'X':(d,u,v),'Y':(u,d,-v),'Z':(u,v,d)}[axis])
        for k in range(len(profile)-1):
            for j in range(n):
                a=k*n+j;b=k*n+(j+1)%n
                faces.append((a,b,b+n,a+n))
        faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
        mesh=bpy.data.meshes.new(tag+' | '+part)
        mesh.from_pydata(verts,[],faces)
        mesh.materials.append(material)
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh)
        obj.location=origin+Vector(offset)
        regulators.objects.link(obj)
        obj['pid_tag']=tag
        return obj
    body=turn('Body',[(-.089,.022),(-.078,.030),(-.062,.030),(-.044,.037),
                      (-.028,.052),(.028,.052),(.044,.037),(.062,.030),
                      (.078,.030),(.089,.022)],alloy,'X')
    body['branch']=branch
    body['reference_pump']=pump
    body['reference_status']='Capped boss only. Coolant pressure pickup unresolved.'
    body['selection']='Mechanical differential-pressure regulator, illustrative envelope'
    for s,label in ((-1,'Inlet'),(1,'Outlet')):
        def side(name,profile,m,n=48):
            turn(label+' '+name,sorted((s*d,r) for d,r in profile),m,'X',n=n)
        side('tail',[(.089,.022),(.133,.022),(.143,.018),(.155,.018)],alloy)
        side('union',[(.095,.026),(.10,.034),(.124,.034),(.129,.026)],slate,6)
        side('band',[(.143,.019),(.150,.019)],blue)
    turn('Sump',[(-.066,.028),(-.060,.036),(-.033,.036)],slate)
    turn('Neck',[(.035,.036),(.062,.036),(.071,.053),(.076,.053)],slate)
    turn('Lower case',[(.076,.053),(.098,.090),(.099,.116),(.111,.116)],alloy)
    turn('Diaphragm joint',[(.111,.115),(.116,.115)],seal)
    turn('Bonnet',[(.116,.116),(.127,.116),(.129,.094),(.146,.086),(.163,.062),
                   (.173,.041),(.213,.041),(.219,.035)],amber)
    turn('Lock nut',[(.219,.028),(.235,.028)],slate,n=6)
    turn('Adjuster cap',[(.235,.016),(.259,.016),(.262,.014)],alloy,n=6)
    for j in range(12):
        a=(j+.5)*pi/6
        off=(.105*cos(a),.105*sin(a),0)
        turn('Bolt %02d'%j,[(.127,.009),(.135,.009),(.136,.008)],alloy,offset=off,n=6)
        turn('Nut %02d'%j,[(.091,.009),(.099,.009)],slate,offset=off,n=6)
    # The capped reference represents the unassigned pickup. The blue tube
    # shows local downstream sensing. No penetration of the coolant casing.
    turn('Reference boss',[(-.113,.012),(-.062,.012)],alloy,'Y',(0,0,.149))
    turn('Reference cap',[(-.128,.015),(-.113,.015)],slate,'Y',(0,0,.149),6)
    turn('Outlet tap',[(-.053,.009),(-.022,.009)],slate,'Y',(.070,0,0),6)
    turn('Sense union',[(-.116,.009),(-.060,.009)],slate,'Y',(.037,0,.089),6)
    feedback=run(tag+' | Outlet sensing',[origin+Vector(p) for p in
        ((.070,-.053,0),(.070,-.145,0),(.070,-.145,.089),(.037,-.145,.089),
         (.037,-.116,.089))],blue,.004,.016,regulators)
    feedback['pid_tag']=tag
    feedback['service']='Downstream nitrogen pressure sensing'
    regdata[tag]=dict(branch=branch,reference_pump=pump,center_m=list(origin),
                      reference=body['reference_status'],span_m=.310)
    return [origin+Vector((d,0,0)) for d in (-.155,.155)]

# The clean branch taps N-600 at the west wall, ahead of H-601.
# Return to a separate face on B-404, leaving the top G-403 port in place.
sx,rx=-18.23,-18.46
sz,rz=-.54,-.32
sy,ry=23.4,23.65
bottom=instances[-1].location.y
run('Seal nitrogen | N-600 to row',[(-7.4,sy,-4.45),(-7.4,sy,sz),(-14.0,sy,sz),
    (-14.0,10.0,sz),(sx,10.0,sz),(sx,bottom,sz)],blue,.025,.22)
run('Seal leakage | row to B-404',[(rx,bottom+1.2,rz),(rx,10.23,rz),
    (-14.23,10.23,rz),(-14.23,ry,rz),(-6.,ry,rz),(-6.,ry,-5.18),
    (-6.,28.,-5.18),(.85,28.,-5.18),(.85,28.,-7.65),(1.375,28.,-7.65)],purple,.025,.20)
for i,ob in enumerate(instances):
    tag=ob.name.split()[0]
    x,y,z=ob.location
    a=ob.location+supply
    b=ob.location+leak
    ports=regulator(i,tag,(-17.715,y,-1.52))
    run(tag+' | supply',[(sx,y,sz),(-18.,y,sz),(-18.,y,-1.52),(-17.43,y,-1.52),
                        (-17.43,y,a.z),a],blue,ports=ports)
    run(tag+' | return',[b,(-15.57,y,b.z),(-15.57,y,-1.46),(-15.57,y+1.2,-1.46),
                         (-17.99,y+1.2,-1.46),(-17.99,y+1.2,rz),(rx,y+1.2,rz)],purple)
    for xx,yy,zz,m,label in [(sx,y,sz,blue,'makeup'),(rx,y+1.2,rz,purple,'leakage')]:
        run(tag+' | '+label+' collar',[(xx,yy-.045,zz),(xx,yy+.045,zz)],m,.035)
bpy.context.view_layer.update()


# Cut the service penetrations in the enclosing shell, including the
# original utility entries missing in this simplified gallery.
tools=group('Pump service | openings')
site.collection.children.link(tools)
def bore(target,name,axis,depth,center,r=.058):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40,radius=r,depth=depth,location=center,
                                      rotation=(pi/2 if axis=='Y' else 0,pi/2 if axis=='X' else 0,0))
    cutter=bpy.context.object
    cutter.name=name
    tools.objects.link(cutter)
    for c in list(cutter.users_collection):
        if c!=tools:c.objects.unlink(cutter)
    cutter.hide_render=cutter.hide_viewport=True
    cutter.display_type='WIRE'
    mod=site.objects[target].modifiers.new(name,'BOOLEAN')
    mod.object=cutter
    mod.operation='DIFFERENCE'
    mod.solver='EXACT'
bore('Lower drum','Clean supply sleeve','Y',2.2,(-14,15.2,sz))
bore('Lower drum','Leakage sleeve','Y',2.2,(-14.23,15,rz))
bore('site.combined_process.roof.001','Return entry','Z',.6,(-6,ry,-3.975))
bore('Receiving wall 0','N-603 opening','Y',.8,(14.4,36.32,-7.50))
bore('site.combined_process.north_10.001','G-403 entry','Y',.8,(1.8,30.8,-4.62),.09)
bore('West','G-403 exit','X',.8,(12.82,32.,-4.62),.09)
bpy.context.view_layer.update()

# Compare actual swept surfaces, including the instanced pump meshes.
graph=bpy.context.evaluated_depsgraph_get()
def shape(ob,shift=Vector()):
    box=[(a+d,b+d) for (a,b),d in zip(bounds(ob),shift)]
    cache=[]
    def tree():
        if not cache:
            ev=ob.evaluated_get(graph)
            mesh=ev.to_mesh()
            cache.append(BVHTree.FromPolygons([ev.matrix_world@v.co+shift for v in mesh.vertices],
                                               [p.vertices[:] for p in mesh.polygons]))
            ev.to_mesh_clear()
        return cache[0]
    return ob.name,box,tree
def overlap(u,v):
    return all(a<=d and b>=c for (a,b),(c,d) in zip(u[1],v[1])) and bool(u[2]().overlap(v[2]()))
service=[shape(o) for o in lines.objects]
siteparts=[shape(o) for o in site.objects if o.type in {'MESH','CURVE'} and
           not o.hide_render and o.name not in lines.objects and o.name not in stations.objects
           and o.name not in regulators.objects
           and bounds(o)[0][1]>-25]
machines=[shape(o,p.location) for p in instances for o in unit.objects]
utility=[shape(o) for o in stations.objects]
def check(a,b):
    return [(i[0],j[0]) for i in a for j in b if overlap(i,j)]
hardware=[shape(o) for o in regulators.objects]
reg_hits=check(hardware,siteparts+machines+utility+service)
unexpected=[(a,b) for a,b in reg_hits if not (
    a.endswith(('Inlet tail','Outlet tail')) and b==regdata[a.split()[0]]['reference_pump']+' | supply')]
print('Regulator contacts',reg_hits,flush=True)
assert not unexpected, unexpected
assert len(reg_hits)==6, reg_hits
hits=check(service,siteparts+machines+utility)
crossings=check([o for o in service if lines.objects[o[0]].active_material==blue],
                [o for o in service if lines.objects[o[0]].active_material==purple])
equipment_hits=check(machines,siteparts)
utility_hits=check(utility,siteparts)
print('Service connections',hits,'Crossings',crossings,'Pump contacts',equipment_hits,flush=True)

# View-only highlights keep small lines legible at plant scale.
overview=group('Review only | highlighted gas paths')
highlight=group('Review only | pump branches')
for ob in lines.objects:
    if 'collar' in ob.name:continue
    cp=ob.copy()
    cp.data=ob.data.copy()
    cp.name='Trace | '+ob.name
    cp.data.bevel_depth=.079
    overview.objects.link(cp)
    hi=ob.copy()
    hi.data=ob.data.copy()
    hi.name='Emphasis | '+ob.name
    hi.data.bevel_depth=.041
    highlight.objects.link(hi)
def subset(label,items):
    c=group(label)
    for o in items:c.objects.link(o)
    return c
skid=subset('Pump service | nitrogen and receiver detail',[o for o in stations.objects
    if o.name.startswith(('coolant.pid.B-404.','coolant.pid.routes.N-600','equipment.nitrogen_supply.','site.nitrogen_distribution.feed_'))])
centerpump=subset('Pump room | P-102',[instances[1]])
salt=subset('Pump room | suction and discharge',[o for loop in loops for o in loop.objects
    if o.name.split(' ',1)[-1].startswith(('cold.','suction.','hot supply'))])
detail=subset('P-102 | local services',[o for o in lines.objects if o.name.startswith('P-102')])
middle_regs=subset('P-102 | regulator',[o for o in regulators.objects if o['pid_tag']=='PDCV-604B'])
view('16 | Three circulation pumps','row',[pumps,salt,highlight,regulators],(-16.50,0,-2.85),(-1,-.29,.32),22.3,1530)
view('17 | P-102 seal connections','ports',[centerpump,detail,middle_regs],(-16.64,.34,-1.825),(.11,-1,.24),3.66)
view('18 | Pump gas services','services',[pumps,overview,skid,regulators],(-8.6,10.,-3.5),(-1,-.04,3.5),44,1450)
view('19 | Coolant gas receiver','receiver',[stations,highlight],(-6.65,24.2,-4.25),(.28,-1,.53),22)
view('20 | Open reactor building','building',[pumps,lines,regulators,stations,*loops,
    col('Current vessel, well, catwalk and fixed services'),col('Air | south intake and northwest stack'),
    col('Access | southeast stair and bridge'),col('Reactor | cut wall')],
    (-6.,0,-3.0),(-1,-.24,1.10),66)
# Review-only copies share the installed meshes and placement. Show all three
# thermal breaks without the fill, and without enlarged service lines.
exposed=subset('Review | exposed pedestal hardware',
               [o for o in unit.objects if not o.name.startswith('Insulation infill')])
bank=group('Review | exposed pump row')
closeup=group('Review | exposed P-102')
for i,pump in enumerate(instances):
    ob=pump.copy()
    ob.name='Exposed | '+pump.name
    ob.instance_collection=exposed
    bank.objects.link(ob)
    if i==1:closeup.objects.link(ob)
coldonly=subset('Review | inlet and outlet',[o for o in salt.objects if 'hot supply' not in o.name])
frames=subset('Review | pump frames',[o for o in pumps.objects if o.type=='MESH'])
view('21 | Installed pedestals','pedestals',[bank,frames,coldonly,lines,regulators],
     (-16.5,0,-1.97),(-1,-.195,.175),18.5,1390,2360)
view('22 | P-102 exposed supports','supports',[closeup,detail,middle_regs,coldonly],
     (-16.50,0,-1.82),(.235,-1,.15),2.42,1430,2180)

# Use installed geometry and actual service line diameters.
view('23 | P-102 nitrogen regulator','regulator',[centerpump,detail,middle_regs],
     (-17.33,0,-1.77),(-.44,-1,.28),2.07,1512,2304)
view('24 | Three nitrogen regulators','regulators',[pumps,lines,regulators],
     (-17.28,0,-1.46),(-1,-.68,.065),15.6,990,2850)
view('25 | PDCV-604B connections','sensing',[detail,middle_regs],
     (-17.71,-.028,-1.434),(-.63,-1,.46),.675,1570,2200)

# Labels are confined to the two routing reviews. Offsets use camera coordinates.
sc=shots[2][0]
sc.display.shading.show_cavity=False
cam=sc.camera
notes=group('Review only | service legends')
sc.collection.children.link(notes)
ink=mat('Service captions','1e334c')
def note(body,x,y,size=.65,m=ink):
    font=bpy.data.curves.new(body,'FONT')
    font.body=body
    font.size=size
    font.align_x='CENTER'
    font.align_y='CENTER'
    obj=bpy.data.objects.new(body,font)
    notes.objects.link(obj)
    font.materials.append(m)
    obj.rotation_euler=cam.rotation_euler
    obj.location=cam.location+cam.rotation_euler.to_quaternion()@Vector((x,y,-90))
note('B-404   Coolant gas return',-11.75,10.1,.81)
note('Nitrogen tank and vaporizer',-13.2,-10.4,.80)
note('N-600   Clean nitrogen supply',1.0,-.2,.89,mat('Supply legend','126198'))
note('Seal leakage to treatment',1.0,1.25,.89,mat('Return legend','833490'))
for i,p in enumerate(instances):
    x=(cam.rotation_euler.to_quaternion().inverted()@(p.location-cam.location)).x
    note(p.name.split()[0],x,-11.35,.86)
# Put the branch tags in the open spaces to the left of the regulators.
sc=shots[8][0]
cam=sc.camera
notes=group('Review only | regulator tags')
sc.collection.children.link(notes)
for tag,row in regdata.items():
    pt=cam.rotation_euler.to_quaternion().inverted()@(Vector(row['center_m'])-cam.location)
    note(tag,pt.x-1.25,pt.y-.25,.222)
    note(row['branch']+'  /  '+row['reference_pump'],pt.x-1.25,pt.y-.52,.175)
for sc,key in ([] if '--build-only' in sys.argv else shots):
    if quick:
        sc.render.resolution_percentage=40
        sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'


assert not crossings and not equipment_hits
assert all(o.startswith('site.nitrogen_distribution.') for o,_ in utility_hits)
assert len(hits)==14 and all(
    (a.startswith('Seal nitrogen') and b=='coolant.pid.routes.N-600') or
    (a.startswith('Seal leakage') and b=='coolant.pid.B-404.receiving_interface') or
    (a.endswith('| supply') and b.startswith('Gas supply | tube')) or
    (a.endswith('| return') and b.startswith('Leakage return | tube')) for a,b in hits)
for i,ob in enumerate(instances):
    for service,idx,delta in [('supply',-1,supply),('return',0,leak)]:
        name=ob.name.split()[0]+' | '+service
        pts=routes[name]['points']
        assert (Vector(pts[idx])-ob.location-delta).length<1e-5
        h=routes['Seal nitrogen | N-600 to row' if service=='supply' else 'Seal leakage | row to B-404']['points']
        a,b=map(Vector,h[-2:] if service=='supply' else h[:2])
        pt=Vector(pts[0 if service=='supply' else -1])
        assert abs((pt-a).length+(pt-b).length-(a-b).length)<1e-5
(out/'checks.json').write_text(json.dumps(dict(
    regulators=regdata,regulator_interferences=unexpected,
    hardware_per_pump=features,
    pumps={o.name:list(o.location) for o in instances},routes=routes,
    connections=hits,gas_line_crossings=crossings,pump_interferences=equipment_hits,
    utility_attachments=utility_hits,views=[s.name for s,k in shots],
    scope='Surface intersections against direct site meshes and curves plus pump instances. Illustrative routing only.'),
    indent=2)+'\n')
win.scene=shots[7][0]
bpy.data.orphans_purge(do_recursive=True)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.overlay.show_overlays=False
        sp.clip_end=600
        sp.use_local_camera=False
        sp.shading.type='SOLID'
        sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(-17.33,0,-1.77)
        sp.region_3d.view_distance=1.36
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0
        sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-gallery-pumps.blend'),compress=True)

labels=['Pump row','Seal connections','Gas routing','Treatment building','Reactor building','Installed pedestals','P-102 supports','Installed regulator','Regulator row','Regulator detail']
captions=[
    'P-101, P-102 and P-103 on the existing frames. The blue coolant pipes enter from below and leave toward the vessel. Gas lines are enlarged for visibility.',
    'P-102 with the insulation fitted, at model scale. The blue line supplies nitrogen below the graphite seal. The purple line carries leakage from above the seal.',
    'The clean supply branches from N-600 downstream of the vaporizer. The return ends at B-404 in the Gas Management and Treatment Building. Both routes are highlighted.',
    'The dedicated leakage return enters the side of the purple receiver. The existing G-403 return enters from above. Building walls and roof are hidden.',
    'Pumps between the generator gallery and the reactor vessel. The gas lines are shown at model scale. Use scene 11 for the complete installation.',
    'All three pedestals with the gap insulation and hot mains hidden. The 110 mm thermal breaks fit under the original motor elevations. The gas lines are at model scale.',
    'P-102 with the insulation hidden. Ivory zirconia supports the raised foot. Orange guides sit between the spacers. The blue nitrogen line passes below the foot and the purple leakage return passes through it.',
    'PDCV-604B on N-604B feeds the gas cushion below the P-102 graphite seal. The regulator body and fittings are illustrative.',
    'One regulator per pump. From left to right, PDCV-604A, PDCV-604B and PDCV-604C are installed in the blue branches at actual model scale.',
    'The small blue tube senses downstream nitrogen pressure. The capped fitting on the amber housing reserves the local coolant reference. Its pickup and routing remain open.']

assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Coolant circulation pumps</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}figure[hidden]{display:none}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Coolant circulation pumps</h1><div><a href="../sg-transverse-plenum/index.html">Previous layout</a> &nbsp; <a href="WISTR-gallery-pumps.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>Blue · nitrogen supply &nbsp; / &nbsp; Purple · leakage return to treatment &nbsp; / &nbsp; Amber · mechanical regulators · Use the arrow keys to change views.</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===(location.hash||"#regulator")));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
