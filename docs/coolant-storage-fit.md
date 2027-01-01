# Coolant preparation and storage

## Standalone TK-401 model

The [inventory calculation](../../fastSalt/calculations/reactor/coolant-inventory-check.md) gives a working requirement of 1,216.3 m³. The bare 11.5 m × 16 m TK-401 provides 1,227.9 m³, leaving 11.6 m³ after the 10% allowance. Its 12.202 m insulated envelope sits at (20.35, 20.70) m with the same bottom and roof elevations. The curved enclosure grows to 7.55 m inside radius, retaining the shared west wall and the north receiving opening. J-401 remains 0.20 m above the slab.

Run from `fastSaltModels` with Blender 5.2 and a sibling `fastSalt` checkout.

```sh
python3 scripts/rebuild_plant.py coolant-storage --check
python3 scripts/rebuild_plant.py coolant-storage --run
```

Open [the Compact model](../outputs/coolant-storage-standalone/WISTR-coolant-storage.blend) or [the layout report](../outputs/coolant-storage-standalone/layout.json). The builder reads [tank dimensions](../../fastSalt/design/engineering/coolant-storage.toml) and [inventory results](../../fastSalt/calculations/reactor/coolant-inventory-results.json) directly. No previous Blender file is needed. The full-detail installation input sits beside the viewing file. For seven optional images run `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_coolant_storage.py`.

| Scene | Contents |
| --- | --- |
| 01 and 02 | Open silo and plan of the attached preparation room |
| 03 | Inventory section with heel, 890 K charge, allowance, surplus and gas space |
| 04 | Transfer pump, low point, pipe routes and preparation tie |
| 05 and 06 | Preparation room and receiving opening, then the enclosed unit with roofs |
| 07 | Bare tank with supports and local services |

The model uses site coordinates. The reactor drum forms part of the enclosure when installed. Its 21 m radius and the shared west wall define the fit checks even when the building is absent. Preparation is represented by the room, receiving access and B-401 tie. Floor connections end at the local pump and preparation interface. The gas route ends at the H-401 tee. Site runs and external buildings belong to the installation. The layout and support footprint checks do not qualify routing, wall penetrations, supports or maintenance access.

[Installation](../scripts/storage_installation.py) imports seven named collections from the full file. Only the standalone model includes the bare vessel and inventory section. Compare against an existing installed D-096 file or the earlier storage study with

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_coolant_storage.py -- outputs/sg-gallery-d096/WISTR-gallery-D096-full.blend
```

The [comparison](../scripts/check_coolant_storage.py) checks names, transforms, mesh vertices and faces, curve points and radii, bevels and material colors. A comparison with the earlier study matched all 119 objects in ten collections. The plant comparison matched all 111 installed objects, including the local connections. The layout report remained identical. Use scene 11 of the [integrated plant](sg-gallery-d096.md) for the surrounding buildings.

## Earlier compact fit studies


Follow-up: the owner selected an [attached tank-bay draft](tank-bay-draft.md) beside coolant preparation. The findings below document why the earlier interior location was unsuitable.

14 October 2026. Owner-selected size: **8.2 m bare diameter × 16 m bare height**, subject to future SG/inventory revisions (D-058). Current installation/site scenes retain the earlier 4 × 8 m tank. The [selected envelope](../../fastSalt/design/engineering/coolant-storage.toml) is separate from the unresolved location.

![Proposed tank at the existing location](../outputs/coolant-storage-fit/coolant-storage-fit.png)

## Finding

The tank fits inside the gross building envelope, but **does not fit the current equipment arrangement at its existing centre (14, −6.5) m**.

| Check at existing position | Result |
| --- | --- |
| Insulation/cladding outside diameter | 8.902 m |
| Clearance to nominal inside building wall | 0.463 m; excludes access and local columns/ducts |
| Tank insulation top above floor | 17.316 m, retaining 0.9 m support height |
| Ladder top allowance above floor | 17.60 m |
| Hoist body underside above floor | 22.73 m; about 5.13 m higher than ladder allowance |
| Maintenance platform overlap | 1.65 m into its south edge; both receiving trays affected |
| Fresh-air header | Tank overlaps the floor duct; about 2.05 m radial penetration into its nominal band |
| SG-3 fresh-air branch | Sampled pipe-envelope overlap about 0.60 m |
| Loop-3 insulated hot coolant pipe | Sampled pipe-envelope overlap about 0.12 m |
| Local transfer-pump motor | Enlarged tank insulation envelope overlaps its present location |

The two bottom tank connections are intentional interfaces, not clearance failures. Their routes would need coordination with any relocation. The small nominal wall clearance is not an adequate demonstration of inspection access. The height comparison is not a loaded-crane swept-path or removal-clearance assessment.

## Capacity of this draft size

Using the same provisional 25 mm radial wall, 100 mm end-height allowance, 20% freeboard and 5% heel gives **829.5 m³ internal** and **622.1 m³ working acceptance**. The D-063 inventory revision requires **526.5 m³ working acceptance**, including a 10% inventory allowance; this leaves about **95.6 m³ additional margin**. The earlier fit study used 588.9 m³ and 33.2 m³ margin; its geometric interference findings are unchanged. Tank geometry, wall, supports and thermal/pressure design remain unresolved.

## Basis and next step

Read the current saved `outputs/site-45-bends/fast-salt-site.blend` in Blender without changing or saving it. Compare the proposed cylindrical jacket envelope with existing platform boxes and sampled pipe jacket guide paths; use current Python configuration for nominal building, header and height dimensions. The [report](../outputs/coolant-storage-fit/fit-report.json) identifies the source scene by hash. This is a selected fit screen, not a complete intersection audit. The plan intentionally shows selected equipment only; duct column pockets are omitted.

The next layout study should test a relocated tank and coordinated changes to the laydown platform, air duct/branch, salt pipe and transfer pump before deciding whether the building must grow. No alternative location has yet been shown to clear all equipment and access routes. Existing scene geometry and historical baselines remain unchanged.
