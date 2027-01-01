# D-096 reactor building structure

[Compact model](../outputs/reactor-building/WISTR-reactor-building.blend) · [Full model](../outputs/reactor-building/WISTR-reactor-building-full.blend) · [Object counts](../outputs/reactor-building/checks.json)

Use `reactor-building` for the empty building. Use [reactor-site](reactor-site.md) for the same building with its vessel, well, covers, fixed equipment and ducts.

## Build and inspect

From fastSaltModels, run

```sh
python3 scripts/rebuild_plant.py reactor-building --check
python3 scripts/rebuild_plant.py reactor-building --run
```

This single stage needs Python, Blender and the local source files. It works with empty outputs, without a sibling fastSalt checkout or a saved model. The default produces both Blender files. For the five PNG previews as well, run

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_reactor_building.py
```

| Scene | What to inspect |
| --- | --- |
| [01 · Structure](../outputs/reactor-building/structure.png) | Open floor, access platforms and cutaway wall |
| [02 · Plan](../outputs/reactor-building/plan.png) | Gallery opening, equipment entrance and laydown area |
| [03 · Exterior](../outputs/reactor-building/exterior.png) | Drum, dome, gallery portal and wall openings |
| [04 · Access](../outputs/reactor-building/access.png) | Three stair flights, bridge, catwalk, railings and laydown pads |
| [05 · Earlier crane](../outputs/reactor-building/crane.png) | Historical circular crane for comparison only |

## Assembly boundary

The [layout](../models/reactor_building_layout.py) specifies the shell and access dimensions. Six laydown pads use the tray contact points recorded from the earlier equipment study. The [builder](../scripts/build_reactor_building.py) creates the deck openings, module seats and knee braces without loading any equipment. Recheck the pads and deck openings if their mating parts move. The [building interface](../scripts/building_interface.py) defines the collection names and wall crossing coordinates used by the site ducts.

The site imports five collections from the Full model. They contain 273 access and floor objects, 238 stair objects, 12 exterior shell objects, four cutaway wall objects and two hidden air opening tools. The [site buildings](site-buildings.md) supply the 28 north service objects separately. The pump installation adds two openings in the drum and two in the service building. To rebuild the six affected stages with the other inputs already current, run

```sh
python3 scripts/rebuild_plant.py plant --from reactor-building --run
```

## Verification

Use a preserved Full D-096 plant as an independent reference. Run the comparison before replacing the reference.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_reactor_building.py -- \
  outputs/reactor-building/WISTR-reactor-building-full.blend \
  /path/to/reference/WISTR-gallery-D096-full.blend
```

The [checker](../scripts/check_reactor_building.py) checks scene membership, geometry, object and mesh names, transforms, finishes, visibility, modifiers and the two installation cuts in the drum. Both detail levels matched all 529 reactor building objects in the current D-096 reference.

Before separating the service building, the six-stage installation test used unchanged component inputs from a clean build. The site matched all 3,196 objects. Compact and Full matched their existing [plant geometry records](../models/plant-d096-geometry.json). The pump, insulation, gallery and frame reports were byte-identical. These checks establish geometric agreement only.

## Items preserved for review

- The installed D-096 model omits the circular crane and the older control annex. Scene 05 keeps the 17 crane objects separate from the installation.
- The two laydown entrance jambs each occur twice at coincident positions. Count each position once when estimating quantities.
- The exterior drum has no active cut for the equipment doorway shown in the open view. Check that opening before using the model for access studies.
