"""Models of this video's scenes that are built of small cells of the game's blocks (as the beach's beach-props.py):
a dict for a world's `props` (cli-blocky --scene). So far only what the costume test found to be a model and not a
costume.

    mikey_shell   baby Mikey hidden in his shell: a low dome, an ochre rim on the ground, olive scutes, a pale top.
                  In the script it is the actor BMKS (walks, spins, is pushed like a ball); a skin cannot hide his body
                  (a clear pixel is drawn black), so the shell is a thing of the scene moved by `to` and `spin`.
"""


def shell_cells():
    cells = []
    rim, body, scute, top = 'yellow_terracotta', 'green_terracotta', 'lime_terracotta', 'lime_terracotta'
    # a footprint of 6 x 6 cells, four layers, each higher layer smaller, the corners of the lower ones cut
    for y, (inset, block) in enumerate(((0, rim), (0, body), (1, body), (2, top))):
        lo, hi = inset, 5 - inset
        for x in range(lo, hi + 1):
            for z in range(lo, hi + 1):
                if inset < 2 and x in (lo, hi) and z in (lo, hi):
                    continue
                b = block
                if y == 2 and (x + z) % 2 == 0:      # the pattern of the scutes on the shoulder of the dome
                    b = scute
                cells.append([x, y, z, b])
    return cells


PROPS = {'mikey_shell': {'cells': shell_cells()}}
# its size in a plan: the dome is 6 cells across; scale 0.17 makes it about 2.5 studs, a grown hero's width
SHELL_SCALE = 0.17
