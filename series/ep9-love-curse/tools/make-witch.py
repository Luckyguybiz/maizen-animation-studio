"""The witch of videos 9 and 10 (shared): a villager of the game in a purple robe with a green stripe, a green wart on the
nose, and a black pointed hat with a green band and a gold buckle (boxes on the head, as the guards' caps of the prison).

    python series/ep9-love-curse/tools/make-witch.py   -> series/skins/witch.png, witch.json, witch-*.png
                                                          (and a copy into series/ep9-love-curse/skins)

Video 10 takes the same files from series/skins. Each run makes everything anew.
"""
import json
import os
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
SKINS = os.path.join(EP, '..', 'skins')
OWN = os.path.join(EP, 'skins')

BLACK = (24, 20, 30)
BLACK2 = (40, 34, 48)
GREEN = (70, 150, 60)
GOLD = (220, 180, 50)
PURPLE = (112, 46, 140)


def grain(col, x, y, amp=0.07):
    h = ((x * 374761393 + y * 668265263) ^ (x * y * 1274126177)) & 255
    k = 1.0 + ((h / 255.0) * 2.0 - 1.0) * amp
    return tuple(max(0, min(255, int(round(c * k)))) for c in col[:3]) + (255,)


def box_image(w, h, d, side, top=None, band=None, band_rows=0):
    """a box's unwrap (2*(w+d) x (d+h)): `side` all round, `top` the top face, `band` the lowest rows of the sides"""
    im = Image.new('RGBA', (2 * (w + d), d + h), (0, 0, 0, 0))
    for y in range(d + h):
        for x in range(2 * (w + d)):
            if y < d:
                if d <= x < d + w:
                    c = top or side
                elif d + w <= x < d + 2 * w:
                    c = side
                else:
                    continue
            else:
                c = band if band and y >= d + h - band_rows else side
            im.putpixel((x, y), grain(c, x, y))
    return im


def skin_like(c):
    r, g, b = c[:3]
    return r > 140 and r > g + 25 and g > b


vil = Image.open(os.path.join(SKINS, 'villager.png')).convert('RGBA')
w, h = vil.size
for y in range(h):
    for x in range(w):
        c = vil.getpixel((x, y))
        if not c[3] or y < 16 or skin_like(c):
            continue
        lum = sum(c[:3]) / 3 / 75
        vil.putpixel((x, y), tuple(max(0, min(255, int(v * lum))) for v in PURPLE) + (255,))
# the robe's green stripe round the waist
for x in range(16, 40):
    c = vil.getpixel((x, 26))
    if c[3]:
        vil.putpixel((x, 26), grain(GREEN, x, 26))
# the wart on the nose (the nose's front face)
vil.putpixel((25, 4), (60, 140, 50, 255))
vil.save(os.path.join(SKINS, 'witch.png'))

box_image(12, 1, 12, BLACK, top=BLACK2).save(os.path.join(SKINS, 'witch-brim.png'))
box_image(8, 3, 8, BLACK, band=GREEN, band_rows=1).save(os.path.join(SKINS, 'witch-hat1.png'))
box_image(6, 3, 6, BLACK).save(os.path.join(SKINS, 'witch-hat2.png'))
box_image(4, 3, 4, BLACK).save(os.path.join(SKINS, 'witch-hat3.png'))
box_image(2, 2, 2, BLACK).save(os.path.join(SKINS, 'witch-hat4.png'))
box_image(2, 1, 1, GOLD).save(os.path.join(SKINS, 'witch-buckle.png'))

d = json.load(open(os.path.join(SKINS, 'villager.json'), encoding='utf-8'))
d['hero'] = {'name': 'Witch'}
d['boxes'] = [
    {'name': 'brim', 'attach': 'Head', 'size': [12, 1, 12], 'offset': [0, 5.5, 0], 'image': 'witch-brim.png'},
    {'name': 'hat1', 'attach': 'Head', 'size': [8, 3, 8], 'offset': [0, 7.5, 0.3], 'image': 'witch-hat1.png'},
    {'name': 'hat2', 'attach': 'Head', 'size': [6, 3, 6], 'offset': [0, 10.5, 0.9], 'image': 'witch-hat2.png'},
    {'name': 'hat3', 'attach': 'Head', 'size': [4, 3, 4], 'offset': [0, 13.5, 1.6], 'image': 'witch-hat3.png'},
    {'name': 'hat4', 'attach': 'Head', 'size': [2, 2, 2], 'offset': [0, 16, 2.4], 'image': 'witch-hat4.png'},
    {'name': 'buckle', 'attach': 'Head', 'size': [2, 1, 1], 'offset': [0, 6.5, -4.0], 'image': 'witch-buckle.png'},
]
with open(os.path.join(SKINS, 'witch.json'), 'w', encoding='utf-8', newline='\n') as f:
    json.dump(d, f, indent=1, ensure_ascii=False)
    f.write('\n')
os.makedirs(OWN, exist_ok=True)
for f in os.listdir(SKINS):
    if f.startswith('witch'):
        shutil.copy2(os.path.join(SKINS, f), os.path.join(OWN, f))
print('witch:', os.path.abspath(SKINS))
