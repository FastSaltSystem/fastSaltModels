"""Compare installed meshes with D-096 and in-vessel parts with the detailed maintenance study."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from absorber_interface import category, INTERNAL, GROUPS
from check_reactor_site import record, compare
from storage_installation import SITE


def read(path, source):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False)
    d = bpy.data
    assert not d.libraries
    if source=='maintenance':
        sc = d.scenes['04   Complete installation']
        bpy.context.window.scene = sc
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        objects = list(sc.objects)
    elif SITE[0] in d.collections:
        objects = d.collections[SITE[0]].objects
    else:
        objects = [o for g in GROUPS.values() for o in d.collections[g].objects]
        assert len(objects)==850==sum(o.type=='MESH' for o in d.objects)
    result = {}
    for ob in objects:
        key = category(ob.name)
        if ob.type!='MESH' or not key:
            continue
        if source=='maintenance':
            if key not in INTERNAL:
                continue
            mesh = d.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
            mesh.transform(ob.matrix_world)
            mesh.update()
            tmp = d.objects.new('check',mesh)
            data = record(tmp,False,set())
            data['data'] = ob.name
        else:
            data = record(ob,False,set())
        assert ob.name not in result, ob.name
        result[ob.name] = data
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('model','reference','maintenance'):
        parser.add_argument(key,type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = read(args.model,'model')
    expected = read(args.reference,'site')
    internal = read(args.maintenance,'maintenance')
    assert len(internal)==174
    if len(expected)==850:
        compare({n:v for n,v in expected.items() if category(n) in INTERNAL},internal)
        expected = {n:v for n,v in expected.items() if category(n) not in INTERNAL}
    assert len(expected)==676
    compare(actual,expected | internal)
    print('Matched 676 D-096 meshes and 174 internal maintenance-study meshes.')
