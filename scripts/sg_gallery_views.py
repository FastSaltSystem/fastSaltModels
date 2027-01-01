"""Support and service views derived from the complete gallery."""
import bpy
from mathutils import Vector
from sg_components import clone, group, instance, block
from sg_row import stations


def cutaways(view,rows,cx,z0,place,installed,whole):
    col=bpy.data.collections.__getitem__
    def bounds(o):
        return [(min(a),max(a)) for a in zip(*(o.matrix_basis@v.co for v in o.data.vertices))]
    row=place
    full=col('Frame | all six banks')
    steel=col('Frame | posts and girders')
    frame=col('Frame | three longitudinal I beams')
    legs=col('Frame | plenum posts and shoes')
    lip=col('Air | edge seals and end returns')
    longitudinal=col('Frame | end bracing')
    cross=col('Frame | center X braces')
    unit=col('Source | five-section module')
    bank=col('X2 | Generator with headers and covers')
    deck2=col('Access | retained aisles and pipe seats')
    plenum=col('Annex | shared air plenum')
    allframes=col('Gallery | six open frames')
    sample=group('Section | three modules')
    half=11.75
    concrete=next(o.active_material for o in deck2.objects if o.name.startswith('Retained deck strip'))
    shoe=next(o.active_material for o in legs.objects if o.name.endswith(' | shoe'))
    def midpoint(o):return Vector([sum(a)/2 for a in bounds(o)])
    stub=group('Module | below the bundle')
    for c in unit.children:
        if c.name[:2] in ('01','02','03','04','05','07','10','11','12'):stub.children.link(c)
    stub.children.link(col('D096 | Welded secondary and removable lower salt covers'))
    lower=group('Bank | below the bundle')
    for c in bank.children_recursive:
        if c.name.startswith(('V1 |','V2 |','V3 |')):lower.children.link(c)
    for j,q in enumerate(stations):
        instance(lower,'Lower module %02d'%(j+1),stub,(0,q,0))
    # In the detail views hide the upper tube sheets and blind ends as well as the tubes.
    for c in list(stub.children):
        if c.name.startswith(('01 |','11 |')):
            stub.children.unlink(c)
            for o in c.objects:
                if bounds(o)[2][1]<1:stub.objects.link(o)
    # Short local cutaway of the first three modules. Retain the first two bearings.
    short=group('Detail | three-module section')
    for g in [frame,legs]:
        for o in g.objects:
            low,high=bounds(o)[1]
            if low>=-4.72:continue
            if high<=-4.72:
                short.objects.link(o)
            else:
                (l,r),_,(a,b)=bounds(o)
                block(short,'Section | '+o.name,l,r,low,-4.72,a,b,o.active_material,.002)
    for g in (longitudinal,cross,col('Frame | top ties'),col('Frame | transverse crosses')):
        for o in g.objects:
            if bounds(o)[1][1]<-4.72:short.objects.link(o)
    assert len(short.objects)==99
    def copies(n,c,keys):
        g=group(n)
        for tag in keys:row(g,tag+' | '+n,c,rows[tag])
        return g
    allbases=copies('Gallery | lower pressure parts',lower,rows)
    allsteel=copies('Gallery | all steelwork',steel,rows)
    one=copies('Detail | one frame',steel,['C2'])
    closure=copies('Detail | one skirt',lip,['C2'])
    basepart=copies('Detail | one bank',lower,['C2'])
    pipe=col('C2 | steam and feedwater')
    basis=col('Module | below the bundle')
    for j,y in enumerate([-10.62,-8.26,-5.90]):
        instance(sample,'Visible base '+str(j+1),basis,(0,y,0))
    detail=copies('Detail | cut beams',short,['C2'])
    sliceFloor=group('Detail | plenum floor section')
    block(sliceFloor,'Lower slab',cx+4.72,cx+11.80,-17.7,-14.3,-9.9,-9.70,shoe,.012)
    sectionDeck=group('Detail | retained side decks')
    for sign in (-1,1):
        a,b=sorted([-16+sign*1.25,-16+sign*2.5])
        block(sectionDeck,'Side slab',cx-half,cx+half,a,b,-7.4,-7,concrete,.007)
    visible=copies('Detail | three bases',sample,['C2'])
    inlet=[col('SG air | Three supply fans'),col('SG air | South louvres')]
    bottom=[col(tag+' | steam and feedwater') for tag in rows]
    point=(cx+8.24,-16,-7.74)
    view('01 | Support under one generator','framing',[detail,visible,sliceFloor],point,(1,-1,.41),8.8,1520)
    view('02 | Three lines of posts','bank',[one,basepart,pipe,sectionDeck],(cx,-16,-6.6),(.54,-1,.28),24.9,1130)
    view('03 | Air inlet and beams','end',[one,visible,closure,sliceFloor,sectionDeck],(cx,-16,-7.83),(1,0,0),6.1,1500)
    view('05 | Open manifold inlets','after',[one,closure,basepart,pipe,sectionDeck],(cx-1.18,-16,-7),(0,-.018,-1),4.65,1520)
    view('07 | Six support frames','six',[allsteel,plenum]+inlet,(cx,-1.5,-8.25),(.93,-.6,.82),54,1510)
    view('08 | Plenum cutaway','plenum',[allframes,deck2,allbases]+bottom+inlet,(cx,0,-7),(.97,-.46,-.52),57,1400)
    view('09 | Inside the plenum','inside',[allframes,deck2,allbases,plenum]+inlet+bottom,(cx,0,-8),(1,-1,0),54,1320)
    inside=bpy.data.scenes["09 | Inside the plenum"].camera
    inside.data.type='PERSP'
    inside.data.lens=19
    inside.data.clip_start=.01
    inside.location=Vector((cx+9.60,-19.4,-8.72))
    inside.rotation_euler=(Vector((cx+4,-12.7,-7.68))-inside.location).to_track_quat('-Z','Y').to_euler()

    view('10 | Installed gallery','installed',installed,(-38,0,1),(-.82,-.62,.54),69,1480)
    view('11 | Full installation','site',whole,(-44,1,2),(-.2,-1,.7),174)
    # Pull away the outrigger lines for a direct look at the center connections.
    cut=group('Detail | center line only')
    for o in short.objects:
        if 'Central' in o.name or o.name in cross.objects:cut.objects.link(o)
    view('04 | Center girder detail','center',[cut],(0,-8.57,-2.10),(.99,-.30,.25),7.92,1180)
    center=group('Detail | full center girder')
    for obj in list(frame.objects)+list(legs.objects):
        if obj.name.startswith('Central'):center.objects.link(obj)
    center.children.link(cross)
    view('06 | Both center crosses','long',[center],(0,0,-2.1),(1,-.12,.28),25.6,590)
    view('12 | Longitudinal bracing','steel',[col('Detail | one frame')],
         (cx,-16,-8.35),(.24,-1,.36),25.6,620)
    detail=group('Detail | girder and post profiles')
    for part in ['foot','web','head']:
        ob=frame.objects['Central | '+part]
        (l,r),_,(a,b)=bounds(ob)
        block(detail,'Web sample | '+part,l-.14,r-.14,-.14,.14,a+1.29,b+1.29,ob.active_material,.001)
    ob=legs.objects['Central 01 | post']
    sample=clone(detail,ob,name='Post sample | open end')
    sample.scale.z=.36/(bounds(ob)[2][1]-bounds(ob)[2][0])
    sample.location=(.26-midpoint(ob).x,-midpoint(ob).y,-bounds(ob)[2][0]*sample.scale.z)
    view('13 | Center web and post wall','profiles',[detail],(.01,0,.24),(.35,-1,.67),1.12,1500)
    # Isolate the first two stations so the new horizontal ties can be seen together.
    pair=group('Detail | Two transverse frames')
    for o in short.objects:
        if o.name in longitudinal.objects or o.name in col('Frame | center X braces').objects:continue
        pair.objects.link(o)
    view('14 | End and interior rows','rows',[pair],(0,-8.27,-2.10),(.99,1,-.34),7.8,1320)
    # Show the new members and post seats looking up from the plenum.
    view('15 | Top ties below seats','seats',[pair],(0,-7.12,-1.33),(.41,1,-.54),3.73,1320)
