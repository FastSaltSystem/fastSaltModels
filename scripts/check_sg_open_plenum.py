"""Check the saved open plenum layout and its review views in Blender."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

out=Path(bpy.data.filepath).parent
data=json.loads((out/'checks.json').read_text())
html=(out/'index.html').read_text()
scenes=sorted(bpy.data.scenes,key=lambda sc:sc.name)
assert len(scenes)==11 and bpy.context.scene==scenes[0]
assert not bpy.data.libraries
for sc in scenes:
    key=Path(sc.render.filepath).stem
    assert sc.camera and sc.render.resolution_percentage==100
    assert (out/(key+'.png')).stat().st_size>50000 and f'src="{key}.png"' in html
def col(n):return bpy.data.collections[n]
def span(o,i):
    v=[(o.matrix_basis@Vector(p))[i] for p in o.bound_box]
    return min(v),max(v)
def near(a,b):assert abs(a-b)<.0001,(a,b)
g=col('Gallery | six open frames')
assert len(g.objects)==6
for sc in scenes[-2:]:
    groups=list(sc.collection.children)
    assert g in groups and col('Access | retained aisles and pipe seats') in groups
    assert col('Annex | shared air plenum') in groups
    assert col('Annex | deck and access') not in groups
    assert sum(c.name.endswith(' | ten modules and salt headers') for c in groups)==6
    assert not any('floor dampers' in c.name for c in groups)
for ob in g.objects:
    tag=ob.name[:2]
    src=col(tag+' | ten modules and salt headers').objects[0]
    assert ob.matrix_basis==src.matrix_basis
    assert ob.instance_collection==col('Frame | all six banks')
fr=col('Frame | three longitudinal I beams')
posts=col('Frame | plenum posts and shoes')
heads=sorted([o for o in fr.objects if o.name.endswith(' | head')],key=lambda o:span(o,0)[0])
shoes=[o for o in posts.objects if o.name.endswith(' | shoe')]
assert len(heads)==3 and len(shoes)*6==108
floor=next(o for o in col('Annex | shared air plenum').objects if o.name.startswith('Plenum floor'))
for o in shoes:near(span(o,2)[0]+src.location.z,span(floor,2)[1])
for o in heads:
    near(span(o,2)[1]+src.location.z,-7)
    near(span(o,1)[1]-span(o,1)[0],23.5)
for i in (0,1):
    near(span(heads[i+1],0)[0]-span(heads[i],0)[1],data['slot_widths_m'][i])
assert len([o for o in col('Access | retained aisles and pipe seats').objects if o.name.startswith('Retained deck strip')])==7
assert len([o for o in col('Air | two open damper cassettes').objects if o.name.startswith('Open blade')])==100
assert len(data['nominal_plug_edges'])==4
assert min(x['channel_mm'] for x in data['nominal_plug_edges'].values())>57
print('Verified 11 views, 18 girders, 108 post shoes, six retained banks and their inlet slots.')
