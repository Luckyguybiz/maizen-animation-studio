# Episode 1, a rehearsal of the montage list: the same list make-edl.py writes (a clip a scene, the music by the plan's
# own schedule), built from the plan the draft on disk was drawn by, into a temp folder. Nothing is written into
# series/episode1/edit.
#   python ep1-edl-dry.py <out folder>      -> edl-neutral.json (scenes whole), edl-draft.json (pauses tightened in all scenes)
import io
import json
import os
import shutil
import sys

ROOT = 'E:/Манйкрафт Анимации Майзен/'
EP = ROOT + 'series/episode1/'
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
shown = EP + 'render/film-draft.shown.json'
plan = json.load(io.open(shown, encoding='utf-8'))
film = json.load(io.open(EP + 'render/film.json', encoding='utf-8'))
d = lambda p: sum(s['dur'] for s in p['shots'])
print(f"план показанного черновика: {len(plan['shots'])} планов, {d(plan):.1f} с, реплик {len(plan['lines'])}; film.json: {len(film['shots'])} планов, {d(film):.1f} с, реплик {len(film['lines'])}; тот же: {json.dumps(plan['shots']) == json.dumps(film['shots'])}")
frozen = os.path.join(out, 'source-plan.json').replace('\\', '/')
shutil.copyfile(shown, frozen)
stems = EP + 'render/stems-draft'
print('дорожки движка (stems):', [f for f in (os.listdir(stems) if os.path.isdir(stems) else [])][:6] or 'папки нет')
index = {sc['id']: i + 1 for i, sc in enumerate(plan['_scenes'])}
music = []
for m in plan.get('_music', []):
    first = m['scenes'][0] if m.get('scenes') else None
    if first in index:
        music.append({'clip': index[first], 'track': m['track'], 'from': 0, 'gain': -11, 'note': f"{m.get('mood', '')}: {', '.join(m['scenes'])}"})
src = {'video': 'series/episode1/render/film-draft.mp4', 'plan': os.path.relpath(frozen, ROOT).replace(os.sep, '/')}
if os.path.isdir(stems) and os.path.exists(stems + '/stems-run.voices.wav'):
    src['stems'] = {'voices': 'series/episode1/render/stems-draft/stems-run.voices.wav', 'cues': 'series/episode1/render/stems-draft/stems-run.cues.wav'}
for name, tighten in (('edl-neutral.json', None), ('edl-draft.json', {'min': 0.8, 'before': 0.25, 'after': 0.45})):
    clips = []
    for sc in plan['_scenes']:
        c = {'src': 'draft', 'in': round(sc['t0'], 4), 'out': round(sc['t1'], 4), 'note': f"{sc['id']}: {sc.get('title') or ''}".strip()}
        if tighten:
            c['tighten'] = tighten
        clips.append(c)
    edl = {'film': 'episode1', 'name': 'episode1-montage-dry', 'fps': plan.get('fps', 30), 'size': [1920, 1080],
           '_about': 'Холостой прогон инженера 27.11.2026: клип на сцену по плану показанного черновика, музыка по расписанию плана. Не лист монтажёра.',
           'sources': {'draft': src}, 'clips': clips, 'music': music, 'duck': 8, 'lufs': -14}
    json.dump(edl, io.open(os.path.join(out, name), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'{name}: клипов {len(clips)}, кусков музыки {len(music)}')
print('треки музыки:', sorted({m['track'] for m in music}))
print('файлы треков в series/sounds/music-km:', len(os.listdir(ROOT + 'series/sounds/music-km')) if os.path.isdir(ROOT + 'series/sounds/music-km') else 'папки нет')
