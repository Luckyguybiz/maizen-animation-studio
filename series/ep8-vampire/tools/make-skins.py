"""Skins of video 8 (vampires): jj_vampire and mikey_vampire from the series' own jj and mikey skins.

    python series/ep8-vampire/tools/make-skins.py      -> series/ep8-vampire/skins/

The folder gets a copy of every skin of series/skins as well (cli-blocky --skins takes one folder), then the two new:
- jj_vampire: JJ's skin, the skin pale grey-blue, red eyes, dark shadows under them, the engine's fangs (look.fangs, as
  the dark sister), the hoodie's front edges black (the cape over the shoulders) with a red lining line; a black cape
  on the back (a box of the torso), a high standing collar black outside and red inside, a red gem clasp on the chest.
- mikey_vampire: Mikey's skin, the green paler, the eyes red, two white fangs under the smile; a short cape on the
  shell, the same collar smaller, a red bow tie at the neck.
Each run makes everything anew.
"""
import json
import os
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
BASE = os.path.join(EP, '..', 'skins')
OUT = os.path.join(EP, 'skins')
os.makedirs(OUT, exist_ok=True)

for f in os.listdir(BASE):
    if f.endswith('.png') or f.endswith('.json'):
        shutil.copy2(os.path.join(BASE, f), os.path.join(OUT, f))

BLACK = (22, 20, 26)
BLACK2 = (34, 30, 38)
RED = (176, 18, 30)
RED2 = (214, 32, 44)
GEM = (230, 30, 50)


def grain(col, x, y, amp=0.07):
    h = ((x * 374761393 + y * 668265263) ^ (x * y * 1274126177)) & 255
    k = 1.0 + ((h / 255.0) * 2.0 - 1.0) * amp
    return tuple(max(0, min(255, int(round(c * k)))) for c in col[:3]) + (255,)


def box_image(w, h, d, outer, inner, edge=None):
    """A box's unwrap (as the engine's boxes: 2*(w+d) x (d+h)); `inner` is the face toward -z (the front: the body side
    of a cape, the face side of a collar), `outer` the rest; `edge` the top face (the rim of a collar)."""
    im = Image.new('RGBA', (2 * (w + d), d + h), (0, 0, 0, 0))
    for y in range(d + h):
        for x in range(2 * (w + d)):
            if y < d:
                if d <= x < d + w:
                    c = edge or outer           # top
                elif d + w <= x < d + 2 * w:
                    c = outer                   # bottom
                else:
                    continue
            else:
                if d <= x < d + w:
                    c = inner                   # front (-z)
                else:
                    c = outer
            im.putpixel((x, y), grain(c, x, y))
    return im


def skin_like(c):
    r, g, b = c[:3]
    return r > 200 and 140 <= g <= 205 and 90 <= b <= 175 and r > g > b


def pale_of(c):
    r, g, b = c[:3]
    lum = (r + g + b) / 3 / 210
    base = (214, 220, 232)
    return tuple(max(0, min(255, int(v * lum))) for v in base) + (255,)


def save_json(name, data):
    with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')


# ------------------------------------------------------------------ JJ
jj = Image.open(os.path.join(BASE, 'jj.png')).convert('RGBA')
for y in range(64):
    for x in range(64):
        c = jj.getpixel((x, y))
        if c[3] and skin_like(c):
            jj.putpixel((x, y), pale_of(c))
# the eyes red (the iris pixels of the face: blue 62cdf5), the whites a touch pink
for y in range(8, 16):
    for x in range(8, 16):
        c = jj.getpixel((x, y))
        if c[:3] == (0x62, 0xcd, 0xf5):
            jj.putpixel((x, y), (200, 24, 36, 255))
# shadows under the eyes (the row under them, over the eye columns)
for x in (9, 10, 13, 14):
    jj.putpixel((x, 14), (168, 160, 190, 255))
# the cape over the shoulders: the hoodie's red front edges black, a red lining line inside
for y in range(20, 32):
    for x in (20, 27):
        jj.putpixel((x, y), grain(BLACK, x, y))
    for x in (21, 26):
        jj.putpixel((x, y), grain(RED, x, y))
# the torso's sides and back black (the cape round the body)
for y in range(20, 32):
    for x in list(range(16, 20)) + list(range(28, 40)):
        jj.putpixel((x, y), grain(BLACK2 if x in (16, 28) else BLACK, x, y))
jj.save(os.path.join(OUT, 'jj_vampire.png'))

cape = box_image(8, 12, 1, BLACK, RED)
cape.save(os.path.join(OUT, 'jj_vampire-cape.png'))
collar = box_image(10, 5, 3, BLACK, RED2, edge=RED)
collar.save(os.path.join(OUT, 'jj_vampire-collar.png'))
gem = box_image(2, 2, 1, GEM, GEM)
gem.save(os.path.join(OUT, 'jj_vampire-gem.png'))

jjd = json.load(open(os.path.join(BASE, 'jj.json'), encoding='utf-8'))
jjd['hero'] = {'name': 'Vampire JJ'}
jjd['look'] = {**jjd['look'], 'iris': [200, 24, 36], 'irisDark': [150, 10, 22], 'fangs': True}
jjd['boxes'] = [
    {'name': 'cape', 'attach': 'Torso', 'size': [8, 12, 1], 'offset': [0, 0, 2.55], 'image': 'jj_vampire-cape.png'},
    {'name': 'collar', 'attach': 'Torso', 'size': [10, 5, 3], 'offset': [0, 7.2, 3.3], 'image': 'jj_vampire-collar.png'},
    {'name': 'gem', 'attach': 'Torso', 'size': [2, 2, 1], 'offset': [0, 4.4, -2.5], 'image': 'jj_vampire-gem.png'},
]
save_json('jj_vampire.json', jjd)

# ------------------------------------------------------------------ Mikey
mk = Image.open(os.path.join(BASE, 'mikey.png')).convert('RGBA')
for y in range(64):
    for x in range(64):
        c = mk.getpixel((x, y))
        r, g, b, a = c
        if a and g > r and g > b and g > 60:
            # the green paler: a third of the way to a cold grey
            mk.putpixel((x, y), (int(r + (190 - r) * 0.33), int(g + (215 - g) * 0.2), int(b + (200 - b) * 0.33), 255))
# the eyes red: the near-black pixels of the face above the mouth row
for y in range(8, 13):
    for x in range(8, 16):
        c = mk.getpixel((x, y))
        if c[3] and max(c[:3]) < 30:
            mk.putpixel((x, y), (205, 20, 32, 255))
# two white fangs under the smile
mk.putpixel((11, 14), (250, 250, 250, 255))
mk.putpixel((13, 14), (250, 250, 250, 255))
mk.save(os.path.join(OUT, 'mikey_vampire.png'))

box_image(8, 9, 1, BLACK, RED).save(os.path.join(OUT, 'mikey_vampire-cape.png'))
box_image(9, 4, 3, BLACK, RED2, edge=RED).save(os.path.join(OUT, 'mikey_vampire-collar.png'))
bow = Image.new('RGBA', (10, 3), (0, 0, 0, 0))
for y in range(3):
    for x in range(10):
        bow.putpixel((x, y), grain((120, 8, 18) if x in (2, 7) else RED2, x, y))
bow.save(os.path.join(OUT, 'mikey_vampire-bow.png'))

mkd = json.load(open(os.path.join(BASE, 'mikey.json'), encoding='utf-8'))
mkd['hero'] = {'name': 'Vampire Mikey'}
mkd.pop('extras', None)
mkd['boxes'] = [
    {'name': 'cape', 'attach': 'Torso', 'size': [8, 9, 1], 'offset': [0, 1.5, 2.6], 'image': 'mikey_vampire-cape.png'},
    {'name': 'collar', 'attach': 'Torso', 'size': [9, 4, 3], 'offset': [0, 6.8, 3.3], 'image': 'mikey_vampire-collar.png'},
    {'name': 'bow', 'attach': 'Torso', 'size': [4, 2, 1], 'offset': [0, 5.0, -2.6], 'image': 'mikey_vampire-bow.png'},
]
save_json('mikey_vampire.json', mkd)
print('skins:', OUT)
