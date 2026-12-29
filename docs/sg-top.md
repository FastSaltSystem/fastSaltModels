# Steam generator with twin top salt manifolds

[Open the study](../outputs/sg-top/index.html) · [Blender](../outputs/sg-top/sg-top.blend) · [Compare three layouts](../outputs/sg-top/index.html#three) · [Dimensions](../outputs/sg-top/checks.json) · [Tube lengths](../outputs/sg-top/lengths.csv)

This eight-row alternative keeps the [C/S study](sg-cs.md) lower spread, flattened crossings, 2° salt runs, side sheet, four bottom water and steam chambers, and 7 m contact region. The new upper ends enter two horizontal sheets. The main gallery and earlier studies remain unchanged.

## Geometry

Each 378 mm wide sheet has 72 holes of 24.7 mm diameter in nine columns on 42 mm pitch and eight rows on 49.2 mm pitch. The two stagger patterns share the same hole grid. For each possible tube position, subtract the signed distance of its destination column from the sheet center from its original distance from the bundle center. The midpoint of the extreme results gives a sheet center 269.9 mm from the bundle center. This minimizes the greatest lateral movement for the fixed pitch, row order and symmetric arrangement. The largest shift is 27.6 mm.

The trial starts each offset 24.7 mm above the crown of the water U-bends. It uses a 320 mm smooth transition and 30 mm straight approach to a 30 mm sheet. Each semicircular shell has a 189 mm outer radius and an illustrative 8 mm wall. The open ends show the repeated sample. Overall height to the shell crown drops by 307 mm from the C/S sample. The salt tubes range from 10.121 to 12.458 m, averaging 11.240 m between outer sheet faces.

## Viewing and checks

- Scenes 01–03 show the upper assembly, one adjacent pair of rows, and the salt offsets. Scenes 04 and 05 clip the background below the sheets. Scene 06 projects the sheet edges onto the air outlet plane. Scene 07 looks up under the sheets with water tubes hidden.
- Scene 08 shows true height and 09 the lower bends. Scenes 10 and 11 omit the same 6.35 m of straight contact length in display copies only.
- The build checks the 36 distinct paths against neighboring salt, water and air tubes. It verifies rising centerlines, tube entry and hole registration at all 144 upper ports. The 161.8 mm gap between sheets is a geometric width. All 64 air outlets project beneath the sheets, 1,022 mm below their undersides, with the water returns between them. The study does not calculate airflow, pressure capability, thermal movement or fabrication tolerances.

## Build

First build the default spread-leg C/S study. Run the following from the repository root.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_top.py
```

The [builder](../scripts/build_sg_top.py) reads outputs/sg-cs/sg-cs.blend and writes only to outputs/sg-top/.

## Banding the straight section

[Strapped pair](../outputs/sg-top/index.html#straps) · [Four bearing strips](../outputs/sg-top/index.html#strips) · [Full height](../outputs/sg-top/index.html#full) · [Exploded view](../outputs/sg-top/index.html#exploded)

Scene 12 shows a transverse sample of both banks. Each bank contains 230 tube sections and measures 343.8 × 417.6 mm across its outer tube surfaces. Each wraps separately to leave the center open. The bands leave 174 mm between their nearest faces. The existing gap between the upper sheets remains 161.8 mm.

The full-height model has five bands per bank. Their centers are 0.5, 2.0, 3.5, 5.0 and 6.5 m above the start of the straight contact section. Each dark band is 54 mm wide and 3 mm thick. Four silver strips per band are 96 mm high and 8 mm thick, tangent to the tube envelope. The splice is illustrative. These are display dimensions. No preload, stiffness, axial sliding or manifold support capacity has been established. The eight-row sample has exposed ends. Repeating the banded banks along a full generator requires space for the strips and straps at adjacent bundle boundaries.

Scenes 08 and 15 show all ten straps and forty strips. Scenes 10 and 11 use one representative level in the shortened section. Scenes 12–14 and 16 show the section through the middle level. In scene 17 the band moves up and the four strips move outward to show how they fit together. These copies do not add to the hardware count.

The builder samples all 460 straight tube profiles and checks both bank envelopes, corner clearance, band elevations, center separation and hardware counts. The straps and strips are separate Blender collections. Toggle the collections in scene 08 to examine the original arrangement.

## Lateral guide frame

[One frame level](../outputs/sg-top/index.html#frame) · [Full height](../outputs/sg-top/index.html#full) · [Plan](../outputs/sg-top/index.html#frameplan) · [Frame alone](../outputs/sg-top/index.html#skeleton) · [Travel comparison](../outputs/sg-top/index.html#travel)

The study opens on scene 18. The full assembly in scene 08 includes four posts, baseplates, rear and end braces, and five transverse frames. Each cross frame provides two outer ties and one central tie between the banks. The lower side bays are open for the manifold and spreading tube runs. Scene 19 shows the plan. Scenes 20 and 21 show the bare frame and two successive levels. The shortened comparison views continue to show tube geometry without the frame.

At each strap there is one fixed slide on each narrow side and two on the front and rear faces, six in total. The front pair clears the splice. The gold faces on the backing blocks are fixed to the frame, with no vertical stop or support ledge. Scenes 22–24 hide the near rail to show the band at the center and 100 mm above center.

The trial uses 310 mm high runners, a 54 mm high band and 1.5 mm nominal lateral clearance per face. At ±100 mm vertical displacement the band still has 28 mm of runner beyond its leading edge. The builder checks swept strap, strip and splice envelopes against fixed hardware, plus frame clearance from tube and manifold envelopes in the undeformed model. The chosen displacement illustrates available travel. It is not a thermal growth estimate. Frame stiffness, loads, anchorage, thermal clearances, guide friction and wear remain open. The clearances mean this geometry does not reproduce the ideal fixed lateral restraints in the gravity calculation. Replication along the generator requires room between modules and a coordinated support layout.
