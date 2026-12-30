# Transverse ties and end bracing beneath the steam generators

[Blender model](../outputs/sg-transverse-plenum/WISTR-transverse-plenum.blend) · [Fifteen views](../outputs/sg-transverse-plenum/index.html) · [Geometry checks](../outputs/sg-transverse-plenum/checks.json)

The [previous layout](sg-cross-braced-plenum.md) provides the lengthwise bracing and open manifold slots. This version adds horizontal ties from the center post to both outer posts at all six stations per generator. At the first and last stations a full X on either side replaces the two single transverse diagonals. The four interior rows remain open below the ties.

Scene 03 opens on the end frame. Scene 09 shows the plenum interior. Scenes 14 and 15 isolate two post rows and the top connections. These details hide the lengthwise braces.

## Dimensions and checks

- The green horizontal ties have a provisional 100 mm square envelope. Clearance from the plenum floor is 2.05 m under each tie and 2.03 m under the connection plates.
- The orange transverse diagonals have an 80 mm square envelope. The offset planes leave a 20 mm gap where the diagonals cross. Each member connects to two 12 mm plates.
- Each generator has twelve ties and four transverse X pairs. The saved-file check verifies plate contact with posts and members, checks for overlaps with the existing frame, and confirms the six repeated frames.
- The minimum plan gaps to the projected water and steam inspection plugs are 424.6 mm for the ties and plates and 400.6 mm for the transverse braces and plates. The outer lengthwise braces remain closer at 147.9 mm.

The dimensions describe nominal geometry. Structural strength, joint details, tool access and airflow remain separate checks.

## Rebuild

Build the [previous layout](sg-cross-braced-plenum.md) first. From the repository root with Blender 5.2 run

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_transverse_plenum.py
blender --background --factory-startup --disable-autoexec outputs/sg-transverse-plenum/WISTR-transverse-plenum.blend --python-exit-code 1 -P scripts/check_sg_transverse_plenum.py
```

Append `-- --quick` to the build command for preview images.
