"""What every part of the second video shares: the helpers that write a plan (shots, actors, cameras, sounds, lines with
their voice takes, props) and the places of the beach in studs (1 block = 2.5 studs).

A part's script does `from ep2lib import *`, calls part(<id>), writes its shots and ends with done().
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
SND = os.path.join(EP, 'sounds').replace('\\', '/')
# the folder of the voice takes: E:/ai-voice/work on the Windows PC; on another machine the folder copied there, named by
# STUDIO_VOICE_DIR (the variable the studio reads too: studio/lib/common.mjs, VOICE_WORK)
VOICE_ROOT = (os.environ.get('STUDIO_VOICE_DIR') or 'E:/ai-voice/work').replace('\\', '/').rstrip('/')
VOICE = f'{VOICE_ROOT}/ep2-11labs'          # the takes of the lines (make-voices-ep2.py); a path without Cyrillic for the audio tools
LINES_OUT = os.path.join(EP, 'voice', 'lines.json')
MUSIC = f'{VOICE}/music'          # make-music.py: one track per part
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
SEA_Y = 0.1                     # the top of the sea (a block of it on the sand), where things float
BUOYS = [(x * 2.5, -44 * 2.5) for x in range(-110, 120, 9)]   # the line of buoys of the swimming area (studs)

S = {'shots': [], 'lines': [], 'cues': [], 'T': 0.0, 'id': None, 'cast': {}, 'accept': [], 'captions': []}

CAST = {
    'JJ': 'jj_beach', 'SIS': 'jj_sister_beach', 'DSIS': 'jj_sister_beach_dark', 'MIK': 'mikey_beach', 'MIKF': 'mikey_float',
    'HOST': 'host', 'BOSS': 'pillager_boss', 'BOSSW': 'pillager_boss_swim', 'P1': 'pillager', 'P2': 'pillager',
}
COLORS = {'JJ': '#5fc8ff', 'SIS': '#ff8cc8', 'DSIS': '#ff5050', 'MIK': '#9be15d', 'MIKF': '#9be15d', 'HOST': '#ffd75f', 'BOSS': '#b0b0b0', 'BOSSW': '#b0b0b0', 'P1': '#b0b0b0', 'P2': '#b0b0b0'}
VOICE_OF = {'JJ': 'jj', 'SIS': 'sister', 'DSIS': 'sister', 'MIK': 'mikey', 'MIKF': 'mikey', 'HOST': 'host', 'BOSS': 'boss', 'BOSSW': 'boss', 'P1': 'boss', 'P2': 'boss'}


def part(pid):
    S.update({'shots': [], 'lines': [], 'cues': [], 'T': 0.0, 'id': pid, 'accept': [], 'captions': [], 'said': 0, 'after': None, 'inserts': [], 'accept_final': []})


def cut_lines():
    """the lines taken out of the beach (the owner, 25.11: «речи на треть меньше, добавить действия»): the ids of the
    takes the editor's map crosses out (series/ep2-beach/cut-map.md: «`<id>` ...: убрать»). A cut line is not said and
    its take not used; the ids of the other lines stay as they are (a take is named by its place in the part)"""
    import re
    f = os.path.join(EP, 'cut-map.md')
    if not os.path.exists(f):
        return set()
    return set(re.findall(r'`([a-z0-9]+_x?\d+)`[^`\n]*?: убрать', open(f, encoding='utf-8').read()))


CUT = cut_lines()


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


class after:
    """shots staged inside `with after(k):` go in after shot k of the part as it is written (1-based; 0 = first), in
    the order they are staged; the lines, sounds and titles after them move on, the gaps the plan accepts by shot number
    are renumbered. For the action the scenarist writes in place of the lines the editor cut (the owner, 25.11: «речи
    на треть меньше, добавить действия»): the shots of a part keep their numbers while it is staged, so the cut map,
    the extra lines and the gazes still point at them. Inside, shot() returns 0 and cue() times are from the shot."""
    def __init__(self, k):
        self.k = k

    def __enter__(self):
        S['after'] = self.k
        return self

    def __exit__(self, *a):
        S['after'] = None


def shot(dur, actors, c, fx=None, props=None, light=None, **kw):
    s = {'dur': round(dur, 3), 'at': [0, 0, 0, 0], 'actors': actors, 'cam': c}
    if fx:
        s['fx'] = fx
    if props:
        s['props'] = props
    if light:
        s['light'] = light
    s.update(kw)
    if S.get('after') is not None:
        s['_after'] = S['after']
        s['_cues'] = []
        S.setdefault('inserts', []).append(s)
        return 0.0
    S['shots'].append(s)
    t0 = S['T']
    S['T'] += dur
    return t0


def apply_inserts():
    """put the shots staged with `after(k)` in their places (see `after`)"""
    import re
    ins = S.pop('inserts', [])
    if not ins:
        return 0
    groups = {}
    for s in ins:
        groups.setdefault(s.pop('_after'), []).append(s)
    for k in sorted(groups, reverse=True):
        new = groups[k]
        start = sum(x['dur'] for x in S['shots'][:k])
        add = sum(x['dur'] for x in new)
        for l in S['lines']:
            if l['t'] >= start - 1e-6:
                l['t'] = round(l['t'] + add, 3)
        for c in S['cues']:
            if c['t'] >= start - 1e-6:
                c['t'] = round(c['t'] + add, 3)
        for c in S['captions']:
            if c['t0'] >= start - 1e-6:
                c['t0'] = round(c['t0'] + add, 3)
                c['t1'] = round(c['t1'] + add, 3)
        t = start
        for x in new:
            for c in x.pop('_cues'):
                c['t'] = round(c['t'] + t, 3)
                S['cues'].append(c)
            t += x['dur']
        S['shots'][k:k] = new
        n = len(new)
        S['accept'] = [dict(a, gap=re.sub(r'@(\d+)$', lambda m: '@' + str(int(m.group(1)) + n if int(m.group(1)) > k else int(m.group(1))), a['gap'])) for a in S['accept']]
        S['T'] += add
    S['accept'] += S.pop('accept_final', [])
    return len(ins)


def cue(t, name, gain=-6.0, **kw):
    c = {'t': round(t, 3), 'file': snd(name), 'gain': gain}
    c.update(kw)
    if S.get('after') is not None and S.get('inserts'):
        S['inserts'][-1]['_cues'].append(c)
        return
    S['cues'].append(c)


def fx(kind, on, at, **kw):
    f = {'type': kind, 'on': on, 't': at}
    f.update(kw)
    return f


# the things that are items of the game in the library (beach-props.py, `item`): held, they are the game's own size
# whatever `scale` says; lying or flying by themselves they are one block at scale 1, where the cells of before were
# 16 to a block, so their `scale` is taken 16 times
ITEMS = {'spade', 'spade_gold', 'spade_wood', 'slice', 'shovel', 'shovel_gold', 'bucket', 'water_bucket', 'clock', 'cake_item'}


def prop(kind, at, **kw):
    p = {'kind': kind, 'at': [round(v, 3) for v in at]}
    for k, v in kw.items():
        p[k] = [round(x, 3) if isinstance(x, (int, float)) else x for x in v] if isinstance(v, (list, tuple)) else v
    if kind in ITEMS and 'hand' not in p and isinstance(p.get('scale'), (int, float)):
        p['scale'] = round(p['scale'] * 16, 3)
    return p


def swim(kind, a, b, dur, t0=0.0, scale=1.0, seg=0.45, arc=0.1, splash=0.4, yaw=None, spin=0.0, wag=12.0):
    """a thing that swims from a to b (studs, [x, z]) in a shot: in pieces of `seg` seconds, each rising and dipping a
    little (the bob of a swim), turned along its way (its front is -x), with splashes of the game at its place every
    `splash` seconds. Returns (props, fx)."""
    import math
    dx, dz = b[0] - a[0], b[1] - a[1]
    y0 = yaw if yaw is not None else round(math.degrees(math.atan2(dz, -dx)), 1)
    n = max(1, round(dur / seg))
    props, fxs = [], []
    for k in range(n):
        u0, u1 = k / n, (k + 1) / n
        p0 = [a[0] + dx * u0, SEA_Y, a[1] + dz * u0]
        p1 = [a[0] + dx * u1, SEA_Y, a[1] + dz * u1]
        extra = {'t0': round(t0 + dur * u0, 3)} if k else {}
        if k < n - 1:
            extra['t1'] = round(t0 + dur * u1, 3)
        w0, w1 = (wag, -wag) if k % 2 == 0 else (-wag, wag)          # a fin wags from side to side as it swims (#266)
        props.append(prop(kind, p0, to=p1, tm=round(t0 + dur * u0, 3), dur=round(dur / n, 3), arc=arc * (1 if k % 2 == 0 else -0.6),
                          scale=scale, yaw=round(y0 + spin * u0 + w0, 1), spin=round(spin / n + (w1 - w0), 1), **extra))
    if splash:
        k = 0
        while k * splash < dur - 0.1:
            u = k * splash / dur
            fxs.append({'type': 'splash', 't': round(t0 + k * splash, 2), 'at': [round(a[0] + dx * u, 2), SEA_Y + 0.2, round(a[1] + dz * u, 2)], 'count': 6})
            k += 1
    return props, fxs


def fin_bob(kind, at, dur, t0=0.0, scale=0.14, yaw=0.0, y=None, seg=0.4, bob=0.18, wag=10.0):
    """a fin standing in the water: it rises and dips a little and wags from side to side (the owner, 26.11, #254: a fin
    standing still read as a freeze-frame). Returns props."""
    y = SEA_Y - 0.4 if y is None else y
    n = max(1, round(dur / seg))
    out = []
    for k in range(n):
        a0, a1 = (bob, -bob) if k % 2 == 0 else (-bob, bob)
        w0, w1 = (wag, -wag) if k % 2 == 0 else (-wag, wag)
        e = {'t0': round(t0 + k * dur / n, 3)} if k else ({'t0': t0} if t0 else {})
        if k < n - 1:
            e['t1'] = round(t0 + (k + 1) * dur / n, 3)
        out.append(prop(kind, [at[0], round(y + a0, 3), at[1]], to=[at[0], round(y + a1, 3), at[1]], tm=round(t0 + k * dur / n, 3), dur=round(dur / n, 3),
                        scale=scale, yaw=round(yaw + w0, 1), spin=round(w1 - w0, 1), **e))
    return out


def yaw_to(frm, to):
    """the yaw that turns a body at `frm` to face `to` (studs, [x, z]): the engine's yaw 0 faces -z, 90 faces -x (the
    owner, 25.11: «персонажи в разные стороны смотрят»: the old plans took 90 for +x and turned heroes their backs)"""
    import math
    return round(math.degrees(math.atan2(-(to[0] - frm[0]), -(to[1] - frm[1]))), 1)


def critter(frames, at, to=None, t0=0.0, t1=None, every=0.12, tm=0.0, dur=None, scale=1 / 12, yaw=None, arc=0.0, y=0.0, ground=None):
    """a creature that moves by the frames of its model (game_cells.py: chicken, chicken_step1 ...), shown in turn every
    `every` seconds from t0 to t1, on its way (from `at` to `to` between tm and tm + dur, turned along it: the front of a
    model is -x). One record for its whole time (the engine, 26.11: a record a frame made the crab blink out between
    them and walk on the air, #276-#278; 442 records of crab in part 5): `ground` stands it on what is under it, as a
    crab or a chicken on the sand does; a creature in the air (an arc, a height) or in the water is not grounded.
    Returns props."""
    import math
    at = [at[0], y, at[1]] if len(at) == 2 else list(at)
    if to is not None:
        to = [to[0], y, to[1]] if len(to) == 2 else list(to)
        if yaw is None:
            yaw = round(math.degrees(math.atan2(to[2] - at[2], -(to[0] - at[0]))), 1)
    if ground is None:
        high = max(at[1], to[1] if to is not None else at[1]) > 0.6 or (to is not None and arc > 0.6)
        ground = frames[0].startswith(('crab', 'chicken')) and not high
    e = {'frames': list(frames), 'every': every, 't0': round(t0, 3)}
    if t1 is not None:
        e['t1'] = round(t1, 3)
    if to is not None:
        e.update(to=to, tm=tm, dur=dur if dur is not None else (t1 if t1 is not None else 8.0) - tm, arc=arc)
    if ground:
        e['ground'] = True
    return [prop(frames[0], at, scale=scale, yaw=yaw or 0, **e)]


def worn_crab(part='Head', at=(0, -0.15, -0.75), turn=(0, 90, 0), scale=1 / 26, t0=0.0, t1=8.0, every=0.14):
    """the crab on a body: on the nose (the head, its front to the face) or in a hand (part 'Right Arm', at the fist),
    its claws snapping by frames; worn, so it goes where the body goes (the owner, 25.11, #132: «краб левитирует»)"""
    frames, out, t, k = ['crab_snap', 'crab'], [], t0, 0
    while t < t1 - 1e-3:
        out.append({'kind': frames[k % 2], 'part': part, 'at': list(at), 'scale': scale, 'turn': list(turn),
                    't0': round(t, 2), 't1': round(min(t1, t + every), 2)})
        t += every
        k += 1
    return out


def lens(who_at, look_at, dist=7.0, h=4.4, side=2.0, aim=None):
    """eye and look of a lens before a body at `who_at` that faces `look_at` (studs, [x, z]): `dist` studs out along its
    gaze, `side` to its right, at the height `h`, aimed at its head (or `aim`)"""
    import math
    dx, dz = look_at[0] - who_at[0], look_at[1] - who_at[1]
    n = math.hypot(dx, dz) or 1
    fx_, fz_ = dx / n, dz / n
    return [who_at[0] + dist * fx_ - side * fz_, h, who_at[1] + dist * fz_ + side * fx_], [who_at[0], aim if aim is not None else h - 0.2, who_at[1]]


def top(at, h=12.0):
    """eye and look of a lens straight down over a point (studs, [x, z])"""
    return [at[0] + 0.4, h, at[1] + 0.6], [at[0], 0.0, at[1]]


def action(name):
    """the scenarist's action for a part (tools/act_<part>.py), staged in the part's own names: exec'd by the part"""
    return open(os.path.join(HERE, f'act_{name}.py'), encoding='utf-8').read()


def bob(acts, t0, t1, every=0.9, lift=0.2):
    """a body on the water rocks on the waves: small rises from t0 to t1 where its actions do not lift it already"""
    busy_lift = [(a.get('t', 0), a.get('t', 0) + a.get('dur', 0.5)) for a in acts if 'lift' in a]
    t, out = t0, []
    while t < t1 - 0.3:
        if not any(s - 0.2 < t + every and t < e + 0.1 for s, e in busy_lift):
            out.append({'t': round(t, 2), 'lift': lift, 'dur': round(min(every, t1 - t), 2), 'ease': 'smooth'})
        t += every
    return acts + out


def say(t, who, text, dur, key=None):
    """a line: shown only as mouth movement (no subtitles, as the owner asked for the first video); its take, when the
    voice script has made it, sets how long it lasts and moves the mouth by its loudness"""
    S['said'] = S.get('said', 0) + (0 if key else 1)
    n = S['said']
    lid = key or f"{S['id']}_{n:02d}"
    if lid in CUT:
        return
    l = {'t': round(t, 3), 'who': who, 'text': text, 'dur': dur, 'sub': False, 'id': lid}
    take = f'{VOICE}/{lid}.wav'
    l['room'] = dur
    if os.path.exists(take):
        l['voice'] = take
        # the check of the standard counts a line for as long as its `dur` says: the take's own length
        l['dur'] = round(take_seconds(take), 2)
    S['lines'].append(l)


def busy(a, b, t0, t1, step=0.5, face=None):
    """the body takes the pose `a` at t0 and holds it. Before 25.11.2026 this put two poses in turn every `step` seconds
    to pass the engine's rule against a body standing idle; on the screen it read as twitching (the owner, #151, #169:
    «они просто стоят на месте и просто дёргаются»). A body that listens or looks on is at rest for the engine now
    (its rules idle, still and frozen do not ask it to move), and work is shown by what is done: a thing that moves, an
    effect of the game, a step, a hand that goes to the thing. `b`, `t1` and `step` stay for the calls that name them."""
    e = {'t': round(t0, 2), 'pose': a}
    if face:
        e['face'] = face
    return [e]


def cast(t0, t1, first='push_hands', then='power_spread', every=0.8):
    """a body that works a power by the beat (the coordinator, 26.11: the hero of a shot does what its beat is, not a
    sway; the standard counted the sister frozen in one pose while her castle rose): it thrusts its hands, spreads them,
    thrusts again, a beat every `every` seconds, a pose to the next over 0.3 s"""
    out, t, k = [], t0, 0
    while t < t1 - 0.3:
        out.append({'t': round(t, 2), 'pose': first if k % 2 == 0 else then, 'dur': 0.3})
        t += every
        k += 1
    return out


def thrust(t, wind='power_spread', push='push_hands'):
    """one beat of a power: the arms wide, then the thrust of the hands at `t` (as the wall or the tower pops up)"""
    return [{'t': 0.0, 'pose': wind}, {'t': round(t, 2), 'pose': push, 'dur': 0.2}]


def sway(t0, t1, deg=3.0, every=0.9, lift=0.0):
    """a body at rest shifts its weight: the whole body turns a few degrees to one side, to the other, and at the end
    back to where it stood (in place of the engine's cycle «shake», which swings the head ±30 degrees: the manager, 25.11,
    #114, #119, #121-#123). Without the little lift of before (0.07 every 0.9 s): on the screen it was trembling knees
    (the owner, 25.11, #150), and the engine no longer asks a body at rest to move"""
    out, t, k, at = [], t0, 0, 0.0
    while t + 0.3 < t1:
        last = t + every >= t1 - 0.3
        target = 0.0 if last else (deg if k % 2 == 0 else -deg)
        d = min(every, t1 - t)
        if abs(target - at) > 1e-6:
            out.append({'t': round(t, 2), 'turn': round(target - at, 2), 'dur': round(d * 0.8, 2), 'sway': True})
        if lift:
            out.append({'t': round(t + 0.05, 2), 'lift': lift, 'dur': round(d * 0.7, 2), 'sway': True})
        at = target
        t += every
        k += 1
    return out


def snore(t0, dur):
    return [{'t': t0, 'do': 'snore', 'ddur': dur}]


def shake(t0, dur, hz=1.0):
    """a shudder (fear, cold, a sneeze): the body turns a little to one side and the other, quickly, and comes back. Not
    the engine's cycle «shake» (it swings the head ±30 degrees: #114, #119, #121-#123) and not hops (they read as
    trembling knees: the owner, #136)"""
    # no lift (the engineer, 26.11: 85 little hops of 0.05 read as legs twitching: «все дёргаются в такт»)
    return sway(t0, t0 + dur, deg=6.0, every=max(0.4, 0.8 / max(hz, 0.5)), lift=0.0)

def accept(gap, why):
    S['accept'].append({'gap': gap, 'why': why})


def accept_final(gap, why):
    """an accepted gap by the shot's number in the finished part (after the action is put in): not renumbered"""
    S.setdefault('accept_final', []).append({'gap': gap, 'why': why})


def stretch_ways(shot, old, new):
    """a shot grown from `old` to `new` seconds (pace, air): a way walked or a thing moving to the old end goes on to the
    new end, so the body does not stop dead in its stride for the added tail (the owner, 25.11, #142: «странный стоп
    кадр» — JJ froze running on the pier for the 0.44 s a line added to the shot)"""
    for a in shot['actors'].values():
        for x in a.get('act', []):
            if ('walk' in x or 'move' in x) and x.get('t', 0) + x.get('dur', 0.22) >= old - 0.15:
                x['dur'] = round(new - 0.05 - x.get('t', 0), 3)
    for p in shot.get('props', []):
        if 'to' in p and p.get('tm', 0) + p.get('dur', 0.4) >= old - 0.15 and 't1' not in p:
            p['dur'] = round(new - 0.05 - p.get('tm', 0), 3)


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
        stretch_ways(S['shots'][k], old, old + need)
        # the added tail is not a still frame (the engine's idle and pause): every body in the shot keeps moving a
        # little through it, the head and the body swaying as it listens or speaks
        for a in S['shots'][k]['actors'].values():
            pass                      # (the grown tail lives by fidget's one sway over the shot)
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


def extra_lines(pid):
    """the lines added to fill the silences the standard measures (extra_lines.py: by shot and second in it)"""
    try:
        from extra_lines import EXTRA
    except ImportError:
        return
    starts, t = [], 0.0
    for s in S['shots']:
        starts.append(t)
        t += s['dur']
    for n, (k, off, who, text) in enumerate(EXTRA.get(pid, []), 1):
        say(round(starts[k - 1] + off, 3), who, text, max(0.8, 0.07 * len(text) + 0.4), key=f'{pid}_x{n:02d}')


def unlate(cut=0.2, line=0.25):
    """the standard's rule of a dialogue's pace: a line starts at most `cut` after the cut of its shot, or `line` after
    the line before it; a line that waits longer is moved to start in time"""
    starts, t = [], 0.0
    for s in S['shots']:
        starts.append(t)
        t += s['dur']
    heard, moved = -1e9, 0
    for l in sorted(S['lines'], key=lambda l: l['t']):
        c = max([st for st in starts if st <= l['t'] + 1e-6], default=0.0)
        after_line = heard > c
        wait = l['t'] - max(c, heard)
        if wait > (line if after_line else cut) + 1e-6:
            l['t'] = round(max(c, heard) + (line if after_line else cut) - 0.05, 3)
            moved += 1
        heard = max(heard, l['t'] + l['dur'])
    return moved


def sea_life():
    """what every shot of the sea has: the buoys of the swimming line as models (those the lens can reach), and the
    bob of a body in the water (the owner, 24.11: Mikey rocks a little on the water)"""
    import math
    for k, s in enumerate(S['shots'], 1):
        eye = s['cam']['eye']
        near = [b for b in BUOYS if math.hypot(b[0] - eye[0], b[1] - eye[2]) < 180]
        if near:
            s.setdefault('props', []).extend(prop('seabuoy', [bx, SEA_Y - 0.6, bz], scale=0.22) for bx, bz in near)
        for a in s['actors'].values():
            pl = a['place']
            if len(pl) > 3 and pl[3] <= -1.5:
                a['act'] = bob(a.get('act', []), 0.0, s['dur'])
        for who, a in s['actors'].items():
            pl = a['place']
            if len(pl) > 3 and pl[3] <= -1.5:
                why = 'в воде по пояс: море в движке из блоков, ноги в нём и в песке под ним'
                accept(f'ground {who}@{k}', why)
                accept(f'wall {who}@{k}', why)


SLEEP = ('sleep', 'lie', 'lying', 'dead', 'faint')


def fidget(gap=0.6):
    """the standard's rule against a body standing still (still: under 10% of its time on the screen, frozen: never a
    second in a row): where an actor of a shot has no action for `gap` seconds or more, it sways a little as a listener
    does (a sleeper is left to sleep)"""
    for k, s in enumerate(S['shots'], 1):
        for who, a in s['actors'].items():
            acts = a.get('act', [])
            poses = [str(a.get('pose', ''))] + [str(x.get('pose', '')) for x in acts if 'pose' in x]
            if any(x.get('do') == 'snore' for x in acts) or any(w in p_ for p_ in poses for w in SLEEP + ('lying', 'sleep_back', 'sit', 'hole', 'pit')):
                # a sleeper, a body sitting on the sand or buried in it: it rests, its life is the breath of the engine
                # and the turn of its head to who speaks (no swing of the head: the manager, #114, #119, #121-#123)
                accept(f'frozen {who}@{k}', 'лежит, сидит или закопан в песок: покой задуман')
                accept(f'idle {who}@{k}', 'лежит, сидит или закопан в песок: покой задуман')
                if any(x.get('do') == 'snore' for x in acts) or any(w in poses[0] for w in SLEEP):
                    continue
            if a.get('life') is False:
                # set still on purpose (the manager, #114: «убери дергание головы»): no sway at all
                for g in ('frozen', 'idle'):
                    accept(f'{g} {who}@{k}', 'герой нарочно стоит спокойно и смотрит вдаль')
                continue
            busy_until, holes = 0.0, []
            marks = sorted([x.get('t', 0.0) for x in acts if 'cycle' not in x])
            spans = [(x.get('t', 0.0), x.get('t', 0.0) + x.get('cdur', 0.0)) for x in acts if 'cycle' in x]
            t = 0.0
            for m in marks + [s['dur']]:
                if m - t >= gap and not any(c0 <= t + 0.1 and c1 >= m - 0.1 for c0, c1 in spans):
                    holes.append((t, m))
                t = max(t, m)
            # one sway over the whole shot where the body has a hole without action or never steps nor jumps (sways laid
            # over each other added up their turns: the body crept round and shivered, the coordinator, 25.11)
            moves = any(('walk' in x or 'move' in x or 'lift' in x) for x in acts)
            turns = any('turn' in x and not x.get('sway') for x in acts)
            swayed = sum(x.get('cdur', 0) for x in acts if 'cycle' in x)
            # a walker or a body that turns round has its own motion; a sway over it slid its feet
            if not any(x.get('sway') for x in acts) and not any('walk' in x or 'move' in x for x in acts) and not turns                     and (holes or (not moves and swayed < 0.5 * s['dur'])):
                acts.extend(sway(0.05, s['dur']))
            a['act'] = acts


# the hands a body talks with, by its face (no pose that brings a hand over the face or points into the lens: the rule
# hand of the standard, and a finger at the lens reads as a hand over the face)
TALK = {
    'anger': ['angry_fists', 'hands_on_hips'], 'shout': ['angry_fists', 'hands_on_hips'],
    'joy': ['open_palms_explain', 'hands_up_small', 'point_side_happy'], 'laugh': ['open_palms_explain', 'hands_up_small'],
    'smug': ['arms_crossed_smug', 'evil_rub_hands', 'hands_on_hips'],
    'surprise': ['hands_up_small', 'open_palms_explain'],
    'worry': ['stand_worried', 'open_palms_explain', 'shrug'], 'fear': ['stand_worried', 'hands_up_small'],
    'sad': ['shrug', 'stand_worried'],
}
TALK_CALM = ['open_palms_explain', 'shrug', 'hands_on_hips']
# a body in these poses has its hands taken (it sits, lies, swims, carries, holds, digs, runs, casts) or is in an
# action of its own: it is not given hands to talk with
NO_TALK = ('sit', 'lie', 'lying', 'sleep', 'swim', 'dig', 'carry', 'crouch', 'run', 'walk', 'float', 'power', 'fall', 'kneel',
           'crawl', 'hole', 'pit', 'hug', 'reach', 'eat', 'hold', 'throw', 'wind_up', 'punch', 'scream', 'cower', 'flinch', 'drag',
           'pull', 'push', 'salute', 'wave', 'dizzy', 'look_at_phone', 'trophy', 'cheer', 'jump', 'dance', 'cry', 'climb', 'sneak')


def line_beats(text, t0, t1):
    """the moments of a line to gesture on (the coordinator, 26.11 07:55: a gesture every 0.9 s read as a metronome and
    brought back #258, #264): the start of a phrase and its stressed words (capitals, «!» and «?», long words), 2-3 a
    line by its length, at least 0.7 s apart, no hold over 1.3 s (the standard's frozen). The words are laid over the
    line by their letters, as the engine's wordsOfTake does without an alignment. The same rule as the x scenes'
    ext_lib.line_beats."""
    import math
    import re
    text = text or ''
    total = max(0.6, t1 - t0)
    words, pos, cands = re.findall(r"\S+", text), 0, []
    L = max(1, len(text))
    for i, w in enumerate(words):
        j = text.find(w, pos)
        pos = j + len(w)
        tw = t0 + 0.05 + total * j / L
        c = re.sub(r"[^\w']", '', w)
        score = (3 if i == 0 or re.search(r"[.!?,…]$", words[i - 1]) else 0) + (3 if c.isupper() and len(c) > 1 else 0) + \
                (2 if w.endswith(('!', '?')) else 0) + (1 if len(c) >= 6 else 0)
        if tw < t1 - 0.3:
            cands.append((tw, score))
    n = max(2, math.ceil((total - 0.3) / 1.3)) if total > 1.4 else 1
    picked = []
    for tw, sc in sorted(cands, key=lambda c: (-c[1], c[0])):
        if len(picked) >= n:
            break
        if all(abs(tw - q) >= 0.7 for q in picked):
            picked.append(tw)
    if not picked:
        picked = [t0 + 0.1]
    while True:
        marks = sorted([t0] + picked + [t1])
        g, x = max((y - x, x) for x, y in zip(marks, marks[1:]))
        if g <= 1.3:
            break
        picked.append(x + g / 2)
    return sorted(round(x, 2) for x in picked)


def talk_gestures():
    """(the coordinator, 26.11, by the owner's notes #284, #286: «ничего не происходит, просто стоят»; the standard's still
    and frozen counted the hero of a shot standing through its own line): a body that says a line standing, its hands
    free and still through it, talks with its hands by its face: a gesture on the start of a phrase and on its stressed
    words (line_beats: 2-3 a line), the pose held between them, its own pose back after the line. No hop, no sway."""
    starts, t = [], 0.0
    for sh in S['shots']:
        starts.append(t); t += sh['dur']
    n = 0
    for l in S.get('lines', []):
        l0, l1 = l['t'], l['t'] + l.get('dur', 0)
        beats = line_beats(l.get('text', ''), l0, l1)
        for si, sh in enumerate(S['shots']):
            a0, a1 = starts[si], starts[si] + sh['dur']
            if min(l1, a1) - max(l0, a0) < 0.6:
                continue
            a = sh['actors'].get(l['who'])
            # (a body afloat or waist-deep has its hands in the water; knee-deep, as JJ and the sister at the shore, it talks)
            if not a or a.get('life') is False or a.get('props') or (len(a.get('place', [])) > 3 and a['place'][3] <= -1.5):
                continue
            acts = a.get('act', [])
            poses = [str(a.get('pose', ''))] + [str(x.get('pose', '')) for x in acts if 'pose' in x]
            if any(w in p for p in poses for w in NO_TALK):
                continue
            # (the line's stretch in this shot, times of the shot)
            s0, s1 = max(l0, a0) - a0, min(l1, a1) - a0
            if any(('walk' in x or 'move' in x or 'dig' in x) and x.get('t', 0) < s1 and x.get('t', 0) + x.get('dur', 0) > s0 for x in acts):
                continue
            own = [x for x in acts if 'pose' in x and s0 - 0.1 <= x.get('t', 0) <= s1]
            if len(own) >= 2:
                continue
            # the face it says the line with, and the pose it stands in
            face, base = str(a.get('face', 'calm')), str(a.get('pose', 'stand_neutral'))
            for x in sorted(acts, key=lambda y: y.get('t', 0)):
                if x.get('t', 0) <= s0 + 0.05:
                    face = str(x.get('face', face)); base = str(x.get('pose', base))
            talk = next((v for k, v in TALK.items() if face.startswith(k)), TALK_CALM)
            talk = [q for q in talk if q != base] or talk
            added, k = [], 0
            for b in beats:
                g = b - a0
                if g < max(0.0, s0 - 0.1) or g > s1 - 0.3:
                    continue
                if any('pose' in x and abs(x.get('t', 0) - g) < 0.35 for x in acts):
                    continue
                added.append({'t': round(max(0.02, g), 2), 'pose': talk[k % len(talk)], 'dur': 0.3})
                k += 1
            if not added:
                continue
            back = s1 + 0.15
            if back < sh['dur'] - 0.2 and not any('pose' in x and x.get('t', 0) > s1 - 0.1 for x in acts):
                added.append({'t': round(back, 2), 'pose': base, 'dur': 0.3})
            a['act'] = acts + added
            n += 1
    return n


def waves():
    """a wave is a hand that waves: where a body stands in the pose wave_hi and the plan gives it no cycle of a wave,
    the engine's wave (the arm beside the head, side to side twice a second) for the time of that pose (the standard
    counted the raised arm as a body standing still: part 7, Mikey's hello)"""
    n = 0
    for s in S['shots']:
        for a in s['actors'].values():
            acts = a.get('act', [])
            if any(x.get('cycle') == 'wave' for x in acts):
                continue
            marks = sorted([(0.0, str(a.get('pose', '')))] + [(x.get('t', 0.0), str(x['pose'])) for x in acts if 'pose' in x])
            add = []
            for i, (t, p) in enumerate(marks):
                if 'wave' not in p:
                    continue
                end = marks[i + 1][0] if i + 1 < len(marks) else s['dur']
                if end - t >= 0.45:
                    add.append({'t': round(t + 0.1, 2), 'cycle': 'wave', 'cdur': round(min(end - t - 0.15, 2.5), 2)})
            if add:
                a['act'] = acts + add
                n += 1
    return n


def foley():
    """the sound of what a body does in a shot without a word and without a sound (the standard's rule empty: «в плане
    реплика, голосовая реакция или действие тела со звуком»; the owner: «тихие места»): a step or a run in the sand,
    a splash where it stands in the water, the rustle of clothes on a gesture. Quiet (-14 dB), at the first moves of the
    shot; a shot where nothing moves gets nothing (it is a still to be staged or named, not covered by a sound)"""
    starts, t = [], 0.0
    for sh in S['shots']:
        starts.append(t); t += sh['dur']
    cues = S["cues"]
    n = 0
    for si, sh in enumerate(S['shots']):
        a0, a1 = starts[si], starts[si] + sh['dur']
        if any(min(l['t'] + l.get('dur', 0), a1) - max(l['t'], a0) > 0.15 for l in S.get('lines', [])):
            continue
        if any(a0 - 1e-6 <= c.get('t', 0) < a1 for c in cues):
            continue
        marks = []
        for who, a in sh['actors'].items():
            wet = len(a.get('place', [])) > 3 and a['place'][3] < -0.5
            for x in a.get('act', []):
                if x.get('t', 0) >= sh['dur'] - 0.1 or x.get('do') == 'snore':
                    continue
                if 'walk' in x or 'move' in x:
                    marks.append((x.get('t', 0) + 0.15, 'liquid/swim{}' if wet else 'block/sand/sand{}', 4 if x.get('run') else 2))
                elif 'pose' in x and x.get('t', 0) > 0.02 and not x.get('sway'):
                    marks.append((x.get('t', 0), 'liquid/swim{}' if wet else 'item/armor/equip_leather{}', 1))
                elif 'dig' in x:
                    marks.append((x.get('t', 0) + 0.2, 'block/sand/sand{}', 2))
        if not marks:
            continue
        marks.sort()
        k = 0
        for tm, name, count in marks[:2]:
            for j in range(count if name.startswith('block/sand') else 1):
                at = tm + j * 0.32
                if at >= sh['dur'] - 0.05:
                    break
                num = 1 + (si * 3 + k) % (4 if 'leather' in name else 8 if 'sand' in name else 10)
                cues.append({'t': round(a0 + at, 3), 'file': snd(name.format(num)), 'gain': -14})
                k += 1
        n += 1
    cues.sort(key=lambda c: c.get('t', 0))
    return n


def air(need=1.52):
    """the music gets the end of a part to itself (the standard's air: 1.5 s without speech after the last line)"""
    if not S['lines']:
        return
    end = max(l['t'] + l['dur'] for l in S['lines'])
    total = sum(s['dur'] for s in S['shots'])
    if total - end < need:
        last = S['shots'][-1]
        more = round(need - (total - end) + 0.05, 2)
        old = last['dur']
        last['dur'] = round(old + more, 3)
        stretch_ways(last, old, old + more)
        pass                          # (the grown tail lives by fidget's one sway over the shot)
        S['T'] += more


# a gesture that brings a hand before the face of the shot's hero, and one that says the same with the face clear (the
# standard's hand: the owner, 20.11: «рука чтобы не перекрывал голову»)
CLEAR_FACE = {'fist_pump': 'proud_hands_hips', 'hand_on_chest': 'hands_on_hips', 'point_forward': 'point_side_happy',
              'thinking_chin': 'head_tilt_curious', 'jump_joy': 'hands_up_small', 'scream_arms_up': 'scared_hands_up'}


def clear_faces():
    for s in S['shots']:
        a = s['actors'].get(s['cam'].get('on'))
        if not a or s.get('keep_hands'):
            continue
        if a.get('pose') in CLEAR_FACE:
            a['pose'] = CLEAR_FACE[a['pose']]
        for x in a.get('act', []):
            if x.get('pose') in CLEAR_FACE:
                x['pose'] = CLEAR_FACE[x['pose']]


def turn_to_gaze():
    """the body of who looks at a point of a shot (its gaze) turns to it, within what the neck can turn the rest (a yaw
    of 0 faces -z); a walker keeps his way"""
    import math
    for sh in S['shots']:
        g = sh.get('gaze')
        if not g:
            continue
        if g.get('on'):
            tx, tz = sh['actors'][g['on']]['place'][:2]
        else:
            tx, tz = g['at'][0], g['at'][2]
        for w in g.get('who', []):
            a = sh['actors'].get(w)
            if not a or any('walk' in x for x in a.get('act', [])):
                continue
            pl = a['place']
            want = math.degrees(math.atan2(-(tx - pl[0]), -(tz - pl[1])))
            off = (want - pl[2] + 540) % 360 - 180
            if abs(off) > 45:
                pl[2] = round(pl[2] + off - math.copysign(30, off), 1)


def front_cams(away=115):
    """the owner, 24.11, again and again: «камера в спину». Where the hero of a shot (the lens's `on`) turns his back
    to the lens (his face more than `away` degrees from it), the lens goes round to his front: the eye and the point it
    looks at are mirrored across the plane through him square to the way he faces (a walker faces his way).
    A shot that means to show a back says so with `back=True`."""
    import math
    moved = 0
    for sh in S['shots']:
        c = sh['cam']
        a = sh['actors'].get(c.get('on'))
        if not a or sh.get('back'):
            continue
        # a sleeper on his back has no back to show
        if any(w in str(a.get('pose', '')) for w in SLEEP) or any(x.get('do') == 'snore' for x in a.get('act', [])):
            continue
        ax, az, yaw = a['place'][0], a['place'][1], a['place'][2]
        # a lens from above (steeper than 50 degrees) shows no back: it stays as it is
        hd = math.hypot(c['eye'][0] - c['look'][0], c['eye'][2] - c['look'][2])
        if c['eye'][1] - c['look'][1] > 1.2 * hd:
            continue
        f = (-math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)))
        for x in a.get('act', []):
            if 'walk' in x and x['walk']:
                wx, wz = x['walk'][0]
                d = math.hypot(wx - ax, wz - az)
                if d > 0.5:
                    f = ((wx - ax) / d, (wz - az) / d)
                break
        v = (c['eye'][0] - ax, c['eye'][2] - az)
        n = math.hypot(*v)
        if n < 0.5:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (v[0] * f[0] + v[1] * f[1]) / n))))
        if ang <= away:
            continue
        def mirror(px, pz):
            dx, dz = px - ax, pz - az
            k = dx * f[0] + dz * f[1]
            return ax + dx - 2 * k * f[0], az + dz - 2 * k * f[1]
        if sh.get('side'):
            # round to his side instead (a thing he works on stands before him): a quarter turn round him
            sgn = 1 if sh['side'] is True else sh['side']
            def mirror(px, pz):
                dx, dz = px - ax, pz - az
                return ax - sgn * dz, az + sgn * dx
        ex, ez = mirror(c['eye'][0], c['eye'][2])
        lx, lz = mirror(c['look'][0], c['look'][2])
        c['eye'] = [round(ex, 3), c['eye'][1], round(ez, 3)]
        c['look'] = [round(lx, 3), c['look'][1], round(lz, 3)]
        moved += 1
        if os.environ.get('EP2_CAMS'):
            print('FLIP', S.get('id'), S['shots'].index(sh) + 1, c.get('on'), file=__import__('sys').stderr)
    return moved


DIG_POSES = ('dig', 'push_hands', 'look_down', 'hold_item_forward')


def digs():
    """who digs, digs as the game's shovel digs (the engine's action `dig`, 25.11.2026; the owner: «если они копают,
    очевидно лопаты должны в песок вставляться», the manager #193 «копать в присяде», #200): a body in the pose `dig`
    that stays where it is (no walk) squats, drives the blade into the sand a stud and a half before it and half a stud
    to its right hand, pushes and throws, every 0.85 s or so, for the whole shot, a shovel in the right hand (a bucket
    or another thing it holds stays in its hand). Its turns of two poses (dig / push_hands / look_down) and its sways
    go: the dig is its motion. The sand's crumbs and sound come from the engine's effects, so the plan's crumbs on a
    digger go too. Not in the water (Mikey paddles there in the pose `dig`)."""
    import math
    n = 0
    for sh in S['shots']:
        k = 0
        for who, a in sh['actors'].items():
            acts = a.get('act', [])
            poses = [a.get('pose')] + [x.get('pose') for x in acts if x.get('pose')]
            pl = a['place']
            dry = not (len(pl) > 3 and pl[3] < 0)
            # (the engine's rule continuity, 26.11: a digger with no shovel in a shot between two with it, part 5 shots 21
            # and 25: a dig too short for the engine's action, or one that starts in the middle of the shot): whoever
            # digs on the sand has the shovel in the hand
            if dry and 'dig' in poses and not [q for q in a.get('props', []) or [] if q.get('hand')]:
                a['props'] = [{'kind': 'spade', 'hand': 'Right'}]
            if a.get('pose') != 'dig' and not (poses and poses[0] in DIG_POSES and 'dig' in poses):
                continue
            if not dry or any('walk' in x or 'move' in x for x in acts):
                continue
            other = [x for x in acts if x.get('pose') and x['pose'] not in DIG_POSES and x.get('t', 0) > 0.2]
            t1 = min([x['t'] for x in other] + [sh['dur']])
            if t1 < 0.9:
                continue
            yaw = math.radians(pl[2])
            f = (-math.sin(yaw), -math.cos(yaw))
            r = (-f[1], f[0])
            at = [round(pl[0] + 1.45 * f[0] + 0.5 * r[0], 2), 0.0, round(pl[1] + 1.45 * f[1] + 0.5 * r[1], 2)]
            t0 = 0.05 + 0.12 * k
            every = round(0.85 + 0.06 * (k % 3), 2)
            keep = [x for x in acts if not (x.get('pose') in DIG_POSES or x.get('sway') or ('turn' in x and x.get('sway')))]
            a['pose'] = 'stand_neutral'
            a['act'] = [{'t': round(t0, 2), 'dig': at, 'dur': round(max(0.8, t1 - t0 - 0.1), 2), 'every': every}] + keep
            held = [q for q in a.get('props', []) if q.get('hand')]
            if not held:
                a['props'] = [{'kind': 'spade', 'hand': 'Right'}]
            a.pop('wear', None) if all(str(w.get('kind', '')).startswith('spade') for w in a.get('wear', [])) else None
            sh['fx'] = [x for x in sh.get('fx', []) if not (x.get('type') == 'crumbs' and x.get('on') == who)]
            k += 1
            n += 1
    return n


def slow_hops():
    """a hop of fright lasts at least 0.35 s (the engineer, 26.11: 96 hops shorter than 0.4 s read as the legs twitching)"""
    for sh in S['shots']:
        for a in sh['actors'].values():
            for x in a.get('act', []):
                if isinstance(x.get('lift'), (int, float)) and 'walk' not in x and 'move' not in x and x.get('dur', 0.22) < 0.35:
                    x['dur'] = 0.35


def lying_snores():
    """a sleeper on his back snores with his chest and chin rising (the engine's `lying`), not with his head going back
    into a pillow that is not there (the owner, 24.11: JJ asleep on the towel lay crooked)"""
    for s in S['shots']:
        for a in s['actors'].values():
            # the engine's lying_back has no drop: the body lay a block and a half over the towel (the owner, 25.11:
            # «ливитирует jj»); sleep_back is the same lie with its drop to the ground
            if a.get('pose') == 'lying_back':
                a['pose'] = 'sleep_back'
            for x in a.get('act', []):
                if x.get('pose') == 'lying_back':
                    x['pose'] = 'sleep_back'
    for s in S['shots']:
        for a in s['actors'].values():
            lying = any(w in str(a.get('pose', '')) for w in ('lying', 'sleep_back')) or any(w in str(x.get('pose', '')) for x in a.get('act', []) for w in ('lying', 'sleep_back'))
            if lying:
                for x in a.get('act', []):
                    if x.get('do') == 'snore':
                        x['lying'] = True


def game_creatures():
    """the old block props of creatures become models moving by their frames (the owner, 25.11: «курицу из майнкрафта
    настоящую двигающуюся качественно», «краб... моделька реальная и качественно анимацию»): a gull is the game's chicken
    flapping (game_cells.chicken_frames), a crab the crab of boxes, walking sideways when it goes somewhere and snapping
    its claws when it sits (on a nose, on the sand). The size is kept: the old crab was 4 cells wide, the new one 16."""
    import math
    for sh in S['shots']:
        props = sh.get('props')
        if not props:
            continue
        out = []
        for p in props:
            kind = p.get('kind')
            if kind not in ('gull', 'crab') or 'frames' in p:   # (a creature of critter() is one record already)
                out.append(p)
                continue
            t0, t1 = p.get('t0', 0.0), p.get('t1', 8.0)
            if kind == 'gull':
                frames, every, scale = ['chicken_flap1', 'chicken_flap2'], 0.09, 1 / 16
            elif 'to' in p and (max(p['at'][1], p['to'][1]) > 0.6 or p.get('arc', 0) > 0.6):
                # thrown: it tumbles through the air, its claws snapping (the owner, 26.11, #277, #278: it walked on the air)
                frames, every, scale = ['crab_snap', 'crab'], 0.07, p.get('scale', 0.3) * 0.17
            elif 'to' in p:
                frames, every, scale = ['crab_step1', 'crab', 'crab_step2', 'crab'], 0.11, p.get('scale', 0.3) * 0.17
            else:
                frames, every, scale = ['crab_snap', 'crab'], 0.16, p.get('scale', 0.3) * 0.17
            yaw = p.get('yaw', 0)
            flying = frames[0] == 'crab_snap' and 'to' in p
            if 'to' in p and not flying:
                dx, dz = p['to'][0] - p['at'][0], p['to'][2] - p['at'][2]
                if math.hypot(dx, dz) > 0.5:
                    yaw = round(math.degrees(math.atan2(dz, -dx)), 1) + (90 if kind == 'crab' else 0)   # a crab walks sideways
            # one record for its whole time (the engine, 26.11: frames, every; a crab on the sand stands on it)
            q = {kk: v for kk, v in p.items() if kk not in ('kind', 'scale', 'yaw', 'spin')}
            q.update(kind=frames[0], frames=frames, every=every, scale=round(scale, 4), yaw=yaw)
            if flying:
                q['spin'] = p.get('spin', 720)
            elif kind == 'crab' and max(p['at'][1], p.get('to', p['at'])[1]) <= 0.6:
                q['ground'] = True
            out.append(q)
        sh['props'] = out


# The parts staged before 25.11 took a yaw the mirror way round in x (their 90 meant «faces +x», the engine's 90 faces -x):
# their heroes who were meant to face each other stood back to back, the lens went round them to their faces (front_cams)
# and the owner saw «персонажи смотрят не туда, стоят спинами» (#99, #105-#109). Their yaws and turns are mirrored here;
# a shot staged with yaw_to (or by hand in the engine's way) says so with yaw_ok=True. part3 is staged anew with yaw_to.
# (part2v is not here: it was staged again on 24.11 in the engine's way; the referee facing his court showed it, #117)
LEGACY_YAW = {'part12', 'part4', 'part4m', 'part5', 'part6', 'part8', 'part8s', 'part8b', 'part9'}   # part7 staged anew 25.11


def mirror_legacy_yaw():
    if S['id'] not in LEGACY_YAW:
        return 0
    n = 0
    for sh in S['shots']:
        if sh.pop('yaw_ok', False):
            continue
        for a in sh['actors'].values():
            pl = a['place']
            if pl[2] % 180:
                pl[2] = round(-pl[2], 1)
                n += 1
            for x in a.get('act', []):
                if isinstance(x.get('turn'), (int, float)) and x['turn'] % 360:
                    x['turn'] = -x['turn']
    return n


def done(music=None):
    pid = S['id']
    game_creatures()
    for sh in S['shots']:
        if not S['id'] in LEGACY_YAW:
            sh.pop('yaw_ok', None)
    mirrored = mirror_legacy_yaw()
    if mirrored:
        print(f'{pid}: {mirrored} yaws of the old staging mirrored to the engine\'s way')
    extra_lines(pid)
    try:
        from extra_lines import GAZE
        for k, (on, who) in GAZE.get(pid, {}).items():
            S['shots'][k - 1]['gaze'] = {'on': on, 'who': who}
    except ImportError:
        pass
    try:
        added = apply_inserts()
        if added:
            print(f'{pid}: {added} shots of action put in after the shots they follow')
            game_creatures()
    except ImportError:
        pass
    lying_snores()
    turn_to_gaze()
    fronted = front_cams()
    if fronted:
        print(f'{pid}: {fronted} lenses moved round to the face of the hero')
    clear_faces()
    grown = pace()
    sea_life()
    moved = unlate()
    air()
    talked = talk_gestures()
    # the hero of a shot who stood through it with nothing to do in silence: its action by the beat (tools/beats.py)
    try:
        from beats import BEATS
        for n, roles in BEATS.get(pid, {}).items():
            if n <= len(S['shots']):
                for who, acts in roles.items():
                    if who == '_lens':   # a nudge of the lens: {'fov': 0.01} (the key of the shot made new, beats.py)
                        cam = S['shots'][n - 1]['cam']
                        for k, v in acts.items():
                            cam[k] = round(cam.get(k, 45) + v, 3)
                        continue
                    a = S['shots'][n - 1]['actors'].get(who)
                    if a is not None:
                        a['act'] = a.get('act', []) + [dict(x) for x in acts]
    except ImportError:
        pass
    # throws from a hand into a hand (the engine's ADR 0018, tools/beats.py THROWS)
    try:
        from beats import THROWS
        for n, kinds in THROWS.get(pid, {}).items():
            if n > len(S['shots']):
                continue
            sh = S['shots'][n - 1]
            for kind, patches in kinds.items():
                recs = [q for q in sh.get('props', []) if q.get('kind') == kind]
                for i, (q, patch) in enumerate(zip(recs, patches)):
                    if not patch:
                        continue
                    q.update(patch)
                    # (the first record thrown from a hand is in that hand from the start of the shot: its t0 had been the
                    # moment of the throw, when the ball was worn on the body before it)
                    if i == 0 and patch.get('from') and q.get('t0') is not None and abs(q.get('t0', 0) - q.get('tm', 0)) < 1e-6:
                        q.pop('t0')
                    who = patch.get('from')
                    if who and who.split('.')[0] in sh['actors']:
                        a = sh['actors'][who.split('.')[0]]
                        a['wear'] = [w for w in a.get('wear', []) if w.get('kind') != kind]
                        a['props'] = [w for w in a.get('props', []) or [] if w.get('kind') != kind]
    except ImportError:
        pass
    waved = waves()
    heard = foley()
    if heard:
        print(f'{pid}: {heard} shots of action without a word hear what is done')
    if waved:
        print(f'{pid}: {waved} bodies wave their hands')
    if talked:
        print(f'{pid}: {talked} speakers talk with their hands through their lines')
    fidget()
    dug = digs()
    slow_hops()
    if dug:
        print(f'{pid}: {dug} bodies dig as the game digs')
    if moved:
        print(f'{pid}: {moved} lines moved to start in time')
    for role in ('mikey_beach', 'mikey_float'):
        accept(f'face art {role}', 'лицо sick у Майки в этом видео не играет; Майки зелёный, и зелень sick движка меняет тон на 79% его кожи (у Майки эпизода 1 так же: mikey_suit, mikey_charmed)')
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
        # a flat item of the game in a hand (a bucket, a clock, a slice) faces the lens, not its edge (the coordinator,
        # 26.11, by the owner's #259, #265 «в руке непонятно что»; the x-scenes by ext_lib.flat_items_to_lens)
        'flat_items': 'lens',
        'cast': {k: {'role': CAST[k], 'outfit': 1} for k in sorted(used)},
        'speakers': {k: {'color': COLORS[k]} for k in sorted(used)},
        'shots': S['shots'],
        'lines': [{k: v for k, v in l.items() if k not in ('id', 'room')} for l in S['lines']],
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
    # the shot that changed against the plan as it was: the studio's «Вживую» follows the agent there (the owner, 25.11:
    # he wants to see live how the agent stages a scene)
    old = None
    try:
        old = json.load(open(os.path.join(out, 'plan.json'), encoding='utf-8'))['shots']
    except Exception:
        pass
    # written to a new file first, its effects added there, and put in place of the plan only when it differs: a plan
    # rewritten with the same content kept its time, so the studio does not take a drawn part for one that waits for its
    # redraw («план новее ролика»: 26.11, a part script writes several parts)
    new_file = os.path.join(out, 'plan.new.json')
    with open(new_file, 'w', encoding='utf-8') as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    # the effects of the game every action asks for (the engine's map), with their sounds
    import subprocess
    subprocess.run(['node', os.path.join(HERE, 'auto-effects.mjs'), new_file], check=True)
    plan_file = os.path.join(out, 'plan.json')
    if os.path.exists(plan_file) and open(plan_file, 'rb').read() == open(new_file, 'rb').read():
        os.remove(new_file)
    else:
        os.replace(new_file, plan_file)
    if old is not None:
        new = json.load(open(os.path.join(out, 'plan.json'), encoding='utf-8'))['shots']
        strip = lambda s: json.dumps({k: v for k, v in s.items() if k not in ('dur',)}, sort_keys=True)
        changed = [k + 1 for k in range(max(len(old), len(new))) if k >= len(old) or k >= len(new) or strip(old[k]) != strip(new[k])]
        if changed:
            what = f"планы {', '.join(map(str, changed[:8]))}{' ...' if len(changed) > 8 else ''}" + (f'; планов {len(old)} -> {len(new)}' if len(old) != len(new) else '')
            subprocess.run(['node', os.path.join(EP, '..', '..', 'studio', 'bin', 'event.mjs'), '--session', os.environ.get('EP2_SESSION', 'Ночь: пляж, правки'),
                            '--stage', 'plan', '--scene', f'ep2-beach/{pid}', '--shot', str(changed[0]), '--status', 'progress',
                            '--msg', f'ставлю {pid}: изменены {what}', '--quiet'], check=False)
    # the lines for the voice script: every part adds its own, the others kept
    os.makedirs(os.path.dirname(LINES_OUT), exist_ok=True)
    allines = json.load(open(LINES_OUT, encoding='utf-8')) if os.path.exists(LINES_OUT) else []
    was_of = {l['id']: l for l in allines if l['part'] == pid}
    allines = [l for l in allines if l['part'] != pid]
    for l in S['lines']:
        e = {'id': l['id'], 'part': pid, 'who': l['who'], 'voice': VOICE_OF[l['who']], 'text': l['text'], 'room': l['room'] + 0.4}
        was = was_of.get(l['id'])
        # (27.11: a rebuild wrote the editor's text edits back to the staging's: «Zzz...» returned to the spoken text he
        # had taken it out of, his text_was and body_sound gone) the editor's edit of a line stays while the staging's
        # text is still the one he edited or his own: his text and every field of his
        if was and 'text_was' in was and l['text'] in (was['text_was'], was['text']):
            e = dict(was)          # the editor's edit of the line: his text, his room (his takes are made to it), his fields
        elif was and l['text'] == was['text']:
            for k, v in was.items():
                e.setdefault(k, v)
        elif was and ('text_was' in was or 'body_sound' in was):
            # (the staging says a third text: the editor's edit cannot be kept, and nobody would know it is gone)
            print(f"{pid}: ВНИМАНИЕ: реплика {l['id']}: правка монтажёра НЕ перенесена, постановка говорит «{l['text']}», а он правил «{was.get('text_was')}» на «{was['text']}»: скажи монтажёру")
        allines.append(e)
    for i, was in was_of.items():
        if i not in {l['id'] for l in S['lines']} and ('text_was' in was or 'body_sound' in was):
            print(f"{pid}: ВНИМАНИЕ: реплики {i} с правкой монтажёра («{was['text']}») больше нет в постановке: скажи монтажёру")
    # (written beside and put in place whole: the editor's tools and the studio read this file while parts are built)
    with open(LINES_OUT + '.tmp', 'w', encoding='utf-8') as f:     # (as the editor's tools write it: the last line ends too)
        json.dump(sorted(allines, key=lambda l: l['id']), f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(LINES_OUT + '.tmp', LINES_OUT)
    print(f"{pid}: {len(S['shots'])} shots, {S['T']:.1f} s, {len(S['lines'])} lines, {len(S['cues'])} sounds")
