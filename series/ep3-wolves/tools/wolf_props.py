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
    c += [[3, 1, z, 'oak_fence'] for z in (-2, -1)]                           # the shaft in front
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
    c = box(0, 0, 0, 3, 0, 2, 'gray_concrete')
    c += walls(0, 1, 0, 3, 1, 2, 'light_gray_concrete')
    return c


CART = 6                                                                      # studs a cart is long; the deck is 2 studs up


def flat_cart(x0):
    c = [[x, 0, z, 'coal_block'] for x in (x0, x0 + CART - 1) for z in (0, 3)]  # wheels
    c += box(x0, 1, 0, x0 + CART - 1, 1, 3, 'spruce_planks')                    # the deck
    return c


def train_cells():
    c = []
    for n in range(3):                                                        # three flat carts, a cage on each
        x0 = n * CART
        c += flat_cart(x0)
        c += shift(bars(0, 0, 0, CART - 1, 2, 3), dx=x0, dy=2)
        c += box(x0, 5, 0, x0 + CART - 1, 5, 3, 'spruce_trapdoor')
    x0 = 3 * CART                                                             # the engine at the east end
    c += flat_cart(x0)
    c += box(x0, 2, 1, x0 + 3, 3, 2, 'black_concrete')                        # the boiler
    c += box(x0 + 1, 4, 1, x0 + 1, 5, 1, 'coal_block')                        # the chimney
    c += walls(x0 + 4, 2, 0, x0 + 5, 4, 3, 'red_concrete')                    # the cab
    c = without(c, lambda x, y, z: x in (x0 + 4, x0 + 5) and y == 3 and z in (0, 3))
    c += [[x, 3, z, 'glass'] for x in (x0 + 4, x0 + 5) for z in (0, 3)]       # its windows
    c += box(x0 + 4, 5, 0, x0 + 5, 5, 3, 'red_carpet')                        # its roof
    c.append([x0, 2, 0, 'glowstone'])                                         # the lamp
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


PROPS = {
    'mikey_shell': {'cells': shell_cells()},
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
    'umbrella': {'cells': umbrella_cells()},
    'headphones': {'cells': headphones_cells()},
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
SHELL_SCALE = SCALE['mikey_shell']
