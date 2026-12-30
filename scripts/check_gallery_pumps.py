"""Reopen WISTR-gallery-pumps.blend and verify installed interfaces."""
from pathlib import Path
import bpy
import json
from mathutils import Vector

out=Path(bpy.data.filepath).parent
data=json.loads((out/'checks.json').read_text())
def scene(n):
    return next(s for s in bpy.data.scenes if s.name.startswith(f'{n:02} '))
assert bpy.context.scene==scene(21)
assert len(bpy.data.scenes)==22
assert len(data['pumps'])==3 and len(data['connections'])==14
assert not data['gas_line_crossings'] and not data['pump_interferences']
for n in (10,11):
    sc=scene(n)
    assert not any('volute_envelope' in o.name for o in sc.objects)
    assert 'coolant.pid.B-404.receiving_interface' in sc.objects
    assert 'coolant.pid.routes.N-600' in sc.objects
    assert all(k in sc.objects for k in data['routes'])
    assert not any(o.name.startswith(('Trace |','Emphasis |')) for o in sc.objects)
    for name in data['pumps']:
        pump=sc.objects[name]
        parts=pump.instance_collection.objects
        assert (pump.location-Vector(data['pumps'][name])).length<1e-5
        assert (pump.scale-Vector((1,1,1))).length<1e-6
        assert data['hardware_per_pump']['Cooling fin ']==96
        for prefix,count in data['hardware_per_pump'].items():
            assert sum(o.name.startswith(prefix) for o in parts)==count,(name,prefix)
        exposed=scene(21).objects['Exposed | '+name]
        assert exposed.matrix_basis==pump.matrix_basis
        assert set(exposed.instance_collection.objects)=={
            o for o in parts if not o.name.startswith('Insulation infill')}
        assert not any(o.name.startswith('Exposed | ') for o in sc.objects)
        def span(prefix):
            coords=[(o.matrix_basis@v.co).z for o in parts if o.name.startswith(prefix)
                    for v in o.data.vertices]
            return min(coords),max(coords)
        for prefix,lo,hi in [('Zirconia spacer ',.90,1.01),('Pedestal foot',1.01,1.078),
                             ('Bearing pedestal',1.078,2.04),('Lower motor bell',2.10,2.46)]:
            low,high=span(prefix)
            assert max(abs(lo-low),abs(hi-high))<1e-5,(name,prefix,low,high)
        assert any(o.name.startswith('Graphite bushing') for o in parts)
        for a,b,i in [('supply','Gas supply',-1),('return','Leakage return',0)]:
            pipe=sc.objects[name.split()[0]+' | '+a]
            p=pipe.matrix_world@pipe.data.splines[0].points[i].co.xyz
            stub=next(o for o in parts if o.name.startswith(b+' | tube'))
            assert (p-pump.location-Vector(stub['end_m'])).length<1e-5
            assert abs(pipe.data.bevel_depth*2000-stub['OD_mm_illustrative'])<1e-4
        k=name[-1]
        for part,offset in [('suction',(0,0,-.90)),('cold',(1.18,0,0))]:
            o=next(o for o in sc.objects if o.name.startswith(k+' '+part+'.'))
            caps=[p for p in o.data.polygons if len(p.vertices)>30]
            assert any((o.matrix_world@p.center-pump.location-Vector(offset)).length<1e-4 for p in caps)
for n in range(16,23):
    sc=scene(n)
    img=Path(sc.render.filepath).name
    assert (out/img).stat().st_size>10000 and img in (out/'index.html').read_text()
print('Verified both installations, six salt faces, six gas connections the insulated and exposed hardware and seven review views.')
