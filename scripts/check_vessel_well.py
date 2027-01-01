"""Check the standalone vessel geometry and the equipment interfaces against D-096."""
import argparse
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_reactor_site import compare, record, SITE
from vessel_interface import GROUPS, category, crossings, write_crossings, check_crossings


def inspect(path,installed,export=None):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()),load_ui=False)
    data = bpy.data
    assert not data.libraries
    if installed:
        assert SITE[0] in data.scenes['11 | Full installation'].collection.children
        objects = data.collections[SITE[0]].objects
        profiles = crossings(objects)
        if export:
            write_crossings(export,profiles)
        check_crossings(profiles)
        parts = [o for o in objects if category(o.name)]
    else:
        assert set(data.collections.keys())==set(GROUPS)
        all_groups = set(GROUPS)
        vessel = {k for k in GROUPS if k.startswith('Vessel')}
        views = [all_groups,vessel,all_groups-vessel,{'Vessel | Supports'},{'Vessel | Spider'},all_groups]
        for sc,expected in zip(sorted(data.scenes,key=lambda s:s.name),views,strict=True):
            assert set(sc.collection.children.keys())==expected, sc.name
            assert sc.camera and list(sc.collection.objects)==[sc.camera], sc.name
        parts = []
        for key in GROUPS:
            group = data.collections[key]
            assert group.objects and not group.children
            for ob in group.objects:
                assert category(ob.name)==key and ob.type=='MESH', ob.name
                parts.append(ob)
        assert len(set(parts))==len(parts)
        assert set(parts)=={o for o in data.objects if o.type!='CAMERA'}
    records = {}
    for ob in parts:
        data = record(ob,False,set())
        data['material_ids'] = [slot.material.name if slot.material else None for slot in ob.material_slots]
        records[category(ob.name),ob.name] = data
    return records


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path)
    parser.add_argument('reference',type=Path)
    parser.add_argument('--export',type=Path,help='Write measured interface inputs for review')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = inspect(args.model,False)
    expected = inspect(args.reference,True,args.export)
    compare(actual,expected)
    print(f'Matched {len(actual)} vessel and well objects in {len(GROUPS)} groups and all interface inputs.')
