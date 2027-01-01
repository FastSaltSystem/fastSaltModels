"""Join the independent D-096 gallery to the plant at the coolant and turbine headers."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from coolant_interface import check_circulation
from turbine_interface import check_connections
from storage_installation import append_groups, site_with_storage

src=Path(__file__).resolve().parents[1]/'outputs'
dest=src/'sg-installed'
dest.mkdir(exist_ok=True)
D=bpy.data
bpy.ops.wm.read_factory_settings(use_empty=True)
win=bpy.context.window
circulation=src/'coolant-circulation/WISTR-coolant-circulation-full.blend'
turbine=src/'turbine-d096/WISTR-turbine-D096-full.blend'
trunk,=append_groups(turbine, ['Pipes | steam and feedwater'])
loops=append_groups(circulation, ['Loop '+k+' | new connections' for k in 'ABC'])
context,exterior=site_with_storage(src)
context.extend(exterior)
# The older panel file reserved "Frame" for the turbine. Keep its material
# identifiers stable now that the panel study is absent from this build.
cut_frame=D.objects['Cut edge'].active_material
if cut_frame.name=='Frame':
    cut_frame.name='Frame.001'
# The gallery supplies the collectors and branches. Keep one copy of each.
assert all(len(c.objects)==7 for c in loops)
assert len(trunk.objects)==2
temp=D.scenes.new('Site interfaces')
win.scene=temp
for c in context+[trunk,*loops]:
    temp.collection.children.link(c)
for sc in list(D.scenes):
    if sc!=temp:D.scenes.remove(sc)
D.orphans_purge(do_recursive=True)
context.extend(append_groups(turbine, ["Turbine hall | machinery and piping", "Site | turbine exterior"]))
with D.libraries.load(str(src/'sg-gallery-standalone/WISTR-standalone-gallery-full.blend')) as (lib,add):
    add.scenes=[s for s in lib.scenes if int(s[:2])<=15]
assert len(add.scenes)==15
pumps,=append_groups(circulation, ['Circulation pumps | existing locations'])
# Blender appends the already adjusted lower-flange fasteners without
# their discarded meshes. Preserve D-096 mesh IDs in the combined file.
unit=D.collections['Mixed-flow cartridge | complete pump']
heads=[o for o in unit.objects if o.name.startswith('Hex head')]
for o in heads:
    o.data.name = 'Installed '+o.name
serial = max(int(o.name.split('.')[-1]) for o in heads)
for o in heads:
    if o.get('nozzle_clearance'):
        serial += 1
        o.data.name = f'Hex head.{serial:03}'
    else:
        o.data.name = o.name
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
check_circulation(pumps, loops, loops, site)
win.scene=site
D.scenes.remove(temp)
D.orphans_purge(do_recursive=True)
assert all(o.library is None and (not o.data or not o.data.library) for o in D.objects)
assert len(D.scenes)==15
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(dest/'WISTR-installed-gallery.blend'),compress=True)
