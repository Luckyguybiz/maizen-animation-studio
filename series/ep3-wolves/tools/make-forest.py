"""The world of the third video, «forest», to the map of the script (script/a1.txt, the README's «Места»): one scene of
blocks for cli-blocky, written to series/ep3-wolves/world/forest.json with the video's props (wolf_props.py) and its
game items. The script counts in studs (a block is 2.5); this file counts in blocks, x east, z south, the ground's
top at y = 0 (a block at y = k stands on y = k - 1).

    python series/ep3-wolves/tools/make-forest.py

The river is light blue glass over blue concrete, flush with the banks (the engine has no water yet; the beach's sea is
made the same way). The rails are gravel with spruce sleepers and grey carpet strips (no rails block yet).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from wolf_props import PROPS  # noqa: E402

EP = os.path.dirname(HERE)
OUT = os.path.join(EP, 'world', 'forest.json')
S = 2.5   # studs a block

steps = []
lights = []


def b(v):
    """studs to the block they fall in"""
    return math.floor(v / S)


def fill(x0, y0, z0, x1, y1, z1, block):
    steps.append({'fill': [min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)], 'block': block})


def put(x, y, z, block):
    steps.append({'set': [x, y, z], 'block': block})


def light(x, y, z, color=(255, 190, 110), brightness=1.2, rng=12):
    lights.append({'at': [x, y, z], 'color': list(color), 'brightness': brightness, 'range': rng})


AVOID = []   # rectangles [x0, z0, x1, z1] the forest keeps free


def keep(x0, z0, x1, z1):
    AVOID.append([min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1)])


SCATTER = []   # flowers and grass, written last, outside the places


def scatter(area, blocks, chance, seed):
    SCATTER.append((area, blocks, chance, seed))


def scatter_steps():
    """the scatters row by row, each row cut round the places: no flower or tuft where the heroes act (a daisy as tall
    as a baby filled the low lenses of the picnic, s18); the same cells as one scatter would give outside them"""
    out = []
    for (x0, z0, x1, z1), blocks, chance, seed in SCATTER:
        for z in range(z0, z1 + 1):
            cuts = sorted((a[0], a[2]) for a in AVOID if a[1] <= z <= a[3] and a[2] >= x0 and a[0] <= x1)
            x = x0
            for c0, c1 in cuts:
                if c0 > x:
                    out.append({'scatter': {'area': [x, z, min(c0 - 1, x1), z], 'blocks': blocks, 'chance': chance, 'seed': seed}})
                x = max(x, c1 + 1)
            if x <= x1:
                out.append({'scatter': {'area': [x, z, x1, z], 'blocks': blocks, 'chance': chance, 'seed': seed}})
    return out


# ---------------------------------------------------------------- the ground
steps.append({'ground': {'area': [-90, -70, 100, 90], 'block': 'grass_block', 'under': 'dirt', 'depth': 3, 'hills': {'from': 78, 'height': 10, 'seed': 31}}})

# ---------------------------------------------------------------- the river (x 0..12 studs: blocks 0..4), north to south
RIVER = (0, 4)


def water(x0, z0, x1, z1):
    """the water flush with the banks: flat light blue with a few lighter and darker cells (glass over concrete showed
    the grid of its frames on the screen)"""
    fill(x0, -2, z0, x1, -1, z1, 'blue_concrete')
    fill(x0, 0, z0, x1, 0, z1, 'light_blue_concrete')
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for z in range(min(z0, z1), max(z0, z1) + 1):
            k = (x * 7 + z * 13) % 11
            if k == 0:
                put(x, 0, z, 'light_blue_wool')
            elif k == 5:
                put(x, 0, z, 'cyan_concrete' if (x + z) % 2 else 'light_blue_wool')


water(RIVER[0], -60, RIVER[1], 70)
fill(RIVER[0] - 1, -1, -60, RIVER[0] - 1, -1, 70, 'sand')        # sandy edges under the banks
fill(RIVER[1] + 1, -1, -60, RIVER[1] + 1, -1, 70, 'sand')
keep(-3, -62, 7, 72)
# the reeds where the basket lands (22,105 studs): a shallow bay off the east bank, ferns and grass round it
water(5, 39, 11, 44)
keep(5, 37, 14, 47)
# (no ferns round the reeds' bay: they stood in front of the first shot of the film, s01)
# a little fall: a ledge of stone across the river at z 32 (80 studs), white foam under it
fill(RIVER[0], 0, 32, RIVER[1], 0, 32, 'cobblestone')
fill(RIVER[0], 0, 33, RIVER[1], 0, 33, 'white_concrete')
# the log bridge (6,90 studs) downstream
fill(-1, 1, 36, 6, 1, 36, 'oak_log[axis=x]')

# ---------------------------------------------------------------- the village on the west bank
# As the reference has it (7QB-CExQWv8): bright, clean houses of oak planks on a footing of stone bricks, big windows,
# pitched roofs, light paved walks, oak fences and lamps, flowers by the houses; nothing that pulls the eye.


def house(x0, z0, x1, z1, wall='oak_planks', inner=None, roof='spruce', door=None, windows=(), floor='oak_planks', h=3):
    """walls h high on a stone footing, a floor, a pitched roof along x (gables at the west and east ends)"""
    fill(x0, 0, z0, x1, 0, z1, floor)
    for y in range(1, h + 1):
        block = 'stone_bricks' if y == 1 else wall
        fill(x0, y, z0, x1, y, z0, block); fill(x0, y, z1, x1, y, z1, block)
        fill(x0, y, z0, x0, y, z1, block); fill(x1, y, z0, x1, y, z1, block)
    for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        fill(x, 1, z, x, h, z, 'oak_log')
    depth = z1 - z0 + 2
    half = depth // 2
    for k in range(half + 1):
        y = h + 1 + k
        zn, zs = z0 - 1 + k, z1 + 1 - k
        if zn >= zs:
            fill(x0 - 1, y, zn, x1 + 1, y, zn, f'{roof}_slab'); break
        fill(x0 - 1, y, zn, x1 + 1, y, zn, f'{roof}_stairs[facing=south]')
        fill(x0 - 1, y, zs, x1 + 1, y, zs, f'{roof}_stairs[facing=north]')
        if zn + 1 <= zs - 1:
            fill(x0, y, zn + 1, x0, y, zs - 1, wall); fill(x1, y, zn + 1, x1, y, zs - 1, wall)   # the gables
    if door:
        dx, dz = door
        fill(dx, 1, dz, dx + 1, 2, dz, 'air')
    for wx, wz, wy, w in windows:
        if wz in (z0, z1):
            fill(wx, wy, wz, wx + w - 1, wy, wz, 'glass')
        else:
            fill(wx, wy, wz, wx, wy, wz + w - 1, 'glass')


# the road along z 15 studs (block 6): light paving, from Dad's yard to the old bridge
steps.append({'path': {'points': [[-46, 6], [-20, 6], [-2, 6]], 'width': 3, 'block': 'smooth_stone'}})
for x in (-46, -19, -10):                                         # lamps along the road's north edge (none before Dad's door
                                                                  # and the farewell's spot, -92..-64 studs: a post went through LUNA, s44)
    fill(x, 1, 4, x, 2, 4, 'oak_fence'); put(x, 3, 4, 'lantern')
keep(-48, 3, -1, 9)
# Dad's house: the room x -100..-80, z -10..5 studs (blocks -41..-32, -5..2); the door in the south wall (-92..-88 studs)
CX0, CX1, CZ0, CZ1 = -41, -32, -5, 2
house(CX0, CZ0, CX1, CZ1, wall='oak_planks', door=(-37, CZ1), floor='oak_planks',
      windows=((-37, CZ0, 2, 3), (-40, CZ1, 2, 2), (-34, CZ1, 2, 2), (CX0, -3, 2, 3), (CX1, -3, 2, 3)))
fill(-37, 2, CZ0, -35, 2, CZ0, 'glass')                           # JJ's window to the hill (x -90 studs), wide
put(-40, 1, -4, 'red_bed[part=head,facing=north]'); put(-40, 1, -3, 'red_bed[part=foot,facing=north]')   # JJ's bed (-97,-7 studs)
put(-40, 1, 0, 'bookshelf'); put(-40, 1, 1, 'crafting_table'); put(-33, 1, 1, 'barrel')   # the east side stays free: JJ walks there (s02)
fill(-37, 0, -2, -35, 0, 0, 'light_blue_carpet' if False else 'oak_planks')
fill(-37, 1, -2, -35, 1, 0, 'light_blue_carpet')                  # a rug in the middle of the room
put(-33, 3, -2, 'lantern') if False else None
light(-36, 3, -2, (255, 214, 160), 1.2, 14)
keep(CX0 - 2, CZ0 - 2, CX1 + 2, CZ1 + 1)
# the yard z 5..25 studs (blocks 2..10): the fire pit (-90,16), the bench (-84,10), the notice board (-74,12)
keep(-44, 2, -26, 12)
fill(-37, 0, 6, -36, 0, 7, 'cobblestone')                         # the fire pit's stones (the fire is a prop)
# (no bench in the yard: the farewell stands round its spot and it stood before the baby in half the shots, s44)
# (the notice board is the script's prop poster_lost: a board of the world there put Dad between its posts, s10)
# (no fence round the yard: its posts, single without the game's joins, stood before every lens from the south, s46)
for x in (-40, -39, -33):                                         # flowers by the house
    put(x, 1, 3, 'poppy' if x % 2 else 'dandelion')
# two more houses of the village north of the road, and the umbrella stall (-45,21 studs) south of it
house(-30, -8, -23, -2, wall='birch_planks', roof='dark_oak', door=(-27, -2), windows=((-29, -2, 1, 2), (-24, -2, 1, 2)))   # (3 blocks west: the pack leaves the farewell by -52,-6 studs and went into its wall, s44)
house(-16, -7, -9, -2, wall='oak_planks', roof='spruce', door=(-13, -2), windows=((-15, -2, 1, 2), (-10, -2, 1, 2)))
keep(-32, -11, -7, 2)
for x in (-28, -25, -14, -11):
    put(x, 1, -1, 'poppy' if x % 2 else 'oxeye_daisy')
SX, SZ = -20, 8                                                   # the stall south of the road, 5 by 5 blocks, the vendor (-45,21 studs) under its front edge:
for x in (SX, SX + 4):                                            # posts at the corners only, the roof 7.5 studs up (at 5
    for z in (SZ, SZ + 4):                                        # studs it touched the heads and the vendor's lenses saw
        fill(x, 1, z, x, 3, z, 'oak_fence')                       # its underside, s41)
for x in range(SX, SX + 5):
    fill(x, 4, SZ, x, 4, SZ + 4, 'red_wool' if (x - SX) % 2 == 0 else 'white_wool')
keep(SX - 2, SZ - 2, SX + 6, SZ + 6)
# the hill over the village (-60,-40 studs: block -24,-16), its top 7.5 studs up (3 blocks)
for r, y in ((7, 1), (5, 2), (4, 3)):
    for x in range(-24 - r, -23 + r):
        for z in range(-16 - r, -15 + r):
            if (x + 23.5) ** 2 + (z + 15.5) ** 2 <= r * r:
                put(x, y, z, 'grass_block' if y == 3 or (x + 23.5) ** 2 + (z + 15.5) ** 2 > (r - 1.5) ** 2 else 'dirt')
keep(-33, -25, -14, -6)
scatter([-60, -30, -2, 16], ['short_grass', 'dandelion', 'poppy', 'oxeye_daisy'], 0.02, 3)

# ---------------------------------------------------------------- the forest on the east bank
# the den (cave mouth 115,-45 studs; inside x 105..125, z -65..-47: blocks 42..50, -26..-19): a hill of rock between
# Dad's oak (its branch ends at block 37, the wolves lie at 36..38) and the moon rock (from block 55), with a wide, high
# hollow open to the south: the first den's hollow was 4 blocks deep and 4 high, and its lenses went into the stone (s11)
HX0, HX1, HZ0, HZ1 = 40, 54, -38, -21
for x in range(HX0, HX1 + 1):
    for z in range(HZ0, HZ1 + 1):
        edge = min(x - HX0, HX1 - x, z - HZ0, HZ1 - z)
        top = min(10, 4 + 2 * edge)
        for y in range(1, top + 1):
            put(x, y, z, 'grass_block' if y == top else ('stone' if (x * 3 + y + z) % 7 else 'andesite'))
fill(42, 1, -33, 52, 6, HZ1, 'air')                                 # the hollow (11 by 13 blocks, 15 studs high), open in front
fill(42, 0, -33, 52, 0, HZ1, 'dirt')                                # its floor
light(46, 5, -29, (255, 180, 110), 1.0, 18); light(46, 5, -24, (255, 200, 140), 0.8, 16)
keep(HX0 - 1, HZ0 - 2, HX1 + 2, -10)                                # and the clearing before it (115,-35 studs)
# the moon rock (150,-70 studs: block 60,-28), its top 3 blocks up
for x in range(55, 64):
    for z in range(-32, -22):
        edge = x in (55, 63) or z in (-32, -23)
        top = 2 if edge else 3
        for y in range(1, top + 1):
            put(x, y, z, 'grass_block' if y == top else 'stone')
keep(52, -34, 66, -20)
# the pond (70,-20 studs: block 28,-8), the lily pad at 68,-18 and Rocky beside it
for x in range(24, 33):
    for z in range(-12, -4):
        if (x - 28) ** 2 / 16 + (z + 8) ** 2 / 9 <= 1:
            put(x, 0, z, 'light_blue_wool' if (x * 7 + z * 13) % 9 == 0 else 'light_blue_concrete'); put(x, -1, z, 'blue_concrete')
put(31, 1, -11, 'mossy_cobblestone')
keep(21, -14, 35, -2)
# the meadow (45,-55 studs: block 18,-22): open grass and flowers
scatter([4, -36, 36, -8], ['dandelion', 'poppy', 'oxeye_daisy', 'short_grass'], 0.035, 11)   # round its edges
keep(8, -32, 32, -12)
# Dad's oak (85,-60 studs): the trunk at blocks 31..32, a thick branch east at y 4 (10 studs) where Dad sits (85 studs)
fill(31, 1, -25, 32, 10, -24, 'oak_log')
fill(33, 4, -24, 37, 4, -24, 'oak_log[axis=x]')
# the crown high over the branch (Dad's head is at 6 blocks): a lens round him stays out of the leaves (s26, s31, s32)
for x in range(25, 40):
    for z in range(-31, -17):
        for y in range(9, 14):
            d = ((x - 32) / 7) ** 2 + ((z + 24) / 6) ** 2 + ((y - 11) / 2.4) ** 2
            if d <= 1 and not (31 <= x <= 32 and -25 <= z <= -24 and y <= 10):
                put(x, y, z, 'oak_leaves')
keep(25, -31, 40, -17)
# the trap glade (104,-24 studs: block 41,-10), the hollow log's place (90,-8), the big mushroom's (95,2)
keep(33, -14, 47, 4)
steps.append({'path': {'points': [[38, -17], [40, -6], [44, 2], [46, 12], [50, 16]], 'width': 2, 'block': 'dirt_path'}})   # the cart's way to the camp
keep(36, -18, 52, 18)
# the hunters' camp (x 115..150, z 40..70 studs: blocks 46..60, 16..28): the tent (120,62)
for x in range(49, 56):
    for z in range(18, 25):
        if 4 <= (x - 52) ** 2 + (z - 22) ** 2 <= 12:
            put(x, 0, z, 'dirt_path')
for k, y in enumerate((1, 2, 3)):
    fill(43 + k, y, 25, 46 - k, y, 28, 'white_wool')
fill(44, 1, 28, 45, 2, 28, 'air')
fill(52, 1, 18, 52, 1, 18, 'spruce_log'); fill(55, 1, 25, 56, 1, 25, 'spruce_log[axis=x]')          # seats by the fire
light(52, 2, 22, (255, 150, 70), 1.4, 16)
keep(44, 14, 62, 30)
# the station: rails along z 15 studs (block 6) from x 150 (block 60) west to the broken bridge (x 14: block 5);
# the platform x 120..150, z 20..26 (blocks 48..60, 8..10), the switch lever (100,19), a siding south to the hay (100,45)
for x in range(5, 66):                                              # (flush with the ground: heroes cross the rails)
    fill(x, 0, 5, x, 0, 7, 'oak_planks' if x % 2 == 0 else 'gravel')
    put(x, 0, 5, 'light_gray_concrete'); put(x, 0, 7, 'light_gray_concrete')
for z in range(8, 19):                                               # the siding at x 40
    fill(39, 0, z, 41, 0, z, 'oak_planks' if z % 2 == 0 else 'gravel')
    put(39, 0, z, 'light_gray_concrete'); put(41, 0, z, 'light_gray_concrete')
fill(38, 1, 18, 42, 1, 20, 'hay_block'); fill(38, 2, 20, 42, 2, 20, 'hay_block'); put(40, 3, 20, 'hay_block')   # (Dad lands in its front row waist-deep: two blocks high it hid him whole, s36)
put(40, 1, 7, 'oak_fence'); put(40, 2, 7, 'red_wool')            # the lever, at the script's spot (100,19 studs): at 105,21 Dad ran through it (s35)
fill(48, 0, 8, 61, 0, 10, 'smooth_stone')                            # the platform
# (no lamp posts on the platform: Dad runs along it and they stood in front of him; the light of the station house)
light(64, 3, 10, (255, 200, 120), 1.0, 12)
fill(63, 1, 8, 68, 3, 12, 'bricks'); fill(64, 1, 9, 67, 3, 11, 'air'); fill(62, 4, 7, 69, 4, 13, 'dark_oak_planks')    # the station house, east of the platform
fill(63, 1, 10, 63, 2, 10, 'air'); fill(63, 2, 8, 63, 2, 8, 'glass')
keep(3, 3, 70, 21)

# ---------------------------------------------------------------- the forest round it all
CLEAR = [[x0 - 6, z0 - 6, x1 + 6, z1 + 6] for x0, z0, x1, z1 in AVOID]
steps.append({'forest': {'area': [8, -60, 95, 75], 'chance': 0.07, 'seed': 21, 'kinds': ['oak', 'birch', 'oak', 'oak'], 'gap': 3, 'avoid': CLEAR}})
steps.append({'forest': {'area': [-85, -65, -4, 75], 'chance': 0.04, 'seed': 22, 'kinds': ['oak', 'birch'], 'gap': 4, 'avoid': CLEAR}})
scatter([8, -60, 95, 75], ['short_grass', 'short_grass', 'dandelion', 'poppy'], 0.025, 5)
steps.extend(scatter_steps())

# ---------------------------------------------------------------- the props: the video's models and the game's items
ITEMS = {
    'torch': {'item': 'torch'}, 'cookie': {'item': 'cookie'}, 'cookie_bag': {'item': 'bundle'}, 'bone': {'item': 'bone'},
    'stick': {'item': 'stick'}, 'steak': {'item': 'cooked_beef'}, 'bowl': {'item': 'mushroom_stew'}, 'letter': {'item': 'paper'},
    'potion': {'item': 'potion'}, 'keys': {'item': 'trial_key'}, 'lily_pad': {'item': 'lily_pad'},
    'baby_shoe': {'item': 'baby_shoe'}, 'drawing': {'item': 'drawing'}, 'wolf_hood': {'item': 'wolf_hood'},
}
props = {**PROPS, **ITEMS}

# no clouds: half the film is at night, and white clouds stood out on its dark sky
world = {'id': 'forest', 'steps': steps, 'lights': lights, 'props': props}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(world, f, separators=(',', ':'))
print(f'forest: {len(steps)} steps, {len(lights)} lights, {len(props)} props -> {os.path.relpath(OUT)}')
