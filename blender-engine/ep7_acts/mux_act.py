"""Mixes non-verbal Chapapa/Ligabka slapstick audio for an ep7-giant-obby Act and muxes into actN_muxed.mp4."""
import importlib.util
import json
import os
import sys
import types

ROOT = r'E:\Манйкрафт Анимации Майзен'
ACTS_OUT = os.path.join(ROOT, 'series', 'ep7-giant-obby', 'render', 'blender_acts')


def _load_audio():
    pkg = types.ModuleType('blender_engine')
    pkg.__path__ = [os.path.join(ROOT, 'blender-engine')]
    sys.modules['blender_engine'] = pkg
    for mod in ('__init__', 'sfx_synth', 'audio'):
        name = 'blender_engine' if mod == '__init__' else f'blender_engine.{mod}'
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'blender-engine', f'{mod}.py'))
        m = importlib.util.module_from_spec(spec)
        if mod == '__init__':
            m.__path__ = pkg.__path__
        sys.modules[name] = m
        spec.loader.exec_module(m)
    return sys.modules['blender_engine.audio']


def mux_act(act_name):
    audio = _load_audio()
    meta = json.load(open(os.path.join(ACTS_OUT, f'{act_name}_meta.json'), encoding='utf-8'))
    vid = os.path.join(ACTS_OUT, f'{act_name}_video.mp4')
    wav = os.path.join(ACTS_OUT, f'{act_name}_audio.wav')
    out = os.path.join(ACTS_OUT, f'{act_name}_muxed.mp4')
    audio.mix_audio(meta['seconds'], meta['music'], meta['sfx'], wav)
    audio.mux_video_audio(vid, wav, out)
    print('MUXED_OK:', out)
    return out


if __name__ == '__main__':
    mux_act(sys.argv[1])
