"""Models of this video's scenes built of cells of the game's blocks (as the beach's beach-props.py): a dict for a
world's `props` (cli-blocky --scene). A cell is a block at scale 1 (2.5 studs); SCALE says the size each model is
meant to be drawn at, so a plan places it by {kind, at, yaw, scale: SCALE[kind]}.

Only blocks the engine knows (packages/assets/src/blocky-mesh.ts) are used. It has no mushroom blocks, no water, no
lily pad, no campfire, no cauldron and no rails yet: the mushroom is wool, the pond concrete, the fire logs and a
glowing block, the pot blackstone. When the engine gets those blocks the cells here take their names.

    mikey_shell        baby Mikey hidden in his shell (the actor BMKS of the script: a clear skin is drawn black, so the
                       shell is a thing of the scene moved by `to` and `spin`)
    basket             the baby's wicker basket, his boat on the river
    cage, cage_trap    the hunters' cage with a door and its pin; the trap with the door up
    cage_cart          the cage on a cart
    net                the hunters' net, flat
    hollow_log         the log JJ crawls through, along x
    red_mushroom_big   the big red mushroom JJ sits under in the rain
    campfire, soup_pot the fire and the pot of soup over it
    bathtub, blanket, poster_lost, pond_small, barrel
    minecart, train    the cart on the rails; the circus train: three flat carts with cages and the engine
    umbrella, headphones   held in a hand
"""


def box(x0, y0, z0, x1, y1, z1, block):
    return [[x, y, z, block] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


def walls(x0, y0, z0, x1, y1, z1, block):
    """the four walls of a box, no floor and no roof"""
    return [c for c in box(x0, y0, z0, x1, y1, z1, block) if c[0] in (x0, x1) or c[2] in (z0, z1)]


def shift(cells, dx=0, dy=0, dz=0):
    return [[x + dx, y + dy, z + dz, b] for x, y, z, b in cells]


def without(cells, drop):
    return [c for c in cells if not drop(c[0], c[1], c[2])]


# ---------------------------------------------------------------- Mikey's shell
def shell_cells():
    cells = []
    rim, body, scute = 'yellow_terracotta', 'green_terracotta', 'lime_terracotta'
    # a footprint of 6 x 6 cells, four layers, each higher layer smaller, the corners of the lower ones cut
    for y, (inset, block) in enumerate(((0, rim), (0, body), (1, body), (2, scute))):
        lo, hi = inset, 5 - inset
        for x in range(lo, hi + 1):
            for z in range(lo, hi + 1):
                if inset < 2 and x in (lo, hi) and z in (lo, hi):
                    continue
                cells.append([x, y, z, scute if y == 2 and (x + z) % 2 == 0 else block])
    return cells


# ---------------------------------------------------------------- the basket
def basket_cells():
    c = walls(0, 0, 0, 4, 1, 4, 'hay_block')                                  # wicker walls two cells high
    c += box(1, 0, 1, 3, 0, 3, 'yellow_carpet')                               # a thin floor: the baby sits on the ground in it
    return c


# ---------------------------------------------------------------- the cages
def bars(x0, y0, z0, x1, y1, z1):
    """iron bars round a footprint, dark wooden posts at the corners (posts of iron blocks read as white pillars)"""
    c = []
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                ex, ez = x in (x0, x1), z in (z0, z1)
                if ex and ez:
                    c.append([x, y, z, 'dark_oak_log'])
                elif ez:
                    c.append([x, y, z, 'iron_bars[axis=x]'])
                elif ex:
                    c.append([x, y, z, 'iron_bars[axis=z]'])
    return c


def cage_cells(trap=False):
    c = bars(0, 0, 0, 6, 4, 6)
    c += box(1, 0, 1, 5, 0, 5, 'spruce_trapdoor')                             # a slatted floor, thin
    c += box(0, 5, 0, 6, 5, 6, 'spruce_trapdoor')                             # the roof
    if trap:
        # the door (the middle of the south wall) is up over the opening, the way in is clear
        c = without(c, lambda x, y, z: z == 6 and 2 <= x <= 4 and y <= 3)
        c = without(c, lambda x, y, z: z == 6 and 2 <= x <= 4 and y == 5)
        c += [[x, y, 6, 'iron_bars[axis=x]'] for x in (2, 3, 4) for y in (5, 6, 7, 8)]
    else:
        # the door's pin: a short chain where a bar would be, at the edge of the door
        c = without(c, lambda x, y, z: (x, y, z) == (4, 2, 6))
        c.append([4, 2, 6, 'chain'])
    return c


def cage_cart_cells():
    c = box(0, 1, 0, 6, 1, 8, 'dark_oak_planks')                              # the deck
    c += [[x, 0, z, 'dark_oak_log[axis=x]'] for x in (0, 6) for z in (1, 7)]  # four wheels: the ends of logs
    c += [[3, 1, z, 'oak_fence'] for z in (9, 10)]                            # the shaft at the south end
    return c + shift(cage_cells(), dy=2, dz=1)


def net_cells():
    return [[x, 0, z, 'white_carpet'] for x in range(7) for z in range(7) if x % 2 == 0 or z % 2 == 0]


# ---------------------------------------------------------------- the forest
def hollow_log_cells():
    return [[x, y, z, 'oak_log[axis=x]'] for x in range(10) for y in range(4) for z in range(4) if y in (0, 3) or z in (0, 3)]


def mushroom_cells():
    """a stem two cells thick and six tall, a round cap of three layers, a few white spots (not a checker of them)"""
    c = box(4, 0, 4, 5, 5, 4 + 1, 'white_wool')
    for y, r in ((6, 5.3), (7, 4.4), (8, 2.9)):
        for x in range(10):
            for z in range(10):
                if (x - 4.5) ** 2 + (z - 4.5) ** 2 <= r * r:
                    spot = (x * 7 + z * 13 + y * 5) % 17 == 0
                    c.append([x, y, z, 'white_wool' if spot else 'red_wool'])
    return c


def campfire_cells():
    c = [[x, 0, z, 'dark_oak_log[axis=x]'] for x in range(3) for z in (0, 2)]
    c += [[x, 1, z, 'dark_oak_log[axis=z]'] for z in range(3) for x in (0, 2)]
    c.append([1, 0, 1, 'glowstone'])                                          # the embers; the flame is the plan's effect
    return c


def soup_pot_cells():
    """a round dark pot, the soup up to its rim"""
    corner = lambda x, y, z: x in (0, 3) and z in (0, 3)
    c = without(box(0, 0, 0, 3, 0, 3, 'gray_concrete'), corner)
    c += without(walls(0, 1, 0, 3, 1, 3, 'gray_concrete'), corner)
    c += box(1, 1, 1, 2, 1, 2, 'orange_terracotta')
    return c


# ---------------------------------------------------------------- Dad's house and yard
def bathtub_cells():
    c = walls(0, 0, 0, 5, 1, 3, 'quartz_block')
    c += box(1, 0, 1, 4, 0, 2, 'light_blue_concrete')                         # the water, half the tub deep: he sits in it
    return c


def blanket_cells():
    return [[x, 0, z, 'red_carpet' if (x + z) % 2 == 0 else 'white_carpet'] for x in range(5) for z in range(4)]


def poster_cells():
    c = [[x, y, 0, 'oak_fence'] for x in (0, 4) for y in (0, 1)]
    c += [[x, y, 0, 'white_concrete' if 1 <= x <= 3 and y in (3, 4) else 'oak_planks'] for x in range(5) for y in range(2, 6)]
    return c


def pond_cells():
    c = []
    for x in range(7):
        for z in range(6):
            if x in (0, 6) and z in (0, 5):
                continue
            edge = x in (0, 6) or z in (0, 5) or (x in (1, 5) and z in (1, 4))
            c.append([x, 0, z, 'cobblestone' if edge else 'light_blue_concrete'])
    c += [[x, 1, z, 'lime_carpet'] for x, z in ((2, 2), (4, 3), (3, 1))]      # three lily pads
    c.append([4, 1, 2, 'stone'])                                              # the rock, Rocky
    return c


# ---------------------------------------------------------------- the rails
def minecart_cells():
    c = box(0, 0, 0, 2, 0, 3, 'gray_concrete')
    c += walls(0, 1, 0, 2, 1, 3, 'light_gray_concrete')
    return c


CART = 6                                                                      # studs a cart is long; the deck is 2 studs up


def flat_cart(z0):
    c = [[x, 0, z, 'coal_block'] for z in (z0, z0 + CART - 1) for x in (0, 3)]  # wheels
    c += box(0, 1, z0, 3, 1, z0 + CART - 1, 'spruce_planks')                    # the deck
    return c


def train_cells():
    """the engine at the front (north, -z) and four flat carts behind it, along z: 30 studs, the riders of the script
    every 6 studs from its front (-12, -6, 0, 6, 12 from its middle) each in the middle of a cart or of the engine's deck
    between the boiler and the cab (with three carts they stood on the joints, Luna in the cab, s37)"""
    c = []
    c += flat_cart(0)                                                         # the engine
    c += box(1, 2, 0, 2, 3, 2, 'black_concrete')                              # the boiler
    c += box(1, 4, 1, 1, 5, 1, 'coal_block')                                  # the chimney
    c += walls(0, 2, 4, 3, 4, 5, 'red_concrete')                              # the cab
    c = without(c, lambda x, y, z: z in (4, 5) and y == 3 and x in (0, 3))
    c += [[x, 3, z, 'glass'] for z in (4, 5) for x in (0, 3)]                 # its windows
    c += box(0, 5, 4, 3, 5, 5, 'red_carpet')                                  # its roof
    c.append([0, 2, 0, 'glowstone'])                                          # the lamp
    for n in range(1, 5):
        z0 = n * CART
        c += flat_cart(z0)
        # low bars along both sides of the deck, no roof and no corner posts: the riders and the lenses round them stay
        # clear (a closed cage on the train kept every lens in a post or under its roof, s37)
        for z in range(z0, z0 + CART):
            for x in (0, 3):
                c.append([x, 2, z, 'iron_bars[axis=z]'])
                if z in (z0, z0 + CART - 1):
                    c.append([x, 3, z, 'iron_bars[axis=z]'])
    return c


# ---------------------------------------------------------------- in a hand
def umbrella_cells():
    c = [[2, y, 2, 'oak_fence'] for y in range(4)]
    c += [[x, 4, z, 'red_carpet' if (x + z) % 2 == 0 else 'white_carpet'] for x in range(5) for z in range(5) if not (x in (0, 4) and z in (0, 4))]
    return c


def headphones_cells():
    band = [(0, 2), (0, 3), (1, 3), (2, 3), (3, 3), (4, 3), (4, 2)]
    c = [[x, y, 0, 'red_wool'] for x, y in band]
    c += [[x, y, 0, 'black_wool' if y == 0 else 'red_wool'] for x in (0, 4) for y in (0, 1)]
    return c



# ---------------------------------------------------------------- the wolves and the chicken (mobs drawn as cells)
# The engine has no wolf of the game yet (ENTITY_MODELS: bat, villager): the wolves of this video are models of cells
# a pixel each, drawn at 1/16 of a block like the game's creatures (a wolf about 0.85 blocks tall). A model looks
# north (-z) at yaw 0; every frame is its own model: stand, step1, step2 (a walk by turns), sit, lie, howl, snarl, beg.
COATS = {
    # fur, darker fur (the back, the tail's tip), the snout, the eyes, the nose
    'pale':  ('white_wool', 'light_gray_wool', 'smooth_sandstone', 'black_concrete', 'black_concrete'),
    'black': ('black_wool', 'gray_wool', 'gray_wool', 'yellow_concrete', 'black_concrete'),
    'ashen': ('light_gray_wool', 'gray_wool', 'smooth_sandstone', 'black_concrete', 'black_concrete'),
}


def _wolf(coat, frame):
    fur, dark, snout, eye, nose = COATS[coat]
    c = {}
    open_mouth = frame.endswith('_open')                      # the same frame with the jaw dropped: a bark, a growl, a word
    frame = frame[:-5] if open_mouth else frame

    def put(cells, block):
        for x, y, z in cells:
            c[(x, y, z)] = block

    def cube(x0, y0, z0, x1, y1, z1):
        return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]

    sit = frame in ('sit', 'howl', 'beg')
    lie = frame == 'lie'
    # the body and the mane
    if lie:
        put(cube(0, 0, 6, 5, 5, 13), fur); put(cube(1, 5, 7, 4, 5, 13), dark)
        put(cube(-1, 0, 2, 6, 6, 7), fur)
        hx, hy, hz = 0, 2, -2                                  # the head lies low, in front of the paws
        for lx in (0, 4):                                      # the front legs stretched forward on the ground
            put(cube(lx, 0, -4, lx + 1, 1, 1), fur)
        put([(x, 0, z) for x in (0, 1, 4, 5) for z in (-5,)], dark)
    elif sit:
        for z in range(6, 14):                                 # the back slopes down to the haunches
            drop = round((z - 6) * 6 / 7)
            put(cube(0, 8 - drop, z, 5, 13 - drop, z), fur)
            put(cube(1, 13 - drop, z, 4, 13 - drop, z), dark)
        put(cube(-1, 8, 2, 6, 15, 7), fur)
        for lx in (0, 4):
            put(cube(lx, 0, 4, lx + 1, 7, 5), fur)             # the front legs straight
            put(cube(lx, 0, 8, lx + 1, 2, 13), fur)            # the hind legs folded on the ground
        hx, hy, hz = 0, 12, -2
    else:
        put(cube(0, 8, 6, 5, 13, 13), fur); put(cube(1, 12, 7, 4, 13, 13), dark); put(cube(0, 13, 9, 5, 13, 13), dark)
        put(cube(-1, 7, 2, 6, 14, 7), fur); put(cube(0, 14, 3, 5, 14, 7), dark)
        step = {'step1': (1, -1), 'step2': (-1, 1)}.get(frame, (0, 0))
        for i, (lx, lz) in enumerate(((0, 4), (4, 4), (0, 11), (4, 11))):
            s = step[0] if i in (0, 3) else step[1]            # the legs go by diagonal pairs
            put(cube(lx, 4, lz, lx + 1, 7, lz + 1), fur)
            put(cube(lx, 0, lz + s, lx + 1, 3, lz + 1 + s), fur)
            put([(lx, 0, lz + s), (lx + 1, 0, lz + s)], dark)
        hx, hy, hz = 0, 10, -2
        if frame == 'snarl':
            hy, hz = 8, -3                                     # the head low and forward
    # the head: 6 wide, 6 tall, 4 deep, its face at z = hz
    if frame == 'howl':
        hy, hz = 14, 0
        put(cube(hx, hy, hz, hx + 5, hy + 5, hz + 3), fur)
        put(cube(hx + 1, hy + 4, hz - 2, hx + 4, hy + 7, hz - 0), snout)   # the snout points up
        put([(hx + 2, hy + 7, hz - 2), (hx + 3, hy + 7, hz - 2)], nose)
        put([(hx + 1, hy + 3, hz - 1), (hx + 4, hy + 3, hz - 1)], 'black_concrete')   # eyes shut, looking up
        ears_y, ears_z = hy + 5, hz + 3
    else:
        put(cube(hx, hy, hz, hx + 5, hy + 5, hz + 3), fur)
        put(cube(hx + 1, hy, hz - 3, hx + 4, hy + 2, hz - 1), snout)       # the snout, 4 wide, 3 tall, 3 long
        put([(hx + 2, hy + 2, hz - 3), (hx + 3, hy + 2, hz - 3)], nose)
        ey = hy + 3
        if eye == 'yellow_concrete':
            put([(hx + 1, ey, hz - 1), (hx + 4, ey, hz - 1)], eye)
            put([(hx + 1, ey + 1, hz - 1), (hx + 4, ey + 1, hz - 1)], 'black_concrete')
        else:
            put([(hx + 1, ey, hz - 1), (hx + 4, ey, hz - 1)], eye)
            put([(hx + 1, ey + 1, hz - 1), (hx + 4, ey + 1, hz - 1)], 'white_concrete')
        if frame == 'snarl':                                   # the mouth open: teeth over a red mouth
            put([(x, hy, z) for x in range(hx + 1, hx + 5) for z in range(hz - 3, hz)], 'red_concrete')
            put([(x, hy + 1, hz - 3) for x in range(hx + 1, hx + 5)], 'white_concrete')
            put([(x, hy - 1, z) for x in range(hx + 1, hx + 5) for z in range(hz - 3, hz)], snout)
        if open_mouth:                                         # the jaw drops: a red mouth under the snout, the jaw below it
            put([(x, hy, z) for x in range(hx + 1, hx + 5) for z in range(hz - 3, hz)], 'red_concrete')
            put([(x, hy + 1, hz - 3) for x in range(hx + 1, hx + 5)], 'white_concrete')
            put([(x, hy - 1, z) for x in range(hx + 1, hx + 5) for z in range(hz - 3, hz)], snout)
        if frame == 'beg':                                     # the tongue out
            put([(hx + 2, hy - 1, hz - 2), (hx + 3, hy - 1, hz - 2)], 'pink_concrete')
        ears_y, ears_z = hy + 6, hz + 1
    # the ears: 2 x 2 x 1; begging, one ear droops (the head tilts)
    if frame == 'snarl':
        put(cube(hx, hy + 5, hz + 2, hx + 1, hy + 5, hz + 3), dark); put(cube(hx + 4, hy + 5, hz + 2, hx + 5, hy + 5, hz + 3), dark)
    elif frame == 'beg':
        put(cube(hx, ears_y, ears_z, hx + 1, ears_y + 1, ears_z), fur)
        put(cube(hx + 5, ears_y - 2, ears_z, hx + 6, ears_y - 1, ears_z), fur)
    else:
        put(cube(hx, ears_y, ears_z, hx + 1, ears_y, ears_z), fur); put(cube(hx + 4, ears_y, ears_z, hx + 5, ears_y, ears_z), fur)
        put(cube(hx, ears_y + 1, ears_z, hx + 1, ears_y + 1, ears_z), dark); put(cube(hx + 4, ears_y + 1, ears_z, hx + 5, ears_y + 1, ears_z), dark)
    # the tail: down and back from the rump, its tip darker; on the ground when sitting or lying
    if sit or lie:
        put(cube(2, 0, 14, 3, 1, 18), fur); put(cube(2, 0, 19, 3, 1, 19), dark)
    else:
        for k in range(7):                                     # up and back, as the game's wolf carries it
            put(cube(2, 12 + k // 2, 14 + (k + 1) // 2, 3, 13 + k // 2, 14 + (k + 1) // 2), dark if k >= 5 else fur)
    return [[x, y, z, b] for (x, y, z), b in sorted(c.items())]


GAME_WOLF = {'pale': 'wolf', 'black': 'wolf_black', 'ashen': 'wolf_ashen'}   # the coats as the game's wolves
WOLF_FRAMES = ('stand', 'step1', 'step2', 'sit', 'lie', 'howl', 'snarl', 'beg', 'stand_open', 'sit_open', 'lie_open')


def _chicken(frame):
    c = {}

    def put(cells, block):
        for x, y, z in cells:
            c[(x, y, z)] = block

    def cube(x0, y0, z0, x1, y1, z1):
        return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]
    peck = frame == 'peck'
    put(cube(0, 4, 1, 5, 9, 8), 'white_wool')                  # the body 6 x 6 x 8
    put(cube(-1, 5, 3, -1, 8, 7), 'white_wool'); put(cube(6, 5, 3, 6, 8, 7), 'white_wool')   # the wings
    hy, hz = (5, -2) if peck else (9, -1)
    put(cube(1, hy, hz, 4, hy + 5, hz + 2), 'white_wool')      # the head 4 x 6 x 3
    put(cube(2, hy + 2, hz - 2, 3, hy + 3, hz - 1), 'orange_concrete')   # the beak, small
    put(cube(2, hy, hz - 1, 3, hy + 1, hz - 1), 'red_concrete')          # the wattle
    put([(1, hy + 4, hz - 1), (4, hy + 4, hz - 1)], 'black_concrete')    # the eyes
    st = {'step1': (1, -1), 'step2': (-1, 1)}.get(frame, (0, 0))
    for i, lx in enumerate((1, 4)):
        put(cube(lx, 0, 4 + st[i], lx, 3, 4 + st[i]), 'orange_concrete')
        put(cube(lx - 1, 0, 3 + st[i], lx + 1, 0, 3 + st[i]), 'orange_concrete')
    return [[x, y, z, b] for (x, y, z), b in sorted(c.items())]


def raindrop_cells():
    return [[0, y, 0, 'light_blue_stained_glass'] for y in range(4)]


def bridge_cells(broken=False):
    """the old rail bridge over the river (x 0..12 studs): along x, from x -1 to 6 blocks, on z 5..7 blocks; planks for
    the footpath and two rails; broken: the middle is gone, the rails end over the water"""
    c = []
    for x in range(-1, 7):
        if broken and 2 <= x <= 3:
            continue
        for z in (5, 6, 7):
            c.append([x, 0, z, 'spruce_planks'])
        c.append([x, 1, 5, 'oak_fence']); c.append([x, 1, 7, 'oak_fence'])
    if broken:                                         # the broken planks hang down at the ends
        c += [[2, -1, 6, 'spruce_planks'], [3, -1, 7, 'spruce_planks'], [2, -2, 6, 'spruce_planks']]
    for x in (-1, 6):                                  # the piers
        for y in range(-3, 0):
            c.append([x, y, 6, 'spruce_log'])
    return c

PROPS = {
    'mikey_shell': {'cells': shell_cells()},
    'raindrop': {'cells': raindrop_cells()},
    'bridge_whole': {'cells': bridge_cells(), 'origin': [3, 1, 6.5]},
    'bridge_broken': {'cells': bridge_cells(broken=True), 'origin': [3, 1, 6.5]},
    # the wolves and the chicken are the game's own models (sancho-engine blocky-entity.ts, 26.3; owner 04.12.2026:
    # animals of videos 3 and 4 as the villager and the bat); the names of the frames are kept, the cells above stay
    # only as the old look
    **{f'wolf_{coat}_{f}': {'entity': GAME_WOLF[coat], 'frame': f} for coat in COATS for f in WOLF_FRAMES},
    **{f'chicken_{f}': {'entity': 'chicken', 'frame': f} for f in ('stand', 'step1', 'step2', 'peck')},
    'wolf_luna': {'entity': 'wolf', 'frame': 'lie', 'carry': 55},

    'basket': {'cells': basket_cells()},
    'cage': {'cells': cage_cells()},
    'cage_trap': {'cells': cage_cells(trap=True)},
    'cage_cart': {'cells': cage_cart_cells()},
    'net': {'cells': net_cells()},
    'hollow_log': {'cells': hollow_log_cells()},
    'red_mushroom_big': {'cells': mushroom_cells()},
    'campfire': {'cells': campfire_cells()},
    'soup_pot': {'cells': soup_pot_cells()},
    'bathtub': {'cells': bathtub_cells()},
    'blanket': {'cells': blanket_cells()},
    'poster_lost': {'cells': poster_cells()},
    'pond_small': {'cells': pond_cells()},
    'barrel': {'cells': [[0, 0, 0, 'barrel']]},
    'minecart': {'cells': minecart_cells()},
    'train': {'cells': train_cells()},
    'umbrella': {'cells': umbrella_cells(), 'hand': 0},
    'headphones': {'cells': headphones_cells(), 'hand': 0},
}

# the scale a plan draws each model at (a cell at scale 1 is 2.5 studs; a grown hero is 5 studs tall, a baby 3)
SCALE = {
    'mikey_shell': 0.17,       # about 2.5 studs across
    'basket': 0.25,            # 3.1 studs across, the walls 1.25 high
    'cage': 0.25, 'cage_trap': 0.25, 'cage_cart': 0.25,   # 4.4 studs square, 3.75 high
    'net': 0.3,
    'hollow_log': 0.4,         # 10 studs long, a hole of 2
    'red_mushroom_big': 0.25,  # the cap 6 studs across, its edge 3.75 up
    'campfire': 0.3, 'soup_pot': 0.3,
    'bathtub': 0.4,            # 6 by 4 studs
    'blanket': 0.4, 'poster_lost': 0.3, 'pond_small': 0.5,
    'barrel': 1.0,
    'minecart': 0.4,           # 4 by 3 studs
    'train': 0.4,              # a cell is a stud: four carts of 6, the deck 2 up
    'umbrella': 0.12, 'headphones': 0.08,
}
SCALE.update({'raindrop': 0.055,   # (0.55 studs: under the engine's 0.6, a drop is not a solid thing that stops a lens or a body)
              'bridge_whole': 1.0, 'bridge_broken': 1.0, 'wolf_luna': 1 / 16})
SCALE.update({f'wolf_{coat}_{f}': (1.15 if coat == 'black' else 1.0) / 16 for coat in COATS for f in WOLF_FRAMES})
SCALE.update({f'chicken_{f}': 1 / 16 for f in ('stand', 'step1', 'step2', 'peck')})
PUP_SCALE = 0.6 / 16
SHELL_SCALE = SCALE['mikey_shell']
