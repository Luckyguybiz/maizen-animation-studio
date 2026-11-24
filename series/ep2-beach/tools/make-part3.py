"""Part 3 of the second video (storyboard.md, shots 26-48): the quiet beach, JJ asleep and buried in sand, the chase.
A draft in the engine as it is now: what needs new props (the watermelon, the sand body, the gull) is played without
them, by poses and faces, and marked in the comments.

Place: by the red umbrella (block -44, 0); the sea is north (smaller z), so the lens mostly looks north from the land
with the sea behind the heroes. Coordinates in studs (1 block = 2.5 studs).

    python ep2-beach/tools/make-part3.py       (from the series folder) -> ep2-beach/scenes/part3/plan.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
OUT = os.path.join(EP, 'scenes', 'part3')
SND = os.path.join(EP, '..', 'sounds').replace('\\', '/')
B = 2.5

shots, lines, cues = [], [], []
T = [0.0]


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


def shot(dur, actors, c, fx=None, **kw):
    s = {'dur': dur, 'at': [0, 0, 0, 0], 'actors': actors, 'cam': c}
    if fx:
        s['fx'] = fx
    s.update(kw)
    shots.append(s)
    t0 = T[0]
    T[0] += dur
    return t0


def cue(t, name, gain=-6.0):
    cues.append({'t': round(t, 3), 'file': snd(name), 'gain': gain})


def fx(kind, on, at, **kw):
    f = {'type': kind, 'on': on, 't': at}
    f.update(kw)
    return f


exec(open(os.path.join(HERE, 'part3-shots.py'), encoding='utf-8').read())

plan = {
    'id': 'ep2-part3',
    'fps': 30, 'width': 1280, 'height': 720,
    'steps': {'look': 'reference'},
    'life': True,
    'cast': {
        'JJ': {'role': 'jj_beach', 'outfit': 1},
        'SIS': {'role': 'jj_sister_beach', 'outfit': 1},
        'MIK': {'role': 'mikey_beach', 'outfit': 1},
    },
    'speakers': {'JJ': {'color': '#5fc8ff'}, 'SIS': {'color': '#ff8cc8'}, 'MIK': {'color': '#9be15d'}},
    'shots': shots,
    'lines': lines,
    'audio': {'cues': cues, 'sources': {'game': SND}},
    'accept': [{'gap': 'slide JJ@3', 'why': 'план 28: JJ падает с ног на полотенце, ступни уходят вверх, а не скользят'},
               {'gap': 'slide JJ@12', 'why': 'план 44: JJ вскакивает из лёжа, ноги встают под тело'},
               {'gap': 'slide MIK@14', 'why': 'план 46: Майки падает лицом в песок, ноги взлетают'},
               {'gap': 'slide MIK@15', 'why': 'план 48: Майки лежит лицом в песке и ворочается'}],
}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, 'plan.json'), 'w', encoding='utf-8') as f:
    json.dump(plan, f, ensure_ascii=False, indent=1)
print(f'part3: {len(shots)} shots, {T[0]:.1f} s, {len(cues)} sounds -> {OUT}')
