# Steam generator supports over the air plenum

[Blender study](../outputs/sg-open-plenum/WISTR-open-plenum.blend) · [Eleven views](../outputs/sg-open-plenum/index.html) · [Geometry measurements](../outputs/sg-open-plenum/checks.json)

This option uses the three existing seats under each [modular generator](sg-modular-gallery.md). The center plinth bears on the gold I-beam. The two outer sole plates bear on the blue I-beams. All three sit at the former deck elevation. The lower slab receives the posts. The model retains the upper deck beneath the aisles, branch piping and header supports so the space around the generators does not become a bypass for plenum air.

Scenes 01–03 show the support arrangement. Compare 04 and 05 from the same underside camera, then use 06 to hide the dampers. Scenes 07–09 show the common plenum, including a perspective from inside it. Scenes 10–11 retain all six generators and services. The previous slotted deck appears only in scene 04.

## Assumptions and measured fit

Each 23.5 m beam sits on six posts. The four interior post stations fall at module seams. With the illustrative 500 mm beam depth, the lower flange sits 2.20 m above the plenum floor between posts. The 108 post bases show where concentrated loads would reach the lower slab. The study leaves the original pipe elevations, generator spacing, fan positions and ducts in place.

The nominal inlet spans increase from 650 mm each to 741 mm on the feedwater side and 770 mm on the steam side. At 23.4 m open length, the gross rectangle area per generator rises from 30.42 to 35.36 m². This excludes deductions for damper channels, blades and other obstructions. No flow increase is assumed.

| Plug | Old opening edge | New flange edge | New damper channel |
|---|---:|---:|---:|
| Feedwater inner | 51 mm | 95 mm | 85 mm |
| Feedwater outer | 21 mm | 67.9 mm | 57.9 mm |
| Steam inner | 38 mm | 82 mm | 72 mm |
| Steam outer | 8 mm | 84.2 mm | 74.2 mm |

These are transverse gaps from the plug envelope. The builder also checks all ten module stations against open blades and post hardware. The measurements describe a static projection. Tool access, damper travel, bearing details, thermal movement, bracing, beam deflection, slab capacity, seismic loads and airflow distribution remain open. A useful next comparison is differential movement between the center and side supports under operating loads.

## Rebuild

First build the full modular gallery. Run from the repository root using Blender 5.2.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_open_plenum.py
blender --background --factory-startup --disable-autoexec outputs/sg-open-plenum/WISTR-open-plenum.blend --python-exit-code 1 -P scripts/check_sg_open_plenum.py
```

Append `-- --quick` to the first command for small renders in a separate preview folder.
