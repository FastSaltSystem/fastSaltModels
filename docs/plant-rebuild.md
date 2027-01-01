# Rebuilding the D-096 plant

The current plant is scene **11 | Full installation** in the [D-096 gallery](sg-gallery-d096.md). The `site` and `reactor` targets produce earlier construction stages. Use `plant` to see all later revisions together.

The [checkpoint policy](../CONTRIBUTING.md#blender-checkpoint-policy) keeps routine working scenes local. Python, engineering inputs and reference drawings belong in source control. Local Blender files carry geometry between processes. A clean build must be able to replace every one of them.

## What is already separate?

The [assembly model](assembly-models.md) defines a hierarchy, component identities, local coordinates and named ports. Existing Python packages already separate many reactor, installation and site functions. The newer studies often open a whole earlier scene to reuse a few collections. This makes the build order different from the physical hierarchy.

The [Python build map](../models/plant_build.py) groups the current construction stages by subsystem and records the script, required stages, options and outputs for each. These are build targets within one repository. A target can still require other groups.

| Group | Selected targets | Current dependency |
| --- | --- | --- |
| Reactor | `cover`, `cassette`, `reactor` | Builds from source and reference drawings. Later stages revise accessories. |
| Buildings and turbine plant | `installation`, `turbine`, `site` | Imports the reactor and builds the turbine hall, service rooms and initial coolant layout. |
| Absorbers and gas services | `absorbers`, `coolant-gas` | Edits the site scene using the absorber P&ID. |
| Fuel maintenance and catwalk | `fuel`, `catwalk`, `tanks` | Uses the prior site, storage study and service routes. |
| Vessel cooling and insulation | `baffle`, `fins`, `insulated-covers` | Uses the tank and well assembly. Two scripts named `render_…` also generate required geometry. |
| Steam generator tube bundles | `tube-layout`, `bundles` | Independent Python geometry in four stages. |
| Gallery and connections | `gallery`, `routes`, `counterflow`, `panels` | Combines reactor building, site and bundles. Includes the previous generator layout. |
| Steam generator modules | `five`, `upper`, `lower`, `module`, `bank` | Independent D-096 module and ten-module bank. The earlier `ten` supplies intermediate frame and panel geometry. |
| Installed banks and support frames | `coolant-storage`, `banks`, `frame` | Combines the bank, storage tank, structures and gallery. |
| Coolant pumps | `pump`, `pumps` | Standalone pump geometry is independent. Installation uses the frame and gas services. |
| Plant assembly | `insulation`, `plant` | Combines the installed equipment, revised covers and preferred modules. |

## Standalone five-section module

Run from `fastSaltModels` with Python 3.11+ and Blender 5.2. This build works with an empty `outputs/` and no sibling repository.

```sh
python3 scripts/rebuild_plant.py module --run
```

Open [the D-096 working model](../outputs/sg-secondary-access/WISTR-secondary-access.blend). The first four builders generate the tube layout, bends, top headers and repeating bundle. The next four build the five-section base, upper covers, lower covers and inspection ports. Use `module --from five --run` to reuse a current bundle. The `five` target alone stops before the preferred covers and ports.

[Dimensions](../scripts/sg_dimensions.py), [tube and support geometry](../scripts/sg_components.py) and [header geometry](../scripts/sg_headers.py) are shared Python inputs. The module cuts the original crown stock locally and generates short header samples at one station. The gallery owns the installed support frame and the [tool approach check](sg-gallery-d096.md#scope-of-checks). Working files remain local in `outputs/`.

## Standalone ten-module generator

Run `python3 scripts/rebuild_plant.py bank --run` for the preferred [complete bank](sg-bank-d096.md). Its ninth stage reads only the preferred module and local Python helpers. The bank produces a full-detail installation input and a Compact viewing file. The separate `banks` stage builds an earlier six-generator gallery used by the installation chain.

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
python3 scripts/rebuild_plant.py reactor --run
python3 scripts/rebuild_plant.py plant --run
```

The last command runs all 64 stages, including the first three targets. Each builder runs in a new Blender process. It stops at a failed stage or a missing or unchanged expected product. The runner requests full geometry at intermediate stages. The final [Compact](blender-detail.md) file is `outputs/sg-gallery-d096/WISTR-gallery-D096.blend`. Append `--detail full` for a separate full-resolution final file.

When only one subsystem changes, `--from` selects that stage and its downstream steps. First read the list of reused inputs. The runner checks their presence. It does not establish their freshness. Use a complete build when multiple inputs change.

```sh
python3 scripts/rebuild_plant.py plant --from upper --check
python3 scripts/rebuild_plant.py plant --from upper --run
```

This example rebuilds both sets of covers, the D-096 module, its bank and the installed plant. It reuses the local five-section base and insulated installation. Only the installation checks the repeated tool approach against the frame.

## Verification and remaining work

On 1 January 2027, Blender 5.2.2 rebuilt all eight stages of `module` with no sibling hub or prebuilt scenes. A clean nine-stage `bank` build also matched the saved generator in scenes 10 and 11. Combining that bank with a copy of the existing insulated installation reproduced both D-096 references. Compact and Full each matched 37 scenes, 7,524 meshes, 9,238 objects and 60 modules in each installation view. The [straight tool approach conflicts](sg-gallery-d096.md#scope-of-checks) remain open. The installation comparison reused an intermediate, so it checks a narrower scope than a clean plant build.

A separate clean run with fastSalt `8e8295b` completed `cover`, `cassette`, `reactor`, `installation` and `turbine`. The `tank-bay` stage opened the full-detail site. The run was stopped during mesh evaluation after about nine minutes in that stage. No tank-bay output was produced. End-to-end reproduction remains open. Start with `python3 scripts/rebuild_plant.py tank-bay --run` in an isolated checkout when investigating this step.

The `pump` target built from source. Separate runs of `collector`, `counterflow`, `base`, `seats` and `tees` used copied prerequisites and reproduced their earlier fit or check reports. These checks cover the edited builders individually.

The 46 model tests passed across seven suites. Run `test_plant_build.py` with system Python. The assembly and shared coolant tests also need the generated reactor manifest and the latter uses ReportLab. Run the adapter, detail, coolant scene and playback suites inside Blender. The coolant scene needs the reactor manifest and the optional playback case uses a [saved motion result](pms-adapter.md).

Use the [geometry check](../scripts/check_plant_geometry.py) after a rebuild.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_plant_geometry.py -- outputs/sg-gallery-d096/WISTR-gallery-D096.blend
python3 -m unittest discover -s tests -p test_plant_build.py
```

The [small reference file](../models/plant-d096-geometry.json) records the original D-096 Full geometry and the accepted Compact trial. It compares mesh coordinates and vertex indices, object names, transforms, parents, instances, material assignments, collection membership and counts. Changes in names, ordering within meshes or floating-point rounding can trigger review. It does not compare rendered pixels or qualify engineering performance. Use `--print-only` for a candidate record and review differences before updating any reference.

1. **Verify the middle stages.** Run the complete sequence in a fresh checkout with no prebuilt scenes. Compare the final files and geometry reports. The individual tests above do not establish end-to-end reproducibility.
2. **Separate gallery construction.** The independent bank now selects the D-096 parts. Remove the older `ten`, `tees` and `upper-tees` dependencies from the site chain when the intermediate frame, enclosure and cutaway views can use the bank directly.
3. **Separate the vessel, services and building.** Have the absorber, fuel maintenance, vessel cooling, structural and insulation builders consume named attachment points from the [existing assembly API](../src/textual_graphics/assembly_model.py). Move building-specific routes and cuts to installation. Preserve the existing calculation and P&ID identifiers.
4. **Keep presentation work optional.** Some intermediate builders still read earlier HTML pages or generate stills. Move that work after geometry and checks. Retire obsolete construction steps only after their replacements reproduce the required geometry.
