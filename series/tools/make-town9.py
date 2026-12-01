"""The places of the videos of events (9 and 10, the owner of 1 Dec 2026: «локаций почти нет, сплошной диалог»; brief
studio/night/2026-12-01-videos-9-10.md): the outskirts of the town, a second zone of the town's library, holding the
sets the scenarist wrote the scenes of videos 9 and 10 in (the headers of their script/a1-a4.txt): river, mine9,
mine10, witch_out, witch_in, cave_hall, cave_mouth, classroom, school_door, hospital, ghost_town. Each set is built
round its own origin, so a scene written in the set's own studs moves into the world by one shift (`origin` of the set
in series/world/town9-places.json); no turn.

The town itself (series/world/town.json, make-town.py) is not touched: the town's mesh is 316 MB already, a wider ground
round it did not fit one string of the builder (1 Dec 2026, «Invalid string length»). The outskirts stand 500 blocks east
of the town; a library built with both scenes has two zones, and a shot is drawn in the zone its place is in.

    python series/tools/make-town9.py      -> series/world/outskirts9.json, series/world/town9-places.json
    (from sancho-engine) node packages/assets/src/cli-blocky.ts --scene ../series/world/town.json
        --scene ../series/world/outskirts9.json --out <lib> --textures .cache/blocky/textures-26.3/block --skins ../series/skins --look reference

Blocks: x east, y up, z south; the ground's top is y = 0. The code below writes in the outskirts' own blocks (500
blocks east of the town's middle); the helpers move every block by OX.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'world', 'outskirts9.json')
OX = 500                 # blocks east of the town's middle
EDGE = 120               # the ground of the outskirts, hills from 95

steps, lights, taken = [], [], []


def fill(x0, y0, z0, x1, y1, z1, block):
    steps.append({'fill': [min(x0, x1) + OX, min(y0, y1), min(z0, z1), max(x0, x1) + OX, max(y0, y1), max(z0, z1)], 'block': block})


def put(x, y, z, block):
    steps.append({'set': [x + OX, y, z], 'block': block})


def lamp(x, y, z, brightness=1.8, rng=14, color=(255, 196, 120)):
    lights.append({'at': [x + OX, y, z], 'color': list(color), 'brightness': brightness, 'range': rng})


def take(x0, z0, x1, z1):
    taken.append((min(x0, x1), min(z0, z1), max(x0, x1), max(z0, z1)))


def path(points, width=3, block='dirt_path'):
    steps.append({'path': {'points': [[x + OX, z] for x, z in points], 'width': width, 'block': block}})
    # no tree on or beside a path: a crowd runs three abreast on it (a trunk beside a path stood in the arm of the outer
    # row, the trial of 1 Dec 2026); a straight piece keeps 3 blocks round it free
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        n = max(1, int(max(abs(x1 - x0), abs(z1 - z0)) // 4))
        for k in range(n + 1):
            x, z = x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n
            take(int(x) - 3, int(z) - 3, int(x) + 3, int(z) + 3)


def tree(x, z, kind, seed):
    steps.append({'tree': [x + OX, 1, z], 'kind': kind, 'seed': seed})


def box(x0, z0, x1, z1, h, wall, floor, roof):
    """walls of one block round x0..x1, z0..z1 from y 1 to h, a floor, a flat roof at h + 1, the inside empty"""
    fill(x0, 0, z0, x1, 0, z1, floor)
    fill(x0, 1, z0, x1, h, z1, wall)
    fill(x0 + 1, 1, z0 + 1, x1 - 1, h, z1 - 1, 'air')
    fill(x0, h + 1, z0, x1, h + 1, z1, roof)


def windows(x0, z0, x1, z1, y0, y1, glass, every=4):
    for x in range(x0 + 2, x1 - 1, every):
        fill(x, y0, z0, x + 1, y1, z0, glass); fill(x, y0, z1, x + 1, y1, z1, glass)
    for z in range(z0 + 2, z1 - 1, every):
        fill(x0, y0, z, x0, y1, z + 1, glass); fill(x1, y0, z, x1, y1, z + 1, glass)


# ---------------------------------------------------------------- the ground: a plain, low hills round its rim
steps.append({'ground': {'area': [OX - EDGE, -EDGE, OX + EDGE, EDGE], 'hills': {'from': 95, 'height': 12, 'seed': 9}}})

# ---------------------------------------------------------------- the sets of the scripts of videos 9 and 10
# The scenarist wrote the scenes in new places in each place's own coordinates (the headers of series/ep9-love-curse/
# script/a1-a4.txt and series/ep10-vampire-city/script/a1-a4.txt, 1 Dec 2026): studs, x east, z south, (0, 0) a named
# point of the place. Each set below is built round its own origin; a scene moves into the world by one shift (the
# set's `origin` in town9-places.json, world studs), no turn. A block of a set is (floor(x / 2.5), floor(z / 2.5)) of
# its studs: the writer's (0, 0) is the north-west corner of the set's block (0, 0).
SETS = {}


class Set:
    def __init__(self, name, ox, oz, what):
        self.name, self.ox, self.oz = name, ox, oz
        SETS[name] = {'id': name, 'what': what, 'origin': [(ox + OX) * 2.5, oz * 2.5], 'spots': []}

    def fill(self, x0, y0, z0, x1, y1, z1, b):
        fill(self.ox + x0, y0, self.oz + z0, self.ox + x1, y1, self.oz + z1, b)

    def put(self, x, y, z, b):
        put(self.ox + x, y, self.oz + z, b)

    def lamp(self, x, y, z, *a):
        lamp(self.ox + x, y, self.oz + z, *a)

    def take(self, x0, z0, x1, z1):
        take(self.ox + x0, self.oz + z0, self.ox + x1, self.oz + z1)

    def tree(self, x, z, kind, seed):
        tree(self.ox + x, self.oz + z, kind, seed)

    def spot(self, name, x, z, lx, lz, what, inside=False):
        """a spot in the set's own studs, facing (lx, lz)"""
        s = {'id': f'{self.name}.{name}', 'local': [x, z], 'at': [round(SETS[self.name]['origin'][0] + x, 2), round(SETS[self.name]['origin'][1] + z, 2),
             round(math.degrees(math.atan2(-(lx - x), -(lz - z))), 1)], 'what': what}
        if inside:
            s['inside'] = True
        SETS[self.name]['spots'].append(s)


def rock(s, x0, z0, x1, z1, y1, top='grass_block'):
    """a mass of stone with a top of grass: a hill a set is dug into"""
    s.fill(x0, 1, z0, x1, y1, z1, 'stone')
    s.fill(x0, y1, z0, x1, y1, z1, top)


def tunnel(s, length, mouth_frame=True):
    """a mine's tunnel along x from (0, 0) to (length, 0) blocks: 5 wide (z -2..2: in 3 the lenses of the stager stood
    in its walls, the trial of 1 Dec 2026), 3 high, gravel, rails along z = 0, beams of logs in its walls every 4
    blocks, lanterns at the north side under the beams"""
    s.fill(0, 1, -2, length, 3, 2, 'air')
    s.fill(0, 0, -2, length, 0, 2, 'gravel')
    s.fill(0, 1, 0, length, 1, 0, 'rail[shape=east_west]')
    for x in range(0, length + 1, 4):
        s.fill(x, 1, -3, x, 3, -3, 'oak_log[axis=y]'); s.fill(x, 1, 3, x, 3, 3, 'oak_log[axis=y]')
        s.fill(x, 4, -3, x, 4, 3, 'oak_log[axis=z]')
        s.put(x, 3, -2, 'lantern[hanging=true]'); s.lamp(x, 3, 0, 1.4, 10)
    if mouth_frame:
        s.fill(-1, 1, -3, -1, 3, -3, 'spruce_log[axis=y]'); s.fill(-1, 1, 3, -1, 3, 3, 'spruce_log[axis=y]'); s.fill(-1, 4, -3, -1, 4, 3, 'spruce_log[axis=z]')


# ---- river: the water along x, z -10..10 studs, waist deep (its bed a block down: a hero in it stands at y -2.5);
# the north bank is the hillside of the mine (set mine9), the south bank z 10..35; the bridge crosses at x 40
R = Set('river', 0, 30, 'река вдоль x шириной 8 блоков, по пояс (стоять в воде: 4-е число put -2.5), мост через неё на x = 40, северный берег: склон шахты с выходом')
R.fill(-40, -1, -4, 40, -1, 3, 'dirt'); R.fill(-40, 0, -4, 40, 0, 3, 'light_blue_stained_glass')
R.fill(-40, 0, -5, 40, 0, -5, 'sand'); R.fill(-40, 0, 4, 40, 0, 4, 'sand')
for x in range(-38, 39, 7):
    R.put(x, 1, -6 if x % 2 else 5, 'sugar_cane')
R.fill(14, 0, -6, 18, 0, 5, 'oak_planks')                                   # the bridge, its deck level with the banks
R.fill(14, 1, -6, 14, 1, 5, 'oak_fence'); R.fill(18, 1, -6, 18, 1, 5, 'oak_fence')
for z in (-6, 5):
    for x in (14, 18):
        R.put(x, 2, z, 'lantern'); R.lamp(x, 2, z, 1.3, 10)
R.take(-42, -8, 42, 14)
R.spot('bank_s', 0, 15, 0, 35, 'южный берег, река за спиной'); R.spot('bank_s_far', -30, 15, -30, 35, 'южный берег западнее')
R.spot('bridge', 41, 0, 41, 30, 'на мосту, лицом на юг'); R.spot('water', 0, 0, 0, 30, 'в воде по пояс (put с 4-м числом -2.5)')
R.spot('bank_n', 10, -16, 10, 10, 'северный берег под склоном шахты, лицом к реке')

# ---- mine9: the tunnel of video 9 from its mouth (0, 0) along x to (90, 0); its end opens in the south wall to the
# hillside over the river (the river's (0, -30)); a hill over it
M9 = Set('mine9', -36, 18, 'шахта ролика 9: туннель вдоль x от входа (0,0) до (90,0), рельсы по z = 0; в конце выход в южной стене на склон над рекой')
rock(M9, -3, -6, 39, 6, 6)
tunnel(M9, 36)
M9.fill(-3, 1, -2, -1, 3, 2, 'air')                                       # the mouth, west
M9.fill(34, 1, 3, 36, 3, 6, 'air'); M9.fill(34, 0, 3, 36, 0, 6, 'gravel')  # the hole over the river, south
M9.take(-6, -9, 41, 9)
M9.spot('mouth', -10, 0, -30, 0, 'перед входом, шахта за спиной'); M9.spot('tunnel', 45, -3, 0, -3, 'в туннеле у северной стены, лицом к входу', True)
M9.spot('end', 80, -3, 0, -3, 'в конце туннеля у выхода к реке, лицом к входу', True)

# ---- witch_out: the hut x -12..12, z -25..-5 studs on a base of logs, its door (0, -5), the porch z -5..0, the
# clearing z 0..35 (the floor at the ground: a hero walks in at y 0)
W = Set('witch_out', -60, -30, 'хижина ведьмы снаружи: хижина x -12..12, z -25..-5, дверь (0,-5), крыльцо z -5..0, поляна z 0..35; дым из трубы над (7.5,-20)')
W.fill(-5, 0, -10, 4, 0, -3, 'spruce_planks')
W.fill(-5, 1, -10, 4, 1, -3, 'dark_oak_log[axis=x]')                     # the base of logs ("on stilts")
W.fill(-5, 2, -10, 4, 5, -3, 'spruce_planks'); W.fill(-4, 1, -9, 3, 5, -4, 'air')
for x, z in ((-5, -10), (4, -10), (-5, -3), (4, -3)):
    W.fill(x, 0, z, x, 6, z, 'dark_oak_log[axis=y]')
for k, y in enumerate(range(6, 9)):
    W.fill(-6 + k, y, -11 + k, 5 - k, y, -2 - k, 'dark_oak_planks')
W.fill(3, 6, -9, 3, 10, -9, 'cobblestone')                                 # the chimney (fx smoke at its top)
W.fill(-1, 1, -3, 0, 3, -3, 'air')                                         # the door
W.fill(-2, 0, -2, 1, 0, -1, 'spruce_planks')                               # the porch
W.fill(-4, 3, -3, -3, 4, -3, 'purple_stained_glass'); W.fill(2, 3, -3, 3, 4, -3, 'purple_stained_glass')
W.put(-2, 3, -2, 'lantern'); W.lamp(-2, 3, -2, 1.5, 12, (190, 110, 255))
for x, z in ((-9, -12), (9, -13), (-12, 2), (11, 4), (-14, 10), (13, 12)):
    W.tree(x, z, 'spruce', x * 7 + z)
for x, z in ((6, 3), (-6, 6), (3, 9)):
    W.put(x, 1, z, 'red_mushroom' if (x + z) % 2 else 'brown_mushroom')
W.take(-8, -14, 8, 15)
W.spot('door', 0, -2, 0, 20, 'на крыльце у двери, хижина за спиной'); W.spot('clearing', 0, 12, 0, 35, 'на поляне, хижина за спиной')
W.spot('clearing_w', -10, 8, -20, 30, 'на поляне западнее'); W.spot('clearing_e', 10, 8, 20, 30, 'на поляне восточнее')

# ---- witch_in: the room x -11..11, z -11..11 studs: the cauldron at (0, 0), the door in the south wall (0, 11), the
# table with the book at (-8, -8), the shelf of potions along the north wall, windows west and east
WI = Set('witch_in', -60, -70, 'хижина ведьмы внутри: комната x -15..15, z -15..15 (стены отошли от -11..11 сценария: объективу нужно место), котёл (0,0), дверь в южной стене (0,15), стол (-8,-8), полка вдоль северной стены')
WI.fill(-7, 0, -7, 6, 0, 6, 'spruce_planks')
WI.fill(-7, 1, -7, 6, 5, 6, 'spruce_planks'); WI.fill(-6, 1, -6, 5, 5, 5, 'air'); WI.fill(-7, 6, -7, 6, 6, 6, 'dark_oak_planks')
for x, z in ((-7, -7), (6, -7), (-7, 6), (6, 6)):
    WI.fill(x, 1, z, x, 5, z, 'dark_oak_log[axis=y]')
WI.fill(-6, 1, -7, 5, 3, -7, 'chiseled_bookshelf')                          # the shelf of potions: the north wall
WI.put(-3, 1, -6, 'brewing_stand'); WI.put(2, 1, -6, 'brewing_stand')
WI.put(0, 1, 0, 'cauldron')
WI.put(-4, 1, -4, 'oak_fence'); WI.put(-4, 2, -4, 'spruce_slab')           # the table (the book: a prop of the scene)
WI.fill(-1, 1, 6, 0, 2, 6, 'air')                                          # the door, south
WI.fill(-7, 2, -1, -7, 3, 0, 'purple_stained_glass'); WI.fill(6, 2, -1, 6, 3, 0, 'purple_stained_glass')
for x, z in ((-3, -3), (3, 3)):
    WI.put(x, 5, z, 'lantern[hanging=true]'); WI.lamp(x, 4, z, 1.5, 11, (190, 110, 255))
WI.lamp(0, 2, 0, 1.0, 5, (120, 255, 140))
WI.take(-9, -9, 8, 8)
WI.spot('shelf', 1.25, -12, 1.25, 15, 'у полки, лицом к двери', True); WI.spot('door', 1.25, 12, 1.25, -15, 'у двери, лицом к котлу и полке', True)
WI.spot('cauldron_e', 7, 1.25, -15, 1.25, 'у котла с востока, лицом на запад', True); WI.spot('table', -8, -4, 15, 10, 'у стола, лицом в комнату', True)

# ---- cave_hall: x -18..18, z -18..18 studs, 6 blocks high: the pedestal at (0, 0), the wall with the glowing writing
# along z -18, the way out in the south wall (0, 18), a crack in the ceiling over (6, -6)
# (the rock of mine10 first: built after the hall it filled the hall's south part and its way out, the animator of
# video 10, 1 Dec 2026; the hall and the tunnel are dug after both rocks)
M10 = Set('mine10', 24, -65, 'шахта ролика 10: туннель вдоль x от входа (0,0) до (90,0), рельсы по z = 0; в конце поворот на север в южную дверь зала пещеры')
rock(M10, -3, -6, 38, 6, 6)
H = Set('cave_hall', 60, -75, 'зал пещеры x -17.5..17.5, z -17.5..17.5, высота 6 блоков: постамент (0,0) высотой 2.5, надпись на северной стене, выход в южной стене (0,18), трещина над (6,-6)')
rock(H, -10, -10, 9, 9, 9, 'stone')
H.fill(-7, 1, -7, 6, 6, 6, 'air'); H.fill(-7, 0, -7, 6, 0, 6, 'stone')
for x in range(-7, 7):
    for z in range(-7, 7):
        if (x * 13 + z * 7) % 9 == 0:
            H.put(x, 0, z, 'cobblestone')
H.fill(-1, 1, -1, 0, 1, 0, 'chiseled_stone_bricks')                          # the pedestal, its top at y 2.5
H.fill(-4, 2, -8, 3, 5, -8, 'chiseled_stone_bricks')                         # the writing: glowing signs on the north wall
for i, (x, y) in enumerate([(-4, 4), (-3, 3), (-2, 4), (-1, 3), (0, 4), (1, 3), (2, 4), (3, 3), (-3, 5), (1, 5)]):
    H.put(x, y, -8, 'glowstone')
H.lamp(0, 4, -6, 1.4, 10, (255, 220, 140))
H.fill(2, 7, -3, 3, 9, -2, 'air'); H.lamp(2, 6, -2, 1.6, 10, (255, 255, 230))   # the crack, light through it
H.fill(-1, 1, 7, 0, 3, 9, 'air')                                             # the way out, south
for x, z in ((-6, -6), (5, -6), (-6, 5), (5, 5)):
    H.put(x, 1, z, 'lantern'); H.lamp(x, 1, z, 1.3, 10)
for i, (x, y, z) in enumerate([(-8, 3, -3), (-8, 2, 3), (7, 4, -2), (7, 2, 4), (-5, 6, 7), (4, 5, 7)]):
    H.put(x, y, z, ['iron_ore', 'gold_ore', 'diamond_ore', 'redstone_ore', 'coal_ore', 'lapis_ore'][i])
H.take(-12, -12, 11, 11)
H.spot('pedestal_s', 0, 8, 17, 8, 'южнее постамента, лицом на восток', True); H.spot('writing', 0, -12, 0, 10, 'у стены с надписью, надпись за спиной', True)
H.spot('door', 0, 10, 0, -17, 'у выхода, лицом в зал', True); H.spot('crack', 6, -6, 0, 15, 'под трещиной', True)

# ---- mine10: the back way into the cave of video 10, along x from (0, 0) to (90, 0); its far end opens north into
# the hall's south door
tunnel(M10, 36)
M10.fill(-3, 1, -2, -1, 3, 2, 'air')
M10.fill(35, 1, -3, 36, 3, -3, 'air'); M10.fill(35, 0, -3, 36, 0, -3, 'gravel')   # to the hall's door
M10.take(-6, -9, 40, 9)
M10.spot('mouth', -10, 0, -30, 0, 'перед входом, шахта за спиной'); M10.spot('tunnel', 45, 3, 0, 3, 'в туннеле у южной стены, лицом к входу', True)
M10.spot('end', 80, 3, 0, 3, 'в конце туннеля у входа в зал, лицом к входу', True)

# ---- cave_mouth: the hillside with the cave's mouth at (0, 0) facing south, a clearing x -20..20, z 0..30
CM = Set('cave_mouth', 60, -30, 'склон с входом в пещеру (0,0), вход смотрит на юг, поляна x -20..20, z 0..30')
for y in range(1, 9):
    k = y // 2
    CM.fill(-12 + k, y, -14 + k, 11 - k, y, -1 - (k if y > 3 else 0), 'stone' if y < 8 else 'grass_block')
CM.fill(-1, 1, -5, 0, 3, -1, 'air'); CM.fill(-1, 1, -6, 0, 3, -6, 'cobbled_deepslate')   # the mouth, dark inside
CM.fill(-2, 1, -1, -2, 3, -1, 'oak_log[axis=y]'); CM.fill(1, 1, -1, 1, 3, -1, 'oak_log[axis=y]'); CM.fill(-2, 4, -1, 1, 4, -1, 'oak_log[axis=x]')
for x, z in ((-9, 4), (9, 6), (-11, 11), (12, 12)):
    CM.tree(x, z, 'oak', x * 5 + z)
CM.take(-14, -16, 13, 13)
CM.spot('mouth', 0, 4, 0, 30, 'перед входом, вход за спиной'); CM.spot('clearing', 0, 18, 0, 40, 'на поляне'); CM.spot('clearing_w', -12, 12, -30, 30, 'на поляне западнее')

# ---- classroom: x -12.5..12.5, z -10..10 studs: the board on the north wall, the teacher's desk (0, -6), desks at
# (-6, 0), (6, 0), (-6, 6), (6, 6) with their seats behind, the door in the east wall (12.5, 6), a window (-12.5, -4)
C = Set('classroom', -30, 75, 'класс: x -17.5..17.5, z -12.5..12.5 (стены отошли от размеров сценария), доска на северной стене, стол учителя (0,-6), парты (-6,0), (6,0), (-6,6), (6,6), дверь в восточной стене (17.5,6), окно со шторой в западной стене (-17.5,-4)')
C.fill(-8, 0, -6, 7, 0, 5, 'oak_planks')
C.fill(-8, 1, -6, 7, 4, 5, 'bricks'); C.fill(-7, 1, -5, 6, 4, 4, 'air'); C.fill(-8, 5, -6, 7, 5, 5, 'stone_bricks')
C.fill(-3, 2, -6, 2, 3, -6, 'black_concrete')                                # the board
C.fill(-1, 1, -3, 0, 1, -3, 'spruce_planks')                                 # the teacher's desk
for x, z in ((-3, 0), (2, 0), (-3, 2), (2, 2)):
    C.put(x, 1, z, 'oak_fence'); C.put(x, 2, z, 'oak_slab'); C.put(x, 1, z + 1, 'oak_stairs[facing=south]')
C.fill(7, 1, 2, 7, 2, 2, 'air')                                              # the door, east
C.put(-8, 2, -2, 'glass_pane'); C.put(-8, 3, -2, 'red_wool')               # the window, its curtain over it
for x in (-4, 3):
    C.put(x, 4, -1, 'lantern[hanging=true]'); C.lamp(x, 3, -1, 1.5, 11)
C.take(-10, -8, 9, 7)
C.spot('board', 1.25, -11, 1.25, 12, 'у доски (учитель), лицом к классу', True); C.spot('aisle', 1.25, 4, 1.25, -12, 'в проходе между партами, лицом к доске', True)
C.spot('back', 1.25, 10, 1.25, -12, 'в конце класса, лицом к доске', True); C.spot('door', 14, 6, -15, 6, 'у двери, лицом в класс', True)

# ---- school_door: the classroom's door from outside at (0, 0) facing south, the yard z 0..25 studs
SD = Set('school_door', 0, 75, 'школа снаружи: дверь класса (0,0) смотрит на юг, двор z 0..25 с забором и флагом')
SD.fill(-8, 0, -9, 7, 0, -1, 'oak_planks'); SD.fill(-8, 1, -9, 7, 5, -1, 'bricks'); SD.fill(-8, 6, -9, 7, 6, -1, 'stone_bricks')
SD.fill(-1, 1, -1, 0, 2, -1, 'air'); SD.fill(-1, 1, -2, 0, 2, -2, 'cobbled_deepslate')   # the doorway, dark behind
for x in (-6, -4, 3, 5):
    SD.fill(x, 2, -1, x, 3, -1, 'glass_pane')
for x in range(-9, 9):
    if not -2 <= x <= 1:
        SD.put(x, 1, 10, 'oak_fence')
for z in range(0, 11):
    SD.put(-9, 1, z, 'oak_fence'); SD.put(8, 1, z, 'oak_fence')
SD.fill(6, 1, 5, 6, 8, 5, 'iron_bars'); SD.fill(7, 7, 5, 8, 8, 5, 'red_wool')
SD.take(-11, -11, 10, 12)
SD.spot('door', 1.25, 3, 1.25, 25, 'у двери, школа за спиной'); SD.spot('yard', 1.25, 14, 1.25, 30, 'во дворе'); SD.spot('yard_w', -12, 10, -25, 25, 'во дворе западнее')

# ---- hospital: the ward x -12.5..12.5, z -10..10 studs: two beds with their heads to the north wall at (-6, -6) and
# (6, -6) (a bed's top 2.5 up), a cabinet of potions (-11, 4), the door in the south wall (0, 10)
HP = Set('hospital', 35, 75, 'палата: x -17.5..17.5, z -12.5..12.5 (стены отошли), две койки изголовьем к северной стене у (-6,-10) и (6,-10), верх койки 2.5, шкаф (-11,4), дверь в южной стене (0,12.5)')
HP.fill(-8, 0, -6, 7, 0, 5, 'smooth_quartz')
HP.fill(-8, 1, -6, 7, 4, 5, 'white_concrete'); HP.fill(-7, 1, -5, 6, 4, 4, 'air'); HP.fill(-8, 5, -6, 7, 5, 5, 'light_gray_concrete')
for x in (-3, 2):
    HP.fill(x, 1, -5, x, 1, -4, 'white_wool'); HP.put(x, 2, -4, 'red_carpet'); HP.put(x, 2, -5, 'white_carpet')
HP.fill(-5, 1, 1, -5, 2, 2, 'chiseled_bookshelf'); HP.put(-5, 3, 1, 'brewing_stand')
HP.fill(-1, 1, 5, 0, 2, 5, 'air')
HP.fill(-8, 2, -1, -8, 3, 0, 'light_blue_stained_glass_pane'); HP.fill(7, 2, -1, 7, 3, 0, 'light_blue_stained_glass_pane')
for x in (-4, 3):
    HP.put(x, 5, 0, 'glowstone'); HP.lamp(x, 4, 0, 1.5, 11, (230, 240, 255))
HP.take(-10, -8, 9, 7)
HP.spot('beds', 1.25, -6, 1.25, 12, 'между койками, лицом к двери', True); HP.spot('door', 1.25, 9, 1.25, -12, 'у двери, лицом к койкам', True)
HP.spot('cabinet', -9, 6, 15, 6, 'у шкафа, лицом на восток', True)

# ---- ghost_town: an old street along x, x -30..30, z -6..6 studs, boarded houses on both sides, cobwebs, a broken
# cart at (0, 7), old chests at (-8, -8) and (10, 8), no lamp burns
G = Set('ghost_town', 60, 20, 'заброшенный квартал: улица вдоль x, x -30..30, z -6..6, заколоченные дома по обе стороны, паутина, сломанная телега (0,7), сундуки (-8,-8) и (10,8), фонари не горят')
G.fill(-13, 0, -3, 12, 0, 2, 'cobblestone')
for i, (x0, z0, x1, z1) in enumerate([(-13, -11, -7, -5), (-5, -11, 1, -5), (3, -11, 9, -5), (-13, 4, -7, 10), (-5, 4, 1, 10), (3, 4, 9, 10)]):
    G.fill(x0, 0, z0, x1, 0, z1, 'spruce_planks')
    G.fill(x0, 1, z0, x1, 4, z1, 'mossy_cobblestone' if i % 2 else 'cracked_stone_bricks'); G.fill(x0 + 1, 1, z0 + 1, x1 - 1, 4, z1 - 1, 'air')
    G.fill(x0, 5, z0, x1, 5, z1, 'spruce_slab')
    front = z1 if z0 < 0 else z0
    G.fill(x0 + 2, 2, front, x0 + 2, 3, front, 'spruce_planks'); G.fill(x1 - 2, 2, front, x1 - 2, 3, front, 'spruce_planks')   # boarded windows
    G.fill(x0 + 3, 1, front, x0 + 3, 2, front, 'dark_oak_planks')                                                              # a boarded door
    G.put(x0 + 1, 4, front, 'cobweb'); G.put(x1, 1, front - 1 if z0 < 0 else front + 1, 'cobweb') if i % 2 else None
G.fill(0, 1, 2, 1, 1, 2, 'spruce_slab'); G.put(-1, 1, 2, 'barrel')        # the broken cart
G.put(-4, 1, -4, 'barrel'); G.put(4, 1, 3, 'barrel')                      # the old chests
for x in (-12, 11):
    G.fill(x, 1, -4, x, 3, -4, 'spruce_fence'); G.put(x, 4, -4, 'cobweb')    # lamp posts, no lamp
G.take(-15, -13, 14, 12)
G.spot('west', -25, 0, 25, 0, 'в западном конце улицы, лицом на восток'); G.spot('middle', 0, 0, 30, 0, 'посреди улицы, лицом на восток'); G.spot('east', 25, 0, -25, 0, 'в восточном конце, лицом на запад')

WATER = [{'id': 'river', 'area': [R.ox - 40, R.oz - 4, R.ox + 40, R.oz + 3]}]

# ---------------------------------------------------------------- the wood round it, grass and flowers
avoid = [[a0 - 3 + OX, b0 - 3, a1 + 3 + OX, b1 + 3] for a0, b0, a1, b1 in taken]
steps.append({'forest': {'area': [OX - EDGE + 2, -EDGE + 2, OX + EDGE - 2, EDGE - 2], 'chance': 0.05, 'seed': 91, 'kinds': ['oak', 'spruce', 'spruce', 'birch'], 'gap': 5, 'avoid': avoid}})
steps.append({'scatter': {'area': [OX - EDGE, -EDGE, OX + EDGE, EDGE], 'blocks': ['short_grass', 'short_grass', 'fern', 'dandelion', 'poppy', 'cornflower'], 'chance': 0.05, 'seed': 13}})

# ---------------------------------------------------------------- the things of the videos of events (library props)
# the chicken of the game in its frames (made for the beach from the game's own model, series/ep2-beach/tools/
# game_cells.py: chicken, chicken_step1/2, chicken_peck, chicken_flap1/2; a plan scales it as the beach does, 0.03) and a
# minecart of the game's size in cells of a texel (20 x 16 x 10, along x like the rails of the mines; scale 1/16 = 0.0625
# makes it 1.25 blocks long) that rolls with `to=` along a tunnel
BEACH = json.load(open(os.path.join(HERE, '..', 'ep2-beach', 'world', 'beach.json'), encoding='utf-8'))['props']
PROPS = {k: v for k, v in BEACH.items() if k.startswith('chicken')}
cart = []
for x in range(20):
    for z in range(16):
        for y in range(10):
            edge = x in (0, 19) or z in (0, 15)
            if y < 2 or (edge and y >= 2):
                block = 'black_concrete' if y == 9 and edge else 'gray_concrete' if y < 2 else 'light_gray_concrete'
                cart.append([x, y, z, block])
for x, z in ((3, -1), (16, -1), (3, 16), (16, 16)):          # the wheels at its sides
    for y in range(0, 3):
        cart.append([x, y, z, 'black_concrete'])
PROPS['minecart'] = {'cells': cart, 'origin': [10.0, 0.0, 8.0]}
scene = {'id': 'outskirts', 'clouds': {'y': 64, 'area': [OX - 150, -150, OX + 150, 150], 'seed': 17, 'count': 24}, 'lights': lights, 'steps': steps, 'props': PROPS}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(scene, f, separators=(',', ':'))

# ---------------------------------------------------------------- the places and their spots, for the stage scripts
# Studs, as a script's `put ID x,z,yaw` and `walk x,z` take them (a block is 2.5 studs; a spot stands in the middle of
# its block). The yaw faces `look` (the stager's yaw is atan2(-dx, -dz)). `door`: where a run goes in and out.
# `route`: the way to the place from its zone's hub (the town: its streets, series/tools/chase.mjs; the outskirts: the
# crossroads). Water in studs as the plan's `water` takes it (the rule water: a body on its surface).
S = 2.5


def at(bx, bz, ox=0):
    return [round((bx + ox + 0.5) * S, 2), round((bz + 0.5) * S, 2)]


def spot(name, bx, bz, lx, lz, what, ox=0):
    x, z = at(bx, bz, ox)
    tx, tz = at(lx, lz, ox)
    return {'id': name, 'at': [x, z, round(math.degrees(math.atan2(-(tx - x), -(tz - z))), 1)], 'what': what}


def o(name, bx, bz, lx, lz, what):
    return spot(name, bx, bz, lx, lz, what, OX)


def oat(bx, bz):
    return at(bx, bz, OX)


# A spot faces open ground and has its place behind it: the lens of a shot stands in front of the hero, so a hero facing
# a wall or a thing puts the lens in it (the trial of 1 Dec 2026: «lens в блоке», «veil», «fore» on the spots that
# faced the fountain, the cauldron, the board). Inside a room the lens is medium, close or point.
TOWN = [
    {'id': 'square', 'what': 'площадь с фонтаном (центр города), ночью фонари', 'light': 'день, закат, ночь',
     'spots': [spot('square.fountain_w', -51, 0, -60, 0, 'у фонтана с запада, фонтан за спиной'), spot('square.fountain_e', -36, 0, -28, 0, 'у фонтана с востока, фонтан за спиной'),
               spot('square.bench', -45, 7, -45, 14, 'у фонтана с юга, лицом к рынку'), spot('square.street', -30, 0, -20, 0, 'вход с главной улицы, площадь за спиной')],
     'door': at(-30, 0)},
    {'id': 'market', 'what': 'рынок: полосатые прилавки по краям площади', 'light': 'день, ночь',
     'spots': [spot('market.stall_n', -56, -7, -56, 0, 'у северного прилавка, прилавок за спиной'), spot('market.stall_s', -35, 7, -35, 0, 'у южного прилавка, прилавок за спиной'),
               spot('market.between', -50, -7, -38, -7, 'между прилавками и фонтаном, бег вдоль')],
     'door': at(-58, 0)},
    {'id': 'tower', 'what': 'кирпичная башня с зелёной крышей у площади (для погони входа нет: путь к ней не проверен)', 'light': 'день, закат, ночь',
     'spots': [spot('tower.view', -58, -10, -50, -4, 'у края площади, башня за спиной')]},
    {'id': 'street', 'what': 'главная улица с фонарями, дома по обе стороны', 'light': 'день, ночь',
     'spots': [spot('street.w', -90, 0, -110, 0, 'улица к западу от площади'), spot('street.e', 60, 0, 80, 0, 'улица к востоку'),
               spot('street.cross_e', 45, 0, 45, 20, 'перекрёсток с восточной улицей')],
     'door': at(0, 0)},
    {'id': 'hero_house', 'what': 'дом JJ (комнаты внутри, распашная дверь)', 'light': 'день, закат, ночь', 'spots': [], 'door': at(-17, -5)},
    {'id': 'pink_house', 'what': 'розовый дом сестры', 'light': 'день, ночь', 'spots': [], 'door': at(20, -5)},
    {'id': 'shop', 'what': 'кафе-мороженое с навесом', 'light': 'день', 'spots': [], 'door': at(2, 4)},
]
# the sets of the outskirts: each its own place (a chase between them cuts; chase.mjs runs the town's streets)
OUTSKIRTS = list(SETS.values())
for p in TOWN:
    p['zone'] = 'town'
for p in OUTSKIRTS:
    p['zone'] = 'outskirts'
    p['light'] = p.get('light', 'любой')
# ---------------------------------------------------------------- every spot stands in the air
# The world's own fills and sets played over the columns of the spots: a spot with a block at a hero's feet or head
# fails the build (1 Dec 2026: the rock of mine10, built after the cave hall, filled the hall's south rows; the spots
# there checked with «ground» on every shot, read as a detail, and the animator of video 10 found the stone)
cols = {}
for p in OUTSKIRTS:
    for s_ in p['spots']:
        cols[(math.floor(s_['at'][0] / S) - OX, math.floor(s_['at'][1] / S))] = s_['id']
solid = {}
for st in steps:
    if 'fill' in st:
        x0, y0, z0, x1, y1, z1 = st['fill']
        if y1 < 1 or y0 > 2:
            continue
        for (bx, bz) in cols:
            if x0 <= bx + OX <= x1 and z0 <= bz <= z1:
                for y in range(max(1, y0), min(2, y1) + 1):
                    solid[(bx, bz, y)] = st['block']
    elif 'set' in st:
        x, y, z = st['set']
        if 1 <= y <= 2 and (x - OX, z) in cols:
            solid[(x - OX, z, y)] = st['block']
FLAT = ('air', 'rail', 'red_carpet', 'white_carpet', 'cobweb', 'short_grass', 'fern', 'dandelion', 'poppy', 'cornflower', 'red_mushroom', 'brown_mushroom', 'lily_pad')
bad = [f"{name}: {solid[(bx, bz, y)]} на высоте {y}" for (bx, bz), name in cols.items() for y in (1, 2) if solid.get((bx, bz, y), 'air').split('[')[0] not in FLAT]
if bad:
    raise SystemExit('точки в блоках (герой там стоит в камне):\n  ' + '\n  '.join(bad))

water = [{'id': w['id'], 'area': [(w['area'][0] + OX) * S, w['area'][1] * S, (w['area'][2] + OX + 1) * S, (w['area'][3] + 1) * S], 'top': 0} for w in WATER]
with open(os.path.join(HERE, '..', 'world', 'town9-places.json'), 'w', encoding='utf-8') as f:
    json.dump({'worlds': ['series/world/town.json', 'series/world/outskirts9.json'], 'units': 'studs (a block is 2.5)', 'hub': {},
               'places': TOWN + OUTSKIRTS, 'water': water}, f, ensure_ascii=False, indent=1)
print(f'outskirts9: {len(steps)} steps, {len(lights)} lamps, places {len(TOWN)} in the town and {len(OUTSKIRTS)} in the outskirts -> {os.path.relpath(OUT)}')
