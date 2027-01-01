# D-096 reactor vessel and well

[Compact Blender model](../outputs/vessel-well/WISTR-vessel-well.blend) · [Full model](../outputs/vessel-well/WISTR-vessel-well-full.blend) · [Structure counts](../outputs/vessel-well/checks.json)

The `vessel-well` target builds in one stage from Python and local dimensions. It can start with an empty outputs folder and no fastSalt checkout. For the installed equipment and pipework, open [reactor-site](reactor-site.md).

| Scene | What to look for |
| --- | --- |
| [01 · Vessel and well](../outputs/vessel-well/structure.png) | Nozzles and well openings |
| [02 · Vessel](../outputs/vessel-well/vessel.png) | Stepped shell, spider and six nozzle ends |
| [03 · Well](../outputs/vessel-well/well.png) | Concrete floor and cylindrical wall |
| [04 · Supports](../outputs/vessel-well/supports.png) | Pedestals, perforated sheets, lips and stiffeners |
| [05 · Spider](../outputs/vessel-well/spider.png) | Ring, hub, arms and plug openings |
| [06 · Section](../outputs/vessel-well/section.png) | Camera cut through the complete assembly. Leave camera view to see the whole model. |

## Build and inspect

Run from fastSaltModels. The first command checks inputs. The second generates the two models and counts. Run the Blender command to also render the six previews.

```sh
python3 scripts/rebuild_plant.py vessel-well --check
python3 scripts/rebuild_plant.py vessel-well --run
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_vessel_well.py
```

The [builder](../scripts/build_vessel_well.py) places the [reactor geometry](../src/textual_graphics/reactor_geometry.py) in plant coordinates using the [reactor dimensions](../models/wistr_reactor.py). The vessel ends at its six nozzle flanges. The supports, fixed spider and concrete well stay with the structure. [Vessel cooling](vessel-cooling.md) owns the fins, baffles, divider, annular closure, collector and ducts. The building owns the slab recess. The site adds the fuel tanks, equipment, service lines, removable covers and cooling assembly. The [standalone core](reactor-core.md) supplies the sector tubing supports and shows the detailed sectors separately.

## Interfaces

The cooling builder uses the tank and service footprints. The [crossing data](../models/vessel-crossings.json) contain dimensions for the parts that have to fit around equipment. They were measured on the tall-tank assembly and checked against the existing Full D-096 model. The file stores no Blender objects. Keep the precision and order of the records so Boolean cuts are reproducible.

- The tank radius sets the contour of the inner baffle. The 24 pad records give center angle and half-angle in radians, then lower and upper elevation in metres.
- The 66 inner records describe 36 transfer and 30 service crossings. Each specifies an angle in degrees, 24 tangent-plane support distances in metres at 15° intervals, and the radial interval of the cutter.
- The 24 outer slots specify center coordinates, width and height in metres and rotation in radians.

The [site builder](../scripts/build_reactor_site.py) appends the five structural collections from the Full build. It measures the equipment again and stops if these inputs have changed. The earlier clearance and insulation studies still build their own geometry for equipment and cover checks. Regenerate those studies too if their inputs change.

## Verification

Choose a pre-change Full D-096 file as the reference before rebuilding the plant. The [comparison](../scripts/check_vessel_well.py) checks object and mesh identities, coordinates, face connectivity, transforms, visibility, modifiers, finishes and the measured interfaces. Supply `--export outputs/vessel-well/measured.json` to save measured inputs for review. It writes the candidate before checking for differences.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_vessel_well.py -- \
  outputs/vessel-well/WISTR-vessel-well-full.blend \
  outputs/sg-gallery-d096/WISTR-gallery-D096-full.blend
python3 scripts/rebuild_plant.py plant --from vessel-well --check
python3 scripts/rebuild_plant.py plant --from vessel-well --run
```

With Blender 5.2.2 both standalone files matched all 61 structural objects in five collections. The seven stages from `vessel-well` reused unchanged upstream inputs. All 3,370 site objects matched the reference, and both installed plant files reproduced the tracked [D-096 geometry records](../models/plant-d096-geometry.json). This checks geometry only. The existing [gallery inspection access conflicts](sg-gallery-d096.md#scope-of-checks) remain open.
