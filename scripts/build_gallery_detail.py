"""Place the six SG detail assemblies in the west gallery. Run with Blender 5.2."""
from pathlib import Path
import math, json, bpy
from math import sin, cos, pi
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
out=root/'outputs/sg-gallery-detail'
out.mkdir(exist_ok=True)
site=root/'outputs/sg-gallery-branches'
detail=root/'outputs/sg-detail'
r=json.loads((detail/'checks.json').read_text())
assert r['checked_secondary_routes']==4 and r['gas_collector_header']=='cold outlet'
assert r['stepped_spacing_mm']==5500 and r['full_length_mm']==17958 and r['floor_raise_mm']==650 and r['branch_entry']=='top'
pitch=r['stepped_spacing_mm']/1000
centers={f'{k}{j+1}':(2.5-2*i-j)*pitch for i,k in enumerate('ABC') for j in range(2)}
grade,deck=-9.1,-7.
sheet=deck+r['floor_raise_mm']/1000
crown=deck+r['height_above_floor_mm']/1000
rise=crown-2.3014
east=-27.2192
west=east-r['full_length_mm']/1000
secondary_end=west-r['secondary_extension_mm']/1000
stub=west-r['secondary_stub_mm']/1000
ax=(west+east)/2
wall=-53.4772
half=19.5
dx=east+20.7192
dy=half-11
craneRise=3.7
roof=13.25+craneRise
XH=-19.34
zh,zc=-2.91,-5.61
port=sheet+r['stepped_header_elevation_mm']/1000
tie=deck+r['gallery_tie_in_above_deck_mm']/1000
bpy.ops.wm.read_factory_settings(use_empty=True)
win=bpy.context.window
def load(path,prefixes):
    with bpy.data.libraries.load(str(path),link=False) as (src,dst):
        dst.collections=[n for n in src.collections if n.startswith(prefixes)]
    return dst.collections
lib=load(site/'WISTR-gallery-branches.blend',('Turbine hall | machinery','Current vessel','Reactor | cut wall','North services','Air | south','Access | southeast','Exterior | reactor','Exterior | turbine','West gallery | floor','Loop ','Pair ','SG air | South','SG air | Three supply fans','SG air | Stack enclosure','SG air | Open flues','SG air | Six inlet','SG air | A removable','SG air | B removable','SG air | C removable','SG air | A insulated','SG air | B insulated','SG air | C insulated','Gallery | roof'))
def source(n):return next(c for c in lib if c.name.startswith(n))
def group(n):return bpy.data.collections.new(n)
def clone(c,o,delta=(0,0,0),name=None):
    a=o.copy();c.objects.link(a)
    if name:a.name=name
    a.location+=Vector(delta)
    return a
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_world@Vector(p) for p in o.bound_box))]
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
        turn=1.20 if abs(b.x-XH)<.001 else r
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
def material(o):return o.active_material
def resize(o,axis,lo,hi):
    # Collection imports may have vertices expressed in either local or site coordinates.
    o.data=o.data.copy()
    M=o.matrix_basis;I=M.inverted()
    a,b=[f((M@v.co)[axis] for v in o.data.vertices) for f in (min,max)]
    for v in o.data.vertices:
        p=M@v.co;p[axis]=lo+(hi-lo)*(p[axis]-a)/(b-a)
        v.co=I@p
    o.data.update()
def oldbounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
floor=mat('Concrete | deck','bdcbd4')
concrete=mat('Concrete | envelope','ccd6dc')
steel=mat('Frame | graphite','4a6479')
edge=mat('Skid | steel','718c9e')
blue=mat('Intake plenum','178891')
yellow=mat('Safety yellow','edb74b')
purple=mat('Steam jacket','9859b6')
water=mat('Feedwater jacket','407fb5')
air=mat('Exhaust trunks','a4b8c7')
trim=mat('Roof seams','93a8bb')
colors=[mat('Pair '+k,h) for k,h in zip('ABC',['008787','335e9d','b3712d'])]
hall=source('Turbine hall | machinery')
plant=[source(n) for n in ('Current vessel','Reactor | cut wall','North services','Air | south','Access | southeast')]
hallShell=group('Site | turbine exterior')
for o in source('Exterior | turbine').objects:
    if o.name.startswith('site.turbine.'):clone(hallShell,o,(-13,0,0))
for o in hall.objects:o.location.x-=13
for o in source('North services').objects:
    if o.name.startswith('site.control_annex.'):o.location+=Vector((-13,-10,0))
base=group('Annex | deck and access')
support=group('Annex | generator support frames')
pit=group('Annex | shared air plenum')
fans=source('SG air | Three supply fans')
inlet=source('SG air | South')
for c in [fans,inlet]:
    for o in c.all_objects:o.location+=Vector((dx,-dy,0))
dampers=source('SG air | Six inlet')
def oldY(u):return (1-'ABC'.index(u[0]))*6.3702+(1 if u[1]=='1' else -1)*1.34255
for o in dampers.objects:o.location+=Vector((dx,centers[o.name[:2]]-oldY(o.name[:2]),0))
# Wide plenum with six deck slots at the new axes.
x0,x1=-38.3972+dx,-21.12+dx
a,b=-37.9972+dx,-21.52+dx
south,north=-12.45-dy,half-1.55
block(pit,'Plenum floor',x0,x1,south,north,-9.9,-9.7,steel)
for x in (x0,x1-.16):block(pit,'Plenum side',x,x+.16,south,north,-9.7,-7.4,blue)
block(pit,'Plenum north',x0,x1,north-.16,north,-9.7,-7.4,blue)
block(pit,'Intake sill',x0,x1,south,south+.16,-9.7,-8.82,blue)
block(pit,'South lintel',x0,x1,-half,-half+1,-7.4,deck,blue)
start=-half+1
for y in sorted(centers.values()):
    block(base,'Deck between dampers',a,b,start,y-.65,-7.4,deck,floor)
    start=y+.65
block(base,'Deck north',a,b,start,half,-7.4,deck,floor)
for lo,hi in ((wall,a),(b,east+.18)):
    block(base,'Deck end',lo,hi,-half+1,half,-7.4,deck,floor)
    block(base,'Fascia',lo,hi,-half+1,-half+1.17,grade,-7.4,edge)
    block(base,'Base slab',lo,hi,-half,half,grade-.4,grade,floor)
block(base,'North fascia',wall,east+.18,half-.8,half-.62,grade,-7.4,edge)
block(base,'Pump aisle',east+.18,-17.889,-16.65,16.65,grade-.4,grade,floor)
block(base,'Raised deck face',east+.02,east+.18,-half+1,half,grade,-7.4,edge)
for o in source('West gallery | floor').objects:
    if o.name.startswith(('Annex stair','Step nosing','Stair post','Annex rail.00','Annex rail')):
        if o.name.startswith('Annex rail') and o.name not in ['Annex rail','Annex rail.001','Annex rail.002','Annex rail.003']:continue
        clone(base,o,(dx,-7.43,0))
for low,high in [(-18.48,-17.52),(-16.32,18.45)]:
    for z in (.55,1.05):
        block(base,'Deck rail',east+.015,east+.074,low,high,deck+z,deck+z+.05,yellow)
    for y in [low+i*(high-low)/math.ceil(high-low) for i in range(math.ceil(high-low)+1)]:
        block(base,'Rail post',east+.018,east+.067,y-.025,y+.025,deck,deck+1.05,yellow)
# Append only full-size parts from the final detail. Share mesh data across copies.
master=load(detail/'sg-detail.blend',tuple(f'{v:02}  ' for v in [19,21,22,23,24,28,29,30]))
assert len(master)==8
units={}
hoods=group('Air | six collectors')
trunks=group('Air | three trunks')
for u,y in centers.items():
    g=units[u]=group('Unit '+u+' | full assembly')
    transform=Matrix.Translation((ax,y,sheet))@Matrix.Rotation(pi/2,4,'Z')
    for c in master:
        for ob in c.objects:
            cp=clone(g,ob,name=u+' / '+ob.name)
            cp.matrix_world=transform@ob.matrix_basis
    # Low continuous side rails bear on the deck, outside the air slots.
    for sign in (-1,1):
        _,radius,depth,_=r['bottom_sections_mm'][str(sign)][-1]
        mid=y+sign*(.735+radius/1000+.05)
        top=sheet-depth/1000
        block(support,u+' side seat',secondary_end,east,mid-.05,mid+.05,top-.14,top+.09,steel)
        block(support,u+' web',secondary_end,east,mid-.024,mid+.024,deck+.045,top-.14,edge)
        block(support,u+' sole plate',secondary_end,east,mid-.12,mid+.12,deck,deck+.045,steel)
    for ob in source('SG air | '+u[0]+' removable').objects:
        if ob.name.startswith(u+' '):
            clone(hoods,ob,(dx,y-oldY(u),rise))

stack=[source('SG air | Stack enclosure'),source('SG air | Open flues')]
for c in stack:
    for o in c.objects:
        o.location+=Vector((dx,dy,0))
        if o.type!='MESH':continue
        lo,hi=oldbounds(o)[2]
        # Only raise the inlet panels. Preserve the 45 m flue lip.
        if 3.35<lo<5 or 3.35<hi<5:
            resize(o,2,lo+rise*(3.35<lo<5),hi+rise*(3.35<hi<5))
        if o.name.startswith('Horizontal joint') and abs(lo-6.9)<.1:o.location.z+=1.25
ductx=[]
for i,k in enumerate('ABC'):
    x=-24.755-i*4.378+dx
    ductx.append(x)
    low=centers[k+'2']-.77
    top=4.845+rise
    block(trunks,k+' | exhaust',x-1.11,x+1.11,low,13.24+dy,top-1.32,top,air,.045)
    block(trunks,k+' | stripe',x-.33,x+.33,low+.04,13.15+dy,top,top+.016,colors[i])
    for j in range(1,round((13.24+dy-low)/2.4)):
        y=low+j*2.36
        block(trunks,k+' | jacket seam',x-1.14,x+1.14,y-.035,y+.035,top-1.35,top+.034,edge)
    for u in (k+'1',k+'2'):
        for o in source('SG air | '+k+' insulated').objects:
            if o.name.startswith((u+' | nameplate','SG label | '+u)):
                clone(trunks,o,(dx,centers[u]-oldY(u),rise))
# Twin headers serving the turbine hall. Water crosses underneath the high steam header.
secondary=group('Pipes | steam and feedwater')
routes={}
def pipe(g,n,pts,r,m,bend=1.45):
    path=smooth(pts,bend)
    a=sweep(g,n,path,r,m,48)
    a['layout_radius_m']=r
    routes[n]=(a,pts)
    return a
def hall_port(prefix,idx):
    ob=next(o for o in hall.objects if o.name.startswith('turbine.piping.'+prefix))
    return ob.matrix_basis@ob.data.splines[0].points[idx].co.xyz
S=hall_port('Main steam to HP',0)
F=hall_port('HP4 feedwater to SG interface',-1)
xs,xw=-50.36,-51.85
for x,z,off,rad,m,name in [(xs,2.65,.65,.9075,purple,'Steam'),(xw,tie,-.65,.62,water,'Water')]:
    pipe(secondary,name+' cross header',[(x,y+off,z) for y in (-14.3,14.3)],rad,m)
for u,y in centers.items():
    pipe(secondary,u+' steam',[(stub,y+.65,tie),(xs,y+.65,tie),(xs,y+.65,2.65)],.6775,purple,1.18)
    pipe(secondary,u+' water',[(stub,y-.65,tie),(xw,y-.65,tie)],.4375,water)
pipe(secondary,'Steam to HP',[(xs,S.y,2.65),(xs,S.y,S.z),S],.9075,purple)
pipe(secondary,'HP4 to water',[(xw,-5.1,tie),(xw,-5.1,F.z),(xw-1.25,-5.1,F.z),(wall-.65,F.y,F.z),F],.62,water,1.0)
loops=[]
pumps=group('Circulation pumps | existing locations')
data=json.loads((site/'routes.json').read_text())['routes']
for i,k in enumerate('ABC'):
    for o in source('Pair '+k+' | pump').objects:
        if o.name.startswith(('P-'+k,k+' | pump pad')):clone(pumps,o)
    g=group('Loop '+k+' | new connections');loops.append(g)
    old=source('Loop '+k+' | insulated')
    hot=material(old.objects[k+' hot']);cold=material(old.objects[k+' cold'])
    for o in old.objects:
        if o.name.startswith(('Jacket band',k+' | cold flow',k+' | hot flow')) or o.name==k+' cold':clone(g,o)
    cy=(1-i)*6.3702
    hx,cx=-21.75,-24.15
    hp=data[k+' hot']['points'][:-2]
    hp.append((hx,hp[-1][1],zh))
    pipe(g,k+' hot supply',hp,1.1375,hot,1.85)
    pipe(g,k+' suction',[(cx,cy,zc),(-16.50,cy,zc),(-16.50,cy,-4.13)],1.0875,cold,1.32)
    for name,s,x,z,main,rad,m,y0 in [('hot',1,hx,zh,1.1375,.925,hot,hp[-1][1]),('cold',-1,cx,zc,1.0875,.875,cold,cy)]:
        ys=[centers[k+j]+s*1.6 for j in '12']
        lo=min(ys+[y0])-.15;hi=max(ys+[y0])+.15
        pipe(g,k+' '+name+' collector',[(x,lo,z),(x,hi,z)],main,m)
        for j,y in enumerate(ys):
            # Two smooth offsets. All six units have their hot connection on +Y.
            path=[]
            for t in [0]+[.08+.84*f/40 for f in range(41)]+[1]:
                # Rise early so the hot branch clears the crossing cold header.
                span=.65 if name=='hot' else .84
                q=max(0,min(1,(t-.08)/span))
                path.append((east+(x-east)*t,y,port+(z-port)*(.5-.5*cos(pi*q))))
            n=k+str(j+1)+' '+name+' tie'
            o=sweep(g,n,[Vector(p) for p in path],rad,m,48)
            routes[n]=(o,path)
            sweep(g,n+' trim',[Vector((east+u,y,port)) for u in (.055,.125)],rad+.025,edge)
# Wider structural shell, lower link to the existing curved reactor portal.
bridge=group('Gallery | overhead crane and columns')
shell=group('Gallery | walls and roof')
ex=-23.3
eave=roof-.2
for side in (-1,1):
    y=side*(half-.65)
    for x in [wall+.42,-47.7,-42.35,-37.85,-33.42,-28.66,ex-.55]:
        block(bridge,'Gallery column',x-.17,x+.17,y-.185,y+.185,grade,10.65+craneRise,steel)
    block(bridge,'Runway',wall,ex-.28,y-.2,y+.2,10.41+craneRise,10.89+craneRise,steel)
    block(bridge,'Track',wall,ex-.28,y-.08,y+.08,10.89+craneRise,11.0+craneRise,edge)
for o in source('Gallery | roof frame').objects:
    if o.name.startswith(('Trolley','Hoist','Travel bridge','Line')):
        cp=clone(bridge,o,(dx,0,craneRise))
        if cp.name.startswith('Travel bridge'):resize(cp,1,-half+.5,half-.5)
block(shell,'Roof',wall,ex,-half,half,eave,roof,concrete)
for i in range(-9,10):
    block(shell,'Standing seam',wall,ex,i*2-.038,i*2+.038,roof,roof+.045,trim)
block(shell,'North lower',wall,ex,half-.38,half,grade,3.405+rise,concrete)
block(shell,'North upper',wall,ex,half-.38,half,4.965+rise,eave,concrete)
p=wall
for x in sorted(ductx):
    block(shell,'North pier',p,x-1.23,half-.38,half,3.405+rise,4.965+rise,concrete)
    p=x+1.23
block(shell,'North pier',p,ex,half-.38,half,3.405+rise,4.965+rise,concrete)
for x,X,z in [(wall,x0,grade),(x0,x1,-6.36),(x1,ex,grade)]:
    block(shell,'South wall',x,X,-half,-half+.38,z,eave,concrete)
for i in range(1,7):
    x=wall+i*4.45
    block(shell,'Panel joint',x,x+.07,-half-.06,-half,-6.37,eave,trim)
# East wall has a central 22 m opening and two wings outside the salt lines.
link=-20.21
for s in (-1,1):
    ya,yb=sorted((s*16.75,s*half))
    block(shell,'End return',ex-.26,ex,ya,yb,grade,eave,concrete)
    ya,yb=sorted((s*11,s*16.75))
    block(shell,'Over branches',ex-.26,ex,ya,yb,-1.32,eave,concrete)
    block(shell,'Branch sill',ex-.26,ex,ya,yb,grade,-6.94,concrete)
    block(shell,'Branch cap',ex,link,ya,yb,-1.32,-1.12,concrete)
    block(shell,'Branch end',link-.18,link,ya,yb,grade,-1.32,concrete)
    block(shell,'Branch return',ex,link,*sorted((s*16.57,s*16.75)),grade,-1.32,concrete)
    ya,yb=sorted((s*10.62,s*11))
    block(shell,'Close portal',link-.18,-17.889,ya,yb,-6.94,-1.32,concrete)
    block(shell,'Portal side',ex,-17.889,ya,yb,-1.32,13.05,concrete)
    block(shell,'Portal base',ex,-17.889,ya,yb,grade,-6.94,concrete)
block(shell,'Portal head',ex-.26,ex,-11,11,13.05,eave,concrete)
for j in range(96):
    y=-11+j*22/96
    x=-math.sqrt(441-(y+11/96)**2)
    block(shell,'Portal roof',ex,x,y,y+22/96,13.05,13.25,concrete,0)
# Workbench inspection views. Keep the inherited alternatives in the source file only.
gallery=[base,pit,fans,inlet,dampers,support,*units.values(),hoods,trunks,secondary,*loops,pumps]
shots=[]
def view(title,key,groups,point,eye,width,h=1360,w=2080):
    sc=bpy.data.scenes.new(title) if shots else win.scene
    win.scene=sc;sc.name=title
    for g in groups:sc.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    sc.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*145
    if eye.z!=1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=width;cam.data.clip_end=500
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
view('01   Six generators | reactor end','gallery',gallery,(-33,-.8,-.6),(.91,-.54,.84),65,1740)
view('02   Six units | overhead','plan',gallery,(-34,-.75,0),(0,0,1),63,1640)
view('03   Feedwater and steam | turbine end','steam',[*units.values(),base,support,secondary,hoods,trunks],(-40,0,-2.0),(-1,-.42,.52),49,1490)
view('04   Center pair | Y connections','pair',[units['B1'],units['B2'],base,support],
     (-46.7,0,-5.9),(-1,-.35,1.24),13,1340)
view('05   Coolant connections | three loops','coolant',[*loops,pumps,*units.values()],(-23,0,-3),(.04,-.28,1),60,1470)
view('06   Gallery | bridge crane','crane',gallery+[bridge],(-34,0,3),(.5,-1,.42),67,1500)
view('07   Gallery section | six units','section', [*units.values(),support,base,dampers,pit,hoods,trunks,bridge],(-35,0,3),(1,0,0),45,1460)
view('08   Supply fans and exhaust stack','air',gallery+stack,(-34,0,10),(.52,-1,.38),80,1750)
view('09   Plant | cutaway','site',[*plant,hall,*gallery,*stack],(-40,0,2),(.23,-1,1.18),153,1170)
view('10   Plant | buildings','outside',[*plant,hall,*gallery,*stack,bridge,shell,hallShell,source('Exterior | reactor')],(-40,0,3),(.39,-1,.58),158,1190)
for s,_ in reversed(shots):win.scene=s;bpy.context.view_layer.update()
# Validate interfaces on the placed geometry in site coordinates.
def check_port(unit,part,route):
    ob=next(o for o in units[unit].objects if (' / '+part) in o.name)
    end=Vector(routes[unit+' '+route][1][0])
    rim=[ob.matrix_world@v.co for v in ob.data.vertices]
    rim=[v for v in rim if abs(v.x-end.x)<.0001]
    assert len(rim)>=16,(unit,part)
    center=Vector([(min(v[i] for v in rim)+max(v[i] for v in rim))/2 for i in range(3)])
    assert (center-end).length<.0001,(unit,part,center,end)
for u,g in units.items():
    for part,route in [('Hot header |','hot tie'),('Cold header |','cold tie'),
                       ('Steam | taper','steam'),('Feed | taper','water')]:
        check_port(u,part,route)
    assert sum('removable cover' in o.name for o in g.objects)==8
    assert sum('top entry sheet' in o.name for o in g.objects)==4
    assert sum('top elbow' in o.name for o in g.objects)==4
    assert sum(' drop ' in o.name for o in g.objects)==16
    assert abs(max(bounds(o)[2][1] for o in g.objects)-crown)<.001
    for o in g.objects:
        if 'top entry sheet' in o.name:
            box=bounds(o)
            assert abs(box[0][0]-secondary_end)<.0001 and abs(box[2][1]-sheet)<.0001
        if 'top elbow' in o.name:
            assert abs(bounds(o)[2][0]-sheet)<.0001
    assert len(g.objects)==len(units['A1'].objects)
high_duct=max(bounds(o)[2][1] for o in trunks.objects)
hoist=min(bounds(o)[2][0] for o in bridge.objects if o.name.startswith('Hoist'))
assert hoist-high_duct>=5
flue=max(bounds(o)[2][1] for o in stack[1].objects)
assert abs(flue-grade-45)<.001
floor_gap=min(bounds(o)[2][0] for o,_ in routes.values())-deck
assert floor_gap>.15
# Check additions against structures and each other. Tee connections and
# coincident end faces of jackets, stubs and fittings are intentional.
obstacles=[support,base,bridge,shell,fans,inlet,dampers,trunks,hoods,*stack,hallShell]
fixed=[o for g in obstacles for o in g.all_objects if o.type=='MESH']
obs={o:bounds(o) for o in fixed+[o for o,_ in routes.values()]}
cache={}
def mesh_tree(o):
    if o not in cache:
        cache[o]=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return cache[o]
def hits(o,q):
    return overlap(obs[o],obs[q]) and mesh_tree(o).overlap(mesh_tree(q))
def circuit(name):
    if 'water' in name.lower():return 'water'
    if 'steam' in name.lower():return 'steam'
    return name[0]+(' hot' if 'hot' in name else ' cold')
def intentional(a,b):
    if circuit(a)!=circuit(b):return False
    if circuit(a) in ('steam','water'):return 'cross header' in (a+b)
    return not ('tie' in a and 'tie' in b)
clashes=[]
for i,(name,(o,_)) in enumerate(routes.items()):
    for q in fixed:
        if hits(o,q):clashes.append([name,q.name])
    for other,(q,_) in list(routes.items())[:i]:
        if not intentional(name,other) and hits(o,q):clashes.append([name,other])
assert not clashes,clashes
checks=dict(units='m',axes=centers,parts_per_unit=len(units['A1'].objects),
            port_centers_checked=24,lines_checked=len(routes),route_conflicts=clashes,
            hall_connections=[list(S),list(F)],gallery_width=2*half,main_roof_length=ex-wall,
            roof_above_grade=roof-grade,crane_raise=craneRise,deck_above_grade=deck-grade,
            secondary_length=r["secondary_length_mm"]/1000,top_ports=4*len(units),
            tube_sheet_above_deck=sheet-deck,crown_above_deck=crown-deck,
            hoist_to_duct=round(hoist-high_duct,4),flue_above_grade=round(flue-grade,3),
            min_pipe_to_deck=round(floor_gap,4),header_jacket_gap=r['stepped_jacket_gap_mm']/1000,
            views=[key for _,key in shots])
(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
print('Gallery check',checks,flush=True)
for sc,key in shots:
    win.scene=sc
    sc.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    sc.render.filepath='//'+key+'.png'
win.scene=shots[0][0]
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.overlay.show_overlays=False;sp.clip_end=600
        sp.use_local_camera=False;sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
        sp.region_3d.view_location=(-33,0,0);sp.region_3d.view_distance=47
        sp.region_3d.view_rotation=win.scene.camera.rotation_euler.to_quaternion()
        sp.region_3d.view_camera_zoom=0;sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/'WISTR-gallery-detail.blend'),compress=True)

# Self-contained local review with full-resolution stills.
labels=['Reactor end','Plan','Turbine end','Lower connections','Salt circuits',
        'Crane','Section','Air system','Plant cutaway','Buildings']
captions=[
    'The three pumps serve pairs A, B and C. Orange shows hot salt and blue shows the return.',
    'The six axes run from +13.75 m to −13.75 m. The turbine hall is to the left.',
    'Steam rises to the purple header. Feedwater enters from the lower blue header.',
    'The B1 and B2 branches enter the extended sheets from above. The gallery pipes are hidden up to the jacket rings.',
    'Each pair shares a hot header and a cold header. The reactor vessel is hidden.',
    'The raised bridge spans all six generators. The roof and exterior walls are hidden.',
    'The hoist body clears the highest point on the exhaust ducts by %.2f m.'%(hoist-high_duct),
    'Three fans supply the common plenum. Each generator pair discharges to its own flue.',
    'The reactor and three circulation pumps remain in place. The turbine hall moved 13 m west.',
    'The gallery roof is %.2f m above grade. The control annex is south of the fans.'%(roof-grade)]
assert len(labels)==len(shots)==len(captions)
parts=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Six steam generators</title>
<style>
body{margin:0 auto;padding:1rem 2vw;max-width:1450px;background:#f5f8fa;color:#162f42;font:16px/1.45 system-ui}
h1{font-size:clamp(20px,2vw,30px);margin:0} header,nav{display:flex;flex-wrap:wrap;align-items:center;gap:.4em}
header{justify-content:space-between}a{color:#146574}nav{margin:.8em 0}nav a{padding:.4em .7em;text-decoration:none;border-radius:.35em;background:#e0eaf0;font-size:14px}
nav a[aria-current],nav a:hover{background:#185568;color:white}figure{margin:0;text-align:center}
img{display:block;object-fit:contain;width:100%;height:calc(100vh - 230px);min-height:310px}figcaption{padding:.6em 0}
p{margin:.45em 0}
</style><header><h1>WISTR &nbsp; / &nbsp; Six steam generators</h1><div><a href="WISTR-gallery-detail.blend">Blender model</a> &nbsp; <a href="checks.json">Geometry checks</a></div></header>
<p>5.50 m centers &nbsp; · &nbsp; 0.65 m tube sheet height above deck &nbsp; · &nbsp; 39 m gallery width</p><nav>''']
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
