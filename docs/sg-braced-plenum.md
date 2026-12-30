# Braced supports under the six steam generators

[Blender model](../outputs/sg-braced-plenum/WISTR-braced-plenum.blend) · [Thirteen views](../outputs/sg-braced-plenum/index.html) · [Geometry checks](../outputs/sg-braced-plenum/checks.json)

This alternative retains the [open plenum](sg-open-plenum.md) and its original post stations, deck elevations and service connections. Scene 01 shows a cut through the first three modules. Scene 03 looks along the beams. Scene 09 places the camera inside the plenum. Scene 12 shows both ends of one complete frame. Scene 13 compares the girder and post cross sections at the same scale.

The 500 mm center girder has a 20 mm web. Its paired bearing stiffeners meet the new web faces. The outer girder webs remain 16 mm. All 108 posts have a 210 mm square profile with 16 mm walls and a 178 mm square opening. The model uses square corners with small display bevels.

Each frame has four longitudinal diagonals on the outer post lines and two transverse pairs rising from the outer posts to the center post at the ends. This leaves the three middle bays open for side access and restricts passage through the ends. The orange members illustrate 100 mm square envelopes with 12 mm end plates. Brace section selection and connection design remain open.

The geometry check compares the vertical projections of 40 water and steam plugs on the repeated frame against the added braces and plates. The minimum separation of their plan bounding boxes is 147.9 mm. Existing damper channels remain closer. Tool travel, inspection access, airflow, joint strength, load capacity and seismic performance require separate checks.

## Rebuild

Build the [open plenum](sg-open-plenum.md) first. Run from the model repository root with Blender 5.2.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_braced_plenum.py
blender --background --factory-startup --disable-autoexec outputs/sg-braced-plenum/WISTR-braced-plenum.blend --python-exit-code 1 -P scripts/check_sg_braced_plenum.py
```

Append `-- --quick` to the build command for low-resolution previews in a separate folder.
