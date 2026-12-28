"""Add a separate SG ventilation layout to the connected gallery study in Blender."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
src = root/'outputs/sg-gallery-services/WISTR-gallery-services.blend'
raised = '--' in sys.argv and '--raised' in sys.argv[sys.argv.index('--')+1:]
rise = 4.75 if raised else 0.0
eaves = 17.4 + rise
study = 'gallery-raised' if raised else 'gallery-air'
out = root/'outputs'/('sg-'+study)
out.mkdir(exist_ok=True)
if Path(bpy.data.filepath) != src:
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False)
win = bpy.context.window
scenes = {int(s.name[:2]): s for s in bpy.data.scenes}
win.scene = scenes[11]
bpy.context.view_layer.update()
grade = -9.1
fit = json.loads((root/'outputs/sg-gallery/fit.json').read_text())
L, W, H = fit['nominal_dimensions_m']
gallery = bpy.data.collections['West gallery | floor and section walls']
shell = bpy.data.collections['Exterior | turbine hall and gallery']
frame = bpy.data.collections['Gallery | roof frame and crane reservation']
pairs = [next(c for c in scenes[11].collection.children if c.name.startswith('Pair '+k)) for k in 'ABC']
units = {u['id']: u['centre_xy'][1] for p in fit['pairs'].values() for u in p['units']}
columns = sorted(o.location.x for o in frame.objects if o.name.startswith('Gallery column') and o.location.y>0)
assert len(columns)==6 and len(units)==6
xpos = {k:(columns[i]+columns[i+1])/2 for k,i in zip('ABC',[3,2,1])}
stack_y = 14.35
stack_h = 35.0
duct_w = 2.22
low, high = 11.61, 12.93
left, right = -33.92, -21.12
slot0, slot1 = left+.4, right-.4
mid = (left+right)/2
pit = -2.68
south = -12.45
north = 9.45

def collection(name):
    return bpy.data.collections.new('SG air | '+name)

def paint(name, color):
    m=bpy.data.materials.new('Ventilation | '+name)
    m.diffuse_color=tuple((int(color[j:j+2],16)/255)**2.2 for j in (0,2,4))+(1,)
    return m

ice=paint('Louvres','cbe9e9')
aqua=paint('Supply','22aeae')
deep=paint('Plenum','157384')
steel=paint('Seams','435968')
zinc=paint('Casing','b4c0ca')
light=paint('Fascia','e2e9ee')
dark=paint('Inside','243545')
white=paint('Lettering','ffffff')
colors={u:p.objects[u+'1 | Heated zone'].active_material for u,p in zip('ABC',pairs)}
intake=collection('South louvres')
base=collection('Common plenum')
side=collection('Plenum east closure')
valves=collection('Six inlet dampers')
skin=collection('Stack enclosure')
barrels=collection('Open flues')
arrows=collection('Supply arrows for section')
hoods={k:collection(k+' removable hoods') for k in 'ABC'}
ducts={k:collection(k+' insulated duct') for k in 'ABC'}
all_air=[intake,base,side,valves,skin,barrels,*hoods.values(),*ducts.values()]

def mesh(c,n,v,f,m,bevel=0):
    data=bpy.data.meshes.new(n)
    data.from_pydata(v,[],f)
    data.materials.append(m)
    ob=bpy.data.objects.new(n,data)
    c.objects.link(ob)
    ob.location.z=grade
    if bevel:
        mod=ob.modifiers.new('Edge radius','BEVEL')
        mod.width=bevel
        mod.segments=3
    return ob

def rect(x0,x1,y0,y1,z):
    return [(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)]

def loft(c,n,bottom,top,m,b=0):
    return mesh(c,n,bottom+top,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m,b)

def box(c,n,x,X,y,Y,z,Z,m,b=0):
    assert X>x and Y>y and Z>z,n
    return loft(c,n,rect(x,X,y,Y,z),rect(x,X,y,Y,Z),m,b)

def label(c,n,x,y,z,size,front=False):
    f=bpy.data.curves.new(n,'FONT')
    f.body=n
    f.align_x='CENTER'
    f.align_y='CENTER'
    f.size=size
    f.extrude=.003
    f.materials.append(white)
    o=bpy.data.objects.new('SG label | '+n,f)
    c.objects.link(o)
    o.location=(x,y,grade+z)
    if front:o.rotation_euler.x=math.pi/2

def arrow(c,x,y,z,length,m,up=False):
    v=[(-.11,-.5),(.11,-.5),(.11,.08),(.28,.08),(0,.5),(-.28,.08),(-.11,.08)]
    pts=[(x,y+a*length,z+b*length) if up else (x+a*length,y+b*length,z) for a,b in v]
    mesh(c,'Direction',pts,[tuple(range(7))],m)

# Replace only the gallery floor and the north wall in this derived file.
# The inlet shaft drops outside the perimeter, then turns under the slab.
slab=bpy.data.objects['Gallery slab']
deck=slab.active_material
bpy.data.objects.remove(slab,do_unlink=True)
for a,b in [(-36,slot0),(slot1,-16.1)]:
    box(gallery,'Deck edge',a,b,-11,11,-.38,.02,deck)
last=-11
for u,y in sorted(units.items(),key=lambda item:item[1]):
    box(gallery,'Deck between slots',slot0,slot1,last,y-.65,-.38,.02,deck)
    last=y+.65
    for edge in (y-.65,y+.60):
        box(valves,u+' | damper frame',slot0,slot1,edge,edge+.05,-.98,0,deep)
    for edge in (slot0,slot1-.05):
        box(valves,u+' | damper jamb',edge,edge+.05,y-.60,y+.60,-.98,0,deep)
    # One longitudinal butterfly blade shown open in each slot.
    box(valves,u+' | open blade',slot0+.06,slot1-.06,y-.035,y+.035,-1.12,-.01,colors[u[0]],.015)
    box(valves,u+' | pivot',slot0,slot1,y-.065,y+.065,-.63,-.5,steel,.025)
    box(valves,u+' | operator',slot1,slot1+.27,y-.21,y+.21,-.78,-.39,colors[u[0]],.035)
    for x in (slot0+1.6,mid,slot1-1.6):
        arrow(arrows,x,y-.09,.55,1.36,white,True)
box(gallery,'North deck',slot0,slot1,last,11,-.38,.02,deck)
box(base,'Plenum floor',left,right,south,north,pit-.20,pit,deep)
for c,x in [(base,left),(side,right-.16)]:
    box(c,'Plenum side',x,x+.16,south,north,pit,-.38,aqua)
box(base,'North end',left+.16,right-.16,north-.16,north,pit,-.38,aqua)
box(base,'South sill',left+.16,right-.16,south,south+.16,pit,.28,aqua)
for x in (left,right-.16):
    box(intake,'Intake cheek',x,x+.16,south,-11,-.38,2.55,aqua)
box(intake,'Intake back',left+.16,right-.16,-11.15,-11,-.38,2.55,deep)
box(intake,'Weather cap',left-.08,right+.08,south-.14,-11,2.55,2.71,aqua,.03)
for i in range(5):
    x=left+.16+i*(right-left-.32)/4
    box(intake,'Mullion',x-.06,x+.06,south-.035,south+.19,.28,2.55,steel)
for i in range(9):
    z=.34+.25*i
    loft(intake,'Weather blade',rect(left+.16,right-.16,south-.06,south+.02,z),
         rect(left+.16,right-.16,south+.22,south+.30,z+.14),ice)
for x in (mid-4,mid,mid+4):
    for y in (-9,-3.2,3.2):
        arrow(arrows,x,y,pit+.045,1.96,ice)
    arrow(intake,x,-11.76,2.72,.98,white)

if raised:
    # Translate the crane as a unit, including the two cable curves.
    # Only the upper ends of the columns and wall panels move.
    def extend(o):
        upper=max(v.co.z for v in o.data.vertices)
        for v in o.data.vertices:
            if abs(v.co.z-upper)<1e-4:
                v.co.z+=rise
        o.data.update()

    for o in frame.objects:
        if o.name.startswith('Gallery column'):
            extend(o)
        else:
            o.location.z+=rise
    for o in shell.objects:
        if o.name.startswith(('Gallery wall','Panel reveal')):
            extend(o)
        elif o.name.startswith(('Gallery roof','Roof seam')):
            o.location.z+=rise

    # Continue the open gallery portal up to the new eaves. Preserve
    # the drum profile and all side penetrations below the old roof.
    drum=bpy.data.collections['Exterior | reactor shell and dome']
    for o in list(drum.objects):
        if o.name.startswith(('Upper drum','Lower drum')):
            for v in o.data.vertices:
                if abs(v.co.z-(grade+17.4))<1e-4:
                    v.co.z+=rise
            o.data.update()
        elif o.name.startswith('Drum joint') and abs(o.data.vertices[0].co.z-(grade+17.5))<1e-4:
            # Reuse the two split profiles at 12 m for the 17.5 m trim.
            for joint in list(drum.objects):
                if joint.name.startswith('Drum joint') and abs(joint.data.vertices[0].co.z-(grade+12))<1e-4:
                    obj=bpy.data.objects.new('Portal trim',joint.data)
                    obj.location.z=5.5
                    drum.objects.link(obj)
            bpy.data.objects.remove(o,do_unlink=True)
    # Follow the outside of the circular wall at the east roof edge.
    roof=shell.objects['Gallery roof']
    roofmat=roof.active_material
    bpy.data.objects.remove(roof,do_unlink=True)
    n=96
    ys=[-11.05]+[11*math.sin(math.pi*(j/n-.5)) for j in range(n+1)]+[11.05]
    verts=[]
    faces=[]
    for j,y in enumerate(ys):
        edge=-math.sqrt(21**2-min(abs(y),11)**2)
        verts.extend([(-36,y,eaves),(edge,y,eaves),(edge,y,eaves+.2),(-36,y,eaves+.2)])
        if j:
            a=4*(j-1)
            for k in range(4):
                b=a+(k+1)%4
                faces.append((a+k,a+k+4,b+4,b))
    end=len(verts)-4
    faces.extend([(0,1,2,3),(end+3,end+2,end+1,end)])
    roof=mesh(shell,'Gallery roof',verts,faces,roofmat)
    bpy.context.view_layer.update()

# Ducts pass between columns, with a distinct opening for each pair.
for o in list(shell.objects):
    if o.name.startswith('Panel reveal') and o.location.y<0 and left<o.location.x<right:
        # Terminate south trim at the intake canopy.
        box(shell,'Reveal above intake',o.location.x-.0425,o.location.x+.0425,
            -11.065,-10.975,2.71,eaves,o.active_material)
        bpy.data.objects.remove(o,do_unlink=True)
wall=next(o for o in shell.objects if o.name.startswith('Gallery wall') and o.location.y>0)
wallmat=wall.active_material
bpy.data.objects.remove(wall,do_unlink=True)
for a,b in [(0,low-.12),(high+.12,eaves)]:
    box(shell,'North spandrel',-36,fit['gallery_bounds_xy'][1],10.62,11,a,b,wallmat)
last=-36
for x in sorted(xpos.values()):
    box(shell,'Between exhausts',last,x-duct_w/2-.12,10.62,11,low-.12,high+.12,wallmat)
    last=x+duct_w/2+.12
box(shell,'East jamb',last,fit['gallery_bounds_xy'][1],10.62,11,low-.12,high+.12,wallmat)

# Rectangular open flues rise through a single casing. The gallery ducts
# continue through the front face into separate vertical elbows.
west,east=min(xpos.values())-1.53,max(xpos.values())+1.53
front,back=stack_y-1.54,stack_y+1.54
top=stack_h-2
box(skin,'Stack footing',west-.24,east+.24,front-.24,back+.24,0,.5,steel,.07)
for x in (west,east-.16):
    box(skin,'Stack side',x,x+.16,front,back,.50,top,zinc)
box(skin,'Stack back',west+.16,east-.16,back-.16,back,.50,top,zinc)
for a,b in [(.50,low-.10),(high+.10,top)]:
    box(skin,'Stack face',west+.16,east-.16,front,front+.16,a,b,light)
last=west+.16
for x in sorted(xpos.values()):
    box(skin,'Stack pier',last,x-duct_w/2-.1,front,front+.16,low-.1,high+.1,light)
    last=x+duct_w/2+.1
box(skin,'Stack corner',last,east-.16,front,front+.16,low-.1,high+.1,light)
for y in (front-.035,back):
    for z in (4,8,16,20,24,28,32.85):
        box(skin,'Horizontal joint',west,east,y,y+.04,z,z+.08,steel)
for k,x in xpos.items():
    m=colors[k]
    for dx in (-1.15,1.15):
        box(skin,k+' | vertical seam',x+dx-.034,x+dx+.034,front-.06,front,high+.1,top,zinc)
    box(skin,k+' | stack badge',x-1.05,x+1.05,front-.076,front,29.2,31.65,m,.025)
    label(skin,k,x,front-.09,30.42,1.75,True)
    a=x-duct_w/2
    b=x+duct_w/2
    y0,y1=stack_y-1.11,stack_y+1.11
    # Hollow flue, including a throat where the incoming duct meets it.
    for edge in (a,b-.095):
        box(barrels,k+' | flue wall',edge,edge+.095,y0,y1,low,stack_h,steel)
    box(barrels,k+' | flue back',a+.095,b-.095,y1-.095,y1,low,stack_h,dark)
    box(barrels,k+' | upturn',a+.095,b-.095,y0,y0+.095,high,stack_h,steel)
    box(barrels,k+' | turn floor',a+.095,b-.095,y0,y1-.095,low,low+.09,dark)
    for z in [top+.12,stack_h-.25]:
        for edge in (a-.05,b):
            box(barrels,k+' | rim',edge,edge+.05,y0-.05,y1+.05,z,z+.19,m)
        for edge in (y0-.05,y1):
            box(barrels,k+' | rim',a,b,edge,edge+.05,z,z+.19,m)
    c=ducts[k]
    start=units[k+'2']-.77
    box(c,k+' | exhaust envelope',a,b,start,y0,low,high,zinc,.085)
    box(c,k+' | pair stripe',x-.33,x+.33,start+.09,y0-.09,high,high+.016,m)
    for i in range(1,math.ceil((y0-start)/2.4)):
        y=start+(y0-start)*i/math.ceil((y0-start)/2.4)
        box(c,k+' | jacket seam',a-.03,b+.03,y-.036,y+.036,low-.03,high+.034,steel,.014)
    for y in (9.44,11.44):
        box(c,k+' | disconnect',a-.06,b+.06,y-.052,y+.052,low-.06,high+.06,m,.022)
    for y in [9.98,3.2,-3.2]:
        if y>start:arrow(c,x,y,high+.066,1.38,white)
    for u in (k+'1',k+'2'):
        y=units[u]
        h=hoods[k]
        # A tapered hood clears the end risers and sits over the crown.
        # The crown ribs project slightly above the nominal envelope.
        for edge in (y-.792,y+.752):
            box(h,u+' | seating rail',-34.02,-20.74,edge,edge+.04,H,H+.04,m)
        box(h,u+' | skirt',-34.02,-20.74,y-.838,y+.838,H+.04,H+.12,m,.02)
        loft(h,u+' | collector',rect(-34.02,-20.74,y-.83,y+.83,H+.12),
             rect(a,b,y-.68,y+.68,11.36),zinc,.036)
        box(h,u+' | neck',a,b,y-.68,y+.68,11.36,low,m,.03)
        box(h,u+' | flange',a-.04,b+.04,y-.72,y+.72,11.51,low,steel,.018)
        box(c,u+' | nameplate',x-.84,x+.84,y-.49,y+.49,high+.038,high+.071,m,.02)
        label(c,u,x,y,high+.081,.78)
# Cap deck fitted around the three open shafts.
last=west+.16
for x in sorted(xpos.values()):
    box(skin,'Coping infill',last,x-1.11,front+.16,back-.16,top-.14,top,zinc)
    for y,Y in [(front+.16,stack_y-1.11),(stack_y+1.11,back-.16)]:
        box(skin,'Coping edge',x-1.11,x+1.11,y,Y,top-.14,top,zinc)
    last=x+1.11
box(skin,'Coping infill',last,east-.16,front+.16,back-.16,top-.14,top,zinc)

def link(s,groups):
    for c in groups:s.collection.children.link(c)

# Keep the original badges only in the legacy views showing exposed crowns.
for c in pairs:
    tags=collection('Crown badges '+c.name[5])
    for o in list(c.objects):
        if o.name in units or o.name.endswith(' | Identification'):
            tags.objects.link(o)
            c.objects.unlink(o)
    for i,s in scenes.items():
        if i not in [1,2,9,10,11] and c.name in s.collection.children:
            link(s,[tags])
for i in [1,2,9,10,11]:
    link(scenes[i],all_air)
scenes[5].name='05   Vessel air  |  Intake and stack'
# Keep original pipe-only views uncluttered.
def view(i,title,stem,groups,at,direction,width,h=1370,w=1800):
    s=bpy.data.scenes.new(f'{i:02d}   SG air  |  '+title)
    scenes[i]=s
    link(s,groups)
    cam=bpy.data.objects.new(stem+' camera',bpy.data.cameras.new(stem))
    s.collection.objects.link(cam)
    eye=Vector(direction).normalized()
    cam.location=Vector(at)+eye*125
    if direction[:2]!=(0,0):cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    cam.data.ortho_scale=width
    cam.data.clip_end=500
    s.camera=cam
    s.unit_settings.system='METRIC'
    s.render.engine='BLENDER_WORKBENCH'
    s.view_settings.view_transform='Standard'
    s.world=bpy.data.worlds.new(stem)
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
    s.render.filepath='//'+stem+'.png'
    s.render.image_settings.file_format='PNG'
    s['scope']='Gallery air layout only. Duct and stack envelopes are provisional.'
    return s

secondary=bpy.data.collections['Gallery | steam and feedwater']
view(17,'Gallery cutaway','ventilation',all_air+pairs+[gallery,secondary],
     (-26,2,6.1),(.86,-1,.74),54,1800,1560)
view(18,'Below the deck','plenum',[intake,base,side,valves,arrows],
     (-27.5,-1.6,-9.7),(.64,-1,1.24),32,1520,1660)
view(19,'Air paths from above','flues',all_air+pairs+[gallery,secondary,frame],
     (-26,1.5,0),(0,0,1),34,1660,1660)
bundles=collection('Section | bundles without pumps')
for c in pairs:
    for o in c.objects:
        if o.name[:2] in units:
            bundles.objects.link(o)
section_air=collection('Section | air direction')
# Cut through the middle of the intake instead of looking at its solid end.
for obj in intake.objects:
    if not obj.name.startswith(('Intake cheek','Mullion')):
        section_air.objects.link(obj)
for obj in gallery.objects:
    if obj.name.startswith(('Deck between','North deck')):
        section_air.objects.link(obj)
for z in (1.36,-.94):
    pts=[(-20.6,-11.77+a,z-b) for a,b in
         [(-.09,-.72),(.09,-.72),(.09,.19),(.32,.19),(0,.68),(-.32,.19),(-.09,.19)]]
    mesh(section_air,'Down to plenum',pts,[tuple(range(7))],deep if z>0 else white)
for y in units.values():
    for z in [-1.55,5.4,10.8]:
        arrow(section_air,-20.6,y,z,1.18 if z<0 else 1.42,white,True)
for y in (-8.6,-3.4,3.4):
    pts=[(-20.6,y+v,-2.30+d) for v,d in
         [(-.69,-.08),(.20,-.08),(.20,-.23),(.69,0),(.20,.23),(.20,.08),(-.69,.08)]]
    mesh(section_air,'Common supply',pts,[tuple(range(7))],ice)
view(20,'Uncased flues','risers',[barrels,*ducts.values(),*hoods.values(),intake,base,valves,bundles,gallery],
     (-26,2,5),(1,-.42,.26),48,1800,1710)
view(21,'Inlet section','section',[base,valves,bundles,section_air,*hoods.values(),*ducts.values(),barrels,skin],
     (-27,1.4,-3.85),(1,0,0),32,1100)
view(22,'Gallery and crane','bridge',list(scenes[11].collection.children),
     (-26,1,-1),(.40,-1,1.27),43,1570)
view(23,'Site and stacks','stacks',list(scenes[10].collection.children),
     (-31,-2,1),(-.37,1,.82),134,1250,2050)

if raised:
    section=collection('Crane elevation')
    section.objects.link(roof)
    for o in gallery.objects:
        if o.name.startswith(('Deck between','North deck','Deck edge')):
            section.objects.link(o)
    view(24,'Raised crane and roof','clearance',
         [frame,section,bundles,base,side,intake,valves,*hoods.values(),*ducts.values(),skin,barrels],
         (-27,1.55,grade+10.7),(1,0,0),33.5,1540,1840)
    view(25,'Raised bridge cutaway','raised',
         [frame,secondary,gallery,*pairs,*all_air],
         (-26,1.8,grade+10.65),(.94,-1,.6),45,1480,1770)

def limits(o):
    pts=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [(min(q),max(q)) for q in zip(*pts)]

def overlap(ab,cd):
    return all(min(b,d)-max(a,c)>.002 for (a,b),(c,d) in zip(ab,cd))

# Check new envelopes against retained equipment in both cutaway and shell scenes.
# The wall penetrations and slab slots are actual gaps in the envelope.
report={'units':'m','plenum_depth_below_slab':-.38-pit,'flue_x':xpos,
        'stack_height':stack_h,'duct_top_before_trim':high,'inlet_to_annex':16+south-.14,
        'damper_slots':units,'overlaps':[]}
for i in [11,10]:
    s=scenes[i]
    win.scene=s
    bpy.context.view_layer.update()
    new={o:limits(o) for g in all_air for o in g.objects if o.type=='MESH'}
    for o in s.objects:
        if o in new or o.type not in ('MESH','CURVE'):continue
        box_o=limits(o)
        if box_o[0][0]>-20 or box_o[0][1]<-35 or box_o[1][0]>17 or box_o[1][1]<-13:continue
        for added,ab in new.items():
            if not overlap(ab,box_o):continue
            report['overlaps'].append([i,added.name,o.name])
    if i==11:
        duct_top=max(new[o][2][1] for c in ducts.values() for o in c.objects if o in new)
        for name in ['Runway','Travel bridge','Hoist']:
            report[name+' vertical gap']=limits(bpy.data.objects[name])[2][0]-duct_top
    for j,k in enumerate('ABC'):
        for l in 'ABC'[j+1:]:
            assert all(not overlap(new[a],new[b]) for a in ducts[k].objects if a in new
                       for b in ducts[l].objects if b in new)
if raised:
    s=scenes[24]
    win.scene=s
    bpy.context.view_layer.update()
    def elevation(o):
        return [v-grade for v in limits(o)[2]]
    report['crane_and_roof_rise']=rise
    report['roof_underside'],report['roof_top']=elevation(roof)
    report['trolley_to_roof']=report['roof_underside']-elevation(frame.objects['Trolley'])[1]
    report['hoist_bottom']=elevation(frame.objects['Hoist'])[0]
    report['duct_high_point']=duct_top-grade
    assert abs(report['roof_underside']-eaves)<1e-4
    assert abs(report['trolley_to_roof']-.8)<1e-4
    assert report['Hoist vertical gap']>=5
    for o in frame.objects:
        if o.name.startswith('Gallery column'):
            bottom,top=elevation(o)
            assert abs(bottom)<1e-4 and abs(top-15-rise)<1e-4
        elif o.name.startswith('Line'):
            assert abs(elevation(o)[0]-13.55-rise)<1e-4
        else:
            assert elevation(o)[1]<eaves
    # Dimension line is confined to the elevation, projected onto the near side.
    y=4.3
    z0,z1=report['duct_high_point'],report['hoist_bottom']
    ink=paint('Clearance','17364d')
    box(section,'Clearance line',-16,-15.98,y-.026,y+.026,z0+.17,z1-.17,ink)
    for z,sign in [(z0,1),(z1,-1)]:
        mesh(section,'Dimension arrow',[(-15.95,y,z),(-15.95,y-.14,z+sign*.37),
            (-15.95,y+.14,z+sign*.37)],[(0,1,2)],ink)
    def caption(text,y,z,size):
        f=bpy.data.curves.new(text,'FONT')
        f.body=text
        f.size=size
        f.align_y='CENTER'
        f.materials.append(ink)
        o=bpy.data.objects.new('Elevation | '+text,f)
        section.objects.link(o)
        o.location=(-15.94,y,grade+z)
        o.rotation_euler=(math.pi/2,0,math.pi/2)
    caption(f"{report['Hoist vertical gap']:.2f} m",y+.35,(z0+z1)/2,.76)
    caption('HOIST CLEARANCE',y+.37,(z0+z1)/2-.66,.32)
(out/'check.json').write_text(json.dumps(report,indent=2))
print('Air layout',str(report)[:1000],flush=True)
assert not report['overlaps'], 'Review check.json for retained equipment conflicts'
initial=scenes[24 if raised else 17]
win.scene=initial
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.use_local_camera=False
            sp.overlay.show_overlays=False
            sp.region_3d.view_location=(-27,1.55,grade+10.7) if raised else (-26,2,6.1)
            sp.region_3d.view_rotation=initial.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=0
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/f'WISTR-{study}.blend'),compress=True,relative_remap=False)
views={17:'Gallery',18:'Underfloor',19:'Plan',20:'Open stack',21:'Section',22:'Crane',23:'Both stacks',1:'Plant cutaway',10:'Exterior',9:'Site'}
if raised:
    views={24:'Clearance',25:'Raised bridge',22:'Crane',10:'Exterior',**views}
nav=[]
for i,title in views.items():
    s=scenes[i]
    key=Path(s.render.filepath).stem
    nav.append(f'<a href="#{key}">{title}</a>')
    bpy.ops.render.render(scene=s.name,write_still=True)
html=(src.parent/'index.html').read_text()
html=html.split('<nav>')[0]+'<nav>'+''.join(nav)+'</nav><p>South intake and shared plenum · A north · B center · C south · One flue per pair</p>\n<a id="large"'+html.split('<a id="large"')[1]
html=html.replace('Connected gallery','Steam generator air paths').replace('gallery-services.blend','gallery-air.blend').replace('gallery.png','ventilation.png')
html=html.replace('Branches and pump connections are illustrative.','Layout study only. Section hides the near plenum wall. The open stack view omits the outer enclosure.')
if raised:
    html=html.replace('WISTR-gallery-air.blend','WISTR-gallery-raised.blend').replace('ventilation.png','clearance.png')
    html=html.replace('Steam generator air paths','Raised gallery crane').replace(
        'South intake and shared plenum · A north · B center · C south · One flue per pair',
        f"Crane and roof raised {rise:.2f} m · {report['Hoist vertical gap']:.2f} m above the exhaust ducts · Static dimensions")
(out/'index.html').write_text(html)
