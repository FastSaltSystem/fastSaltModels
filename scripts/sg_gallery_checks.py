"""Shared D-096 gallery interface, withdrawal and tool approach checks."""
import json
import math
import bpy
from mathutils import Matrix, Vector
from sg_bank_geometry import compare, installed_geometry

def check_gallery(out,bank_geometry):
    D=bpy.data
    C=D.collections
    win=bpy.context.window
    tags='A1 A2 B1 B2 C1 C2'.split()
    banks=[D.objects[t+' bank'] for t in tags]
    unit=C['Source | five-section module']
    gas=C['Gas | six collector connections']
    lower=C['D096 | Welded secondary and removable lower salt covers']
    upper=C['D096 | Upper salt covers and side collector']
    repeats=C['A | Ten complete modules']
    header=upper.children['J | Fixed side header and saddles']
    def bounds(obj):
        return [(min(a), max(a)) for a in zip(*(obj.matrix_basis @ v.co for v in obj.data.vertices))]

    pipe = next(o for o in header.objects if 'fixed side header' in o.name)
    side_offset, _, new_height = [sum(a)/2 for a in bounds(pipe)]
    notch = [o for o in C['Jackets | end returns and top seals'].objects
             if o.name.startswith('Crown return') and bounds(o)[1][0] < -11.8]
    assert len(notch) == 2
    def near(a, b):
        assert abs(a-b) < .00005, (a, b)


    def validate():
        assert len(banks) == 6 and len(repeats.objects) == 10
        assert all(m.instance_collection == unit for m in repeats.objects)
        assert all(b.instance_collection == C['X2 | Generator with headers and covers'] for b in banks)
        assert len(lower.children['Access | Eight hollow saddles'].objects) == 8
        assert len(lower.children['Access | Eight removable plugs'].objects) == 8
        assert len(unit.children['12 | Four inspection plugs'].objects) == 4
        for side in ('Hot', 'Cold'):
            drops = [o for o in C[side + ' | Ten branches'].objects if o.name.startswith('Riser ')]
            assert len(drops) == 10
            for o, q in zip(sorted(drops, key=lambda o: sum(bounds(o)[1])), sorted(m.location.y for m in repeats.objects)):
                b = bounds(o)
                near(abs(sum(b[0])/2), 1.65)
                near(sum(b[1])/2, q)
                near(b[2][0], 1.016)
        for tag, bank in zip(tags, banks):
            spans = []
            for m in repeats.objects:
                a, b = sorted((bank.matrix_basis @ m.matrix_basis @ Vector((side_offset, y, new_height))).x
                              for y in bounds(pipe)[1])
                spans.append((a, b))
            for o in gas.objects:
                if o.name.startswith(tag+' | gas '):
                    x, y, z = bounds(o)
                    near(sum(y)/2, bank.location.y + side_offset)
                    near(sum(z)/2, bank.location.z + new_height)
                    spans.append(x)
                if o.name.startswith(tag+' gas') and 'to bottom of AC-' in o.name:
                    near(bounds(o)[2][0], 8.413)
                    near(bounds(o)[2][1], 8.463)
            assert len(spans) == 21
            spans.sort()
            for left, right in zip(spans, spans[1:]):
                near(left[1], right[0])
            near(spans[-1][1], -26.8192)
        a,b = sorted(bounds(o)[0] for o in notch)
        near(side_offset-a[1], .065)
        near(b[0]-side_offset, .065)
        print('Checked six collectors, 54 jumpers and 120 lower salt drops', flush=True)


    validate()
    # Cutaways retain their shared source meshes. Fail if any of those, the
    # repeated geometry or the installed jumpers diverge from the current bank.
    comparison = compare(installed_geometry(D), bank_geometry)
    print('Installed generator matches independent bank', comparison, flush=True)

    # Compare new parts with installed interfaces, using triangle intersections.
    from mathutils.bvhtree import BVHTree


    def mesh_box(o, mat):
        return [(min(a), max(a)) for a in zip(*(mat @ Vector(p) for p in o.bound_box))]


    def members(group, world=Matrix.Identity(4)):
        for o in group.all_objects:
            mat = world @ o.matrix_basis
            if o.instance_collection:
                yield from members(o.instance_collection, mat @ Matrix.Translation(-o.instance_collection.instance_offset))
            elif o.type == 'MESH':
                yield o, mat, mesh_box(o, mat)


    def tree(o, mat):
        return BVHTree.FromPolygons([mat @ v.co for v in o.data.vertices],
                                    [p.vertices[:] for p in o.data.polygons])


    def clashes(moving, fixed):
        assert moving and fixed
        hits = []
        tests = 0
        for o, mat, box in moving:
            for other, t, b in fixed:
                if all(v > lo+.00002 and u < hi-.00002 for (u,v),(lo,hi) in zip(box,b)):
                    tests += 1
                    if tree(o, mat).overlap(tree(other, t)):
                        hits.append((o.name, other.name))
        print('Checked', len(moving), 'against', len(fixed), 'meshes.', tests, 'overlapping bounds, intersections',len(hits),hits[:8],flush=True)
        return hits


    win.scene = D.scenes["10 | Installed gallery"]
    win.view_layer.update()
    structures = [item for k in ('Frame | all six banks', 'Secondary | twenty branch pairs per bank',
                  'G | Ties and tabs','Jackets | end returns and top seals','K | Removable side panel envelopes')
                  for item in members(C[k])]
    plugs = lower.children['Access | Eight removable plugs']

    # Check the repeated tool approach here, where the installed frame is known.
    def check_frame(plugs):
        """Screen the tool approach separately from the plug withdrawal stroke."""
        frame = list(members(C['Frame | posts and girders']))
        radius, bottom, top = .080, -3.19, -1.4
        # The standalone check covers the remaining distance from -1.4 m to the port.
        angles = [math.tau * i / 96 for i in range(96)]
        faces = [(i, (i+1)%96, (i+1)%96+96, i+96) for i in range(96)]
        faces.extend([tuple(reversed(range(96))), tuple(range(96,192))])
        gaps, hits = [], []
        for station in repeats.objects:
            for plug in plugs.objects:
                box = mesh_box(plug, station.matrix_basis @ plug.matrix_basis)
                x, y = (sum(span)/2 for span in box[:2])
                probe = None
                for obj, transform, ((a,b),(c,d),(lo,hi)) in frame:
                    if hi < bottom or lo > top:
                        continue
                    gap = math.hypot(max(0, x-b, a-x), max(0, y-d, c-y)) - radius
                    gaps.append((gap, obj.name))
                    if gap > 0:
                        continue
                    if probe is None:
                        points = [(x+radius*math.cos(t), y+radius*math.sin(t), z)
                                  for z in (bottom, top) for t in angles]
                        probe = BVHTree.FromPolygons(points, faces)
                    if probe.overlap(tree(obj, transform)):
                        hits.append((station.name, plug.name, obj.name))
        count = len(repeats.objects)*len(plugs.objects)
        assert count == 80 and gaps
        gap, nearest = min(gaps)
        if hits:
            print("WARNING: inspection tool approach intersects installed frame", hits, flush=True)
        return dict(stations=count, minimum_projected_gap_mm=round(1000*gap, 1),
                    nearest=nearest, approach_diameter_mm=160, mesh_intersections=hits,
                    lower_limit_z_mm=-3190, upper_limit_z_mm=-1400, floor_clearance_mm=300,
                    floor_shoes_excluded=True, scope="One repeated bank, nominal mesh surfaces")


    (out/'frame-checks.json').write_text(json.dumps(check_frame(plugs), indent=2)+'\n')
    travel = []
    for m in repeats.objects:
        for step in range(7):
            travel.extend(members(plugs, m.matrix_basis @ Matrix.Translation((0,0,-.03*step))))
    blocked = clashes(travel, structures)
    housing = [item for k in ('Jackets | end returns and top seals','K | Removable side panel envelopes')
               for bank in banks for item in members(C[k], bank.matrix_basis)]
    surroundings = [(o, o.matrix_basis, mesh_box(o,o.matrix_basis))
                    for o in D.scenes['10 | Installed gallery'].objects
                    if o.type=='MESH' and o.name not in gas.objects and o.name not in C['Coolant gas | H-401'].objects]
    pipes = clashes(list(members(gas)), housing + surroundings)
    sides = clashes([item for m in repeats.objects for item in members(lower,m.matrix_basis)], structures)
    crowns = clashes([item for m in repeats.objects for item in members(upper,m.matrix_basis)],
                     structures + [item for item in members(C['Air | six collectors'],banks[0].matrix_basis.inverted())])

    assert not (blocked or pipes or sides or crowns)
    assert len(travel) == 560
    return comparison,blocked,pipes,sides,crowns,len(travel)
