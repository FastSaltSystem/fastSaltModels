# Center girder cross-bracing and open manifold slots

[Blender study](../outputs/sg-cross-braced-plenum/WISTR-cross-braced-plenum.blend) · [Thirteen views](../outputs/sg-cross-braced-plenum/index.html) · [Geometry checks](../outputs/sg-cross-braced-plenum/checks.json)

This study adds two teal X-braces to each [previously braced frame](sg-braced-plenum.md). Each diagonal runs from a center post near its foot to a plate beneath the center girder near the adjacent post. The illustrative 80 mm square diagonals occupy separate planes with a 30 mm gap at the crossing. The orange end braces remain in place. The three intermediate bays remain open.

The model opens in scene 04. Scene 05 looks up through the two slots at the water and steam manifold plugs. Scene 06 shows both ends of the center girder. Scene 09 shows how the six frames appear from the plenum.

All twelve under-manifold louver rows and their side channels are removed. The external air intake louvers, three supply fans, end closures and deck strips are unchanged. The model no longer shows individual inlet control at these slots. The braces have no air-control function. Airflow distribution and control require separate review.

The builder checks plan clearance against 40 plug projections in the repeated frame. The new center braces and pads have at least 156 mm separation. The existing outer braces and pads have 147.9 mm. The saved-file check verifies member dimensions, pad contact and the absence of the under-manifold cassettes. These checks do not establish tooling access, structural capacity or connection adequacy.

## Rebuild

Build the [braced plenum](sg-braced-plenum.md) first. From the repository root with Blender 5.2 run

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_cross_braced_plenum.py
blender --background --factory-startup --disable-autoexec outputs/sg-cross-braced-plenum/WISTR-cross-braced-plenum.blend --python-exit-code 1 -P scripts/check_sg_cross_braced_plenum.py
```

Append `-- --quick` to the build command for low-resolution previews.
