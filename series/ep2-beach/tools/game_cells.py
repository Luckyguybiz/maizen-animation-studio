"""Models of the game as props of fine cells (the owner, 25.11: «курицу из майнкрафта настоящую», «моделька реальная»,
«лопату Майки дать»): nothing from the internet, everything from the installed game.

- a creature: its model as Mine-imator keeps it for the installed game (`game-models/*.mimodel`: the game's own boxes,
  pivots and texture islands) and the game's texture (`textures/entity`); every texel of a box's surface becomes one cell
  in the block whose colour is nearest, the parts turned for a frame of a motion;
- an item (a shovel, a bucket): the game's 16x16 picture of it made one cell thick, as the game draws an item in a hand;
- a thing the game does not have (a crab, a duck float): boxes of plain colours written here, the same way.

A cell is one texel; a shot scales the prop (`scale` 1/16 is the game's own size: a block is 16 texels). The front of a
creature is -x (as `swim()` and the walking helpers of ep2lib turn a thing along its way), y is up, the feet at y = 0.
"""
import json
import math
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
TEX = os.path.join(EP, 'textures')

# the blocks a cell may be: plain colours of the game (concrete, wool, terracotta) and a few textured ones
_NAMES = [f'{c}_{k}' for c in ('white', 'light_gray', 'gray', 'black', 'brown', 'red', 'orange', 'yellow', 'lime', 'green',
                               'cyan', 'light_blue', 'blue', 'purple', 'magenta', 'pink') for k in ('concrete', 'wool')]
_NAMES += ['terracotta'] + [f'{c}_terracotta' for c in ('white', 'light_gray', 'gray', 'black', 'brown', 'red', 'orange',
                                                        'yellow', 'lime', 'green', 'cyan', 'light_blue', 'blue', 'purple', 'magenta', 'pink')]
_PAL = None


def palette():
    global _PAL
    if _PAL is None:
        _PAL = {}
        for n in _NAMES:
            f = os.path.join(TEX, 'block', f'{n}.png')
            if os.path.exists(f):
                im = Image.open(f).convert('RGB').resize((1, 1), Image.BOX)
                _PAL[n] = im.getpixel((0, 0))
    return _PAL


def nearest(rgb):
    r, g, b = rgb[:3]
    # a weighted distance (the eye is most sensitive to green)
    return min(palette().items(), key=lambda kv: 2 * (kv[1][0] - r) ** 2 + 4 * (kv[1][1] - g) ** 2 + 3 * (kv[1][2] - b) ** 2)[0]


def _rot(v, deg):
    """turn a point by degrees about x, then y, then z (right hand, y up)"""
    x, y, z = v
    ax, ay, az = (math.radians(a) for a in deg)
    y, z = y * math.cos(ax) - z * math.sin(ax), y * math.sin(ax) + z * math.cos(ax)
    x, z = x * math.cos(ay) + z * math.sin(ay), -x * math.sin(ay) + z * math.cos(ay)
    x, y = x * math.cos(az) - y * math.sin(az), x * math.sin(az) + y * math.cos(az)
    return (x, y, z)


def _box_texels(img, frm, to, uv):
    """the surface texels of a box of a model: (centre in the box's frame, colour); the box's texture islands laid out as
    the game lays them (uv is the corner of the front's island, as Mine-imator writes it)"""
    w, h, d = (max(1, round(to[i] - frm[i])) for i in range(3))
    U, V = uv
    W, H = img.size

    def px(u, v):
        if 0 <= u < W and 0 <= v < H:
            p = img.getpixel((int(u), int(v)))
            return p if p[3] > 127 else None
        return None
    out = []
    for i in range(w):
        for j in range(h):
            for k in range(d):
                faces = []
                if k == d - 1: faces.append((U + i, V + (h - 1 - j)))                      # front (+z)
                if j == h - 1: faces.append((U + i, V - d + k))                             # top
                if i == 0: faces.append((U - d + k, V + (h - 1 - j)))                       # -x side
                if i == w - 1: faces.append((U + w + (d - 1 - k), V + (h - 1 - j)))         # +x side
                if k == 0: faces.append((U + w + d + (w - 1 - i), V + (h - 1 - j)))         # back
                if j == 0: faces.append((U + w + i, V - d + k))                             # bottom
                col = next((c for c in (px(*f) for f in faces) if c), None)
                if col:
                    out.append(((frm[0] + i + 0.5, frm[1] + j + 0.5, frm[2] + k + 0.5), col))
    return out


def mimodel_cells(model, pose=None, skip=('cold',), texture=None):
    """the cells of a creature of the game in a pose ({part: (rx, ry, rz) degrees} on top of the model's own turns)"""
    m = json.load(open(os.path.join(EP, 'game-models', f'{model}.mimodel'), encoding='utf-8'))
    img = Image.open(os.path.join(TEX, (texture or m['texture']) + '.png')).convert('RGBA')
    pose = pose or {}
    cells = {}

    def walk(part, parent):
        # parent: a function from the part's frame to the model's
        pos = part.get('position', [0, 0, 0])
        rot = [a + b for a, b in zip(part.get('rotation', [0, 0, 0]), pose.get(part['name'], (0, 0, 0)))]

        def frame(p):
            return parent(tuple(a + b for a, b in zip(_rot(p, rot), pos)))
        for s in part.get('shapes', []):
            if s.get('invert') or s.get('description') in skip or s.get('type', 'block') != 'block':
                continue
            spos, srot = s.get('position', [0, 0, 0]), s.get('rotation', [0, 0, 0])
            for c, col in _box_texels(img, s['from'], s['to'], s['uv']):
                p = frame(tuple(a + b for a, b in zip(_rot(c, srot), spos)))
                key = tuple(math.floor(v) for v in p)
                cells.setdefault(key, nearest(col))
        for ch in part.get('parts', []):
            walk(ch, frame)
    for p in m['parts']:
        walk(p, lambda q: q)
    return _settle(cells)


def boxes_cells(boxes, pose=None):
    """cells of plain boxes: [(from, to, block, part)], a part turned by pose {part: ((pivot), (rx, ry, rz))}"""
    cells = {}
    pose = pose or {}
    for frm, to, block, *part in boxes:
        piv, rot = pose.get(part[0], ((0, 0, 0), (0, 0, 0))) if part else ((0, 0, 0), (0, 0, 0))
        for x in range(round(frm[0]), round(to[0])):
            for y in range(round(frm[1]), round(to[1])):
                for z in range(round(frm[2]), round(to[2])):
                    c = (x + 0.5 - piv[0], y + 0.5 - piv[1], z + 0.5 - piv[2])
                    p = _rot(c, rot)
                    cells.setdefault(tuple(math.floor(a + b) for a, b in zip(p, piv)), block)
    return _settle(cells)


def item_cells(name, thick=1):
    """the game's picture of an item (textures/item/<name>.png) one cell thick, standing up: its picture's x along x, its
    picture's up along y (a shovel's blade at the top, its grip at the foot)"""
    img = Image.open(os.path.join(TEX, 'item', f'{name}.png')).convert('RGBA')
    W, H = img.size
    cells = {}
    for u in range(W):
        for v in range(H):
            p = img.getpixel((u, v))
            if p[3] > 127:
                for z in range(thick):
                    cells[(u, H - 1 - v, z)] = nearest(p)
    return _settle(cells, front=False)


def _settle(cells, front=True):
    """feet on y = 0, centred on x and z; a creature's front (+z of the model) turned to -x"""
    if not cells:
        return []
    out = []
    for (x, y, z), b in cells.items():
        if front:
            x, z = -z, x
        out.append([x, y, z, b])
    x0 = (min(c[0] for c in out) + max(c[0] for c in out)) // 2
    z0 = (min(c[2] for c in out) + max(c[2] for c in out)) // 2
    y0 = min(c[1] for c in out)
    return [[c[0] - x0, c[1] - y0, c[2] - z0, c[3]] for c in out]


# ------------------------------------------------------------------ the creatures and things of the second video
def chicken_frames():
    """the chicken of the game: standing, two steps of its walk (the game's own loop: legs +40/-20, wings, body sway),
    pecking, flapping (its wings out, as it does falling)"""
    return {
        'chicken': mimodel_cells('chicken'),
        'chicken_step1': mimodel_cells('chicken', {'left_leg': (40, 0, 0), 'right_leg': (-20, 0, 0), 'body': (0, 5, 0)}),
        'chicken_step2': mimodel_cells('chicken', {'left_leg': (-20, 0, 0), 'right_leg': (40, 0, 0), 'body': (0, -5, 0)}),
        'chicken_peck': mimodel_cells('chicken', {'body': (25, 0, 0)}),
        'chicken_flap1': mimodel_cells('chicken', {'left_wing': (0, 0, 75), 'right_wing': (0, 0, -75)}),
        'chicken_flap2': mimodel_cells('chicken', {'left_wing': (0, 0, 30), 'right_wing': (0, 0, -30)}),
    }


def crab_boxes():
    """a beach crab (the game has none; built in the game's way, boxes of texels): a wide flat shell of red with an
    orange rim and a pale belly, two eyes on stalks, two big claws in front on arms, three legs on each side"""
    R, O, P, K, W = 'red_concrete', 'orange_concrete', 'pink_terracotta', 'black_concrete', 'white_concrete'
    b = [((-5, 2, -4), (5, 5, 4), R, ''), ((-5, 1, -4), (5, 2, 4), P, ''), ((-6, 2, -3), (6, 4, 3), O, ''),
         ((-3, 5, -2), (3, 6, 2), R, '')]
    # eyes on stalks, at the front (+z)
    for x in (-2, 1):
        b += [((x, 5, 3), (x + 1, 7, 4), O, ''), ((x, 7, 3), (x + 1, 8, 4), W, ''), ((x, 7, 4), (x + 1, 8, 5), K, '')]
    # claws: an arm and a pincer of two jaws (the upper one opens), on each side at the front
    for side, x0 in (('l', 5), ('r', -8)):
        b += [((x0, 2, 3), (x0 + 3, 4, 5), O, f'arm_{side}'),
              ((x0 - (0 if side == 'l' else 1), 1, 5), (x0 + 4 - (0 if side == 'l' else 1), 3, 9), R, f'jaw_{side}'),
              ((x0 - (0 if side == 'l' else 1), 3, 5), (x0 + 4 - (0 if side == 'l' else 1), 5, 9), R, f'top_{side}')]
    # legs: three on each side, out and down to the sand
    for k, z in enumerate((-3, -1, 1)):
        b += [((5, 1, z), (8, 2, z + 1), O, f'leg_l{k}'), ((7, 0, z), (8, 1, z + 1), O, f'leg_l{k}'),
              ((-8, 1, z), (-5, 2, z + 1), O, f'leg_r{k}'), ((-8, 0, z), (-7, 1, z + 1), O, f'leg_r{k}')]
    return b


def dolphin_frames():
    """the game's dolphin (Mine-imator's model of the installed game, its own texture): swimming, its tail and its flukes
    beating up and down in three frames"""
    return {
        'dolphin': mimodel_cells('dolphin'),
        'dolphin_up': mimodel_cells('dolphin', {'tail': (-22, 0, 0), 'back_fin': (-14, 0, 0), 'head': (4, 0, 0)}),
        'dolphin_down': mimodel_cells('dolphin', {'tail': (22, 0, 0), 'back_fin': (14, 0, 0), 'head': (-4, 0, 0)}),
    }


def crab_frames():
    """the crab: standing, its claws open and shut (it snaps), two steps of its sideways walk (the legs lift in turn)"""
    bx = crab_boxes()
    jaw = lambda side, a: {f'top_{side}': ((0, 3, 5), (-a, 0, 0))}
    up = lambda ks: {f'leg_{k}': ((0, 1, 0), (0, 0, 0)) for k in ks}

    def lifted(names):
        # a lifted leg: its boxes one cell higher
        out = []
        for frm, to, blk, part in bx:
            if part in names:
                frm, to = (frm[0], frm[1] + 1, frm[2]), (to[0], to[1] + 1, to[2])
            out.append((frm, to, blk, part))
        return out
    return {
        'crab': boxes_cells(bx),
        'crab_snap': boxes_cells(bx, {**jaw('l', 35), **jaw('r', 35)}),
        'crab_step1': boxes_cells(lifted({'leg_l0', 'leg_l2', 'leg_r1'})),
        'crab_step2': boxes_cells(lifted({'leg_r0', 'leg_r2', 'leg_l1'})),
    }


def duck_float():
    """a yellow rubber-duck swim ring (the owner, 25.11: «круг сделать как уточку или фламинго, чтобы был смешной»): a
    thick yellow ring with an orange-beaked duck head on a neck at its front and a little tail behind; the hole in the
    middle is wide enough for a body. Front -x."""
    Y, O, K, W = 'yellow_concrete', 'orange_concrete', 'black_concrete', 'white_concrete'
    cells = {}
    for x in range(-9, 10):
        for z in range(-9, 10):
            r = math.hypot(x, z)
            if 4.6 <= r <= 8.8:
                for y in range(0, 4 if r < 7.8 else 3):
                    cells[(x, y, z)] = Y
                if r < 5.4 or r > 8.2:
                    cells[(x, 3 if r < 7.8 else 2, z)] = Y
    # the head on its neck, over the ring's front (-x)
    for y in range(3, 9):
        for x in (-9, -8, -7):
            for z in (-1, 0, 1):
                cells[(x, y, z)] = Y
    for x in range(-10, -5):
        for y in range(9, 13):
            for z in range(-2, 3):
                cells[(x, y, z)] = Y
    for x in range(-13, -10):
        for z in range(-1, 2):
            cells[(x, 10, z)] = O
            cells[(x, 9, z)] = O
    for z in (-2, 2):
        cells[(-10, 11, z)] = K
        cells[(-10, 12, z)] = W
    # the tail behind
    for y in (3, 4, 5):
        cells[(9, y, 0)] = Y
    cells[(10, 5, 0)] = Y
    return [[x, y, z, b] for (x, y, z), b in cells.items()]


def volleyball(R=7.5):
    """a volleyball (the owner, 24-25.11: «прям как волейбольный мяч»): a sphere of fine cells in the three-panel pattern
    of a beach volleyball: bands of yellow, blue and white curving round it, thin dark seams between the panels"""
    cells = []
    n = int(R) + 1
    for x in range(-n, n + 1):
        for y in range(-n, n + 1):
            for z in range(-n, n + 1):
                d = math.sqrt(x * x + y * y + z * z)
                if R - 1.7 < d <= R:
                    # three groups of curved bands, each around one axis, the band chosen by the axis nearest the point
                    ax = max(range(3), key=lambda i: abs((x, y, z)[i]))
                    u = (y, z, x)[ax] if ax != 1 else x
                    v = (z, x, y)[ax] if ax != 1 else z
                    band = int(math.floor((math.atan2(v, u) / math.pi + 1) * 1.5)) % 3
                    seam = abs((math.atan2(v, u) / math.pi + 1) * 1.5 % 1 - 0) < 0.06
                    blk = 'gray_concrete' if seam else ('yellow_concrete', 'blue_concrete', 'white_concrete')[(band + ax) % 3]
                    cells.append([x, y + n, z, blk])
    return cells


def volley_net(width=80, height=8, foot=12, period=2):
    """a beach volleyball net (the owner, 25.11, #67: «сетку прям модельку сделать качественной»): two posts of stripped
    wood with white caps, a white band along the top and one along the foot, between them a mesh of thin black cords with
    square holes. Cells of an eighth of a block (a shot's scale 0.125): `width` x `height` cells of net, its foot `foot`
    cells over the sand."""
    c = []
    for x in (-2, width + 1):
        for y in range(0, foot + height + 2):
            c.append([x, y, 0, 'stripped_oak_log'])
            c.append([x + (1 if x > 0 else -1), y, 0, 'stripped_oak_log'])
        c.append([x, foot + height + 2, 0, 'white_concrete'])
    for x in range(-1, width + 1):
        for y in (foot + height, foot + height + 1):
            c.append([x, y, 0, 'white_concrete'])
        c.append([x, foot - 1, 0, 'white_concrete'])
        for y in range(foot, foot + height):
            if x % period == 0 or (y - foot) % period == 0:
                c.append([x, y, 0, 'black_concrete'])
    return c


if __name__ == '__main__':
    for k, v in {**chicken_frames(), **crab_frames()}.items():
        print(k, len(v))
    print('duck', len(duck_float()), 'ball', len(volleyball()), 'net', len(volley_net()), 'shovel', len(item_cells('iron_shovel')))
