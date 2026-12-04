"""Models of video 4 («Baby Mikey Adopted by Pandas») built of cells of the game's blocks (as ep3's wolf_props.py): a
dict for a world's `props` (cli-blocky --scene). A cell is a block at scale 1 (2.5 studs); SCALE says the size each
model is meant to be drawn at, so a plan places it by {kind, at, yaw, scale: SCALE[kind]}.

Only blocks the engine knows (packages/assets/src/blocky-mesh.ts) are used. It has no bamboo block, no seagrass, no
turtle egg, no sea pickle and no water yet: bamboo is lime concrete with green concrete joints, seagrass wool, the
eggs smooth quartz with lime spots. When the engine gets those blocks the cells here take their names.

The engine has no panda, turtle or parrot of the game (ENTITY_MODELS: bat, villager): they are models of cells a pixel
each, after the game's own mob models, drawn at 1/16 of a block like the game's creatures. A mob looks north (-z) at
yaw 0, its feet on y = 0; every frame is its own model, and all frames of a mob share one `origin` (the middle of its
standing body's footprint) so the mob does not jump when a plan changes its frame. A pose is made by turning the parts
of the model (body, head, legs) about their joints and laying the turned boxes back onto the grid of cells.

    panda_<frame>           the mama panda, the game's size (body 19 x 13 x 26 px, legs 6 x 9 x 6, head 13 x 10 x 9):
                            stand, step1, step2 (a walk by diagonal pairs), sit, eat (sitting, bamboo at the mouth),
                            lie (on her back, belly up, the paws up round it: a cub sleeps there), stand_tall (up on
                            the hind legs, paws up, mouth open: about 7 studs, over a grown hero), roll (curled, mid
                            somersault), sneeze (the head back, eyes shut, mouth open)
    panda_baby_<frame>      the cub Pelmeshek: the same cells drawn at about half the size (BABY_SCALE), no stand_tall
    panda_brown_<frame>     the brown bully cub: light brown and brown, the cub's size; stand, step1, step2, sit, roll
    turtle_<frame>          the mama sea turtle (the game's turtle: shell 19 x 6 x 20, wide front flippers): stand,
                            step1, step2 (the flippers row by diagonal pairs), look_down (the head down to the sand)
    turtle_baby             a hatchling: the turtle's standing cells, tiny
    parrot_red_<frame>      Kiwi, the game's red parrot: perch (upright), sleep (the head turned back into the wing),
                            flap (wings out, half up), fly (body level, wings spread). Cells of HALF a pixel (scale
                            0.5/16, still the game's size): at a whole pixel the parrot is 3 px wide and a bonnet or
                            the blue and yellow wing tips do not fit on it
    parrot_bonnet_<frame>   the same four frames with a small pink baby bonnet on Kiwi's head
    turtle_egg              one cream egg with green spots, about 0.6 studs
    turtle_eggs             a clutch of five eggs in a sand hollow
    turtle_nest_empty       the hollow with broken shell pieces
    cart                    a wooden two-wheel cart, the deck 3 x 5 studs, its top 1.5 studs up (a baby cage rides on it)
    birdcage                a small golden cage with iron bars, 2.5 studs square, 2.5 high inside, a hook on top
    fishbowl_empty          a small round glass bowl, open at the top
    blanket                 a picnic blanket, red and white squares, 5 x 4 studs
    ball                    a small striped toy ball, 1 stud
    box_trap, box_trap_shut a cardboard box 6 studs on a side propped up on a stick (open side down); the same box
                            fallen flat over its catch (the stick gone)
    tea_table               a small pink kids' table, a teapot and four tiny cups on it
    doll                    a small doll, 1.4 studs
    melon_bonnet            a melon with a face in a pink baby bonnet, the baby's size: the decoy of Mikey
    bamboo_fence            a short fence of bamboo canes, 5 studs long, 2 high
    wheelbarrow             a red wheelbarrow, its tub 3 x 4 studs inside: a panda sits in it
    driftwood_log           a pale log on the sand or the river, 6.4 studs long: a cub rides it
    seagrass                a tuft of seagrass
    mikey_river_house       Mikey's hut of bamboo and driftwood on stilts at the river mouth: a platform 3.5 studs up,
                            stairs up to it from the north, a door 1 x 3.5 studs in its north wall
    butterfly_net, bonnet, teacup, toy_cake, key     held in a hand
    mikey_shell             baby Mikey in his shell (re-exported from ep3's wolf_props.py)
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'ep3-wolves', 'tools'))
from wolf_props import shell_cells  # noqa: E402


def box(x0, y0, z0, x1, y1, z1, block):
    return [[x, y, z, block] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


def walls(x0, y0, z0, x1, y1, z1, block):
    """the four walls of a box, no floor and no roof"""
    return [c for c in box(x0, y0, z0, x1, y1, z1, block) if c[0] in (x0, x1) or c[2] in (z0, z1)]


def shift(cells, dx=0, dy=0, dz=0):
    return [[x + dx, y + dy, z + dz, b] for x, y, z, b in cells]


def without(cells, drop):
    return [c for c in cells if not drop(c[0], c[1], c[2])]


def merge(*lists):
    """cells of several lists, a later one over an earlier one in the same place"""
    c = {}
    for cells in lists:
        for x, y, z, b in cells:
            c[(x, y, z)] = b
    return [[x, y, z, b] for (x, y, z), b in sorted(c.items())]


# ---------------------------------------------------------------- posing: turned boxes laid back onto the grid
def RX(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return ((1, 0, 0), (0, c, -s), (0, s, c))          # a > 0 lifts the front (-z) up


def RY(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))


def RZ(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


def turn(m, pivot):
    return ('r', m, pivot)


def move(dx=0, dy=0, dz=0):
    return ('t', (dx, dy, dz))


def _fwd(chain, p):
    for op in chain:
        if op[0] == 'r':
            m, c = op[1], op[2]
            q = [p[i] - c[i] for i in range(3)]
            p = [sum(m[i][j] * q[j] for j in range(3)) + c[i] for i in range(3)]
        else:
            p = [p[i] + op[1][i] for i in range(3)]
    return p


def _inv(chain, p):
    for op in reversed(chain):
        if op[0] == 'r':
            m, c = op[1], op[2]
            q = [p[i] - c[i] for i in range(3)]
            p = [sum(m[j][i] * q[j] for j in range(3)) + c[i] for i in range(3)]
        else:
            p = [p[i] - op[1][i] for i in range(3)]
    return p


def part(bx, paint, *chain):
    """a box of cells (x0, y0, z0, x1, y1, z1, inclusive), its block (a name, or paint(x, y, z) -> name or None in its own
    cells), and the turns and moves that pose it, the part's own first, the whole body's last"""
    return (bx, paint, chain)


def raster(parts, ground=True):
    """lay the posed parts onto the grid: a cell takes the block of the part its middle falls in (a later part over an
    earlier one). ground: the lowest cell is put on y = 0 (a pose that turns the body); else cells under 0 are cut (a
    head down in the sand)"""
    c = {}
    for (x0, y0, z0, x1, y1, z1), paint, chain in parts:
        corners = [_fwd(chain, [x, y, z]) for x in (x0, x1 + 1) for y in (y0, y1 + 1) for z in (z0, z1 + 1)]
        lo = [math.floor(min(p[i] for p in corners) + 1e-6) for i in range(3)]
        hi = [math.ceil(max(p[i] for p in corners) - 1e-6) for i in range(3)]
        for x in range(lo[0], hi[0]):
            for y in range(lo[1], hi[1]):
                for z in range(lo[2], hi[2]):
                    q = _inv(chain, [x + 0.5, y + 0.5, z + 0.5])
                    q = [v + 1e-6 for v in q]
                    if x0 <= q[0] < x1 + 1 and y0 <= q[1] < y1 + 1 and z0 <= q[2] < z1 + 1:
                        b = paint if isinstance(paint, str) else paint(math.floor(q[0]), math.floor(q[1]), math.floor(q[2]))
                        if b:
                            c[(x, y, z)] = b
    if ground and c:
        low = min(k[1] for k in c)
        c = {(x, y - low, z): b for (x, y, z), b in c.items()}
    return [[x, y, z, b] for (x, y, z), b in sorted(c.items()) if y >= 0]


# ---------------------------------------------------------------- the pandas
# fur, dark fur (legs, shoulder band, ears, eye patches), the catchlight of an eye, the nose
PANDA_COATS = {
    'panda': ('white_wool', 'black_wool', 'white_concrete', 'black_concrete'),
    'brown': ('smooth_sandstone', 'brown_wool', 'white_concrete', 'brown_terracotta'),
}
PANDA_ORIGIN = [9.5, 0, 13]                                      # the middle of the standing body's footprint
P_NECK = (0, 18.5, 0)                                            # the back of the head, where it meets the body


def _panda(coat, frame):
    fur, dark, eye, nose = PANDA_COATS[coat]
    eyes_open = frame not in ('sneeze', 'roll')
    mouth_open = frame in ('stand_tall', 'sneeze')

    def body(x, y, z):
        return dark if 2 <= z <= 9 else fur                     # the black band over the shoulders

    def head(x, y, z):
        if z == -9:                                             # the face
            for ex, cx in ((4, 6), (12, 12)):                   # the eye patches, the eye in the inner top corner
                if ex <= x <= ex + 2 and 19 <= y <= 21:
                    return eye if eyes_open and (x, y) == (cx, 21) else dark
        return fur

    def snout(x, y, z):
        if y == 18 and 8 <= x <= 10 and z == -11:
            return nose
        if mouth_open and y == 15:
            return 'red_concrete'
        return fur

    whole, own_head, own_front, own_hind, head_more = [], [], [], [], []
    legs = {'fl': (1, 0, 2, 6, 8, 7), 'fr': (12, 0, 2, 17, 8, 7), 'hl': (1, 0, 18, 6, 8, 23), 'hr': (12, 0, 18, 17, 8, 23)}
    hip = {k: (0, 9, 5 if k[0] == 'f' else 21) for k in legs}
    own = {k: [] for k in legs}
    extra = []
    if frame in ('step1', 'step2'):
        s = 20 if frame == 'step1' else -20
        for k, a in (('fl', s), ('hr', s), ('fr', -s), ('hl', -s)):
            own[k] = [turn(RX(a), hip[k])]
    elif frame in ('sit', 'eat'):
        whole = [turn(RX(50), (0, 9, 26))]                      # the body up on its rump
        own_head = [turn(RX(-50), P_NECK)]                      # the head upright again
        front = 94 if frame == 'eat' else -50                   # eating, the paws up at the mouth; else they hang down
        for k in ('fl', 'fr'):
            own[k] = [turn(RX(front), hip[k])]
        for k in ('hl', 'hr'):
            own[k] = [turn(RX(25), hip[k])]                     # the hind legs forward on the ground
        if frame == 'eat':                                      # a cane of bamboo across the mouth, a sprig at its end
            extra.append(part((-3, 15, -12, 21, 15, -12), lambda x, y, z: 'green_concrete' if x % 5 == 0 else 'lime_concrete'))
            extra.append(part((20, 16, -12, 21, 17, -12), lambda x, y, z: 'lime_wool' if x - 20 == y - 16 else None))
    elif frame == 'lie':
        whole = [turn(RZ(180), (9.5, 15.5, 0))]                 # on her back, the belly up
        own_head = [turn(RX(30), P_NECK), move(dy=-5)]          # the head not turned over: down to the ground, face up a little
        for k in ('fl', 'fr'):
            own[k] = [turn(RX(-15), hip[k])]                    # the paws bent in a little over the belly: a cradle
        for k in ('hl', 'hr'):
            own[k] = [turn(RX(15), hip[k])]
    elif frame == 'stand_tall':
        whole = [turn(RX(80), (0, 9, 21))]                      # up on the hind legs
        own_head = [turn(RX(-90), P_NECK)]                      # looking down a little at who is in front
        for k in ('fl', 'fr'):
            own[k] = [turn(RX(70), hip[k])]                     # the paws up and forward
        for k in ('hl', 'hr'):
            own[k] = []
    elif frame == 'roll':
        whole = [turn(RX(-60), (0, 15.5, 13))]                  # head over heels
        own_head = [turn(RX(-30), P_NECK)]                      # the chin on the chest
        for k in ('fl', 'fr'):
            own[k] = [turn(RX(-60), hip[k])]                    # the paws tucked under the belly
        for k in ('hl', 'hr'):
            own[k] = [turn(RX(60), hip[k])]
    elif frame == 'sneeze':
        own_head = [turn(RX(35), P_NECK)]                       # the head back, the nose up
    body_chain = whole
    head_chain = own_head + ([] if frame == 'lie' else whole)
    legs_chain = {k: own[k] + (whole if not (frame == 'stand_tall' and k[0] == 'h') else []) for k in legs}
    parts = [part((0, 9, 0, 18, 21, 25), body, *body_chain),
             part((8, 18, 26, 10, 20, 26), fur, *body_chain)]                # the tail
    for k, bx in legs.items():
        parts.append(part(bx, dark, *legs_chain[k]))
    parts += [part((3, 14, -9, 15, 23, -1), head, *head_chain),
              part((6, 14, -11, 12, 18, -10), snout, *head_chain),
              part((3, 24, -6, 6, 26, -5), dark, *head_chain),
              part((12, 24, -6, 15, 26, -5), dark, *head_chain)]
    parts += [(bx, paint, tuple(ch) + tuple(head_chain)) for bx, paint, ch in extra]
    return raster(parts)


PANDA_FRAMES = ('stand', 'step1', 'step2', 'sit', 'eat', 'lie', 'stand_tall', 'roll', 'sneeze')
BABY_FRAMES = tuple(f for f in PANDA_FRAMES if f != 'stand_tall')
BROWN_FRAMES = ('stand', 'step1', 'step2', 'sit', 'roll')


# ---------------------------------------------------------------- the sea turtle
TURTLE_ORIGIN = [9.5, 0, 10]


def _turtle(frame):
    shell, spot, skin, eye = 'green_wool', 'green_terracotta', 'lime_wool', 'black_concrete'

    def shell_paint(x, y, z):
        h = ((x // 2) * 73856093 ^ (y // 2) * 19349663 ^ (z // 2) * 83492791) & 0xffff
        return spot if h % 5 == 0 else shell                            # darker spots, blotches of 2 x 2

    def head(x, y, z):
        return eye if y == 5 and z == -4 and x in (7, 12) else skin

    own = {'fl': [], 'fr': [], 'hl': [], 'hr': []}
    head_chain = []
    if frame in ('step1', 'step2'):
        s = 25 if frame == 'step1' else -25
        own['fl'] = [turn(RY(s), (1, 0, 3.5))]; own['fr'] = [turn(RY(s), (18, 0, 3.5))]
        own['hl'] = [turn(RY(-s * 0.6), (3.5, 0, 17))]; own['hr'] = [turn(RY(-s * 0.6), (14.5, 0, 17))]
    elif frame == 'look_down':
        head_chain = [turn(RX(-30), (0, 4, 0)), move(dy=-1)]                # the nose down to the sand
    parts = [part((0, 1, 0, 18, 6, 19), shell_paint),
             part((4, 7, 1, 14, 9, 18), shell_paint),                       # the shell's high middle
             part((-11, 0, 1, 1, 0, 5), skin, *own['fl']), part((17, 0, 1, 29, 0, 5), skin, *own['fr']),
             part((2, 0, 17, 5, 0, 26), skin, *own['hl']), part((13, 0, 17, 16, 0, 26), skin, *own['hr']),
             part((7, 2, -6, 12, 6, -1), head, *head_chain)]
    return raster(parts, ground=False)


TURTLE_FRAMES = ('stand', 'step1', 'step2', 'look_down')


# ---------------------------------------------------------------- Kiwi the red parrot (cells of half a pixel)
PARROT_ORIGIN = [3, 0, 3]


def bonnet_cells(x0, y0, z0, x1, y1, z1, ties=True):
    """a baby bonnet round a head in x0..x1, y0..y1, z0..z1: pink walls on the sides, the top and the back, a white
    frill round the face at the front (z0), pink ties hanging under the front corners"""
    c = []
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                if x in (x0, x1) or y == y1 or z == z1:
                    c.append([x, y, z, 'white_wool' if z == z0 else 'pink_wool'])
    if ties:
        c += [[x0, y0 - 1, z0, 'pink_concrete'], [x1, y0 - 1, z0, 'pink_concrete']]
    return c


def _cells_part(cells):
    """a list of cells as parts of one cell each (to pose them with a head)"""
    return [part((x, y, z, x, y, z), b) for x, y, z, b in cells]


def _parrot(frame, bonnet=False):
    red, blue, yellow = 'red_wool', 'blue_wool', 'yellow_wool'

    def wing(x, y, z):
        return blue if y <= 7 else yellow if y <= 9 else red   # blue tips, a yellow band, red above

    def tail(x, y, z):
        return blue if y <= 2 else red

    sleep = frame == 'sleep'

    def head(x, y, z):
        if not sleep and y == 18 and x in (1, 4):
            if z == -1:
                return 'white_concrete'                         # the pale ring of the eye
            if z == 0:
                return 'black_concrete'
        return red

    head_parts = [part((1, 15, -1, 4, 20, 2), head),
                  part((2, 17, -2, 3, 18, -2), 'gray_concrete'),             # the beak, hooked down
                  part((2, 16, -3, 3, 17, -3), 'gray_concrete'),
                  part((2, 15, -2, 3, 15, -2), 'light_gray_concrete'),
                  part((2, 21, 0, 3, 22, 3), red), part((2, 23, 2, 3, 23, 3), red)]   # the crest
    if bonnet:
        head_parts += _cells_part(bonnet_cells(0, 16, 0, 5, 21, 3))
    neck = (2.5, 15, 0.5)
    whole, head_own, lw, rw = [], [], [], []
    if frame == 'sleep':
        head_own = [turn(RY(160), neck), move(dy=-2, dz=1)]                # the head turned back into the feathers
    elif frame == 'flap':
        lw = [turn(RZ(-135), (0, 15, 0))]; rw = [turn(RZ(135), (6, 15, 0))]
    elif frame == 'fly':
        centre = (2.5, 9, 2.5)
        whole = [turn(RX(-70), centre)]                                     # the body level, the head forward
        head_own = [turn(RX(55), neck)]
        lw = [turn(RZ(-90), (0, 15, 0)), turn(RX(70), (0, 15, 2.5))]       # the wings spread flat
        rw = [turn(RZ(90), (6, 15, 0)), turn(RX(70), (6, 15, 2.5))]
    parts = [part((1, 0, 2, 1, 2, 2), 'gray_concrete', *whole), part((4, 0, 2, 4, 2, 2), 'gray_concrete', *whole),
             part((0, 3, 0, 5, 14, 5), red, *whole),
             part((1, 0, 6, 4, 6, 7), tail, *whole),
             part((-2, 5, 0, -1, 14, 5), wing, *(lw + whole)),
             part((6, 5, 0, 7, 14, 5), wing, *(rw + whole))]
    parts += [(bx, paint, tuple(head_own) + tuple(whole)) for bx, paint, _ in head_parts]
    return raster(parts, ground=True)


PARROT_FRAMES = ('perch', 'sleep', 'flap', 'fly')


# ---------------------------------------------------------------- eggs and nests (cells of 0.15 studs)
EGG, EGG_SPOT = 'smooth_quartz', 'lime_terracotta'


def egg_cells(dx=0, dz=0, half=False):
    """an egg 4 wide and 5 tall; half: only its bottom with a jagged edge (a hatched shell)"""
    c = []
    for x in range(4):
        for y in range(5):
            for z in range(4):
                r = ((x - 1.5) / 2.0) ** 2 + ((z - 1.5) / 2.0) ** 2 + ((y - 2.0) / 2.6) ** 2
                if r > 1.0:
                    continue
                if half and y > 1 + (x + z) % 2:
                    continue
                spot = (x * 3 + y * 5 + z * 7) % 6 == 0
                c.append([x + dx, y, z + dz, EGG_SPOT if spot else EGG])
    return c


def sand_hollow(r_in=6.5, r_out=9.5, cx=9, cz=9):
    """a low ring of sand round a hollow, two cells high at its crest"""
    c = []
    for x in range(int(cx - r_out) - 1, int(cx + r_out) + 2):
        for z in range(int(cz - r_out) - 1, int(cz + r_out) + 2):
            d = math.hypot(x + 0.5 - cx, z + 0.5 - cz)
            if r_in <= d <= r_out:
                c.append([x, 0, z, 'sand'])
                if r_in + 0.8 <= d <= r_out - 0.8:
                    c.append([x, 1, z, 'sand'])
    return c


def eggs_cells():
    c = sand_hollow()
    for dx, dz in ((4, 4), (10, 4), (7, 7), (4, 10), (10, 10)):
        c += egg_cells(dx, dz)
    return merge(c)


def nest_empty_cells():
    c = sand_hollow()
    for dx, dz in ((5, 5), (10, 8), (5, 10)):
        c += egg_cells(dx, dz, half=True)
    c += [[8, 0, 4, EGG], [12, 0, 12, EGG], [9, 0, 11, EGG_SPOT], [3, 0, 8, EGG]]    # bits of shell
    return merge(c)


# ---------------------------------------------------------------- scene props
def wheel_yz(x, cy, cz, r, block):
    """a wheel standing in the y-z plane at x, its middle (cy, cz)"""
    return [[x, y, z, block] for y in range(int(cy - r) - 1, int(cy + r) + 2) for z in range(int(cz - r) - 1, int(cz + r) + 2)
            if y >= 0 and (y + 0.5 - cy) ** 2 + (z + 0.5 - cz) ** 2 <= r * r]


def cart_cells():
    """cells of 0.25 studs: a deck 12 x 20 (3 x 5 studs) on two wheels, its top 6 cells (1.5 studs) up, two shafts to
    the north resting on a prop"""
    c = box(0, 5, 0, 11, 5, 19, 'spruce_planks')
    c += [[x, 6, z, 'spruce_planks'] for x in range(12) for z in range(20) if x in (0, 11) or z in (0, 19)]   # low boards
    c += box(0, 3, 9, 11, 4, 10, 'dark_oak_log[axis=x]')                    # the axle
    for x in (-1, 12):
        c += wheel_yz(x, 3, 10, 3.1, 'dark_oak_log[axis=x]')
    c += [[x, 5, z, 'spruce_log[axis=z]'] for x in (2, 9) for z in range(-8, 0)]   # the shafts
    c += [[x, 5, -9, 'spruce_log[axis=x]'] for x in range(2, 10)]
    c += [[x, y, -7, 'oak_fence'] for x in (2, 9) for y in range(5)]       # the prop under them
    return merge(c)


def birdcage_cells():
    """cells of 0.25 studs: a golden base 10 x 10, bars 9 high, a domed top of bars, a chain and a hook"""
    c = box(0, 0, 0, 9, 0, 9, 'gold_block')
    c += box(1, 1, 1, 8, 1, 8, 'white_carpet')
    for y in range(1, 10):
        for x in range(10):
            for z in range(10):
                ex, ez = x in (0, 9), z in (0, 9)
                if ex and ez:
                    c.append([x, y, z, 'gold_block'])
                elif ez:
                    c.append([x, y, z, 'iron_bars[axis=x]'])
                elif ex:
                    c.append([x, y, z, 'iron_bars[axis=z]'])
    c += [cc for cc in box(0, 10, 0, 9, 10, 9, 'gold_block') if cc[0] in (0, 9) or cc[2] in (0, 9)]
    for y, lo in ((11, 1), (12, 2)):
        hi = 9 - lo
        for x in range(lo, hi + 1):
            for z in range(lo, hi + 1):
                ex, ez = x in (lo, hi), z in (lo, hi)
                if ex and ez:
                    c.append([x, y, z, 'gold_block'])
                elif ez:
                    c.append([x, y, z, 'iron_bars[axis=x]'])
                elif ex:
                    c.append([x, y, z, 'iron_bars[axis=z]'])
    c += box(3, 13, 3, 6, 13, 6, 'gold_block')
    c += [[4, 14, 4, 'chain'], [4, 15, 4, 'gold_block'], [4, 16, 4, 'gold_block'], [5, 17, 4, 'gold_block'], [6, 16, 4, 'gold_block']]
    return merge(c)


def fishbowl_cells():
    """cells of 0.2 studs: a glass ball 8 across, cut open at the top"""
    c = []
    for x in range(8):
        for y in range(8):
            for z in range(8):
                d = math.sqrt((x - 3.5) ** 2 + ((y - 3.5) * 1.1) ** 2 + (z - 3.5) ** 2)
                if 2.7 <= d <= 4.0 and y <= 6:
                    c.append([x, y, z, 'glass'])
    return c


def blanket_cells():
    return [[x, 0, z, 'red_carpet' if (x // 2 + z // 2) % 2 == 0 else 'white_carpet'] for x in range(10) for z in range(8)]


def ball_cells():
    """cells of 0.2 studs: a ball 5 across, striped round its middle, white at the poles"""
    c, colours = [], ('red_wool', 'yellow_wool', 'blue_wool', 'lime_wool')
    for x in range(5):
        for y in range(5):
            for z in range(5):
                dx, dy, dz = x - 2, y - 2, z - 2
                if dx * dx + dy * dy + dz * dz > 6.3:
                    continue
                if abs(dy) == 2:
                    b = 'white_wool'
                else:
                    b = colours[int((math.atan2(dz + 0.01, dx + 0.01) + math.pi) / (2 * math.pi) * 4) % 4]
                c.append([x, y, z, b])
    return c


def _box_trap(shut=False):
    """cells of 0.5 studs: a cardboard box 12 on a side, open side down; propped: its north edge up on a stick"""
    def paint(x, y, z):
        if not (x in (0, 11) or z in (0, 11) or y == 11):
            return None
        if y == 11 and x in (5, 6):
            return 'yellow_terracotta'                       # the tape
        return 'smooth_sandstone'
    if shut:
        return raster([part((0, 0, 0, 11, 11, 11), paint)], ground=True)
    parts = [part((0, 0, 0, 11, 11, 11), paint, turn(RX(25), (0, 0, 12)))]
    c = raster(parts, ground=False)
    return merge(c, [[6, y, 1, 'oak_fence'] for y in range(5)])


def tea_table_cells():
    """cells of 0.25 studs: a pink top 8 x 8 at 1.5 studs on white legs, a teapot and four tiny cups"""
    c = box(0, 5, 0, 7, 5, 7, 'pink_concrete')
    c += [[x, y, z, 'white_concrete'] for x in (1, 6) for z in (1, 6) for y in range(5)]
    c += [[x, 6, z, 'white_concrete'] for x, z in ((1, 1), (6, 1), (1, 6), (6, 6))]   # cups
    c += box(3, 6, 3, 4, 7, 4, 'white_concrete') + [[3, 8, 3, 'pink_concrete'], [5, 7, 3, 'white_concrete'], [2, 7, 4, 'pink_concrete']]
    return merge(c)


def doll_cells():
    """cells of 0.1 studs: a doll 14 tall, a pink dress, yellow hair"""
    skin = 'white_terracotta'
    c = [[x, 0, 1, 'black_concrete'] for x in (1, 3)]
    c += [[x, y, 1, skin] for x in (1, 3) for y in (1, 2)]
    c += box(-1, 3, 0, 5, 3, 2, 'pink_wool') + box(0, 4, 0, 4, 7, 2, 'pink_wool')
    c += [[x, y, 1, skin] for x in (-1, 5) for y in (5, 6, 7)]
    c += box(0, 8, 0, 4, 12, 3, skin)
    c += box(0, 13, 0, 4, 13, 3, 'yellow_wool') + box(-1, 9, 3, 5, 13, 4, 'yellow_wool') + [[x, 12, z, 'yellow_wool'] for x in (0, 4) for z in (1, 2, 3)]
    c += [[1, 10, 0, 'blue_concrete'], [3, 10, 0, 'blue_concrete'], [2, 9, 0, 'red_concrete'], [0, 12, 0, 'yellow_wool'], [4, 12, 0, 'yellow_wool']]
    return merge(c)


def melon_bonnet_cells():
    """cells of 0.3 studs: a melon 8 on a side with a face to the north, in a pink bonnet: the baby's size"""
    c = []
    for x in range(8):
        for y in range(8):
            for z in range(8):
                stripe = x % 3 == 0 if z in (0, 7) else z % 3 == 0 if x in (0, 7) else (x % 3 == 0 or z % 3 == 0)
                c.append([x, y, z, 'green_wool' if stripe else 'lime_wool'])
    face = [[2, 4, 0, 'black_concrete'], [5, 4, 0, 'black_concrete'], [3, 2, 0, 'black_concrete'], [4, 2, 0, 'black_concrete'],
            [1, 3, 0, 'pink_concrete'], [6, 3, 0, 'pink_concrete']]
    return merge(c, face, bonnet_cells(-1, 3, 1, 8, 8, 8))


def bamboo_fence_cells():
    """cells of 0.25 studs: canes side by side along x (5 studs), 7 to 9 high, two ties behind them"""
    c = []
    for x in range(20):
        h = 7 + (x * 7) % 3
        c += [[x, y, 0, 'green_concrete' if y % 3 == 2 else 'lime_concrete'] for y in range(h)]
    c += [[x, y, 1, 'spruce_log[axis=x]'] for x in range(20) for y in (2, 5)]
    return c


def wheelbarrow_cells():
    """cells of 0.5 studs: a red tub 8 x 10 (inside 3 x 4 studs), its floor 1.5 studs up, a wheel to the north, two
    handles and two legs to the south"""
    c = box(0, 2, 0, 7, 2, 9, 'gray_concrete')
    c += walls(0, 3, 0, 7, 4, 9, 'red_concrete')
    c += [[x, 1, z, 'spruce_log[axis=z]'] for x in (2, 5) for z in range(-2, 10)]
    c += [[x, 3, z, 'spruce_log[axis=z]'] for x in (0, 7) for z in range(10, 14)]
    c += [[x, y, 8, 'spruce_log'] for x in (1, 6) for y in (0, 1)]
    for x in (3, 4):
        c += wheel_yz(x, 1.5, -2.0, 1.6, 'coal_block')
    return merge(c)


def driftwood_cells():
    """cells of 0.4 studs: a pale log 16 long along x, its section a cross of 3, two stubs of branches"""
    c = [[x, y, z, 'stripped_birch_log[axis=x]'] for x in range(16) for y in range(3) for z in range(3) if not (y in (0, 2) and z in (0, 2))]
    c += [[4, 3, 1, 'stripped_birch_log'], [11, 1, 3, 'stripped_birch_log[axis=z]'], [12, 1, 4, 'stripped_birch_log[axis=z]']]
    return c


def seagrass_cells():
    """cells of 0.2 studs: six blades leaning with the current"""
    c = []
    for i, (x, z, h, lean) in enumerate(((0, 1, 7, 1), (1, 0, 5, -1), (2, 2, 8, 1), (3, 1, 6, 0), (1, 3, 5, -1), (3, 3, 7, 1))):
        for y in range(h):
            c.append([x + lean * (y // 3), y, z, 'green_wool' if i % 2 else 'lime_wool'])
    return merge(c)


def river_house_cells():
    """cells of 0.5 studs: a platform 14 x 12 on stilts, its top 7 cells (3.5 studs) up; a hut of bamboo on its south
    part, a porch to the north, a door 2 x 7 (1 x 3.5 studs) in the hut's north wall, a thatch roof; stairs up from the
    north"""
    c = []
    for x, z in ((0, 0), (13, 0), (0, 11), (13, 11), (7, 0), (7, 11)):
        c += [[x, y, z, 'stripped_birch_log'] for y in range(6)]
    c += box(0, 6, 0, 13, 6, 11, 'stripped_oak_log[axis=x]')
    wall = []
    for x in range(1, 13):
        for z in range(3, 12):
            if not (x in (1, 12) or z in (3, 11)):
                continue
            for y in range(7, 15):
                corner = x in (1, 12) and z in (3, 11)
                wall.append([x, y, z, 'stripped_birch_log' if corner else 'green_concrete' if y in (10, 14) else 'lime_concrete'])
    wall = without(wall, lambda x, y, z: z == 3 and x in (6, 7) and y <= 13)                     # the door
    wall = without(wall, lambda x, y, z: x in (1, 12) and 6 <= z <= 8 and y in (10, 11))         # two windows
    c += wall
    for k in range(6):                                                                           # the roof, a gable along x
        y, za, zb = 15 + k, 2 + k, 12 - k
        if za > zb:
            break
        c += [[x, y, z, 'hay_block'] for x in range(0, 14) for z in (za, zb)]
        c += [[x, y, z, 'lime_concrete'] for x in (1, 12) for z in range(za + 1, zb)]
    c += [[x, 6 - k, -1 - k, 'spruce_stairs[facing=south]'] for k in range(7) for x in (6, 7)]
    return merge(c)


# ---------------------------------------------------------------- in a hand
def butterfly_net_cells():
    """cells of 0.2 studs: a handle 11 long, a hoop at its top with a white net"""
    c = [[3, y, 0, 'oak_fence'] for y in range(11)]
    for x in range(-1, 9):
        for z in range(-1, 8):
            d = math.hypot(x + 0.5 - 3.5, z + 0.5 - 3.2)
            if 2.3 <= d <= 3.3:
                c.append([x, 11, z, 'white_wool'])
            elif d < 2.3:
                c.append([x, 11, z, 'cobweb'])
            if d < 2.0:
                c.append([x, 12, z, 'cobweb'])
            if d < 1.2:
                c.append([x, 13, z, 'cobweb'])
    return merge(c)


def teacup_cells():
    c = box(0, 0, 0, 2, 0, 2, 'white_concrete')
    c += [[x, 1, z, 'white_concrete'] for x in range(3) for z in range(3) if (x, z) != (1, 1)] + [[1, 1, 1, 'brown_terracotta']]
    c += [[x, 2, z, 'pink_concrete'] for x in range(3) for z in range(3) if (x, z) != (1, 1)]
    c += [[3, 1, 1, 'white_concrete'], [3, 2, 1, 'white_concrete']]
    return c


def toy_cake_cells():
    c = [[x, y, z, 'birch_planks'] for x in range(6) for z in range(6) for y in range(3) if not (x in (0, 5) and z in (0, 5))]
    c += [[x, 3, z, 'pink_wool'] for x in range(6) for z in range(6) if not (x in (0, 5) and z in (0, 5))]
    c += [[x, 2, z, 'pink_wool'] for x in range(6) for z in range(6) if (x in (0, 5) or z in (0, 5)) and (x + z) % 3 == 0
          and not (x in (0, 5) and z in (0, 5))]                                                  # the icing drips
    c += [[2, 4, 2, 'red_wool'], [1, 4, 4, 'white_wool'], [4, 4, 1, 'white_wool'], [4, 4, 4, 'white_wool']]
    return merge(c)


def key_cells():
    c = [[x, y, 0, 'gold_block'] for x in range(3) for y in range(6, 9) if (x, y) != (1, 7)]   # the bow
    c += [[1, y, 0, 'gold_block'] for y in range(6)]                                         # the shaft
    c += [[2, 0, 0, 'gold_block'], [2, 2, 0, 'gold_block']]                                   # the teeth
    return c


BABY_SCALE = 0.52 / 16          # the cubs: the panda's cells at about half the size (a standing cub 1.8 studs high)
PROPS = {
    'mikey_shell': {'cells': shell_cells()},
    # the pandas, the turtles and Kiwi are the game's own models (sancho-engine blocky-entity.ts, 26.3; owner 04.12.2026:
    # the animals as the villager and the bat); the names and the plans' scales are kept: `grow` draws the cubs (the
    # game's baby panda, its own model), the hatchling and the parrot at the game's size at the scale the plans give
    **{f'panda_{f}': {'entity': 'panda', 'frame': f} for f in PANDA_FRAMES},
    **{f'panda_baby_{f}': {'entity': 'panda_baby', 'frame': f, 'grow': round(1 / 16 / BABY_SCALE, 4)} for f in BABY_FRAMES},
    **{f'panda_brown_{f}': {'entity': 'panda_brown', 'frame': f, 'grow': round(1 / 16 / BABY_SCALE, 4)} for f in BROWN_FRAMES},
    **{f'turtle_{f}': {'entity': 'turtle', 'frame': f} for f in TURTLE_FRAMES},
    'turtle_baby': {'entity': 'turtle_baby', 'frame': 'stand', 'grow': round(1 / 0.3, 4)},
    **{f'parrot_red_{f}': {'entity': 'parrot', 'frame': f, 'grow': 2} for f in PARROT_FRAMES},
    **{f'parrot_bonnet_{f}': {'entity': 'parrot_bonnet', 'frame': f, 'grow': 2} for f in PARROT_FRAMES},
    'turtle_egg': {'cells': egg_cells()},
    'turtle_eggs': {'cells': eggs_cells()},
    'turtle_nest_empty': {'cells': nest_empty_cells()},
    'cart': {'cells': cart_cells(), 'origin': [6, 0, 10]},              # the pivot under the middle of the deck
    'birdcage': {'cells': birdcage_cells()},
    'fishbowl_empty': {'cells': fishbowl_cells()},
    'blanket': {'cells': blanket_cells()},
    'ball': {'cells': ball_cells()},
    'box_trap': {'cells': _box_trap(), 'origin': [6, 0, 6]},
    'box_trap_shut': {'cells': _box_trap(shut=True), 'origin': [6, 0, 6]},
    'tea_table': {'cells': tea_table_cells()},
    'doll': {'cells': doll_cells()},
    'melon_bonnet': {'cells': melon_bonnet_cells()},
    'bamboo_fence': {'cells': bamboo_fence_cells()},
    'wheelbarrow': {'cells': wheelbarrow_cells(), 'origin': [4, 0, 5]},   # under the middle of the tub
    'driftwood_log': {'cells': driftwood_cells()},
    'seagrass': {'cells': seagrass_cells()},
    'mikey_river_house': {'cells': river_house_cells(), 'origin': [7, 0, 6]},   # under the middle of the platform
    'butterfly_net': {'cells': butterfly_net_cells(), 'hand': 0, 'origin': [3.5, 0, 0.5]},   # held by the handle's end
    'bonnet': {'cells': bonnet_cells(0, 1, 0, 5, 5, 4), 'hand': 0},
    'teacup': {'cells': teacup_cells(), 'hand': 0},
    'toy_cake': {'cells': toy_cake_cells(), 'hand': 0},
    'key': {'cells': key_cells(), 'hand': 0},
}

FRAMES = {'panda': PANDA_FRAMES, 'panda_baby': BABY_FRAMES, 'panda_brown': BROWN_FRAMES,
          'turtle': TURTLE_FRAMES, 'parrot_red': PARROT_FRAMES, 'parrot_bonnet': PARROT_FRAMES}

# the scale a plan draws each model at (a cell at scale 1 is 2.5 studs; a grown hero is 5 studs tall, a baby 3)
SCALE = {
    'mikey_shell': 0.17,        # about 2.5 studs across (as in video 3)
    'turtle_baby': 0.3 / 16,    # a hatchling 0.9 studs across its shell
    'turtle_egg': 0.06, 'turtle_eggs': 0.06, 'turtle_nest_empty': 0.06,   # a cell 0.15 studs: an egg 0.6 x 0.75, the hollow 2.9 across
    'cart': 0.1,                # 3 x 5 studs, the deck's top 1.5 up
    'birdcage': 0.1,            # 2.5 studs square, 2.5 high inside, 4.5 to the hook's top
    'fishbowl_empty': 0.08,     # 1.6 studs
    'blanket': 0.2,             # 5 x 4 studs
    'ball': 0.08,               # 1 stud
    'box_trap': 0.2, 'box_trap_shut': 0.2,   # a box 6 studs on a side: dad (5) fits under it
    'tea_table': 0.1,           # 2 x 2 studs, 1.5 high
    'doll': 0.04,               # 1.4 studs
    'melon_bonnet': 0.12,       # 2.7 studs high
    'bamboo_fence': 0.1,        # 5 studs long, about 2 high
    'wheelbarrow': 0.2,         # 4 x 7.5 studs with the wheel and handles; the tub 3 x 4 inside, its floor 1.5 up
    'driftwood_log': 0.16,      # 6.4 studs long, 1.2 thick
    'seagrass': 0.08,           # 1.6 studs high
    'mikey_river_house': 0.2,   # 7 x 6 studs, the platform 3.5 up, the roof's ridge 10.5 up
    'butterfly_net': 0.08,      # 2.8 studs
    'bonnet': 0.06, 'teacup': 0.04, 'toy_cake': 0.06, 'key': 0.04,
}
SCALE.update({f'panda_{f}': 1 / 16 for f in PANDA_FRAMES})
SCALE.update({f'panda_baby_{f}': BABY_SCALE for f in BABY_FRAMES})
SCALE.update({f'panda_brown_{f}': BABY_SCALE for f in BROWN_FRAMES})
SCALE.update({f'turtle_{f}': 1 / 16 for f in TURTLE_FRAMES})
SCALE.update({f'parrot_{kind}_{f}': 0.5 / 16 for kind in ('red', 'bonnet') for f in PARROT_FRAMES})   # cells of half a pixel
SHELL_SCALE = SCALE['mikey_shell']
