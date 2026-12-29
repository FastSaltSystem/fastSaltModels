"""Reopen the saved gallery, verify clear dimensions and all nine views."""
import bpy,json
from pathlib import Path
from mathutils import Vector
out=Path(bpy.data.filepath).parent
checks=json.loads((out/'checks.json').read_text())
def bounds(o):
    return [(min(v),max(v)) for v in zip(*(o.matrix_basis@Vector(p) for p in o.bound_box))]
def eq(actual,target):assert abs(actual-target)<.0001,(actual,target)
assert bpy.context.scene.name.startswith('01 ') and not bpy.data.libraries
assert checks['open_path_samples']==108 and checks['interferences']==[]
assert len(checks['views'])==9
html=(out/'index.html').read_text()
for i,key in enumerate(checks['views'],1):
    sc=next(s for s in bpy.data.scenes if s.name.startswith(f'{i:02} '))
    assert sc.camera and sc.camera.name.startswith(key) and sc.render.resolution_percentage==100
    assert (out/(key+'.png')).stat().st_size>50000 and f'src="{key}.png"' in html
def col(n):return bpy.data.collections[n].objects
ducts=col('Air | three trunks')
flues=col('SG air | Open flues')
for k in 'ABC':
    def item(group,label):return bounds(next(o for o in group if o.name.startswith(k+' | '+label)))
    west=item(ducts,'west liner');east=item(ducts,'east liner')
    eq(east[0][0]-west[0][1],2.13)
    eq(east[0][1]-west[0][0],2.33)
    eq(item(ducts,'roof')[2][0]-item(ducts,'soffit')[2][1],2.13)
    taper=next(o for o in col('Air | three tapered adapters') if o.name.startswith(k+' |'))
    rings=[v.co for v in taper.data.vertices]
    for i,d in [(8,2.13),(12,2.03)]:
        for axis in [0,2]:
            t=[p[axis] for p in rings[i:i+4]]
            eq(max(t)-min(t),d)
    f=item(flues,'flue back');eq(f[0][1]-f[0][0],2.03);eq(f[2][1]+9.1,45)
    eq(item(flues,'upturn')[2][0]-item(flues,'turn floor')[2][1],2.03)
    eq(f[1][0]-item(flues,'upturn')[1][1],2.03)
assert len([o for o in col('Air | six collectors') if 'open collector' in o.name])==6
assert len(col('Air | six bottom-entry assemblies'))==42
assert len([c for c in bpy.context.scene.collection.children if c.name.startswith('Unit ')])==6
hoist=next(o for o in col('Gallery | overhead crane and columns') if o.name.startswith('Hoist'))
eq(bounds(hoist)[2][0]-max(bounds(o)[2][1] for o in ducts),checks['hoist_gap_m'])
assert checks['hoist_gap_m']>=5
print('Verified three clear square bores, reducers, flues, six units, hoist and nine views.')
