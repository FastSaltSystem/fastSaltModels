# Removable mineral wool enclosures

This gallery trial builds on the [salt header supports](sg-salt-seats.md). Each generator has a single stepped jacket surrounding the bundle casing, lower supports and headers. The original air casing, floor openings and upper collector remain. The jacket narrows above the salt manifolds. End panels have openings for the connections.

Open the [nine views](../outputs/sg-wool-panels/index.html) or the [Blender file](../outputs/sg-wool-panels/WISTR-wool-panels.blend) after building. Scenes 01 and 02 show A1 open and closed. Scenes 03 and 04 show the section and panel layers. Scenes 05–07 show the installation, plan and aisles. Scene 08 shows header access. Scene 09 includes the full stack.

| Dimension | Earlier gallery | Enclosure study |
| --- | ---: | ---: |
| Generator spacing on centers | 5.5 m | 6.4 m |
| Overall gallery width | 39 m | 43.5 m |
| Nominal aisle with 5.2 m jackets | 0.30 m | 1.20 m |

The model reserves 400 mm for mineral wool. Thermal performance and the final insulation specification remain open. The narrowest modeled gap at opposing latches is 1.166 m. One lower panel is shown 700 mm out and offset for visibility. That would leave about 466 mm opposite a latch at the same height. Panel mass, handling equipment, the full withdrawal path and personnel access still need review.

The outer units shift 2.25 m each. The stack and intake move out with the end walls. The deck openings, supports, exhaust branches, steam and feedwater lines and salt connections follow the units. The pumps stay in position.

The builder checks selected A1 panel interfaces and salt branch meshes. The saved-file check verifies jacket placement, panel depth, clearance, section counts, header alignment, exhaust openings, roof width and review images. This is a local layout study. It leaves the preceding model unchanged.

## Rebuild from the repository root

Generate the salt support model first. Run the following with Blender on the command path. Generated files stay under the ignored outputs directory.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_wool_panels.py
blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-wool-panels/WISTR-wool-panels.blend --python scripts/check_sg_wool_panels.py
```
