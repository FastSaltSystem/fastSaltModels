# Curved storage in the reactor building

Open [the Blender fit study](../outputs/storage-well/WISTR-storage-well.blend). The study combines the [curved storage model](vessel-storage.md) with the reactor building from the [fuel maintenance layout](fuel-maintenance-pid.md). It leaves both source models intact.

| Scene | What to look for |
| --- | --- |
| [01 Building](../outputs/storage-well/fit.png) | Catwalk and steam generators in the original 42 m building footprint |
| [02 Cutaway](../outputs/storage-well/cutaway.png) | Curved tanks behind the steel sheet and concrete wall |
| [03 Plan](../outputs/storage-well/plan.png) | Six tank envelopes, two air spaces and all twelve catwalk supports |
| [04 Building plan](../outputs/storage-well/building-plan.png) | Floor layout with the overhead air header hidden |
| [05 Connections](../outputs/storage-well/connections.png) | Collector boxes and pipe flanges between catwalk columns |
| [06 Below the deck](../outputs/storage-well/inside.png) | Foreground wall, baffle, air inlet and pipes removed for visibility |

## Geometry

The enlarged steel baffle has a 10.80 m inside diameter and 12 mm wall. The nominal baffle-to-concrete gap is 220 mm. The concrete well has an 11.264 m inside diameter and a 12.064 m outside diameter. Its floor and the bottom baffle sheet extend outward at the existing elevations. All six tanks retain their 23.625 m³ gross envelopes. The roof of the annulus has six openings for the short bundles.

The draft moves the six coolant flange assemblies just outside the new wall, with pipe joints at radius 6.25 m. It shortens the adjacent straight pipe segments, retaining the original bends. The two air collectors are shallower and narrower to keep their existing duct terminals between the columns. The nozzle holes, air openings and low drain passage are modeled as clearances.

The [fit report](../outputs/storage-well/fit.json) records approximately 0.272 m from the outermost modeled tank hardware to the nominal baffle radius and 0.845 m from the well to the nearest catwalk baseplate. These are radial gaps. The builder screens mesh surface intersections involving the enlarged enclosure, air collectors, tank assemblies and selected surrounding equipment. Existing contacts at the stub and duct connections are listed separately. Intentional interfaces within the assembly are excluded.

The study omits the roof, building shell, removable top insulation and the old remote tank runs. Reconnecting the relocated tanks to external services and refitting insulation channels remain open. The screen does not establish installation or maintenance access, cooling performance, structural adequacy or fuel storage safety.

## Tank cooling in the curved layout

The six curved tanks sit inside the vessel air baffle. The builder omits the former rectangular tanks’ six fresh-air branches and six exhaust branches. It also removes the corresponding header openings before copying the geometry. The fit report records the closed connections and retained reactor and steam-generator inlets. The check tests the header surfaces at the former duct centers, including all three layers of the hot header floor.

The well provides space around the tanks. No internal tank air passages, dedicated airflow controls or tank heaters are shown. Heat traces in the [fuel-pair study](fuel-pairs.md) belong to the piping. The ability to remove heat from stored fuel and keep fuel above freezing remains open.

## Rebuild

Generate the two inputs first. Run the [builder](../scripts/build_storage_well.py) from the repository root.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python scripts/build_storage_well.py
```

Append `-- --build-only` to skip renders or `-- --views cutaway plan` to select images.

The [tank air draft](tank-air.md) adds through-tubes and one inlet butterfly valve per tank in a separate Blender file.
