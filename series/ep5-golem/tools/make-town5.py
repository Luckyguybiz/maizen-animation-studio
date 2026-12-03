"""The world of video 5 (the iron golem): episode 1's town (series/world/town.json) with its east rebuilt for the script's
places (README «Места», the map at the head of script/a1.txt; the script's studs over 2.5 are the blocks here):

- everything of the town at x >= 38 blocks is taken away (the houses east of the elder's, x 45..113);
- the east wall along x 36 (90 studs) from z -26 to 26, five blocks high, the gate on the street (z -2..2) under a lintel;
- outside: the old golem's place by the wall (39, 3), the old smithy shed x 41..47, z -6..-1 (a roof on posts, a back
  wall; its anvil, cauldron and jukebox are props of the scenes), the forest road on along z 0 to x 132;
- the scouts' hill round (56, -24), four blocks high; the poppy field round (88, -12) with a piece of mossy wall;
- the pillagers' outpost round (120, 0): the tower (124, -4) with its banner, a fence round the yard, the pit (110, 2)
  three blocks deep (the fire and the high chair are props of the scenes);
- the hills at the rim start further out (140 instead of 116), so the outpost stands on the flat; trees grow east of the
  wall too, off the road and the places.

Its props (the things of the scenes, `prop NAME x,y,z yaw scale`; their size is the stager's PROP_SCALE) are the
game's items and blocks. Run again after a change; the library is built from the output:

    python series/ep5-golem/tools/make-town5.py      -> series/ep5-golem/world/town5.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
BASE = os.path.join(EP, '..', 'world', 'town.json')
FOREST = os.path.join(EP, '..', 'ep3-wolves', 'world', 'forest.json')
OUT = os.path.join(EP, 'world', 'town5.json')
EAST = 38          # blocks: the town's things at this x and east of it go


def box(x0, y0, z0, x1, y1, z1, block):
    return [[x, y, z, block] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


def fill(x0, y0, z0, x1, y1, z1, block):
    return {'fill': [x0, y0, z0, x1, y1, z1], 'block': block}


def setb(x, y, z, block):
    return {'set': [x, y, z], 'block': block}


world = json.load(open(BASE, encoding='utf-8'))
steps = []
for s in world['steps']:
    if 'set' in s:
        if s['set'][0] >= EAST:
            continue
    elif 'fill' in s:
        x0, y0, z0, x1, y1, z1 = s['fill']
        if min(x0, x1) >= EAST:
            continue
        if max(x0, x1) >= EAST:
            s = {**s, 'fill': [min(x0, x1), y0, z0, EAST - 1, y1, z1]}
    elif 'path' in s:
        if all(p[0] >= EAST for p in s['path']['points']):
            continue
    elif 'tree' in s:
        if s['tree'][0] >= EAST:
            continue
    elif 'scatter' in s:
        a = s['scatter']['area']
        if a[0] >= EAST:
            continue
    elif 'ground' in s:
        s = {'ground': {**s['ground'], 'area': [-170, -170, 170, 170], 'hills': {**s['ground']['hills'], 'from': 140}}}
    elif 'forest' in s:
        f = s['forest']
        avoid = [r for r in f['avoid'] if r[0] < EAST - 2]
        avoid += [
            [-121, -5, 160, 5],          # the street and the forest road
            [34, -30, 50, 30],           # the wall, the gate, the old golem's place, the smithy
            [46, -34, 66, -14],          # the scouts' hill
            [80, -20, 96, -4],           # the poppy field
            [104, -14, 136, 12],         # the outpost and the pit
        ]
        s = {'forest': {**f, 'area': [f['area'][0], f['area'][1], 150, f['area'][3]], 'avoid': avoid}}
    steps.append(s)

new = []
# the east wall and the gate
new.append(fill(36, 1, -26, 36, 5, 26, 'stone_bricks'))
new.append(fill(36, 1, -2, 36, 4, 2, 'air'))
new.append(fill(36, 6, -26, 36, 6, 26, 'stone_brick_slab[type=bottom]'))
for z in range(-26, 27, 6):
    new.append(fill(35, 1, z, 37, 6, z, 'cobblestone'))
new.append(fill(35, 5, -3, 37, 6, 3, 'cobblestone'))
new.append(fill(35, 1, -3, 37, 4, -3, 'cobblestone'))
new.append(fill(35, 1, 3, 37, 4, 3, 'cobblestone'))
new.append(setb(35, 4, -3, 'lantern'))
new.append(setb(35, 4, 3, 'lantern'))
# the road east (the street goes on through the gate)
new.append({'path': {'points': [[EAST - 1, 0], [132, 0]], 'width': 5}})
# the old golem's place by the wall: a patch of coarse dirt and moss on the wall (no vine in the engine)
new.append(fill(38, 0, 3, 40, 0, 5, 'coarse_dirt'))
for y in (2, 3, 4):
    new.append(setb(36, y, 4, 'mossy_stone_bricks'))
# the old smithy shed x 41..47, z -6..-1: posts, a back wall, a slab roof; a chimney of cobblestone
for x, z in ((41, -6), (47, -6), (41, -1), (47, -1)):
    new.append(fill(x, 1, z, x, 4, z, 'spruce_log'))
new.append(fill(42, 1, -6, 46, 3, -6, 'cobblestone'))
new.append(fill(41, 5, -7, 47, 5, 0, 'spruce_slab[type=bottom]'))
new.append(fill(46, 4, -7, 46, 7, -7, 'cobblestone'))
new.append(fill(41, 0, -6, 47, 0, -1, 'gravel'))
# the scouts' hill round (56, -24): rings of grass, four high
for h, r in ((1, 8), (2, 6), (3, 4), (4, 2)):
    for x in range(56 - r, 56 + r + 1):
        for z in range(-24 - r, -24 + r + 1):
            if (x - 56) ** 2 + (z + 24) ** 2 <= r * r + r:
                new.append(setb(x, h - 1, z, 'dirt'))
                new.append(setb(x, h, z, 'grass_block'))
# the poppy field round (88, -12) and its piece of old wall
for x in range(82, 95):
    for z in range(-18, -5):
        if (x * 7 + z * 13) % 3 != 0 and (x - 88) ** 2 + (z + 12) ** 2 <= 40:
            new.append(setb(x, 1, z, 'poppy'))
new.append(fill(91, 1, -16, 94, 2, -16, 'mossy_cobblestone'))
new.append(setb(92, 3, -16, 'mossy_cobblestone'))
new.append(setb(94, 1, -15, 'cobblestone'))
# the pillagers' outpost round (120, 0): the tower, the yard fence (open to the road), the pit
new.append(fill(122, 1, -6, 126, 10, -2, 'dark_oak_planks'))
new.append(fill(123, 1, -5, 125, 10, -3, 'air'))
new.append(fill(122, 1, -6, 122, 10, -6, 'dark_oak_log'))
new.append(fill(126, 1, -6, 126, 10, -6, 'dark_oak_log'))
new.append(fill(122, 1, -2, 122, 10, -2, 'dark_oak_log'))
new.append(fill(126, 1, -2, 126, 10, -2, 'dark_oak_log'))
new.append(fill(124, 1, -2, 124, 2, -2, 'air'))              # its door to the yard
new.append(fill(121, 11, -7, 127, 11, -1, 'dark_oak_slab[type=bottom]'))
new.append(fill(125, 12, -4, 125, 15, -4, 'dark_oak_fence'))
new.append(fill(125, 13, -3, 125, 15, -3, 'white_wool'))      # the banner
new.append(setb(125, 14, -3, 'gray_wool'))
for x in range(112, 131):
    for z in (-9, 9):
        new.append(setb(x, 1, z, 'spruce_fence'))
for z in range(-9, 10):
    if abs(z) > 3:
        new.append(setb(130, 1, z, 'spruce_fence'))
# the pit (110, 2): 4 by 4, three deep (the ground is two blocks of dirt: its walls below that are set), a dirt floor
new.append(fill(108, -3, 0, 111, -3, 3, 'dirt'))
new.append(fill(107, -2, -1, 112, -2, 4, 'dirt'))
new.append(fill(108, -2, 0, 111, 0, 3, 'air'))
steps += new

lights = [l for l in world['lights'] if l['at'][0] < EAST] + [
    {'at': [35, 4, -3], 'color': [255, 196, 120], 'brightness': 1.8, 'range': 14},
    {'at': [35, 4, 3], 'color': [255, 196, 120], 'brightness': 1.8, 'range': 14},
]


def prop(cells, origin=None):
    p = {'cells': cells}
    if origin is not None:
        p['origin'] = origin
    return p


forest = json.load(open(FOREST, encoding='utf-8'))['props']
PROPS = {
    # borrowed from video 3's forest: the basket of hay, the fire, the net, a drop of rain
    'basket': forest['basket'], 'basket_backpack': forest['basket'], 'campfire': forest['campfire'], 'net': forest['net'],
    'raindrop': forest['raindrop'],
    # Mikey's bucket on the fountain's rim
    'bucket': prop([[0, 0, 0, 'cauldron']], [0.5, 0.0, 0.5]),
    # the board with the plan of the new golem: a board on two posts, the plan of iron blocks and a pumpkin on it
    'golem_plan_board': prop([[0, 0, 0, 'oak_fence'], [0, 1, 0, 'oak_fence'], [4, 0, 0, 'oak_fence'], [4, 1, 0, 'oak_fence']]
                             + [[x, y, 0, 'birch_planks'] for x in range(0, 5) for y in (2, 3, 4)]
                             + [[2, 4, -1, 'carved_pumpkin'], [1, 3, -1, 'iron_block'], [2, 3, -1, 'iron_block'], [3, 3, -1, 'iron_block'], [2, 2, -1, 'iron_block']],
                             [2.5, 0.0, 0.5]),
    'iron_block': prop([[0, 0, 0, 'iron_block']], [0.5, 0.0, 0.5]),
    'pumpkin': prop([[0, 0, 0, 'carved_pumpkin']], [0.5, 0.0, 0.5]),
    'cauldron': prop([[0, 0, 0, 'cauldron']], [0.5, 0.0, 0.5]),
    'anvil': prop([[0, 0, 0, 'polished_deepslate']], [0.5, 0.0, 0.5]),
    'jukebox': prop([[0, 0, 0, 'spruce_planks']], [0.5, 0.0, 0.5]),
    'furnace': prop([[0, 0, 0, 'furnace']], [0.5, 0.0, 0.5]),
    # the cart of melons: a bed of planks on two wheels (logs), melons on it
    'melon_cart': prop([[x, 1, z, 'oak_planks'] for x in range(0, 3) for z in (0, 1)]
                       + [[0, 0, -1, 'oak_log[axis=z]'], [2, 0, -1, 'oak_log[axis=z]'], [0, 0, 2, 'oak_log[axis=z]'], [2, 0, 2, 'oak_log[axis=z]']]
                       + [[x, 2, z, 'melon'] for x in range(0, 3) for z in (0, 1) if (x + z) % 2 == 0],
                       [1.5, 0.0, 1.0]),
    'poppy': {'item': 'poppy'},
    'poppy_field': prop([[x, 0, z, 'poppy'] for x in range(0, 5) for z in range(0, 5) if (x + 2 * z) % 3 != 1], [2.5, 0.0, 2.5]),
    # the old sign by the forest road (no copper in the engine: dark planks and moss)
    'old_sign': prop([[1, 0, 0, 'oak_fence'], [1, 1, 0, 'oak_fence'], [0, 2, 0, 'dark_oak_planks'], [1, 2, 0, 'mossy_cobblestone'], [2, 2, 0, 'dark_oak_planks']], [1.5, 0.0, 0.5]),
    # the high chair of the outpost: four legs, a seat, a back
    'high_chair': prop([[0, y, 0, 'spruce_fence'] for y in (0, 1)] + [[1, y, 0, 'spruce_fence'] for y in (0, 1)]
                       + [[0, y, 1, 'spruce_fence'] for y in (0, 1)] + [[1, y, 1, 'spruce_fence'] for y in (0, 1)]
                       + [[0, 2, 0, 'spruce_slab[type=bottom]'], [1, 2, 0, 'spruce_slab[type=bottom]'], [0, 2, 1, 'spruce_slab[type=bottom]'], [1, 2, 1, 'spruce_slab[type=bottom]']]
                       + [[0, 3, 0, 'spruce_planks'], [1, 3, 0, 'spruce_planks']], [1.0, 0.0, 1.0]),
    'key_ring': {'item': 'trial_key'},
    'keys': {'item': 'trial_key'},
    # the leaves over the pit
    'pit_cover': prop(box(0, 0, 0, 3, 0, 3, 'green_carpet'), [2.0, 0.0, 2.0]),
    # the village bell on its post: a post, a beam, the bell of gold under it
    'bell_post': prop([[0, y, 0, 'dark_oak_fence'] for y in range(0, 4)] + [[0, 4, 0, 'dark_oak_planks'], [1, 4, 0, 'dark_oak_planks'], [1, 3, 0, 'gold_block']], [0.5, 0.0, 0.5]),
    # the elder's door (taken off its frame in act 5; no iron door in the engine: a spruce one)
    'iron_door': prop([[0, 0, 0, 'spruce_door[half=lower,facing=south,hinge=left]'], [0, 1, 0, 'spruce_door[half=upper,facing=south,hinge=left]']], [0.5, 0.0, 0.09375]),
    # the haystack the golem swings a pillager into (40, 8): hay blocks, two high
    'haystack': prop(box(0, 0, 0, 2, 1, 2, 'hay_block[axis=y]'), [1.5, 0.0, 1.5]),
    # the sign of JJ's and Papa Iron's house
    'house_sign': prop([[0, 0, 0, 'oak_fence'], [2, 0, 0, 'oak_fence']] + [[x, 1, 0, 'oak_planks'] for x in range(0, 3)], [1.5, 0.0, 0.5]),
    # things in the hands (the game's items)
    'iron_ingot': {'item': 'iron_ingot'}, 'rattle': {'item': 'iron_nugget'}, 'spyglass': {'item': 'blaze_rod'},
    'bucket_item': {'item': 'bucket'}, 'water_bucket': {'item': 'water_bucket'}, 'crossbow': {'item': 'crossbow'},
    'bread': {'item': 'bread'}, 'goat_horn': {'item': 'goat_horn'}, 'iron_hoe': {'item': 'iron_hoe'},
}

world = {**world, 'id': 'town', 'steps': steps, 'lights': lights, 'props': {**world.get('props', {}), **PROPS}}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(world, f, separators=(',', ':'))
print(f'town5: steps {len(steps)} (new {len(new)}), lights {len(lights)}, props {len(world["props"])} -> {os.path.relpath(OUT)}')
