"""Builds the handcrafted studio-grade 6-zone Prison + Plains Town world for ep6-prison:
    series/ep6-prison/world/prison.json

    python series/ep6-prison/tools/make-prison.py

Architecture modeled directly on Episode 1's make-town.py & make-village.py (real Minecraft builder craft):
- ZERO glass greenhouse roofs (every interior has a solid vaulted/beamed ceiling + warm hanging lanterns!).
- ZERO blinding smooth_quartz glare, ZERO noisy calcite walls, ZERO fake orange-concrete lava checkerboards!
- Real overhanging *_stairs gable roofs, *_log timber framing, glass_pane windows, real doors, beds, bookshelves,
  potted flowers, dining tables (fences + trapdoors + stair benches), real kitchens (furnace/smoker/barrels),
  crenellated stone-brick battlements, timber mineshaft arches, and Minecraft sky clouds.
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
from prison_props import PROPS  # noqa: E402

EP = os.path.dirname(HERE)
OUT = os.path.join(EP, 'world', 'prison.json')

steps = []
lights = []
AVOID = []


def fill(x0, y0, z0, x1, y1, z1, block):
    steps.append({'fill': [min(x0, x1), min(y0, y1), min(z0, z1), max(x0, x1), max(y0, y1), max(z0, z1)], 'block': block})


def put(x, y, z, block):
    steps.append({'set': [x, y, z], 'block': block})


def lamp(x, y, z, color=(255, 220, 172), brightness=1.65, rng=16):
    lights.append({'at': [x, y, z], 'color': list(color), 'brightness': brightness, 'range': rng})


def keep(x0, z0, x1, z1):
    AVOID.append([min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1)])


def patch_noise(x, z):
    v = math.sin(x * 0.37 + z * 0.11) * math.cos(z * 0.41 - x * 0.07) + 0.5 * math.sin((x + z) * 0.23 + 1.7)
    return (v + 1.5) / 3.0


def stone_wall(x0, y0, z0, x1, y1, z1, crack=0.11, moss=0.05):
    """Authentic Minecraft stone-brick masonry with subtle, natural weathering (never noisy)."""
    fill(x0, y0, z0, x1, y1, z1, 'stone_bricks')
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                h = ((x * 73856093) ^ (y * 19349663) ^ (z * 83492791)) & 1023
                r = h / 1023.0
                if r < moss and y <= y0 + 1:
                    put(x, y, z, 'mossy_stone_bricks')
                elif r < moss + crack:
                    put(x, y, z, 'cracked_stone_bricks')


def cave_wall(x0, y0, z0, x1, y1, z1):
    """Authentic underground Minecraft rock wall (stone, andesite, cobblestone, tuff)."""
    fill(x0, y0, z0, x1, y1, z1, 'stone')
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                h = ((x * 2654435761) ^ (y * 2246822519) ^ (z * 3266489917)) & 1023
                r = h / 1023.0
                if r < 0.24:
                    put(x, y, z, 'cobblestone')
                elif r < 0.44:
                    put(x, y, z, 'andesite')
                elif r < 0.56:
                    put(x, y, z, 'tuff')
                elif r < 0.62 and y <= y0 + 1:
                    put(x, y, z, 'gravel')


# ---------------------------------------------------------------- Episode-1 grade village house builder (exact make-town.py craft)
STYLES = {
    'oak':   dict(wall='oak_planks', frame='oak_log', roof='oak', gable='oak_planks', base='cobblestone', floor='oak_planks', door='oak'),
    'white': dict(wall='white_terracotta', frame='spruce_log', roof='spruce', gable='spruce_planks', base='cobblestone', floor='spruce_planks', door='spruce'),
    'stone': dict(wall='oak_planks', lower='cobblestone', frame='dark_oak_log', roof='dark_oak', gable='dark_oak_planks', base='stone_bricks', floor='oak_planks', door='dark_oak'),
    'brick': dict(wall='white_terracotta', lower='bricks', frame='dark_oak_log', roof='brick', gable='bricks', base='stone_bricks', floor='dark_oak_planks', door='dark_oak'),
    'birch': dict(wall='birch_planks', frame='spruce_log', roof='spruce', gable='spruce_planks', base='cobblestone', floor='birch_planks', door='spruce'),
    'cherry': dict(wall='cherry_planks', frame='stripped_cherry_log', roof='cherry', gable='cherry_planks', base='polished_diorite', floor='birch_planks', door='cherry'),
}
FLOWERS = ['poppy', 'dandelion', 'oxeye_daisy', 'allium', 'cornflower', 'pink_tulip', 'red_tulip']


def gable_roof(x0, z0, x1, z1, top, axis, mat, gable):
    """Overhanging Minecraft stair gable roof (exact make-town.py algorithm)."""
    y = top
    if axis == 'x':
        a, b = z0 - 1, z1 + 1
        while a < b:
            fill(x0 - 1, y, a, x1 + 1, y, a, f'{mat}_stairs[facing=south]')
            fill(x0 - 1, y, b, x1 + 1, y, b, f'{mat}_stairs[facing=north]')
            if a + 1 <= b - 1:
                fill(x0 - 1, y, a + 1, x1 + 1, y, b - 1, 'air')
                fill(x0, y, a + 1, x0, y, b - 1, gable)
                fill(x1, y, a + 1, x1, y, b - 1, gable)
            a += 1; b -= 1; y += 1
        if a == b:
            fill(x0 - 1, y, a, x1 + 1, y, a, f'{mat}_slab')
            fill(x0, y - 1, a, x1, y - 1, a, gable)
    else:
        a, b = x0 - 1, x1 + 1
        while a < b:
            fill(a, y, z0 - 1, a, y, z1 + 1, f'{mat}_stairs[facing=east]')
            fill(b, y, z0 - 1, b, y, z1 + 1, f'{mat}_stairs[facing=west]')
            if a + 1 <= b - 1:
                fill(a + 1, y, z0 - 1, b - 1, y, z1 + 1, 'air')
                fill(a + 1, y, z0, b - 1, y, z0, gable)
                fill(a + 1, y, z1, b - 1, y, z1, gable)
            a += 1; b -= 1; y += 1
        if a == b:
            fill(a, y, z0 - 1, a, y, z1 + 1, f'{mat}_slab')
            fill(a, y - 1, z0, a, y - 1, z1, gable)
    return y


def village_house(x0, z0, x1, z1, face, style, stories=1, seed=1, blossom=False):
    """Authentic Episode-1 plains village house: foundation, log frame, floor belts, glass_pane pairs,
    overhanging *_stairs gable roof, brick chimney, real door, hanging eave lanterns, flowerbed."""
    rr = random.Random(seed)
    st = STYLES[style]
    h = 4 * stories
    top = h + 1
    fill(x0, 0, z0, x1, 0, z1, st['base'])
    fill(x0 + 1, 0, z0 + 1, x1 - 1, 0, z1 - 1, st['floor'])
    fill(x0, 1, z0, x1, h, z1, st['wall'])
    if st.get('lower'):
        fill(x0, 1, z0, x1, 4 if stories > 1 else 1, z1, st['lower'])
    fill(x0 + 1, 1, z0 + 1, x1 - 1, h, z1 - 1, 'air')
    for cx, cz in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        fill(cx, 1, cz, cx, h, cz, f"{st['frame']}[axis=y]")
    for yb in ([5] if stories > 1 else []) + [top]:
        fill(x0, yb, z0, x1, yb, z0, f"{st['frame']}[axis=x]")
        fill(x0, yb, z1, x1, yb, z1, f"{st['frame']}[axis=x]")
        fill(x0, yb, z0 + 1, x0, yb, z1 - 1, f"{st['frame']}[axis=z]")
        fill(x1, yb, z0 + 1, x1, yb, z1 - 1, f"{st['frame']}[axis=z]")
        if yb == 5:
            fill(x0 + 1, 5, z0 + 1, x1 - 1, 5, z1 - 1, st['floor'])
    fill(x0 + 1, top, z0 + 1, x1 - 1, top, z1 - 1, st['gable'])
    axis = 'x' if face in ('north', 'south') else 'z'
    ridge = gable_roof(x0, z0, x1, z1, top, axis, st['roof'], st['gable'])
    if blossom:
        mid = (z0 + z1) // 2 if axis == 'x' else (x0 + x1) // 2
        if axis == 'x':
            for x in range(x0 - 1, x1 + 2):
                for dz in (-1, 0, 1):
                    if (x + dz) % 3 != 0:
                        put(x, ridge - abs(dz), mid + dz, 'cherry_leaves')
    elif rr.random() < 0.6:
        cx, cz = (x0 + 1, (z0 + z1) // 2 + 1) if axis == 'x' else ((x0 + x1) // 2 + 1, z0 + 1)
        fill(cx, top, cz, cx, ridge + 1, cz, 'bricks')
    # Framed glass_pane pairs on every wall
    for fy in range(stories):
        wy0, wy1 = 2 + 4 * fy, 3 + 4 * fy
        for x in range(x0 + 2, x1 - 1, 3):
            if x + 1 <= x1 - 2:
                fill(x, wy0, z0, x + 1, wy1, z0, 'glass_pane[axis=x]')
                fill(x, wy0, z1, x + 1, wy1, z1, 'glass_pane[axis=x]')
        for z in range(z0 + 2, z1 - 1, 3):
            if z + 1 <= z1 - 2:
                fill(x0, wy0, z, x0, wy1, z + 1, 'glass_pane[axis=z]')
                fill(x1, wy0, z, x1, wy1, z + 1, 'glass_pane[axis=z]')
    # Front door, hanging lanterns under eave, cobblestone doorstep, flowerbed
    door = st['door']
    if face in ('south', 'north'):
        dx, dz = (x0 + x1) // 2, z1 if face == 'south' else z0
        fill(dx - 1, 1, dz, dx + 1, 3, dz, st.get('lower') or st['wall'])
        put(dx, 1, dz, f'{door}_door[half=lower,facing={face}]')
        put(dx, 2, dz, f'{door}_door[half=upper,facing={face}]')
        out = 1 if face == 'south' else -1
        for lx in (dx - 2, dx + 2):
            put(lx, top - 1, dz + out, 'lantern[hanging=true]')
        lamp(dx, top - 1, dz + out, (255, 206, 136), 1.25, 11)
        put(dx, 0, dz + out, 'cobblestone')
        for x in range(x0, x1 + 1):
            if abs(x - dx) > 1 and rr.random() < 0.72:
                put(x, 1, dz + out, rr.choice(FLOWERS) if rr.random() < 0.72 else 'azalea_leaves')
    else:
        dz, dx = (z0 + z1) // 2, x1 if face == 'east' else x0
        fill(dx, 1, dz - 1, dx, 3, dz + 1, st.get('lower') or st['wall'])
        put(dx, 1, dz, f'{door}_door[half=lower,facing={face}]')
        put(dx, 2, dz, f'{door}_door[half=upper,facing={face}]')
        out = 1 if face == 'east' else -1
        for lz in (dz - 2, dz + 2):
            put(dx + out, top - 1, lz, 'lantern[hanging=true]')
        lamp(dx + out, top - 1, dz, (255, 206, 136), 1.25, 11)
        put(dx + out, 0, dz, 'cobblestone')
        for z in range(z0, z1 + 1):
            if abs(z - dz) > 1 and rr.random() < 0.72:
                put(dx + out, 1, z, rr.choice(FLOWERS) if rr.random() < 0.72 else 'azalea_leaves')
    keep(x0 - 2, z0 - 2, x1 + 2, z1 + 2)


def cherry_tree(tx, tz):
    fill(tx, 1, tz, tx, 4, tz, 'cherry_log[axis=y]')
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            for dy in (4, 5, 6):
                if abs(dx) + abs(dz) + (dy - 5) * 2 <= 3 and not (dx == 0 and dz == 0 and dy < 5):
                    put(tx + dx, dy, tz + dz, 'cherry_leaves')
    keep(tx - 2, tz - 2, tx + 2, tz + 2)


# ---------------------------------------------------------------- Base plains ground (distant rolling hills — NO sheer dirt cliff near town!)
steps.append({'ground': {'area': [-110, -100, 115, 95], 'block': 'grass_block', 'under': 'dirt', 'depth': 3, 'hills': {'from': 88, 'height': 9, 'seed': 61}}})

# ---------------------------------------------------------------- 1. SUNLIT PLAINS TOWN PLAZA & STONE PRISON GATEHOUSE (x: -48..-8)
# Concentric stone-brick town plaza matching Episode 1 make-town.py
for x in range(-34, -10):
    for z in range(-11, 12):
        ring = max(abs(x + 22), abs(z)) % 4
        put(x, 0, z, ['stone_bricks', 'polished_andesite', 'stone_bricks', 'andesite'][ring])
# Organic worn village street running west from the plaza
for x in range(-76, -34):
    for z in range(-2, 3):
        n = patch_noise(x, z)
        put(x, 0, z, 'gravel' if n > 0.74 else 'cobblestone' if n < 0.16 else 'dirt_path')
keep(-76, -24, -8, 24)

# Six authentic Episode-1 village houses framing the plaza from every camera angle!
village_house(-46, -15, -36, -6, face='east', style='oak', stories=2, seed=101)
village_house(-46, 6, -36, 15, face='east', style='white', stories=1, seed=102)
village_house(-33, -23, -22, -14, face='south', style='cherry', stories=1, seed=103, blossom=True)
village_house(-20, -22, -11, -14, face='south', style='brick', stories=2, seed=104)
village_house(-33, 14, -22, 23, face='north', style='stone', stories=1, seed=105)
village_house(-20, 14, -11, 22, face='north', style='birch', stories=2, seed=106)
# Background village houses further west along the street so wide shots never see empty void
village_house(-62, -14, -52, -5, face='south', style='white', stories=1, seed=107)
village_house(-62, 5, -52, 14, face='north', style='oak', stories=2, seed=108)

# Striped market stalls framing the plaza edges (outside actor path z=-6..6!)
for sx, sz, wool, wares in (
    (-33, -12, 'red', ['pumpkin', 'melon', 'barrel', 'hay_block', 'pumpkin']),
    (-33, 9, 'blue', ['melon', 'barrel', 'composter', 'hay_block', 'melon']),
):
    for fx, fz in ((sx, sz), (sx + 4, sz), (sx, sz + 3), (sx + 4, sz + 3)):
        fill(fx, 1, fz, fx, 3, fz, 'spruce_fence')
    for fx in range(sx, sx + 5):
        for fz in range(sz, sz + 4):
            put(fx, 4, fz, f'{wool}_wool' if (fx - sx) % 2 == 0 else 'white_wool')
    for k, fx in enumerate(range(sx, sx + 5)):
        put(fx, 1, sz + (0 if sz < 0 else 3), wares[k])

# Wooden plaza benches, stone lamp posts, cherry & oak trees, wildflowers
for bz in (-10, 10):
    facing = 'south' if bz < 0 else 'north'
    fill(-24, 1, bz, -20, 1, bz, f'spruce_stairs[facing={facing}]')
for px, pz in ((-34, -11), (-34, 11), (-12, -10), (-12, 10), (-49, -4), (-49, 4)):
    fill(px, 1, pz, px, 3, pz, 'stone_brick_wall')
    put(px, 4, pz, 'lantern')
    lamp(px, 4, pz, (255, 212, 145), 1.35, 13)
cherry_tree(-36, -19)
cherry_tree(-21, -25)
for tx, tz in ((-37, 19), (-16, 25), (-50, -14), (-50, 15)):
    steps.append({'tree': [tx, 1, tz], 'kind': 'oak', 'height': 5, 'seed': tx * 7 + tz})
    keep(tx - 2, tz - 2, tx + 2, tz + 2)
steps.append({'scatter': {'area': [-70, -28, -12, 28], 'blocks': ['short_grass', 'short_grass', 'dandelion', 'poppy', 'cornflower', 'pink_tulip', 'oxeye_daisy'], 'chance': 0.055, 'seed': 19}})

# AUTHENTIC MINECRAFT STONE-BRICK PRISON GATEHOUSE (x = -10..-7, z = -14..14)
# Real medieval fortress masonry + Warden Sister's subtle pink banners (NO blinding quartz strips!)
fill(-10, 0, -14, -1, 0, 14, 'stone_bricks')
fill(-10, 0, -3, -1, 0, 3, 'polished_andesite')
stone_wall(-10, 1, -14, -7, 8, 14, crack=0.10, moss=0.06)
fill(-10, 1, -14, -7, 1, 14, 'polished_deepslate')  # heavy stone plinth
# Battlement crenellations along top of gatehouse wall
for z in range(-14, 15):
    put(-10, 9, z, 'stone_brick_slab' if z % 2 == 0 else 'stone_bricks')
    put(-7, 9, z, 'stone_brick_slab' if z % 2 == 0 else 'stone_bricks')
# Arched prison entrance gateway (z = -3..3, y = 1..5)
fill(-10, 1, -3, -7, 5, 3, 'air')
put(-10, 5, -3, 'stone_brick_stairs[facing=north,half=top]')
put(-10, 5, 3, 'stone_brick_stairs[facing=south,half=top]')
fill(-9, 5, -2, -9, 5, 2, 'iron_bars[axis=z]')
fill(-9, 1, -3, -9, 4, -2, 'iron_bars[axis=z]')
fill(-9, 1, 2, -9, 4, 3, 'iron_bars[axis=z]')
# Twin Medieval Stone Watchtowers with pitched spruce roofs & subtle Warden pink banners
for tz in (-13, 9):
    stone_wall(-11, 1, tz, -6, 11, tz + 4, crack=0.10, moss=0.05)
    fill(-11, 1, tz, -6, 1, tz + 4, 'polished_deepslate')
    fill(-10, 2, tz + 1, -7, 10, tz + 3, 'air')
    # Timber-framed turret top + pitched spruce stair roof
    fill(-11, 11, tz, -6, 11, tz + 4, 'spruce_planks')
    fill(-10, 12, tz + 1, -7, 12, tz + 3, 'air')
    for cx, cz in ((-11, tz), (-6, tz), (-11, tz + 4), (-6, tz + 4)):
        put(cx, 12, cz, 'spruce_log[axis=y]')
    gable_roof(-11, tz, -6, tz + 4, 13, 'x', 'spruce', 'spruce_planks')
    # Barred arrow-slit windows & tasteful Warden pink banner on west face
    fill(-11, 5, tz + 2, -11, 7, tz + 2, 'iron_bars[axis=z]')
    put(-12, 8, tz + 2, 'pink_wool')
    put(-12, 7, tz + 2, 'cherry_planks')
    put(-12, 6, tz + 2, 'pink_wool')
    put(-12, 4, tz + 2, 'lantern[hanging=true]')
    lamp(-12, 4, tz + 2, (255, 206, 150), 1.4, 15)
# Solid covered connecting vestibule between gatehouse (x=-7) and Cell Block A (x=0)
fill(-6, 1, -4, -1, 6, -4, 'stone_bricks')
fill(-6, 1, 4, -1, 6, 4, 'stone_bricks')
fill(-6, 7, -4, -1, 7, 4, 'spruce_planks')

# ---------------------------------------------------------------- 2. AUTHENTIC MINECRAFT STONE-BRICK CELL BLOCK A (x: 0..24, z: -16..8)
# Clean mid-tone polished_andesite + stone_bricks hallway floor (ZERO nuclear white quartz!)
fill(0, 0, -16, 24, 0, 8, 'stone_bricks')
fill(1, 0, -5, 23, 0, 7, 'polished_andesite')
fill(1, 0, -1, 23, 0, 1, 'stone_bricks')  # central corridor runner
# Layered masonry perimeter walls (plinth + stone_bricks + pilasters + cornice)
stone_wall(0, 1, -16, 24, 6, -16, crack=0.10, moss=0.04)
stone_wall(0, 1, 8, 24, 6, 8, crack=0.10, moss=0.04)
stone_wall(0, 1, -16, 0, 6, 8, crack=0.10, moss=0.04)
stone_wall(24, 1, -16, 24, 6, 8, crack=0.10, moss=0.04)
# Heavy polished_deepslate plinth at y=1 & chiseled cornice at y=6
fill(0, 1, -16, 24, 1, -16, 'polished_deepslate')
fill(0, 1, 8, 24, 1, 8, 'polished_deepslate')
fill(0, 1, -16, 0, 1, 8, 'polished_deepslate')
fill(24, 1, -16, 24, 1, 8, 'polished_deepslate')
fill(0, 6, -16, 24, 6, -16, 'chiseled_stone_bricks')
fill(0, 6, 8, 24, 6, 8, 'chiseled_stone_bricks')
# Architectural pilasters along walls (NO ugly iron_block cubes!)
for px in (0, 6, 12, 18, 24):
    fill(px, 1, -16, px, 6, -16, 'polished_deepslate')
    fill(px, 1, 8, px, 6, 8, 'polished_deepslate')
# High barred clerestory windows on north back wall (sky peeks in cleanly without blowing out the floor!)
for wx in (3, 4, 8, 9, 15, 16, 20, 21):
    put(wx, 5, -16, 'iron_bars[axis=x]')
# Arched doorways: west from gatehouse, east to Laser Vault, south to Cafeteria
fill(0, 1, -2, 0, 4, 2, 'air')
put(0, 4, -2, 'stone_brick_stairs[facing=north,half=top]')
put(0, 4, 2, 'stone_brick_stairs[facing=south,half=top]')
fill(24, 1, -2, 24, 4, 2, 'air')
put(24, 4, -2, 'stone_brick_stairs[facing=north,half=top]')
put(24, 4, 2, 'stone_brick_stairs[facing=south,half=top]')
fill(10, 1, 8, 14, 4, 8, 'air')
put(10, 4, 8, 'stone_brick_stairs[facing=west,half=top]')
put(14, 4, 8, 'stone_brick_stairs[facing=east,half=top]')
# SOLID ARCHITECTURAL BEAMED CEILING at y=7 (ZERO glass greenhouse roof!)
fill(0, 7, -16, 24, 7, 8, 'spruce_planks')
for bx in (0, 6, 12, 18, 24):
    fill(bx, 7, -16, bx, 7, 8, 'dark_oak_log[axis=z]')
    fill(bx, 6, -5, bx, 6, -5, 'stone_brick_stairs[facing=north,half=top]')
    fill(bx, 6, 7, bx, 6, 7, 'stone_brick_stairs[facing=south,half=top]')
for bz in (-16, -6, 1, 8):
    fill(0, 7, bz, 24, 7, bz, 'dark_oak_log[axis=x]')
# Warm hanging iron-chain prison lanterns (balanced, natural illumination!)
for lx in (4, 12, 20):
    put(lx, 6, 1, 'chain')
    put(lx, 5, 1, 'lantern[hanging=true]')
    lamp(lx, 5, 1, (255, 224, 182), 1.65, 18)
for lx in (6, 18):
    put(lx, 6, -11, 'lantern[hanging=true]')
    lamp(lx, 5, -11, (255, 226, 192), 1.60, 16)

# JJ's HANDCRAFTED PINK LOVE CELL (x: 1..11, z: -15..-6) — warm oak floor, pink_carpet rug, real Minecraft furniture!
fill(1, 0, -15, 11, 0, -7, 'oak_planks')
fill(4, 1, -12, 8, 1, -9, 'pink_carpet')  # authentic 1/16-block Minecraft rug (NEVER clips white!)
# Tasteful framed pink feature niche on the back wall (cherry wood + pink_terracotta + cute heart mosaic)
fill(3, 2, -15, 9, 4, -15, 'pink_terracotta')
fill(3, 1, -15, 9, 1, -15, 'cherry_planks')
for hx, hy in ((5, 4), (7, 4), (4, 3), (5, 3), (6, 3), (7, 3), (8, 3), (5, 2), (6, 2), (7, 2)):
    put(hx, hy, -15, 'pink_wool')
put(6, 3, -15, 'red_wool')
# Real Minecraft furniture (100% clear of JJ's path x=5..10, z=-11..-7!)
put(2, 1, -14, 'pink_bed[part=head,facing=west]')
put(3, 1, -14, 'pink_bed[part=foot,facing=west]')
put(1, 1, -14, 'barrel')
put(1, 2, -14, 'potted_pink_tulip')
put(1, 1, -13, 'bookshelf')
put(1, 2, -13, 'pink_candle[lit=true]')
put(10, 1, -14, 'bookshelf')
put(10, 2, -14, 'potted_pink_tulip')
put(11, 1, -14, 'barrel')
# Cell front bars (z=-6) with clean polished_deepslate framing (ZERO shiny iron_block walls!)
fill(1, 1, -6, 11, 5, -6, 'iron_bars[axis=x]')
fill(5, 1, -6, 7, 4, -6, 'air')  # doorway for swingable cell_door prop
for px in (1, 4, 8, 11):
    fill(px, 1, -6, px, 6, -6, 'polished_deepslate')
fill(1, 5, -6, 11, 6, -6, 'stone_bricks')
put(6, 6, -6, 'pink_wool')  # subtle cell-1 heart marker

# Dividing stone-brick wall between JJ's cell and Mikey's cell (x=12) with cracked weak spot for s09 dig!
stone_wall(12, 1, -15, 12, 6, -6, crack=0.18, moss=0.05)
fill(12, 1, -11, 12, 3, -10, 'cracked_stone_bricks')

# MIKEY'S CLASSIC PRISON CELL (x: 13..23, z: -15..-6) — authentic Minecraft prison cell
fill(13, 0, -15, 23, 0, -7, 'andesite')
fill(15, 0, -13, 21, 0, -8, 'stone_bricks')
# Real Minecraft cell furniture (100% clear of Mikey's path x=14..20, z=-11..-7!)
put(22, 1, -14, 'light_gray_bed[part=head,facing=east]')
put(21, 1, -14, 'light_gray_bed[part=foot,facing=east]')
put(22, 1, -13, 'barrel')
put(22, 2, -13, 'potted_dandelion')
put(13, 1, -14, 'crafting_table')
put(13, 1, -13, 'barrel')
put(22, 5, -14, 'cobweb')
# Cell front bars
fill(13, 1, -6, 23, 5, -6, 'iron_bars[axis=x]')
fill(17, 1, -6, 19, 4, -6, 'air')  # doorway for swingable cell_door prop
for px in (13, 16, 20, 23):
    fill(px, 1, -6, px, 6, -6, 'polished_deepslate')
fill(13, 5, -6, 23, 6, -6, 'stone_bricks')
# Corridor decorative wall shelves along south wall (z=7, clear of doorway x=10..14!)
for bx in (3, 4, 5, 19, 20, 21):
    put(bx, 1, 7, 'spruce_stairs[facing=south]')
put(2, 1, 7, 'barrel'); put(2, 2, 7, 'lantern')
put(22, 1, 7, 'barrel'); put(22, 2, 7, 'lantern')
keep(-2, -18, 26, 10)

# ---------------------------------------------------------------- 3. WARM MINECRAFT PRISON CAFETERIA & KITCHEN (x: 0..24, z: 10..26)
# ZERO calcite! ZERO polka-dot diorite! ZERO glass roof! Warm wood + terracotta + timber framing!
fill(0, 0, 10, 24, 0, 26, 'oak_planks')
# Clean stone-brick perimeter inlay & kitchen tile strip
fill(0, 0, 10, 24, 0, 11, 'stone_bricks')
fill(0, 0, 25, 24, 0, 26, 'stone_bricks')
fill(19, 0, 12, 23, 0, 24, 'polished_andesite')
# Walls: stone_bricks wainscoting (y=1..2) + smooth warm white_terracotta (y=3..6) + spruce_log framing
for z in (10, 26):
    fill(0, 1, z, 24, 2, z, 'stone_bricks')
    fill(0, 3, z, 24, 6, z, 'white_terracotta')
    fill(0, 6, z, 24, 6, z, 'spruce_log[axis=x]')
    for x in (0, 6, 12, 18, 24):
        fill(x, 1, z, x, 6, z, 'spruce_log[axis=y]')
for x in (0, 24):
    fill(x, 1, 10, x, 2, 26, 'stone_bricks')
    fill(x, 3, 10, x, 6, 26, 'white_terracotta')
    fill(x, 6, 10, x, 6, 26, 'spruce_log[axis=z]')
    for z in (10, 14, 18, 22, 26):
        fill(x, 1, z, x, 6, z, 'spruce_log[axis=y]')
# North doorway from Cell Block A (with smooth connecting hallway at z=9)
fill(10, 0, 9, 14, 0, 9, 'polished_andesite')
fill(9, 1, 9, 9, 5, 9, 'stone_bricks')
fill(15, 1, 9, 15, 5, 9, 'stone_bricks')
fill(9, 6, 9, 15, 7, 9, 'spruce_planks')
fill(10, 1, 10, 14, 4, 10, 'air')
put(10, 4, 10, 'spruce_stairs[facing=west,half=top]')
put(14, 4, 10, 'spruce_stairs[facing=east,half=top]')
# Framed dining-hall windows on south wall (glass_pane + spruce_stairs sills + flowers!)
for wx0, wx1 in ((2, 5), (13, 17)):
    fill(wx0, 3, 26, wx1, 5, 26, 'glass_pane[axis=x]')
    fill(wx0, 2, 25, wx1, 2, 25, 'spruce_stairs[facing=south,half=top]')
put(3, 3, 25, 'potted_poppy')
put(15, 3, 25, 'potted_dandelion')
# SOLID BEAMED CEILING at y=7 (spruce_planks + dark_oak_log rafters + hanging warm lanterns!)
fill(0, 7, 10, 24, 7, 26, 'spruce_planks')
for bx in (0, 6, 12, 18, 24):
    fill(bx, 7, 10, bx, 7, 26, 'dark_oak_log[axis=z]')
for lx, lz in ((6, 15), (18, 15), (6, 22), (18, 22)):
    put(lx, 6, lz, 'chain')
    put(lx, 5, lz, 'lantern[hanging=true]')
    lamp(lx, 5, lz, (255, 224, 178), 1.65, 18)
# REAL MINECRAFT DINING TABLES on the left side (x=2..6, completely clear of actor zone x=8..19!)
for tz in (15, 21):
    # Table legs (spruce_fence) + oak_trapdoor tabletop + white_carpet runner
    for tx in (3, 5):
        put(tx, 1, tz, 'spruce_fence')
        put(tx, 2, tz, 'white_carpet')
    put(4, 1, tz, 'oak_trapdoor[half=top]')
    put(4, 2, tz, 'potted_poppy' if tz == 15 else 'potted_dandelion')
    # Dining benches facing table (spruce_stairs)
    fill(3, 1, tz - 1, 5, 1, tz - 1, 'spruce_stairs[facing=south]')
    fill(3, 1, tz + 1, 5, 1, tz + 1, 'spruce_stairs[facing=north]')
# REAL MINECRAFT KITCHEN & SERVING LINE on the right (x=20..23, z=13..23)
# Serving counter at x=20 (oak_stairs inverted + oak_planks — cake_set sits cleanly on top at y=1 block = 2.5 studs!)
fill(20, 1, 14, 20, 1, 22, 'oak_planks')
put(20, 1, 13, 'spruce_log[axis=y]'); put(20, 2, 13, 'lantern')
put(20, 1, 23, 'spruce_log[axis=y]'); put(20, 2, 23, 'lantern')
# Real kitchen appliances along east wall (x=23)
put(23, 1, 14, 'furnace[facing=west,lit=true]')
put(23, 1, 15, 'smoker[facing=west]')
put(23, 1, 16, 'crafting_table')
put(23, 1, 17, 'barrel'); put(23, 2, 17, 'barrel')
put(23, 1, 18, 'furnace[facing=west,lit=true]')
put(23, 1, 19, 'barrel')
put(23, 1, 20, 'bookshelf'); put(23, 2, 20, 'bookshelf')
put(23, 1, 21, 'barrel')
# Scenic oak/birch trees outside the cafeteria south windows so the view is lush!
for tx, tz in ((4, 31), (16, 32), (10, 34)):
    steps.append({'tree': [tx, 1, tz], 'kind': 'birch' if tx == 16 else 'oak', 'height': 5, 'seed': tx * 11 + tz})
    keep(tx - 2, tz - 2, tx + 2, tz + 2)
keep(-2, 8, 26, 28)

# ---------------------------------------------------------------- 4. SLEEK HIGH-SECURITY LASER VAULT CORRIDOR (x: 25..40, z: -4..4)
# ZERO fake orange_concrete+glowstone lava! ZERO glass roof! Authentic Minecraft dark-stone security vault!
fill(25, 0, -4, 40, 0, 4, 'polished_deepslate')
fill(25, 0, -2, 40, 0, 2, 'polished_andesite')
fill(25, 0, 0, 40, 0, 0, 'chiseled_stone_bricks')  # clean centerline guide
# Recessed red hazard floor trim along corridor edges (red_terracotta — grounded & authentic!)
fill(26, 0, -3, 39, 0, -3, 'red_terracotta')
fill(26, 0, 3, 39, 0, 3, 'red_terracotta')
# Deep architectural security walls (z=-4, z=4 with recessed bays at z=-5, z=5)
fill(25, 1, -5, 40, 6, -5, 'deepslate_bricks')
fill(25, 1, 5, 40, 6, 5, 'deepslate_bricks')
stone_wall(25, 1, -4, 40, 6, -4, crack=0.08, moss=0.02)
stone_wall(25, 1, 4, 40, 6, 4, crack=0.08, moss=0.02)
# Recessed dark-stone wall alcoves + ceiling arch ribs every 4 blocks!
for rx in (27, 31, 35, 39):
    fill(rx, 2, -4, rx + 1, 5, -4, 'air')
    fill(rx, 2, 4, rx + 1, 5, 4, 'air')
    put(rx, 2, -4, 'iron_bars[axis=x]')
    put(rx, 2, 4, 'iron_bars[axis=x]')
for ax in (26, 30, 34, 38):
    fill(ax, 1, -4, ax, 6, -4, 'polished_deepslate')
    fill(ax, 1, 4, ax, 6, 4, 'polished_deepslate')
    put(ax, 5, -3, 'stone_brick_stairs[facing=north,half=top]')
    put(ax, 5, 3, 'stone_brick_stairs[facing=south,half=top]')
    put(ax, 4, -4, 'redstone_block')  # authentic Minecraft redstone emitter housing
    put(ax, 4, 4, 'redstone_block')
# SOLID VAULTED CEILING at y=6 (deepslate_tiles + stone_bricks beams — ZERO glass roof!)
fill(25, 6, -5, 40, 6, 5, 'deepslate_tiles')
for ax in (26, 30, 34, 38):
    fill(ax, 6, -4, ax, 6, 4, 'polished_deepslate')
# Balanced warm vault ceiling lanterns (y=5 — NEVER face-level y=2 glare!)
for lx in (28, 33, 38):
    put(lx, 5, 0, 'lantern[hanging=true]')
    lamp(lx, 5, 0, (255, 206, 158), 1.55, 15)

# ---------------------------------------------------------------- 5. WARDEN SISTER'S HANDCRAFTED PINK CONTROL ROOM (x: 40..52, z: -12..12)
# Inspired directly by Episode 1's beloved Pink House (cherry_planks + white_terracotta + birch_planks + pink_carpet!)
fill(40, 0, -12, 52, 0, 12, 'birch_planks')
fill(40, 0, -12, 52, 0, -11, 'cherry_planks')
fill(40, 0, 11, 52, 0, 12, 'cherry_planks')
fill(42, 1, -4, 49, 1, 4, 'pink_carpet')  # soft pastel carpet runner (ZERO blinding quartz!)
fill(44, 1, -2, 47, 1, 2, 'white_carpet')
# Layered pastel-and-cherry walls (cherry_planks wainscoting + white_terracotta upper + stripped_cherry_log pillars!)
for z in (-12, 12):
    fill(40, 1, z, 52, 2, z, 'cherry_planks')
    fill(40, 3, z, 52, 6, z, 'white_terracotta')
    fill(40, 6, z, 52, 6, z, 'stripped_cherry_log[axis=x]')
for x in (40, 52):
    fill(x, 1, -12, x, 2, 12, 'cherry_planks')
    fill(x, 3, -12, x, 6, 12, 'white_terracotta')
    fill(x, 6, -12, x, 6, 12, 'stripped_cherry_log[axis=z]')
for cx, cz in ((40, -12), (46, -12), (52, -12), (40, 12), (46, 12), (52, 12), (52, -5), (52, 5), (40, -5), (40, 5)):
    fill(cx, 1, cz, cx, 6, cz, 'stripped_cherry_log[axis=y]')
# West entrance from Laser Corridor & North exit doorway to Prison Yard
fill(40, 1, -3, 40, 4, 3, 'air')
put(40, 4, -3, 'cherry_stairs[facing=north,half=top]')
put(40, 4, 3, 'cherry_stairs[facing=south,half=top]')
fill(45, 1, -12, 48, 4, -12, 'air')
put(45, 4, -12, 'cherry_stairs[facing=west,half=top]')
put(48, 4, -12, 'cherry_stairs[facing=east,half=top]')
# Tall arched stained-glass east feature window (x=52, z=-3..3) overlooking cherry trees!
fill(52, 2, -3, 52, 5, 3, 'pink_stained_glass_pane[axis=z]')
put(52, 5, -3, 'cherry_stairs[facing=north,half=top]')
put(52, 5, 3, 'cherry_stairs[facing=south,half=top]')
# Handcrafted Warden office library & decor (100% clear of actor zone x=41..48, z=-10..10!)
for bz in (-10, -9, -8, -7, 8, 9, 10):
    put(51, 1, bz, 'bookshelf')
    put(51, 2, bz, 'chiseled_bookshelf')
    if bz in (-9, 9):
        put(51, 3, bz, 'potted_pink_tulip')
# Cozy cherry-wood lounge sofa along south wall (z=11)
fill(43, 1, 11, 47, 1, 11, 'cherry_stairs[facing=south]')
put(42, 1, 11, 'barrel'); put(42, 2, 11, 'potted_pink_tulip')
put(48, 1, 11, 'barrel'); put(48, 2, 11, 'pink_candle[lit=true]')
# SOLID CHERRY-TIMBER CEILING at y=7 (ZERO glass greenhouse roof!)
fill(40, 7, -12, 52, 7, 12, 'cherry_planks')
for bz in (-12, -6, 0, 6, 12):
    fill(40, 7, bz, 52, 7, bz, 'stripped_cherry_log[axis=x]')
for lx, lz in ((44, -6), (44, 6), (49, 0)):
    put(lx, 6, lz, 'chain')
    put(lx, 5, lz, 'lantern[hanging=true]')
    lamp(lx, 5, lz, (255, 224, 210), 1.65, 19)
# Cherry blossom trees outside the Control Room east window!
cherry_tree(56, -4)
cherry_tree(57, 4)
keep(24, -15, 61, 15)

# ---------------------------------------------------------------- 6. AUTHENTIC SUNLIT PRISON YARD & ESCAPE GATE (x: -10..26, z: -40..-20)
# Natural worn stone runway flanked by grass, gravel paths, trees, crates & crenellated medieval walls!
for x in range(-10, 27):
    for z in range(-40, -19):
        n = patch_noise(x, z)
        put(x, 0, z, 'gravel' if n > 0.72 else 'dirt_path' if n > 0.45 else 'grass_block')
fill(4, 0, -40, 12, 0, -20, 'stone_bricks')
fill(5, 0, -40, 11, 0, -20, 'polished_andesite')
# Escape road continuing north into freedom beyond the gate (z = -62..-41)
for x in range(5, 12):
    for z in range(-62, -40):
        n = patch_noise(x, z)
        put(x, 0, z, 'gravel' if n > 0.72 else 'cobblestone' if n < 0.16 else 'dirt_path')
# Crenellated stone-brick perimeter fortress walls (NO smooth_quartz top!)
stone_wall(-10, 1, -40, 26, 5, -40, crack=0.12, moss=0.08)
stone_wall(-10, 1, -20, 26, 5, -20, crack=0.12, moss=0.08)
stone_wall(-10, 1, -40, -10, 5, -20, crack=0.12, moss=0.08)
stone_wall(26, 1, -40, 26, 5, -20, crack=0.12, moss=0.08)
for x in range(-10, 27):
    put(x, 1, -40, 'polished_deepslate'); put(x, 1, -20, 'polished_deepslate')
    put(x, 6, -40, 'stone_bricks' if x % 2 == 0 else 'stone_brick_slab')
    put(x, 6, -20, 'stone_bricks' if x % 2 == 0 else 'stone_brick_slab')
for z in range(-40, -19):
    put(-10, 1, z, 'polished_deepslate'); put(26, 1, z, 'polished_deepslate')
    put(-10, 6, z, 'stone_bricks' if z % 2 == 0 else 'stone_brick_slab')
    put(26, 6, z, 'stone_bricks' if z % 2 == 0 else 'stone_brick_slab')
# Arched Escape Gate opening (x=6..10, z=-40) with stone tower pillars
fill(6, 1, -40, 10, 5, -40, 'air')
for gx in (5, 11):
    fill(gx, 1, -40, gx, 7, -40, 'polished_deepslate')
    put(gx, 8, -40, 'lantern')
    lamp(gx, 8, -40, (255, 218, 155), 1.4, 16)
fill(5, 6, -40, 11, 6, -40, 'stone_bricks')
put(6, 5, -40, 'stone_brick_stairs[facing=west,half=top]')
put(10, 5, -40, 'stone_brick_stairs[facing=east,half=top]')
# Authentic Medieval Yard Watchtower with timber gallery & pitched spruce roof (x=-9..-5, z=-39..-35)
stone_wall(-9, 1, -39, -5, 8, -35, crack=0.10, moss=0.06)
fill(-9, 1, -39, -5, 1, -35, 'polished_deepslate')
fill(-8, 2, -38, -6, 7, -36, 'air')
fill(-10, 8, -40, -4, 8, -34, 'spruce_planks')
for wx in range(-10, -3):
    put(wx, 9, -40, 'spruce_fence'); put(wx, 9, -34, 'spruce_fence')
for wz in range(-39, -34):
    put(-10, 9, wz, 'spruce_fence'); put(-4, 9, wz, 'spruce_fence')
for cx, cz in ((-10, -40), (-4, -40), (-10, -34), (-4, -34)):
    fill(cx, 9, cz, cx, 10, cz, 'spruce_log[axis=y]')
gable_roof(-10, -40, -4, -34, 11, 'x', 'spruce', 'spruce_planks')
put(-4, 10, -37, 'lantern[hanging=true]')
lamp(-4, 10, -37, (255, 218, 152), 1.5, 18)
# Yard lamp posts, supply barrels/hay near east perimeter, yard flowers
for yx, yz in ((2, -37), (14, -37), (2, -23), (14, -23)):
    fill(yx, 1, yz, yx, 3, yz, 'stone_brick_wall')
    put(yx, 4, yz, 'lantern')
    lamp(yx, 4, yz, (255, 214, 148), 1.4, 15)
for sx, sz, blk in ((20, -37, 'hay_block'), (21, -37, 'hay_block'), (20, -36, 'barrel'), (21, -36, 'barrel'), (20, -37, 'hay_block'), (22, -24, 'barrel'), (23, -24, 'crafting_table')):
    put(sx, 1, sz, blk)
fill(17, 1, -30, 17, 1, -27, 'spruce_stairs[facing=east]')
steps.append({'scatter': {'area': [-9, -39, 25, -21], 'blocks': ['short_grass', 'short_grass', 'dandelion', 'poppy'], 'chance': 0.04, 'seed': 33}})
keep(-14, -44, 30, -18)
keep(4, -64, 12, -40)

# ---------------------------------------------------------------- 7. AUTHENTIC MINECRAFT MINESHAFT ESCAPE TUNNEL (x: 30..48, z: 18..28)
# Solid underground rock ceiling + natural rock walls + oak mineshaft arches + warm torches/lanterns!
for x in range(30, 49):
    for z in range(19, 28):
        n = patch_noise(x, z)
        put(x, 0, z, 'gravel' if 22 <= z <= 24 and n > 0.35 else 'cobblestone' if n > 0.5 else 'andesite')
cave_wall(30, 1, 19, 48, 5, 19)
cave_wall(30, 1, 27, 48, 5, 27)
cave_wall(30, 1, 19, 30, 5, 27)
cave_wall(48, 1, 19, 48, 5, 27)
# SOLID UNDERGROUND STONE CEILING at y=6 (ZERO open sky leaking into an underground tunnel!)
cave_wall(30, 6, 19, 48, 6, 27)
# Authentic Minecraft mineshaft timber support frames every 4 blocks!
for tx in (32, 36, 40, 44, 47):
    fill(tx, 1, 20, tx, 5, 20, 'oak_fence')
    fill(tx, 1, 26, tx, 5, 26, 'oak_fence')
    fill(tx, 5, 20, tx, 5, 26, 'oak_planks')
    put(tx, 4, 21, 'oak_stairs[facing=north,half=top]')
    put(tx, 4, 25, 'oak_stairs[facing=south,half=top]')
    put(tx, 4, 23, 'lantern[hanging=true]')
    lamp(tx, 4, 23, (255, 196, 122), 1.85, 16)
keep(28, 17, 50, 30)

# Scenic oak & birch forest outside all built zones
CLEAR = [[x0 - 4, z0 - 4, x1 + 4, z1 + 4] for x0, z0, x1, z1 in AVOID]
steps.append({'forest': {'area': [-96, -86, 96, 82], 'chance': 0.042, 'seed': 77, 'kinds': ['oak', 'birch'], 'gap': 4, 'avoid': CLEAR}})

# Held Minecraft items (exact episode1 make-town.py specs — crisp in fist, ZERO `не в руке` / `вдоль руки`!)
# NOTE: `cake` is intentionally omitted so the engine's native 3D two-hand `cake` block prop is used!
ITEMS = {
    'pickaxe': {'item': 'iron_pickaxe'},
    'key': {'item': 'trial_key'},
    'spellbook': {'item': 'book', 'size': 0.6},
    'potion': {'item': 'potion'},
    'cookie': {'item': 'cookie'},
    'letter': {'item': 'paper'},
    'torch': {'item': 'torch'},
    'bread': {'item': 'bread'},
    'bell': {'item': 'bell'},
    'diamond': {'item': 'diamond'},
    'flower': {'item': 'pink_tulip'},
}
props = {**PROPS, **ITEMS}

world = {
    'id': 'prison',
    'clouds': {'y': 34, 'area': [-110, -100, 110, 90], 'seed': 17, 'count': 26},
    'steps': steps,
    'lights': lights,
    'props': props,
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(world, f, separators=(',', ':'))
print(f'prison (handcrafted ep1-grade): {len(steps)} steps, {len(lights)} lights, {len(props)} props -> {os.path.relpath(OUT)}')
