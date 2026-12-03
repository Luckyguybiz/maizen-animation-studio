"""Skins of video 5 (the iron golem).

    python series/ep5-golem/tools/make-skins.py      -> series/ep5-golem/skins/

The folder gets every skin of video 3 (baby JJ, baby Mikey, the pillagers, the villagers), then:
- villager_elder: the villager in a purple robe (the game's cleric's colour), the elder of the town;
- the iron golem (no golem in the engine: a hero of 1.45 with the golem's skin, painted here after the game's mob: pale
  iron, a dark brow, the long nose as a darker stripe, red eyes, vines):
  iron_golem_old (rust, vines, cracks of the middle stage, dull red eyes), iron_golem_broken (cracks all over, dark
  eyes), iron_golem_mended (no cracks, the vines stay, a small light patch on the chest, bright eyes),
  iron_golem_new (bright new iron, no vines, no rust).
Each run makes everything anew.
"""
import json
import os
import random
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
BASE = os.path.join(EP, '..', 'ep3-wolves', 'skins')
OUT = os.path.join(EP, 'skins')
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(BASE):
    if f.endswith('.png') or f.endswith('.json'):
        shutil.copy2(os.path.join(BASE, f), os.path.join(OUT, f))

# ---------------------------------------------------------------- the elder: the villager's robe purple
vil = Image.open(os.path.join(BASE, 'villager.png')).convert('RGBA')
eld = vil.copy()
px = eld.load()
for y in range(16, eld.size[1]):
    for x in range(eld.size[0]):
        r, g, b, a = px[x, y]
        if a == 0:
            continue
        # the robe of the villager is brown: hue it purple, keep its shading
        if r > g and r > b and r - b > 12:
            v = (r + g + b) / 3
            px[x, y] = (int(min(255, v * 0.95 + 25)), int(v * 0.55), int(min(255, v * 1.05 + 40)), a)
eld.save(os.path.join(OUT, 'villager_elder.png'))
vj = json.load(open(os.path.join(BASE, 'villager.json'), encoding='utf-8'))
vj['hero'] = {'name': 'Elder'}
json.dump(vj, open(os.path.join(OUT, 'villager_elder.json'), 'w', encoding='utf-8'), indent=2)

# ---------------------------------------------------------------- the golems
# the base regions of a 64x64 skin (x0, y0, x1, y1): head, body, the arms and the legs (the overlay layers stay empty)
REGIONS = [(0, 0, 32, 16), (16, 16, 40, 32), (40, 16, 56, 32), (0, 16, 16, 32), (16, 48, 32, 64), (32, 48, 48, 64)]
FACE = (8, 8)          # the front of the head: 8x8 from here


def golem(name, iron, rust=0.0, vines=0, cracks=0, eye=(200, 30, 30), patch=False, seed=1):
    rnd = random.Random(seed)
    im = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    p = im.load()
    for x0, y0, x1, y1 in REGIONS:
        for y in range(y0, y1):
            for x in range(x0, x1):
                d = rnd.randint(-10, 10)
                c = tuple(max(0, min(255, v + d)) for v in iron)
                if rnd.random() < rust:
                    c = (150 + d, 92 + d // 2, 58)
                p[x, y] = c + (255,)
    fx, fy = FACE
    dark = tuple(int(v * 0.62) for v in iron)
    # the brow, the long nose, the mouth line
    for x in range(fx, fx + 8):
        p[x, fy + 3] = dark + (255,)
    for y in range(fy + 4, fy + 8):
        p[fx + 3, y] = tuple(int(v * 0.8) for v in iron) + (255,)
        p[fx + 4, y] = tuple(int(v * 0.8) for v in iron) + (255,)
    # the eyes are the engine's (look.eyes); behind them a dark socket
    for x in (fx + 1, fx + 2, fx + 5, fx + 6):
        p[x, fy + 4] = dark + (255,)
    # vines: green runs down the body, the arms and one side of the head
    for _ in range(vines):
        x0, y0, x1, y1 = REGIONS[rnd.choice([0, 1, 1, 2, 5])]
        x, y = rnd.randrange(x0, x1), rnd.randrange(y0, y1)
        for _ in range(rnd.randint(3, 7)):
            if x0 <= x < x1 and y0 <= y < y1 and not (fx <= x < fx + 8 and fy + 3 <= y < fy + 8):
                p[x, y] = (rnd.choice([52, 64, 78]), rnd.choice([110, 128, 142]), 40, 255)
            x += rnd.choice([-1, 0, 0, 1]); y += 1
    # cracks: dark zigzags
    for _ in range(cracks):
        x0, y0, x1, y1 = REGIONS[rnd.choice([0, 1, 1, 2, 3, 4, 5])]
        x, y = rnd.randrange(x0, x1), rnd.randrange(y0, y1)
        for _ in range(rnd.randint(3, 6)):
            if x0 <= x < x1 and y0 <= y < y1 and not (fx <= x < fx + 8 and fy + 4 <= y < fy + 5):
                p[x, y] = (54, 50, 48, 255)
            x += rnd.choice([-1, 1]); y += rnd.choice([0, 1])
    if patch:
        # a small light patch on the chest (the front of the body: x 20..28, y 20..32)
        for y in range(23, 26):
            for x in range(21, 24):
                p[x, y] = (236, 232, 222, 255)
    im.save(os.path.join(OUT, f'{name}.png'))
    look = {'hero': {'name': 'Iron Golem'}, 'faceTop': 32, 'look': {
        'style': 'flat', 'eyes': {'x': [1, 5], 'y': 4, 'h': 1}, 'iris': list(eye), 'irisDark': list(eye), 'white': list(eye),
        'lower': 0, 'brows': False, 'restMouth': 'skin'}}
    json.dump(look, open(os.path.join(OUT, f'{name}.json'), 'w', encoding='utf-8'), indent=2)


golem('iron_golem_old', (176, 168, 158), rust=0.10, vines=18, cracks=10, eye=(150, 34, 30), seed=5)
golem('iron_golem_broken', (164, 156, 148), rust=0.12, vines=18, cracks=34, eye=(40, 22, 22), seed=5)
golem('iron_golem_mended', (190, 184, 174), rust=0.02, vines=18, cracks=0, eye=(230, 40, 34), patch=True, seed=5)
golem('iron_golem_new', (214, 210, 204), rust=0.0, vines=0, cracks=0, eye=(230, 40, 34), seed=9)
print('skins:', len([f for f in os.listdir(OUT) if f.endswith('.png')]), '->', os.path.relpath(OUT))
