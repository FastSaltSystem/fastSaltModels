# Steam generator transverse supports

The [square exhaust study](sg-square-exhaust.md) supplies the gallery, six generators and underfloor inlets. This separate Blender draft retains the original sheet heights, duct sizes and gallery footprint. Open `outputs/sg-braced-base/WISTR-braced-base.blend` or the adjoining `index.html`.

1. Cross section through the base, feedwater left and steam right.
2. Four frames with the manifolds hidden.
3. View from below the assembled supports.
4. Steam tube-sheet bearings in the narrow central gap.
5. Open dampers and beams with the manifolds hidden.

The Gallery and Detail scenes retain the wider context. The previous airflow arrows are schematic and do not account for these new obstructions.

At each of the 50 post stations per unit, two teal outriggers run from the center post to the existing side webs. Their end shoes land on the side sole plates. Orange gussets follow both manifold profiles on each side with a nominal 6 mm offset. Gold lugs at the inner, intermediate and outer edges illustrate how the sheets could bear on the post pads, the intermediate caps and the side rails. Colors identify parts only.

The modeled beams are 70 mm deep and 48 mm wide, leaving 394.8 mm between adjacent beams at the 442.8 mm pitch. The steam manifold bottom clears the beam top by 14.2 mm. The side anchor heads show locations only. Check thermal motion, attachment to the pressure boundary, anchor embedment, strength, lateral stability, seismic response and airflow separately.

The builder tests a repeat against the four manifold shells and center-post hardware. The saved-file check compares 300 station positions with the side webs, checks bearing and blade elevations, and verifies the five views. These are cold geometry checks.

## Rebuild

Build the square exhaust model first. Run from the repository root using Blender 5.2.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_bracing.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-braced-base/WISTR-braced-base.blend --python scripts/check_sg_bracing.py
```
