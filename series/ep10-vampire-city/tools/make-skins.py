"""Skins of video 10 (vampire city): the vampires of the town, on the pattern of ep8's vampire skins.

    python series/ep10-vampire-city/tools/make-skins.py      -> series/ep10-vampire-city/skins/

The folder gets every skin of ep8-vampire (it holds series/skins and jj_vampire, mikey_vampire), then:
- villager_vampire: the villager, the skin pale grey-blue, the eyes red, the engine's fangs, the robe black; a black
  cape on the back with a red lining, a standing collar black outside and red inside. One skin for all the bitten.
- jj_sister_vampire: JJ's sister, the skin pale, the eyes red, fangs, a high collar; her hair stays (a cape would hide it),
  the red clip stays.
The witch comes from the engineer (series/skins/witch*, shared with video 9); when the engineer's own vampires are there
(series/skins9: villager_vampire, jj_sister_vampire), they are taken instead of the two made here. Each run makes
everything anew.
"""
import json
import os
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
BASE = os.path.join(EP, '..', 'ep8-vampire', 'skins')
OUT = os.path.join(EP, 'skins')
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(BASE):
    if f.endswith('.png') or f.endswith('.json'):
        shutil.copy2(os.path.join(BASE, f), os.path.join(OUT, f))

SKINS = os.path.join(EP, '..', 'skins')
SKINS9 = os.path.join(EP, '..', 'skins9')
for f in os.listdir(SKINS):
    if f.startswith('witch'):
        shutil.copy2(os.path.join(SKINS, f), os.path.join(OUT, f))
ENGINEER = [f for f in (os.listdir(SKINS9) if os.path.isdir(SKINS9) else []) if f.startswith(('villager_vampire', 'jj_sister_vampire'))]

BLACK = (22, 20, 26)
BLACK2 = (38, 32, 42)
RED = (176, 18, 30)
RED2 = (214, 32, 44)
RED_EYE = (205, 22, 34)


def grain(col, x, y, amp=0.07):
    h = ((x * 374761393 + y * 668265263) ^ (x * y * 1274126177)) & 255
    k = 1.0 + ((h / 255.0) * 2.0 - 1.0) * amp
    return tuple(max(0, min(255, int(round(c * k)))) for c in col[:3]) + (255,)


def box_image(w, h, d, outer, inner, edge=None):
    """A box's unwrap as the engine's boxes (2*(w+d) x (d+h)); `inner` the face toward -z, `edge` the top face."""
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
            im.putpixel((x, y), grain(c, x, y))
    return im


def pale_of(c, base=(214, 220, 232), ref=200):
    lum = sum(c[:3]) / 3 / ref
    return tuple(max(0, min(255, int(v * min(lum, 1.12)))) for v in base) + (255,)


def save_json(name, data):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')


if ENGINEER:
    for f in ENGINEER:
        shutil.copy2(os.path.join(SKINS9, f), os.path.join(OUT, f))
    print('skins (the engineer vampires):', OUT)
    raise SystemExit(0)

# ------------------------------------------------------------------ the villager vampire
vil = Image.open(os.path.join(BASE, 'villager.png')).convert('RGBA')
W, H = vil.size
for y in range(H):
    for x in range(W):
        c = vil.getpixel((x, y))
        if not c[3]:
            continue
        r, g, b = c[:3]
        if (r, g, b) == (0, 150, 17):              # the green eyes
            vil.putpixel((x, y), RED_EYE + (255,))
        elif r > 110 and r > g > b and r - b > 40:  # the skin (and the nose): pale
            vil.putpixel((x, y), pale_of(c, ref=175))
        elif max(r, g, b) < 150:                   # the robe: black
            vil.putpixel((x, y), grain(BLACK2 if (x + y) % 5 == 0 else BLACK, x, y))
vil.save(os.path.join(OUT, 'villager_vampire.png'))
box_image(8, 14, 1, BLACK, RED).save(os.path.join(OUT, 'villager_vampire-cape.png'))
box_image(10, 5, 3, BLACK, RED2, edge=RED).save(os.path.join(OUT, 'villager_vampire-collar.png'))
vd = json.load(open(os.path.join(BASE, 'villager.json'), encoding='utf-8'))
vd['hero'] = {'name': 'Vampire Villager'}
vd['look'] = {**vd['look'], 'iris': list(RED_EYE), 'irisDark': [150, 10, 22], 'fangs': True}
vd['boxes'] = [
    {'name': 'cape', 'attach': 'Torso', 'size': [8, 14, 1], 'offset': [0, -1, 3.55], 'image': 'villager_vampire-cape.png'},
    {'name': 'collar', 'attach': 'Torso', 'size': [10, 5, 3], 'offset': [0, 7.2, 3.6], 'image': 'villager_vampire-collar.png'},
]
save_json('villager_vampire.json', vd)

# ------------------------------------------------------------------ the sister vampire
sis = Image.open(os.path.join(BASE, 'jj_sister.png')).convert('RGBA')
sd = json.load(open(os.path.join(BASE, 'jj_sister.json'), encoding='utf-8'))
for y in range(64):
    for x in range(64):
        c = sis.getpixel((x, y))
        r, g, b = c[:3]
        if c[3] and r > 200 and 140 <= g <= 215 and 90 <= b <= 190 and r > g > b:
            sis.putpixel((x, y), pale_of(c, ref=215))
sis.save(os.path.join(OUT, 'jj_sister_vampire.png'))
for part in ('hair', 'clip', 'lock', 'hood', 'chest'):
    src = os.path.join(BASE, f'jj_sister-{part}.png')
    if os.path.exists(src):
        shutil.copy2(src, os.path.join(OUT, f'jj_sister_vampire-{part}.png'))
box_image(10, 4, 3, BLACK, RED2, edge=RED).save(os.path.join(OUT, 'jj_sister_vampire-collar.png'))
sd['hero'] = {'name': 'Vampire Sister'}
sd['look'] = {**sd['look'], 'iris': list(RED_EYE), 'irisDark': [150, 10, 22], 'fangs': True}
sd['boxes'] = [{**bx, 'image': bx['image'].replace('jj_sister-', 'jj_sister_vampire-')} for bx in sd['boxes']]
sd['boxes'].append({'name': 'collar', 'attach': 'Torso', 'size': [10, 4, 3], 'offset': [0, 7.0, 3.4], 'image': 'jj_sister_vampire-collar.png'})
save_json('jj_sister_vampire.json', sd)
print('skins:', OUT)
