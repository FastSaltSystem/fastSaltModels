# Square exhaust ducts for the counterflow gallery

[Review nine views](../outputs/sg-square-exhaust/index.html) · [Open the Blender draft](../outputs/sg-square-exhaust/WISTR-square-exhaust.blend) · [Geometry checks](../outputs/sg-square-exhaust/checks.json)

The [bottom-entry arrangement](sg-counterflow-bottom.md) supplies all six generators. The [gallery study](sg-gallery-counterflow.md) supplies the wall and roof geometry, stack enclosure and three existing flues. This separate option keeps both source files.

The A, B and C exhaust ducts each have a 2.13 m square clear passage with 100 mm per face allowed for the wall, insulation and jacket. Overall width and height are 2.33 m. Each receives two hoods at the original centers and elevation. Their rectangular necks open through the bottom of the duct. The duct soffit stays at its original height. A 2.08 m tapered adapter outside the gallery reduces each opening to match the existing 2.03 m square flue. The riser lip stays 45 m above grade. The gallery openings are 2.57 m square and the stack face openings are 2.53 m square.

Scene 01 hides the crane and gallery enclosure. Scene 02 shows the stack face, 03 cuts the middle elbow along its axis and 04 shows the clear dimensions. Scene 05 looks down on the generator pairs and 06 shows 5.12 m from the highest duct detail to the parked hoist body. The suspension is drawn 350 mm shorter to retain 5 m clearance. Confirm actual hoist travel. The crane rails and roof are unchanged. Scene 07 hides the stack to expose the three wall penetrations, 08 isolates the hoods and 09 shows the exterior. Additional Detail scenes retain the original local bottom-entry illustrations.

The builder samples 108 straight segments through the six takeoffs, the ducts and the flues. It checks the new ducts, trims and adapters against the wall, stack enclosure and crane using bounding boxes. The saved-file check measures the internal passages and confirms the views. Checks apply to the draft geometry. Hood seals, support details, thermal movement, crane operation and actual flow resistance remain open.

## Rebuild

Generate the two linked source studies first. Run from the fastSaltModels root with Blender 5.2.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_square_exhaust.py
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec --python-exit-code 1 outputs/sg-square-exhaust/WISTR-square-exhaust.blend --python scripts/check_square_exhaust.py
```
