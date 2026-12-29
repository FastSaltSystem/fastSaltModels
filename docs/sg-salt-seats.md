# Salt tube-sheet and manifold supports

[Review the six views](../outputs/sg-salt-seats/index.html) · [Blender model](../outputs/sg-salt-seats/WISTR-salt-seats.blend) · [Geometry checks](../outputs/sg-salt-seats/checks.json)

This layout extends the [braced base](sg-braced-base.md) across all six units. It retains the water and steam supports, tube routing, manifold positions and gallery footprint.

- Views 01 and 02 show the two lower salt sheets and their half-round manifolds. The bottom edge of each vertical sheet bears on a continuous sill carried by brackets at the 50 side webs. The sill replaces the upper strip of the air skirt. The inclined skin meets its outer face. The simplified gallery sheets now match the drilled bottom edge at 57.95 mm above the water and steam sheets, correcting about 1 mm of rounding.
- View 03 shows an additional support for the round stepped headers. Each of the ten branches per side has a deck pedestal ahead of it on a constant-diameter section. Each pedestal has a horizontal tie back to the sill. The saddle varies with the header diameter.
- Views 04 and 05 show paired risers at each center post and arms under the undrilled margins of both upper sheets. The attached half-round chambers bear through their sheets. The modeled riser edge has only 2.2 mm transverse clearance along the bank to the U-bends. The crossarm has 8.8 mm to the upper tube rows in that direction. Revisit those gaps for assembly, tolerances and thermal movement.
- View 06 shows the brackets without the lower sheets. Detail 04 shows the full generator. Gallery 01 retains all six units.

The builder compares tube vertex extents in a repeat against the upper support locations and checks selected mesh pairs at the lower brackets, casing and header drops. The saved-file check verifies the 300 frame stations, contact elevations, 120 saddle positions and six views. These are geometry checks. Loads, attachment details, thermal expansion, seismic stability and airflow effects remain open. The existing airflow diagrams are schematic.

## Rebuild

Generate the braced-base model first. Run from the fastSaltModels root with Blender 5.2.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_salt_seats.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-salt-seats/WISTR-salt-seats.blend --python scripts/check_sg_salt_seats.py
```
