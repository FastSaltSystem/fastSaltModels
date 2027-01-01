"""Render a camera-only reactor-building movie from the saved site model.

Run from the repository root with Blender --background --python-exit-code 1
--python scripts/render_reactor_flythrough.py -- --phase all
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'outputs/absorber-review/fast-salt-absorber-review.blend'
OUTPUT = ROOT / 'outputs/reactor-building-flythrough'
FPS, FRAMES = 24, 576
# frame, camera position, point of interest; all positions in model metres.
KEYS = [
    (1, (36, -55, 48), (0, 0, -1)),
    (145, (0, -43, 42), (0, 0, -1)),
    (289, (-23, -25, 40), (0, 0, -1)),
    (433, (-11, -14, 24), (0, 0, -2)),
    (576, (-8, -10, 5), (0, 0, -2)),
]


def sample(frame, component):
    """C1-continuous Hermite path, with zero speed at the endpoints."""
    for k in range(len(KEYS)-1):
        if frame <= KEYS[k+1][0]:
            break
    a, b = KEYS[k], KEYS[k+1]
    dt = b[0]-a[0]
    u = (frame-a[0])/dt
    p, q = Vector(a[component]), Vector(b[component])
    m0 = Vector((0, 0, 0)) if k == 0 else (q-Vector(KEYS[k-1][component]))/(b[0]-KEYS[k-1][0])*dt
    m1 = Vector((0, 0, 0)) if k+1 == len(KEYS)-1 else (Vector(KEYS[k+2][component])-p)/(KEYS[k+2][0]-a[0])*dt
    return (2*u**3-3*u*u+1)*p + (u**3-2*u*u+u)*m0 + (-2*u**3+3*u*u)*q + (u**3-u*u)*m1


def build():
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
    s = bpy.context.scene
    # Retain the source's architectural cutaway and all equipment geometry.
    labels = []
    for ob in s.objects:
        if ob.type == 'FONT':
            ob.hide_render = True
            labels.append(ob.name)
    data = bpy.data.cameras.new('Reactor building flythrough')
    cam = bpy.data.objects.new('Reactor building flythrough', data)
    s.collection.objects.link(cam)
    s.camera = cam
    data.type = 'PERSP'
    data.lens = 32
    data.clip_start, data.clip_end = .12, 600
    cam.rotation_mode = 'QUATERNION'
    for f in range(1, FRAMES+1):
        cam.location = sample(f, 1)
        cam.rotation_quaternion = (sample(f, 2)-cam.location).to_track_quat('-Z', 'Y')
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_quaternion', frame=f)
    s.frame_start, s.frame_end, s.render.fps = 1, FRAMES, FPS
    s.render.engine = 'BLENDER_EEVEE'
    s.eevee.taa_render_samples = 16
    s.render.resolution_x, s.render.resolution_y = 1280, 720
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGB'
    s.render.image_settings.compression = 15
    s.render.film_transparent = False
    s.render.use_file_extension = True
    s.render.use_persistent_data = True
    s.render.filepath = str(OUTPUT / 'frames/frame-')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
                area.spaces.active.overlay.show_overlays = False
    s.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT/'reactor-building-flythrough.blend'))
    report = {
        'source': str(SOURCE.relative_to(ROOT)),
        'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'fps': FPS, 'frames': FRAMES, 'seconds': FRAMES/FPS,
        'resolution': [1280, 720], 'camera_lens_mm': 32,
        'camera_keys': KEYS, 'hidden_text_objects': labels,
        'geometry_changes': 'None. Camera animation and render settings only; original cutaway retained.',
    }
    (OUTPUT/'movie-manifest.json').write_text(json.dumps(report, indent=2)+'\n')


def render(preview=False, start=None, end=None):
    bpy.ops.wm.open_mainfile(filepath=str(OUTPUT/'reactor-building-flythrough.blend'))
    s = bpy.context.scene
    if preview:
        for f in (1, 145, 289, 433, 576):
            s.frame_set(f)
            s.render.filepath = str(OUTPUT/f'preview-{f:04}.png')
            bpy.ops.render.render(write_still=True)
    else:
        s.frame_start, s.frame_end = start or 1, end or FRAMES
        bpy.ops.render.render(animation=True)


def encode():
    # A separate empty scene avoids rendering the 3D model a second time.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = 1280, 720
    s.render.resolution_percentage = 100
    s.render.fps = FPS
    s.frame_start, s.frame_end = 1, FRAMES
    paths = [OUTPUT/f'frames/frame-{f:04}.png' for f in range(1, FRAMES+1)]
    assert all(p.is_file() for p in paths), 'Missing rendered frames'
    editor = s.sequence_editor_create()
    strip = editor.strips.new_image('Reactor building', str(paths[0]), channel=1, frame_start=1)
    for p in paths[1:]:
        strip.elements.append(p.name)
    strip.frame_final_duration = FRAMES
    # PNGs already contain the display transform: do not apply AgX again.
    s.view_settings.view_transform = 'Standard'
    s.view_settings.look = 'None'
    if hasattr(s.render.image_settings, 'media_type'):
        s.render.image_settings.media_type = 'VIDEO'
    s.render.image_settings.file_format = 'FFMPEG'
    s.render.ffmpeg.format = 'MPEG4'
    s.render.ffmpeg.codec = 'H264'
    s.render.ffmpeg.constant_rate_factor = 'HIGH'
    s.render.ffmpeg.ffmpeg_preset = 'GOOD'
    s.render.ffmpeg.audio_codec = 'NONE'
    s.render.filepath = str(OUTPUT/'reactor-building-flythrough.mp4')
    bpy.ops.render.render(animation=True)
    print('MOVIE_COMPLETE', s.render.filepath, flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--phase', choices=('all', 'build', 'preview', 'render', 'encode'), default='all')
    p.add_argument('--start', type=int)
    p.add_argument('--end', type=int)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    (OUTPUT/'frames').mkdir(parents=True, exist_ok=True)
    if a.phase in ('all', 'build'): build()
    if a.phase == 'preview': render(preview=True)
    if a.phase in ('all', 'render'): render(start=a.start, end=a.end)
    if a.phase in ('all', 'encode'): encode()

if __name__ == '__main__':
    main()
