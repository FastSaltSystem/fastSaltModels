"""Export physical centerlines from the six insulated generator gallery."""
import bpy
import numpy as np
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]/'outputs'
bpy.ops.wm.open_mainfile(filepath=str(root/'sg-wool-panels/WISTR-wool-panels.blend'),load_ui=False)
def col(n):
    return bpy.data.collections[n]

import re
pipes={}
for k in 'ABC':
 for o in col('Loop '+k+' | new connections').objects:
    if not re.match(k+r'(?:[12] (?:hot|cold) tie| (?:hot supply|cold|suction|hot collector|cold collector))(?:\.\d+)?$',o.name):continue
    name=o.name.split('.')[0]
    N=64 if name==k+' cold' else 48
    x=np.array([o.matrix_basis@v.co for v in o.data.vertices],dtype=float).reshape(-1,N,3)
    centers=x.mean(1)
    radii=np.linalg.norm(x-centers[:,None,:],axis=2)
    assert np.max(np.ptp(radii,axis=1))<.0001
    length=np.linalg.norm(np.diff(centers,axis=0),axis=1).sum()
    assert name not in pipes
    pipes[name]=dict(length_m=round(float(length),6),bore_m=1.0 if 'tie' in name else 1.425,start_m=centers[0].round(5).tolist(),end_m=centers[-1].round(5).tolist())
assert len(pipes)==27

out=root/'coolant-storage'
out.mkdir(exist_ok=True)
(out/'coolant-inventory-routes.json').write_text(json.dumps(pipes,indent=2,sort_keys=True)+'\n')
