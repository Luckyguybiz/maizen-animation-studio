"""Print beats of the script by scene and beat index (0-based, as plan._beatOf counts them).

    python series/tools/beat.py s17c:8 s35:3
"""
import os
import sys

D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'episode1', 'script')
scenes = {}
for f in sorted(x for x in os.listdir(D) if x.endswith('.txt')):
    cur = None
    for n, line in enumerate(open(os.path.join(D, f), encoding='utf-8'), 1):
        if line.startswith('==='):
            cur = line[3:].split('|')[0].strip()
            scenes[cur] = []
        elif cur and line.startswith('beat '):
            scenes[cur].append((f, n, line.rstrip()))
for a in sys.argv[1:]:
    s, b = a.split(':')
    f, n, line = scenes[s][int(b)]
    print(f'{s}:{b} {f}:{n}  {line}')
