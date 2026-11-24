"""What every part of the second video shares: the helpers that write a plan (shots, actors, cameras, sounds, lines with
their voice takes, props) and the places of the beach in studs (1 block = 2.5 studs).

A part's script does `from ep2lib import *`, calls part(<id>), writes its shots and ends with done().
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
SND = os.path.join(EP, 'sounds').replace('\\', '/')
VOICE = 'E:/ai-voice/work/ep2'          # the takes of the lines (make-voices-ep2.py); a path without Cyrillic for the audio tools
LINES_OUT = os.path.join(EP, 'voice', 'lines.json')
MUSIC = 'E:/ai-voice/work/ep2/music'          # make-music.py: one track per part
B = 2.5

# places, studs
SEA_MIK = (45.0, -62.0)        # Mikey on his float out at sea, well east of the pier
PIER_END = (5.0, -98.0)         # the pier's end, on its middle line (planks x 0..3 blocks = 0..10 studs, z -41..-9 blocks)
TOWEL = (-93.75, -7.5)          # the pink towel between the red and the yellow umbrella
PLOT_JJ = (53.75, 8.75)         # the middle of the three plots of the contest (blocks 18..24, 28..34, 38..44; z 0..6)
PLOT_MIK = (78.75, 8.75)
PLOT_BAD = (103.75, 8.75)
STAGE = (75.0, 57.5)            # the middle of the stage (blocks 22..38, z 20..26), its top 1 block up
STAGE_Y = 2.5

S = {'shots': [], 'lines': [], 'cues': [], 'T': 0.0, 'id': None, 'cast': {}, 'accept': [], 'captions': []}

CAST = {
    'JJ': 'jj_beach', 'SIS': 'jj_sister_beach', 'DSIS': 'jj_sister_beach_dark', 'MIK': 'mikey_beach', 'MIKF': 'mikey_float',
    'HOST': 'host', 'BOSS': 'pillager_boss', 'P1': 'pillager', 'P2': 'pillager',
}
COLORS = {'JJ': '#5fc8ff', 'SIS': '#ff8cc8', 'DSIS': '#ff5050', 'MIK': '#9be15d', 'MIKF': '#9be15d', 'HOST': '#ffd75f', 'BOSS': '#b0b0b0', 'P1': '#b0b0b0', 'P2': '#b0b0b0'}
VOICE_OF = {'JJ': 'jj', 'SIS': 'sister', 'DSIS': 'sister', 'MIK': 'mikey', 'MIKF': 'mikey', 'HOST': 'host', 'BOSS': 'boss', 'P1': 'boss', 'P2': 'boss'}


def part(pid):
    S.update({'shots': [], 'lines': [], 'cues': [], 'T': 0.0, 'id': pid, 'accept': [], 'captions': []})


def snd(name):
    return f'{SND}/{name}.ogg'


def actor(x, z, yaw, pose='stand_neutral', face='calm', act=None, dy=0.0, **kw):
    a = {'place': [round(x, 3), round(z, 3), yaw] + ([round(dy, 3)] if dy else []), 'pose': pose, 'face': face}
    if act:
        a['act'] = act
    a.update(kw)
    return a


def cam(on, eye, look, fov=45, **kw):
    c = {'on': on, 'eye': [round(v, 3) for v in eye], 'look': [round(v, 3) for v in look], 'fov': fov}
    c.update(kw)
    return c


def shot(dur, actors, c, fx=None, props=None, light=None, **kw):
    s = {'dur': round(dur, 3), 'at': [0, 0, 0, 0], 'actors': actors, 'cam': c}
    if fx:
        s['fx'] = fx
    if props:
        s['props'] = props
    if light:
        s['light'] = light
    s.update(kw)
    S['shots'].append(s)
    t0 = S['T']
    S['T'] += dur
    return t0


def cue(t, name, gain=-6.0, **kw):
    c = {'t': round(t, 3), 'file': snd(name), 'gain': gain}
    c.update(kw)
    S['cues'].append(c)


def fx(kind, on, at, **kw):
    f = {'type': kind, 'on': on, 't': at}
    f.update(kw)
    return f


def prop(kind, at, **kw):
    p = {'kind': kind, 'at': [round(v, 3) for v in at]}
    for k, v in kw.items():
        p[k] = [round(x, 3) for x in v] if isinstance(v, (list, tuple)) else v
    return p


def say(t, who, text, dur, key=None):
    """a line: shown only as mouth movement (no subtitles, as the owner asked for the first video); its take, when the
    voice script has made it, sets how long it lasts and moves the mouth by its loudness"""
    n = len([l for l in S['lines']]) + 1
    lid = key or f"{S['id']}_{n:02d}"
    l = {'t': round(t, 3), 'who': who, 'text': text, 'dur': dur, 'sub': False, 'id': lid}
    take = f'{VOICE}/{lid}.wav'
    if os.path.exists(take):
        l['voice'] = take
    S['lines'].append(l)


def busy(a, b, t0, t1, step=0.5, face=None):
    """two poses in turn from t0 to t1 every `step` seconds: the engine's rule against a body standing idle"""
    out, t, k = [], t0, 0
    while t < t1 - 0.05:
        e = {'t': round(t, 2), 'pose': a if k % 2 == 0 else b}
        if face and k == 0:
            e['face'] = face
        out.append(e)
        t += step
        k += 1
    return out


def snore(t0, dur):
    return [{'t': t0, 'do': 'snore', 'ddur': dur}]


def shake(t0, dur, hz=1.0):
    return [{'t': t0, 'cycle': 'shake', 'cdur': dur, 'hz': hz}]


def accept(gap, why):
    S['accept'].append({'gap': gap, 'why': why})


def take_seconds(path):
    import wave
    with wave.open(path) as w:
        return w.getnframes() / w.getframerate()


def pace(breath=0.35, most=1.6):
    """the reference lets a line finish inside its shot (its shots run 2.8 s on average): a shot whose voice take runs
    past its end is made longer, by at most `most` seconds, and everything after it moves on by as much"""
    starts, t = [], 0.0
    for s in S['shots']:
        starts.append(t)
        t += s['dur']
    grown = 0.0
    for l in sorted(S['lines'], key=lambda l: l['t']):
        if 'voice' not in l:
            continue
        end = l['t'] + take_seconds(l['voice'])
        k = max(i for i, st in enumerate(starts) if st <= l['t'] + 1e-6)
        shot_end = starts[k] + S['shots'][k]['dur']
        need = min(most, end + breath - shot_end)
        if need <= 0.05:
            continue
        need = round(need, 2)
        old = S['shots'][k]['dur']
        S['shots'][k]['dur'] = round(old + need, 3)
        # the added tail is not a still frame (the engine's idle and pause): every body in the shot keeps moving a
        # little through it, the head and the body swaying as it listens or speaks
        for a in S['shots'][k]['actors'].values():
            a.setdefault('act', []).append({'t': round(max(0.0, old - 0.3), 2), 'cycle': 'shake', 'cdur': round(need + 0.4, 2), 'hz': 0.9})
        for i in range(k + 1, len(starts)):
            starts[i] += need
        for x in S['lines']:
            if x['t'] >= shot_end - 1e-6:
                x['t'] = round(x['t'] + need, 3)
        for c in S['cues']:
            if c['t'] >= shot_end - 1e-6:
                c['t'] = round(c['t'] + need, 3)
        for c in S['captions']:
            if c['t0'] >= shot_end - 1e-6:
                c['t0'] = round(c['t0'] + need, 3)
                c['t1'] = round(c['t1'] + need, 3)
        grown += need
    S['T'] += grown
    return grown


def done(music=None):
    pid = S['id']
    grown = pace()
    if grown:
        print(f'{pid}: shots made {grown:.1f} s longer for their lines')
    out = os.path.join(EP, 'scenes', pid)
    os.makedirs(out, exist_ok=True)
    used = set()
    for s in S['shots']:
        used.update(s['actors'].keys())
    plan = {
        'id': f'ep2-{pid}', 'fps': 30, 'width': 1920, 'height': 1080,
        'steps': {'look': 'reference'}, 'life': True,
        'cast': {k: {'role': CAST[k], 'outfit': 1} for k in sorted(used)},
        'speakers': {k: {'color': COLORS[k]} for k in sorted(used)},
        'shots': S['shots'],
        'lines': [{k: v for k, v in l.items() if k != 'id'} for l in S['lines']],
        'audio': {'cues': S['cues'], 'sources': {'game': SND, 'voice': VOICE}},
        'accept': S['accept'],
    }
    if S['captions']:
        plan['captions'] = S['captions']
    track = f'{MUSIC}/{pid}.wav'
    if music is None and os.path.exists(track):
        music = {'file': track, 'gain': -9.0, 'fadeIn': 0.3, 'fadeOut': 1.0}
    if music:
        plan['audio']['music'] = music
    missing = sorted({c['file'] for c in S['cues'] if not os.path.exists(c['file'])})
    if missing:
        raise SystemExit(f'{pid}: no sound files: ' + ', '.join(m.rsplit('/sounds/', 1)[-1] for m in missing))
    with open(os.path.join(out, 'plan.json'), 'w', encoding='utf-8') as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    # the lines for the voice script: every part adds its own, the others kept
    os.makedirs(os.path.dirname(LINES_OUT), exist_ok=True)
    allines = json.load(open(LINES_OUT, encoding='utf-8')) if os.path.exists(LINES_OUT) else []
    allines = [l for l in allines if l['part'] != pid]
    for l in S['lines']:
        allines.append({'id': l['id'], 'part': pid, 'who': l['who'], 'voice': VOICE_OF[l['who']], 'text': l['text'], 'room': l['dur'] + 0.4})
    json.dump(sorted(allines, key=lambda l: l['id']), open(LINES_OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"{pid}: {len(S['shots'])} shots, {S['T']:.1f} s, {len(S['lines'])} lines, {len(S['cues'])} sounds")
