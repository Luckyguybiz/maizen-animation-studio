"""The heroes of the fourth video (baby Mikey and the pandas) as skins of the engine, in this video's own folder
ep4-pandas/skins, and its own flat items (16x16) in ep4-pandas/items. Made from the series' base skins (series/skins)
and the third video's babies (series/ep3-wolves/skins), the way the third video makes its own
(ep3-wolves/tools/make-skins.py). The roles: the table «Персонажи и роли» of ep4-pandas/README.md.

    mikey_baby            baby Mikey, as in video 3 (copied from ep3-wolves/skins)
    mikey_baby_mud        baby Mikey painted with mud like a panda: a white head, black patches round the eyes, black
                          arms and legs, a white body; his shell on the back stays (the "backpack" of the script).
                          His calm eyes are the dots of his skin, and the dots would vanish in the black patches: this
                          one has drawn eyes (a white eye with a small pupil) in every emotion instead
    mikey_baby_bonnet     baby Mikey in a pink baby bonnet (the head's second layer, a lace rim, a bow under the chin)
                          and a doll's dress (pink with white frills: collar, puffed sleeves, a skirt over the legs)
    jj_baby               baby JJ in Dad's red headphones, as in video 3 (copied; no wolf things)
    jj_dad                Dad, as in video 3 (copied)
    jj_sister_baby        JJ's little sister: the series' sister skin as it is (the baby size is the rig's scale)
    jj_sister_baby_dark   the sister in rage: the series' dark sister (red eyes, dark jacket) with red sparks on the
                          jacket and the sleeves
    jj_sister_baby_panda  the sister painted like a panda: a white face, black circles round the eyes, two little black
                          ears on the head
    villager, villager_vendor   the villagers of the first video, as they are (the market; cli-blocky takes one folder)

    items: butterfly_net (the sister's net), bonnet (the bonnet in a hand), teacup (the empty tea of the tea party),
    toy_cake (the wooden cake). The key of the pink room is the game's trial_key; bamboo, melon_slice, cake and
    fishing_rod are the game's own.

    python series/ep4-pandas/tools/make-skins.py        (from the project folder)

Every file in ep4-pandas/skins and ep4-pandas/items is made again on each run.
"""
import json
import os
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
BASE = os.path.join(EP, '..', 'skins')
WOLVES = os.path.join(EP, '..', 'ep3-wolves', 'skins')
SKINS = os.path.join(EP, 'skins')
ITEMS = os.path.join(EP, 'items')


def load(folder, name):
    return Image.open(os.path.join(folder, name)).convert('RGBA')


def save(im, name):
    im.save(os.path.join(SKINS, name))


def copy(folder, *names):
    for n in names:
        shutil.copyfile(os.path.join(folder, n), os.path.join(SKINS, n))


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
# the faces of the head, first layer (the second layer is the same 32 pixels to the right)
HEAD_TOP, HEAD_BOTTOM = (8, 0, 8, 8), (16, 0, 8, 8)
HEAD_RIGHT, HEAD_FRONT, HEAD_LEFT, HEAD_BACK = (0, 8, 8, 8), (8, 8, 8, 8), (16, 8, 8, 8), (24, 8, 8, 8)


def shifted(rect, dx):
    return (rect[0] + dx, rect[1], rect[2], rect[3])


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


def face_tone(im):
    """the tone the engine takes for a face (faceTone): the most common colour of rows 3-7 of the head's front"""
    count = {}
    for y in range(11, 16):
        for x in range(8, 16):
            c = im.getpixel((x, y))[:3]
            count[c] = count.get(c, 0) + 1
    return sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


# ---------------------------------------------------------------- the babies of video 3, as they are
def from_video3():
    copy(WOLVES, 'mikey_baby.png', 'mikey_baby.json',
         'jj_baby.png', 'jj_baby.json', 'jj_baby-phones-cup.png', 'jj_baby-phones-band.png', 'jj_baby-phones-arm.png',
         'jj_dad.png', 'jj_dad.json')
    # the villagers of the first video (the market), as video 3 has them
    copy(BASE, 'villager.png', 'villager.json', 'villager_vendor.png', 'villager_vendor.json', 'villager_vendor-hat.png')


def mikey_look():
    return {k: v for k, v in read_json(BASE, 'mikey.json').items() if k not in ('extras', 'boxes', 'hero')}


# ---------------------------------------------------------------- baby Mikey in panda mud
MUD_WHITE, MUD_WHITE2 = (238, 236, 228), (220, 216, 206)
MUD_BLACK, MUD_BLACK2 = (34, 32, 32), (50, 46, 44)


def mud_white(x, y):
    """white mud with a few greyer smears, two pixels long (a pixel by pixel speck reads as gravel)"""
    return MUD_WHITE2 if (x * 3 + (y // 2) * 5) % 11 == 0 else MUD_WHITE


def mud_black(x, y):
    return MUD_BLACK2 if (x * 5 + (y // 2) * 3) % 9 == 0 else MUD_BLACK


# the front of his head in mud, 8 by 8 (Mikey's eyes are at the face's outer edges, rows 3-4, his mouth below them):
# W white, K and k the black patches (two tones, so that the white stays the face's most common colour, the tone the
# engine draws a shut eye in), E under a drawn eye (white), m his own mouth as his skin draws it
MUD_FACE = ['WWWWWWWW',
            'WWWWWWWW',
            'KkKWWKkK',
            'EEkWWkEE',
            'EEKmmKEE',
            'kmmmmmmk',
            'WmmmmmmW',
            'WWmmmmWW']


def mikey_mud():
    im = load(BASE, 'mikey.png')
    for rect in (HEAD_TOP, HEAD_BOTTOM, HEAD_RIGHT, HEAD_LEFT, HEAD_BACK):
        fill(im, rect, mud_white)
    for j, line in enumerate(MUD_FACE):
        for i, ch in enumerate(line):
            p = (8 + i, 8 + j)
            if ch in 'WE':
                im.putpixel(p, MUD_WHITE + (255,))
            elif ch == 'K':
                im.putpixel(p, MUD_BLACK + (255,))
            elif ch == 'k':
                im.putpixel(p, MUD_BLACK2 + (255,))
    # the body white in front and at the sides; the shell on his back stays his own (the "backpack")
    for rect in ((16, 20, 4, 12), (20, 20, 8, 12), (28, 20, 4, 12), (20, 16, 8, 4), (28, 16, 8, 4)):
        fill(im, rect, mud_white)
    # black arms and legs, the hands and the feet too
    for rect in (ARM_R, ARM_L, LEG_R, LEG_L):
        limb(im, rect, lambda r, x: mud_black(x, r), top=mud_black, bottom=mud_black)
    save(im, 'mikey_baby_mud.png')
    assert face_tone(im) == MUD_WHITE, face_tone(im)
    look = mikey_look()
    lk = dict(look['look'])
    # his eyes drawn in every emotion: the skin's own dots would be lost in the black patches
    lk['eyesOf'] = {k: ('open' if v == 'skin' else 'half' if v == 'skinLow' else v) for k, v in lk.get('eyesOf', {}).items()}
    lk['eyesOf'] = {k: [('open' if e == 'skin' else e) for e in v] if isinstance(v, list) else v for k, v in lk['eyesOf'].items()}
    lk['lid'] = list(MUD_BLACK)
    look['look'] = lk
    put_json('mikey_baby_mud.json', {'hero': {'name': 'Baby Mikey (panda mud)'}, **look})


# ---------------------------------------------------------------- baby Mikey in a bonnet and a doll's dress
PINK, PINK_DARK, PINK_LIGHT = (255, 150, 196), (226, 100, 156), (255, 200, 224)
LACE, LACE_SHADE = (252, 248, 250), (236, 222, 230)
RIBBON, KNOT = (236, 80, 140), (196, 48, 108)


def dress(x, y):
    """pink cloth with small light dots"""
    return PINK_LIGHT if (x + 2 * y) % 5 == 0 and y % 2 == 0 else PINK


def frill(x, y):
    return LACE_SHADE if x % 3 == 2 else LACE


def mikey_bonnet():
    im = load(BASE, 'mikey.png')
    clear(im, HEAD2, TORSO2, ARM_R2, ARM_L2, LEG_R2, LEG_L2)
    # the bonnet on the head's second layer: over the top, the sides and the back; the face open
    for rect in (HEAD_TOP, HEAD_RIGHT, HEAD_LEFT, HEAD_BACK):
        fill(im, shifted(rect, 32), dress)
    # a ribbon down each side by the face (the column of a side next to the front), lace along the lower edge
    for y in range(8, 16):
        im.putpixel((39, y), RIBBON + (255,))
        im.putpixel((48, y), RIBBON + (255,))
    for x in list(range(32, 39)) + list(range(49, 64)):
        im.putpixel((x, 15), frill(x, 15) + (255,))
    # a lace rim round the top of the face: the top row, and down the edges as far as row 1 (his eyes are at the edges
    # of rows 3-4 and stay free)
    for x in range(40, 48):
        im.putpixel((x, 8), frill(x, 8) + (255,))
    for x in (40, 47):
        im.putpixel((x, 9), LACE + (255,))
    # the dress: a lace collar, pink with dots, a lace hem; all round (it covers the shell)
    x0, y0 = 16, 20
    for x in range(16, 40):
        for r in range(12):
            y = y0 + r
            c = frill(x, y) if r == 0 or r == 11 else dress(x, y)
            im.putpixel((x, y), c + (255,))
    fill(im, (20, 16, 8, 4), dress)
    fill(im, (28, 16, 8, 4), PINK_DARK)
    # puffed sleeves, his own green arms below
    for rect in (ARM_R, ARM_L):
        limb(im, rect, lambda r, x: dress(x, r) if r < 3 else frill(x, r) if r == 3 else None, top=dress)
    # the skirt over the hips, his own green legs below
    for rect in (LEG_R, LEG_L):
        limb(im, rect, lambda r, x: dress(x, r) if r < 4 else frill(x, r) if r == 4 else None, top=PINK_DARK)
    # on the second layer the sleeves and the skirt stand proud of the body: they puff
    for rect in (ARM_R2, ARM_L2):
        limb(im, rect, lambda r, x: dress(x, r) if r < 2 else frill(x, r) if r == 2 else None)
    for rect in (LEG_R2, LEG_L2):
        limb(im, rect, lambda r, x: dress(x, r) if r < 4 else frill(x, r) if r == 4 else None)
    for x in range(16, 40):                       # the skirt's top over the waist (the torso's last rows)
        im.putpixel((x, 36 + 10), PINK + (255,))
        im.putpixel((x, 36 + 11), frill(x, 47) + (255,))
    save(im, 'mikey_baby_bonnet.png')

    # the bow of the bonnet's ribbons under his chin, drawn fine
    def bow(n, i, j):
        if n in ('front', 'back'):
            return KNOT if i in (3, 4) else RIBBON if (j == 1 or i in (0, 7)) else PINK_DARK
        return RIBBON
    save(box_picture(8, 3, 1, bow), 'mikey_baby_bonnet-bow.png')
    look = mikey_look()
    put_json('mikey_baby_bonnet.json', {'hero': {'name': 'Baby Mikey (bonnet and dress)'}, **look, 'hat': 1,
                                        'boxes': [{'name': 'bow', 'attach': 'Head', 'size': [8, 3, 1], 'offset': [0, -4.5, -4.6], 'image': 'mikey_baby_bonnet-bow.png', 'scale': 0.5}]})


# ---------------------------------------------------------------- JJ's little sister
SIS_PARTS = ('jj_sister-hair.png', 'jj_sister-clip.png', 'jj_sister-lock.png', 'jj_sister-hood.png', 'jj_sister-chest.png')
SIS_DARK_PARTS = ('jj_sister_dark-hood.png', 'jj_sister_dark-chest.png')
SPARK, SPARK_HOT = (255, 40, 30), (255, 150, 70)
# a few red sparks on the dark jacket (the sides, the back, the sleeves): pixel, hot or not
SPARKS = [((17, 22), 0), ((18, 27), 1), ((29, 24), 0), ((30, 29), 0), ((34, 21), 1), ((37, 26), 0), ((33, 30), 0),
          ((38, 23), 0), ((41, 23), 0), ((43, 28), 1), ((45, 21), 0), ((50, 25), 0), ((52, 30), 1), ((34, 55), 0),
          ((39, 59), 1), ((43, 53), 0)]


def sister_json(name, hero):
    data = read_json(BASE, name)
    data.pop('hero', None)
    return {'hero': {'name': hero}, **data}


def sister_baby():
    copy(BASE, *SIS_PARTS, *SIS_DARK_PARTS)
    shutil.copyfile(os.path.join(BASE, 'jj_sister.png'), os.path.join(SKINS, 'jj_sister_baby.png'))
    put_json('jj_sister_baby.json', sister_json('jj_sister.json', 'Baby JJ Sister'))


def sister_baby_dark():
    im = load(BASE, 'jj_sister_dark.png')
    jacket = im.getpixel((44, 24))[:3]             # the dark jacket's colour, read off the sleeve
    for (x, y), hot in SPARKS:
        if im.getpixel((x, y))[:3] == jacket:      # only on the jacket (never on her hair, face or top)
            im.putpixel((x, y), (SPARK_HOT if hot else SPARK) + (255,))
    save(im, 'jj_sister_baby_dark.png')
    put_json('jj_sister_baby_dark.json', sister_json('jj_sister_dark.json', 'Baby Dark JJ Sister'))


PAINT_WHITE, PAINT_BLACK = (250, 250, 246), (26, 26, 28)
# her face (x 8-15, y 8-15 of the skin): her eyes are drawn at x 1-2 and 5-6 of rows 5-6, her mouth from row 7.
# B: black circles round the eyes, open between them (a white nose); the outer pixels of rows 5-6 are her side hair
SIS_PANDA = [(9, 12), (10, 12), (13, 12), (14, 12), (8, 13), (8, 14), (15, 13), (15, 14), (9, 15), (14, 15)]


def sister_baby_panda():
    im = load(BASE, 'jj_sister.png')
    skin = im.getpixel((12, 12))[:3]
    for x, y in pixels(HEAD_FRONT):
        if im.getpixel((x, y))[:3] == skin:
            im.putpixel((x, y), PAINT_WHITE + (255,))
    for p in SIS_PANDA:
        im.putpixel(p, PAINT_BLACK + (255,))
    save(im, 'jj_sister_baby_panda.png')
    assert face_tone(im) == PAINT_WHITE, face_tone(im)

    # two little black ears on the top of her head, drawn fine
    def ear(n, i, j):
        if n == 'front' and 1 <= i <= 2 and 1 <= j <= 2:
            return (58, 54, 58)
        return PAINT_BLACK
    save(box_picture(4, 4, 2, ear), 'jj_sister_baby_panda-ear.png')
    data = sister_json('jj_sister.json', 'Baby JJ Sister (panda paint)')
    # the base clears row 4 of her face to the skin's tone (her old brows): the tops of the circles are there
    data['look'] = dict(data['look'], clear=[])
    ears = [{'name': 'ear_r', 'attach': 'Head', 'size': [4, 4, 2], 'offset': [-2.6, 4.7, 0.0], 'image': 'jj_sister_baby_panda-ear.png', 'scale': 0.5},
            {'name': 'ear_l', 'attach': 'Head', 'size': [4, 4, 2], 'offset': [2.6, 4.7, 0.0], 'image': 'jj_sister_baby_panda-ear.png', 'scale': 0.5}]
    data['boxes'] = data.get('boxes', []) + ears
    put_json('jj_sister_baby_panda.json', data)


# ---------------------------------------------------------------- the video's own flat items, 16x16 (drawn here, not from the game)
def item(name, rows, tones):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), (name, [len(r) for r in rows])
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
    item('butterfly_net', ['.........RRRR...',
                           '.......RRW.WRR..',
                           '......RW.W.W.WR.',
                           '......R.W.W.W.R.',
                           '.....RW.W.W.W.WR',
                           '.....R.W.W.W.W.R',
                           '.....RW.W.W.W.WR',
                           '......R.W.W.W.R.',
                           '......RRW.W.WRR.',
                           '.....HHRRRRRR...',
                           '....HD..........',
                           '...HD...........',
                           '..HD............',
                           '.HD.............',
                           'HD..............',
                           'D...............'], {'R': (88, 176, 64), 'W': (244, 244, 240), 'H': (168, 124, 76), 'D': (112, 78, 44)})
    item('bonnet', ['................',
                    '.....PPPPPP.....',
                    '...PPLLLPPPPP...',
                    '..PPLLPPPPPPPP..',
                    '..PLPPPPPPPPPD..',
                    '.PPPPPPPPPPPPDD.',
                    '.PPPPPPPPPPPPPD.',
                    '.WWWWWWWWWWWWWW.',
                    '.WW.WW.WW.WW.WW.',
                    '...R........R...',
                    '....R......R....',
                    '.....R....R.....',
                    '.....RRBBRR.....',
                    '......R..R......',
                    '.....R....R.....',
                    '................'], {'P': PINK, 'L': PINK_LIGHT, 'D': PINK_DARK, 'W': LACE, 'R': RIBBON, 'B': KNOT})
    item('teacup', ['................',
                    '................',
                    '................',
                    '..SSSSSSSSSS....',
                    '..WIIIIIIIIW....',
                    '..WWWWWWWWWWHH..',
                    '..WPWWPWWPWW..H.',
                    '..WWPWWPWWPW..H.',
                    '..SWWWWWWWWS.H..',
                    '...SWWWWWWS.H...',
                    '....SWWWWS......',
                    '.QQQQQQQQQQQQ...',
                    '..GGGGGGGGGG....',
                    '................',
                    '................',
                    '................'], {'W': (250, 250, 250), 'I': (206, 206, 214), 'S': (198, 198, 206), 'P': (240, 120, 170),
                                          'H': (232, 232, 238), 'Q': (234, 234, 240), 'G': (186, 186, 196)})
    item('toy_cake', ['................',
                      '.......RR.......',
                      '.......RR.......',
                      '...TTTTTTTTTT...',
                      '..TTLTTTTTLTTT..',
                      '..TTTTTTTTTTTT..',
                      '..FFFFFFFFFFFF..',
                      '..FFFFFFFFFFFF..',
                      '..DDDDDDDDDDDD..',
                      '..FFFFFFFFFFFF..',
                      '..FGFFFFGFFFFF..',
                      '..DDDDDDDDDDDD..',
                      '..FFFFFFFFFFFF..',
                      '..FFFFGFFFFFGF..',
                      '..BBBBBBBBBBBB..',
                      '................'], {'R': (204, 40, 40), 'T': (226, 196, 140), 'L': (240, 216, 166), 'F': (196, 154, 96),
                                            'G': (176, 134, 80), 'D': (140, 100, 60), 'B': (110, 78, 46)})


# the game's own things the heroes hold in this video (textures-26.3/items/<name>.json): checked, not made
GAME_ITEMS = ('bamboo', 'melon_slice', 'cake', 'fishing_rod', 'trial_key')


def check_game_items():
    root = os.path.join(EP, '..', '..', 'sancho-engine', '.cache', 'blocky', 'textures-26.3', 'items')
    if not os.path.isdir(root):
        print('game items: textures-26.3 is not unpacked on this computer, not checked')
        return
    have = [n for n in GAME_ITEMS if os.path.exists(os.path.join(root, f'{n}.json'))]
    lack = [n for n in GAME_ITEMS if n not in have]
    print('game items:', ', '.join(have), ('| MISSING: ' + ', '.join(lack)) if lack else '')


if __name__ == '__main__':
    shutil.rmtree(SKINS, ignore_errors=True)
    shutil.rmtree(ITEMS, ignore_errors=True)
    os.makedirs(SKINS, exist_ok=True)
    os.makedirs(ITEMS, exist_ok=True)
    from_video3()
    mikey_mud()
    mikey_bonnet()
    sister_baby()
    sister_baby_dark()
    sister_baby_panda()
    items()
    made = sorted(n[:-5] for n in os.listdir(SKINS) if n.endswith('.json'))
    print('panda video skins:', ', '.join(made), '->', os.path.relpath(SKINS))
    print('own items:', ', '.join(sorted(os.listdir(ITEMS))), '->', os.path.relpath(ITEMS))
    check_game_items()
