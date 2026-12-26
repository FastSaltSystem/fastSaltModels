# Fuel maintenance in the installation model

26 December 2026. The [Blender builder](../scripts/build_fuel_maintenance.py) reads the [Revision C working P&ID](../../fastSalt/design/pids/fuel-maintenance/README.md) and extends the [coolant gas return model](coolant-pid-3d.md). It saves a new [Blender file](../outputs/fuel-maintenance-pid/WISTR-fuel-maintenance.blend) with the installation in Scene 04 and six linked review scenes. The original file and its other studies remain available. The October review shows the earlier arrangement.

| Scene | What to inspect |
| --- | --- |
| [16](../outputs/fuel-maintenance-pid/overview.png) | Six heated bundles and three tank pairs around the vessel. The view omits the building services outside the tank area. |
| [17](../outputs/fuel-maintenance-pid/pair.png) | P3 serves F5 and F6, corresponding to sectors 6 and 1. The blue pressure and teal surge lines connect to the shared gas unit. The purple return joins the separate off-gas branch. |
| [18](../outputs/fuel-maintenance-pid/tank.png) | TK-FM-01 (F6) with the front and ends hidden. The three compartments correspond to R1/R2, R3/R4 and R5/R6. Orange indicates piping, independent of the fuel inventory. |
| [19](../outputs/fuel-maintenance-pid/selectors.png) | Six gas selectors, three level transmitters and three pressure transmitters on the representative lid. |
| [20](../outputs/fuel-maintenance-pid/sensors.png) | Gold collars mark US-FM-01 through 03 on the exposed transfer lines. The insulation and gas members are hidden here. |
| [21](../outputs/fuel-maintenance-pid/metering.png) | Two representative pump functions in the distributor enclosure. The internal routing to the six pairs remains open. |

## Mapping and limits

Each model tank retains its footprint and outer dimensions. The partitions divide it into three nominal bays for illustration. Internal cooling passages, line penetrations, joints, support design and capacities remain unresolved. The existing cooling air connections remain in Scene 04. The two old server-to-tank curve names ending in supply and return preserve the source route identities. Their service properties identify pressure and surge in this version. Each tank also has an off-gas return. Gas unit vessels, compressor, controller and instrument bodies are indicative shapes.

The existing floor pair at each tank now has a visual addition branch to the R5/R6 storage side and a withdrawal branch on the R1/R2 transfer line. The metering pumps are shown once for reference. No pump sharing arrangement has been selected. The pressure equalization function remains on the P&ID pending hardware selection. There is no separate gas takeoff at the high point, freeze valve or GD-FM detector. Sheet 4 indications and control logic are outside the geometry model.

## Rebuild and checks

From the repository root, with the sibling fastSalt checkout and the G-403 scene available, run

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python scripts/build_fuel_maintenance.py
```

Append `-- --build-only` to omit PNGs. The builder reads pid.toml and compares the 18 assignments and three shared units with the generated registers when available. It checks tag uniqueness and counts, derives a high point from each transfer tube's mesh rings and compares selected connection positions. See [review.json](../outputs/fuel-maintenance-pid/review.json) for the object map, sensor positions and 156 point comparisons. Some comparisons check the placement of new parts against their intended coordinates. They do not verify continuous bores, absence of interference, access, transfer performance, sensor suitability or emergency operation.
