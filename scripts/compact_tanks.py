"""Optional reduced-height tank study for build_tank_air.py. All dimensions in m."""
import math
from mathutils import Matrix, Vector

# U-M, Core Design Evolution of WISTR, Table 47 (printed p. 121).
REGION_L = (1435, 2187, 3184, 3254, 3191, 5273)
EXTRA = .25


# Drawing allowances, no neutronic specification.
PLATE = .010
INSET = .015
TALL = 1.30

def narrow_layout(ri, height, paired, bores):
    # Preserve net capacity. Four flat linings, one on each divider face.
    a = math.radians(44-1.2)/2
    b = 4*PLATE*(height-2*INSET)/height
    target = sum(paired)*(1+EXTRA)/height + 3*bores
    # a*(ro**2-ri**2) - b*(ro-ri-2*inset) = target
    c = b*(ri+2*INSET)-a*ri**2-target
    return (b+math.sqrt(b*b-4*a*c))/(2*a)


def narrow_shell(get, objects, tk, row, study, ro, top, tall=False):
    import bmesh
    # Shorten only the outer edges of the end walls, floor, and lid.
    delta = ro+.028-study['tank_outer_m']
    mid = math.radians(row['start_deg']+22)
    vector = Vector((math.cos(mid),math.sin(mid),0))
    for key in ('outer','lid','floor','edge0','edge1',*(f'partition{i}' for i in range(4)),
                *(f'band{i}' for i in range(4))):
        obj = get(key)
        for v in obj.data.vertices:
            r = v.co.xy.length
            if r>study['tank_outer_m']-.05:
                v.co.x *= 1+delta/r
                v.co.y *= 1+delta/r
        obj.data.update()
    get('badge').data.transform(Matrix.Translation(delta*vector))
    if tk+'.tag' in objects:
        get('tag').location += delta*vector
    get('outer')['gross_m3'] *= ((ro+.028)**2-study['tank_inner_m']**2)/(
        study['tank_outer_m']**2-study['tank_inner_m']**2)

    def offset(deg,dr):
        a=math.radians(deg)
        return dr*Vector((math.cos(a),math.sin(a),0))

    def tail(o, pivot, limit, dr):
        # Keep the old through-wall / tee locations, lean only the free drop.
        bm=bmesh.new()
        bm.from_mesh(o.data)
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
            plane_co=(0,0,pivot),plane_no=(0,0,1),dist=1e-6)
        for v in bm.verts:
            v.co+=dr*max(0,min(1,(pivot-v.co.z)/(pivot-limit)))
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()

    if tall:
        from tall_tanks import connections
        connections(get,objects,row,top,tail)
        return
    rack_dir = row['start_deg']+(6.4 if row['sector']%2 else 38.6)
    dg = offset(rack_dir,-.45)
    get('gas_rack').data.transform(Matrix.Translation(dg))
    for key in ('pressure','surge','offgas'):
        tail(get(key),-2.4,top+.23,dg)
        get(key+'.union').data.transform(Matrix.Translation(dg))
    fa = offset(row['end_deg']-(7 if row['sector']%2 else 11),-.43)
    for key in ('FA.branch','FA.branch.electric_trace','FA.cladding','FA.insulation'):
        tail(get(key),-4.2,top,fa)
    get('FA.socket').data.transform(Matrix.Translation(fa))
    db = offset(row['entry_deg'],-.43)
    tail(get('heated_bundle'),-4.2,top,db)
    for j in range(3):
        ix = f"{(row['sector']-1)*3+j+1:02}"
        for tag in ('F-FM-'+ix,'G-FM-C'+ix):
            tail(objects[tag],-4.2,top,db)
            objects[tag+'.port'].data.transform(Matrix.Translation(db))
            if 'length_m' in objects[tag]:
                objects[tag]['length_m']+=math.hypot(-4.2-top,db.length)-(-4.2-top)
        objects['G-FM-C'+ix+'.stub'].data.transform(Matrix.Translation(db))
        # Shift complete circular sections of the three interior drops.
        drop=objects['F-FM-'+ix+'.drop']
        tip=objects['F-FM-'+ix+'.end']
        lane=4.08+j*.065
        new_lane=3.87+j*.065
        for k in range(0,len(drop.data.vertices),96):
            ring=drop.data.vertices[k:k+96]
            center=sum((v.co for v in ring),Vector())/96
            r=center.xy.length
            t=max(0,min(1,(r-lane)/(4.515-lane)))
            if center.z>top-.1: t=1
            d=Vector((center.x/r,center.y/r,0))*(new_lane-lane)*(1-t)+db*t
            for v in ring:
                v.co+=d
        drop.data.update()
        tip.data.transform(Matrix.Translation(offset(row['start_deg']+(j+.5)*44/3,new_lane-lane)))


def resize(building, study, tube_r, narrow=False, tall=False):
    old_top, base = study['top_m'], study['bottom_m']
    ri, ro = study['tank_inner_m'] + .030, study['tank_outer_m'] - .028
    paired = [sum(REGION_L[i:i+2])/6000 for i in (0, 2, 4)]
    bores = 4*math.pi*tube_r**2
    if narrow:
        height = TALL-.040-.052
        if tall:
            from tall_tanks import HEIGHT
            height=HEIGHT-.040-.052
        ro = narrow_layout(ri,height,paired,bores)
    per_deg = math.pi*(ro**2-ri**2)/360
    if not narrow:
        height = sum(paired)*(1+EXTRA)/((44-1.2)*per_deg - 3*bores)
    panel_volume = PLATE*(ro-ri-2*INSET)*(height-2*INSET) if narrow else 0.
    top = base+.040+height+.052
    shift = top-old_top
    edges = [0.]
    bays = []
    for i, v in enumerate(paired):
        deduct = panel_volume*(1,2,1)[i]
        arc = ((v*(1+EXTRA)+deduct)/height+bores)/per_deg
        lo = edges[-1]+.2
        edges.append(lo+arc+.2)
        bays.append(dict(pair=f'R{2*i+1}/R{2*i+2}',inventory_m3=v,
                         after_tubes_m3=(arc*per_deg-bores)*height-deduct,
                         plate_displacement_m3=deduct,
                         cooling_tube_displacement_m3=bores*height,
                         start_deg=lo, end_deg=lo+arc))
    assert abs(edges[-1]-44)<1e-6
    print('TANK HEIGHT',top-base,'PARTITIONS',edges,flush=True)

    def move(o, dz):
        o.data.transform(Matrix.Translation((0,0,dz)))

    def change_end(o, z, dz):
        vs = [v for v in o.data.vertices if abs(v.co.z-z)<.001]
        assert vs, o.name
        for v in vs:
            v.co.z += dz
        o.data.update()

    objects = building.objects
    for row in study['tanks']:
        tk = row['tank']
        def get(key):
            return objects[tk+'.'+key]
        assert abs(row['end_deg']-row['start_deg']-44)<1e-5
        # Preserve wall thickness and bottom datum. Rotate radial dividers.
        move(get('lid'),shift)
        for key in ('outer','back','edge0','edge1',*(f'partition{i}' for i in range(4))):
            change_end(get(key),old_top-(.05 if key.startswith('edge') else .052),shift)
        for i in (1,2):
            get('partition'+str(i)).data.transform(
                Matrix.Rotation(math.radians(edges[i]-44*i/3),4,'Z'))
        shell = get('outer')
        shell['gross_m3'] = row['gross_m3']*(top-base)/(old_top-base)
        shell['approx_m3_after_tubes'] = sum(paired)*(1+EXTRA)
        for i, z in enumerate((.11,1.47,2.93,old_top-base-.13)):
            move(get(f'band{i}'),.10+(top-base-.20)*i/3-z)
        move(get('badge'),top-.5*(top-base)-old_top+.65)
        if tk+'.tag' in objects:
            get('tag').location.z=top-.5*(top-base)
        for i,bay in enumerate(bays):
            az = .5*(edges[i]+edges[i+1])
            rot = Matrix.Rotation(math.radians(az-(i+.5)*44/3),4,'Z')
            panel = get(f'bay{i}')
            panel.data.transform(rot)
            if i==0:
                theta=math.radians(az+row['start_deg'])
                t=Vector((-math.sin(theta),math.cos(theta),0))
                for v in panel.data.vertices:
                    v.co -= .42*t.dot(v.co)*t
            move(panel,shift+.95-.32)
            if tk+f'.pair{i}' in objects:
                lab=get(f'pair{i}')
                lab.matrix_world=rot@lab.matrix_world
                lab.location.z=top-.32
                if i==0: lab.data.size=.11
        for obj in objects:
            if obj.name.startswith(tk+'.mount'):
                upper = obj.name.split('.')[1][-1]=='1'
                move(obj,(top-.23-(old_top-.49)) if upper else .23-.45)
        # Extend only the vertical tails. Retain the existing split and return tee.
        move(get('gas_rack'),shift)
        for gas in ('pressure','surge','offgas'):
            change_end(get(gas),old_top+.23,shift)
            move(get(gas+'.union'),shift)
        for key in ('heated_bundle','FA.branch','FA.branch.electric_trace','FA.cladding','FA.insulation'):
            change_end(get(key),old_top,shift)
        move(get('FA.socket'),shift)
        for j in range(3):
            index = f"{(row['sector']-1)*3+j+1:02}"
            for tag in ('F-FM-'+index,'G-FM-C'+index):
                pipe = objects[tag]
                change_end(pipe,old_top,shift)
                if 'length_m' in pipe: pipe['length_m']-=shift
                move(objects[tag+'.port'],shift)
            move(objects['G-FM-C'+index+'.stub'],shift)
            drop=objects['F-FM-'+index+'.drop']
            for v in drop.data.vertices:
                if v.co.z>base+.15: v.co.z+=shift
            drop.data.update()
            tip=objects['F-FM-'+index+'.end']
            p=sum((v.co for v in tip.data.vertices),Vector())/len(tip.data.vertices)
            angle=(math.degrees(math.atan2(p.y,p.x))-row['start_deg'])%360
            assert bays[j]['start_deg']<angle<bays[j]['end_deg']
        if narrow:
            narrow_shell(get,objects,tk,row,study,ro,top,tall)
    return dict(tank_outer_m=ro+.028,radial_width_m=ro+.028-study['tank_inner_m'],
                plate_thickness_m=PLATE if narrow else 0.,outer_height_m=top-base,top_m=top,bottom_m=base,
                net_height_m=height,bays=bays,extra_fraction=EXTRA,
                basis='UM Table 47, six equal sectors. Walls, air tubes and modeled full plate envelopes deducted. Small fittings and internal service lines excluded.')
