# Vessel-mounted storage study

Open [the isolated model](../outputs/vessel-storage/WISTR-vessel-storage.blend) or see the [overall view](../outputs/vessel-storage/vessel.png), [cutaway](../outputs/vessel-storage/section.png), [mounting positions](../outputs/vessel-storage/brackets.png), [single tank](../outputs/vessel-storage/single.png), [plan](../outputs/vessel-storage/plan.png), [elevation](../outputs/vessel-storage/elevation.png) and [bracket detail](../outputs/vessel-storage/mount.png). These local files correspond to Blender scenes 01–07 in that order.

This alternative to the [site layout](fuel-maintenance-pid.md) keeps the six vessel plug locations, three region pairs per sector and the gross external volume of each earlier tank. Each curved tank spans 44 degrees from radius 3.41 to 5.061 m. Four illustrative brackets bridge a nominal 140 mm gap to the 3.27 m lower vessel radius. The tanks run from Z = −8.40 to −4.00 m. Their bottoms align with the vessel bottom plate. The tank body envelope is 23.625 m³ before deducting walls, internal cooling passages, partitions or freeboard. Usable inventory remains open.

The [line table](../outputs/vessel-storage/runs.csv) compares centerline lengths between the existing sector plug terminations and storage roof surfaces. It includes the short original roof nozzles and excludes in-tank drops and in-core tubing. The 18 liquid lines total 236.39 m in the earlier site model and 86.40 m here. The 18 gas members total 241.34 and 93.11 m respectively. The jackets and collars are graphical representations. External services, valves, instrumentation racks and the surrounding installation are outside this study.

The builder checks the volume of each closed gross envelope, contact at the bracket pads, selected mesh intersections against the vessel and nozzle geometry, and line lengths. It does not qualify mounts, seals, internal passages, usable capacity or full access. The old baffle and well overlap the proposed tank envelope and would need a separate layout study. The original installation stays unchanged.

## Rebuild

Generate the fuel maintenance model and its review.json first. From the models repository root run

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python scripts/build_curved_storage.py
```

Append `-- --build-only` to skip images, or `-- --views plan mount` to render selected views. The [builder](../scripts/build_curved_storage.py) writes a separate file and [geometry report](../outputs/vessel-storage/study.json).
