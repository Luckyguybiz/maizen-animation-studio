"""Loads blender-engine as a package inside Blender, and the paths of the test minute."""
import importlib.util
import os
import sys
import types

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(ROOT, 'series', 'test-motion', 'lib')
MODS = ('__init__', 'render_setup', 'world', 'rig', 'anim', 'stage', 'motion', 'sancho_cast', 'sancho_world')


def load_engine():
    if 'blender_engine' in sys.modules:
        return sys.modules['blender_engine']
    pkg = types.ModuleType('blender_engine')
    pkg.__path__ = [os.path.join(ROOT, 'blender-engine')]
    sys.modules['blender_engine'] = pkg
    for mod in MODS:
        name = 'blender_engine' if mod == '__init__' else f'blender_engine.{mod}'
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'blender-engine', f'{mod}.py'))
        m = importlib.util.module_from_spec(spec)
        if mod == '__init__':
            m.__path__ = pkg.__path__
        sys.modules[name] = m
        spec.loader.exec_module(m)
    return sys.modules['blender_engine']
