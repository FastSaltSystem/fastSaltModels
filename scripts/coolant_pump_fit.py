"""Installed pump hardware and nozzle jacket previously fitted in build_gallery_pumps."""
import bmesh
import bpy
from math import pi
from mathutils import Vector, Matrix
from plant_geometry import group
from pump_row import circulation_source
CIRC = circulation_source().load()
nozzle_radius = CIRC.main/2 + .05
jacket_allowance = CIRC.wall + CIRC.cold_cover - .05

features={'Zirconia spacer ':CIRC.spacer_count, f'M{CIRC.stud_mm:g} stud ':CIRC.spacer_count,
          'Belleville ':4*CIRC.spacer_count, 'Radial guide ':4,
          'Cooling fin ':96,'Pedestal rib':12,'Insulation infill':2}


def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]


def cartridge(src):
    with bpy.data.libraries.load(str(src/'salt-pump/WISTR-mixed-flow-pump.blend'), link=False) as (f,t):
        t.scenes=['02 | Complete drive and casing']
    unit=group('Mixed-flow cartridge | complete pump')
    for o in t.scenes[0].objects:
        if o.type=='MESH':
            assert o.parent is None
            unit.objects.link(o)
    bpy.data.scenes.remove(t.scenes[0])
    # Leave extra space beside the side nozzle on the lower flange. Move
    # each washer and head together, only in this installed copy.
    shifted=[]
    for o in unit.objects:
        if not o.name.startswith(('Washer','Hex head')):continue
        x,y,z=[sum(b)/2 for b in bounds(o)]
        if x>CIRC.outlet_reach_m and abs(y)<.15 and z<-.73:
            o.data=o.data.copy()
            o.data.transform(Matrix.Rotation((1 if y>0 else -1)*pi/32,4,'Z'))
            o['nozzle_clearance'] = True
            shifted.append(o.name)
    assert len(shifted)==4,shifted
    # Require the complete insulated thermal-break assembly, not the old envelope.
    for prefix,count in features.items():
        actual=sum(o.name.startswith(prefix) for o in unit.objects)
        assert actual==count,(prefix,actual,'Rebuild the standalone pump before the gallery')
    return unit


def fit_discharge(cold, center):
    # The old full-radius discharge jacket ran inside the flange and cover bolts.
    # Taper ONLY the cladding envelope at the nozzle. Preserve all ring centers.
    verts=cold.data.vertices
    assert len(verts)%64==0
    for end in range(len(verts),0,-64):
        ring=verts[end-64:end]
        # Sum in double precision so tapering preserves the discharge plane.
        mid=Vector(tuple(sum(v.co[axis] for v in ring)/len(ring) for axis in range(3)))
        distance=(cold.matrix_world@mid-(center+Vector((CIRC.outlet_reach_m,0,0)))).length
        if end==len(verts):assert distance<1e-4
        if distance>=.9:break
        for v in ring:
            v.co=mid+(v.co-mid).normalized()*(nozzle_radius+jacket_allowance*max(0,distance-.26)/.64)
    # Insert a short straight bare neck where the last sweep interval would
    # otherwise interpolate the insulation across the projecting bolt heads.
    bm=bmesh.new()
    bm.from_mesh(cold.data)
    bm.verts.ensure_lookup_table()
    pairs=[(bm.verts[-64+k],bm.verts[-128+k]) for k in range(64)]
    for a,b in pairs:
        assert b.co.x-a.co.x>.28
        edge,mid=bmesh.utils.edge_split(bm.edges.get((a,b)),a,.5)
        mid.co=a.co+Vector((.28,0,0))
    bm.to_mesh(cold.data)
    bm.free()
    cold.data.update()
    cold['nozzle_jacket']=f'Taper to {2*nozzle_radius:g} m OD at pump'


def supports(pumps, centers):
    """Rebuild the open frames on the same local datum as the D-096 support study."""
    from plant_geometry import geom, mat
    steel = mat('Pump steel', '657888')
    concrete = mat('Concrete edge', '758593')
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    shared = {}
    for i, k in enumerate('ABC'):
        px, py, pz = centers[k]
        pad = geom(pumps, k+' | pump pad.001',
                   [(x*1.705, y*1.875, z) for z in (-.0425, .0425)
                    for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))],
                   [(3,2,1,0), *faces[1:]], concrete)
        pad.data.name = k+' | pump pad'
        pad.location = (px, py, -9.052)
        edge = pad.modifiers.new('Soft edges', 'BEVEL')
        edge.width, edge.segments = .03, 3

        def beam(name, suffix, xs, ys, zs, lift=0, shift=0, copy=2):
            # Earlier frame study used a common origin (-13, 6) facing -X.
            # Preserve local mesh axes, shared stock and IDs in the installed file.
            data_name = f'equipment.coolant_pump_1.{name}.{copy:03}'
            obj_name = f'P-{k} | {name}.{suffix:03}'
            if data_name in shared:
                ob = bpy.data.objects.new(obj_name, shared[data_name])
                pumps.objects.link(ob)
            else:
                verts = [(xs[a],ys[b],z) for z in zs for a,b in ((1,1),(0,1),(0,0),(1,0))]
                ob = geom(pumps, obj_name, verts, faces, steel)
                ob.data.name = data_name
                shared[data_name] = ob.data
            ob.location = (px+13+shift, py-6, lift)

        # D-096 jacket clearances. The outward tie sits 480 mm below the rails.
        rise = pz+4.59
        beam_z = (float32(-4.59)-1.15, float32(-4.59)-.90)
        for side in (-1,1):
            for row in (-1,1):
                end = f'{side}.-1' if row < 0 else str(side)
                num = 1 if row < 0 else 2
                x, y = -13-side, 6-row*1.5
                shift = .18 if side < 0 else 0
                beam('support.column'+end, num, (x-.1,x+.1), (y-.1,y+.1),
                     (-9.1,pz-1.15), shift=shift, copy=(3-num,5,6)[i])
                foot = float32(float32(-4.59)+float32(-4.47))
                beam('support.foot'+end, num, (x-.15,x+.15), (y-.15,y+.15),
                     (foot-.04,foot+.04), shift=shift, copy=3-num)
            y = 6-side*1.5
            beam(f'support.beam_x{side}', 1, (-14.345,float32(-11.655)+.18),
                 (y-.10,y+.10), beam_z, rise, copy=(1,3,4)[i])
            x = -13-side*1.245
            if side < 0:
                beam('support.beam_y-1', 1, (float32(x-.1)+.04,float32(x+.1)+.04),
                     (float32(4.6)-.12,float32(7.4)+.12), beam_z, rise-.48, copy=(1,3,4)[i])
            else:
                beam('support.beam_y1', 1, (x-.10,x+.10), (4.6,7.4), beam_z, rise)
            y = 6-side*1.27
            beam(f'casing_bearer{side}', 1, (-14.145,-11.855), (y-.1,y+.1), beam_z, rise)


def float32(x):
    return Vector((x,0,0)).x
