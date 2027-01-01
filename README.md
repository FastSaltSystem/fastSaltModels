# Fast Salt System models

[Six installed steam generators with D-096 manifolds](docs/sg-gallery-d096.md) · [D-093 insulation and lifting views](docs/insulation-fit.md)

Python and Blender models of the WISTR reactor, its maintenance equipment, and the surrounding power plant. This repository contains the editable geometry and selected visual checkpoints for the [Fast Salt System](https://github.com/FastSaltSystem/fastSalt).

**[Browse the model gallery](results/README.md)** · **[Open a saved Blender model](#open-a-model)** · **[Contribute](CONTRIBUTING.md)**

![Provisional plant layout with the reactor building, turbine hall and control annex](results/2026-10-15/control-annex/site.png)

*Control-annex site draft, 14 October 2026; published in the 15 October review snapshot. Roofs and walls are selectively hidden to show equipment. Building envelopes and equipment details are provisional.*

## Start here

| I want to… | Go to |
| --- | --- |
| See the plant, reactor, insulation and turbine equipment | [Model gallery with dated captions](results/README.md) |
| Understand the system and its P&IDs | [Project hub](https://github.com/FastSaltSystem/fastSalt) |
| Rotate and inspect a saved model | [Opening a Blender checkpoint](#open-a-model) |
| Modify a component or rebuild a scene | [Model source guides](#edit-and-build) |
| Suggest or contribute a change | [Contribution workflow](CONTRIBUTING.md) |

## Open a model

The gallery can be read without installing software. To rotate or inspect the geometry, install Blender and download a saved `.blend` file using **Download raw file** on its GitHub file page, then open it in Blender. These scenes were developed with Blender 5.2; other versions have not been verified here.

| Saved checkpoint | What it contains |
| --- | --- |
| [Six installed steam generators — 31 December](baselines/sg-gallery-d096-2026-12-31/README.md) | [D-096 gallery](docs/sg-gallery-d096.md) with all 60 modules, removable salt covers and inspection ports. Scene 11 includes the full plant. |
| [Preferred five-section steam generator — 31 December](baselines/sg-secondary-access-2026-12-31/README.md) | D-096 retains welded water and steam manifolds and adds [two inspection ports per manifold](docs/sg-secondary-access.md). Both sets of removable salt covers remain. |
| [Lower cover checkpoint — 31 December](baselines/sg-lower-covers-2026-12-31/README.md) | D-095 combines the [lower covers with integral elbows and removable bolts](docs/sg-lower-covers.md) with the D-094 upper covers. [Assembly movie](baselines/sg-lower-covers-2026-12-31/assembly.mp4). |
| [Upper cover checkpoint — 31 December](baselines/sg-tapped-2026-12-31/WISTR-tapped.blend) | D-094 introduced [removable upper covers and retained studs](docs/sg-removable.md). This earlier file retains the lower inspection tees. |
| [Complete site with turbine equipment — 12 October](baselines/turbine-equipment-2026-10-12/fast-salt-site.blend) | Reactor installation, turbine machinery and piping; approximately 65 MB. Predates the later tank bay and control annex. |
| [Reactor and insulation — 11 October](baselines/wistr-insulated-installation-2026-10-11/reactor/wistr-reactor-study.blend) | Isolated reactor with fitted insulation and side air connections. |
| [Maintenance installation — 12 October](baselines/wistr-maintenance-2026-10-12/wistr-installation.blend) | Maintenance and utility layout at that checkpoint. |
| [All preserved baselines](baselines/) | Earlier revisions, reports and hash manifests. |

Use the middle mouse button to orbit, the wheel to zoom, and Shift + middle mouse to pan. The Outliner controls which collections are visible. Cutaway views deliberately hide parts of the model.

The more recent control-annex **images** are published in the gallery. Its complete scene is generated locally at `outputs/site-control-annex/fast-salt-control-annex.blend`; it is not included in this review snapshot. The earlier downloadable model is labeled by its own date.

## Edit and build

Start with the [subsystem map and rebuild guide](docs/plant-rebuild.md). Run `python3 scripts/rebuild_plant.py --list` for the subsystem targets or `python3 scripts/rebuild_plant.py --check` to check the declared source inputs. The [checkpoint policy](CONTRIBUTING.md#blender-checkpoint-policy) reserves saved scenes for formal reviews, releases and explicit requests.

Build the [standalone five-section steam generator module](docs/sg-secondary-access.md#rebuild) with `python3 scripts/rebuild_plant.py module --run`. The eight stages use only this repository, Python and Blender. Open `outputs/sg-secondary-access/WISTR-secondary-access.blend`.

Build the [standalone D-096 ten-module steam generator](docs/sg-bank-d096.md) with `python3 scripts/rebuild_plant.py bank --run`. This adds one stage to the preferred module and produces a four-scene model without the gallery.

Build the [independent steam generator gallery](docs/plant-rebuild.md#standalone-six-generator-gallery) with `python3 scripts/rebuild_plant.py gallery-d096 --run`. It includes all six preferred generators, frames, air systems, enclosure and gallery piping. Open scene 10 for the interior or scene 16 for the exposed banks.

Build the [empty reactor building](docs/reactor-building.md) with `python3 scripts/rebuild_plant.py reactor-building --run`. It takes one stage and needs no other models. Open scene 03 for the shell and dome or scene 04 for the catwalk and stair.

Build the [site and service buildings](docs/site-buildings.md) with `python3 scripts/rebuild_plant.py site-buildings --run`. Open scene 02 for the two rooms and receiving apron or scene 03 for the curved edge shared with the reactor drum.

Build the [reactor vessel and well](docs/vessel-well.md) with `python3 scripts/rebuild_plant.py vessel-well --run`. This one-stage model omits attached equipment and services. Open scene 02 for the vessel alone or scene 06 for a cutaway.

Build [vessel cooling](docs/vessel-cooling.md) with `python3 scripts/rebuild_plant.py vessel-cooling --run`. Scene 02 shows the fins, scene 03 separates the baffles in section and scene 06 shows the cooling passages around the vessel.

Build the [independent reactor core](docs/reactor-core.md) with `python3 scripts/rebuild_plant.py reactor-core --run`. Scene 01 exposes the six sectors, scene 05 shows the coolant passages and scene 07 shows the tubing supports installed in D-096.

Build the [six sector caps and plugs](docs/sector-caps.md) with `python3 scripts/rebuild_plant.py sector-caps --run`. Scene 04 isolates the plug and fasteners. Scenes 05 and 06 show the fuel tank sector supports separately.

Build the [six insulation covers, lifting hardware and fixed exhaust jacket](docs/insulation-fit.md#standalone-covers) with `python3 scripts/rebuild_plant.py insulated-covers --run`. Open scene 02 to see one cover lifted or scene 05 to inspect the underside.

Build the [absorber system](docs/absorber-system.md) with `python3 scripts/rebuild_plant.py absorber-system --run`. Scene 02 shows the six internal tanks and twelve reservoirs. Scene 04 isolates one tank with its paired connections.

Build the [fuel maintenance system](docs/fuel-maintenance.md) with `python3 scripts/rebuild_plant.py fuel-maintenance --run`. Scene 02 shows the services and scene 04 cuts away a tank to show its compartments and tubing.

Build the [reactor building and site](docs/reactor-site.md) with `python3 scripts/rebuild_plant.py reactor-site --run`. Open scene 01 for the building interior or scene 04 for the vessel and catwalk.

Build the [three coolant loops and pump row](docs/coolant-circulation.md) with `python3 scripts/rebuild_plant.py circulation --run`. This builds the pump and the six-view circulation model from source without the reactor building or gallery.

Build [Gas Services](docs/gas-services.md) with `python3 scripts/rebuild_plant.py gas-services --run`. Scene 03 labels the shared nitrogen supply, separate return lines and six pump connections. Scene 04 shows two additional room feeds for review.

Build the [standalone turbine plant](docs/turbine-equipment.md#standalone-d-096-turbine-plant) with `python3 scripts/rebuild_plant.py turbine-d096 --run`. This one-stage build uses the sibling fastSalt equipment sizing data and needs no existing Blender files.

[Compact](docs/blender-detail.md) is the standard Blender viewing model. The gallery, installation and site builders simplify supported pipe meshes at export. Use `-- --detail full` to save full geometry with a separate filename.

Keep the two repositories beside each other when following workflows that consume shared inputs:

```sh
git clone https://github.com/FastSaltSystem/fastSalt.git
git clone https://github.com/FastSaltSystem/fastSaltModels.git
```

Run Blender scripts from the `fastSaltModels` root using Blender's Python. The static geometry does not require a PMS simulation. Some composed scenes read intermediate `.blend` files: follow the linked guide's prerequisite builds rather than assuming a fresh checkout contains `outputs/`.

| Work | Guide | Editable definition / builder |
| --- | --- | --- |
| WISTR reactor, sectors, handling and services | [Reactor study](docs/reactor-study.md) | [Parameters](models/wistr_reactor.py) / [builder](scripts/build_reactor.py) |
| Current five-level insulation cassette | [T-grid insulation](docs/tgrid-insulation-cover.md) | [Parameters](models/wistr_tgrid_cover.py) / [builder](scripts/build_tgrid_cover.py) |
| Reactor-building installation | [Installation](docs/installation.md) | [Parameters](models/wistr_installation.py) / [builder](scripts/build_wistr.py) |
| Site and turbine equipment | [Site study](docs/site-study.md), [turbine detail](docs/turbine-equipment.md) | [Site definition](models/wistr_site.py) / [builder](scripts/build_site.py) |
| Coolant P&ID tags and nitrogen routing | [Coolant coverage](docs/coolant-pid-3d.md) | [Parameters](models/wistr_coolant_pid_draft.py) / [builder](scripts/build_coolant_pid_draft.py) |
| Attached control annex | [Annex guide](docs/control-annex.md) | [Parameters](models/wistr_control_annex.py) / [builder](scripts/build_control_annex.py) |
| Python assemblies and TOML exchange | [Assembly models](docs/assembly-models.md) | [Coolant authoring](models/coolant_assembly.py) / [resolver](scripts/resolve_coolant.py) |
| PMS examples and motion | [PMS adapter](docs/pms-adapter.md) | [Python package](src/textual_graphics/) |

Other design variants remain in [docs](docs/) and the Git history. The former repository name was `TextualGraphics`; the Python package is still `textual_graphics`.

## Files and review status

- `models/`, `src/`, `scripts/`: editable geometry, builders and checks.
- `docs/`, `references/`: model explanations and preserved source drawings.
- `baselines/` holds preserved historical checkpoints.
- `results/`: selected dated previews with provenance, viewable on GitHub.
- `outputs/`: local generated scenes and renders, ignored by Git.

The models describe visual geometry. Geometry checks do not establish structural, thermal, neutronics or equipment performance. Captions retain the date and scope of each view; the gallery is not one synchronized engineering release. Code and document licensing choices remain pending in the project hub.
