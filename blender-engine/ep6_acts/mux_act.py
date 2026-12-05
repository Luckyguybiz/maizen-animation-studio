"""Mixes non-verbal Ligabka slapstick audio for an Act and muxes into actN_muxed.mp4 (or stitches preview sheets)."""
import importlib.util
import json
import os
import sys
import types
from PIL import Image, ImageDraw

ROOT = r'E:\Манйкрафт Анимации Майзен'
ACTS_OUT = os.path.join(ROOT, 'series', 'ep6-prison', 'render', 'blender_acts')


def _load_audio():
    pkg = types.ModuleType('blender_engine')
    pkg.__path__ = [os.path.join(ROOT, 'blender-engine')]
    sys.modules['blender_engine'] = pkg
    for mod in ('__init__', 'audio'):
        name = 'blender_engine' if mod == '__init__' else f'blender_engine.{mod}'
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, 'blender-engine', f'{mod}.py'))
        m = importlib.util.module_from_spec(spec)
        if mod == '__init__':
            m.__path__ = pkg.__path__
        sys.modules[name] = m
        spec.loader.exec_module(m)
    return sys.modules['blender_engine.audio']


def stitch_preview(act_name):
    tmp_dir = os.path.join(ACTS_OUT, f'_prev_{act_name}')
    items = json.load(open(os.path.join(tmp_dir, 'index.json'), encoding='utf-8'))
    tw, th, cols = 480, 270, 4
    outs = []
    for page, chunk in enumerate([items[i:i + 20] for i in range(0, len(items), 20)], 1):
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * tw, rows * th), (16, 16, 20))
        draw = ImageDraw.Draw(sheet)
        for i, it in enumerate(chunk):
            im = Image.open(it['fp']).convert('RGB').resize((tw, th), Image.Resampling.LANCZOS)
            r, c = divmod(i, cols)
            sheet.paste(im, (c * tw, r * th))
            draw.rectangle([c * tw, r * th, c * tw + 230, r * th + 20], fill=(0, 0, 0))
            draw.text((c * tw + 6, r * th + 4), it['lbl'], fill=(255, 240, 100))
        out_p = os.path.join(ACTS_OUT, f'{act_name}_audit_{page}.jpg')
        sheet.save(out_p, quality=90)
        outs.append(out_p)
        print('AUDIT_SHEET:', out_p)
    return outs


def mux_act(act_name):
    audio = _load_audio()
    meta = json.load(open(os.path.join(ACTS_OUT, f'{act_name}_meta.json'), encoding='utf-8'))
    vid = os.path.join(ACTS_OUT, f'{act_name}_video.mp4')
    wav = os.path.join(ACTS_OUT, f'{act_name}_audio.wav')
    out = os.path.join(ACTS_OUT, f'{act_name}_muxed.mp4')
    sfx = list(meta['sfx'])
    voices = []
    ambient_beds = []
    manifest_p = os.path.join(ROOT, 'series', 'ep6-prison', 'voices', 'ep6_dialogue_manifest.json')
    if os.path.exists(manifest_p):
        man = json.load(open(manifest_p, encoding='utf-8')).get(act_name, {})
        voices = man.get('voices', [])
        ambient_beds = man.get('ambient_beds', [])
        for ev in man.get('extra_foley', []):
            sfx.append(tuple(ev))
    audio.mix_audio(meta['seconds'], meta['music'], sfx, wav, voice_events=voices, ambient_beds=ambient_beds)
    audio.mux_video_audio(vid, wav, out)
    print('MUXED_OK:', out)
    return out


if __name__ == '__main__':
    mode = sys.argv[1]
    act = sys.argv[2]
    if mode == 'stitch':
        stitch_preview(act)
    elif mode == 'mux':
        mux_act(act)
