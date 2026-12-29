"""Inspect the reopened gallery and its nine review scenes in Blender."""
import bpy, json
from pathlib import Path
from mathutils import Vector
out=Path(bpy.data.filepath).parent
check=json.loads((out/'checks.json').read_text())
assert not bpy.data.libraries and bpy.context.scene.name.startswith('01 ')
assert not check['jacket_mesh_crossings'] and not check['branch_crossings']
assert len(check['views'])==9
def col(n):return bpy.data.collections[n]
def eq(a,b):assert abs(a-b)<.0001,(a,b)
def limits(o,i=1):
    v=[(o.matrix_basis@Vector(p))[i] for p in o.bound_box]
    return min(v),max(v)
def mid(o):return sum(limits(o))/2
def get(g,k):return next(o for o in col(g).objects if o.name.startswith(k))
html=(out/'index.html').read_text()
for i,key in enumerate(check['views'],1):
    sc=next(s for s in bpy.data.scenes if s.name.startswith(f'{i:02} '))
    assert sc.camera and sc.camera.name.startswith(key) and sc.render.resolution_percentage==100
    assert (out/(key+'.png')).stat().st_size>50000 and f'src="{key}.png"' in html
jacket=col('Panels | closed enclosure')
group=col('Panels | six generator jackets')
assert len(group.objects)==6 and len(jacket.children)==6
cores=[o for o in jacket.all_objects if o.get('mineral_wool_mm')==400]
assert len(cores)==160,len(cores)
for o in cores:
    lo,hi=limits(o,0)
    eq(hi-lo,check['panel_depth_m'])
half=max(limits(o,0)[1] for o in jacket.all_objects if o.type=='MESH')
eq(6.4-2*half,check['clear_at_latches_m'])
assert check['sample_withdrawal_m']<check['clear_at_latches_m']
for i,u in enumerate('A1 A2 B1 B2 C1 C2'.split()):
    y=16-6.4*i
    eq(check['generator_centers_m'][u],y)
    obj=group.objects['Enclosure '+u]
    assert obj.instance_collection==jacket
    for a,b in zip(obj.matrix_basis.translation,(-38.2892,y,-6.35)):eq(a,b)
    eq(mid(get('Annex | generator support frames',u+' grout')),y)
    eq(mid(get('Air | six collectors',u+' | open collector')),y)
    unit='Unit '+u+' | full assembly'
    assert sum(o.name.startswith(u+' / Section ') for o in col(unit).objects)==50
    for service,off in [('hot',1.6),('cold',-1.6)]:
        header=get(unit,u+' / '+service.title()+' header | stepped')
        tie=get('Loop '+u[0]+' | new connections',u+' '+service+' tie')
        eq(mid(header),y+off)
        eq(mid(tie),y+off)
        eq(limits(header,0)[1],limits(tie,0)[0])
    for service,off in [('steam',.73),('water',-.73)]:
        eq(mid(get('Pipes | steam and feedwater',u+' '+service)),y+off)
for k in 'ABC':
    deck=sorted([o for o in col('Air | three trunks').objects if o.name.startswith(k+' | soffit')],key=mid)
    assert len(deck)==3
    for i,name in enumerate([k+'2',k+'1']):
        a,b=limits(deck[i])[1],limits(deck[i+1])[0]
        eq(b-a,1.16)
        eq((a+b)/2,check['generator_centers_m'][name])
    eq(limits(deck[-1])[1],limits(get('Air | three tapered adapters',k+' | square reducer'))[0])
a,b=limits(get('Gallery | walls and roof','Roof'))
eq(b-a,check['gallery_width_m'])
print('PASS: six insulated units, 300 sections, lateral clearances, headers, ducts and nine views.')
