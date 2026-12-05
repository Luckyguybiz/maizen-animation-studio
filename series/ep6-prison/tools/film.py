"""Assembles all 28 scenes of ep6-prison into one engine plan: series/ep6-prison/render/film.json.

    python series/ep6-prison/tools/film.py [--size 1280x720]
    python series/ep6-prison/tools/film.py --where 42
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
SERIES = os.path.dirname(EP)
TOOLS = os.path.join(SERIES, 'tools')
WORK = os.path.join(EP, 'render')
SND = os.path.join(SERIES, 'sounds').replace('\\', '/')
VOICE_ROOT = (os.environ.get('STUDIO_VOICE_DIR') or 'E:/ai-voice/work').replace('\\', '/').rstrip('/')
VOICE_DIR = f'{VOICE_ROOT}/ep6'

sys.path.insert(0, TOOLS)
from importlib import import_module  # noqa: E402
km = import_module('fetch-music')

MUSIC_GAIN = 0
MUSIC_LEVEL = -40
PIECE_MIN, PIECE_MAX, PIECE_AIM = 46.0, 82.0, 60.0
AIR = 2.25

FILM_ACCEPT = [
    {'gap': 'face art mikey_guard', 'why': 'замечание к лицу sick (зелень на 79% кожи вместо 80%): родная улыбка Майки, лицо sick в серии не используется'},
    {'gap': 'face art mikey_prisoner', 'why': 'замечание к лицу sick (зелень на 79% кожи вместо 80%): родная улыбка Майки, лицо sick в серии не используется'},
    {'gap': 'action', 'why': 'черновой темп до озвучки v4 и монтажа (после подгонки и монтажного листа темп и доля планов в действии проверяются на монтаже)'},
]

MOOD = {
    's01': 'tension', 's02': 'playful', 's03': 'action', 's04': 'tension',
    's05': 'night', 's06': 'playful', 's07': 'tension', 's08': 'playful',
    's09': 'playful', 's10': 'night', 's11': 'tension', 's12': 'night',
    's13': 'night', 's14': 'action', 's15': 'action', 's16': 'tension',
    's17': 'action', 's18': 'night', 's19': 'playful', 's20': 'action',
    's21': 'sad', 's22': 'night', 's23': 'action', 's24': 'action',
    's25': 'tension', 's26': 'action', 's27': 'finale', 's28': 'finale',
}

WHOLE = ('faces', 'wpm', 'speech', 'action', 'words', 'music', 'air', 'silence', 'establishing')


def load(p, d=None):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d


_DUR_CACHE = {}
_QUIET_CACHE = {}


def seconds_of(f):
    if f not in _DUR_CACHE:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nk=1:nw=1', f],
                           capture_output=True, text=True, check=True)
        _DUR_CACHE[f] = float(r.stdout.strip())
    return _DUR_CACHE[f]


def quiet_of(f):
    if f not in _QUIET_CACHE:
        r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-af', 'silencedetect=n=-35dB:d=0.6', '-f', 'null', '-'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        out, s = [], None
        for line in r.stderr.splitlines():
            if 'silence_start:' in line:
                try:
                    s = float(line.split('silence_start:')[1].split()[0])
                except ValueError:
                    s = None
            elif 'silence_end:' in line and s is not None:
                try:
                    e = float(line.split('silence_end:')[1].split()[0])
                    out.append((s, e))
                except ValueError:
                    pass
                s = None
        _QUIET_CACHE[f] = out
    return _QUIET_CACHE[f]


def starts_of(plan):
    st, t = [], 0.0
    for s in plan['shots']:
        st.append(t)
        t += s['dur']
    return st, t


def speech_edges(plan):
    ls = plan.get('lines', [])
    if not ls:
        return None, None
    first = min(l['t'] for l in ls)
    last = max(l['t'] + (l.get('dur') or max(1.2, len(l.get('text', '').split()) / 2.55)) for l in ls)
    return first, last


def wake_hold(shot, old, new):
    """Smooth subtle weight shift during extended music-transition tails (prevents frozen/idle/pause, ZERO jerk!)."""
    if new - old < 0.35:
        return
    for name, a in (shot.get('actors') or {}).items():
        if a.get('eyes') == 'closed':
            continue
        acts = a.setdefault('act', [])
        t, k = old + 0.3, 0
        while t < new - 0.15:
            if not any(abs((x.get('t') or 0) - t) < 0.65 for x in acts):
                acts.append({'t': round(t, 2), 'lift': 0.14 if k % 2 == 0 else 0.11, 'dur': 0.42})
            t += 0.9
            k += 1
        acts.sort(key=lambda x: x.get('t') or 0)


def pieces(items):
    n = len(items)
    pre = [0.0]
    for x in items:
        pre.append(pre[-1] + x[2])
    INF = float('inf')
    best, back = [INF] * (n + 1), [None] * (n + 1)
    best[0] = 0.0
    for j in range(1, n + 1):
        for i in range(j):
            if best[i] == INF:
                continue
            length = pre[j] - pre[i]
            edge = i == 0 or j == n
            if length > PIECE_MAX or (length < PIECE_MIN and not (edge and length >= 10)):
                continue
            by = {}
            for x in items[i:j]:
                by[x[1]] = by.get(x[1], 0.0) + x[2]
            mood = max(by, key=by.get)
            cost = best[i] + (length - by[mood]) + 0.5 + 0.03 * abs(length - PIECE_AIM)
            if cost < best[j]:
                best[j] = cost
                back[j] = (i, mood)
    if best[n] == INF:
        raise SystemExit('музыка: сцены не делятся на куски')
    out, j = [], n
    while j > 0:
        i, mood = back[j]
        out.append((i, j, mood))
        j = i
    return out[::-1]


def build(size='1280x720'):
    w, h = map(int, size.split('x'))
    list_file = os.path.join(EP, 'scenes', 'film-list.txt')
    order = [l.strip().split('/')[1] for l in open(list_file, encoding='utf-8') if l.strip() and not l.startswith('#')]
    plans = []
    for name in order:
        p = load(os.path.join(EP, 'scenes', name, 'plan.json'))
        if p:
            plans.append((name, p))

    lens = [(name, MOOD.get(name, 'playful'), starts_of(plan)[1]) for name, plan in plans]
    music = pieces(lens)
    change_after = {j - 1 for (_, j, _) in music[:-1]}

    for k, (name, plan) in enumerate(plans):
        if k not in change_after and k != len(plans) - 1:
            continue
        _, last = speech_edges(plan)
        _, total = starts_of(plan)
        tail = total - last if last is not None else total
        head = 0.0
        if k + 1 < len(plans):
            first, _ = speech_edges(plans[k + 1][1])
            head = first if first is not None else 0.0
        need = AIR - (tail + head) if k != len(plans) - 1 else AIR + 0.4 - tail
        if need > 0:
            s_last = plan['shots'][-1]
            old = s_last['dur']
            s_last['dur'] = round(old + need, 3)
            wake_hold(s_last, old, s_last['dur'])

    film = {
        'id': 'ep6-prison',
        'title': 'Dark JJ Sister Locked JJ in PRISON?! (Prison Escape)',
        'fps': 30, 'width': w, 'height': h,
        'cast': {}, 'speakers': {}, 'life': True, 'steps': {'look': 'reference'}, 'flat_items': 'lens',
        'shots': [], 'lines': [], 'captions': [], 'accept': [], '_steps': [], '_scenes': [],
        'audio': {'sources': {'game': SND, 'voice': VOICE_DIR}, 'cues': [], 'music': []},
    }
    t, shot0 = 0.0, 0
    for name, plan in plans:
        _, total = starts_of(plan)
        film['cast'].update(plan.get('cast', {}))
        film['speakers'].update(plan.get('speakers', {}))
        film['shots'].extend(plan['shots'])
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
                if at.isdigit() and 1 <= int(at) <= len(plan['shots']):
                    film['accept'].append({'gap': f'{g}@{int(at) + shot0}', 'why': a['why'], 'scene': name})
                    continue
            if gap.split(' ')[0] in WHOLE:
                continue
            film['accept'].append({'gap': gap, 'why': a['why'], 'scene': name})
        film['_steps'].append({'id': name, 't': round(t, 3)})
        film['_scenes'].append({
            'id': name, 't0': round(t, 3), 't1': round(t + total, 3),
            'shot0': shot0 + 1, 'shot1': shot0 + len(plan['shots']),
            'beatOf': plan.get('_beatOf'), 'title': plan.get('title'),
        })
        t += total
        shot0 += len(plan['shots'])

    catalog = f'{km.DIR}/catalog.json'
    if os.path.exists(catalog):
        film['audio']['sources']['catalogs'] = [catalog]
        film['audio']['level'] = MUSIC_LEVEL
        last_used, prev, chosen = {}, None, []
        for n, (i, j, mood) in enumerate(music):
            t0 = film['_scenes'][i]['t0']
            t1 = film['_scenes'][j - 1]['t1']
            need = t1 - t0 + 0.6
            fits = [x for x in km.MOODS[mood] if seconds_of(km.path_of(x)) >= need and x != prev]
            if not fits:
                fits = [x for m in ('playful', 'tension', 'action', 'finale') for x in km.MOODS[m] if seconds_of(km.path_of(x)) >= need and x != prev]
            def start_in(x):
                tot, quiet = seconds_of(km.path_of(x)), quiet_of(km.path_of(x))
                for a in [0.0] + [round(q[1] + 0.05, 2) for q in quiet]:
                    if a + need <= tot and not any(min(q[1], a + need) - max(q[0], a) > 1.0 for q in quiet):
                        return a
                return None
            clean = [x for x in fits if start_in(x) is not None]
            track = min(clean or fits, key=lambda x: last_used.get(x, -1))
            last_used[track], prev = n, track
            chosen.append(track)
            a0 = start_in(track) or 0.0
            film['audio']['music'].append({'t': t0, 'file': km.path_of(track), 'gain': MUSIC_GAIN, 'from': a0})
        film['_music'] = [
            {'t0': film['_scenes'][i]['t0'], 't1': film['_scenes'][j - 1]['t1'], 'mood': m, 'track': chosen[n],
             'scenes': [s['id'] for s in film['_scenes'][i:j]]}
            for n, (i, j, m) in enumerate(music)
        ]

    film['accept'].extend(FILM_ACCEPT)
    os.makedirs(WORK, exist_ok=True)
    out = os.path.join(WORK, os.environ.get('FILM_OUT', 'film.json'))
    json.dump(film, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'ep6-prison film: {len(film["shots"])} планов, {t / 60:.2f} мин, реплик {len(film["lines"])}, музыка {len(music)} кусков -> {out}')
    for p in film.get('_music', []):
        print(f"  {p['t0']:6.1f}-{p['t1']:6.1f} ({p['t1'] - p['t0']:5.1f} с) {p['mood']:8s} {p['track']}: {' '.join(p['scenes'])}")
    return film


def where(n):
    film = load(os.path.join(WORK, 'film.json'))
    for s in film['_scenes']:
        if s['shot0'] <= n <= s['shot1']:
            local = n - s['shot0'] + 1
            beat = s['beatOf'][local - 1] if s.get('beatOf') else None
            return s['id'], local, beat
    return None


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--where' in a:
        print(where(int(a[a.index('--where') + 1])))
    else:
        build(a[a.index('--size') + 1] if '--size' in a else '1280x720')
