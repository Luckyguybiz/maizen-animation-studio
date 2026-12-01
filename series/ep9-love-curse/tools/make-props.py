"""The props of video 9 (love curse) the town and the outskirts lack, added to a copy of the engineer's outskirts
(series/world/outskirts9.json), as series/ep10-vampire-city/tools/make-props.py: the film's library is built from
series/world/town.json and this copy. Run again after the engineer changes the outskirts.

    python series/ep9-love-curse/tools/make-props.py   -> series/ep9-love-curse/world/outskirts9p.json

A cell is a block at scale 1 (2.5 studs); the chicken's frames are cells of a texel (game_cells.py of the beach, a shot
scales them by 1/16). Nothing is placed in the world: the scenes put them (prop NAME x,y,z yaw scale).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(os.path.dirname(HERE), 'world', 'outskirts9p.json')
BASE = os.path.join(SERIES, 'world', 'outskirts9.json')
sys.path.insert(0, os.path.join(SERIES, 'ep2-beach', 'tools'))
import game_cells  # noqa: E402


def box(x0, y0, z0, x1, y1, z1, block):
    return [[x, y, z, block] for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


def prop(cells, scale=1.0, origin=None):
    p = {'cells': cells, 'scale': scale}
    if origin is not None:
        p['origin'] = origin
    return p


# the minecart: a grey tub of iron, open on top, on a dark base (the game's cart is an entity the library has no model of)
CART = box(0, 0, 0, 3, 0, 2, 'polished_deepslate') + [c for c in box(0, 1, 0, 3, 2, 2, 'iron_block') if c[0] in (0, 3) or c[2] in (0, 2)]
PROPS = {
    # held things (the game's items)
    'pickaxe': {'item': 'iron_pickaxe'},
    'pumpkin': prop([[0, 0, 0, 'carved_pumpkin']], 0.4, origin=[0.5, 0.0, 0.5]),
    'spyglass': prop([[0, 0, 0, 'gold_block'], [0, 1, 0, 'gold_block'], [0, 2, 0, 'polished_deepslate'], [0, 3, 0, 'amethyst_block']], 0.22),
    # set on the ground
    'cake_smashed': prop([[0, 0, 0, 'cake_smashed']], 1.0, origin=[0.5, 0.0, 0.5]),
    'cauldron': prop([[0, 0, 0, 'cauldron']], 1.0, origin=[0.5, 0.0, 0.5]),
    'minecart': prop(CART, 0.45, origin=[2.0, 0.0, 1.5]),
    # the chicken of the game in frames of its motion (stage.mjs moves it as props)
    **{k: {'cells': v} for k, v in game_cells.chicken_frames().items()},
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
world = json.load(open(BASE, encoding='utf-8'))
clash = sorted(set(world.get('props', {})) & set(PROPS))
world['props'] = {**world.get('props', {}), **PROPS}
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    json.dump(world, f, separators=(',', ':'))
print(f'outskirts9p: the outskirts + {len(PROPS)} props (over the outskirts own: {clash or "none"}) -> {os.path.relpath(OUT)}')
