"""Compare the local storage model with a previous TK-401 study or installed plant."""
import argparse
from pathlib import Path
import sys

import bpy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/'scripts'))
from storage_installation import STORAGE

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("reference", type=Path)
parser.add_argument("model", type=Path, nargs="?",
                    default=root/"outputs/coolant-storage-standalone/WISTR-coolant-storage-full.blend")
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
study = ("TK-401 | bare tank", "TK-401 | volume cross section", "TK-401 | section through wall")


def signature(obj):
    data = obj.data
    common = (obj.type, tuple(tuple(row) for row in obj.matrix_world),
              tuple(obj.active_material.diffuse_color),
              tuple((m.type, m.width, m.segments) for m in obj.modifiers if m.type == "BEVEL"))
    if obj.type == "MESH":
        return common + (tuple(v.co[:] for v in data.vertices),
                         tuple(p.vertices[:] for p in data.polygons))
    assert obj.type == "CURVE", obj.name
    return common + (data.bevel_depth, data.bevel_resolution, data.use_fill_caps,
                     tuple((s.type, tuple(p.co[:] for p in s.points)) for s in data.splines))


def snapshot(path, standalone):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    data = bpy.data
    assert not data.libraries
    installed = data.scenes.get("11 | Full installation")
    if standalone:
        assert len(data.scenes) == 7
        assert set(data.collections.keys()) == set(STORAGE + study)
        assert all(sc.camera for sc in data.scenes)
    elif installed:
        assert all(name in installed.collection.children for name in STORAGE)
    names = STORAGE if installed else STORAGE + study
    return {name: {obj.name: signature(obj) for obj in data.collections[name].objects}
            for name in names}


reference = snapshot(args.reference, False)
model = snapshot(args.model, True)
for group, before in reference.items():
    after = model[group]
    assert before and before.keys() == after.keys(), (group, before.keys() ^ after.keys())
    for name, values in before.items():
        assert after[name] == values, (group, name)
print(f"Matched {sum(map(len, reference.values()))} objects in {len(reference)} storage collections.")
