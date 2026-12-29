"""Reopen the Blender bottom-entry study and check the installed review set."""
import bpy,json
from pathlib import Path
out=Path(bpy.data.filepath).parent
checks=json.loads((out/'checks.json').read_text())
assert not checks['fit_hits'] and not any(checks['supply_path_hits'])
assert checks['deck_samples']==1836 and checks['rays_per_slot']==1557
assert checks['counts_water_salt_air'][-1]==[252,144,64]
assert len(bpy.data.scenes)==len(checks['views'])==8 and not bpy.data.libraries
assert bpy.context.scene.name.startswith('01')
html=(out/'index.html').read_text()
for i,k in enumerate(checks['views'],1):
    sc=next(s for s in bpy.data.scenes if s.name.startswith(f'{i:02} '))
    assert sc.camera and sc.camera.name.startswith(k)
    assert sc.render.resolution_percentage==100
    assert (out/(k+'.png')).stat().st_size>50000 and f'src="{k}.png"' in html
    if i==5:
        assert len(sc.collection.children['Air | six bottom-entry assemblies'].objects)==42
        assert len([c for c in sc.collection.children if c.name.startswith('Unit ')])==6
        assert len([ob for ob in sc.collection.children['Annex | generator support frames'].objects if ob.instance_collection])==6
assert len(bpy.data.collections['Support | openings under side rails'].objects)==104
assert not any(o.name.startswith('Intake boot') for o in bpy.data.objects)
print('Verified saved model, eight full-size views, six installed units and spaced supports.')
