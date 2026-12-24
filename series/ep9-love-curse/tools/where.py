"""Where everybody stands in a scene's plan, beat by beat, in the numbers a fix takes.
    python series/ep9-love-curse/tools/where.py c13[,c14]"""
import json
import os
import sys

EP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for name in sys.argv[1].split(','):
    p = json.load(open(os.path.join(EP, 'scenes', name, 'plan.json'), encoding='utf-8'))
    print('==', name)
    for n, (s, b) in enumerate(zip(p['shots'], p['_beatOf']), 1):
        c = s['cam']
        lens = f"point {c.get('eye')} -> {c.get('look')} fov {c.get('fov')}" if c.get('eye') else f"{c.get('rig')} on {c.get('on')} az {c.get('az')} d {c.get('dist')}"
        print(f"{n:2} beat {b} {s['dur']:.2f}s {lens}")
        for a, v in s['actors'].items():
            if not v or not v.get('place'):
                continue
            acts = ' '.join(f"{x.get('t', 0)}:{'walk' + str(x['walk'][-1]) if x.get('walk') else x.get('pose') or x.get('face') or x.get('do') or ''}" for x in v.get('act', []) if x.get('walk') or x.get('pose'))
            print(f"     {a} {v['place']} {v.get('pose')} {v.get('face')} | {acts}"[:190])
