# Dual inverted U steam generator study

Build from the fastSaltModels repository root with Blender 5.2 or compatible.

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_dual_u.py
```

Open [dual-u.blend](../outputs/dual-u-study/dual-u.blend) and select a scene from the top bar. The installed plant geometry is unchanged. The sheet and header blocks show orientation and connection locations only. They are unperforated visual placeholders. The header nozzles point toward the reactor on the −Y side. The bottom connection plates carry feedwater on the left and steam on the right as seen from that side.

| Scene | Start of salt bend | Start of water bend | Clear vertical separation of the two projected banks at x = 0 |
| --- | ---: | ---: | ---: |
| 01 Salt turns first | 940 mm | 1,080 mm | 29.9 mm |
| 02 Aligned starts | 940 mm | 940 mm | 0 mm |
| 03 Water turns first | 1,080 mm | 940 mm | 54.5 mm |

Each leg has 12 water/steam tubes (blue), 9 salt tubes (orange) and 3 open air tubes (teal). Starting at the blue bottom inlet, water travels up the left leg and down the right. Salt enters from the right, rises, turns, descends and exits at left. Each leg has its own straight-through air passages terminating below the crown. The air tubes have open lower mouths above the header breakout. They have no air manifold. Camera objects are hidden in the viewport. Collections separate the three circuits and the headers.

The study uses 24 mm OD and 20 mm ID with deliberately shortened straight runs. Illustrative dimensions include a 24.6 mm nested pitch for visibility, 31 mm between crown row planes, a 140 mm difference in bend-start elevations and a lower fan-out to let the salt tubes turn out between water columns. Neither thermal contact nor material deformation is represented. Header and sheet dimensions have no pressure design basis. The two positive gaps differ because the two families have different inner and outer bend radii.

## Geometry checks

[checks.json](../outputs/dual-u-study/checks.json) records the minimum sampled distance between distinct tube centrelines, the projected opening at midspan and the available vertical sight lines above the air outlets. Points are at most 3 mm apart along each polyline, including all vertices. Closest sampled separation is about 24.60 mm in each scene. The test allows for sampling error and compares with the 24 mm outside diameter. It excludes header solids, fluid continuity inside them, contact tolerances, fabrication constraints and in-service movement.

The [view from below](../outputs/dual-u-study/under.png) clips off the tube runs below the outlets. The four outer air passages have an open vertical projection over the full 20 mm bore. An adjacent salt return crosses above the two inner openings in all three scenes. The central horizontal window between bend families is separate from these vertical sight lines. These checks do not determine flow area, resistance or cooling performance.

[Assembly](../outputs/dual-u-study/dual-u.png) · [Lower headers](../outputs/dual-u-study/headers.png) · [Middle rows](../outputs/dual-u-study/middle-rows.png) · [Comparison](../outputs/dual-u-study/index.html)

## Larger water-first bundle

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_dual_u.py -- --expanded
```

Open [water-first.blend](../outputs/dual-u-expanded/water-first.blend). Eight pairs of rows carry 64 water/steam U-tubes and 48 salt U-tubes, with 16 open air tubes per leg. The lower fan-out is longer to accommodate the extra rows. Both salt headers remain on the same face. Water starts turning 140 mm below salt. Tube diameters and crown pitches are unchanged.

Scenes 01–03 show the assembly, crown and front projection. Scene 04 isolates a pair of interior rows. In [scene 05](../outputs/dual-u-expanded/up.png), look straight up through the teal rings at the outlets. Eight outer bores have a clear vertical projection. The other 24 have salt bends overhead. [Scene 06](../outputs/dual-u-expanded/section.png) cuts across the crown at x = 0. Scene 07 looks down across the rows. Use the scene cameras for the clipped views.

At midspan, the small sample's 54.5 mm horizontal window disappears. The banks overlap in front projection by 43.9 mm while occupying separate row planes. The 31 mm row pitch leaves 7 mm between adjacent 24 mm tube envelopes in the direction across the rows. The [geometry check](../outputs/dual-u-expanded/checks.json) found a minimum sampled centreline separation of 24.53 mm. Vertical sight lines and local gaps alone do not establish air distribution or pressure drop.

## Water-first bundle with increased bend spacing

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_dual_u.py -- --spread
```

[spread.blend](../outputs/dual-u-spread/spread.blend) opens on the crown. The original samples remain in separate output directories. This version keeps the straight runs, air outlets, lower connections, tube count and 140 mm bend stagger. Both families fan outward over 240 mm above the air outlets. Their first bend starts 210 mm higher than in the previous bundle. The outermost radius grows by 94.5 mm per side.

The illustrative 38.1 mm radial pitch aligns every fourth water bend with a salt bend at midspan. Four pitches total 152.4 mm, close to the 140 mm stagger plus 12.3 mm radial offset. With 24 mm OD tubes, the [projected gaps](../outputs/dual-u-spread/checks.json) at x = 0 are 14.0–14.1 mm across the rows. They narrow away from the centre. The minimum sampled centreline distance is 24.49 mm, and all 32 air outlets now have a bend or transition overhead. This checks geometry only.

Scene 08 looks perpendicular to the bends through all 16 rows. Scenes 09 and 10 show thin section profiles for [wider](../outputs/dual-u-spread/spread-cut.png) and [original](../outputs/dual-u-spread/reference-cut.png) spacing at the same scale, aligned to the water tangent. The profiles are separate illustrations. The complete tubes are in scene 01.

## Longer straight legs with the original bend radii

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_dual_u.py -- --lift
```

Open [longer-legs.blend](../outputs/dual-u-lift/longer-legs.blend). Each successive radial position adds 13.5 mm to each straight leg, up to 94.5 mm per leg. Positions occupied by air tubes still count toward the sequence. The innermost water bend starts 30 mm above the outlets. Each salt bend starts 140 mm above the corresponding water bend. The original air tubes, headers and horizontal coordinates remain fixed.

| Water-first version | Crown width | Height above outlets | Clear vertical bores |
| --- | ---: | ---: | ---: |
| Original 8 × 8 bundle | 653 mm | 496.5 mm | 8 |
| Wider bends | 842 mm | 801 mm | 0 |
| Longer legs | 653 mm | 591 mm | 8 |

The [checks](../outputs/dual-u-lift/checks.json) give 14.0–14.1 mm clear between adjacent projected bands at midspan and a 24.53 mm minimum sampled centreline distance. Scene 08 looks across the rows. Scenes 09 and 10 compare midspan profiles with the original. The openings narrow toward the shoulders. Airflow and pressure drop remain unquantified.

## Repeated groups with variable salt profiles

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_repeating_tubes.py
```

[repeating-tubes.blend](../outputs/repeating-tubes/repeating-tubes.blend) opens on scene 04. The study follows the four curved faces and two flats in the project drawing *Tube spacing.svg*. Scene 01 repeats a group three times using linked meshes in collections A, B and C. Each has 15 round water U-tubes (blue), six profiled salt U-tubes (orange) and four open air tubes (teal). Repetition is across groups. Individual positions within one group still have distinct bends. The straight runs are shortened and the headers and tube sheets are omitted. Both salt ends face the same way.

- Scenes 02–04 show one group, a straight section and its cutaway. One in four interstitial positions in each row is an air tube.
- Scenes 05–07 show the lower routing, a single oval crossing, and the complete salt return. Scene 08 retains the 140 mm water-first stagger and 13.5 mm successive leg extensions.
- Scene 09 shows the profiles in sequence from one round end to the crown. Scenes 10–12 expose a contact row, the rear row passing between steam tubes in plan, and one rising transition.

The 24 mm round ends transition to a 15 × 31 mm oval through the lower crossing and elbow, then pass through round to a dimpled hexagon in the straight run. Salt returns to round before the crown. The nominal gap at a centered crossing is 1.5 mm per side on a 42 mm water pitch. A small display clearance separates the curved faces from the steam tubes. The inner contours illustrate the bores. The model does not preserve section area, formed wall thickness or metal volume. Dimensions are provisional.

The [mesh check](../outputs/repeating-tubes/checks.json) tests all pairs of tube surfaces in a group and checks the separation of the repeated groups. It does not evaluate forming, thermal contact, flow, pressure, tolerances or expansion.

## Planar returns with two lower salt elbows

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_repeating_tubes.py -- --planar
```

[planar-tubes.blend](../outputs/planar-tubes/planar-tubes.blend) opens on the cutaway in scene 04. Scene 03 looks down the tubes and scene 02 shows the complete group. Scene 13 shows the row planes edge-on. Scene 14 isolates a water and salt pair, scene 15 shows three copies of one water tube, and scene 16 isolates the lower salt elbows.

The whole water tube and each air tube remain in a single vertical plane. Each salt return stays in one plane from the tangent of one lower 90° elbow to the other. Both ends exit toward the same side. The change from 24.6 mm to 42 mm pitch toward the bottom remains within each plane, providing room for the oval sections. The upward change in row spacing has been removed.

The constant distance between adjacent water and salt planes is 24.6 mm. This replaces the earlier 21.3 mm at the straight runs and 31 mm at the crown. The outer water rows are now 98.4 mm apart at their centers. The profiled salt section extends farther between rows to follow the round tubes. This spacing is illustrative.

The [checks](../outputs/planar-tubes/checks.json) cover mesh intersections, centerline planarity, translated profile equivalence and copy counts. The 75 positions in three groups use five water shapes (nine each), six salt shapes (three each) and one straight air shape (twelve copies). The two rows of salt elbows still have different radii. These are geometric repetitions. Forming, tolerances, flow and pressure performance have not been assessed.

In the planar version the teal air tubes use the same dimpled hexagonal section as the orange salt tubes in the straight contact region. The air profile stays constant from one open end to the other. The [section](../outputs/planar-tubes/section.png) and [cutaway](../outputs/planar-tubes/cutaway.png) show the four concave faces beside the round steam tubes. The generator checks that the air profiles match the salt profile along the length. Small display gaps remain. The model does not establish contact forces or load sharing.

## Common lower elbow with staggered salt rows

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_repeating_tubes.py -- --common-elbow
```

[Common elbow model](../outputs/common-elbow/common-elbow.blend) opens on the six ends of one leg bank in scene 18. Scene 17 shows the [end offset](../outputs/common-elbow/side.png). Scene 19 isolates two copies of one complete return. Use the [planar model](../outputs/planar-tubes/planar-tubes.blend) for the original flat connection face.

Each lower salt elbow has the same illustrative 80 mm centerline radius and the same oval section and round end preparation. The rear row sits 49.2 mm lower and farther back than the front row. The existing outlet elevations remain unchanged. Both ends face forward, but one connection row is recessed by 49.2 mm. A common flat tube sheet would require additional reach on the recessed row. No tube sheet or extensions are modeled. Moving the complete returns also shifts their crowns and profile transitions. The two salt rows start their upper turns 115.4 and 164.6 mm above the corresponding water turns. The dimpled zones overlap for 176.8 mm in the shortened display model.

The [checks](../outputs/common-elbow/checks.json) compare the end geometry through each elbow and the complete meshes up to translation. Four salt shapes fill six positions per group. The two outer positions repeat in both rows and the staggered air positions leave two different inner returns. The 75 tubes across three groups share ten shapes, including five water shapes and one air shape. The mesh check covers tube intersections. Forming, support, header fit, pressure and thermal performance remain unverified.

## Rectangular bundle with all bends in plane

```sh
blender --background --factory-startup --python-exit-code 1 --python scripts/build_repeating_tubes.py -- --rectangular
```

[Rectangular tube study](../outputs/rectangular-tubes/rectangular-tubes.blend) opens on the assembled bundle. Each U and both lower salt elbows lie in one XZ plane. Identical rows repeat along Y at 49.2 mm. Nine water rows enclose eight salt and air rows. Using the same air position in every row gives five water U shapes, three salt U shapes and one straight air shape. Linked meshes supply 45, 24 and 16 copies respectively.

The two salt legs turn outward to opposite faces. Each side has three levels of eight ports in a flat sheet. Both steam-side sheets remain at the bottom. The 80 mm elbow radius is retained. The oval crossing is oriented with its narrow axis across the rows. The dimpled profiles, in-plane lower spreading and water-first U bends remain. In the [single salt row](../outputs/rectangular-tubes/salt-row.png) the two teal passages mark the same radial slot on each leg.

Scene 04 isolates the three nested elbows. Scene 06 shows the repeat in plan. Scenes 07 and 08 show the bottom and side sheets. Scene 11 shows eight copies of one shape. Scene 12 looks up at the lower assembly.

The [checks](../outputs/rectangular-tubes/checks.json) cover planarity, bend radii, repeated mesh counts and adjacent tube intersections. The straight lengths are shortened. The perforated sheets indicate connection locations only. No casing, header chambers, loads, forming limits, thermal contact or flow performance are modeled.

## Reactor building comparison for 4:1 and 8:1

Run from the repository root after building the support-clearance study with Blender 5.2.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python scripts/build_sg_fit.py
```

[Open the Blender comparison](../outputs/sg-building-fit/WISTR-generator-fit.blend) or [compare the views](../outputs/sg-building-fit/index.html). The input is scene 04 of `outputs/support-clearances/WISTR-support-clearances.blend`. The original installation stays unchanged.

Scenes 01 and 02 show three tangential bundle envelopes on the floor at radius 14 m and angles 180°, 60° and 300°. The low wall indicates the 42 m outside diameter and 650 mm wall. The long side follows the row direction. For 4:1 the estimate is 11.562 × 2.8905 × 12.780 m. For 8:1 it is 17.312 × 2.164 × 11.5832 m, including the plan allowance at each end of the 16.1376 m row array. The assumed heated legs are 8.085 m. The lower runs retain the sample spreading slope. These envelopes exclude header chambers, sheet thickness, air plenums, casing, insulation and service access.

Scenes 03 and 04 project clipped mesh surfaces onto each plan. Red marks the pumps and stair. Orange marks retained services. Each red or orange area is the convex hull of the projected overlap for one object. Old SG services are hidden for readability. Scenes 05 and 06 retain those routes with open outlines in place of the old generators. Scene 07 retains the original layout. The high air ring is off in the six comparison views.

The [screen](../outputs/sg-building-fit/fit.json) clips mesh triangles to each envelope with a 1 mm inset, using the original mesh coordinates before modifiers. It includes the old branches and omits the old generators. Neither option clears all three pumps, the west stair or the transfer route and V-401 at SG 2. The longer option also crosses the gas tray, gas services and fuel distribution lines at SG 2. The reported wall gaps apply to the concrete cylinder alone. This screen does not certify clearance or simulate flow.

## Rectangular west gallery with three pairs

[Blender model](../outputs/sg-gallery/WISTR-gallery.blend) · [Gallery views](../outputs/sg-gallery/index.html) · [Fit data](../outputs/sg-gallery/fit.json)

Run from the repository root with the current support clearance and control annex Blender files in their original output folders.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python scripts/build_sg_gallery.py
```

Scene 01 shows the gallery cutaway. Scenes 02 and 03 show the site and gallery in plan. Scene 04 isolates the three pairs and the pump ends. Scene 05 adds a bridge crane reservation. Scene 06 shows the exterior. Scene 07 projects the old west air duct above the pumps in orange and marks the former wall in red. Scene 08 shows the turbine and reactor equipment together.

The turbine face stays at X = −36 m. The side walls at Y = ±11 m meet the 21 m reactor shell radius at X = −17.89 m. The shared floor extends to X = −16.1 m under the pump row. The gallery roof is at 17.6 m above the floor. The control annex remains 5 m south of the gallery wall.

Each 8∶1 envelope represents 13.4808 × 1.6851 × 10.3864 m, using three groups across and 273 salt rows. Each of the three pairs has two nominal 250 MWth bundles, with 1 m between bundles and 2 m between pairs. Each shared pump repeats the first installed pump geometry. The coloured branches indicate grouping only. The display ribs represent the upper bend zone.

The retained mesh check uses axis-aligned boxes for the six bundles and three pumps and a 2 mm inset. The reactor stair, catwalk and vessel ducts remain. The west wall opening, cut-back fresh-air duct, high air header, wall columns, west intake and former generator piping need further work. New headers, plenums, insulation, piping to the reactor and turbine, access and structural clearances are outside the fit check. No flow, pressure or heat-removal calculation is implied.


## Gallery coolant routes and direct reactor air

Build the west gallery first. Run the following command from the repository root to create a separate study in `outputs/sg-gallery-routes/`. Open `WISTR-gallery-routes.blend` or use `index.html` to compare the rendered views.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery/WISTR-gallery.blend --python scripts/build_gallery_routes.py
```

Scenes 01–03 show the building, overhead plan and isolated piping. Scene 04 shows the center pump. Scene 05 isolates the air path. Scenes 06–08 isolate circuits A, B and C. Scenes 09–11 show the site cutaway, exterior and gallery crane.

Each orange main runs from one existing reactor outlet to a pair of generators. Two blue branches join below the shared pump, which discharges toward its reactor inlet. The north hot main passes over the exhaust and service tray. The south hot main drops on the gallery side of the return pipe. The building air rings are absent. The well takes outside air through a straight 2 m diameter duct at floor level, while the existing local collector discharges directly to the northwest stack. Air connections for the six generators remain open work.

| Main centerline length | Hot from vessel to header transition | Cold from pump to vessel |
| --- | ---: | ---: |
| A north | 35.7 m | 32.8 m |
| B center | 15.5 m | 11.5 m |
| C south | 41.2 m | 27.5 m |

These lengths exclude headers, branches and pump suction. The insulated main envelopes are 2.275 m hot and 2.175 m cold. The short tapers, pump interfaces and branch envelopes (0.97 m hot and 0.90 m cold) are visual placeholders. Generator connections terminate at the bundle faces.

The mesh screen in `routes.json` found the 18 intended intersections among the route meshes and no other route intersections or unexpected contacts with the screened building and equipment surfaces. This check excludes decorative bands, arrows and rounded header caps. It does not check full containment, working clearances, supports, bend manufacture, thermal expansion, hydraulic balance or cooling performance. The earlier gallery model remains unchanged.

### Gallery-facing vessel connections

Append ` -- --compact` to the gallery routing command above to generate `outputs/sg-gallery-compact/WISTR-gallery-compact.blend` and its companion `index.html`. The original gallery routes and shared vessel design stay unchanged. This is a comparison with unresolved interference. The vessel wall, baffle and well still show their original openings.

Keep the center pair, pump and bundle positions, elevations and jacket sizes fixed. Move the two outer pairs of nozzles around the vessel. Angles are measured counterclockwise from +X in plan. The gallery lies to the west at 180°.

| Circuit | Hot / cold angles | Previous mains | Proposed mains |
| --- | --- | ---: | ---: |
| A | 152° / 135° | 68.6 m | 31.5 m |
| B | 195° / 165° | 26.9 m | 26.9 m |
| C | 225° / 208° | 68.6 m | 30.2 m |

The six main centerlines total 88.6 m, down from 164.1 m. Totals use unrounded lengths. The maximum difference between circuits falls from 41.7 to 4.6 m. The comparison excludes headers, suction, vessel stubs and branches. Hydraulic balance and internal plenum flow have not been checked.

The proposed main routes do not cross each other. See scene 12 for the north exhaust, catwalk supports and south stair conflicts, and scene 13 for the cold nozzles crossing TK-FM-02 and TK-FM-03. Fuel and gas services, including the TK-FM-04 bundle, also intersect the proposed connections. Magenta marks affected equipment in these views. See `routes.json` for individual contacts, including unmodified wall surfaces.

### Short turns around the well

Append ` -- --well` to the original gallery routing command to write a third layout to `outputs/sg-gallery-well/`. Open `WISTR-gallery-well.blend` or `index.html`. The original and gallery-facing studies remain separate.

All six connections retain their original positions. In plan the north and south mains turn 90° near the flange and then another 30° in the same direction. The paired vessel nozzles are offset 30° from one another. The remaining runs therefore include small changes in heading to reach the same pumps and headers. The north hot main rises 0.62 m across its return. The center circuit is unchanged.

| Main centerlines | Original gallery | Around well | Gallery-facing ports |
| --- | ---: | ---: | ---: |
| A north | 68.6 m | 51.7 m | 31.5 m |
| B center | 26.9 m | 26.9 m | 26.9 m |
| C south | 68.6 m | 50.7 m | 30.2 m |
| Total | 164.1 m | 129.3 m | 88.6 m |

The length basis is the same as above. Scene 13 shows the piping in plan. Scene 12 highlights intersections at the north exhaust duct and south stair. Neither has been moved. The main meshes show no unexpected mutual intersections or contacts with the maintenance tanks. The first two turns on all four outer routes were checked from the centerline coordinates. Internal flow distribution, loop pressure losses, thermal movement, support loads and elbow fabrication remain unchecked.

### Connected gallery, access and exhaust

Build the gallery first, then run from the repository root.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery/WISTR-gallery.blend --python scripts/build_gallery_routes.py -- --services
```

Open `outputs/sg-gallery-services/WISTR-gallery-services.blend` or the adjacent `index.html`. The earlier layouts remain separate. The well layout's coolant routes and direct air inlet stay fixed.

- Scene 12 shows the three flights mirrored at the 315° southeast catwalk entrance. The rails, toe boards and posts close the old 195° opening. The laydown opening remains at 15°.
- Scene 13 shows the insulated exhaust turning west and rising to Z = 1.35 m before crossing the north mains. It reaches the existing stack through a raised wall opening.
- Scenes 14 and 15 show six lower turbine-facing steam outlets rising to a common header and six feedwater branches from a low header. The main connections meet the existing HP turbine admission and HP4 feedwater curves at X = −39 m and Y = −4.195 m. The wall cutaway matches the existing opening. Scene 16 shows the arrangement in plan.

The main jacket diameters follow the turbine model, 1.815 m for steam and 1.240 m for water. Each bundle uses the earlier 1.355 m steam and 0.875 m water branch envelopes provisionally. Ports on the lower end faces stand in for connections to the bottom tube sheets. The steam header is close to the turbine wall, with about 78 mm nominal gap before bands.

The route report checks intersections and intended joins, including the existing turbine pipe curves and wall geometry. The stair screen excludes floor and catwalk mating surfaces and checks a 1.2 m wide by 2 m high envelope immediately inside the new landing. The model does not establish service access, full egress clearance, movable crane clearance, pipe supports, pressure design, airflow or thermal movement.

### Steam generator gallery air study

Build the connected gallery above first. Keep its original fit.json in outputs/sg-gallery as the bundle reference. Run from the repository root.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery-services/WISTR-gallery-services.blend --python scripts/build_gallery_air.py
```

Open `outputs/sg-gallery-air/WISTR-gallery-air.blend` or the adjacent `index.html`. Scene 17 shows the full gallery. Scenes 18–21 isolate the plenum, overhead routing, exposed flues and inlet section. Scene 22 shows the bridge and scene 23 shows both stacks. The section hides the pumps and cuts through the supply plenum. It projects the three separate overhead runs onto one another. Use scene 19 to distinguish them.

The south louvres feed a single chamber extending 2.30 m below the slab underside. Six floor slots have individual open butterfly damper representations. Each pair of tapered hoods connects to a separate overhead duct and a dedicated open flue in the north structure. The draft uses the vessel stack's 35 m height as a visual reference. The vessel air path and existing process piping remain unchanged.

The saved `check.json` records a static bounding-box screen of the added equipment against retained meshes and curves in the crane and shell scenes, plus checks between the three overhead ducts. No overlaps were reported at 2 mm tolerance. The south canopy leaves 3.41 m to the control annex. The highest duct details are 1.76 m below the runway and 0.26 m below the modeled hoist elevation. Ducts cross over the bundles. Removal sequences, lifting clearances, foundation work, duct support, airflow, thermal performance and pressure relief remain unevaluated. Dimensions are layout assumptions.

### Raised steam generator gallery

Add `-- --raised` to the Blender command above. The separate model in `outputs/sg-gallery-raised/WISTR-gallery-raised.blend` opens to the dimensioned elevation in scene 24. Scene 25 shows the bridge and six generators in perspective. Scene 10 shows the revised exterior. The earlier air study remains available for comparison.

The crane, cables, runway and roof move up 4.75 m together. Taller columns and wall panels start at the original floor. The new roof meets the curved building at the extended opening. The generators, stack, exhaust ducts and their wall openings stay fixed.

The nominal roof top is 22.35 m above grade. The highest duct detail is at 13.001 m and the underside of the hoist at 18.01 m, giving 5.01 m of vertical separation by elevation. The bridge clears the same datum by 7.13 m. The trolley retains 0.80 m below the roof. The static overlap screen in `check.json` reports no contacts with the new ventilation envelopes. The elevation projects the hoist and ducts into one plane. Lift paths, rigging and structural capacity remain open.

### Six generators on 1 m supports

The elevated alternative starts with the same base gallery and uses the raised roof and crane. Run both builders from the repository root.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery/WISTR-gallery.blend --python scripts/build_gallery_routes.py -- --lift
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery-lift-services/WISTR-gallery-lift-services.blend --python scripts/build_gallery_air.py -- --lift
```

Open `outputs/sg-gallery-lift/WISTR-gallery-lift.blend` or its adjacent `index.html`. Scene 26 isolates the center pair. Scene 27 shows the steel supports and teal inlet extensions. Scene 28 shows the six generators and connected services. Scene 24 gives the vertical dimensions. Scenes 04, 14 and 21 show pump connections, secondary headers and the air section respectively.

The six bundle bases move from grade to 1.00 m. The straight heat exchange sections now extend from 2.422 to 10.507 m. Both banks of air tubes remain in service on each generator. The gallery represents the bundles by envelopes and shows six open dampers, one per generator. The original tube pattern is unchanged. Open rectangular extensions connect the floor slots to the units between steel seats. The existing pumps and turbine connections remain fixed. The salt headers and feedwater header rise with the generators, and the steam branches shorten below the existing steam header. The hoods, ducts, north wall penetrations and flue entries rise 1 m. The stack lip remains at 35 m.

The intermediate `routes.json` checks pipe intersections and expected joins. The final `check.json` records six base elevations and the air layout screen. The model shows 4.009 m from the highest exhaust detail to the underside of the hoist, with 6.129 m to the bridge. The static checks found no unexpected route intersections or overlapping ventilation envelopes at the screened interfaces. They do not assess structural adequacy, operating clearances, removal paths or circulation performance.

### Longer generators on a raised annex floor

Run the two builders from the repository root with the original gallery as input. The dimensions for this alternative are in `scripts/gallery_annex.py`. The 1 m support study remains available separately.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery/WISTR-gallery.blend --python scripts/build_gallery_routes.py -- --annex
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery-annex-services/WISTR-gallery-annex-services.blend --python scripts/build_gallery_air.py -- --annex
```

Open `outputs/sg-gallery-annex/WISTR-gallery-annex.blend` or the adjacent `index.html`. Scene 28 shows the six units, scene 30 dimensions the center pair, scene 26 cuts through the plenum and scene 27 shows the stair and lower pump aisle. Scene 04 isolates the pump connections. Scene 29 shows the three flues extending 45 m above original grade. Scene 24 shows the 3.994 m vertical gap from exhaust to hoist. Scene 09 includes both power buildings.

The study uses 364 rows, three groups across and 7.00 m straight heated legs. Each envelope measures 17.958 by 1.6851 by 9.3014 m. The annex extends 4.4772 m west, moving the turbine hall and control annex with it. The raised floor at +2.10 m doubles as the roof of the 2.30 m deep shared intake plenum. One open damper serves both air banks in each unit. Pump foundations stay at grade. The three pump bodies rise 1.10 m to accommodate the bottom inlet bends. The discharge pipes reconnect to the original vessel ports.

The intermediate `outputs/sg-gallery-annex-services/routes.json` records the screened pipe interfaces. The final `check.json` records ventilation, deck, rail and clearance checks. The selected checks found no unexpected pipe intersections, missing joins or screened envelope conflicts. The generator internals are represented by envelopes. The study does not assess flow, heat removal, structural capacity, thermal movement or maintenance access.

### Three centrifugal fans at the south intake

Build this alternative from the raised annex above. The input model stays available for comparison.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery-annex/WISTR-gallery-annex.blend --python scripts/build_gallery_fans.py
```

Open `outputs/sg-gallery-fans/WISTR-gallery-fans.blend` or the adjacent `index.html`. Scene 31 opens on the fan bank. Scenes 32 and 33 isolate the drive and inlet, 34 shows the common plenum, 35 looks down between the buildings and 36 shows the six generators. The site views include the bank.

SF-01 through SF-03 each show a 1.38 m wheel, a 185 kW motor and a short 1.416 × 1.11 m top discharge to the existing intake. The model retains louvred natural draft bays with the damper faces shown closed for forced flow. The revised louvres reduce the available bypass area. Fan and motor dimensions are illustrative. The earlier airflow calculations have not been repeated with the new inlet geometry.

The generated `check.json` records a 5.6524 m pitch, 1.6224 m between assemblies and 0.78 m to the facing control annex wall. The axis-aligned bounds of the fan components showed no conflicts with the screened exterior scene outside the modified intake. Check maintenance access at the narrow wall gap, motor removal, inlet clearance, damper behavior and pressure losses separately.

### Full-flow salt connections

Build from the saved three-fan layout and the initial annex route coordinates. The earlier studies remain available separately.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-gallery-fans/WISTR-gallery-fans.blend --python scripts/build_gallery_branches.py
```

Open `outputs/sg-gallery-branches/WISTR-gallery-branches.blend` or the adjacent `index.html`. Scene 37 shows the center pair, 38 the gallery, 39 all three circuits and 40 the four cut ends with the generator bodies hidden. The dark centers show the bores, grey rings mark the walls and cream rings show insulation.

The [branch calculation](../../fastSalt/calculations/steam-generator/gallery-branches.md) uses 1.000 m bores for twelve branches and 1.425 m for the common piping and headers. The 25 mm wall allowance and 400/350 mm hot/cold insulation yield 1.850/1.750 m jacket diameters at the generators and 2.275/2.175 m on the common lines. Scene 40 alone shows the wall and bore in section. The main model uses outer envelopes.

The pump centers shift 1.75 m toward the reactor and rise 0.26 m. The generator faces remain at X = −20.7192 m. The hot and cold header centerlines are at X = −19.34 m and elevations 6.19 m and 3.49 m above grade. The outer support posts move another 0.18 m, the discharge-side cross ties drop 0.48 m relative to the frame and the deck rail gaps widen. The fan bank and building envelope remain unchanged.

The generated `routes.json` records jacket dimensions, path coordinates and mesh contact checks. The screen found all twelve generator joins and both pump connections per loop, with no unexpected contacts among the tested mesh surfaces. Tee and end-cap jackets overlap intentionally. The check excludes detailed nozzles, minimum fabrication radii, service access, thermal movements and structural or hydraulic qualification.
