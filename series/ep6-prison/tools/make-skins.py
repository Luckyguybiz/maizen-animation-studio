"""Generates all 10 high-detail pixel-shaded hero skins & 3D police caps for ep6-prison in series/ep6-prison/skins/.

    python series/ep6-prison/tools/make-skins.py

Every fabric uses authentic Minecraft-style pixel-by-pixel shading (subtle woven grain, seam shadows,
collar/lapel highlights, pocket/belt detail) matching jj.png & jj_sister_dark.png's visual quality.
"""
import json
import os
import shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
BASE = os.path.join(EP, '..', 'skins')
SKINS = os.path.join(EP, 'skins')
os.makedirs(SKINS, exist_ok=True)


def load(name):
    im = Image.open(os.path.join(BASE, name)).convert('RGBA')
    if im.size == (64, 32):
        out = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        out.paste(im, (0, 0))
        return out
    return im


def save(im, name):
    im.save(os.path.join(SKINS, name))


def read_json(name):
    with open(os.path.join(BASE, name), encoding='utf-8') as f:
        return json.load(f)


def put_json(name, data):
    with open(os.path.join(SKINS, name), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write('\n')


def shade(col, factor):
    return tuple(max(0, min(255, int(round(c * factor)))) for c in col[:3])


def grain(col, x, y, amp=0.06):
    """Deterministic Minecraft fabric micro-shading per pixel."""
    h = ((x * 374761393 + y * 668265263) ^ (x * y * 1274126177)) & 255
    delta = ((h / 255.0) * 2.0 - 1.0) * amp
    return shade(col, 1.0 + delta)


# 64x64 Minecraft skin islands: (x, y, w, h)
TORSO = (16, 16, 24, 16)
TORSO2 = (16, 32, 24, 16)
ARM_R, ARM_R2 = (40, 16, 16, 16), (40, 32, 16, 16)
ARM_L, ARM_L2 = (32, 48, 16, 16), (48, 48, 16, 16)
LEG_R, LEG_R2 = (0, 16, 16, 16), (0, 32, 16, 16)
LEG_L, LEG_L2 = (16, 48, 16, 16), (0, 48, 16, 16)


def pixels(rect):
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            yield x, y


def clear(im, *rects):
    for r in rects:
        for p in pixels(r):
            im.putpixel(p, (0, 0, 0, 0))


def fill(im, rect, col):
    for x, y in pixels(rect):
        c = col(x, y) if callable(col) else col
        if c is not None:
            im.putpixel((x, y), tuple(c) + (255,) if len(c) == 3 else tuple(c))


def limb(im, rect, fn, top=None, bottom=None):
    x0, y0, w, _ = rect
    for r in range(12):
        for x in range(x0, x0 + w):
            c = fn(r, x - x0)
            if c is not None:
                im.putpixel((x, y0 + 4 + r), tuple(c) + (255,) if len(c) == 3 else tuple(c))
    if top is not None:
        fill(im, (x0 + 4, y0, 4, 4), lambda x, y: grain(top, x, y, 0.05))
    if bottom is not None:
        fill(im, (x0 + 8, y0, 4, 4), lambda x, y: grain(bottom, x, y, 0.05))


def box_picture(w, h, d, face):
    im = Image.new('RGBA', (2 * (d + w), d + h), (0, 0, 0, 0))
    rects = {
        'top': (d, 0, w, d),
        'bottom': (d + w, 0, w, d),
        'right': (0, d, d, h),
        'front': (d, d, w, h),
        'left': (d + w, d, d, h),
        'back': (2 * d + w, d, w, h),
    }
    for name, (x0, y0, fw, fh) in rects.items():
        for j in range(fh):
            for i in range(fw):
                c = face(name, i, j)
                if c is not None:
                    im.putpixel((x0 + i, y0 + j), tuple(c) if len(c) == 4 else tuple(c) + (255,))
    return im


# Rich shaded palette
WHITE = (242, 244, 248)
STRIPE_DARK = (30, 33, 42)
NAVY = (32, 54, 112)
NAVY_DARK = (20, 32, 68)
NAVY_LIGHT = (54, 84, 152)
GOLD = (250, 206, 54)
GOLD_SHADE = (208, 156, 28)
RED_HEART = (238, 34, 78)
PINK_ACCENT = (255, 92, 178)
SKIN_JJ = (242, 192, 152)
SKIN_MIKEY = (72, 166, 48)
SKIN_SIS = (240, 192, 162)
BOOT_DARK = (26, 26, 34)
JJ_SNEAKER = (255, 22, 198)  # JJ's authentic signature magenta sneakers!
BELT_BLACK = (22, 24, 30)
VISOR_BLACK = (18, 22, 32)
VISOR_GLINT = (48, 56, 76)


def copy_base(names):
    for n in names:
        src = os.path.join(BASE, n)
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(SKINS, n))


BASE_FILES = [
    'jj.png', 'jj.json',
    'mikey.png', 'mikey.json',
    'jj_sister.png', 'jj_sister.json',
    'jj_sister_dark.png', 'jj_sister_dark.json',
    'jj_sister-hair.png', 'jj_sister-clip.png', 'jj_sister-lock.png',
    'jj_sister-hood.png', 'jj_sister-chest.png',
    'jj_sister_dark-hood.png', 'jj_sister_dark-chest.png',
    'villager.png', 'villager.json',
]
copy_base(BASE_FILES)


# Shaded black-and-white prison jumpsuit with collar, fold shadows, and chest patch
def paint_prison_stripes(im, hand_color, shoe_color, is_jj=False):
    clear(im, TORSO2, ARM_R2, ARM_L2, LEG_R2, LEG_L2)

    def stripe_col(r, x, w):
        base = STRIPE_DARK if (r // 2) % 2 == 0 else WHITE
        # Subtle edge shading for 3D cloth depth
        edge = 0.88 if (x in (0, w - 1) or r == 11) else (1.04 if r % 2 == 0 else 0.96)
        return grain(shade(base, edge), x, r, 0.05)

    def torso_fn(r, x):
        # Front face is x=4..11 in TORSO island
        if r == 0 and 6 <= x <= 9:
            return shade(hand_color, 0.94)  # collar neck V
        if r == 1 and 7 <= x <= 8:
            return shade(hand_color, 0.88)
        if r == 9:
            return grain(BELT_BLACK, x, r, 0.04)  # waist seam
        return stripe_col(r, x % 8, 8)

    limb(im, TORSO, torso_fn, top=STRIPE_DARK, bottom=STRIPE_DARK)
    # Crisp prisoner number patch on front left chest (x=24..26, y=22..24)
    fill(im, (24, 22, 3, 2), lambda x, y: WHITE if y == 22 else RED_HEART)
    im.putpixel((25, 22), STRIPE_DARK + (255,))
    # Waist buckle highlight
    fill(im, (23, 29, 2, 1), GOLD)

    def arm_fn(r, x):
        if r >= 9:
            return grain(hand_color, x, r, 0.04)
        if r == 8:
            return shade(STRIPE_DARK, 0.82)  # wrist cuff shadow
        return stripe_col(r, x % 4, 4)

    limb(im, ARM_R, arm_fn, top=STRIPE_DARK, bottom=hand_color)
    limb(im, ARM_L, arm_fn, top=STRIPE_DARK, bottom=hand_color)

    def leg_fn(r, x):
        if r == 11:
            return grain(WHITE if is_jj else BOOT_DARK, x, r, 0.03)  # sneaker white sole
        if r >= 9:
            if is_jj and r == 9 and (x % 4) in (1, 2):
                return WHITE  # white laces
            return grain(shoe_color, x, r, 0.05)
        if r == 8:
            return shade(STRIPE_DARK, 0.85)
        return stripe_col(r, x % 4, 4)

    limb(im, LEG_R, leg_fn, top=STRIPE_DARK, bottom=WHITE if is_jj else BOOT_DARK)
    limb(im, LEG_L, leg_fn, top=STRIPE_DARK, bottom=WHITE if is_jj else BOOT_DARK)


def make_jj_prisoner():
    im = load('jj.png')
    paint_prison_stripes(im, SKIN_JJ, JJ_SNEAKER, is_jj=True)
    save(im, 'jj_prisoner.png')
    cfg = read_json('jj.json')
    cfg['hero'] = {'name': 'JJ (Prisoner)'}
    put_json('jj_prisoner.json', cfg)


def make_mikey_prisoner():
    im = load('mikey.png')
    paint_prison_stripes(im, SKIN_MIKEY, BOOT_DARK, is_jj=False)
    save(im, 'mikey_prisoner.png')
    cfg = read_json('mikey.json')
    cfg['hero'] = {'name': 'Mikey (Prisoner)'}
    # Keep Mikey's iconic authentic cute open smile!
    put_json('mikey_prisoner.json', cfg)


# Shaded 3D peaked police cap boxes (crown + visor brim with highlight glint + gold star emblem)
def make_police_cap_textures(prefix, crown_col, band_col, emblem_col):
    def crown_face(face, i, j):
        if face == 'top':
            border = (i in (0, 9) or j in (0, 9))
            return grain(shade(crown_col, 0.85 if border else 1.12), i, j, 0.05)
        if face == 'front':
            if j == 2:
                return grain(shade(band_col, 0.92), i, j, 0.04)
            if 4 <= i <= 5 and j == 1:
                return GOLD if i == 4 else GOLD_SHADE
            if i == 4 and j == 0:
                return emblem_col
        elif j == 2 and face in ('left', 'right', 'back'):
            return grain(shade(band_col, 0.88), i, j, 0.04)
        shade_k = 1.06 if j == 0 else 0.94
        return grain(shade(crown_col, shade_k), i, j, 0.06)

    save(box_picture(10, 3, 10, crown_face), f'{prefix}-cap.png')

    def brim_face(face, i, j):
        if face == 'top' and j == 1 and 2 <= i <= 5:
            return VISOR_GLINT
        return grain(VISOR_BLACK, i, j, 0.05)

    save(box_picture(8, 1, 3, brim_face), f'{prefix}-brim.png')
    return [
        {'name': 'cap', 'attach': 'Head', 'size': [10, 3, 10], 'offset': [0, 5.2, 0], 'image': f'{prefix}-cap.png'},
        {'name': 'brim', 'attach': 'Head', 'size': [8, 1, 3], 'offset': [0, 3.8, -5.2], 'image': f'{prefix}-brim.png'},
    ]


# Detailed shaded police uniform (shirt collar, tie, shaded jacket lapels, chest pockets, gold buttons, belt & buckle, boots)
def paint_police_uniform(im, hand_color, main_col=NAVY, trim_col=GOLD, badge_col=GOLD, tie_col=NAVY_DARK):
    clear(im, TORSO2, ARM_R2, ARM_L2, LEG_R2, LEG_L2)
    main_hi = shade(main_col, 1.14)
    main_lo = shade(main_col, 0.80)

    def torso_fn(r, x):
        # Front torso pixels are x=4..11 (local fx = x - 4 in 0..7)
        if 4 <= x <= 11:
            fx = x - 4
            if r == 0:
                return WHITE if 2 <= fx <= 5 else main_hi  # crisp white shirt collar + shoulder epaulette
            if r == 1 and 3 <= fx <= 4:
                return WHITE
            if r == 9:
                return BELT_BLACK
            if r == 10:
                return main_lo
            # Subtle jacket seam down center + pocket shadow
            if fx in (0, 7):
                return grain(main_lo, x, r, 0.04)
            if r in (5, 6) and fx in (1, 2, 5, 6):
                return grain(shade(main_col, 0.88), x, r, 0.04)  # chest pockets
            return grain(main_col, x, r, 0.06)
        if r == 9:
            return BELT_BLACK
        if r == 0:
            return main_hi
        return grain(shade(main_col, 0.90), x, r, 0.06)

    limb(im, TORSO, torso_fn, top=main_hi, bottom=BELT_BLACK)
    # Crisp tie + white collar V + gold tie clip + shiny gold badge + silver/gold belt buckle
    fill(im, (23, 21, 2, 6), lambda x, y: tie_col if y != 23 else trim_col)
    im.putpixel((22, 20), WHITE + (255,))
    im.putpixel((25, 20), WHITE + (255,))
    # Gold badge on left chest with highlight pixel
    im.putpixel((25, 22), GOLD + (255,))
    im.putpixel((26, 22), badge_col + (255,))
    im.putpixel((25, 23), badge_col + (255,))
    im.putpixel((26, 23), GOLD_SHADE + (255,))
    # Gold belt buckle + side pouch
    im.putpixel((23, 29), GOLD + (255,))
    im.putpixel((24, 29), GOLD_SHADE + (255,))
    im.putpixel((20, 29), (42, 44, 54, 255))

    def arm_fn(r, x):
        if r >= 9:
            return grain(hand_color, x, r, 0.04)
        if r == 8:
            return trim_col if (x % 4) in (1, 2) else shade(trim_col, 0.8)  # gold cuff stripe
        if r == 0:
            return main_hi  # shoulder pad highlight
        if r in (2, 3) and (x % 4) in (1, 2):
            return shade(trim_col, 0.95) if r == 2 else main_lo  # shoulder chevron patch!
        return grain(main_col, x, r, 0.06)

    limb(im, ARM_R, arm_fn, top=main_hi, bottom=hand_color)
    limb(im, ARM_L, arm_fn, top=main_hi, bottom=hand_color)

    def leg_fn(r, x):
        if r >= 9:
            return grain(BOOT_DARK if r != 9 else (44, 46, 58), x, r, 0.05)
        edge = 0.86 if (x % 4) in (0, 3) else 1.0
        return grain(shade(NAVY_DARK, edge), x, r, 0.06)

    limb(im, LEG_R, leg_fn, top=NAVY_DARK, bottom=BOOT_DARK)
    limb(im, LEG_L, leg_fn, top=NAVY_DARK, bottom=BOOT_DARK)


def make_mikey_guard():
    im = load('mikey.png')
    paint_police_uniform(im, SKIN_MIKEY, NAVY, GOLD, GOLD, NAVY_DARK)
    save(im, 'mikey_guard.png')
    cfg = read_json('mikey.json')
    cfg['hero'] = {'name': 'Mikey (Guard Disguise)'}
    # Keep Mikey's authentic cute smile!
    cfg['boxes'] = make_police_cap_textures('mikey_guard', NAVY, NAVY_DARK, GOLD)
    put_json('mikey_guard.json', cfg)


def make_sister_police():
    im = load('jj_sister_dark.png')
    paint_police_uniform(im, SKIN_SIS, NAVY_DARK, RED_HEART, PINK_ACCENT, RED_HEART)

    def sis_leg(r, x):
        if r <= 3:
            return grain(NAVY_DARK if r < 3 else RED_HEART, x, r, 0.05)  # pleated uniform skirt with red hem!
        if r <= 6:
            return grain(SKIN_SIS, x, r, 0.03)
        if r in (7, 9):
            return grain(PINK_ACCENT, x, r, 0.04)
        if r == 11:
            return grain(BOOT_DARK, x, r, 0.04)
        return grain(WHITE, x, r, 0.03)

    limb(im, LEG_R, sis_leg, top=NAVY_DARK, bottom=BOOT_DARK)
    limb(im, LEG_L, sis_leg, top=NAVY_DARK, bottom=BOOT_DARK)
    save(im, 'jj_sister_police.png')
    cfg = read_json('jj_sister_dark.json')
    cfg['hero'] = {'name': 'Officer Dark JJ Sister'}
    kept = [b for b in cfg.get('boxes', []) if b['name'] in ('hair', 'clip', 'lock_r', 'lock_l', 'chest')]
    cap_boxes = make_police_cap_textures('jj_sister_police', NAVY_DARK, RED_HEART, PINK_ACCENT)
    cfg['boxes'] = kept + cap_boxes
    put_json('jj_sister_police.json', cfg)


def make_guards():
    im = load('villager.png')
    paint_police_uniform(im, (194, 148, 118), NAVY, GOLD, GOLD, NAVY_DARK)
    save(im, 'guard.png')
    cfg = read_json('villager.json')
    cfg['hero'] = {'name': 'Prison Guard'}
    cfg['boxes'] = make_police_cap_textures('guard', NAVY, NAVY_DARK, GOLD)
    put_json('guard.json', cfg)

    im2 = load('villager.png')
    paint_police_uniform(im2, (194, 148, 118), NAVY_LIGHT, WHITE, GOLD, RED_HEART)
    save(im2, 'guard_sleepy.png')
    cfg2 = read_json('villager.json')
    cfg2['hero'] = {'name': 'Sleepy Guard'}
    cfg2['boxes'] = make_police_cap_textures('guard_sleepy', NAVY_LIGHT, WHITE, RED_HEART)
    put_json('guard_sleepy.json', cfg2)


make_jj_prisoner()
make_mikey_prisoner()
make_mikey_guard()
make_sister_police()
make_guards()
print('Generated high-detail shaded ep6-prison skins:', sorted(os.listdir(SKINS)))
