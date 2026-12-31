# Hemispherical water and steam covers with integral elbows

**Comparison only.** [D-096](sg-secondary-access.md) records the selected welded layout. Local output links below work after rebuilding.

[Blender](../outputs/sg-round-integral/WISTR-round-integral.blend) · [Eleven views](../outputs/sg-round-integral/index.html) · [Checks](../outputs/sg-round-integral/checks.json) · [Prior vertical disconnect](sg-round-bolted.md)

The cover and elbow come out together. Each hemisphere, neck and 200 mm centerline-radius bend forms a continuous hollow mesh. The detachable pipe joint now sits on the horizontal leg at ±1,400 mm from the post center and 1,420 mm below the tube-sheet top. The 65 and 75 mm bores and 10 nominal M24 fasteners at each small connection are placeholders. The small joint has no pressure qualification.

The local 30 MPa layout study uses a 660 mm inside diameter and a 680 mm trial seal diameter. The following dimensions are in millimeters. The cover rim thickness uses the larger of a radial strip estimate and a hubless ring analogy. It does not apply to the fixed tube sheet.

| Cover | Rim depth | OD | Bolt circle | M80 × 6 bolts | Post gap | Adjacent gap |
|---|---:|---:|---:|---:|---:|---:|
| Feedwater | 320 | 1080 | 910 | 18 | 83.5 | 100 |
| Steam | 420 | 1150 | 980 | 20 | 48.5 | 30 |

To show these thick rims, the hemispherical portions start below straight cylindrical skirts. The fixed sheets retain 214.4 and 284.6 mm trial depths. The head centers move from ±680 to ±720 mm. The lower spreads start at 880 mm above the sheets to avoid tube intersections. The lower salt stubs end at ±1,160 mm. The 1,180 mm repeat preserves 30 mm between steam rims. The rectangular support, air jackets, tube counts and bends at the top remain as in the prior study. No gallery or approved baseline is replaced.

Scenes 01 and 02 show the joints and center section. Scene 03 shows five stations. Scene 04 shows the fixed pipes with the covers moved 20 mm inward and lowered 500 mm in free space. Including its elbow, the water cover spans 1,220 mm across the frame and the steam cover spans 1,255 mm. Both exceed the old girder slots. The exploded view omits fasteners and installed supports. It does not demonstrate an installed extraction path. Scene 05 shows the drilled sheets. Scenes 06–10 show the ducts, upper turns and full assembly. Scene 11 looks into the open chambers.

## Rebuild

Run from the model repository root with Blender 5.2.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_round_integral.py
```

The builder verifies open, continuous paths using nine sampled paths per elbow and checks the nearby tube pairs, hole locations, tube clearances and nominal rim spacing. It reloads the saved file. The checks do not qualify the bolted joints, skirt or fixed tube sheet. Thermal motion, mechanical strength, piping loads, gasket performance, joint access, supports and rigging remain open.
