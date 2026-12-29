# Repeating tube banks and split lower salt manifolds

[Blender model](../outputs/sg-repeat/sg-repeat.blend) · [Gallery](../outputs/sg-repeat/index.html) · [Geometry checks](../outputs/sg-repeat/checks.json)

This is an alternative to the [eight-row framed sample](sg-top.md). The generator in the plant gallery has not changed. Build that sample first and run the following command from the repository root.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_repeat.py
```

## Coolant gas connections

The model opens on [scene 40](../outputs/sg-repeat/index.html#gas). [Scene 41](../outputs/sg-repeat/index.html#collector) shows the route from the upper crossover crowns to the collector. [Scene 42](../outputs/sg-repeat/index.html#tap) sections the hollow tap. [Scene 43](../outputs/sg-repeat/index.html#gasrun) shows all twelve connections, and [scene 44](../outputs/sg-repeat/index.html#isolation) shows the valve and the short header segment. Scenes 24–26, 30 and 37 include the new gas connections at their respective scales. Scene 27 retains the earlier section for comparison.

The representative generator uses the SG-101A tags from the sibling fastSalt file `design/pids/coolant-system/coolant-gallery.toml`, sheet 3. Each of twelve crossover crowns has a 25 mm OD vertical takeoff. A 50 mm OD tube runs above them, its axis 260 mm above the crossover crowns. Its far end is capped. The other end turns up into the bottom of AC-101A. Together the takeoffs and common tube represent L-101AG. The 25 mm OD gas branch G-101A leaves the top of the collector, passes through the illustrative V-101AG isolation valve and joins H-401. Flanged ends represent continuation to the plant coolant gas network.

The diameter choices are provisional and follow the visual convention in `models/wistr_coolant_pid_draft.py`. The collector uses the earlier 600 mm diameter by 1,000 mm high vessel envelope at a new location over the near end of this generator. The vessel and valve are exterior representations. The full plant gallery, older cold outlet study, P&ID and structural calculations are unchanged. No fuel off-gas equipment is connected.

The build drills the crossover crowns and common tube. It checks the center and two offset rays through each port plus the common tube centerline. These checks cover geometry only. The local H-401 segment shows connectivity, and its position is provisional. The study omits plant routing, equipment supports, insulation, gas flow calculations, liquid carryover, thermal movement and the additional loads on the upper assembly.

## Counterflow option with fixed steel supports

The [straight support elevation is scene 38](../outputs/sg-repeat/index.html#straight). Scenes 01–23 preserve the earlier alternatives. [Three adjacent pipes](../outputs/sg-repeat/index.html#trio) show the spacing at the same scale as the [complete assembly](../outputs/sg-repeat/index.html#overall). The earlier single and split outlet labels in the original scenes apply to the comparison layouts.

- Scenes 24–28 show the crossover, full distribution, overall generator, axial section and drilled headers. With the intended flow direction, hot salt enters at the bottom on the steam side, rises to the right header, crosses to the left header and descends toward the lower feedwater-side outlet. This changes only the study. External salt connections and flow arrows are omitted.
- Scenes 29–31 show the hollow transverse section, the detailed four-pair assembly and the supports with tubes hidden. Scene 32 shows the [welds and baseplate](../outputs/sg-repeat/index.html#weld). Scenes 33–36 show foot clearance, schematic anchorage, the lower assembly and all 46 supports. Scene 37 isolates three consecutive crossovers. Scenes 38 and 39 show the [new end elevation](../outputs/sg-repeat/index.html#straight) and [inner sheet clearances](../outputs/sg-repeat/index.html#clearance).
- The 20.172 m layout has 12 equal bridge positions at 1.681 m pitch, centered half a pitch from each end. The four-pair view has one representative crossover centered in its sample. Each 160 mm OD, 146 mm ID bridge spans 539.8 mm between header axes with 165 mm centerline bends. The outer top is 11.086 m above the water tube sheet. Each pipe seats on a curved saddle around a bore through the 8 mm shell. The gallery uses simplified tubes for the full length and detailed tubes in the short sample.
- One fixed hollow steel section per pair replaces the earlier insert and sliding post. A typical section is 193 × 414.6 mm with an illustrative 8 mm wall. The last four-row pair has a shorter section along the generator. The upper cap closes the internal air path. A nominal gap of 1.5 mm per face separates the support and the moving bundle. The straps encircle both banks. No rigid attachment to a strap is modeled. Contact, sliding and leakage at these interfaces remain open.
- Each support retains its section and stays on center down to the common 362 × 28 mm baseplate. The top of the plate is 602 mm below the tube sheet surface. A perimeter weld and four schematic ground anchors per support remain. The concrete strip represents the foundation. Threads and anchor holes are omitted.
- Both feedwater chambers and both steam chambers move 80 mm outward with their drilled sheets. Their centers move from ±255 and ±735 mm to ±335 and ±815 mm. The clear width increases from 86.9 to 246.9 mm. The 193 mm box leaves 41.6 mm on the feedwater side and 12.3 mm on the steam side because the steam sheet is wider. The equal shift preserves symmetry of the lower U-tube centerlines. The lower spreads follow the same smooth transition between 1,102 and 2,302 mm above the sheet. Salt geometry, upper tube ends, straps and crossovers remain unchanged.
- The builder checks the registration of all 1,008 water and steam ends in the four-pair sample, intersections between the 14 revised water profiles, intersections with adjacent salt profiles and the drilled sheets, and constant section through all 46 steel supports.
- The builder checks saddle and bore registration around both ends of all twelve bridges, the repeated support count and clearances. It tests the four detailed steel box meshes against the modeled water, salt and air tubes, lower chambers, sheets, straps and strips. These are undeformed geometry checks. The model does not establish stiffness, stress in the boxes or welds, anchorage capacity, expansion behavior, air bypass, salt flow distribution or venting of individual high points. Dimensions are for visualization only.

## Reading the earlier options

- Scenes 01–07 compare the dark local bands, the copper-colored perimeter tie and the two external guide layouts. Scenes 08–12 show the original one-sided outlet repeated four times.
- Scene 13 shows the center guide alternative. Scenes 14 and 15 compare lower outlets. Scene 16 isolates a salt row. Scenes 17 and 18 show the whole split assembly and the post detail.
- Scene 19 shows simplified envelopes for a complete generator. Scenes 20–22 show the post base, isolated inserts and a cut through the sliding pocket. Scene 23 adds the optional perimeter tie to the center guides.

## Repetition and airflow

A local strap encircles both banks and the 196 mm wide green insert at each of five levels. The insert fills the space over the 7 m contact length. Light green 80 mm high closure strips cover the 25.2 mm joints between pairs at the inlet. Edge closures, leakage around the outer tubes and the inlet shroud remain to be studied. The color indicates function only. No solid metal mass is assumed.

The four pairs have a pitch of 442.8 mm. The water sheets meet edge to edge. The two top sheets and the salt outlet sheets have longer end margins to match. All eight salt rows and nine water rows in each pair retain their positions. Local bands have 3.2 mm between their facing surfaces. The optional outer tie has bearing strips and spacers to take up that gap. Splice geometry and fabrication clearance remain open.

The earlier continuous stack shared a boundary water row. Keeping 364 salt rows with 45 eight-row sections and one four-row section changes the water row count from 365 to 410 and the length from 17.958 to 20.172 m. This is a packaging trial. Maintaining the original tube counts would require a different boundary treatment. The full-length scene uses simplified tube envelopes and omits the joint hardware and detailed bores.

## Split lower outlet

Each half uses the nine right-hand elbows lowered by 378 mm. The formed length and upper connections are unchanged. Rotate the same part 180 degrees about vertical to serve the opposite bank. Across the two stagger patterns the count of sampled centerlines rounded to 0.01 mm drops from 26 to 13 after accounting for identical paths shared by the patterns. Per row the count goes from 18 to nine distinct parts. The illustrative lower shells have a 189 mm outside radius. Two such semicircles together have half the gross section of the previous 378 mm radius semicircle. Outlet sizing and external pipe connections remain open.

The split layout gives a clear center path. Each illustrative 40 × 160 mm upright passes through the 86.9 mm asymmetric opening, leaving 38.1 mm on the water side and 8.8 mm on the steam side. The post enters a blind pocket in the moving insert with 1.5 mm nominal clearance per side. The 12 mm cap starts 238 mm above the post. A local band holds the two banks around the insert. No bolt or strap fixes the moving parts vertically to the post.

## Checks and limits

The builder checks the two stagger patterns for modeled tube surface intersections with neighboring salt and water tubes, samples the new sheet at three rows, checks post clearance at the lower sheets and compares the original and split centerline counts. The detailed four-pair scene contains 576 salt paths, 504 water U-tubes, 256 air passages, 20 local bands and 80 bearing strips.

The group tie is internal to the assembly. It provides no external reaction against sideways motion of the entire group. The layouts illustrate possible locations for that reaction. The center post is a long cantilever in this trial. Its stiffness, anchorage, bundle slip, strap loads, thermal movement, manifold loads and air distribution have not been established. The earlier ideal lateral support assumptions remain unverified.
