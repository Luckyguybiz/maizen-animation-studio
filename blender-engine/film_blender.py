"""Inside Blender: play the sancho states of a plan and draw the frames (blender_plan.py runs it).

  blender -b --factory-startup -P film_blender.py -- <states dir> <bodies.json> <lib> <cache dir> <frames dir> [--frames 1-120 | --every N]
"""
import importlib.util
import os
import sys
import time
import types

ENGINE = os.path.dirname(os.path.abspath(__file__))
MODS = ('__init__', 'render_setup', 'world', 'rig', 'anim', 'stage', 'motion', 'sancho_cast', 'sancho_world', 'light_standard', 'sancho_light', 'sancho_film')


def load():
    pkg = types.ModuleType('blender_engine')
    pkg.__path__ = [ENGINE]
    sys.modules['blender_engine'] = pkg
    for mod in MODS:
        name = 'blender_engine' if mod == '__init__' else f'blender_engine.{mod}'
        spec = importlib.util.spec_from_file_location(name, os.path.join(ENGINE, f'{mod}.py'))
        m = importlib.util.module_from_spec(spec)
        if mod == '__init__':
            m.__path__ = pkg.__path__
        sys.modules[name] = m
        spec.loader.exec_module(m)
    return sys.modules['blender_engine.sancho_film']


a = sys.argv[sys.argv.index('--') + 1:]
states, bodies, lib, cache, out = a[:5]
sel = None
if '--frames' in a:
    x, y = a[a.index('--frames') + 1].split('-')
    sel = set(range(int(x) - 1, int(y)))            # 1-based frames of the video -> the states' 0-based
t0 = time.time()
film = load()
import bpy  # noqa: E402
step = int(a[a.index('--every') + 1]) if '--every' in a else 1
# a scene with the new light that goes from day to sunset is built and drawn once for each light; any other scene is one part
for i, part in enumerate([sel] if sel else sys.modules['blender_engine.sancho_light'].parts(states, lib)):
    if i:
        t0, film = time.time(), load()       # (fresh modules: the kept materials of the part before are gone with its scene)
    scene, fr = film.build(states, bodies, lib, cache, frames=part)
    t1 = time.time()
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.compression = 15
    n = 0
    if step == 1:                            # one render job keeps the engine warm between frames
        scene.frame_start, scene.frame_end, scene.frame_step = fr[0], fr[-1], 1
        scene.render.filepath = os.path.join(out, 'f_####')
        scene.render.use_file_extension = True
        # (a run after a hang, blender_plan.watched: the frames drawn before stay and are not drawn again)
        scene.render.use_overwrite = os.environ.get('KEEP_FRAMES') != '1'
        bpy.ops.render.render(animation=True)
        n = len(fr)
    else:
        for f in fr[::step]:
            scene.frame_set(f)
            scene.render.filepath = os.path.join(out, f'f_{f:04d}.png')
            bpy.ops.render.render(write_still=True)
            n += 1
    t2 = time.time()
    print(f'TIMING build {t1 - t0:.1f}s, {n} frames {t2 - t1:.1f}s, {(t2 - t1) / max(n, 1):.2f} s/frame')
