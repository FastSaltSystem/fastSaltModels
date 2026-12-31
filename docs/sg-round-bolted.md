# Centered branches and individual air ducts

**Comparison only.** [D-096](sg-secondary-access.md) records the selected welded layout. Local output links below work after rebuilding.

[Blender](../outputs/sg-round-bolted/WISTR-round-bolted.blend) · [Eleven views](../outputs/sg-round-bolted/index.html) · [Fit checks](../outputs/sg-round-bolted/checks.json) · [Earlier circular study](sg-round.md)

This standalone study leaves D-095 and the installed gallery unchanged. Scene 01 shows the centered feedwater inlet and steam outlet. Scene 02 cuts through the two bores and detachable elbows. Scenes 03–05 show five stations, a separated assembly and the underside of both tube sheets. Scenes 06–08 show the individual ducts, intake and outlet. Compare 09 and 10 at full height with and without the duct skins. Scene 11 looks into both chambers.

## Fit assumptions

The [round section](sg-round.md) keeps its 126 water U-tubes, 144 salt legs, 64 air passages, seven strap levels and original rectangular post. The lower dome axes move from ±575 to ±680 mm. The transition changes below the straight run. The salt tube ends remain at ±1,110 mm. Each 660 mm ID hemisphere has a centered bottom nozzle and an outboard 90° elbow with a separate bolted connection 880 mm below the tube-sheet top. The 65/90 mm water and 75/116 mm steam pipe IDs/ODs are illustrative carryovers from the [five-section module](sg-five.md). The branches end in horizontal stubs. No common headers are included.

To show the space taken by bolts, the removable rims use 24 nominal M64 through bolts each, 72 mm holes on a 940 mm circle and 1,070 mm outside diameter. Trial rim depths are 110 mm for water and 145 mm for steam. Each branch joint shows ten M24 bolts. No thread, seal, tool access, pressure rating, strength or relative advantage over other closures has been established. At 1,100 mm section pitch there is 30 mm between rims and 48.5 mm to the center post. The five flange envelopes span 5,470 mm. The [existing plenum girder slots](sg-open-plenum.md) fall short by 329.1 mm for water and 299.8 mm for steam before handling clearance. The exploded view shows the elbows shifted aside and heads lowered 340 mm in open space. The installed removal path, supports and lifting gear remain open.

Each bundle has eight open cylindrical panels with 460 mm ID and 466 mm OD. They meet the bearing rings at the straps and span elevations 2,302–12,442 mm above the tube-sheet top. The air tubes run from 2,372 to 12,528 mm. The model omits plenum closures and panel seals. Bypass around the tubes and outside the ducts, expansion and airflow remain unquantified.

## Rebuild

From the model repository root with Blender 5.2 run

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_round_bolted.py
```

The script reads the D-095 baseline, checks mesh topology on the drilled parts and chamber walls, matches 252 tube ends to bores and tests 10,215 neighboring tube pairs. It checks tubes against the post, straps, saddles, sheets, duct panels and peripheral bolts. It also checks the ducts against the post and saddles, samples nine rays per nozzle and follows nine paths per elbow. These are cold geometry checks. The script renders eleven scenes and reopens the file to check the saved scene count and embedded geometry.
