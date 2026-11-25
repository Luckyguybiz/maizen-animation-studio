"""A look at this video's costumes in the engine before any scene exists: a patch of grass, the heroes in a row, a few
still frames. It writes a tiny world and a plan into a folder outside the repository and prints the two commands
(build the test library, draw the stills); both are heavy and go through the studio's queue.

    python series/ep3-wolves/tools/costume-test.py [OUT_DIR]        (default ~/maizen-try/ep3-costumes)

The skins are ep3-wolves/skins (make-skins.py), the models of cells wolf_props.py. The child's height is not in the
engine yet: the babies stand as tall as Dad here. The video's own items (ep3-wolves/items) are not in this test: they
need a copy of the game of this video.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from wolf_props import PROPS, SHELL_SCALE  # noqa: E402

PROJECT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.abspath(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/maizen-try/ep3-costumes'))

WORLD = {'id': 'costume-test', 'steps': [{'ground': {'area': [-14, -14, 14, 14], 'block': 'grass_block', 'under': 'dirt'}}], 'props': PROPS}

# the rows: (actor id, role); they stand along x, 6 studs apart, and face south (to the camera)
ROWS = {
    'jj': [('B0', 'jj_baby_plain'), ('B1', 'jj_baby_before'), ('B2', 'jj_baby'), ('B3', 'jj_baby_wolf')],
    'men': [('DAD', 'jj_dad'), ('P1', 'pillager_plain'), ('P2', 'pillager'), ('BOSS', 'pillager_boss')],
    'mikey': [('M0', 'mikey_baby'), ('M2', 'mikey_baby_bush')],
}
CAST = {i: {'role': r, 'outfit': 1} for row in ROWS.values() for i, r in row}
STEP = {'jj': 6.0, 'men': 6.0, 'mikey': 12.0}


def row(name, yaw=180):
    ids = ROWS[name]
    x0 = -STEP[name] / 2 * (len(ids) - 1)
    return {i: {'place': [x0 + STEP[name] * n, 0, yaw], 'pose': 'stand_neutral', 'face': 'calm'} for n, (i, _) in enumerate(ids)}


def shot(name, eye, look, fov=40, on=None, yaw=180):
    s = {'dur': 1.0, 'at': [0, 0, 0, 0], 'actors': row(name, yaw), 'cam': {'on': on or ROWS[name][0][0], 'eye': eye, 'look': look, 'fov': fov}}
    if name == 'mikey':                               # the shell lies between baby Mikey and the bush
        s['props'] = [{'kind': 'mikey_shell', 'at': [0, 0, 0], 'scale': SHELL_SCALE, 'yaw': 0}]
    return s


SHOTS = [
    ('jj-front', shot('jj', [0, 6, 26], [0, 4.2, 0])),
    ('jj-back', shot('jj', [0, 7, -26], [0, 4.2, 0])),
    ('jj-side', shot('jj', [20, 7, 14], [3, 4.5, 0])),
    ('jj-wolf-close', shot('jj', [13.0, 6.0, 7.5], [9, 5.0, 0], fov=32, on='B3')),
    ('jj-phones-close', shot('jj', [7.0, 6.0, 7.5], [3, 5.0, 0], fov=32, on='B2')),
    ('jj-wolf-back', shot('jj', [12.0, 6.5, -7.5], [9, 5.0, 0], fov=32, on='B3')),
    ('men-front', shot('men', [0, 6, 26], [0, 4.2, 0])),
    ('dad-close', shot('men', [-6.0, 6.0, 7.5], [-9, 5.0, 0], fov=32, on='DAD')),
    ('mikey-front', shot('mikey', [0, 6, 22], [0, 3.4, 0])),
    ('mikey-side', shot('mikey', [14, 8, 14], [0, 2.6, 0])),
    ('shell-close', shot('mikey', [3.5, 3.2, 7.0], [0, 1.0, 0], fov=32)),
]

os.makedirs(OUT, exist_ok=True)
world, plan = os.path.join(OUT, 'world.json'), os.path.join(OUT, 'plan.json')
with open(world, 'w', encoding='utf-8') as f:
    json.dump(WORLD, f, indent=1)
with open(plan, 'w', encoding='utf-8') as f:
    json.dump({'id': 'ep3-costume-test', 'fps': 30, 'width': 1280, 'height': 720, 'cast': CAST, 'shots': [s for _, s in SHOTS]}, f, indent=1)
with open(os.path.join(OUT, 'shots.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(f'{n + 1} {name}' for n, (name, _) in enumerate(SHOTS)) + '\n')

lib, stills = os.path.join(OUT, 'lib'), os.path.join(OUT, 'stills')
at = ','.join(f'{n + 1}@0.5' for n in range(len(SHOTS)))
rel = lambda p: os.path.relpath(p, os.path.join(PROJECT, 'sancho-engine'))
print('world and plan:', OUT)
print('shots:', len(SHOTS), '| at:', at)
print('1) library (from sancho-engine):')
print(f'   node packages/assets/src/cli-blocky.ts --scene "{world}" --out "{lib}" --textures {rel(os.path.join(PROJECT, "series", "ep2-beach", "textures", "block"))} --from {rel(os.path.join(PROJECT, "series", "ep2-beach", "base-lib"))} --skins {rel(os.path.join(PROJECT, "series", "ep3-wolves", "skins"))} --look reference')
print('2) stills (from sancho-engine):')
print(f'   node --no-warnings packages/backends/own/tools/render-blocky.ts "{plan}" "{os.path.join(OUT, "test.mp4")}" --lib "{lib}" --stills "{stills}" --at {at} --no-audio')
