"""The beach of the second video as a scene of the engine (ep2-beach/world/beach.json): a strip of sand along the sea,
palms, umbrellas and loungers, a lifeguard tower, a wooden pier, a snack stand, the festival's stage and the field of
the sandcastle contest, rocks at the water, spruce woods on the hills behind. Our own plan of a beach after the
reference (Takuto, «JJ and JJ Sister On The Beach», 1:42-3:43 and the arena of 3:43-10:30), not a copy of theirs.

    python ep2-beach/tools/make-beach.py       (from the series folder)

Blocks: x east, y up, z south; the sand's top is y = 0. The sea is north (z < SHORE). The engine has no water yet:
the sea is packed ice laid on the sand (it reads as water in the light), to be swapped for water when the engine has it.
"""
import json
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'world', 'beach.json')
R = random.Random(2026_11_24_2)
WATER = 'packed_ice'
SHORE = -12          # the waterline at x = 0; it waves a little along x

steps, lights = [], []


def fill(x0, y0, z0, x1, y1, z1, block):
    steps.append({'fill': [min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)], 'block': block})


def put(x, y, z, block):
    steps.append({'set': [x, y, z], 'block': block})


def lamp(x, y, z, brightness=1.8, rng=14, color=(255, 196, 120)):
    lights.append({'at': [x, y, z], 'color': list(color), 'brightness': brightness, 'range': rng})


def shore(x):
    """the waterline's z at x: a gentle wave along the beach"""
    return SHORE + round(2 * math.sin(x / 13.0) + math.sin(x / 5.0 + 1.0))


# ---------------------------------------------------------------- the ground: sand, grass and hills inland, the sea
# the sea reaches the horizon (the owner, 24.11: the edge of the world showed as a grey strip over the water): the
# world runs 260 blocks along the beach each way and 400 out to sea; the coast goes on past the town of umbrellas
W, OUTSEA = 260, 400
steps.append({'ground': {'area': [-W, -OUTSEA, W, 34], 'block': 'sand', 'under': 'sandstone', 'depth': 1}})
# inland of z = 34 the sand turns to grass under the woods, rising to hills
steps.append({'ground': {'area': [-W, 34, W, 160], 'block': 'grass_block', 'under': 'dirt', 'hills': {'from': 100, 'height': 14, 'seed': 9}}})
# the sea: from the waterline out to the horizon
for x in range(-W, W + 1):
    fill(x, 0, -OUTSEA, x, 0, shore(x), WATER)
# the wet sand at the waterline: a row of sandstone where the waves reach
for x in range(-W, W + 1):
    put(x, 0, shore(x) + 1, 'smooth_sandstone')

# ---------------------------------------------------------------- palms: a leaning trunk of stripped birch, a crown of fronds
def palm(x, z, h, lean=(1, 0)):
    dx, dz = lean
    cx, cz = x, z
    for y in range(1, h + 1):
        if y > h // 2 and y % 2 == 0:
            cx += dx; cz += dz
        put(cx, y, cz, 'stripped_birch_log[axis=y]')
    top = h + 1
    put(cx, top, cz, 'oak_leaves')
    # four long fronds and four short, drooping at their tips
    for fx, fz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for i in range(1, 4):
            put(cx + fx * i, top - (1 if i == 3 else 0), cz + fz * i, 'oak_leaves')
    for fx, fz in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        put(cx + fx, top, cz + fz, 'oak_leaves')
        put(cx + 2 * fx, top - 1, cz + 2 * fz, 'oak_leaves')


PALMS = [(-70, 18, 7, (1, 0)), (-52, 24, 8, (0, -1)), (-34, 20, 6, (-1, 0)), (-12, 26, 7, (1, 0)), (8, 22, 8, (0, -1)),
         (30, 26, 7, (1, 0)), (70, 24, 6, (-1, 0)), (88, 18, 8, (0, -1)), (-90, 12, 7, (1, 0)), (104, 10, 7, (-1, 0))]
for x, z, h, lean in PALMS:
    palm(x, z, h, lean)

# ---------------------------------------------------------------- umbrellas, loungers and towels
def umbrella(x, z, a, b):
    """a pole of fence 3 high and a round canopy of wool in stripes of two colours, a block wider than a 3x3 top"""
    fill(x, 1, z, x, 3, z, 'oak_fence')
    put(x, 3, z, f'{a}_wool')
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if abs(dx) + abs(dz) > 3:
                continue
            # a thin canopy of carpets (the owner: the wool canopies looked like boxes): the middle 3 x 3 on top of
            # the pole, the rim a step lower, in stripes that run out from the pole
            ring = max(abs(dx), abs(dz))
            y = 4 if ring < 2 else 3
            colour = a if (dx if abs(dx) >= abs(dz) else dz) % 2 == 0 else b
            put(x + dx, y, z + dz, f'{colour}_carpet')
    put(x, 3, z, 'oak_fence')


def lounger(x, z, colour):
    """a lounger facing the sea: a back of a stair and a seat of a slab, a towel of carpet on it"""
    put(x, 1, z, 'birch_stairs[facing=south]')
    put(x, 1, z + 1, 'birch_slab'); put(x, 1, z + 2, 'birch_slab')
    put(x, 2, z + 1, f'{colour}_carpet'); put(x, 2, z + 2, f'{colour}_carpet')


UMBRELLAS = [(-44, 0, 'red', 'white'), (-32, 2, 'yellow', 'white'), (-20, 0, 'light_blue', 'white'), (-8, 3, 'lime', 'white'), (-56, 4, 'orange', 'white')]
for i, (x, z, a, b) in enumerate(UMBRELLAS):
    umbrella(x, z, a, b)
    lounger(x - 2, z + 2, a)
    lounger(x + 2, z + 2, 'white')
# towels on the sand between them
for x, z, c in ((-38, -4, 'pink'), (-26, -5, 'cyan'), (-14, -3, 'yellow'), (-50, -4, 'red')):
    fill(x, 1, z, x + 1, 1, z + 2, f'{c}_carpet')
# a watermelon, a cooler box and a bucket of sand by the red umbrella (the picnic of the quiet part)
put(-46, 1, 4, 'melon'); put(-41, 1, 5, 'light_blue_concrete'); put(-41, 2, 5, 'white_carpet')

# ---------------------------------------------------------------- the lifeguard tower: red and white on four legs
def lifeguard(x, z):
    for dx, dz in ((0, 0), (3, 0), (0, 3), (3, 3)):
        fill(x + dx, 1, z + dz, x + dx, 4, z + dz, 'white_concrete')
    fill(x, 5, z, x + 3, 5, z + 3, 'spruce_planks')
    for y in (6,):
        fill(x, y, z, x + 3, y, z, 'red_concrete'); fill(x, y, z + 3, x + 3, y, z + 3, 'red_concrete')
        fill(x, y, z, x, y, z + 3, 'red_concrete'); fill(x + 3, y, z, x + 3, y, z + 3, 'red_concrete')
    fill(x + 1, 6, z, x + 2, 6, z, 'air')            # the way in from the sea's side is open
    for dx, dz in ((0, 0), (3, 0), (0, 3), (3, 3)):
        fill(x + dx, 7, z + dz, x + dx, 8, z + dz, 'white_concrete')
    fill(x - 1, 9, z - 1, x + 4, 9, z + 4, 'red_wool')
    fill(x, 9, z, x + 3, 9, z + 3, 'white_wool')
    # a ladder of trapdoors up the back
    for y in range(1, 6):
        put(x + 1, y, z + 4, 'spruce_trapdoor[facing=south,half=bottom,open=true]')
    lamp(x + 2, 7, z + 2, 1.2, 10)


lifeguard(-82, -4)

# ---------------------------------------------------------------- the pier: spruce planks on posts, out to sea
PIER_X = 0
# (the owner, 24.11: the pier looked wrong: a box of planks with stacks of posts. Now a deck of planks framed by
# beams of stripped wood, stilts under it in the water, short posts along its sides, steps up from the sand)
Z0, Z1 = shore(PIER_X) - 30, shore(PIER_X) + 2
fill(PIER_X, 1, Z0, PIER_X + 3, 1, Z1 - 1, 'spruce_planks')
for x in range(PIER_X, PIER_X + 4):
    put(x, 1, Z1, 'spruce_stairs[facing=north]')
for z in range(Z0, Z1):
    put(PIER_X - 1, 1, z, 'stripped_spruce_log[axis=z]'); put(PIER_X + 4, 1, z, 'stripped_spruce_log[axis=z]')
for x in range(PIER_X - 1, PIER_X + 5):
    put(x, 1, Z0 - 1, 'stripped_spruce_log[axis=x]')
for z in range(Z0, Z1, 6):
    for x in (PIER_X - 1, PIER_X + 4):
        put(x, 2, z, 'spruce_fence')
        if z < shore(PIER_X):
            put(x, 0, z, 'spruce_log[axis=y]')
# lanterns at the pier's end, a barrel and a fishing spot
for x in (PIER_X - 1, PIER_X + 4):
    put(x, 2, Z0 - 1, 'spruce_fence'); put(x, 3, Z0 - 1, 'lantern'); lamp(x, 3, Z0 - 1, 1.6, 12)
put(PIER_X + 3, 2, shore(PIER_X) - 28, 'barrel')

# ---------------------------------------------------------------- rocks at the water
def rock(x, z, size, seed):
    rr = random.Random(seed)
    for dx in range(-size, size + 1):
        for dz in range(-size, size + 1):
            if dx * dx + dz * dz > size * size + rr.random() * 2:
                continue
            h = 1 + (1 if dx * dx + dz * dz < (size - 1) ** 2 else 0) + (1 if rr.random() < 0.3 else 0)
            for y in range(1, h + 1):
                put(x + dx, y, z + dz, rr.choice(['stone', 'cobblestone', 'stone', 'mossy_cobblestone']))


for i, (x, z, s) in enumerate(((-100, shore(-100), 3), (-64, shore(-64) - 2, 2), (40, shore(40), 2), (112, shore(112) - 1, 3))):
    rock(x, z, s, 30 + i)


# ---------------------------------------------------------------- more of a real beach (the owner, 24.11: «окружение надо дорабатывать»)
# a little island out at sea with two palms and rocks
IX, IZ = 70, -80
for dx in range(-7, 8):
    for dz in range(-5, 6):
        d = (dx / 7) ** 2 + (dz / 5) ** 2
        if d <= 1:
            put(IX + dx, 0, IZ + dz, 'sand')
            if d <= 0.45:
                put(IX + dx, 1, IZ + dz, 'sand')
palm(IX - 2, IZ, 8, (1, 0)); palm(IX + 3, IZ + 1, 6, (0, 1))
rock(IX + 6, IZ - 3, 2, 91)


# the background out at sea (the owner, 25.11, #95: «фон карты надо проработать»): more islands along the horizon, a
# lighthouse on one, a big green island with a hill and spruces far out, sailboats at anchor
def isle(cx, cz, rx, rz, palms=(), hill=0, seed=0):
    rr = random.Random(seed)
    for dx in range(-rx, rx + 1):
        for dz in range(-rz, rz + 1):
            d = (dx / rx) ** 2 + (dz / rz) ** 2
            if d > 1:
                continue
            put(cx + dx, 0, cz + dz, 'sand')
            if d <= 0.55:
                put(cx + dx, 1, cz + dz, 'sand')
            if hill and d <= 0.4:
                h = 1 + round(hill * (1 - d / 0.4))
                for y in range(1, h + 1):
                    put(cx + dx, y, cz + dz, 'dirt')
                put(cx + dx, h + 1, cz + dz, 'grass_block')
    for px, pz, h in palms:
        palm(cx + px, cz + pz, h, rr.choice(((1, 0), (0, 1), (-1, 0), (0, -1))))


def spruce(x, y0, z, h):
    for y in range(y0, y0 + h):
        put(x, y, z, 'spruce_log[axis=y]')
    for k, r in enumerate((2, 2, 1, 1, 0)):
        y = y0 + h - 4 + k
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) + abs(dz) <= r + 1 and (dx or dz or k == 4):
                    put(x + dx, y, z + dz, 'spruce_leaves')


def lighthouse(x, z, h=14):
    for y in range(2, 2 + h):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx or dz:
                    put(x + dx, y, z + dz, 'red_concrete' if (y // 3) % 2 else 'white_concrete')
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            put(x + dx, 2 + h, z + dz, 'white_concrete')
    put(x, 3 + h, z, 'glowstone'); lamp(x, 3 + h, z, 2.0, 16)
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        put(x + dx, 3 + h, z + dz, 'oak_fence')
    fill(x - 1, 4 + h, z - 1, x + 1, 4 + h, z + 1, 'red_concrete')


def sailboat(x, z, flip=False):
    s = -1 if flip else 1
    for k in range(-3, 4):
        put(x + k, 1, z, 'oak_planks')
        if abs(k) < 3:
            put(x + k, 1, z - 1, 'oak_planks'); put(x + k, 1, z + 1, 'oak_planks')
    for y in range(2, 9):
        put(x, y, z, 'oak_fence')
    for y in range(3, 9):
        for k in range(1, 10 - y):
            put(x + s * k, y, z, 'white_wool')
    put(x, 9, z, 'red_wool')


isle(150, -58, 9, 6, palms=((-3, 0, 7), (2, 2, 6), (5, -1, 8)), seed=5)
lighthouse(150 - 6, -58 + 1)
isle(-140, -66, 5, 4, palms=((0, 0, 7),), seed=6)
rock(-136, -68, 2, 92)
isle(30, -150, 22, 12, hill=7, seed=7)
for k, (dx, dz) in enumerate(((-10, -2), (-4, -5), (3, -3), (9, -1), (-7, 3), (6, 4), (0, 0))):
    spruce(30 + dx, 3 + (4 if abs(dx) < 8 and abs(dz) < 4 else 1), -150 + dz, 7 + k % 3)
isle(-60, -120, 8, 5, palms=((-2, 0, 6), (3, 1, 8)), seed=8)
sailboat(100, -42); sailboat(-70, -55, flip=True); sailboat(210, -90)
# a line of buoys marking the swimming area: red and white on the water
# (they are models now, props of every shot: ep2lib.BUOYS, beach-props.sea_buoy)
# a beach volleyball net west of the snack stand: two posts and a net of bars, a white band on top
# (the net itself is a model now, beach-props `vnet`, put in every shot of part 2v: the owner, 25.11, #67)
fill(-112, 0, 4, -98, 0, 4, 'smooth_sandstone'); fill(-112, 0, 12, -98, 0, 12, 'smooth_sandstone')
# the umpire's chair east of the net (the owner, 24.11: Mikey should sit on a tower and get hit there): four legs, a
# seat of slabs, a little ladder of trapdoors on its west side. (The owner, 26.11, #244: the two posts of its back hung
# half a block over the slab of the seat, «левитируют»; gone: under them the seat is where Mikey sits, and he flips back
# off it through that place)
for x in (-97, -96):
    for z in (8, 9):
        put(x, 1, z, 'oak_fence'); put(x, 2, z, 'oak_fence')
        put(x, 3, z, 'oak_slab')
put(-98, 1, 9, 'oak_trapdoor[facing=west,half=bottom,open=true]'); put(-98, 2, 9, 'oak_trapdoor[facing=west,half=bottom,open=true]')
# round the court (the owner, 24.11: the place behind them looked empty): low dunes with dry bushes, palms, a towel and
# an umbrella or two, a rope fence of posts along the back of the court
R2 = random.Random(77)
for cx, cz, r, h in ((-122, 30, 6, 2), (-104, 34, 7, 3), (-88, 30, 5, 2), (-116, 42, 8, 3), (-94, 44, 6, 2)):
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            d = ((x - cx) ** 2 + (z - cz) ** 2) ** 0.5
            top = round(h * max(0.0, 1 - d / r))
            for y in range(1, top + 1):
                put(x, y, z, 'sand')
            if top and R2.random() < 0.08:
                put(x, top + 1, z, 'dead_bush')
for x, z, hgt, lean in ((-118, 18, 7, (1, 0)), (-90, 16, 8, (-1, 0)), (-112, 26, 6, (0, 1)), (-95, 24, 7, (0, 1))):
    palm(x, z, hgt, lean)
umbrella(-115, 14, 'orange', 'white'); umbrella(-92, 13, 'light_blue', 'white')
# a row of beach huts in stripes behind the umbrellas, each a door to the sea
HUTS = ['red', 'light_blue', 'yellow', 'lime', 'pink', 'orange']
for i, c in enumerate(HUTS):
    hx, hz = -132 + i * 6, 22
    for dx in range(4):
        for dz in range(4):
            if dx in (0, 3) or dz in (0, 3):
                col = c if (dx + dz) % 2 == 0 else 'white'
                fill(hx + dx, 1, hz + dz, hx + dx, 3, hz + dz, f'{col}_wool')
    fill(hx + 1, 1, hz, hx + 2, 2, hz, 'air')
    fill(hx - 1, 4, hz - 1, hx + 4, 4, hz + 4, f'{c}_wool')
    fill(hx, 5, hz, hx + 3, 5, hz + 3, 'white_wool')
# a boardwalk of spruce along the dunes, lamp posts on it
steps.append({'path': {'points': [[-W, 32], [W, 32]], 'width': 3, 'block': 'spruce_planks'}})
for x in range(-W + 8, W, 16):
    fill(x, 1, 34, x, 3, 34, 'spruce_fence'); put(x, 4, 34, 'lantern'); lamp(x, 4, 34, 1.4, 12)
# more palms along the whole coast, and some far out on both sides so the beach goes on
for x, z, h, lean in ((-120, 14, 8, (1, 0)), (-104, 24, 6, (0, -1)), (-150, 16, 7, (1, 0)), (-180, 20, 8, (0, -1)), (-210, 14, 7, (1, 0)),
                      (122, 16, 7, (-1, 0)), (150, 22, 8, (0, -1)), (178, 14, 6, (-1, 0)), (205, 20, 8, (1, 0)), (235, 16, 7, (0, -1)),
                      (52, 28, 7, (0, -1)), (-60, 30, 8, (1, 0))):
    palm(x, z, h, lean)
for x in range(-240, 241, 37):
    if abs(x) > 120:
        umbrella(x, 6 + (x % 5), ['red', 'yellow', 'light_blue', 'lime'][(x // 37) % 4], 'white')

# ---------------------------------------------------------------- the snack stand: a hut of birch with a striped awning
def snack_stand(x0, z0):
    x1, z1 = x0 + 8, z0 + 5
    fill(x0, 0, z0, x1, 0, z1, 'birch_planks')
    fill(x0, 1, z0, x1, 3, z1, 'birch_planks')
    fill(x0 + 1, 1, z0 + 1, x1 - 1, 3, z1 - 1, 'air')
    # the counter's open front towards the sea
    fill(x0 + 1, 2, z0, x1 - 1, 3, z0, 'air')
    fill(x0 + 1, 1, z0, x1 - 1, 1, z0, 'white_concrete')
    fill(x0, 4, z0, x1, 4, z1, 'birch_planks')
    for x in range(x0 - 1, x1 + 2):
        put(x, 4, z0 - 1, 'red_wool' if x % 2 else 'white_wool')
        put(x, 3, z0 - 2, 'red_wool' if x % 2 else 'white_wool')
    put(x0 + 2, 2, z0 + 2, 'melon'); put(x0 + 4, 1, z0 + 3, 'barrel'); put(x0 + 6, 1, z0 + 3, 'smoker')
    put((x0 + x1) // 2, 3, z0 + 2, 'lantern[hanging=true]'); lamp((x0 + x1) // 2, 3, z0 + 2, 2.0, 12)


snack_stand(-70, 4)

# ---------------------------------------------------------------- the festival: a stage, an arch, flags, the contest's field
FIELD = (14, -6, 46, 14)        # x0, z0, x1, z1: the field of the sandcastle contest, a rope of fence round it
fx0, fz0, fx1, fz1 = FIELD
for x in range(fx0, fx1 + 1):
    for z in (fz0, fz1):
        if x % 3 == 0:
            put(x, 1, z, 'oak_fence')
for z in range(fz0, fz1 + 1):
    for x in (fx0, fx1):
        if z % 3 == 0:
            put(x, 1, z, 'oak_fence')
# three plots of smoother sand, a flag of the team's colour at each
for i, (px, colour) in enumerate(((18, 'red'), (28, 'lime'), (38, 'purple'))):
    fill(px, 0, 0, px + 6, 0, 6, 'smooth_sandstone')
    put(px - 1, 1, -1, f'{colour}_carpet')      # a small coloured mat marks the team's plot (the flags over it hung in every close shot)
    put(px + 6, 1, 6, 'oak_fence')
# buckets and spades: a few blocks of sandstone by each plot (the castles are built in the shots)
for px in (18, 28, 38):
    put(px + 7, 1, 1, 'sandstone')

# the stage south of the field, facing north to the field and the sea
SX, SZ = 22, 20
fill(SX, 0, SZ, SX + 16, 1, SZ + 6, 'smooth_quartz')
fill(SX + 1, 2, SZ + 6, SX + 15, 2, SZ + 6, 'red_carpet')
fill(SX + 4, 2, SZ + 1, SX + 12, 2, SZ + 4, 'red_carpet')
# the arch over the stage: two pillars and a beam in stripes, lanterns on it
for x in (SX, SX + 16):
    fill(x, 2, SZ + 6, x, 8, SZ + 6, 'white_concrete')
for x in range(SX, SX + 17):
    put(x, 9, SZ + 6, 'yellow_concrete' if x % 2 else 'light_blue_concrete')
    put(x, 8, SZ + 6, 'white_concrete')
for x in (SX + 3, SX + 8, SX + 13):
    put(x, 7, SZ + 5, 'lantern[hanging=true]'); lamp(x, 7, SZ + 5, 1.8, 14)
# strings of flags from the arch to two poles by the field
for x in (SX - 6, SX + 22):
    fill(x, 1, SZ - 2, x, 7, SZ - 2, 'oak_fence')
FLAG_COLOURS = ['red', 'yellow', 'lime', 'light_blue', 'pink', 'orange']
for i, x in enumerate(range(SX - 5, SX)):
    put(x, 7, SZ - 2 + (i * 8) // 5, f'{FLAG_COLOURS[i % 6]}_wool')
for i, x in enumerate(range(SX + 17, SX + 22)):
    put(x, 7, SZ + 6 - (i * 8) // 5, f'{FLAG_COLOURS[(i + 2) % 6]}_wool')
# the prize on a pedestal: a chest of emeralds and a gold block for the golden spade
put(SX + 8, 2, SZ + 2, 'emerald_block'); put(SX + 7, 2, SZ + 2, 'gold_block'); put(SX + 9, 2, SZ + 2, 'emerald_block')
# benches for the crowd on both sides of the field
for x0 in (6, 50):
    for z in (0, 4, 8):
        fill(x0, 1, z, x0 + 3, 1, z, 'spruce_slab')

# ---------------------------------------------------------------- the woods on the hills behind, and grass at the edge
steps.append({'forest': {'area': [-W, 40, W, 160], 'chance': 0.05, 'seed': 21, 'kinds': ['spruce', 'spruce', 'oak'], 'gap': 3}})
steps.append({'scatter': {'area': [-W, 36, W, 160], 'blocks': ['short_grass', 'short_grass', 'dandelion', 'poppy'], 'chance': 0.06, 'seed': 13}})
# dune grass on the sand towards the woods
steps.append({'scatter': {'area': [-W, 24, W, 30], 'blocks': ['short_grass', 'dead_bush'], 'chance': 0.05, 'seed': 17, 'on': 'sand'}})

PROPS = {}
exec(open(os.path.join(HERE, 'beach-props.py'), encoding='utf-8').read())
scene = {
    'id': 'beach',
    'props': PROPS,
    'clouds': {'y': 44, 'area': [-300, -360, 300, 120], 'seed': 11, 'count': 60},
    'lights': lights,
    'steps': steps,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(scene, f, separators=(',', ':'))
print(f'beach: {len(steps)} steps, {len(lights)} lamps -> {os.path.relpath(OUT)}')
