# Inspection access through the welded water and steam manifolds

**D-096 · Preferred standalone module · 31 December 2026**

![Four welded manifolds with eight added plugs](../baselines/sg-secondary-access-2026-12-31/ports.png)

[D-096 checkpoint](../baselines/sg-secondary-access-2026-12-31/README.md) · [Blender file](../baselines/sg-secondary-access-2026-12-31/WISTR-secondary-access.blend) · [Checks](../baselines/sg-secondary-access-2026-12-31/checks.json) · [Six local views after rebuilding](../outputs/sg-secondary-access/index.html)

The preferred D-096 five-section module starts from [D-095](sg-lower-covers.md). Both salt covers retain their removable joints. The two water manifolds and two steam manifolds retain their welded shells, solid ends and [vertical tees](sg-five.md). A gold plug marks each additional downward opening. Turquoise marks the existing plugs. Open scene 02 for the approach past the supports, scenes 03–05 to see the bores and scene 06 for the lower assembly. The [six-generator gallery](sg-gallery-d096.md) now uses this module in a separate installation model. The saved D-095 baseline is unchanged.

| Dimension | Feedwater | Steam |
| --- | ---: | ---: |
| New access bore | 63 mm | 73 mm |
| Saddle base and upper diameters | 176 / 144 mm | 250 / 206 mm |
| Extra access stations along each manifold | ±615 mm | ±615 mm |
| Existing tee station, inner / outer | −221.4 / +221.4 mm | −221.4 / +221.4 mm |
| New entries per five-section module | 4 | 4 |

The added ports use short hollow collars. The plugs and saddle envelopes borrow the shapes of the existing tees for access review only. The port bodies are separate solids. Threads, seats, seals, welds, pressure reinforcement and hot stresses are outside this layout check.

## Geometry checks

The builder bores each half shell and checks the shell and collar meshes for open edges. It probes the eight new bores and checks the 315 nominal hole positions and adjacent sheet material on each of the four drilled fields. The greatest horizontal distance from a tube center to its nearest entry falls from 1,309.9 to 484.1 mm. This distance excludes insertion depth, obstacles and tool articulation.

The standalone checks include a 180 mm downward stroke and a 160 mm diameter approach from 1.4 m below the top of the tube sheet. The [cross-braced frame](sg-cross-braced-plenum.md) check repeats the projections at all ten module positions. The first ±664.2 mm trial overlapped the end-brace bounding boxes by 14.2 mm. Moving the ports inward by 49.2 mm gives a minimum projected gap of 35 mm at the end bracing. The frame check extends to 300 mm above the plenum floor. The floor shoes encroach on the projection below this level. The tool would have to enter from the side above the shoes. Neither personnel clearance nor installation of the tool has been checked.

For plugging, a separate tool study should check entry through the smaller 63 mm bore, a turn inside the half shell, alignment with the outermost tube holes and reaction support. The present study does not demonstrate plugging reach.

## Rebuild

Run from the repository root with Blender 5.2. Build the cross-braced plenum first to include the repeated-frame check. Without that file the builder reports standalone results only.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_secondary_access.py
```

## Comparison models

The welded assembly with eight new ports weighs about 9.13 t for water and steam hardware, including drilled sheets. The skirtless alternative weighs about 56.84 t on the same basis. The following standalone studies preserve the alternatives considered before D-096. Their builders read the D-095 checkpoint.

[Five adjoining domes](sg-domes.md) · [Circular bundles](sg-round.md) · [Bolted heads](sg-round-bolted.md) · [Integral elbows](sg-round-integral.md) · [Skirtless comparison](sg-skirtless.md)
