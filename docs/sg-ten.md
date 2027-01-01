# Ten-module steam generator and cross-row bracing

For the preferred assembly use [the standalone D-096 generator](sg-bank-d096.md) and the `bank` target. This earlier `ten` study retains the cross-row frames and panel layouts used during gallery construction.

[Blender model](../outputs/sg-ten/WISTR-ten-module.blend) · [Ten views](../outputs/sg-ten/index.html) · [Geometry checks](../outputs/sg-ten/checks.json)

Start with scene 10. The front half of the joint is exposed so you can follow the gold tabs from the center posts to the dark side rails and the teal struts across the aisle. Scene 03 enlarges one splice. Scene 01 shows one complete bank, 02 its posts, 04 two generators, 05 their frames, 06 the section through the center joint and 07 the side panels. Scene 08 repeats the frames across six rows. Scene 09 looks up at the inspection plugs.

## Layout assumptions

Ten copies of the [five-section module](sg-five.md) on a 2.360 m pitch give 50 sections. The rails span 23.594 m. The module end envelopes are 66 mm apart. Each generator retains 6,300 water U-tubes, 7,200 salt tubes, 3,200 air tubes, 50 box posts and 40 downward inspection plugs. Common piping, foundations and the gallery shell are outside this study. The current gallery model is unchanged.

- Short links join the five posts within each module at local elevations 3.80, 7.85 and 11.25 m. Two tabs at each joint connect the adjoining end posts to the side rails. The rails stop at the module edges and bolt together through splice plates.
- At the seams after modules 2, 5 and 8, struts extend through fixed strips between the insulation panels. Bolted flanges sit outside the panels. Two diagonals between the three struts form a removable frame in each transverse plane.
- Row centers are 6.40 m apart. The lower side envelopes leave a 1.20 m aisle. The six-row study repeats three frames in each of five gaps. All member sizes and joint details are illustrative.

## Checks and open questions

The builder samples the straight tube meshes at the tie elevations and checks one repeating module against the ties using bounding boxes for supports and fittings. The tab roots have 11.5 mm lateral clearance to the tube envelope. The crossheads have 24.5 mm longitudinal clearance to the nearest straight tubes. The rails clear the bands by 102.2 mm. A separate check compares a frame with the side panel envelopes. Each stub has 37.5 mm on each side and 49 mm above and below in its opening.

These checks cover nominal stationary geometry. Confirm relative thermal movement between hot and idle rows, load paths into the foundations, joint and brace strength, seismic response, panel removal and tool travel before selecting fixed or sliding joints. The model does not establish that a loaded brace can be removed.

## Rebuild

Run from the fastSaltModels root in Blender 5.2 after building the [five-section model](sg-five.md). The script reads its saved model and checks, then writes a separate self-contained file in the ignored outputs/sg-ten directory.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/build_sg_ten.py
```
