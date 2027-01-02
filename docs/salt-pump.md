# Vertical mixed-flow salt pump

The [circulation inputs](coolant-circulation.md) supply the port offsets, shaft and spacer dimensions and the hub and tip profiles shared with coastdown. Building a pump now requires the sibling fastSalt checkout. The standalone geometry checks retain the D-096 dimensions for comparison.

[Open the fourteen views](../outputs/salt-pump/index.html) · [Blender study](../outputs/salt-pump/WISTR-mixed-flow-pump.blend) · [Geometry checks](../outputs/salt-pump/checks.json)

The standalone model opens on [scene 10](../outputs/salt-pump/pedestal.png). The [three installed pumps](gallery-pumps.md) use this pedestal. The standalone model uses the design point from the [modular pump study](../../fastSalt/calculations/steam-generator/Modular%20coolant%20pumps%20-%20Hurmet.md). The rotor silhouette and vane count use the [mixed-flow comparison pump](https://www.mdpi.com/1996-1073/10/2/191) as a reference. The blade surfaces are illustrative.

## What to look for

1. The overall section cuts the casing and shaft in half. The far side of the rotor is visible between the stationary inlet bell and diffuser. The bore terminates at the impeller.
2. The assembled view includes the motor, its cooling ribs, pedestal and side discharge.
3. The underside view exposes all five blades inside the sectioned housing.
4. The bearing section shows the shaft below its two external supports, with a graphite seal below the lower bearing and a coupling above the upper one.
5. The isolated rotor reveals the open end of the bore. This view does not establish a removal path through the diffuser.
6. The suction view isolates the five swept blades.

7. The [labeled seal section](../outputs/salt-pump/seal.png) shows the two ports. Blue is nitrogen makeup to the cushion below the graphite bushing. Purple is the return from the collection space above the bushing. The gold shaft wall separates both spaces from the hollow bore.
8. The [pedestal view](../outputs/salt-pump/ports.png) shows the unions and the two external stubs. The supply crosses the space beneath the raised foot and the return passes through its new bore.
9. The [cartridge section](../outputs/salt-pump/cartridge.png) shows the graphite bushing in its retainer below the lower bearing. Hide the labels collection in scene 07 or use scene 09 for an unobstructed view.
10. The [pedestal](../outputs/salt-pump/pedestal.png) shows the twelve original ribs and 96 added fins with the insulation and motor hidden.
11. The [support close-up](../outputs/salt-pump/spacers.png) shows the zirconia spacers, hollow guides and disc spring stacks.
12. The [plan](../outputs/salt-pump/keys.png) removes the foot, washers, nuts and springs so the spacers, keys and gas routes can be seen together.
13. The [cutaway](../outputs/salt-pump/insulated.png) shows the insulation around the blue nitrogen line and the new return opening.
14. The [labeled stud section](../outputs/salt-pump/spring.png) uses simplified local blocks for the foot and cover. Those review objects are excluded from the complete drive assembly.

## Thermal break

The [local thermal break study](../../fastSalt/calculations/steam-generator/outputs/pedestal-break/index.html) supplies the spacer and key sizes. The pedestal foot rises 110 mm and the shell shortens to 962 mm. The casing cover, gas axes, shaft, bearings and motor stay at their original elevations. The 68 mm foot now starts at +1.010 m.

- Sixteen 80 mm OD × 42 mm ID zirconia spacers on a 1,024 mm pitch circle carry the foot over the cover. Each M24 stud passes through a 40 × 28 mm radial slot. Four opposed conical discs, washers and a hex nut illustrate the clamp. Threads, anchorage, preload and sliding surfaces are schematic.
- Four orange hollow keys at a 414 mm radius measure 60 mm radially by 120 mm tangentially with 12 mm walls. Their 39 mm engagement in individual pockets leaves 8 mm nominal radial clearance each way. The colors distinguish parts. The keys represent alloy hardware.
- Eight vertical fins between each pair of ribs project 36 mm with 4 mm thickness. The fins step over the existing bands and end below the mounting shoulder. The shroud, blower and seat air channels from the thermal estimate remain outside this geometry update.
- Scene 02 contains the complete insulated pump. Scenes 01, 04 and 13 show the insulated section. Scenes 08, 10 and 11 expose the supports.

The gallery builder reads scene 02 and checks for interference with the connected lines. The arrangement does not establish thermal performance or structural adequacy.

## Seal study

The [Michigan study](https://doi.org/10.1016/j.pnucene.2026.106447) is a reference for the circumferential bushing concept. This model uses illustrative geometry. It does not reproduce a tested seal. The 25 mm OD stubs, cartridge, lip, clearances and assembly details are placeholders. The two lines terminate at the pump and have no gallery or P&ID connections in this study. A collection space alone does not establish capture efficiency, leakage rate, gas cushion retention or suitability for chloride service.

## Model coordinates and assumptions

Local zero is on the shaft at the side discharge elevation. Local +X points toward the reactor. The reference for gallery pump B is (−16.50, 0, −3.23) m. The pipe interfaces use the centerline endpoints in the gallery and the hydraulic bore from the calculation. Insulation and the gallery support frame are omitted.

| Feature | Study value |
|---|---|
| Bottom suction and side outlet | Z = −0.90 m and X = +1.18 m, both 1.425 m bore |
| Impeller exit and eye | 1,175 and 778 mm |
| Nominal speed | 460 rpm |
| Hollow shaft | 250 mm OD with an assumed 150 mm bore |
| Lower and upper bearing centers | +1.20 and +1.80 m |
| Pedestal | 1.20 m tall, 710 mm taller than the gallery placeholder |
| Motor mounting face | +2.10 m |

The 1.20 m nominal overhang runs to the discharge datum. The actual load center has yet to be established. The previous cantilever calculation used a solid shaft. The bore changes stiffness and mass. This geometry does not qualify the shaft, bearings, seals, impeller or pump performance. Operating and stopped flow, thermal growth, installation clearances and maintenance access remain open.

## Rebuild

Run from the fastSaltModels root using Blender 5.2.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_salt_pump.py
blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/salt-pump/WISTR-mixed-flow-pump.blend -P scripts/check_salt_pump.py
```

The checker counts the supports and fins, tests the slot clearances at ±6 mm, checks the selected stationary mesh pairs for interference and probes the guide openings. The second command reopens the model and checks the saved scene selection, cameras, preview files, vane counts, shaft diameters, impeller exit, bearing elevations, mounting face and two pipe faces. It also checks which side of the bushing each connection reaches and traces six rays down each gas passage to the outside of the shaft.
