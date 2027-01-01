"""Compare all placed meshes in the independent generator with both D-096 views."""
from pathlib import Path
import argparse
import json
import sys
import bpy

root = Path(__file__).resolve().parents[1]
out = root/'outputs/sg-bank-d096'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('reference', type=Path)
parser.add_argument('bank', type=Path, nargs='?', default=out/'WISTR-bank-D096.blend')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
D = bpy.data
sys.path.insert(0, str(root/'scripts'))
from sg_bank_geometry import compare, installed_geometry, standalone_geometry


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
    if D.libraries:
        raise ValueError('External library in '+str(path))


load(args.reference)
installed = installed_geometry(D)
load(args.bank)
result = dict(reference=args.reference.name, model=args.bank.name,
              **compare(installed, standalone_geometry(D)))
print(json.dumps(result,indent=2))
args.bank.with_suffix('.comparison.json').write_text(json.dumps(result,indent=2)+'\n')
