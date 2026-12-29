"""Check the top-entry assembly against the Hurmet reference case in kilograms.

Run from the model root in Blender background mode on outputs/sg-detail/sg-detail.blend.
A neighboring fastSalt checkout is optional. Historical chamber meshes have
inconsistent winding and must not be used for a signed volume comparison.
"""
from pathlib import Path
import csv
import json
import math

import bpy
import bmesh

out = Path(bpy.data.filepath).parent
assert out.name == 'sg-detail'
model = json.loads((out / 'checks.json').read_text())
assert model['branch_entry'] == 'top'
with (out / 'layout.csv').open() as f:
    holes = list(csv.DictReader(f))
group = next(g for g in bpy.data.collections if g.name.startswith('29  '))
steel = {}
for o in group.objects:
    bank, _, part = o.name.partition(' | ')
    if not bank.startswith(('Steam ', 'Feed ')):
        continue
    mesh = bmesh.new()
    mesh.from_mesh(o.data)
    mesh.transform(o.matrix_world)
    assert all(e.is_contiguous for e in mesh.edges), o.name
    volume = mesh.calc_volume(signed=True)
    mesh.free()
    assert volume > 0, o.name
    if part == 'top entry sheet':
        # The full-length objects use envelopes in the drilled field.
        # The top opening is already present in the mesh.
        drills = [float(row['visual_hole_mm']) / 1000 for row in holes if row['manifold'] == bank]
        assert len(drills) == 2555
        volume -= sum(math.pi * d**2 / 4 for d in drills) * o.dimensions.z
    else:
        assert part == 'continuous shell'
    steel[o.name] = volume * 7850
assert len(steel) == 8
total = sum(steel.values())
result = dict(parts_kg=steel, total_kg=total)
ref = out.parents[2] / 'fastSalt/calculations/steam-generator/outputs/twin-manifolds/results.json'
if ref.is_file():
    data = json.loads(ref.read_text())
    for name, mass in steel.items():
        field = ('Water' if name.startswith('Feed') else 'Steam') + ('Sheet' if name.endswith('sheet') else 'Skin')
        assert abs(mass/data[field] - 1) < .0005, name
    result['worksheet_kg'] = data['Total']
    result['difference_kg'] = total - data['Total']
(out / 'mass-check.json').write_text(json.dumps(result, indent=2)+'\n')
print('Mass check', result)
