"""Skins of videos 9 and 10 (the scenarist's list of 1 Dec 2026, series/ep10-vampire-city/script/beats.md, «Скины»):

- witch: a villager of the series as the game's witch: a purple robe with a green band, the nose bigger with a wart, a
  black pointed hat with a green buckle (three boxes on the head: brim, crown, a bent tip). She does not speak.
- villager_vampire: one skin for every villager bitten in video 10: the villager's skin pale grey-blue, red eyes, two
  white fangs (the engine's look.fangs), a black cape with a red lining and a high collar, as jj_vampire of video 8.
- jj_sister_vampire: the sister (jj_sister), pale, red eyes, fangs, the same cape and collar; her red clip stays.

    python series/tools/make-skins9.py      -> series/skins9/<name>.png, .json and the images of their boxes

The films take them with their own skins (cli-blocky --skins takes one folder): copy series/skins9/* into the film's
skins folder after series/skins (the vampires' make-skins.py copies series/skins the same way). The vampire recipe is
the one of series/ep8-vampire/tools/make-skins.py (jj_vampire), kept the same so the vampires of the two films match.
"""
import json
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, '..', 'skins')
OUT = os.path.join(HERE, '..', 'skins9')
os.makedirs(OUT, exist_ok=True)

BLACK = (22, 20, 26)
BLACK2 = (34, 30, 38)
RED = (176, 18, 30)
RED2 = (214, 32, 44)
GEM = (230, 30, 50)
PURPLE = (92, 40, 128)
PURPLE2 = (72, 28, 104)
GREEN = (52, 150, 60)
HAT = (28, 24, 34)


def grain(col, x, y, amp=0.07):
    h = ((x * 374761393 + y * 668265263) ^ (x * y * 1274126177)) & 255
    k = 1.0 + ((h / 255.0) * 2.0 - 1.0) * amp
    return tuple(max(0, min(255, int(round(c * k)))) for c in col[:3]) + (255,)


def box_image(w, h, d, outer, inner, edge=None, band=None):
    """A box's unwrap (2*(w+d) x (d+h)); `inner` the front (-z), `outer` the rest, `edge` the top; `band` (row, colour)
    a stripe round the sides at that row (the hat's buckle band)"""
    im = Image.new('RGBA', (2 * (w + d), d + h), (0, 0, 0, 0))
    for y in range(d + h):
        for x in range(2 * (w + d)):
            if y < d:
                if d <= x < d + w:
                    c = edge or outer
                elif d + w <= x < d + 2 * w:
                    c = outer
                else:
                    continue
            else:
                c = inner if d <= x < d + w else outer
                if band and y - d == band[0]:
                    c = band[1]
            im.putpixel((x, y), grain(c, x, y))
    return im


def save_json(name, data):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')


def pale(im, is_skin):
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            c = im.getpixel((x, y))
            if c[3] and is_skin(c):
                lum = sum(c[:3]) / 3 / 170
                im.putpixel((x, y), tuple(max(0, min(255, int(v * lum))) for v in (200, 208, 224)) + (255,))


def cape_boxes(name, torso_back=2.55):
    box_image(8, 12, 1, BLACK, RED).save(os.path.join(OUT, f'{name}-cape.png'))
    box_image(10, 5, 3, BLACK, RED2, edge=RED).save(os.path.join(OUT, f'{name}-collar.png'))
    box_image(2, 2, 1, GEM, GEM).save(os.path.join(OUT, f'{name}-gem.png'))
    return [
        {'name': 'cape', 'attach': 'Torso', 'size': [8, 12, 1], 'offset': [0, 0, torso_back], 'image': f'{name}-cape.png'},
        {'name': 'collar', 'attach': 'Torso', 'size': [10, 5, 3], 'offset': [0, 7.2, torso_back + 0.75], 'image': f'{name}-collar.png'},
        {'name': 'gem', 'attach': 'Torso', 'size': [2, 2, 1], 'offset': [0, 4.4, -2.5], 'image': f'{name}-gem.png'},
    ]


VAMP_LOOK = {'iris': [200, 24, 36], 'irisDark': [150, 10, 22], 'fangs': True}
villager_skin = lambda c: c[0] > 130 and c[0] > c[1] > c[2] and c[0] - c[2] > 50      # the villager's face and hands

# ------------------------------------------------------------------ villager_vampire
v = Image.open(os.path.join(BASE, 'villager.png')).convert('RGBA')
pale(v, villager_skin)
for y in range(20, 32):                                    # the robe's front black at the edges: the cape over it
    for x in (20, 27):
        v.putpixel((x, y), grain(BLACK, x, y))
v.save(os.path.join(OUT, 'villager_vampire.png'))
vd = json.load(open(os.path.join(BASE, 'villager.json'), encoding='utf-8'))
vd['hero'] = {'name': 'Vampire villager'}
vd['look'] = {**vd['look'], **VAMP_LOOK, 'restMouth': 'none'}
vd['boxes'] = cape_boxes('villager_vampire')
save_json('villager_vampire.json', vd)

# ------------------------------------------------------------------ jj_sister_vampire
s = Image.open(os.path.join(BASE, 'jj_sister.png')).convert('RGBA')
skin_like = lambda c: c[0] > 200 and 140 <= c[1] <= 205 and 90 <= c[2] <= 175 and c[0] > c[1] > c[2]
pale(s, skin_like)
s.save(os.path.join(OUT, 'jj_sister_vampire.png'))
sd = json.load(open(os.path.join(BASE, 'jj_sister.json'), encoding='utf-8'))
sd['hero'] = {'name': 'Vampire sister'}
sd['look'] = {**sd['look'], **VAMP_LOOK}
for b in sd.get('boxes', []):                               # her own boxes keep their pictures (copied beside)
    src = os.path.join(BASE, b['image'])
    if os.path.exists(src):
        Image.open(src).save(os.path.join(OUT, b['image']))
# the cape behind her hair (the hair is a box on the back of the torso, 1 deep at z 2.5)
sd['boxes'] = sd.get('boxes', []) + [b for b in cape_boxes('jj_sister_vampire', torso_back=3.6) if b['name'] != 'gem']
save_json('jj_sister_vampire.json', sd)

# ------------------------------------------------------------------ witch
w = Image.open(os.path.join(BASE, 'villager.png')).convert('RGBA')
robe = lambda c: not villager_skin(c) and c[3] and max(c[:3]) < 130 and c[0] >= c[2]
for y in range(16, 32):                                     # the body, the arms and the legs: a purple robe
    for x in range(0, 56):
        c = w.getpixel((x, y))
        if c[3] and robe(c):
            k = sum(c[:3]) / 3 / 70
            w.putpixel((x, y), grain(tuple(min(255, int(v * k)) for v in PURPLE), x, y))
for x in range(16, 40):                                     # a green band round the waist
    w.putpixel((x, 28), grain(GREEN, x, 28))
w.putpixel((12, 13), grain(GREEN, 12, 13))                  # a wart by the nose (the face 8..15 x 8..15)
w.putpixel((11, 12), grain((150, 100, 80), 11, 12)); w.putpixel((12, 12), grain((150, 100, 80), 12, 12))
w.save(os.path.join(OUT, 'witch.png'))
box_image(12, 1, 12, HAT, HAT).save(os.path.join(OUT, 'witch-brim.png'))
box_image(7, 5, 7, HAT, HAT, band=(4, GREEN)).save(os.path.join(OUT, 'witch-crown.png'))
box_image(4, 4, 4, HAT, HAT).save(os.path.join(OUT, 'witch-tip.png'))
box_image(2, 2, 1, (210, 190, 60), (210, 190, 60)).save(os.path.join(OUT, 'witch-buckle.png'))
wd = json.load(open(os.path.join(BASE, 'villager.json'), encoding='utf-8'))
wd['hero'] = {'name': 'Witch'}
wd['look'] = {**wd['look'], 'iris': [120, 40, 160], 'irisDark': [90, 20, 130]}
wd['boxes'] = [
    {'name': 'brim', 'attach': 'Head', 'size': [12, 1, 12], 'offset': [0, 4.5, 0], 'image': 'witch-brim.png'},
    {'name': 'crown', 'attach': 'Head', 'size': [7, 5, 7], 'offset': [0, 7.5, 0], 'image': 'witch-crown.png'},
    {'name': 'tip', 'attach': 'Head', 'size': [4, 4, 4], 'offset': [0.8, 11.5, 0.8], 'rot': [-12, 0, 8], 'image': 'witch-tip.png'},
    {'name': 'buckle', 'attach': 'Head', 'size': [2, 2, 1], 'offset': [0, 5.6, -3.6], 'image': 'witch-buckle.png'},
]
save_json('witch.json', wd)
print('skins9:', sorted(f for f in os.listdir(OUT) if f.endswith('.json')))
