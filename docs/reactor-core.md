# Reactor core

[Open the Compact model](../outputs/reactor-core/WISTR-reactor-core.blend) · [Full model](../outputs/reactor-core/WISTR-reactor-core-full.blend) · [Geometry checks](../outputs/reactor-core/checks.json)

The six seated sectors build from local Python sources in plant coordinates. The [reactor study](reactor-study.md) remains the reference for the sector solids, reflectors, tubes and lifting attachments. The installed D-096 plant shows only the tubing support frames from this assembly.

## Views

| Scene | What to look for |
| --- | --- |
| [01 · Six fuel sectors](../outputs/reactor-core/sectors.png) | Fuel tank envelopes, upper lifting attachments, service tubes and frames with the reflectors hidden |
| [02 · Core and reflectors](../outputs/reactor-core/assembled.png) | Complete seated assembly with the stationary supports below |
| [03 · Sector 1 with reflectors](../outputs/reactor-core/sector.png) | Radial edge of one sector and the service passages |
| [04 · Sector 1 tank and tubing](../outputs/reactor-core/tank.png) | Tank, tubing and attached frame isolated from the reflector layers |
| [05 · Coolant passages](../outputs/reactor-core/plan.png) | Plan of the six perforated tank envelopes |
| [06 · Sector 1 service tubes and frame](../outputs/reactor-core/tubes.png) | Three tube pairs and the frame leading to the plug |
| [07 · Installed tubing supports](../outputs/reactor-core/frames.png) | The six frame collections imported by the site |

The [reactor study parameters](../models/wistr_reactor.py) define an **illustrative** coolant passage pattern. The solids show open bores through the three layers. Individual coolant tube walls and internal fuel region partitions are outside the scope of this geometry. Use the engineering studies for the hydraulic tube count and dimensions.

## Assembly boundary

The [builder](../scripts/build_reactor_core.py) uses the same sector, pickup and tubing routines as the reactor study. Each sector contains one tank envelope, four reflector and separator pieces, six service tubes, 16 pickup parts and six tubing support parts. Thirty stationary support parts bring the total to 228 meshes. The [interface](../scripts/core_interface.py) names each collection. The [caps and plugs](sector-caps.md) and [absorber system](absorber-system.md) remain separate. Linkages, locks, removal tools and motion are in the reactor study.

The [site](reactor-site.md) takes only the six support collections from the Full core model. They replace the copies previously supplied by the caps model. The historical object names retain the sector plug prefix. The cap review still shows the frames for context. No duplicate enters the plant.

## Rebuild

Run from fastSaltModels with Blender 5.2. No sibling repository, checkpoint, vessel model or previous output is required. The first command builds the models and report. The second also renders the seven views.

```sh
python3 scripts/rebuild_plant.py reactor-core --run
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_reactor_core.py
```

After a local core edit, `python3 scripts/rebuild_plant.py plant --from reactor-core --run` rebuilds the six affected stages using the existing upstream products. Changes to shared dimensions may also require regeneration of the caps, vessel and other assemblies. Use a complete [plant rebuild](plant-rebuild.md) for shared edits.

## Verification

The [comparison](../scripts/check_reactor_core.py) requires a preserved Full D-096 installation and the working reactor study. These are comparison inputs only.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_reactor_core.py -- \
  outputs/reactor-core/WISTR-reactor-core.blend outputs/reactor-core/WISTR-reactor-core-full.blend \
  --plant outputs/sg-gallery-d096/WISTR-gallery-D096-full.blend \
  --study outputs/reactor-study/wistr-reactor-study.blend
```

- Both standalone files reproduced all 228 seated meshes from the detailed study. The checker disables presentation cuts, seats the moving sector and places the study at the plant datum in memory. It compares geometry, topology and finishes by source object ID. Automatic mesh datablock numbers differ between studies.
- The study cuts the sector 3 pickup reliefs in the raised pose. The standalone builder uses the same Blender rotation precision during that step and reseats the sector before export.
- All 36 frame parts matched the installed D-096 model at `f8faa67`. Across all 36 service tube ends the largest horizontal offset from the corresponding installed plug weld center was 0.0012 mm. This measures agreement between models only.
- The builder checked 257 open passages per sector through the bottom reflector, tank and top reflector. All 1,542 illustrative passages aligned. These checks establish model consistency only.

A 28-stage rebuild from empty outputs reproduced the 3,370 site objects and the current Compact and Full D-096 geometry records. The site, pump installation, insulation, gallery and frame reports were byte-identical to the previous files. The eight known inspection-tool conflicts in the gallery remain open.
