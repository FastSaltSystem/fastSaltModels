# Fuel recycling connections to the curved tanks

Open [WISTR-fuel-pairs.blend](../outputs/fuel-pairs/WISTR-fuel-pairs.blend). The model extends the [absorber gas layout](absorber-gas.md) while retaining the distributor on its original floor skid, the recycling building connection and the catwalk gas services. Scene 04 contains the assembled building. The other original views remain gas and storage studies.

The [well model](storage-well.md#tank-cooling-in-the-curved-layout) omits the earlier tank air connections and their header openings. The illustrated heating applies to the fuel lines.

| Scene | View |
| --- | --- |
| 11 | [Six insulated pairs](../outputs/fuel-pairs/pairs.png) with the well, baffle and vessel hidden |
| 12 | [Plan](../outputs/fuel-pairs/plan.png) with jackets hidden and tank numbers visible. Stacked pairs overlap in plan. |
| 13 | [Tank 01](../outputs/fuel-pairs/detail.png) with the two branches exposed |
| 14 | [Well and baffle](../outputs/fuel-pairs/well.png) showing the six crossings |
| 15 | [Distributor](../outputs/fuel-pairs/distributor.png) with the front runs cut short to show the pairs |

Two banks of three outlets face the well. Each pair follows the lower perimeter and rises beside its tank. Each crosses the modeled well and steel baffle in one opening. The two 50 mm OD tubes and their individual trace paths share a jacket with 50 mm of insulation, following the visual allowances in [wistr_site.py](../models/wistr_site.py). Separate jackets cover the branches at the lid. The orange addition line ends over the R5/R6 bay. The blue withdrawal line joins the existing R1/R2 core transfer line at the tank, following the [fuel maintenance drawing](fuel-maintenance-pid.md).

The [route record](../outputs/fuel-pairs/routes.json) includes lengths, endpoints and expected model contacts. The builder checks branch endpoints, visible connections and selected mesh intersections. Distributor internals, jacket closures, supports, wall seals, thermal performance and installation access remain outside this layout study.

## Rebuild

Generate the [curved tank report](vessel-storage.md) and [absorber gas model](absorber-gas.md) first. Run the [builder](../scripts/build_fuel_pairs.py) from the models repository root.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python scripts/build_fuel_pairs.py
```

Append `-- --build-only` to skip renders or `-- --views pairs detail` for selected views.
