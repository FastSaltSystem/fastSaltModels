"""Check the saved braced plenum layout and its review views in Blender."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

out=Path(bpy.data.filepath).parent
data=json.loads((out/'checks.json').read_text())
html=(out/'index.html').read_text()
scenes=sorted(bpy.data.scenes,key=lambda sc:sc.name)
assert len(scenes)==13 and bpy.context.scene==scenes[0]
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
for sc in scenes[9:11]:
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


import bmesh
def width(o,i):
    a,b=span(o,i)
    return b-a
for rail in ('Central','Steam','Feedwater'):
    near(width(fr.objects[rail+' | web'],0),.020 if rail=='Central' else .016)
near(width(col('Detail | three-module section').objects['Section | Central | web'],0),.020)
uprights=[o for o in posts.objects if o.name.endswith(' | post')]
assert len(uprights)==18
for o in uprights:
    for i in (0,1):
        coords=sorted(set(round(v.co[i],5) for v in o.data.vertices))
        assert len(coords)==4
        for a,b,expected in zip(coords,coords[1:],[.016,.178,.016]):near(b-a,expected)
    mesh=bmesh.new()
    mesh.from_mesh(o.data)
    assert all(e.is_manifold for e in mesh.edges)
    near(mesh.calc_volume(signed=True),(.210**2-.178**2)*width(o,2))
    mesh.free()
br=col('Frame | end bracing')
for p in ('Frame | all six banks','Frame | posts and girders'):
    assert br in list(col(p).children)
diags=[o for o in br.objects if o.name.endswith(' | diagonal')]
pads=[o for o in br.objects if ' | pad' in o.name]
assert len(diags)==8 and len(pads)==16
for d in diags:
    axis=1 if 'longitudinal' in d.name else 0
    near(width(d,1-axis),.100)
    assert min(abs(y) for y in span(d,1))>=7.07
    for sign in (0,1):
        def touches(o,p):
            if abs(span(o,axis)[sign]-span(p,axis)[1-sign])>.00001:return False
            return all(min(span(o,i)[1],span(p,i)[1])>max(span(o,i)[0],span(p,i)[0])
                       for i in (1-axis,2))
        plate,=[p for p in pads if touches(d,p)]
        assert sum(touches(plate,o) for o in uprights)==1
assert data['minimum_brace_plan_gap_mm']>0
print('Verified 13 views, 6 frames, 108 hollow posts, center and side webs, 48 braces and end pad contacts.')
