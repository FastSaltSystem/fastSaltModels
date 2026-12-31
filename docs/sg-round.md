# Circular bundles and hemispherical water and steam manifolds

**Comparison only.** [D-096](sg-secondary-access.md) records the selected welded layout. Local output links below work after rebuilding.

[Blender model](../outputs/sg-round/WISTR-round.blend) · [Ten views](../outputs/sg-round/index.html) · [Checks](../outputs/sg-round/checks.json) · [Earlier adjoining domes](sg-domes.md)

This is a standalone geometry comparison. The D-095 module and gallery remain unchanged. Use scenes 01 and 02 for the packing, 03–05 for the lower assembly and drilling, 06 for the crowns, 07–08 for the full height, 09 for five adjacent stations and 10 for the insides of the heads.

## One section

Each bank contains nine rows of 8, 12, 16, 18, 18, 18, 16, 12 and 8 water or steam legs. The 126 U-tubes remain planar with 18 transverse positions. The intermediate rows have 7, 13, 15, 17, 17, 15, 13 and 7 positions. Each side uses 72 salt and 32 air tubes. The dimpled straight profiles come from the D-095 Blender file. The active straight span is 10 m. The gold salt tubes stop at the side and upper interface planes.

The original 193 × 414.6 mm box post sits between banks centered 356 mm either side. Each 453.6 mm tube envelope fits inside a 454 mm ID bearing ring. Seven 54 × 3 mm straps per bank wrap around the 470 mm OD rings. The curved saddles leave 1.5 mm nominal clearance to the straps. A smooth circular ring leaves gaps around the stepped perimeter. The model does not establish uniform contact or compression. Filler pieces, strap tightening, guide movement and support attachments remain open.

## Lower assembly and repetition

The legs spread from 24.6 to 35 mm transverse pitch at 49.2 mm row pitch. Each disk has 126 holes of 24.7 mm diameter, leaving 16.1 mm from the nearest bore edge to the 660 mm ID chamber. Both disks use the prior illustrative thicknesses of 214.4 mm for water and 284.6 mm for steam. Carrying forward the prior 44.4 and 73.7 mm wall allowances gives 748.8 and 807.4 mm outside diameters. The hemispheres meet the disks without retention hardware. The steam crown reaches 688.3 mm below the top of its sheet, 86.3 mm below the foot of the post. Existing floor supports and plenum clearance need review.

The five-station view uses an assumed 830 mm repeat, leaving 22.6 mm between steam heads and 354 mm between adjacent straps. The old 442.8 mm repeat cannot fit either the heads or the straps. Air bypass closure, salt headers, water and steam branches, seals, fasteners, replacement supports and room to lower the heads have yet to be modeled. The trial pitch excludes fastening hardware.

## Rebuild and checks

Run from the model repository root with Blender 5.2.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_round.py
```

The build checks all 252 tube endpoints against the drilling coordinates and checks disk mesh topology. It tests 10,215 nearby tube pairs plus tubes against the post, saddles, straps, bearing rings and sheets. No surface intersections were detected in those tests. The file is reopened to verify the saved scenes and embedded geometry. Checks use undeformed meshes. Pressure capacity, thermal motion, heat transfer, flow distribution and manufacturing tolerances are outside this comparison.
