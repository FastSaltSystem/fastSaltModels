"""Removable common enclosure study. Requires the salt support gallery."""
import bpy, json, sys, math
from pathlib import Path
from math import pi,cos,sin
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parents[1]
src=root/'outputs'
out=src/'sg-wool-panels'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src/'sg-salt-seats/WISTR-salt-seats.blend'),load_ui=False)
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
cache={}
def tree(o):
    if o not in cache:
        cache[o]=BVHTree.FromPolygons([o.matrix_basis@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return cache[o]
def endplate(c,name,s,poly,y,depth,m):
    n=len(poly)
    v=[(s*x,j,z) for j in (y,y+depth) for x,z in poly]
    f=[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)]
    if s*depth<0:f=[q[::-1] for q in f]
    return geom(c,name,v,f,m)
def slab(c,n,s,x,X,y,Y,z,Z,m,b=0):
    return block(c,n,*sorted((s*x,s*X)),y,Y,z,Z,m,b)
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


# Gallery coordinates. A local section runs along +Y, rotated 90 degrees in the hall.
tags='A1 A2 B1 B2 C1 C2'.split()
pitch=6.4
extra=2.5*(pitch-5.5)
center={u:(2.5-j)*pitch for j,u in enumerate(tags)}
delta={u:(2.5-j)*(pitch-5.5) for j,u in enumerate(tags)}
cx=-38.2892
def pose(u):return Matrix.Translation((cx,center[u],-6.35))@Matrix.Rotation(pi/2,4,'Z')
def scene(n):return next(s for s in bpy.data.scenes if s.name.startswith(n+' '))
def first(c,n):return next(o for o in c.objects if o.name.startswith(n))
def ymid(o):return sum(bounds(o)[1])*.5
def move(o,d):o.location.y+=d
def stretch(o,l,h):
    a,b=bounds(o)[1]
    assert b>a and h>l,o.name
    if abs((b-a)-(h-l))<.00001:move(o,l-a);return
    o.data=o.data.copy()
    t=o.matrix_basis.copy()
    for v in o.data.vertices:
        p=t@v.co;p.y=l+(p.y-a)*(h-l)/(b-a);v.co=t.inverted()@p
    o.data.update()
def widen(o):
    l,h=bounds(o)[1]
    stretch(o,l-extra,h+extra)
def outward(o):move(o,math.copysign(extra,ymid(o)))
def unit(u):return col('Unit '+u+' | full assembly')
for u in tags:
    for o in unit(u).objects:move(o,delta[u])
for n in ['Annex | generator support frames','Air | six bottom-entry assemblies','Air | six collectors']:
    for o in col(n).objects:move(o,delta[o.name[:2]])
deck=col('Annex | deck and access')
for o in list(deck.objects):
    n=o.name
    if 'new deck' in n or n=='North edge':
        def shift(y):
            if abs(y)>17:return y+math.copysign(extra,y)
            u=min(tags,key=lambda t:abs(center[t]-delta[t]-y))
            return y+delta[u]
        stretch(o,*map(shift,bounds(o)[1]))
    elif n.startswith(('Deck end','Base slab','Pump aisle','Raised deck face')):widen(o)
    elif n.startswith(('Fascia','North fascia')):outward(o)
    elif n.startswith(('Deck rail','Rail post','Step nosing','Annex stair','Annex rail','Stair post')):
        # Keep the stair in the south end aisle. Move the handrail outside the new panel line.
        o.location.x+=.56
        if n.startswith(('Deck rail','Rail post')) and ymid(o)>-16.36:
            l,h=bounds(o)[1]
            if h-l>1:stretch(o,l-extra,h+extra)
            else:move(o,ymid(o)*extra/16.34)
        else:move(o,-extra)
    if n.startswith(('Raised deck face','Fascia.001')):o.location.x+=.56
    if n.startswith(('Deck end','Base slab')) and bounds(o)[0][1]>-30:o.location.x+=.56
# Extend the last strip of deck and slab to the new fascia.
for z,Z,n in [(-7.4,-7.,'Deck end'),(-9.5,-9.1,'Base slab')]:
    block(deck,'Deck infill '+n,-27.4892,-26.9292,-18.5-extra if z>-8 else -19.5-extra,19.5+extra,z,Z,first(deck,n).active_material,0)
for o in col('Annex | shared air plenum').objects:
    if o.name.startswith(('Plenum floor','Plenum side')):widen(o)
    else:outward(o)
shifted=set()
for c in bpy.data.collections:
    if c.name.startswith(('SF-0','SG air | Natural draft','SG air | South louvres')):
        for o in c.objects:move(o,-extra)
    if c.name.startswith(('SG air | Stack enclosure','SG air | Open flues','Air | three tapered adapters','Detail | B open elbow','Detail | air direction','Detail | gallery north wall')):
        for o in c.objects:
            if o not in shifted:move(o,extra);shifted.add(o)
for o in col('Gallery | overhead crane and columns').objects:
    if o.name.startswith(('Gallery column','Runway','Track')):outward(o)
    if o.name.startswith('Travel bridge'):widen(o)
for o in col('Gallery | walls and roof').objects:
    n=o.name
    if n=='Roof':widen(o)
    elif n.startswith(('Over branches','Branch sill','Branch cap','Branch end')):
        l,h=bounds(o)[1];stretch(o,l-extra if l<0 else l,h+extra if h>0 else h)
    elif n.startswith(('End return','Branch return','North ','South ','Panel joint')) and o not in shifted:outward(o)
    elif n.startswith('Standing seam'):move(o,ymid(o)*extra/19.5)

# Move the branch nozzles and reconnect common pipes at their existing plant interfaces.
for o in col('Pipes | steam and feedwater').objects:
    if o.name[:2] in tags:move(o,delta[o.name[:2]])
    elif 'cross header' in o.name:widen(o)
for o in col('Coolant gas | H-401').objects:
    if 'interface' in o.name:widen(o)
    else:outward(o)
for k in 'ABC':
    c=col('Loop '+k+' | new connections')
    for o in c.objects:
        if o.name[:2] in tags and ' tie' in o.name:
            move(o,delta[o.name[:2]])
            # Continue the bare nozzle inside the panel. Keep the jacket outside
            # the shoulder and start the branch offset beyond the sleeve.
            if 'trim' in o.name:
                o.location.x+=.49
                continue
            hot='hot' in o.name
            x0=cx+11.07
            axis=center[o.name[:2]]+(1.6 if hot else -1.6)
            length=(-21.75 if hot else -24.15)-x0
            fall=1.33 if hot else -1.37
            def path(x):
                ramp=min(1,max(0,(x-.66)/((.73 if hot else .92)*length-.66)))
                return -4.24+fall*(.5-.5*cos(pi*ramp))
            stations=[0,.12,.15,.18,.52,.64,.66]+[.66+(length-.66)*j/64 for j in range(1,65)]
            points=[]
            for x in stations:
                R=.525 if x<=.12 else (.925 if hot else .875)
                angle=math.atan((path(x+.001)-path(x-.001))/.002)
                for j in range(48):
                    a=j*pi/24
                    points.append((x0+x-R*sin(a)*sin(angle),axis+R*cos(a),path(x)+R*sin(a)*cos(angle)))
            faces=[]
            for i in range(len(stations)-1):
                for j in range(48):
                    a=48*i+j;b=48*i+(j+1)%48
                    faces.append((a,b,b+48,a+48))
            faces.extend([tuple(reversed(range(48))),tuple(range(len(points)-48,len(points)))])
            mesh=bpy.data.meshes.new(o.name+' jacket')
            mesh.from_pydata(points,[],faces);mesh.update()
            mesh.materials.append(o.active_material)
            for f in mesh.polygons:f.use_smooth=len(f.vertices)==4
            o.data=mesh;o.matrix_basis=Matrix.Identity(4)
    for service,offset,key in [('hot',1.6,'hot supply'),('cold',-1.6,'suction')]:
        q=first(c,k+' '+key)
        pts=[q.matrix_basis@v.co for v in q.data.vertices]
        x=min(v.x for v in pts)
        ys=[v.y for v in pts if abs(v.x-x)<.0001]
        ports=[center[k+j]+offset for j in '12']+[(min(ys)+max(ys))/2]
        stretch(first(c,k+' '+service+' collector'),min(ports)-.15,max(ports)+.15)
# Resize duct liners between the individual hood necks and the relocated wall.
trunks=col('Air | three trunks')
for o in trunks.objects:
    n=o.name
    if n.startswith('SG label'):move(o,delta[n.split('| ')[1][:2]]);continue
    if n[:2] in tags:move(o,delta[n[:2]]);continue
    k=n[0];a,b=center[k+'2'],center[k+'1']
    if 'soffit' in n:continue
    if 'end closure' in n:move(o,delta[k+'2'])
    elif 'direction' in n:move(o,delta[k+'2'] if ymid(o)<b-delta[k+'1'] else delta[k+'1'])
    else:
        l,h=bounds(o)[1];stretch(o,l+delta[k+'2'],h+extra)
for k in 'ABC':
    a,b=center[k+'2'],center[k+'1']
    soffits=sorted([o for o in trunks.objects if o.name.startswith(k+' | soffit')],key=ymid)
    for o,(l,h) in zip(soffits,[(a-.81,a-.58),(a+.58,b-.58),(b+.58,19.66+extra)]):stretch(o,l,h)
for o in col('Air | seams and sleeve trims').objects:
    k=o.name[0];y=ymid(o)
    if y>18.7:move(o,extra)
    else:
        a=center[k+'2']-delta[k+'2']-.91
        new=y+delta[k+'2']+(y-a)/(19.66-a)*(extra-delta[k+'2'])
        for j in '12':
            if abs(new-center[k+j])<.80:new=center[k+j]+math.copysign(.83,new-center[k+j])
        move(o,new-y)
win.view_layer.update()
# One common jacket per generator. Individual full-depth cassettes share meshes
# across units. The gold faces represent exposed wool in the review cuts.
wool=mat('Mineral wool | cut','db9c43')
wool2=mat('Mineral wool | inner edge','f1c16d')
skins=[mat('Stainless | satin','c6d5dd'),mat('Stainless | alternate','bccdd8')]
seam=mat('Panel edge','506b7b')
teal=mat('Release rail','197886')
ink=mat('Keeper','21475a')
silver=mat('Latch','e2edf0')
light=mat('Tag','ffffff')
deckmat=mat('Section floor','879ca9')
base=group('Jacket | lower walls')
belt=group('Jacket | shoulders')
body=group('Jacket | tall sides')
ends=group('Jacket | end returns')
west=group('Jacket | service extension')
remove=group('Jacket | removable inspection bays')
loose=group('Jacket | withdrawn panels')
sample=group('Jacket | sample cassette')
T=.400
W=2.6
L=11.17
H=14.55
def piece(g,n,x,X,y,Y,z,Z,m,b=.003):
    return block(g,n,x,X,y,Y,z,Z,m,b)
def cassette(g,s,i,j,a,b,z,h,x):
    # Keeping the edge rebates within the envelope preserves the aisle.
    name=('Hot' if s>0 else 'Cold')+' / %02d-%02d'%(i+1,j+1)
    def plate(label,l,r,v,V,k,K,m,bv=.002):
        return slab(g,name+' '+label,s,l,r,v,V,k,K,m,bv)
    q=plate('wool',x,x+T,a,b,z,h,wool,0)
    q['mineral_wool_mm']=400
    q.data.materials.append(seam)
    q.data.polygons[3 if s>0 else 5].material_index=1
    q.data.materials.append(wool2)
    q.data.polygons[1].material_index=2
    plate('liner',x-.003,x,a,b,z,h,seam,0)
    plate('face',x+T,x+T+.003,a+.010,b-.010,z+.010,h-.010,skins[(i+j)%2],.001)
    for r in (a+.062,b-.062):
        for t in (z+.16,h-.16):
            plate('keeper',x+T+.003,x+T+.011,r-.031,r+.031,t-.051,t+.051,ink)
            plate('catch',x+T+.011,x+T+.017,r-.018,r+.018,t-.026,t+.026,silver)
    if j in (0,2,7):
        plate('trim',x+T+.003,x+T+.008,a+.011,b-.011,z+.026,z+.077,teal)
for s in (-1,1):
    for i in range(10):
        a=-L+2*L*i/10;b=-L+2*L*(i+1)/10
        for j,(l,h) in enumerate([(-.65,1.02),(1.02,2.78)]+[(3.18+j*1.895,3.18+(j+1)*1.895) for j in range(6)]):
            off=(s==1 and (i in (3,4,5,6) and j<2 or i in (3,4,5) and 2<=j<=4))
            g=remove if off else (base if j<2 else body)
            cassette(g,s,i,j,a,b,l,h,2.20 if j<2 else .84)
        g=remove if s==1 and i in (3,4,5) else belt
        q=slab(g,'Shoulder | wool',s,.84,W,a,b,2.78,3.18,wool,0)
        q.data.materials.append(seam);q.data.polygons[1].material_index=1
        slab(g,'Shoulder | cover',s,1.247,W-.005,a+.009,b-.009,3.18,3.184,skins[i%2],.001)
        slab(g,'Shoulder | fascia',s,W,W+.006,a+.008,b-.008,2.78,3.18,teal,.002)
        slab(g,'Shoulder | reveal',s,.833,.84,a,b,2.78,3.18,ink,0)
# End panels with openings for insulated ties. Local Y decreases toward the reactor.
def wall(g,n,l,r,a,b,z,h,sign):
    if min(r-l,b-a,h-z)<1e-5:return
    q=piece(g,n,l,r,a,b,z,h,skins[0],0)
    q.data.materials.append(wool)
    for k in (0,1,3,5):q.data.polygons[k].material_index=1
    y=b if sign==1 else a
    for xx in (l+.009,r-.009):
        piece(g,'Return seam',xx-.006,xx+.006,y-.006,y+.006,z,h,seam,.001)
def opening(g,n,x,z,R,l,r,lo,hi,a,b,sign):
    # A rectangular cassette with a real cylindrical opening and visible metal flashing.
    ang=sorted(set([i*2*pi/96 for i in range(96)]+[math.atan2(v-z,u-x)%(2*pi) for u in (l,r) for v in (lo,hi)]))
    N=len(ang)
    assert min(r-x,x-l,z-lo,hi-z)>R,(n,x,z,R,l,r,lo,hi)
    def ring(t,outer=False):
        X,Z=cos(t),sin(t)
        d=min(((r if X>0 else l)-x)/X if abs(X)>1e-9 else 99,((hi if Z>0 else lo)-z)/Z if abs(Z)>1e-9 else 99)
        return d if outer else R
    v=[(x+ring(t,k)*cos(t),y,z+ring(t,k)*sin(t)) for y in (a,b) for k in (False,True) for t in ang]
    f=[]
    for i in range(N):
        j=(i+1)%N
        f.extend([(i,i+N,j+N,j),(i+2*N,j+2*N,j+3*N,i+3*N),(i,j,j+2*N,i+2*N),(i+N,i+3*N,j+3*N,j+N)])
    q=geom(g,n,v,f,skins[1]);q.data.materials.append(ink)
    for p in q.data.polygons:
        if p.index%4==2:p.material_index=1
    y=(a if sign<0 else b)+sign*.003
    rim=[(x+d*cos(t),y,z+d*sin(t)) for d in (R,R+min(.052,R*.32)) for t in ang]
    geom(g,n+' | flashing',rim,[(i,i+N,(i+1)%N+N,(i+1)%N) for i in range(N)],teal)
for s in (-1,1):
    x,X=sorted((s*.84,s*1.24))
    slab(ends,'Upper end | wool',s,.84,1.24,-L-.4,-L,3.18,H,skins[1],0)
    slab(ends,'Upper end | wool',s,.84,1.24,L,L+.4,3.18,H,skins[1],0)
    for u in (-1,1):
        a,b=sorted([u*L,u*(L+T)])
        for j in range(6):
            l=3.18+j*1.895
            if j==5 and u<0:continue
            wall(ends,'End | tower',*sorted([0,s*.84]),a,b,l,l+1.895,u)
    opening(ends,'Tie | '+str(s),s*1.6,2.11,.965 if s>0 else .915,*sorted((s*.55,s*W)),.84,3.18,-L-T,-L,-1)
    wall(ends,'Front | foot',*sorted([0,s*W]),-L-T,-L,-.65,.84,-1)
    wall(ends,'Front | center',*sorted([0,s*.55]),-L-T,-L,.84,3.18,-1)
    wall(ends,'Back | cheek',*sorted([s*1.7,s*W]),L,L+T,-.65,3.18,1)
    slab(west,'Fork access | side',s,1.30,1.70,L,14.01,-.65,1.62,skins[0],.004)
    wall(west,'Fork | closure',*sorted([0,s*1.70]),L,L+T,2.02,3.18,1)
    slab(west,'Fork access | lid',s,0,1.70,L,14.01,1.62,2.02,skins[1],.004)
    opening(west,'Service | '+str(s),s*.73,.9,.69 if s==1 else .45,*sorted((0,s*1.7)),-.65,2.02,14.01,14.41,1)
# Gas line exits below the hood, with a slot for the elbow at the top.
wall(ends,'Gas | below',-.84,.84,-L-T,-L,12.655,14.315,-1)
for s in (-1,1):wall(ends,'Gas | cheeks',*sorted((s*.072,s*.84)),-L-T,-L,14.315,H,-1)
# Pull one complete side cassette out of the opening for the inspection view.
for o in remove.objects:
    if o.name.startswith('Hot / 05-02'):
        clone(loose,o,(.70,-1.40,-.60))
        clone(sample,o,(-2.2,1.117,-1.9))
# The original gallery scenes use shared instances. Detail scenes remain accessible.
complete=[base,belt,body,ends,west,remove]
jacket=group('Panels | closed enclosure')
for g in complete:jacket.children.link(g)
fitted=group('Panels | six generator jackets')
for u in tags:
    instance(fitted,'Enclosure '+u,jacket,(0,0,0)).matrix_world=pose(u)
for sc in bpy.data.scenes:
    if sc.name[0].isdigit():sc.name='Salt '+sc.name
    if sc.name.startswith(('Gallery 01','Gallery 05','Gallery 06','Gallery 09')):sc.collection.children.link(fitted)
    if sc.name.startswith('Gallery 03'):sc.camera.location.y+=extra
# Local review uses actual steel and pipes from A1. Move a copy into local coordinates.
one=group('Review | A1 interior')
hood=group('Review | A1 collector')
u='A1'
for g in (unit(u),col('Air | six bottom-entry assemblies'),col('Air | six collectors'),col('Annex | generator support frames')):
    for o in g.objects:
        if o.name[:2]==u or g==unit(u):
            cp=clone(hood if g.name.startswith('Air | six collectors') else one,o)
            cp.matrix_world=pose(u).inverted()@o.matrix_basis
# The wall behind the lower cut is the existing flow casing.
cross=group('Section | lower bank')
for name in ['Base | four exposed frames','Cut | floor and seats','Cut | spaced webs behind section','Base | section faces','Base | seated sheets','Salt | stepped header detail','Lower | cut supply chamber']:
    cross.children.link(col(name))
for o in col('Cut | inlet and duct').objects:
    if o.type=='MESH' and bounds(o)[2][1]<2.40:cross.objects.link(o)
# Include the tube bank through the air casing in this short cut.
tube_cut=group('Section | bank')
for o in col('Repeat | 126 water U + 144 salt + 64 air').objects:
    if bounds(o)[2][0]>3.4:continue
    c=clipped(tube_cut,o,-.1,3.44,True)
    if o.active_material:c.data.materials.append(o.active_material)
for s in [-1,1]:
    slab(cross,'Tube bank air skin',s,.490,.498,0,1.7712,2.372,3.44,seam,0)
for i in range(4):
    instance(cross,'Lower tubes',tube_cut,(0,(i+.5)*.4428,0))
    block(cross,'Post cut',-.0965,.0965,.0141+i*.4428,(i+1)*.4428-.0141,.25,3.44,teal,0)
slice_panel=group('Section | jacket thickness')
for s in [-1,1]:
    for l,r,z,Z in [(2.2,W,-.65,2.78),(.84,W,2.78,3.18),(.84,1.24,3.18,3.44)]:
        slab(slice_panel,'Mineral wool | section',s,l,r,0,1.7712,z,Z,wool,0)
        slab(slice_panel,'Cover | section',s,r,r+.005,0,1.7712,z,Z,teal,0)
piece(slice_panel,'Deck edge',-2.65,-2.35,0,1.7712,-1.05,-.65,deckmat)
piece(slice_panel,'Deck edge',2.35,2.65,0,1.7712,-1.05,-.65,deckmat)
# A close view of panel skins and exposed core.
for o in list(sample.objects):
    if ' wool' in o.name:
        o.data=o.data.copy()
        for p in o.data.polygons:p.material_index=0
    elif ' liner' in o.name:o.location.x-=.30
    else:o.location.x+=.43
# Display facing edges enter the end rebates.
for s in [-1,1]:
    slab(ends,'Top capping',s,.793,1.247,-L,L,14.55,14.574,teal,0)
    for u in [-1,1]:
        y,Y=sorted([u*L,u*(L+.4)])
        piece(ends,'Back cladding',*sorted([s*1.7,s*W]),y,Y,3.18,3.187,seam,0)
        slab(ends,'End trim',s,2.60,2.607,y,Y,-.65,3.18,seam,.001)
        slab(ends,'Corner',s,1.24,1.247,y,Y,3.18,14.55,seam,.001)
        slab(ends,'Top closure',s,.62 if u<0 else 0,1.247,y,Y,14.55,14.574,teal,0)

for j in range(1,6):
    for s in (-1,1):
        z=3.18+1.895*j
        piece(remove if j<=3 and s>0 else body,'Rebate',*sorted([s*1.244,s*1.253]),-L,L,z-.017,z+.017,seam,.001)

view('01   A1 | maintenance opening','opened',[one,hood,base,belt,body,ends,west,loose],(0,1,6.7),(1,-.56,.32),31.4,1610,2110)
view('02   A1 | all panels fitted','closed',[one,hood,jacket],(0,1,6.7),(.98,.55,.33),31.4,1610,2110)
view('03   Salt headers | jacket section','section',[cross,slice_panel],(0,.7,1.14),(0,-1,.005),6.6,1610,2030)
view('04   Panel | separated facings','cassette',[sample],(.21,0,0),(.38,-1,.45),3.66,1630,2010)
view('05   Gallery | installed','gallery',list(scene('Gallery 01').collection.children),(-35,0,5),(.75,-1,.82),71,1660,2170)
view('06   Gallery | plan','plan',list(scene('Gallery 05').collection.children),(-36,0,4),(0,0,1),61,1960,2020)
view('07   Gallery | aisles','aisles',[fitted,deck,col('Annex | generator support frames'),col('Air | six collectors')]+[unit(k) for k in tags],(-39,0,.8),(1,0,.032),46,1190,2230)
view('08   A1 | branch access','access',[one,base,belt,body,ends,west,loose],(1.8,-.21,1.53),(1,-.38,.25),13,1310,2110)
# Show the full height of the stack, as well as the closer gallery view.
view('09   Installed | full height','stack',list(scene('Gallery 01').collection.children),(-34,1,12),(.68,-1,.65),85,1960,2180)
win.view_layer.update()
# Check the one-to-one connections at the two ends of each jacket.
from mathutils.bvhtree import BVHTree
def worldtree(o,M):
    return BVHTree.FromPolygons([M@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
def touches(items,outer):
    result=[]
    for o,M in items:
        if o.type!='MESH':continue
        t=M@o.matrix_basis
        bb=[(min(v),max(v)) for v in zip(*(t@Vector(p) for p in o.bound_box))]
        test=None
        for p,pb in outer:
            if not all(min(b,d)-max(a,c)>.00005 for (a,b),(c,d) in zip(bb,pb)):continue
            if test is None:test=worldtree(o,t)
            if tree(p).overlap(test):result.append([p.name,o.name])
    return result
outer=[(o,bounds(o)) for g in complete for o in g.objects if o.type=='MESH']
test=[(o,Matrix.Identity(4)) for o in one.objects]+[(o,Matrix.Identity(4)) for o in hood.objects]
for o in one.objects:
    if o.instance_collection and 'envelope' not in o.instance_collection.name:
        test.extend((q,o.matrix_basis) for q in o.instance_collection.objects)
for g in (col('Loop A | new connections'),col('Pipes | steam and feedwater'),deck):
    test.extend((q,pose('A1').inverted()) for q in g.objects if q.name.startswith(('A1 ','Rail','Deck rail')))
hits=touches(test,outer)
print('HITS',len(hits),hits[:15],flush=True)
pipehits=[]
for k in 'ABC':
    group1=col('Loop '+k+' | new connections')
    for o in group1.objects:
        if ' tie' not in o.name or 'trim' in o.name:continue
        for q in list(group1.objects)+list(deck.objects)+list(col('Gallery | walls and roof').objects):
            if q.type!='MESH' or q==o or 'trim' in q.name or q.name==k+' '+o.name.split()[1]+' collector':continue
            # The two ports end on the same collector center plane. Exclude only
            # coincident end faces inside that common junction.
            if q.name.startswith(k+(' hot supply' if 'hot' in o.name else ' suction')):
                assert abs(bounds(o)[0][1]-bounds(q)[0][0])<.0001
                continue
            if overlap(bounds(o),bounds(q)) and tree(o).overlap(tree(q)):pipehits.append([o.name,q.name])
print('Tie conflicts',pipehits[:16],flush=True)
for k in 'ABC':
    print(k,[(o.name,bounds(o)[1]) for o in col('Loop '+k+' | new connections').objects if 'collector' in o.name])
print('Check positions',[(o.name,bounds(o)[1]) for o in col('Gallery | walls and roof').objects if o.name.startswith('North lower')])

assert not hits and not pipehits,(hits,pipehits)
outermost=max(max(abs(l),abs(r)) for o,((l,r),_,_) in outer)
gap=round(pitch-2*outermost,4)
assert gap>1.16 and .7<gap
checks=dict(generator_centers_m=center,nominal_aisle_m=round(pitch-2*W,4),clear_at_latches_m=gap,
    sample_withdrawal_m=.70,panel_depth_m=T,reactor_end_sleeves=12,steam_water_sleeves=12,
    jacket_mesh_crossings=hits,branch_crossings=pipehits,gallery_width_m=39+2*extra,
    stack_move_m=extra,views=[key for _,key in shots])
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
win.scene=shots[0][0]
bpy.data.orphans_purge(do_recursive=True)
quick='--quick' in sys.argv
for sc,key in shots:
    if quick:sc.render.resolution_percentage=32;sc.display.render_aa='FXAA'
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[0][0]
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        sp=a.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600;sp.use_local_camera=False
        sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(0,1,6.4);sp.region_3d.view_distance=34
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
if not quick:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-wool-panels.blend'),compress=True)
labels=['Open bays','Closed','Cross section','Panel','Gallery','Plan','Aisles','Header access','Full stack']
captions=[
'One common jacket encloses A1. Several cassettes are hidden and one is pulled forward to expose the header, its branches and the original airflow casing.',
'The service end encloses the water and steam forks. The jacket steps inward above the salt headers and ends at the removable exhaust collector.',
'Gold marks the 400 mm mineral wool section. The original air casing and the deck openings remain inside the lower jacket.',
'One representative removable lower cassette. The two metal facings are separated for this view. Retainers are schematic.',
'All six jackets installed on the wider deck. The three exhaust paths connect to the relocated stack. The roof, crane and walls are hidden.',
'Plan view of the revised gallery. The pumps and plant connections stay in place. The new generator pitch is 6.4 m.',
'The nominal gap is 1.2 m across each of the five aisles at the widest panels. The pipes and overhead ducts are hidden.',
'With the nearby panels removed, the header pedestals and individual branches can be seen behind the front cassette.',
'Full height of the existing three-flue stack at its new position. The walls and crane are hidden.']
assert len(shots)==len(labels)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Mineral wool enclosures</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 285px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Mineral wool enclosures</h1><div><a href="WISTR-wool-panels.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>400 mm panel allowance &nbsp; · &nbsp; 6.4 m centers &nbsp; · &nbsp; 1.2 m between lower jackets &nbsp; · &nbsp; Layout study</p><nav>''']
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
