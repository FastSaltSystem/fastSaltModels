# Bottom air entry for the 50-section counterflow gallery

[Review eight views](../outputs/sg-counterflow-bottom/index.html) · [Open Blender](../outputs/sg-counterflow-bottom/WISTR-counterflow-bottom.blend) · [Check results](../outputs/sg-counterflow-bottom/checks.json) · [Previous side-entry model](sg-counterflow-casing.md)

## What changed

This fit study replaces the side inlets on all six units. Each generator has two provisional 650 mm × 21.70 m deck slots with open dampers. The lower enclosure extends down to the deck and encloses the space under the secondary chambers. The removable upper panels, manifold positions, center beam and post, air tubes, hood and building dimensions are unchanged.

Air can enter the tube field through three gaps on each side at the top of the horizontal tube sheets. The two outer rails previously had solid webs. The model retains each seat and sole plate and shows 120 mm long webs on 442.8 mm centers with solid end supports. This leaves spaces for air to reach the outermost gaps. The new supports need a load and deflection check. End panels are schematic, including small assembly clearances.

## Where air can enter

The dimensions come from the transverse limits of the modeled sheets, post and inside face of the casing. All heights are relative to the top of the water and steam sheets.

| Gap | Feedwater side | Steam side |
|---|---:|---:|
| Post to inner sheet | 41.6 mm | 12.3 mm |
| Between sheets | 86.2 mm | 27.6 mm |
| Outer sheet to salt side | 88.1 mm | 58.8 mm |
| Sum of widths | 215.9 mm | 98.7 mm |
| Gross area over 22.14 m | 4.78 m² | 2.19 m² |

The areas describe a single plane before deductions for end details. They do not establish the flow split. Each side feeds 1,600 air tubes. Check the steam side first, particularly the gap beside the post and the turns over the outer gap.

## Reading the views

Scene 01 looks along the generator at a plane between support webs. The arrows indicate the proposed directions. Scenes 02 and 08 show the actual lower bends and spaced supports. Scene 03 projects the upper collector into the section. Scene 04 opens three bays and scene 05 shows the six installed units. Scene 06 highlights the air bores.

Scene 07 cuts one repeat at five heights on a common scale. Blue and orange footprints represent the outside of water/steam and salt tubes. Cyan marks air tubes. At 230 mm the cut passes through the salt elbows. At 800 mm it passes through vertical runs. At 1,650 and 2,250 mm the available space contracts. The air tubes start at 2,372 mm. The last cut, at 2,400 mm, intersects all 64. A white space on one plane does not prove a continuous path through the bundle.

## Checks and open questions

The build samples 1,836 vertical paths through the two deck slots per unit across all six units. It checks one route from the plenum to 55 mm above each of the six gaps at a representative longitudinal station, plus selected mesh interference checks. It also casts 1,557 vertical rays per gap from just above the sheets to 800 mm in a single repeat. The central gaps give nearly unobstructed sight lines. The elbows intersect some lines over both the middle and outer gaps. These samples are geometric indicators only. They do not predict resistance or velocity.

A useful comparison would measure pressure drop from the floor plenum to the air-tube inlets and flow distribution across the 64 entrances in the same repeat for both configurations. Include the overhead turn and leakage in a subsequent whole-unit check. The model does not qualify cooling performance, thermal movement, seal design or structural capacity.

## Rebuild

Build the linked side-inlet study first. Run from the fastSaltModels root with Blender 5.2.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_counterflow_bottom.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-counterflow-bottom/WISTR-counterflow-bottom.blend --python scripts/check_counterflow_bottom.py
```
