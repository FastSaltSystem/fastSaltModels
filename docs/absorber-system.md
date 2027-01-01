# D-096 absorber system

[Compact model](../outputs/absorber-system/WISTR-absorber-system.blend) · [Full model](../outputs/absorber-system/WISTR-absorber-system-full.blend) · [Build checks](../outputs/absorber-system/checks.json)

Open **02 | Internal tanks and reservoirs** to see all six radial absorber tanks and the twelve hot-plenum reservoirs. Each tank is a single envelope representing two chambers. The paired connections remain visible. The model does not resolve the internal partitions.

| Scene | What to look for |
| --- | --- |
| [01 · Absorber system](../outputs/absorber-system/overview.png) | The twelve catwalk modules, their connections, plugs and internal equipment |
| [02 · Internal tanks and reservoirs](../outputs/absorber-system/interior.png) | All six tanks, their braces, tubes and reservoirs |
| [03 · Complete services](../outputs/absorber-system/services.png) | Both shared headers, all 24 branches and the service lines to the building interface |
| [04 · One tank and two reservoirs](../outputs/absorber-system/station.png) | Both bottom connections, the reservoir maintenance lines and the common plug |

## Build

Run from fastSaltModels with the sibling [absorber P&ID](../../fastSalt/design/pids/absorber-system/absorber-system.toml) in place. The first command starts with empty outputs. The second also renders the previews.

```sh
python3 scripts/rebuild_plant.py absorber-system --run
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_absorber_system.py
```

The [builder](../scripts/build_absorber_system.py) uses the [reactor dimensions](../models/wistr_reactor.py), [installation datum and module envelopes](../models/absorber_layout.py) and catwalk layout. It generates temporary spider geometry for the fastener interfaces. The saved model contains only the absorber equipment in the installed pose. The [vessel and well](vessel-well.md) own the spider and vessel supports. The building owns the catwalk and grating.

The [site](reactor-site.md) imports the nine Full equipment collections once. The close-up shares the original objects. The older maintenance and gas studies still supply context for other equipment through the fin study. The site skips their absorber copies. To refresh just this assembly and its five downstream stages, use `python3 scripts/rebuild_plant.py plant --from absorber-system --run`. If interfaces with other equipment change, refresh their source stages as well.

## Verification

The earlier D-096 plant included 676 absorber meshes. Its equipment filter omitted the 174 internal meshes in the detailed maintenance study. The new model retains both sets.

| Reference | Meshes compared |
| --- | ---: |
| D-096 plugs and fasteners, catwalk modules, gas connections, maintenance equipment and distribution lines | 676 |
| Six tank envelopes, 96 reservoir parts, 54 internal tubing and strip parts, 18 braces | 174 |
| Total | 850 |

Compare the Full model against preserved reference files. Use the same command with the rebuilt Full plant as the first argument to test installation.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_absorber_system.py -- \
  outputs/absorber-system/WISTR-absorber-system-full.blend \
  /path/to/reference/WISTR-gallery-D096-full.blend \
  /path/to/reference/WISTR-reservoir-maintenance.blend
```

The [checker](../scripts/check_absorber_system.py) evaluates the seated geometry in maintenance scene 04, transforms it to installation coordinates and compares the vertices, topology, transforms, material appearance and visibility. Blender 5.2.2 reproduced all 850 meshes in the independent and installed Full models. The two earlier studies reproduced their maintenance and routing reports byte for byte. The A/B assignments remain provisional. These checks cover geometry and model consistency only.
