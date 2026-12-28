"""Full-flow SG branch study. Run in Blender after build_gallery_fans.py."""
from pathlib import Path
import math, json, bpy
from math import sin,cos,pi
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parents[1]
out=root/'outputs/sg-gallery-branches'
out.mkdir(exist_ok=True)
src=root/'outputs/sg-gallery-fans/WISTR-gallery-fans.blend'
if Path(bpy.data.filepath)!=src:
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
win=bpy.context.window
scenes={int(s.name[:2]):s for s in bpy.data.scenes}
win.scene=scenes[1]
bpy.context.view_layer.update()
source=json.loads((root/'outputs/sg-gallery-annex-services/routes.json').read_text())['routes']
# metres, original site coordinates
XP,XH,XF=-16.50,-19.34,-20.7192
ZP,ZH,ZC=-3.23,-2.91,-5.61
MAIN,BRANCH,WALL=1.425,1.000,.025
HOT,COLD=.40,.35
def radius(d,t):return d/2+WALL+t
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

groups={k:bpy.data.collections['Loop '+k+' | insulated coolant'] for k in 'ABC'}
hot=groups['A'].objects['A hot'].active_material
cold=groups['A'].objects['A cold'].active_material
metal=mat('Branch | jacket closures','b6cbd6')
pipes={}
units={}
moved=[]
def line(n,pts,d,ins,bend=1.85):
    r=radius(d,ins)
    path=smooth(pts,bend)
    obj=sweep(group,n,path,r,hot if ins==HOT else cold,64)
    obj['bore_m']=d
    obj['nominal_wall_m']=WALL
    obj['radial_insulation_m']=ins
    obj['outside_envelope_m']=2*r
    obj['layout_only']=True
    pipes[n]=obj
    units[n]=dict(bore=d,insulation=ins,jacket_od=2*r,points=pts,
                  length=sum((b-a).length for a,b in zip(path,path[1:])))
    return obj

def shift(ob,x=0,z=0):
    ob.location+=Vector((x,0,z))
    moved.append(ob)

for k,y in zip('ABC',(6.3702,0.,-6.3702)):
    group=groups[k]
    pair=next(c for c in scenes[1].collection.children if c.name.startswith('Pair '+k+' |'))
    for o in pair.objects:
        if o.name.startswith('P-'+k) or o.name==k+' | pump pad':
            fixed='support.foot' in o.name or 'pump pad' in o.name
            column='support.column' in o.name
            lift=ZP+3.49
            # Lower only the outward cross tie between the two support posts.
            shift(o,XP+18.25,0 if fixed or column else lift-(.48 if 'support.beam_y-1' in o.name else 0))
            if 'support.beam_y-1' in o.name:
                # Extend the ends of the lowered tie out to the post centre lines.
                o.data=o.data.copy()
                for v in o.data.vertices:
                    pt=o.matrix_world@v.co
                    v.co.x+=.04
                    v.co.y+=math.copysign(.12,pt.y-y)
                o.data.update()
            if o.name.startswith(('P-'+k+' | support.column-1.', 'P-'+k+' | support.foot-1.')):
                o.location.x+=.18
            if 'support.beam_x' in o.name:
                o.data=o.data.copy()
                for v in o.data.vertices:
                    if (o.matrix_world@v.co).x>-18.25:v.co.x+=.18
                o.data.update()
            if column:
                o.data=o.data.copy()
                for v in o.data.vertices:
                    if (o.matrix_world@v.co).z>-7:v.co.z+=lift
                o.data.update()
    for o in list(group.objects):
        if not o.name.startswith('Jacket band'):
            bpy.data.objects.remove(o,do_unlink=True)
    # Carry full main area to both tee connections. Both branch mouths enter
    # on the generator centre lines, at their existing east face.
    yh={'A':8.96,'B':-3.08,'C':-8.96}[k]
    side=1 if k=='A' else -1
    off=1.34255
    hp=source[k+' hot']['points'][:-1]
    hp[-1]=[-15.65,yh,ZH]
    if k=='B':hp[-2]=[-12.85,-2.86,-2.82]
    hp.append([XH,yh,ZH])
    hp.append([XH,y-side*off,ZH])
    line(k+' hot',hp,MAIN,HOT,1.85)
    cp=source[k+' cold']['points'][:-2]
    if k=='B':
        cp[-2:]=[[-11.3,2.0,-4.59],[-12.4,1.25,-4.59]]
    else:cp[-1]=[-12.75,y,-4.59]
    cp.extend([(-14.22,y,ZP),(XP+1.18,y,ZP)])
    line(k+' cold',cp,MAIN,COLD,1.75)
    line(k+' cold header',[(XH,y+off,ZC),(XH,y-off,ZC)],MAIN,COLD)
    line(k+' suction',[(XH+.55,y,ZC),(XP,y,ZC),(XP,y,ZP-.90)],MAIN,COLD,1.46)
    for which,z,ins in [('hot',ZH,HOT),('cold',ZC,COLD)]:
        for j,sign in enumerate((1,-1),1):
            yy=y+sign*off
            n=f'{k}{j} {which} branch'
            line(n,[(XH,yy,z),(XF,yy,z)],BRANCH,ins)
            sweep(group,n+' band',[Vector((x,yy,z)) for x in (XF+.07,XF+.14)],radius(BRANCH,ins)+.021,metal,64)
            if which=='cold' or sign!=side:
                # Shallow dished header cover at the last takeoff.
                r=radius(MAIN,ins)
                angles=[i*(pi/2-.001)/20 for i in range(21)]
                path=[Vector((XH,yy+sign*.45*sin(t),z)) for t in angles]
                sweep(group,n+' cap',path,lambda i,p:r*cos(angles[i]),hot if which=='hot' else cold,64)
bpy.context.view_layer.update()

# Adjust the raised deck guardrail gaps for the wider cold branches.
rail=bpy.data.collections['West gallery | floor and section walls']
for o in rail.objects:
    if not o.name.startswith(('Annex rail','Edge post')):continue
    b=bounds(o)
    if b[0][1]>-20.63:continue
    y0,y1=b[1]
    center=(y0+y1)/2
    # Map the existing seven guard sections to the intervals between jackets.
    for lo,hi,L,H in [(-8.92,-8.26,-8.92,-8.62),(-7.16,-5.58,-6.81,-5.93),
                       (-4.47,-1.90,-4.12,-2.25),(-.79,.79,-.44,.44),
                       (1.90,4.47,2.25,4.12),(5.58,7.16,5.93,6.81),(8.26,10.03,8.62,10.03)]:
        if lo-.025<=center<=hi+.025:
            if 'rail' in o.name:
                for v in o.data.vertices:v.co.y=L+(v.co.y-lo)*(H-L)/(hi-lo)
                o.data.update()
            else:
                o.location.y+=L+(center-lo)*(H-L)/(hi-lo)-center
            moved.append(o)
            break
bpy.context.view_layer.update()
cache={}
def tree(o):
    if o not in cache:
        cache[o]=BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    return cache[o]
extra=[]
oblist=set(scenes[1].objects)
for i in [10,19]:
    for obj in scenes[i].objects:
        if obj not in oblist:
            scenes[1].collection.objects.link(obj)
            oblist.add(obj)
            extra.append(obj)
bpy.context.view_layer.update()
boxes={o:bounds(o) for o in oblist if o.type=='MESH' and not o.hide_render}
def connections(o):
    return [p.name for p,b in boxes.items() if o!=p and overlap(boxes[o],b) and tree(o).overlap(tree(p))]
new=[o for g in groups.values() for o in g.objects if not o.name.startswith('Jacket band')]
contacts={o.name:sorted(connections(o)) for o in new}
for o in moved:
    if o in boxes:
        hits=[n for n in connections(o) if not n.startswith(('P-', 'Annex rail','Edge post','Floor','Deck edge','Aisle floor')) and not 'pump pad' in n]
        if hits:contacts[o.name]=sorted(hits)

for obj in extra:scenes[1].collection.objects.unlink(obj)

white=mat('Salt flow arrows','ffffff')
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
unexpected=[]
for n,hits in contacts.items():
    for h in hits:
        if n.startswith('P-') and 'volute_envelope' in n and h in (n[2]+' cold',n[2]+' suction'):continue
        if n not in {o.name for o in new}:
            unexpected.append([n,h])
            continue
        k=n[0]
        if h in contacts and h[0]==k and ('hot' in n)==('hot' in h):continue
        if h.startswith('Jacket band') or h.startswith('reactor.'+('hot_outlet_' if 'hot' in n else 'cold_inlet_')):continue
        if h.startswith('P-'+k+' | volute_envelope') and n in (k+' cold',k+' suction'):continue
        if 'branch' in n and any(h.startswith(n[:2]+' | '+s) for s in ('Heated zone','Lower runs','Face rib','Edge trim')):continue
        unexpected.append([n,h])
for k in 'ABC':
    for which in ('hot','cold'):
        for suffix in '12':
            u=k+suffix
            b=u+' '+which+' branch'
            assert any(n.startswith(u+' | ') for n in contacts[b])
            assert k+(' hot' if which=='hot' else ' cold header') in contacts[b]
        assert any(n.startswith('reactor.') for n in contacts[k+' '+which])
    assert k+' cold header' in contacts[k+' suction']
    for suffix in (' cold',' suction'):
        assert 'P-'+k+' | volute_envelope' in contacts[k+suffix]
    for leg in (' hot',' cold',' suction'):
        name=k+leg
        mesh=pipes[name].data
        pts=[sum((v.co for v in mesh.vertices[i:i+64]),Vector())/64 for i in range(0,len(mesh.vertices),64)]
        rr=[(a-b).length*(b-c).length*(c-a).length/(2*(a-b).cross(c-b).length)
            for a,b,c in zip(pts,pts[1:],pts[2:]) if (a-b).cross(c-b).length>1e-6]
        units[name]['minimum_turn_radius']=min(rr)
        assert min(rr)>units[name]['jacket_od']/2
    for which in ['hot','cold']:
        n=k+' '+which
        pts=units[n]['points']
        i=max(range(len(pts)-1),key=lambda i:(Vector(pts[i+1])-Vector(pts[i])).length)
        if k=='B' and which=='hot':i=2
        a,b=map(Vector,pts[i:i+2])
        if which=='cold':a,b=b,a
        mark(groups[k],k+' | '+which+' flow',a,b,units[n]['jacket_od']/2)
print('Unplanned contacts',unexpected,flush=True)
report=dict(units='m',pump_shift=[XP+18.25,0,ZP+3.49],routes=units,contacts=contacts,
            unplanned=unexpected,scope='Layout mesh checks. Bore, joining details and service clearance need separate review.')
(out/'routes.json').write_text(json.dumps(report,indent=2)+'\n')
assert not unexpected
def scene(i,name,key,groups,point,eye,width,h=1120,w=2000):
    s=bpy.data.scenes.new(f'{i}   Salt pipes  |  '+name)
    scenes[i]=s
    for g in groups:s.collection.children.link(g)
    cam=bpy.data.objects.new(key+' camera',bpy.data.cameras.new(key))
    s.collection.objects.link(cam)
    eye=Vector(eye).normalized()
    cam.location=Vector(point)+eye*125
    if eye.z != 1:cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=width
    cam.data.clip_end=500
    s.camera=cam
    s.unit_settings.system='METRIC'
    s.render.engine='BLENDER_WORKBENCH'
    s.view_settings.view_transform='Standard'
    s.world=bpy.data.worlds.new(key)
    s.world.color=(.91,.94,.97)
    sh=s.display.shading
    sh.light='STUDIO'
    sh.color_type='MATERIAL'
    sh.studio_light='paint.sl'
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=1.25
    sh.curvature_valley_factor=1.2
    sh.show_specular_highlight=False
    s.display.render_aa='16'
    s.render.resolution_x=w
    s.render.resolution_y=h
    s.render.resolution_percentage=100
    s.render.filepath='//'+key+'.png'
    s.render.image_settings.file_format='PNG'
    s['scope']='Layout study. Salt connections are illustrative envelopes.'
    return s


pair=next(c for c in scenes[1].collection.children if c.name.startswith('Pair B |'))
scene(37,'Center pair','connections',[pair,groups['B']],(-18.78,0,-3.7),(.63,1,.40),17.6,1480)
scene(38,'All six generators','branches',list(scenes[36].collection.children),
      (-27,-1.8,-2.75),(.58,-1,.61),41,1580)
scene(39,'Coolant routing','routing',list(scenes[3].collection.children),
      (-14.7,0,-3),(.22,-1,2.0),58,1330)
bare=bpy.data.collections.new('Salt pipes | View from the generator faces')
for o in groups['B'].objects:
    if o.name.startswith('B') and o.name not in ('B cold','B | cold flow'):bare.objects.link(o)
for o in pair.objects:
    if o.name.startswith(('P-B','B | pump pad')):bare.objects.link(o)
# Illustrate the separate bore, wall and insulation on the four section faces.
insul=mat('Cut | insulation','ead9ad')
bore=mat('Cut | salt passage','223241')
wall=mat('Cut | wall','778ea1')
def annulus(n,y,z,inner,outer,m):
    pts=[(XF-.006,y+r*cos(i*pi/48),z+r*sin(i*pi/48)) for r in (inner,outer) for i in range(96)]
    geom(bare,n,pts,[(i,i+96,96+(i+1)%96,(i+1)%96) for i in range(96)],m)
for sign in (-1,1):
    for t,z in ((HOT,ZH),(COLD,ZC)):
        y=sign*off
        annulus('Insulation section',y,z,BRANCH/2+WALL,radius(BRANCH,t)-.012,insul)
        annulus('Pipe section',y,z,BRANCH/2,BRANCH/2+WALL,wall)
        sweep(bare,'Clear bore',[Vector((x,y,z)) for x in (XF-.006,XF)],BRANCH/2,bore,96)

scene(40,'Generator ends removed','ends',[bare],(-19,0,-3.65),(-1,.42,.20),16.5,1520)
initial=scenes[37]
win.scene=initial
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.use_local_camera=False
            sp.overlay.show_overlays=False
            sp.region_3d.view_location=(-18.78,0,-3.4)
            sp.region_3d.view_distance=10
            sp.region_3d.view_rotation=initial.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=0
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
filename='WISTR-gallery-branches.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out/filename),compress=True,relative_remap=False)
nav=[]
for i,label in [(37,'Center pair'),(40,'Branch ends'),(38,'Gallery'),(39,'Three circuits'),(27,'South stair'),(9,'Site')]:
    s=scenes[i]
    k=Path(s.render.filepath).stem
    nav.append(f'<a href="#{k}">{label}</a>')
    bpy.ops.render.render(scene=s.name,write_still=True)
    assert (out/(k+'.png')).exists()
html=(src.parent/'index.html').read_text()
html=html.split('<nav>')[0]+'<nav>'+''.join(nav)+'</nav><p>Hot supply in orange · Cold return in blue · 1,000 mm branch bores · 1,425 mm common headers</p>\n<a id="large"'+html.split('<a id="large"')[1]

html=html.replace('Centrifugal supply fans','Salt connections').replace(src.name,filename).replace('bank.png','connections.png').replace('Three supply fans','Center pair')
html=html.replace('The aisle view includes the facing control annex. Equipment envelopes are provisional.', 'Insulated envelopes. End view hides the generator cases and pump discharge.')
(out/'index.html').write_text(html)
