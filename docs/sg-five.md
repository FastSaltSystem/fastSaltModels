# Five-section steam generator with vertical inspection tees

[Ten views](../outputs/sg-five/index.html) · [Blender model](../outputs/sg-five/WISTR-five-section.blend) · [Geometry checks](../outputs/sg-five/checks.json)

Scene 10 looks straight up at the four turquoise plugs from the plenum side. The two full-length side sole plates have no slots. Scene 09 shows the outer steam plug next to the plate. Scene 07 cuts through one steam tee with its plug withdrawn. Scene 08 shows all four plugs lowered by 180 mm.

Scenes 01–03 show the connections, seated plugs in section, and supports. Scenes 04–06 show the base, complete module, and top crossovers. The section simplifies the drilled sheets as solid profiles.

## Geometry

Each manifold has a vertical opening at its lowest point. The reinforced saddle, thicker tee body, horizontal branch and lower inspection neck form one hollow part. The horizontal branches retain their earlier centerlines and skirt openings. The matching plug is a separate mesh with an illustrative shoulder and hex drive. The branch and axial bores intersect at right angles. The inspection bore narrows below that intersection.

| Service | Pipe ID / OD | Inspection bore | Boss base / top Ø | Boss rise | Plug head above base |
| --- | ---: | ---: | ---: | ---: | ---: |
| Feedwater | 65 / 90 mm | 63 mm | 176 / 144 mm | 45 mm | 71 mm |
| Steam | 75 / 116 mm | 73 mm | 250 / 206 mm | 55 mm | 11 mm |

The former boss envelopes are carried forward as a layout assumption. The new barrel adds 14 mm radially relative to the horizontal pipe OD radius. The modeled side branch widens by 8 mm radially near the tee. These are visual allowances. The previous elbow reinforcement and mass estimates do not qualify the tees.

Five sections at 442.8 mm pitch span 2.214 m. The 40 mm solid ends keep the bank length at 2.294 m. The module is 2.900 m across the stubs and 15.190 m high. The base depth and the external connection locations are unchanged. The generator gallery and shipping study are separate.

## Access and checks

| Horizontal clearance from plug head to nearest base edge | Feedwater | Steam |
| --- | ---: | ---: |
| Inner pair to center support | 105 mm | 92 mm |
| Outer pair to side plate | 77.9 mm | 94.2 mm |

The builder checks that each tee has a connected, closed wall with three openings. It checks bore centerlines and sampled rays, plug travel against the bare assembly, and the continuity of both side plates. The plugs descend below the base during removal. The gallery deck, plenum, access tools, tube reach and extraction space still need an installation check. The model omits seal and retention details, welds and machined intersection radii. The fit checks do not establish pressure capacity or hydraulic performance.

## Rebuild

Run from the fastSaltModels root with Blender 5.2. Use `python3 scripts/rebuild_plant.py five --run` to build the intermediate model and its bundle inputs. The Blender command below also renders the views once the bundle exists. For the preferred covers and ports, use the [standalone D-096 build](plant-rebuild.md#standalone-five-section-module).

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_five.py
```

Generated files stay in the ignored outputs/sg-five directory.
