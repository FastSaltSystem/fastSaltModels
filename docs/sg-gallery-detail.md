# Six detailed steam generators in the west gallery

[Browse ten views](../outputs/sg-gallery-detail/index.html) · [Open Blender](../outputs/sg-gallery-detail/WISTR-gallery-detail.blend) · [Plan](../outputs/sg-gallery-detail/plan.png) · [Section](../outputs/sg-gallery-detail/section.png) · [Geometry checks](../outputs/sg-gallery-detail/checks.json)

The [individual generator](sg-detail.md) supplies the raised tube sheets, twin chambers and Y connections for each service, end covers, stepped headers, eight drops per salt header and a cold-side gas collector. Each generator uses 329 objects with shared mesh data. The straight tube runs and crowns are envelopes. Use the individual model to inspect representative tubes and sheet drilling.

The [previous gallery](dual-u-study.md) supplies the reactor, pumps, fans, exhaust components and turbine machinery. This separate fit study leaves both source files unchanged.

## Layout

| Item | Dimension |
|---|---:|
| Gallery main roof footprint, east–west × north–south | 30.18 × 39.00 m |
| Main roof above grade, excluding standing seams | 26.05 m |
| Tube bank length | 17.958 m |
| Extended water and steam chambers | 18.758 m |
| Center spacing | 5.500 m |
| Gap between adjacent salt header insulation allowances at the wide ends | 0.500 m |
| Deck above grade | 2.100 m |
| Tube sheet top above deck | 0.650 m |
| Crown above deck | 10.390 m |
| Steam jacket above deck at the connection | 0.8725 m |
| Hoist body above exhaust ducts | about 6.59 m |
| Flue lips above grade | 45.00 m |

The gallery widens from 22 to 39 m. A lower link joins the roof to the curved reactor wall. The units move 6.5 m west, with A1 to C2 at Y = +13.75, +8.25, +2.75, −2.75, −8.25 and −13.75 m. All six generators sit on low side rails on the existing deck. Extending the sheets and half shells 800 mm allows the water and steam branches to enter through the top and lowers the units by 1.55 m. The hood and exhaust ducts move down with the units. The hot salt branches rise nearer to the generator to cross the cold headers. The two common secondary headers move west within the existing gallery. The fans and flues move outward with their respective walls. The crane and roof rise 3.70 m.

The reactor and pumps retain their positions. Each pump serves two units. Feedwater runs below the steam header at the turbine end. The turbine hall moves 13 m west. Its two pipe endpoints determine the new connections through the hall opening. The control annex moves 13 m west and 10 m south to clear the intake fans, leaving about 2.28 m between the fan bank and annex. Review access and the former shared-wall arrangement before adopting this footprint.

## Review

- Scenes 01 and 02 show the six generators from the reactor side and above. The reactor-side lines end at the hidden vessel.
- Scenes 03 to 05 show the secondary piping, center-pair connections from above and three coolant circuits. Scene 04 hides the gallery piping beyond the Y connections.
- Scenes 06 to 08 show the crane, section and air system. The supply slots open under the generators. Detailed air seals and transitions remain open.
- Scenes 09 and 10 show the integrated site and exterior.

The builder checks the 24 downward elbows at sheet elevation and the 24 gallery pipe centers against the actual mesh rims, counts end covers and drops, and checks crown, hoist, flue and deck heights. It screens 40 new pipe runs for mesh intersections with selected gallery structures and other runs. Intended junctions are exempt. Pipe jackets are envelopes, with local sections at the manifold ends. The gap between insulation allowances is a spacing check, not a maintenance aisle. This study does not establish lifting paths, structural adequacy, pressure integrity or thermal performance.

## Rebuild

Use Blender 5.2 from the repository root. Generate the branch model and routes in the final branch step of the [gallery guide](dual-u-study.md), then the full-size generator and checks in the [detail guide](sg-detail.md). Run the following command.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_gallery_detail.py
```
