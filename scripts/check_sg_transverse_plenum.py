"""Check the saved transverse plenum layout and its review views in Blender."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

out=Path(bpy.data.filepath).parent
data=json.loads((out/'checks.json').read_text())
html=(out/'index.html').read_text()
scenes=sorted(bpy.data.scenes,key=lambda sc:sc.name)
assert len(scenes)==15 and bpy.context.scene==scenes[2]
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
    assert all(c.name != 'Annex | deck and access' for c in groups)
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
assert len(data['nominal_plug_edges'])==4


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
assert len(diags)==4 and len(pads)==8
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

assert 'Air | two open damper cassettes' not in bpy.data.collections
assert 'Detail | one damper set' not in bpy.data.collections
assert not any(o.name.startswith(('Open blade','Side channel')) for o in bpy.data.objects)
assert len(col('SG air | South louvres').objects)>0
assert len(col('SG air | Three supply fans').all_objects)>0
assert all('channel_mm' not in row and 'blade_mm' not in row for row in data['nominal_plug_edges'].values())
cross=col('Frame | center X braces')
assert len(cross.objects)==12
for parent in ('Frame | all six banks','Frame | posts and girders','Detail | full center girder'):
    assert cross.name in col(parent).children
foot=fr.objects['Central | foot']
def faces_touch(a,b,axis):
    assert min(abs(span(a,axis)[i]-span(b,axis)[1-i]) for i in (0,1))<1e-5
    for i in range(3):
        if i!=axis:assert min(span(a,i)[1],span(b,i)[1])>max(span(a,i)[0],span(b,i)[0])
for side in ('A','B'):
    pair=sorted([o for o in cross.objects if o.name.startswith(side) and o.name.endswith(' diagonal')],
                key=lambda o:span(o,0)[0])
    assert len(pair)==2
    near(span(pair[1],0)[0]-span(pair[0],0)[1],.030)
    for d in pair:
        near(width(d,0),.080)
        prefix=d.name.removesuffix('diagonal')
        base=cross.objects[prefix+'post pad']
        upper=cross.objects[prefix+'girder pad']
        faces_touch(d,base,1)
        faces_touch(d,upper,2)
        faces_touch(upper,foot,2)
        post=min((p for p in uprights if 'Central' in p.name),
                 key=lambda p:abs(sum(span(p,1))-sum(span(base,1))))
        faces_touch(base,post,1)
        assert min(abs(v) for v in span(d,1))>7.08
        assert abs(sum(span(base,1))-sum(span(upper,1)))>7
assert data['minimum_center_brace_plan_gap_mm']>0


ties=col('Frame | top ties')
ends=col('Frame | transverse crosses')
assert len(ties.objects)==36 and len(ends.objects)==24
for c in (ties,ends):
    for parent in ('Frame | all six banks','Frame | posts and girders'):
        assert c.name in col(parent).children
for i in range(1,7):
    for rail in ('Steam','Feedwater'):
        name=f'Row {i} {rail}'
        pair=sorted([posts.objects[f'{line} {i:02} | post'] for line in ('Central',rail)],
                    key=lambda ob:span(ob,0)[0])
        def check_pads(group,prefix,member):
            for label,post in zip((' left',' right'),pair):
                plate=group.objects[prefix+label]
                faces_touch(plate,post,0)
                faces_touch(plate,member,0)
                for axis in (1,2):
                    assert span(plate,axis)[0]>=span(post,axis)[0]-.00001
                    assert span(plate,axis)[1]<=span(post,axis)[1]+.00001
        tie=ties.objects[name+' tie']
        check_pads(ties,name,tie)
        for axis in (1,2):near(width(tie,axis),.100)
        near(span(tie,2)[0]+src.location.z-span(floor,2)[1],2.05)
        if i in (1,6):
            d1,d2=[ends.objects[name+' '+k+' diagonal'] for k in ('rising','falling')]
            near(span(d2,1)[0]-span(d1,1)[1],.020)
            for d in [d1,d2]:
                near(width(d,1),.080)
                check_pads(ends,d.name.removesuffix(' diagonal'),d)
# Reject positive-volume box intersections with the other post hardware and braces.
new=list(ends.objects)+list(ties.objects)
others=list(posts.objects)+list(br.objects)+list(cross.objects)+list(fr.objects)
boxes={o:[span(o,i) for i in range(3)] for o in new+others}
for j,o in enumerate(new):
    for ob in others+new[:j]:
        assert any(min(a[1],b[1])-max(a[0],b[0])<.00001
                   for a,b in zip(boxes[o],boxes[ob])),(o.name,ob.name)
assert min(data['minimum_tie_plan_gap_mm'],data['minimum_transverse_plan_gap_mm'])>0
print('Verified 15 views, six frames, 72 ties, 48 transverse and 48 longitudinal diagonals, pad contacts and clearances.')
