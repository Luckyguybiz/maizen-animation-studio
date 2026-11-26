"""Episode 1 as one plan of the engine: every scene of series/episode1/episode.json one after another, so the engine
checks the standard of the film as a whole (the place shown first, the faces, the speech, the music and its air) and
draws it in one run: one picture, one mix of the sound at -14 LUFS, the shots kept in its cache between runs.

    python series/tools/film.py [--size 3840x2160]      ->  series/episode1/render/film.json
    python series/tools/film.py --where 812             (which scene and shot of the scene a shot of the film is)

The three hand-made scenes (series/scenes/scene1..3) are timed for lines of a guessed length: their takes are laid in
at their own speed (the voice is never sped up, the owner's rule), and where a take is longer than the room its line
had, the shot it is said in is held longer and all that follows waits. A snore longer than its room is cut with a fade.

The music: a track of a mood (noteblock-music.py) a piece, a piece from 45 to 90 s (the engine's music norm; the first
and the last may be shorter), changed only at the cut between two scenes; where it changes and at the end of the film
the last shot of the scene before is held so that 1.6 s go without speech (the norm of air: the change is heard).
"""
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
EP = os.path.join(SERIES, 'episode1')
WORK = os.path.join(EP, 'render')
SND = os.path.join(SERIES, 'sounds').replace('\\', '/')
# the folder of the voice takes: E:/ai-voice/work on the Windows PC; on another machine the folder copied there, named by
# STUDIO_VOICE_DIR (the variable the studio reads too: studio/lib/common.mjs, VOICE_WORK)
VOICE_ROOT = (os.environ.get('STUDIO_VOICE_DIR') or 'E:/ai-voice/work').replace('\\', '/').rstrip('/')
VOICE_DIR = f'{VOICE_ROOT}/ep1'
FIT = f'{VOICE_DIR}/fit'
# the music: Kevin MacLeod's tracks of the owner's library (fetch-music.py), a new track about every minute (the owner,
# 24.11.2026: «музыка должна меняться каждую минуту»); every piece is brought to one loudness (audio.level, LUFS before
# the master gain), the tracks themselves differ by 20 dB
MUSIC_GAIN = 0
MUSIC_LEVEL = -40
PIECE_MIN, PIECE_MAX, PIECE_AIM = 45.0, 80.0, 60.0
AIR = 1.6

sys.path.insert(0, HERE)
from assemble import MOOD  # noqa: E402

FILM_ACCEPT = [
    {'gap': 'air@255', 'why': 'смена музыки рядом с речью: паузу у смены выставит монтажёр при подгонке под дубли'},
    {'gap': 'air@645', 'why': 'смена музыки рядом с речью: паузу у смены выставит монтажёр при подгонке под дубли'},
    {'gap': 'air@181', 'why': 'смена музыки рядом с речью: паузу у смены выставит монтажёр при подгонке под дубли (длины реплик сейчас расчётные)'},
    {'gap': 'air@307', 'why': 'смена музыки рядом с речью: паузу у смены выставит монтажёр при подгонке под дубли (длины реплик сейчас расчётные)'},
    {'gap': 'air@648', 'why': 'смена музыки рядом с речью: паузу у смены выставит монтажёр при подгонке под дубли (длины реплик сейчас расчётные)'},
    {'gap': 'establishing@1', 'why': 'решение владельца (#130): фильм открывается крупным планом невесты «I DO!» как хуком, общий вид площади идёт вторым планом'},
    {'gap': 'silence@23', 'why': 'сестра колдует сердцами без слов: звук заклинания и сердца, действие всё время в кадре'},
    {'gap': 'face art mikey_charmed', 'why': 'замечание к лицу sick (зелень на 79% кожи вместо 80%): очарованный Майки в эпизоде больным не бывает, лицо не показывается'},
    {'gap': 'still JJP', 'why': 'JJ в пижаме почти всё своё время спит в кровати: неподвижность сна, дышит и храпит'},
    {'gap': 'still PRI', 'why': 'священник стоит у алтаря и ведёт обряд: покой по роли (11% при норме 10%), живут голова, руки и речь'},
    {'gap': 'face art mikey_suit', 'why': 'замечание к лицу sick (зелень на 79% кожи вместо 80%): Майки в костюме в эпизоде больным не бывает, лицо не показывается'},
]
# the hand-made scenes mended where the film's check found them (a shot's actor: acts added; gaps accepted with reason)
OLD_PATCH = {
    # scene1: its fixes live in make-scene1.py since the cut of 25.11 (the shots' numbers moved)
    # scene2: its fixes live in make-scene2.py since the cut of 25.11 (the shots' numbers moved)
    # scene3: its fixes live in make-scene3.py since the cut of 25.11 (the shots' numbers moved)
}
OLD_VOICE = {'JJ': 'jj', 'JJP': 'jj', 'MIK': 'mikey', 'MIKS': 'mikey', 'MIKC': 'mikey', 'SIS': 'sister'}
# the gaps a scene accepted for itself that are the film's own measures: a scene cannot accept them for the film
WHOLE = ('faces', 'wpm', 'speech', 'action', 'words', 'music', 'air', 'silence', 'establishing')


def load(p, d=None):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d


def plan_of(item):
    if item.startswith('old:'):
        return os.path.join(SERIES, 'scenes', item[4:], 'plan.json')
    return os.path.join(EP, 'scenes', item, 'plan.json')


_SECONDS = {}


def seconds_of(f):
    """the length of a sound file (wav by the wave module, anything else by ffprobe)"""
    if f not in _SECONDS:
        try:
            import wave
            with wave.open(f) as w:
                _SECONDS[f] = w.getnframes() / w.getframerate()
        except Exception:  # noqa: BLE001
            r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True)
            _SECONDS[f] = float(r.stdout.strip() or 0)
    return _SECONDS[f]


_QUIET = {}


def music_credit(film):
    """the credit the licence of the music asks for (CC BY 4.0): the author, the tracks of this film, the licence"""
    tracks = []
    for p in film.get('_music', []):
        if p.get('track') and p['track'] not in tracks:
            tracks.append(p['track'])
    if not tracks:
        return ''
    return ('Music by Kevin MacLeod (incompetech.com): ' + ', '.join(f'"{t}"' for t in tracks) + '.\n'
            'Licensed under Creative Commons: By Attribution 4.0 License\nhttp://creativecommons.org/licenses/by/4.0/')


def quiet_of(f):
    """the silent stretches of a sound file as the engine hears them (silencedetect -50 dB, from half a second)"""
    if f not in _QUIET:
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-vn', '-af', 'silencedetect=noise=-50dB:d=0.5', '-f', 'null', '-'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        a = [max(0.0, float(x)) for x in re.findall(r'silence_start: (-?[\d.]+)', r.stderr)]
        b = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r.stderr)]
        _QUIET[f] = [(x, b[k] if k < len(b) else seconds_of(f)) for k, x in enumerate(a)]
    return _QUIET[f]


def cut_take(src, room, key):
    """a take longer than its room cut at the room with a short fade (a snore that would run on)"""
    os.makedirs(FIT, exist_ok=True)
    dst = f'{FIT}/{key}-cut.wav'
    fade = min(0.35, room / 3)
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', src, '-t', f'{room:.3f}',
                    '-af', f'afade=t=out:st={room - fade:.3f}:d={fade:.3f}', dst], check=True)
    return dst


def hold(plan, shot, at, d):
    """hold shot `shot` of a plan d seconds longer at its end; every line, cue and caption after `at` waits"""
    old = plan['shots'][shot]['dur']
    plan['shots'][shot]['dur'] = round(old + d, 3)
    wake_hold(plan['shots'][shot], old, old + d)
    for l in plan.get('lines', []):
        if l['t'] > at + 1e-6:
            l['t'] = round(l['t'] + d, 3)
    for c in plan.get('audio', {}).get('cues', []):
        if c['t'] > at + 1e-6:
            c['t'] = round(c['t'] + d, 3)
    for c in plan.get('captions', []):
        if c['t0'] > at + 1e-6:
            c['t0'] = round(c['t0'] + d, 3)
            c['t1'] = round(c['t1'] + d, 3)


GROUND = ('sit', 'fall', 'lie', 'lying', 'sleep', 'kneel')


def wake_hold(shot, t0, t1):
    """the actors of a shot held longer (t0 -> t1, seconds of the shot) are not left frozen: a light bob every 0.9 s
    (an actor on the ground is let be: its pose does not bob)"""
    # (off since the engine of 25.11, 339369f: a hero at rest breathes, blinks and turns its head by itself; the bob every
    # 0.9 s was the «knees that shake» of the beach, studio/night/engine-rules/ENGINE-READY.md)
    return
    for who, a in shot.get('actors', {}).items():
        poses = [a.get('pose') or ''] + [x.get('pose') for x in a.get('act', []) if x.get('pose') and x.get('t', 0) <= t0]
        if any(str(poses[-1]).startswith(g) for g in GROUND) or a.get('eyes') == 'closed':
            continue
        acts = list(a.get('act', []))
        t = t0 + 0.15
        k = 0
        while t < t1 - 0.3:
            acts.append({'t': round(t, 2), 'lift': 0.14 if k % 2 == 0 else 0.1, 'dur': 0.35})
            t += 0.9
            k += 1
        a['act'] = sorted(acts, key=lambda x: x.get('t', 0))


def starts_of(plan):
    out, t = [], 0.0
    for s in plan['shots']:
        out.append(t)
        t += s['dur']
    return out, t


def shot_at(plan, t):
    st, _ = starts_of(plan)
    i = 0
    for k, s in enumerate(st):
        if s <= t + 1e-6:
            i = k
    return i


NO_TAKE = []   # lines of the hand-made scenes that went into the film without a voice: said aloud at the end of the build


def take_file(f):
    """the file of a take: the path takes.json keeps (written on the PC: E:/ai-voice/work/...), or the same file under
    this machine's folder of takes (STUDIO_VOICE_DIR) when that path is not here"""
    if f and not os.path.exists(f):
        m = re.search(r'ai-voice/work/(.+)$', f.replace('\\', '/'))
        if m and os.path.exists(f'{VOICE_ROOT}/{m.group(1)}'):
            return f'{VOICE_ROOT}/{m.group(1)}'
    return f


def voice_old(plan, scene):
    """the takes of a hand-made scene at their own speed; a shot held longer where a take needs more room"""
    takes = load(os.path.join(EP, 'voice', 'takes.json'), {})
    held = 0.0
    lines = sorted(plan.get('lines', []), key=lambda l: l['t'])
    for i, l in enumerate(lines):
        key = 'el-' + hashlib.sha1((OLD_VOICE[l['who']] + '|' + l['text']).encode()).hexdigest()[:16]
        tk = takes.get(key)
        if tk:
            tk = {**tk, 'file': take_file(tk['file'])}
        if not tk or not os.path.exists(tk['file']):
            # it was a silent `continue`: a film built on a machine without the takes came out mute and said nothing
            NO_TAKE.append(f"{scene} {l['who']}: {l['text'][:50]} ({'нет файла ' + tk['file'] if tk else 'нет дубля в takes.json'})")
            continue
        sec = seconds_of(tk['file'])
        _, total = starts_of(plan)
        nxt = lines[i + 1]['t'] if i + 1 < len(lines) else total
        room = nxt - l['t'] - 0.1
        f = tk['file']
        if sec > room + 1e-3:
            if l['text'].lower().startswith('zzz'):
                f, sec = cut_take(f, max(room, 0.8), key), max(room, 0.8)
            if sec > room + 1e-3:
                d = round(sec - room, 3)
                hold(plan, shot_at(plan, l['t']), l['t'], d)
                held += d
        l['voice'] = f
        l['dur'] = round(sec, 3)
    # a line that starts 0.19-0.3 s after its cut (the norm late: up to 0.2 s) is said at 0.15 s
    st, _ = starts_of(plan)
    for l in plan.get('lines', []):
        k = shot_at(plan, l['t'])
        if 0.19 <= l['t'] - st[k] <= 0.3:
            l['t'] = round(st[k] + 0.15, 3)
    return held


def speech_edges(plan):
    """the first and the last moment of speech of a plan (lines with their takes)"""
    ls = [l for l in plan.get('lines', []) if l.get('voice') and os.path.exists(l['voice'])]
    if not ls:
        return None, None
    return min(l['t'] for l in ls), max(l['t'] + (l.get('dur') or seconds_of(l['voice'])) for l in ls)


def pieces(items):
    """the music of the film: pieces of a mood, changed only between scenes, each from PIECE_MIN to PIECE_MAX seconds
    (the first and the last may be shorter), split so that as few seconds as can be play under another mood than their
    scene's own (a partition by dynamic programming; a piece takes the mood most of its seconds have).
    items: [(name, mood, seconds)] -> [(first, past the last, mood)]"""
    n = len(items)
    pre = [0.0]
    for x in items:
        pre.append(pre[-1] + x[2])
    INF = float('inf')
    best = [INF] * (n + 1)
    back = [None] * (n + 1)
    best[0] = 0.0
    for j in range(1, n + 1):
        for i in range(j):
            if best[i] == INF:
                continue
            length = pre[j] - pre[i]
            edge = i == 0 or j == n
            if length > PIECE_MAX or (length < PIECE_MIN and not (edge and length >= 12)):
                continue
            by = {}
            for x in items[i:j]:
                by[x[1]] = by.get(x[1], 0.0) + x[2]
            mood = max(by, key=by.get)
            # (a piece near a minute is preferred: a small price for every second away from it)
            cost = best[i] + (length - by[mood]) + 0.5 + 0.03 * abs(length - PIECE_AIM)
            if cost < best[j]:
                best[j] = cost
                back[j] = (i, mood)
    if best[n] == INF:
        raise SystemExit('музыка: сцены не делятся на куски от 45 до 90 с')
    out, j = [], n
    while j > 0:
        i, mood = back[j]
        out.append((i, j, mood))
        j = i
    return out[::-1]


def build(size):
    order = load(os.path.join(EP, 'episode.json'))['order']
    # (a piece of the film for a test: FILM_ORDER=s04,s05 FILM_OUT=test.json)
    if os.environ.get('FILM_ORDER'):
        order = [x for x in order if x.replace('old:', '') in os.environ['FILM_ORDER'].split(',')]
    w, h = map(int, size.split('x'))
    plans = []
    for item in order:
        plan = load(plan_of(item))
        name = item.replace('old:', '')
        held = voice_old(plan, name) if item.startswith('old:') else 0.0
        patch = OLD_PATCH.get(name) if item.startswith('old:') else None
        if patch:
            for shot, by in patch.get('acts', {}).items():
                for who, acts in by.items():
                    a0 = plan['shots'][shot - 1]['actors'][who]
                    a0['act'] = sorted([*a0.get('act', []), *acts], key=lambda x: x.get('t', 0))
            plan['accept'] = [*plan.get('accept', []), *patch.get('accept', [])]
            for shot, by in patch.get('poses', {}).items():
                for who, change in by.items():
                    for x in plan['shots'][shot - 1]['actors'][who].get('act', []):
                        if x.get('pose') and any(abs(x.get('t', 0) - t) < 1e-6 for t in change):
                            x['pose'] = change[[t for t in change if abs(x.get('t', 0) - t) < 1e-6][0]]
            for shot, d in patch.get('durs', {}).items():
                plan['shots'][shot - 1]['dur'] = d
            # fields of an actor in a shot (the eyes of a sleeper)
            for shot, by in patch.get('set', {}).items():
                for who, fields in by.items():
                    a0 = plan['shots'][shot - 1]['actors'].get(who)
                    if a0 is not None:
                        a0.update(fields)
                        if 'eyes' in fields:
                            a0['act'] = [x for x in a0.get('act', []) if 'eyes' not in x]
        plans.append((item, name, plan, held))

    # the music pieces by the scenes' moods (lengths before the air is added; the air only lengthens a piece a little)
    lens = [(name, MOOD.get(item, 'playful'), starts_of(plan)[1]) for item, name, plan, _ in plans]
    music = pieces(lens)
    change_after = {j - 1 for (_, j, _) in music[:-1]}  # the scene before each change

    # the air: at a change of the music and at the end of the film the last shot of the scene before is held so that
    # AIR seconds go without speech round the cut (the speech the next scene starts with counts from its own start)
    for k, (item, name, plan, held) in enumerate(plans):
        if k not in change_after and k != len(plans) - 1:
            continue
        _, last = speech_edges(plan)
        _, total = starts_of(plan)
        tail = total - last if last is not None else total
        head = 0.0
        if k + 1 < len(plans):
            first, _ = speech_edges(plans[k + 1][2])
            head = first if first is not None else 0.0
        need = AIR - (tail + head) if k != len(plans) - 1 else AIR + 0.4 - tail
        if need > 0:
            n = len(plan['shots']) - 1
            old = plan['shots'][n]['dur']
            plan['shots'][n]['dur'] = round(old + need, 3)
            wake_hold(plan['shots'][n], old, old + need)

    film = {'id': 'ep1-film', 'title': 'Dark JJ Sister Wants to MARRY JJ?!', 'fps': 30, 'width': w, 'height': h,
            'cast': {}, 'speakers': {}, 'life': True, 'steps': {'look': 'reference'}, 'flat_items': 'lens',
            'shots': [], 'lines': [], 'captions': [], 'accept': [], '_steps': [], '_scenes': [],
            'audio': {'sources': {'game': SND, 'voice': VOICE_DIR}, 'cues': [], 'music': []}}
    t, shot0 = 0.0, 0
    for k, (item, name, plan, held) in enumerate(plans):
        _, total = starts_of(plan)
        film['cast'].update(plan.get('cast', {}))
        film['speakers'].update(plan.get('speakers', {}))
        for s in plan['shots']:
            film['shots'].append(s)
        for l in plan.get('lines', []):
            film['lines'].append({**l, 't': round(l['t'] + t, 3)})
        for c in plan.get('captions', []):
            film['captions'].append({**c, 't0': round(c['t0'] + t, 3), 't1': round(c['t1'] + t, 3)})
        au = plan.get('audio', {})
        for c in au.get('cues', []):
            film['audio']['cues'].append({**c, 't': round(c['t'] + t, 3)})
        if au.get('steps') and 'steps' not in film['audio']:
            film['audio']['steps'] = au['steps']
        for a in plan.get('accept', []):
            gap = a['gap']
            if '@' in gap:
                g, at = gap.rsplit('@', 1)
                if at.isdigit():
                    film['accept'].append({'gap': f'{g}@{int(at) + shot0}', 'why': a['why'], 'scene': name})
                    continue
            if gap.split(' ')[0] in WHOLE:
                continue
            if gap.split(' ')[0] == 'still':
                # the share of stillness is the actor's over the film: its reason goes with it (a sleeper)
                film['accept'].append({'gap': gap, 'why': a['why'], 'scene': name})
                continue
            # an actor's own gap for the whole scene: held to the scene's shots
            for si in range(len(plan['shots'])):
                film['accept'].append({'gap': f'{gap}@{shot0 + si + 1}', 'why': a['why'], 'scene': name})
        film['_steps'].append({'id': name, 't': round(t, 3)})
        film['_scenes'].append({'id': name, 'item': item, 't0': round(t, 3), 't1': round(t + total, 3),
                                'shot0': shot0 + 1, 'shot1': shot0 + len(plan['shots']), 'held': round(held, 2),
                                'beatOf': plan.get('_beatOf'), 'title': plan.get('title')})
        t += total
        shot0 += len(plan['shots'])
    # the music pieces at their times: the tracks of the piece's mood in turn (the one played longest ago that is long
    # enough for the piece: a track never goes round), never the track of the piece before
    from importlib import import_module
    km = import_module('fetch-music')
    catalog = f'{km.DIR}/catalog.json'
    if not os.path.exists(catalog):
        raise SystemExit('музыка: нет series/sounds/music-km/catalog.json (python series/tools/fetch-music.py)')
    film['audio']['sources']['catalogs'] = [catalog]
    film['audio']['level'] = MUSIC_LEVEL
    last_used, prev, chosen = {}, None, []
    for n, (i, j, mood) in enumerate(music):
        t0 = film['_scenes'][i]['t0']
        t1 = film['_scenes'][j - 1]['t1']
        need = t1 - t0 + 0.6
        fits = [x for x in km.MOODS[mood] if seconds_of(km.path_of(x)) >= need and x != prev]
        if not fits:   # a mood with one track twice in a row, or a piece longer than its mood's tracks: any other track that fits
            fits = [x for m in ('playful', 'tension', 'action', 'finale') for x in km.MOODS[m] if seconds_of(km.path_of(x)) >= need and x != prev]
        if not fits:
            raise SystemExit(f'музыка: кусок {t1 - t0:.0f} с ({mood}) длиннее всех треков')
        # the piece starts where the track has no pause of its own inside it (a track's silent start, a rest between its
        # parts: the engine's «music quiet», over 1 s): the earliest such start; the track played longest ago that has one
        def start_in(x):
            total, quiet = seconds_of(km.path_of(x)), quiet_of(km.path_of(x))
            for a in [0.0] + [round(q[1] + 0.05, 2) for q in quiet]:
                if a + need <= total and not any(min(q[1], a + need) - max(q[0], a) > 1.0 for q in quiet):
                    return a
            return None
        clean = [x for x in fits if start_in(x) is not None]
        track = min(clean or fits, key=lambda x: last_used.get(x, -1))
        last_used[track], prev = n, track
        chosen.append(track)
        a0 = start_in(track)
        if a0 is None:   # no clean start: at least past the track's own silent beginning
            lead = [q for q in quiet_of(km.path_of(track)) if q[0] < 0.2]
            a0 = round(lead[0][1] + 0.05, 2) if lead and lead[0][1] + need <= seconds_of(km.path_of(track)) else 0
        film['audio']['music'].append({'t': t0, 'file': km.path_of(track), 'gain': MUSIC_GAIN, 'from': a0})
        # a rest of the piece itself that no start avoids (a mood with one track): told to the check with its reason
        for q in quiet_of(km.path_of(track)):
            if min(q[1], a0 + need) - max(q[0], a0) > 1.0:
                at, acc, shot = t0 + max(q[0], a0) - a0, 0.0, len(film['shots'])
                for k, sh in enumerate(film['shots'], 1):
                    acc += sh['dur']
                    if at < acc - 1e-6:
                        shot = k
                        break
                film['accept'].append({'gap': f'music quiet@{shot}', 'why': f'пауза внутри самой пьесы «{track}» ({q[1] - q[0]:.1f} с, цезура трека), у настроения {mood} в библиотеке один трек'})
    film['_music'] = [{'t0': film['_scenes'][i]['t0'], 't1': film['_scenes'][j - 1]['t1'], 'mood': m, 'track': chosen[n],
                       'scenes': [s['id'] for s in film['_scenes'][i:j]]} for n, (i, j, m) in enumerate(music)]
    # what the film accepts as a whole, with its reason
    film['accept'] += FILM_ACCEPT
    os.makedirs(WORK, exist_ok=True)
    out = os.path.join(WORK, os.environ.get('FILM_OUT', 'film.json'))
    json.dump(film, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    # the effects of the map the hand-made scenes lack (the engine's own rule)
    r = subprocess.run(['node', os.path.join(HERE, 'film-fx.mjs'), out], capture_output=True, text=True, encoding='utf-8', errors='replace')
    print((r.stdout + r.stderr).strip().splitlines()[-1] if (r.stdout + r.stderr).strip() else 'film-fx: нет вывода')
    print(f'фильм: {len(film["shots"])} планов, {t / 60:.2f} мин, реплик {len(film["lines"])}, музыка {len(music)} кусков')
    for p in film['_music']:
        print(f"  {p['t0']:7.1f}-{p['t1']:7.1f} ({p['t1'] - p['t0']:5.1f} с) {p['mood']}, {p['track']}: {' '.join(p['scenes'])}")
    print('старые сцены задержаны:', {s['id']: s['held'] for s in film['_scenes'] if s['held']})
    if NO_TAKE:
        print(f'ВНИМАНИЕ: {len(NO_TAKE)} реплик старых сцен без голоса (папка дублей: {VOICE_DIR}; на другой машине её задаёт STUDIO_VOICE_DIR):', file=sys.stderr)
        for x in NO_TAKE[:12]:
            print('  ' + x, file=sys.stderr)
        if len(NO_TAKE) > 12:
            print(f'  ... и ещё {len(NO_TAKE) - 12}', file=sys.stderr)
    return film


def where(n):
    film = load(os.path.join(WORK, 'film.json'))
    for s in film['_scenes']:
        if s['shot0'] <= n <= s['shot1']:
            local = n - s['shot0'] + 1
            beat = s['beatOf'][local - 1] if s.get('beatOf') else None
            return s['id'], local, beat
    return None


# ---------------------------------------------------------------- the finished film: chapters, the master's measure
CHAPTERS = {'s00': 'What Happened?!', 's01': 'The Book of Love Spells', 's02': 'A Letter from a Bat', 's05': 'The Whole Town Knows',
            's06': 'The Ring', 's07': 'Love Spell Missed!', 's08b': 'Peekaboo Chase', 's10': 'Alone at Sunset',
            'scene1': 'Bodyguard Mikey', 'scene2': 'The Night Guard', 'scene3': 'Mikey Is Charmed',
            's16': 'The Cake Trap', 's17b': 'Plan B and Plan C', 's18': 'A Villager Helps', 's19': 'Into the Pink House',
            's20': 'The Cure', 's22': 'Collecting the Ingredients', 's25': 'Brewing the Potion', 's26': 'The Wedding',
            's29': 'The Potion Throw', 's31': 'Battle at the Fountain', 's32': 'Cake in the Face', 's34': 'The Real Sister',
            's36': 'The Party', 's37': 'Sunset', 's38': 'One More Letter...'}


def finish(video):
    # the owner's notes on the scenes of the film are answered first (studio/data/notes.json)
    from importlib import import_module
    sys.path.insert(0, HERE)
    fc = import_module('film-check')
    left = [n for n in fc.open_notes(load(os.path.join(WORK, 'film.json'))) if n.get('scene')]
    if left and '--notes-ok' not in sys.argv:
        for n in left:
            print(f"открыта заметка #{n['id']} {n['scene']} {n.get('time')}: {n['text'][:150]}")
        raise SystemExit(f'мастер не собран: открыто заметок владельца по сценам фильма {len(left)}')
    """chapters of the description by the scenes of the film plan; the master copied with its index at the front
    (faststart) to series/episode1/master/episode1-4k.mp4 and measured (size, length, loudness, true peak)"""
    film = load(os.path.join(WORK, 'film.json'))
    chapters = []
    for s in film['_scenes']:
        if s['id'] in CHAPTERS:
            t = s['t0']
            chapters.append((t, f'{int(t // 60)}:{int(t % 60):02d} {CHAPTERS[s["id"]]}'))
    if not chapters or chapters[0][0] > 0.5:
        chapters.insert(0, (0.0, '0:00 Intro'))
    # YouTube: a chapter lasts at least 10 s
    kept = [chapters[0]]
    for c in chapters[1:]:
        if c[0] - kept[-1][0] >= 10:
            kept.append(c)
    lines = [c[1] for c in kept]
    pub = os.path.join(EP, 'publish')
    open(os.path.join(pub, 'chapters.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    tpl = open(os.path.join(pub, 'description.template.md'), encoding='utf-8').read()
    open(os.path.join(pub, 'description.md'), 'w', encoding='utf-8').write(tpl.replace('{CHAPTERS}', 'Chapters:\n' + '\n'.join(lines)).replace('{MUSIC}', music_credit(film)))
    print('глав:', len(lines))
    if video:
        os.makedirs(os.path.join(EP, 'master'), exist_ok=True)
        out = os.path.join(EP, 'master', 'episode1-4k.mp4')
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', video, '-c', 'copy', '-map', '0', '-movflags', '+faststart', out], check=True)
        pr = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,width,height,r_frame_rate:format=duration,size,bit_rate', '-of', 'json', out], capture_output=True, text=True)
        print(pr.stdout)
        m = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', out, '-map', '0:a', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
        tail = m[m.rfind('Summary:'):]
        print(tail)
        open(os.path.join(EP, 'master', 'measure.txt'), 'w', encoding='utf-8').write(pr.stdout + '\n' + tail)


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--finish' in a:
        finish(a[a.index('--finish') + 1] if len(a) > a.index('--finish') + 1 else None)
    elif '--where' in a:
        print(where(int(a[a.index('--where') + 1])))
    else:
        build(a[a.index('--size') + 1] if '--size' in a else '3840x2160')
