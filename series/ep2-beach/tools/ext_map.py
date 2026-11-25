"""Where the blocks of the beach are (world/beach.json, its set and fill steps; the random dune grass of `scatter` and the
forest are not in it): a map of a region seen from above, for placing heroes and lenses of the new scenes.

    python ext_map.py x0 z0 x1 z1 [ymin ymax]        (studs; prints one character a block, '#' taken, '.' free)
    python ext_map.py at x y z                       (studs: what block is there)
"""
import json
import os
import sys

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(os.path.join(EP, 'world', 'beach.json'), encoding='utf-8'))['steps']


def blocks_at(bx, by, bz):
    out = None
    for s in W:
        if 'set' in s and s['set'] == [bx, by, bz]:
            out = s['block']
        elif 'fill' in s:
            x0, y0, z0, x1, y1, z1 = s['fill']
            if x0 <= bx <= x1 and y0 <= by <= y1 and z0 <= bz <= z1:
                out = s['block']
    return None if out in (None, 'air') else out


def b(v):
    import math
    return math.floor(v / 2.5)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'at':
        x, y, z = map(float, a[1:4])
        print(blocks_at(b(x), b(y), b(z)))
    else:
        x0, z0, x1, z1 = map(float, a[:4])
        y0, y1 = (int(a[4]), int(a[5])) if len(a) > 5 else (1, 4)
        print(f'x {b(x0)}..{b(x1)} blocks, z rows {b(z0)}..{b(z1)}')
        for bz in range(b(z0), b(z1) + 1):
            row = ''.join('#' if any(blocks_at(bx, by, bz) for by in range(y0, y1 + 1)) else '.' for bx in range(b(x0), b(x1) + 1))
            print(f'{bz * 2.5:7.1f} {row}')
