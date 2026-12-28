"""Add a separate SG ventilation layout to the connected gallery study in Blender."""
from pathlib import Path
import json
import math
import sys
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
src = root/'outputs/sg-gallery-services/WISTR-gallery-services.blend'
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
lift = 1.0 if '--lift' in args else 0.
annex='--annex' in args
dx=deck_z=0.
if annex:
    sys.path.insert(0,str(root/'scripts'))
    import gallery_annex as ga
    dx,deck_z,lift=ga.EXTEND,ga.DECK,ga.TOP_SHIFT
    src=root/'outputs/sg-gallery-annex-services/WISTR-gallery-annex-services.blend'
raised = bool(lift) or '--raised' in args
if lift and not annex:
    src = root/'outputs/sg-gallery-lift-services/WISTR-gallery-lift-services.blend'
rise = 4.75 if raised else 0.0
eaves = 17.4 + rise
study = 'gallery-annex' if annex else 'gallery-lift' if lift else 'gallery-raised' if raised else 'gallery-air'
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
stack_h = ga.STACK if annex else 35.0
duct_w = 2.22
low, high = 11.61+lift, 12.93+lift
H += lift
left, right = -33.92-dx, -21.12
slot0, slot1 = left+.4, right-.4
mid = (left+right)/2
pit = ga.PIT if annex else -2.68
soffit = deck_z-.40 if annex else -.38
deck_top = deck_z if annex else .02
wall_x = -36-dx
deck_end = -20.54 if annex else -16.1
extent = 10.10 if annex else 11.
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
for a,b in [(wall_x,slot0),(slot1,deck_end)]:
    box(gallery,'Deck edge',a,b,-extent,extent,soffit,deck_top,deck)
last=-extent
for u,y in sorted(units.items(),key=lambda item:item[1]):
    box(gallery,'Deck between slots',slot0,slot1,last,y-.65,soffit,deck_top,deck)
    last=y+.65
    for edge in (y-.65,y+.60):
        box(valves,u+' | damper frame',slot0,slot1,edge,edge+.05,-.98,0,deep)
    for edge in (slot0,slot1-.05):
        box(valves,u+' | damper jamb',edge,edge+.05,y-.60,y+.60,-.98,0,deep)
    # One longitudinal butterfly blade shown open in each slot.
    box(valves,u+' | open blade',slot0+.06,slot1-.06,y-.035,y+.035,-1.12,-.01,colors[u[0]],.015)
    box(valves,u+' | pivot',slot0,slot1,y-.065,y+.065,-.63,-.5,steel,.025)
    box(valves,u+' | operator',slot1,slot1+(.2 if annex else .27),y-.21,y+.21,-.78,(-.43 if annex else -.39),colors[u[0]],.035)
    for x in (slot0+1.6,mid,slot1-1.6):
        arrow(arrows,x,y-.09,.55,1.36,white,True)
if annex:
    for o in valves.objects:o.location.z+=deck_z
    for o in arrows.objects:o.location.z+=deck_z
    # The floor slab bears directly on the plenum side walls. Keep the pump bay at grade.
    for a,b in [(wall_x,left),(right,-16.1)]:
        box(gallery,'Aisle floor',a,b,-11,11,-.4,0,deck)
    box(gallery,'Aisle floor',left,right,north,11,-.4,0,deck)
    for a,b in [(wall_x,wall_x+.16),(deck_end-.16,deck_end)]:
        box(gallery,'Edge beam',a,b,-extent,extent,0,soffit,deck)
    for y in (-extent,extent-.16):
        box(gallery,'Deck fascia',wall_x+.16,left,y,y+.16,0,soffit,deck)
        box(gallery,'Deck fascia',right,deck_end-.16,y,y+.16,0,soffit,deck)
    box(gallery,'Deck fascia',left,right,extent-.16,extent,0,soffit,deck)
    # Extend the plenum roof through the south wall below the louvres.
    box(gallery,'Intake lintel',left,right,-11,-extent,soffit,deck_top,deck)
    for o in list(gallery.objects):
        if o.name.startswith('Section'):
            bpy.data.objects.remove(o,do_unlink=True)
    for sign in (-1,1):
        y=sign*10.81
        for a,b in ([(wall_x,left),(right,-17.89)] if sign<0 else [(wall_x,-17.89)]):
            box(gallery,'Section curb',a,b,y-.19,y+.19,0,1.2,deck)
    # A single flight from the south end of the aisle. Keep the pump pads clear.
    for i in range(12):
        x=deck_end+i*.27
        z=deck_top-i*deck_top/12
        box(gallery,'Annex stair',x,x+.27,-10.05,-8.92,0,z,steel,.01)
        box(gallery,'Step nosing',x+.226,x+.267,-10.05,-8.92,z,z+.005,ice)
    gold=paint('Edge protection','ecac36')
    def rail(x,y,X,Y,z,Z):
        length=math.hypot(X-x,Y-y)
        u,v=.026*(Y-y)/length,-.026*(X-x)/length
        lo=[(x-u,y-v,z),(x+u,y+v,z),(X+u,Y+v,Z),(X-u,Y-v,Z)]
        loft(gallery,'Annex rail',lo,[(a,b,c+.05) for a,b,c in lo],gold,.006)
    for y in (-10.02,-8.95):
        for i in (0,3,6,9,12):
            x=deck_end+i*.27
            z=deck_top-i*deck_top/12
            box(gallery,'Stair post',x-.02,x+.02,y-.02,y+.02,z,z+1.05,gold)
        for z in (.52,1.04):rail(deck_end,y,deck_end+3.24,y,z+deck_top,z)
    for a,b in [(-8.92,-8.26),(-7.16,-5.58),(-4.47,-1.90),(-.79,.79),(1.90,4.47),(5.58,7.16),(8.26,10.03)]:
        for j in range(math.ceil(b-a)+1):
            y=a+j*(b-a)/math.ceil(b-a)
            box(gallery,'Edge post',deck_end-.17,deck_end-.13,y-.02,y+.02,deck_z,deck_z+1.05,gold)
        for z in (.52,1.04):rail(deck_end-.15,a,deck_end-.15,b,z+deck_z,z+deck_z)
elif lift:
    supports=collection('Steel stands')
    throats=collection('Inlet extensions')
    all_air.extend([supports,throats])
    for u,y in units.items():
        # Carry the perimeter on two rails. Leave both leg banks open to
        # the full clear cross-section of the original floor damper.
        for sign in (-1,1):
            cy=y+sign*.635
            box(throats,u+' | inlet side',slot0,slot1,cy-.015,cy+.015,0,lift,aqua)
            cy=y+sign*.75
            box(supports,u+' | seat',-34.18,-20.74,cy-.082,cy+.082,lift-.155,lift,steel,.008)
            for i in range(7):
                x=-33.96+i*13/6
                box(supports,u+' | foot',x-.176,x+.176,cy-.093,cy+.093,.02,.09,steel,.009)
                box(supports,u+' | upright',x-.082,x+.082,cy-.07,cy+.07,.09,lift-.195,zinc,.009)
                box(supports,u+' | bearing',x-.132,x+.132,cy-.08,cy+.08,lift-.195,lift-.155,steel,.005)
            for z in (.02,lift-.065):
                box(throats,u+' | duct flange',slot0,slot1,y+sign*.648-.006,y+sign*.648+.006,z,z+.065,deep)
        for x in (slot0,slot1-.035):
            box(throats,u+' | inlet end',x,x+.035,y-.62,y+.62,0,lift,aqua)
        for x in (-34.12,-20.96):
            box(supports,u+' | end beam',x-.06,x+.06,y-.668,y+.668,lift-.155,lift,steel,.008)
    for i,s in scenes.items():
        if i not in (1,2,9,10,11) and any(c.name in s.collection.children for c in pairs):
            for c in (supports,throats):
                subset=collection(f'{i} | '+c.name.split('|')[-1])
                for o in c.objects:
                    if pairs[ord(o.name[0])-65].name in s.collection.children:
                        subset.objects.link(o)
                s.collection.children.link(subset)
box(gallery,'North deck',slot0,slot1,last,extent,soffit,deck_top,deck)
box(base,'Plenum floor',left,right,south,north,pit-.20,pit,deep)
for c,x in [(base,left),(side,right-.16)]:
    box(c,'Plenum side',x,x+.16,south,north,pit,soffit,aqua)
box(base,'North end',left+.16,right-.16,north-.16,north,pit,soffit,aqua)
box(base,'South sill',left+.16,right-.16,south,south+.16,pit,.28,aqua)
for x in (left,right-.16):
    box(intake,'Intake cheek',x,x+.16,south,-11,soffit,2.55,aqua)
box(intake,'Intake back',left+.16,right-.16,-11.15,-11,soffit,2.55,deep)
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
        verts.extend([(wall_x,y,eaves),(edge,y,eaves),(edge,y,eaves+.2),(wall_x,y,eaves+.2)])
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
    box(shell,'North spandrel',wall_x,fit['gallery_bounds_xy'][1],10.62,11,a,b,wallmat)
last=wall_x
for x in sorted(xpos.values()):
    box(shell,'Between exhausts',last,x-duct_w/2-.12,10.62,11,low-.12,high+.12,wallmat)
    last=x+duct_w/2+.12
box(shell,'East jamb',last,fit['gallery_bounds_xy'][1],10.62,11,low-.12,high+.12,wallmat)

if annex:
    southwall=next(o for o in shell.objects if o.name.startswith('Gallery wall'))
    bpy.data.objects.remove(southwall,do_unlink=True)
    for a,b in [(wall_x,left),(right,fit['gallery_bounds_xy'][1])]:
        box(shell,'South jamb',a,b,-11,-10.62,0,eaves,wallmat)
    box(shell,'South spandrel',left,right,-11,-10.62,deck_top,eaves,wallmat)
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
    for z in [4,8,*range(16,int(top-1),4),top-.15]:
        box(skin,'Horizontal joint',west,east,y,y+.04,z,z+.08,steel)
for k,x in xpos.items():
    m=colors[k]
    for seam_offset in (-1.15,1.15):
        box(skin,k+' | vertical seam',x+seam_offset-.034,x+seam_offset+.034,front-.06,front,high+.1,top,zinc)
    box(skin,k+' | stack badge',x-1.05,x+1.05,front-.076,front,top-3.8,top-1.35,m,.025)
    label(skin,k,x,front-.09,top-2.58,1.75,True)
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
            box(h,u+' | seating rail',-34.02-dx,-20.74,edge,edge+.04,H,H+.04,m)
        box(h,u+' | skirt',-34.02-dx,-20.74,y-.838,y+.838,H+.04,H+.12,m,.02)
        loft(h,u+' | collector',rect(-34.02-dx,-20.74,y-.83,y+.83,H+.12),
             rect(a,b,y-.68,y+.68,11.36+lift),zinc,.036)
        box(h,u+' | neck',a,b,y-.68,y+.68,11.36+lift,low,m,.03)
        box(h,u+' | flange',a-.04,b+.04,y-.72,y+.72,11.51+lift,low,steel,.018)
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
     (-26-dx/2,2,6.1+dx),(.86,-1,.74),54+dx*2.8,1800,1560)
view(18,'Below the deck','plenum',[intake,base,side,valves,arrows],
     (-27.5-dx/2,-1.6,-9.7+deck_z),(.64,-1,1.24),32+dx,1520,1660)
view(19,'Air paths from above','flues',all_air+pairs+[gallery,secondary,frame],
     (-26-dx/2,1.5,0),(0,0,1),34+dx,1660,1660)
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
for z in ((1.58,) if annex else (1.36,-.94)):
    pts=[(-20.6,-11.77+a,z-b) for a,b in
         [(-.09,-.72),(.09,-.72),(.09,.19),(.32,.19),(0,.68),(-.32,.19),(-.09,.19)]]
    mesh(section_air,'Down to plenum',pts,[tuple(range(7))],deep if z>0 else white)
for y in units.values():
    for z in [pit+1.13,5.4+lift,10.8+lift]:
        arrow(section_air,-20.6,y,z,1.18 if z<deck_z else 1.42,white,True)
for y in (-8.6,-3.4,3.4):
    pts=[(-20.6,y+v,pit+.38+d) for v,d in
         [(-.69,-.08),(.20,-.08),(.20,-.23),(.69,0),(.20,.23),(.20,.08),(-.69,.08)]]
    mesh(section_air,'Common supply',pts,[tuple(range(7))],ice)
view(20,'Uncased flues','risers',[barrels,*ducts.values(),*hoods.values(),intake,base,valves,bundles,gallery],
     (-26-dx/2,2,5+dx),(1,-.42,.26),48+dx*2,1800,1710)
view(21,'Inlet section','section',[base,valves,bundles,section_air,*hoods.values(),*ducts.values(),barrels,skin],
     (-27,1.4,-3.85+deck_z/2),(1,0,0),32,1100)
view(22,'Gallery and crane','bridge',list(scenes[11].collection.children),
     (-26-dx/2,1,-1),(.40,-1,1.27),43+dx,1570)
view(23,'Site and stacks','stacks',list(scenes[10].collection.children),
     (-31-dx/2,-2,1),(-.37,1,.82),134+dx*2,1250,2050)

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
         (-26-dx/2,1.8,grade+10.65),(.94,-1,.6),45+dx,1480,1770)

if annex:
    loops=[bpy.data.collections['Loop '+k+' | insulated coolant'] for k in 'ABC']
    scenes[4].camera.data.ortho_scale=17.2
    scenes[15].camera.data.ortho_scale=43.
    scenes[15].camera.location+=Vector((2.5,-1.625,1.35))
    scenes[20].camera.location.z+=1.65
    pair_base=collection('Center pair | through floor')
    for a,b in [(wall_x,slot0),(slot1,deck_end)]:
        box(pair_base,'Center edge',a,b,-3.18,3.18,soffit,deck_top,deck)
    y1,y2=units['B1'],units['B2']
    for a,b in [(-3.18,y2-.65),(y2+.65,y1-.65),(y1+.65,3.18)]:
        box(pair_base,'Center slab',slot0,slot1,a,b,soffit,deck_top,deck)
    box(pair_base,'Aisle',right,-16.1,-3.18,3.18,-.4,0,deck)
    box(pair_base,'Plenum section',left,right,-3.18,3.18,pit-.20,pit,deep)
    for x in (left,right-.16):
        box(pair_base,'Plenum end',x,x+.16,-3.18,3.18,pit,soffit,aqua)
    for o in valves.objects:
        if o.name[:2] in ('B1','B2'):pair_base.objects.link(o)
    view(26,'Raised floor section','stands',[pairs[1],loops[1],pair_base,hoods['B'],ducts['B']],
         (-28.3,0,grade+6.85),(.38,-1,.19),31.0,1250,1880)
    view(27,'Pump and lower aisle','detail',[pairs[2],loops[2],gallery,base,side,valves],
         (-19.5,-6.8,grade+4.8),(.44,-1,.28),18,1310,1800)
    view(28,'Six generators on the annex floor','elevated',
         [*pairs,gallery,base,side,valves,secondary,*loops,*hoods.values(),*ducts.values(),barrels,skin,intake],
         (-28.6,0,grade+7.05),(.67,-1,.53),39,1430,1870)
    view(29,'45 m stack and gallery','tower',all_air+pairs+[gallery,secondary,*loops,frame],
         (-28,1.9,grade+19),(.78,-1,.43),61,1910,1680)
    # Dimension an isolated pair on its own view. Coordinates are relative to grade.
    dim=collection('Annex | side dimensions')
    dim_ink=paint('Dimensions','15354e')
    def note(text,x,z,size):
        f=bpy.data.curves.new(text,'FONT')
        f.body=text
        f.align_x='CENTER'
        f.align_y='CENTER'
        f.size=size
        f.materials.append(dim_ink)
        o=bpy.data.objects.new('Annex | '+text,f)
        dim.objects.link(o)
        o.location=(x,-5,grade+z)
        o.rotation_euler.x=math.pi/2
    def rule(x,z,X,Z):
        box(dim,'Dimension',min(x,X)-.013,max(x,X)+.013,-4.94,-4.92,min(z,Z)-.013,max(z,Z)+.013,dim_ink)
    start,end=ga.EAST-ga.LENGTH,ga.EAST
    z=deck_z+ga.HEIGHT
    rule(start,z+1,end,z+1)
    for x in (start,end):rule(x,z+.18,x,z+1.25)
    note(f'{ga.LENGTH:.2f} m',(start+end)/2,z+1.45,.55)
    rule(start-.8,deck_z,start-.8,z)
    for h in (deck_z,z):rule(start-1.02,h,start-.16,h)
    note(f'{ga.HEIGHT:.2f} m',start-2.1,(deck_z+z)/2,.53)
    note('Shared air plenum',(start+end)/2,.48,.60)
    rule(deck_end+.40,0,deck_end+.40,deck_z)
    for h in (0,deck_z):rule(deck_end+.08,h,deck_end+.65,h)
    note(f'+{deck_z:.2f} m',-18.25,1.06,.42)
    note('Pump aisle',-18.2,-1.02,.43)
    view(30,'Generator dimensions','dimensions',[pairs[1],pair_base,dim],
         (-29.2,0,grade+6.25),(0,-1,0),29.6,1120,1920)
    for s in scenes.values():
        s['scope']='Raised annex floor. 364 rows and three groups per unit. Tube banks shown as envelopes.'
elif lift:
    for i in (20,21,24):
        link(scenes[i],[supports,throats])
    link(scenes[18],[throats,supports])
    loops=[bpy.data.collections['Loop '+k+' | insulated coolant'] for k in 'ABC']
    pair_base=collection('Center pair | open floor')
    # Limit the isolated detail views to the two live floor openings.
    for a,b in [(-35,slot0),(slot1,-16.4)]:
        box(pair_base,'Center edge',a,b,-3.18,3.18,-.38,.02,deck)
    y1,y2=units['B1'],units['B2']
    for a,b in [(-3.18,y2-.65),(y2+.65,y1-.65),(y1+.65,3.18)]:
        box(pair_base,'Center slab',slot0,slot1,a,b,-.38,.02,deck)
    for c in (throats,supports,valves):
        for o in c.objects:
            if o.name[:2] in ('B1','B2'):
                pair_base.objects.link(o)
    view(26,'Elevated center pair','stands',
         [pairs[1],loops[1],pair_base,hoods['B']],
         (-26.3,0,grade+5.0),(.54,-1,.24),24.5,1360,1840)
    view(27,'Inlets and steel supports','detail',[pairs[1],loops[1],pair_base],
         (-24.6,-1,grade+1.76),(.47,-1,.16),10.8,1040,1840)
    view(28,'All six units','elevated',all_air+pairs+[gallery,secondary,*loops],
         (-26,0,grade+6.75),(.56,-1,.44),35,1420,1840)
    for s in scenes.values():
        s['scope']='Six elevated generator envelopes. Both air banks active. Arrangement only.'

def limits(o):
    pts=[o.matrix_world@Vector(p) for p in o.bound_box]
    return [(min(q),max(q)) for q in zip(*pts)]

def overlap(ab,cd):
    return all(min(b,d)-max(a,c)>.002 for (a,b),(c,d) in zip(ab,cd))

# Check new envelopes against retained equipment in both cutaway and shell scenes.
# The wall penetrations and slab slots are actual gaps in the envelope.
report={'units':'m','plenum_depth_below_slab':soffit-pit,'flue_x':xpos,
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
        if box_o[0][0]>-20 or box_o[0][1]<-35-dx or box_o[1][0]>17 or box_o[1][1]<-13:continue
        for added,ab in new.items():
            if not overlap(ab,box_o):continue
            report['overlaps'].append([i,added.name,o.name])
    if i==11:
        if annex:
            edges={o:limits(o) for o in gallery.objects if o.name.startswith((
                'Annex rail','Edge post','Annex stair','Deck edge','Edge beam','Deck between','Step nosing','Stair post'))}
            report['floor_and_rail_conflicts']=[]
            for g in [secondary,*loops]:
                for o in g.all_objects:
                    if o.type not in ('CURVE','MESH'):continue
                    ab=limits(o)
                    for edge,cd in edges.items():
                        if overlap(ab,cd):report['floor_and_rail_conflicts'].append((o.name,edge.name))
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
    assert report['Hoist vertical gap']>=5-lift
    if annex:
        report.update(bundle_rows=ga.ROWS,groups_across=3,annex_floor=deck_z,
                      generator_length=ga.LENGTH,heated_leg=ga.LEG,generator_height=ga.HEIGHT,
                      pump_rise=ga.PUMP_RISE,air_banks_per_generator=2,west_extension=dx)
        assert abs(max(elevation(o)[1] for o in barrels.objects)-stack_h)<1e-4
        assert abs(report['Hoist vertical gap']-3.994)<1e-4
        for u,y in units.items():
            o=bpy.data.objects[u+' | Heated zone']
            assert abs(elevation(o)[0]-1.422-deck_z)<1e-4
            assert abs(o.dimensions.z-ga.LEG)<1e-4 and abs(o.dimensions.x-ga.LENGTH)<1e-4
            assert abs(elevation(bpy.data.objects[u+' | Lower runs'])[0]-deck_z)<1e-4
            assert abs(elevation(valves.objects[u+' | open blade'])[1]-deck_z+.01)<1e-4
            assert abs(elevation(hoods[u[0]].objects[u+' | seating rail'])[0]-deck_z-ga.HEIGHT)<1e-4
    elif lift:
        report['generator_lift_m']=lift
        report['air_banks_per_generator']=2
        report['bundle_bottoms']={u:elevation(bpy.data.objects[u+' | Lower runs'])[0] for u in units}
        for u,y in units.items():
            bottom=report['bundle_bottoms'][u]
            assert abs(bottom-lift)<1e-4
            assert abs(elevation(throats.objects[u+' | inlet side'])[1]-bottom)<1e-4
            assert abs(elevation(supports.objects[u+' | seat'])[1]-bottom)<1e-4
            assert abs(elevation(bpy.data.objects[u+' | Heated zone'])[0]-lift-1.422)<1e-4
            assert abs(limits(valves.objects[u+' | open blade'])[1][0]-y+.035)<1e-4
        for o in supports.objects:
            for other in throats.objects:
                assert not overlap(limits(o),limits(other)),(o.name,other.name)
        assert abs(report['Hoist vertical gap']-4.009)<1e-4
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
    if lift:
        # Mark the floor datum and the bottom edge of the outermost bundle.
        y=9.38
        base_z=deck_z or lift
        for z in (0,base_z):
            box(section,'Base witness',-16,-15.98,y-.8,y+.20,z-.018,z+.018,ink)
        box(section,'Base height',-16,-15.98,y-.018,y+.018,0,base_z,ink)
        caption(f'{base_z:.2f} m',y+1.52,base_z/2,.56)
(out/'check.json').write_text(json.dumps(report,indent=2))
print('Air layout',str(report)[:1000],flush=True)
assert not report.get("floor_and_rail_conflicts") and not report['overlaps'], 'Review check.json for retained equipment conflicts'
initial=scenes[28 if annex else 26 if lift else 24 if raised else 17]
win.scene=initial
bpy.context.view_layer.update()
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active
            sp.use_local_camera=False
            sp.overlay.show_overlays=False
            sp.region_3d.view_location=(-27,1.55,grade+10.7) if raised else (-26,2,6.1)
            if lift:
                sp.region_3d.view_location=(-28.6,0,grade+7.05) if annex else (-26.3,0,grade+5.0)
                sp.region_3d.view_distance=20
            sp.region_3d.view_rotation=initial.camera.rotation_euler.to_quaternion()
            sp.region_3d.view_camera_zoom=0
            sp.region_3d.view_perspective='CAMERA'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(out/f'WISTR-{study}.blend'),compress=True,relative_remap=False)
views={17:'Gallery',18:'Underfloor',19:'Plan',20:'Open stack',21:'Section',22:'Crane',23:'Both stacks',1:'Plant cutaway',10:'Exterior',9:'Site'}
if raised:
    views={24:'Clearance',25:'Raised bridge',22:'Crane',10:'Exterior',**views}
if lift:
    views={26:'Center pair',27:'Supports',28:'Six units',24:'Clearance',21:'Section',14:'Steam and water',4:'Pump',**views}
if annex:
    views={28:'Six units',30:'Dimensions',26:'Floor section',27:'Pump aisle',29:'45 m stack',24:'Clearance',21:'Air path',
           14:'Steam and water',15:'Turbine ties',4:'Pump',**{i:k for i,k in views.items() if i not in (26,27,28,21)}}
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
if lift:
    html=html.replace(src.name,f'WISTR-{study}.blend')
    html=html.replace('Raised gallery crane','Elevated steam generators').replace('clearance.png','stands.png')
    html=html.replace(f'Crane and roof raised {rise:.2f} m','Six units raised 1 m · Both air banks open')
    html=html.replace('Static dimensions','Stack lip 35 m')
if annex:
    html=html.replace('Elevated steam generators','Long bundles on the raised annex floor').replace('stands.png','elevated.png')
    html=html.replace('Six units raised 1 m','Six 17.96 m bundles · Floor +2.10 m').replace('Stack lip 35 m','Stack lip 45 m')
assert f'WISTR-{study}.blend' in html
for i in views:
    assert (out/(Path(scenes[i].render.filepath).stem+'.png')).is_file()
(out/'index.html').write_text(html)
