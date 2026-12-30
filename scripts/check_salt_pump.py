"""Reopen the pump model and check saved shapes and the review package."""
import bpy
from pathlib import Path
from math import hypot
import json

out=Path(bpy.data.filepath).parent
scenes=sorted(bpy.data.scenes,key=lambda s:s.name)
assert len(scenes)==14
assert all(s.camera and s.camera.data.type=='ORTHO' for s in scenes)
assert bpy.context.scene==scenes[9] and scenes[9].camera.data.name=='pedestal'
assert all((out/(s.camera.data.name+'.png')).stat().st_size>10000 for s in scenes)
assert all(s.camera.data.name+'.png' in (out/'index.html').read_text() for s in scenes)
def points(prefix):
    return [(o.matrix_world@v.co) for o in scenes[1].objects if o.name.startswith(prefix)
            for v in o.data.vertices]
def radius(v):
    return hypot(v.x,v.y)
def mid(prefix):
    a=[v.z for v in points(prefix)]
    return (max(a)+min(a))/2
shaft=points('Cantilever shaft')
blades=points('Runner blade')
check=dict(shaft_OD=2*max(map(radius,shaft)),shaft_ID=2*min(map(radius,shaft)),
           impeller_OD=2*max(map(radius,blades)),lower_bearing_z=mid('Lower radial outer'),
           upper_bearing_z=mid('Upper radial and thrust outer'),mount_z=min(v.z for v in points('Lower motor bell')),
           inlet_z=min(v.z for v in points('Inlet flange')),outlet_x=max(v.x for v in points('Nozzle face')),
           outlet_z=mid('Nozzle face'),inlet_ID=2*min(map(radius,points('Inlet flange'))),
           outlet_ID=2*min(hypot(v.y,v.z) for v in points('Nozzle face')))
nominal=[.25,.15,1.175,1.2,1.8,2.1,-.9,1.18,0,1.425,1.425]
for (name,v),ref in zip(check.items(),nominal,strict=True):
    assert abs(v-ref)<1e-5,(name,v,ref)
for prefix,n in [('Runner blade',5),('Guide vane',6)]:
    assert sum(o.name.startswith(prefix) for o in scenes[1].objects)==n
assert not any(o.name.startswith('Motor stator') for o in scenes[0].objects)
assert all(o.data.library is None for o in scenes[1].objects)
# Test the open passages in the evaluated, assembled model, including bevels.
from mathutils import Vector
bpy.context.window.scene=scenes[1]
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
lo=min(v.z for v in points('Graphite bushing'))
hi=max(v.z for v in points('Graphite bushing'))
assert min(map(radius,points('Graphite bushing'))) > max(map(radius,shaft))
assert lo < hi < min(v.z for v in points('Lower radial outer'))
for label,sign,z in [('Gas supply',-1,.938),('Leakage return',1,1.046)]:
    assert (z<lo if sign<0 else z>hi)
    pts=points(label+' | tube')
    assert abs(max(v.x*sign for v in pts)-.765)<1e-5
    assert abs(mid(label+' | tube')-z)<1e-5
    assert len([o for o in scenes[6].objects if o.name.startswith(label+' | tube')])==1
    assert len([o for o in scenes[7].objects if o.name.startswith(label+' | tube')])==2
    # Offset probes avoid exactly coplanar seams at the section plane.
    for y in (-.005,.005):
        for dz in (-.004,0,.004):
            origin=Vector((sign*.79,y,z+dz))
            ok,hit,_,_,o,_=scenes[1].ray_cast(deps,origin,Vector((-sign,0,0)))
            assert ok and o.name.startswith('Cantilever shaft'),(label,y,dz,o)
            assert abs(radius(hit)-.125)<.0001
    check[label+'_axis_z']=z
for sc in (scenes[2],scenes[4],scenes[5]):
    assert not any(o.name.startswith(('Graphite bushing','Gas supply','Leakage return')) for o in sc.objects)

# Check the evaluated installation in scene 02, excluding review-only geometry.
from math import pi, sin, cos
from mathutils.bvhtree import BVHTree
def objects(prefix):
    return [o for o in scenes[1].objects if o.name.startswith(prefix)]
counts={'Cooling fin ':96,'Pedestal rib':12,'Radial guide ':4,
        'Zirconia spacer ':16,'M24 stud ':16,'Belleville ':64,'Retaining nut ':16,
        'Sliding washer ':16,'Upper washer ':16,'Insulation infill':2}
for prefix,count in counts.items():
    assert len(objects(prefix))==count,prefix
assert not any(o.name.startswith('Insulation infill') for o in scenes[9].objects)
assert not any(o.name.startswith('Pedestal foot') for o in scenes[11].objects)
assert not any(o.name.startswith('Cover section') for o in scenes[1].objects)
for name,z1,z2 in [('Zirconia spacer ',.9,1.010),('Pedestal foot',1.010,1.078),
                   ('Bearing pedestal',1.078,2.040),('Cooling fin ',1.078,2.0),
                   ('M24 stud ',.869,1.143),('Radial guide ',.9,1.049)]:
    zvals=[p.z for p in points(name)]
    assert abs(min(zvals)-z1)<1e-5 and abs(max(zvals)-z2)<1e-5,name
trees={}
def tree(o):
    if o.name not in trees:
        trees[o.name]=BVHTree.FromObject(o,deps)
    return trees[o.name]
def clear(o,other):
    assert not tree(o).overlap(tree(other)),(o.name,other.name)
# All pump meshes have vertices in pump coordinates. No false hits from
# coincident mounting planes in these strictly separated pairs.
for o in objects(('M24 stud ','Radial guide ','Zirconia spacer ','Gas supply | tube','Leakage return | tube')):
    for ins in objects('Insulation infill'):clear(o,ins)
    if not o.name.startswith('Zirconia spacer '):
        for foot in objects('Pedestal foot'):clear(o,foot)
for o in objects('M24 stud '):
    for ob in objects(('Zirconia spacer ','Casing cover','Belleville ','Sliding washer ','Upper washer ','Retaining nut ')):
        clear(o,ob)
for o in objects('Cooling fin '):
    for ob in objects(('Sliding washer ','Upper washer ','Belleville ','M24 stud ','Retaining nut ','Pedestal rib')):
        clear(o,ob)
for o in objects('Radial guide '):
    for ob in objects(('Zirconia spacer ','Gas supply','Leakage return')):clear(o,ob)
def free_through(prefix,origin,length):
    for o in objects(prefix):
        assert tree(o).ray_cast(Vector(origin),Vector((0,0,1)),length)[0] is None,(o.name,origin)
for j in range(16):
    a=(j+.5)*pi/8
    center=Vector((.512*cos(a),.512*sin(a),0))
    pad=scenes[1].objects[f'Zirconia spacer {j+1:02}']
    radii=[hypot(v.co.x-center.x,v.co.y-center.y) for v in pad.data.vertices]
    assert abs(max(radii)-.040)<1e-6 and abs(min(radii)-.021)<1e-6
    # A translated 24 mm stud must fit the slot after a 6 mm radial shift.
    for sign in (-1,1):
        for k in range(24):
            u=.512+sign*.006
            free_through('Pedestal foot',(u*cos(a)+.012*cos(k*pi/12),u*sin(a)+.012*sin(k*pi/12),1.),.09)
for j in range(4):
    a=(2*j+1)*pi/4
    free_through('Radial guide ',(.414*cos(a),.414*sin(a),.89),.2)
    for r in (.377,.451):
        for t in (-.059,.059):
            free_through('Pedestal foot',(r*cos(a)-t*sin(a),r*sin(a)+t*cos(a),1.005),.043)
check.update(spacer_OD=.08,spacer_ID=.042,bolt_circle=1.024,spacer_height=.11,
             nominal_stud_diameter=.024,foot_base=1.010,guide_travel_test=.006)


result={'counts':counts,'measured_m' :{k:round(v,5) for k,v in check.items()},'scenes':[s.name for s in scenes],
        'scope':'Geometry and review files only. No hydraulic, bearing, thermal, strength or clash acceptance.'}
print(result)
(out/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
