# Removable upper salt manifold covers

The [D-095 module](sg-lower-covers.md) combines the preferred upper covers with removable lower covers, integral elbows and front-entry bolts.

**D-094 · Preferred upper covers · 31 December 2026**

[Saved Blender model](../baselines/sg-tapped-2026-12-31/WISTR-tapped.blend) · [Saved checks](../baselines/sg-tapped-2026-12-31/checks.json) · [Local views after building](../outputs/sg-tapped/index.html) · [Calculation record](https://github.com/FastSaltSystem/fastSalt/tree/main/calculations/steam-generator/modular-generator/upper-covers)

Use studs retained in the fixed rims. The crossover geometry limits access for top-entry bolts. Retaining the studs eliminates loose hardware below the rims and helps locate both covers during assembly. The original [upper tee model](sg-upper-tees.md) preserves the previous access arrangement.

This five-section variant preserves the drilled sheets, tube bundles and lower connections of the [lower inspection tee model](sg-salt-tees.md). The gallery and the ten-module bank remain unchanged.

## Inspection access

Scenes 01 and 02 show the seated and lifted pair. The original three curved crossovers replace the six upper inspection tees and plugs. The lower inspection connections remain in place. The three 25 mm OD branches travel with the two covers. The 50 mm OD common header stays beside the covers on two illustrated brackets. The gold sleeves represent three detachable connections.

The exploded view leaves the studs in place and omits the sleeves, upper nuts, washers and hood and shows the rings separately. The 1.38 m lift illustrates the flanges passing above the header. Scene 09 shows a single connection. Scene 10 looks along the generator to show the lift path.

Scene 03 shows the hardware. Scene 04 looks down on all 720 tube mouths. Scenes 05–07 show the empty groove, the C-ring in section and the installed ring from below. Scene 08 shows the complete module.

## Geometry

Each 478 × 2,334 mm cover has 64 clearance holes of 20 mm diameter for M18 studs. The 55 mm fixed rim has 64 blind tapped holes. Each long edge has 28 studs including the corners. Four more studs complete each end. The side pitch is 84.56 mm and the end pitch is 85.4 mm. The model shows nominal stud diameters without threads, 27 mm hex nuts and 34 mm washers.

A 5 mm neck and 55 mm stationary rim put the joint 60 mm above the original tube sheet. The cover flange adds another 60 mm beneath the original shell. The crossover centerlines move up 120 mm to 14.126 m. The fixed header axis is 665 mm to the negative X side at elevation 14.493 m. The exterior shroud reference and hood rail appear in scenes 09 and 10.

Each flange underside has a 6.35 mm wide, 3.91 mm deep groove. Its centerline sits 8 mm outside the shell and follows 35 mm radius corners. The 3/16-inch C-ring opens toward the salt. Gold and light blue distinguish jacket and spring. The full rings use a spring envelope. The detail shows an illustrative winding and jacket profile.

## Nominal checks

- The builder checks the flange solids, stud axes, groove depth and all 720 tube axes. When the local fastSalt upper-studs fit table is present, the builder compares all 128 positions against the 64-M18-24.5 case.
- The outermost 24.7 mm bores have only **0.65 mm** to the aperture edge. Check the tube termination and fabrication tolerances here. The closest groove edge is 3.325 mm from a stud hole.
- The two flanges clear each other by 61.8 mm. Repeating at 2,360 mm leaves 26 mm between modules. The 12 mm rim floor separates the blind holes from the space above the crossarms. The 34 mm hardware envelopes have 7.5 mm minimum lateral clearance in the projected mesh check.
- With all three sleeves removed, the moving branch ends stop at x = −570 mm and the nearest stationary fittings at x = −586 mm. Their horizontal envelopes stay 16 mm apart throughout a straight lift. The cover flange clears those fittings by 77.1 mm. This check excludes tilt, sway and rigging.
- Rays through each curved branch and the relocated header check passage alignment. The mounting plates end 20 mm below the previous hood rail elevation. Brackets and unions are illustrative. The external header tie-in, actual hood fit, disconnection tooling, operating clearances, thermal movement, loads and sealing remain open.

## Retained stud checks

[Retained studs](../outputs/sg-tapped/index.html#retained) · [Section](../outputs/sg-tapped/section.png) · [Blender model](../outputs/sg-tapped/WISTR-tapped.blend) · [Checks](../outputs/sg-tapped/checks.json)

The builder defaults to the retained studs. Use `-- --through` for the earlier [through-stud comparison](../outputs/sg-removable/index.html).

The 64 M18 centers on each side lie outside the drilled field, so the 55 mm stationary rim takes the blind holes. Scene 11 shows both covers 110 mm above their seats, clear of the 87 mm stud projections. Scene 12 shows the exposed rim. The upper nuts and washers come off, and the studs stay in place. No nuts or washers hang below the rim. Scene 13 shows a schematic section through a long side.

- The model reserves 36 mm of stud insertion inside a 43 mm blind envelope, leaving 12 mm to the underside. These are trial dimensions. The smooth M18 envelopes and pitch marks do not specify effective thread engagement, tap runout, or drill geometry.
- The 20 mm cover bores allow 1 mm of nominal radial clearance around each 18 mm shank. The builder checks the blind floors and samples each cover bore through the plate. The paired lift assumes parallel studs, aligned patterns and no tilt or distortion.
- Vertical rays from 16 centers meet the curved crossovers. Two more meet gas branches. The first overhead intersection is 319.1 mm above the flange. A 44 mm diameter cylinder extending 200 mm above each seat has 2.5 mm minimum lateral clearance to the modeled cover components. This checks the tool in position only. The insertion path and drive access remain open.

The hot thread study leaves long-term performance unresolved. Check actual engagement, rim and stud stresses, creep, seal load, galling, stud back-out during nut removal and fit after thermal cycling. Reconcile the gallery gas connections, inventory, mass and lift access before propagating this revision.

## Rebuild

Run `python3 scripts/rebuild_plant.py upper --run` to generate the [five-section base](sg-five.md) and upper covers from source. For rendered views, run the following command after generating the base. Append `-- --check-studs` to compare with the optional sibling study in `fastSalt/calculations/steam-generator/outputs/upper-studs/fit.json`.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_removable.py
```

Append `-- --quick` for preview renders in `outputs/sg-tapped-quick`. The full preferred build writes to `outputs/sg-tapped` and leaves the saved checkpoint intact.
