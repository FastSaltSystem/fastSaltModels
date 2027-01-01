"""Compare the standalone gallery to the D-096 installation in world coordinates."""
from pathlib import Path
from collections import Counter
import argparse
import json
import sys

import bpy
import numpy as np
from mathutils import Matrix

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'scripts'))
from sg_bank_geometry import installed_geometry, compare

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('reference',type=Path)
parser.add_argument('gallery',type=Path,nargs='?',default=root/'outputs/sg-gallery-standalone/WISTR-standalone-gallery-full.blend')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])


def snapshot(path, isolated):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False)
    D=bpy.data
    assert not D.libraries
    bank=installed_geometry(D)
    scenes=[D.scenes[k] for k in ('10 | Installed gallery','11 | Full installation')]
    # Match only the gallery side of both interfaces. Cutaway groups share meshes.
    results={}
    for c in scenes[1].collection.children:
        if not isolated and c.name.startswith(('Pump service |','Circulation pumps |','Current vessel,',
            'Reactor |','North services','Air | south intake','Access | southeast','Exterior |','Silo |',
            'Coolant preparation |','TK-401 |','Turbine hall |','Site | turbine')):
            continue
        entries=[]
        def walk(group,world):
            for o in group.all_objects:
                if not isolated:
                    if c.name.startswith('Loop ') and not (' tie' in o.name or ' collector' in o.name):continue
                    if c.name=='Pipes | steam and feedwater' and o.name.startswith(('Steam to HP','HP4 to water')):continue
                transform=world@o.matrix_basis
                if o.instance_collection:
                    # All bank meshes are compared once by exact hash below.
                    if o.instance_collection.name=='X2 | Generator with headers and covers':
                        entries.append(('bank',np.array(transform)))
                    else:
                        walk(o.instance_collection,transform@Matrix.Translation(-o.instance_collection.instance_offset))
                elif o.type=='MESH':
                    mesh=o.data
                    coords=np.empty((len(mesh.vertices),3),dtype=np.float32)
                    mesh.vertices.foreach_get('co',coords.ravel())
                    T=np.array(transform)
                    pts=coords@T[:3,:3].T+T[:3,3]
                    key=(len(coords),len(mesh.polygons),tuple(round(t,5) for t in o.active_material.diffuse_color))
                    entries.append((str(key),pts))
                elif o.type=='FONT':
                    entries.append((o.data.body,np.array(transform)))
                elif o.type=='CURVE':
                    entries.append(('curve',np.array([tuple(transform@p.co.xyz) for s in o.data.splines for p in s.points])))
                else:
                    raise ValueError(o.name)
        walk(c,Matrix.Identity(4))
        results[c.name]=(c.name in scenes[0].collection.children,entries)
    return bank,results


def match(original,current):
    a,old=original
    b,new=current
    assert a==b
    assert Counter(k for k,v in old)==Counter(k for k,v in new)
    available=list(old)
    errors=[]
    for key,points in new:
        candidates=[(np.linalg.norm(pts.mean(axis=0)-points.mean(axis=0)),i)
                    for i,(name,pts) in enumerate(available) if name==key]
        _,i=min(candidates)
        _,pts=available.pop(i)
        # Faces can start on another corner or the opposite pipe end.
        error=float(np.max(np.abs(points-pts)))
        if error>1e-4:
            # Compare whole XYZ triples, even if the vertex order changed.
            # The largest sweep uses ordered rings, so search only unmatched points.
            error=0.
            remaining=pts
            for point in points:
                distances=np.max(np.abs(remaining-point),axis=1)
                j=int(np.argmin(distances))
                error=max(error,float(distances[j]))
                remaining=np.delete(remaining,j,axis=0)
        errors.append(error)
    return max(errors,default=0)


bank,expected=snapshot(args.reference,False)
current,actual=snapshot(args.gallery,True)
assert expected.keys()==actual.keys(), (expected.keys()-actual.keys(),actual.keys()-expected.keys())
result=compare(bank,(*current[:2],current[2]['A1']))
for tag,pts in current[2].items():
    assert np.max(np.abs(pts-bank[2][tag]))<1e-5
errors={}
failures=[]
for name,pair in actual.items():
    try:
        errors[name]=1000*match(expected[name],pair)
        if errors[name]>.1:failures.append((name,errors[name]))
    except AssertionError:
        failures.append((name,'different counts, materials or views'))
print('Differences',failures)
assert not failures
result.update(collections=len(actual),comparison_mm=errors,maximum_mm=max(errors.values()))
args.gallery.with_suffix('.comparison.json').write_text(json.dumps(result,indent=2)+'\n')
print('Compared',len(actual),'gallery collections. Maximum difference (mm)',result['maximum_mm'])
