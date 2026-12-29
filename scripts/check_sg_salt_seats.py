"""Verify the saved salt-support model, contact elevations and review scenes."""
import bpy,json
from pathlib import Path
from mathutils import Vector
out=Path(bpy.data.filepath).parent
check=json.loads((out/'checks.json').read_text())
assert not bpy.data.libraries and bpy.context.scene.name.startswith('01 ')
assert not check['sampled_conflicts'] and len(check['views'])==6
def col(n):return bpy.data.collections[n]
def eq(a,b):assert abs(a-b)<.00005,(a,b)
def limits(o,axis):
    p=[(o.matrix_basis@Vector(v))[axis] for v in o.bound_box]
    return min(p),max(p)
def z(o):return limits(o,2)
def objects(g,k):return [o for o in g.objects if k in o.name]
def inst(g,c):return [o for o in g.objects if o.instance_collection==c]
html=(out/'index.html').read_text()
for i,key in enumerate(check['views'],1):
    sc=next(s for s in bpy.data.scenes if s.name.startswith(f'{i:02} '))
    assert sc.camera and sc.camera.name.startswith(key) and sc.render.resolution_percentage==100
    assert (out/(key+'.png')).stat().st_size>50000 and f'src="{key}.png"' in html
env=col('Longitudinal | repeating envelopes')
detail=col('Repeat | support and straps')
lower=col('Salt | rail brackets')
upper=col('Salt | crown frames')
fixed=col('Salt | continuous ledgers')
stands=col('Salt | header pedestals')
sheets=col('Repeat | lower and upper connections')
for g in [detail,env]:
    for c in [lower,upper]:assert len(inst(g,c))==1
units=[c for c in bpy.data.collections if c.name.startswith('Unit ') and 'full assembly' in c.name]
assert len(units)==6
for g in units:
    sections=inst(g,env)
    assert len(sections)==50
    for c in [fixed,stands]:
        obj,=inst(g,c)
        coords=sorted((obj.matrix_basis.inverted()@s.matrix_basis).translation.y for s in sections)
        for i,y in enumerate(coords):eq(y,(i-24.5)*.4428)
    for k,seat,edge in [('Outer sheet','Sheet bearing',fixed),('Upper sheet','Top seat',upper)]:
        assert len(objects(g,k))==2
        for o in objects(g,k):eq(z(o)[0],z(objects(edge,seat)[0])[1]+sections[0].matrix_basis.translation.z)
for k,g,seat in [('72 holes',fixed,'Sheet bearing'),('tube sheet',upper,'Top seat')]:
    assert len(objects(sheets,k))==2
    for o in objects(sheets,k):eq(z(o)[0],z(objects(g,seat)[0])[1])
for tag,rail in [('Cold',-.1244),('Hot',-.1946)]:
    def part(name):return lower.objects[tag+' | '+name]
    eq(z(part('Rail shoe'))[0],rail)
    eq(z(part('Rail shoe'))[1],z(part('Cheek'))[0])
    eq(z(part('Cheek'))[1],z(part('Sill cap'))[0])
    eq(z(part('Sill cap'))[1],z(fixed.objects[tag+' | Salt sill'])[0])
    eq(z(fixed.objects[tag+' | Salt sill'])[1],z(fixed.objects[tag+' | Sheet bearing'])[0])
    header=col('Lower | split headers').objects[tag+' header | stepped']
    verts=[header.matrix_basis@v.co for v in header.data.vertices]
    stations=sorted({round(v.y,4) for v in verts})
    assert len(stations)==10
    for j in range(10):
        def pad(n):return stands.objects[tag+' | S%02d '%(j+1)+n]
        chain=['Deck foot','Lower leg','Tie','Upright','Cap','Saddle']
        eq(z(pad(chain[0]))[0],-.65)
        for a,b in zip(chain,chain[1:]):
            if a!='Cap':eq(z(pad(a))[1],z(pad(b))[0])
        eq(z(pad('Cap'))[1],z(pad('Saddle'))[0])
        lo,hi=limits(pad('Saddle'),1)
        a,b=stations[2*(j//2):2*(j//2)+2]
        assert a<lo<hi<b
        for y in (a,b):
            bottom=min(v.z for v in verts if abs(v.y-y)<.0001)
            eq(bottom,z(pad('Saddle'))[0]+.067)
print('Checked 300 paired brackets and crown frames, 120 saddle elevations, sheet contacts and 6 saved views.')
