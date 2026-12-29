# Counterflow gallery with 50 sections per generator

[View all 19 scenes](../outputs/sg-gallery-counterflow/index.html) · [Open Blender](../outputs/sg-gallery-counterflow/WISTR-gallery-counterflow.blend) · [Geometry checks](../outputs/sg-gallery-counterflow/checks.json)

This fit study combines the [split-header tube study](sg-repeat.md) with the [six-unit gallery](sg-gallery-detail.md). The sizing basis is the local fastSalt calculation in `calculations/steam-generator/outputs/counterflow-sizing/index.html`. It retains the three pump locations and port axes at the reactor end. The source models are unchanged.

## Views to inspect

- 01 shows six generators without their exhaust hoods. 02–10 show the gallery, the two turbine hall connections, air system and overall plant. In 06 and 07 the hoist sits above the exhaust ducts. The assembly views use simplified tube envelopes.
- 11–16 show the generator, a shared tube section, the upper turns, the bottom connections, H-401 and the two stepped salt headers. The detailed repeat in 12 is the source for the tube array in 17.
- 17 shows all the tubes in one generator. Each collection instance refers to the same geometry as its neighbors. The end extensions carry the two feedwater ports and two steam ports.
- 18 labels the active height, crossover elevation and field length. 19 isolates the two air openings beside the center support.

## Dimensions and adjustments

| Item | Previous gallery | Counterflow study |
|---|---:|---:|
| Active length per leg | 7 m | 10 m |
| Tube bank | 17.958 m | 22.140 m |
| Secondary chambers including extensions | 18.758 m | 22.940 m |
| Generator center spacing | 5.5 m | 5.5 m |
| Gallery main roof footprint | 30.177 × 39 m | 34.359 × 39 m |
| Main roof above grade | 26.05 m | 30.05 m |
| Hoist underside to highest duct detail | 6.59 m | 5.78 m |
| Deck above grade | 2.10 m | 2.10 m |
| Flue lip above grade | 45 m | 45 m |

The turbine hall and control annex move 4.182 m farther west. The crane runways and gallery roof rise 4 m. Each upper collector sits just outside the reactor end of the hood. The 25 taps feed one longitudinal tube per generator. The six branches terminate at the common transverse H-401 segment. The rest of the plant gas network is outside this model.

Each 442.8 mm section has 126 U-tubes, 144 individual salt tubes, 64 air passages and one 193 × 414.6 mm box post with an 8 mm wall. The model adds 3 m only to the straight runs. Seven bands per section retain the existing 1.5 m pitch. One 200 mm ID crossover per two sections gives a pitch of 885.6 mm. A 7 mm illustrative wall raises the crossover crown to 14.763 m above deck. Each side uses ten 325 mm ID drop envelopes with 15 mm wall allowance. The branch header steps from 1,000 to 900, 800, 650 and 450 mm bore after successive pairs of drops.

The center plate sits on 20 mm of grout on a 400 mm beam between two nominal 450 mm wide deck openings. This keeps the 650 mm tube-sheet elevation above the deck. The original south intake and fan positions remain in place. The air passages, dampers, hoods and duct openings are for spatial review. Recheck free area and pressure loss before reusing the previous circulation estimates.

## Checks and limits

The build checks the four main port centers on every generator, 40 gallery pipe runs against selected structures and one another, gas branch alignment, the repeated tube geometry and overhead clearances. Intended tees and terminations are excluded. The gallery instances use envelope geometry. The lower drop junctions, header seats, supports, jackets and hood seals remain schematic. Only the 10 m active-height arrangement is shown. No load qualification, heat transfer, lifting study, full plant interference check or pressure-boundary analysis is implied.

## Rebuild

The local source files are `outputs/sg-detail/sg-detail.blend` with its checks JSON, `outputs/sg-repeat/sg-repeat.blend` and `outputs/sg-gallery-branches/WISTR-gallery-branches.blend` with its routes JSON. Run from the fastSaltModels root with Blender 5.2.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_gallery_counterflow.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery-counterflow/WISTR-gallery-counterflow.blend --python scripts/check_gallery_counterflow.py
```
