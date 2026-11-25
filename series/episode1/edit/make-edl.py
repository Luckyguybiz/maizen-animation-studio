"""Первый лист монтажа эпизода 1 из сданного черновика (Монтажёр, 25.11.2026): клип на каждую сцену черновика по его
плану, паузы в планах сжаты (tighten), музыка по расписанию film.py (те же треки, смена на первой сцене куска),
звук из дорожек движка (render-blocky --stems, MONTAGE 4.0). Дальше лист правится руками по монтажному листу.

    python series/episode1/edit/make-edl.py [--no-tighten]

Читает render/film-draft.shown.json (план, по которому нарисован film-draft.mp4) и замораживает его копией
edit/source-plan.json: черновик может перерисоваться, а лист монтажа ссылается на свой план.
Пишет edit/edl.json (старый сохраняется рядом как edl.<время>.json).
"""
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EP))
R = lambda p: os.path.relpath(p, ROOT).replace(os.sep, '/')

shown = os.path.join(EP, 'render', 'film-draft.shown.json')
video = os.path.join(EP, 'render', 'film-draft.mp4')
plan = json.load(open(shown, encoding='utf-8'))
frozen = os.path.join(HERE, 'source-plan.json')
shutil.copyfile(shown, frozen)
stems = os.path.join(EP, 'render', 'stems-draft')
tighten = None if '--no-tighten' in sys.argv else {'min': 0.8, 'before': 0.25, 'after': 0.45}

clips = []
for sc in plan['_scenes']:
    c = {'src': 'draft', 'in': round(sc['t0'], 4), 'out': round(sc['t1'], 4), 'note': f'{sc["id"]}: {sc.get("title") or ""}'.strip()}
    if tighten:
        c['tighten'] = tighten
    clips.append(c)
index = {sc['id']: i + 1 for i, sc in enumerate(plan['_scenes'])}
music = []
for m in plan.get('_music', []):
    first = m['scenes'][0] if m.get('scenes') else None
    if first in index:
        music.append({'clip': index[first], 'track': m['track'], 'from': 0, 'gain': -11, 'note': f'{m.get("mood", "")}: {", ".join(m["scenes"])}'})
edl = {
    'film': 'episode1',
    'name': 'episode1-montage',
    'fps': plan.get('fps', 30),
    'size': [1920, 1080],
    '_about': f'Сгенерирован make-edl.py {time.strftime("%d.%m.%Y %H:%M")} из film-draft.shown.json: клип на сцену, паузы сжаты, музыка по расписанию film.py. Правки монтажного листа вносятся сюда руками.',
    'sources': {'draft': {'video': R(video), 'plan': R(frozen),
                          'stems': {'voices': R(os.path.join(stems, 'stems-run.voices.wav')), 'cues': R(os.path.join(stems, 'stems-run.cues.wav'))}}},
    'clips': clips,
    'music': music,
    'duck': 8,
    'lufs': -14,
}
out = os.path.join(HERE, 'edl.json')
if os.path.exists(out):
    shutil.copyfile(out, os.path.join(HERE, f'edl.{time.strftime("%Y%m%d-%H%M")}.json'))
json.dump(edl, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(f'лист: {out}, клипов {len(clips)}, кусков музыки {len(music)}; дорожки движка ждутся в {stems}')
