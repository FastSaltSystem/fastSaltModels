import bpy,json
from pathlib import Path
out=Path(bpy.data.filepath).parent
checks=json.loads((out/'checks.json').read_text())
assert len(bpy.data.scenes)==19 and bpy.context.scene.name.startswith("01")
assert not bpy.data.libraries
html=(out/'index.html').read_text()
for i,key in enumerate(checks['views']):
    sc=next(sc for sc in bpy.data.scenes if sc.name.startswith(f'{i+1:02}'))
    assert sc.camera and sc.camera.name.startswith(key)
    assert (out/(key+'.png')).stat().st_size>50000 and f'src="{key}.png"' in html
for name in checks['axes']:
    c=bpy.data.collections['Unit '+name+' | full assembly']
    assert len(c.objects)==checks['parts_per_unit'] and c.name in bpy.context.scene.collection.children
    assert sum(o.instance_type=='COLLECTION' for o in c.objects)==50
    for tag,count in [('Crossover ',25),(' | tap ',25),(' drop ',20)]:assert sum(tag in o.name for o in c.objects)==count
assert not checks['route_conflicts']
assert checks['hoist_to_duct']>=5 and checks['hoist_to_gas']>=5
assert len(bpy.data.collections['Repeat | 126 water U + 144 salt + 64 air'].objects)==334
assert len(bpy.data.collections['Longitudinal | full tube array'].objects)==150
assert len(bpy.data.collections['Service end | four chamber extensions'].objects)==8
print('Verified saved gallery, 19 views and PNGs, 6 assemblies, 50 repeats and 150 crossovers, no linked libraries',flush=True)
