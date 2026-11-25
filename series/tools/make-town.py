"""The town of the first video, as one scene of the engine (series/world/town.json): a plains town of streets with
lamp posts, some fifty houses of eight styles facing the streets (finished on every side, lit windows, lanterns at
their doors, gardens), a square with a fountain, a market and benches, a brick tower with a green roof, farms at the
edge, and a forest on the hills round it so that every way the lens looks there is a finished picture.

The three places of the story keep the places they had in the village (make-village.py): the hero's house, the
sister's pink house and the ice-cream shop, with their rooms.

Built after the reference frames (Takuto, «Dark JJ Sister Is Marrying JJ?!»): 1:04 the tower, 1:06 and 1:34-2:04 the
streets (oak houses on cobblestone, lanterns on the walls), 2:43 the roofs from above, 4:00 the yellow awning, 9:05 the
houses of planks with pink walls. Our own plan of a town, not a copy of theirs.

    python tools/make-town.py     (from the series folder; writes world/town.json)

Blocks: x east, y up, z south; the ground's top is y = 0, a house stands from y = 1.
"""
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'world', 'town.json')
R = random.Random(2026_11_24)

steps, lights = [], []
taken = []      # rectangles (x0, z0, x1, z1) that houses, streets and the square stand on


def fill(x0, y0, z0, x1, y1, z1, block):
    steps.append({'fill': [min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)], 'block': block})


def put(x, y, z, block):
    steps.append({'set': [x, y, z], 'block': block})


def lamp(x, y, z, brightness=1.8, rng=14, color=(255, 196, 120)):
    lights.append({'at': [x, y, z], 'color': list(color), 'brightness': brightness, 'range': rng})


def free(x0, z0, x1, z1, margin=0):
    for a0, b0, a1, b1 in taken:
        if x0 - margin <= a1 and x1 + margin >= a0 and z0 - margin <= b1 and z1 + margin >= b0:
            return False
    return True


def take(x0, z0, x1, z1):
    taken.append((min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1)))


# ---------------------------------------------------------------- the ground: a wide plain, hills round its rim
EDGE = 150
steps.append({'ground': {'area': [-EDGE, -EDGE, EDGE, EDGE], 'hills': {'from': 116, 'height': 14, 'seed': 3}}})

# ---------------------------------------------------------------- streets: a main street, two across, two along
STREETS = [  # (x0, z0, x1, z1) of the paving
    (-118, -2, 118, 2),             # the main street, east to west
    (-118, -47, 118, -43), (-118, 43, 118, 47),     # the streets along, north and south
    (-47, -88, -43, 88), (43, -88, 47, 88),         # the streets across, west and east
    (-2, -43, 2, -3),               # the lane north between the hero's house and the pink house
]
import math


def patch_noise(x, z):
    # a smooth field in [0, 1): patches of a few blocks across
    v = math.sin(x * 0.37 + z * 0.11) * math.cos(z * 0.41 - x * 0.07) + 0.5 * math.sin((x + z) * 0.23 + 1.7)
    return (v + 1.5) / 3


for x0, z0, x1, z1 in STREETS:
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            # the paving of a village: a path worn into the ground, gravel and a few cobbles in patches
            n = patch_noise(x, z)
            put(x, 0, z, 'gravel' if n > 0.74 else 'cobblestone' if n < 0.16 else 'dirt_path')
    take(x0, z0, x1, z1)

# ---------------------------------------------------------------- the square with a fountain, a market and benches
SQ = (-60, -14, -30, 14)
for x in range(SQ[0], SQ[2] + 1):
    for z in range(SQ[1], SQ[3] + 1):
        ring = max(abs(x + 45), abs(z)) % 4
        put(x, 0, z, ['stone_bricks', 'polished_andesite', 'stone_bricks', 'andesite'][ring])
take(*SQ)
# the fountain: a basin of stone bricks with water of the sky's blue, a column with a lantern
fill(-49, 1, -4, -41, 1, 4, 'stone_bricks'); fill(-48, 1, -3, -42, 1, 3, 'air')
fill(-48, 0, -3, -42, 0, 3, 'light_blue_stained_glass')
fill(-49, 2, -4, -41, 2, -4, 'stone_brick_slab'); fill(-49, 2, 4, -41, 2, 4, 'stone_brick_slab')
fill(-49, 2, -3, -49, 2, 3, 'stone_brick_slab'); fill(-41, 2, -3, -41, 2, 3, 'stone_brick_slab')
fill(-45, 1, 0, -45, 4, 0, 'stone_brick_wall'); put(-45, 5, 0, 'lantern'); lamp(-45, 5, 0, 2.0, 16)
# the market: four stalls with striped awnings, their wares
for i, (sx, sz, wool) in enumerate(((-58, -12, 'red'), (-37, -12, 'yellow'), (-58, 9, 'blue'), (-37, 9, 'lime'))):
    for x, z in ((sx, sz), (sx + 4, sz), (sx, sz + 3), (sx + 4, sz + 3)):
        fill(x, 1, z, x, 3, z, 'spruce_fence')
    for x in range(sx, sx + 5):
        for z in range(sz, sz + 4):
            put(x, 4, z, f'{wool}_wool' if (x - sx) % 2 == 0 else 'white_wool')
    wares = [['pumpkin', 'melon', 'hay_block', 'barrel', 'pumpkin'], ['barrel', 'composter', 'barrel', 'hay_block', 'melon'],
             ['melon', 'pumpkin', 'barrel', 'pumpkin', 'hay_block'], ['hay_block', 'barrel', 'melon', 'composter', 'barrel']][i]
    for k, x in enumerate(range(sx, sx + 5)):
        put(x, 1, sz + (3 if sz < 0 else 0), wares[k])
# benches round the fountain, trees in planters at the corners
for x in (-52, -38):
    fill(x, 1, -2, x, 1, 2, f"spruce_stairs[facing={'west' if x < -45 else 'east'}]")
for x, z in ((-57, -1), (-33, 1)):
    fill(x - 1, 0, z - 1, x + 1, 0, z + 1, 'moss_block')
    steps.append({'tree': [x, 1, z], 'kind': 'oak', 'height': 5, 'seed': x * 3 + z})
for x, z in ((-60, -14), (-30, -14), (-60, 14), (-30, 14), (-45, -14), (-45, 14)):
    fill(x, 1, z, x, 3, z, 'stone_brick_wall'); put(x, 4, z, 'lantern'); lamp(x, 4, z)

# ---------------------------------------------------------------- the tower: red brick, a white belt, a green roof
TX, TZ = -66, -22
fill(TX - 3, 0, TZ - 3, TX + 3, 0, TZ + 3, 'stone_bricks')
fill(TX - 2, 1, TZ - 2, TX + 2, 22, TZ + 2, 'bricks'); fill(TX - 1, 1, TZ - 1, TX + 1, 21, TZ + 1, 'air')
for y in (8, 16):
    fill(TX - 3, y, TZ - 3, TX + 3, y, TZ + 3, 'smooth_quartz'); fill(TX - 2, y, TZ - 2, TX + 2, y, TZ + 2, 'bricks'); fill(TX - 1, y, TZ - 1, TX + 1, y, TZ + 1, 'air')
fill(TX - 3, 22, TZ - 3, TX + 3, 22, TZ + 3, 'smooth_quartz')
for y0 in (4, 11, 18):
    for a in (-1, 1):
        put(TX + a, y0, TZ + 2, 'glass_pane[axis=x]'); put(TX + a, y0 + 1, TZ + 2, 'glass_pane[axis=x]')
        put(TX + a, y0, TZ - 2, 'glass_pane[axis=x]'); put(TX + a, y0 + 1, TZ - 2, 'glass_pane[axis=x]')
        put(TX + 2, y0, TZ + a, 'glass_pane[axis=z]'); put(TX + 2, y0 + 1, TZ + a, 'glass_pane[axis=z]')
        put(TX - 2, y0, TZ + a, 'glass_pane[axis=z]'); put(TX - 2, y0 + 1, TZ + a, 'glass_pane[axis=z]')
put(TX, 1, TZ + 2, 'spruce_door[half=lower,facing=south]'); put(TX, 2, TZ + 2, 'spruce_door[half=upper,facing=south]')
put(TX, 21, TZ, 'lantern[hanging=true]'); lamp(TX, 20, TZ, 1.6, 10)
for k, r in enumerate((3, 2, 2, 1, 1, 0, 0)):
    fill(TX - r, 23 + k, TZ - r, TX + r, 23 + k, TZ + r, 'green_concrete')
put(TX, 30, TZ, 'gold_block')
take(TX - 3, TZ - 3, TX + 3, TZ + 3)


# ---------------------------------------------------------------- a house of the town
STYLES = {
    'oak':      dict(wall='oak_planks', frame='oak_log', roof='oak', gable='oak_planks', base='cobblestone', floor='oak_planks'),
    'white':    dict(wall='white_terracotta', frame='spruce_log', roof='spruce', gable='spruce_planks', base='cobblestone', floor='spruce_planks'),
    'stone':    dict(wall='oak_planks', lower='cobblestone', frame='dark_oak_log', roof='dark_oak', gable='dark_oak_planks', base='stone_bricks', floor='oak_planks'),
    'brick':    dict(wall='calcite', lower='bricks', frame='dark_oak_log', roof='brick', gable='bricks', base='stone_bricks', floor='dark_oak_planks'),
    'birch':    dict(wall='birch_planks', frame='spruce_log', roof='spruce', gable='spruce_planks', base='cobblestone', floor='birch_planks'),
    'clay':     dict(wall='terracotta', frame='oak_log', roof='dark_oak', gable='oak_planks', base='cobblestone', floor='oak_planks'),
    'grey':     dict(wall='oak_planks', frame='spruce_log', roof='cobblestone', gable='spruce_planks', base='stone_bricks', floor='spruce_planks'),
    'pink':     dict(wall='white_terracotta', lower='stripped_oak_log[axis=y]', frame='oak_log', roof='oak', gable='oak_planks', base='cobblestone', floor='oak_planks'),
}
FLOWERS = ['poppy', 'dandelion', 'oxeye_daisy', 'allium', 'cornflower', 'azure_bluet', 'pink_tulip', 'red_tulip']
BEDS = ['red', 'blue', 'yellow', 'lime', 'light_blue', 'orange', 'purple']


def roof(x0, z0, x1, z1, top, axis, mat, gable):
    """a gable roof of stairs from y = top over the box x0..x1, z0..z1 with an overhang of a block; the ridge runs along
    `axis`; the gable ends are filled with `gable`; returns the height of the ridge"""
    y = top
    if axis == 'x':
        a, b = z0 - 1, z1 + 1
        while a < b:
            fill(x0 - 1, y, a, x1 + 1, y, a, f'{mat}_stairs[facing=south]'); fill(x0 - 1, y, b, x1 + 1, y, b, f'{mat}_stairs[facing=north]')
            if a + 1 <= b - 1:
                fill(x0 - 1, y, a + 1, x1 + 1, y, b - 1, 'air')
                fill(x0, y, a + 1, x0, y, b - 1, gable); fill(x1, y, a + 1, x1, y, b - 1, gable)
            a += 1; b -= 1; y += 1
        if a == b:
            fill(x0 - 1, y, a, x1 + 1, y, a, f'{mat}_slab'); fill(x0, y - 1, a, x1, y - 1, a, gable)
    else:
        a, b = x0 - 1, x1 + 1
        while a < b:
            fill(a, y, z0 - 1, a, y, z1 + 1, f'{mat}_stairs[facing=east]'); fill(b, y, z0 - 1, b, y, z1 + 1, f'{mat}_stairs[facing=west]')
            if a + 1 <= b - 1:
                fill(a + 1, y, z0 - 1, b - 1, y, z1 + 1, 'air')
                fill(a + 1, y, z0, b - 1, y, z0, gable); fill(a + 1, y, z1, b - 1, y, z1, gable)
            a += 1; b -= 1; y += 1
        if a == b:
            fill(a, y, z0 - 1, a, y, z1 + 1, f'{mat}_slab'); fill(a, y - 1, z0, a, y - 1, z1, gable)
    return y


def house(x0, z0, x1, z1, face, style, stories, seed):
    """a house on the box x0..x1, z0..z1 with its door to `face` (the street): walls on a foundation, logs at the corners
    and round each floor, windows on every side, a roof along the street, lanterns under the eave by the door, a path
    and flowers before it, a lit room inside"""
    rr = random.Random(seed)
    st = STYLES[style]
    h = 4 * stories
    top = h + 1
    fill(x0, 0, z0, x1, 0, z1, st['base']); fill(x0 + 1, 0, z0 + 1, x1 - 1, 0, z1 - 1, st['floor'])
    fill(x0, 1, z0, x1, h, z1, st['wall'])
    if st.get('lower'):
        fill(x0, 1, z0, x1, 4 if stories > 1 else 1, z1, st['lower'])
    fill(x0 + 1, 1, z0 + 1, x1 - 1, h, z1 - 1, 'air')
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        fill(x, 1, z, x, h, z, st['frame'] + ('' if '[' in st['frame'] else '[axis=y]'))
    for yb in ([5] if stories > 1 else []) + [top]:
        fill(x0, yb, z0, x1, yb, z0, st['frame'].split('[')[0] + '[axis=x]'); fill(x0, yb, z1, x1, yb, z1, st['frame'].split('[')[0] + '[axis=x]')
        fill(x0, yb, z0 + 1, x0, yb, z1 - 1, st['frame'].split('[')[0] + '[axis=z]'); fill(x1, yb, z0 + 1, x1, yb, z1 - 1, st['frame'].split('[')[0] + '[axis=z]')
        if yb == 5:
            fill(x0 + 1, 5, z0 + 1, x1 - 1, 5, z1 - 1, st['floor'])
    fill(x0 + 1, top, z0 + 1, x1 - 1, top, z1 - 1, st['gable'])
    axis = 'x' if face in ('north', 'south') else 'z'
    ridge = roof(x0, z0, x1, z1, top + 1 if False else top, axis, st['roof'], st['gable'])
    # a chimney of bricks at one end
    if rr.random() < 0.45:
        cx, cz = (x0 + 1, (z0 + z1) // 2 + 1) if axis == 'x' else ((x0 + x1) // 2 + 1, z0 + 1)
        fill(cx, top, cz, cx, ridge + 1, cz, 'bricks')
    # windows: pairs of panes along every wall, a block in from the corners, on every floor
    for fy in range(stories):
        y0, y1 = 2 + 4 * fy, 3 + 4 * fy
        for x in range(x0 + 2, x1 - 1, 3):
            if x + 1 <= x1 - 2:
                fill(x, y0, z0, x + 1, y1, z0, 'glass_pane[axis=x]'); fill(x, y0, z1, x + 1, y1, z1, 'glass_pane[axis=x]')
        for z in range(z0 + 2, z1 - 1, 3):
            if z + 1 <= z1 - 2:
                fill(x0, y0, z, x0, y1, z + 1, 'glass_pane[axis=z]'); fill(x1, y0, z, x1, y1, z + 1, 'glass_pane[axis=z]')
    # the door in the middle of the front, its frame cleared of a window; lanterns under the eave on both sides
    door = 'spruce' if style in ('white', 'grey', 'birch') else 'dark_oak' if style in ('stone', 'brick', 'clay') else 'oak'
    if face in ('south', 'north'):
        dx, dz = (x0 + x1) // 2, z1 if face == 'south' else z0
        fill(dx - 1, 1, dz, dx + 1, 3, dz, st['wall'] if not st.get('lower') else st['lower'])
        put(dx, 1, dz, f'{door}_door[half=lower,facing={face}]'); put(dx, 2, dz, f'{door}_door[half=upper,facing={face}]')
        out = 1 if face == 'south' else -1
        for lx in (dx - 2, dx + 2):
            put(lx, top - 1, dz + out, 'lantern[hanging=true]')
        lamp(dx, top - 1, dz + out, 1.4, 10)
        put(dx, 0, dz + out, 'cobblestone')
        for x in range(x0, x1 + 1):
            if abs(x - dx) > 1 and rr.random() < 0.7:
                put(x, 1, dz + out, rr.choice(FLOWERS) if rr.random() < 0.7 else 'azalea_leaves')
        front = (dx, dz + out)
    else:
        dz, dx = (z0 + z1) // 2, x1 if face == 'east' else x0
        fill(dx, 1, dz - 1, dx, 3, dz + 1, st['wall'] if not st.get('lower') else st['lower'])
        put(dx, 1, dz, f'{door}_door[half=lower,facing={face}]'); put(dx, 2, dz, f'{door}_door[half=upper,facing={face}]')
        out = 1 if face == 'east' else -1
        for lz in (dz - 2, dz + 2):
            put(dx + out, top - 1, lz, 'lantern[hanging=true]')
        lamp(dx + out, top - 1, dz, 1.4, 10)
        put(dx + out, 0, dz, 'cobblestone')
        for z in range(z0, z1 + 1):
            if abs(z - dz) > 1 and rr.random() < 0.7:
                put(dx + out, 1, z, rr.choice(FLOWERS) if rr.random() < 0.7 else 'azalea_leaves')
        front = (dx + out, dz)
    # inside: a lantern under the ceiling, a bed, a table, a bookshelf or a chest of barrels
    cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
    put(cx, h, cz, 'lantern[hanging=true]')
    if face in ('south', 'north'):
        bz = z0 + 1 if face == 'south' else z1 - 1
        put(x0 + 1, 1, bz, f"{rr.choice(BEDS)}_bed[part=head,facing={'north' if face == 'south' else 'south'}]")
        put(x0 + 1, 1, bz + (1 if face == 'south' else -1), f"{rr.choice(BEDS)}_bed[part=foot,facing={'north' if face == 'south' else 'south'}]")
        put(x1 - 1, 1, bz, rr.choice(['bookshelf', 'barrel', 'crafting_table', 'furnace']))
    else:
        bx = x0 + 1 if face == 'east' else x1 - 1
        put(bx, 1, z0 + 1, f"{rr.choice(BEDS)}_bed[part=head,facing={'west' if face == 'east' else 'east'}]")
        put(bx + (1 if face == 'east' else -1), 1, z0 + 1, f"{rr.choice(BEDS)}_bed[part=foot,facing={'west' if face == 'east' else 'east'}]")
        put(bx, 1, z1 - 1, rr.choice(['bookshelf', 'barrel', 'crafting_table', 'furnace']))
    put(cx, 1, cz + 1, 'oak_fence'); put(cx, 2, cz + 1, 'oak_slab')
    take(x0 - 1, z0 - 1, x1 + 1, z1 + 1)
    return front


# ---------------------------------------------------------------- the three places of the story (as in make-village.py)
def story_places():
    import importlib.util
    spec = importlib.util.spec_from_file_location('village', os.path.join(HERE, 'make-village.py'))
    src = open(os.path.join(HERE, 'make-village.py'), encoding='utf-8').read()
    # take the hero's house, the pink house and the shop: the part of the village script between its markers
    a = src.index('# ---------------------------------------------------------------- the hero\'s house')
    b = src.index('# ---------------------------------------------------------------- village houses and life')
    helpers = src[src.index('def fill('):src.index('# ---------------------------------------------------------------- the ground and the street')]
    ns = {'steps': steps, 'lights': lights, 'json': json, 'os': os}
    exec(helpers, ns)
    exec(src[a:b], ns)


story_places()
take(-23, -17, -12, -7)     # the hero's house
take(9, -27, 34, -6)        # the pink house and its cherries
take(-6, 5, 10, 18)         # the shop and its awning
for x0, z0, x1, z1 in ((-18, -7, -17, -3), (19, -7, 21, -3), (1, 3, 3, 6)):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            put(x, 0, z, 'dirt_path')

# ---------------------------------------------------------------- houses along every street, facing it
styles = list(STYLES)
n_houses = 0


def row_along_x(z_street, side, xa, xb):
    """houses on one side of a street that runs along x: their front `side` of it (north: z < street)"""
    global n_houses
    x = xa
    while x < xb:
        w, d = R.choice([7, 8, 9, 9, 10, 11]), R.choice([7, 7, 8, 9])
        gap = R.choice([2, 3, 3, 4, 5])
        if side == 'north':
            z1 = z_street - 7; z0 = z1 - d + 1; face = 'south'
        else:
            z0 = z_street + 7; z1 = z0 + d - 1; face = 'north'
        if x + w - 1 <= xb and free(x, z0, x + w - 1, z1, 1):
            stories = 2 if R.random() < 0.3 else 1
            f = house(x, z0, x + w - 1, z1, face, R.choice(styles), stories, R.randrange(10 ** 6))
            steps.append({'path': {'points': [[f[0], f[1]], [f[0], z_street + (-3 if side == 'north' else 3)]], 'width': 1}})
            n_houses += 1
            x += w + gap
        else:
            x += 2


def row_along_z(x_street, side, za, zb):
    global n_houses
    z = za
    while z < zb:
        w, d = R.choice([7, 8, 9]), R.choice([8, 9, 10, 11])
        gap = R.choice([2, 3, 3, 4, 5])
        if side == 'west':
            x1 = x_street - 7; x0 = x1 - w + 1; face = 'east'
        else:
            x0 = x_street + 7; x1 = x0 + w - 1; face = 'west'
        if z + d - 1 <= zb and free(x0, z, x1, z + d - 1, 1):
            stories = 2 if R.random() < 0.3 else 1
            f = house(x0, z, x1, z + d - 1, face, R.choice(styles), stories, R.randrange(10 ** 6))
            steps.append({'path': {'points': [[f[0], f[1]], [x_street + (-3 if side == 'west' else 3), f[1]]], 'width': 1}})
            n_houses += 1
            z += d + gap
        else:
            z += 2


for zs in (0, -45, 45):
    row_along_x(zs, 'north', -112, 112)
    row_along_x(zs, 'south', -112, 112)
for xs in (-45, 45):
    row_along_z(xs, 'west', -86, 86)
    row_along_z(xs, 'east', -86, 86)

# ---------------------------------------------------------------- lamp posts along the streets
for x0, z0, x1, z1 in STREETS:
    along_x = (x1 - x0) > (z1 - z0)
    for i, t in enumerate(range((x0 if along_x else z0) + 4, (x1 if along_x else z1) - 3, 12)):
        if along_x:
            x, z = t, (z0 - 2 if i % 2 else z1 + 2)
        else:
            x, z = (x0 - 2 if i % 2 else x1 + 2), t
        if free(x, z, x, z):
            fill(x, 1, z, x, 3, z, 'spruce_fence'); put(x, 4, z, 'lantern'); lamp(x, 4, z, 1.4, 12)

# ---------------------------------------------------------------- farms at the edge: pumpkins, melons, hay, fences
for fx0, fz0 in ((60, -84), (-110, 56), (78, 56), (-100, -84)):
    fx1, fz1 = fx0 + 20, fz0 + 22
    if not free(fx0, fz0, fx1, fz1, 1):
        continue
    for x in range(fx0, fx1 + 1):
        put(x, 1, fz0, 'oak_fence'); put(x, 1, fz1, 'oak_fence')
    for z in range(fz0, fz1 + 1):
        put(fx0, 1, z, 'oak_fence'); put(fx1, 1, z, 'oak_fence')
    for x in range(fx0 + 2, fx1 - 1, 3):
        for z in range(fz0 + 2, fz1 - 1):
            put(x, 0, z, 'dirt'); put(x + 1, 0, z, 'dirt')
            if (x + z) % 3 == 0: put(x, 1, z, R.choice(['pumpkin', 'melon']))
    for k in range(4):
        put(fx1 - 2 - k, 1, fz0 + 2, 'hay_block'); put(fx1 - 2 - k, 2, fz0 + 2, 'hay_block') if k < 2 else None
    take(fx0, fz0, fx1, fz1)

# ---------------------------------------------------------------- trees: gardens in the town, a forest on the hills round it
avoid = [(a0 - 3, b0 - 3, a1 + 3, b1 + 3) for a0, b0, a1, b1 in taken]
steps.append({'forest': {'area': [-114, -90, 114, 90], 'chance': 0.035, 'seed': 41, 'kinds': ['oak', 'oak', 'birch', 'cherry'], 'gap': 7, 'avoid': [list(r) for r in avoid]}})
steps.append({'forest': {'area': [-EDGE + 2, -EDGE + 2, EDGE - 2, EDGE - 2], 'chance': 0.11, 'seed': 43, 'kinds': ['oak', 'oak', 'birch', 'spruce', 'spruce'], 'gap': 4,
                         'avoid': [[-104, -80, 104, 80]] + [list(r) for r in avoid]}})
steps.append({'scatter': {'area': [-EDGE, -EDGE, EDGE, EDGE], 'blocks': ['short_grass', 'short_grass', 'short_grass', 'fern', 'dandelion', 'poppy', 'cornflower', 'oxeye_daisy'], 'chance': 0.06, 'seed': 5}})

# JJ's front door as two leaves that swing (the owner, 24.11: «смешную анимацию, как Майки входит в дом с распашкой двери»):
# its four blocks go, the scenes stand the two leaves in the doorway (closed, unless a shot flings them open). A leaf of
# a door facing south lies along the north side of its block (3 of 16 deep); each turns about its hinge a tenth of a block in from the outer edge (its thickness clears the wall as it swings)
for x in (-18, -17):
    for y in (1, 2):
        steps.append({'set': [x, y, -8], 'block': 'air'})
HINGE_Z = 1.5 / 16
props = {
    'jj_door_w': {'cells': [[0, 0, 0, 'oak_door[half=lower,facing=south,hinge=left]'], [0, 1, 0, 'oak_door[half=upper,facing=south,hinge=left]']], 'origin': [0.1, 0.0, HINGE_Z]},
    'jj_door_e': {'cells': [[0, 0, 0, 'oak_door[half=lower,facing=south,hinge=right]'], [0, 1, 0, 'oak_door[half=upper,facing=south,hinge=right]']], 'origin': [0.9, 0.0, HINGE_Z]},
}
# the things of the episode (held ones have `hand`: they sit in a fist, scaled in the plan; the rest stand in a place)
props.update({
    # the things in a hand are the game's own items, held as the game holds them (the engine of 25.11, 339369f; the owner's
    # notes #141, #144: «объект… должен быть в пальцах, а не внутри руки»); the book of the game is big: at 0.6
    'letter': {'item': 'paper'},
    'potion': {'item': 'potion'},
    'spellbook': {'item': 'book', 'size': 0.6},
    # the ring: a picture of the studio's own drawn as an item of the game (studio/tools/custom-items/ring; #206)
    'ring': {'item': 'ring', 'size': 0.5},
    'golden': {'item': 'gold_ingot'},
    'glow': {'item': 'glowstone_dust'},
    'flower': {'item': 'pink_tulip'},
    'bouquet': {'item': 'poppy'},
    # the blocks of the wedding's dressing (series/tools/stagekit.mjs, set=wedding) stay blocks
    'flower_block': {'cells': [[0, 0, 0, 'pink_tulip']], 'origin': [0.5, 0.0, 0.5]},
    'bouquet_block': {'cells': [[0, 0, 0, 'poppy']], 'origin': [0.5, 0.0, 0.5]},
    'glow_block': {'cells': [[0, 0, 0, 'glowstone']], 'origin': [0.5, 0.0, 0.5]},
    'golden_block': {'cells': [[0, 0, 0, 'gold_block']], 'origin': [0.5, 0.0, 0.5]},
    'aisle': {'cells': [[0, 0, i, 'red_carpet'] for i in range(8)], 'origin': [0.5, 0.0, 0.0]},
    'arch': {'cells': [[0, y, 0, 'cherry_leaves'] for y in range(4)] + [[3, y, 0, 'cherry_leaves'] for y in range(4)]
                     + [[x, 4, 0, 'cherry_leaves'] for x in range(4)], 'origin': [2.0, 0.0, 0.5]},
    'altar': {'cells': [[0, 0, 0, 'quartz_block'], [1, 0, 0, 'quartz_block']], 'origin': [1.0, 0.0, 0.5]},
    'bat_mail': {'entity': 'bat', 'frame': 'spread'},
    'bat_mail_up': {'entity': 'bat', 'frame': 'up'},
})
scene = {'id': 'town', 'clouds': {'y': 64, 'area': [-200, -200, 200, 200], 'seed': 7, 'count': 46}, 'lights': lights, 'steps': steps, 'props': props}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(scene, f, separators=(',', ':'))
print(f'town: {n_houses} houses, {len(steps)} steps, {len(lights)} lamps -> {os.path.relpath(OUT)}')
