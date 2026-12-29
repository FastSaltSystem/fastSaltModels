"""Reopen the gallery and check the frames, the four sheet seats, and the views."""
import bpy,json
from pathlib import Path
from mathutils import Vector
out=Path(bpy.data.filepath).parent
checks=json.loads((out/'checks.json').read_text())
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
def eq(a,b):
    assert abs(a-b)<.00005,(a,b)
def col(n):return bpy.data.collections[n]
assert not bpy.data.libraries and bpy.context.scene.name.startswith('01 ')
assert not checks['intersections_with_shells_and_post_hardware']
html=(out/'index.html').read_text()
assert len(checks['views'])==5
for i,key in enumerate(checks['views'],1):
    sc=next(s for s in bpy.data.scenes if s.name.startswith(f'{i:02} '))
    assert sc.camera and sc.camera.name.startswith(key) and sc.render.resolution_percentage==100
    assert (out/(key+'.png')).stat().st_size>50000 and f'src="{key}.png"' in html
frame=col('Support | braced transverse frame')
post=col('Repeat | support and straps')
envelope=col('Longitudinal | repeating envelopes')
def instances(c,g):return [o for o in c.objects if o.instance_collection==g]
for g in (post,envelope):
    assert len(instances(g,frame))==1
assert len(instances(col('Longitudinal | full tube array'),post))==50
units=[c for c in bpy.data.collections if c.name.startswith('Unit ') and 'full assembly' in c.name]
assert len(units)==6
support=col('Annex | generator support frames')
stands=col('Support | openings under side rails')
for c in units:
    tag=c.name.split()[1]
    transform=next(o.matrix_basis for o in instances(support,stands) if o.name.startswith(tag))
    sections=instances(c,envelope)
    assert len(sections)==50
    ys=sorted((transform.inverted()@o.matrix_basis).translation.y for o in sections)
    for i,y in enumerate(ys):
        eq(y,(i-24.5)*checks['pitch_m'])
        assert sum(abs(sum(bounds(o)[1])/2-y)<.00005 for o in stands.objects)==2
    for o in sections:
        t=transform.inverted()@o.matrix_basis
        eq(t.translation.x,0);eq(t.translation.z,0);eq(t[0][0],1)
heads=col('Repeat | lower and upper connections')
for side,sign in [('Steam',1),('Feed',-1)]:
    def dim(n):
        (x,X),y,z=bounds(frame.objects[side+' | '+n])
        return (*sorted([sign*x,sign*X]),*z)
    def sheet(n):
        o=next(o for o in heads.objects if side+' '+n+' sheet' in o.name)
        return sorted(sign*v for v in bounds(o)[0])
    floor=col('Cut | floor and seats')
    def get(n):return bounds(next(o for o in floor.objects if n in o.name and bounds(o)[0][0]*sign>0))
    seat=get('side seat');foot=get('sole plate')
    eq(dim('Side rail lug')[2],seat[2][1])
    eq(dim('Foot on side plate')[2],foot[2][1])
    eq(dim('Foot on side plate')[3],dim('Outrigger')[2])
    eq(dim('Outrigger')[0],.0965)
    eq(dim('Outrigger')[1],min(sign*v for v in seat[0])+.026)
    eq(dim('Outrigger')[3],dim('Contoured gusset')[2])
    eq(dim('Bearing cap')[2],dim('Contoured gusset')[3])
    eq(dim('Post edge lug')[1],sheet('inner')[0])
    eq(dim('Post edge lug')[2],dim('Post pad')[3])
    eq(dim('Inner edge lug')[0],sheet('inner')[1])
    eq(dim('Outer edge lug')[1],sheet('outer')[0])
    eq(dim('Side rail lug')[0],sheet('outer')[1])
    for n in ['Inner edge lug','Outer edge lug']:eq(dim(n)[2],dim('Bearing cap')[3])
    for o in heads.objects:
        if side in o.name and 'chamber' in o.name:
            assert bounds(o)[2][0]-dim('Outrigger')[3]>.014
    assert all(bounds(o)[2][1]<dim('Outrigger')[2] for o in col('Lower | open floor dampers').objects if 'Open blade' in o.name)
print('Verified 6 x 50 transverse frames at web stations, four sheet bearings, open blade elevations and five full-size views.')
