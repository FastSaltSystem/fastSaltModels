"""Join the independent D-096 gallery to the plant at the coolant and turbine headers."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from turbine_interface import check_connections
from storage_installation import append_groups, site_with_storage

src=Path(__file__).resolve().parents[1]/'outputs'
dest=src/'sg-installed'
dest.mkdir(exist_ok=True)
D=bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
win=bpy.context.window
source=src/'sg-gallery-counterflow/WISTR-gallery-counterflow.blend'
turbine=src/'turbine-d096/WISTR-turbine-D096-full.blend'
trunk,=append_groups(turbine, ['Pipes | steam and feedwater'])
pumps,*loops=append_groups(source, ['Circulation pumps | existing locations',
                                        *['Loop '+k+' | new connections' for k in 'ABC']])
context,exterior=site_with_storage(src)
context.extend(exterior)
# The older panel file reserved "Frame" for the turbine. Keep its material
# identifiers stable now that the panel study is absent from this build.
cut_frame=D.objects['Cut edge'].active_material
if cut_frame.name=='Frame':
    cut_frame.name='Frame.001'
# Keep site pipe runs only. The gallery owns the collectors and branch pipes.
for c in loops:
    for ob in list(c.objects):
        if ' tie' in ob.name or ' collector' in ob.name:
            c.objects.unlink(ob)
    assert len(c.objects)==7, [o.name for o in c.objects]
assert len(trunk.objects)==2
temp=D.scenes.new('Site interfaces')
win.scene=temp
for c in context+[pumps,trunk,*loops]:
    temp.collection.children.link(c)
for sc in list(D.scenes):
    if sc!=temp:D.scenes.remove(sc)
D.orphans_purge(do_recursive=True)
context.extend(append_groups(turbine, ["Turbine hall | machinery and piping", "Site | turbine exterior"]))
with D.libraries.load(str(src/'sg-gallery-standalone/WISTR-standalone-gallery-full.blend')) as (lib,add):
    add.scenes=[s for s in lib.scenes if int(s[:2])<=15]
assert len(add.scenes)==15
site=D.scenes['11 | Full installation']
gallery=D.scenes['10 | Installed gallery']
for c in context:site.collection.children.link(c)
for sc in (site,gallery):
    sc.collection.children.link(pumps)
    for c in [trunk,*loops]:
        imported=next(g for g in sc.collection.children if g.name.startswith(c.name+'.'))
        if sc==site:
            for ob in imported.objects:c.objects.link(ob)
        sc.collection.children.unlink(imported)
        sc.collection.children.link(c)
assert len(trunk.objects)==16 and all(len(c.objects)==17 for c in loops)
check_connections(D.collections['Turbine hall | machinery and piping'], trunk, installed=True)
win.scene=site
D.scenes.remove(temp)
D.orphans_purge(do_recursive=True)
assert all(o.library is None and (not o.data or not o.data.library) for o in D.objects)
assert len(D.scenes)==15
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'WISTR-installed-gallery.blend'),compress=True)
