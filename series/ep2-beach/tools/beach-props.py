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


PROPS = {
    # the cardboard fin on the boss's helmet: a grey triangle, its straight edge at the back
    'fin': {'cells': [[x, y, 0, 'light_gray_concrete'] for y in range(4) for x in range(y, 4)]},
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
    'megaphone': {'cells': [[0, 0, 0, 'yellow_concrete'], [0, 1, 0, 'yellow_concrete']], 'hand': 0},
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
    'tower_fall': {'cells': [[x, y, z, 'sandstone'] for x in range(2) for z in range(2) for y in range(7)] + flag(0, 7, 0, 'red')},
}
