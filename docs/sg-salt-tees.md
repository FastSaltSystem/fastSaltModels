# Lower salt inspection tees

The [D-095 module](sg-lower-covers.md) combines the preferred upper covers with removable lower covers, integral elbows and front-entry bolts.

[Eleven views](../outputs/sg-salt-tees/index.html) · [Blender model](../outputs/sg-salt-tees/WISTR-salt-tees.blend) · [Checks](../outputs/sg-salt-tees/checks.json)

The [ten-module assembly](sg-ten.md) ends at each module's salt stubs. This variant adds the stepped headers and connecting drops with an access tee in place of each lower elbow in the earlier gallery layout. Both [five-section module](sg-five.md) manifolds, their end closures, and the upper crossovers remain unchanged. The full plant model and shipping study remain separate.

## Views

- Scenes 01 and 02 show the supply connection with the plug seated and removed. The twelve bolt heads and handle illustrate a removable closure. The bolt holes in the tee flange are blind.
- Scenes 03 and 04 cut through the tee, manifold and drilled sheet. Scene 11 looks down the open bore. Only the center of the 360-tube field is directly visible. Reach to the ends of the manifold and passage through the formed tubes remain open questions.
- Scenes 05–07 show the two connections on one module, the full bank and a run of adjacent connections. The header samples in 05 stop at the module edges. The full bank has a blind small end and an open large end for each external connection.
- Scene 08 hides the lower side panel at supply connection 05 and shows the plug withdrawn. Scene 09 looks down across the 1.20 m aisle at the same withdrawal position with the overhead piping omitted. Scene 10 shows two braced rows on 6.4 m centers.

## Layout and assumptions

Each row has ten hot and ten cold inspection plugs. The 325 mm bores align with the original 355 mm OD stubs at local elevation 247 mm. The riser and header axes are 1.65 m from the generator center plane, 50 mm farther out than the earlier gallery. This leaves 22.5 mm from the outside of the riser to the module joint plane. The header keeps the previous bore steps of 1000, 900, 800, 650 and 450 mm. The reductions now fall midway between each pair of two-branch groups at the modular pitch.

The plug nose stops 5 mm shy of the vertical bore. The seated handle clears the inner side panel face by 116 mm. The largest header has only 25 mm to that face. With the panel removed and the plug translated 1 m outward, the nose clears the outer panel plane by 217.5 mm and the handle has 716 mm to the opposite panel. The handling equipment and the space needed to remove and store the panel are excluded.

The builder checks mesh continuity, bore alignment with sampled rays through the tee and original stub, header openings, selected plug positions and nominal envelope clearances. Treat the closure dimensions and short joint lands as visual assumptions. Installation tolerances, weld access, thermal movement, loads, sealing, fastener capacity, handling, inspection coverage and freeze protection remain unverified. The gallery saddles, external pipework, trace heating and panel hardware are omitted.

## Rebuild

Build the ten-module file first. From the fastSaltModels root run Blender 5.2.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_salt_tees.py
```

The builder writes a self-contained file and renders under outputs/sg-salt-tees. Append `-- --quick` to render small previews separately under outputs/sg-salt-tees-quick.
