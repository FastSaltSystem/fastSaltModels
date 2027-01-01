# Reactor building coolant pumps

The [insulation revision](insulation-fit.md) builds on this installation and preserves the pump routes.

[Blender model](../outputs/gallery-pumps/WISTR-gallery-pumps.blend) · [Ten views](../outputs/gallery-pumps/index.html) · [Geometry checks](../outputs/gallery-pumps/checks.json)

The [braced gallery](sg-transverse-plenum.md) now uses three instances of the [mixed-flow pump](salt-pump.md) on the original frames. P-101, P-102 and P-103 retain the A, B and C suction and discharge centerlines. At each side discharge the jacket tapers to the nozzle, with 280 mm of exposed neck. The two adjacent lower bolt heads and washers move apart by 5.625 degrees per side in the installed copy.

The blue supply takes clean nitrogen from the N-600 run downstream of the vaporizer. The purple line collects leakage above each graphite seal and terminates at the side of B-404 in the Gas Management and Treatment Building. G-403 still enters the top. The two new headers are separate from H-401, fuel off-gas and absorber services. The header OD of 50 mm and pump branch OD of 25 mm are illustrative. The [Gas Services subsystem](gas-services.md) supplies the nitrogen skid, stations and shared pump headers. The pump installation supplies the local branches and regulators. B-401 and the ends of N-603 and G-403 move 2.60 m north to clear the curved partition of the enlarged TK-401 bay.

## Mechanical nitrogen regulators

[Coolant P&ID Sheet 6](https://github.com/FastSaltSystem/fastSalt/blob/2ab4aa6/design/pids/coolant-system/README.md#coolant-pump-seal-gas) assigns one self-operated differential-pressure regulator to each pump. The installed model uses the same tags.

| Pump | Nitrogen branch | Regulator | Leakage branch |
| --- | --- | --- | --- |
| P-101 | N-604A | PDCV-604A | G-404A |
| P-102 | N-604B | PDCV-604B | G-404B |
| P-103 | N-604C | PDCV-604C | G-404C |

Each regulator occupies a 310 mm length of the existing straight nitrogen run beside the pedestal. The two tube sweeps terminate at the inlet and outlet unions. The amber diaphragm case, 232 mm across, is an illustrative envelope. The small blue tube shows downstream sensing. A capped boss marks the unresolved local coolant reference on each regulator. The model omits the pickup and its route. The caps are visual placeholders for the review.

The branch centerlines in `checks.json` still describe the full line from header to seal. The separate `regulators` entries identify each inline assembly, branch, location and reference pump. The Blender file includes the actual split in the tube.

## Insulated pedestal

Each pump has 16 zirconia spacers on a 1,024 mm bolt circle, 16 M24 studs with four disc springs apiece, four hollow radial guides and 96 slim cooling fins between the original ribs. The 110 mm rise of the foot is taken out of the pedestal shell. The motor and shaft elevations remain fixed. The blue branch runs through the insulated gap, while the purple branch crosses the raised foot. The six gas branch routes are unchanged.

## Views

- The file opens on [scene 23](../outputs/gallery-pumps/regulator.png) beside P-102. [Scene 24](../outputs/gallery-pumps/regulators.png) identifies the three regulators in the pump row. [Scene 25](../outputs/gallery-pumps/sensing.png) isolates the PDCV-604B connections.
- [Scene 21](../outputs/gallery-pumps/pedestals.png) shows all three pumps at their installed coordinates. The hot mains and insulation around the spacers are hidden. [Scene 22](../outputs/gallery-pumps/supports.png) shows P-102 with both gas branches connected. These views share the installed meshes.
- The installed scenes and scene 17 retain the gap insulation. Use the [standalone section](../outputs/salt-pump/spring.png) for the disc spring stack. The cooling air shroud, blower and internal seat channels remain outside this revision.

- Scenes 10 and 11 show the installation at model scale. Scene 11 includes the building shells.
- Scene 16 shows the pump row. Scene 17 shows the P-102 seal connections. Scene 18 traces the lines to the service building. Scene 19 shows the receiver and vaporizer. Scene 20 shows the reactor building with the upper shell hidden.
- Scenes 16, 18 and 19 enlarge the gas lines for visibility. Use 11, 17 or 20 for dimensions.

## Rebuild

From the repository root with Blender 5.2, run `python3 scripts/rebuild_plant.py install-gallery --run` to include the [independent pump row and salt loops](coolant-circulation.md) and build the required site inputs. Build the shared headers and then generate the installed branches and review images.

```sh
python3 scripts/rebuild_plant.py gas-services --run
blender -b --factory-startup --python-exit-code 1 -P scripts/build_gallery_pumps.py
blender -b --factory-startup --python-exit-code 1 outputs/gallery-pumps/WISTR-gallery-pumps.blend -P scripts/check_gallery_pumps.py
```

The build checks branch endpoints and header contacts, compares swept surfaces with the directly modeled site meshes and curves and the pump instances, and records utility support contacts. The reopening check verifies both installed scenes, the regulator tags, union endpoints, pedestal heights and hardware counts, all six salt pipe faces and six service stubs, and the review images. Other collection instances and maintenance clearances are outside the interference check. This is a routing study. Regulator selection and settings, start and stop response, gas sizing, isolation, line supports, seal performance and detailed penetrations remain open.
