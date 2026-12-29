"""Check a saved air-side study and the accompanying local views in Blender."""
import bpy, json
from pathlib import Path
out=Path(bpy.data.filepath).parent
meta=json.loads((out/'checks.json').read_text())
html=(out/'index.html').read_text()
assert len(bpy.data.scenes)==len(meta['views'])==10
assert not bpy.data.libraries and bpy.context.scene.name.startswith('01')
assert meta['interference_pairs']==[] and meta['deck_samples']==792
for i,key in enumerate(meta['views'],1):
    sc=next(s for s in bpy.data.scenes if s.name.startswith('%02d '%i))
    assert sc.camera and sc.camera.name.startswith(key)
    assert (out/(key+'.png')).stat().st_size>50000 and f'src="{key}.png"' in html
    assert sc.render.resolution_percentage==100
    if i in (7,8):
        jackets=sc.collection.children['Air | six jackets and side inlets']
        assert len(jackets.objects)==36
        assert len([c for c in sc.collection.children if c.name.startswith('Unit ')])==6
        for o in jackets.objects:
            assert o.instance_collection and len(o.instance_collection.objects)
            assert abs(o.location.x+38.2892)<.0001
            assert abs(o.location.z+6.35)<.0001
assert len([o for o in bpy.data.collections['Detail | tube entrances from below'].objects if 'Open bore' in o.name])==64
print('Verified 10 scenes, PNGs, 6 enclosed units, casing positions and 64 air highlights.')
