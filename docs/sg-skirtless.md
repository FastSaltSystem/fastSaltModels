# Skirtless water and steam covers

**Comparison only.** [D-096](sg-secondary-access.md) records the selected welded layout. Local output links below work after rebuilding.

This separate layout retains the integral elbows and 1,180 mm station pitch. The hemisphere begins at the seal plane. The annular portion of each head and the center casting are separate meshes for rendering and represent one continuous cover. The section view colors tube sheets blue-gray and covers gold.

| Service | Tube sheet | Rim | Dome wall | Bolt group | Flange OD |
|---|---:|---:|---:|---|---:|
| Water | 420 mm | 230 mm | 90 mm | 18 M80 | 1,080 mm |
| Steam | 570 mm | 330 mm | 155 mm | 20 M80 | 1,150 mm |

Rebuild from the repository root with Blender and the lower-cover baseline present.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_skirtless.py
```

Open [the cutaway](../outputs/sg-skirtless/index.html#cut), [the Blender file](../outputs/sg-skirtless/WISTR-skirtless.blend) or [fit checks](../outputs/sg-skirtless/checks.json) after rebuilding.

See the fastSalt decision record in `calculations/steam-generator/secondary-access/README.md`. Dimensions illustrate a static comparison. The flange faces omit submillimeter seal details. The steam rim exceeds its comparison stress for the high gasket stiffness case. Local nozzle and ligament loads, thermal response, installed access and leak tightness remain open.
