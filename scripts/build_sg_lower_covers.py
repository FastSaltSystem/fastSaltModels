"""D-095 preferred lower covers for the standalone five-section module, in metres. Run Blender from fastSaltModels."""
from pathlib import Path
import json, math
import bpy
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
out=root/'outputs'/'sg-lower-assembly'
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'baselines/sg-tapped-2026-12-31/WISTR-tapped.blend'),load_ui=False)
win=bpy.context.window
C=bpy.data.collections
# Reuse just the header samples, without the old fittings.
with bpy.data.libraries.load(str(root/'outputs/sg-salt-tees/WISTR-salt-tees.blend'),link=False) as (lib,added):
    added.collections=['Supply | Header sample','Return | Header sample']
supply,ret=added.collections
assert all(added.collections)
def group(name):return C.new(name)
def mat(name,rgb):
    m=bpy.data.materials.new(name)
    m.diffuse_color=tuple((int(rgb[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    return m
def box(g,name,x1,x2,y1,y2,z1,z2,m):
    v=[(x,y,z) for z in (z1,z2) for x,y in ((x1,y1),(x2,y1),(x2,y2),(x1,y2))]
    return mesh(g,name,v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
def mesh(g,name,v,f,m):
    d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.materials.append(m)
    o=bpy.data.objects.new(name,d);g.objects.link(o);return o
def inst(g,name,c,pos=(0,0,0),sign=1):
    o=bpy.data.objects.new(name,None);o.instance_type='COLLECTION';o.instance_collection=c
    g.objects.link(o);o.location=pos;o.empty_display_size=.05
    if sign<0:o.rotation_euler.z=math.pi
    return o
def cp(g,o,T=Matrix.Identity(4)):
    p=o.copy();g.objects.link(p);p.matrix_basis=T@o.matrix_basis;return p
def pts(o):
    return np.asarray([tuple(o.matrix_basis@Vector(v)) for v in o.bound_box])
def tree(o):
    return BVHTree.FromPolygons([o.matrix_basis@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def cyl(g,name,x,z0,z1,r,R,m,y=0):
    v=[];f=[];n=96
    for a,h in [(R,z0),(R,z1),(r,z1),(r,z0)]:
        v.extend((x+a*math.cos(t),y+a*math.sin(t),h) for t in np.arange(n)*2*math.pi/n)
    for j in range(4):
        for i in range(n):
            k=(i+1)%n;p=j*n;q=(j+1)%4*n;f.append((p+i,p+k,q+k,q+i))
    o=mesh(g,name,v,f,m)
    for p in o.data.polygons:p.use_smooth=abs(p.normal.z)<.01
    return o
dark=mat('Flange hardware','445567')
wall=mat('Panel cut edges','b6cad1')
blue=mat('Water line reference','4b92ac')
purple=mat('Steam line reference','a86678')
base=group('Study | Module with fixed rims')
orig=C['A | Original five sections and lower services']
for c in orig.children:
    if not c.name.startswith('05 |'):base.children.link(c)
for key in ['B | Fixed','C | Covers','D | Two','E | Installed','J | Fixed','K | Three','N | Upper']:
    base.children.link(next(c for c in C if c.name.startswith(key)))
fixed=group('Study | Lower fixed rims')
base.children.link(fixed)
import bmesh
from math import sin,cos,pi
# Direct connection. All joint dimensions are visual allowances, in metres.
axis=1.650
launch=1.445
bend=axis-launch
z0=.247
ri,ro=.1625,.1775
face=.900
gap=.004
thk=.042
outer=.245
pitch=.217
count=16
assert pitch-.017>.199 and pitch+.017<outer-.002
bolt_angles=(np.arange(count)+.5)*2*pi/count
angles=np.arange(96)*2*pi/96
work=bpy.data.scenes.new('Construction')
win.scene=work
temp=work.collection
orange=mat('Hot cover and elbow','C7552C')
azure=mat('Cold cover and elbow','217AA2')
gold=mat('Illustrative gasket','EEAD3B')
metal=mat('Flange fasteners','93A6B9')
inside=mat('Cut face','f7b34c')
def orient(o):
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.to_mesh(o.data);bm.free();o.data.update()
    return o
def solid(rows,m,group=temp,label='tool'):
    n=len(rows[0]);last=n*(len(rows)-1)
    f=[tuple(reversed(range(n))),tuple(range(last,last+n))]
    for j in range(len(rows)-1):
        for i in range(n):
            a=j*n+i;b=j*n+(i+1)%n;f.append((a,b,b+n,a+n))
    return orient(mesh(group,label,[v for r in rows for v in r],f,m))
def combine(o,tool,how='DIFFERENCE'):
    linked=temp not in o.users_collection
    if linked:temp.objects.link(o)
    mod=o.modifiers.new('Solid joint','BOOLEAN');mod.operation=how
    mod.object=tool;mod.solver='EXACT'
    win.view_layer.update()
    o.data=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    if linked:temp.objects.unlink(o)
    bpy.data.objects.remove(tool,do_unlink=True)
    o.data.update()
def verify(o,holes):
    b=bmesh.new();b.from_mesh(o.data)
    bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-7)
    assert all(e.is_manifold and e.is_contiguous for e in b.edges),o.name
    assert len(b.verts)-len(b.edges)+len(b.faces)==2-2*holes,(o.name,len(b.verts)-len(b.edges)+len(b.faces))
    seen=set();stack=[next(iter(b.verts))]
    while stack:
        v=stack.pop()
        if v in seen:continue
        seen.add(v);stack.extend(e.other_vert(v) for e in v.link_edges)
    assert len(seen)==len(b.verts) and b.calc_volume(signed=True)>0
    for e in b.edges:e.smooth=e.calc_face_angle()<.35
    b.to_mesh(o.data);b.free();o.data.update()
    for f in o.data.polygons:f.use_smooth=max(abs(f.normal.z),abs(f.normal.y))<.999999 or f.area<.0001
def halfblank(r,L,m,g=temp,label='half'):
    return solid([[(1.25+r*cos(a),y,z0+r*sin(a)) for a in np.linspace(-pi/2,pi/2,145)]
                  for y in (-L,L)],m,g,label)
def ring(h,r):return [(axis-r*cos(a),r*sin(a),h) for a in angles]
def quarter(r,entry):
    # Sweep the round bore tangent to the horizontal and vertical axes.
    rows=[[(entry,r*sin(a),z0+r*cos(a)) for a in angles]]
    for t in np.linspace(0,pi/2,65):
        rows.append([(launch+(bend-r*cos(a))*sin(t),r*sin(a),z0+bend-(bend-r*cos(a))*cos(t)) for a in angles])
    return rows
def drill(o):
    v=[];f=[]
    for t in bolt_angles:
        x,y=axis+pitch*cos(t),pitch*sin(t);k=len(v);n=32
        for z in [face-.09,face+.09]:
            v.extend((x+.011*cos(a),y+.011*sin(a),z) for a in angles[::3])
        f.extend([tuple(reversed(range(k,k+n))),tuple(range(k+n,k+2*n))])
        for i in range(n):
            a=k+i;b=k+(i+1)%n;f.append((a,b,b+n,a+n))
    combine(o,mesh(temp,'Drill pattern',v,f,dark))
def build_casting():
    obj=halfblank(.189,1.117,orange,temp,'Integral half shell, elbow and flange')
    # The pipe stock starts inside the solid half-cylinder. Trim the inner
    # cavity across the saddle to avoid a buried wall or internal seam.
    end=face-thk
    stock=quarter(ro,1.265)+[ring(h,r) for h,r in [(end-.070,ro),(end-.023,.186),
            (end-.010,.190),(end-.003,.194),(end,.199),(end,outer-.002),
            (end+.002,outer),(face-.002,outer),(face,outer-.002)]]
    combine(obj,solid(stock,orange),'UNION')
    combine(obj,halfblank(.179,1.107,orange))
    combine(obj,solid(quarter(ri,1.270)+[ring(face+.020,ri)],orange))
    drill(obj);verify(obj,count+1)
    return obj
casting=build_casting()
# Build the complete fixed flange and tapered hub as one bored part.
zfix=face+gap
cap=zfix+thk
drop=solid([ring(h,r) for h,r in [(zfix,outer-.002),(zfix+.002,outer),(cap-.002,outer),
    (cap,outer-.002),(cap,.199),(cap+.003,.194),(cap+.010,.190),(cap+.023,.186),(cap+.070,ro)]],dark)
combine(drop,solid([ring(zfix-.01,ri),ring(cap+.09,ri)],dark))
drill(drop);verify(drop,count+1)
def copy_part(g,o,label,s,m):
    p=cp(g,o);p.name=label
    if s<0:p.rotation_euler.z=pi
    p.material_slots[0].link='OBJECT';p.material_slots[0].material=m
    return p
fast=group('Direct joint | removable through fasteners')
for t in bolt_angles:
    x,y=axis+pitch*cos(t),pitch*sin(t)
    def disk(r,z,n):
        return [(x+r*cos(a+t),y+r*sin(a+t),z) for a in np.arange(n)*2*pi/n]
    def pin(label,r,z1,z2,n,m):
        solid([disk(r,z1,n),disk(r,z2,n)],m,fast,label)
    pin('Through bolt',.009,face-thk-.023,cap+.003,24,dark)
    cyl(fast,'Top washer',x,cap,cap+.003,.009,.017,dark,y)
    pin('Hex head',.0156,cap+.003,cap+.016,6,metal)
    cyl(fast,'Bottom washer',x,face-thk-.003,face-thk,.009,.017,dark,y)
    cyl(fast,'Nut bore',x,face-thk-.017,face-thk-.003,.009,.0155,metal,y)
    # Make the nut flats explicit on the outside.
    nutobj=fast.objects[-1]
    for v in nutobj.data.vertices:
        u,w=v.co.x-x,v.co.y-y
        if math.hypot(u,w)>.011:
            a=math.atan2(w,u)
            r=.0135/cos((a+pi/6)%(pi/3)-pi/6)
            v.co.x=x+r*cos(a);v.co.y=y+r*sin(a)
    nutobj.data.update()
    for f in nutobj.data.polygons:f.use_smooth=False

# Keep the blind rim threads. Pass the bolt shank through the cover from outside.
# Distances along the local bolt axis use the old tube sheet face as zero.
kit=group('Lower | Removable M18 bolt and washer')
boltmat=mat('Lower hex heads','e2af56')
def ring_z(z,r,n):
    return [(r*cos(a),r*sin(a),z) for a in np.arange(n)*2*pi/n]
solid([ring_z(z,r,48) for z,r in [(.024,.008),(.025,.009),(.124,.009)]],
      dark,kit,'M18 | 100 mm shank')
cyl(kit,'34 OD washer',0,.120,.124,.0095,.017,metal)
solid([ring_z(z,r,6) for z,r in [(.124,.014),(.125,.027/math.sqrt(3)),
      (.135,.027/math.sqrt(3)),(.136,.014)]],boltmat,kit,'M18 | 27 AF')
shift=.110
lower=.025
approach=.025
# Conservative projection of triangle boxes on the tool plane. Only geometry
# within the axial sweep of the fasteners can obstruct a short socket.
def access(ob,centers,s):
    verts=np.array([tuple(ob.matrix_basis@v.co) for v in ob.data.vertices])
    tri=verts[np.array([tuple(f.vertices) for f in ob.data.loop_triangles])]
    lo=tri.min(axis=1);hi=tri.max(axis=1)
    x=tri[:,:,0]*s
    results={}
    for label,start,end,r in [('head',1.25,1.266+shift,.017),('socket',1.254,1.254+shift+.100,.022)]:
        use=(x.max(axis=1)>=start-1e-6)&(x.min(axis=1)<=end+1e-6)
        a,b=lo[use,1:],hi[use,1:]
        gaps=[float(np.linalg.norm(np.maximum(0,np.maximum(a-p,p-b)),axis=1).min()-r)
              for p in centers]
        assert min(gaps)>0,(label,min(gaps))
        results[label+'_projected_margin_mm']=round(1000*min(gaps),2)
    return results

moving={};bolts_set={};link={};pipe={};seals={};checks={}
X=Vector((1,0,0))
P=Matrix.Translation
for s,name in [(1,'Hot'),(-1,'Cold')]:
    moving[s]=g=group(name+' | Integral elbow and removable cover')
    bolts_set[s]=group(name+' | Bolts inserted after alignment')
    link[s]=group(name+' | Elbow through bolts')
    pipe[s]=group(name+' | Header and fixed drop')
    seals[s]=group(name+' | Lower C-ring')
    T=P((s*1.130,0,.247))@Matrix.Rotation(s*math.pi/2,4,'Y')@P((-.2699,0,-13.580))
    def right(key):
        return [o for o in next(c for c in C if c.name.startswith(key)).objects if o.location.x>0]
    rim=cp(fixed,right('B | Fixed')[0],T)
    flange=cp(g,right('C | Covers')[0],T)
    assert 'grooved' in flange.name
    for o in right('E | Installed'):cp(seals[s],o,T)
    # Reuse only the upper pattern coordinates. All lower hardware is removable.
    bolts=[]
    for i,o in enumerate(right('D | Two')):
        bolt=inst(bolts_set[s],name+' | M18 bolt %02d'%(i+1),kit)
        bolt.matrix_basis=T@o.matrix_basis
        bolts.append(bolt)
    assert len(bolts)==64
    for e in (-1,1):
        box(fixed,name+' | End return',*sorted([s*1.10,s*1.13]),e*1.112-.005,e*1.112+.005,.058,.436,rim.active_material)
    color=orange if s==1 else azure
    body=copy_part(g,casting,name+' | Integral lower cover and elbow',s,color)
    sample=supply if s==1 else ret
    for o in sample.objects:
        if 'band' in o.name:continue
        p=cp(pipe[s],o)
        if 'Riser' in o.name:
            p.data=o.data.copy()
            for v in p.data.vertices:
                if v.co.z<.741:v.co.z=cap+.070
            p.data.update()
            riser=p
        if s<0:p.rotation_euler.z=pi
    hub=copy_part(pipe[s],drop,name+' | Fixed flange',s,color)
    cyl(seals[s],name+' | Face seal allowance',s*axis,face,zfix,ri,.193,gold)
    inst(link[s],name+' | Removable hardware',fast,sign=s)
    # Check the shared flange pattern with axial rays and the full turn
    # with concentric lines sampled just inside the nominal bore.
    a,b,c=tree(body),tree(hub),tree(riser)
    Z=Vector((0,0,1))
    for t in bolt_angles:
        start=Vector((s*(axis+pitch*cos(t)),pitch*sin(t),face-.07))
        for ob in [a,b]: assert ob.ray_cast(start,Z,.14)[0] is None
    for r in [0,.161]:
        for t in angles[::3]:
            path=[Vector((s*1.225,r*sin(t),z0+r*cos(t)))]
            for ang in np.linspace(0,pi/2,65):
                path.append(Vector((s*(launch+(bend-r*cos(t))*sin(ang)),r*sin(t),
                                     z0+bend-(bend-r*cos(t))*cos(ang))))
            path.append(Vector((path[-1].x,path[-1].y,1.50)))
            for p,q in zip(path,path[1:]):
                for ob in (a,b,c):
                    assert ob.ray_cast(p,(q-p).normalized(),(q-p).length)[0] is None,(name,p,q)
    # Both lower sheet faces have inclined bores. Read the projected edge from the drilled mesh.
    mouth=[];axes=[]
    for o in C['01 | Drilled fields'].objects:
        if 'Split' not in o.name or s*pts(o)[:,0].mean()<0:continue
        for v in o.data.vertices:
            a=o.matrix_basis@v.co
            if abs(s*a.x-1.13)<.00001 and .060<a.z<.434:
                # Exclude the perimeter segments and cell grid points.
                dy=a.y%.0492-.0246
                dz=(a.z-.07895238+.021)%.042-.021
                if abs(math.hypot(dy,dz*math.cos(math.pi/90))-.01235)<.00001:mouth.append(a.z)
    for bay in C['08 | Five tube sections'].objects:
        for o in bay.instance_collection.objects:
            if 'Salt ' not in o.name:continue
            v=np.empty(len(o.data.vertices)*3,dtype=np.float32)
            o.data.vertices.foreach_get('co',v)
            cs=v.reshape(2,-1,48,3)[1].astype(float).mean(axis=1)
            a=bay.matrix_basis@o.matrix_basis@Vector(cs[cs[:,2].argmin()])
            if abs(s*a.x-1.13)<.00001:axes.append(a)
    assert len(axes)==360 and len(mouth)==360*48,(len(axes),len(mouth))
    tr,tf=tree(rim),tree(flange)
    for a in axes:
        for t in (tr,tf):assert t.ray_cast(a-s*.001*X,s*X,.122)[0] is None
    for o in bolts:
        a=o.location+s*.150*X
        hit=tr.ray_cast(a,-s*X,.15)[0]
        assert hit and abs(s*hit.x-1.147)<.00001 and tf.ray_cast(a,-s*X,.15)[0] is None
    # Sample the inside of the 20 mm cover holes along the fastener paths.
    for o in bolts:
        for t in angles[::3]:
            origin=o.location+Vector((.175*s,.0095*cos(t),.0095*sin(t)))
            assert tf.ray_cast(origin,-s*X,.118)[0] is None
    tool=access(body,[np.array((o.location.y,o.location.z)) for o in bolts],s)
    tree_body=tree(body)
    rays=[i+1 for i,o in enumerate(bolts) if tree_body.ray_cast(o.location+s*.14*X,s*X,.95)[0] is not None]
    # A through-stud would cross the sill on most bottom-row axes.
    # Measure the actual gap, rim floor and tip allowance separately.
    sill_name = 'Steam sill' if s == 1 else 'Feedwater sill'
    sill = tree(C['07 | Base rails and risers'].objects[sill_name])
    bottom = [o for o in bolts if o.location.z < .04]
    shank = next(o for o in kit.objects if 'shank' in o.name)
    gaps = []
    for bolt in bottom:
        start = bolt.location + s*.17*X
        seat = sill.ray_cast(start, -s*X, .28)[0]
        if seat is None:
            continue
        back = tr.ray_cast(seat, s*X, .03)[0]
        floor = tr.ray_cast(start, -s*X, .17)[0]
        tip = min(s*(bolt.matrix_basis @ shank.matrix_basis @ Vector(v)).x
                  for v in shank.bound_box)
        gaps.append([1000*s*(back.x-seat.x), 1000*s*(floor.x-back.x),
                     1000*(tip-s*floor.x)])
    assert len(bottom)==28 and len(gaps)==26 and np.allclose(gaps,[5,12,7],atol=.001)
    support = dict(bottom_row=len(bottom), axes_over_sill=len(gaps),
                   rear_gap_mm=round(min(g[0] for g in gaps),3),
                   rim_floor_mm=round(min(g[1] for g in gaps),3),
                   blind_tip_space_mm=round(min(g[2] for g in gaps),3),
                   bolt_tip_to_sill_mm=round(min(sum(g) for g in gaps),3))
    margin=min(min(mouth)-.066,.428-max(mouth))*1000
    assert margin>0,margin
    checks[name]=dict(support=support,tube_axes=len(axes),bolt_axes=len(bolts),blocked_long_axes=rays,**tool,bore_edge_mm=round(margin,3),
        bottom_mm=round(1000*min(mouth),3),top_mm=round(1000*max(mouth),3))
print(checks,flush=True)
# Gallery dimensions from build_sg_modular_gallery.py and build_sg_ten.py.
# The secondary pipes and jacket edges here are local reference envelopes.
environment=group('Local | Secondary mains and deck')
panels=group('Local | Removed center panel, neighbors retained')
for s,m,R in [(1,purple,.335),(-1,blue,.255)]:
    o=cyl(environment,'Secondary main',0,-1.75,1.75,R-.025,R,m)
    o.rotation_euler.x=math.pi/2;o.location=(s*1.84,0,-.40)
    box(environment,'Side deck',*sorted((s*1.25,s*3.80)),-1.74,1.74,-.87,-.79,wall)
    for e in [-1,1]:
        box(panels,'Adjacent jacket edge',*sorted((s*2.2,s*2.6)),*sorted((e*1.187,e*1.55)),-.78,2.78,wall)
        box(panels,'Adjacent cover edge',*sorted((s*1.135,s*1.25)),*sorted((e*1.193,e*1.55)),.008,.486,dark)
    box(panels,'Facing bank',*sorted((s*3.8,s*3.90)),-1.74,1.74,-.78,2.78,wall)
# At full travel a flange clears the jacket while the elbow stays inside the aisle.
travel=1.49
def visit(c,t=Matrix.Identity(4)):
    for o in c.objects:
        a=t@o.matrix_basis
        if o.instance_collection:yield from visit(o.instance_collection,a)
        elif o.type=='MESH':yield o,a
    for child in c.children:yield from visit(child,t)
def extent(g,s):
    v=np.array([(s*p.x,p.y,p.z) for o,t in visit(g) for corner in o.bound_box for p in [t@Vector(corner)]])
    return v.min(axis=0),v.max(axis=0)
for s,name,R in [(1,'Hot',.335),(-1,'Cold',.255)]:
    lo,hi=extent(moving[s],s)
    fixedlo,_=extent(pipe[s],s)
    assert np.allclose(lo,[1.19,-1.167,.008],atol=.0001),(name,lo)
    assert np.allclose(hi,[axis+outer,1.167,face],atol=.0001),(name,hi)
    gaps=dict(panel_side=1.187-hi[1],neighbor=2.36-2*hi[1],
        secondary_lowered=lo[2]-lower-(-.4+R),fixed_faces_lowered=fixedlo[2]-hi[2]+lower,
        above_seal_lowered=fixedlo[2]-hi[2]+lower-gap,
        behind_panel=2.20-hi[0],out_of_jacket=lo[0]+travel-2.6,
        opposite_bank=3.80-hi[0]-travel,skirt_lowered=lo[2]+.077-lower)
    assert min(gaps.values())>0,gaps
    checks[name]['clearances_mm']={k:round(float(d)*1000,2) for k,d in gaps.items()}
    checks[name]['moving_bounds_mm']=[[round(float(d)*1000,2) for d in v] for v in [lo,hi]]
    assert shift+hi[0]<2.2
checks.update(travel_mm=1490,spool_mm=0,elbow_bore_mm=325,axis_offset_mm=1650,
    turn_radius_mm=205,flange_OD_mm=490,flange_thickness_mm=42,fasteners_per_joint=count,
    installed_seal_allowance_mm=4,lower_fixed_studs=0,approach_below_mm=25,final_inward_mm=25,
    bolt_shank_mm=100,washer_mm=4,insertion_mm=36,bolt_start_clearance_mm=14,
    scope='Interior bay, rigid motion, panel removed. Seals illustrated at installed dimensions. No rigging, tool drive, seal compression, sag or thermal loads.')
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
# Separate instances avoid carrying fasteners on the bare rims.
def state(name,s,offset,down=0,mode='open'):
    g=group(name)
    for c in [base,environment,pipe[1],pipe[-1],moving[-s],link[-s],bolts_set[-s],seals[-s]]:g.children.link(c)
    if offset is not None:
        pos=(s*offset,0,-down)
        inst(g,'Elbow and cover',moving[s],pos)
        inst(g,'Seals at nominal compressed dimensions',seals[s],pos)
    if mode in ('done','staged'):
        dist=shift if mode=='staged' else 0
        inst(g,'Cover bolts',bolts_set[s],(s*dist,0,0))
        if mode=='done':inst(g,'Vertical elbow bolts',link[s])
    return g
closed=state('Station | Bolted',1,0,0,'done')
crack=state('Station | Final approach',1,approach,lower)
mid=state('Station | Hot face exposed',1,.73,lower)
full=state('Station | Hot cover in aisle',1,travel,lower)
bare=state('Station | Hot cover off',1,None)
other=state('Station | Cold face exposed',-1,.73,lower)
aligned=state('Station | Aligned with no hardware',1,0)
staged=state('Station | Aisle side bolt entry',1,0,0,'staged')
shots=[]
def view(name,key,gs,target,eye,width,h=1100,w=1920):
    sc=bpy.data.scenes.new(name);shots.append((sc,key));win.scene=sc
    for g in gs:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key,bpy.data.cameras.new(key));sc.collection.objects.link(cam)
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.sensor_fit='HORIZONTAL'
    cam.data.clip_start=.005;cam.data.clip_end=100
    v=Vector(eye).normalized();cam.location=Vector(target)+v*10
    cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    sc.camera=cam;sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH';sc.view_settings.view_transform='Standard'
    sc.world=bpy.data.worlds.new(key);sc.world.color=(.90,.94,.97)
    sh=sc.display.shading;sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='SCREEN';sh.curvature_ridge_factor=1.35
    sh.curvature_valley_factor=1.15;sh.show_specular_highlight=False
    sc.display.render_aa='8'
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
view('01 | Move inward and up','approach',[crack],(1.497,0,.471),(.275,-1,.21),1.64,1400,1780)
view('02 | Both faces aligned','aligned',[aligned],(1.497,0,.471),(.275,-1,.21),1.64,1400,1780)
view('03 | Insert cover bolts','studs',[staged],(1.306,-.92,.27),(.8,-1,.49),.901)
view('04 | Bolted lower cover','seated',[closed],(1.45,0,.56),(1,-.52,.29),3.33)
view('05 | Near elbow access','access',[staged],(1.345,-.13,.418),(.11,-1,.48),.59,1230,1780)
view('06 | Header joint before alignment','parted',[crack],(1.68,0,.846),(.44,-1,.08),.887,1070,1720)
view('07 | Hot cover and elbow','hot',[mid],(1.725,0,.44),(.85,-1,.58),3.22)
view('08 | Cold cover and elbow','cold',[other],(-1.725,0,.44),(-.85,-1,.58),3.22)
view('09 | Open tube field','face',[bare],(1.15,0,.247),(1,0,0),2.51,850,2250)
view('10 | Travel over steam main','aisle',[full,panels],(2.335,0,.425),(0,-1,.001),3.55,1400)
view('11 | Both connections','both',[closed],(0,0,.72),(.13,-1,.14),5.03,1450)
view('12 | Open tapped rim','detail',[bare],(1.155,-.866,.266),(1,-.66,.34),.988,1420)
# Section through the same solids, facing along the length of the manifold.
slice_view=group('Section | Integral turn and header flange')
for src_obj in [casting,drop]:
    ob=cp(slice_view,src_obj)
    ob.data=src_obj.data.copy();ob.data.materials.append(inside)
    bm=bmesh.new();bm.from_mesh(ob.data)
    result=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
        dist=.000002,plane_co=(0,0,0),plane_no=(0,1,0),clear_inner=True)
    edge=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
    lids=bmesh.ops.holes_fill(bm,edges=edge,sides=0)['faces']
    for f in lids:f.material_index=len(ob.data.materials)-1;f.smooth=False
    bm.to_mesh(ob.data);bm.free();ob.data.update()
for x in (1.65+.1625,1.65-.193):
    box(slice_view,'Seal section',x,x+.0305,0,.002,face,zfix,gold)
upper=cyl(slice_view,'Section of fixed drop',axis,cap+.070,1.28,ri,ro,dark)
upper.data.materials.append(inside)
bm=bmesh.new();bm.from_mesh(upper.data)
bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
    dist=.000002,plane_co=(0,0,0),plane_no=(0,1,0),clear_inner=True)
for f in bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0)['faces']:
    f.material_index=1;f.smooth=False
bm.to_mesh(upper.data);bm.free();upper.data.update()
view('13 | Elbow cutaway','section',[slice_view],(1.566,0,.613),(0,-1,0),1.03,1580,1340)
# The final scene is keyframed for review in Blender. Hide hardware until
# aligned, then show the short insertion strokes separately.
motion=state('Station | Scrub the assembly',1,None)
car=group('Travel | Moving elbow, cover and seal envelopes')
for c in [moving[1],seals[1]]:car.children.link(c)
carriage=inst(motion,'Move in and up',car)
pack=inst(motion,'Insert M18 bolts',bolts_set[1])
headerpack=inst(motion,'Fit header fasteners',link[1])
view('14 | Assembly motion, frames 1 to 180','motion',[motion],(1.67,0,.475),(.57,-1,.33),2.54,1210,1880)
sc=shots[-1][0];sc.frame_start=1;sc.frame_end=180;sc.render.fps=24
for frame,label in [(1,'Inward'),(60,'Lift and align'),(100,'Aligned'),(112,'Cover bolts'),(148,'Header hardware'),(176,'Seated')]:
    sc.timeline_markers.new(label,frame=frame)
def key(o,t,xyz):
    o.location=xyz;o.keyframe_insert(data_path='location',frame=t)
def reveal(o,frame):
    for t,k in [(1,0),(frame-1,0),(frame,1)]:
        o.scale=(k,k,k);o.keyframe_insert(data_path='scale',frame=t)
for t,x,z in [(1,.73,-lower),(60,approach,-lower),(100,0,0),(180,0,0)]:
    key(carriage,t,(x,0,z))
reveal(pack,112)
for t,x in [(112,shift),(144,0)]:key(pack,t,(x,0,0))
# Header hardware appears fully fitted, since the linked group contains both heads and nuts.
reveal(headerpack,148)
for o in [carriage,pack,headerpack]:
    for layer in o.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for k in curve.keyframe_points:k.interpolation='CONSTANT' if curve.data_path=='scale' else 'LINEAR'
sc.frame_set(80)
win.scene=shots[0][0]
for sc in list(bpy.data.scenes):
    if sc not in [a for a,k in shots]:bpy.data.scenes.remove(sc)
bpy.data.orphans_purge(do_recursive=True)
for sc,key in shots:
    win.scene=sc;sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True);sc.render.filepath='//'+key+'.png'
win.scene=sc=shots[-1][0]
sc.frame_set(60)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_start=.0005;sp.clip_end=600
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(1.67,0,.475);sp.region_3d.view_distance=2.54
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=8;sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-lower-assembly.blend'),compress=True)
notes=[
    ('Final approach','The cover is 25 mm out and 25 mm low. There are no projecting studs in the lower rim. The gold ring represents the 4 mm header seal allowance.'),
    ('Both faces aligned','The cover has moved inward and upward together. Both bolt patterns are empty. The seals are drawn at installed thickness.'),
    ('Insert the bolts','The 64 M18 bolts are shown 110 mm out from their final positions, with the tips 14 mm clear of the cover. They enter the tapped rim from the aisle side.'),
    ('Both joints fastened','The cover bolts are gold. The elbow flange uses separate removable vertical through bolts. Upper covers retain their studs.'),
    ('Near the elbow','The elbow obstructs long straight approaches to four bolts per side. The model checks room for a 44 mm diameter, 100 mm long socket. Driver and wrench access remain open.'),
    ('Header clearance','At the illustrated low position the metal faces are 29 mm apart, leaving 25 mm above the modeled seal.'),
    ('Hot side','The lowered cover clears the steam main by 48 mm. The casing and handling equipment are hidden.'),
    ('Cold side','The lowered cover clears the feedwater main by 128 mm.'),
    ('Exposed tube sheet','360 tube mouths per side. The smallest bore edge margin at the rim is 0.595 mm.'),
    ('Side aisle','One jacket panel is removed. The remaining gap to the opposite row at full withdrawal is 415 mm.'),
    ('Both connections','The upper headers remain fixed. The two lower covers use the same assembly approach.'),
    ('Tapped rim','Blind holes remain in the fixed rim. No lower cover hardware stays in the way during positioning.'),
    ('Cutaway','The elbow and shell form a single hollow part. The turn and flange geometry are unchanged.'),
    ('Assembly motion','Open scene 14 in Blender. Scrub frames 60–100 for the final diagonal motion and 112–144 for the bolt insertion. Header hardware appears as a group at frame 148.')]
assert len(shots)==len(notes)
html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lower covers | Assembly</title>
<style>
body{max-width:1320px;margin:auto;padding:22px 3%;font:17px/1.45 system-ui;color:#183245}
header,nav{display:flex;align-items:center;gap:12px;flex-wrap:wrap}h1{font-size:1.65rem;margin:0 auto 0 0}a{color:#08685f}
nav{margin:20px 0 12px;gap:6px}button{font:inherit;font-size:.86rem;padding:6px 11px;border:0;border-radius:4px;background:#e9f0f3;color:inherit;cursor:pointer}
button[aria-pressed=true]{background:#075d61;color:white}img{width:100%;height:56vh;object-fit:contain;background:#f2f6f8}
h2{margin:8px 0 4px;font-size:1.24rem}p{margin:0 0 12px}footer{border-top:1px solid #c0ced5;padding-top:10px;font-size:.92rem}
</style><header><h1>Lower covers · Assembly</h1><a href="assembly.mp4">Play assembly</a><a href="WISTR-lower-assembly.blend">Blender file</a><a href="checks.json">Dimensions</a></header>
<nav></nav><a id="full"><img></a><h2></h2><p></p>
<footer>Five-section trial · The installed gallery remains unchanged. The motion assumes a supported, level cover. Rigging, seal compression, tool drive clearance and hot joint performance remain open.</footer>
<script>const data="""+json.dumps([[key,*desc] for (_,key),desc in zip(shots,notes)])+""";
const $=s=>document.querySelector(s);let current=0;
const buttons=data.map(([k,label],i)=>{let b=document.createElement('button');b.textContent=(i+1)+' '+label;b.onclick=()=>show(i);$('nav').append(b);return b});
function show(i){current=(i+data.length)%data.length;const [k,title,caption]=data[current];
$('img').src=$('#full').href=k+'.png';$('img').alt=title;$('h2').textContent=title;$('p').textContent=caption;
buttons.forEach((b,j)=>b.setAttribute('aria-pressed',j===current));history.replaceState(null,'','#'+k)}
onkeydown=e=>{if(e.key==='ArrowRight')show(current+1);if(e.key==='ArrowLeft')show(current-1)};
let first=data.findIndex(a=>a[0]===location.hash.slice(1));show(first<0?0:first);
</script></html>"""
(out/'index.html').write_text(html)

# Render from the saved review scene without changing its stored camera or still settings.
bpy.ops.wm.open_mainfile(filepath=str(out/'WISTR-lower-assembly.blend'),load_ui=False)
s=bpy.context.scene
assert s.name.startswith('14 |') and len(bpy.data.scenes)==14 and not bpy.data.libraries
for i,(dx,dz,k,h) in {1:(.73,-.025,0,0),60:(.025,-.025,0,0),80:(.0125,-.0125,0,0),100:(0,0,0,0),112:(0,0,1,0),144:(0,0,1,0),148:(0,0,1,1)}.items():
    s.frame_set(i)
    a,b,c=[s.objects[key] for key in ['Move in and up','Insert M18 bolts','Fit header fasteners']]
    assert abs(a.location.x-dx)<1e-5 and abs(a.location.z-dz)<1e-5 and b.scale.x==k and c.scale.x==h
    if i==112:assert abs(b.location.x-.11)<1e-6
    if i==144:assert abs(b.location.x)<1e-6
print('Verified assembly frames',flush=True)
s.render.resolution_x=1280;s.render.resolution_y=824
s.render.image_settings.media_type='VIDEO'
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.filepath=str(out/'lower-cover-')
s.display.render_aa='FXAA'
bpy.ops.render.render(animation=True)
f=next(out.glob('lower-cover-0001-0180.mp4'))
assert f.stat().st_size>20000
f.replace(out/'assembly.mp4')
