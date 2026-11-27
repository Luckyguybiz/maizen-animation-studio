"""Лист монтажа эпизода 1 из сданного черновика (Монтажёр, 25.11.2026; 27.11.2026 по правилам пляжа).

    python series/episode1/edit/make-edl.py [--plan render/film-draft.shown.json] [--video render/film-draft.mp4]
                                            [--stems render/stems-draft] [--no-tighten]

Клип на каждую сцену плана (56 сцен), у каждого "tighten": все правила монтажа пляжа работают сами (cut.py: хвосты
по голосу дубля и по картинке, немые реакции 0.7 с, немые повторы и немая каша между репликами убираются, наезд ×1.1
на стоящую картинку под репликой, реплики монтажа edit/voice-add.json). План замораживается копией edit/source-plan.json:
черновик может перерисоваться, а лист ссылается на свой план. После одобрения и финала: --plan и --video финала.

Музыка по главам (владелец 27.11 по пляжу: «резко меняется музыка… все органично, это же один видос»): главы из
publish/META.md (таблица «Время | Глава | Сцены»), трек меняется только на границе главы, 9 треков без повторов
(MUSIC ниже: глава, с которой трек начинается), скрещивание 2.5 с по центру склейки ("music_xfade", "music_center").
Трек короче своего куска cut.py называет (пошёл бы по кругу).

Звук из дорожек движка (у эпизода 1 шаги считает движок, audio.steps): render-blocky --stems по плану финала,
MONTAGE.md, «Звук эпизода 1 в монтаже». Пишет edit/edl.json (старый сохраняется рядом как edl.<время>.json).
"""
import json
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EP))
R = lambda p: os.path.relpath(p, ROOT).replace(os.sep, '/')

# трек с главы (номер главы в META.md с 1) до следующей записи; выбраны по настроению и так, чтобы трек был длиннее
# своего куска монтажа с запасом около 15% на удлинение после голосов v4 (замер по листу 27.11: 18:37.6 по черновику)
MUSIC = [
    (1, 'Sneaky Snitch', 'тизер, ночь: книга заклинаний'),
    (3, 'Quirky Dog', 'весь город знает, заклинание мимо'),
    (5, 'Run Amok', 'прятки и погоня'),
    (6, 'Marty Gots a Plan', 'телохранитель Майки'),
    (7, 'Hyperfun', 'Майки очарован, ловушка с тортом'),
    (9, 'Life of Riley', 'поиск лекарства, зелье'),
    (11, 'Canon in D Major', 'свадьба'),
    (12, 'Pixel Peeker Polka - faster', 'сорвать свадьбу, торт в лицо'),
    (14, 'Merry Go', 'праздник, ещё одно письмо'),
]

# J-склейки (координатор 28.11 к заметке владельца №327, «летучая мышь как-то медленно прилетает»): кусок с началом t
# источника показывает картинку на lead позже (мышь уже близко), а его звук («Whoa!» JJ) идёт на lead раньше поверх
# прошлого куска
JCUT = [{'src': 'draft', 't': 56.23, 'lead': 0.6, 'why': 's02 пл.30: прилёт мыши с письмом, «Whoa!» JJ'}]


def chapters():
    """[(название, [сцены])] из таблицы глав publish/META.md"""
    out = []
    for line in open(os.path.join(EP, 'publish', 'META.md'), encoding='utf-8'):
        m = re.match(r'\|\s*\d+:\d\d\s*\|\s*(.+?)\s*\|\s*(s\w+|scene\w+)(.*)\|', line)
        if m:
            scenes = [x.strip() for x in (m.group(2) + m.group(3)).split(',') if x.strip()]
            out.append((m.group(1), scenes))
    return out


def main():
    a = sys.argv[1:]
    arg = lambda k, d: os.path.join(EP, a[a.index(k) + 1]) if k in a else os.path.join(EP, d)
    shown, video, stems = arg('--plan', 'render/film-draft.shown.json'), arg('--video', 'render/film-draft.mp4'), arg('--stems', 'render/stems-draft')
    plan = json.load(open(shown, encoding='utf-8'))
    frozen = os.path.join(HERE, 'source-plan.json')
    shutil.copyfile(shown, frozen)
    tighten = None if '--no-tighten' in a else {'min': 0.8, 'before': 0.25, 'after': 0.45}
    clips, index = [], {}
    for i, sc in enumerate(plan['_scenes']):
        c = {'src': 'draft', 'in': round(sc['t0'], 4), 'out': round(sc['t1'], 4), 'note': f'{sc["id"]}: {sc.get("title") or ""}'.strip()}
        if tighten:
            c['tighten'] = tighten
        clips.append(c)
        index[sc['id']] = i + 1
    ch = chapters()
    if len(ch) < max(n for n, _, _ in MUSIC):
        raise SystemExit(f'в META.md глав {len(ch)}, а музыка расписана до главы {max(n for n, _, _ in MUSIC)}')
    music = []
    for n, track, why in MUSIC:
        title, scenes = ch[n - 1]
        if scenes[0] not in index:
            raise SystemExit(f'глава {n} «{title}»: сцены {scenes[0]} нет в плане')
        music.append({'clip': index[scenes[0]], 'track': track, 'from': 0, 'gain': -11, 'note': f'глава {n} «{title}»: {why}'})
    edl = {
        'film': 'episode1',
        'name': 'episode1-montage',
        'fps': plan.get('fps', 30),
        'size': [1920, 1080],
        '_about': f'Сгенерирован make-edl.py {time.strftime("%d.%m.%Y %H:%M")} из {R(shown)}: клип на сцену, правила монтажа '
                  f'пляжа (tighten), музыка по главам META.md. Правки монтажного листа вносятся сюда руками или в make-edl.py.',
        'sources': {'draft': {'video': R(video), 'plan': R(frozen),
                              'stems': {'voices': R(os.path.join(stems, 'stems-run.voices.wav')), 'cues': R(os.path.join(stems, 'stems-run.cues.wav'))}}},
        'clips': clips,
        'music': music,
        'jcut': JCUT,
        'music_xfade': 2.5,
        'music_center': True,
        'duck': 8,
        'lufs': -14,
    }
    out = os.path.join(HERE, 'edl.json')
    if os.path.exists(out):
        shutil.copyfile(out, os.path.join(HERE, f'edl.{time.strftime("%Y%m%d-%H%M")}.json'))
    json.dump(edl, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'лист: {R(out)}, клипов {len(clips)}, глав {len(ch)}, треков {len(music)}; дорожки движка ждутся в {R(stems)}')


if __name__ == '__main__':
    main()
