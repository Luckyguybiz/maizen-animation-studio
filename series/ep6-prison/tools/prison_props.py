"""Custom 3D voxel props for ep6-prison (built from native engine Minecraft blocks).
Each cell is 1 block at scale=1 (2.5 studs). Clean authentic Minecraft materials — zero neon/clunky blocks.
"""


def box(x0, y0, z0, x1, y1, z1, block):
    return [[x, y, z, block] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


def cell_door_cells():
    """Swingable see-through iron-bar prison cell door (3 cells wide, 4 cells tall, 100% flush inside doorway!)."""
    c = []
    for y in range(0, 4):
        for x in range(0, 3):
            c.append([x, y, 0, 'iron_bars[axis=x]'])
    return c


def laser_gate_cells():
    """Sleek dark-stone & redstone security frame with translucent red laser beams and clear eye-level gap."""
    c = []
    for y in range(0, 5):
        c.append([0, y, 0, 'polished_deepslate'])
        c.append([6, y, 0, 'polished_deepslate'])
    # Translucent glowing red laser beams at y=1 and y=3 (clear sightline at eye height y=2!)
    for y in (1, 3):
        for x in range(1, 6):
            c.append([x, y, 0, 'red_stained_glass_pane[axis=x]'])
    # Top redstone emitter housings
    c.append([0, 4, 0, 'redstone_block'])
    c.append([6, 4, 0, 'redstone_block'])
    return c


def warden_desk_cells():
    """Refined cherry-wood & polished-deepslate Warden security console with monitor screens & red PA button."""
    c = box(0, 0, 0, 5, 1, 2, 'polished_deepslate')
    c += box(0, 2, 0, 5, 2, 2, 'cherry_planks')
    # Security monitor hood & screens rising at the back (z=0)
    c += box(1, 3, 0, 4, 4, 0, 'deepslate_tiles')
    c += [[1, 3, 1, 'light_blue_terracotta'], [2, 3, 1, 'cyan_wool'], [3, 3, 1, 'light_blue_wool'], [4, 3, 1, 'red_wool']]
    return c


def book_pedestal_cells():
    """Chiseled stone & gold lectern pedestal holding the Dark Love Spellbook cushion."""
    c = box(0, 0, 0, 2, 0, 2, 'chiseled_stone_bricks')
    c += [[1, 1, 1, 'stone_brick_wall'], [1, 2, 1, 'gold_block']]
    c += [[1, 3, 1, 'crimson_planks']]
    return c


def prison_bench_cells():
    """Authentic wooden-slat prison bench on stone legs."""
    c = [[0, 0, 0, 'stone_brick_wall'], [4, 0, 0, 'stone_brick_wall'], [0, 0, 1, 'stone_brick_wall'], [4, 0, 1, 'stone_brick_wall']]
    c += box(0, 1, 0, 4, 1, 1, 'spruce_slab[type=top]')
    return c


def tunnel_hole_cells():
    """Dug-out cobblestone & gravel floor escape hatch with dark pit center."""
    c = box(0, 0, 0, 3, 0, 3, 'cobblestone')
    for x in (1, 2):
        for z in (1, 2):
            c = [k for k in c if not (k[0] == x and k[2] == z)]
            c.append([x, 0, z, 'coal_block'])
    c += [[0, 1, 0, 'gravel'], [3, 1, 2, 'cobblestone']]
    return c


def cake_pickaxe_cells():
    """A Minecraft cake with an iron pickaxe handle sticking straight out of the top!"""
    c = box(0, 0, 0, 4, 0, 4, 'oak_planks')
    c += box(0, 1, 0, 4, 1, 4, 'white_wool')
    c += [[1, 2, 1, 'red_wool'], [3, 2, 3, 'red_wool'], [1, 2, 3, 'red_wool']]
    c += [[2, 2, 2, 'spruce_log'], [2, 3, 2, 'spruce_log'], [2, 4, 2, 'spruce_log']]
    c += [[0, 4, 2, 'iron_block'], [1, 5, 2, 'iron_block'], [2, 5, 2, 'iron_block'], [3, 5, 2, 'iron_block'], [4, 4, 2, 'iron_block']]
    return c


def alarm_lamp_cells():
    """Sleek stone-and-redstone prison alarm post with lantern beacon."""
    c = [[0, 0, 0, 'polished_deepslate'], [0, 1, 0, 'stone_brick_wall'], [0, 2, 0, 'stone_brick_wall'], [0, 3, 0, 'redstone_block'], [0, 4, 0, 'lantern']]
    return c


def crate_cells():
    """Authentic Minecraft supply crate (spruce frame + oak planks)."""
    c = box(0, 0, 0, 2, 2, 2, 'oak_planks')
    for x in (0, 2):
        for y in (0, 2):
            for z in (0, 2):
                c = [k for k in c if not (k[0] == x and k[1] == y and k[2] == z)]
                c.append([x, y, z, 'spruce_log'])
    return c


def escape_gate_cells():
    """Heavy dark-stone & iron-bar prison yard exit gate (5 wide, 5 tall)."""
    c = []
    for y in range(0, 5):
        c.append([0, y, 0, 'polished_deepslate'])
        c.append([4, y, 0, 'polished_deepslate'])
        for x in (1, 2, 3):
            c.append([x, y, 0, 'iron_bars[axis=x]'])
    c.append([2, 2, 0, 'gold_block'])
    return c


def cake_set_cells():
    """Upright native Minecraft cake sitting cleanly on a serving counter."""
    return [[0, 0, 0, 'cake']]


def spyglass_cells():
    """3D gold-and-amethyst Minecraft spyglass tube held in hand."""
    return [
        [0, 0, 0, 'gold_block'],
        [0, 1, 0, 'gold_block'],
        [0, 2, 0, 'polished_deepslate'],
        [0, 3, 0, 'amethyst_block'],
    ]


def make_prop(cells, scale=1.0, origin=None):
    p = {'cells': cells, 'scale': scale}
    if origin is not None:
        p['origin'] = origin
    return p


PROPS = {
    # Hinged iron doors pivot around their left jamb (x=0.15, z=0.5) so yaw swings them open/shut like real doors!
    'cell_door': make_prop(cell_door_cells(), 1.0, origin=[0.15, 0.0, 0.5]),
    'laser_gate': make_prop(laser_gate_cells(), 1.0),
    'warden_desk': make_prop(warden_desk_cells(), 0.75),
    'book_pedestal': make_prop(book_pedestal_cells(), 0.65),
    'prison_bench': make_prop(prison_bench_cells(), 0.55),
    'tunnel_hole': make_prop(tunnel_hole_cells(), 0.65),
    'cake_pickaxe': make_prop(cake_pickaxe_cells(), 0.25),
    'alarm_lamp': make_prop(alarm_lamp_cells(), 0.75),
    'crate': make_prop(crate_cells(), 0.65),
    'escape_gate': make_prop(escape_gate_cells(), 1.0, origin=[0.15, 0.0, 0.5]),
    'cake_set': make_prop(cake_set_cells(), 1.0, origin=[0.5, 0.0, 0.5]),
    'cake_smashed': make_prop([[0, 0, 0, 'cake_smashed']], 1.0, origin=[0.5, 0.0, 0.5]),
    'spyglass': make_prop(spyglass_cells(), 0.22),
}
