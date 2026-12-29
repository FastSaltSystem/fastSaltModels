# Steam generator detail | Feedwater and steam connections

[View all 35 scenes](../outputs/sg-detail/index.html) · [Blender file](../outputs/sg-detail/sg-detail.blend) · [Stepped pair](../outputs/sg-detail/stepped-pair.svg) · [Earlier pair spacing](../outputs/sg-detail/pair.svg) · [Hole coordinates](../outputs/sg-detail/layout.csv) · [Checks](../outputs/sg-detail/checks.json)

Run from the fastSaltModels root with Blender 5.2. The script writes ignored working outputs. Build this file before the [six-generator gallery](sg-gallery-detail.md).

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_detail.py
```

## Feedwater split and steam merge

The file opens on [scene 29](../outputs/sg-detail/split.png). [Scene 30](../outputs/sg-detail/clearance.png) shows the jacket sections, [31](../outputs/sg-detail/bores.png) cuts both Ys open, [32](../outputs/sg-detail/raised.png) shows the generator on low rails, [33](../outputs/sg-detail/risers.png) shows the elbows from above and [34](../outputs/sg-detail/access_split.png) shows the covers withdrawn 380 mm. [Scene 35](../outputs/sg-detail/port.png) cuts through an outboard steam port. Scenes 24, 26 and 27 use the revised connections. The earlier component studies remain for comparison.

The four secondary sheets and semicircular chambers extend 800 mm toward the turbine hall (+Y), from 17,958 to 18,758 mm. The existing drilling pattern and both salt headers stay in place. Four new branch holes pass through the flat extensions, centered 400 mm beyond the tube bank. Each branch turns down on a 460 mm centerline radius. The curved backs are continuous. End covers move with the chambers. Offset tapers bring the axes to 1,300 mm apart. Gallery stubs end 3,520 mm beyond the tube bank.

| Service | Gallery ID / OD (mm) | Y trunk ID / OD (mm) | Each branch ID / OD (mm) | Jacket at stub (mm radial) | Jacket to deck (mm) |
|---|---:|---:|---:|---:|---:|
| Feedwater | 375 / 525 | 275 / 385 | 195 / 275 | 175 | 1,112.5 |
| Steam | 425 / 655 | 305 / 475 | 220 / 340 | 350 | 872.5 |

The [existing pipe sizes](../../fastSalt/calculations/steam-generator/steam-water-pipe-check.md) and [jacket allowances](../../fastSalt/calculations/steam-generator/steam-water-insulation-check.md) set the gallery envelopes. The [six-generator area study](../../fastSalt/calculations/steam-generator/Manifold%20flow%20area%20-%20Hurmet.md) informs the trial bores. The two branch areas together approximate each Y trunk area. The intermediate outside diameters are visual estimates. The gallery connection centerlines sit 900 mm above the sheet. The platform sits 650 mm below the sheet, lowering the assembly 1,550 mm. The rail geometry shows a nominal bearing surface alongside the shells.

The builder checks three paths per branch, the axial path through each chamber, mesh closure, separation of bare service pipes and the illustrated cover stroke. The insulation rings represent the two gallery tie-ins only. The [updated Hurmet estimate](../../fastSalt/calculations/steam-generator/Twin%20semicircular%20manifolds%20-%20Hurmet.md) includes the extensions and four new holes at the modeled gauges. It compares assumed load-sharing widths around the ports. The required local thickness and reinforcement remain unresolved. Local insulation, supports, joint stresses, thermal movement and full maintenance access remain open.

### Mass check

The four sheets and four curved shells total 73.009 t per unit by ideal solid geometry. The previous ported shells and shorter sheets totaled 69.677 t at the same gauges. Added steel is 3.332 t per generator. These figures exclude tubes, Ys, elbows, covers, supports, insulation, welds, local reinforcement and fluid.

The builder now orients the straight edges of the half shells consistently. The independent check reads the eight closed volumes, subtracts the 10,220 holes from the full-length sheet envelopes using the drilling CSV and applies 7,850 kg/m³. Faceted cylinders differ slightly from exact circles. Each part is checked to 0.05% against the neighboring worksheet results when present. The output is [mass-check.json](../outputs/sg-detail/mass-check.json).

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-detail/sg-detail.blend --python scripts/check_sg_mass.py
```

## Stepped round headers

[Scene 23](../outputs/sg-detail/stepped.png). [Scene 24](../outputs/sg-detail/collector.png) shows the gas collector, [25](../outputs/sg-detail/passage.png) cuts through the first two opposing drops, [26](../outputs/sg-detail/complete.png) shows the complete envelope, [27](../outputs/sg-detail/spacing.png) compares two generators and [28](../outputs/sg-detail/return.png) shows the return side.

Use the [stepped header comparison](../../fastSalt/calculations/steam-generator/Stepped%20salt%20headers%20-%20Hurmet.md). Both large ends face −Y. Clear bores run 1,000 / 875 / 700 / 500 mm, two taps per size, with the earlier 25 mm trial header wall. Each 400 mm concentric reducer begins 300 mm past the preceding tap center. Eight 360 mm bore connections per side at 2,244.75 mm pitch have a 15 mm trial wall and curve inward on 310 mm centerline radii to the 198 mm inside radius semicircles. The round headers sit at X ±1,600 and Z 2,110 mm. This extra offset accommodates the bends and changes the connector lengths relative to the earlier trial.

One gas collector per generator sits on the 1,000 mm cold salt outlet header (X = −1,600 mm) between taps one and two. Its 600 × 1,000 mm envelope follows the [coolant draft](../models/wistr_coolant_pid_draft.py). The top stub is illustrative. Gas removal from the higher U-bends remains unresolved.

The widest bare section is 4,250 mm. Allowing 400 mm hot and 350 mm cold leaves 500 mm between facing jackets at the trial 5,500 mm pitch. The pair view shows insulation rings at the inlet only. Supports, full insulation, thermal movement and maintenance space remain open. See the [gallery study](sg-gallery-detail.md) for the installed layout.

The builder cuts the openings, fits the connector ends to both shells, checks closed wall meshes, and checks three sampled paths per drop plus the main centerlines. It samples three paths through the cold gas neck and checks for an intact hot header wall at the previous port. The cut is 1.5 mm off center to avoid coincident mesh edges. These are geometry checks. The full-length tube sheets are envelopes. The trial wall and sheet thicknesses, collector performance, drainage, joint details and actual flow distribution remain unverified.

## Views and end access

Scene 15 shows the near covers removed. Blue is feedwater and purple is steam. Scenes 16 and 17 show the closed position and a 380 mm axial withdrawal. Scene 19 looks from the opposite end, scene 20 shows both ends at full length, and scene 22 looks up toward the holes. The detail uses eight salt rows between nine water rows. The full-length scenes use solid sheet and tube envelopes to limit file size.

All four chambers have an unobstructed 305 mm inside semicircle at each end when the illustrated D-shaped cover is removed. Each end assembly projects 68 mm beyond its end face. The boss, washer and fastener shapes illustrate access. End loads, bolt pattern, sealing surfaces, plate gauge, nozzle design and external handling aisles remain open. These covers are excluded from the worksheet masses.

Scenes 18 and 21 show an illustrative offset guide reaching the last column of a steam sheet, with and without the shell. The 76 mm wide carriage and offset head illustrate one axial insertion envelope. The stem shows the retrieval direction. The drawing does not demonstrate delivery, indexing, probe bend radius, plugging force or recovery. Confirm access to both ends of each U-tube in a physical mockup.

## Tube and sheet layout

Use the [twin semicircle estimate](../../fastSalt/calculations/steam-generator/Twin%20semicircular%20manifolds%20-%20Hurmet.md) and the [clear area study](../../fastSalt/calculations/steam-generator/Manifold%20flow%20area%20-%20Hurmet.md) as provisional inputs. Dimensions are in mm. The origin is on the upper face of the flat bottom sheets at midlength. X increases toward hot salt, Y runs along the 17,958 mm length and Z points up.

| Service | Sheets | Holes per sheet | Width | Sheet thickness | Shell thickness |
|---|---:|---:|---:|---:|---:|
| Feedwater | 2 | 7 × 365 | 393.8 | 214.4 | 44.4 |
| Steam | 2 | 7 × 365 | 452.4 | 284.6 | 73.7 |
| Hot and cold salt | 1 each | 9 × 364 | 426 | 30 | 15 for compact trial |

Both bottom banks use center offsets of 255 and 735 from the bundle axis. Matching the drilling centers leaves 86.2 between feedwater sheets, 27.6 between steam sheets and 86.9 between the inner water and steam plates. The hole pitch remains 42 within each group and 49.2 along each row. The split between the two central columns on a bank is 228. The 24.7 holes leave 14.15 to the clear edge of each chamber. The two salt sheet faces move from ±746 to ±1030. The salt elbows retain an 80 radius, round ends and oval crossings.

Scene 07 shows the stagger across the 13 intermediate slots. Air occupies 2, 5, 9, 12 in row A and 3, 6, 8, 11 in row B. The nine remaining positions take salt tubes in order of increasing port height. Air tubes stay straight. The full pattern contains 5,110 U-tubes on the water side, 3,276 salt paths and 2,912 open air passages. The CSV records 16,772 hole centers. The lower spread runs from Z 552 through 1752. Formed profiles begin at 1822 and retain 7 m contact legs. The sheet face is 650 mm above the platform, leaving 238.7 mm below the feedwater shells and 139.2 mm below the steam shells. The crown reaches 10,389.5 mm above the platform.

## Gallery comparison and checks

Scenes 01–08 use compact salt shells of 0.0616 m² per side. Scenes 09–11 retain the eight-takeoff comparison with 360 mm takeoffs, a 1 m header bore and 3.798 m overall bare width. The intersections are envelope overlaps without nozzle cuts. Scenes 12–14 show the tall integral option. Its clear section is 1.189 m² per side. The revised bare width is 2,418 mm. With 400 and 350 mm insulation reservations, adjacent units overlap by 482.9 mm at 2,685.1 mm pitch. The pair drawing marks this overlap. Reconcile the pitch and upper air interface before installing the detail in the gallery.

The mesh check compares 76 tube surfaces across adjacent repeat planes and checks 107 representative tubes against all six perforated sheets and both integral chambers. It checks mesh closure, hole registration, shell clearances, the example guide against the steam shell and plate, and total hole counts. The geometry does not qualify pressure boundaries, heat transfer, structural support, tolerances or maintenance operations.
