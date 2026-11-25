"""The heroes of the second video (the beach) as skins of the engine, in this video's own folder ep2-beach/skins:
the base skins and costumes of the series are copied in as they are (series/skins stays the first video's), and the
beach costumes are made from them.

    jj_beach            JJ in a red beach shirt with white flowers, short sleeves, black shorts, bare legs, his pink shoes
    jj_sister_beach     the sister in a red one-piece swimsuit with white stripes at the sides, bare arms and legs, pink flip-flops
    jj_sister_beach_dark  the same in black with red stripes, the dark sister's red eyes (her rage at the beach)
    mikey_beach         Mikey with a diving mask and a snorkel
    mikey_float         Mikey with the mask and a yellow rubber ring round his waist with a duck's head in front
    host                the festival's host: a villager in a straw hat

    python ep2-beach/tools/make-beach-skins.py       (from the series folder)

Every file here is made again from series/skins on each run.
"""
import json
import os
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
BASE = os.path.join(EP, '..', 'skins')
SKINS = os.path.join(EP, 'skins')


def hexc(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def load(name):
    return Image.open(os.path.join(SKINS, name)).convert('RGBA')


def save(im, name):
    im.save(os.path.join(SKINS, name))


def read_json(name):
    with open(os.path.join(SKINS, name), encoding='utf-8') as f:
        return json.load(f)


def put_json(name, data):
    with open(os.path.join(SKINS, name), 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# islands of a 64x64 skin [x, y, w, h]; the faces of a limb are its rows 20-31 (or 52-63), the top and bottom its rows 16-19 (48-51)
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


def row(rect, y):
    """the row of a limb's faces at y (0 = its first face row), as a y of the picture"""
    return rect[1] + 4 + y


def paint_limb(im, rect, colour_of_row, top=None, bottom=None, keep=None):
    """the faces of a limb row by row (row 0-11 from the shoulder or the hip down); `colour_of_row(r, x)` gives a colour
    or None to keep the pixel; `top` and `bottom` paint the end faces"""
    x0, y0, w, _ = rect
    for r in range(12):
        y = y0 + 4 + r
        for x in range(x0, x0 + w):
            c = im.getpixel((x, y))
            if c[3] < 128 or (keep and keep(c)):
                continue
            n = colour_of_row(r, x)
            if n is not None:
                im.putpixel((x, y), n + (255,))
    for paint, ys in ((top, range(y0, y0 + 4)), (bottom, range(y0, y0 + 4))):
        if paint is None:
            continue
        for y in ys:
            for x in range(x0, x0 + w):
                c = im.getpixel((x, y))
                if c[3] < 128:
                    continue
                # the top face is the first half of the top strip, the bottom face the second (by the engine's unwrap)
                d = 4 if w == 16 else 3
                fw = 4 if w == 16 else 3
                is_top = x0 + d <= x < x0 + d + fw
                is_bottom = x0 + d + fw <= x < x0 + d + 2 * fw
                if (paint is top and is_top) or (paint is bottom and is_bottom):
                    im.putpixel((x, y), paint + (255,))


def box_picture(w, h, d, face):
    """a picture for a box of w x h x d pixels unwrapped as the engine unwraps one (2 (d + w) by d + h)"""
    im = Image.new('RGBA', (2 * (d + w), d + h), (0, 0, 0, 0))
    rects = {'top': (d, 0, w, d), 'bottom': (d + w, 0, w, d), 'right': (0, d, d, h), 'front': (d, d, w, h), 'left': (d + w, d, d, h), 'back': (2 * d + w, d, w, h)}
    for name, (x0, y0, fw, fh) in rects.items():
        for j in range(fh):
            for i in range(fw):
                c = face(name, i, j)
                if c is not None:
                    im.putpixel((x0 + i, y0 + j), c if len(c) == 4 else c + (255,))
    return im


# ---------------------------------------------------------------- the base skins, as they are
def copy_base():
    os.makedirs(SKINS, exist_ok=True)
    for n in os.listdir(BASE):
        if n.endswith(('.png', '.json')):
            shutil.copyfile(os.path.join(BASE, n), os.path.join(SKINS, n))


# ---------------------------------------------------------------- JJ on the beach
JJ_SKIN = hexc('ecb87b')
SHIRT, FLOWER, SHORTS = hexc('c81414'), hexc('f6f2ee'), hexc('1e1e22')


def flowery(x, y):
    """the shirt's pattern: small white flowers (a pixel) on red, on a lattice that never repeats on the next row"""
    return FLOWER if (x * 3 + y * 5) % 11 == 0 else SHIRT


JJ_MOUTH = {'mouth': [204, 32, 44], 'mouthLine': [24, 18, 18], 'tongue': [255, 138, 164]}


def jj_beach():
    im = load('jj.png')
    # no hood on the beach: the head of his second skin (variant B, the hair without the hood)
    b = load('jj-b.png')
    for p in pixels((0, 0, 64, 16)):
        im.putpixel(p, b.getpixel(p))
    # the red of the hood that variant B still has on the second layer of the head goes too
    for p in pixels((32, 0, 32, 16)):
        c = im.getpixel(p)
        if c[3] > 0 and c[0] > 120 and c[1] < 60 and c[2] < 60:
            im.putpixel(p, (0, 0, 0, 0))
    clear(im, TORSO2, ARM_R2, ARM_L2, LEG_R2, LEG_L2)
    # the torso: the shirt down to row 8, the shorts' waistband and the shorts below; an open collar in the front
    x0, y0, w, _ = TORSO
    for r in range(12):
        y = y0 + 4 + r
        for x in range(x0, x0 + w):
            im.putpixel((x, y), (flowery(x, y) if r < 9 else SHORTS) + (255,))
    for x, y in ((23, 20), (24, 20), (23, 21), (24, 21), (23, 22)):
        im.putpixel((x, y), JJ_SKIN + (255,))
    for x, y in ((22, 20), (25, 20)):        # the collar's white edge
        im.putpixel((x, y), FLOWER + (255,))
    for x in range(20, 28):                  # the shoulders' top: the shirt
        for y in range(16, 20):
            im.putpixel((x, y), SHIRT + (255,))
    # the arms: a short sleeve (rows 0-3) with a white hem, bare below
    for rect in (ARM_R, ARM_L):
        paint_limb(im, rect, lambda r, x: (flowery(x, r) if r < 3 else FLOWER if r == 3 else JJ_SKIN), top=SHIRT, bottom=JJ_SKIN)
    # the legs: the shorts to row 4, bare from there to his pink shoes (rows 9-11 kept)
    for rect in (LEG_R, LEG_L):
        paint_limb(im, rect, lambda r, x: SHORTS if r < 5 else (JJ_SKIN if r < 9 else None), top=SHORTS)
    save(im, 'jj_beach.png')
    base = {k: v for k, v in read_json('jj.json').items() if k != 'extras'}
    # the smooth mouth of the reference's JJ, the same as in the first video (the owner's notes #9, #53; the engine's
    # mouthLine, sancho-engine 1a42b65): red inside, a dark line round it, a pink tongue
    base['look'] = dict(base.get('look', {}), **JJ_MOUTH)
    put_json('jj_beach.json', {'hero': {'name': 'JJ Beach'}, **base})


# ---------------------------------------------------------------- the sister on the beach
SIS_SKIN = (254, 191, 158)
HAIR = (75, 35, 23)


def is_hair(c):
    return abs(c[0] - HAIR[0]) + abs(c[1] - HAIR[1]) + abs(c[2] - HAIR[2]) < 30


def sister_beach(suit, stripe, sandal, name, base_json, hero_name, dark=False):
    im = load(base_json.replace('.json', '.png'))   # the dark one from the dark skin: her eyes and face as hers
    clear(im, TORSO2, ARM_R2, ARM_L2, LEG_R2, LEG_L2)
    if dark:
        # the skin keeps the blue irises of the plain sister under the face the engine draws, and they showed round her
        # red pupils (the owner, 24.11: «баг с глазами синими»): on the front of the head every blue pixel goes white
        for x in range(8, 16):
            for y in range(8, 16):
                c = im.getpixel((x, y))
                if c[3] > 127 and c[2] > 180 and c[2] - c[0] > 80:
                    im.putpixel((x, y), (255, 255, 255, 255))
    # a side-swept fringe lying on the forehead (the owner, 24.11: «причёску более красивой, чтобы на лбу лежала»):
    # strands on the head's second layer (the engine gives it volume), longer on her right, a parting over her left
    # eye, the forehead under them in the hair's shadow; nothing over the eyes (row 5)
    fringe = ['.LHLHLH.',
              'HLHLHLHL',
              'HLHLHLHL',
              'LHLH.LHL',
              'HL.....H']
    tone = {'H': (75, 35, 23), 'L': (104, 54, 38), 'D': (62, 27, 19)}
    for j, line in enumerate(fringe):
        for i, ch in enumerate(line):
            if ch != '.':
                im.putpixel((40 + i, 8 + j), tone[ch] + (255,))
                im.putpixel((8 + i, 8 + j), tone[ch] + (255,))
    # the torso: a one-piece swimsuit; a round neckline in the front, a white stripe down each side; the hair she has
    # painted over her shoulders stays
    x0, y0, w, _ = TORSO
    for r in range(12):
        y = y0 + 4 + r
        for x in range(x0, x0 + w):
            c = im.getpixel((x, y))
            if 20 <= x <= 27 and is_hair(c):
                continue
            side = x0 <= x < x0 + 4 or x0 + 12 <= x < x0 + 16
            colour = stripe if side and x in (x0 + 1, x0 + 2, x0 + 13, x0 + 14) else suit
            im.putpixel((x, y), colour + (255,))
    for x, y in ((22, 20), (23, 20), (24, 20), (25, 20), (23, 21), (24, 21)):
        if not is_hair(im.getpixel((x, y))):
            im.putpixel((x, y), SIS_SKIN + (255,))
    for x in range(20, 28):
        for y in range(16, 20):
            c = im.getpixel((x, y))
            if c[3] > 127 and not is_hair(c):
                im.putpixel((x, y), (SIS_SKIN if y < 20 and (x in (20, 27) or True) else suit) + (255,))
    # bare arms and legs; flip-flops on the last row of the feet
    for rect in (ARM_R, ARM_L):
        paint_limb(im, rect, lambda r, x: SIS_SKIN, top=SIS_SKIN, bottom=SIS_SKIN)
    for rect in (LEG_R, LEG_L):
        paint_limb(im, rect, lambda r, x: SIS_SKIN if r < 11 else sandal, top=suit, bottom=sandal)
    save(im, f'{name}.png')
    # her boxes: the hair, the clip and the locks as hers; no hood on the beach; whatever covers her chest (the base
    # calls it top, top2 or chest, as the first video's session has it now) in the swimsuit's colour, its shades kept
    base = read_json(base_json)
    boxes = []
    for b in base.get('boxes', []):
        b = dict(b)
        if b['name'] == 'hood':
            continue
        if b['name'] in ('top', 'top2', 'chest'):
            src = load(b['image'])
            out = Image.new('RGBA', src.size, (0, 0, 0, 0))
            for p in pixels((0, 0) + src.size):
                c = src.getpixel(p)
                if c[3] > 0:
                    k = 0.75 + 0.25 * (sum(c[:3]) / 765)
                    out.putpixel(p, tuple(min(255, int(v * k)) for v in suit) + (c[3],))
            b['image'] = f"{name}-{b['name']}.png"
            save(out, b['image'])
        boxes.append(b)
    # a prettier mouth (the owner, 24.11: «рот более красивым»): as the reference draws it, a dark red-black outline and
    # inside, white teeth, a pink tongue; anger an open crooked smile with teeth instead of a clenched brown grate
    look = dict(base.get('look', {}))
    look.update({'mouth': [74, 14, 24], 'tongue': [246, 120, 140]})
    mouth_of = dict(look.get('mouthOf', {}))
    mouth_of.update({'anger': 'flat', 'shout': 'roar', 'fear': 'small', 'surprise': 'small'})  # (the rest mouth differs from the speech ones, the engine's face art)
    look['mouthOf'] = mouth_of
    # fangs over a mouth six pixels wide made a mush of teeth (the owner, 24.11: «понятный с зубами, чтобы не был каши»):
    # the teeth of the open mouths are enough
    look['fangs'] = False
    # her eyes sit low, so her mouths start at row 28 (the base's mouthTop) and must be four rows at most, or they run
    # off her chin (and drawn higher they cover her eyes): open smiles with a row of teeth and the tongue under it
    put_json(f'{name}.json', {'hero': {'name': hero_name}, **{k: v for k, v in base.items() if k not in ('boxes', 'extras', 'hero', 'look')}, 'look': look, 'boxes': boxes})


# ---------------------------------------------------------------- Mikey on the beach
MASK, GLASS, TUBE, TUBE_TIP = (24, 24, 28), (150, 220, 255), (240, 200, 40), (230, 70, 40)


def mikey_boxes():
    # the diving mask, pushed up on his forehead so his eyes and faces show (the mask over the eyes hid them): a black frame round two eyes, the glass a pale blue line under the frame's top (the eyes show
    # through the hole), drawn at half size like the suit's glasses
    frame = ['KKKKKKKKKKKKKKKKK',
             'KWggggKKKKKWggggK',
             'KggggggK.KggggggK',
             'KKKKKKKKKKKKKKKKK']

    def mask(n, i, j):
        if n != 'front':
            return MASK
        ch = frame[j][i]
        # the glass a see-through pale blue (the eyes show through it), a white glint in its corner
        return None if ch == '.' else {'g': GLASS + (110,), 'W': (255, 255, 255), 'K': MASK}[ch]
    save(box_picture(17, 4, 1, mask), 'mikey_beach-mask.png')
    # the snorkel: a yellow tube up the side of the head with a red tip
    save(box_picture(1, 9, 1, lambda n, i, j: TUBE_TIP if j < 2 else TUBE), 'mikey_beach-snorkel.png')
    # the rubber ring: a yellow band round the waist with white stripes, and the duck's head in front, its beak orange
    ring = lambda n, i, j: ((255, 255, 255) if n != 'top' and n != 'bottom' and i % 4 == 0 else (250, 210, 30))
    save(box_picture(12, 3, 8, ring), 'mikey_float-ring.png')
    beak = ['YYYY', 'YKYK', 'YYYY', 'OOOO']

    def duck(n, i, j):
        if n == 'front':
            ch = beak[j][i]
            return {'Y': (250, 215, 40), 'K': (20, 20, 20), 'O': (245, 130, 30)}[ch]
        return (250, 215, 40)
    save(box_picture(4, 4, 3, duck), 'mikey_float-duck.png')
    return (
        [{'name': 'mask', 'attach': 'Head', 'size': [17, 4, 1], 'offset': [0, 2.9, -4.4], 'image': 'mikey_beach-mask.png', 'scale': 0.5},
         {'name': 'snorkel', 'attach': 'Head', 'size': [1, 9, 1], 'offset': [4.4, 3.5, -1.0], 'image': 'mikey_beach-snorkel.png'}],
        [{'name': 'ring', 'attach': 'Torso', 'size': [12, 3, 8], 'offset': [0, -4.5, 0], 'image': 'mikey_float-ring.png'},
         {'name': 'duck', 'attach': 'Torso', 'size': [4, 4, 3], 'offset': [0, -2.5, -5.5], 'image': 'mikey_float-duck.png'}],
    )


def mikey_beach():
    mask, ring = mikey_boxes()
    base = {k: v for k, v in read_json('mikey.json').items() if k not in ('extras', 'boxes', 'hero')}
    # the mouth by the emotion (the critic, 24.11: Mikey grinned in sad, crying and scared shots, his mouth was the
    # skin's own in every face)
    base['look'] = dict(base.get('look', {}), restMouth='drawn', talkMouth='drawn')
    shutil.copyfile(os.path.join(SKINS, 'mikey.png'), os.path.join(SKINS, 'mikey_beach.png'))
    shutil.copyfile(os.path.join(SKINS, 'mikey.png'), os.path.join(SKINS, 'mikey_float.png'))
    put_json('mikey_beach.json', {'hero': {'name': 'Mikey Beach'}, **base, 'boxes': mask})
    put_json('mikey_float.json', {'hero': {'name': 'Mikey Float'}, **base, 'boxes': mask + ring})


# ---------------------------------------------------------------- the host: a villager in a straw hat
STRAW, STRAW_DARK, BAND = (232, 200, 110), (196, 160, 80), (200, 40, 40)


def host():
    shutil.copyfile(os.path.join(SKINS, 'villager.png'), os.path.join(SKINS, 'host.png'))
    weave = lambda n, i, j: STRAW_DARK if (i + j) % 3 == 0 else STRAW
    save(box_picture(14, 1, 14, weave), 'host-brim.png')
    save(box_picture(9, 3, 9, lambda n, i, j: BAND if (j == 2 and n not in ('top', 'bottom')) else weave(n, i, j)), 'host-crown.png')
    put_json('host.json', {**read_json('villager.json'), 'hero': {'name': 'Festival Host'},
                           'boxes': [{'name': 'brim', 'attach': 'Head', 'size': [14, 1, 14], 'offset': [0, 3.0, 0], 'image': 'host-brim.png'},
                                     {'name': 'crown', 'attach': 'Head', 'size': [9, 3, 9], 'offset': [0, 5.0, 0], 'image': 'host-crown.png'}]})


# ---------------------------------------------------------------- the pillagers: villagers gone bad (grey skin, a dark robe, a helmet)
def pillagers():
    src = Image.open(os.path.join(SKINS, 'villager.png')).convert('RGBA')
    im = Image.new('RGBA', src.size, (0, 0, 0, 0))
    for x in range(src.size[0]):
        for y in range(src.size[1]):
            r, g, b, a = src.getpixel((x, y))
            if a == 0:
                continue
            lum = 0.3 * r + 0.59 * g + 0.11 * b
            if g > r + 40:                       # the green eyes go a dull dark grey
                c = (50, 54, 58)
            elif r > g + 25 and lum > 95:        # skin: the grey of the game's illagers
                k = lum / 150
                c = (int(148 * k), int(152 * k), int(150 * k))
            else:                                # robe, brows: dark slate
                k = max(0.5, lum / 90)
                c = (int(46 * k), int(48 * k), int(58 * k))
            im.putpixel((x, y), c + (a,))
    for name in ('pillager', 'pillager_boss'):
        im.save(os.path.join(SKINS, f'{name}.png'))
    iron = lambda n, i, j: (120, 124, 130) if (i + j) % 4 == 0 else (150, 154, 160)
    save(box_picture(9, 3, 9, iron), 'pillager-helmet.png')
    gold = lambda n, i, j: (250, 200, 50) if j == 1 and n not in ('top', 'bottom') else iron(n, i, j)
    save(box_picture(9, 3, 9, gold), 'pillager_boss-helmet.png')
    save(box_picture(3, 2, 1, lambda n, i, j: (12, 12, 12)), 'pillager_boss-patch.png')
    base = read_json('villager.json')
    look = dict(base['look']); look.update({'iris': [30, 30, 34], 'irisDark': [30, 30, 34]})
    helmet = lambda img: {'name': 'helmet', 'attach': 'Head', 'size': [9, 3, 9], 'offset': [0, 3.6, 0], 'image': img}
    put_json('pillager.json', {**base, 'hero': {'name': 'Pillager'}, 'look': look, 'boxes': [helmet('pillager-helmet.png')]})
    put_json('pillager_boss.json', {**base, 'hero': {'name': 'Pillager Boss'}, 'look': look,
                                    'boxes': [helmet('pillager_boss-helmet.png'),
                                              {'name': 'patch', 'attach': 'Head', 'size': [3, 2, 1], 'offset': [-1.8, 0.4, -4.6], 'image': 'pillager_boss-patch.png'}]})

    # the boss in the sea (the owner, 24.11: who is that and why is he in the water? give him a snorkel and a ring): a
    # snorkel up the side of his helmet and a red and white rubber ring round his waist
    im.save(os.path.join(SKINS, 'pillager_boss_swim.png'))
    save(box_picture(1, 10, 1, lambda n, i, j: TUBE_TIP if j < 2 else (60, 200, 120)), 'pillager_boss_swim-snorkel.png')
    stripes = lambda n, i, j: (240, 240, 240) if (i // 3) % 2 else (215, 40, 40)
    save(box_picture(12, 3, 9, stripes), 'pillager_boss_swim-ring.png')
    put_json('pillager_boss_swim.json', {**base, 'hero': {'name': 'Pillager Boss Swimming'}, 'look': look,
                                         'boxes': [helmet('pillager_boss-helmet.png'),
                                                   {'name': 'patch', 'attach': 'Head', 'size': [3, 2, 1], 'offset': [-1.8, 0.4, -4.6], 'image': 'pillager_boss-patch.png'},
                                                   {'name': 'snorkel', 'attach': 'Head', 'size': [1, 10, 1], 'offset': [4.6, 3.0, -1.0], 'image': 'pillager_boss_swim-snorkel.png'},
                                                   {'name': 'ring', 'attach': 'Torso', 'size': [12, 3, 9], 'offset': [0, -4.5, 0], 'image': 'pillager_boss_swim-ring.png'}]})


if __name__ == '__main__':
    copy_base()
    jj_beach()
    sister_beach(hexc('d01818'), (250, 250, 250), (255, 90, 170), 'jj_sister_beach', 'jj_sister.json', 'JJ Sister Beach')
    sister_beach(hexc('18181c'), hexc('d01818'), hexc('d01818'), 'jj_sister_beach_dark', 'jj_sister_dark.json', 'Dark JJ Sister Beach', dark=True)
    mikey_beach()
    host()
    pillagers()
    print('beach skins: jj_beach, jj_sister_beach, jj_sister_beach_dark, mikey_beach, mikey_float, host ->', os.path.relpath(SKINS))
