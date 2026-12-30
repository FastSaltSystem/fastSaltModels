"""Verify delivered scenes and repeated connections after reopening the saved model in Blender."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

out=Path(bpy.data.filepath).parent
report=json.loads((out/'checks.json').read_text())
html=(out/'index.html').read_text()
scenes=sorted(bpy.data.scenes,key=lambda sc:sc.name)
assert len(scenes)==12 and bpy.context.scene==scenes[0]
assert not bpy.data.libraries
for sc in scenes:
    key=Path(sc.render.filepath).stem
    assert sc.render.resolution_percentage==100 and sc.render.filepath=='//'+key+'.png'
    assert (out/(key+'.png')).stat().st_size>50000 and f'src="{key}.png"' in html
def col(n):return bpy.data.collections[n]
def find(g,p):return next(o for o in g.objects if o.name.startswith(p))
def limits(o,i):
    v=[(o.matrix_basis@Vector(p))[i] for p in o.bound_box]
    return min(v),max(v)
def check(a,b):assert abs(a-b)<.0001,(a,b)
bank=col('X2 | Generator with headers and covers')
mods=next(c for c in bank.children_recursive if c.name.startswith('A | Ten complete'))
assert len(mods.objects)==10
module=mods.objects[0].instance_collection
assert all(o.instance_collection==module for o in mods.objects)
assert len([o for o in module.all_objects if o.name.startswith('Twin tee ')])==3
assert not any(o.name.startswith('Closed far end') for o in module.all_objects)
assert len([o for o in module.all_objects if 'integral vertical tee' in o.name])==4
gaps=[]
for o in next(c for c in module.children if c.name.startswith('12 |')).objects:
    l,h=sorted(map(abs,limits(o,0)))
    gaps.extend([l-.235,.885-h])
assert min(gaps)>0
for tag,y in report['generator_centres_y_m'].items():
    c=col(tag+' | ten modules and salt headers')
    ob=c.objects[0]
    assert ob.instance_collection==bank
    for i in (0,1,2,9,10,11):
        assert c in list(scenes[i].collection.children)
    for s in (-1,1):
        p=ob.matrix_basis@Vector((s*1.65,-11.65,2.11))
        check(p.x,-27.2192)
        check(p.y,y+s*1.65)
        check(p.z,-4.10)
    assert len(col(tag+' | removable insulation').objects)==2
    assert len(col(tag+' | steam and feedwater').objects)==1
    assert len(col(tag+' | floor dampers').objects)==1
assert len(col('Secondary | twelve turbine transitions').objects)==12
assert len(col('Structure | fifteen transverse frames').objects)==5
assert len([o for o in col('Gas | six collector connections').objects if 'gas jumper' in o.name])==54
assert len([o for o in col('Air | six collectors').objects if 'open collector' in o.name])==6
assert len(col('Air | three tapered adapters').objects)==3
assert all(not c.name.startswith('Unit ') for c in scenes[11].collection.children)
assert report['max_checked_face_error_mm']<.15
print('Reopened gallery verified. 12 scenes, 60 modules, minimum lateral slot edge margin %.1f mm.'%(1000*min(gaps)))
