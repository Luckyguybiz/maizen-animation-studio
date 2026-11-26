"""A look at this video's models (wolf_props.py) in the engine before any scene exists: a patch of grass, one model in
a shot, baby JJ in the wolf coat beside it for the size, one still each. It writes a tiny world and a plan into a
folder outside the repository and prints the two commands (the test library, the stills); both go through the queue.

    python series/ep3-wolves/tools/props-test.py [OUT_DIR]        (default ~/maizen-try/ep3-props)

The child's height is not in the engine yet, so JJ stands as tall as a grown hero here; every model is drawn larger
by the same ratio (1 / 0.6), and the picture shows the baby and the thing in their true proportion.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from wolf_props import PROPS, SCALE  # noqa: E402

PROJECT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.abspath(os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else '~/maizen-try/ep3-props'))
BLOCK = 2.5
BABY = 0.6                                # the baby's height against a grown hero's

WORLD = {'id': 'props-test', 'steps': [{'ground': {'area': [-20, -20, 20, 20], 'block': 'grass_block', 'under': 'dirt'}}], 'props': PROPS}
CAST = {'JJ': {'role': 'jj_baby_wolf', 'outfit': 1}}


def size(kind):
    c = PROPS[kind]['cells']
    s = SCALE[kind] / BABY * BLOCK
    return [(max(v[i] for v in c) - min(v[i] for v in c) + 1) * s for i in range(3)]


SHOTS = []
for kind in PROPS:
    w, h, d = size(kind)
    reach = max(w, d, h, 3.0)
    # JJ stands at the model's side (east of it), both face the camera in the south-east
    jj = {'place': [round(w / 2 + 2.5, 2), 0, 180], 'pose': 'stand_neutral', 'face': 'joy'}
    eye = [round(reach * 0.9 + 3, 2), round(max(h, 5) * 0.7 + reach * 0.35, 2), round(reach * 1.5 + 6, 2)]
    if kind == 'hollow_log':                          # from its end: the hole is the point
        eye = [round(w / 2 + 9, 2), 4.0, 7.0]
    look = [round(w / 4 + 1.0, 2), round(max(h, 4) * 0.4, 2), 0]
    SHOTS.append((kind, {'dur': 1.0, 'at': [0, 0, 0, 0], 'actors': {'JJ': jj},
                         'props': [{'kind': kind, 'at': [0, 0, 0], 'scale': round(SCALE[kind] / BABY, 4), 'yaw': 0}],
                         'cam': {'on': 'JJ', 'eye': eye, 'look': look, 'fov': 38}}))

os.makedirs(OUT, exist_ok=True)
world, plan = os.path.join(OUT, 'world.json'), os.path.join(OUT, 'plan.json')
with open(world, 'w', encoding='utf-8') as f:
    json.dump(WORLD, f)
with open(plan, 'w', encoding='utf-8') as f:
    json.dump({'id': 'ep3-props-test', 'fps': 30, 'width': 1280, 'height': 720, 'cast': CAST, 'shots': [s for _, s in SHOTS]}, f, indent=1)
with open(os.path.join(OUT, 'shots.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(f'{n + 1} {name}' for n, (name, _) in enumerate(SHOTS)) + '\n')

lib, stills = os.path.join(OUT, 'lib'), os.path.join(OUT, 'stills')
at = ','.join(f'{n + 1}@0.5' for n in range(len(SHOTS)))
rel = lambda p: os.path.relpath(p, os.path.join(PROJECT, 'sancho-engine'))
print('world and plan:', OUT)
print('shots:', len(SHOTS), '| at:', at)
for kind in PROPS:
    w, h, d = size(kind)
    print(f'  {kind:18s} {len(PROPS[kind]["cells"]):5d} cells  {w:5.1f} x {h:4.1f} x {d:5.1f} studs at scale {SCALE[kind]}')
print('1) library (from sancho-engine):')
print(f'   node packages/assets/src/cli-blocky.ts --scene "{world}" --out "{lib}" --textures {rel(os.path.join(PROJECT, "series", "ep2-beach", "textures", "block"))} --from {rel(os.path.join(PROJECT, "series", "ep2-beach", "base-lib"))} --skins {rel(os.path.join(PROJECT, "series", "ep3-wolves", "skins"))} --look reference')
print('2) stills (from sancho-engine):')
print(f'   node --no-warnings packages/backends/own/tools/render-blocky.ts "{plan}" "{os.path.join(OUT, "test.mp4")}" --lib "{lib}" --stills "{stills}" --at {at} --no-audio')
