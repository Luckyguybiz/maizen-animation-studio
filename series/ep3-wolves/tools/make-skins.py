"""The heroes of the third video (the wolf pack) as skins of the engine, in this video's own folder ep3-wolves/skins,
and its own flat items (16x16) in ep3-wolves/items. Made from the series' base skins (series/skins) and the beach's
pillagers (series/ep2-beach/skins), the way the beach makes its costumes (ep2-beach/tools/make-beach-skins.py).

    jj_baby_plain      baby JJ as he wakes up: no headphones, both shoes (s02)
    jj_baby_before     baby JJ before the storm: Dad's red headphones, both shoes (s02-s04; the script names one costume,
                       BJJ, for the whole of act 1: this one is here in case the scenes before the river get their own)
    jj_baby            baby JJ after the river: the headphones, one shoe (the other one Dad finds in the mud, s08)
    jj_baby_wolf       baby JJ in the grey wolf coat with a hood and ears, the headphones over the hood, one shoe
    jj_dad             Dad: JJ's chestnut hair, a short beard, a red plaid shirt, black trousers, brown boots
    mikey_baby         baby Mikey: Mikey's skin (the child's height is the rig's, not the skin's)
    mikey_baby_bush    Mikey under a bush: a cube of leaves over his body and head, his own green legs under it
    pillager_plain     the kind pillager (PIL) without the helmet, so that he and the sleepy one (PIL2) can be told apart
    pillager, pillager_boss   copied from the beach as they are

    items: baby_shoe (the lost shoe), drawing (Dad's drawing, "a potato in headphones"), wolf_hood (the coat as a gift)

    python series/ep3-wolves/tools/make-skins.py        (from the project folder)

Every file in ep3-wolves/skins and ep3-wolves/items is made again on each run. How they look in the engine:
costume-test.py (a patch of grass, the heroes in a row, stills).

Found by that test (26.11.2026): a clear pixel of a skin is drawn black, so a body cannot be hidden by a clear skin.
Mikey in his shell is therefore not a costume but a model of the scene (wolf_props.py, mikey_shell), and the bush is
a box large enough to hold the whole body.
"""
import json
import os
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
BASE = os.path.join(EP, '..', 'skins')
BEACH = os.path.join(EP, '..', 'ep2-beach', 'skins')
SKINS = os.path.join(EP, 'skins')
ITEMS = os.path.join(EP, 'items')


def load(folder, name):
    return Image.open(os.path.join(folder, name)).convert('RGBA')


def save(im, name):
    im.save(os.path.join(SKINS, name))


def read_json(folder, name):
    with open(os.path.join(folder, name), encoding='utf-8') as f:
        return json.load(f)


def put_json(name, data):
    with open(os.path.join(SKINS, name), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')


# islands of a 64x64 skin [x, y, w, h]; the faces of a limb are its rows 4-15 of the island, the ends its rows 0-3
HEAD, HEAD2 = (0, 0, 32, 16), (32, 0, 32, 16)
TORSO, TORSO2 = (16, 16, 24, 16), (16, 32, 24, 16)
ARM_R, ARM_R2, ARM_L, ARM_L2 = (40, 16, 16, 16), (40, 32, 16, 16), (32, 48, 16, 16), (48, 48, 16, 16)
LEG_R, LEG_R2, LEG_L, LEG_L2 = (0, 16, 16, 16), (0, 32, 16, 16), (16, 48, 16, 16), (0, 48, 16, 16)


def pixels(rect):
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            yield x, y


def clear(im, *rects):
    for r in rects:
        for p in pixels(r):
            im.putpixel(p, (0, 0, 0, 0))


def fill(im, rect, colour):
    """every pixel of a rectangle; `colour` is a colour or a function of (x, y)"""
    for x, y in pixels(rect):
        c = colour(x, y) if callable(colour) else colour
        if c is not None:
            im.putpixel((x, y), tuple(c) + (255,))


def limb(im, rect, colour_of_row, top=None, bottom=None):
    """the four faces of a limb row by row (row 0 at the shoulder or the hip, 11 at the hand or the sole) and its ends"""
    x0, y0, w, _ = rect
    for r in range(12):
        for x in range(x0, x0 + w):
            c = colour_of_row(r, x)
            if c is not None:
                im.putpixel((x, y0 + 4 + r), tuple(c) + (255,))
    if top is not None:
        fill(im, (x0 + 4, y0, 4, 4), top)
    if bottom is not None:
        fill(im, (x0 + 8, y0, 4, 4), bottom)


def box_picture(w, h, d, face):
    """a picture for a box of w x h x d pixels unwrapped as the engine unwraps one (2 (d + w) by d + h)"""
    im = Image.new('RGBA', (2 * (d + w), d + h), (0, 0, 0, 0))
    rects = {'top': (d, 0, w, d), 'bottom': (d + w, 0, w, d), 'right': (0, d, d, h), 'front': (d, d, w, h), 'left': (d + w, d, d, h), 'back': (2 * d + w, d, w, h)}
    for name, (x0, y0, fw, fh) in rects.items():
        for j in range(fh):
            for i in range(fw):
                c = face(name, i, j)
                if c is not None:
                    im.putpixel((x0 + i, y0 + j), tuple(c) if len(c) == 4 else tuple(c) + (255,))
    return im


# ---------------------------------------------------------------- colours
JJ_SKIN, JJ_FACE = (236, 184, 123), (255, 188, 153)
HAIR, HAIR_LIGHT, BEARD = (92, 52, 43), (106, 62, 50), (112, 66, 52)
PANTS = (16, 16, 16)
RED, RED_DARK, RED_LINE = (204, 32, 40), (150, 20, 28), (104, 12, 20)
PAD, STEEL, RING = (44, 44, 50), (176, 180, 188), (238, 238, 242)
FUR, FUR_DARK, FUR_LIGHT, BELLY, EAR_PINK = (150, 154, 162), (134, 138, 148), (166, 170, 178), (212, 214, 218), (238, 150, 170)


def fur(x, y):
    """the wolf coat: soft grey, short strands two pixels tall a tone darker or lighter (specks pixel by pixel read as
    gravel in the frame)"""
    n = (x * 5 + (y // 2) * 3) % 9
    return FUR_DARK if n == 0 else FUR_LIGHT if n == 4 else FUR


def hair(x, y):
    return HAIR_LIGHT if (x * 3 + y * 7) % 11 == 0 else HAIR


# ---------------------------------------------------------------- Dad's red headphones (boxes on the head)
# Drawn twice as fine as the skin (scale 0.5). On-ear size: a cup 4.5 pixels of the skin across on a head of 8, a slim
# band, steel arms. (The first version had cups 6 across and a band 2 thick: the owner, 26.11: "too big"; everything
# must sit naturally in the frame.)
PHONES = 0.5


def headphone_pictures():
    def cup(n, i, j):
        if n in ('right', 'left'):                    # the round sides, 9x9: dark corners, a white ring, a dark pad
            dx, dy = abs(i - 4), abs(j - 4)
            if dx + dy >= 7:
                return RED_LINE
            r = max(dx, dy)
            if r == 4 or dx + dy == 6:
                return RED_DARK
            if r == 3:
                return RED
            if r == 2:
                return RING
            return PAD
        return RED_DARK if (i + j) % 4 == 0 else RED   # the rim
    save(box_picture(3, 9, 9, cup), 'jj_baby-phones-cup.png')
    save(box_picture(25, 2, 3, lambda n, i, j: (232, 70, 76) if n == 'top' and j == 1 else RED), 'jj_baby-phones-band.png')
    save(box_picture(2, 7, 2, lambda n, i, j: STEEL if j % 3 else (140, 144, 152)), 'jj_baby-phones-arm.png')


def headphones(half=5.0, top=5.0, back=0.0):
    """over a head whose second layer is one pixel thick (half its width `half`, its top at `top`): the cups on the ears,
    steel arms up to a slim band over the top; `back` moves the band and the arms back (behind the wolf ears)"""
    x = half + 0.75
    box = lambda name, size, offset, image: {'name': name, 'attach': 'Head', 'size': size, 'offset': offset, 'image': image, 'scale': PHONES}
    return [
        box('phones_r', [3, 9, 9], [-x, -0.25, 0], 'jj_baby-phones-cup.png'),
        box('phones_l', [3, 9, 9], [x, -0.25, 0], 'jj_baby-phones-cup.png'),
        box('phones_arm_r', [2, 7, 2], [-x, top - 1.25, back], 'jj_baby-phones-arm.png'),
        box('phones_arm_l', [2, 7, 2], [x, top - 1.25, back], 'jj_baby-phones-arm.png'),
        box('phones_band', [25, 2, 3], [0, top + 0.5, back], 'jj_baby-phones-band.png'),
    ]


def bare_left_foot(im):
    """the shoe is lost: the left foot bare from the ankle (rows 9-11), the laces' row back to the trousers"""
    x0, y0, w, _ = LEG_L
    for x in range(x0, x0 + w):
        im.putpixel((x, y0 + 4 + 8), PANTS + (255,))
        for r in (9, 10, 11):
            im.putpixel((x, y0 + 4 + r), JJ_SKIN + (255,))
    for x in (x0 + 5, x0 + 6):                       # two toes on the front face
        im.putpixel((x, y0 + 4 + 11), (214, 160, 104, 255))
    fill(im, (x0 + 8, y0, 4, 4), JJ_SKIN)            # the sole
    clear(im, (LEG_L2[0], LEG_L2[1] + 4 + 8, 16, 4))


def jj_look():
    return {k: v for k, v in read_json(BASE, 'jj.json').items() if k not in ('boxes', 'extras', 'hero')}


def baby_jj():
    headphone_pictures()
    base = jj_look()
    plain = load(BASE, 'jj.png')
    save(plain, 'jj_baby_plain.png')
    put_json('jj_baby_plain.json', {'hero': {'name': 'Baby JJ (no headphones)'}, **base, 'boxes': []})
    save(plain, 'jj_baby_before.png')
    put_json('jj_baby_before.json', {'hero': {'name': 'Baby JJ (before the storm)'}, **base, 'boxes': headphones()})
    one = plain.copy()
    bare_left_foot(one)
    save(one, 'jj_baby.png')
    put_json('jj_baby.json', {'hero': {'name': 'Baby JJ'}, **base, 'boxes': headphones()})


def baby_jj_wolf():
    im = load(BASE, 'jj-b.png')                       # his head without the red hood: the wolf hood goes over the hair
    clear(im, HEAD2, TORSO2, ARM_R2, ARM_L2, LEG_R2, LEG_L2)
    # the head under the hood: the top, the sides and the back in fur (the face and the fringe stay his)
    for rect in ((8, 0, 8, 8), (0, 8, 8, 8), (16, 8, 8, 8), (24, 8, 8, 8)):
        fill(im, rect, fur)
    # the hood on the second layer: all round the head, and a rim round the face in front
    for rect in ((40, 0, 8, 8), (32, 8, 8, 8), (48, 8, 8, 8), (56, 8, 8, 8)):
        fill(im, rect, fur)
    for x in range(40, 48):
        im.putpixel((x, 8), FUR_LIGHT + (255,))
    for x in (40, 41, 46, 47):
        im.putpixel((x, 9), FUR + (255,))
    for y in range(10, 16):
        for x in (40, 47):
            im.putpixel((x, y), FUR + (255,))
    # the coat: fur all over the torso, a pale belly in front
    fill(im, TORSO, lambda x, y: fur(x, y) if im.getpixel((x, y))[3] > 0 else None)
    fill(im, (22, 23, 4, 7), BELLY)
    fill(im, (21, 24, 6, 5), lambda x, y: BELLY if 22 <= x <= 25 or y in (25, 26, 27) else None)
    # the sleeves down to the wrists, his hands bare
    for rect in (ARM_R, ARM_L):
        limb(im, rect, lambda r, x: fur(x, r) if r < 10 else JJ_SKIN, top=fur, bottom=JJ_SKIN)
    # the hem over the hips, his black trousers below; the right shoe his own
    for rect in (LEG_R, LEG_L):
        limb(im, rect, lambda r, x: fur(x, r + 3) if r < 2 else None, top=fur)
    bare_left_foot(im)
    save(im, 'jj_baby_wolf.png')

    # two ears on the hood, drawn fine: grey with a pink inside to the front
    def ear(n, i, j):
        if n == 'front' and 1 <= i <= 3 and 1 <= j <= 4:
            return EAR_PINK
        return FUR_DARK if n == 'top' else FUR
    save(box_picture(5, 5, 2, ear), 'jj_baby_wolf-ear.png')
    ears = [{'name': 'ear_r', 'attach': 'Head', 'size': [5, 5, 2], 'offset': [-2.75, 6.1, -1.0], 'image': 'jj_baby_wolf-ear.png', 'scale': 0.5},
            {'name': 'ear_l', 'attach': 'Head', 'size': [5, 5, 2], 'offset': [2.75, 6.1, -1.0], 'image': 'jj_baby_wolf-ear.png', 'scale': 0.5}]
    put_json('jj_baby_wolf.json', {'hero': {'name': 'Baby JJ (wolf coat)'}, **jj_look(), 'boxes': ears + headphones(back=1.25)})


# ---------------------------------------------------------------- Dad
def plaid(x, y):
    """a red plaid shirt: darker stripes every fourth column and row, the crossings darkest"""
    a, b = x % 4 == 1, y % 4 == 2
    return RED_LINE if a and b else RED_DARK if a or b else RED


def dad():
    im = load(BASE, 'jj-b.png')
    # no hood: on the second layer of the head only the hair stays (the hood's red and its dark outline go)
    for p in pixels(HEAD2):
        c = im.getpixel(p)
        if c[3] > 0 and abs(c[0] - HAIR[0]) + abs(c[1] - HAIR[1]) + abs(c[2] - HAIR[2]) > 60:
            im.putpixel(p, (0, 0, 0, 0))
    # the hood of the base skin is painted on the first layer of the head too (its top and back): Dad has hair there
    for rect in ((8, 0, 8, 8), (24, 8, 8, 8)):
        fill(im, rect, hair)
    for rect in ((0, 8, 8, 8), (16, 8, 8, 8)):           # (the front half of a side, by the face: x 4-7 and 16-19)
        fill(im, rect, lambda x, y: hair(x, y) if y < 13 or not (4 <= x <= 7 or 16 <= x <= 19) else None)
    # a short beard: down from the sideburns, round the mouth (left to the engine), over the chin and the jaw
    for x in range(8, 16):
        im.putpixel((x, 15), (HAIR if x in (8, 15) else BEARD) + (255,))
        if x not in (11, 12):
            im.putpixel((x, 14), (HAIR if x in (8, 15) else BEARD) + (255,))
    for y in (13, 14, 15):                            # the jaw on the sides of the head
        for x in (5, 6, 7, 16, 17, 18):
            im.putpixel((x, y), BEARD + (255,))
    clear(im, TORSO2, ARM_R2, ARM_L2, LEG_R2, LEG_L2)
    # the shirt: plaid all round, an open collar, a row of dark buttons
    fill(im, TORSO, lambda x, y: plaid(x, y) if im.getpixel((x, y))[3] > 0 else None)
    for x, y in ((23, 20), (24, 20), (23, 21), (24, 21)):
        im.putpixel((x, y), JJ_FACE + (255,))
    for x, y in ((22, 20), (25, 20), (22, 21), (25, 21)):
        im.putpixel((x, y), RED_LINE + (255,))
    for y in (23, 26, 29):
        im.putpixel((24, y), (40, 10, 14, 255))
    for x in range(20, 28):                           # a black belt on the last row of the shirt
        im.putpixel((x, 31), (24, 24, 26, 255))
    im.putpixel((23, 31), (200, 170, 60, 255))
    im.putpixel((24, 31), (200, 170, 60, 255))
    # long sleeves, bare hands
    for rect in (ARM_R, ARM_L):
        limb(im, rect, lambda r, x: plaid(x, r) if r < 10 else JJ_SKIN, top=RED, bottom=JJ_SKIN)
    # black trousers, brown boots
    boot, sole = (98, 62, 36), (58, 36, 22)
    for rect in (LEG_R, LEG_L):
        limb(im, rect, lambda r, x: (PANTS if (x + r) % 7 else (30, 30, 32)) if r < 8 else (boot if r < 11 else sole), top=PANTS, bottom=sole)
    save(im, 'jj_dad.png')
    put_json('jj_dad.json', {'hero': {'name': 'JJ Dad'}, **jj_look(), 'boxes': []})


# ---------------------------------------------------------------- baby Mikey and his bush
LEAF, LEAF_DARK, LEAF_LIGHT = (58, 140, 40), (36, 100, 28), (96, 180, 62)


def leaves(x, y, seed=0):
    k = (x * 5 + y * 11 + (x * y) % 4 + seed) % 7
    return LEAF_DARK if k in (0, 3) else LEAF_LIGHT if k == 1 else LEAF


def mikey_look():
    return {k: v for k, v in read_json(BASE, 'mikey.json').items() if k not in ('extras', 'boxes', 'hero')}


def baby_mikey():
    shutil.copyfile(os.path.join(BASE, 'mikey.png'), os.path.join(SKINS, 'mikey_baby.png'))
    put_json('mikey_baby.json', {'hero': {'name': 'Baby Mikey'}, **mikey_look()})

    # the bush: a cube of leaves that holds his torso, arms and head (a clear skin would be drawn black, so the body
    # stays and is leaves itself where a swinging arm may show); his own green legs under it
    im = load(BASE, 'mikey.png')
    clear(im, HEAD2, TORSO2, ARM_R2, ARM_L2)
    for rect in (HEAD, TORSO, ARM_R, ARM_L):
        fill(im, rect, lambda x, y: leaves(x, y) if im.getpixel((x, y))[3] > 0 else None)
    save(im, 'mikey_baby_bush.png')
    save(box_picture(16, 21, 14, lambda n, i, j: leaves(i, j, len(n))), 'mikey_baby_bush-bush.png')
    # (the torso is 12 tall round its middle, the head 8 over it: the cube from 6.5 under the middle to 14.5 over it)
    look = mikey_look()
    look['look'] = dict(look.get('look', {}), restMouth='skin', talkMouth='skin')
    put_json('mikey_baby_bush.json', {'hero': {'name': 'Baby Mikey (under a bush)'}, **look,
                                      'boxes': [{'name': 'bush', 'attach': 'Torso', 'size': [16, 21, 14], 'offset': [0, 4.0, 0], 'image': 'mikey_baby_bush-bush.png'}]})


# ---------------------------------------------------------------- the pillagers
def pillagers():
    for n in ('pillager.png', 'pillager.json', 'pillager-helmet.png', 'pillager_boss.png', 'pillager_boss.json', 'pillager_boss-helmet.png', 'pillager_boss-patch.png'):
        shutil.copyfile(os.path.join(BEACH, n), os.path.join(SKINS, n))
    shutil.copyfile(os.path.join(BEACH, 'pillager.png'), os.path.join(SKINS, 'pillager_plain.png'))
    # the villagers of the first video, as they are (cli-blocky takes one folder of skins)
    for n in ('villager.png', 'villager.json', 'villager_vendor.png', 'villager_vendor.json', 'villager_vendor-hat.png'):
        shutil.copyfile(os.path.join(BASE, n), os.path.join(SKINS, n))
    base = {k: v for k, v in read_json(BEACH, 'pillager.json').items() if k not in ('boxes', 'hero')}
    put_json('pillager_plain.json', {'hero': {'name': 'Pillager (no helmet)'}, **base, 'boxes': []})


# ---------------------------------------------------------------- the video's own flat items, 16x16 (drawn here, not from the game)
def item(name, rows, tones):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), name
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    for y, line in enumerate(rows):
        for x, ch in enumerate(line):
            if ch != '.':
                im.putpixel((x, y), tuple(tones[ch]) + (255,))
    d = os.path.join(ITEMS, name)
    for sub in ('item', 'items', os.path.join('models', 'item')):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    im.save(os.path.join(d, 'item', f'{name}.png'))
    # the same three files as the studio's own items (studio/tools/custom-items/<name>)
    for rel, data in ((os.path.join('items', f'{name}.json'), {'model': {'type': 'minecraft:model', 'model': f'minecraft:item/{name}'}}),
                      (os.path.join('models', 'item', f'{name}.json'), {'parent': 'minecraft:item/generated', 'textures': {'layer0': f'minecraft:item/{name}'}})):
        with open(os.path.join(d, rel), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(data, f, indent=2)
            f.write('\n')


def items():
    item('baby_shoe', ['................',
                       '................',
                       '................',
                       '................',
                       '................',
                       '..KKKK..........',
                       '.KPPPPK.........',
                       '.KPPPPKK........',
                       '.KPPPPWPKK......',
                       '.KPPPPPWPPKK....',
                       '.KPPPPPPWPPPKK..',
                       '.KPPPPPPPPPPPPK.',
                       '.KPPPPPPPPPPPPK.',
                       '.KWWWWWWWWWWWWK.',
                       '..KKKKKKKKKKKK..',
                       '................'], {'K': (120, 0, 108), 'P': (255, 0, 230), 'W': (250, 250, 250)})
    item('drawing', ['................',
                     '.KKKKKKKKKKKKKK.',
                     '.KWWWWWWWWWWWWK.',
                     '.KWWWRRRRRRWWWK.',
                     '.KWWRWWWWWWRWWK.',
                     '.KWRRBBBBBBRRWK.',
                     '.KWRRBBBBBBRRWK.',
                     '.KWRBBDBBDBBRWK.',
                     '.KWWBBBBBBBBWWK.',
                     '.KWWBBDBBDBBWWK.',
                     '.KWWBBBDDBBBWWK.',
                     '.KWWWBBBBBBWWWK.',
                     '.KWWWWBBBBWWWWK.',
                     '.KWWWWWWWWWWWWK.',
                     '.KKKKKKKKKKKKKK.',
                     '................'], {'K': (150, 140, 120), 'W': (246, 240, 224), 'R': (204, 32, 40), 'B': (196, 150, 92), 'D': (70, 46, 30)})
    item('wolf_hood', ['................',
                       '..GG........GG..',
                       '.GPPG......GPPG.',
                       '.GPGGGGGGGGGGPG.',
                       '..GGLGGGGGGLGG..',
                       '..GGGDDDDDDGGG..',
                       '..GGDDDDDDDDGG..',
                       '..GGDDDDDDDDGG..',
                       '..GGGDDDDDDGGG..',
                       '.GGGGGGGGGGGGGG.',
                       '.GGLGGWWWWGGLGG.',
                       '.GGLGWWWWWWGLGG.',
                       '.GGLGWWWWWWGLGG.',
                       '..GGGGWWWWGGGG..',
                       '..GGGGG..GGGGG..',
                       '................'], {'G': FUR, 'L': FUR_DARK, 'D': (52, 54, 62), 'P': EAR_PINK, 'W': BELLY})


if __name__ == '__main__':
    os.makedirs(SKINS, exist_ok=True)
    os.makedirs(ITEMS, exist_ok=True)
    baby_jj()
    baby_jj_wolf()
    dad()
    baby_mikey()
    pillagers()
    items()
    made = sorted(n[:-5] for n in os.listdir(SKINS) if n.endswith('.json'))
    print('wolf pack skins:', ', '.join(made), '->', os.path.relpath(SKINS))
    print('own items:', ', '.join(sorted(os.listdir(ITEMS))), '->', os.path.relpath(ITEMS))
