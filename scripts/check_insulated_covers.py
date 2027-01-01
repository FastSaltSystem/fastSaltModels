"""Compare installed cover parts with D-096 and optionally the head with an earlier lift study."""
import argparse
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_reactor_site import compare, record


def read(path, scene):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    assert not bpy.data.libraries
    bpy.context.window.scene = bpy.data.scenes[scene]
    bpy.context.view_layer.update()
    return bpy.context.scene.objects


def installed(objects, standalone):
    parts = {}
    for ob in objects:
        if ob.name.startswith(('Cover 0','Insulation ')):
            key = 'moving', ob.name
        elif ob.name.startswith('Exhaust | separate insulation.') and ob.type == 'MESH':
            # The site flattens the fixed parent, preserving each world transform.
            if standalone:
                world = ob.matrix_world.copy()
                ob.parent = None
                ob.matrix_world = world
            key = 'fixed', ob.name + ('.001' if standalone else '')
        else:
            if standalone and ob.type not in ('LIGHT','CAMERA'):
                assert ob.name == 'Exhaust | separate insulation'
            continue
        parts[key] = record(ob,False,set())
    assert len(parts)==375 and sum(k=='fixed' for k,n in parts)==3
    return parts


def head(objects):
    parts = {}
    for ob in objects:
        if ob.name.startswith(('Two-bar head','Common head | cover 2')):
            item = record(ob,False,set())
            # Blender numbers primitive meshes according to the rest of the scene.
            item.pop('data',None)
            parts['head',ob.name] = item
    assert len(parts)==29
    return parts


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path)
    parser.add_argument('reference',type=Path)
    parser.add_argument('--lifting-reference',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    actual = installed(read(args.model,'01 | Seated covers'),True)
    tool = head(bpy.data.scenes['04 | Two-bar pickup'].objects)
    compare(actual,installed(read(args.reference,'11 | Full installation'),False))
    print('Matched 372 moving objects and 3 fixed exhaust pieces against D-096.')
    if args.lifting_reference:
        compare(tool,head(read(args.lifting_reference,'61   Covers | two-bar pickup')))
        print('Matched 29 lifting head objects against the earlier pickup study.')
