"""The world of the fourth video, «jungle», to the map of the script (script/a1.txt, the README's «Места»), with the town
of the first video beside it: one scene of blocks for cli-blocky, written to series/ep4-pandas/world/jungle.json with the
video's props (panda_props.py) and its game items. The script counts in studs (a block is 2.5); this file counts in
blocks, x east, z south, the ground's top at y = 0 (a block at y = k stands on y = k - 1).

    python series/ep4-pandas/tools/make-jungle.py

The town (series/world/town.json, the first video's) stands 400 blocks (1000 studs) east of the jungle: the scenes in
town (s09, s19, s21-s28, s44) keep the town's own numbers in the script and the stager moves them by TOWN_DX (one
library for the film).

The jungle has no jungle trees, bamboo or water in the engine yet: the trees are trunks of jungle logs with crowns of
oak leaves, the bamboo is sugar cane three to five high, the water is light blue concrete flush with the banks (as the
forest of video 3 and the beach), the waterfall a ledge of stone with white foam under rocks on both banks.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from panda_props import PROPS  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), 'ep3-wolves', 'tools'))
from wolf_props import PROPS as WOLF_PROPS  # noqa: E402  (the rain's drop of video 3)

EP = os.path.dirname(HERE)
SERIES = os.path.dirname(EP)
OUT = os.path.join(EP, 'world', 'jungle.json')
TOWN = os.path.join(SERIES, 'world', 'town.json')
TOWN_DX = 400   # blocks; the stager's TOWN_DX is this times 2.5 studs
S = 2.5
R = random.Random(2026_12_04)

steps, lights = [], []


def b(v):
    """studs to the block they fall in"""
    return math.floor(v / S)


def fill(x0, y0, z0, x1, y1, z1, block):
    steps.append({'fill': [min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)], 'block': block})


def put(x, y, z, block):
    steps.append({'set': [x, y, z], 'block': block})


def light(x, y, z, color=(255, 190, 110), brightness=1.2, rng=12):
    lights.append({'at': [x, y, z], 'color': list(color), 'brightness': brightness, 'range': rng})


AVOID = []   # rectangles [x0, z0, x1, z1] (blocks) the trees and the scatter keep free: the places where the heroes act


def keep(x0, z0, x1, z1):
    AVOID.append([min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1)])


def free(x, z, pad=0):
    return not any(a[0] - pad <= x <= a[2] + pad and a[1] - pad <= z <= a[3] + pad for a in AVOID)


def script_ways():
    """the spots and the ways of the heroes and the creatures in the jungle scenes of the script (studs -> blocks): every
    spot a hero stands on and every leg of a walk is kept free of bamboo, trees and rocks, with a block and a half round
    it (the pandas walked through the grove's canes, s13, s17)"""
    town = {'s09', 's19', 's21', 's22', 's23', 's24', 's25', 's26', 's27', 's28', 's44'}
    pts, legs = [], []
    for f in sorted(os.listdir(os.path.join(EP, 'script'))):
        if not (f.startswith('a') and f.endswith('.txt')):
            continue
        scene, last = None, {}
        for raw in open(os.path.join(EP, 'script', f), encoding='utf-8'):
            line = raw.split(' #')[0].strip()
            if line.startswith('==='):
                scene, last = line[3:].split('|')[0].strip(), {}
                continue
            if not scene or scene in town or line.startswith('#'):
                continue
            head, *clauses = [c.strip() for c in line.split('|')]
            tok = head.split()
            if tok and tok[0] == 'put' and len(tok) > 2 and tok[2] != 'off':
                x, z = [float(v) for v in tok[2].split(',')[:2]]
                last[tok[1]] = (x, z); pts.append((x, z))
            if tok and tok[0] == 'prop' and len(tok) > 2:
                x, _, z = [float(v) for v in tok[2].split(',')[:3]]; pts.append((x, z))
            for c in clauses:
                for part in c.split(';'):
                    w = part.split()
                    if len(w) > 2 and w[1] == 'walk':
                        way = [last.get(w[0])] + [tuple(float(v) for v in q.split(',')[:2]) for q in w[2:] if ',' in q]
                        way = [p for p in way if p]
                        legs += list(zip(way, way[1:])); pts += way
                        if way: last[w[0]] = way[-1]
                    elif len(w) > 1 and w[0] == 'set':
                        for q in w[2:]:
                            if q.startswith('at='):
                                x, z = [float(v) for v in q[3:].split(',')[:2]]; last[w[1]] = (x, z); pts.append((x, z))
    for (x, z) in pts:
        keep(b(x) - 1, b(z) - 1, b(x) + 1, b(z) + 1)
    for (a, c) in legs:
        n = max(1, int(math.hypot(c[0] - a[0], c[1] - a[1]) / 1.5))
        for i in range(n + 1):
            x, z = a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n
            keep(b(x) - 1, b(z) - 1, b(x) + 1, b(z) + 1)
    return len(pts), len(legs)


def water(x0, z0, x1, z1, deep=2):
    """water flush with the banks: flat light blue with a few lighter and darker cells"""
    fill(x0, -deep, z0, x1, -1, z1, 'blue_concrete')
    fill(x0, 0, z0, x1, 0, z1, 'light_blue_concrete')
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for z in range(min(z0, z1), max(z0, z1) + 1):
            k = (x * 7 + z * 13) % 11
            if k == 0:
                put(x, 0, z, 'light_blue_wool')
            elif k == 5:
                put(x, 0, z, 'cyan_concrete' if (x + z) % 2 else 'light_blue_wool')


def rock(cx, cz, r, h, block='stone'):
    """a round rock r blocks across at the foot, h high, mossy on top"""
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            d = math.hypot(x - cx, z - cz)
            if d > r + 0.3:
                continue
            top = max(1, round(h * (1 - (d / (r + 1)) ** 2)))
            for y in range(1, top + 1):
                put(x, y, z, 'moss_block' if y == top and top > 1 else (block if (x + y + z) % 5 else 'andesite'))


def jungle_tree(x, z, h=None):
    """a tall trunk of jungle log and a wide, flat crown of leaves with a lower tuft (the game's jungle tree, small)"""
    h = h or R.randint(7, 10)
    fill(x, 1, z, x, h, z, 'jungle_log')   # (the engine's jungle wood, a4e3acac; it was spruce before)
    for y, r in ((h - 1, 3), (h, 3), (h + 1, 2), (h + 2, 1)):
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) == r and abs(dz) == r:
                    continue
                if dx == 0 and dz == 0 and y <= h:
                    continue
                put(x + dx, y, z + dz, 'jungle_leaves')
    mid = h // 2 + 1
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        put(x + dx, mid, z + dz, 'jungle_leaves')


def bamboo(x, z, h=None):
    """a stalk of bamboo three to five high, the game's thin stalk with its leaves on the top two (it was sugar cane
    before the engine had bamboo, a4e3acac; the leafy top passes, the bare stalk is solid)"""
    h = h or R.randint(3, 5)
    if h > 2:
        fill(x, 1, z, x, h - 2, z, 'bamboo')
    put(x, h - 1, z, 'bamboo[leaves=small]')
    put(x, h, z, 'bamboo[leaves=large]')


WAYS = script_ways()
WAYS_N = len(AVOID)   # the first rectangles of AVOID are the script's spots and ways

# ---------------------------------------------------------------- the ground
steps.append({'ground': {'area': [-90, -70, 70, 100], 'block': 'grass_block', 'under': 'dirt', 'depth': 3,
                         'hills': {'from': 70, 'height': 12, 'seed': 41}}})

# ---------------------------------------------------------------- the river: x -44..-36 studs (blocks -18..-15), from the
# north edge south to the waterfall (-40,70 studs: block z 28), the lagoon under it (-34,84: blocks -18..-9, 30..38), and
# out to the sea through the mouth (-30,104: block -12,41)
RX0, RX1 = b(-44), b(-36) - 1          # -18..-15
water(RX0, -60, RX1, 27)
fill(RX0 - 1, -1, -60, RX0 - 1, -1, 27, 'sand'); fill(RX1 + 1, -1, -60, RX1 + 1, -1, 27, 'sand')
keep(RX0 - 2, -62, RX1 + 2, 29)
# the waterfall: a ledge of stone across the river, white foam under it, rocks high on both banks round it
fill(RX0, 0, 28, RX1, 0, 28, 'cobblestone')
fill(RX0, 1, 28, RX1, 1, 28, 'light_blue_wool')
fill(RX0, 0, 29, RX1, 0, 29, 'white_concrete')
for x0 in (RX0 - 4, RX1 + 2):
    for x in range(x0, x0 + 3):
        for z in range(24, 30):
            top = 4 + ((x * 3 + z) % 3)
            for y in range(1, top + 1):
                put(x, y, z, 'moss_block' if y == top else ('stone' if (x + y + z) % 4 else 'mossy_cobblestone'))
# the lagoon under the fall
for x in range(RX0, -8):
    for z in range(30, 39):
        if ((x + 13.5) / 5.5) ** 2 + ((z - 34) / 4.5) ** 2 <= 1:
            put(x, 0, z, 'light_blue_concrete' if (x * 7 + z * 13) % 9 else 'light_blue_wool'); put(x, -1, z, 'blue_concrete'); put(x, -2, z, 'blue_concrete')
fill(RX0, 0, 30, RX1, 0, 31, 'white_concrete')            # foam where the fall meets the lagoon
water(-13, 37, -11, 41)                                    # out of the lagoon to the mouth
keep(-22, 22, -5, 42)

# ---------------------------------------------------------------- the turtle beach x -40..40, z 100..125 studs (blocks -16..16,
# 40..50), the nest (0,110: block 0,44), the sea south of z 125 (block 50), the surf where the driftwood lies (10,128)
fill(-40, -2, 39, 40, 0, 50, 'sand')
for x in range(-40, 41):                                    # a band of sand between the grass and the beach, ragged
    for z in range(36, 39):
        if (x * 5 + z * 3) % 4 != 0:
            put(x, 0, z, 'sand')
water(-12, 39, -11, 42)                                    # the river's mouth across the sand
water(-60, 51, 60, 90, deep=3)                             # the sea
for x in range(-60, 61):                                    # the surf: white foam on the line of the sea
    if (x * 7) % 5 < 3:
        put(x, 0, 51, 'white_concrete')
put(0, 0, 44, 'sandstone'); put(1, 0, 44, 'sandstone')     # the nest's rim of firmer sand
keep(-18, 38, 18, 52)
# palms of the beach behind it, east and west (jungle logs, leaves on top)
for x, z in ((-24, 40), (-28, 44), (22, 40), (26, 45), (30, 41)):
    if free(x, z, 2):
        jungle_tree(x, z, h=R.randint(6, 8))

# ---------------------------------------------------------------- the east bank: the bamboo grove (0,-40 studs: block 0,-16),
# the flat rock (6,-44: block 2,-18), the bank where the egg lands (-32,-40: block -13,-16), the still pool (-30,-20: block
# -12,-8), the melon patch (-14,-22: block -6,-9)
GX, GZ = 0, -16
for x in range(GX - 12, GX + 13):
    for z in range(GZ - 11, GZ + 10):
        d = math.hypot(x - GX, (z - GZ) * 1.1)
        if 6 <= d <= 12 and (x * 13 + z * 7) % 3 == 0 and not (x < GX - 4 and abs(z - GZ) < 3) and free(x, z):   # (the way west to the bank open)
            bamboo(x, z)
fill(2, 0, -19, 3, 0, -18, 'smooth_stone')                  # the flat rock, flush: the panda sits on it
put(4, 1, -19, 'mossy_cobblestone')
keep(GX - 6, GZ - 6, GX + 6, GZ + 5)
fill(-14, 0, -18, -12, 0, -14, 'sand')                      # the bank where the egg lands
keep(-14, -19, -8, -12)
for x in range(-16, -10):                                   # the still pool, south-west of where the heroes sit by it
    for z in range(-14, -8):                                # (it lay under BMK and JJ at -29,-21 and the melon slice, s15, s16)
        if ((x + 13.5) / 2.4) ** 2 + ((z + 11.5) / 1.8) ** 2 <= 1:
            put(x, 0, z, 'light_blue_concrete'); put(x, -1, z, 'blue_concrete')
keep(-16, -12, -7, -4)
for x in range(-8, -3):                                     # the melon patch: rows of tilled earth, melons along its edges
    for z in range(-11, -7):
        put(x, 0, z, 'farmland[moisture=7]' if (z % 2) else 'farmland')   # (the engine's farmland, a4e3acac)
for x, z in ((-8, -12), (-6, -12), (-4, -12), (-9, -10), (-3, -10)):
    if not any(a[0] - 1 <= x <= a[2] + 1 and a[1] - 1 <= z <= a[3] + 1 for a in AVOID[:WAYS_N]):   # not on a panda's way (s13, s17)
        put(x, 1, z, 'melon')
keep(-9, -12, -3, -7)

# ---------------------------------------------------------------- the cart road (z 0) from the west through the picnic
# meadow (-60,0 studs: block -24,0) over the old rope bridge (x -46..-34: blocks -19..-14) east into the jungle
steps.append({'path': {'points': [[-60, 0], [-44, 0], [-25, 0], [-20, 0]], 'width': 3, 'block': 'dirt_path'}})
steps.append({'path': {'points': [[-13, 0], [-6, -2], [0, -6], [0, -9]], 'width': 2, 'block': 'dirt_path'}})
# the bridge itself (its deck of planks and its ropes) is a model, whole or snapped (rope_bridge below): the stager puts it
for x in (-20, -13):                                        # its posts at the banks
    for z in (-2, 1):
        fill(x, 1, z, x, 2, z, 'spruce_log')
keep(-21, -3, -12, 2)
keep(-30, -4, -20, 4)                                       # the meadow's middle
# the picnic meadow: open grass, flowers round its edge
steps.append({'scatter': {'area': [-34, -8, -22, 8], 'blocks': ['dandelion', 'poppy', 'oxeye_daisy', 'short_grass'], 'chance': 0.03, 'seed': 11}})
keep(-46, -3, -30, 3)                                       # the road west where the cart goes
# the river path on the west bank (x -50 studs: block -20) south to the beach
steps.append({'path': {'points': [[-21, 2], [-21, 20], [-20, 30], [-17, 37]], 'width': 2, 'block': 'dirt_path'}})
keep(-23, 2, -19, 38)

# ---------------------------------------------------------------- the jungle round it all: jungle trees, bushes, ferns, rocks
for _ in range(260):
    x, z = R.randint(-85, 65), R.randint(-68, 34)
    if free(x, z, 3):
        jungle_tree(x, z)
        AVOID.append([x - 2, z - 2, x + 2, z + 2])
for _ in range(60):
    x, z = R.randint(-85, 65), R.randint(-68, 34)
    if free(x, z, 1):
        fill(x, 1, z, x + R.randint(0, 1), 1, z + R.randint(0, 1), 'jungle_leaves')   # a bush
for cx, cz, r, h in ((14, -26, 3, 4), (-34, -20, 3, 3), (20, 8, 4, 5), (-40, 18, 3, 4)):
    if free(cx, cz, r):
        rock(cx, cz, r, h)
steps.append({'scatter': {'area': [-85, -68, 65, 34], 'blocks': ['fern', 'short_grass', 'fern', 'short_grass', 'poppy'], 'chance': 0.05, 'seed': 5}})
# the engine's scatter does not know the ways: the ferns and the flowers it puts on a spot or a way of the script are taken
# off again (a fill of air one cell high), but not the blocks set here on purpose (the bridge posts, the melons, the rocks)
# (the shell rolled through a fern, s10; the pandas through the grass, s13, s17)
mine = set()
for s in steps:
    if 'set' in s and s['set'][1] == 1:
        mine.add((s['set'][0], s['set'][2]))
    elif 'fill' in s and s['fill'][1] <= 1 <= s['fill'][4] and s['block'] != 'air':
        f = s['fill']
        mine.update((x, z) for x in range(f[0], f[3] + 1) for z in range(f[2], f[5] + 1))
cleared = set()
for a in AVOID[:WAYS_N]:
    for x in range(a[0], a[2] + 1):
        for z in range(a[1], a[3] + 1):
            if (x, z) not in mine and (x, z) not in cleared:
                cleared.add((x, z)); fill(x, 1, z, x, 1, z, 'air')

# ---------------------------------------------------------------- the town of the first video, 400 blocks east
def moved(step):
    s = json.loads(json.dumps(step))
    if 'ground' in s:
        a = s['ground']['area']; s['ground']['area'] = [a[0] + TOWN_DX, a[1], a[2] + TOWN_DX, a[3]]
    elif 'fill' in s:
        f = s['fill']; s['fill'] = [f[0] + TOWN_DX, f[1], f[2], f[3] + TOWN_DX, f[4], f[5]]
    elif 'set' in s:
        p = s['set']; s['set'] = [p[0] + TOWN_DX, p[1], p[2]]
    elif 'tree' in s:
        p = s['tree']; s['tree'] = [p[0] + TOWN_DX, p[1], p[2]]
    elif 'path' in s:
        s['path']['points'] = [[x + TOWN_DX, z] for x, z in s['path']['points']]
    elif 'scatter' in s:
        a = s['scatter']['area']; s['scatter']['area'] = [a[0] + TOWN_DX, a[1], a[2] + TOWN_DX, a[3]]
    elif 'forest' in s:
        a = s['forest']['area']; s['forest']['area'] = [a[0] + TOWN_DX, a[1], a[2] + TOWN_DX, a[3]]
        s['forest']['avoid'] = [[q[0] + TOWN_DX, q[1], q[2] + TOWN_DX, q[3]] for q in s['forest'].get('avoid', [])]
    else:
        raise ValueError(f'a step of the town not moved: {list(s)}')
    return s


town = json.load(open(TOWN, encoding='utf-8'))
steps.extend(moved(s) for s in town['steps'])
for l in town.get('lights', []):
    lights.append({**l, 'at': [l['at'][0] + TOWN_DX, l['at'][1], l['at'][2]]})

# ---------------------------------------------------------------- the props: the video's models, the town's, the game's items
ITEMS = {
    'bamboo': {'item': 'bamboo'}, 'melon_slice': {'item': 'melon_slice'}, 'cake': {'item': 'cake'},
    'fishing_rod': {'item': 'fishing_rod'}, 'trial_key': {'item': 'trial_key'},
}


def rope_bridge(broken=False):
    """the old rope bridge on the cart road over the river: blocks x -19..-14, a deck of planks on z -1..0, ropes of fence
    at z -2 and 1 (its posts at the banks are blocks of the world); snapped: the middle two blocks are gone, the ends
    hang down into the river (s29)"""
    c = []
    for x in range(-19, -13):
        if broken and x in (-17, -16):
            continue
        for z in (-1, 0):
            c.append([x, 0, z, 'spruce_planks' if x % 2 else 'oak_planks'])
        c.append([x, 1, -2, 'spruce_fence']); c.append([x, 1, 1, 'spruce_fence'])
    if broken:
        c += [[-18, -1, -1, 'spruce_planks'], [-15, -1, 0, 'oak_planks'], [-15, -2, 0, 'oak_planks']]
    return c


# (at [0, 0.1, 0] studs with this origin the cells stand where their numbers say, the deck's top a tenth over the water)
BRIDGE = {'rope_bridge_whole': {'cells': rope_bridge(), 'origin': [0, 1, 0]},
          'rope_bridge_broken': {'cells': rope_bridge(True), 'origin': [0, 1, 0]}}
props = {**town.get('props', {}), 'raindrop': WOLF_PROPS['raindrop'], **PROPS, **ITEMS, **BRIDGE}

world = {'id': 'jungle', 'steps': steps, 'lights': lights, 'props': props}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(world, f, separators=(',', ':'))
print(f'jungle (+ town at x +{TOWN_DX}): {WAYS[0]} spots and {WAYS[1]} legs of the script kept, {len(steps)} steps, {len(lights)} lights, {len(props)} props -> {os.path.relpath(OUT)}')
