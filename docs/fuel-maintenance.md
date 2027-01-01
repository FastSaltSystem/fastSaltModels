# Fuel maintenance in D-096

[Compact model](../outputs/fuel-maintenance/WISTR-fuel-maintenance.blend) · [Full model](../outputs/fuel-maintenance/WISTR-fuel-maintenance-full.blend) · [Build checks](../outputs/fuel-maintenance/checks.json)

Open the Compact file for review. The four scenes use the same objects. The standalone file omits the vessel and catwalk. Open [reactor site](reactor-site.md) scene 04 to see the installation.

| Scene | What to look for |
| --- | --- |
| [01 · Fuel maintenance](../outputs/fuel-maintenance/overview.png) | Six vessel-mounted tanks, transfer runs and three shared pressure assemblies in their installed positions |
| [02 · Complete services](../outputs/fuel-maintenance/services.png) | Distribution equipment, six heated pairs, supply and off-gas runs to the service boundaries |
| [03 · One tank](../outputs/fuel-maintenance/tank.png) | TK-FM-01 with the external jacket and transfer connections |
| [04 · Tank cutaway](../outputs/fuel-maintenance/cutaway.png) | The three storage compartments, dividers, air tubes and individual transfer lines |

## Rebuild

Run from fastSaltModels with fastSalt beside it. The [builder](../scripts/build_fuel_system.py) starts in an empty Blender scene. It uses Python geometry and the sibling `fastSalt/design/pids/fuel-maintenance/pid.toml`. No earlier model, generated report or drawing is required.

```sh
python3 scripts/rebuild_plant.py fuel-maintenance --check
python3 scripts/rebuild_plant.py fuel-maintenance --run
```

For the four PNG previews, run the builder directly without `--build-only`.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_fuel_system.py
```

The [interface](../scripts/fuel_interface.py) resolves sectors, storage compartments, pressure units and instrument tags from the P&ID. It assigns objects to seven collections. The earlier studies share the geometry routines for [equipment](../scripts/fuel_equipment.py), [curved tanks](../scripts/fuel_tanks.py), [pressure mounts](../scripts/fuel_mounts.py), [gas services](../scripts/fuel_gas.py), [heated pairs](../scripts/fuel_pairs.py) and [tank air hardware](../scripts/fuel_tank_air.py). The final geometry uses the [tall tank variant](tank-air.md). The intermediate storage envelope and original plug bend are retained to reproduce the installed coordinates.

The Full model supplies the site. The vessel, sector plugs, catwalk, common service tray and structural openings stay outside the assembly. The site excludes the earlier fuel maintenance copies and checks all 24 bracket footprints and both baffle opening sets. Profiles are compared by tag because the standalone collections change the traversal order. The installation still needs the earlier context stages for shared structures and services.

## Verification

Use a preserved Full plant from before the change as the reference. Run the first command before updating the integrated plant. The second command reuses the other current component builds.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_fuel_system.py -- \
  outputs/fuel-maintenance/WISTR-fuel-maintenance-full.blend \
  /path/to/reference/WISTR-gallery-D096-full.blend
python3 scripts/rebuild_plant.py plant --from fuel-maintenance --run
```

Blender 5.2.2 reproduced all 1,093 Full meshes from D-096 at `0786af8`, including the stored transforms, topology, material appearance, modifiers and visibility. The [checker](../scripts/check_fuel_system.py) also verifies the installed finish names. The [site comparison](reactor-site.md#verification) matched 3,370 objects across six collections. Both Compact and Full installations matched the existing `absorber-interiors` geometry fingerprints, with 9,412 objects and 7,643 meshes each. The pump, insulation, gallery and frame check reports were unchanged, including the [existing inspection access finding](sg-gallery-d096.md#scope-of-checks).

The P&ID review, curved storage study, heated pair routes, tall tank comparison and tank fit JSON files matched their earlier versions byte for byte.

These checks establish visual and geometric agreement with the reference. The distributor retains the representative metering equipment. The model does not establish transfer performance, storage capacity or safety margins.
