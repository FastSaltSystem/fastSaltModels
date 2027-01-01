"""Build and compare lighter display copies from the complete D-096 gallery."""
from pathlib import Path
import sys, json
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'src'))
from textual_graphics.blender_detail import PROFILES, DEFAULT_DETAIL, simplify_pipes

out = root / 'outputs/sg-pipe-detail'
out.mkdir(exist_ok=True, parents=True)
source = root / 'baselines/sg-gallery-d096-2026-12-31/WISTR-gallery-D096.blend'
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
views = [
    ('building', (0, 0, -3.50), (-.83, .42, .81), 29.5),
    ('runs', (-2.2, 4.7, -5.9), (-.92, .74, .63), 13.8),
    ('jackets', (-.25, 6.38, -8.23), (-.47, .90, .75), 3.32),
    ('lines', (3.2, 3.18, -1.45), (.41,-.73,1.5), 3.3),
]


def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    return bpy.data.collections['Current vessel, well, catwalk and fixed services']


def pictures(path, key):
    vessel = load(path)
    d = bpy.data
    sc = d.scenes.new('Temporary image comparison')
    bpy.context.window.scene = sc
    cam = d.objects.new('Comparison camera', d.cameras.new('Comparison'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.clip_end = 200
    sc.world = d.worlds.new('Comparison sky')
    sc.world.color = (.90,.94,.97)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.view_settings.view_transform = 'Standard'
    sh = sc.display.shading
    sh.light = 'STUDIO'
    sh.studio_light = 'paint.sl'
    sh.color_type = 'MATERIAL'
    sh.show_cavity = True
    sh.cavity_type = 'SCREEN'
    sh.curvature_ridge_factor = 1.25
    sh.curvature_valley_factor = 1.25
    sh.show_specular_highlight = False
    sc.display.render_aa = '16'
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1200
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    for name, target, eye, width in views:
        if name == 'building':
            sc.collection.children.link(vessel)
        if name == 'runs':
            sc.collection.children.unlink(vessel)
            for o in vessel.objects:
                if o.name.startswith(('TK-FM-', 'F-FM-', 'G-FM-', 'site.salt_distribution.', 'US-FM-')):
                    sc.collection.objects.link(o)
        if name == 'jackets':
            for o in list(sc.collection.objects):
                if o != cam and not ('.pair.' in o.name or o.name.startswith('site.salt_distribution.')):
                    sc.collection.objects.unlink(o)
        if name == 'lines':
            for o in list(sc.collection.objects):
                if o != cam:
                    sc.collection.objects.unlink(o)
            for o in vessel.objects:
                if o.name.startswith(('gas.', 'maintenance.station_', 'F-FM-', 'G-FM-', 'TK-FM-', 'US-FM-')):
                    sc.collection.objects.link(o)
        direction = Vector(eye).normalized()
        cam.location = Vector(target) + direction*65
        cam.rotation_euler = (-direction).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale = width
        sc.render.filepath = str(out / (key+'-'+name+'.png'))
        bpy.ops.render.render(write_still=True)


def build(key,sides,mm):
    vessel = load(source)
    d = bpy.data
    count = sum(len(m.vertices) for m in d.meshes)
    changed = simplify_pipes(vessel.objects, key)
    assert len(changed)>100 and len(d.scenes)==37
    dest = out / ('WISTR-gallery-'+key+'.blend')
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,copy=True,relative_remap=False)
    stats = dict(file=dest.name,bytes=dest.stat().st_size,baseline=source.stat().st_size,
                 sides=sides,tolerance_mm=mm,meshes_changed=len(changed),source_vertices=count,
                 vertices=sum(len(m.vertices) for m in d.meshes),changes=changed)
    (out/(key+'.json')).write_text(json.dumps(stats,indent=2)+'\n')
    print(key,stats['bytes'],stats['vertices'],flush=True)
    pictures(dest,key)


tests = PROFILES
if not args or 'original' in args:
    pictures(source,'original')
for key,(sides,tol) in tests.items():
    if not args or key in args:
        build(key,sides,tol)

def verify():
    from functools import lru_cache
    @lru_cache(None)
    def count(c):
        if c == bpy.data.collections['Source | five-section module']:
            return 1
        return sum(count(child) for child in c.children) + sum(
            count(o.instance_collection) for o in c.objects if o.instance_collection)
    def snapshot():
        count.cache_clear()
        d = bpy.data
        assert len(d.scenes)==37 and not d.libraries
        for title in ('10 | Installed gallery','11 | Full installation'):
            assert count(d.scenes[title].collection)==60
        return ([s.name for s in d.scenes],
                {o.name:(o.type,o.data.name if o.data else None,
                         tuple(x for row in o.matrix_basis for x in row),
                         tuple(slot.material.name if slot.material else None for slot in o.material_slots),
                         tuple(c.name for c in o.users_collection)) for o in d.objects})
    load(source)
    original = snapshot()
    for key in tests:
        dest = out / ('WISTR-gallery-'+key+'.blend')
        if not dest.exists():
            continue
        load(dest)
        sc,ob = snapshot()
        diff=[k for k,v in original[1].items() if ob.get(k)!=v]
        print(key, len(sc), len(ob),len(diff),diff[:4],len(bpy.data.meshes),flush=True)
        assert sc==original[0] and not diff and len(ob)==len(original[1])
        saved = json.loads((out/(key+'.json')).read_text())
        assert saved['vertices']==sum(len(m.vertices) for m in bpy.data.meshes)
        assert saved['bytes']==dest.stat().st_size
        for obj,(_,n) in saved['changes'].items():
            assert len(bpy.data.objects[obj].data.vertices)==n

if not args or 'verify' in args:
    verify()


def comparison():
    rows = []
    for key in ('fine','balanced','adaptive','light','compact'):
        path=out/(key+'.json')
        if not path.exists():
            return
        data=json.loads(path.read_text())
        rows.append(dict(key=key, size=round(data['bytes']/1048576,1),
                         saved=round((1-data['bytes']/data['baseline'])*100,1),
                         sides=str(data['sides']) if key!='adaptive' else '24 / 16',
                         tolerance=data['tolerance_mm'],file=data['file']))
    html="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>WISTR | Pipe detail comparison</title>
<style>
*{box-sizing:border-box}body{background:#f7f9fa;color:#163445;margin:0 auto;padding:20px 3vw 36px;max-width:1420px;font:16px/1.5 system-ui,sans-serif}
header,nav,footer,.line{display:flex;align-items:center;gap:10px;flex-wrap:wrap}h1{font-size:1.65rem;margin:0 auto 0 0;letter-spacing:-.03em}
p{margin:.45em 0 1em}a{color:#096564;text-underline-offset:3px}
button,select{font:inherit;padding:6px 10px;border-radius:5px;background:#fff;color:inherit;border:1px solid #b9cdd6;cursor:pointer}button[aria-pressed=true]{background:#085e5d;color:white;border-color:#085e5d}
nav{margin:12px 0}main{display:grid;grid-template-columns:minmax(0,1fr) 275px;gap:24px}
#pic{position:relative;overflow:hidden;aspect-ratio:1.6;background:#e7f0f5;--split:50%}
#pic img{position:absolute;inset:0;width:100%}#before{clip-path:inset(0 calc(100% - var(--split)) 0 0)}
#pic input{cursor:ew-resize;width:100%;height:100%;position:absolute;inset:0;margin:0;opacity:0}
#pic:focus-within{outline:3px solid #166da9}
#divider{position:absolute;top:0;bottom:0;left:var(--split);border-left:2px solid white;box-shadow:0 0 3px #324a54;pointer-events:none}
#divider:before{content:'↔';position:absolute;top:48%;left:-18px;width:35px;height:35px;line-height:32px;text-align:center;background:#fff;color:#184251;border-radius:50%;font-weight:bold;box-shadow:0 2px 6px #4565}
#pic span{position:absolute;top:12px;background:#173846e8;color:white;padding:4px 10px;border-radius:4px;font-size:.9rem;pointer-events:none}
#pic span:first-of-type{left:12px}#label{right:12px}h2{font-size:1.06rem;margin:0 0 8px}
#variants button{display:flex;justify-content:space-between;width:100%;margin-bottom:6px;font-variant-numeric:tabular-nums}
aside strong{font-size:1.45rem;color:#075d5d}aside p{font-size:.95rem}footer{border-top:1px solid #c7d5db;margin-top:15px;padding-top:12px;color:#465a64;font-size:.9rem}
.line{justify-content:space-between;margin-top:8px;font-size:.9rem} @media(max-width:850px){main{grid-template-columns:1fr}#variants button{width:100%}}
</style>
<header><h1>Pipe and insulation detail</h1><a href="../../baselines/sg-gallery-d096-2026-12-31/WISTR-gallery-D096.blend">Original Blender file · 89.8 MiB</a></header>
<p>Drag the divider over the bends and bands to compare the original on the left with a lighter model on the right.</p>
<nav aria-label="Camera view" id="views"></nav>
<main><section><div id="pic"><img id="after" alt="Reduced detail"><img id="before" alt="Original detail"><div id="divider"></div><span>Original</span><span id="label"></span>
<input type="range" min="0" max="100" value="50" aria-label="Original image percentage"></div>
<div class="line"><a id="left">Original at full resolution</a><button id="reset">Center divider</button><a id="right">Comparison at full resolution</a></div></section>
<aside><h2>Full model size</h2><div id="variants"></div><strong id="savings"></strong><p id="note"></p><a id="download">Open this Blender file</a>
<p>All copies retain 37 scenes and 60 steam generator modules. Only selected piping, traces and jackets around the vessel were simplified.</p>
</aside></main>
<footer>These are display copies. Use the original model for measurements and clearance checks. The path tolerance controls skipping intermediate sections and excludes changes to the number of sides. The two close-ups and piping view hide surrounding equipment.</footer>
<script>
const variants=ROWS, cameras={building:'Vessel and catwalk',runs:'Pipe runs',jackets:'Insulated bends',lines:'Small lines'};
const $=id=>document.getElementById(id), names={fine:'Fine',balanced:'Balanced',adaptive:'Adaptive',light:'Light',compact:'Compact'};
let current='DEFAULT_PROFILE',camera='jackets';
function group(id,keys,pick,make){keys.forEach(k=>{let b=document.createElement('button');b.dataset.key=k;b.innerHTML=make(k);b.onclick=()=>{pick(k);draw()};$(id).appendChild(b)})}
group('views',Object.keys(cameras),k=>camera=k,k=>cameras[k]);
group('variants',variants.map(v=>v.key),k=>current=k,k=>names[k]+'<span>'+variants.find(v=>v.key===k).size+' MiB</span>');
function draw(){
const item=variants.find(v=>v.key===current);
$('before').src=$('left').href='original-'+camera+'.png';$('after').src=$('right').href=current+'-'+camera+'.png';
$('label').textContent=names[current]+' · '+item.size+' MiB';
$('savings').textContent=item.saved+'% smaller';
$('note').textContent=(current==='adaptive'?'Round shells under 80 mm use 16 sides and larger ones use 24.':'Round shells use '+item.sides+' sides.')+(current==='DEFAULT_PROFILE'?' Standard viewing model.':'')+' Path tolerance is '+item.tolerance+' mm.';
$('download').href=item.file;document.querySelectorAll('button[data-key]').forEach(b=>b.setAttribute('aria-pressed',[current,camera].includes(b.dataset.key)))}
const slider=document.querySelector('input');slider.oninput=()=>$('pic').style.setProperty('--split',slider.value+'%');$('reset').onclick=()=>{slider.value=50;slider.oninput()};draw();
</script></html>"""
    (out/'index.html').write_text(html.replace('ROWS',json.dumps(rows)).replace('DEFAULT_PROFILE',DEFAULT_DETAIL))


comparison()
