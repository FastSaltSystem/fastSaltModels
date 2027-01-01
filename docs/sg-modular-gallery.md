# Six modular steam generators in the gallery

The [installed geometry comparison](https://github.com/FastSaltSystem/fastSalt/blob/main/calculations/geometry-reconciliation.md) follows the later open slots and braced frame. The [insulation revision](insulation-fit.md) supersedes this stage’s 130 mm end envelopes with 456 mm panels. Use the [transverse plenum](sg-transverse-plenum.md) for the current supports.

[Open the model](../outputs/sg-modular-gallery/WISTR-modular-gallery.blend) · [Twelve views](../outputs/sg-modular-gallery/index.html) · [Interface measurements](../outputs/sg-modular-gallery/checks.json)

Scenes 01 and 02 show the open and insulated banks from opposite sides. Scene 03 follows the salt loops to the vessel. Scenes 04–08 isolate the connections and underside access. Scenes 09–12 show the air system, crane, plant layout and exterior. The full installation is in scene 12. The other scenes hide selected equipment.

## Layout

The [ten-module assembly](sg-ten.md) with [lower salt tees](sg-salt-tees.md) and [upper inspection plugs](sg-upper-tees.md) replaces each earlier continuous generator. Each A, B or C loop serves two banks. The six banks contain 60 five-section modules. Three cross-frames span each of the five gaps between banks.

| Item | Nominal geometry |
|---|---|
| Gallery envelope | 34.36 × 43.50 m, roof at +20.95 m |
| Bank centerlines | X = −38.8692 m, Y = ±3.2, ±9.6 and ±16.0 m |
| Module pitch and rail span | 2.360 m and 23.594 m |
| Panel spacing | 6.40 m pitch less 5.20 m across the lower panels leaves 1.20 m between cases |
| Deck and local module origin | −7.00 m and −6.21 m |
| Inlet slots | Two per bank, 23.40 × 0.65 m each |

The extra length fits within the previous end aisles. The longer floor openings extend 1.33 m toward the turbine and 0.37 m toward the reactor. The underfloor plenum follows these openings. The 140 mm increase in base depth raises the local datum, gas collectors and hood seats. The crane, walls, three fans, three exhaust trunks and stack retain their previous positions.

## Connections

- Each hot and cold branch meets its stepped salt header 1.65 m from the bank centerline at elevation −4.10 m. The branch insulation starts beyond the end panel.
- Each module has two steam outlets and two feedwater inlets. The new low headers run beneath the salt inspection ports and turn up to the existing turbine-side branches. Outside diameters of 670 mm for steam and 510 mm for feedwater are provisional space allowances inside the common enclosure. The transitions include the external jacket envelope.
- Each bank has 30 top gas taps. Nine jumpers join the ten segments, with one far-end closure and one outlet to the local accumulator and H-401.
- The deck slots straddle the center support. The extended hoods meet the existing necks below the three 2.13 m square clear exhaust ducts.

## Checks and limitations

The builder checks selected mating faces, support elevation, slot ends, open blades, hood seats and gas branches. The lower steam plug nearest the outer slot edge reaches 877 mm from the centerline. The slot ends at 885 mm, leaving **8 mm lateral clearance**. The nearest blade is 151.4 mm away along the bank. Check the removal tool, tolerances and thermal movement before relying on this access.

The 1.20 m gap is the panel-to-panel dimension. It does not establish a clear working aisle at every elevation. The new branches, end closures and penetrations are layout envelopes. The checks do not establish flow area, pressure integrity, structural adequacy, heat removal, tool reach or full clash clearance.

## Rebuild

Use Blender 5.2 from the repository root with the full local outputs of `build_gallery_counterflow.py`, `build_sg_wool_panels.py`, `build_coolant_storage.py`, `build_sg_ten.py` and `build_sg_upper_tees.py` available. This historical study opens the panel model and imports the current TK-401 collections from the full `coolant-storage` output. The saved assembly embeds the imported collections.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_modular_gallery.py
blender --background --factory-startup --disable-autoexec outputs/sg-modular-gallery/WISTR-modular-gallery.blend --python-exit-code 1 -P scripts/check_sg_modular_gallery.py
```

Append `-- --quick` to the first command for smaller review renders under `outputs/sg-modular-gallery-quick`.

Check the saved geometry, views and links with the second command. The checks use outside dimensions. The reported error compares centers and radii at selected faces against their nominal values in model space.
