# Removable lower salt manifold covers

**D-095 · Lower salt cover checkpoint · 31 December 2026**

[Saved model](../baselines/sg-lower-covers-2026-12-31/WISTR-lower-assembly.blend) · [Assembly movie](../baselines/sg-lower-covers-2026-12-31/assembly.mp4) · [Geometry checks](../baselines/sg-lower-covers-2026-12-31/checks.json) · [Local views after rebuilding](../outputs/sg-lower-assembly/index.html)

Each lower salt cover and its hollow elbow move together. One flanged connection joins each elbow to its fixed header drop. Removing a cover exposes all 360 tube mouths on that side. This replaces the [lower inspection tees and plugs](sg-salt-tees.md) and eliminates the trial removable pipe section. The water and steam inspection fittings stay in place.

The lower covers use 64 removable M18 bolts per side, installed from the aisle into the existing tapped rim after the two faces align. This leaves the fixed rim clear and avoids back-side nuts. The direct header connection still has 16 removable through bolts. The [upper covers](sg-removable.md) retain their studs. The installed gallery is unchanged.

The [D-096 module](sg-secondary-access.md) retains these salt covers and adds water and steam inspection ports.

## Assembly illustration

Scene 14 opens at frame 60. Scrub from frame 1 or play the movie. The shell and integral elbow travel as one piece with the seal envelopes.

| Frames | What to look for |
| --- | --- |
| 1–60 | The cover travels inward at 25 mm below the final elevation. |
| 60–100 | The last 25 mm inward and 25 mm upward bring both joints into alignment together. |
| 100–111 | Both bolt patterns are clear. |
| 112–144 | The horizontal cover bolts enter from the aisle. |
| 148–180 | The vertical flange hardware appears as a group. |

The animation shows relative positions. It omits rigging, thread rotation, the tightening sequence and seal compression. The 25 mm offset is an illustration. It assumes the cover remains supported and level. The header faces start 29 mm apart at the lowered elevation, with 25 mm free above the assumed 4 mm seal. The manifold C-ring is drawn at installed dimensions.

## Bottom row and support

Keep the support under the tube sheet. On each side, 26 of the 28 bottom-row bolt axes line up with the sill. Through-studs would obstruct rear access there. The bolt tips stop 24 mm short of the sill face. This comprises a 5 mm gap behind the rim, 12 mm of solid material and 7 mm beyond the bolt tip in the blind hole. The builder checks these distances on both sides.

![Section along a bottom bolt axis](../baselines/sg-lower-covers-2026-12-31/bottom-bolt-section.svg)

## Access checks

- A 100 mm shank spans the 60 mm cover flange and 4 mm washer with 36 mm nominal insertion. The bolt starts 110 mm out, leaving the tip 14 mm ahead of the flange. The [D-094 thread study](https://github.com/FastSaltSystem/fastSalt/tree/main/calculations/steam-generator/modular-generator/upper-covers) leaves hot strength open.
- All 128 cover axes clear. Four upper-row bolts on each lower cover lie behind the elbow when approached with a long, straight tool. Mesh projections give at least 7.5 mm around a 34 mm hardware envelope and 2.5 mm around the trial 44 mm diameter, 100 mm long socket through the modeled stroke. The space for bringing in a wrench, its drive and handle still needs review.
- The lowered cover clears the steam and feedwater mains by 48 and 128 mm. An interior bay with one jacket panel removed leaves 20 mm at either end. Full withdrawal of 1,490 mm leaves 415 mm to the opposite bank. The [earlier saddle concept](sg-salt-seats.md), end bays, sag and thermal movement are outside the check.
- The 325 mm elbow bore, 205 mm bend radius, header axis and 490 mm flange envelopes are unchanged from the preceding elbow trial. Checks cover the solid turn, flange axes and 720 lower tube axes. The minimum bore edge margin remains 0.595 mm.

## Rebuild

Run `python3 scripts/rebuild_plant.py lower --run` from fastSaltModels. The builder uses the [D-094 upper covers](sg-removable.md) and creates both header samples locally. To add preview views and the movie, run the Blender command below after generating the upper covers.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_lower_covers.py
```
