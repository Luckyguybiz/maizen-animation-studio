"""The costumes and the extra heroes of the first video, made from the series' own skins (the reference changes a
hero's clothes by a skin of the same hero): the dark sister, JJ in pyjamas, Mikey in a suit, the shadow figure and the
ice-cream seller. Measured on the reference frames (Takuto, «Dark JJ Sister Is Marrying JJ?!»): 0:58-1:16, 3:04,
10:30-10:45 (the dark sister), 9:08-9:17 (pyjamas and nightcap), 5:56-6:12 (the suit and the sunglasses), 0:28-0:32
(the shadow figure: a flat black body), 3:04-3:22 (the seller's hat).

    python tools/make-costumes.py            (from the series folder; writes into skins/)

Every picture and every <hero>.json it writes is made again from the base skins each run.
"""
import json
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SKINS = os.path.join(HERE, '..', 'skins')


def load(name):
    return Image.open(os.path.join(SKINS, name)).convert('RGBA')


def save(im, name):
    im.save(os.path.join(SKINS, name))


def hexc(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def put_json(name, data):
    with open(os.path.join(SKINS, name), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# islands of a 64x64 skin: [x, y, w, h], both layers
HEAD = [(0, 0, 32, 16)]
HEAD_OVER = [(32, 0, 32, 16)]
TORSO = [(16, 16, 24, 16), (16, 32, 24, 16)]
ARMS = [(40, 16, 16, 16), (40, 32, 16, 16), (32, 48, 16, 16), (48, 48, 16, 16)]
LEGS = [(0, 16, 16, 16), (0, 32, 16, 16), (16, 48, 16, 16), (0, 48, 16, 16)]


def pixels(rects):
    for x0, y0, w, h in rects:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                yield x, y


def box_picture(w, h, d, face):
    """a picture for a box of w x h x d pixels unwrapped as the engine unwraps one (2 (d + w) by d + h); `face(name, i,
    j)` gives the colour (rgba or None) of pixel i, j of a face"""
    im = Image.new('RGBA', (2 * (d + w), d + h), (0, 0, 0, 0))
    rects = {'top': (d, 0, w, d), 'bottom': (d + w, 0, w, d), 'right': (0, d, d, h), 'front': (d, d, w, h), 'left': (d + w, d, d, h), 'back': (2 * d + w, d, w, h)}
    for name, (x0, y0, fw, fh) in rects.items():
        for j in range(fh):
            for i in range(fw):
                c = face(name, i, j)
                if c is not None:
                    im.putpixel((x0 + i, y0 + j), c if len(c) == 4 else c + (255,))
    return im


def is_red(c):
    return c[3] > 127 and c[0] > 120 and c[1] < 60 and c[2] < 60


def is_white(c):
    return c[3] > 127 and min(c[:3]) > 225


# ---------------------------------------------------------------- the dark sister
BLACK, DARK_RED = hexc('1b1b1b'), hexc('c81818')


def dark_sister():
    im = load('jj_sister.png')
    # the jacket goes black (its shades kept), its white stripes and the top under it red; the legs stay as they are
    for x, y in pixels(TORSO + ARMS):
        c = im.getpixel((x, y))
        if is_red(c):
            k = c[0] / 170
            im.putpixel((x, y), tuple(min(255, int(v * k)) for v in BLACK) + (255,))
        elif is_white(c):
            im.putpixel((x, y), DARK_RED + (255,))
    # the front of the torso as the reference draws her (8:46, the owner 24.11: «талия есть, живот видно»): the red top
    # short on the chest, three rows of bare belly under it, narrow between the open black jacket's edges (a waist), the
    # black shorts below; the skin's own colours
    skin_c = im.getpixel((23, 20))[:3] if im.getpixel((23, 20))[3] > 128 else (235, 190, 160)
    jacket = (24, 24, 28)
    for y in range(22, 26):                      # the top: rows 2-5 of the front, six wide
        for x in range(21, 27):
            im.putpixel((x, y), DARK_RED + (255,))
        im.putpixel((20, y), jacket + (255,)); im.putpixel((27, y), jacket + (255,))
    for y in range(26, 29):                      # the belly: rows 6-8, four wide, the jacket's edges either side
        for x in range(20, 28):
            im.putpixel((x, y), (skin_c if 22 <= x <= 25 else jacket) + (255,))
    save(im, 'jj_sister_dark.png')
    # her boxes: the hair, the clip and the locks as hers; the hood down behind black with a red band; the top red
    save(box_picture(8, 4, 2, lambda n, i, j: DARK_RED if (n in ('front', 'back', 'right', 'left') and j == 2) else BLACK), 'jj_sister_dark-hood.png')
    # the chest as the reference rigs make it (the owner, 24.11: «грудь треугольником»): a box 4x3x3 turned 45 degrees
    # about x, half of it in the torso, a triangle from the side; white on her, red on the dark one
    save(box_picture(4, 3, 3, lambda n, i, j: hexc('fbfbfb')), 'jj_sister-chest.png')
    save(box_picture(4, 3, 3, lambda n, i, j: DARK_RED), 'jj_sister_dark-chest.png')
    with open(os.path.join(SKINS, 'jj_sister.json'), encoding='utf-8') as f:
        base = json.load(f)
    look = dict(base['look'])
    # the eyes of the possessed: a red iris in the white (0:61, 3:04)
    look.update({'iris': [220, 24, 24], 'irisDark': [220, 24, 24]})
    # her smile has two fangs and her eyes stay open in joy and in a smirk, the red iris in the white (3:04-3:08)
    # her eyes as the reference draws them: white, a small red pupil in the middle (8:46)
    look.update({'fangs': True, 'eyesOf': {'joy': 'open', 'smug': 'open'}, 'irisBox': [0.5, 0.5], 'irisLow': False})
    # more alive faces (the owner, 24.11: «эмоционал более качественно, разнообразно»): the big red irises of 3:04-3:08,
    # an open smile with fangs in joy and laughter, a smirk when sly, an open O in a fright
    look.update({'irisBox': [1, 1.5], 'irisLow': True,
                 'mouthOf': {**look.get('mouthOf', {}), 'joy': 'smileOpen', 'laugh': 'smileOpen', 'smug': 'smirk', 'surprise': 'oBig', 'fear': 'oBig'}})
    boxes = []
    for b in base['boxes']:
        b = dict(b)
        if b['name'] == 'hood':
            b['image'] = 'jj_sister_dark-hood.png'
        if b['name'] == 'chest':
            b['image'] = 'jj_sister_dark-chest.png'
        boxes.append(b)
    put_json('jj_sister_dark.json', {'hero': {'name': 'Dark JJ Sister'}, **{k: v for k, v in base.items() if k not in ('look', 'boxes', 'extras')}, 'look': look, 'boxes': boxes})


# ---------------------------------------------------------------- JJ in pyjamas
STRIPE, PALE = hexc('2f8fd8'), hexc('f4f8fc')


def pyjamas():
    im = load('jj.png')
    skin = hexc('ecb87b')
    # the body in vertical stripes a pixel wide, the hands stay skin; the second layers of the body are cleared
    for x, y in pixels(TORSO[:1] + [ARMS[0], ARMS[2]] + [LEGS[0], LEGS[2]]):
        c = im.getpixel((x, y))
        if c[3] > 127 and abs(c[0] - skin[0]) + abs(c[1] - skin[1]) + abs(c[2] - skin[2]) < 40:
            continue
        im.putpixel((x, y), (STRIPE if x % 2 else PALE) + (255,))
    for x, y in pixels(TORSO[1:] + [ARMS[1], ARMS[3]] + [LEGS[1], LEGS[3]]):
        im.putpixel((x, y), (0, 0, 0, 0))
    # the nightcap on the second layer of the head: the top in stripes, the sides and the back down to a white brim
    for x, y in pixels(HEAD_OVER):
        im.putpixel((x, y), (0, 0, 0, 0))
    ox, oy = 32, 0
    for i in range(8):
        for j in range(8):
            im.putpixel((ox + 8 + i, oy + j), (STRIPE if (i % 2) else PALE) + (255,))         # top
    for face_x in (0, 8, 16, 24):                                                          # right, front, left, back
        brim = 2 if face_x == 8 else 3
        for i in range(8):
            for j in range(brim + 1):
                im.putpixel((ox + face_x + i, oy + 8 + j), ((PALE if j == brim else (STRIPE if i % 2 else PALE)) + (255,)))
    save(im, 'jj_pajama.png')
    with open(os.path.join(SKINS, 'jj.json'), encoding='utf-8') as f:
        base = json.load(f)
    put_json('jj_pajama.json', {'hero': {'name': 'JJ Pyjamas'}, **{k: v for k, v in base.items() if k != 'extras'}})


# ---------------------------------------------------------------- Mikey in a suit
SUIT, SHIRT, TIE = hexc('161616'), hexc('f2f2f2'), hexc('c81818')


def suit():
    im = load('mikey.png')
    # the front of the torso (x 20-27, y 20-31): a black jacket, a white collar, a red tie; the shell behind stays
    for x in range(20, 28):
        for y in range(20, 32):
            im.putpixel((x, y), SUIT + (255,))
    for x, y in ((22, 20), (25, 20), (23, 20), (24, 20), (22, 21), (25, 21)):
        im.putpixel((x, y), SHIRT + (255,))
    for y in range(21, 28):
        for x in (23, 24):
            im.putpixel((x, y), TIE + (255,))
    # the sides and the top of the torso, the sleeves down to the hands, the trousers: black
    for x, y in pixels([(16, 20, 4, 12), (28, 20, 4, 12), (20, 16, 8, 4)]):
        im.putpixel((x, y), SUIT + (255,))
    for x0, y0 in ((40, 16), (32, 48)):
        for x, y in pixels([(x0, y0 + 4, 16, 9), (x0 + 4, y0, 4, 4)]):
            im.putpixel((x, y), SUIT + (255,))
    for x, y in pixels([LEGS[0], LEGS[2]]):
        im.putpixel((x, y), (hexc('0e0e0e') if (x + y) % 7 else SUIT) + (255,))
    save(im, 'mikey_suit.png')
    # the sunglasses of 6:06: a black bar over both eyes, two lenses with white glints, a pixel deep, drawn at half size
    lens = ['KKKKKKKKKKKKKKKKK', 'KWKWKKK...KWKWKKK', 'KKWKWKK...KKWKWKK']

    def glasses(n, i, j):
        if n != 'front':
            return (10, 10, 10)
        ch = lens[j][i]
        return None if ch == '.' else ((255, 255, 255) if ch == 'W' else (10, 10, 10))
    save(box_picture(17, 3, 1, glasses), 'mikey_suit-glasses.png')
    with open(os.path.join(SKINS, 'mikey.json'), encoding='utf-8') as f:
        base = json.load(f)
    put_json('mikey_suit.json', {'hero': {'name': 'Mikey Suit'}, **{k: v for k, v in base.items() if k != 'extras'},
                                 'boxes': [{'name': 'glasses', 'attach': 'Head', 'size': [17, 3, 1], 'offset': [0, -0.4, -4.4], 'image': 'mikey_suit-glasses.png', 'scale': 0.5}]})
    # charmed (the reference, 8:30-9:00): the same suit, the glasses gone, a pink bow on the head at the viewer's right,
    # its knot a darker pink; two loops of 3 x 3 round a knot of 2 x 2, drawn at half size
    # a bow you can tell for a bow (the owner, 24.11: «штука непонятная на голове»): two loops that widen outward and
    # a knot, drawn on the front and the back of a thin box, its sides clear, the loops' insides a lighter pink
    bow = ['LL........LL',
           'LLLL....LLLL',
           'LPPLLKKLLPPL',
           'LPPLLKKLLPPL',
           'LLLL....LLLL',
           'LL........LL']
    PINK, LIGHT, KNOT = (236, 72, 150), (255, 150, 200), (190, 30, 110)

    def ribbon(n, i, j):
        if n not in ('front', 'back'):
            return None
        ch = bow[j][i if n == 'front' else 11 - i]
        return None if ch == '.' else {'L': PINK, 'P': LIGHT, 'K': KNOT}[ch]
    save(box_picture(12, 6, 1, ribbon), 'mikey_charmed-bow.png')
    save(im, 'mikey_charmed.png')
    put_json('mikey_charmed.json', {'hero': {'name': 'Mikey Charmed'}, **{k: v for k, v in base.items() if k != 'extras'},
                                    'boxes': [{'name': 'bow', 'attach': 'Head', 'size': [12, 6, 1], 'offset': [-2.0, 5.2, -1.0], 'image': 'mikey_charmed-bow.png', 'scale': 0.6}]})


# ---------------------------------------------------------------- the shadow figure
def shadow():
    im = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
    for x, y in pixels(HEAD + [TORSO[0], ARMS[0], ARMS[2], LEGS[0], LEGS[2]]):
        im.putpixel((x, y), (6, 6, 8, 255))
    save(im, 'shadow.png')
    k = [6, 6, 8]
    put_json('shadow.json', {'hero': {'name': 'Shadow'}, 'faceTop': 32,
                             'look': {'style': 'flat', 'eyes': {'x': [1, 5], 'y': 4}, 'iris': k, 'irisDark': k, 'white': k, 'lid': k, 'lash': k, 'brow': k,
                                      'mouth': k, 'tongue': k, 'blush': None, 'brows': False, 'restMouth': 'none', 'lower': 0}})


# ---------------------------------------------------------------- the ice-cream seller
def seller():
    im = Image.open(os.path.join(SKINS, 'villager.png')).convert('RGBA')
    im.save(os.path.join(SKINS, 'villager_vendor.png'))
    panels = [hexc('d82020'), hexc('f0c020'), hexc('2f7fd8')]
    cone = ['...ww...', '..wwww..', '..yyyy..', '...yy...']

    def hat(n, i, j):
        if j == 3 and n not in ('top', 'bottom'):
            return hexc('3c9a2c')
        if n == 'front' and 1 <= i <= 8 and j <= 2:
            row = cone[j] if j < len(cone) else ''
            ch = row[i - 1] if 0 <= i - 1 < len(row) else '.'
            return {'w': (250, 250, 240), 'y': hexc('d8a040')}.get(ch, hexc('2f7fd8'))
        if n == 'top':
            return panels[(i // 3) % 3]
        return panels[(i // 3 + (1 if n in ('left', 'back') else 0)) % 3]
    save(box_picture(10, 4, 10, hat), 'villager_vendor-hat.png')
    with open(os.path.join(SKINS, 'villager.json'), encoding='utf-8') as f:
        base = json.load(f)
    put_json('villager_vendor.json', {**base, 'hero': {'name': 'Ice-cream seller'},
                                      'boxes': [{'name': 'hat', 'attach': 'Head', 'size': [10, 4, 10], 'offset': [0, 5.5, 0], 'image': 'villager_vendor-hat.png'}]})


if __name__ == '__main__':
    dark_sister(); pyjamas(); suit(); shadow(); seller()
    print('costumes: jj_sister_dark, jj_pajama, mikey_suit, mikey_charmed, shadow, villager_vendor')
