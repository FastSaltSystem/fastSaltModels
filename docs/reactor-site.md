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

The [builder](../scripts/build_reactor_site.py) uses eight component stages. The [sector caps and plugs](sector-caps.md) supply six seated assemblies including the 24 lifting hooks. Each fuel tank sector owns a separate tubing support frame supplied in the same file. The [fuel maintenance system](fuel-maintenance.md) supplies six tanks, the pressure assemblies and their installed services. It imports the [absorber system](absorber-system.md) with its six internal tanks and twelve reservoirs. The [vessel and well](vessel-well.md) supply five collections of fixed structure. [Vessel cooling](vessel-cooling.md) supplies both fin banks, baffles, the divider and closure, rim collector, fittings and air ducts. Its ten cooling collections exclude the structure shown for context. The site adds the remaining equipment and services from `fins` and checks their footprints against the standalone inputs. The [standalone building](reactor-building.md) supplies the floor, shell, access, catwalk, stair, north service rooms, stacks and wall openings. The site discards earlier copies of the structure and access geometry from the fin study. The site builder imports the six [covers and fixed exhaust jacket](insulation-fit.md#standalone-covers) from `insulated-covers`, checks all 24 cap hook envelopes and records the lift data in the site report. The installed insulation check reads that report and tests the installed covers.

The air ducts use the opening positions defined by the building. The site also checks the three service crossings in the exhaust sleeve. [Installation](../scripts/install_sg_gallery.py) combines the Full site with the current storage, turbine, circulation and gallery models. The pump gas stage adds four service openings to the building and process room. The historical `banks` target still uses the earlier `counterflow` site.

**Control room to review.** The retained collection name “North services and control annex” comes from an earlier layout. D-096 omits the old control annex when installing the updated storage model. The standalone site preserves that omission. Check the intended control room location separately before changing the layout.

## Rebuild

Run from fastSaltModels with fastSalt alongside. These commands check the source inputs and build the site from scratch.

```sh
python3 scripts/rebuild_plant.py reactor-site --check
python3 scripts/rebuild_plant.py reactor-site --run
```

The complete site plan has 35 stages. The upstream equipment and service builders still use earlier installation, turbine and tank-bay stages. With current inputs, use the first command below for just the site or the second to include the four affected plant stages.

```sh
python3 scripts/rebuild_plant.py reactor-site --from reactor-site --run
python3 scripts/rebuild_plant.py plant --from reactor-site --run
```

The runner skips still images. To generate all five PNGs as well, run the builder directly with the eight component stages present.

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

The current site with the independent fuel maintenance assembly matched all 3,370 objects in the D-096 reference with the internal absorber tanks. The new collection order changes the order in which baffle openings are measured. The fit check matches each opening by tag and compares every coordinate at the original precision.

Earlier integration runs rebuilt the building and the vessel and well, reusing unchanged inputs from a clean build. All 3,196 site objects matched. Both installed models matched the existing clean-build records with 37 scenes, 9,238 objects and 7,469 meshes each. The pump, insulation, gallery and frame reports were byte-identical. The existing [inspection tool access conflicts](sg-gallery-d096.md#scope-of-checks) remain open. This comparison covers model geometry only.
