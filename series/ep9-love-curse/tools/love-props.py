"""The two brews of video 9 the game has no picture of, added to the film's built library (lib/ is not in git: run this
again after the library is rebuilt).

    python series/ep9-love-curse/tools/love-props.py

- potion_love: the game's bottle with a PINK liquid. The script's love potion is pink and its cure is blue; with one
  blue bottle for both the viewer could not tell the curse from the cure.
- brew_love, brew_cure: the liquid in a cauldron (pink, blue), a still surface with lighter bubbles. Put it at the place
  of the cauldron (prop brew_love 50,0,-30 0 1): the block has no liquid of its own. brew_green: the witch's, before the
  tear.
- hay: a bale of hay (the atlas of the film has its pictures, the farm of c12 had none to hide in).
"""
import colorsys
import hashlib
import json
import os

from PIL import Image

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(EP, 'lib')


def path(*p):
    return os.path.join(LIB, *p)


def read(*p):
    with open(path(*p), encoding='utf-8') as f:
        return json.load(f)


def write(d, *p):
    with open(path(*p), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(d, f, separators=(',', ':'))


def pink_bottle():
    """the liquid's blues turned to pink; the glass (pale) and the cork (warm) stay"""
    im = Image.open(path('images', 'blocky_item_potion.png')).convert('RGBA')
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if a and s > 0.6 and 0.5 < h < 0.75:
                r, g, b = colorsys.hsv_to_rgb(0.91, min(1.0, s * 0.92), min(1.0, v * 1.28 + 0.12))
                px[x, y] = (round(r * 255), round(g * 255), round(b * 255), a)
    im.save(path('images', 'blocky_item_potion_love.png'))


def brew_picture(name, base, light, dark):
    im = Image.new('RGBA', (16, 16), base + (255,))
    for x, y in ((3, 3), (4, 3), (3, 4), (11, 5), (12, 5), (12, 6), (6, 10), (7, 10), (7, 11), (13, 12), (2, 12), (9, 2)):
        im.putpixel((x, y), light + (255,))
    for x, y in ((5, 5), (6, 5), (9, 8), (10, 8), (10, 9), (3, 8), (4, 8), (12, 10), (5, 13), (6, 13), (14, 3)):
        im.putpixel((x, y), dark + (255,))
    im.save(path('images', f'blocky_item_{name}.png'))


def flat_mesh(y=2.05, half=1.0):
    """one square looking up, a little under the rim of the cauldron (2.5 studs high, its wall 0.3)"""
    p = [-half, y, -half, -half, y, half, half, y, half, half, y, -half]
    return {'positions': p, 'normals': [0, 1, 0] * 4, 'uvs': [0, 0, 0, 1, 1, 1, 1, 0], 'colors': [1, 1, 1] * 4,
            'indices': [0, 1, 2, 0, 2, 3]}


def prop(name, texture, size):
    d = read('props', 'potion.json')
    d['id'] = name
    d['parts'][0].update(path=f'blocky.props.{name}', textureId=texture, size=size)
    d['parts'][0]['mesh']['id'] = f'blocky/prop-{name}'
    if name.startswith('brew'):
        d.pop('item', None)
    else:
        d['item']['id'] = name
    write(d, 'props', f'{name}.json')


def hay():
    """a block with the pictures of the game's hay: 16 px tiles of the atlas, the top at (264, 104), the side at (232, 104)"""
    m = read('meshes', 'blocky_prop-pumpkin.json')
    for i in range(len(m['positions']) // 3):
        face = i // 4
        x, y, z = m['positions'][3 * i:3 * i + 3]
        # (the bale lies: its round end looks along x, the straws go up and down on the other sides)
        end = abs(m['normals'][3 * i]) > 0.5
        a, b = (z, y) if end else ((x, z) if abs(m['normals'][3 * i + 1]) > 0.5 else (x, y))
        u = (a + 1.25) / 2.5
        v = (b + 1.25) / 2.5 if face < 2 else 1 - b / 2.5
        m['uvs'][2 * i:2 * i + 2] = [((264 if end else 232) + 16 * u) / 512, (104 + 16 * v) / 512]
    write(m, 'meshes', 'blocky_prop-hay.json')
    d = read('props', 'pumpkin.json')
    d['id'] = 'hay'
    d['parts'][0].update(path='blocky.props.hay')
    d['parts'][0]['mesh']['id'] = 'blocky/prop-hay'
    write(d, 'props', 'hay.json')


def entry(p, kind):
    data = open(path(*p.split('/')), 'rb').read()
    return {'path': p, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'kind': kind, 'how': 'love-props.py'}


pink_bottle()
write(read('meshes', 'blocky_prop-potion.json'), 'meshes', 'blocky_prop-potion_love.json')
prop('potion_love', 'blocky/item/potion_love', [2.5, 2.5, 0.15625])
brew_picture('brew_love', (245, 84, 176), (255, 170, 222), (206, 40, 140))
brew_picture('brew_cure', (58, 142, 250), (170, 216, 255), (28, 92, 206))
brew_picture('brew_green', (86, 200, 72), (190, 245, 160), (44, 142, 48))
for n in ('brew_love', 'brew_cure', 'brew_green'):
    write(flat_mesh(), 'meshes', f'blocky_prop-{n}.json')
    prop(n, f'blocky/item/{n}', [2.0, 0.05, 2.0])
hay()
k = read('props', 'metrics.json')
k['props']['potion_love'] = {**k['props']['potion'], 'item': 'potion_love'}
write(k, 'props', 'metrics.json')
m = read('manifest.json')
new = [entry(p, k) for n in ('potion_love', 'brew_love', 'brew_cure', 'brew_green')
       for p, k in ((f'images/blocky_item_{n}.png', 'image'), (f'meshes/blocky_prop-{n}.json', 'mesh'), (f'props/{n}.json', 'prop'))]
new += [entry('meshes/blocky_prop-hay.json', 'mesh'), entry('props/hay.json', 'prop'), entry('props/metrics.json', 'prop')]
names = {e['path'] for e in new}
m['entries'] = sorted([e for e in m['entries'] if e['path'] not in names] + new, key=lambda e: e['path'])
write(m, 'manifest.json')
print('love-props:', ', '.join(sorted(names)))
