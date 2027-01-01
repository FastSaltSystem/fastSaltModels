"""Compare all cooling parts and the structure shown for context with D-096."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_reactor_site import record, compare, SITE
from cooling_interface import category, GROUPS, DUCTS, check_sleeve
from vessel_interface import GROUPS as STRUCTURE, category as structure_category


def read(path, installed):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    d = bpy.data
    assert not d.libraries
    parts = {}
    if installed:
        check_sleeve(d.collections[SITE[0]].objects)
        collections = [SITE[0],SITE[3]]
    else:
        collections = [*GROUPS,*STRUCTURE]
        assert set(d.collections.keys())==set(collections)
        assert len(d.scenes)==6 and all(sc.camera for sc in d.scenes)
        assert sum(o.type=='MESH' for o in d.objects)==110
    for name in collections:
        group = d.collections[name]
        assert not group.children and group.objects
        for ob in group.objects:
            key = category(ob.name) or structure_category(ob.name)
            if installed:
                if not key:
                    continue
                assert name==SITE[3 if key in DUCTS else 0], ob.name
            else:
                assert key==name, ob.name
            assert ob.type=='MESH' and (key,ob.name) not in parts
            data = record(ob,False,set())
            label = ob.active_material.name
            if not installed and key in GROUPS:
                label = {'Couplings':'Couplings.001','rail':'rail.001'}.get(ob['cooling_finish'],ob['cooling_finish'])
            data['site_finish'] = label
            parts[key,ob.name] = data
    assert sum(k in GROUPS for k,n in parts)==49 and len(parts)==110
    return parts


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    compare(read(args.model,False),read(args.reference,True))
    print('Matched 49 vessel cooling parts and 61 structural context parts.')
