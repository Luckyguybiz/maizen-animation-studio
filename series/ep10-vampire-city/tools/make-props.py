"""The props of video 10 (vampire city) the town and the outskirts lack, added to a copy of the engineer's outskirts
(series/world/outskirts9.json): the film's library is built from series/world/town.json and this copy (a world of
props alone has no blocks, and cli-blocky cannot size it). Run again after the engineer changes the outskirts.

    python series/ep10-vampire-city/tools/make-props.py   -> series/ep10-vampire-city/world/outskirts10.json

Each prop is the game's own item or blocks (a cell is a block at scale 1, 2.5 studs); `origin` is in blocks after the
scale (a 2-cell box at 0.6 has its middle at 0.6). Nothing is placed in the world:
the scenes put them (prop NAME x,y,z yaw scale).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'world', 'outskirts10.json')
BASE = os.path.join(os.path.dirname(HERE), '..', 'world', 'outskirts9.json')


def box(x0, y0, z0, x1, y1, z1, block):
    return [[x, y, z, block] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


def prop(cells, scale=1.0, origin=None):
    p = {'cells': cells, 'scale': scale}
    if origin is not None:
        p['origin'] = origin
    return p


PROPS = {
    # held things (the game's items)
    'medallion': {'item': 'totem_of_undying', 'size': 0.6},
    'torch': {'item': 'torch'},
    'pickaxe': {'item': 'iron_pickaxe'},
    'key': {'item': 'trial_key'},
    # the bats: the game's bat, wings spread (as bat_mail of the town, without the letter)
    'bat': {'entity': 'bat', 'frame': 'spread'},
    # the cave: a stone pedestal (1 block, chiseled top), the slab that locks it, the glowing writing on the wall
    'pedestal': prop([[0, 0, 0, 'stone_bricks'], [0, 1, 0, 'chiseled_stone_bricks']], 1.0, origin=[0.5, 0.0, 0.5]),
    'stone_slab': prop(box(0, 0, 0, 2, 0, 2, 'stone_brick_slab[type=bottom]'), 1.0, origin=[1.5, 0.0, 1.5]),
    'inscription': prop([[x, y, 0, 'crying_obsidian'] for x in range(0, 6) for y in (0, 1) if (x + y) % 2 == 0]
                        + [[x, 2, 0, 'redstone_block'] for x in (1, 4)], 1.0, origin=[3.0, 0.0, 0.5]),
    # the hospital's bed (head to the north)
    'hospital_bed': prop([[0, 0, 0, 'white_bed[part=head,facing=north]'], [0, 0, 1, 'white_bed[part=foot,facing=north]']], 1.0, origin=[0.5, 0.0, 1.0]),
    # JJ's barricade: a chest, a plank across the door, a carpet over the pit, the box traps with a stick
    'chest': prop([[0, 0, 0, 'spruce_planks'], [0, 1, 0, 'spruce_slab[type=bottom]']], 0.8, origin=[0.5, 0.0, 0.5]),
    'planks': prop([[x, 0, 0, 'oak_slab[type=bottom]'] for x in range(0, 3)], 1.0, origin=[1.5, 0.0, 0.5]),
    'pit_cover': prop(box(0, 0, 0, 1, 0, 1, 'red_carpet'), 1.0, origin=[1.0, 0.0, 1.0]),
    'box_trap': prop(box(0, 1, 0, 1, 2, 1, 'oak_planks') + [[0, 0, 0, 'oak_fence']], 0.6, origin=[0.6, 0.0, 0.6]),
    # the trap in two things: the box falls on its own, the stick that propped it stays or goes
    'trap_box': prop(box(0, 0, 0, 1, 1, 1, 'oak_planks'), 0.6, origin=[0.6, 0.0, 0.6]),
    'trap_stick': prop([[0, 0, 0, 'oak_fence']], 0.6, origin=[0.3, 0.0, 0.3]),
    # the classroom's door leaf (flies out in b06)
    'school_door': prop([[0, 0, 0, 'oak_door[half=lower,facing=south,hinge=left]'], [0, 1, 0, 'oak_door[half=upper,facing=south,hinge=left]']], 1.0, origin=[0.5, 0.0, 0.09375]),
    # a pair of red eyes in the dark (two glowing points)
    'red_eyes': prop([[0, 0, 0, 'redstone_block'], [2, 0, 0, 'redstone_block']], 0.12, origin=[1.5, 0.0, 0.5]),
    # the witch's cauldron as a thing (the hut has its own of blocks)
    'cauldron': prop([[0, 0, 0, 'cauldron']], 1.0, origin=[0.5, 0.0, 0.5]),
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    world = json.load(open(BASE, encoding='utf-8'))
    clash = sorted(set(world.get('props', {})) & set(PROPS))
    world['props'] = {**world.get('props', {}), **PROPS}
    json.dump(world, f, separators=(',', ':'))
print(f'outskirts10: the outskirts + {len(PROPS)} props (over the outskirts own: {clash or "none"}) -> {os.path.relpath(OUT)}')
