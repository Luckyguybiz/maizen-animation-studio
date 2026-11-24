"""The village of the first video, as a scene of the engine (series/world/village.json): a street of a plains village
with lamp posts, the hero's house (white terracotta in an oak frame), the sister's pink house (cherry wood and white
stone under cherry leaves), the ice-cream shop (grey and blue concrete under a striped awning) and a few village
houses. Built after the reference frames (Takuto, «Dark JJ Sister Is Marrying JJ?!»): 0:00-0:47 the pink house, 1:03-2:46
the street, 2:47-4:45 the shop, 4:46-10:00 the hero's house. Our own plan of the place, not a copy of theirs.

    python tools/make-village.py      (from the series folder)

Coordinates are blocks: x east, y up, z south; the ground's top is y = 0, so a house stands from y = 1.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'world', 'village.json')

steps = []
lights = []


def fill(x0, y0, z0, x1, y1, z1, block):
    steps.append({'fill': [min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)], 'block': block})


def put(x, y, z, block):
    steps.append({'set': [x, y, z], 'block': block})


def lamp(x, y, z, brightness=2.2, rng=16, color=(255, 196, 120)):
    lights.append({'at': [x, y, z], 'color': list(color), 'brightness': brightness, 'range': rng})


# ---------------------------------------------------------------- a house of the plains: walls, a frame, a gable roof
def house(x0, z0, x1, z1, *, wall, frame='oak_log', floor='oak_planks', roof='oak', gable='oak_planks', door_x=None, door='oak', door_side='south',
          height=4, windows=(), base=None, inside=None, roof_extra=None):
    """walls from x0..x1, z0..z1 (inclusive) `height` high on a floor at y = 0; logs at the corners and along the top;
    a roof of stairs whose ridge runs along x; a door of two leaves at door_x, door_x + 1 on the south or north wall;
    windows as (side, a, b, y0, y1) of glass panes"""
    top = height + 1
    # the floor and the room
    fill(x0, 0, z0, x1, 0, z1, base or 'cobblestone')
    fill(x0 + 1, 0, z0 + 1, x1 - 1, 0, z1 - 1, floor)
    fill(x0, 1, z0, x1, height, z1, wall)
    fill(x0 + 1, 1, z0 + 1, x1 - 1, height, z1 - 1, 'air')
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        fill(x, 1, z, x, height, z, f'{frame}[axis=y]')
    # the beam round the top and the ceiling
    fill(x0, top, z0, x1, top, z0, f'{frame}[axis=x]'); fill(x0, top, z1, x1, top, z1, f'{frame}[axis=x]')
    fill(x0, top, z0 + 1, x0, top, z1 - 1, f'{frame}[axis=z]'); fill(x1, top, z0 + 1, x1, top, z1 - 1, f'{frame}[axis=z]')
    fill(x0 + 1, top, z0 + 1, x1 - 1, top, z1 - 1, gable)
    # the roof: a step a layer up and in from both long sides, the overhang a block out, the ridge a row of planks
    depth = z1 - z0 + 3
    zn, zs = z0 - 1, z1 + 1
    y = top
    while zn < zs:
        fill(x0 - 1, y, zn, x1 + 1, y, zn, f'{roof}_stairs[facing=south]')
        fill(x0 - 1, y, zs, x1 + 1, y, zs, f'{roof}_stairs[facing=north]')
        # the gable ends under this layer
        if zn + 1 <= zs - 1 and y > top:
            fill(x0, y, zn + 1, x0, y, zs - 1, gable); fill(x1, y, zn + 1, x1, y, zs - 1, gable)
        zn += 1; zs -= 1; y += 1
    if zn == zs:
        fill(x0 - 1, y, zn, x1 + 1, y, zn, f'{roof}_slab')
        fill(x0, y - 1, zn, x1, y - 1, zn, gable)
    if roof_extra:
        roof_extra(x0, z0, x1, z1, top)
    # the door: two leaves, the wall cleared for them
    if door_x is not None:
        zd = z1 if door_side == 'south' else z0
        for i, hinge in ((0, 'left'), (1, 'right')):
            put(door_x + i, 1, zd, f'{door}_door[half=lower,facing={door_side},hinge={hinge}]')
            put(door_x + i, 2, zd, f'{door}_door[half=upper,facing={door_side},hinge={hinge}]')
    for side, a, b, wy0, wy1 in windows:
        axis = 'x' if side in ('north', 'south') else 'z'
        if side == 'south': fill(a, wy0, z1, b, wy1, z1, f'glass_pane[axis={axis}]')
        if side == 'north': fill(a, wy0, z0, b, wy1, z0, f'glass_pane[axis={axis}]')
        if side == 'west': fill(x0, wy0, a, x0, wy1, b, f'glass_pane[axis={axis}]')
        if side == 'east': fill(x1, wy0, a, x1, wy1, b, f'glass_pane[axis={axis}]')
    if inside:
        inside(x0, z0, x1, z1, height)


# ---------------------------------------------------------------- the ground and the street
steps.append({'ground': {'area': [-56, -44, 56, 44], 'hills': {'from': 40, 'height': 6, 'seed': 3}}})
# the street from west to east, a path to each door
steps.append({'path': {'points': [[-50, 0], [50, 0]], 'width': 3}})
steps.append({'path': {'points': [[-17, 0], [-17, -7]], 'width': 2}})
steps.append({'path': {'points': [[20, 0], [20, -7]], 'width': 3}})
steps.append({'path': {'points': [[2, 0], [2, 6]], 'width': 3}})
# lamp posts on both sides of the street, a lantern on each
for i, x in enumerate(range(-44, 45, 11)):
    z = -3 if i % 2 else 3
    fill(x, 1, z, x, 3, z, 'oak_fence')
    put(x, 4, z, 'lantern')
    lamp(x, 4, z, 1.6, 14)

# ---------------------------------------------------------------- the hero's house: white terracotta in an oak frame
def jj_inside(x0, z0, x1, z1, h):
    # a bed in the north-west corner, a table and a bookshelf, a lantern under the ceiling, a carpet
    put(x0 + 1, 1, z0 + 1, 'red_bed[part=head,facing=north]'); put(x0 + 1, 1, z0 + 2, 'red_bed[part=foot,facing=north]')
    put(x1 - 1, 1, z0 + 1, 'bookshelf'); put(x1 - 1, 2, z0 + 1, 'bookshelf'); put(x1 - 2, 1, z0 + 1, 'bookshelf')
    put(x1 - 2, 1, z1 - 2, 'oak_fence'); put(x1 - 2, 2, z1 - 2, 'oak_slab')
    put(x1 - 1, 1, z0 + 3, 'crafting_table'); put(x0 + 1, 1, z1 - 1, 'potted_poppy')
    fill(x0 + 3, 1, z0 + 3, x0 + 5, 1, z0 + 5, 'red_carpet')
    put((x0 + x1) // 2, h, (z0 + z1) // 2, 'lantern[hanging=true]')
    lamp((x0 + x1) // 2, h, (z0 + z1) // 2, 2.6, 18)


house(-22, -16, -13, -8, wall='white_terracotta', door_x=-18, windows=[('south', -21, -20, 2, 3), ('south', -15, -14, 2, 3), ('west', -14, -11, 2, 3), ('east', -14, -11, 2, 3), ('north', -19, -16, 2, 3)],
      inside=jj_inside)

# ---------------------------------------------------------------- the sister's pink house: cherry wood, white stone, blossom
def pink_inside(x0, z0, x1, z1, h):
    # white walls inside, a pink bed, flowers in pots, a bookshelf, lanterns, a sofa of pink stairs
    fill(x0 + 1, 1, z0 + 1, x1 - 1, 1, z0 + 1, 'calcite')
    put(x0 + 1, 1, z0 + 2, 'pink_bed[part=head,facing=north]'); put(x0 + 1, 1, z0 + 3, 'pink_bed[part=foot,facing=north]')
    for x in (x0 + 4, x0 + 6, x1 - 3): put(x, 2, z0 + 1, 'potted_pink_tulip')
    put(x1 - 1, 1, z0 + 2, 'bookshelf'); put(x1 - 1, 2, z0 + 2, 'bookshelf')
    fill(x1 - 1, 1, z1 - 4, x1 - 1, 1, z1 - 2, 'cherry_stairs[facing=east]')
    fill(x0 + 3, 1, z0 + 5, x0 + 6, 1, z0 + 7, 'pink_carpet')
    for x in (x0 + 3, x1 - 3):
        put(x, h, (z0 + z1) // 2, 'lantern[hanging=true]'); lamp(x, h, (z0 + z1) // 2, 2.4, 16)


def blossom(x0, z0, x1, z1, top):
    # cherry leaves lie along the ridge and spill over the roof's ends
    mid = (z0 + z1) // 2
    for x in range(x0 - 1, x1 + 2):
        for dz in (-1, 0, 1):
            # on the ridge (the top layer of the roof) and the two steps under it, not over them
            ridge = top + (z1 - z0 + 3) // 2
            if (x + dz) % 3 != 0: put(x, ridge - abs(dz), mid + dz, 'cherry_leaves')


house(14, -18, 26, -8, wall='cherry_planks', frame='stripped_cherry_log', floor='smooth_quartz', roof='cherry', gable='cherry_planks', base='polished_diorite', door_x=19, door='cherry',
      windows=[('south', 16, 17, 2, 3), ('south', 23, 24, 2, 3), ('west', -15, -11, 2, 3), ('east', -15, -11, 2, 3)], inside=pink_inside, roof_extra=blossom, height=5)
# white stone pillars beside the door and at the corners, an arch over the door, a step of quartz before it
for x in (18, 21):
    fill(x, 1, -7, x, 4, -7, 'diorite')
fill(18, 5, -7, 21, 5, -7, 'smooth_quartz_slab')
fill(17, 0, -7, 22, 0, -6, 'smooth_quartz')
for x, z in ((13, -19), (27, -19), (13, -7), (27, -7)):
    fill(x, 1, z, x, 5, z, 'diorite')
# cherry trees beside it
for tx, tz in ((10, -14), (31, -12), (28, -24)):
    fill(tx, 1, tz, tx, 4, tz, 'cherry_log[axis=y]')
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            for dy in (4, 5, 6):
                if abs(dx) + abs(dz) + (dy - 5) * 2 <= 3 and not (dx == 0 and dz == 0 and dy < 5):
                    put(tx + dx, dy, tz + dz, 'cherry_leaves')
steps.append({'scatter': {'area': [8, -26, 34, -4], 'blocks': ['pink_tulip', 'allium', 'oxeye_daisy'], 'chance': 0.06, 'seed': 11}})

# ---------------------------------------------------------------- the ice-cream shop: grey and blue concrete, a striped awning
def shop_inside(x0, z0, x1, z1, h):
    # a blue wall at the back, a white counter across the room, a floor of blue and white squares
    fill(x0 + 1, 1, z1 - 1, x1 - 1, h, z1 - 1, 'light_blue_concrete')
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            put(x, 0, z, 'white_concrete' if (x + z) % 2 else 'light_blue_concrete')
    fill(x0 + 2, 1, z1 - 3, x1 - 2, 1, z1 - 3, 'white_concrete')
    fill(x0 + 2, 2, z1 - 3, x1 - 2, 2, z1 - 3, 'smooth_quartz_slab')
    for x in (x0 + 2, (x0 + x1) // 2, x1 - 2):
        put(x, h, (z0 + z1) // 2, 'lantern[hanging=true]'); lamp(x, h, (z0 + z1) // 2, 2.6, 16)


house(-4, 7, 8, 16, wall='light_gray_concrete', frame='stripped_oak_log', floor='white_concrete', roof='smooth_quartz', gable='white_concrete', base='smooth_stone', door_x=1, door='dark_oak', door_side='north',
      windows=[('north', -2, -1, 2, 3), ('north', 5, 6, 2, 3)], inside=shop_inside)
# the awning over the front: stripes of yellow and white
for x in range(-5, 10):
    put(x, 5, 6, ('yellow_wool' if x % 2 else 'white_wool'))
fill(-5, 5, 5, 9, 5, 5, 'air')
for x in range(-5, 10):
    put(x, 5, 5, 'yellow_concrete' if x % 2 else 'white_concrete')

# ---------------------------------------------------------------- village houses and life
house(-40, -16, -31, -8, wall='oak_planks', door_x=-36, windows=[('south', -39, -38, 2, 3), ('south', -33, -32, 2, 3)])
house(-30, 7, -21, 15, wall='oak_planks', door_x=-26, door_side='north', windows=[('north', -29, -28, 2, 3), ('north', -23, -22, 2, 3)])
house(20, 7, 30, 15, wall='cobblestone', frame='oak_log', door_x=24, door_side='north', windows=[('north', 22, 23, 2, 3), ('north', 27, 28, 2, 3)])
house(36, -16, 45, -8, wall='oak_planks', door_x=40, windows=[('south', 37, 38, 2, 3), ('south', 43, 44, 2, 3)])
for tx, tz in ((-8, -12), (-46, 10), (40, 22), (-10, 24), (12, 26)):
    steps.append({'tree': [tx, 1, tz], 'height': 5, 'seed': tx * 7 + tz})
for x, z in ((-11, 4), (11, -4), (-33, -4), (33, 4)):
    put(x, 1, z, 'hay_block')
put(-12, 1, 4, 'composter'); put(14, 1, 5, 'barrel')
steps.append({'scatter': {'area': [-56, -44, 56, 44], 'blocks': ['short_grass', 'short_grass', 'dandelion', 'poppy', 'cornflower'], 'chance': 0.05, 'seed': 5}})

scene = {
    'id': 'village',
    'clouds': {'y': 34, 'area': [-90, -90, 90, 30], 'seed': 7, 'count': 22},
    'lights': lights,
    'steps': steps,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(scene, f, separators=(',', ':'))
print(f'village: {len(steps)} steps, {len(lights)} lamps -> {os.path.relpath(OUT)}')
