# D-096 reactor building and site

[Compact Blender model](../outputs/reactor-site/WISTR-reactor-site.blend) · [Full model](../outputs/reactor-site/WISTR-reactor-site-full.blend) · [Checks](../outputs/reactor-site/checks.json)

The `reactor-site` target assembles the building without a steam generator study or a saved plant. Open scene 01 for the interior. The five scenes share the same six collections. Only those collections pass to the plant.

| Scene | Contents |
| --- | --- |
| 01 · Reactor building | Open building, vessel, well, services, ducts and stair |
| 02 · Plan | Building footprint, access and air routes |
| 03 · Shell and dome | Exterior with the gallery opening |
| 04 · Vessel and catwalk | Close view of the six insulated covers and lifting hardware |
| 05 · North services | Shared process building and stacks |

## Assembly boundary

The [site builder](../scripts/build_reactor_site.py) combines nine Full models.

| Assembly | What it supplies |
| --- | --- |
| [Building](reactor-building.md) | Floor, shell, access, catwalk, stair and wall openings |
| [Site and service buildings](site-buildings.md) | Shared service rooms, roof, receiving apron and both stacks |
| [Vessel and well](vessel-well.md) | Five collections of fixed structure |
| [Vessel cooling](vessel-cooling.md) | Both fin banks, baffles, divider, closure, rim collector, fittings and air ducts |
| [Insulation](insulation-fit.md#standalone-covers) | Six removable covers and fixed exhaust jacket |
| [Absorber system](absorber-system.md) | Six internal tanks, twelve reservoirs and associated equipment |
| [Fuel maintenance](fuel-maintenance.md) | Six tanks, pressure assemblies and installed services |
| [Sector caps and plugs](sector-caps.md) | Six seated assemblies with 24 hooks |
| [Reactor core](reactor-core.md) | Six tubing support frames, one per fuel tank sector. The detailed sectors remain in the standalone model. |

The [site services builder](../scripts/site_services.py) creates the 19 parts shared across assemblies. The [catwalk channel](../scripts/fuel_gas.py) has a base, two sides and nine ribs. The coolant transfer line runs from the vessel bottom to the reactor side of P-401. The site reads L-401 dimensions and V-401 and TT-401 associations from `fastSalt/design/pids/coolant-system/coolant-gallery.toml`. It uses the [same route and symbols](../scripts/coolant_symbols.py) as the coolant layout to build two pipe shells and five valve and sensor parts.

The site checks all 24 cap hook envelopes and records the lift data for the installed insulation check.

The air ducts use the opening positions defined by the building. The site also checks the three service crossings in the exhaust sleeve. [Installation](../scripts/install_sg_gallery.py) combines the Full site with the current storage, turbine, circulation and gallery models. The pump gas stage adds four service openings to the building and process room. The historical `banks` target still uses the earlier `counterflow` site.

**Control room to review.** The retained collection name “North services and control annex” comes from an earlier layout. D-096 omits the old control annex when installing the updated storage model. The standalone site preserves that omission. Check the intended control room location separately before changing the layout.

## Rebuild

Run from fastSaltModels with fastSalt alongside. These commands check the source inputs and build the site from scratch.

```sh
python3 scripts/rebuild_plant.py reactor-site --check
python3 scripts/rebuild_plant.py reactor-site --run
```

A clean site build takes ten stages, including assembly. The build works with an empty `outputs/` directory. With current inputs, use the first command below for just the site or the second to include the four affected plant stages.

```sh
python3 scripts/rebuild_plant.py reactor-site --from reactor-site --run
python3 scripts/rebuild_plant.py plant --from reactor-site --run
```

The runner skips still images. To generate all five PNGs as well, run the builder directly with the nine component models present.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_reactor_site.py
```

## Verification

Compare the standalone Full file with a preserved Full D-096 clean build before regenerating the installed plant. Substitute the reference path on the last line.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/check_reactor_site.py -- \
  outputs/reactor-site/WISTR-reactor-site-full.blend \
  /path/to/reference/WISTR-gallery-D096-full.blend
```

The [comparison](../scripts/check_reactor_site.py) checks all six collections, object identities, parents, transforms, mesh geometry, curve profiles, material appearance, visibility and modifiers. It requires all four additional pump service cuts in the installed reference. Use the [whole plant check](plant-rebuild.md#verification-and-remaining-work) on both detail levels to verify the installed result.

For an older saved plant, `--report-mesh-names` lists any automatically assigned mesh names separately while retaining the object and geometry checks. In the earlier working file only two stack mesh names differed. The clean-build comparison passed with strict naming.

For the original D-096 reference without the in-vessel equipment, append `--maintenance-reference /path/to/reference/WISTR-reservoir-maintenance.blend`. This checks the 174 added objects against the detailed study. All 3,370 site objects matched the combined references, including the 3,196 original objects. Both plant detail levels retained the original geometry outside the restored equipment. The pump, insulation, gallery and frame reports were byte-identical.

The ten-stage site separates the 28 north service objects from the 529 reactor building objects. Both models build directly from local Python. All 3,370 site objects matched the Full D-096 installation. The checker confirmed the two additional openings in the drum and two in the service building after pump installation.

The earlier eight-stage build supplied the tubing supports from the caps model. The nine-stage build obtains them from the independent core. All 3,370 objects in the six collections matched the existing Full D-096 plant, including the internal absorber tanks. The comparison confirmed the four pump service openings added during installation.

The installation check reused the unchanged upstream models and rebuilt the five stages starting at `reactor-site`. Compact and Full matched the tracked D-096 records with 37 scenes, 9,412 objects and 7,643 meshes each. The site, pump, insulation, gallery and frame reports were byte-identical to the previous versions. The eight [inspection tool access conflicts](sg-gallery-d096.md#scope-of-checks) remain open.

Earlier checks covered the independent fuel maintenance assembly. The new collection order changes the order in which baffle openings are measured. The fit check matches each opening by tag and compares every coordinate at the original precision.

Earlier integration runs rebuilt the building and the vessel and well, reusing unchanged inputs from a clean build. All 3,196 site objects matched. Both installed models matched the existing clean-build records with 37 scenes, 9,238 objects and 7,469 meshes each. The pump, insulation, gallery and frame reports were byte-identical. The existing [inspection tool access conflicts](sg-gallery-d096.md#scope-of-checks) remain open. This comparison covers model geometry only.
