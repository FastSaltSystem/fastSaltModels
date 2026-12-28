"""West gallery routing studies. Select --well, --compact, --services or --annex after Blender’s -- separator."""
from pathlib import Path
import bpy, math, json, sys
from math import sin,cos,pi
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
root=Path(__file__).resolve().parents[1]
src=root/'outputs/sg-gallery/WISTR-gallery.blend'
compact='--' in sys.argv and '--compact' in sys.argv[sys.argv.index('--')+1:]
lift=1.0 if '--' in sys.argv and '--lift' in sys.argv[sys.argv.index('--')+1:] else 0.0
annex='--' in sys.argv and '--annex' in sys.argv[sys.argv.index('--')+1:]
dx=dz=0.
if annex:
    sys.path.insert(0,str(root/'scripts'))
    import gallery_annex as ga
    dx,dz,lift=ga.EXTEND,ga.PUMP_RISE,ga.DECK
services=bool(lift) or ('--' in sys.argv and '--services' in sys.argv[sys.argv.index('--')+1:])
well=services or ('--' in sys.argv and '--well' in sys.argv[sys.argv.index('--')+1:])
if compact and well or (services and '--well' in sys.argv):raise ValueError('Choose only one layout')
out=root/('outputs/sg-gallery-services' if services else 'outputs/sg-gallery-well' if well else 'outputs/sg-gallery-compact' if compact else 'outputs/sg-gallery-routes')
if lift:out=root/'outputs/sg-gallery-lift-services'
if annex:out=root/'outputs/sg-gallery-annex-services'
out.mkdir(exist_ok=True)
if Path(bpy.data.filepath)!=src:
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
win=bpy.context.window
sc=bpy.data.scenes['01   Gallery  |  Cutaway']
win.scene=sc
floor=-9.1
if annex:ga.adapt_site(sc)
elif lift:
    # The bundle casework, crown curves and text all use the same unit ID.
    for letter in 'ABC':
        pair=next(c for c in sc.collection.children if c.name.startswith('Pair '+letter+' |'))
        for o in pair.objects:
            if o.name[:2] in (letter+'1',letter+'2'):
                o.location.z+=lift
    bpy.context.view_layer.update()
def get(prefix):return next(o for o in sc.objects if o.name.startswith(prefix))
def group(n):
    c=bpy.data.collections.new(n)
    sc.collection.children.link(c)
    return c
def old(n):
    return (n.startswith(('Fresh air |','site.fresh_air_intake_','connections.air.outside_air_intake_','connections.air.reactor.fresh.','Former air route','Former west wall')) or 'paired return indication' in n or 'common return' in n)
for o in list(bpy.data.objects):
    if old(o.name):bpy.data.objects.remove(o,do_unlink=True)
cut=next(c for c in sc.collection.children if c.name.startswith('Reactor | sectioned'))
cut.name='Reactor | cut wall'
react=next(c for c in sc.collection.children if c.name.startswith('Current vessel'))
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
def box(c,n,xyz,sz,m,bev=0):
    pts=[(i*sz[0]/2,j*sz[1]/2,k*sz[2]/2) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    ob=geom(c,n,pts,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
    ob.location=xyz
    if bev:
        mod=ob.modifiers.new('Soft edges','BEVEL')
        mod.width,mod.segments=bev,3
    return ob
def bounds(ob):
    a=np.array([ob.matrix_world@Vector(p) for p in ob.bound_box])
    return a.min(0),a.max(0)

hot=mat('Hot coolant jacket','e75929')
cold=mat('Cold coolant jacket','1575c6')
fresh=mat('Outside air','22bbae')
metal=mat('Couplings','b8ccd2')
steel=mat('Support trim','334d60')
pale=mat('Intake louvres','c7e0e1')
air=group('Air | south intake and northwest stack')
routes={};ctrl={};parts={}
def radial(deg,r,z):
    a=math.radians(deg)
    return (r*cos(a),r*sin(a),z)
def smooth(pts,r):
    pts=[Vector(p) for p in pts]
    path=[pts[0]]
    for idx,(a,b,c) in enumerate(zip(pts,pts[1:],pts[2:])):
        u=(b-a).normalized();v=(c-b).normalized()
        angle=u.angle(v)
        if angle<.001:continue
        t=min(r*math.tan(angle/2),(.93 if idx==0 else .485)*(a-b).length,(.93 if idx==len(pts)-3 else .485)*(b-c).length)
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
def run(c,n,pts,r,m,bend=1.7,tags=()):
    path=smooth(pts,bend)
    # Taper the jacket into the end connection and pump throat.
    if n.endswith(' hot') or n.endswith('suction'):
        path=[path[0]]+[a.lerp(b,j/N) for a,b in zip(path,path[1:]) for N in [max(1,math.ceil((b-a).length/.4))] for j in range(1,N+1)]
        radius=lambda i,p:.485+(r-.485)*min(1,max(0,(p.z+5.1-lift)/(1.62-lift)))
    else:radius=r
    if annex and n.endswith(' hot'):
        # Taper along the last run, independent of the much smaller drop.
        radius=lambda i,p:.485+(r-.485)*min(1.,max(0.,(p.x+19.30)/3.30))
    if n.endswith('suction'):
        radius=lambda i,p:.45+.33*min(1,max(0,(p.x+20.20)/.95))
    o=sweep(c,n,path,radius,m)
    if callable(radius):o['tapered']=True
    routes[n]=o
    o['outside_envelope_m']=2*r
    o['layout_only']=True
    ctrl[n]=dict(points=[list(p) for p in pts],od=2*r,end_od=[2*radius(i,path[i]) for i in (0,-1)] if callable(radius) else [2*r,2*r],length=sum((b-a).length for a,b in zip(path,path[1:])),interfaces=list(tags))
    return o
def band(c,pt,d,r,w=.115,m=metal):
    vec=Vector(d).normalized()*w/2
    return sweep(c,'Jacket band',[Vector(pt)-vec,Vector(pt)+vec],r,m,40)
# Reuse the installed stub and stack connection. Break the wall only in this file.
u=Vector(radial(255,1,0));z0=Vector((0,0,-7.6))
def point(r):return u*r+z0
run(air,'Direct inlet',[point(7.3536),point(23.0)],1.,fresh,tags=['connections.air.reactor.fresh_disconnect','Outside intake | weather hood'])
for t in [8.05,13,17.5,20.1,21.24,22.72]:band(air,point(t),u,1.045)
def louvre(name,t,z,sz,m):
    ob=box(air,name,point(t)+Vector((0,0,z)),sz,m,.028)
    ob.rotation_euler.z=math.radians(255)
louvre('Outside intake | weather hood',23.23,0,(.54,2.54,2.5),fresh)
louvre('Intake face',23.52,0,(.08,2.30,2.24),steel)
for i in range(-4,5):louvre('Intake blade',23.62,i*.24,(.18,2.23,.068),pale)
for ob in list(react.objects):
    if ob.name.startswith('connections.air.reactor.hot'):
        react.objects.unlink(ob);air.objects.link(ob)
if services:
    # Keep the vessel stub and stack. Rise before crossing the north mains.
    exmat=get('connections.air.reactor.hot.cladding').active_material
    for ob in list(air.objects):
        if ob.name.startswith('connections.air.reactor.hot.'):
            bpy.data.objects.remove(ob,do_unlink=True)
    exZ=1.35
    exPath=[radial(135,7.31,-2.77),radial(135,8.30,-2.77),(-9.55,5.37,-2.77),(-9.55,5.37,exZ),(-12.90,12.90,exZ),radial(135,27,exZ)]
    run(air,'Raised exhaust',exPath,1.101,exmat,1.37,['connections.air.reactor.hot_disconnect','building.stack_1.'])
    # Mirror the three flights toward the south at the new landing, away from the laydown deck.
    stair=group('Access | southeast stair and bridge')
    entry=315
    delta=Matrix.Rotation(math.radians(entry-195),4,'Z')
    mirror=Matrix.Rotation(math.radians(2*entry),4,'Z')@Matrix.Diagonal((1,-1,1,1))
    cat='equipment.reactor_catwalk.'
    railmat=get(cat+'outer_rail_0_').active_material
    toemat=get(cat+'outer_toeplate_').active_material
    for ob in list(react.objects):
        if ob.name.startswith(('equipment.catwalk_stair.',cat+'stair_entry_jamb_')):
            ob.matrix_world=mirror@delta@ob.matrix_world
            react.objects.unlink(ob)
            stair.objects.link(ob)
        elif ob.name.startswith((cat+'outer_rail_',cat+'outer_toeplate_')):
            bpy.data.objects.remove(ob,do_unlink=True)
        elif ob.name.startswith(cat+'outer_post_'+str(entry//15)+'.'):
            ob.matrix_world=delta.inverted()@ob.matrix_world
            ob.name=cat+'outer_post_13'
    half=math.degrees(math.asin(.65/7.35))
    for start,end in [(15+half,entry-half),(entry+half,375-half)]:
        arc=np.linspace(start,end,math.ceil(end-start)+1)
        for z in [-.05,.50]:
            sweep(react,cat+'outer_rail',[Vector(radial(a,7.35,z)) for a in arc],.025,railmat,12)
        verts=[radial(a,r,z) for a in arc for r,z in [(7.345,-.6),(7.355,-.6),(7.355,-.5),(7.345,-.5)]]
        faces=[(4*i+j,4*i+4+j,4*i+4+(j+1)%4,4*i+(j+1)%4) for i in range(len(arc)-1) for j in range(4)]
        geom(react,cat+'outer_toeplate',verts,faces+[(0,1,2,3),tuple(range(len(verts)-1,len(verts)-5,-1))],toemat)
# Sleeve both the exterior wall and the low cut at the duct crossings.
tools=[]
for angle,z,r in [(255,-7.60,1.08),(135,exZ if services else -2.77,1.19)]:
    pts=[Vector(radial(angle,v,z)) for v in (19,22)]
    tool=sweep(air,'Wall opening tool',pts,r,steel,64)
    tools.append(tool)
    for o in list(bpy.data.objects):
        if (o.name.startswith(('Concrete section','Cut edge','Lower drum','Drum joint')) and o.type=='MESH'):
            lo,hi=bounds(o)
            if np.any(lo>np.array(pts).max(0)+r) or np.any(hi<np.array(pts).min(0)-r):continue
            mod=o.modifiers.new('Air opening','BOOLEAN');mod.operation='DIFFERENCE';mod.object=tool
            mod.solver='EXACT'
    tool.hide_render=True;tool.hide_viewport=True;tool.display_type='WIRE'
# Global Z elevations. Keep the flange and volute centres tied to the installed meshes.
H=1.1375;C=1.0875
XP=-18.25;XF=-20.7192
def port(q):
    v=np.asarray([q.matrix_world@v.co for v in q.data.vertices])
    return Vector(v.mean(0))
angles={'A':(152,135),'B':(195,165),'C':(225,208)}
moved=[]
if compact:
    for i,k in enumerate('ABC',1):
        for tag,angle,old_angle in zip(('hot_outlet_','cold_inlet_'),angles[k],((75,45),(195,165),(315,285))[i-1]):
            for suffix in ('.pipe','.end_flange'):
                ob=get('reactor.'+tag+str(i)+suffix)
                delta=math.radians(angle-old_angle)
                if abs(delta)<.0001:continue
                ob.matrix_world=Matrix.Rotation(delta,4,'Z')@ob.matrix_world
                moved.append(ob)
    bpy.context.view_layer.update()
def paths(key,h,c,Y):
    q=-4.59
    if well and key in ('A','C'):
        # The two nozzle directions in each pair differ by 30 degrees.
        def turn(p,azimuth,length):
            return tuple(Vector(p)+Vector(radial(azimuth,length,0)))
        def elbows(p,sign,r,lead):
            angle=math.degrees(math.atan2(p[1],p[0]))
            first=radial(angle,r,p[2])
            second=turn(first,angle+sign*90,lead)
            return [p,first,second],angle+sign*120
        if key=='A':
            hp,ha=elbows(h,1,8.30,3.45)
            cp,ca=elbows(c,1,8.27,5.85)
            return (hp+[turn(hp[-1],ha,2.4),(-6.7,8.1,-2.20),(-16.5,8.99,-2.20),(-16.5,8.99,-5.47),(-19.53,8.99,-5.47)],
                    cp+[turn(cp[-1],ca,3),(-13.3,Y,q),(-16.85,Y,q)],1)
        hp,ha=elbows(h,-1,8.30,5.55)
        cp,ca=elbows(c,-1,8.25,3.5)
        return (hp+[turn(hp[-1],ha,2.85),(-16.5,-8.94,-2.82),(-16.5,-8.94,-5.47),(-19.53,-8.94,-5.47)],
                cp+[turn(cp[-1],ca,10.7),(-13.5,Y,q),(-16.85,Y,q)],-1)
    if compact and key in ('A','C'):
        s=1 if key=='A' else -1
        ah,ac=angles[key]
        z=-5.9 if s>0 else q
        return ([h,radial(ah,9.25,-2.82),(-12.5,s*8.94,-2.82),(-16.45,s*8.94,-2.82),(-16.45,s*8.94,-5.47),(-19.53,s*8.94,-5.47)],
                [c,radial(ac,9,z),(-11.6,Y,z),(-14.4,Y,q),(-16.85,Y,q)],s)
    if key=='A':
        return ([h,radial(75,10,-2.82),radial(75,10,1.55),(-5,12.5,1.55),(-12.7,12.5,1.55),(-17.24,8.99,1.55),(-17.24,8.99,-5.47),(-19.53,8.99,-5.47)],
                [c,radial(45,10,q),(4.5,12.5,q),(-5.5,12.5,q),(-11,8.6,-5.9),(-13.7,Y,q),(-16.85,Y,q)],1)
    if key=='B':
        return ([h,radial(195,9,-2.82),(-14,-1.85,-2.82),(-16.45,-3.1851,-2.82),(-16.45,-3.1851,-5.47),(-19.53,-3.1851,-5.47)],
                [c,radial(165,9,q),(-12,1.7,q),(-14.4,0,q),(-16.85,0,q)],-1)
    return ([h,radial(315,10,-2.82),(4,-12.8,-2.82),(-5,-14,1.4),(-11.8,-12.7,1.4),(-15.35,-9.65,1.4),(-17.7,-8.94,1.4),(-17.7,-8.94,-5.47),(-19.53,-8.94,-5.47)],
            [c,radial(285,10,q),(-2,-12.5,q),(-12.6,-12.5,q),(-14.99,-10.2,q),(-14.99,Y,q),(-16.85,Y,q)],-1)
for i,key in enumerate('ABC',1):
    sg=group('Loop '+key+' | insulated coolant')
    parts[key]=sg
    Y=(2-i)*6.3702
    hc=get('reactor.hot_outlet_'+str(i)+'.end_flange')
    cc=get('reactor.cold_inlet_'+str(i)+'.end_flange')
    pump=get('P-'+key+' | volute_envelope')
    assert (port(pump)-Vector((XP,Y,-4.59+dz))).length<.01
    def flange(o):
        v=port(o);v.xy=v.xy.normalized()*6.24
        return tuple(v)
    a,b=flange(hc),flange(cc)
    hotpath,coldpath,side=paths(key,a,b,Y)
    if annex:
        # Connect the new high header with a shallow slope, avoiding a short dogleg.
        hp=hotpath[-1]
        approach=hp[1] if key=='B' else side*9.08
        if key!='B':
            hotpath[-3]=(-15.9,approach,hotpath[-3][2])
        hotpath=hotpath[:-2]+[(hp[0],approach,hp[2]+lift)]
        coldpath[-1:]=[(-15.88,Y,-4.59+dz),(-16.85,Y,-4.59+dz)]
    elif lift:
        # Shorten the final drop. The vessel ports and pumps stay fixed.
        hotpath[-2:]=[(x,y,z+lift) for x,y,z in hotpath[-2:]]
    run(sg,key+' hot',hotpath,H,hot,1.85,[hc.name,'reactor.hot_outlet_'+str(i)+'.pipe'])
    run(sg,key+' cold',coldpath,C,cold,1.75,[cc.name,pump.name,key+' | discharge neck','reactor.cold_inlet_'+str(i)+'.pipe'])
    sweep(sg,key+' | discharge neck',[Vector(coldpath[-1]),Vector((XP+.95,Y,-4.59+dz))],.795,cold)
    for path,rad in [(hotpath,H),(coldpath,C)]:
        band(sg,Vector(path[0]).lerp(Vector(path[1]),.055 if well and key!='B' else .26),Vector(path[1])-Vector(path[0]),rad+.03)
    # Short end headers are graphic interface reservations, not sized manifolds.
    yh=hotpath[-1][1]
    Zh=-5.47+lift;Zc=-7.75+lift
    for k,sgz,clr,rad in [('hot',Zh,hot,.485),('cold',Zc,cold,.45)]:
        x=-20.20
        off=1.34255
        if k=='hot':
            points=[(hotpath[-1][0]+.05,yh,sgz),(x,yh,sgz),(x,Y-side*off,sgz)]
        else:
            points=[(x,Y+off,sgz),(x,Y-off,sgz)]
        run(sg,key+' '+k+' header',points,rad,clr,.55)
        for endpoint in ([points[-1]] if k=='hot' else points):
            # Rounded elbow/tee ends at the bundle faces.
            pos=Vector(endpoint)
            axis=Vector((0,1,0))
            sphere=[pos+axis*rad*sin(a) for a in np.linspace(-1.569,1.569,27)]
            sweep(sg,key+' '+k+' end',sphere,lambda j,p:rad*cos(-1.569+3.138*j/26),clr)
        for sign,sub in [(1,'1'),(-1,'2')]:
            yy=Y+sign*off
            run(sg,key+sub+' '+k+' branch',[(x,yy,sgz),(XF,yy,sgz)],rad,clr,tags=[key+sub+' | Heated zone',key+sub+' | Lower runs',key+sub+' | Face rib',key+sub+' | Edge trim'])
    run(sg,key+' suction',[(-20.20,Y,Zc),(XP,Y,Zc),(XP,Y,-5.49+dz)],.78,cold,1.32,[pump.name])
if services:
    secondary=group('Gallery | steam and feedwater')
    steamPort=get('turbine.piping.Main steam to HP')
    feedPort=get('turbine.piping.HP4 feedwater to SG interface')
    steamMat=steamPort.active_material
    waterMat=feedPort.active_material
    def terminal(o,idx):
        return tuple(o.matrix_world@o.data.splines[0].points[idx].co.xyz)
    S=terminal(steamPort,0)
    F=terminal(feedPort,-1)
    assert abs(S[1]-F[1])<.01
    ys=S[1]
    # Both circuits use the existing east wall opening in the turbine hall.
    xs=-35.015-dx
    xw=-35.10-dx
    zs=2.65
    zw=-8.18+lift
    ends=7.71275
    run(secondary,'Steam header',[(xs,-ends,zs),(xs,ends,zs)],steamPort.data.bevel_depth,steamMat)
    run(secondary,'Feedwater header',[(xw,-ends,zw),(xw,ends,zw)],feedPort.data.bevel_depth,waterMat)
    run(secondary,'Steam main',[(xs,-3.31,zs),(xs,-3.31,S[2]),(-37.38-dx,ys,S[2]),S],steamPort.data.bevel_depth,steamMat,1.48,[steamPort.name])
    run(secondary,'Feedwater main',[F,(-36.98-dx,ys,F[2]),(-36.98-dx,-3.46,zw),(xw,-3.46,zw)],feedPort.data.bevel_depth,waterMat,1.05,[feedPort.name])
    for i,k in enumerate('ABC'):
        for sign,num in [(1,'1'),(-1,'2')]:
            unit=k+num
            yy=(1-i)*6.3702+sign*1.34255
            interfaces=[unit+' | '+suffix for suffix in ['Heated zone','Face rib','Edge trim','Lower runs']]
            run(secondary,'Steam '+unit,[(-34.2-dx,yy,-6.60+lift),(xs,yy,-6.60+lift),(xs,yy,zs)],.6775,steamMat,.78,interfaces)
            run(secondary,'Feedwater '+unit,[(xw,yy,zw),(-34.2-dx,yy,zw)],.4375,waterMat,tags=interfaces)

    # Reproduce the full shell's 4 m wide doorway in the low cutaway.
    hall=next(c for c in sc.collection.children if c.name.startswith('Turbine hall'))
    for ob in list(hall.objects):
        if not ob.name.startswith(('Turbine hall | section','Section cap')):continue
        lo,hi=bounds(ob)
        if lo[0]<-36.5-dx or hi[1]-lo[1]<10:continue
        for a,b in [(lo[1],-6.2),(-2.2,hi[1])]:
            box(hall,'Turbine wall | sleeve reveal',((lo[0]+hi[0])/2,(a+b)/2,(lo[2]+hi[2])/2),(hi[0]-lo[0],b-a,hi[2]-lo[2]),ob.active_material)
        bpy.data.objects.remove(ob,do_unlink=True)

    # Outline the low end connections on the turbine-facing end of each envelope.
    for n,ob in list(routes.items()):
        if n.split()[0] not in ('Steam','Feedwater') or not n[-1].isdigit():continue
        p=Vector(ctrl[n]['points'][0 if n.startswith('Steam') else -1])
        r=ctrl[n]['od']/2
        band(secondary,p-Vector((.028,0,0)),(1,0,0),r+.038,.055)
    for name,rad in [('Steam header',.9075),('Feedwater header',.62)]:
        for pt in ctrl[name]['points']:
            band(secondary,pt,(0,1,0),rad+.035,.125)
        for y in [-6.38,0,6.38]:
            x,_,z=ctrl[name]['points'][0]
            band(secondary,(x,y,z),(0,1,0),rad+.025,.085)
    a,b=map(Vector,exPath[3:5])
    direction=(b-a).normalized()
    for distance in (1.92,5.86):
        band(air,a+direction*distance,direction,1.135)
    for distance in (21.24,24.35):
        band(air,radial(135,distance,exZ),radial(135,1,0),1.135)
win.scene=sc
bpy.context.view_layer.update()
def tree(o):
    m=o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons])
objs=[o for o in sc.objects if o.type=='MESH' and o not in tools and o not in routes.values() and o.name.split('.')[0]!='Jacket band' and not o.name.split('.')[0].endswith((' hot end',' cold end'))]
cache={};hits=[];edges=[];allowed=[]
extras=[o for o in bpy.data.objects if o.name.startswith(('Gallery column','Gallery wall','Lower drum','Drum joint'))]
if services:
    extras.extend(o for o in bpy.data.objects if o.name.startswith(('site.turbine.east.','Gallery roof','Travel bridge','Hoist','Trolley')) and o.name not in sc.objects)
for o in extras:sc.collection.objects.link(o)
bpy.context.view_layer.update()
objs.extend(extras)
deps=bpy.context.evaluated_depsgraph_get()
refs=[(o.evaluated_get(deps) if o.modifiers and o.name in sc.objects else o,*bounds(o)) for o in objs]
def contact(a,b):
    for o in [a,b]:
        if o not in cache:cache[o]=tree(o)
    return bool(cache[a].overlap(cache[b]))
for n,o in routes.items():
    lo,hi=bounds(o)
    for other,a,b in refs:
        if (a>hi).any() or (b<lo).any():continue
        if contact(o,other):
            if any(other.name.startswith(q) for q in ctrl[n]['interfaces']):allowed.append((n,other.name))
            else:hits.append((n,other.name))
    for m,p in routes.items():
        if m<n and contact(o,p):edges.append((m,n))
if services:
    stairhits=set()
    stair_boxes=[(o,*bounds(o)) for o in stair.objects]
    stair_min=np.min([a for _,a,b in stair_boxes],axis=0)
    stair_max=np.max([b for _,a,b in stair_boxes],axis=0)
    nearby=[(o,a,b) for o,a,b in refs if not ((a>stair_max).any() or (b<stair_min).any()) and o.name not in stair.objects]
    for o,lo,hi in stair_boxes:
        for other,a,b in nearby:
            if other.name.startswith(('Floor','equipment.reactor_catwalk.expanded_panel','equipment.reactor_catwalk.ring_beam','equipment.reactor_catwalk.outer_rail','equipment.reactor_catwalk.outer_toeplate')):continue
            if (a>hi).any() or (b<lo).any():continue
            if contact(o,other):stairhits.add((o.name,other.name))
    print('Stair',len(stairhits),sorted(stairhits)[:8])
    for o in sc.objects:
        if not o.name.startswith('turbine.piping.') or o.type!='CURVE':continue
        ev=o.evaluated_get(deps)
        v=ev.to_mesh()
        a,b=bounds(o)
        t=BVHTree.FromPolygons([ev.matrix_world@p.co for p in v.vertices],[f.vertices[:] for f in v.polygons])
        for n,r in routes.items():
            lo,hi=bounds(r)
            if (a>hi).any() or (b<lo).any():continue
            if t.overlap(tree(r)):
                (allowed if o.name in ctrl[n]['interfaces'] else hits).append((n,o.name))
        ev.to_mesh_clear()

    # Check a 1.2 m wide by 2 m high path directly inboard of the bridge.
    access=box(stair,'Temporary access check',radial(entry,6.48,.42),(2.12,1.20,2.0),steel)
    access.rotation_euler.z=math.radians(entry)
    bpy.context.view_layer.update()
    lo,hi=bounds(access)
    for ob,a,b in refs:
        if (a>hi).any() or (b<lo).any() or ob.name in stair.objects:continue
        if contact(access,ob) or any(all(abs(x)<=s/2 for x,s in zip(access.matrix_world.inverted()@ob.matrix_world@v.co,(2.12,1.20,2.0))) for v in ob.data.vertices):
            stairhits.add(('Entry clearance',ob.name))
    bpy.data.objects.remove(access,do_unlink=True)
    print('Checked entry',len(stairhits),sorted(stairhits)[:12])
stub_hits=[]
if compact:
    for o in moved:
        lo,hi=bounds(o)
        issues=[]
        for other,a,b in refs:
            if other.name.startswith(o.name.rsplit('.',2)[0]+'.') or (a>hi).any() or (b<lo).any(): continue
            if contact(o,other):issues.append(other.name)
        stub_hits.extend((o.name,v) for v in issues)
        print(o.name,sorted(set('.'.join(v.split('.')[:2]) if v.startswith(('reactor','equipment')) else v.split('.')[0] for v in issues)))
print('CONTACTS',len(hits),sorted(set((n,'.'.join(p.split('.')[:2])) for n,p in hits)))
print('Crossings',[(a,b) for a,b in edges if a[0]!=b[0] or ('hot' in a)!=('hot' in b)])
for o in extras:sc.collection.objects.unlink(o)
print('lengths',[(n,round(ctrl[n]['length'],1)) for n in ctrl if len(n)<=6])

expected=set()
for k in 'ABC':
    for f in ('cold','hot'):
        header=k+' '+f+' header'
        for num in '12':expected.add((header,k+num+' '+f+' branch'))
    expected.update([(k+' hot',k+' hot header'),(k+' cold header',k+' suction')])
lengths={}
for k in 'ABC':
    legs={leg:ctrl[k+' '+leg]['length'] for leg in ('hot','cold')}
    lengths[k]=dict(**legs,total=sum(legs.values()))
report=dict(main_lengths=lengths,relocated_stub_contacts=stub_hits,study_angles_hot_cold_deg=angles if compact else {'A':(75,45),'B':(195,165),'C':(315,285)},units='m',routes=ctrl,remaining_surface_contacts=hits,other_intersections=sorted(set(edges)-expected),
            intended_connections=allowed,missing_overlaps=sorted(expected-set(edges)),
            limits='Surface screen only. Does not check bend feasibility, thermal movement, access or hydraulics.')
if services:
    for fluid in ('Steam','Feedwater'):
        expected.add((fluid+' header',fluid+' main'))
        for unit in ('A1','A2','B1','B2','C1','C2'):
            expected.add((fluid+' '+unit,fluid+' header'))
    report.update(other_intersections=sorted(set(edges)-expected),missing_overlaps=sorted(expected-set(edges)),
                  stair_contacts=sorted(stairhits),entry_angle_deg=entry,steam_to_hp=list(S),feedwater_from_hp4=list(F))
    print('Gallery contacts',hits,report['other_intersections'],report['missing_overlaps'],flush=True)
    for k in ('Steam','Feedwater'):
        assert len([n for n in ctrl if n.startswith(k+' ') and n[-1].isdigit()])==6
        for unit in ('A1','A2','B1','B2','C1','C2'):
            assert any(n==k+' '+unit and obj.startswith(unit+' | ') for n,obj in allowed)
    for n,idx,pt in [('Steam main',-1,S),('Feedwater main',0,F)]:
        assert (Vector(ctrl[n]['points'][idx])-Vector(pt)).length<1e-5
    assert not hits and not stairhits and not report['other_intersections'] and not report['missing_overlaps']
if lift:
    report['generator_lift_m']=lift
    if annex:
        report.update(annex_extension_m=dx,pump_rise_m=dz)
        for k in 'ABC':
            inlet=ctrl[k+' suction']['points'][-1]
            assert abs(bounds(get('P-'+k+' | volute_envelope'))[0][2]-inlet[2])<1e-4
            assert abs(bounds(get('P-'+k+' | support.column'))[1][2]-inlet[2]+.25)<1e-4
            assert abs(bounds(get('P-'+k+' | support.column'))[0][2]-floor)<1e-4
    for unit in ('A1','A2','B1','B2','C1','C2'):
        assert abs(bounds(get(unit+' | Lower runs'))[0][2]-floor-lift)<1e-4
        for f in ('hot','cold'):
            assert abs(ctrl[unit+' '+f+' branch']['points'][-1][0]-XF)<1e-6
(out/'routes.json').write_text(json.dumps(report,indent=2))
def group_named(prefix):
    return next(c for c in bpy.data.collections if c.name.startswith(prefix))
pairs=[group_named('Pair '+k+' |') for k in 'ABC']
slab=group_named('West gallery |')
inside=list(sc.collection.children)
oldscenes=list(bpy.data.scenes)
def view(name,stem,groups,at,vec,scale,w,h):
    sc=bpy.data.scenes.new(name)
    win.scene=sc
    for group in groups:sc.collection.children.link(group)
    cam=bpy.data.objects.new(stem+' camera',bpy.data.cameras.new(stem))
    sc.collection.objects.link(cam)
    eye=Vector(vec).normalized()
    cam.location=Vector(at)+eye*max(95,1.6*scale)
    if vec[:2]!=(0,0):cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=scale;cam.data.clip_end=500
    sc.camera=cam
    sc.unit_settings.system='METRIC'
    sc.render.engine='BLENDER_WORKBENCH'
    sc.view_settings.view_transform='Standard'
    sh=sc.display.shading
    sh.light='STUDIO';sh.color_type='MATERIAL';sh.studio_light='paint.sl'
    sh.show_cavity=True;sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.25;sh.curvature_valley_factor=1.2
    sh.show_specular_highlight=False
    sc.display.render_aa='16'
    sc.world=bpy.data.worlds.new(name+' world')
    sc.world.color=(.91,.94,.97)
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.resolution_percentage=100
    sc.render.filepath='//'+stem+'.png'
    sc.render.image_settings.file_format='PNG'
    sc['scope']='Orange hot to generators, blue via pumps to reactor, turquoise fresh air. Layout envelopes only.'
    return sc

isolated=group('Vessel | no deck for routing review')
for o in react.objects:
    if o.name.startswith(('reactor.','vessel.','equipment.reactor.')):isolated.objects.link(o)
white=mat('Flow arrows','fffef0')
def mark(c,n,a,b,r,t=.5):
    # A thin arrow follows the outer jacket surface, visible in plan.
    axis=(Vector(b)-Vector(a)).normalized()
    y=Vector((0,0,1)).cross(axis).normalized()
    z=axis.cross(y)
    p=Vector(a).lerp(Vector(b),t)
    verts=[]
    for x,v in [(-1,-.16),(-1,.16),(.06,.16),(.06,.52),(1,0),(.06,-.52),(.06,-.16)]:
        verts.append(p+axis*x+y*v+z*math.sqrt((r+.055)**2-v**2))
    geom(c,n,verts,[(6,2,1,0),(6,4,2),(2,4,3),(5,4,6)],white)
for key in 'ABC':
    for leg,idx,t in [('hot',dict(A=3,B=1,C=3)[key],.5),('cold',dict(A=1,B=1,C=2)[key],dict(A=.51,B=.51,C=.22)[key])]:
        if well and key!='B':
            idx=(4 if key=='A' else 3) if leg=='hot' else (3 if key=='A' else 2)
            t=.58 if leg=='hot' else .33
        if compact and key!='B':
            idx=2 if leg=='hot' else 1
            t=.50
        a,b=ctrl[key+' '+leg]['points'][idx:idx+2]
        if leg=='cold':a,b=b,a
        mark(parts[key],key+' | '+leg+' flow',a,b,H if leg=='hot' else C,t)
mark(air,'Outside to well',point(19.7),point(17.65),1)
if services:
    mark(air,'Well to stack',exPath[3],exPath[4],1.101,.62)
else:mark(air,'Well to stack',radial(135,10,-2.77),radial(135,19,-2.77),1.101,.35)
scenes=[
 view('01   Coolant  |  Cutaway','gallery',inside,(-9,-1,-3),(.24,-1,1.95),63,1800,1450),
 view('02   Coolant  |  Plan','plan',inside,(-8,-1,-3),(0,0,1),61,1800,1450),
 view('03   Coolant  |  Three pairs','loops',pairs+list(parts.values())+[isolated],(-14 if compact else -12-dx/2,0,-3),(.31,-1,1.72) if well else (.36,-1,1.5),48 if compact else 51+dx,1800,1250 if compact else 1400),
 view('04   Coolant  |  Pump connections','pumps',[pairs[1],parts['B']],(-19.8,0,-4.3+dz),(.55,1,.18),15.5,1580,1200),
 view('05   Air  |  Intake and stack','air',[air,cut,react,group_named('North services')],(-1,-1,-4),(.75,-1,1.5),59,1550,1460)]
for i,k in enumerate('ABC'):
    scenes.append(view('0'+str(i+6)+'   Coolant  |  Circuit '+k,'loop-'+k,[pairs[i],parts[k],isolated],(-14 if compact else -12-dx/2,(1-i)*5,-3),(.18,-1,1.13),50,1600,980))
if compact:
    # Draw separate inspection views without touching any retained equipment.
    issues=group('Review | affected parts only')
    magenta=mat('Review | retained conflicts','bf337b')
    neutral=mat('Review | context','c6cfd3')
    equipment={n for _,n in hits+stub_hits}
    for o in list(sc.objects):
        if o.type!='MESH' or o in tools:continue
        n=o.name
        if n.startswith('P-'):
            issues.objects.link(o)
            continue
        if n.startswith(('reactor.cold_inlet_','reactor.hot_outlet_')):
            ob=o.copy()
            issues.objects.link(ob)
            if '.pipe' in n:
                for slot in ob.material_slots:
                    slot.link='OBJECT'
                    slot.material=hot if 'hot_outlet' in n else cold
            continue
        if n.startswith(('reactor.baffle','reactor.well','reactor.vessel.fins','reactor.vessel.top_flange')):continue
        if n not in equipment and not n.startswith(('reactor.vessel.wall','TK-FM-02.outer','TK-FM-03.outer','TK-FM-04.outer','equipment.catwalk_stair.','connections.air.reactor.hot.cladding')):continue
        ob=o.copy()
        issues.objects.link(ob)
        for slot in ob.material_slots:
            slot.link='OBJECT'
            slot.material=magenta if n in equipment and not n.startswith('reactor.vessel.') else neutral
    scenes.append(view('12   Review  |  Access and exhaust','conflicts',[issues,*parts.values()],(-9,0,-4),(0,0,1),29,1640,1450))
    stubs=group('Review | tank interference')
    for o in issues.objects:
        if o.name.startswith(('reactor.cold_inlet_','reactor.hot_outlet_','reactor.vessel.wall')) or (o.name.startswith(('TK-FM-0','F-FM-','G-FM-')) and '.outer.' in o.name):
            stubs.objects.link(o)
    scenes.append(view('13   Review  |  Vessel and tanks','tanks',[stubs],(-2,0,-5),(-1,-.23,.49),16.2,1570,1090))
    for s in scenes:s['scope']='Gallery-facing concept with known conflicts. See views 12 and 13 and routes.json.'
if services:
    # Retain the full hall in the site scene and isolate the two system interfaces.
    tie=group('Turbine | HP steam and HP4 feedwater')
    for ob in hall.objects:
        if ob.name.startswith(('turbine.equipment.HP turbine.','turbine.equipment.HP4.')) or ob in (steamPort,feedPort):
            tie.objects.link(ob)
    viewset=pairs+list(parts.values())+[isolated,air,stair,secondary]
    scenes.append(view('12   Access  |  Southeast stair','stair',[react,stair,air,parts['C']],(7,-8,-4),(.78,-1,.63),25,1680,1230))
    scenes.append(view('13   Air  |  North crossing','crossing',[react,air,parts['A'],pairs[0],group_named('North services')],(-9,8,-1),(-.85,-1,.6),29,1660,1130))
    scenes.append(view('14   Gallery  |  Steam and feedwater','headers',pairs+[secondary],(-33-dx,-.3,-2.2),(-1,-.42,.31),26.5,1750,1330))
    scenes.append(view('15   Gallery  |  Turbine connections','ties',pairs+[secondary,tie],(-36-dx,-3,-1),(-.65,-1,.94),38,1750,1340))
    scenes.append(view('16   Gallery  |  Plan','routing',viewset,(-13-dx/2,0,-3),(0,0,1),55+dx,1800,1350))
    for s in scenes:s['scope']='Layout study. Six lower-end connections per fluid. Jacket envelopes only. No supports or pressure sizing.'
    scenes[0].name='01   Gallery  |  Connected plant'
    scenes[0].camera.data.ortho_scale=69
    scenes[0].camera.location.x-=4
elif well:
    # Review existing obstacles separately from the proposed coolant mains.
    context=group('Well | route review')
    highlight=mat('Review | stair and duct conflicts','c0327a')
    gray=mat('Review | existing access','a9b9bf')
    affected={name for _,name in hits}
    for o in list(sc.objects):
        if o.type!='MESH':continue
        if not o.name.startswith(('equipment.catwalk_stair.','connections.air.reactor.hot.cladding','reactor.air_ducts.hot_stub','reactor.air_ducts.cold_stub')) and o.name not in affected:continue
        copy=o.copy()
        context.objects.link(copy)
        for slot in copy.material_slots:
            slot.link='OBJECT'
            slot.material=highlight if o.name in affected else gray
    review=pairs+list(parts.values())+[isolated]
    scenes.append(view('12   Review  |  Stair and exhaust','conflicts',review+[context],(-7,0,-2),(0,0,1),33,1800,1530))
    scenes.append(view('13   Review  |  Main routes in plan','routing',review,(-13.5,0,-3),(0,0,1),46,1800,1140))
    for s in scenes:s['scope']='Original nozzle locations with 90 and 30 degree turns. Stair and exhaust contacts remain. See scene 12.'
for s in oldscenes:
    if s.name.startswith(('08','06','05')):
        s.name={'08':'09   Site  |  Cutaway','06':'10   Site  |  Exterior','05':'11   Gallery  |  Crane'}[s.name[:2]]
        for g in [air,*parts.values()]+([stair,secondary] if services else []):s.collection.children.link(g)
        s['scope']=scenes[0]['scope']
        s.render.filepath='//'+Path(s.render.filepath).name
        scenes.append(s)
if compact:
    scenes[0],scenes[2]=scenes[2],scenes[0]
    scenes[0].name='01   Gallery-facing  |  Three circuits'
    scenes[2].name='03   Gallery-facing  |  Cutaway'
if well and not services:
    scenes[0],scenes[2]=scenes[2],scenes[0]
    scenes[0].name='01   Well  |  Three circuits'
    scenes[2].name='03   Well  |  Cutaway'
win.scene=scenes[0]
for s in list(bpy.data.scenes):
    if s not in scenes:bpy.data.scenes.remove(s)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.use_local_camera=False
            sp.shading.type='SOLID';sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
            sp.shading.studio_light='paint.sl';sp.shading.show_cavity=True
            sp.overlay.show_overlays=False
            sp.region_3d.view_distance=38
            sp.region_3d.view_location=(-9,-1,-3)
            sp.region_3d.view_rotation=scenes[0].camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=0
            sp.region_3d.view_perspective='CAMERA'
bpy.data.orphans_purge(do_recursive=True)
bpy.context.view_layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/('WISTR-gallery-annex-services.blend' if annex else 'WISTR-gallery-lift-services.blend' if lift else 'WISTR-gallery-services.blend' if services else 'WISTR-gallery-well.blend' if well else 'WISTR-gallery-compact.blend' if compact else 'WISTR-gallery-routes.blend')),compress=True,relative_remap=False)
for sc in scenes:
    if '--quick' in sys.argv and sc not in scenes[:5]:continue
    bpy.ops.render.render(scene=sc.name,write_still=True)

# Standalone visual index in the output folder.
tabs=[('gallery','Building'),('plan','Plan'),('loops','All circuits'),('pumps','Pump end'),('air','Air path'),
      ('loop-A','A · North'),('loop-B','B · Center'),('loop-C','C · South'),('site','Site'),('exterior','Exterior'),('crane','Crane')]
html="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>WISTR · West gallery</title>
<style>
body{margin:2vh auto;width:94%;font:16px system-ui;color:#193147;background:#f4f8fb}
h1{font-size:1.55rem;margin:.5rem 0}nav,header{display:flex;flex-wrap:wrap;align-items:center;gap:.45rem}
header{justify-content:space-between}a{color:#204960;text-decoration:none;padding:.44em .78em}
nav a{border:1px solid #bacbd6;border-radius:.35em;background:white}a[aria-current],nav a:hover{color:white;background:#1a4358}
img{display:block;margin:1vh auto;width:100%;height:70vh;object-fit:contain}
b{margin-right:1.3em}p{text-align:center;margin:.5em 0}
</style><header><h1>WISTR · West gallery</h1><a href="WISTR-gallery-routes.blend">Blender model ↗</a></header>
<nav>"""+''.join(f'<a href="#{key}">{label}</a>' for key,label in tabs)+"""</nav>
<p><b style="color:#bd4413">Hot coolant → generators</b><b style="color:#1163ab">Cold coolant → pump → reactor</b>
<b style="color:#10877d">Outside air → well</b><b style="color:#816859">Exhaust → stack</b></p>
<a id="large" style="display:block;padding:0" href="gallery.png"><img src="gallery.png" alt="Routing cutaway"></a>
<p>Choose a view or use the arrow keys. Select the image for full resolution. Branches and pump connections are illustrative.</p>
<script>
const items=[...document.querySelectorAll('nav a')],photo=document.querySelector('img');
function show(){const tab=items.find(a=>a.hash===location.hash)||items[0];items.forEach(a=>a.toggleAttribute('aria-current',a===tab));
photo.src=tab.hash.slice(1)+'.png';photo.alt=tab.textContent;photo.parentNode.href=photo.src}
onhashchange=show;show();onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){
let i=items.findIndex(a=>a.hasAttribute('aria-current'));items[(i+items.length+(e.key==='ArrowRight'?1:-1))%items.length].click()}}
</script></html>"""
if compact:
    tabs=[('loops','Three circuits'),('gallery','Building'),('plan','Plan'),('conflicts','Access and exhaust'),('tanks','Vessel and tanks')]+tabs[3:]
    html=html.replace('WISTR · West gallery','WISTR · Gallery-facing connections').replace('WISTR-gallery-routes.blend','WISTR-gallery-compact.blend')
    html=html.split('<nav>')[0]+'<nav>'+''.join(f'<a href="#{key}">{label}</a>' for key,label in tabs)+'</nav>'+html.split('</nav>')[1]
    html=html.replace('Choose a view or use the arrow keys. Select the image for full resolution. Branches and pump connections are illustrative.','<b style="color:#aa2369">Magenta highlights affected equipment in the two review views.</b> Original openings remain visible. These routes intersect existing equipment.')
    html=html.replace('</html>', '<p>Main runs only, hot + cold &nbsp; • &nbsp; '+ ' &nbsp; / &nbsp; '.join(f"{k} &nbsp; {values['total']:.1f} m" for k,values in lengths.items())+'</p></html>')
if services:
    tabs=[('gallery','Building'),('routing','Routes'),('headers','SG connections'),('ties','Turbine hall'),('stair','Stair'),('crossing','Exhaust')]+tabs[1:]
    html=html.replace('WISTR · West gallery','WISTR · Connected gallery').replace('WISTR-gallery-routes.blend','WISTR-gallery-services.blend')
    html=html.split('<nav>')[0]+'<nav>'+''.join(f'<a href="#{key}">{label}</a>' for key,label in tabs)+'</nav>'+html.split('</nav>')[1]
    html=html.replace('</p>\n<a id=', '<b style="color:#984c83">Steam → HP turbine</b><b style="color:#447dc1">HP4 → feedwater</b></p>\n<a id=')
elif well:
    tabs=[('routing','Main routes'),('loops','Three circuits'),('conflicts','Stair and exhaust'),('gallery','Cutaway'),('plan','Building plan')]+tabs[3:]
    html=html.replace('WISTR · West gallery','WISTR · Routes around the well').replace('WISTR-gallery-routes.blend','WISTR-gallery-well.blend')
    html=html.split('<nav>')[0]+'<nav>'+''.join(f'<a href="#{key}">{label}</a>' for key,label in tabs)+'</nav>'+html.split('</nav>')[1]
    html=html.replace('Choose a view or use the arrow keys. Select the image for full resolution. Branches and pump connections are illustrative.','<b style="color:#982061">Magenta shows conflicts in the stair and exhaust view.</b> The original vessel connections remain in place.')
    html=html.replace('</html>', '<p>Hot + cold mains &nbsp; • &nbsp; '+ ' &nbsp; / &nbsp; '.join(f"{k} &nbsp; {values['total']:.1f} m" for k,values in lengths.items())+'</p></html>')
if lift:html=html.replace('WISTR-gallery-services.blend','WISTR-gallery-annex-services.blend' if annex else 'WISTR-gallery-lift-services.blend')
(out/'index.html').write_text(html)
