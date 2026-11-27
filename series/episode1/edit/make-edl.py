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


# Крючок вместо тизера s00 (заметка владельца №328, 28.11.2026: «вначале нужно вообще из ДВГ монтаж… больше эмоций…
# это же хук должен быть, прям хук»): ~18 с быстрых кусков из лучших мест всего фильма. Реплика берётся целиком (от
# начала дубля до конца голоса, голос не ускоряется и не режется, C2); вспышка («flash»: с от начала реплики, длина)
# это картинка плана без его голоса (звуки игры остаются). В конце вопрос-обрыв, затем резко начало истории (s01)
HOOK = [
    ('s00', 'SISB', 'I DO!'),
    ('s00', 'JJ', 'NOOOOO!'),
    ('scene3', 'SIS', 'Mwah!'),
    ('scene3', 'MIKS', 'Wha-?!'),
    ('s14', 'MIKC', 'I am in LOVE.', {'flash': 0.3, 'dur': 0.6}),
    ('s17c', 'MIKC', 'My queen!'),
    ('s08b', 'JJ', 'AAAH!'),
    ('s31', 'SISB', 'Take THIS!'),
    ('s32', 'SISB', 'MMPH!'),
    ('s17c', 'JJ', 'BOOOO!'),
    ('s17c', 'MIKC', 'AAAAAH!'),
    # обрыв (слово владельца 28.11: «My own sister wants to marry me… вот это прям реплика в хуке»): картинка плана JJ
    # из s00 без его голоса, поверх новая реплика монтажа (edit/voice-add.json, m_ep1_hook_marry)
    ('s00', 'JJ', 'My own SISTER?! Mikey, HELP!', {'say': 'm_ep1_hook_marry'}),
    ('s00', 'JJ', 'But how did it come to THIS?'),
]
HOOK_MUSIC = ('Scheming Weasel faster', 8.0, -9)   # трек крючка с сильного места (не повторяет треки глав)
# перебивки крючка: поверх длинной реплики (номер в HOOK, с от её начала) на 0.5 с картинка другого места фильма: смена
# картинки каждые 0.4-0.8 с без реза голоса (кадры выбраны по листу кадров 28.11)
HOOK_INSERTS = [
    (1, 0.5, 1118.0, 0.5, 'невеста с сердечками в глазах, JJ в ужасе (s28)'),
    (11, 0.9, 189.3, 0.5, 'сестра с кольцом и сердечками (s06)'),
    (11, 2.0, 1205.0, 0.5, 'злая невеста с чарами (s31)'),
    (12, 0.6, 1269.0, 0.5, 'невеста оглушена тортом (s32)'),
]


def hook_clips(plan):
    """куски крючка по HOOK: источник draft, вход и выход по реплике плана"""
    import importlib.util
    spec = importlib.util.spec_from_file_location('cut', os.path.join(ROOT, 'series', 'tools', 'cut.py'))
    cut = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cut)
    scenes = {sc['id']: sc for sc in plan['_scenes']}
    out = []
    for item in HOOK:
        sid, who, text = item[:3]
        opt = item[3] if len(item) > 3 else {}
        sc = scenes[sid]
        ln = next((l for l in plan['lines'] if l['who'] == who and l['text'] == text and sc['t0'] <= l['t'] < sc['t1']), None)
        if not ln:
            raise SystemExit(f'крючок: нет реплики {who} «{text}» в сцене {sid}')
        z = {'_zoom': True} if len(out) % 2 == 1 else {}   # каждый второй кусок с наездом ×1.1: рывок камеры на склейке
        if opt.get('say'):
            x = next(v for v in json.load(open(os.path.join(HERE, 'voice-add.json'), encoding='utf-8')) if v['id'] == opt['say'])
            import wave
            with wave.open(x['take']) as w:
                sec = w.getnframes() / w.getframerate()
            out.append({'src': 'draft', 'in': round(ln['t'] - 0.06, 3), 'out': round(ln['t'] + sec + 0.25, 3), 'mute': True, 'cut_line': True,
                        'say': {'take': x['take'], 'at': 0.06}, **z, 'note': f'крючок s00: {sid} {who}: «{x["text"]}» (реплика монтажа)'})
            continue
        if opt.get('flash') is not None:
            a0 = ln['t'] + opt['flash']
            out.append({'src': 'draft', 'in': round(a0, 3), 'out': round(a0 + opt['dur'], 3), 'mute': True, 'cut_line': True, **z,
                        'note': f'крючок s00: вспышка {sid} {who} «{text}» без голоса'})
        else:
            out.append({'src': 'draft', 'in': round(ln['t'] - 0.06, 3), 'out': round(cut.voiced_end(ln) + 0.08, 3), 'cut_line': True, **z,
                        'note': f'крючок s00: {sid} {who}: {text}'})
    return out


def hook_inserts(plan):
    """перебивки картинкой поверх реплик крючка (HOOK_INSERTS), формат "inserts" листа cut.py"""
    scenes = {sc['id']: sc for sc in plan['_scenes']}
    out = []
    for n, off, at, dur, why in HOOK_INSERTS:
        sid, who, text = HOOK[n][:3]
        sc = scenes[sid]
        ln = next(l for l in plan['lines'] if l['who'] == who and l['text'] == text and sc['t0'] <= l['t'] < sc['t1'])
        out.append({'over': {'src': 'draft', 't': round(ln['t'] + off, 3)}, 'src': 'draft', 'in': at, 'out': round(at + dur, 3),
                    'note': f'крючок: {why} поверх «{text}»'})
    return out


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
    for sc in plan['_scenes']:
        if sc['id'] == 's00' and HOOK:   # тизер заменён крючком
            index['s00'] = len(clips) + 1
            clips += hook_clips(plan)
            continue
        c = {'src': 'draft', 'in': round(sc['t0'], 4), 'out': round(sc['t1'], 4), 'note': f'{sc["id"]}: {sc.get("title") or ""}'.strip()}
        if tighten:
            c['tighten'] = tighten
        clips.append(c)
        index[sc['id']] = len(clips)
    ch = chapters()
    if len(ch) < max(n for n, _, _ in MUSIC):
        raise SystemExit(f'в META.md глав {len(ch)}, а музыка расписана до главы {max(n for n, _, _ in MUSIC)}')
    music = []
    for n, track, why in MUSIC:
        title, scenes = ch[n - 1]
        if scenes[0] not in index:
            raise SystemExit(f'глава {n} «{title}»: сцены {scenes[0]} нет в плане')
        if n == 1 and HOOK:   # крючок: свой трек с сильного места, трек первой главы начинается с истории (s01)
            music.append({'clip': 1, 'track': HOOK_MUSIC[0], 'from': HOOK_MUSIC[1], 'gain': HOOK_MUSIC[2], 'note': 'крючок (заметка владельца №328)'})
            music.append({'clip': index['s01'], 'track': track, 'from': 0, 'gain': -11, 'note': f'глава {n} «{title}», история: {why}'})
            continue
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
        'inserts': hook_inserts(plan) if HOOK else [],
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
