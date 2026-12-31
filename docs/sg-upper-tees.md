# Upper salt crossover tees

[Ten views](../outputs/sg-upper-tees/index.html) · [Blender model](../outputs/sg-upper-tees/WISTR-upper-tees.blend) · [Geometry checks](../outputs/sg-upper-tees/checks.json)

See the [removable upper cover variant](sg-removable.md) for full access to the five-section tube sheets.

This study replaces the two elbows on each upper bridge in the [lower inspection tee assembly](sg-salt-tees.md). The original salt chambers, tube sheets, three crossover stations per module, gas taps and local gas collection tubes remain in place. Each ten-module generator contains 30 crossovers, 60 upper inspection plugs, 30 taps and the existing 20 lower salt plugs. The original modules retain separate gas collection segments. This study leaves the connections between those segments and the gallery gas header open.

## Views

Scenes 01 and 02 isolate the middle crossover and show the right plug seated and raised. Scene 03 cuts through the paired tees, recessed plug, horizontal passage, tap and tube sheets. Scene 04 looks into an open port. The gas collection line and chambers are shortened in closeups. Scenes 05 and 06 show the entire module with the six inspection plugs installed and hidden. Scene 07 uses the side shroud and rail positions from the earlier [gallery enclosure](sg-wool-panels.md). Scene 08 spans adjacent modules. Scenes 09 and 10 show the full bank and its braced neighbor with the lower tees retained.

## Dimensions and checks

The two 200 mm clear openings are on 539.8 mm centers. The crossover axis stays at local elevation 14.006 m. Each plug has a 310 mm shoulder, eight illustrative fasteners and a handle. The nose extends 85 mm below the seat and stops 4 mm above the horizontal bore. The model keeps the original 25 mm OD central tap and 50 mm OD collection tube.

The builder checks the connected solid walls of the crossover and plug, casts rays along the salt and gas passages, and checks the repeated plug geometry against the tee and gas connections at sampled lift positions. A 240 mm lift puts the nose 155 mm above the seat. Horizontal clearance from the plug rim to the gas tube is 89.9 mm. The seated handle is 102 mm below the top of the collection tube. The raised handle is 14 mm below the earlier hood rail datum at 14.55 m. This is an elevation comparison only. The exhaust hood and the lifting equipment are omitted.

The vertical projection through each bore contains 16 complete tube mouths, 48 of 360 per side of each module. The remaining positions require a reach study. These checks cover nominal static geometry. Plug sealing, fastener and handle loads, thermal movement, venting performance, inspection tooling and working room are unresolved.

## Rebuild

First build the lower tee study. Run from the fastSaltModels root with Blender 5.2.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_upper_tees.py
```

The full build writes the self-contained model, images and review page under outputs/sg-upper-tees. Append `-- --quick` for small renders in outputs/sg-upper-tees-quick.
