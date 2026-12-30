# Maintenance tank air tubes

For the current vessel and well, open [WISTR-support-clearances.blend](../outputs/support-clearances/WISTR-support-clearances.blend). See [support clearances](#support-clearances) for the braces and pump frames. See [removable covers](#removable-covers) for the lifted view. Scene 04 contains the installation. See [double fins](#double-fins) for the build steps and inspection views. The earlier tank and baffle layouts below remain available for comparison.

Open [WISTR-tank-air.blend](../outputs/tank-air/WISTR-tank-air.blend) for the tank cutaway. This draft builds on the [heated fuel pairs](fuel-pairs.md) and keeps the original model available for comparison. Scene 04 shows the components installed in the building.

| Scene | What to look for |
| --- | --- |
| 16 | [Tank 01 cutaway](../outputs/tank-air/cutaway.png) with blue air tubes and existing fuel lines |
| 17 | [Underside](../outputs/tank-air/underside.png) with one inlet for the common air chamber beneath the three compartments |
| 18 | [Butterfly valve](../outputs/tank-air/damper.png) with the disc partly open |
| 19 | [All six tanks](../outputs/tank-air/six-tanks.png) with the rest of the assembly hidden |

The visual draft uses four tubes per compartment, each 150 mm OD, and one 152 mm bore inlet per tank. These dimensions and the disc angle are illustrative. The tanks share the existing well air space. There are no separate supply or exhaust branches. The common air chamber lies below the tank floor, outside the fuel compartments.

The [fit report](../outputs/tank-air/fit.json) records mesh intersections against existing building meshes apart from each tank's perforated lid and floor. The builder checks those openings separately and bounds the bare disc sweep against the chamber opening, tank bottom and baffle floor. The sweep leaves about 10 mm above the baffle floor in this geometry. Actuation, installation tolerances, thermal movement, net fuel capacity and cooling performance remain unassessed.

## Rebuild

Generate the [curved storage study](vessel-storage.md) and [fuel pairs model](fuel-pairs.md) first. From the models repository root run

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python scripts/build_tank_air.py
```

Append `-- --build-only` to skip renders or `-- --views cutaway damper` for selected views.

## Reduced-height alternative

Append `-- --compact` instead to generate [the shorter tanks](../outputs/compact-tanks/WISTR-compact-tanks.blend), [cutaway](../outputs/compact-tanks/cutaway.png), [six-tank view](../outputs/compact-tanks/six-tanks.png) and [geometry report](../outputs/compact-tanks/fit.json). The previous model remains separate. Scene 04 shows the installation. Scenes 16–19 show just the tank study.

[The sizing helper](../scripts/compact_tanks.py) uses the U-M report *Core Design Evolution of Wielenga Innovation Salt Tank Reactor*, November 15, 2025, Table 47, printed page 121. It divides the six whole-core inventories by six and combines adjacent regions per the [fuel maintenance P&ID](fuel-maintenance-pid.md). The draft reserves 25% above the reported inventory as a layout assumption, equivalent to 20% of the volume remaining after the cooling tubes. It preserves the curved footprint and bottom elevation, lowers the upper brackets and lids, and extends the service drops.

| Pair | Inventory per sector (L) | After deducting cooling tubes (L) |
| --- | ---: | ---: |
| R1/R2 | 604 | 755 |
| R3/R4 | 1,073 | 1,341 |
| R5/R6 | 1,411 | 1,763 |

Using unrounded values, the shell height is 0.891 m. The internal height is 0.799 m. The 12 air tubes displace 169.49 L using their outside diameter over the internal height. This displacement is additional to the 3,859 L shown across the three bays. Geometry uses ideal circular arcs and deducts the shell, floor, lid and partitions. The estimates omit small internal lines and fittings. They do not establish operating freeboard, transfer inventory, thermal expansion, cooling duty or criticality safety. Shorter tubes have less heat transfer surface. The well and baffle dimensions remain unchanged.

## 1.30 m height with narrower shells

Use `-- --narrow` with the same builder for [the 1.30 m model](../outputs/narrow-tanks/WISTR-narrow-tanks.blend). The earlier versions remain separate. Start with [scene 16, the cutaway](../outputs/narrow-tanks/cutaway.png), [scene 20, the vessel](../outputs/narrow-tanks/vessel.png), or [scene 21, a lined separator](../outputs/narrow-tanks/divider.png). Scene 04 retains the building with the well and baffle unchanged.

The bottom elevation, 3.41 m inner radius and 44° span remain fixed. The body is 1.2084 m wide radially. This excludes the external bands and badge. The upper mounts and lid connections move with the revised shell. The lower portions of the supply and service lines shift inward. The inlet valve and common air chamber remain below each tank.

Red represents boron carbide on both faces of each of the two internal dividers, four plates per tank. The 10 mm thickness and edge insets illustrate the plates. They have no assigned neutron absorption performance. Openings illustrate the existing tube crossings, with no seal or mounting detail.

The [volume report](../outputs/narrow-tanks/fit.json) retains the earlier 25% allowance on each pair. The calculation deducts about 256 L per tank for the twelve air tubes and 53 L for the full plate envelopes. It neglects small line and fitting displacements and the small holes in the plates. These are geometric volumes. Criticality, cooling and fuel retention during a loss of power remain open.

## Tall alternative with radial side connections

Append `-- --tall` to the builder command to generate [the tall draft](../outputs/tall-tanks/WISTR-tall-tanks.blend) from the original fuel pairs model. Scene 22 opens on the [three radial pairs](../outputs/tall-tanks/radial.png). Other views show [the rise to the plug](../outputs/tall-tanks/risers.png) in scene 23, [the assembled vessel](../outputs/tall-tanks/vessel.png) in scene 20, [the nominal levels](../outputs/tall-tanks/levels.png) in scene 24 and [one open tank](../outputs/tall-tanks/cutaway.png) in scene 16.

The comparison holds the tank bottoms at −8.40 m, with the lids at −4.35 m. That leaves 0.66 m below the underside of the hot plenum step for illustrative connections. Each body is 4.05 m high and 0.498 m wide radially. The [geometry report](../outputs/tall-tanks/fit.json) uses the same net volume basis as the 1.30 m draft. Twelve through tubes and four illustrative boron carbide plates remain in each tank.

The pickups stay near the floor of their own compartments. Each fuel and gas pair crosses its own upper sidewall and runs externally to the existing bundle. The steel dividers and their plates are uninterrupted. The six tubes remain separate. The drawing shows bare external branches up to the existing vertical jacket. The upper branch routing and swept bends are schematic. Clearances for insulation, heat tracing, welds, supports and maintenance have not been established.

The [comparison](../outputs/tall-tanks/comparison.json) measures fuel line centerlines from the curved outer shell to the sector plug, excluding the internal pickups. The mean changes from 7.93 m in the 1.30 m model to 7.00 m. The longest runs reach 8.20 m. These lengths alone do not quantify freezing risk.

The [compartment calculation](https://github.com/FastSaltSystem/fastSalt/blob/main/calculations/geometry-reconciliation.md#fuel-maintenance) reproduces 3.859 m³ per tank after deducting the air tubes and divider plates, against 3.087 m³ assigned.

**The earlier liquid-level criterion is unmet.** With the assumed 25% extra space, the stored fuel surface is approximately 2.08 m above the active core base. This alternative is for layout comparison only. It does not establish passive retention, heat removal or criticality performance.

### R1/R2 outlet revision

The [side elevation](../outputs/tall-tanks/r1-profile.png) in scene 25 shows the R1/R2 fuel connection without the other lines. The outlet center moved from 205 to 316 mm below the tank lid, and the upper external band moved down to clear it. The generator checks that the fuel centerline does not descend on the way from the pickup to the bundle on any of the six tanks. The separate gas tube is unchanged. These checks apply to the nominal drawing. They do not demonstrate complete drainage in service.

### Tall tanks inside the existing well

Run `blender --background --factory-startup --python-exit-code 1 --python scripts/render_tall_well.py` after building the tall tanks. The [Blender review](../outputs/tall-well/WISTR-tall-well.blend) adds two views of scene 04 in a separate file.

- [26 Cutaway](../outputs/tall-well/cutaway.png) opens the front of the well, the steel baffle and tank 01. The upper deck, forward coolant pipes and riser jackets are hidden.
- [27 Plan](../outputs/tall-well/plan.png) cuts the assembly at elevation −4.06 m. The 5.40 m nominal baffle radius leaves 1.49 m from the outer tank shell and about 0.69 m from the outermost riser jacket. The 12 mm steel sheet and 220 mm outer air gap place the concrete inner face at radius 5.632 m.

The gaps compare radii of the named surfaces only. The views omit external services and do not establish unobstructed access or airflow.

### Contoured baffle option

Run `blender --background --factory-startup --python-exit-code 1 --python scripts/render_tall_well.py -- --contour` to create the [contoured alternative](../outputs/contoured-baffle/WISTR-contoured-baffle.blend) from the tall-tank assembly. The original well study remains available separately.

- [28 Plan](../outputs/contoured-baffle/plan.png) shows the section at −6.05 m. The inside radius follows the tank shells at 4.158 m and turns inward to 3.520 m in the three wide gaps. Both arcs give 250 mm of radial separation from the respective reference surfaces. The narrow gaps between adjacent tanks are bridged.
- [29 Lower wall](../outputs/contoured-baffle/lower.png) shows the three recesses and the matching floor edge.
- [30 Full height](../outputs/contoured-baffle/cutaway.png) shows the provisional transition between −5.42 and −4.54 m to the original 5.40 m upper radius. The existing pipe routes and concrete well stay in place. The sheet ends at the underside of the lid.

The [mesh check](../outputs/contoured-baffle/review.json) screens the vertical sheet against scene 04 meshes, excluding the floor joint and flush lid contact. The dimensions describe the shell and vessel arcs only. Protrusions and transitions have different clearances. Airflow and fabrication are outside this visual study.

### Baffle around the hot plenum

Run `blender --background --factory-startup --python-exit-code 1 --python scripts/render_tall_well.py -- --plenum` for the [close-fitting upper baffle](../outputs/plenum-baffle/WISTR-plenum-baffle.blend). The earlier flared alternative remains available with `--contour`.

- [31 Exterior](../outputs/plenum-baffle/outside.png) shows the six insulated risers outside the steel. The contour changes from the lower profile to a circle between the tank lids and the vessel shoulder. The well, vessel and tube routes are unchanged.
- [32 Hot plenum](../outputs/plenum-baffle/plenum.png) shows the 250 mm nominal radial gap between the cylindrical plenum wall and the 8.303 m inside diameter baffle. The flange, transitions and openings interrupt that nominal spacing.
- [33 Service crossings](../outputs/plenum-baffle/detail.png) shows the tank 01 tubes crossing the steel. Some tubes run nearly tangent to the sheet and require slots. The extended hot-air sleeve has openings for three tank 02 gas tubes.

The [geometry check](../outputs/plenum-baffle/review.json) records 36 transfer and gas branches plus 30 other service runs through the sheet. Overlapping cutouts can share an opening. The drawing allowances are provisional. The model omits penetration seals and does not evaluate bypass airflow or wall cooling.

### Air path beneath the vessel

Run `blender --background --factory-startup --python-exit-code 1 --python scripts/render_vessel_air_path.py` after the plenum study to generate the [air path review](../outputs/vessel-air-path/WISTR-vessel-air-path.blend). The existing vessel, well, tank and baffle geometry in scene 04 is unchanged.

- [34 Unfolded section](../outputs/vessel-air-path/path.png) places the inlet and outlet cuts in one plane. They are 120° apart in the model. Tank inlets are projected into the cuts and thin edges are highlighted. Supports, valves, service tubes and internal reactor components are omitted from this diagram.
- [35 Exposed baffle floor](../outputs/vessel-air-path/floor.png) shows the original steel sheet, with a central opening 1.30 m in diameter and cutouts for the supports and drain. The vessel and tanks are hidden.
- [36 Bottom turn](../outputs/vessel-air-path/turn.png) shows the nominal 220 mm passage above the concrete floor and the 168 mm passage below the vessel bottom, separated by 12 mm of steel.

The intended path runs down outside the baffle, inward under its floor, up through the central opening and outward under the vessel. The return splits between the vessel and tanks, through the tank air tubes and between the tanks and the baffle. Air rises around the hot plenum to the upper outlet.

The [geometry samples](../outputs/vessel-air-path/geometry.json) include the opening, floor elevations, air port centerlines and 72 air-tube axes at the tank floor and lid. Arrows indicate direction only. They do not quantify flow division, leakage around penetrations or heat removal.

### External collector under the catwalk

After the vessel air path review, run `blender --background --factory-startup --python-exit-code 1 --python scripts/build_well_collector.py` to generate the separate [collector draft](../outputs/well-collector/WISTR-well-collector.blend). Scene 04 contains the installation. The new views isolate the proposed collector. Earlier review scenes, including the unfolded airflow diagram, describe the previous arrangement.

- [37 Installed](../outputs/well-collector/installed.png) shows the orange collector between the well and the catwalk columns. The model retains the catwalk and braces.
- [38 Exposed](../outputs/well-collector/exposed.png) hides the deck to show the rises over the three insulated hot coolant lines and the connection to both sides of the existing exhaust box.
- [39 Plan](../outputs/well-collector/plan.png) reveals six provisional sleeves through the baffle and well at 9°, 98°, 168°, 219°, 282° and 340°. Their positions follow available space. The original direct outlet at 135° remains.
- [40 Inlet crossing](../outputs/well-collector/inlet.png) shows the collector passing above the fresh-air box and between adjacent braces.

The assumed main outside envelope is 740 mm wide by 875 mm high. The collector narrows during the transitions and has a 720 mm by 345 mm outside envelope at the center of the fresh-air crossing. The geometry keeps the existing 250 mm nominal vessel gap. [Fit checks](../outputs/well-collector/fit.json) cover surface intersections with surrounding scene 04 meshes, manifold edges and centerline openings. Supports for the new collector, penetration seals, fabrication clearances, thermal movement, flow distribution and pressure loss remain open.

### Collector on the spider rim

Run `blender --background --factory-startup --python-exit-code 1 --python scripts/build_rim_collector.py -- --stepped` after the vessel air path review. The [rim draft](../outputs/rim-collector/WISTR-rim-collector.blend) starts from the same base as the external collector study. Choose scene 04 for the building or 37–40 to inspect this alternative. Earlier review views contain copies of the previous geometry.

- [37 Overview](../outputs/rim-collector/rim.png) shows the orange ring with the deck and insulation removed for visibility.
- [38 Outlet section](../outputs/rim-collector/section.png) shows the connection down into the existing exhaust sleeve. Its original side opening remains.
- [39 Service lines](../outputs/rim-collector/detail.png) shows the widened section near the tubing.
- [40 Intake section](../outputs/rim-collector/intake.png) shows the nominal 130 mm inlet around the spider. The lid now starts at the baffle. The tan block represents the earlier insulation envelope only.

The draft assumes a shallow 100 mm step on the spider and a taller outer shoulder. The [geometry check](../outputs/rim-collector/fit.json) tests mesh surface intersections, samples the annular inlet at one-degree intervals and tests the outlet centerline. It does not establish installation tolerances, cover lift clearances, seals, structural support, thermal movement or airflow performance.

### Flat collector roof with recessed insulation

Run `blender --background --factory-startup --python-exit-code 1 --python scripts/build_rim_collector.py` after the vessel air path review. The [covered rim model](../outputs/covered-rim/WISTR-covered-rim.blend) opens in scene 42. It reuses the lifting hardware when `outputs/installation-under-cover-bundles/wistr-installation.blend` is available.

- [37 Exposed ring](../outputs/covered-rim/rim.png), [38 Exhaust connection](../outputs/covered-rim/section.png) and [39 Service lines](../outputs/covered-rim/detail.png) show the unchanged exhaust route and the flat roof.
- [40 Intake section](../outputs/covered-rim/intake.png) shows the roof raised 90 mm on the inside. The stepped floor still lands on the spider and the annular lid. The insulation underside rises 90 mm to leave 20 mm above the roof away from the service channels.
- [41 All covers](../outputs/covered-rim/covered.png) shows the six extended sectors, including the local extension over the outlet. [42 One cover removed](../outputs/covered-rim/open.png) exposes the connection under the second sector.

The covers are simplified envelopes with recesses for the ring, service bundles and hooks. Internal grids and structural details have not been revised. The [mesh check](../outputs/covered-rim/fit.json) compares the covers and collector with the building meshes, checks the covers against the ring and samples the intake and outlet. It does not check lift motion, thermal clearances or flow performance.

### Smaller concrete well with the covered collector

After generating the covered rim and fuel-pair routes, run `blender --background --factory-startup --python-exit-code 1 --python scripts/build_compact_well.py`. The [smaller well](../outputs/compact-well/WISTR-compact-well.blend) uses a provisional 5.10 m inside radius to accommodate the pipe junctions and the cover over the exhaust. Moving the wall inward 532 mm gives an inside diameter of 10.20 m and an outside diameter of 11.00 m. The concrete thickness remains 400 mm. The floor, annular lid and fresh-air sleeve follow the new wall. The baffle and pipe routes stay in place.

- [43 Plan](../outputs/compact-well/plan.png) shows the old outer perimeter dashed over a horizontal cut through the tanks.
- [44 Cutaway](../outputs/compact-well/cutaway.png) shows the tanks, baffle and wall. The front piping is omitted for visibility.
- [38 Outlet](../outputs/compact-well/section.png) and [41 Insulation](../outputs/compact-well/covered.png) show the upper assembly. Use scene 04 for the full building. Previous standalone studies and sections before scene 37 retain earlier geometry.

The [fit report](../outputs/compact-well/fit.json) checks 15 opening centerlines, mesh contacts and the requested 250 mm minimum wall-to-baffle spacing. The inscribed wall radius minus the largest baffle radius gives a conservative 929 mm lower bound. This is radial separation between surfaces. Pipes and ducts occupy part of that space. These checks do not measure usable flow area, thermal movement or structural adequacy.

### Second baffle and low fresh-air inlet

After generating the compact well and fuel-pair routes, run `blender --background --factory-startup --python-exit-code 1 --python scripts/build_second_baffle.py`. This builds a [separate Blender study](../outputs/second-baffle/WISTR-second-baffle.blend). Scene 04 contains the building with the revised inlet. The earlier model remains available for comparison.

- [45 Cutaway](../outputs/second-baffle/cutaway.png) exposes the blue outer sheet, the contoured inner sheet and the tanks. The forward pipes and insulation covers are hidden.
- [46 Exterior](../outputs/second-baffle/outside.png) shows a short excerpt of the straight supply duct. Its centerline is at the existing header branch elevation, 1.20 m above the well floor. The wall no longer has the previous upper opening.
- [47 Plan](../outputs/second-baffle/plan.png) identifies the three passages through a horizontal cut.
- [48 Air path](../outputs/second-baffle/path.png) combines the inlet and exhaust cuts, 120° apart. Air is intended to rise beside the concrete, pass over the outer sheet, descend between the sheets and then follow the earlier route under and around the vessel.
- [49 Inlet section](../outputs/second-baffle/inlet.png) shows the sheet standing on the floor and ending below the lid.

The blue sheet uses a provisional 12 mm thickness, a 358 mm nominal gap to the concrete and 402 mm to the underside of the lid. The existing service routes are retained. The header opening is trimmed through the curved header face. The [fit report](../outputs/second-baffle/fit.json) records wall centerline tests, service openings and surface contacts. The model omits baffle supports and penetration seals. It does not establish bypass leakage, flow distribution, pressure loss or heat removal.

### Taller floor passages and 2 m center opening

Run the same second-baffle builder with `-- --wide` to make [the revised model](../outputs/wide-turn/WISTR-wide-turn.blend). Omitting the flag keeps the previous geometry and output folder. The model opens on [scene 50, bottom turn](../outputs/wide-turn/turn.png). [Scene 51](../outputs/wide-turn/opening.png) exposes the support webs and pedestals with the vessel hidden. [Scene 48](../outputs/wide-turn/path.png) traces the intended path in section. Scene 04 shows the installation.

| Dimension | Previous | Revised |
| --- | ---: | ---: |
| Gap under the horizontal baffle | 220 mm | 330 mm |
| Gap above the horizontal baffle | 168 mm | 252 mm |
| Nominal center opening diameter | 1.30 m | 2.00 m |
| Well floor to vessel bottom | 400 mm | 594 mm |

The vessel, tanks, inlet duct and drain stay in place. The 12 mm divider moves down 84 mm. A small raised section at the drain retains its original height to clear the insulated bend. The 300 mm concrete well floor moves down 194 mm into a local recess in the lower slab. The well wall, both upright sheets, twelve pedestals and six perforated radial supports extend to meet the revised surfaces. The inlet centerline is now 1.394 m above the well floor.

The [geometry checks](../outputs/wide-turn/fit.json) sample the divider opening at 360 angles and both gaps at 72 locations. They check the recess seat and test the divider against the supports and drain meshes. The 2 m diameter describes the sheet cutout. Support webs cross it. No auxiliary holes or fins were added. Structural capacity of the recessed slab and supports, fabrication clearances and cooling performance remain unverified.

### Double fins

After building the compact well and fuel-pair routes, run these commands from the repository root.

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_second_baffle.py -- --wide
blender --background --factory-startup --python-exit-code 1 --python scripts/build_vessel_fins.py
```

The fin builder defaults to [the double-fin model](../outputs/double-fins/WISTR-double-fins.blend). It places a fin midway between each pair in the previous layout, including behind the six maintenance tanks. The fins project 50 mm and are 5 mm thick. Their center spacing is 50.36 mm on the lower shell and 49.83 mm above.

- [Scene 52](../outputs/double-fins/installed.png) shows the installed tanks. [Scene 53](../outputs/double-fins/shell.png) hides them to show the fin coverage.
- [Scene 54](../outputs/double-fins/detail.png) shows cutouts around the nozzles. These views shorten the pipes for visibility. Scene 04 retains the full connections.
- [Scene 55](../outputs/double-fins/profile.png) shows the nominal 200 mm clearance to the inner baffle above the tanks.
- [Scene 56](../outputs/double-fins/gap.png) hides tank 06 and leaves its four mounting brackets visible. [Scene 57](../outputs/double-fins/passage.png) shows about 45 mm between adjacent fins and 90 mm from the tips to the tank back at mid-height.

The [geometry report](../outputs/double-fins/fit.json) records 408 occupied positions below and 474 above after nozzle cutouts. The two banks contain 1,080 segments with 234.6 m² of broad faces. At elevation −6.30 m, 49 or 50 fins lie fully behind each tank. Samples exclude fins that straddle a tank edge. The measured tip gaps range from 90.05 to 90.97 mm.

The builder checks the roots at three elevations, verifies closed meshes and screens for intersections with 768 nearby meshes including all 24 mounts. It found no remaining intersections. Amber identifies the fins in the views. These checks do not establish weld details, thermal clearances, structural capacity or heat removal.

For the earlier 100 mm pitch layouts, append one of the following options to the fin command. Each layout uses a separate output directory.

| Option | Layout | Fin side area |
| --- | --- | ---: |
| `-- --behind-tanks` | [Fins behind the tanks](../outputs/tank-gap-fins/WISTR-tank-gap-fins.blend) with 25 fins behind each tank at mid-height | 117.2 m² |
| `-- --exposed-only` | [Fins above and between the tanks](../outputs/vessel-fins/WISTR-vessel-fins.blend) | 54.9 m² |

## Removable covers

Use [D-093](insulation-fit.md) for current cover depths, pickups and lift checks. The earlier build below preserves the recessed pickup comparison.

After building the double-fin model, run
`blender --background --factory-startup --python-exit-code 1 --python scripts/build_removable_covers.py`
from the repository root. The [new file](../outputs/removable-covers/WISTR-removable-covers.blend) preserves scene 04 as the complete working assembly and scenes 45–57 for air and fin studies. Select the parent named Cover 01 through Cover 06 to move one cover with its hardware.

| Scene | Inspection view |
| --- | --- |
| 58 | [Six seated covers](../outputs/removable-covers/seated.png) with four outward-facing hooks per cover |
| 59 | [Cover 2 raised 2.55 m](../outputs/removable-covers/lift.png) with the common two-bar head and the catwalk in place |
| 60 | [Exposed outlet](../outputs/removable-covers/outlet.png) with the separate orange insulation still seated on the collector |
| 61 | [Pickup detail](../outputs/removable-covers/pickup.png) with the 40 mm stem travel taken up |

The six cover bodies retain the double-fin model's top elevation, stepped underside, service recesses and cap-hook pockets. The radius of cover 2 now matches the other five at 4.390 m. Its former extension is a separate part on two illustrative 20 mm seats over the collector at 135°. The assumed radial joint is 6 mm. The moving edge clears the inner radius of the catwalk beam by 515 mm. Attachment, seal and separate servicing of the outlet piece remain open.

Each cover uses the [T-grid study](tgrid-insulation-cover.md) pickup geometry, with a 750 mm bar pitch and individual keyed guides, stem pockets and bearing plates. The pickup center is 2.651 m along the sector bisector and 0.127 m transverse to it, based on the envelope volume before the local hardware pockets. The bearing plane sits 186 mm below the top skin. The final center of mass depends on the internal grids, hardware and block layout. The earlier isolated cassette mass and thermal results do not apply to these envelopes.

The [fit report](../outputs/removable-covers/fit.json) records nominal seat contacts and tests each raised assembly at 29 vertical positions from 1 mm to 4.5 m. No external mesh intersection was found during the sampled lifts. The common head was checked against the four hooks and guides of cover 2 at both travel limits. These checks exclude a continuous crane motion study, thermal clearances, support design and load qualification. See the [recess depth and envelope comparison](https://github.com/FastSaltSystem/fastSalt/blob/main/calculations/geometry-reconciliation.md#removable-vessel-covers). Local thickness and heat paths remain open.

## Support clearances

Run `blender --background --factory-startup --python-exit-code 1 --python scripts/build_support_clearances.py` after [removable covers](#removable-covers). The [updated Blender model](../outputs/support-clearances/WISTR-support-clearances.blend) retains scene 04 for the installed assembly and scenes 58–61 for the covers. The three new inspection views use blue for pipe insulation and orange to highlight the brace and key frame members.

- [62 Under the catwalk](../outputs/support-clearances/brace.png) shows the brace passing beside the paired absorber gas tubes. Each of the twelve braces retains its 90 mm diameter and column end. Its upper end shifts 430 mm tangentially toward the module bearer on the side away from the approaching tubes. The ends meet the column, intermediate ring and bearer.
- [63 Coolant pump](../outputs/support-clearances/pump.png) shows one of the three identical frame revisions. The column spacing along the discharge axis is now 2.00 m. The transverse spacing remains 3.00 m. The footplates move with the columns. All original support member cross sections and elevations are retained.
- [64 Casing removed](../outputs/support-clearances/plan.png) shows the 2.29 × 2.34 m opening between crossbeams and casing bearers around the 2.175 m suction jacket. The frame stops 55 mm short of the discharge jacket end plane.

The [fit report](../outputs/support-clearances/fit.json) records the 36 original gas tube and jacket contacts and 12 pump jacket contacts. Screening the 54 revised supports against scene 04 found no remaining unintended intersections. Brace clearance is bounded below by 81 mm using the nearest jacket surface along the brace axis, less the brace radius and half the sampling interval. At every pump the cold jackets clear a 50 mm expansion of the boxes representing individual steel members. The builder checks nominal seating, beam ends, column alignment and the casing footprint.

These are cold geometry checks for the illustrated arrangement. Pipe routes, insulation thicknesses, pump locations, cover geometry and process interfaces are unchanged. The model does not establish structural capacity, anchor design, thermal movement or erection tolerances.
