# Steam generator comparison of C and S salt tubes

Open the [local gallery](../outputs/sg-cs/index.html) or [Blender study](../outputs/sg-cs/sg-cs.blend). Both start on scene 03. [Scene 14](../outputs/sg-cs/index.html#stagger) compares the upper turns directly. Scenes 01 and 02 isolate the salt paths, 04 compares true heights, and 07 and 08 let you orbit each full assembly. Scenes 05, 06 and 09–11 show details. Scenes 01–03 and 12–13 omit 6.35 m of the 7 m contact zone for display only.

## What changes

The C puts both salt connections on the right. The S keeps the lower connection on the right and puts the upper on the left. Each row has 18 salt paths. Counting lower ports from the bottom and upper ports from the top, lower port i meets upper port i for C and upper port 19 − i for S. The S pairs the longest lower reaches with the shortest upper reaches.

| Layout | Minimum | Maximum | Mean | Range width |
|---|---:|---:|---:|---:|
| C | 10.538 m | 14.395 m | 12.417 m | 3.857 m |
| S | 12.058 m | 12.874 m | 12.417 m | 0.816 m |

The [CSV](../outputs/sg-cs/lengths.csv) lists sampled centerline lengths between the outside faces of the sheets for the two stagger patterns. Each pattern repeats four times. The common average follows from reusing the same set of end reaches. Keeping the lower spread while removing the upper spread increases the S length range from 0.169 m to 0.816 m. The upper header moves down by 0.800 m in this draft. Together these changes shorten the mean path by 0.835 m.

## Drawing assumptions and checks

- Each sample contains 144 amber salt tubes, 126 blue inverted water and steam U-tubes, and 64 straight teal air tubes. The existing detail supplies the stagger, formed section, water tubes, air passages and four lower water and steam chambers.
- Raise the start of the contact region by 550 mm while keeping the lower water and steam connections fixed. Keep the lower spread for the existing water and steam tube sheets.
- Retain each upper leg at its original horizontal position. Transition from the formed section to round over 70 mm and use a single 88° bend for each upper turn. The tube nearest the upper sheet turns first. Successive bends start higher to match the 42 mm port pitch, including the effect of the 2° slope. The lowest bend begins 63.6 mm above the highest water tube surface. This is an elevation difference, not a minimum clearance.
- Model salt end runs at 2° to horizontal with 80 mm centerline bend radii and 88° turns. Place the inner tube sheet faces 1,100 mm from the center plane. The 30 mm side sheets and open half-round chambers illustrate the connections.
- The build checks upper leg positions, bend height order, monotonic elevation along sampled salt centerlines and surface strips, adjacent tube intersections in both repeating patterns, registration at all 288 ports per layout, and sheet surface intersections for two middle rows.
- This study represents undeformed geometry. It does not evaluate tilt, support reactions, hydraulic distribution, venting, drainage under load, or fabrication tolerances. The installed gallery and detailed baseline remain unchanged.

## Rebuild

From the model repository root, use the existing outputs/sg-detail/sg-detail.blend and checks.json from [the detail builder](../scripts/build_sg_detail.py). Run that builder first if either file is missing. Then run

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_cs.py
```

The [comparison builder](../scripts/build_sg_cs.py) writes the Blender file, PNGs, gallery, measurements and [check summary](../outputs/sg-cs/checks.json) under outputs/sg-cs/.

## Trial with straight salt legs at the lower end

[Lower comparison](../outputs/sg-cs-lower/index.html#lowercompare) · [Blender trial](../outputs/sg-cs-lower/sg-cs.blend) · [Lengths](../outputs/sg-cs-lower/lengths.csv) · [Checks](../outputs/sg-cs-lower/checks.json)

Append `-- --straight-lower` to the build command to write the separate trial under `outputs/sg-cs-lower/`. Scene 15 compares the ends at the same scale. Scene 16 shows one trial row obliquely. The earlier model remains the default.

Keep the water and steam tubes spread to their paired manifolds. The intervening salt planes stay on bundle pitch until each 88° turn. The trial uses round 24 mm OD legs and bends, retaining the formed contact profile. Both side sheets and all four lower chambers remain fixed. The lower port nearest the bottom receives the longest run. At the other end of the S the order reverses, so the added reach cancels.

| Model | C lengths | S lengths | Mean for either layout |
|---|---:|---:|---:|
| Upper turns staggered | 10.538–14.395 m | 12.058–12.874 m | 12.417 m |
| Both ends staggered | 10.861–13.902 m | 12.381 m for all | 12.381 m |

The mean saving is 35.45 mm per salt tube. The main differences are the elimination of the lower salt offsets and the equal S centerline lengths. Straight lengths on each side of the bends still differ. Equal lengths alone do not establish equal flow.

The trial checks the height order and lateral positions of both sets of bends, both stagger patterns against all 14 adjacent water profiles on each side, the side sheet ports, and vertical separation from the four lower manifolds. The lowest salt tube surface sits 66.96 mm above the highest lower water or steam sheet surface. The nominal gap at a perpendicular round crossing is only 24.6 − 12 − 12 = 0.6 mm. The previous oval section gives 24.6 − 12 − 7.5 = 5.1 mm at a fully flattened crossing. These are local nominal cross-section gaps, not minimum clearances throughout the bundle. Check tolerances, support motion and differential expansion before adopting the round crossing.
