# Six steam generators with the D-096 manifolds

[Saved checkpoint](../baselines/sg-gallery-d096-2026-12-31/README.md) · [Blender model](../baselines/sg-gallery-d096-2026-12-31/WISTR-gallery-D096.blend) · [Geometry checks](../baselines/sg-gallery-d096-2026-12-31/checks.json) · [Eight local views after rebuilding](../outputs/sg-gallery-d096/index.html)

The installed gallery applies the [D-096 module](sg-secondary-access.md) to the [D-093 installation](insulation-fit.md). The six banks keep their 6.4 m spacing and ten modules per bank at 2.36 m pitch. The gallery, pump locations, tube fields, support frames and exhaust ducts retain their earlier dimensions.

## Viewing the installation

| Blender scene | What to look for |
| --- | --- |
| 10 and 11 | Installed gallery and full plant with detailed tube bundles |
| 30 | Six banks with the exhaust hoods and lower side panels hidden |
| 31 | Two gold inspection plugs and one turquoise tee plug on each welded manifold |
| 32 and 37 | Straight and oblique views from the air plenum with the support frame |
| 33 | Bolted lower salt covers with integral elbows and fixed header drops |
| 34 and 35 | Upper crossover joints, gas line and receiver connection to H-401 |
| 36 | Insulation, hoods and exhaust ducts in place |

Scenes 30–37 isolate selected parts, omitting the dense tube bundles. The complete installation uses the same shared manifold geometry. Scene 20 retains its original reactor building cutaway, which excludes the gallery.

## Interfaces

Each five-section module has two welded steam manifolds and two welded feedwater manifolds. The 240 manifolds retain their vertical tee plugs and gain 480 downward inspection plugs. The [lower covers](sg-lower-covers.md) replace the old salt tees. The stepped headers meet the integral elbows at flanges. The [upper covers](sg-removable.md) retain their studs and three curved crossovers per module.

To match the side collector, the common gas line and jacket opening move 665 mm toward negative gallery Y. The line rises 120 mm. Each receiver and its branch move sideways with the line, keeping their elevations. The inlet riser shortens by 120 mm. The six branches still terminate on the existing H-401 header. Each bank has nine jumpers and one closed far end.

## Scope of checks

The builder checks continuity of all six gas lines between the blind end and the inlet elbow, the jacket slot, and the 120 salt drop positions. It screens the shared ten-module arrangement against the frame, secondary branches, ties and insulation. The upper check includes the collector hood. The six gas runs are checked against the jackets and surrounding direct gallery meshes except the common gas header.

The eight additional plugs at each of ten positions were checked against the installed frame and branches at 30 mm increments through 180 mm of downward travel. No intersections were found in these checks. This covers cold geometry only. Tool reach, working space, cover lifting paths, pressure integrity and hot clearances remain separate questions.

**Open inspection access issue.** The [tool approach report](../outputs/sg-gallery-d096/frame-checks.json) checks a straight 160 mm diameter cylinder from 300 mm above the plenum floor to the start of the local module check. Eight of 80 approaches in the repeated bank intersect the current transverse diagonals, four at the outer end of module 01 and four at the outer end of module 10. The smallest projected gap is −5 mm. The earlier 35 mm clearance used the previous bracing. The plug stroke remains clear. This check excludes the floor shoes below the starting plane and does not evaluate angled tool paths.

## Rebuild

The [Compact export](blender-detail.md) is the default. Append `-- --detail full` to generate `WISTR-gallery-D096-full.blend` separately. Both builds use full-detail inputs for the same fit checks.

For just the [standalone gallery](plant-rebuild.md#standalone-six-generator-gallery), run `python3 scripts/rebuild_plant.py gallery-d096 --run`. For the complete installation, use `python3 scripts/rebuild_plant.py plant --run`. Rebuild the installation inputs after switching from the earlier gallery chain. The command below reruns just the final views using the current full bank and fitted installation.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_gallery_d096.py
```

The builder saves the model and review files in `outputs/sg-gallery-d096/`. Append `-- --quick` for smaller preview renders without rewriting the Blender file.
