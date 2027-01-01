# Reactor-building camera movie

A 24-second, 1280 × 720, 24 fps camera animation for presentation playback.
It starts with an elevated view of the reactor building, sweeps around its open
side, passes over the upper ring duct, and descends toward the reactor cover and
catwalk. The camera uses perspective projection and eases to rest at both ends.
There is no audio or embedded title, so it can accompany live narration.

## Files

Generated files live in the ignored `outputs/reactor-building-flythrough/` directory:

- `reactor-building-flythrough.mp4`: H.264 movie for playback or insertion into PowerPoint.
- `reactor-building-flythrough.blend`: editable scene with the animated camera selected for rendering.
- `index.html`: browser player for the local MP4.
- `movie-manifest.json`: source hash, camera waypoints and rendering settings.
- `frames/frame-0001.png` through `frame-0576.png`: rendered frames for inspection or re-encoding.

Open the MP4 in a video player, or open `index.html` in a browser. In PowerPoint,
use **Insert → Video → This Device / Movie from File** and choose the MP4.

## Reproduce or revise

This movie uses the earlier control-annex layout at the `absorber-layout` stage of the [plant build](plant-rebuild.md). It predates the D-096 gallery. Its local input is
`outputs/absorber-review/fast-salt-absorber-review.blend`.
The script leaves it untouched and saves a separate animated copy. As with other
working outputs, the source checkpoint must exist locally before running.

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --python-exit-code 1 \
  --python scripts/render_reactor_flythrough.py -- --phase all
```

The script also accepts `--phase build`, `preview`, `render`, or `encode`.
For an interrupted frame render, use `--phase render --start N`, then `--phase encode`.
Edit `KEYS` in the script to change the camera position and point of interest.
The scene contains a camera keyframe at every frame so it can also be played
and adjusted directly in Blender.

## Scope

This is a camera and presentation change. Equipment meshes, dimensions, routes,
and model operating states are retained from the checkpoint. Existing cutaway
visibility is retained; still-image text annotations are hidden for the movie.
Camera movement through the open architectural cutaway is a presentation view,
not a proposed physical access route. This does not add engineering validation.
