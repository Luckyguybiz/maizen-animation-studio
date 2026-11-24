"""The voice at the joins of the scenes: for every cut between two scenes of the film, how long nobody speaks round it
(the tail of the scene before after its last word, the head of the next before its first word). The engine's norm is
2.5 s without a voice; where the music changes, film.py holds the cut so that 1.6 s go without speech.

    python series/tools/edges.py [--over 2.3]
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from film import plan_of, load, speech_edges, starts_of  # noqa: E402

EP = os.path.join(os.path.dirname(HERE), 'episode1')
over = float(sys.argv[sys.argv.index('--over') + 1]) if '--over' in sys.argv else 2.3
order = load(os.path.join(EP, 'episode.json'))['order']
rows = []
for item in order:
    plan = load(plan_of(item))
    first, last = speech_edges(plan)
    _, total = starts_of(plan)
    rows.append((item, first if first is not None else total, total - last if last is not None else total))
for (a, _, tail), (b, head, _) in zip(rows, rows[1:]):
    if tail + head > over:
        print(f'{a:11s} -> {b:11s}  хвост {tail:4.1f} + начало {head:4.1f} = {tail + head:4.1f} с')
