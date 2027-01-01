# Installed insulation and lift clearance

[Installed Blender model](../outputs/insulation-fit/WISTR-insulation-fit.blend) · [Cover lifting model](../outputs/insulated-covers/WISTR-removable-covers.blend) · [Calculation review](https://github.com/FastSaltSystem/fastSalt/blob/main/calculations/geometry-reconciliation.md#generator-end-insulation)

D-096 retains the D-093 insulation geometry. The installed checks use the [reactor site](reactor-site.md) and [installed pumps](gallery-pumps.md). Use scene 11 for the complete installation and scene 20 for the open building.

| View | What to inspect |
| --- | --- |
| [26 · Salt](../outputs/insulation-fit/salt.png) | Recessed pipe penetrations and the relocated jacket steps |
| [27 · Steam and feedwater](../outputs/insulation-fit/steam.png) | Low transitions through separate openings |
| [28 · Gas](../outputs/insulation-fit/gas.png) | Original slot and elbow at the collector |
| [29 · Covers](../outputs/insulation-fit/covers.png) | Raised skins and the lower stationary outlet |

Each generator end reserves 450 mm of wool plus 6 mm for both facings. Extending outward by 326 mm preserves the 23.60 m inner length and gives 24.512 m overall. The salt jacket step begins 9 mm beyond the face. A 65 mm shift of the salt-side guardrail leaves 34 mm at the closest panel. The base plate, pipe bores and pipe routes stay in place. The [installed checks](../outputs/insulation-fit/checks.json) test the end meshes against direct equipment and screen the repeated bank geometry at the added depth. The openings and dry clearances are nominal. The model does not establish hot movement, edge seals, tooling space or panel withdrawal.

## Standalone covers

Run `python3 scripts/rebuild_plant.py insulated-covers --run` from fastSaltModels. The [builder](../scripts/build_removable_covers.py) uses Python and the [shared insulation specification](https://github.com/FastSaltSystem/fastSalt/blob/main/design/engineering/insulation.toml) with empty outputs. Open the [Compact model](../outputs/insulated-covers/WISTR-removable-covers.blend) for inspection. The site imports seven collections from the [Full model](../outputs/insulated-covers/WISTR-removable-covers-full.blend). Only the maintenance views contain the raised copy and the common lifting head.

| Scene | What to inspect |
| --- | --- |
| [01 · Seated covers](../outputs/insulated-covers/seated.png) | Six removable sectors and the separate orange exhaust jacket |
| [02 · Lift](../outputs/insulated-covers/lift.png) | Sector 2 raised 2.55 m in the cover model |
| [03 · Fixed exhaust insulation](../outputs/insulated-covers/outlet.png) | Sector 2 and its joint with the stationary exhaust jacket |
| [04 · Pickup](../outputs/insulated-covers/pickup.png) | Two-bar tool with the 40 mm stroke taken up |
| [05 · Underside](../outputs/insulated-covers/underside.png) | Service channels and four hook recesses on sector 2 |

The moving cover tops rise 260 mm. The highest service roof leaves 514 mm vertically, including 14 mm beyond the 500 mm layer. The raised bearing boxes avoid cutting the insulation under the moving shoulders. The common pickup center lies 2.697 m along and 0.086 m transverse to the sector bisector, referenced to envelope volume. Bar pitch stays 750 mm. The fixed exhaust jacket and 6 mm radial joint remain unchanged. [Cover checks](../outputs/insulated-covers/fit.json) cover the two tool stops and 29 positions per lift. The installed check repeats the lift against direct building meshes. Actual mass distribution, internal framing, pickup attachment strength and complete crane motion remain open.

The [envelope builder](../scripts/cover_envelopes.py) cuts recesses from the same sector-cap hook geometry used in the reactor. The temporary hooks are discarded. At assembly the site checks all 24 hook positions against the saved bounds within 0.001 mm. The installed lift test also checks that the fixed outlet contacts only the annular intake.

## Rebuild and compare

The first command generates the standalone file and five stills. For a change confined to the covers, the second command rebuilds the six affected stages using current upstream files. If the common hook geometry or insulation specification changes, rebuild the other affected inputs too.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_removable_covers.py -- --insulated
python3 scripts/rebuild_plant.py plant --from insulated-covers --run
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_insulated_covers.py -- \
  outputs/insulated-covers/WISTR-removable-covers-full.blend /path/to/reference/WISTR-gallery-D096-full.blend
```

Use a pre-change reference for the comparison. Append `--lifting-reference /path/to/earlier/WISTR-removable-covers.blend` to compare the common tool with scene 61 of the earlier study. Its primitive mesh names depend on the original scene, so the tool check compares named objects, geometry, transforms and finishes. Run the [cross-repository checks](https://github.com/FastSaltSystem/fastSalt/blob/main/calculations/geometry-reconciliation.md) after rebuilding. The [T-grid study](tgrid-insulation-cover.md) documents the separate internal cassette concept.

## Verification

Blender 5.2.2 reproduced all 372 moving objects and the three fixed exhaust pieces in D-096. All 29 lifting-head objects matched the earlier pickup study. Both detail levels passed the comparison. Rebuilding the six affected stages with unchanged upstream inputs reproduced both D-096 plant geometry records and the four installed reports. The six installed lifts cleared the surrounding equipment at all 29 sampled heights. These checks cover static geometry and sampled motion.
