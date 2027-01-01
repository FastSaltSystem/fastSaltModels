"""Compare the seated core to the detailed study and its installed D-096 subset."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/p) for p in ('scripts', 'models')]
import absorber_layout as layout
import core_interface as core
from check_reactor_site import compare, record
from geometry_signature import signature
from sector_interface import support_sector
from storage_installation import SITE

D = bpy.data


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    assert not D.libraries


def installed(path):
    load(path)
    scene = D.scenes['11 | Full installation']
    selected = {o.name: o for o in D.collections[SITE[0]].objects if support_sector(o.name)}
    assert len(selected) == 36 and all(n in scene.objects for n in selected)
    assert not [o.name for o in scene.objects if o.type == 'MESH' and
                core.classify(o.name) and o.name not in selected]
    # Locate each plug by the actual circular seal weld at the tube exit.
    welds = {}
    for i in core.SUPPORTS:
        for rank in range(1,4):
            for end in ('top','bottom'):
                ob = scene.objects[f'reactor.sector_plug_{i}.pair_{rank}_{end}_seal_weld.002']
                points = [ob.matrix_world @ vertex.co for vertex in ob.data.vertices]
                welds[i,rank,end] = sum(points, Vector()) / len(points)
    return {k:record(o,False,set()) for k,o in selected.items()}, welds


def mesh_record(ob):
    # Blender assigns sequential names to study cylinders. Compare by object ID.
    item = signature(ob)
    item.pop('data')
    item['finish'] = ob.active_material.name
    return item


def study(path):
    load(path)
    sc = D.scenes['Scene']
    bpy.context.window.scene = sc
    for key in ('maintenance_position','section_cutaway','sector_plug_detail_view','cap_service_view'):
        sc[key] = False
    sc.update_tag()
    bpy.context.view_layer.update()
    objects = [o for o in sc.objects if o.type == 'MESH' and core.classify(o.name)]
    assert len(objects) == 228, len(objects)
    # Apply the plant placement once to each root. Ignore only study display cuts.
    datum = D.objects.new('Installation datum', None)
    sc.collection.objects.link(datum)
    datum.location.z = layout.ORIGIN_Z
    datum.rotation_euler.z = math.radians(layout.ROTATION)
    roots = set()
    for ob in objects:
        for m in list(ob.modifiers):
            if m.type == 'BOOLEAN':
                assert m.name.startswith(('Study cutaway', 'Local plug inspection crop')), m.name
                ob.modifiers.remove(m)
        while ob.parent:
            ob = ob.parent
        roots.add(ob)
    for ob in roots:
        ob.parent = datum
    bpy.context.view_layer.update()
    for i in core.SUPPORTS:
        assert D.objects[f'reactor.sector_{i}'].location.length < 1e-6
    dg = bpy.context.evaluated_depsgraph_get()
    result = {}
    for ob in objects:
        mesh = D.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
        mesh.transform(ob.matrix_world)
        mesh.update()
        sample = D.objects.new('sample', mesh)
        result[ob.name] = mesh_record(sample)
        D.objects.remove(sample)
        D.meshes.remove(mesh)
    return result


def check(path, reference, welds, detailed):
    load(path)
    assert len(D.scenes) == 7 and all(sc.camera for sc in D.scenes)
    assert set(D.collections.keys()) == set(core.GROUPS.values())
    views = sorted(D.scenes, key=lambda sc: sc.name)
    expected_counts = (150, 228, 33, 13, 6, 12, 36)
    for scene, count in zip(views, expected_counts, strict=True):
        assert sum(o.type == 'MESH' for o in scene.objects) == count, scene.name
    assert set(views[-1].collection.children.keys()) == set(core.SUPPORTS.values())
    items, frames, offsets = {}, {}, {}
    for key,name in core.GROUPS.items():
        for ob in D.collections[name].objects:
            source = ob['source_id']
            assert ob.type == 'MESH' and not ob.parent and not ob.modifiers
            assert core.classify(source) == key and source not in items
            items[source] = mesh_record(ob)
            if key[1] == 'frame':
                assert ob['owner'] == f'reactor.sector_{key[0]}.core'
                frames[ob.name] = record(ob,False,set())
            elif key[1] == 'services':
                # Compare the axis of the actual end ring against the installed weld.
                vertices = [ob.matrix_world @ v.co for v in ob.data.vertices]
                z = max(v.z for v in vertices)
                ring = [v for v in vertices if abs(v.z-z)<1e-5]
                assert len(ring)==32, ob.name
                center = sum(ring, Vector()) / len(ring)
                pair = key[0], ob['pair_number'], ob['connection_type']
                offsets[pair] = (center-welds[pair]).xy.length
    assert len(items) == len(D.meshes) == 228
    compare(frames, reference)
    assert offsets.keys() == welds.keys() and max(offsets.values()) < 1e-5, offsets
    print(f'{path.name}: 36 support parts matched D-096 and 36 plug axes agreed '
          f'within {1000*max(offsets.values()):.5f} mm in plan.', flush=True)
    compare(items, detailed)
    print(f'Matched {len(items)} seated meshes against the reactor study.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path, nargs='+')
    parser.add_argument('--plant', type=Path, required=True)
    parser.add_argument('--study', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    frames, welds = installed(args.plant)
    detailed = study(args.study)
    for path in args.model:
        check(path, frames, welds, detailed)
