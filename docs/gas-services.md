# Gas Services

[Compact Blender model](../outputs/gas-services/WISTR-gas-services.blend) · [Annotated plan](../outputs/gas-services/distribution.png) · [Interface checks](../outputs/gas-services/checks.json)

The shared nitrogen source, distribution piping and two separate return routes build in plant coordinates. The [builder](../scripts/build_gas_services.py) starts with an empty Blender session. It reads the coolant P&ID from `../fastSalt/design/pids/coolant-system/coolant-gallery.toml` alongside local Python sources. No earlier Blender scene is required.

## Where to look

| Scene | Contents |
| --- | --- |
| [01 · D-096 gas services](../outputs/gas-services/services.png) | All 69 installed objects at modeled scale. Use this scene to measure the geometry. |
| [02 · Nitrogen tank and vaporizer](../outputs/gas-services/source.png) | B-601 skid, tank, vaporizer and guards. |
| [03 · Distribution and returns](../outputs/gas-services/distribution.png) | Plan with enlarged lines. Blue indicates nitrogen, magenta the coolant return and purple the seal return. Dots locate the six branch connections. |
| [04 · Room feeds](../outputs/gas-services/rooms.png) | N-601 to gas treatment and N-602 to fuel recycling appear here for review alongside the installed N-603 feed. |

**Open discrepancy.** The coolant P&ID calls for N-601 and N-602. Both routes exist in the earlier utility study but are absent from the installed D-096 views. Scene 04 keeps them separate pending a decision on installation. The plant imports only the two collections below. It omits the plan markings and the review routes.

## Ownership and interfaces

| Collection | Scope |
| --- | --- |
| `Pump service \| nitrogen source and coolant receiver` | 67 parts including B-601, the run through J-600 to H-601, supports, N-603 to B-401 and the G-403 return to the top of B-404. |
| `Gas services \| pump headers` | Two continuous routes for N-604 / H-604 from J-600 and H-404 / G-404 to the side of B-404. |

The [interface definitions](../scripts/gas_interface.py) check P&ID endpoints and pump assignments. [Pump installation](gallery-pumps.md) joins the headers to P-101 through P-103. It owns the six local branches, three PDCV-604 regulators and sensing hardware. The fuel maintenance and absorber systems retain their dedicated lines. Building openings stay with the site.

The model preserves the installed B-401 position, 2.60 m north of the earlier study. It also retains the inactive, tool-free Boolean modifier on the nitrogen pad and the original tank-head face order for comparison with the D-096 records.

## Rebuild

Run from the fastSaltModels root with Blender 5.2. The first command checks inputs. The second generates Compact and Full files and the JSON report. The optional third command also renders all four local previews.

```sh
python3 scripts/rebuild_plant.py gas-services --check
python3 scripts/rebuild_plant.py gas-services --run
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_gas_services.py
```

To refresh an existing installation after a Gas Services edit, run `python3 scripts/rebuild_plant.py plant --from gas-services --run`. This rebuilds Gas Services, the pump installation, insulation and the plant. A change to the shared [pump row location](../scripts/pump_row.py) also affects circulation. Use a complete [plant rebuild](plant-rebuild.md) in that case.

## Verification

Compare with a preserved Full D-096 installation. Replace the last argument with its path. For the Compact comparison, omit `-full` from the first filename.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_gas_services.py -- outputs/gas-services/WISTR-gas-services-full.blend /path/to/WISTR-gallery-D096-full.blend
```

Both standalone files matched all 69 shared objects in D-096 scenes 10 and 11. The comparison checks geometry, transforms, materials, visibility, modifiers and scene membership. All ten measured endpoint and junction offsets were under 0.001 mm. The pump installation check confirmed all six local connections and three regulators.

A clean 27-stage build matched the current Compact and Full plant records with 37 scenes, 9,412 objects and 7,643 meshes. The pump, insulation, gallery and frame reports matched the previous installation byte for byte. The frame report still flags eight inspection-tool conflicts at the end modules. These are geometry and interface checks only. Gas flow, pressure regulation and support adequacy require separate engineering analysis.
