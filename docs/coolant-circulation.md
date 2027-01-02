# D-096 coolant circulation

The pump, mains and gallery collectors use the same engineering inputs as the calculations. Edit `design/engineering/coolant-system.toml` in the sibling fastSalt checkout. The main bore and wall apply to both services. The two insulation thicknesses remain independent. The pump row and vessel mating faces remain geometry inputs here.

The input migration reproduced 99 circulation objects and 725 pump parts exactly. Both models passed 42 interface checks. The standalone gallery matched 39 collections within 0.00763 mm of the D-096 reference. The existing inspection tool approach warning remains for modules 01 and 10.

Open [the Compact model](../outputs/coolant-circulation/WISTR-coolant-circulation.blend) after building. Scene 01 shows all three circuits. Scene 02 looks down on the hot runs (orange) and cold returns (blue), with the six gallery connections on each service at left and the vessel ends at right. Scenes 03–05 isolate loops A–C. Scene 06 shows the three drives and frames.

## Build

From fastSaltModels with fastSalt alongside, run

```sh
python3 scripts/rebuild_plant.py circulation --run
```

The first stage builds the [mixed-flow pump](salt-pump.md). The second [assembles the circuits](../scripts/build_coolant_circulation.py). Both run with empty outputs. To render the six PNG views as well, run the following after the pump stage.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_coolant_circulation.py
```

## Ownership and connections

- The sibling `design/engineering/coolant-system.toml` and its verified sources supply circuit identities, main sizes and pump elevations. [Site coordinates](../models/wistr_site.py) set the elevation datum. The [route definitions](../scripts/coolant_routes.py) hold the vessel mating points, pump spacing and bend layout in installed metres.
- [Pump fit](../scripts/coolant_pump_fit.py) builds the frames and fits the discharge jackets and adjacent fasteners. All three placements share one detailed cartridge. [The installation stage](../scripts/install_sg_gallery.py) takes the pump row and three sets of mains from the full circulation file.
- [The header definitions](../scripts/coolant_headers.py) supply both this model and the standalone gallery. The installed model uses the gallery copy of the six collectors and twelve branches. The [gas service stage](gallery-pumps.md) connects the seals to the site utilities.
- [The local report](../outputs/coolant-circulation/checks.json) records equipment, waypoints, dimensions, source hash and 42 centreline checks. [Interface checks](../scripts/coolant_interface.py) cover the vessel ends, pump faces, connections to the collectors and both ends of every gallery branch. The installed check measures the six vessel faces directly. The 0.01 mm tolerance is for digital model comparison.

For a routing edit, run `python3 scripts/rebuild_plant.py plant --from circulation --run` with current upstream outputs. Start at `pump` for a pump edit. Rebuild both `gallery-d096` and `circulation` for a shared header edit before installing. See the [plant rebuild guide](plant-rebuild.md) for the complete build.

## Verification

Use a previously generated full D-096 clean build as the second input. Preserve that reference before replacing any plant outputs.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_coolant_circulation.py -- outputs/coolant-circulation/WISTR-coolant-circulation-full.blend outputs/sg-gallery-d096/WISTR-gallery-D096-full.blend
```

The independent build matched all 99 objects (51 pipe and marker objects, 45 support parts and three pump instances) and all 725 shared pump parts. The exact check includes mesh coordinates, connectivity, transforms, material appearance and bevels. It ignores Blender's automatic numbering of repeated pump parts. Both installed views contain the assembly.

For the older December 31 file, append `--legacy-world`. That file used different mesh origins and names. This option compares the external parts by face connectivity and world coordinates, retains the exact cartridge check and omits external appearance and name checks on mesh data. The largest measured displacement was 0.00303 mm. The installed flange and pipe checks gave offsets below 0.004 mm. These results cover model geometry only.
