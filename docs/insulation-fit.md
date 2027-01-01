# Installed insulation and lift clearance

[Installed Blender model](../outputs/insulation-fit/WISTR-insulation-fit.blend) · [Cover lifting model](../outputs/insulated-covers/WISTR-removable-covers.blend) · [Calculation review](https://github.com/FastSaltSystem/fastSalt/blob/main/calculations/geometry-reconciliation.md#generator-end-insulation)

D-093 builds on the [installed pumps](gallery-pumps.md) and [double-fin vessel](tank-air.md). Keep the original builds for comparison. Use scene 11 for the complete installation and scene 20 for the open building.

| View | What to inspect |
| --- | --- |
| [26 · Salt](../outputs/insulation-fit/salt.png) | Recessed pipe penetrations and the relocated jacket steps |
| [27 · Steam and feedwater](../outputs/insulation-fit/steam.png) | Low transitions through separate openings |
| [28 · Gas](../outputs/insulation-fit/gas.png) | Original slot and elbow at the collector |
| [29 · Covers](../outputs/insulation-fit/covers.png) | Raised skins and the lower stationary outlet |
| [59 · Lift](../outputs/insulated-covers/lift.png) | Sector 2 raised 2.55 m in the cover model |
| [61 · Pickup](../outputs/insulated-covers/pickup.png) | Two-bar tool with the 40 mm stroke taken up |

Each end reserves 450 mm of wool plus 6 mm for both facings. Extending outward by 326 mm preserves the 23.60 m inner length and gives 24.512 m overall. The salt jacket step begins 9 mm beyond the face. A 65 mm shift of the salt-side guardrail leaves 34 mm at the closest panel. The base plate, pipe bores and pipe routes stay in place. The [installed checks](../outputs/insulation-fit/checks.json) test the end meshes against direct equipment and screen the repeated bank geometry at the added depth. The openings and dry clearances are nominal. The model does not establish hot movement, edge seals, tooling space or panel withdrawal.

The moving cover tops rise 260 mm. The highest service roof leaves 514 mm vertically, including 14 mm beyond the 500 mm layer. The raised bearing boxes avoid cutting the insulation under the moving shoulders. The common pickup center lies 2.697 m along and 0.086 m transverse to the sector bisector, referenced to envelope volume. Bar pitch stays 750 mm. The fixed exhaust jacket and 6 mm radial joint remain unchanged. [Cover checks](../outputs/insulated-covers/fit.json) cover the two tool stops and 29 positions per lift. The installed check repeats the lift against direct building meshes. Actual mass distribution, internal framing, pickup attachment strength and complete crane motion remain open.

## Rebuild

Place fastSalt and fastSaltModels side by side. Start with a current plant build. From fastSaltModels, rebuild the insulated covers and their dependent stages with Blender 5.2 and the shared [input file](https://github.com/FastSaltSystem/fastSalt/blob/main/design/engineering/insulation.toml).

```sh
python3 scripts/rebuild_plant.py insulation --from insulated-covers --run
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_insulation_fit.py
```

The [reactor site](reactor-site.md) installs the covers and records their fit data. The second command also renders the installed views. Run the [cross-repository checks](https://github.com/FastSaltSystem/fastSalt/blob/main/calculations/geometry-reconciliation.md) after rebuilding.
