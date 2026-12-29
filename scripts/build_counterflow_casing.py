"""Blender 5.2. Start from the saved counterflow study and write a separate air-side variant."""
import bpy, math, json, sys
from math import pi,cos,sin
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=root/'outputs/sg-gallery-counterflow'
out=root/'outputs/sg-counterflow-casing'
out.mkdir(exist_ok=True)
cfg=json.loads((src/'checks.json').read_text())
assert cfg['sections']==50 and cfg['active_leg_m']==10
bpy.ops.wm.open_mainfile(filepath=str(src/'WISTR-gallery-counterflow.blend'),load_ui=False)
win=bpy.context.window
def col(name):
    return bpy.data.collections[name]
def scene(n):
    return next(s for s in bpy.data.scenes if s.name.startswith(f'{n:02} '))
def children(n):
    return list(scene(n).collection.children)
def group(n):
    return bpy.data.collections.new(n)
def clone(c,o,delta=(0,0,0),name=None):
    a=o.copy();c.objects.link(a)
    if name:a.name=name
    a.location+=Vector(delta)
    return a
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
def overlap(a,b):
    return all(min(x,v)-max(w,u)>-.00001 for (w,x),(u,v) in zip(a,b))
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
def smooth(pts,r):
    pts=[Vector(p) for p in pts]
    path=[pts[0]]
    for idx,(a,b,c) in enumerate(zip(pts,pts[1:],pts[2:])):
        u=(b-a).normalized();v=(c-b).normalized()
        angle=u.angle(v)
        if angle<.001:continue
        turn=r
        t=min(turn*math.tan(angle/2),(.93 if idx==0 else .485)*(a-b).length,(.93 if idx==len(pts)-3 else .485)*(b-c).length)
        axis=u.cross(v).normalized()
        centre=b-t*u+axis.cross(u)*t/math.tan(angle/2)
        start=b-t*u-centre
        count=max(5,round(angle*13))
        path.extend(centre+Matrix.Rotation(angle*j/count,3,axis)@start for j in range(count+1))
    path.append(pts[-1])
    return path
def sweep(c,n,path,r,m,N=40,cap=True):
    verts=[];faces=[]
    for i,p in enumerate(path):
        f=(path[i+1]-p).normalized() if i<len(path)-1 else (p-path[i-1]).normalized()
        if i:f=(f+(p-path[i-1]).normalized()).normalized()
        if i==0:x=f.orthogonal().normalized()
        else:x=prev.rotation_difference(f)@x
        y=f.cross(x).normalized();prev=f
        radius=r if not callable(r) else r(i,p)
        verts.extend(p+radius*(x*cos(j*2*pi/N)+y*sin(j*2*pi/N)) for j in range(N))
        if i:
            k=i*N
            faces.extend((k+j-N,k+(j+1)%N-N,k+(j+1)%N,k+j) for j in range(N))
    if cap:faces.extend([tuple(reversed(range(N))),tuple(range(len(verts)-N,len(verts)))])
    o=geom(c,n,verts,faces,m)
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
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
# Local x runs across both legs, y runs from reactor to turbine, z=0 at secondary sheet.
L,P=cfg['bank_m'],.4428
E=L/2
base=col('Annex | deck and access')
support=col('Annex | generator support frames')
dampers=col('Air | paired deck inlets')
module,posts,heads=children(12)
assert len(module.objects)==334
units=cfg['axes']
Y0=units['A1']
origin=Vector((sum(bounds(next(o for o in support.objects if o.name=='A1 grout'))[0])/2,Y0,-6.35))
def install(y):
    return Matrix.Translation((origin.x,y,origin.z))@Matrix.Rotation(pi/2,4,'Z')
def localcopy(c,o,y=Y0):
    a=clone(c,o)
    a.matrix_world=install(y).inverted()@o.matrix_basis
    return a
# Replace only the part of the deck crossed by the new inlets.
for ob in list(base.objects):
    if ob.name.startswith(('Deck between dampers','Deck north')) or 'center beam' in ob.name:
        bpy.data.objects.remove(ob,do_unlink=True)
for ob in list(dampers.objects):bpy.data.objects.remove(ob,do_unlink=True)
floor=mat('Air study | deck','c5cfd7')
side=mat('Air study | blue grey sheet','aabec8')
silver=mat('Air study | alternate panel','c7d6dc')
rail=mat('Air study | seams','48657a')
seal=mat('Air study | edge fillers','26766b')
blue=mat('Air study | boots','198b94')
lip=mat('Air study | intake rims','12596c')
arrowmat=mat('Air study | air path','00c8e0')
gold=mat('Air study | warm air path','ed8533')
ink=mat('Air study | callouts','11324a')
cover=group('01 | Removable jacket')
turn=group('02 | Lower casing')
boots=group('03 | Supply ducts between drops')
ends=group('04 | End panels')
borders=group('05 | Perimeter closures')
aprons=group('06 | Damper frames')
# Sections of 8 mm schematic panel envelope. All elbows are open at both ends.
def panel(c,name,s,a,b,y0,y1,m,t=.008):
    x,z=a;X,Z=b
    k=t/math.hypot(X-x,Z-z)
    dx,dz=(Z-z)*k,(x-X)*k
    v=[(s*h,y,j) for y in (y0,y1) for h,j in [a,b,(X+dx,Z+dz),(x+dx,z+dz)]]
    f=[(0,1,2,3),(7,6,5,4)]+[(i,i+4,(i+1)%4+4,(i+1)%4) for i in range(4)]
    if s<0:f=[q[::-1] for q in f]
    return geom(c,name,v,f,m)
def endplate(c,name,s,poly,y,depth,m):
    n=len(poly)
    v=[(s*x,j,z) for j in (y,y+depth) for x,z in poly]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    if s*depth<0:f=[q[::-1] for q in f]
    return geom(c,name,v,f,m)
def slab(c,n,s,x,X,y,Y,z,Z,m,b=0):
    return block(c,n,*sorted((s*x,s*X)),y,Y,z,Z,m,b)
# Each lower connection lies on a five-section pitch. Leave 267 mm each side of its axis.
stations=[(j-5)*5*P for j in range(11)]
openings=[(max(-E+.32,q-.84),min(E-.12,q+.84)) for q in stations]
assert len(openings)==11 and all(a<b for a,b in openings)
inner,outer=1.36,1.81
ramp=[(1.10,1.10),(.82,1.92),(.49,2.372)]
# Project above the salt half-shell, outside the tube ends. Short ducts leave drops accessible.
def inlet(c,frames,s,a,b):
    poly=[(inner,-.65),(outer,-.65),(outer,.78),(1.10,1.10),(1.10,.49),(inner,.49)]
    for i in (1,2,4,5):
        panel(c,'Intake boot | bend',s,poly[i],poly[(i+1)%6],a,b,blue,.009)
    for y,d in ((a,-.009),(b,.009)):
        endplate(c,'Intake boot | cheek',s,poly,y,d,blue)
    for x in (inner,outer-.03):
        slab(frames,'Inlet guide',s,x,x+.03,a,b,-1.14,-.65,lip)
    for y in (a,b-.025):
        slab(frames,'Frame',s,inner+.03,outer-.03,y,y+.025,-1.14,-.65,lip)
    count=round((b-a)/.42)
    for j in range(count):
        y=a+(j+.5)*(b-a)/count
        slab(frames,'Open vane',s,inner+.031,outer-.031,y-.012,y+.012,-1.08,-.68,rail,.003)
    for x,X in ((inner-.048,inner),(outer,outer+.048)):
        slab(c,'Intake boot | foot',s,x,X,a,b,-.65,-.627,lip,.004)
    for z in (.49,1.10):
        slab(c,'Boot joint',s,1.108,1.145,a,b,z-.009,z+.009,lip)
def casing(s,y,Y,style):
    slab(turn,'Salt sheet lip',s,1.10,1.11,y,Y,.437,.49,rail)
    for a,b in zip(ramp,ramp[1:]):
        panel(turn,'Transition',s,a,b,y,Y,style)
    for z0,z1 in zip([2.372,4.872,7.372,9.872],[4.872,7.372,9.872,12.372]):
        slab(cover,'Removable panel',s,.49,.498,y,Y,z0,z1,style)
        slab(cover,'Horizontal joint',s,.498,.519,y,Y,z0,z0+.037,rail,.002)
        slab(cover,'Vertical joint',s,.498,.518,y,y+.035,z0+.037,z1,rail,.002)
    slab(cover,'Hood ledge',s,.49,.792,y,Y,12.357,12.370,rail)
    for z in (2.372,12.285):
        slab(borders,'Outer stop',s,.4425,.49,y,Y,z,z+.077,seal)
        slab(borders,'Post edge',s,.0965,.0977,y,Y,z,z+.077 if z<12 else 12.287,seal)
for s in (-1,1):
    start=-E
    for a,b in openings:
        inlet(boots,aprons,s,a,b)
        slab(turn,'Closed between boots',s,1.10,1.11,start,a,.49,1.10,side)
        start=b
    slab(turn,'Closed at end',s,1.10,1.11,start,E,.49,1.10,side)
    for j in range(10):
        casing(s,stations[j],stations[j+1],side if j%2 else silver)
    # Close the lower corners onto the horizontal sheet and the vertical salt sheet.
    toe=1.0412 if s>0 else 1.0119
    slab(turn,'Foot | bridge',s,toe,1.10,-E,E,-.009,0,rail)
    slab(turn,'Foot | return',s,1.10,1.11,-E,E,0,.05795,rail)
    # Block the two spaces under each tube bank. Keep inspection ends exposed.
    for x,X in ([(.0965,.1088),(.5612,.5888)] if s>0 else [(.0965,.1381),(.5319,.6181)]):
        slab(turn,'Lower seal',s,x,X,-E,E,-.017,0,seal)
    for k in (-1,1):
        y=k*E
        endplate(ends,'End | skirt',s,[(0,0),(1.10,0),*ramp,(0,2.372)],y,k*.008,side)
        endplate(ends,'End | vertical',s,[(0,2.372),(.49,2.372),(.49,12.37),(0,12.37)],y,k*.008,silver)
        # The header blind ends project 10 mm. Use stand-off corners at the hood face.
        for z,Z,x in [(12.37,14.323,0),(14.323,14.423,.05),(14.423,14.55,0)]:
            if k==1:x=0
            slab(ends,'Hood end',s,x,.792,*sorted((y+k*.014,y+k*.022)),z,Z,side)
        for x,X,z,Z in [(.779,.792,12.370,14.55),(.49,.779,12.36,12.37),(0,.49,12.36,12.37),(0,.779,14.54,14.55)]:
            slab(ends,'Hood return',s,x,X,*sorted((y,y+k*.014)),z,Z,rail)
        if k<0:
            # Indicate the split gland around the 50 mm outside diameter gas tube.
            for i in range(16):
                t,u=i*pi/16,(i+1)*pi/16
                def rim(v,r):
                    return r*sin(v),14.373+r*cos(v)
                def square(v):return rim(v,.05/max(abs(sin(v)),abs(cos(v))))
                endplate(ends,'Gland',s,[rim(t,.026),rim(u,.026),square(u),square(t)],y-.023,.01,seal)
        slab(borders,'End filler',s,0,.4425,*sorted((y,y-k*.0126)),2.372,2.452,seal)
# Closed partitions at the joints and along the post line terminate at the tube entrances.
for j in range(51):
    y=-E+j*P
    for offset in (-1,1):
        lo,hi=sorted((y+offset*.0126,y+offset*.0141))
        if -E<=lo and hi<=E:
            block(borders,'Center stop',-.0965,.0965,lo,hi,2.372,2.452,seal,0)
    block(borders,'Post gap at floor',-.0965,.0965,max(-E,y-.0141),min(E,y+.0141),-.017,0,seal,0)
# Deck outside the generator inlets. The center beam and steel support rails stay put.
aa,bb=origin.x-E+.07,origin.x+E-.27
prev=-18.5
for u,y in sorted(units.items(),key=lambda item:item[1]):
    for a,b in [(prev,y-outer),(y-inner,y-.20),(y-.20,y+.20),(y+.20,y+inner)]:
        block(base,u+(' center beam' if b-a<.41 else ' solid deck'),aa,bb,a,b,-7.4,-7,floor,.002)
    prev=y+outer
    for s in (-1,1):
        last=aa
        for a,b in sorted((origin.x-b,origin.x-a) for a,b in openings):
            slab(base,u+' slot bridge',1,last,a,*sorted((y+s*inner,y+s*outer)),-7.4,-7,floor,.002)
            last=b
        slab(base,u+' end bridge',1,last,bb,*sorted((y+s*inner,y+s*outer)),-7.4,-7,floor,.002)
block(base,'Outer deck',aa,bb,prev,19.5,-7.4,-7,floor,.002)
allparts=[boots,aprons,turn,cover,ends,borders]
installed=group('Air | six jackets and side inlets')
for u,y in units.items():
    for c in allparts:
        ob=instance(installed,u+' / '+c.name,c,(0,0,0))
        ob.matrix_world=install(y)
# The front of the detailed cut is in the space between adjacent salt drops.
slice_c=group('Cut | inlet and duct')
slice_back=group('Cut | continuation')
slice_base=group('Cut | floor and seats')
slice_tubes=group('Cut | tube array')
slice_parts=group('Cut | chambers')
slice_arrow=group('Cut | supply arrows')
slice_path=group('Cut | full path')
slice_lid=group('Cut | hood')
slice_labels=group('Cut | labels')
def repeat(c,g,y):
    return instance(c,g.name,g,(0,y,0))
for j in range(4):
    for c in (posts,module,heads):repeat(slice_tubes,c,P*(j+.5))
for i in range(4):
    block(slice_parts,'Closure',-.442,.442,(i+1)*P-.0125,(i+1)*P+.0125,2.372,2.452,seal,0)
block(slice_base,'Center beam',-.2,.2,0,1.77,-1.05,-.65,floor,.002)
block(slice_base,'Grout',-.185,.185,0,1.77,-.65,-.63,rail,.002)
block(slice_base,'Anchor',-.181,.181,0,1.77,-.63,-.602,rail,.002)
for s in (-1,1):
    for x,X in ((.2,inner),(outer,2.53)):
        slab(slice_base,'Deck',s,x,X,0,1.77,-1.05,-.65,floor,.002)
    slab(slice_base,'Deck bridge',s,inner,outer,.84,1.374,-1.05,-.65,floor,.002)
    slab(slice_base,'Hood',s,.758,.792,0,1.77,12.37,14.55,side)
    slab(slice_lid,'Hood rim',s,.755,.818,0,1.77,14.55,14.63,rail)
    slab(slice_lid,'Collector',s,.79,.824,0,1.77,14.63,15.56,side)
    slab(slice_lid,'Collector top',s,.41,.824,0,1.77,15.56,15.59,rail)
    slab(slice_lid,'Duct',s,.41,.44,0,1.77,15.56,16.45,rail)
def clipped(c,o,lo,hi,vertical=False):
    import bmesh
    a=clone(c,o)
    bm=bmesh.new();bm.from_mesh(o.data)
    bm.transform(o.matrix_basis)
    for y,n in [(lo,-1),(hi,1)]:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),plane_co=(0,0,y) if vertical else (0,y,0),plane_no=(0,0,n) if vertical else (0,n,0),clear_outer=True,dist=1e-6)
    a.matrix_world=Matrix.Identity(4)
    a.data=bpy.data.meshes.new(o.name+' cut')
    bm.to_mesh(a.data);bm.free()
    a.data.update()
    return a
for c in [boots,aprons,turn,cover,borders]:
    for o in c.objects:
        lo,hi=bounds(o)[1]
        if hi<=.00001 or lo>=4*P-.00001:continue
        target=slice_c if lo<.84 else slice_back
        if lo<0 or hi>4*P:clipped(target,o,0,4*P)
        else:clone(target,o)
for ob in support.objects:
    if not ob.name.startswith('A1 ') or 'grout' in ob.name:continue
    t=localcopy(slice_base,ob)
    clipped(slice_base,t,0,4*P)
    bpy.data.objects.remove(t,do_unlink=True)
for c in children(17):
    if not c.name.startswith(('Crown |','Lower | split','Lower | distributed')):continue
    for o in c.objects:
        lo,hi=bounds(o)[1]
        if hi<=0 or lo>=4*P:continue
        if lo<0 or hi>4*P:clipped(slice_parts,o,0,4*P)
        else:clone(slice_parts,o)
def arrow(g,s,pts,r,m=arrowmat,y=-1.52):
    points=[Vector((s*x,y,z)) for x,z in pts]
    d=(points[-1]-points[-2]).normalized()
    tip=points[-1];points[-1]=tip-d*4.9*r
    sweep(g,'Illustrative flow',smooth(points,3*r),r,m,24)
    sweep(g,'Arrowhead',[tip-d*5*r,tip],lambda i,p:2.55*r if not i else .0004,m,32)
# Emphasize the edges cut by the viewing plane, independently of the cover thickness.
linework=group('Cut | highlighted section edges')
for s in (-1,1):
    for pts in [[(1.36,-.65),(1.36,.49),(1.10,.49),(1.10,.437)],[(1.81,-.65),(1.81,.78),*ramp,(.49,12.37),(.775,12.37),(.775,14.55)]]:
        sweep(linework,'Section outline',[Vector((s*x,-.032,z)) for x,z in pts],.012,lip,12)
    arrow(slice_arrow,s,[(1.585,-1.475),(1.585,.36),(1.525,.67),(1.24,.82),(1.022,.85)],.031)
    arrow(slice_arrow,s,[(1.012,.98),(1.009,1.23),(.89,1.56),(.71,1.86),(.475,2.14),(.38,2.35)],.031)
    arrow(slice_arrow,s,[(.37,2.40),(.37,2.94)],.023)
    arrow(slice_path,s,[(1.58,-1.44),(1.58,.64),(.94,.84),(.9,1.65),(.27,2.36),(.27,3.75)],.053)
    for z,m in [(4.1,arrowmat),(7.1,blue),(10.1,gold)]:
        arrow(slice_path,s,[(.27,z),(.27,z+2.48)],.051,m)
    arrow(slice_path,s,[(.28,12.78),(.66,13.4),(.66,14.72),(.19,15.35),(.19,16.24)],.05,gold)
def label(g,t,x,z,h=.096):
    f=bpy.data.curves.new(t,'FONT')
    f.body=t;f.align_x='CENTER';f.align_y='CENTER';f.size=h;f.materials.append(ink)
    ob=bpy.data.objects.new(t,f);g.objects.link(ob)
    ob.location=(x,-.74,z);ob.rotation_euler.x=pi/2
def leader(g,pts,m=ink):
    sweep(g,'Leader',[Vector((x,-.725,z)) for x,z in pts],.005,m,10)
label(slice_labels,'Common supply plenum',0,-1.31,.12)
label(slice_labels,'Center beam',0,-.84,.077)

for s in (-1,1):
    label(slice_labels,'450 mm',s*2.17,-.134,.10)
    label(slice_labels,'Side inlet',s*2.17,.01,.10)
    leader(slice_labels,[(s*1.96,.008),(s*1.81,.008)])
    label(slice_labels,'Air tube inlets',s*1.48,2.585,.108)
    leader(slice_labels,[(s*1.13,2.56),(s*.86,2.56),(s*.39,2.372)])
    label(slice_labels,'Removable cover',s*1.54,3.00,.106)
    leader(slice_labels,[(s*1.13,3),(s*.51,3)])
foot=[slice_c,slice_base,slice_tubes,slice_parts,slice_back]
# Use the original gallery as context. Only these air-study scenes go into the new file.
gallery=children(6)+[installed]
unit=children(11)
openunit=children(17)
single=group('Cut | lower context')
for o in (list(support.objects)+list(base.objects)):
    if o.name.startswith('A1 ') and 'solid deck' not in o.name:localcopy(single,o)
partly=group('Cut | some panels removed')
for c in [cover,turn]:
    for o in c.objects:
        bb=bounds(o)
        if bb[0][0]<0 or bb[1][0]>=-E+P*15:clone(partly,o)
# Single local hood. Keep the longitudinal distribution plenum in the assembly.
hood=group('Cut | removable hood')
for o in col('Air | six collectors').objects:
    if o.name.startswith('A1 '):localcopy(hood,o)
view('01   Air entry | looking along the bank','inlets',foot+[slice_arrow,slice_labels,linework],(0,0,.91),(0,-1,0),5.55,1880,2140)
view('02   Cutaway | plenum to collector','path',foot+[slice_path,slice_lid,linework],(0,0,7.48),(0,-1,0),7.7,2550,1010)
view('03   Inlet | exposed bends','bends',foot,(0,.4,.81),(.42,-1,.22),6.34,1580,1960)
view('04   Side inlets | spacing','spacing',unit+[single,boots,aprons,turn,cover,ends],(1,0,.88),(1,-.31,.27),8.36)
view('05   Casing | remove three bays','cut',openunit+[single,partly,boots,aprons,borders,hood],(0,1,7.0),(1,-.41,.29),30.8,1740,2480)
view('06   Generator | closed','shroud',unit+[single,hood,*allparts],(0,1,7.0),(1,-.43,.26),30.8,1740,2480)
view('07   Gallery | installed','gallery',gallery,(-36,0,3),(.56,-1,.46),77,1650)
view('08   Gallery | air supply and exhaust','stack',children(8)+[installed],(-35,0,10),(.52,-1,.38),80,1750)
# Cut just below the air inlets so that the lower bundles do not obscure them.
cut_tubes=group('Detail | tube entrances from below')
for ob in module.objects:
    t=clipped(cut_tubes,ob,2.363,2.638,True)
    if 'Air | row' in ob.name:
        t.data.materials.clear()
        t.data.materials.append(blue)
        # Blue cross section indicates the clear profile in this detail only.
        v=[ob.matrix_basis@v.co for v in ob.data.vertices[96:144]]
        geom(cut_tubes,'Open bore | highlight',[(v0.x,v0.y,2.359) for v0 in v],[tuple(reversed(range(48)))],arrowmat)
    elif 'Salt A' in ob.name:
        t.data.materials.clear()
        t.data.materials.append(gold)
for ob in posts.objects:
    if 'Box ' in ob.name:clipped(cut_tubes,ob,2.363,2.638,True)
block(cut_tubes,'Post section shading',-.0885,.0885,-.1993,.1993,2.598,2.61,rail,0)
for s in (-1,1):
    slab(cut_tubes,'Edge stop',s,.4425,.49,-.2214,.2214,2.372,2.449,seal)
    slab(cut_tubes,'Casing',s,.49,.498,-.2214,.2214,2.372,2.638,side)
for s in (-1,1):
    block(cut_tubes,'Joint closure',-.442,.442,*sorted((s*.2088,s*.2214)),2.372,2.452,seal,0)
view('09   Lower end | air openings','mouths',[cut_tubes],(0,0,2.38),(0,-.02,-1),1.15,1290,2120)
view('10   Hood | gas line and turns','exit',[*foot,slice_lid],(0,.45,13.93),(.36,-1,.12),6.76,1620,1960)
# Check against the detailed surfaces at a complete repeating section, independent of gallery envelopes.
cache={}
def tree(o):
    if o not in cache:
        cache[o]=BVHTree.FromPolygons([o.matrix_basis@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return cache[o]
bbcache={}
def dims(o):
    if o not in bbcache:bbcache[o]=bounds(o)
    return bbcache[o]
def clash(a,b):
    A,B=dims(a),dims(b)
    if not all(min(u,v)-max(x,y)>1e-5 for (x,u),(y,v) in zip(A,B)):return False
    return bool(tree(a).overlap(tree(b)))
# Align the repeat to the actual installed center. Test sections in front of a
# branch, at the change of panel and beside a blind end.
hits=[]
probe=group('Probes')
obstacles=[clone(probe,q) for q in [*module.objects,*posts.objects,*heads.objects]]
for shift in (P/2,2.5*P,E-P/2):
 for ob,source in zip(obstacles,[*module.objects,*posts.objects,*heads.objects]):
    ob.matrix_world=Matrix.Translation((0,shift,0))@source.matrix_basis
    cache.pop(ob,None)
    bbcache.pop(ob,None)
 for a in [*turn.objects,*cover.objects,*borders.objects,*boots.objects,*ends.objects]:
    lo,hi=bounds(a)[1]
    if lo>shift+P/2 or hi<shift-P/2:continue
    for b in obstacles:
        if clash(a,b):hits.append((a.name,b.name))
for ob in obstacles:bpy.data.objects.remove(ob,do_unlink=True)
bpy.data.collections.remove(probe)
print('tube conflicts',len(hits),hits[:40],flush=True)
clearance=min(abs(y-s)-.194 for s in [(a+b)/2 for a,b in zip(stations,stations[1:])] for interval in openings for y in interval)-.009
assert clearance>.06
# Ten takeoffs each side. Check the boot mouths, walls and all penetration clearances.
external=[o for c in openunit if c.name.startswith(('Lower | split','Lower | distributed','Lower | extended','Crown |')) for o in c.objects if o.type=='MESH']
external_hits=[(a.name,b.name) for a in [*boots.objects,*turn.objects,*ends.objects,*cover.objects] for b in external if clash(a,b)]
print('external conflicts',len(external_hits),external_hits[:12],flush=True)

# Ray-test actual entry planes in the shared repeat.
mouths=[o for o in module.objects if 'Air | row' in o.name]
assert len(mouths)==64
areas=[]
for o in mouths:
    pts=[o.matrix_basis@v.co for v in o.data.vertices]
    def area(points):
        return abs(sum(x.x*y.y-x.y*y.x for x,y in zip(points,points[1:]+points[:1]))/2)
    rings=[pts[i:i+48] for i in range(0,192,48)]
    assert min(map(area,rings))>0.00048
    areas.append(min(area(z) for z in rings))
    center=sum(pts,Vector())/len(pts)
    start=Vector((center.x,center.y,2.371))
    assert tree(o).ray_cast(start,Vector((0,0,1)),10.16)[0] is None
    for q in borders.objects:
        if dims(q)[1][0]<center.y+P/2<dims(q)[1][1]:
            assert tree(q).ray_cast(start+Vector((0,P/2,0)),Vector((0,0,1)),10.16)[0] is None
# Casing end plates stop at the first chamber ends.
for a in [*boots.objects,*turn.objects,*ends.objects,*cover.objects]:
    for b in single.objects:
        if 'side seat' in b.name or 'sole plate' in b.name or 'web' in b.name:
            if clash(a,b):external_hits.append((a.name,b.name))
print('seat hits',external_hits[:8],flush=True)
print('Air area',sum(areas)*50,flush=True)

# Test the gross openings through the modified deck in gallery coordinates.
deck_objects=[o for o in base.objects if o.type=='MESH']
for u,y in units.items():
    for s in (-1,1):
        for a,b in openings:
            for v in (a+.04,(a+b)/2,b-.04):
                for h in (inner+.04,outer-.04):
                    start=install(y)@Vector((s*h,v,-1.25))
                    for ob in deck_objects:
                        box=dims(ob)
                        if all(box[j][0]<=start[j]<=box[j][1] for j in (0,1)):
                            assert tree(ob).ray_cast(start,Vector((0,0,1)),.65)[0] is None,ob.name
checks=dict(units=len(units),sections_per_unit=50,slots_per_side=len(openings),slot_width_m=.45,
            clearance_at_drop_m=round(clearance,4),deck_samples=6*22*6,
            interference_pairs=hits+external_hits,section_air_tubes=len(mouths),sections_sampled=[26,28,50],
            gross_opening_m2=round(2*.45*sum(b-a for a,b in openings),4),
            frame_and_vane_free_m2=round(2*sum(.39*(b-a-.05)-.388*.024*round((b-a)/.42) for a,b in openings),4),
            open_bore_sum_m2=round(sum(areas)*50,4),views=[key for sc,key in shots])
print('Checks',checks,flush=True)
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
assert not hits and not external_hits
# Keep the six assemblies portable when saved. Individual gallery views retain their full deck.
assert len(installed.objects)==36
assert all(abs(o.matrix_basis.translation.z-origin.z)<.0001 for o in installed.objects)
for sc in list(bpy.data.scenes):
    if not any(sc==a for a,k in shots):bpy.data.scenes.remove(sc)
win.scene=shots[0][0]
for sc,key in shots:
    if '--quick' in sys.argv:sc.render.resolution_percentage=35;sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[0][0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,0,.91);sp.region_3d.view_distance=5.5
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-counterflow-casing.blend'),compress=True)
labels=['Air entry','Full path','Lower bends','Salt connections','Open panels','Closed cover','Six generators','Fans and stack','Air tube inlets','Upper turn']
captions=[
'Air rises on both sides of the center beam and enters above the two salt manifolds. Arrows indicate the proposed route. They do not represent a flow simulation.',
'The outer panels narrow above the lower bends. Air leaves the straight passages and turns around the upper salt headers. The hood outlet is projected into the cut for clarity.',
'The common plenum feeds both sides of the same generator. The post and the two outer support rails remain on solid deck.',
'The teal air ducts occupy the spaces between the orange salt drops. A short duct closes each end of the row.',
'Three panel bays are open to reveal the banks and retaining bands. The stepped salt headers remain outside the casing.',
'The lower transition and the removable panels meet the existing exhaust hood. The feedwater and steam connections project beyond the end wall.',
'All six generators fit at the previous spacing. Only the inlet openings in the deck change.',
'The intake, fans, upper duct runs and three flues remain in their original positions.',
'Looking up at one section with the bends cut away. Cyan marks 32 air openings on each side of the box post.',
'The upper chamber surrounds the crossovers and the gas line. This cut projects the exhaust opening into the same plane.']
assert len(labels)==len(shots)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Steam generator air path</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Steam generator air path</h1><div><a href="WISTR-counterflow-casing.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>50 sections per unit &nbsp; · &nbsp; 10 m active legs &nbsp; · &nbsp; Two rows of side inlets &nbsp; · &nbsp; Illustrative air path</p><nav>''']
for i,(_,key) in enumerate(shots):
    parts.append(f'<a href="#{key}">{i+1:02} &nbsp;{labels[i]}</a>')
parts.append('</nav>')
for i,(_,key) in enumerate(shots):
    parts.append(f'<figure id="{key}"><a href="{key}.png"><img alt="{labels[i]}" src="{key}.png"></a><figcaption>{captions[i]}</figcaption></figure>')
parts.append('''<script>
const views=[...document.querySelectorAll("figure")],tabs=[...document.querySelectorAll("nav a")];
let index=0;
function display(){
 index=Math.max(0,views.findIndex(f=>"#"+f.id===location.hash));
 views.forEach((v,i)=>{v.hidden=i!==index;tabs[i].toggleAttribute("aria-current",i===index)});
 window.scrollTo(0,0)
}
onhashchange=display;
onkeydown=e=>{if(e.key==="ArrowRight"||e.key==="ArrowLeft")tabs[(index+(e.key==="ArrowRight"?1:-1)+tabs.length)%tabs.length].click()};
display()
</script></html>''')
(out/'index.html').write_text('\n'.join(parts))
