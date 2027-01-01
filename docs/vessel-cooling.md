# D-096 vessel air cooling

[Compact Blender model](../outputs/vessel-cooling/WISTR-vessel-cooling.blend) · [Full model](../outputs/vessel-cooling/WISTR-vessel-cooling-full.blend) · [Fin geometry and interface counts](../outputs/vessel-cooling/checks.json)

Start with **scene 06** for a section through the vessel and well. The air path starts at the low inlet, rises along the well wall, turns down between the baffles and passes through the central opening under the vessel. The return passage runs past the fins to the collector on the spider rim. Scene 01 shows the two ducts out to the building interfaces.

| Scene | What to inspect |
| --- | --- |
| [01 · Vessel cooling](../outputs/vessel-cooling/overview.png) | Intake louvres, well, rim collector and raised exhaust to the stack connection |
| [02 · Fins](../outputs/vessel-cooling/fins.png) | Both fin banks, with gaps around the nozzles and tank attachments |
| [03 · Baffles and divider](../outputs/vessel-cooling/baffles.png) | Section through the inner and outer sheets, bottom divider and closure |
| [04 · Bottom turn](../outputs/vessel-cooling/bottom.png) | Central opening, support penetrations and divider from below |
| [05 · Rim collector and exhaust](../outputs/vessel-cooling/collector.png) | Rim intake, outlet transition and insulated exhaust fitting |
| [06 · Vessel cooling section](../outputs/vessel-cooling/section.png) | Cooling passages relative to the vessel, supports and concrete well |

## Ownership

The [cooling builder](../scripts/build_vessel_cooling.py) creates 49 parts in ten collections. Both fin banks belong to cooling even though they attach to the vessel. The [vessel and well](vessel-well.md) supply 61 structural parts for attachment and context. The [site](reactor-site.md) imports those structural collections directly and adds only the cooling collections from this file. Section views use camera clipping, so they add no geometry.

The building supplies the stack and wall openings. Fuel maintenance supplies the tanks and their internal air tubes. The [cover assembly](insulation-fit.md#standalone-covers) supplies the fixed insulation over the outlet. Use the assembled site to inspect those interfaces together. Steam generator air cooling is separate.

The [crossing records](../models/vessel-crossings.json) describe the tank contour, 24 attachment pads, 66 inner openings and 24 outer slots. The [air interface](../scripts/cooling_interface.py) identifies the three service penetrations in the exhaust sleeve. The site checks these against installed equipment. The current site gets all fin geometry from this assembly. The earlier `fins` target remains available for historical comparisons.

## Rebuild

Run from fastSaltModels. The first two commands check and build the two stages from local source. No prior Blender scene or sibling repository is required. Run the third command for previews.

```sh
python3 scripts/rebuild_plant.py vessel-cooling --check
python3 scripts/rebuild_plant.py vessel-cooling --run
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_vessel_cooling.py
```

## Verification

Compare with a preserved Full D-096 installation before rebuilding the site. Use the last command when only the cooling equipment has changed and the other upstream builds are current.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_vessel_cooling.py -- \
  outputs/vessel-cooling/WISTR-vessel-cooling-full.blend \
  outputs/sg-gallery-d096/WISTR-gallery-D096-full.blend
python3 scripts/rebuild_plant.py plant --from vessel-cooling --run
```

The [comparison](../scripts/check_vessel_cooling.py) matched the cooling parts and structural context against D-096, including mesh coordinates, face connectivity, transforms, visibility, finishes and placement in the site collections. The lower and upper banks retain 570 and 510 fin segments respectively. Both plant detail levels matched the saved [geometry records](../models/plant-d096-geometry.json). Airflow and heat removal remain separate engineering studies.
