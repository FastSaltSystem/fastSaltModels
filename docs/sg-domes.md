# Five adjoining domes on a continuous tube sheet

**Comparison only.** [D-096](sg-secondary-access.md) records the selected welded layout. Local output links below work after rebuilding.

[Blender study](../outputs/sg-domes/WISTR-domes.blend) · [Eight views](../outputs/sg-domes/index.html) · [Checks](../outputs/sg-domes/checks.json)

This standalone trial replaces the two long manifolds per service in the [D-095 module](sg-lower-covers.md) with one bank of five welded chambers. Scene 01 shows the two banks, 02 exposes the shared walls, 03 cuts the steam bank longitudinally and 04 shows the continuous drill pattern. Scenes 05–08 show the tubes, interference with the existing supports, lower assembly and complete module. No baseline or gallery was replaced.

The 630 water U-tubes keep their existing upper bends. Their lower ends transition to a regular 35 mm pitch. The lower salt bends and spread follow the changed positions while their side connections stay fixed. Each chamber serves 14 × 9 tube mouths at 35 × 49.2 mm pitch. The 24.7 mm holes leave 10.3 mm transversely between bores. The clear opening at the face spans 508 × 428.8 mm with rounded corners. There are four shared 14 mm partitions on the 442.8 mm repeat. Flat margins to the nearest hole edges are 14.15 mm across the width and 5.25 mm beside the partitions.

The sheets are 2,294 mm long, 596.8 mm wide for water and 655.4 mm for steam. For this shape comparison the sheets retain 214.4 and 284.6 mm thickness. The interior rises 167 mm beyond a 22 mm straight rim. The exterior is a separate curved profile with 44.4 and 73.7 mm nominal crown allowances. Thickness varies toward the common walls. These dimensions are visual assumptions with no pressure qualification. Branch piping, inspection fittings and replacement supports are omitted.

The builder verifies the individual end coordinates, through holes, corner openings, crown depths and webs. It checks intersections between representative pairs of lower profiles below the straight bundle. The red overlay in scene 06 shows original supports. Gussets, caps and lugs interfere at each station. The feedwater crowns clear the outriggers by 77.2 mm and the steam crowns overlap them by 22.3 mm. The other views omit the conflicting transverse members. The assembly is an envelope study and has no verified support path.

Run from the repository root using Blender 5.2 and the checked-in D-095 file.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_sg_domes.py
```
