"""Optional enlarged bottom turn for the two-baffle Blender study."""
import math
import bmesh
from mathutils import Vector as V, Matrix
from contoured_baffle import boolean, axis

FLOOR=-8.994
LOWER=-8.664
UPPER=-8.652
RADIUS=1.0
Z=V((0,0,1))

def cylinder(radius,z,height):
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,cap_ends=True,segments=256,radius1=radius,radius2=radius,
        depth=height,matrix=Matrix.Translation(Z*z))
    return bm

def revise(scene, *, recess=True):
    supports,slab=seat_structure(scene,recess=recess)
    return lower_turn(scene),supports,slab


def seat_structure(scene, *, recess=False):
    objects=scene.objects
    floor=objects['reactor.well.floor']
    slab=objects['building.structure.lower_slab'] if recess else None
    # Keep the same 300 mm well floor. Seat it in a local recess in the slab.
    floor.data.transform(Matrix.Translation(Z*(-.194)))
    if recess:
        boolean(scene,slab,cylinder(5.503,FLOOR-.300+.26,.52))
    supports=[]
    for ob in objects:
        if ob.type!='MESH' or not ob.name.startswith(('reactor.vessel_support_','reactor.vessel_absorber_support_')):
            continue
        supports.append(ob)
        # Move the two rows by their centers so round holes stay round.
        for v in ob.data.vertices:
            z=v.co.z
            if abs(z+8.8)<1e-5:
                v.co.z=FLOOR
            elif ob.name.endswith('perforated_sheet') and z < -8.421:
                row=1 if z < -8.61 else 2
                v.co.z-=.194*(1-row/3)
        ob.data.update()
    assert len(supports)==30
    return supports,slab


def lower_turn(scene):
    plate=scene.objects['reactor.baffle.floor_sheet']
    steel=scene.objects['reactor.baffle.vertical_sheet']
    # Keep the existing drain sleeve and locally jog the sheet over its bend.
    # Use three planar ramps around the flat. Divide triangles before moving
    # their corners so long faces cannot lift unrelated parts of the floor.
    u=axis(45)
    t=Z.cross(u)
    def lift(p):
        return .084*max(0,min(1,(p.dot(u)-2.64)/.08,(.21-abs(p.dot(t)))/.08))
    boolean(scene,plate,cylinder(RADIUS,-8.57,.35))
    bm=bmesh.new()
    bm.from_mesh(plate.data)
    for normal,offset in [(u,2.64),(u,2.72),(t,.21),(t,.13),(-t,.21),(-t,.13),
                          (u+t,2.85),(u-t,2.85)]:
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=normal*(offset/normal.length_squared),plane_no=normal,dist=1e-6)
    for v in bm.verts:
        v.co.z-=.084-lift(v.co)
    bm.to_mesh(plate.data)
    bm.free()
    plate.data.update()
    for v in steel.data.vertices:
        if v.co.z < -8.579:
            v.co.z=LOWER+lift(v.co)
    steel.data.update()
    return plate

def check(scene,parts,tree,watertight):
    plate,supports,slab=parts
    objects=scene.objects
    floor=objects['reactor.well.floor']
    steel=objects['reactor.baffle.vertical_sheet']
    bottom=objects['reactor.vessel.bottom_plate']
    def limits(ob):
        zs=[(ob.matrix_world@v.co).z for v in ob.data.vertices]
        return min(zs),max(zs)
    def ray(ob,x,y0,z0,direction):
        hit,p,*_=ob.ray_cast(axis(x)*y0+Z*z0,direction)
        assert hit,(ob.name,x,y0)
        return p.z
    for ob in [plate,steel,slab,floor]:
        assert watertight(ob),ob.name
    assert abs(ray(slab,20,2.,-8.,-Z)-limits(floor)[0])<1e-5
    assert abs(ray(slab,20,5.65,-8.,-Z)+9.1)<1e-5
    assert abs(limits(floor)[1]-FLOOR)<1e-5
    for ob in supports:
        if not ob.name.endswith('bearing_lip'):
            assert abs(limits(ob)[0]-FLOOR)<1e-5
    for angle in range(360):
        assert not plate.ray_cast(axis(angle)*.999-8.35*Z,-Z)[0]
    for angle in range(8,360,15):
        assert abs(ray(plate,angle,1.002,-8.3,-Z)-UPPER)<1e-5
        for r in [1.3,2.4,3.3]:
            assert abs(ray(plate,angle,r,-8.3,-Z)-UPPER)<1e-5
            assert abs(ray(plate,angle,r,-8.95,Z)-LOWER)<1e-5
    assert abs(limits(bottom)[0]-UPPER-.252)<1e-5
    assert abs(LOWER-limits(floor)[1]-.33)<1e-5
    drains=[ob for ob in objects if ob.type=='MESH' and
            ob.name.startswith('connections.coolant_transfer.reactor_to_pump.')]
    assert len(drains)==2
    for ob in [plate,steel]:
        tr=tree(ob)
        check_objects=drains+supports if ob==plate else drains
        for other in check_objects:
            assert not tr.overlap(tree(other)),(ob.name,other.name)
    return dict(upper_gap_mm=252,lower_gap_mm=330,divider_mm=12,opening_mm=2000,
        well_floor_z_m=FLOOR,slab_recess_mm=194,support_height_mm=594,
        opening_rays=360,radial_samples=72,drain_clearance='local rise of 84 mm at 45 degrees',
        scope='Mesh and nominal gap checks only. Supports cross the nominal opening.')

def detail_views(objects,changes,review,setup,clipped,text,arrow,stroke,navy,muted,blue,hot,edge):
    plate,supports,slab=changes
    floor=objects['reactor.well.floor']
    steel=objects['reactor.baffle.vertical_sheet']
    wall=objects['reactor.well.wall']
    outer=objects['reactor.baffle.outer_sheet']
    bottom=objects['reactor.vessel.bottom_plate']
    shell=objects['reactor.vessel.wall']
    front=axis(111)
    right=Z.cross(front)
    def clip(items,planes):
        return [part for obj in items if (part:=clipped(obj,planes))]
    pieces=clip([floor,plate,steel,outer,wall,bottom,shell]+supports,[(front,0),(Z,-7.97)])
    low=setup(review('50   Air | bottom turn',pieces),'turn',(0,0,-8.62),front+Z*.123,11.78)
    low.render.resolution_y=800
    text(low,-5.39,2.37,'Air passages beneath the vessel',.373,navy,'LEFT')
    text(low,-5.39,1.95,'Air moves inward below the divider and outward above it.',.205,muted,'LEFT')
    def p(x,z):
        return x*right+Z*z+front*.04
    for side in (-1,1):
        def flow(coords,col):
            arrow(low,[p(side*x,z) for x,z in coords],col,.024,.142)
        flow([(3.92,-8.829),(2.60,-8.829)],blue)
        flow([(2.47,-8.829),(1.10,-8.829)],blue)
        flow([(.96,-8.829),(.48,-8.829),(.33,-8.77),(.30,-8.719),(.30,-8.534)],blue)
        flow([(.44,-8.526),(1.70,-8.526)],hot)
        flow([(1.85,-8.526),(3.18,-8.526)],hot)
        stroke(low,'Divider cut',[p(side*1.,-8.658),p(side*4.15,-8.658)],edge,.013)
    def rule(a,b,c=navy,width=.007):
        ob=stroke(low,'Dimension',[(x,y,-.74) for x,y in (a,b)],c,width)
        ob.parent=low.camera
    for sign in (-1,1):
        rule((sign,-.75),(sign,-1.29))
        rule((sign,-1.18),(sign*.878,-1.127))
        rule((sign,-1.18),(sign*.878,-1.233))
    rule((-1,-1.18),(1,-1.18))
    text(low,0,-1.59,'2.00 m opening',.238)
    for x,y,a,b,c in [(-3.32,-.21,'330 mm','Lower passage',blue),(3.32,.10,'252 mm','Upper passage',hot)]:
        rule((x,y),(x,-1.21),c,.012)
        text(low,x,-1.59,a,.272,navy)
        text(low,x,-1.94,b,.177,muted)
    text(low,0,-2.51,'The 12 mm divider sits 84 mm lower. The well floor sits 194 mm lower.',.192,muted)
    # Expose the full opening and passage of the six support webs through it.
    front=axis(108)
    context=clip([wall,steel,outer],[(front,-.46),(Z,-7.85)])
    top=setup(review('51   Air | opening and supports',[plate,floor,*supports,*context]),
              'opening',(0,0,-8.41),front+Z*1.13,15.85)
    text(top,-7.20,5.68,'The 2 m opening in the bottom baffle',.448,navy,'LEFT')
    text(top,-7.20,5.10,'Vessel and tanks hidden to show the floor, pedestals and radial supports.',.277,muted,'LEFT')
    text(top,-7.20,-5.68,'The six radial supports continue across the opening. Blue arrows show incoming air.',.254,muted,'LEFT')
    for a in range(15,360,60):
        u=axis(a)
        arrow(top,[u*.62-Z*8.86,u*.62-Z*8.10],blue,.033,.15)
        arrow(top,[u*1.19-Z*8.524,u*3.13-Z*8.524],hot,.035,.22)
    for sc in [low,top]:
        for ob in sc.objects:
            if ob.parent==sc.camera:ob.hide_set(False)
    return [low,top]
