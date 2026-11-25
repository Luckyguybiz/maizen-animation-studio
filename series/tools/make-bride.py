"""The dark sister in her wedding dress with a veil (the owner's note #194 of 25.11.2026: «Девушку надо в свадебном
платье сделать с фатой»): a costume of her skin for the wedding scenes (s00, s28, s28b; the actor SISB of stagekit).
The clothes of the body, the arms and the legs take the ivory of a dress (their shading kept by brightness); the skin
and the hair stay; the second layer of the head gets a white veil over the top, the back and the sides, the face open
under a thin band at the brow.

    python series/tools/make-bride.py  ->  series/skins/jj_sister_dark_bride.png and .json
"""
import json
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SKINS = os.path.join(HERE, '..', 'skins')
SRC, DST = 'jj_sister_dark', 'jj_sister_dark_bride'
IVORY = (252, 248, 238)
VEIL = (255, 255, 255, 235)

# the parts of a 64x64 skin with clothes: (x0, y0, x1, y1), both layers of the body, the arms and the legs
CLOTH = [(16, 16, 40, 32), (16, 32, 40, 48),            # body, its second layer
         (40, 16, 56, 32), (40, 32, 56, 48),            # right arm
         (32, 48, 48, 64), (48, 48, 64, 64),            # left arm
         (0, 16, 16, 32), (0, 32, 16, 48),              # right leg
         (16, 48, 32, 64), (0, 48, 16, 64)]             # left leg


def is_skin(c):
    r, g, b = c[:3]
    return r > 200 and 140 < g < 225 and 110 < b < 195 and r - b > 40


def is_hair(c):
    r, g, b = c[:3]
    return 40 < r < 140 and g < r and b < g and r - b > 25


def main():
    im = Image.open(os.path.join(SKINS, f'{SRC}.png')).convert('RGBA')
    px = im.load()
    for x0, y0, x1, y1 in CLOTH:
        for y in range(y0, y1):
            for x in range(x0, x1):
                c = px[x, y]
                if c[3] == 0 or is_skin(c) or is_hair(c):
                    continue
                lum = (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255
                k = 0.86 + 0.14 * lum
                px[x, y] = (round(IVORY[0] * k), round(IVORY[1] * k), round(IVORY[2] * k), 255)
    # the veil on the head's second layer: top 40-48 x 0-8, back 56-64 x 8-16, sides 32-40 and 48-56 x 8-16,
    # the front 40-48 x 8-16 only a band at the brow
    for y in range(0, 8):
        for x in range(40, 48):
            px[x, y] = VEIL
    for y in range(8, 16):
        for x in range(56, 64):
            px[x, y] = VEIL
    for y in range(8, 14):
        for x in list(range(32, 40)) + list(range(48, 56)):
            px[x, y] = VEIL
    for x in range(40, 48):
        px[x, 8] = (255, 236, 160, 255)            # the band of the veil at the brow, a little gold
    im.save(os.path.join(SKINS, f'{DST}.png'))
    cfg = json.load(open(os.path.join(SKINS, f'{SRC}.json'), encoding='utf-8'))
    cfg['hero'] = {'name': 'Dark JJ Sister Bride'}
    # the boxes of her own costume (the hood at the neck, the chest of her top) in the dress's ivory too
    for box in cfg.get('boxes', []):
        if box.get('image', '').startswith(f'{SRC}-'):
            b = Image.open(os.path.join(SKINS, box['image'])).convert('RGBA')
            q = b.load()
            for y in range(b.height):
                for x in range(b.width):
                    c = q[x, y]
                    if c[3] == 0 or is_skin(c) or is_hair(c):
                        continue
                    k = 0.86 + 0.14 * (0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]) / 255
                    q[x, y] = (round(IVORY[0] * k), round(IVORY[1] * k), round(IVORY[2] * k), 255)
            name = box['image'].replace(f'{SRC}-', f'{DST}-')
            b.save(os.path.join(SKINS, name))
            box['image'] = name
    cfg['hat'] = max(cfg.get('hat', 0.5), 0.5)
    json.dump(cfg, open(os.path.join(SKINS, f'{DST}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{DST}: dress and veil -> {SKINS}')


if __name__ == '__main__':
    main()
