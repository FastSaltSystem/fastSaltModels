# Steam generator casing and air inlets

[Review ten views](../outputs/sg-counterflow-casing/index.html) · [Blender file](../outputs/sg-counterflow-casing/WISTR-counterflow-casing.blend) · [Geometry checks](../outputs/sg-counterflow-casing/checks.json)

This alternative starts with the [50-section counterflow gallery](sg-gallery-counterflow.md). Each of the six units retains its 10 m active height, 22.14 m bank, center box supports, stepped salt headers and overhead exhaust connection. The gallery footprint, fan arrangement and stack remain unchanged. The previous model is preserved separately.

## From the deck to the air tubes

The original pair of 450 mm floor openings lay beneath the four semi-circular chambers. The inner and outer steam sheets have only 27.6 mm between them. The feedwater sheets have 86.2 mm. The earlier route would have required a turn and redistribution under the chambers.

In this trial the underfloor plenum feeds a row of 450 mm wide openings on each side, from 1.36 to 1.81 m off center. The central deck beam and side seats stay on solid deck. Nine full ducts between the ten salt drops and two shorter end ducts serve each side. The removable lower casing turns inward above the semicircular salt manifold. Its opening extends from 0.49 to 1.10 m above the water and steam tube sheets. The bottom 0.65 m from deck to sheet remains available for the existing supports.

The upper cover follows the tube banks, with four courses of panels in ten bays per side. End panels close the lower bends and the gap below the exhaust hood. A split collar on the reactor end surrounds the common gas line. Closures along the sides, between sections and at the posts illustrate intended bypass control. Panel thicknesses, attachment details, seals and movement allowances are illustrative.

## What to inspect

- 01–03 show a section between adjacent salt drops. The arrows show the proposed route. The upper exhaust opening in 02 and 10 is projected into the cut for clarity.
- 04 shows the space for the drops. 05 opens three panel bays. 06 shows the enclosed generator.
- 07 and 08 show the installed arrangement on the actual shared deck. The isolated generator views omit the surrounding floor.
- 09 highlights the air openings in one repeat. The colored bore faces and post shading are annotations confined to this view. 10 shows the outlet around the upper salt chambers.

## Geometric checks

The builder tests the casing against three detailed tube sections, the lower drops, selected supports, end fittings and the upper connections. It samples six vertical lines through each deck opening in all six units and checks the centerlines of 64 air passages in one repeat. The closest longitudinal spacing between a duct cheek and a drop collar is 64 mm before insulation or allowances for movement.

Per generator, the 22 deck openings total 14.72 m² gross. Subtracting frames and the projected open blades leaves about 11.61 m². The 3,200 modeled air bores total 1.57 m². These are geometric areas. The approach through the spread tubes, the upper turn, leakage, thermal expansion and the distribution of air along the bank need separate assessment. No flow rate, pressure loss or cooling capacity is established by the model.

## Rebuild

First build the source gallery using the linked instructions. Run from the fastSaltModels root with Blender 5.2.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_counterflow_casing.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-counterflow-casing/WISTR-counterflow-casing.blend --python scripts/check_counterflow_casing.py
```
