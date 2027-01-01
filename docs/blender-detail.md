# Blender model detail

**Compact is the default for viewing models.** Build the geometry and run the checks at full resolution. Simplify only the final display copy. Keep the original Python path definitions, tube dimensions and full cross-sections available for later builds.

## Opening or rebuilding the gallery

| Detail | Local file | D-096 result |
| --- | --- | --- |
| Compact | [WISTR-gallery-D096.blend](../outputs/sg-gallery-d096/WISTR-gallery-D096.blend) | 29.6 MiB, 1,936,075 vertices |
| Full | [WISTR-gallery-D096-full.blend](../outputs/sg-gallery-d096/WISTR-gallery-D096-full.blend) | 89.8 MiB, 4,516,299 vertices |

The [original checkpoint](../baselines/sg-gallery-d096-2026-12-31/README.md) remains at full resolution. With the [gallery prerequisites](sg-gallery-d096.md#rebuild) in place, run either command from the repository root.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_gallery_d096.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_gallery_d096.py -- --detail full
```

Each file has its own JSON summary. Both contain all 37 scenes and 60 generator modules. The D-096 Compact export changes 206 pipe meshes. The saved mesh coordinates and face indices match the Compact comparison, and the Full export matches the original checkpoint. The existing generator assembly checks run before simplification. Use Full for dimensions, intersections and clearance studies.

To compare profiles directly from the checkpoint, run the following command and open the [local comparison](../outputs/sg-pipe-detail/index.html). This does not require intermediate installation builds.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/compare_gallery_pipe_detail.py
```

## Adding a builder

Use the shared [export helper](../src/textual_graphics/blender_detail.py). Put the repository's `src` directory on Blender's Python path, then add the following to the builder.

```python
from textual_graphics.blender_detail import add_detail_argument, save_model

add_detail_argument(parser)  # before parsing Blender's script arguments
# ... build, run checks, select the initial scene ...
summary = save_model(out / "example.blend", args.detail)
```

- The default keeps the usual filename. `--detail full` creates a separate `-full.blend`. Regenerate from Python and full inputs to recover detail.
- Like `build_wistr.py` and `build_site.py`, use `intermediate=True` if another builder reads the result. A normal build then saves the full input alongside the Compact copy. Use `build_input(path)` to select that input. Existing full files without a suffix still work.
- The exporter replaces supported meshes in memory. Call it after all geometry operations. Intermediate checkpoints and historical studies can keep their original full geometry. The exporter rejects a second pass over a marked display mesh.
- Compact samples 12 of the original 48 points around each eligible circular shell. It retains the 14 sides of eligible small open sweeps. The 2 mm tolerance controls skipping intermediate sections along paths in metre-based models. It excludes the separate faceting error around a pipe. End centers stay fixed. Matching insulation and cladding share section positions.
- The helper recognizes the existing tagged sweep patterns. Shared meshes, nonstandard topology, UV layers and unsupported modifiers are left alone. The same rule leaves drilled plates, tube bundles, valves, supports and other equipment at their original detail.

Run the isolated export tests with Blender.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/test_blender_detail.py
```
