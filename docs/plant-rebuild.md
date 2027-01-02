# Rebuilding the D-096 plant

The pump, circulation and gallery stages use schema 3 of `fastSalt/design/engineering/coolant-system.toml` and its `fast_salt_engineering/circulation.py` reader. Use matching checkouts. These stages read shared dimensions through [pump_row.py](../scripts/pump_row.py). The circulation view also verifies adopted result hashes. See [circulation checks](coolant-circulation.md).

The current plant is scene **11 | Full installation** in the [D-096 gallery](sg-gallery-d096.md). The `site` and `reactor` targets produce earlier construction stages. Use `plant` to see all later revisions together.

The [checkpoint policy](../CONTRIBUTING.md#blender-checkpoint-policy) keeps routine working scenes local. Python, engineering inputs and reference drawings belong in source control. Local Blender files carry geometry between processes. A clean build must be able to replace every one of them.

## What is already separate?

The [assembly model](assembly-models.md) defines a hierarchy, component identities, local coordinates and named ports. Existing Python packages already separate many reactor, installation and site functions. The newer studies often open a whole earlier scene to reuse a few collections. This makes the build order different from the physical hierarchy.

The [Python build map](../models/plant_build.py) groups the current construction stages by subsystem and records the script, required stages, options and outputs for each. These are build targets within one repository. A target can still require other groups.

| Group | Selected targets | Current dependency |
| --- | --- | --- |
| Historical reactor | `cover`, `cassette`, `reactor` | Builds from source and reference drawings. Later stages revise accessories. |
| Historical buildings and turbine plant | `installation`, `turbine`, `site` | Imports the reactor and builds the turbine hall, service rooms and initial coolant layout. |
| [Absorber system](absorber-system.md) | `absorber-system` | One stage from Python and the absorber P&ID, including all six internal tanks and twelve reservoirs. |
| Historical absorber context and coolant gas | `absorbers`, `coolant-gas` | Retained for earlier studies. The current plant builds Gas Services directly. |
| [Reactor core](reactor-core.md) | `reactor-core` | One stage from local Python. The site imports the six tubing support frames. The remaining geometry is available in the standalone model. |
| [Sector caps and plugs](sector-caps.md) | `sector-caps` | One stage from Python. Six seated assemblies with fasteners and 24 hooks. The frame views are for context. |
| [Fuel maintenance](fuel-maintenance.md) | `fuel-maintenance` | One stage from Python and the fuel maintenance P&ID. Includes six tanks, three pressure units and their services. |
| Historical fuel, catwalk and vessel studies | `fuel`, `storage`, `well`, `pressure`, `catwalk`, `absorber-gas`, `fuel-pairs`, `tanks`, `baffle`, `compact-well`, `collector`, `air-path`, `passages`, `fins`, `covers`, `clearances` | Retained for comparison through the earlier gallery build. |
| [Vessel cooling](vessel-cooling.md) | `vessel-cooling` | Builds the fins, baffles, divider, closure, collector and ducts using only `vessel-well` and local sources. |
| Steam generator tube bundles | `tube-layout`, `bundles` | Independent Python geometry in four stages. |
| [Reactor building structure](reactor-building.md) | `reactor-building` | Shell, floor, access, stair and air openings. One stage with no input models. |
| [Site and service buildings](site-buildings.md) | `site-buildings` | Shared service rooms, receiving apron, roof and two stacks. One stage with no input models. |
| [Reactor vessel and well](vessel-well.md) | `vessel-well` | Fixed vessel, nozzles, supports, spider and concrete well. One stage with local interface dimensions and no input scenes. |
| [Insulation and lifting](insulation-fit.md#standalone-covers) | `insulated-covers` | One stage from Python and the sibling insulation specification. The six covers and fixed outlet have separate collections. |
| [Reactor building and site](reactor-site.md) | `reactor-site` | Combines the building, vessel, fixed services, covers and air ducts using [Python site services](../scripts/site_services.py), the coolant P&ID, `reactor-building`, `site-buildings`, `vessel-well`, `vessel-cooling`, `reactor-core`, `sector-caps`, `absorber-system`, `fuel-maintenance` and `insulated-covers`. |
| Steam generator modules | `five`, `upper`, `lower`, `module`, `bank` | Independent D-096 module and ten-module bank. The earlier `ten` is retained for comparison. |
| Independent gallery | `gallery-d096` | Six preferred banks, gallery equipment and building. No site input. |
| Coolant preparation and storage | `coolant-storage` | Builds TK-401, local services, silo and preparation room from the [storage record](../../fastSalt/design/engineering/coolant-storage.toml) and [inventory results](../../fastSalt/calculations/reactor/coolant-inventory-results.json). Reconcile the tank and charge inputs before rebuilding. |
| Independent turbine plant | `turbine-d096` | Hall, equipment, piping and two runs to the gallery cross headers. No Blender inputs. |
| Gallery installation | `install-gallery` | Joins the gallery, storage, turbine, circulation and reactor site models. |
| Earlier studies | `gallery`, `routes`, `air`, `fans`, `branches`, `counterflow`, `casing`, `inlet`, `exhaust`, `base`, `seats`, `panels`, `ten`, `tees`, `upper-tees`, `banks`, `plenum`, `bracing`, `cross-bracing`, `frame` | Retained for historical comparisons outside the current plant build. |
| Coolant circulation | `pump`, `circulation` | Three loops and pump frames. Only the pump stage supplies Blender geometry. |
| [Gas Services](gas-services.md) | `gas-services` | One stage from Python and the sibling coolant P&ID. Includes the bulk source, room header, coolant return and pump headers. |
| [Pump installation](gallery-pumps.md) | `pumps` | Joins `install-gallery` and `gas-services` with six pump branches and three regulators. |
| Plant assembly | `insulation`, `plant` | Combines the installed equipment, revised covers and preferred modules. |

## Standalone Gas Services

Run `python3 scripts/rebuild_plant.py gas-services --run` with empty outputs. The [standalone model](gas-services.md) matched all 69 shared objects in both D-096 installation scenes. The complete clean build matched both plant geometry records. After a gas-only change, `python3 scripts/rebuild_plant.py plant --from gas-services --run` runs four stages through the final plant.

## Standalone coolant circulation

Run `python3 scripts/rebuild_plant.py circulation --run` to build the pump and [three loops](coolant-circulation.md) with empty outputs. The shared coolant model supplies tags, main dimensions and elevations. The gallery and circulation builds share the collector and branch geometry. A local main routing change rebuilds five stages with `python3 scripts/rebuild_plant.py plant --from circulation --run`. Starting at `pump` also rebuilds the pump itself.

## Standalone turbine plant

Build the [six-view turbine model](turbine-equipment.md#standalone-d-096-turbine-plant) with `python3 scripts/rebuild_plant.py turbine-d096 --run`. Its only external source is `../fastSalt/calculations/power-cycle/motor-equipment-sizing.json`. Local inputs include [layout](../models/turbine-layout.json), [pipe routes](../models/turbine_piping.py), [building dimensions](../models/wistr_site.py) and the [shared header coordinates and checks](../scripts/turbine_interface.py). The earlier `turbine` target still produces the original site for upstream studies.

For an edit confined to the turbine model, `python3 scripts/rebuild_plant.py plant --from turbine-d096 --run` rebuilds five stages. It reuses the current gallery and site inputs. If the shared header coordinates change, also rebuild `gallery-d096` before installing. Rebuild the entire plant for changes to the common site layout.

## Coolant storage and the tank-bay stage

Build [the current tank, preparation room and silo](coolant-storage-fit.md) in one stage with `python3 scripts/rebuild_plant.py coolant-storage --run`. This works with empty outputs and the sibling fastSalt tank specification and inventory results. To update a previously built plant after a local storage edit, use `python3 scripts/rebuild_plant.py plant --from coolant-storage --run`. The five affected stages include storage, gallery installation, pumps, insulation and the final plant. Rebuild other upstream stages first if their inputs changed.

The historical `tank-bay` target builds the first enclosure for coolant salt storage tank TK-401 beside coolant preparation. It also checks the maintenance laydown area. Later stages reshape the enclosure and `install-gallery` imports the current TK-401. The absorber reservoirs are inside the reactor hot plenum. The absorber tanks are in the core.

The turbine site opens in a presentation cutaway. The tank-bay builder switches this off in its working copy before evaluating the site, so clearance checks and laydown copies use whole parts. Its site builder creates cylindrical meshes directly, avoiding a scene update for each ladder rung, rail post and fitting. The fully generated tank bay must produce both the Blender file and `tank-bay-report.json`. The runner prints elapsed time for each completed stage.

To repeat just this check after generating the turbine site, run `python3 scripts/rebuild_plant.py tank-bay --from tank-bay --run`. Run the primitive comparison with `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/test_site_builder.py` from the model repository with fastSalt alongside.

## Standalone five-section module

Run from `fastSaltModels` with Python 3.11+ and Blender 5.2. This build works with an empty `outputs/` and no sibling repository.

```sh
python3 scripts/rebuild_plant.py module --run
```

Open [the D-096 working model](../outputs/sg-secondary-access/WISTR-secondary-access.blend). The first four builders generate the tube layout, bends, top headers and repeating bundle. The next four build the five-section base, upper covers, lower covers and inspection ports. Use `module --from five --run` to reuse a current bundle. The `five` target alone stops before the preferred covers and ports.

[Dimensions](../scripts/sg_dimensions.py), [tube and support geometry](../scripts/sg_components.py) and [header geometry](../scripts/sg_headers.py) are shared Python inputs. The module cuts the original crown stock locally and generates short header samples at one station. The gallery owns the installed support frame and the [tool approach check](sg-gallery-d096.md#scope-of-checks). Working files remain local in `outputs/`.

## Standalone ten-module generator

Run `python3 scripts/rebuild_plant.py bank --run` for the preferred [complete bank](sg-bank-d096.md). Its ninth stage reads only the preferred module and local Python helpers. The bank produces a full-detail installation input and a Compact viewing file. The current gallery reads the full bank.

## Standalone six-generator gallery

From a fresh copy of fastSaltModels with Python 3.11+ and Blender, run

```sh
python3 scripts/rebuild_plant.py gallery-d096 --check
python3 scripts/rebuild_plant.py gallery-d096 --run
```

Open [WISTR-standalone-gallery.blend](../outputs/sg-gallery-standalone/WISTR-standalone-gallery.blend). Scene 10 opens the building to show the generators. Scene 11 includes the shell, crane and stack. Scenes 16–18 isolate the six bare generators, service piping and air path. Scenes 01–09 and 12–15 show framing, access and bracing. Run the [gallery builder](../scripts/build_sg_gallery_standalone.py) directly in Blender without `--build-only` for stills.

The tenth stage reads the full `bank` and two gas receiver collections from `bundles`. No sibling repository, site scene or checkpoint is required. After a gallery-only edit, `python3 scripts/rebuild_plant.py gallery-d096 --from gallery-d096 --run` reuses these two local inputs. The [frame and panels](../scripts/sg_gallery_frame.py), [air systems and shell](../scripts/sg_gallery_air.py), [pipe connections](../scripts/sg_gallery_services.py) and [cutaways](../scripts/sg_gallery_views.py) are local Python geometry. The six instances share one ten-module source.

The [installation step](../scripts/install_sg_gallery.py) keeps the site runs to the reactor and turbine and joins them at the gallery collectors and cross headers. It uses the full gallery, including its fitted end insulation. The later insulation step verifies the end panels against the shared basis before completing the plant. Both gallery and plant run [the same checks](../scripts/sg_gallery_checks.py) for plug travel, tool approach and installed interfaces. The [straight tool access issue](sg-gallery-d096.md#scope-of-checks) remains open.

An optional comparison uses an existing D-096 installation as evidence after the build. From the repository root run

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_sg_gallery.py -- baselines/sg-gallery-d096-2026-12-31/WISTR-gallery-D096.blend
```

The [comparison](../scripts/check_sg_gallery.py) checks bank meshes and placements, gas jumpers, collection membership in views 10 and 11, counts, active mesh colors and vertex coordinates of gallery equipment. It omits site equipment and external pipe runs. Read the [comparison report](../outputs/sg-gallery-standalone/WISTR-standalone-gallery-full.comparison.json), [interfaces](../outputs/sg-gallery-standalone/checks.json) and [tool approaches](../outputs/sg-gallery-standalone/frame-checks.json) together. These are geometry checks only.

## Planning and running

For the full plant, place `fastSalt` and `fastSaltModels` side by side. Run from `fastSaltModels`. The [runner](../scripts/rebuild_plant.py) finds Blender on PATH or in the standard macOS application folder. Use `--blender /path/to/blender` to override it.

```sh
python3 scripts/rebuild_plant.py --list
python3 scripts/rebuild_plant.py --check
python3 scripts/rebuild_plant.py bundles
python3 scripts/rebuild_plant.py --from pump
```

The default action prints the plan. The check compiles builder scripts, checks the declared inputs and verifies worksheet hashes from the shared coolant model. It does not execute Blender. The full plan uses no pre-existing scene. Some legacy builders still render previews and can take considerable time.

Use a fresh working copy for a clean test. Running a plan writes to the usual ignored output directories, replacing the corresponding generated files. Never clear a working directory to test this.

```sh
python3 scripts/rebuild_plant.py pump --run
python3 scripts/rebuild_plant.py bundles --run
python3 scripts/rebuild_plant.py gas-services --run
python3 scripts/rebuild_plant.py plant --run
```

The last command runs 29 current stages, including the first three targets. Each builder runs in a new Blender process. It stops at a failed stage or a missing or unchanged expected product. The runner requests full geometry at intermediate stages. The final [Compact](blender-detail.md) file is `outputs/sg-gallery-d096/WISTR-gallery-D096.blend`. Append `--detail full` for a separate full-resolution final file.

When only one subsystem changes, `--from` selects that stage and its downstream steps. First read the list of reused inputs. The runner checks their presence. It does not establish their freshness. Use a complete build when multiple inputs change.

```sh
python3 scripts/rebuild_plant.py plant --from site-buildings --check
python3 scripts/rebuild_plant.py plant --from reactor-building --check
python3 scripts/rebuild_plant.py plant --from vessel-well --check
python3 scripts/rebuild_plant.py plant --from vessel-cooling --check
python3 scripts/rebuild_plant.py plant --from upper --check
python3 scripts/rebuild_plant.py plant --from upper --run
```

This example rebuilds both sets of covers, the D-096 module, its bank and the installed plant. It reuses the five-section base, bundles, site, pump, gas services and insulated vessel covers. Rebuild those inputs first if they have changed.

## Verification and remaining work

On 1 January 2027 Blender 5.2.2 built all ten gallery stages with empty outputs and no sibling hub. The six banks matched D-096 at 33,170 mesh placements each. The largest coordinate difference across the 39 gallery collections was 0.00763 mm. All 54 checked connection faces agreed within 0.003 mm. The eight straight tool approach conflicts per bank remain unchanged.

### Reactor building and site verification

The [empty building](reactor-building.md#verification) and [site buildings](site-buildings.md#verification) now build separately. The 529 structural objects and 28 service objects matched the original 557 objects in both detail levels. The site imports the Full models and retains the same six collections.

The [vessel and well](vessel-well.md#verification) built without earlier models or the sibling repository. All 61 structural parts matched D-096. The [vessel cooling](vessel-cooling.md#verification) stage added 49 matching parts. The site contained all 3,370 objects and reproduced both installed plant geometry records.

The [insulated covers](insulation-fit.md#standalone-covers) built independently with empty outputs. The [site](reactor-site.md) now builds in ten stages with nine component models and 19 shared parts generated directly in Python. The earlier `fins`, `covers` and `clearances` stages remain available through the historical gallery build.

The [absorber system](absorber-system.md#verification) built independently with only Python and the absorber P&ID. The site imports the Full assembly. All 676 original absorber meshes matched D-096. The 174 additional internal meshes matched the reservoir maintenance model. Both detail levels reproduced the original clean-build fingerprints when those additions were isolated. The additional `absorber-interiors-compact` and `absorber-interiors-full` records check the complete installation with 9,412 objects and 7,643 meshes.

The [reactor core](reactor-core.md#verification) builds in one stage without a sibling repository. All 228 meshes matched the seated study. Its 36 support parts matched the installed D-096 geometry, and all 36 tube ends aligned with their plug welds in plan.

The [sector caps and plugs](sector-caps.md#verification) built from Python with an empty output directory and no sibling repository. All 366 meshes matched the installed D-096 reference. The site checks the lifting hooks against the independent insulation covers.

The [fuel maintenance system](fuel-maintenance.md#verification) built from an empty output directory with only Python source and the fuel P&ID. The seven installed collections matched all 1,093 D-096 meshes. The site imports these collections once and checks the vessel interfaces.

Before restoring the internal tanks, with four component inputs, the [standalone site](reactor-site.md#verification) matched all 3,196 objects in the six D-096 site collections. The five stages from `reactor-site` reproduced both clean-build geometry records. The pump, insulation, gallery and frame reports were unchanged. The current plant skips six historical gallery stages.

### Independent circulation verification

A source-only build reproduced all 99 circulation objects and 725 shared pump parts in the prior clean D-096 plant. All 42 interface checks passed. Rebuilding the affected installation stages reproduced both `clean-build-compact` and `clean-build-full` exactly. The pump, gallery and frame reports were byte-identical. The original straight inspection access issue remains. See [comparison commands and tolerances](coolant-circulation.md#verification).

### Independent turbine verification

The turbine built from empty outputs. All 863 objects matched D-096, including the 59 internal pipe curves and two gallery mains. The comparison checks the appearance of materials and reports automatic material name differences separately. See [turbine verification](turbine-equipment.md#standalone-d-096-turbine-plant) for how to repeat it.

After rebuilding the gallery from existing bundle and bank inputs, the five stages from `turbine-d096` reproduced both `clean-build-compact` and `clean-build-full` exactly. The pump, gallery and frame checks were byte-identical to the previous rebuild. The original 37 scenes, 9,238 objects and 7,469 meshes remain. This was an incremental installation check.

### Independent storage verification

The one-stage storage build started with empty outputs. The five affected stages used unchanged upstream inputs from the clean build below. At this stage of the reorganization the installation read the three site loops, pump locations and turbine runs directly from `counterflow`. Six intermediate generator studies remain available through the earlier `banks` build. They remain outside the current plant plan. Both final models matched the existing clean-build geometry fingerprints exactly. The pump and two gallery reports were unchanged. The legacy `tank-bay` stage still provides site and laydown work for upstream builders.

### Earlier 58-stage clean plant build

Blender 5.2.2 completed all 58 stages starting with empty outputs in an isolated checkout of fastSaltModels `b2bb421` with the fixes described here and fastSalt `d1444f2`. The run resumed at the affected stages as fixes were made. All intermediate files came from this build. Earlier installations were used only for comparison. A single uninterrupted repeat remains untested.

Compact and Full both reproduced the earlier independent gallery installation's 37 scenes, 9,238 objects, 7,469 meshes and 60 modules in each installed view. Both installation reports matched, including the existing eight straight tool approach conflicts per bank. The object and mesh hashes changed. A comparison by object name confirmed scene membership, parents, instances, materials and face connectivity. Thirty automatic cylinder mesh names changed and the two nitrogen tank heads used different mesh ordering. The largest measured world-space vertex difference was 0.00303 mm. The reference file retains the earlier records and adds `clean-build-compact` and `clean-build-full`.

The tank-bay investigation found 2,455 active study cutaways on the freshly generated site. On the same full site the direct mesh builder took about 140 seconds with the presentation cutaway active and 23 seconds with it off. The latter matched the historical tank-bay report except for the source path and file hash. The stage checked 101 route and obstacle pairs. Timings are local measurements.

The current reactor source already supplies the final absorber tank height. The historical review stage checks both supported inputs, crops only the old envelope and preserves the original local origin for the next builder. It checks that rebasing the current envelope leaves every vertex in place. The fuel builder accepts P&ID revisions C and D, which share the same tag and circuit definitions.

The circulation builder sums the pipe ring coordinates in double precision before tapering. Rounding previously produced a 0.0019 mm overlap at each discharge face. The three pipe ends now coincide with their nozzle planes and the original interference check passes. To verify the geometry-only pump stage without requiring separate preview images, run

```sh
blender -b --factory-startup --disable-autoexec outputs/gallery-pumps/WISTR-gallery-pumps.blend --python-exit-code 1 -P scripts/check_gallery_pumps.py -- --build-only
```

The model tests cover eight suites. The optional motion test ran separately with saved motion data. Run `test_plant_build.py` with system Python. The assembly and shared coolant tests also need the generated reactor manifest and the latter uses ReportLab. Run the adapter, detail, coolant scene and playback suites inside Blender. The coolant scene needs the reactor manifest and the optional playback case uses a [saved motion result](pms-adapter.md).

Use the [geometry check](../scripts/check_plant_geometry.py) after a rebuild.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_plant_geometry.py -- outputs/sg-gallery-d096/WISTR-gallery-D096.blend
python3 -m unittest discover -s tests -p test_plant_build.py
```

The [small reference file](../models/plant-d096-geometry.json) records the original D-096 Full geometry and the accepted Compact trial. It compares mesh coordinates and vertex indices, object names, transforms, parents, instances, material assignments, collection membership and counts. Changes in names, ordering within meshes or floating-point rounding can trigger review. It does not compare rendered pixels or qualify engineering performance. Use `--print-only` for a candidate record and review differences before updating any reference.

### Next steps

1. **Review the control room location.** The [site comparison](reactor-site.md#assembly-boundary) confirmed the earlier control annex is absent from D-096. Resolve this separately from the geometry reorganization.
2. **Review room feeds N-601 and N-602.** Compare the [room view](gas-services.md#where-to-look) with the P&ID before deciding whether to add these two branches to the installation.
3. **Keep presentation work optional.** Some intermediate builders still read earlier HTML pages or generate stills. Move that work after geometry and checks. Retire obsolete construction steps only after their replacements reproduce the required geometry.
