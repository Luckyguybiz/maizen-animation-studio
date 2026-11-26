# The props of the second video: things the shots move, as cells [x, y, z, block] (a cell is a block at scale 1).
# Read by make-beach.py into the scene's `props`; a shot places one by {kind, at, yaw, to, tm, dur, arc, spin, scale}.


def tower(x, z, h, block='sandstone', top='smooth_sandstone'):
    out = [[x, y, z, block] for y in range(h)]
    out.append([x, h, z, top])
    return out


def flag(x, y, z, colour):
    return [[x, y, z, 'oak_fence'], [x, y + 1, z, 'oak_fence'], [x + 1, y + 1, z, f'{colour}_wool']]


def castle(n, h, towers, th, flag_colour, keep=None, with_flag=True):
    """a square sand castle n x n: a wall h high with crenels, a tower th high at each corner, a keep in the middle and
    a flag on the highest point; the gate in the middle of the north wall (towards the sea)"""
    c = []
    for x in range(n):
        for z in range(n):
            if not (x in (0, n - 1) or z in (0, n - 1)):
                continue
            for y in range(h):
                c.append([x, y, z, 'sandstone'])
            if (x + z) % 2 == 0:
                c.append([x, h, z, 'smooth_sandstone'])
    c = [cell for cell in c if not (cell[2] == 0 and cell[0] == n // 2 and cell[1] < min(2, h))]
    if towers:
        for x, z in ((0, 0), (n - 1, 0), (0, n - 1), (n - 1, n - 1)):
            c = [cell for cell in c if not (cell[0] == x and cell[2] == z)]
            c += tower(x, z, th)
    if keep:
        k0, kh = keep
        m = n // 2
        for x in range(m - k0, m + k0 + 1):
            for z in range(m - k0, m + k0 + 1):
                for y in range(kh):
                    c.append([x, y, z, 'smooth_sandstone' if y == kh - 1 else 'sandstone'])
        if with_flag:
            c += flag(m, kh, m, flag_colour)
    elif with_flag and towers:
        c += flag(n - 1, th + 1, 0, flag_colour)
    return c


def shark_fin(swim=True):
    """the fin the boss swims under (the owner, 24.11: a real shark's fin that swims): a dorsal fin in fine cells (a
    shot scales it down), its front edge swept back in a curve, its back edge hollow, two cells thick, dark grey with a
    lighter front edge; behind it the tip of the tail fin, and white foam round both at the waterline with a V of wake
    trailing behind. The front is -x."""
    import math as _m
    c, H = [], 10
    for y in range(H):
        lead = round(8 * (y / (H - 1)) ** 1.4)
        trail = 10 - round(2.2 * _m.sin(_m.pi * y / (H - 1)))
        if y == H - 1:
            trail = lead + 1
        for x in range(lead, trail + 1):
            for z in (0, 1):
                edge = x == lead or (y >= H - 2)
                c.append([x, y, z, 'light_gray_concrete' if edge else 'gray_concrete'])
    # the tail fin's upper lobe, further back, leaning back
    for y in range(6):
        for x in range(round(20 + y * 0.8), round(22 + y * 0.9)):
            c.append([x, y, 0, 'gray_concrete' if y < 5 else 'light_gray_concrete'])
            c.append([x, y, 1, 'gray_concrete'])
    if not swim:
        return [cell for cell in c if cell[0] < 12]
    # a thin line of foam where the fin cuts the water (the first look was a white raft under it), a few flecks behind
    for x in range(-2, 12):
        if x % 2 == 0:
            c.append([x, 0, -1, 'white_concrete']); c.append([x, 0, 2, 'white_concrete'])
    c.append([-2, 0, 0, 'white_concrete']); c.append([-2, 0, 1, 'white_concrete'])
    for k, x in enumerate(range(13, 31, 3)):
        w = 2 + k
        c.append([x, 0, -w, 'white_concrete']); c.append([x, 0, w + 1, 'white_concrete'])
    return c


def sea_buoy():
    """a buoy of the swimming line in fine cells: a round float in red and white bands, a cone, a pole and a yellow lamp
    on top (the owner, 24.11: draw the buoys properly, as models)"""
    c = []
    def disc(y, r, block):
        for x in range(-3, 4):
            for z in range(-3, 4):
                if x * x + z * z <= r * r + 0.5:
                    c.append([x, y, z, block])
    for y, b in ((0, 'red_concrete'), (1, 'red_concrete'), (2, 'white_concrete'), (3, 'red_concrete')):
        disc(y, 3, b)
    disc(4, 2, 'white_concrete')
    disc(5, 1, 'red_concrete')
    for y in (6, 7, 8):
        c.append([0, y, 0, 'light_gray_concrete'])
    c.append([0, 9, 0, 'yellow_concrete'])
    return c


def life_ring():
    """the lifeguard's ring as a model (the owner, 24.11: a proper life ring that flies well): a round ring of fine cells,
    two cells thick, in four red and four white sectors, a white rope looped along its outside"""
    import math as _m
    c = []
    for x in range(-6, 7):
        for z in range(-6, 7):
            r = _m.hypot(x, z)
            if 2.6 <= r <= 5.3:
                sector = int(((_m.atan2(z, x) + _m.pi) / (2 * _m.pi)) * 8) % 8
                for y in (0, 1):
                    c.append([x, y, z, 'red_concrete' if sector % 2 == 0 else 'white_concrete'])
            elif 5.3 < r <= 6.0 and (x + z) % 3 == 0:
                c.append([x, 1, z, 'white_wool'])
    return c


def volleyball():
    """a volleyball as a model (the owner, 24.11: a real volleyball): a round ball of fine cells with curved panels in
    yellow, blue and white"""
    import math as _m
    c, R = [], 4.4
    for x in range(-5, 6):
        for y in range(-5, 6):
            for z in range(-5, 6):
                d = _m.sqrt(x * x + y * y + z * z)
                if d <= R and d > R - 1.6:
                    a = (_m.atan2(z, x) + 0.35 * y) % (2 * _m.pi)
                    k = int(a / (2 * _m.pi) * 6) % 3
                    c.append([x, y + 5, z, ('yellow_concrete', 'blue_concrete', 'white_concrete')[k]])
    return c


PROPS = {
    'vball': {'cells': volleyball()},
    'lifering': {'cells': life_ring()},
    # the fin on the boss's helmet: a shark's dorsal fin with its tail and the foam of its swim
    'fin': {'cells': shark_fin()},
    'fin_helmet': {'cells': shark_fin(swim=False)},
    'seabuoy': {'cells': sea_buoy()},
    'buoy': {'cells': [[x, 0, z, 'red_wool' if (x + z) % 2 == 0 else 'white_wool'] for x in range(3) for z in range(3) if (x, z) != (1, 1)]},
    'ball': {'cells': [[x, y, z, ['red_wool', 'white_wool', 'light_blue_wool', 'yellow_wool'][(x + 2 * z + y) % 4]] for x in range(2) for y in range(2) for z in range(2)]},
    'crab': {'cells': [[0, 0, 0, 'red_concrete'], [1, 0, 0, 'red_concrete'], [-1, 0, -1, 'orange_concrete'], [2, 0, -1, 'orange_concrete'],
                       [0, 1, 0, 'black_concrete'], [1, 1, 0, 'black_concrete']]},
    'gull': {'cells': [[0, 0, 0, 'white_wool'], [0, 0, 1, 'white_wool'], [0, 1, -1, 'white_wool'], [0, 1, -2, 'yellow_concrete'],
                       [-1, 0, 0, 'light_gray_wool'], [1, 0, 0, 'light_gray_wool'], [-2, 0, 0, 'gray_wool'], [2, 0, 0, 'gray_wool']]},
    'dolphin': {'cells': [[0, 0, z, 'light_gray_concrete'] for z in range(5)] + [[0, 1, 1, 'light_gray_concrete'], [0, 1, 2, 'light_gray_concrete'],
                          [0, 2, 2, 'gray_concrete'], [0, 0, -1, 'gray_concrete'], [-1, 0, 5, 'gray_concrete'], [1, 0, 5, 'gray_concrete'],
                          [0, -1, 1, 'white_concrete'], [0, -1, 2, 'white_concrete']]},
    'slice': {'cells': [[0, 0, 0, 'melon']], 'hand': 0},
    'shovel_gold': {'cells': [[0, 0, 0, 'oak_fence'], [0, 1, 0, 'oak_fence'], [0, 2, 0, 'gold_block']], 'hand': 0},
    'shovel': {'cells': [[0, 0, 0, 'oak_fence'], [0, 1, 0, 'oak_fence'], [0, 2, 0, 'iron_block']], 'hand': 0},
    'bucket': {'cells': [[0, 0, 0, 'light_blue_concrete']], 'carry': 30},
    'barrel': {'cells': [[0, 0, 0, 'barrel'], [0, 1, 0, 'light_blue_stained_glass']]},
    # out of the fist forward, as the game holds a thing (the sheet check of x11, 26.11: with 'hand': 0 it lay along his
    # arm, through his body and his head, the fist empty under it; the old shovels of cells, #133, #134)
    'megaphone': {'cells': [[0, 0, 0, 'yellow_concrete'], [0, 1, 0, 'yellow_concrete']], 'hand': 90},
    'sign': {'cells': [[0, 0, 0, 'oak_fence'], [2, 0, 0, 'oak_fence'], [0, 1, 0, 'oak_fence'], [2, 1, 0, 'oak_fence']]
             + [[x, y, 0, 'yellow_wool' if (x + y) % 2 else 'white_wool'] for x in range(-1, 4) for y in range(2, 5)]},
    'prize': {'cells': [[0, 0, 0, 'barrel'], [1, 0, 0, 'barrel'], [0, 1, 0, 'emerald_block'], [1, 1, 0, 'emerald_block'], [0, 2, 0, 'emerald_block']]},
    'wave': {'cells': [[x, y, z, 'light_blue_stained_glass' if y else 'packed_ice'] for x in range(6) for z in range(3) for y in range(3 - z)]},
    'mound': {'cells': [[x, 0, z, 'sand'] for x in range(3) for z in range(5)]},
    'sandbody': {'cells': [[x, 0, z, 'sand'] for x in range(-1, 4) for z in range(5)]
                 + [[x, 1, z, 'smooth_sandstone'] for x in range(0, 3) for z in (1, 3)] + [[x, 1, 2, 'sand'] for x in range(0, 3)]
                 + [[-2, 0, z, 'sand'] for z in range(1, 4)] + [[4, 0, z, 'sand'] for z in range(1, 4)]},
    'pile': {'cells': [[0, 0, 0, 'sand'], [1, 0, 0, 'sand'], [0, 0, 1, 'sand'], [1, 1, 0, 'sand'], [-1, 0, 1, 'sand']] + flag(1, 2, 0, 'lime')},
    'castle_jj1': {'cells': castle(4, 1, False, 0, 'red', with_flag=False)},
    'castle_jj2': {'cells': castle(4, 2, True, 3, 'red')},
    'castle_jj3': {'cells': castle(5, 2, True, 4, 'red', keep=(0, 3))},
    'puddle': {'cells': [[x, 0, z, 'packed_ice'] for x in range(5) for z in range(5) if (x - 2) ** 2 + (z - 2) ** 2 <= 5] + [[0, 0, 0, 'sandstone'], [4, 0, 3, 'sandstone']]},
    'castle_bad': {'cells': castle(5, 2, True, 4, 'purple', keep=(0, 3))},
    'castle_great1': {'cells': castle(11, 4, False, 0, 'red', with_flag=False)},
    'castle_great2': {'cells': castle(11, 4, True, 8, 'red', with_flag=False)},
    'castle_great3': {'cells': castle(11, 4, True, 8, 'red', keep=(1, 11))},
    'heap': {'cells': [[x, y, z, 'sand'] for x in range(5) for z in range(5) for y in range(3) if abs(x - 2) + abs(z - 2) + y <= 4]},
    # the pit Mikey digs and the sand it throws up, in stages (the owner, 25.11: «песок должен потихоньку заполнять»)
    'sandpile1': {'cells': [[x, 0, z, 'sand'] for x in range(3) for z in range(3) if (x - 1) ** 2 + (z - 1) ** 2 <= 1]},
    'sandpile2': {'cells': [[x, y, z, 'sand'] for x in range(5) for z in range(5) for y in range(2) if abs(x - 2) + abs(z - 2) + 2 * y <= 3]},
    'sandpile3': {'cells': [[x, y, z, 'sand'] for x in range(7) for z in range(7) for y in range(3) if abs(x - 3) + abs(z - 3) + 2 * y <= 5]},
    # the sign of the contest (the owner, 25.11: «странная раскадровка, непонятно зачем тут все эти предметы»): a board on
    # two posts with a picture of a sand castle with a red flag on a sky of light blue, a white frame
    'contest_sign': {'cells': [[x, y, 0, 'oak_fence'] for x in (0, 6) for y in (0, 1)]
                     + [[x, y, 0, 'white_concrete' if x in (-1, 7) or y in (2, 8) else
                         ('sandstone' if (y <= 4 and 1 <= x <= 5) or (y in (5, 6) and x in (1, 3, 5)) else
                          'red_wool' if (x == 4 and y == 7) else 'oak_fence' if (x == 3 and y == 7) else 'light_blue_concrete')]
                        for x in range(-1, 8) for y in range(2, 9)]},
    # the hill of sand Mikey trips over (the owner, 25.11: «вспоткнулся об гору песка»)
    'sandhill': {'cells': [[x, y, z, 'sand'] for x in range(9) for z in range(7) for y in range(4) if abs(x - 4) * 0.8 + abs(z - 3) + 1.6 * y <= 5.5]},
    'tower_fall': {'cells': [[x, y, z, 'sandstone'] for x in range(2) for z in range(2) for y in range(7)] + flag(0, 7, 0, 'red')},
}

# models of the game and of the beach in fine cells (game_cells.py, 25.11): the chicken of the game from its own model
# and texture in frames of its motion, the crab in frames, the duck float, the volleyball and its net, the shovel of the
# game held in a hand. A cell is a texel: a shot scales them (1/16 = the game's own size).
import sys as _sys
_sys.path.insert(0, HERE)
import game_cells as _gc
for _k, _v in {**_gc.chicken_frames(), **_gc.crab_frames()}.items():
    PROPS[_k] = {'cells': _v}
PROPS['duckring'] = {'cells': _gc.duck_float(), 'hand': 0}
PROPS['vball'] = {'cells': _gc.volleyball(), 'hand': 0}
PROPS['vnet'] = {'cells': _gc.volley_net()}
# 'hand' turns the item about the forearm: 90 = out of the fist forward, the blade to what is dug (0 put it along the arm
# over the shoulder, behind the back: the owner's notes #133, #134)
# items of the game (the engine holds them as the game does: its own display transforms, its size; 25.11.2026, the
# owner: «лопату и все предметы должны держать как в майнкрафте»). Before: cells of the item's picture with 'hand': 90
PROPS['spade'] = {'item': 'iron_shovel'}
PROPS['spade_gold'] = {'item': 'golden_shovel'}
PROPS['spade_wood'] = {'item': 'wooden_shovel'}
# the melon slice (the manager, #176: it sat inside the hand; it was a melon block) and the old shovels of cells
PROPS['slice'] = {'item': 'melon_slice'}
PROPS['shovel'] = {'item': 'iron_shovel'}
PROPS['shovel_gold'] = {'item': 'golden_shovel'}
# the host's stopwatch: the game's clock in his hand (the owner, 26.11, #275)
PROPS['clock'] = {'item': 'clock'}
# the bucket of the game, empty and full of water (the engineer, 26.11, #259, #265: it was a light blue cube with no
# handle, «в руке непонятно что»)
PROPS['bucket'] = {'item': 'bucket'}
PROPS['water_bucket'] = {'item': 'water_bucket'}
# the cake of the game held in one hand as the game holds it, eaten from the hand (x01, x07: the engine's own block
# cake is carried on both forearms, held in one hand it lay along the arm; the block cake stays on the counter)
PROPS['cake_item'] = {'item': 'cake'}
# the game's dolphin, beating its tail (the owner, 26.11, #269: the dolphin of concrete blocks was ugly and still)
for _k, _v in _gc.dolphin_frames().items():
    PROPS[_k] = {'cells': _v}
